//! Rebuildable, project-local index of the immutable swarm journal.
use super::domain::State;
use rusqlite::{Connection, params};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::path::Path;

type Result<T> = std::result::Result<T, String>;
pub(super) const AGENT_LEASE_SECONDS: u64 = 1800;

pub(super) struct Registry(Connection);

impl Registry {
    pub(super) fn open(project: &Path) -> Result<Self> {
        let connection = Connection::open(project.join(".amp/swarm-registry.sqlite3"))
            .map_err(|_| "registry_unavailable")?;
        connection
            .busy_timeout(std::time::Duration::from_secs(10))
            .map_err(|_| "registry_unavailable")?;
        connection.execute_batch(
            "PRAGMA foreign_keys=ON;
             CREATE TABLE IF NOT EXISTS snapshot (id INTEGER PRIMARY KEY CHECK(id=1), digest TEXT NOT NULL, sequence INTEGER NOT NULL, project TEXT NOT NULL, orchestrator TEXT NOT NULL);
             CREATE TABLE IF NOT EXISTS teams (id TEXT PRIMARY KEY, lead TEXT NOT NULL, parent TEXT);
             CREATE TABLE IF NOT EXISTS agents (id TEXT PRIMARY KEY, role TEXT NOT NULL, team TEXT NOT NULL, host TEXT NOT NULL, thread TEXT NOT NULL, model TEXT NOT NULL, active INTEGER NOT NULL, last_seen INTEGER NOT NULL, UNIQUE(host,thread));
             CREATE TABLE IF NOT EXISTS messages (id TEXT PRIMARY KEY, sender TEXT NOT NULL, recipient TEXT NOT NULL, body TEXT NOT NULL, status TEXT NOT NULL, task TEXT, revision INTEGER);
             CREATE INDEX IF NOT EXISTS inbox ON messages(recipient,status);
             CREATE TABLE IF NOT EXISTS leases (run TEXT PRIMARY KEY, until_time INTEGER NOT NULL);"
        ).map_err(|_| "registry_unavailable")?;
        // Existing indexes predate nested teams. The journal remains authoritative.
        let has_parent = connection
            .prepare("SELECT name FROM pragma_table_info('teams') WHERE name='parent'")
            .and_then(|mut stmt| stmt.exists([]))
            .map_err(|_| "registry_unavailable")?;
        if !has_parent {
            connection
                .execute_batch("ALTER TABLE teams ADD COLUMN parent TEXT")
                .map_err(|_| "registry_unavailable")?;
        }
        Ok(Self(connection))
    }

    // The journal lock is held by the caller throughout synchronization.
    // A crash after a journal append is repaired on the next open.
    pub(super) fn sync(&self, state: &State, sequence: u64) -> Result<()> {
        let bytes = serde_json::to_vec(state).map_err(|_| "registry_unavailable")?;
        let digest = format!("{:x}", Sha256::digest(bytes));
        let existing: Option<String> = self
            .0
            .query_row("SELECT digest FROM snapshot WHERE id=1", [], |row| {
                row.get(0)
            })
            .optional()
            .map_err(|_| "registry_unavailable")?;
        if existing.as_deref() == Some(&digest) {
            return Ok(());
        }
        let tx = self
            .0
            .unchecked_transaction()
            .map_err(|_| "registry_unavailable")?;
        tx.execute_batch("DELETE FROM snapshot; DELETE FROM teams; DELETE FROM agents; DELETE FROM messages; DELETE FROM leases;")
            .map_err(|_| "registry_unavailable")?;
        tx.execute(
            "INSERT INTO snapshot VALUES (1,?1,?2,?3,?4)",
            params![digest, sequence, state.project, state.orchestrator],
        )
        .map_err(|_| "registry_unavailable")?;
        for (id, team) in &state.teams {
            tx.execute(
                "INSERT INTO teams (id,lead,parent) VALUES (?1,?2,?3)",
                params![id, team.lead, team.parent],
            )
            .map_err(|_| "registry_unavailable")?;
        }
        for (id, agent) in &state.agents {
            tx.execute(
                "INSERT INTO agents VALUES (?1,?2,?3,?4,?5,?6,?7,?8)",
                params![
                    id,
                    agent.role,
                    agent.team,
                    agent.host,
                    agent.thread,
                    agent.model,
                    agent.active,
                    agent.last_seen
                ],
            )
            .map_err(|_| "registry_unavailable")?;
        }
        for (id, message) in &state.messages {
            tx.execute(
                "INSERT INTO messages VALUES (?1,?2,?3,?4,?5,?6,?7)",
                params![
                    id,
                    message.from,
                    message.to,
                    message.body,
                    message.status,
                    message.task,
                    message.revision
                ],
            )
            .map_err(|_| "registry_unavailable")?;
        }
        if let Some(lease) = &state.lease {
            tx.execute(
                "INSERT INTO leases VALUES (?1,?2)",
                params![lease.run, lease.until],
            )
            .map_err(|_| "registry_unavailable")?;
        }
        tx.commit().map_err(|_| "registry_unavailable".into())
    }

