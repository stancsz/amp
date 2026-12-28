use serde_json::{Value, json};
use std::{
    fs,
    path::PathBuf,
    process::{Command, Output},
    sync::atomic::{AtomicU64, Ordering},
    time::{SystemTime, UNIX_EPOCH},
};

static NEXT: AtomicU64 = AtomicU64::new(0);

struct Project(PathBuf);
impl Project {
    fn new() -> Self {
        let n = NEXT.fetch_add(1, Ordering::Relaxed);
        let t = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .unwrap()
            .as_nanos();
        let path =
            std::env::temp_dir().join(format!("amp-swarm-test-{}-{t}-{n}", std::process::id()));
        fs::create_dir(&path).unwrap();
        Self(path)
    }
    fn call(&self, verb: &str, mut input: Value) -> (Output, Value) {
        // Synthetic host readback for ordinary fixture calls. Provenance
        // rejection tests call raw directly.
        if (verb == "ack" || (verb == "delivery" && input["status"] == "sent"))
            && input.get("observation").is_none()
        {
            let (_, history) = self.raw("history", json!({}));
            let events = history["result"].as_array().unwrap();
            if let Some(message) = events
                .iter()
                .map(|e| &e["event"])
                .find(|e| e["op"] == "message" && e["id"] == input["id"])
            {
                let to = message["to"].as_str().unwrap();
                let agent = events
                    .iter()
                    .map(|e| &e["event"])
                    .find(|e| e["op"] == "agent" && e["id"] == to);
                let host = agent.map_or("local", |a| a["host"].as_str().unwrap());
                let thread = agent.map_or(to, |a| a["thread"].as_str().unwrap());
                input["observation"] = json!({"message_id":message["id"],"recipient":to,
                    "body":message["body"],"host":host,"thread":thread,
                    "turn":format!("fixture-{}",message["id"].as_str().unwrap())});
                if verb == "ack" {
                    input["acknowledgment"] = json!("fixture recipient acknowledged");
                }
            }
        }
        self.raw(verb, input)
    }
    fn raw(&self, verb: &str, input: Value) -> (Output, Value) {
        let output = Command::new(env!("CARGO_BIN_EXE_amp"))
            .args(["swarm", verb])
            .arg(&self.0)
            .arg(input.to_string())
            .output()
            .unwrap();
        let value = serde_json::from_slice(&output.stdout).unwrap_or_else(|e| {
            panic!(
                "{verb}: {e}; stdout={} stderr={}",
                String::from_utf8_lossy(&output.stdout),
                String::from_utf8_lossy(&output.stderr)
            )
        });
        (output, value)
    }
    fn ok(&self, verb: &str, input: Value) -> Value {
        let (output, value) = self.call(verb, input);
        assert!(output.status.success(), "{verb}: {value}");
        assert_eq!(value["status"], "ok");
        value
    }
    fn reject(&self, verb: &str, input: Value, code: &str) {
        let (output, value) = self.call(verb, input);
        assert!(!output.status.success(), "{verb}: {value}");
        assert_eq!(value["code"], code, "{verb}: {value}");
    }
    fn write(&self, verb: &str, mut input: Value) -> Value {
        static REQUEST: AtomicU64 = AtomicU64::new(0);
        input["request_id"] = json!(format!(
            "request-{}",
            REQUEST.fetch_add(1, Ordering::Relaxed)
        ));
        self.ok(verb, input)
    }
    fn init(&self) {
        self.write(
            "init",
            json!({"project":"checkout","orchestrator":"orch",
            "grant":{"actions":["*"],"models":["luna-medium"],"max_agents":8,"budget":100}}),
        );
    }
}
impl Drop for Project {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.0);
    }
}

fn agent(p: &Project, id: &str, team: &str) {
    p.write(
        "agent",
        json!({"actor":"orch","id":id,"role":id,"team":team,
        "host":"codex","thread":format!("thread-{id}"),"model":"luna-medium"}),
    );
}
fn setup(p: &Project) {
    p.init();
    p.write(
        "team",
        json!({"actor":"orch","id":"engineering","lead":"eng-lead"}),
    );
    p.write(
        "team",
        json!({"actor":"orch","id":"quality","lead":"qa-lead"}),
    );
    for (id, team) in [
        ("eng-lead", "engineering"),
        ("fixer", "engineering"),
        ("fixer2", "engineering"),
        ("qa-lead", "quality"),
        ("reviewer", "quality"),
    ] {
        agent(p, id, team);
    }
}
fn task(p: &Project, id: &str, team: &str, budget: u64, deps: &[&str]) {
    p.write(
        "task",
        json!({"actor":"orch","id":id,"team":team,"goal":"Prevent duplicate charges",
        "scope":"checkout","checks":["retry charges once","ordinary purchase succeeds"],
        "deps":deps,"budget":budget}),
    );
}

