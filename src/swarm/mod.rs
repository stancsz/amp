mod domain;
mod registry;
mod storage;
mod views;

use serde_json::{Value, json};
use std::{
    io::{self, Read},
    path::Path,
};

pub(crate) const READS: &[&str] = &[
    "status",
    "org",
    "leases",
    "agents",
    "teams",
    "tasks",
    "inbox",
    "heartbeat",
    "attention",
    "report",
    "context",
    "history",
];
pub(crate) const WRITES: &[&str] = &[
    "init",
    "bind",
    "team",
    "agent",
    "task",
    "assign",
    "submit",
    "verify",
    "approve",
    "budget",
    "message",
    "delivery",
    "ack",
    "outage",
    "reconcile",
    "stop",
    "resume",
    "direction",
    "revoke",
    "grant",
    "spend",
    "block",
    "tick",
    "renew",
    "retire",
    "begin",
    "end",
];

fn arguments(arg: Option<&String>) -> Result<Value, String> {
    let bytes = match arg.map(String::as_str) {
        None => return Ok(json!({})),
        Some("-") => {
            let mut bytes = Vec::new();
            io::stdin()
                .take(1_048_577)
                .read_to_end(&mut bytes)
                .map_err(|_| "input_unavailable")?;
            bytes
        }
        Some(text) => text.as_bytes().to_vec(),
    };
    if bytes.len() > 1_048_576 {
        return Err("input_too_large".into());
    }
    let value: Value = serde_json::from_slice(&bytes).map_err(|_| "invalid_json")?;
    if !value.is_object() {
        return Err("invalid_object".into());
    }
    Ok(value)
}

fn execute(args: &[String]) -> Result<(Value, u64), String> {
    if !(2..=3).contains(&args.len()) {
        return Err("invalid_cli".into());
    }
    let verb = args[0].as_str();
    let input = arguments(args.get(2))?;
    let path = Path::new(&args[1]);
    if !path.is_dir() {
        return Err("project_not_found".into());
    }
    let journal = if verb == "attention" {
        storage::Journal::open_readonly(path)?
    } else {
        storage::Journal::open(path)?
    };
    let now = std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .map_err(|_| "clock_unavailable")?
        .as_secs();
    if verb == "history" {
        return Ok((journal.history(), journal.sequence()));
    }
    // The attention view needs only the authoritative journal.
    if verb == "attention" {
        return Ok((
            views::read(verb, journal.state(), &input, now)?,
            journal.sequence(),
        ));
    }
    let registry = registry::Registry::open(path)?;
    registry.sync(journal.state(), journal.sequence())?;
    if matches!(verb, "org" | "leases") {
        return Ok((registry.read(verb, now)?, journal.sequence()));
    }
    if READS.contains(&verb) {
        return Ok((
            views::read(verb, journal.state(), &input, now)?,
            journal.sequence(),
        ));
    }
    let mut journal = journal;
    let mut value = journal.append(verb, input, now)?;
    // The journal is authoritative. A failed projection update cannot undo
    // the append, so report the committed write and the repair warning.
    if let Err(error) = registry.sync(journal.state(), journal.sequence()) {
        value["registry_warning"] = json!(error);
    }
    Ok((value, journal.sequence()))
}

pub fn run(args: &[String]) -> u8 {
    let (result, code) = match execute(args) {
        Ok((value, sequence)) => (
            json!({"schema_version":1,"status":"ok","result":value,"sequence":sequence}),
            0,
        ),
        Err(error) => (
            json!({"schema_version":1,"status":"rejected","code":error}),
            4,
        ),
    };
    use std::io::Write;
    let mut out = io::stdout().lock();
    if serde_json::to_writer(&mut out, &result).is_err() || writeln!(out).is_err() {
        9
    } else {
        code
    }
}