    pub(super) fn read(&self, verb: &str, now: u64) -> Result<Value> {
        let (project, orchestrator): (String, String) = self
            .0
            .query_row(
                "SELECT project,orchestrator FROM snapshot WHERE id=1",
                [],
                |r| Ok((r.get(0)?, r.get(1)?)),
            )
            .map_err(|_| "registry_unavailable")?;
        if project.is_empty() {
            return Err("not_initialized".into());
        }
        if verb == "leases" {
            let lease: Option<(String, u64)> = self
                .0
                .query_row("SELECT run,until_time FROM leases", [], |r| {
                    Ok((r.get(0)?, r.get(1)?))
                })
                .optional()
                .map_err(|_| "registry_unavailable")?;
            let mut stmt = self
                .0
                .prepare("SELECT id,last_seen,active FROM agents WHERE id <> ?1 ORDER BY id")
                .map_err(|_| "registry_unavailable")?;
            let workers = stmt
                .query_map([&orchestrator], |r| {
                    let id: String = r.get(0)?;
                    let until = r.get::<_, u64>(1)?.saturating_add(AGENT_LEASE_SECONDS);
                    Ok((
                        id,
                        json!({"until":until,"active":r.get::<_,bool>(2)? && now < until}),
                    ))
                })
                .map_err(|_| "registry_unavailable")?
                .collect::<rusqlite::Result<serde_json::Map<String, Value>>>()
                .map_err(|_| "registry_unavailable")?;
            return Ok(json!({"project":project,"workers":workers,
                "management":lease.map(|(run,until)| json!({"run":run,"until":until,"active":now < until}))}));
        }
        let mut stmt = self
            .0
            .prepare(
                "SELECT id,role,team,host,thread,model,active,last_seen FROM agents ORDER BY id",
            )
            .map_err(|_| "registry_unavailable")?;
        let mut agents = stmt.query_map([], |r| Ok((r.get::<_,String>(0)?, json!({
            "role":r.get::<_,String>(1)?,"team":r.get::<_,String>(2)?,"host":r.get::<_,String>(3)?,
            "thread":r.get::<_,String>(4)?,"model":r.get::<_,String>(5)?,"active":r.get::<_,bool>(6)?,
            "last_seen":r.get::<_,u64>(7)?
        })))).map_err(|_| "registry_unavailable")?
            .collect::<rusqlite::Result<serde_json::Map<String,Value>>>().map_err(|_| "registry_unavailable")?;
        for (id, agent) in &mut agents {
            if id != &orchestrator {
                let until = agent["last_seen"]
                    .as_u64()
                    .unwrap_or_default()
                    .saturating_add(AGENT_LEASE_SECONDS);
                agent["lease_until"] = json!(until);
                agent["lease_active"] = json!(agent["active"] == true && now < until);
            }
        }
        let mut stmt = self
            .0
            .prepare("SELECT id,lead,parent FROM teams ORDER BY id")
            .map_err(|_| "registry_unavailable")?;
        let teams = stmt
            .query_map([], |r| {
                Ok((
                    r.get::<_, String>(0)?,
                    json!({"lead":r.get::<_,String>(1)?,"parent":r.get::<_,Option<String>>(2)?}),
                ))
            })
            .map_err(|_| "registry_unavailable")?
            .collect::<rusqlite::Result<serde_json::Map<String, Value>>>()
            .map_err(|_| "registry_unavailable")?;
        for (id, agent) in &mut agents {
            let team = agent["team"].as_str().unwrap_or_default();
            let lead = teams.get(team).and_then(|t| t["lead"].as_str());
            let manager = if id == &orchestrator {
                None
            } else if lead == Some(id.as_str()) {
                teams
                    .get(team)
                    .and_then(|t| t["parent"].as_str())
                    .and_then(|parent| teams.get(parent))
                    .and_then(|t| t["lead"].as_str())
                    .or(Some(orchestrator.as_str()))
            } else {
                lead
            };
            agent["manager"] = json!(manager);
        }
        Ok(json!({"project":project,"orchestrator":orchestrator,"teams":teams,"agents":agents}))
    }
}