#[test]
fn checkout_handoff_restart_and_stale_review() {
    let p = Project::new();
    setup(&p);
    task(&p, "checkout", "engineering", 20, &[]);
    p.write(
        "assign",
        json!({"actor":"eng-lead","task":"checkout","owner":"fixer","revision":1}),
    );
    p.write("submit", json!({"actor":"fixer","task":"checkout","revision":1,"evidence":["patch-v1","retry-test-v1"]}));
    p.reject(
        "verify",
        json!({"request_id":"unassigned-review","actor":"reviewer","task":"checkout","revision":1,
            "passed":true,"evidence":["unassigned-review"]}),
        "verifier outside assignment",
    );
    // Every call starts a fresh process and replays the journal.
    let resumed = p.ok("context", json!({"actor":"reviewer","task":"checkout"}));
    assert_eq!(resumed["result"]["task"]["revision"], 1);
    p.write(
        "assign",
        json!({"actor":"eng-lead","task":"checkout","owner":"fixer2","revision":2,"reviewer":"reviewer"}),
    );
    p.reject(
        "verify",
        json!({"request_id":"stale-review","actor":"reviewer","task":"checkout","revision":1,
        "passed":true,"evidence":["old-review"]}),
        "stale assignment revision",
    );
    p.reject(
        "submit",
        json!({"request_id":"stale-submit","actor":"fixer","task":"checkout","revision":1,
        "evidence":["old-patch"]}),
        "stale assignment revision",
    );
    p.write("submit", json!({"actor":"fixer2","task":"checkout","revision":2,"evidence":["patch-v2","retry-test-v2"]}));
    p.reject(
        "verify",
        json!({"request_id":"self-review","actor":"fixer2","task":"checkout","revision":2,
        "passed":true,"evidence":["self-check"]}),
        "independent verification required",
    );
    p.write(
        "verify",
        json!({"actor":"reviewer","task":"checkout","revision":2,"passed":true,
        "evidence":["retry independently checked","ordinary purchase checked"]}),
    );
    let report = p.ok("report", json!({}));
    assert_eq!(report["result"]["summary"]["complete"], false);
    assert_eq!(
        report["result"]["summary"]["verified"]["checkout"]["revision"],
        2
    );
    let quiet = p.ok("report", json!({"since":report["result"]["fingerprint"]}));
    assert_eq!(quiet["result"]["changed"], false);
    assert!(quiet["result"]["summary"].is_null());
    let status = p.ok("status", json!({}));
    assert_eq!(status["result"]["active_tasks"], 0);
    assert_eq!(status["result"]["missing_handoffs"], json!(["checkout"]));
    p.reject(
        "message",
        json!({"request_id":"wrong-recipient","actor":"reviewer",
        "id":"wrong","to":"fixer2","body":"passed","task":"checkout","revision":2}),
        "invalid result handoff",
    );
    p.reject(
        "message",
        json!({"request_id":"old-revision","actor":"reviewer",
        "id":"old","to":"orch","body":"passed","task":"checkout","revision":1}),
        "invalid result handoff",
    );
    p.write(
        "message",
        json!({"actor":"reviewer","id":"result","to":"orch",
        "body":"Independent checks passed","task":"checkout","revision":2}),
    );
    assert_eq!(
        p.ok("report", json!({}))["result"]["summary"]["complete"],
        false
    );
    p.write(
        "delivery",
        json!({"actor":"reviewer","id":"result","status":"sent"}),
    );
    assert_eq!(
        p.ok("report", json!({}))["result"]["summary"]["complete"],
        false
    );
    p.write("ack", json!({"actor":"orch","id":"result"}));
    let final_report = p.ok("report", json!({}));
    assert_eq!(final_report["result"]["summary"]["complete"], true);
    assert_eq!(
        final_report["result"]["summary"]["messages"]["result"]["status"],
        "acknowledged"
    );
    p.write(
        "direction",
        json!({"actor":"user","task":"checkout","revision":2,
        "goal":"Recheck retry","checks":["retry charges once"]}),
    );
    assert_eq!(
        p.ok("report", json!({}))["result"]["summary"]["complete"],
        false
    );
}

#[test]
fn project_isolation_and_idempotent_writes() {
    let a = Project::new();
    let b = Project::new();
    setup(&a);
    b.init();
    assert_eq!(
        b.ok("agents", json!({}))["result"]
            .as_object()
            .unwrap()
            .len(),
        1
    );
    let payload =
        json!({"request_id":"shared","actor":"orch","id":"engineering","lead":"eng-lead"});
    let first = b.ok("team", payload.clone());
    let duplicate = b.ok("team", payload.clone());
    assert_eq!(first["sequence"], duplicate["sequence"]);
    assert_eq!(duplicate["result"]["duplicate"], true);
    let mut conflicting = payload;
    conflicting["lead"] = json!("another");
    b.reject("team", conflicting, "request_id_conflict");
    assert_eq!(
        a.ok("teams", json!({}))["result"]
            .as_object()
            .unwrap()
            .len(),
        2
    );
    assert_eq!(
        b.ok("teams", json!({}))["result"]
            .as_object()
            .unwrap()
            .len(),
        1
    );
}

#[test]
fn heartbeat_is_quiet_and_stale_sequence_is_rejected() {
    let p = Project::new();
    setup(&p);
    task(&p, "checkout", "engineering", 20, &[]);
    let state = p.ok("status", json!({}));
    let seq = state["sequence"].as_u64().unwrap();
    let beat = p.ok("heartbeat", json!({}));
    assert_eq!(beat["result"]["interval_seconds"], 900);
    let report = p.ok("report", json!({}));
    assert_eq!(report["result"]["changed"], false);
    p.write(
        "assign",
        json!({"actor":"eng-lead","task":"checkout","owner":"fixer","revision":1}),
    );
    p.reject(
        "assign",
        json!({"request_id":"stale-sequence","if_sequence":seq,"actor":"eng-lead",
        "task":"checkout","owner":"fixer2","revision":2}),
        "stale_sequence",
    );
}

