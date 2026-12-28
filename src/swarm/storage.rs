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

#[cfg(test)]
mod compatibility_tests {
    use super::*;

    #[test]
    fn legacy_receipts_replay_without_observations() {
        let mut state = State::default();
        for event in [
            json!({"op":"init","project":"p","orchestrator":"boss",
                "grant":{"actions":["*"],"models":["luna"],"max_agents":3,"budget":10}}),
            json!({"op":"team","actor":"boss","id":"eng","lead":"lead"}),
            json!({"op":"agent","actor":"boss","id":"lead","role":"lead","team":"eng",
                "host":"local","thread":"lead","model":"luna"}),
            json!({"op":"message","actor":"boss","id":"m","to":"lead","body":"Review"}),
            json!({"op":"delivery","actor":"boss","id":"m","status":"sent"}),
            json!({"op":"ack","actor":"lead","id":"m"}),
        ] {
            state.apply(event, 10).unwrap();
        }
        assert_eq!(state.messages["m"].status, "acknowledged");
        assert!(state.messages["m"].ack_observation.is_none());
    }

    #[test]
    fn version_two_checksum_uses_the_same_entry_tuple() {
        let mut entry = Entry {
            version: 2,
            sequence: 1,
            timestamp: 10,
            previous: String::new(),
            request_id: "legacy".into(),
            event: json!({"op":"init","project":"p","orchestrator":"o",
                "grant":{"actions":["*"],"models":["luna-medium"],"max_agents":2,"budget":10}}),
            checksum: String::new(),
        };
        entry.checksum = checksum(&entry).unwrap();
        let mut state = State::default();
        state.apply(entry.event.clone(), entry.timestamp).unwrap();
        assert_eq!(state.project, "p");
        let original = entry.checksum.clone();
        entry.event["project"] = json!("changed");
        assert_ne!(checksum(&entry).unwrap(), original);
    }

    #[test]
    fn replay_legacy_revisioned_budget_and_approval_events() {
        let root = std::env::temp_dir().join(format!(
            "amp-legacy-replay-{}",
            std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .unwrap()
                .as_nanos()
        ));
        let directory = root.join(".amp/swarm");
        fs::create_dir_all(&directory).unwrap();
        let events = [
            json!({"op":"init","project":"p","orchestrator":"o","grant":{"actions":["*"],"models":["m"],"max_agents":3,"budget":10}}),
            json!({"op":"team","actor":"o","id":"eng","lead":"lead"}),
            json!({"op":"agent","actor":"o","id":"lead","role":"Lead","team":"eng","host":"local","thread":"lead","model":"m"}),
            json!({"op":"agent","actor":"o","id":"worker","role":"Worker","team":"eng","host":"local","thread":"worker","model":"m"}),
            json!({"op":"task","actor":"lead","id":"t","team":"eng","goal":"fix","scope":"fix","checks":["check"],"deps":[],"budget":3}),
            json!({"op":"assign","actor":"lead","task":"t","owner":"worker","revision":1}),
            json!({"op":"budget","actor":"lead","task":"t","revision":1,"budget":4}),
            json!({"op":"approve","actor":"lead","scope":"t","revision":1,"id":"a","action":"edit"}),
            json!({"op":"spend","actor":"worker","task":"t","revision":1,"amount":1}),
            json!({"op":"block","actor":"worker","task":"t","revision":1,"reason":"input"}),
        ];
        let mut previous = String::new();
        for (index, event) in events.into_iter().enumerate() {
            let sequence = index as u64 + 1;
            let mut entry = Entry {
                version: 1,
                sequence,
                timestamp: 10,
                previous,
                request_id: format!("legacy-{sequence}"),
                event,
                checksum: String::new(),
            };
            entry.checksum = checksum(&entry).unwrap();
            previous = entry.checksum.clone();
            fs::write(
                directory.join(format!("{sequence:020}.json")),
                serde_json::to_vec(&entry).unwrap(),
            )
            .unwrap();
        }
        let journal = Journal::open(&root).unwrap();
        assert_eq!(journal.sequence(), 10);
        assert_eq!(journal.state().tasks["t"].spent, 1);
        assert_eq!(journal.state().tasks["t"].budget, 4);
        drop(journal);
        fs::remove_dir_all(root).unwrap();
    }

