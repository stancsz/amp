mod config;
mod contract;
mod provider;
#[cfg(test)]
mod schemas;
use config::{Flags, Profile, Result};
use contract::*;
use std::{
    env,
    fs::{File, OpenOptions},
    hash::{BuildHasher, RandomState},
    io::{self, Read, Write},
    process::ExitCode,
    time::Instant,
};

const LIMIT: usize = 1024 * 1024;
fn read_input(path: &str, limit: usize) -> Result<Vec<u8>> {
    let mut buf = vec![];
    let reader: Box<dyn Read> = if path == "-" {
        Box::new(io::stdin())
    } else {
        Box::new(File::open(path).map_err(|_| "input_unavailable")?)
    };
    reader
        .take(limit as u64 + 1)
        .read_to_end(&mut buf)
        .map_err(|_| "input_unavailable")?;
    if buf.len() > limit {
        Err("input_too_large")
    } else {
        Ok(buf)
    }
}

// Check nesting before serde buffers internally tagged variants.
fn parse(data: &[u8]) -> Result<Request> {
    if data.len() > LIMIT {
        return Err("input_too_large");
    }
    let (mut depth, mut quoted, mut escape) = (0usize, false, false);
    for &b in data {
        if escape {
            escape = false;
            continue;
        }
        match b {
            b'\\' if quoted => escape = true,
            b'"' => quoted = !quoted,
            b'{' | b'[' if !quoted => {
                depth += 1;
                if depth > 32 {
                    return Err("too_deep");
                }
            }
            b'}' | b']' if !quoted => depth = depth.checked_sub(1).ok_or("invalid_json")?,
            _ => (),
        }
    }
    // Decode directly first. Going through Value first would discard duplicate keys.
    let request: Request = serde_json::from_slice(data).map_err(|_| "invalid_json")?;
    // Serde also permits positional arrays for structs. The v1 wire format
    // requires named objects at both nested struct boundaries.
    let wire: serde_json::Value = serde_json::from_slice(data).map_err(|_| "invalid_json")?;
    let payload = &wire["payload"];
    if !payload.is_object()
        || payload["options"]
            .as_array()
            .is_some_and(|items| items.iter().any(|item| !item.is_object()))
    {
        return Err("invalid_shape");
    }
    Ok(request)
}

fn flags(args: &[String], command: &str) -> Result<Flags> {
    let mut out = Flags::new();
    let mut iter = args.iter();
    while let Some(arg) = iter.next() {
        let key = arg.strip_prefix("--").ok_or("invalid_cli")?;
        let value = match key {
            "json" => "true".into(),
            "why" if command == "decide" => "true".into(),
            "options" if command == "decide" => iter.next().ok_or("missing_value")?.clone(),
            "request" if matches!(command, "run" | "validate") => {
                iter.next().ok_or("missing_value")?.clone()
            }
            "operation" if command == "config" => iter.next().ok_or("missing_value")?.clone(),
            "fixture" | "receipt-file" | "provider" if matches!(command, "run" | "decide") => {
                iter.next().ok_or("missing_value")?.clone()
            }
            "profile" | "context" | "answer" | "effort" | "edit-words" | "prompt-tokens"
            | "model" | "timeout-ms" | "hard-tokens" => iter.next().ok_or("missing_value")?.clone(),
            _ => return Err("invalid_cli"),
        };
        if value.is_empty() || value.starts_with("--") || out.insert(key.into(), value).is_some() {
            return Err("invalid_cli");
        }
    }
    Ok(out)
}
fn request(command: &str, args: &[String], f: &Flags) -> Result<Request> {
    if command == "decide" {
        let options = f
            .get("options")
            .ok_or("missing_options")?
            .split(',')
            .map(|s| OptionItem {
                id: s.into(),
                text: s.into(),
            })
            .collect();
        let req = Request::Decide {
            schema_version: 1,
            goal: args[1].clone(),
            evidence: vec![],
            constraints: vec![],
            payload: Decision {
                options,
                why: f.contains_key("why"),
            },
        };
        return parse(&serde_json::to_vec(&req).map_err(|_| "invalid_cli")?);
    }
    parse(&read_input(
        f.get("request").ok_or("missing_request")?,
        LIMIT,
    )?)
}