#[test]
fn outage_handoff_reconciles_without_duplicate_delivery() {
    let p = Project::new();
    setup(&p);
    task(&p, "checkout", "engineering", 20, &[]);
    p.write(
        "assign",
        json!({"actor":"eng-lead","task":"checkout","owner":"fixer","revision":1}),
    );
    p.write("outage", json!({"actor":"orch"}));
    p.write(
        "submit",
        json!({"actor":"fixer","task":"checkout","revision":1,"evidence":["patch"]}),
    );
    p.write(
        "message",
        json!({"actor":"fixer","id":"handoff","to":"reviewer","body":"Review patch"}),
    );
    p.reject(
        "delivery",
        json!({"request_id":"offline-send","actor":"fixer","id":"handoff","status":"sent"}),
        "delivery unavailable during outage",
    );
    p.reject(
        "assign",
        json!({"request_id":"offline-assign","actor":"eng-lead","task":"checkout",
        "owner":"fixer2","revision":2}),
        "assignment requires online manager",
    );
    p.write("reconcile", json!({"actor":"orch"}));
    p.write(
        "delivery",
        json!({"actor":"fixer","id":"handoff","status":"uncertain"}),
    );
    // A confirmed non-delivery permits a new send. Recording "sent" alone
    // could also mean the original delivery was confirmed.
    p.write(
        "delivery",
        json!({"actor":"fixer","id":"handoff","status":"failed"}),
    );
    p.write(
        "delivery",
        json!({"actor":"fixer","id":"handoff","status":"sent"}),
    );
    p.reject(
        "delivery",
        json!({"request_id":"duplicate-send","actor":"fixer","id":"handoff","status":"sent"}),
        "invalid delivery transition",
    );
    let inbox = p.ok("inbox", json!({"actor":"reviewer"}));
    assert_eq!(inbox["result"]["handoff"]["status"], "sent");
    p.write("ack", json!({"actor":"reviewer","id":"handoff"}));
    assert_eq!(
        p.ok("report", json!({}))["result"]["summary"]["messages"]["handoff"]["status"],
        "acknowledged"
    );
    assert!(
        p.ok("inbox", json!({"actor":"reviewer"}))["result"]
            .as_object()
            .unwrap()
            .is_empty()
    );
    p.reject(
        "ack",
        json!({"request_id":"double-ack","actor":"reviewer","id":"handoff"}),
        "message cannot be acknowledged",
    );
}

#[test]
fn user_stop_budget_and_management_lease() {
    let p = Project::new();
    setup(&p);
    task(&p, "checkout", "engineering", 20, &[]);
    p.write(
        "assign",
        json!({"actor":"eng-lead","task":"checkout","owner":"fixer","revision":1}),
    );
    p.write(
        "spend",
        json!({"actor":"fixer","task":"checkout","amount":20}),
    );
    p.reject(
        "spend",
        json!({"request_id":"over-budget","actor":"fixer","task":"checkout","amount":1}),
        "task budget exceeded",
    );
    p.write("begin", json!({"actor":"orch","run":"run-1"}));
    p.reject(
        "begin",
        json!({"request_id":"overlap","actor":"orch","run":"run-2"}),
        "management run already active or reused",
    );
    p.reject(
        "team",
        json!({"request_id":"no-token","actor":"orch","id":"other","lead":"other-lead"}),
        "management run token required",
    );
    p.write("end", json!({"actor":"orch","run":"run-1"}));
    p.write("stop", json!({"actor":"user","task":"checkout"}));
    p.reject(
        "submit",
        json!({"request_id":"stopped-submit","actor":"fixer","task":"checkout",
        "revision":1,"evidence":["patch"]}),
        "stale assignment revision",
    );
    p.write("resume", json!({"actor":"user","task":"checkout"}));
    let tasks = p.ok("tasks", json!({}));
    assert_eq!(tasks["result"]["checkout"]["status"], "open");
    assert!(tasks["result"]["checkout"]["owner"].is_null());
    p.reject(
        "submit",
        json!({"request_id":"stale-resume","actor":"fixer","task":"checkout",
        "revision":1,"evidence":["patch"]}),
        "stale assignment revision",
    );
    p.write("revoke", json!({"actor":"user"}));
    p.reject(
        "tick",
        json!({"request_id":"revoked","actor":"fixer"}),
        "grant unavailable",
    );
    let heartbeat = p.ok("heartbeat", json!({}));
    assert_eq!(heartbeat["result"]["authorized"], false);
    assert_eq!(heartbeat["result"]["due"], false);
}

