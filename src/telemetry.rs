//! Project-scoped observations. A learning is the latest supported advice for a topic.
use crate::{config::Result, read_input};
use serde::Deserialize;
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::{env, fs, path::PathBuf};

mod sqlite;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Observation {
    topic: String,
    outcome: String,
    evidence: String,
    #[serde(default)]
    learning: String,
}

fn valid_topic(s: &str) -> bool {
    (1..=64).contains(&s.len())
        && s.bytes()
            .all(|b| b.is_ascii_lowercase() || b.is_ascii_digit() || b == b'-')
}

fn project() -> Result<String> {
    let cwd = env::current_dir()
        .and_then(fs::canonicalize)
        .map_err(|_| "project_unavailable")?;
    let root = cwd
        .ancestors()
        .find(|p| p.join(".git").exists())
        .unwrap_or(&cwd);
    Ok(format!(
        "{:x}",
        Sha256::digest(root.as_os_str().as_encoded_bytes())
    ))
}

fn location() -> Result<PathBuf> {
    let dir = env::var_os("AMP_TELEMETRY_DIR")
        .map(PathBuf::from)
        .or_else(|| env::home_dir().map(|p| p.join(".amp")))
        .filter(|p| p.is_absolute())
        .ok_or("telemetry_home_unavailable")?;
    let mut builder = fs::DirBuilder::new();
    #[cfg(unix)]
    {
        use std::os::unix::fs::DirBuilderExt;
        builder.mode(0o700);
    }
    builder
        .recursive(true)
        .create(&dir)
        .map_err(|_| "telemetry_home_unavailable")?;
    let path = dir.join("telemetry.sqlite3");
    #[cfg(unix)]
    {
        use std::os::unix::fs::OpenOptionsExt;
        match fs::OpenOptions::new()
            .create_new(true)
            .write(true)
            .mode(0o600)
            .open(&path)
        {
            Ok(_) => (),
            Err(e) if e.kind() == std::io::ErrorKind::AlreadyExists => (),
            Err(_) => return Err("telemetry_unavailable"),
        }
    }
    Ok(path)
}

pub fn run(args: &[String]) -> Result<Value> {
    if env::var("AMP_TELEMETRY").as_deref() == Ok("off") {
        return Err("telemetry_disabled");
    }
    let args = args.iter().map(String::as_str).collect::<Vec<_>>();
    let project = project()?;
    let open = || -> Result<sqlite::Database> {
        let db = sqlite::Database::open(&location()?)?;
        db.query(
            c"CREATE TABLE IF NOT EXISTS observations(
            id INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT NOT NULL, topic TEXT NOT NULL,
            outcome TEXT NOT NULL, evidence TEXT NOT NULL, learning TEXT NOT NULL,
            recorded TEXT DEFAULT CURRENT_TIMESTAMP)",
            &[],
        )?;
        db.query(
            c"CREATE INDEX IF NOT EXISTS by_topic ON observations(project,topic,id)",
            &[],
        )?;
        Ok(db)
    };
    match args.as_slice() {
        ["telemetry", "record", "-"] => {
            let o: Observation = serde_json::from_slice(&read_input("-", 8192)?)
                .map_err(|_| "invalid_observation")?;
            if !valid_topic(&o.topic)
                || !matches!(o.outcome.as_str(), "success" | "failure" | "inconclusive")
                || o.evidence.trim().is_empty()
                || o.evidence.len() > 1024
                || o.learning.len() > 512
                || o.learning.trim() != o.learning
                || (o.outcome == "inconclusive" && !o.learning.is_empty())
                || o.evidence
                    .chars()
                    .chain(o.learning.chars())
                    .any(char::is_control)
            {
                return Err("invalid_observation");
            }
            let db = open()?;
            db.query(c"INSERT INTO observations(project,topic,outcome,evidence,learning) VALUES(?,?,?,?,?)",
                &[&project,&o.topic,&o.outcome,&o.evidence,&o.learning])?;
            Ok(json!({"recorded":db.last_id()}))
        }
        ["telemetry", "forget", id] if id.parse::<i64>().is_ok_and(|v| v > 0) => {
            let db = open()?;
            db.query(
                c"DELETE FROM observations WHERE project=? AND id=?",
                &[&project, id],
            )?;
            Ok(json!({"removed":db.changes()}))
        }
        ["learnings"]
        | ["learnings", _]
        | ["telemetry", "history"]
        | ["telemetry", "history", _] => {
            let learn = args[0] == "learnings";
            let topic = args.get(if learn { 1 } else { 2 }).copied().unwrap_or("");
            if !topic.is_empty() && !valid_topic(topic) {
                return Err("invalid_topic");
            }
            let sql = if learn {
                c"SELECT id,topic,outcome,evidence,learning,recorded FROM observations
                   WHERE id IN (SELECT max(id) FROM observations WHERE project=?1 AND (?2='' OR topic=?2)
                   GROUP BY topic) AND learning<>'' ORDER BY id DESC LIMIT 20"
            } else {
                c"SELECT id,topic,outcome,evidence,learning,recorded FROM observations
                   WHERE project=?1 AND (?2='' OR topic=?2) ORDER BY id DESC LIMIT 20"
            };
            let rows = open()?.query(sql, &[&project, topic])?;
            Ok(Value::Array(
                rows.into_iter()
                    .map(|r| {
                        json!({"id":r[0],"topic":r[1],"outcome":r[2],
                "evidence":r[3],"learning":r[4],"utc":r[5]})
                    })
                    .collect(),
            ))
        }
        _ => Err("invalid_cli"),
    }
}