use rusqlite::OptionalExtension;

#[cfg(test)]
mod tests {
    use super::super::storage::Journal;
    use super::*;

    #[test]
    fn isolated_registry_routes_and_expires_without_changing_history() {
        let root = std::env::temp_dir().join(format!(
            "amp-registry-{}",
            std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .unwrap()
                .as_nanos()
        ));
        let first = root.join("first");
        let second = root.join("second");
        // Upgrade the original two-column index on first open.
        std::fs::create_dir_all(first.join(".amp")).unwrap();
        Connection::open(first.join(".amp/swarm-registry.sqlite3"))
            .unwrap()
            .execute_batch("CREATE TABLE teams (id TEXT PRIMARY KEY, lead TEXT NOT NULL)")
            .unwrap();
        std::fs::create_dir_all(&first).unwrap();
        std::fs::create_dir_all(&second).unwrap();
        {
            let mut j = Journal::open(&first).unwrap();
            let append = |j: &mut Journal, op: &str, v| j.append(op, v, 10).unwrap();
            append(
                &mut j,
                "init",
                json!({"request_id":"init","project":"first","orchestrator":"boss",
                "grant":{"actions":["*"],"models":["luna"],"max_agents":3,"budget":10}}),
            );
            append(
                &mut j,
                "team",
                json!({"request_id":"team","actor":"boss","id":"eng","lead":"lead"}),
            );
            append(
                &mut j,
                "agent",
                json!({"request_id":"agent","actor":"boss","id":"lead","role":"Lead",
                "team":"eng","host":"codex","thread":"thread","model":"luna"}),
            );
            append(
                &mut j,
                "message",
                json!({"request_id":"msg","actor":"boss","id":"m","to":"lead","body":"Review"}),
            );
            append(
                &mut j,
                "begin",
                json!({"request_id":"begin","actor":"boss","run":"r"}),
            );
            let reg = Registry::open(&first).unwrap();
            reg.sync(j.state(), j.sequence()).unwrap();
            let seq = j.sequence();
            assert_eq!(reg.read("org", 10).unwrap()["teams"]["eng"]["lead"], "lead");
            assert_eq!(
                reg.read("leases", 909).unwrap()["management"]["active"],
                true
            );
            assert_eq!(
                reg.read("leases", 910).unwrap()["management"]["active"],
                false
            );
            let recipient: String = reg
                .0
                .query_row("SELECT recipient FROM messages WHERE id='m'", [], |r| {
                    r.get(0)
                })
                .unwrap();
            assert_eq!(recipient, "lead");
            assert_eq!(j.sequence(), seq);
            let mut other = Journal::open(&second).unwrap();
            other
                .append(
                    "init",
                    json!({"request_id":"init","project":"second","orchestrator":"boss",
                "grant":{"actions":["*"],"models":["luna"],"max_agents":3,"budget":10}}),
                    10,
                )
                .unwrap();
            let other_reg = Registry::open(&second).unwrap();
            other_reg.sync(other.state(), other.sequence()).unwrap();
            assert_eq!(other_reg.read("org", 10).unwrap()["project"], "second");
            assert!(
                other_reg.read("org", 10).unwrap()["teams"]
                    .as_object()
                    .unwrap()
                    .is_empty()
            );
        }
        std::fs::remove_dir_all(root).unwrap();
    }
}