#[test]
fn restart_reconciles_host_receipt_without_resending() {
    let p = Project::new();
    setup(&p);
    let message = json!({"request_id":"message-intent","actor":"fixer","id":"handoff",
        "to":"reviewer","body":"Review patch"});
    let intent = p.ok("message", message.clone());

    // The fixture models a host side effect outside the journal. Every CLI
    // invocation opens and replays the journal in a new process.
    let receipt = p.0.join("host-receipt");
    let mut file = fs::OpenOptions::new()
        .write(true)
        .create_new(true)
        .open(&receipt)
        .unwrap();
    use std::io::Write;
    file.write_all(b"handoff:reviewer").unwrap();
    file.sync_all().unwrap();
    drop(file);

    // Crash after host send, before the delivery record. Read back the
    // fixture's receipt instead of sending again.
    assert_eq!(
        p.ok("inbox", json!({"actor":"reviewer"}))["result"]["handoff"]["status"],
        "pending"
    );
    assert_eq!(fs::read(&receipt).unwrap(), b"handoff:reviewer");
    let duplicate = p.ok("message", message);
    assert_eq!(duplicate["sequence"], intent["sequence"]);
    assert_eq!(duplicate["result"]["duplicate"], true);
    let sent =
        json!({"request_id":"delivery-record","actor":"fixer","id":"handoff","status":"sent"});
    let recorded = p.ok("delivery", sent.clone());

    // Crash after recording delivery, before acknowledgment. Replay the
    // receipt, acknowledge once, and retry the same local write safely.
    assert_eq!(
        p.ok("inbox", json!({"actor":"reviewer"}))["result"]["handoff"]["status"],
        "sent"
    );
    assert_eq!(p.ok("delivery", sent)["sequence"], recorded["sequence"]);
    let ack = json!({"request_id":"ack-record","actor":"reviewer","id":"handoff"});
    let acknowledged = p.ok("ack", ack.clone());
    assert_eq!(p.ok("ack", ack)["sequence"], acknowledged["sequence"]);
    assert!(
        p.ok("inbox", json!({"actor":"reviewer"}))["result"]
            .as_object()
            .unwrap()
            .is_empty()
    );
    assert_eq!(fs::read(&receipt).unwrap(), b"handoff:reviewer");
}

#[test]
fn receipt_requires_exact_recipient_readback_and_identifies_proxy() {
    let p = Project::new();
    setup(&p);
    for id in ["first", "second"] {
        p.write(
            "message",
            json!({"actor":"fixer","id":id,"to":"reviewer","body":"Review patch"}),
        );
    }
    let observation = json!({"message_id":"first","recipient":"reviewer","body":"Review patch",
        "host":"codex","thread":"thread-reviewer","turn":"turn-1"});
    let reject = |verb: &str, input: Value, expected: &str| {
        let (out, result) = p.raw(verb, input);
        assert!(!out.status.success(), "{result}");
        assert_eq!(result["code"], expected);
    };
    reject(
        "delivery",
        json!({"request_id":"bare","actor":"fixer","id":"first","status":"sent"}),
        "recipient observation required",
    );
    for (field, value) in [
        ("body", "different"),
        ("thread", "wrong"),
        ("message_id", "second"),
    ] {
        let mut wrong = observation.clone();
        wrong[field] = json!(value);
        reject(
            "delivery",
            json!({"request_id":format!("wrong-{field}"),"actor":"fixer",
            "id":"first","status":"sent","observation":wrong}),
            "receipt does not match message and recipient thread",
        );
    }
    p.write(
        "delivery",
        json!({"actor":"fixer","id":"first","status":"sent","observation":observation}),
    );
    let mut second = observation.clone();
    second["message_id"] = json!("second");
    reject(
        "delivery",
        json!({"request_id":"collision","actor":"fixer","id":"second","status":"sent","observation":second}),
        "host turn already attributed to another message",
    );
    reject(
        "ack",
        json!({"request_id":"bare-ack","actor":"reviewer","id":"first"}),
        "recipient observation required",
    );
    reject(
        "ack",
        json!({"request_id":"wrong-proxy","actor":"fixer","id":"first","observation":observation,
        "acknowledgment":"reviewer replied"}),
        "unauthorized receipt proxy",
    );
    reject(
        "ack",
        json!({"request_id":"no-ack","actor":"qa-lead","id":"first","observation":observation}),
        "recipient acknowledgment evidence required",
    );
    let mut wrong_turn = observation.clone();
    wrong_turn["turn"] = json!("turn-2");
    reject(
        "ack",
        json!({"request_id":"wrong-turn","actor":"qa-lead","id":"first","observation":wrong_turn,
        "acknowledgment":"reviewer replied"}),
        "receipt turn differs from recorded delivery",
    );
    p.write(
        "ack",
        json!({"actor":"qa-lead","id":"first","observation":observation,
        "acknowledgment":"reviewer replied in turn ack-1"}),
    );
    let history = p.ok("history", json!({}));
    assert!(
        history["result"]
            .as_array()
            .unwrap()
            .iter()
            .any(|entry| entry["event"]["op"] == "ack" && entry["event"]["actor"] == "qa-lead")
    );
}

