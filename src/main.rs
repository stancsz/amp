#[cfg(any(feature = "openai-api", feature = "openrouter", feature = "gemini-api"))]
mod advice;
#[cfg(feature = "antigravity-cli")]
mod antigravity;
mod attachments;
#[cfg(feature = "codex")]
mod codex;
mod config;
mod context;
mod contract;
mod execution;
#[cfg(feature = "gemini-api")]
mod gemini_api;
mod help;
mod history;
#[cfg(feature = "ollama")]
mod ollama;
#[cfg(feature = "openai-api")]
mod openai_api;
#[cfg(feature = "openrouter")]
mod openrouter;
mod provider;
mod review;
#[cfg(test)]
mod schemas;
mod settings;
mod swarm;
mod task;
mod verification;
use config::{Flags, Profile, Result};
use contract::*;
use std::{
    env,
    fs::{File, OpenOptions},
    hash::{BuildHasher, RandomState},
    io::{self, Read, Write},
    path::Path,
    process::ExitCode,
    time::{Instant, SystemTime, UNIX_EPOCH},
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

fn flags(args: &[String], command: &str, files: &mut Vec<String>) -> Result<Flags> {
    let mut out = Flags::new();
    let mut iter = args.iter();
    while let Some(arg) = iter.next() {
        let key = arg.strip_prefix("--").ok_or("invalid_cli")?;
        if key == "attach" && matches!(command, "validate" | "run" | "decide") {
            let file = iter.next().ok_or("missing_value")?;
            if file.starts_with("--") {
                return Err("missing_value");
            }
            files.push(file.clone());
            continue;
        }
        let value = match key {
            "review" if command == "validate" => "true".into(),
            "final-review" if command == "run" => "true".into(),
            "review-sha256" | "once" | "journal" if command == "run" => {
                iter.next().ok_or("missing_value")?.clone()
            }
            "no-telemetry" if matches!(command, "run" | "decide") => "true".into(),
            "json" => "true".into(),
            "why" if command == "decide" => "true".into(),
            "options" if command == "decide" => iter.next().ok_or("missing_value")?.clone(),
            "request" if matches!(command, "run" | "validate") => {
                iter.next().ok_or("missing_value")?.clone()
            }
            "operation" if command == "config" => iter.next().ok_or("missing_value")?.clone(),
            "provider" => iter.next().ok_or("missing_value")?.clone(),
            "fixture" | "receipt-file" if matches!(command, "run" | "decide") => {
                iter.next().ok_or("missing_value")?.clone()
            }
            "tier" | "profile" | "context" | "answer" | "effort" | "edit-words"
            | "prompt-tokens" | "model" | "timeout-ms" | "hard-tokens" => {
                iter.next().ok_or("missing_value")?.clone()
            }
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
    provider: Option<&'static str>,
    stats: provider::Stats,
    attachments: Vec<attachments::Info>,
    request_metrics: Option<RequestMetrics>,
    called: bool,
    path: Option<String>,
    automatic: bool,
    archive: Option<history::Archive>,
    journal: Option<String>,
}
impl Run {
    fn dispatch(&mut self, args: &[String], id: &str) -> Result<Outcome> {
        let cmd = args[0].as_str();
        let start = match cmd {
            "run" => 1,
            "decide" if args.len() >= 2 => 2,
            _ => return Err("invalid_cli"),
        };
        let mut paths = vec![];
        let f = flags(&args[start..], cmd, &mut paths)?;
        if f.contains_key("no-telemetry") && f.contains_key("receipt-file") {
            return Err("invalid_cli");
        }
        let marker = f.get("once");
        let final_review = f.contains_key("final-review");
        self.journal = f.get("journal").cloned();
        if (self.journal.is_some() && marker.is_none()) || (final_review && self.journal.is_none())
        {
            return Err("invalid_cli");
        }
        self.path = f.get("receipt-file").cloned();
        let logging = !f.contains_key("no-telemetry")
            && env::var_os("AMP_TELEMETRY").as_deref() != Some(std::ffi::OsStr::new("0"));
        self.automatic = logging && self.path.is_none();
        if logging {
            self.archive = history::Archive::local();
        }
        let req = request(cmd, args, &f)?;
        let op = req.op();
        self.op = Some(op);
        let r = req.validate()?;
        let p = config::resolve(&f, op)?;
        self.profile = Some(p);
        let profile = self.profile.as_ref().unwrap();
        let files = attachments::load(&paths)?;
        self.request_metrics = Some(r.request().metrics(files.len())?);
        self.attachments = files.iter().map(|a| a.info.clone()).collect();
        let provider = match f.get("provider").map(String::as_str) {
            Some("advisor") => profile.route.as_ref().map(|route| route.provider),
            other => other,
        };
        if context::applies(provider, profile) {
            context::check(r.request())?;
        }
        let reviewed = f.get("review-sha256");
        if let Some(expected) = reviewed {
            if expected != &review::fingerprint(&r, profile, &files, provider)? {
                return Err("review_mismatch");
            }
            if provider == Some("codex") && !f.contains_key("model") {
                return Err("explicit_model_required");
            }
            if provider == Some("codex") && !review::codex_model_supported(&profile.model) {
                return Err("unsupported_codex_model");
            }
        }
        if provider == Some("ollama") && !f.contains_key("model") {
            return Err("explicit_local_model_required");
        }
        if matches!(
            provider,
            Some("openai-api" | "openrouter" | "openai-compatible" | "gemini-api")
        ) && !f.contains_key("model")
            && f.get("provider").is_none_or(|v| v != "advisor")
        {
            return Err("explicit_model_required");
        }
        if f.get("provider").is_some_and(|p| p == "advisor")
            && matches!(
                provider,
                Some("codex" | "openai-api" | "openrouter" | "openai-compatible")
            )
        {
            if env::var("AMP_AUTHORIZED_PROVIDER").ok().as_deref() != provider {
                return Err("billing_authorization_required");
            }
            if reviewed.is_none()
                || marker.is_none()
                || env::var("AMP_SOURCE_REVISION")
                    .unwrap_or_default()
                    .trim()
                    .is_empty()
            {
                return Err("revision_bound_review_required");
            }
        }
        if let Some(archive) = &mut self.archive {
            archive.capture(r.request());
        }
        let before_send = || match (marker, &self.journal) {
            (Some(path), Some(journal)) => task::begin(journal, path, id, final_review),
            (Some(path), None) => review::claim(path, id),
            _ => Ok(()),
        };
        let result = match provider {
            Some("fake") => {
                self.provider = Some("fake");
                let fake = provider::Fake(f.get("fixture").map_or("ok", String::as_str));
                provider::execute(fake, r, profile, &files, &mut self.stats, before_send)?
            }
            #[cfg(feature = "gemini-api")]
            Some("gemini-api") => {
                if f.contains_key("fixture") {
                    return Err("fixture_requires_fake");
                }
                self.provider = Some("gemini-api");
                let prepared = gemini_api::GeminiApi::prepare(&r, profile, &files)?;
                provider::execute(prepared, r, profile, &files, &mut self.stats, before_send)?
            }
            #[cfg(not(feature = "gemini-api"))]
            Some("gemini-api") => return Err("gemini_api_feature_disabled"),
            #[cfg(feature = "antigravity-cli")]
            Some("antigravity-cli") => {
                if f.contains_key("fixture") {
                    return Err("fixture_requires_fake");
                }
                self.provider = Some("antigravity-cli");
                let prepared = antigravity::Antigravity::prepare(&r, profile, &files)?;
                provider::execute(prepared, r, profile, &files, &mut self.stats, before_send)?
            }
            #[cfg(not(feature = "antigravity-cli"))]
            Some("antigravity-cli") => return Err("antigravity_feature_disabled"),
            #[cfg(feature = "codex")]
            Some("codex") => {
                if f.contains_key("fixture") {
                    return Err("fixture_requires_fake");
                }
                self.provider = Some("codex");
                let prepared = codex::Codex::prepare(&r, profile, &files)?;
                provider::execute(prepared, r, profile, &files, &mut self.stats, before_send)?
            }
            #[cfg(not(feature = "codex"))]
            Some("codex") => return Err("codex_feature_disabled"),
            #[cfg(feature = "openrouter")]
            Some("openrouter" | "openai-compatible") => {
                if f.contains_key("fixture") {
                    return Err("fixture_requires_fake");
                }
                let route = profile.route.as_ref().ok_or("missing_route")?;
                if Some(route.provider) != provider {
                    return Err("provider_mismatch");
                }
                self.provider = Some(route.provider);
                let prepared = openrouter::OpenRouter::prepare(&r, profile, &files)?;
                provider::execute(prepared, r, profile, &files, &mut self.stats, before_send)?
            }
            #[cfg(not(feature = "openrouter"))]
            Some("openrouter" | "openai-compatible") => return Err("openrouter_feature_disabled"),
            #[cfg(feature = "openai-api")]
            Some("openai-api") => {
                if f.contains_key("fixture") {
                    return Err("fixture_requires_fake");
                }
                self.provider = Some("openai-api");
                let prepared = openai_api::OpenAiApi::prepare(&r, profile, &files)?;
                provider::execute(prepared, r, profile, &files, &mut self.stats, before_send)?
            }
            #[cfg(not(feature = "openai-api"))]
            Some("openai-api") => return Err("openai_api_feature_disabled"),
            #[cfg(feature = "ollama")]
            Some("ollama") => {
                if f.contains_key("fixture") {
                    return Err("fixture_requires_fake");
                }
                self.provider = Some("ollama");
                let prepared = ollama::Ollama::prepare(&r, profile, &files)?;
                provider::execute(prepared, r, profile, &files, &mut self.stats, before_send)?
            }
            #[cfg(not(feature = "ollama"))]
            Some("ollama") => return Err("ollama_feature_disabled"),
            None => return Err("explicit_fake_required"),
            _ => return Err("unsupported_provider"),
        };
        self.called = true;
        if reviewed.is_some()
            && matches!(
                provider,
                Some(
                    "codex"
                        | "gemini-api"
                        | "ollama"
                        | "antigravity-cli"
                        | "openai-api"
                        | "openrouter"
                        | "openai-compatible"
                )
            )
            && matches!(result, Outcome::Completed { .. })
            && self.stats.model.as_deref() != Some(profile.model.as_str())
        {
            return Ok(Outcome::Incomplete {
                code: "served_model_mismatch",
            });
        }
        Ok(result)
    }
}
fn record_local(receipt: &Receipt, outcome: &Outcome) -> io::Result<()> {
    let home = env::home_dir()
        .filter(|p| p.is_absolute())
        .ok_or(io::ErrorKind::NotFound)?;
    let dir = home.join(".amp");
    let mut builder = std::fs::DirBuilder::new();
    #[cfg(unix)]
    {
        use std::os::unix::fs::DirBuilderExt;
        builder.mode(0o700);
    }
    builder.recursive(true).create(&dir)?;
    let code = match outcome {
        Outcome::Rejected { code }
        | Outcome::Incomplete { code }
        | Outcome::Failed { code }
        | Outcome::Uncertain { code } => Some(*code),
        _ => None,
    };
    let mut row = serde_json::to_value(receipt)?;
    row["recorded_at_ms"] = (SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map_err(io::Error::other)?
        .as_millis() as u64)
        .into();
    row["error_code"] = code.into();
    append(&dir.join("telemetry.jsonl"), &row)
}

fn append(path: &Path, receipt: &impl serde::Serialize) -> io::Result<()> {
    let mut data = serde_json::to_vec(receipt)?;
    data.push(b'\n');
    let mut options = OpenOptions::new();
    #[cfg(unix)]
    {
        use std::os::unix::fs::OpenOptionsExt;
        options.mode(0o600);
    }
    let mut f = options.read(true).create(true).append(true).open(path)?;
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
        let mut paths = vec![];
        let f = flags(&args[1..], "validate", &mut paths)?;
        let r = request("validate", args, &f)?.validate()?;
        let op = r.request().op();
        let profile = config::resolve(&f, op)?;
        if f.contains_key("review") {
            let provider = profile
                .route
                .as_ref()
                .map(|route| route.provider)
                .or_else(|| f.get("provider").map(String::as_str));
            if context::applies(provider, &profile) {
                context::check(r.request())?;
            }
        }
        let files = attachments::load(&paths)?;
        let mut result = json!({"schema_version":1,"valid":true,"operation":op});
        if f.contains_key("review") {
            result["model"] = json!(profile.model);
            result["effort"] = json!(profile.effort);
            if let Some(route) = &profile.route {
                result["provider"] = json!(route.provider);
                result["billing_source"] = json!(route.provider);
                result["provider_source"] = json!(route.source);
            }
            result["review_sha256"] = json!(review::fingerprint(
                &r,
                &profile,
                &files,
                profile
                    .route
                    .as_ref()
                    .map(|route| route.provider)
                    .or_else(|| f.get("provider").map(String::as_str))
            )?);
        }
        if !paths.is_empty() {
            result["attachments"] = json!(files.into_iter().map(|a| a.info).collect::<Vec<_>>());
        }
        return Ok(result);
    }
    if args.get(1).map(String::as_str) != Some("resolve") {
        return Err("invalid_cli");
    }
    let f = flags(&args[2..], "config", &mut vec![])?;
    let op = match f.get("operation").map(String::as_str).unwrap_or("ask") {
        "decide" => Operation::Decide,
        "ask" => Operation::Ask,
        "improve" => Operation::Improve,
        "prompt" => Operation::Prompt,
        _ => return Err("invalid_operation"),
    };
    let profile = config::resolve(&f, op)?;
    let mut result = json!(profile);
    if f.contains_key("tier")
        && let Some(route) = profile.route
    {
        result["provider"] = json!(route.provider);
        result["provider_source"] = json!(route.source);
        result["billing_source"] = json!(route.provider);
        let enabled = (route.provider == "gemini-api" && cfg!(feature = "gemini-api"))
            || (route.provider == "antigravity-cli" && cfg!(feature = "antigravity-cli"))
            || (route.provider == "codex" && cfg!(feature = "codex"))
            || (route.provider == "openai-api" && cfg!(feature = "openai-api"))
            || (matches!(route.provider, "openrouter" | "openai-compatible")
                && cfg!(feature = "openrouter"));
        result["provider_enabled"] = json!(enabled);
    }
    Ok(result)
}
fn run(args: Vec<String>) -> u8 {
    let Some(cmd) = args.first() else {
        println!(
            "amp {} | No provider selected. Inference is unavailable.",
            env!("CARGO_PKG_VERSION")
        );
        return 0;
    };
    if args.len() == 1 && cmd == "--version" {
        println!("amp {}", env!("CARGO_PKG_VERSION"));
        return 0;
    }
    if let Some(topic) = help::requested(&args) {
        return if io::stdout()
            .lock()
            .write_all(help::render(topic).as_bytes())
            .is_ok()
        {
            0
        } else {
            9
        };
    }
    if cmd == "swarm" {
        return swarm::run(&args[1..]);
    }
    if cmd == "task" {
        return task::run(&args[1..]);
    }
    if cmd == "verify" {
        return verification::run(&args[1..]);
    }
    if cmd == "guard" {
        return execution::recovery::run(&args[1..]);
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
    let id = format!(
        "{:016x}{:016x}",
        RandomState::new().hash_one(0),
        RandomState::new().hash_one(1)
    );
    let outcome = state
        .dispatch(&args, &id)
        .unwrap_or_else(|code| Outcome::Rejected { code });
    let (status, exit) = outcome.status();
    let receipt = Receipt {
        schema_version: 1,
        receipt_id: &id,
        binary_version: env!("CARGO_PKG_VERSION"),
        operation: state.op,
        provider: state.provider,
        synthetic: state.provider == Some("fake"),
        profile: state.profile.as_ref(),
        served_model: state.stats.model.as_deref(),
        attachments: &state.attachments,
        request_metrics: if state.called && state.provider != Some("fake") {
            state.request_metrics.take()
        } else {
            None
        },
        dispatch_count: u8::from(state.called),
        outcome: status,
        modality: "text",
        elapsed_ms: started.elapsed().as_millis() as u64,
        first_text_ms: state.stats.first_text_ms,
        input_tokens: state.stats.input_tokens,
        output_tokens: state.stats.output_tokens,
        reasoning_tokens: state.stats.reasoning_tokens,
        cached_tokens: state.stats.cached_tokens,
        estimated_usd: None,
        confirmed_usd: state.stats.confirmed_usd,
        subscription_units: None,
    };
    let journal_failed = state.called
        && state
            .journal
            .as_deref()
            .is_some_and(|path| task::finish(path, &receipt).is_err());
    if journal_failed {
        eprintln!("journal_write_failed");
    }
    let local_failed = state.automatic && record_local(&receipt, &outcome).is_err();
    if local_failed {
        eprintln!("telemetry_write_failed");
    }
    let failed = state
        .path
        .is_some_and(|path| append(Path::new(&path), &receipt).is_err());
    let response = Response {
        schema_version: 1,
        request_id: &id,
        receipt_id: &id,
        operation: state.op,
        outcome,
        receipt,
        receipt_write_failed: failed || local_failed || journal_failed,
    };
    if let Some(archive) = state.archive
        && archive.save(&response).is_err()
    {
        eprintln!("history_write_failed");
    }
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
    if failed || journal_failed {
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
