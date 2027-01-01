//! Explicit, offline task journals. Replay is the only source of state.
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::collections::{BTreeMap as Map, BTreeSet};
use std::fs::OpenOptions;
use std::io::{Read, Write};

const LIMIT: usize = 20;

type Result<T> = std::result::Result<T, &'static str>;

#[derive(Serialize, Deserialize, PartialEq)]
#[serde(deny_unknown_fields)]
struct Entry {
    seq: usize,
    event: Event,
}

#[derive(Serialize, Deserialize, PartialEq)]
#[serde(deny_unknown_fields)]
struct Goal {
    id: String,
    checks: Vec<String>,
}

#[derive(Serialize, Deserialize, PartialEq)]
#[serde(tag = "kind", rename_all = "snake_case", deny_unknown_fields)]
enum Event {
    Start {
        objective: String,
        outcomes: Vec<Goal>,
    },
    Execution {
        task: String,
        turn: String,
        step: String,
        attempt: String,
        operation: String,
        status: String,
        revision: String,
        grant: String,
        evidence: Value,
    },
    Observe {
        fact: String,
        version: usize,
        source: String,
    },
    Change {
        target: String,
    },
    Method {
        outcome: String,
        objective_order: Vec<String>,
        technique: String,
        cross_check: String,
        recovery: String,
    },
    Recommend {
        id: String,
        outcome: String,
        action: String,
        proof: String,
    },
    Act {
        id: String,
    },
    Reject {
        id: String,
        contrary: String,
    },
    Block {
        outcome: String,
        evidence: String,
    },
    Job {
        outcome: String,
        handle: String,
    },
    Finish {
        handle: String,
    },
    Supersede {
        outcome: String,
        reason: String,
    },
    Pause {},
    Resume {},
    Reserve {},
    ConsultIntent {
        receipt: String,
        final_review: bool,
    },
    ConsultResult {
        receipt: String,
        status: String,
        synthetic: bool,
    },
    Reviewed {
        receipt: String,
    },
    Usage {
        receipt: String,
        advice: Option<String>,
        elapsed_ms: u64,
        input_tokens: Option<u64>,
        output_tokens: Option<u64>,
        confirmed_usd: Option<f64>,
    },
}

#[derive(Serialize)]
struct Observation {
    fact: String,
    version: usize,
    source: String,
    seq: usize,
}

#[derive(Default)]
struct State<'a> {
    objective: &'a str,
    goals: &'a [Goal],
    versions: Map<&'a str, usize>,
    evidence: Map<&'a str, Observation>,
    methods: Map<&'a str, &'a Event>,
    advice: Map<&'a str, (&'a str, &'a str, &'a str)>,
    acted: Map<&'a str, usize>,
    rejected: Map<&'a str, &'a str>,
    blocked: Map<&'a str, &'a str>,
    retired: Map<&'a str, &'a str>,
    jobs: Map<&'a str, &'a str>,
    usage: Map<&'a str, &'a Event>,
    execution: Vec<&'a Event>,
    paused: bool,
    reserved: bool,
    receipts: BTreeSet<&'a str>,
    final_started: bool,
    intent: Option<&'a str>,
    result: Option<(&'a str, bool)>,
    reviewed: bool,
}

fn valid(s: &str) -> bool {
    !s.trim().is_empty() && !s.chars().any(char::is_control)
}

fn key(fact: &str) -> &str {
    fact.split('=').next().unwrap()
}

fn target(fact: &str) -> &str {
    key(fact).split('.').next().unwrap()
}

fn check_fact(fact: &str) -> Result<()> {
    if let Some((k, v)) = fact.split_once('=')
        && let Some((t, p)) = k.split_once('.')
        && [t, p, v].into_iter().all(valid)
        && !k.contains(char::is_whitespace)
    {
        return Ok(());
    }
    Err("expected_target.property=value")
}