#[test]
fn committed_write_reports_registry_failure_and_rebuilds() {
    let p = Project::new();
    p.init();
    let db = rusqlite::Connection::open(p.0.join(".amp/swarm-registry.sqlite3")).unwrap();
    db.execute_batch("CREATE TRIGGER fail_snapshot_delete BEFORE DELETE ON snapshot BEGIN SELECT RAISE(ABORT, 'fixture'); END;").unwrap();
    let team = json!({"request_id":"team-commit","actor":"orch","id":"eng","lead":"lead"});
    let committed = p.ok("team", team.clone());
    assert_eq!(
        committed["result"]["registry_warning"],
        "registry_unavailable"
    );
    let sequence = committed["sequence"].clone();
    // A stale projection cannot authorize another write.
    p.reject(
        "team",
        json!({"request_id":"other","actor":"orch","id":"other","lead":"other-lead"}),
        "registry_unavailable",
    );
    assert_eq!(p.ok("history", json!({}))["sequence"], sequence);
    db.execute_batch("DROP TRIGGER fail_snapshot_delete")
        .unwrap();
    drop(db);
    let org = p.ok("org", json!({}));
    assert_eq!(org["sequence"], sequence);
    assert_eq!(org["result"]["teams"]["eng"]["lead"], "lead");
    let retry = p.ok("team", team);
    assert_eq!(retry["sequence"], sequence);
    assert_eq!(retry["result"]["duplicate"], true);
}

#[test]
fn recursive_teams_preserve_home_identity_and_route_results() {
    let p = Project::new();
    p.init();
    p.write("team", json!({"actor":"orch","id":"eng","lead":"lead"}));
    for id in ["lead", "worker"] {
        agent(&p, id, "eng");
    }
    p.write(
        "team",
        json!({"actor":"worker","id":"child","lead":"worker","parent":"eng"}),
    );
    p.write(
        "agent",
        json!({"actor":"worker","id":"specialist","role":"Specialist",
        "team":"child","host":"codex","thread":"thread-specialist","model":"luna-medium"}),
    );
    p.write(
        "team",
        json!({"actor":"specialist","id":"grandchild","lead":"specialist","parent":"child"}),
    );
    p.write(
        "agent",
        json!({"actor":"specialist","id":"qa","role":"QA",
        "team":"grandchild","host":"codex","thread":"thread-qa","model":"luna-medium"}),
    );
    p.reject(
        "team",
        json!({"request_id":"cycle","actor":"specialist","id":"eng",
        "lead":"specialist","parent":"grandchild"}),
        "team already exists",
    );
    p.reject(
        "team",
        json!({"request_id":"outsider","actor":"qa","id":"bad",
        "lead":"qa","parent":"eng"}),
        "team changes require parent manager or member lead",
    );
    p.reject(
        "team",
        json!({"request_id":"unknown","actor":"orch","id":"bad",
        "lead":"worker","parent":"missing"}),
        "unknown parent team",
    );
    p.reject("agent", json!({"request_id":"duplicate-thread","actor":"worker","id":"copy",
        "role":"Copy","team":"child","host":"codex","thread":"thread-worker","model":"luna-medium"}),
        "thread already registered");
    let org = p.ok("org", json!({}));
    assert_eq!(org["result"]["agents"]["worker"]["team"], "eng");
    assert_eq!(org["result"]["agents"]["worker"]["manager"], "lead");
    assert_eq!(org["result"]["agents"]["specialist"]["team"], "child");
    assert_eq!(org["result"]["agents"]["specialist"]["manager"], "worker");
    assert_eq!(org["result"]["agents"]["qa"]["manager"], "specialist");
    assert_eq!(org["result"]["teams"]["grandchild"]["parent"], "child");

    for (id, sender, recipient) in [
        ("peer", "worker", "specialist"),
        ("escalation", "worker", "lead"),
    ] {
        p.write(
            "message",
            json!({"actor":sender,"id":id,"to":recipient,"body":"Review blocker"}),
        );
        p.write("delivery", json!({"actor":sender,"id":id,"status":"sent"}));
        p.write("ack", json!({"actor":recipient,"id":id}));
    }
    for (id, team, manager, owner, reviewer, recipient) in [
        ("root-task", "eng", "lead", "orch", "lead", "orch"),
        (
            "child-task",
            "child",
            "worker",
            "worker",
            "specialist",
            "worker",
        ),
        (
            "grand-task",
            "grandchild",
            "specialist",
            "specialist",
            "qa",
            "specialist",
        ),
    ] {
        p.write(
            "task",
            json!({"actor":manager,"id":id,"team":team,"goal":"Verify",
            "scope":id,"checks":["check"],"deps":[],"budget":3}),
        );
        p.write(
            "assign",
            json!({"actor":manager,"task":id,"owner":owner,"reviewer":reviewer,"revision":1}),
        );
        p.write("spend", json!({"actor":owner,"task":id,"amount":1}));
        p.reject(
            "spend",
            json!({"request_id":format!("over-{id}"),"actor":owner,
            "task":id,"amount":3}),
            "task budget exceeded",
        );
        p.write(
            "submit",
            json!({"actor":owner,"task":id,"revision":1,"evidence":["check"]}),
        );
        p.write("verify", json!({"actor":reviewer,"task":id,"revision":1,"passed":true,"evidence":["independent check"]}));
        let message = format!("result-{id}");
        p.write(
            "message",
            json!({"actor":reviewer,"id":message,"to":recipient,
            "body":"Verified","task":id,"revision":1}),
        );
        p.write(
            "delivery",
            json!({"actor":reviewer,"id":message,"status":"sent"}),
        );
        p.write("ack", json!({"actor":recipient,"id":message}));
    }
    assert_eq!(
        p.ok("report", json!({}))["result"]["summary"]["complete"],
        true
    );
    let seq = p.ok("history", json!({}))["sequence"].clone();
    assert_eq!(p.ok("org", json!({}))["sequence"], seq);
}

