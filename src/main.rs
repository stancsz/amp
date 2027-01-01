mod advice;
mod attachments;
mod codex;
mod config;
mod context;
mod contract;
mod openai_api;
mod provider;
mod review;
#[cfg(test)]
mod schemas;
mod settings;
mod telemetry;

use config::{MODEL, Profile, Result};
use contract::*;
use serde_json::{Value, json};
use settings::Route;
use std::{
    collections::BTreeMap,
    env,
    fs::File,
    hash::{BuildHasher, RandomState},
    io::{self, Read, Write},
    process::ExitCode,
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

fn emit(value: &impl serde::Serialize) -> bool {
    let mut out = io::stdout().lock();
    serde_json::to_writer(&mut out, value).is_ok() && writeln!(out).is_ok()
}

const HELP: &str = "AMP | optional single-agent Astra consultation
  amp telemetry record -    (JSON on stdin)
  amp telemetry history [TOPIC]
  amp telemetry forget ID
  amp learnings [TOPIC]
  amp route
  amp validate --request FILE [--review] [--attach FILE]...
  amp run --request FILE --review-sha256 DIGEST --once NEW_FILE [--attach FILE]...

Use - for a JSON request on stdin. Only run can send a request.
Set AMP_SOURCE_REVISION before review. Authorize the selected route for run
with AMP_AUTHORIZED_PROVIDER=openai-api or codex. OpenAI API is selected
when OPENAI_API_KEY is set. Only an absent key selects Codex. No retries.
Both routes accept text and images. WAV audio requires the Codex route.
Use --provider fake on both commands for offline tests. Live provider pins
must match automatic selection. The only supported model is gpt-6.3-astra.";

#[derive(Default)]
struct Args<'a> {
    flags: BTreeMap<&'a str, &'a str>,
    paths: Vec<String>,
    review: bool,
}

impl<'a> Args<'a> {
    fn parse(command: &str, args: &'a [String]) -> Result<Self> {
        let mut out = Self::default();
        let mut iter = args.iter().map(String::as_str);
        while let Some(key) = iter.next() {
            if key == "--review" && command == "validate" && !out.review {
                out.review = true;
                continue;
            }
            let val = iter
                .next()
                .filter(|v| !v.starts_with("--") && !v.is_empty())
                .ok_or("invalid_cli")?;
            match key {
                "--attach" if command != "route" => {
                    out.paths.push(val.into());
                    continue;
                }
                "--provider" | "--model" => (),
                "--request" if command != "route" => (),
                "--once" | "--review-sha256" | "--fixture" if command == "run" => (),
                "--tier" | "--profile" | "--endpoint" | "--base-url" => {
                    return Err("remove_legacy_routing_flags");
                }
                _ => return Err("invalid_cli"),
            }
            if out.flags.insert(key, val).is_some() {
                return Err("duplicate_flag");
            }
        }
        if out.get("--model").is_some_and(|m| m != MODEL) {
            return Err("unsupported_model");
        }
        Ok(out)
    }
    fn request(&self) -> Result<Validated> {
        parse(&read_input(
            self.get("--request").ok_or("request_required")?,
            LIMIT,
        )?)?
        .validate()
    }

    fn get(&self, key: &str) -> Option<&'a str> {
        self.flags.get(key).copied()
    }
}

#[derive(Default)]
struct Run {
    op: Option<Operation>,
    route: Option<Route>,
    stats: provider::Stats,
    called: bool,
}

struct Consultation {
    request: Validated,
    files: Vec<attachments::Attachment>,
    profile: Profile,
    digest: String,
}

impl Consultation {
    fn review(args: &Args, route: Route) -> Result<Self> {
        let request = args.request()?;
        let files = attachments::load(&args.paths)?;
        if route == Route::Api
            && files
                .iter()
                .any(|f| matches!(f.info, attachments::Info::Audio { .. }))
        {
            eprintln!(
                "AMP cannot send audio to Astra through the OpenAI API. Audio requires the Codex route, which is available only when the API key is unset. Nothing was sent."
            );
            return Err("unsupported_audio");
        }
        if route != Route::Fake {
            context::check(request.request())?;
            if env::var("AMP_SOURCE_REVISION")
                .unwrap_or_default()
                .trim()
                .is_empty()
            {
                return Err("revision_bound_review_required");
            }
        }
        let profile = Profile::default();
        let digest = review::fingerprint(&request, &profile, &files, route.name())?;
        Ok(Self {
            request,
            files,
            profile,
            digest,
        })
    }
}