impl<'a> State<'a> {
    fn version(&self, t: &str) -> usize {
        self.versions.get(t).copied().unwrap_or(1)
    }
    fn proof(&self, fact: &str) -> Option<usize> {
        self.evidence
            .get(key(fact))
            .filter(|o| o.fact == fact)
            .map(|o| o.seq)
    }
    fn active(&self, id: &str) -> bool {
        self.goals.iter().any(|g| g.id == id) && !self.retired.contains_key(id)
    }
    // Invalidate a human disposition permanently, even if the old value returns.
    // Recheck the same review locally. Never renew the allowance.
    fn invalidate(&mut self, affected: impl Fn(&str) -> bool) {
        if self.reviewed
            && (self
                .goals
                .iter()
                .filter(|g| self.active(&g.id))
                .flat_map(|g| &g.checks)
                .any(|fact| affected(fact))
                || self.advice.values().any(|(_, _, proof)| affected(proof))
                || self.rejected.values().any(|fact| affected(fact)))
        {
            self.reviewed = false;
        }
        self.rejected.retain(|_, fact| !affected(fact));
        self.blocked.retain(|_, fact| !affected(fact));
    }
    fn apply(&mut self, entry: &'a Entry) -> Result<()> {
        use Event::*;
        let seq = entry.seq;
        if self.paused
            && !matches!(
                entry.event,
                Resume {}
                    | Change { .. }
                    | Finish { .. }
                    | Usage { .. }
                    | Supersede { .. }
                    | ConsultResult { .. }
            )
        {
            return Err("paused");
        }
        match &entry.event {
            Start {
                objective,
                outcomes,
            } if seq == 1 && valid(objective) && !outcomes.is_empty() => {
                let mut ids = BTreeSet::new();
                for g in outcomes {
                    if !valid(&g.id) || !ids.insert(&g.id) || g.checks.is_empty() {
                        return Err("invalid_outcomes");
                    }
                    let mut keys = BTreeSet::new();
                    for fact in &g.checks {
                        check_fact(fact)?;
                        if !keys.insert(key(fact)) {
                            return Err("duplicate_property");
                        }
                        self.versions.insert(target(fact), 1);
                    }
                }
                self.objective = objective;
                self.goals = outcomes;
            }
            _ if self.goals.is_empty() => return Err("start_required"),
            Execution {
                task,
                turn,
                step,
                attempt,
                operation,
                status,
                revision,
                grant,
                evidence,
            } if [
                task, turn, step, attempt, operation, status, revision, grant,
            ]
            .iter()
            .all(|s| valid(s) && s.len() <= 128)
                && evidence.is_object() =>
            {
                if let Some(Execution {
                    task: original,
                    grant: auth,
                    ..
                }) = self.execution.first()
                    && (original != task || auth != grant)
                {
                    return Err("execution_scope_changed");
                }
                self.execution.push(&entry.event);
            }
            Observe {
                fact,
                version,
                source,
            } if valid(source) => {
                check_fact(fact)?;
                if *version != self.version(target(fact)) {
                    return Err("wrong_version");
                }
                if let Some(old) = self.evidence.get(key(fact))
                    && old.fact != *fact
                {
                    self.invalidate(|f| key(f) == key(fact));
                }
                self.evidence.insert(
                    key(fact),
                    Observation {
                        fact: fact.clone(),
                        version: *version,
                        source: source.clone(),
                        seq,
                    },
                );
            }
            Change { target: t } if valid(t) && !t.contains(['.', '=']) => {
                *self.versions.entry(t).or_insert(1) += 1;
                self.evidence.retain(|k, _| target(k) != t);
                self.invalidate(|f| target(f) == t);
            }
            Method {
                outcome,
                objective_order,
                technique,
                cross_check,
                recovery,
            } if self.active(outcome)
                && !objective_order.is_empty()
                && objective_order.iter().all(|v| valid(v))
                && [technique, cross_check, recovery].iter().all(|v| valid(v)) =>
            {
                self.methods.insert(outcome, &entry.event);
            }
            Recommend {
                id,
                outcome,
                action,
                proof,
            } if valid(id)
                && valid(action)
                && self.active(outcome)
                && !self.advice.contains_key(id.as_str()) =>
            {
                check_fact(proof)?;
                self.advice.insert(id, (outcome, action, proof));
            }
            Act { id }
                if self
                    .advice
                    .get(id.as_str())
                    .is_some_and(|(o, _, _)| self.active(o)) =>
            {
                self.acted.insert(id, seq);
                self.rejected.remove(id.as_str());
            }
            Reject { id, contrary }
                if self.advice.contains_key(id.as_str()) && self.proof(contrary).is_some() =>
            {
                self.rejected.insert(id, contrary);
            }
            Block { outcome, evidence }
                if self.active(outcome) && self.proof(evidence).is_some() =>
            {
                self.blocked.insert(outcome, evidence);
            }
            Job { outcome, handle }
                if self.active(outcome)
                    && valid(handle)
                    && !self.jobs.contains_key(handle.as_str())
                    && !self.jobs.values().any(|o| *o == outcome) =>
            {
                self.jobs.insert(handle, outcome);
            }
            Finish { handle } if self.jobs.remove(handle.as_str()).is_some() => {}
            Supersede { outcome, reason } if self.active(outcome) && valid(reason) => {
                self.retired.insert(outcome, reason);
            }
            Pause {} => self.paused = true,
            Resume {} if self.paused => self.paused = false,
            Reserve {} if !self.reserved && self.allowance() != "unknown" => {
                self.reserved = true;
            }
            ConsultIntent {
                receipt,
                final_review,
            } if valid(receipt) => {
                if self.final_started
                    || self.allowance() == "unknown"
                    || self.receipts.contains(receipt.as_str())
                    || (!final_review && self.remaining() == 0)
                {
                    return Err("consultation_spent");
                }
                if *final_review && !self.reserved {
                    return Err("reservation_mismatch");
                }
                let state = self.summary(seq - 1);
                if state["decision"] == "COMPLETE" {
                    return Err("task_complete");
                }
                if *final_review && state["next"]["final_review"] != true {
                    return Err("review_not_ready");
                }
                self.final_started = *final_review;
                if !final_review {
                    self.receipts.insert(receipt);
                }
                self.result = None;
                self.intent = Some(receipt);
            }
            ConsultResult {
                receipt,
                status,
                synthetic,
            } if self.intent == Some(receipt)
                && self.result.is_none()
                && matches!(
                    status.as_str(),
                    "completed"
                        | "abstained"
                        | "insufficient"
                        | "failed"
                        | "incomplete"
                        | "uncertain"
                ) =>
            {
                self.result = Some((status, *synthetic));
            }
            Reviewed { receipt }
                if self.reserved
                    && !self.reviewed
                    && self.intent == Some(receipt)
                    && self.result == Some(("completed", false))
                    && self.summary(seq - 1)["next"]["verify_review"] == *receipt =>
            {
                self.reviewed = true;
            }
            Usage {
                receipt,
                advice,
                confirmed_usd,
                ..
            } if valid(receipt)
                && advice
                    .as_ref()
                    .is_none_or(|id| self.advice.contains_key(id.as_str()))
                && confirmed_usd.is_none_or(|cost| cost >= 0.)
                && !self.usage.contains_key(receipt.as_str()) =>
            {
                if !self.final_started || self.intent != Some(receipt) {
                    self.receipts.insert(receipt);
                }
                self.usage.insert(receipt, &entry.event);
            }
            _ => return Err("invalid_transition"),
        }
        Ok(())
    }