#[test]
fn default_root_can_bind_once_to_a_verified_host_identity() {
    let p = Project::new();
    p.write(
        "init",
        json!({"project":"checkout","orchestrator":"orch",
        "grant":{"actions":["team","agent"],"models":["luna-medium"],"max_agents":8,"budget":100}}),
    );
    let initial = p.ok("org", json!({}));
    assert_eq!(initial["result"]["agents"]["orch"]["host"], "local");
    p.reject(
        "bind",
        json!({"request_id":"bad-model","actor":"orch","host":"codex",
        "thread":"root-thread","model":"unknown"}),
        "invalid orchestrator identity",
    );
    p.write("team", json!({"actor":"orch","id":"eng","lead":"lead"}));
    p.write(
        "agent",
        json!({"actor":"orch","id":"lead","role":"Lead","team":"eng",
        "host":"codex","thread":"occupied","model":"luna-medium"}),
    );
    p.reject(
        "bind",
        json!({"request_id":"duplicate","actor":"orch","host":"codex",
        "thread":"occupied","model":"luna-medium"}),
        "thread already registered",
    );
    p.write(
        "bind",
        json!({"actor":"orch","host":"codex","thread":"root-thread","model":"luna-medium"}),
    );
    let bound = p.ok("org", json!({}));
    assert_eq!(bound["result"]["agents"]["orch"]["host"], "codex");
    assert_eq!(bound["result"]["agents"]["orch"]["thread"], "root-thread");
    p.reject(
        "bind",
        json!({"request_id":"rebind","actor":"orch","host":"codex",
        "thread":"other-thread","model":"luna-medium"}),
        "identity already bound",
    );
    assert_eq!(
        p.ok("org", json!({}))["result"]["agents"]["orch"]["thread"],
        "root-thread"
    );
}

#[test]
fn revoked_root_cannot_bind() {
    let p = Project::new();
    p.init();
    p.write("revoke", json!({"actor":"user"}));
    p.reject(
        "bind",
        json!({"request_id":"revoked-bind","actor":"orch","host":"codex",
        "thread":"root-thread","model":"luna-medium"}),
        "grant unavailable",
    );
}

#[test]
fn withdraw_obsolete_unsent_result_handoff_without_hiding_required_work() {
    let p = Project::new();
    p.init();
    p.write("team", json!({"actor":"orch","id":"eng","lead":"lead"}));
    for id in ["lead", "worker", "qa"] {
        agent(&p, id, "eng");
    }
    p.write(
        "task",
        json!({"actor":"lead","id":"fix","team":"eng","goal":"Fix",
        "scope":"fix","checks":["check"],"deps":[],"budget":3}),
    );
    p.write(
        "assign",
        json!({"actor":"lead","task":"fix","owner":"worker","reviewer":"qa","revision":1}),
    );
    p.write(
        "submit",
        json!({"actor":"worker","task":"fix","revision":1,"evidence":["check"]}),
    );
    p.write(
        "verify",
        json!({"actor":"qa","task":"fix","revision":1,"passed":true,"evidence":["pass"]}),
    );
    p.write(
        "message",
        json!({"actor":"qa","id":"old","to":"orch","body":"Result","task":"fix","revision":1}),
    );
    p.reject("delivery", json!({"request_id":"outsider","actor":"worker","id":"old","status":"withdrawn","reason":"Superseded"}), "not message sender");
    p.reject(
        "delivery",
        json!({"request_id":"no-reason","actor":"qa","id":"old","status":"withdrawn"}),
        "withdrawal reason required",
    );
    p.write("delivery", json!({"actor":"qa","id":"old","status":"withdrawn","reason":"Superseded before host send"}));
    assert!(
        p.ok("inbox", json!({"actor":"orch"}))["result"]
            .get("old")
            .is_none()
    );
    let status = p.ok("status", json!({}));
    assert_eq!(status["result"]["pending"], json!([]));
    assert_eq!(status["result"]["missing_handoffs"], json!(["fix"]));
    let report = p.ok("report", json!({}));
    assert_eq!(
        report["result"]["summary"]["messages"]["old"]["status"],
        "withdrawn"
    );
    p.write("message", json!({"actor":"qa","id":"replacement","to":"orch","body":"Result corrected","task":"fix","revision":1}));
    p.write(
        "delivery",
        json!({"actor":"qa","id":"replacement","status":"sent"}),
    );
    p.reject("delivery",json!({"request_id":"late","actor":"qa","id":"replacement","status":"withdrawn","reason":"No"}),"invalid delivery transition");
    p.write("ack", json!({"actor":"orch","id":"replacement"}));
    assert_eq!(
        p.ok("status", json!({}))["result"]["missing_handoffs"],
        json!([])
    );
}

