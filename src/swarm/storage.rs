use super::domain::State;
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::{
    collections::BTreeMap,
    fs::{self, File, OpenOptions},
    io::Write,
    path::{Path, PathBuf},
};

type Result<T> = std::result::Result<T, String>;

#[derive(Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Entry {
    version: u32,
    sequence: u64,
    timestamp: u64,
    previous: String,
    request_id: String,
    event: Value,
    checksum: String,
}

fn checksum(entry: &Entry) -> Result<String> {
    let bytes = serde_json::to_vec(&(
        entry.version,
        entry.sequence,
        entry.timestamp,
        &entry.previous,
        &entry.request_id,
        &entry.event,
    ))
    .map_err(|_| "serialization_failed")?;
    Ok(format!("{:x}", Sha256::digest(bytes)))
}

pub(super) struct Journal {
    _lock: File,
    directory: PathBuf,
    entries: Vec<Entry>,
    state: State,
    requests: BTreeMap<String, usize>,
}

impl Journal {
    pub(super) fn open(project: &Path) -> Result<Self> {
        let directory = project.join(".amp").join("swarm");
        fs::create_dir_all(&directory).map_err(|_| "journal_unavailable")?;
        let lock = OpenOptions::new()
            .read(true)
            .write(true)
            .create(true)
            .truncate(false)
            .open(directory.join("lock"))
            .map_err(|_| "journal_unavailable")?;
        lock.lock().map_err(|_| "journal_lock_failed")?;
        match OpenOptions::new()
            .write(true)
            .create_new(true)
            .open(directory.join(".gitignore"))
        {
            Ok(mut file) => file.write_all(b"*\n").map_err(|_| "journal_write_failed")?,
            Err(error) if error.kind() == std::io::ErrorKind::AlreadyExists => (),
            Err(_) => return Err("journal_unavailable".into()),
        }
        let mut journal = Self {
            _lock: lock,
            directory,
            entries: Vec::new(),
            state: State::default(),
            requests: BTreeMap::new(),
        };
        journal.replay()?;
        Ok(journal)
    }

    fn replay(&mut self) -> Result<()> {
        let mut files = Vec::new();
        for item in fs::read_dir(&self.directory).map_err(|_| "journal_unavailable")? {
            let item = item.map_err(|_| "journal_unavailable")?;
            let name = item
                .file_name()
                .into_string()
                .map_err(|_| "journal_corrupt")?;
            if name == "lock" || name == "pending" || name == ".gitignore" {
                continue;
            }
            if name.len() != 25
                || !name.ends_with(".json")
                || !name.as_bytes()[..20].iter().all(u8::is_ascii_digit)
            {
                return Err("journal_corrupt".into());
            }
            files.push((name, item.path()));
        }
        files.sort_by(|a, b| a.0.cmp(&b.0));
        for (name, path) in files {
            let sequence = self.entries.len() as u64 + 1;
            if name != format!("{sequence:020}.json") {
                return Err("journal_corrupt".into());
            }
            let bytes = fs::read(path).map_err(|_| "journal_unavailable")?;
            let entry: Entry = serde_json::from_slice(&bytes).map_err(|_| "journal_corrupt")?;
            let previous = self.entries.last().map_or("", |e| e.checksum.as_str());
            if !matches!(entry.version, 1 | 2)
                || entry.sequence != sequence
                || entry.previous != previous
                || entry.checksum != checksum(&entry)?
                || entry.request_id.trim().is_empty()
                || self.requests.contains_key(&entry.request_id)
            {
                return Err("journal_corrupt".into());
            }
            if entry.version == 1 {
                self.state.replay_v1(entry.event.clone(), entry.timestamp)
            } else {
                self.state.apply(entry.event.clone(), entry.timestamp)
            }
            .map_err(|_| "journal_corrupt")?;
            self.requests
                .insert(entry.request_id.clone(), self.entries.len());
            self.entries.push(entry);
        }
        let pending = self.directory.join("pending");
        if pending.exists() {
            fs::remove_file(pending).map_err(|_| "journal_unavailable")?;
        }
        Ok(())
    }

    pub(super) fn sequence(&self) -> u64 {
        self.entries.len() as u64
    }

    pub(super) fn state(&self) -> &State {
        &self.state
    }

    pub(super) fn history(&self) -> Value {
        json!(self.entries)
    }