#[derive(Default)]
struct Run {
    op: Option<Operation>,
    profile: Option<Profile>,
    fake: bool,
    called: bool,
    path: Option<String>,
}
impl Run {
    fn dispatch(&mut self, args: &[String]) -> Result<Outcome> {
        let cmd = args[0].as_str();
        let start = match cmd {
            "run" => 1,
            "decide" if args.len() >= 2 => 2,
            _ => return Err("invalid_cli"),
        };
        let f = flags(&args[start..], cmd)?;
        self.path = f.get("receipt-file").cloned();
        let req = request(cmd, args, &f)?;
        let op = req.op();
        self.op = Some(op);
        let r = req.validate()?;
        let p = config::resolve(&f, op)?;
        self.profile = Some(p);
        if f.get("provider").map(String::as_str) != Some("fake") {
            return Err("explicit_fake_required");
        }
        self.fake = true;
        let fake = provider::Fake(f.get("fixture").map_or("ok", String::as_str));
        let result = provider::execute(fake, r, self.profile.as_ref().unwrap())?;
        self.called = true;
        Ok(result)
    }
}
fn append(path: &str, receipt: &Receipt) -> io::Result<()> {
    let mut data = serde_json::to_vec(receipt)?;
    data.push(b'\n');
    let mut f = OpenOptions::new()
        .read(true)
        .create(true)
        .append(true)
        .open(path)?;
    f.lock()?;
    // Avoid mixing a receipt with an unrelated file or a torn JSONL tail.
    let len = f.metadata()?.len();
    if len > 0 {
        use std::io::{Seek, SeekFrom};
        let mut tail = Vec::new();
        f.seek(SeekFrom::Start(len.saturating_sub(8192)))?;
        (&mut f).take(8192).read_to_end(&mut tail)?;
        let last = tail
            .strip_suffix(b"\n")
            .and_then(|bytes| bytes.rsplit(|b| *b == b'\n').next())
            .ok_or(io::ErrorKind::InvalidData)?;
        let row: serde_json::Value = serde_json::from_slice(last)?;
        if !row["receipt_id"].is_string() || !row["dispatch_count"].is_number() {
            return Err(io::ErrorKind::InvalidData.into());
        }
    }
    f.write_all(&data)?;
    f.flush()
}
fn emit(value: &impl serde::Serialize) -> bool {
    let mut out = io::stdout().lock();
    serde_json::to_writer(&mut out, value).is_ok() && writeln!(out).is_ok()
}
fn inspect(args: &[String]) -> Result<serde_json::Value> {
    use serde_json::json;
    if args[0] == "validate" {
        let f = flags(&args[1..], "validate")?;
        let r = request("validate", args, &f)?.validate()?;
        let op = r.request().op();
        config::resolve(&f, op)?;
        return Ok(json!({"schema_version":1,"valid":true,"operation":op}));
    }
    if args.get(1).map(String::as_str) != Some("resolve") {
        return Err("invalid_cli");
    }
    let f = flags(&args[2..], "config")?;
    let op = match f.get("operation").map(String::as_str).unwrap_or("ask") {
        "decide" => Operation::Decide,
        "ask" => Operation::Ask,
        "improve" => Operation::Improve,
        "prompt" => Operation::Prompt,
        _ => return Err("invalid_operation"),
    };
    Ok(json!(config::resolve(&f, op)?))
}
fn run(args: Vec<String>) -> u8 {
    let Some(cmd) = args.first() else {
        println!(
            "Baby Astra {} | Offline M1. Inference is unavailable.",
            env!("CARGO_PKG_VERSION")
        );
        return 0;
    };
    if args.len() == 1 && cmd == "--version" {
        println!("babyastra {}", env!("CARGO_PKG_VERSION"));
        return 0;
    }
    if matches!(cmd.as_str(), "config" | "validate") {
        return match inspect(&args) {
            Ok(v) => {
                if emit(&v) {
                    0
                } else {
                    9
                }
            }
            Err(code) => {
                emit(&serde_json::json!({"schema_version":1,"status":"rejected","code":code}));
                4
            }
        };
    }
    let json = cmd == "run" || args.iter().any(|s| s == "--json");
    let started = Instant::now();
    let mut state = Run::default();
    let outcome = state
        .dispatch(&args)
        .unwrap_or_else(|code| Outcome::Rejected { code });
    let (status, exit) = outcome.status();
    let id = format!(
        "{:016x}{:016x}",
        RandomState::new().hash_one(0),
        RandomState::new().hash_one(1)
    );
    let receipt = Receipt {
        schema_version: 1,
        receipt_id: &id,
        binary_version: env!("CARGO_PKG_VERSION"),
        operation: state.op,
        provider: state.fake.then_some("fake"),
        synthetic: state.fake,
        profile: state.profile.as_ref(),
        served_model: state.called.then_some("fake"),
        dispatch_count: u8::from(state.called),
        outcome: status,
        modality: "text",
        elapsed_ms: started.elapsed().as_millis() as u64,
        first_text_ms: None,
        input_tokens: None,
        output_tokens: None,
        reasoning_tokens: None,
        cached_tokens: None,
        estimated_usd: None,
        confirmed_usd: None,
        subscription_units: None,
    };
    let failed = state
        .path
        .is_some_and(|path| append(&path, &receipt).is_err());
    let response = Response {
        schema_version: 1,
        request_id: &id,
        receipt_id: &id,
        operation: state.op,
        outcome,
        receipt,
        receipt_write_failed: failed,
    };
    if json {
        if !emit(&response) {
            return 9;
        }
    } else if let Outcome::Completed {
        contribution: Contribution::Selection { option_id, why },
    } = &response.outcome
    {
        println!("{option_id}");
        if let Some(reason) = why {
            println!("{reason}")
        }
    } else {
        eprintln!("{status}")
    }
    if failed {
        eprintln!("receipt_write_failed");
        8
    } else {
        exit
    }
}
fn main() -> ExitCode {
    let args = env::args_os()
        .skip(1)
        .map(|s| s.into_string())
        .collect::<std::result::Result<Vec<_>, _>>();
    ExitCode::from(run(
        args.unwrap_or_else(|_| vec!["invalid".into(), "--json".into()])
    ))
}