    fn remaining(&self) -> usize {
        LIMIT.saturating_sub(self.receipts.len())
    }

    fn allowance(&self) -> &'static str {
        match self.result {
            Some(("uncertain", _)) => "unknown",
            None if self.intent.is_some() => "unknown",
            _ if self.final_started => "spent",
            _ if self.reserved => "reserved",
            _ if self.remaining() == 0 => "spent",
            _ => "available",
        }
    }

    fn totals(&self) -> Value {
        let mut elapsed = 0u128;
        let mut tokens = Some(0u128);
        let mut usd = Some(0.0);
        for event in self.usage.values() {
            if let Event::Usage {
                elapsed_ms,
                input_tokens,
                output_tokens,
                confirmed_usd,
                ..
            } = event
            {
                elapsed += u128::from(*elapsed_ms);
                tokens = tokens.and_then(|n| {
                    Some(n + u128::from((*input_tokens)?) + u128::from((*output_tokens)?))
                });
                usd = usd.and_then(|n| Some(n + (*confirmed_usd)?));
            }
        }
        json!({"receipts":self.usage.len(),"elapsed_ms":u64::try_from(elapsed).ok(),
               "tokens":tokens.and_then(|n|u64::try_from(n).ok()),"confirmed_usd":usd})
    }

    fn summary(&self, seq: usize) -> Value {
        let mut outcomes = Map::new();
        let mut advice = Map::new();
        let mut next = None;
        let mut blocked = false;
        let mut accepted = 0;
        for goal in self.goals {
            let id = goal.id.as_str();
            // Ordered checks must follow the latest successful prerequisite.
            let mut previous = 0;
            let missing = goal.checks.iter().find(|f| {
                if let Some(at) = self.proof(f)
                    && at > previous
                {
                    previous = at;
                    false
                } else {
                    true
                }
            });
            let blocker = self.blocked.get(id).filter(|f| self.proof(f).is_some());
            let job = self.jobs.iter().find(|(_, o)| **o == id).map(|(h, _)| h);
            let status = if !self.active(id) {
                "superseded"
            } else if let Some(check) = missing {
                if blocker.is_some() {
                    blocked = true;
                    "blocked"
                } else if job.is_some() {
                    "running"
                } else {
                    next.get_or_insert(
                        json!({"outcome":id,"check":check,"version":self.version(target(check))}),
                    );
                    "pending"
                }
            } else {
                accepted += 1;
                "verified"
            };
            outcomes.insert(id,json!({"status":status,"checks":goal.checks,"missing":missing,"blocker":blocker,"superseded_by":self.retired.get(id)}));
        }
        for (&id, &(outcome, action, proof)) in &self.advice {
            let contrary = self.rejected.get(id).filter(|f| self.proof(f).is_some());
            let acted = self.acted.get(id);
            let status = if !self.active(outcome) {
                "superseded"
            } else if contrary.is_some() {
                "justified rejection"
            } else if acted.is_some_and(|at| self.proof(proof).is_some_and(|p| p > *at)) {
                "verified"
            } else if outcomes[outcome]["status"] == "blocked" {
                "blocked"
            } else {
                if outcomes[outcome]["status"] != "running" {
                    next.get_or_insert(json!({"outcome":outcome,"review_advice":id,"proof":proof}));
                }
                "pending"
            };
            advice.insert(id,json!({"outcome":outcome,"action":action,"proof":proof,"acted_at":acted,"contrary":contrary,"status":status}));
        }
        if let Some((handle, outcome)) = self.jobs.first_key_value() {
            next.get_or_insert(json!({"reconcile":handle,"outcome":outcome}));
        }
        if self.reserved && !self.reviewed && next.is_none() && !blocked {
            match (self.allowance(), self.result) {
                ("reserved", _) => next = Some(json!({"final_review":true})),
                (_, Some(("completed", false))) => {
                    next = Some(json!({"verify_review":self.intent}))
                }
                _ => blocked = true,
            }
        }
        let decision = if self.paused {
            next = None;
            "PAUSED"
        } else if next.is_some() {
            "CONTINUE"
        } else if blocked {
            "BLOCKED"
        } else {
            "COMPLETE"
        };
        json!({"schema_version":1,"seq":seq,"objective":self.objective,"decision":decision,
            "consultation":{"remaining":self.remaining(),"allowance":self.allowance(),"receipt":self.intent,
                "status":self.result.map(|r|r.0),"synthetic":self.result.map(|r|r.1),
                "final_required":self.reserved,"reviewed":self.reviewed},
            "next":next,"outcomes":outcomes,"accepted":accepted,"requested":self.goals.len(),
            "advice":advice,"jobs":self.jobs,"versions":self.versions,"evidence":self.evidence,"usage":self.usage,
            "execution":self.execution,"methods":self.methods,"totals":self.totals()})
    }
}