#[test]
fn withdrawal_requires_sender_and_confirmed_non_delivery() {
    let p = Project::new();
    p.init();
    p.write("team", json!({"actor":"orch","id":"eng","lead":"lead"}));
    for id in ["lead", "worker", "qa"] {
        agent(&p, id, "eng");
    }
    for id in ["pending", "failed", "uncertain", "sent"] {
        p.write(
            "message",
            json!({"actor":"worker","id":id,"to":"qa","body":"Check"}),
        );
    }
    p.write(
        "delivery",
        json!({"actor":"worker","id":"failed","status":"failed"}),
    );
    p.write(
        "delivery",
        json!({"actor":"worker","id":"uncertain","status":"uncertain"}),
    );
    p.write(
        "delivery",
        json!({"actor":"worker","id":"sent","status":"sent"}),
    );
    for id in ["uncertain", "sent"] {
        p.reject(
            "delivery",
            json!({"request_id":format!("withdraw-{id}"),"actor":"worker",
            "id":id,"status":"withdrawn","reason":"Obsolete"}),
            "invalid delivery transition",
        );
    }
    p.reject(
        "delivery",
        json!({"request_id":"bad-reason","actor":"worker","id":"pending",
        "status":"withdrawn","reason":"  "}),
        "withdrawal reason required",
    );
    p.reject(
        "delivery",
        json!({"request_id":"extraneous","actor":"worker","id":"pending",
        "status":"failed","reason":"Obsolete"}),
        "reason requires withdrawal",
    );
    p.write("delivery",json!({"actor":"orch","id":"pending","status":"withdrawn","reason":"Cancelled before send"}));
    p.write("delivery",json!({"actor":"worker","id":"failed","status":"withdrawn","reason":"Confirmed non-delivery"}));
    p.reject(
        "delivery",
        json!({"request_id":"reopen","actor":"worker","id":"pending","status":"failed"}),
        "invalid delivery transition",
    );
    let inbox = p.ok("inbox", json!({"actor":"qa"}));
    assert!(inbox["result"].get("pending").is_none());
    assert!(inbox["result"].get("failed").is_none());
    assert!(inbox["result"].get("uncertain").is_some());
    assert!(inbox["result"].get("sent").is_some());
    assert_eq!(
        p.ok("status", json!({}))["result"]["pending"],
        json!(["sent", "uncertain"])
    );
    assert_eq!(
        p.ok("report", json!({}))["result"]["summary"]["messages"]["failed"]["withdrawal_reason"],
        "Confirmed non-delivery"
    );
}

#[test]
fn user_direction_and_stop_notifications_cannot_be_withdrawn() {
    let p = Project::new();
    p.init();
    p.write("team", json!({"actor":"orch","id":"eng","lead":"lead"}));
    for id in ["lead", "worker"] {
        agent(&p, id, "eng");
    }
    p.write(
        "task",
        json!({"actor":"lead","id":"fix","team":"eng","goal":"Fix",
        "scope":"fix","checks":["check"],"deps":[],"budget":3}),
    );
    p.write(
        "assign",
        json!({"actor":"lead","task":"fix","owner":"worker","revision":1}),
    );
    p.write(
        "direction",
        json!({"actor":"user","task":"fix","revision":1,"goal":"New direction","checks":["check"]}),
    );
    p.write("stop", json!({"actor":"user","task":"fix"}));
    for revision in [2, 3] {
        let id = format!("@user/fix/{revision}/worker");
        p.reject(
            "delivery",
            json!({"request_id":format!("withdraw-{revision}"),"actor":"orch",
            "id":id,"status":"withdrawn","reason":"Obsolete"}),
            "user notification cannot be withdrawn",
        );
        assert!(
            p.ok("inbox", json!({"actor":"worker"}))["result"]
                .get(&id)
                .is_some()
        );
    }
    p.write(
        "message",
        json!({"actor":"worker","id":"ordinary","to":"lead","body":"Check"}),
    );
    p.write(
        "delivery",
        json!({"actor":"worker","id":"ordinary","status":"withdrawn","reason":"Never sent"}),
    );
}