    pub(super) fn append(&mut self, verb: &str, mut input: Value, now: u64) -> Result<Value> {
        let object = input.as_object_mut().ok_or("invalid_object")?;
        let request_id = object
            .remove("request_id")
            .and_then(|v| v.as_str().map(str::to_owned))
            .filter(|s| !s.trim().is_empty() && s.len() <= 200)
            .ok_or("invalid_request_id")?;
        let expected = object
            .remove("if_sequence")
            .map(|v| v.as_u64().ok_or("invalid_sequence"))
            .transpose()?;
        if object.contains_key("op") {
            return Err("unexpected_op".into());
        }
        object.insert("op".into(), json!(verb));
        if let Some(index) = self.requests.get(&request_id) {
            let entry = &self.entries[*index];
            if entry.event != input {
                return Err("request_id_conflict".into());
            }
            return Ok(json!({"sequence":entry.sequence,"request_id":request_id,"duplicate":true}));
        }
        if expected.is_some_and(|n| n != self.sequence()) {
            return Err("stale_sequence".into());
        }
        let sequence = self.sequence() + 1;
        let mut next = self.state.clone();
        next.apply(input.clone(), now)?;
        let mut entry = Entry {
            version: 2,
            sequence,
            timestamp: now,
            previous: self
                .entries
                .last()
                .map_or_else(String::new, |e| e.checksum.clone()),
            request_id: request_id.clone(),
            event: input,
            checksum: String::new(),
        };
        entry.checksum = checksum(&entry)?;
        let bytes = serde_json::to_vec(&entry).map_err(|_| "serialization_failed")?;
        let pending = self.directory.join("pending");
        let final_path = self.directory.join(format!("{sequence:020}.json"));
        let mut file = OpenOptions::new()
            .write(true)
            .create_new(true)
            .open(&pending)
            .map_err(|_| "journal_write_failed")?;
        file.write_all(&bytes)
            .and_then(|_| file.sync_all())
            .map_err(|_| "journal_write_failed")?;
        drop(file);
        fs::rename(&pending, &final_path).map_err(|_| "journal_write_failed")?;
        #[cfg(unix)]
        File::open(&self.directory)
            .and_then(|dir| dir.sync_all())
            .map_err(|_| "journal_write_failed")?;
        self.state = next;
        self.requests.insert(request_id.clone(), self.entries.len());
        self.entries.push(entry);
        Ok(json!({"sequence":sequence,"request_id":request_id,"duplicate":false}))
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::{
        sync::{Arc, Barrier},
        thread,
        time::{SystemTime, UNIX_EPOCH},
    };

    fn project() -> PathBuf {
        let unique = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .unwrap()
            .as_nanos();
        let path = std::env::temp_dir().join(format!("amp-swarm-{}-{unique}", std::process::id()));
        fs::create_dir(&path).unwrap();
        path
    }

    fn init() -> Value {
        json!({"request_id":"init","project":"test","orchestrator":"boss",
            "grant":{"actions":["*"],"models":["luna"],"max_agents":5,"budget":100,"expires":null}})
    }

    #[test]
    fn v1_replay_preserves_history_and_requires_fresh_approval() {
        let path = project();
        let mut entries;
        {
            let mut journal = Journal::open(&path).unwrap();
            journal.append("init", init(), 1).unwrap();
            for (op, value) in [
                (
                    "team",
                    json!({"request_id":"team","actor":"boss","id":"eng","lead":"lead"}),
                ),
                (
                    "agent",
                    json!({"request_id":"lead","actor":"boss","id":"lead","role":"Lead","team":"eng","host":"codex","thread":"lead","model":"luna"}),
                ),
                (
                    "agent",
                    json!({"request_id":"fix","actor":"boss","id":"fix","role":"Engineer","team":"eng","host":"codex","thread":"fix","model":"luna"}),
                ),
                (
                    "task",
                    json!({"request_id":"task","actor":"lead","id":"t","team":"eng","goal":"fix","scope":"component","checks":["test"],"deps":[],"budget":20}),
                ),
                (
                    "assign",
                    json!({"request_id":"assign","actor":"lead","task":"t","owner":"fix","revision":1}),
                ),
                (
                    "approve",
                    json!({"request_id":"approve","actor":"lead","id":"approval","action":"deploy","scope":"t","revision":1}),
                ),
                (
                    "spend",
                    json!({"request_id":"spend","actor":"fix","task":"t","revision":1,"amount":2}),
                ),
                (
                    "block",
                    json!({"request_id":"block","actor":"fix","task":"t","revision":1,"reason":"waiting"}),
                ),
            ] {
                journal.append(op, value, 1).unwrap();
            }
            entries = journal.entries.clone();
        }
        let dir = path.join(".amp/swarm");
        let mut previous = String::new();
        for entry in &mut entries {
            entry.version = 1;
            entry.previous = previous;
            if matches!(
                entry.event["op"].as_str(),
                Some("approve" | "spend" | "block")
            ) {
                entry.event.as_object_mut().unwrap().remove("revision");
            }
            entry.checksum = checksum(entry).unwrap();
            previous = entry.checksum.clone();
            fs::write(
                dir.join(format!("{:020}.json", entry.sequence)),
                serde_json::to_vec(entry).unwrap(),
            )
            .unwrap();
        }
        {
            let mut journal = Journal::open(&path).unwrap();
            assert_eq!(journal.state.tasks["t"].spent, 2);
            assert!(
                !journal
                    .state
                    .valid_approval(&journal.state.approvals["approval"], 1)
            );
            assert!(
                journal
                    .append(
                        "spend",
                        json!({"request_id":"bad","actor":"fix","task":"t","amount":1}),
                        1
                    )
                    .is_err()
            );
            journal.append("approve", json!({"request_id":"fresh","actor":"lead","id":"fresh","action":"deploy","scope":"t","revision":1}), 1).unwrap();
            assert_eq!(journal.entries.last().unwrap().version, 2);
        }
        let journal = Journal::open(&path).unwrap();
        assert!(
            journal
                .state
                .valid_approval(&journal.state.approvals["fresh"], 1)
        );
        assert!(
            !journal
                .state
                .valid_approval(&journal.state.approvals["approval"], 1)
        );
        drop(journal);
        fs::remove_dir_all(path).unwrap();
    }

    #[test]
    fn restart_dedup_recovery_and_corruption() {
        let path = project();
        {
            let mut journal = Journal::open(&path).unwrap();
            assert_eq!(journal.append("init", init(), 1).unwrap()["sequence"], 1);
        }
        let dir = path.join(".amp/swarm");
        fs::write(dir.join("pending"), b"incomplete").unwrap();
        {
            let mut journal = Journal::open(&path).unwrap();
            assert!(!dir.join("pending").exists());
            assert_eq!(
                journal.append("init", init(), 2).unwrap()["duplicate"],
                true
            );
            let mut conflict = init();
            conflict["project"] = json!("different");
            assert_eq!(
                journal.append("init", conflict, 2).unwrap_err(),
                "request_id_conflict"
            );
            assert_eq!(journal.sequence(), 1);
        }
        fs::write(dir.join("00000000000000000001.json"), b"{}").unwrap();
        assert!(matches!(Journal::open(&path), Err(e) if e == "journal_corrupt"));
        fs::remove_dir_all(path).unwrap();
    }

    #[test]
    fn concurrent_sequence_claims_are_serialized() {
        let path = project();
        {
            let mut journal = Journal::open(&path).unwrap();
            journal.append("init", init(), 1).unwrap();
            journal
                .append(
                    "team",
                    json!({"request_id":"team","actor":"boss","id":"eng","lead":"lead"}),
                    1,
                )
                .unwrap();
            for agent in ["lead", "a", "b"] {
                journal
                    .append(
                        "agent",
                        json!({"request_id":agent,"actor":"boss","id":agent,
                    "role":"Engineer","team":"eng","host":"local","thread":agent,"model":"luna"}),
                        1,
                    )
                    .unwrap();
            }
            journal.append("task", json!({"request_id":"task","actor":"boss","id":"fix",
                "team":"eng","goal":"Fix","scope":"component","checks":["passes"],"deps":[],"budget":10}), 1).unwrap();
        }
        let barrier = Arc::new(Barrier::new(2));
        let mut workers = Vec::new();
        for id in 0..2 {
            let path = path.clone();
            let barrier = barrier.clone();
            workers.push(thread::spawn(move || {
                barrier.wait();
                let mut journal = Journal::open(&path).unwrap();
                journal.append(
                    "assign",
                    json!({"request_id":format!("claim-{id}"),
                    "actor":"boss","task":"fix","owner":if id == 0 { "a" } else { "b" },
                    "revision":1,"if_sequence":6}),
                    2,
                )
            }));
        }
        let results: Vec<_> = workers.into_iter().map(|w| w.join().unwrap()).collect();
        assert_eq!(results.iter().filter(|r| r.is_ok()).count(), 1);
        assert_eq!(
            results
                .iter()
                .filter(|r| matches!(r, Err(e) if e == "stale_sequence"))
                .count(),
            1
        );
        assert_eq!(Journal::open(&path).unwrap().sequence(), 7);
        fs::remove_dir_all(path).unwrap();
    }
}
