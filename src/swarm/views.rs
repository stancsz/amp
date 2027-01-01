use super::domain::{Message, State, Status, Task};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::collections::BTreeMap;

const STALE_TASK_SECONDS: u64 = 1800;

fn pending_message(m: &Message) -> bool {
    !matches!(m.status.as_str(), "acknowledged" | "withdrawn")
}

fn stale_assignment(t: &Task, now: u64) -> bool {
    t.status == Status::Assigned && now.saturating_sub(t.updated_at) >= STALE_TASK_SECONDS
}

fn missing_handoff(t: &Task, handoff: Option<(&String, &Message)>) -> bool {
    t.status == Status::Verified && handoff.is_none_or(|(_, m)| m.status != "acknowledged")
}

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
        "attention" => return Ok(attention(s, now, authorized)),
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
                    .filter(|(_, m)| m.to == actor && pending_message(m))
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
    let mut verified = BTreeMap::new();
    let mut missing_handoffs = vec![];
    let mut blockers = BTreeMap::new();
    let mut review = vec![];
    let mut stopped = vec![];
    let mut active = 0;
    for (id, t) in &s.tasks {
        match t.status {
            Status::Verified => {
                if missing_handoff(t, s.result_handoff(id, t)) {
                    missing_handoffs.push(id);
                }
                verified.insert(id,json!({"revision":t.revision,"evidence":t.evidence,"verification":t.verification}));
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
        .filter(|(_, m)| pending_message(m))
        .map(|(id, _)| id)
        .collect();
    match verb {
        "status" => Ok(json!({"project":s.project,"orchestrator":s.orchestrator,
            "online":s.online,"grant":s.grant,"grant_revision":s.grant_revision,"authorized":authorized,
            "active_agents":s.agents.values().filter(|a|a.active).count(), "spent":s.spent,"lease":s.lease,"active_tasks":active,"verified":verified.len(),"blocked":blockers,
            "stopped":stopped,"review":review,"pending":pending,"missing_handoffs":missing_handoffs,"approvals":s.approvals})),
        "heartbeat" => {
            let last = args
                .get("last_check")
                .map(|v| v.as_u64().filter(|t| *t <= now).ok_or("invalid_last_check"))
                .transpose()?;
            let interval = if active > 0 || !pending.is_empty() {
                900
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
                .filter(|(_, t)| stale_assignment(t, now))
                .map(|(id, _)| id)
                .collect();
            Ok(
                json!({"due":authorized && due_at<=now,"authorized":authorized,"online":s.online,
                "due_at":due_at,"interval_seconds":interval,"blocked":blockers,"review":review,"pending":pending,"missing_handoffs":missing_handoffs,"check_progress":stale}),
            )
        }
        "report" => {
            let messages: BTreeMap<_, _> = s
                .messages
                .iter()
                .map(|(id, m)| {
                    let metadata = json!({
                        "from":m.from,"to":m.to,"status":m.status,"task":m.task,
                        "revision":m.revision,"withdrawal_reason":m.withdrawal_reason
                    });
                    (id, metadata)
                })
                .collect();
            let summary = json!({"project":s.project,"verified":verified,"blocked":blockers,"stopped":stopped,
                "complete":!s.tasks.is_empty() && s.tasks.len()==verified.len()
                    && missing_handoffs.is_empty() && pending.is_empty(),
                "missing_handoffs":missing_handoffs,"pending":pending,"messages":messages,
                "authorized":authorized,"online":s.online});
            let fingerprint = format!("{:x}", Sha256::digest(summary.to_string().as_bytes()));
            let changed = match args.get("since") {
                Some(v) => v.as_str().ok_or("invalid_since")? != fingerprint,
                None => {
                    !verified.is_empty()
                        || !messages.is_empty()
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

// Only explicit links establish a task relationship. Text and IDs do not
// establish closure or host delivery.
fn message_task_relation(s: &State, id: &str, m: &Message) -> &'static str {
    let Some((task, revision)) = m.task.as_deref().zip(m.revision) else {
        return "unknown";
    };
    let Some(t) = s.tasks.get(task) else {
        return "unknown";
    };
    if revision < t.revision {
        return "superseded";
    }
    if revision > t.revision {
        return "unknown";
    }
    if let Some(epoch) = m.verification_epoch {
        if epoch < t.verification_epoch {
            return "superseded";
        }
        if epoch > t.verification_epoch {
            return "unknown";
        }
    }
    if matches!(t.status, Status::Verified | Status::Stopped) {
        if s.result_handoff(task, t).is_some_and(|(key, _)| key == id) {
            return "current_handoff";
        }
        return "task_closed";
    }
    "current"
}

// Journal evidence only. Suggested checks do not establish host execution.
fn attention(s: &State, now: u64, authorized: bool) -> Value {
    let mut items = Vec::new();
    for (id, t) in &s.tasks {
        let stale = stale_assignment(t, now);
        let handoff = s.result_handoff(id, t);
        let missing = missing_handoff(t, handoff);
        let (kind, owner, check) = if stale {
            (
                "stale_task",
                t.owner.as_ref(),
                "Check current task evidence and host ownership before deciding whether recovery is needed.",
            )
        } else if t.status == Status::Blocked {
            (
                "blocked_task",
                t.owner.as_ref(),
                "Inspect the recorded blocker and dependencies with the task owner.",
            )
        } else if t.status == Status::Submitted {
            (
                "review",
                t.reviewer
                    .as_ref()
                    .or_else(|| s.teams.get(&t.team).map(|team| &team.lead)),
                "Inspect the submitted revision and evidence with the assigned reviewer or manager.",
            )
        } else if missing {
            (
                "missing_handoff",
                t.verifier.as_ref(),
                "Check the current verification and task-linked handoff against actual recipient receipt. Do not infer delivery from an unlinked message.",
            )
        } else {
            continue;
        };
        items.push(json!({"kind":kind,"task":id,"revision":t.revision,"responsible":owner,
            "status":t.status,"updated_at":t.updated_at,"evidence":t.evidence,
            "verification":t.verification,"blocker":t.blocker,
            "handoff_message":handoff.map(|(id, _)| id),
            "expected_recipient":if missing { t.verifier.as_deref().and_then(|v| s.handoff_recipient(t, v)) } else { None },
            "next_check":check}));
    }
    let mut message_lifecycle = BTreeMap::new();
    for (id, m) in &s.messages {
        let relation = message_task_relation(s, id, m);
        message_lifecycle.insert(
            id,
            json!({"task_relation":relation,"status":m.status,
            "task":m.task,"revision":m.revision}),
        );
        if !pending_message(m) {
            continue;
        }
        let check = match (relation, m.status.as_str()) {
            ("superseded" | "task_closed", _) => {
                "Review the obsolete task-linked intent and host evidence. Do not dispatch or infer delivery."
            }
            (_, "uncertain" | "sent") => {
                "Inspect attributable recipient readback; do not resend an ambiguous message."
            }
            (_, "pending") => "Check whether a host send was attempted before any dispatch.",
            (_, "failed") => {
                "Confirm non-delivery and current ownership before considering a retry."
            }
            _ => "Inspect the recorded delivery state with the sender.",
        };
        items.push(json!({"kind":"message","message":id,"responsible":m.from,
            "recipient":m.to,"status":m.status,"task":m.task,"revision":m.revision,
            "updated_at":m.updated_at,"has_delivery_observation":m.delivery_observation.is_some(),
            "task_relation":relation,"next_check":check}));
    }
    json!({"project":s.project,"authorized":authorized,"online":s.online,
        "action_limit":if !authorized { "Grant expired or revoked. Read only; obtain user authorization before further work." }
            else if !s.online { "Journal reports outage. Reconcile before dispatch." }
            else { "Checks require current host permissions and ownership verification." },
        "items":items,"message_lifecycle":message_lifecycle})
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
        assert_eq!(beat(&s, 2, 901)["due"], false);
        assert_eq!(beat(&s, 2, 902)["due"], true);
        s.apply(
            json!({"op":"block","actor":"l","task":"fix","reason":"missing fixture"}),
            3,
        )
        .unwrap();
        assert_eq!(beat(&s, 2, 3)["due"], true);
        assert_eq!(beat(&s, 3, 4)["due"], false);
        assert_eq!(beat(&s, 3, 5000)["due"], false);
    }
}

#[cfg(test)]
mod progress_tests {
    use super::*;
    #[test]
    fn worker_liveness_does_not_hide_stale_task_progress() {
        let mut s = State::default();
        for event in [
            json!({"op":"init","project":"p","orchestrator":"o","grant":{"actions":["*"],"models":["m"],"max_agents":2,"budget":10}}),
            json!({"op":"team","actor":"o","id":"a","lead":"l"}),
            json!({"op":"agent","actor":"o","id":"l","team":"a","role":"Lead","model":"m","thread":"t","host":"codex"}),
            json!({"op":"task","actor":"l","id":"fix","team":"a","goal":"fix","scope":"checkout","checks":["retry"],"deps":[],"budget":5}),
            json!({"op":"assign","actor":"l","task":"fix","owner":"l","revision":1}),
        ] {
            s.apply(event, 2).unwrap();
        }
        s.apply(json!({"op":"tick","actor":"l"}), 1801).unwrap();
        for now in [1801, 1802] {
            let heartbeat = read("heartbeat", &s, &json!({}), now).unwrap();
            let attention = read("attention", &s, &json!({}), now).unwrap();
            assert_eq!(heartbeat["check_progress"] == json!(["fix"]), now == 1802);
            assert_eq!(attention["items"][0]["kind"] == "stale_task", now == 1802);
        }
        let beat = |s: &State| read("heartbeat", s, &json!({}), 1802).unwrap();
        assert_eq!(beat(&s)["check_progress"], json!(["fix"]));
        assert_eq!(s.agents["l"].last_seen, 1801);
        s.apply(
            json!({"op":"spend","actor":"l","task":"fix","amount":1}),
            1802,
        )
        .unwrap();
        assert_eq!(beat(&s)["check_progress"], json!([]));
    }
}

#[cfg(test)]
mod attention_tests {
    use super::*;

    #[test]
    fn attention_distinguishes_stale_work_unlinked_handoffs_and_grant_limits() {
        let mut s = State::default();
        for event in [
            json!({"op":"init","project":"p","orchestrator":"o","grant":{"actions":["*"],"models":["m"],"max_agents":3,"budget":30,"expires":3000}}),
            json!({"op":"team","actor":"o","id":"a","lead":"l"}),
            json!({"op":"agent","actor":"o","id":"l","team":"a","role":"Lead","model":"m","thread":"t","host":"codex"}),
            json!({"op":"agent","actor":"o","id":"w","team":"a","role":"Worker","model":"m","thread":"w","host":"codex"}),
        ] {
            s.apply(event, 2).unwrap();
        }
        for id in ["stale", "healthy", "done"] {
            s.apply(
                json!({"op":"task","actor":"l","id":id,"team":"a","goal":"fix",
                "scope":id,"checks":["passes"],"deps":[],"budget":5}),
                2,
            )
            .unwrap();
            s.apply(
                json!({"op":"assign","actor":"l","task":id,"owner":"w","revision":1}),
                2,
            )
            .unwrap();
        }
        s.apply(
            json!({"op":"submit","actor":"w","task":"done","revision":1,"evidence":["patch"]}),
            2,
        )
        .unwrap();
        s.apply(json!({"op":"verify","actor":"o","task":"done","revision":1,"passed":true,"evidence":["check"]}), 2).unwrap();
        // An acknowledged but unlinked message cannot satisfy a task handoff.
        s.apply(
            json!({"op":"message","actor":"o","id":"unlinked","to":"w","body":"done"}),
            2,
        )
        .unwrap();
        s.apply(
            json!({"op":"delivery","actor":"o","id":"unlinked","status":"sent"}),
            2,
        )
        .unwrap();
        s.apply(json!({"op":"ack","actor":"w","id":"unlinked"}), 2)
            .unwrap();
        s.apply(
            json!({"op":"message","actor":"l","id":"queued","to":"w","body":"check retry"}),
            2,
        )
        .unwrap();
        s.apply(
            json!({"op":"delivery","actor":"l","id":"queued","status":"uncertain"}),
            2,
        )
        .unwrap();
        s.apply(
            json!({"op":"spend","actor":"w","task":"healthy","amount":1}),
            1802,
        )
        .unwrap();
        let view = read("attention", &s, &json!({}), 1802).unwrap();
        let items = view["items"].as_array().unwrap();
        assert!(
            items.iter().any(|i| i["kind"] == "stale_task"
                && i["task"] == "stale"
                && i["responsible"] == "w")
        );
        assert!(!items.iter().any(|i| i["task"] == "healthy"));
        assert!(items.iter().any(|i| i["kind"] == "missing_handoff"
            && i["task"] == "done"
            && i["revision"] == 1
            && i["responsible"] == "o"
            && i["expected_recipient"] == "w"
            && i["handoff_message"].is_null()));
        assert!(items.iter().any(|i| i["message"] == "queued"
            && i["status"] == "uncertain"
            && i["responsible"] == "l"
            && i["next_check"].as_str().unwrap().contains("do not resend")));
        assert_eq!(
            read("attention", &s, &json!({}), 3000).unwrap()["authorized"],
            false
        );
        s.revoked = true;
        let revoked = read("attention", &s, &json!({}), 1802).unwrap();
        assert_eq!(revoked["authorized"], false);
        assert!(
            revoked["action_limit"]
                .as_str()
                .unwrap()
                .contains("Read only")
        );
    }
}

#[cfg(test)]
mod reconciliation_tests {
    use super::*;

    #[test]
    fn linked_revision_and_epoch_do_not_prove_delivery() {
        let mut s = State::default();
        for event in [
            json!({"op":"init","project":"p","orchestrator":"o","grant":{"actions":["*"],"models":["m"],"max_agents":3,"budget":20,"expires":100}}),
            json!({"op":"team","actor":"o","id":"a","lead":"l"}),
            json!({"op":"agent","actor":"o","id":"l","team":"a","role":"Lead","model":"m","thread":"l","host":"codex"}),
            json!({"op":"agent","actor":"o","id":"w","team":"a","role":"Worker","model":"m","thread":"w","host":"codex"}),
            json!({"op":"task","actor":"l","id":"fix","team":"a","goal":"fix","scope":"fix","checks":["pass"],"deps":[],"budget":5}),
            json!({"op":"assign","actor":"l","task":"fix","owner":"w","revision":1}),
            json!({"op":"submit","actor":"w","task":"fix","revision":1,"evidence":["patch"]}),
            json!({"op":"verify","actor":"o","task":"fix","revision":1,"passed":true,"evidence":["check"]}),
            json!({"op":"message","actor":"o","id":"handoff","to":"w","body":"result","task":"fix","revision":1}),
            json!({"op":"message","actor":"l","id":"fix-r1","to":"w","body":"fix r1"}),
        ] {
            s.apply(event, 2).unwrap();
        }
        let read_view = |s: &State| read("attention", s, &json!({}), 3).unwrap();
        let current = read_view(&s);
        assert_eq!(
            current["message_lifecycle"]["handoff"]["task_relation"],
            "current_handoff"
        );
        assert_eq!(
            current["message_lifecycle"]["fix-r1"]["task_relation"],
            "unknown"
        );
        for status in [
            "pending",
            "failed",
            "sent",
            "uncertain",
            "acknowledged",
            "withdrawn",
        ] {
            let mut snapshot = s.clone();
            snapshot.messages.get_mut("handoff").unwrap().status = status.into();
            let pending = !matches!(status, "acknowledged" | "withdrawn");
            let missing = status != "acknowledged";
            let view = |verb| read(verb, &snapshot, &json!({"actor":"w"}), 3).unwrap();
            let attention = view("attention");
            let items = attention["items"].as_array().unwrap();
            assert_eq!(items.iter().any(|i| i["message"] == "handoff"), pending);
            assert_eq!(
                items.iter().any(|i| i["kind"] == "missing_handoff"),
                missing
            );
            assert_eq!(view("inbox").get("handoff").is_some(), pending);
            for v in [
                &view("status"),
                &view("heartbeat"),
                &view("report")["summary"],
            ] {
                assert_eq!(
                    v["pending"].as_array().unwrap().contains(&json!("handoff")),
                    pending
                );
                assert_eq!(v["missing_handoffs"] == json!(["fix"]), missing);
            }
        }
        let mut newer_epoch = s.clone();
        newer_epoch.tasks.get_mut("fix").unwrap().verification_epoch += 1;
        assert_eq!(
            read_view(&newer_epoch)["message_lifecycle"]["handoff"]["task_relation"],
            "superseded"
        );
        s.apply(
            json!({"op":"direction","actor":"user","task":"fix","revision":1,
            "goal":"new fix","checks":["new pass"]}),
            3,
        )
        .unwrap();
        for status in ["pending", "sent", "uncertain", "acknowledged", "withdrawn"] {
            // Project a historical delivery state without asserting host evidence.
            let mut snapshot = s.clone();
            snapshot.messages.get_mut("handoff").unwrap().status = status.into();
            let view = read_view(&snapshot);
            assert_eq!(
                view["message_lifecycle"]["handoff"]["task_relation"],
                "superseded"
            );
            assert_eq!(view["message_lifecycle"]["handoff"]["status"], status);
            let item = view["items"]
                .as_array()
                .unwrap()
                .iter()
                .find(|i| i["message"] == "handoff");
            if matches!(status, "acknowledged" | "withdrawn") {
                assert!(item.is_none());
            } else {
                assert!(
                    item.unwrap()["next_check"]
                        .as_str()
                        .unwrap()
                        .contains("Do not dispatch")
                );
            }
        }
        let expired = read("attention", &s, &json!({}), 100).unwrap();
        assert_eq!(expired["authorized"], false);
        assert!(
            expired["action_limit"]
                .as_str()
                .unwrap()
                .contains("Read only")
        );
        assert_eq!(
            expired["message_lifecycle"]["fix-r1"]["task_relation"],
            "unknown"
        );
        assert!(
            expired["message_lifecycle"]
                .as_object()
                .unwrap()
                .values()
                .any(|m| m["task_relation"] == "unknown" && m["status"] == "pending")
        );
    }
}