#[test]
fn dispatch_intent_id_serializes_competitors_and_preserves_uncertainty() {
    let p = Project::new();
    setup(&p);
    task(&p, "checkout", "engineering", 20, &[]);
    p.write(
        "assign",
        json!({"actor":"eng-lead","task":"checkout","owner":"fixer","revision":1}),
    );
    // The guide requires a shared ID. The ledger cannot identify semantically
    // identical messages with different IDs or control the external host send.
    let barrier = std::sync::Barrier::new(2);
    let results = std::thread::scope(|scope| {
        let workers: Vec<_> = ["eng-lead", "orch"]
            .into_iter()
            .map(|actor| {
                let barrier = &barrier;
                let p = &p;
                scope.spawn(move || {
                    barrier.wait();
                    p.raw(
                        "message",
                        json!({
                            "request_id":format!("dispatch-{actor}"),"actor":actor,
                            "id":"dispatch/checkout/r1","to":"fixer",
                            "body":"Task checkout revision 1: inspect retry behavior"
                        }),
                    )
                })
            })
            .collect();
        workers
            .into_iter()
            .map(|w| w.join().unwrap())
            .collect::<Vec<_>>()
    });
    assert_eq!(
        results
            .iter()
            .filter(|(out, _)| out.status.success())
            .count(),
        1
    );
    assert_eq!(
        results
            .iter()
            .filter(
                |(out, result)| !out.status.success() && result["code"] == "duplicate message id"
            )
            .count(),
        1
    );
    let history = p.ok("history", json!({}));
    let sender = history["result"]
        .as_array()
        .unwrap()
        .iter()
        .map(|e| &e["event"])
        .find(|e| e["op"] == "message" && e["id"] == "dispatch/checkout/r1")
        .unwrap()["actor"]
        .as_str()
        .unwrap();
    p.write(
        "delivery",
        json!({"actor":sender,"id":"dispatch/checkout/r1","status":"uncertain"}),
    );
    p.write(
        "assign",
        json!({"actor":"eng-lead","task":"checkout","owner":"fixer2","revision":2}),
    );
    let context = p.ok("context", json!({"actor":"eng-lead","task":"checkout"}));
    assert_eq!(context["result"]["task"]["revision"], 2);
    assert_eq!(context["result"]["task"]["owner"], "fixer2");
    p.reject(
        "delivery",
        json!({"request_id":"withdraw-uncertain","actor":sender,
        "id":"dispatch/checkout/r1","status":"withdrawn","reason":"Owner changed"}),
        "invalid delivery transition",
    );
    // Synthetic host readback confirms the first send failed before dispatch
    // of the replacement revision. Uncertainty alone cannot authorize it.
    p.write(
        "delivery",
        json!({"actor":sender,"id":"dispatch/checkout/r1","status":"failed"}),
    );
    // A distinct revision can have its own intent after ownership reconciliation.
    p.write(
        "message",
        json!({"actor":"eng-lead","id":"dispatch/checkout/r2",
        "to":"fixer2","body":"Task checkout revision 2: inspect retry behavior"}),
    );
}

#[test]
fn queued_messages_remain_in_inbox_until_attributable_acknowledgment() {
    let p = Project::new();
    setup(&p);
    for id in ["queued-a", "queued-b"] {
        p.write(
            "message",
            json!({"actor":"fixer","id":id,"to":"reviewer",
            "body":format!("Review {id} revision 2")}),
        );
        p.write(
            "delivery",
            json!({"actor":"fixer","id":id,"status":"uncertain"}),
        );
    }
    let before = p.ok("history", json!({}))["sequence"].clone();
    let inbox = p.ok("inbox", json!({"actor":"reviewer"}));
    assert_eq!(inbox["result"]["queued-a"]["status"], "uncertain");
    assert_eq!(inbox["result"]["queued-b"]["status"], "uncertain");
    assert_eq!(p.ok("history", json!({}))["sequence"], before);
    let observation = json!({"message_id":"queued-a","recipient":"reviewer",
        "body":"Review queued-a revision 2","host":"codex",
        "thread":"thread-reviewer","turn":"attributable-send-a"});
    for (field, value) in [
        ("message_id", "queued-b"),
        ("body", "Review queued-b revision 2"),
    ] {
        let mut wrong = observation.clone();
        wrong[field] = json!(value);
        let (out, result) = p.raw(
            "ack",
            json!({"request_id":format!("wrong-{field}"),
            "actor":"reviewer","id":"queued-a","observation":wrong,
            "acknowledgment":"synthetic recipient reply"}),
        );
        assert!(!out.status.success());
        assert_eq!(
            result["code"],
            "receipt does not match message and recipient thread"
        );
    }
    // Only an attributable synthetic host observation permits recording this ack.
    p.write(
        "ack",
        json!({"actor":"reviewer","id":"queued-a","observation":observation,
        "acknowledgment":"synthetic recipient reply in reply-a"}),
    );
    let inbox = p.ok("inbox", json!({"actor":"reviewer"}));
    assert!(inbox["result"].get("queued-a").is_none());
    assert_eq!(inbox["result"]["queued-b"]["status"], "uncertain");
    let mut reused = observation;
    reused["message_id"] = json!("queued-b");
    reused["body"] = json!("Review queued-b revision 2");
    let (out, result) = p.raw(
        "ack",
        json!({"request_id":"reused-turn",
        "actor":"reviewer","id":"queued-b","observation":reused,
        "acknowledgment":"synthetic recipient reply"}),
    );
    assert!(!out.status.success());
    assert_eq!(
        result["code"],
        "host turn already attributed to another message"
    );
    assert_eq!(
        p.ok("inbox", json!({"actor":"reviewer"}))["result"]["queued-b"]["status"],
        "uncertain"
    );
}

#[test]
fn attention_does_not_create_or_repair_project_state() {
    let p = Project::new();
    let (out, result) = p.raw("attention", json!({}));
    assert!(!out.status.success());
    assert_eq!(result["code"], "journal_unavailable");
    assert!(!p.0.join(".amp").exists());
    p.init();
    let registry = p.0.join(".amp/swarm-registry.sqlite3");
    fs::remove_file(&registry).unwrap();
    let pending = p.0.join(".amp/swarm/pending");
    fs::write(&pending, b"interrupted fixture").unwrap();
    let view = p.ok("attention", json!({}));
    assert_eq!(view["sequence"], 1);
    assert_eq!(view["result"]["authorized"], true);
    assert!(!registry.exists());
    assert_eq!(fs::read(pending).unwrap(), b"interrupted fixture");
}
