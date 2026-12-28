use super::domain::{State, Status};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::collections::BTreeMap;

fn field<'a>(args: &'a Value, key: &str) -> Result<&'a str, String> {
    args[key]
        .as_str()
        .filter(|v| !v.is_empty())
        .ok_or_else(|| format!("missing_{key}"))
}

pub(super) fn read(verb: &str, s: &State, args: &Value, now: u64) -> Result<Value, String> {
    if s.project.is_empty() {
        return Err("not_initialized".into());
    }
    let authorized = !s.revoked && s.grant.expires.is_none_or(|expiry| now < expiry);
    match verb {
        "agents" => return Ok(json!(s.agents)),
        "teams" => return Ok(json!(s.teams)),
        "tasks" => return Ok(json!(s.tasks)),
        "context" | "inbox" => {
            let actor = field(args, "actor")?;
            if !s.agents.contains_key(actor) && s.orchestrator != actor {
                return Err("unknown_agent".into());
            }
            if verb == "inbox" {
                let messages: BTreeMap<_, _> = s
                    .messages
                    .iter()
                    .filter(|(_, m)| m.to == actor && m.status != "acknowledged")
                    .collect();
                return Ok(json!(messages));
            }
            let id = field(args, "task")?;
            let task = s.tasks.get(id).ok_or("unknown_task")?;
            let mut deps = BTreeMap::new();
            for key in &task.deps {
                let dep = s.tasks.get(key).ok_or("unknown_dependency")?;
                deps.insert(
                    key,
                    json!({"owner":dep.owner,"status":dep.status,"revision":dep.revision,
                    "evidence":dep.evidence,"verification":dep.verification}),
                );
            }
            return Ok(
                json!({"project":s.project,"actor":actor,"orchestrator":s.orchestrator,
                "team":s.teams.get(&task.team),"id":id,"task":task,"dependencies":deps,
                "grant":s.grant,"authorized":authorized,"online":s.online}),
            );
        }
        _ => {}
    }
    let approvals: BTreeMap<_, _> = s
        .approvals
        .iter()
        .filter(|(_, approval)| s.valid_approval(approval, now))
        .collect();
    let mut verified = BTreeMap::new();
    let mut blockers = BTreeMap::new();
    let mut review = vec![];
    let mut stopped = vec![];
    let mut active = 0;
    for (id, t) in &s.tasks {
        match t.status {
            Status::Verified => {
                verified.insert(id,json!({"revision":t.revision,"goal":t.goal,"checks":t.checks,"evidence":t.evidence,"verification":t.verification}));
                continue;
            }
            Status::Stopped => {
                stopped.push(id);
                continue;
            }
            Status::Blocked => {
                blockers.insert(id, &t.blocker);
            }
            Status::Submitted => review.push(id),
            _ => {}
        }
        active += 1;
    }
    let pending: Vec<_> = s
        .messages
        .iter()
        .filter(|(_, m)| m.status != "acknowledged")
        .map(|(id, _)| id)
        .collect();
    let missing_handoffs: Vec<_> = s
        .tasks
        .iter()
        .filter(|(id, t)| {
            t.status == Status::Verified
                && s.result_handoff(id, t)
                    .is_none_or(|(_, m)| m.status != "acknowledged")
        })
        .map(|(id, _)| id)
        .collect();
    let messages: BTreeMap<_, _> = s.messages.iter().map(|(id, m)|
        (id, json!({"from":m.from,"to":m.to,"status":m.status,"task":m.task,"revision":m.revision})))
        .collect();
    match verb {
        "status" => Ok(json!({"project":s.project,"orchestrator":s.orchestrator,
            "online":s.online,"grant":s.grant,"grant_revision":s.grant_revision,"authorized":authorized,
            "active_agents":s.agents.values().filter(|a|a.active).count(), "spent":s.spent,"lease":s.lease,"active_tasks":active,"verified":verified.len(),"blocked":blockers,
            "stopped":stopped,"review":review,"pending":pending,"missing_handoffs":missing_handoffs,"approvals":approvals})),
        "heartbeat" => {
            let last = args
                .get("last_check")
                .map(|v| v.as_u64().filter(|t| *t <= now).ok_or("invalid_last_check"))
                .transpose()?;
            let interval = if active > 0 || !pending.is_empty() || !missing_handoffs.is_empty() {
                300
            } else {
                3600
            };
            let immediate = !missing_handoffs.is_empty()
                || s.tasks
                    .values()
                    .any(|t| t.status == Status::Blocked && last.is_none_or(|l| t.updated_at > l));
            let due_at = if immediate {
                now
            } else {
                last.map_or(now, |l| l.saturating_add(interval))
            };
            let stale: Vec<_> = s
                .tasks
                .iter()
                .filter(|(_, t)| {
                    t.status == Status::Assigned && now.saturating_sub(t.updated_at) >= 600
                })
                .map(|(id, _)| id)
                .collect();
            Ok(
                json!({"due":authorized && due_at<=now,"authorized":authorized,"online":s.online,
                "due_at":due_at,"interval_seconds":interval,"blocked":blockers,"review":review,"pending":pending,"missing_handoffs":missing_handoffs,"check_progress":stale}),
            )
        }
        "report" => {
            let summary = json!({"project":s.project,"verified":verified,"blocked":blockers,"stopped":stopped,
                "complete":!s.tasks.is_empty() && s.tasks.len()==verified.len() && missing_handoffs.is_empty() && pending.is_empty(),
                "missing_handoffs":missing_handoffs,"pending":pending,"messages":messages,"authorized":authorized,"online":s.online});
            let fingerprint = format!("{:x}", Sha256::digest(summary.to_string().as_bytes()));
            let changed = match args.get("since") {
                Some(v) => v.as_str().ok_or("invalid_since")? != fingerprint,
                None => {
                    !verified.is_empty()
                        || !messages.is_empty()
                        || !missing_handoffs.is_empty()
                        || !blockers.is_empty()
                        || !stopped.is_empty()
                        || !authorized
                        || !s.online
                }
            };
            Ok(
                json!({"fingerprint":fingerprint,"changed":changed,"summary":changed.then_some(summary)}),
            )
        }
        _ => Err("unknown_view".into()),
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn adaptive_checks_respect_new_blockers_and_expiry() {
        let mut s = State::default();
        s.apply(json!({"op":"init","project":"p","orchestrator":"o",
            "grant":{"actions":["*"],"models":["luna-medium"],"max_agents":2,"budget":10,"expires":5000}}),1).unwrap();
        let beat = |s: &State, last: u64, now: u64| {
            read("heartbeat", s, &json!({"last_check":last}), now).unwrap()
        };
        assert_eq!(beat(&s, 1, 3600)["due"], false);
        assert_eq!(beat(&s, 1, 3601)["due"], true);
        for event in [
            json!({"op":"team","actor":"o","id":"a","lead":"l"}),
            json!({"op":"agent","actor":"o","id":"l","team":"a","role":"Lead","model":"luna-medium","thread":"t","host":"codex"}),
            json!({"op":"task","actor":"l","id":"fix","team":"a","goal":"fix","scope":"checkout","checks":["retry"],"deps":[],"budget":5}),
            json!({"op":"assign","actor":"l","task":"fix","owner":"l","revision":1}),
        ] {
            s.apply(event, 2).unwrap();
        }
        assert_eq!(beat(&s, 2, 301)["due"], false);
        assert_eq!(beat(&s, 2, 302)["due"], true);
        s.apply(
            json!({"op":"block","actor":"l","task":"fix","revision":1,"reason":"missing fixture"}),
            3,
        )
        .unwrap();
        assert_eq!(beat(&s, 2, 3)["due"], true);
        assert_eq!(beat(&s, 3, 4)["due"], false);
        assert_eq!(beat(&s, 3, 5000)["due"], false);
    }
    #[test]
    fn agent_liveness_does_not_hide_stalled_task_progress() {
        let mut s = State::default();
        for event in [
            json!({"op":"init","project":"p","orchestrator":"o","grant":{"actions":["*"],"models":["luna"],"max_agents":3,"budget":10}}),
            json!({"op":"team","actor":"o","id":"a","lead":"l"}),
            json!({"op":"agent","actor":"o","id":"l","team":"a","role":"Lead","model":"luna","thread":"t","host":"codex"}),
            json!({"op":"task","actor":"l","id":"fix","team":"a","goal":"fix","scope":"checkout","checks":["retry"],"deps":[],"budget":5}),
            json!({"op":"assign","actor":"l","task":"fix","owner":"l","revision":1}),
        ] {
            s.apply(event, 2).unwrap();
        }
        s.apply(json!({"op":"tick","actor":"l"}), 602).unwrap();
        let beat = |s: &State, now| read("heartbeat", s, &json!({}), now).unwrap();
        assert_eq!(beat(&s, 602)["check_progress"], json!(["fix"]));
        s.apply(json!({"op":"progress","actor":"l","task":"fix","revision":1,"evidence":"retry test now passes"}),603).unwrap();
        assert_eq!(beat(&s, 603)["check_progress"], json!([]));
        assert!(s.apply(json!({"op":"progress","actor":"l","task":"fix","revision":1,"evidence":"retry test now passes"}),604).is_err());
        assert_eq!(beat(&s, 1203)["check_progress"], json!(["fix"]));
    }
}