    #[test]
    fn replay_preserves_version() {
        let root = std::env::temp_dir().join(format!(
            "amp-compat-{}",
            std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .unwrap()
                .as_nanos()
        ));
        for version in [1, 2, 99] {
            let project = root.join(version.to_string());
            let directory = project.join(".amp/swarm");
            fs::create_dir_all(&directory).unwrap();
            let mut entry = Entry {
                version,
                sequence: 1,
                timestamp: 10,
                previous: String::new(),
                request_id: "legacy".into(),
                event: json!({"op":"init","project":"p","orchestrator":"o",
                    "grant":{"actions":["*"],"models":["luna-medium"],"max_agents":2,"budget":10}}),
                checksum: String::new(),
            };
            entry.checksum = checksum(&entry).unwrap();
            fs::write(
                directory.join("00000000000000000001.json"),
                serde_json::to_vec(&entry).unwrap(),
            )
            .unwrap();
            if version == 99 {
                assert!(Journal::open(&project).is_err());
                continue;
            }
            let mut journal = Journal::open(&project).unwrap();
            journal
                .append("tick", json!({"request_id":"tick","actor":"o"}), 11)
                .unwrap();
            drop(journal);
            let second: Entry = serde_json::from_slice(
                &fs::read(directory.join("00000000000000000002.json")).unwrap(),
            )
            .unwrap();
            assert_eq!(second.version, version);
            assert!(Journal::open(&project).is_ok());
        }
        fs::remove_dir_all(root).unwrap();
    }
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
        journal.replay(true)?;
        Ok(journal)
    }

    pub(super) fn open_readonly(project: &Path) -> Result<Self> {
        let directory = project.join(".amp").join("swarm");
        let lock = OpenOptions::new()
            .read(true)
            .open(directory.join("lock"))
            .map_err(|_| "journal_unavailable")?;
        lock.lock_shared().map_err(|_| "journal_lock_failed")?;
        let mut journal = Self {
            _lock: lock,
            directory,
            entries: Vec::new(),
            state: State::default(),
            requests: BTreeMap::new(),
        };
        journal.replay(false)?;
        Ok(journal)
    }

    fn replay(&mut self, recover: bool) -> Result<()> {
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
            self.state
                .apply(entry.event.clone(), entry.timestamp)
                .map_err(|_| "journal_corrupt")?;
            self.requests
                .insert(entry.request_id.clone(), self.entries.len());
            self.entries.push(entry);
        }
        let pending = self.directory.join("pending");
        if recover && pending.exists() {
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
        // Historical entries replay with their original rules. Fence new
        // orchestrator writes even after expiry until a fresh run takes over.
        if !matches!(verb, "begin" | "end")
            && input.get("actor").and_then(Value::as_str) == Some(&self.state.orchestrator)
            && let Some(lease) = &self.state.lease
            && lease.until <= now
        {
            return Err("stale management run".into());
        }
        if let Some(actor) = input.get("actor").and_then(Value::as_str)
            && actor != self.state.orchestrator
            && let Some(agent) = self.state.agents.get(actor)
            && now
                >= agent
                    .last_seen
                    .saturating_add(super::registry::AGENT_LEASE_SECONDS)
        {
            return Err("expired agent lease".into());
        }
        let sequence = self.sequence() + 1;
        let mut next = self.state.clone();
        next.apply_new(input.clone(), now)?;
        let mut entry = Entry {
            version: self.entries.last().map_or(1, |entry| entry.version),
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
    fn expired_management_runs_are_fenced_at_write_time() {
        let path = project();
        {
            let mut j = Journal::open(&path).unwrap();
            j.append("init", init(), 10).unwrap();
            j.append(
                "begin",
                json!({"request_id":"begin-a","actor":"boss","run":"a"}),
                11,
            )
            .unwrap();
            j.append(
                "tick",
                json!({"request_id":"tick-a","actor":"boss","run":"a"}),
                910,
            )
            .unwrap();
            for token in [None, Some("a")] {
                let mut event = json!({"request_id":"expired","actor":"boss"});
                if let Some(token) = token {
                    event["run"] = json!(token);
                }
                assert_eq!(
                    j.append("tick", event, 911).unwrap_err(),
                    "stale management run"
                );
            }
            j.append(
                "begin",
                json!({"request_id":"begin-b","actor":"boss","run":"b"}),
                911,
            )
            .unwrap();
            assert_eq!(
                j.append(
                    "tick",
                    json!({"request_id":"old","actor":"boss","run":"a"}),
                    911
                )
                .unwrap_err(),
                "stale management run"
            );
            j.append(
                "tick",
                json!({"request_id":"new","actor":"boss","run":"b"}),
                911,
            )
            .unwrap();
        }
        assert!(Journal::open(&path).is_ok());
        fs::remove_dir_all(path).unwrap();
    }

    #[test]
    fn worker_lease_requires_manager_after_expiry() {
        let path = project();
        {
            let mut j = Journal::open(&path).unwrap();
            j.append("init", init(), 10).unwrap();
            j.append(
                "team",
                json!({"request_id":"team","actor":"boss","id":"eng","lead":"lead"}),
                10,
            )
            .unwrap();
            for id in ["lead", "worker"] {
                j.append(
                    "agent",
                    json!({"request_id":id,"actor":"boss","id":id,"role":id,
                    "team":"eng","host":"local","thread":id,"model":"luna"}),
                    10,
                )
                .unwrap();
            }
            j.append(
                "message",
                json!({"request_id":"msg","actor":"worker","id":"m","to":"lead","body":"Review"}),
                11,
            )
            .unwrap();
            j.append(
                "delivery",
                json!({"request_id":"sent","actor":"worker","id":"m","status":"sent",
                    "observation":{"message_id":"m","recipient":"lead","body":"Review","host":"local","thread":"lead","turn":"turn-m"}}),
                11,
            )
            .unwrap();
            j.append(
                "ack",
                json!({"request_id":"ack","actor":"lead","id":"m",
                    "observation":{"message_id":"m","recipient":"lead","body":"Review","host":"local","thread":"lead","turn":"turn-m"},
                    "acknowledgment":"fixture ack"}),
                11,
            )
            .unwrap();
            j.append("tick", json!({"request_id":"live","actor":"worker"}), 1809)
                .unwrap();
            assert_eq!(
                j.append("tick", json!({"request_id":"expired","actor":"lead"}), 1810)
                    .unwrap_err(),
                "expired agent lease"
            );
            assert_eq!(
                j.append(
                    "tick",
                    json!({"request_id":"expired-worker","actor":"worker"}),
                    3609
                )
                .unwrap_err(),
                "expired agent lease"
            );
            j.append(
                "renew",
                json!({"request_id":"renew","actor":"boss","agent":"worker"}),
                3609,
            )
            .unwrap();
            j.append(
                "tick",
                json!({"request_id":"resumed","actor":"worker"}),
                3610,
            )
            .unwrap();
        }
        assert!(Journal::open(&path).is_ok());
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

#[cfg(test)]
mod expired_grant_tests {
    use super::super::views;
    use super::*;

    #[test]
    fn expired_grant_keeps_reads_but_fences_work_until_user_grants_again() {
        let path = std::env::temp_dir().join(format!(
            "amp-expiry-{}-{}",
            std::process::id(),
            std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .unwrap()
                .as_nanos()
        ));
        fs::create_dir(&path).unwrap();
        {
            let mut j = Journal::open(&path).unwrap();
            j.append("init", json!({"request_id":"init","project":"p","orchestrator":"o",
                "grant":{"actions":["*"],"models":["luna"],"max_agents":3,"budget":10,"expires":100}}), 10).unwrap();
            j.append(
                "team",
                json!({"request_id":"team","actor":"o","id":"eng","lead":"lead"}),
                11,
            )
            .unwrap();
            for id in ["lead", "worker"] {
                j.append(
                    "agent",
                    json!({"request_id":id,"actor":"o","id":id,"role":id,
                    "team":"eng","host":"local","thread":id,"model":"luna"}),
                    11,
                )
                .unwrap();
            }
            j.append(
                "task",
                json!({"request_id":"task","actor":"lead","id":"t","team":"eng",
                "goal":"fix","scope":"fix","checks":["test"],"deps":[],"budget":1}),
                12,
            )
            .unwrap();
            j.append(
                "assign",
                json!({"request_id":"assign","actor":"lead","task":"t",
                "owner":"worker","revision":1}),
                12,
            )
            .unwrap();
            j.append(
                "begin",
                json!({"request_id":"begin","actor":"o","run":"old"}),
                13,
            )
            .unwrap();
            let seq = j.sequence();
            for (now, authorized) in [(99, true), (100, false), (101, false)] {
                let status = views::read("status", j.state(), &json!({}), now).unwrap();
                let beat =
                    views::read("heartbeat", j.state(), &json!({"last_check":13}), now).unwrap();
                assert_eq!(status["authorized"], authorized);
                assert_eq!(beat["authorized"], authorized);
                if !authorized {
                    assert_eq!(beat["due"], false);
                }
                assert_eq!(j.sequence(), seq);
            }
            assert_eq!(
                j.append("tick", json!({"request_id":"tick","actor":"worker"}), 100)
                    .unwrap_err(),
                "grant unavailable"
            );
            assert_eq!(
                j.append(
                    "renew",
                    json!({"request_id":"renew","actor":"lead","agent":"worker"}),
                    100
                )
                .unwrap_err(),
                "grant unavailable"
            );
            assert_eq!(j.sequence(), seq);
            let grant = json!({"actions":["*"],"models":["luna"],"max_agents":3,"budget":10,"expires":3000});
            assert_eq!(
                j.append(
                    "grant",
                    json!({"request_id":"bad-grant","actor":"worker","grant":grant}),
                    100
                )
                .unwrap_err(),
                "user direction required"
            );
            j.append(
                "grant",
                json!({"request_id":"user-grant","actor":"user","grant":grant}),
                101,
            )
            .unwrap();
            let status = views::read("status", j.state(), &json!({}), 101).unwrap();
            assert_eq!(status["authorized"], true);
            assert!(status["lease"].is_null());
            assert_eq!(
                j.append(
                    "tick",
                    json!({"request_id":"old-run","actor":"o","run":"old"}),
                    101
                )
                .unwrap_err(),
                "stale management run"
            );
            j.append(
                "begin",
                json!({"request_id":"new-run","actor":"o","run":"new"}),
                101,
            )
            .unwrap();
            j.append(
                "stop",
                json!({"request_id":"stop","actor":"user","task":"t"}),
                102,
            )
            .unwrap();
            assert_eq!(
                views::read("status", j.state(), &json!({}), 102).unwrap()["stopped"],
                json!(["t"])
            );
            j.append("revoke", json!({"request_id":"revoke","actor":"user"}), 103)
                .unwrap();
            let seq = j.sequence();
            assert_eq!(
                views::read("status", j.state(), &json!({}), 103).unwrap()["authorized"],
                false
            );
            assert_eq!(
                views::read("heartbeat", j.state(), &json!({}), 103).unwrap()["due"],
                false
            );
            assert_eq!(
                j.append(
                    "tick",
                    json!({"request_id":"revoked","actor":"worker"}),
                    103
                )
                .unwrap_err(),
                "grant unavailable"
            );
            assert_eq!(j.sequence(), seq);
        }
        fs::remove_dir_all(path).unwrap();
    }
}