enum Update {
    Show,
    Append(Entry),
    Dispatch(Event),
}

fn journal(args: &[String]) -> Result<Value> {
    match args {
        [cmd, path] if cmd == "show" => access(path, Update::Show, None),
        [cmd, path, flag, input] if cmd == "append" && flag == "--request" => {
            let entry: Entry = serde_json::from_slice(&crate::read_input(input, crate::LIMIT)?)
                .map_err(|_| "invalid_event")?;
            access(path, Update::Append(entry), None)
        }
        _ => Err("invalid_arguments"),
    }
}

pub fn begin(path: &str, marker: &str, receipt: &str, final_review: bool) -> Result<()> {
    let event = Event::ConsultIntent {
        receipt: receipt.into(),
        final_review,
    };
    access(path, Update::Dispatch(event), Some(marker)).map(|_| ())
}

pub fn finish(path: &str, receipt: &crate::contract::Receipt<'_>) -> Result<()> {
    let event = Event::ConsultResult {
        receipt: receipt.receipt_id.into(),
        status: receipt.outcome.into(),
        synthetic: receipt.synthetic,
    };
    access(path, Update::Dispatch(event), None).map(|_| ())
}

fn access(path: &str, update: Update, marker: Option<&str>) -> Result<Value> {
    let mut options = OpenOptions::new();
    options
        .read(true)
        .write(!matches!(update, Update::Show))
        .create(matches!(update, Update::Append(Entry { seq: 1, .. })));
    #[cfg(unix)]
    {
        use std::os::unix::fs::OpenOptionsExt;
        options.mode(0o600);
    }
    let mut file = options.open(path).map_err(|_| "journal_unavailable")?;
    if !file.metadata().is_ok_and(|m| m.is_file()) {
        return Err("not_regular_file");
    }
    file.try_lock().map_err(|_| "journal_busy")?;
    let mut bytes = Vec::new();
    const MAX: usize = 32 * crate::LIMIT;
    (&mut file)
        .take((MAX + 1) as u64)
        .read_to_end(&mut bytes)
        .map_err(|_| "read_failed")?;
    if bytes.len() > MAX {
        return Err("journal_full");
    }
    if !bytes.is_empty() && !bytes.ends_with(b"\n") {
        return Err("incomplete_tail");
    }
    let mut entries = Vec::new();
    for line in bytes.split_inclusive(|b| *b == b'\n') {
        let entry: Entry = serde_json::from_slice(line).map_err(|_| "corrupt_record")?;
        if entry.seq != entries.len() + 1 {
            return Err("sequence_gap");
        }
        entries.push(entry);
    }
    let mut pending = None;
    let request = match update {
        Update::Show => None,
        Update::Append(entry) => Some(entry),
        Update::Dispatch(event) => Some(Entry {
            seq: entries.len() + 1,
            event,
        }),
    };
    if let Some(entry) = request {
        if entry.seq == entries.len() + 1 {
            let mut line = serde_json::to_vec(&entry).map_err(|_| "serialization_failed")?;
            line.push(b'\n');
            if bytes.len() + line.len() > MAX {
                return Err("journal_full");
            }
            pending = Some(line);
            entries.push(entry);
        } else if entries.last() != Some(&entry) {
            return Err("sequence_conflict");
        }
    }
    if entries.is_empty() {
        return Err("empty_journal");
    }
    let mut state = State::default();
    for entry in &entries {
        state.apply(entry)?;
    }
    if let Some(line) = pending {
        if let Some(path) = marker {
            crate::review::claim(path, state.intent.ok_or("missing_intent")?)?;
        }
        file.write_all(&line)
            .and_then(|_| file.sync_all())
            .map_err(|_| "write_failed")?;
    }
    Ok(state.summary(entries.len()))
}

pub fn run(args: &[String]) -> u8 {
    match journal(args) {
        Ok(value) => {
            if crate::emit(&value) {
                0
            } else {
                9
            }
        }
        Err(reason) => {
            crate::emit(&json!({"status":"invalid","reason":reason}));
            2
        }
    }
}