fn inspect(cmd: &str, args: &Args) -> Result<Value> {
    if cmd == "validate" && !args.review {
        let request = args.request()?;
        attachments::load(&args.paths)?;
        if args.get("--provider").is_some() {
            Route::select(args.get("--provider"))?;
        }
        return Ok(json!({"valid":true,"operation":request.request().op()}));
    }
    let route = Route::select(args.get("--provider"))?;
    if cmd == "route" {
        return Ok(
            json!({"provider":route.name(),"model":MODEL,"authorized":route.authorized(),"audio":route!=Route::Api}),
        );
    }
    let c = Consultation::review(args, route)?;
    let attachments: Vec<_> = c.files.iter().map(|a| &a.info).collect();
    Ok(
        json!({"valid":true,"operation":c.request.request().op(),"provider":route.name(),
        "model":MODEL,"effort":c.profile.effort,"attachments":attachments,"review_sha256":c.digest}),
    )
}

impl Run {
    fn dispatch(&mut self, args: &Args, id: &str) -> Result<Outcome> {
        let route = Route::select(args.get("--provider"))?;
        self.route = Some(route);
        let Consultation {
            request,
            files,
            profile,
            digest,
        } = Consultation::review(args, route)?;
        self.op = Some(request.request().op());
        if route != Route::Fake && args.get("--fixture").is_some() {
            return Err("invalid_cli");
        }
        let marker = args.get("--once").ok_or("marker_required")?;
        if args.get("--review-sha256").ok_or("review_required")? != digest {
            return Err("review_mismatch");
        }
        if !route.authorized() {
            return Err("billing_authorization_required");
        }
        let before_send = || {
            review::claim(marker, id)?;
            self.called = true;
            Ok(())
        };
        match route {
            Route::Fake => provider::execute(
                provider::Fake(args.get("--fixture").unwrap_or("ok")),
                request,
                &profile,
                &files,
                &mut self.stats,
                before_send,
            ),
            Route::Api => provider::execute(
                openai_api::OpenAiApi::prepare(&request, &profile, &files)?,
                request,
                &profile,
                &files,
                &mut self.stats,
                before_send,
            ),
            Route::Codex => provider::execute(
                codex::Codex::prepare(&request, &profile, &files)?,
                request,
                &profile,
                &files,
                &mut self.stats,
                before_send,
            ),
        }
    }
}

fn run(args: Vec<String>) -> u8 {
    let cmd = args.first().map(String::as_str).unwrap_or("--help");
    if cmd == "--version" && args.len() == 1 {
        println!("amp {}", env!("CARGO_PKG_VERSION"));
        return 0;
    }
    if cmd == "--help"
        || matches!(cmd, "run" | "validate" | "route") && args.get(1).is_some_and(|s| s == "--help")
    {
        println!("{HELP}");
        return 0;
    }
    if cmd != "run" {
        let result = match cmd {
            "telemetry" | "learnings" => telemetry::run(&args),
            "route" | "validate" => {
                Args::parse(cmd, &args[1..]).and_then(|flags| inspect(cmd, &flags))
            }
            _ => Err("invalid_cli"),
        };
        return match result {
            Ok(v) => {
                if emit(&v) {
                    0
                } else {
                    9
                }
            }
            Err(code) => {
                emit(&json!({"status":"rejected","code":code}));
                4
            }
        };
    }
    let mut state = Run::default();
    let id = format!(
        "{:016x}{:016x}",
        RandomState::new().hash_one(0),
        RandomState::new().hash_one(1)
    );
    let outcome = Args::parse(cmd, &args[1..])
        .and_then(|flags| state.dispatch(&flags, &id))
        .unwrap_or_else(|code| Outcome::Rejected { code });
    let (status, exit) = outcome.status();
    let receipt = Receipt {
        schema_version: 1,
        receipt_id: &id,
        binary_version: env!("CARGO_PKG_VERSION"),
        operation: state.op,
        provider: state.route.map(Route::name),
        synthetic: state.route == Some(Route::Fake),
        served_model: state.stats.model.as_deref(),
        dispatch_count: u8::from(state.called),
        outcome: status,
    };
    if emit(&Response {
        schema_version: 1,
        receipt_id: &id,
        operation: state.op,
        outcome,
        receipt,
    }) {
        exit
    } else {
        9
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
