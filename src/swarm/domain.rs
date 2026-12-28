use serde::{Deserialize, Serialize};
use serde_json::Value;
use std::collections::{BTreeMap, BTreeSet};

type Map<T> = BTreeMap<String, T>;
#[derive(Clone, Debug, Default, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Grant {
    pub(super) actions: Vec<String>,
    pub(super) models: Vec<String>,
    pub(super) max_agents: u64,
    pub(super) budget: u64,
    pub(super) expires: Option<u64>,
}
#[derive(Clone, Debug, Serialize)]
pub(super) struct Agent {
    pub(super) role: String,
    pub(super) team: String,
    pub(super) host: String,
    pub(super) thread: String,
    pub(super) model: String,
    pub(super) active: bool,
    pub(super) last_seen: u64,
}
#[derive(Clone, Debug, Serialize)]
pub(super) struct Team {
    pub(super) lead: String,
    pub(super) parent: Option<String>,
}
#[derive(Clone, Debug, Serialize, PartialEq)]
#[serde(rename_all = "snake_case")]
pub(super) enum Status {
    Open,
    Assigned,
    Blocked,
    Submitted,
    Verified,
    Stopped,
}
#[derive(Clone, Debug, Serialize)]
pub(super) struct Task {
    pub(super) team: String,
    pub(super) goal: String,
    pub(super) scope: String,
    pub(super) checks: Vec<String>,
    pub(super) deps: Vec<String>,
    pub(super) budget: u64,
    pub(super) spent: u64,
    pub(super) owner: Option<String>,
    pub(super) reviewer: Option<String>,
    pub(super) user_stopped: bool,
    pub(super) revision: u64,
    pub(super) status: Status,
    pub(super) evidence: Vec<String>,
    pub(super) verification: Vec<String>,
    pub(super) verifier: Option<String>,
    pub(super) verification_epoch: u64,
    pub(super) blocker: Option<String>,
    pub(super) updated_at: u64,
}
#[derive(Clone, Debug, Serialize)]
pub(super) struct Message {
    pub(super) from: String,
    pub(super) to: String,
    pub(super) body: String,
    pub(super) status: String,
    pub(super) task: Option<String>,
    pub(super) revision: Option<u64>,
    pub(super) verification_epoch: Option<u64>,
    pub(super) updated_at: u64,
    pub(super) delivery_observation: Option<Observation>,
    pub(super) ack_observation: Option<Observation>,
    pub(super) ack_recorded_by: Option<String>,
    pub(super) acknowledgment: Option<String>,
    pub(super) withdrawal_reason: Option<String>,
}
#[derive(Clone, Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Observation {
    message_id: String,
    recipient: String,
    body: String,
    host: String,
    thread: String,
    turn: String,
}
#[derive(Clone, Debug, Serialize)]
pub(super) struct Approval {
    pub(super) actor: String,
    pub(super) action: String,
    pub(super) scope: String,
    pub(super) grant_revision: u64,
    pub(super) revision: u64,
    pub(super) at: u64,
}
#[derive(Clone, Debug, Serialize)]
pub(super) struct Lease {
    pub(super) run: String,
    pub(super) until: u64,
}
#[derive(Clone, Debug, Default, Serialize)]
pub(super) struct State {
    pub(super) project: String,
    pub(super) orchestrator: String,
    pub(super) grant: Grant,
    pub(super) grant_revision: u64,
    pub(super) revoked: bool,
    pub(super) teams: Map<Team>,
    pub(super) agents: Map<Agent>,
    pub(super) tasks: Map<Task>,
    pub(super) messages: Map<Message>,
    pub(super) approvals: Map<Approval>,
    pub(super) online: bool,
    pub(super) spent: u64,
    pub(super) updated_at: u64,
    pub(super) lease: Option<Lease>,
    pub(super) runs: BTreeSet<String>,
}

#[derive(Deserialize)]
#[serde(tag = "op", rename_all = "snake_case", deny_unknown_fields)]
enum Event {
    Init {
        project: String,
        orchestrator: String,
        grant: Grant,
        host: Option<String>,
        thread: Option<String>,
        model: Option<String>,
    },
    Bind {
        actor: String,
        host: String,
        thread: String,
        model: String,
    },
    Team {
        actor: String,
        id: String,
        lead: String,
        previous_lead: Option<String>,
        parent: Option<String>,
    },
    Agent {
        actor: String,
        id: String,
        role: String,
        team: String,
        host: String,
        thread: String,
        model: String,
    },
    Task {
        actor: String,
        id: String,
        team: String,
        goal: String,
        scope: String,
        checks: Vec<String>,
        deps: Vec<String>,
        budget: u64,
    },
    Assign {
        actor: String,
        task: String,
        owner: String,
        revision: u64,
        reviewer: Option<String>,
    },
    Submit {
        actor: String,
        task: String,
        revision: u64,
        evidence: Vec<String>,
    },
    Verify {
        actor: String,
        task: String,
        revision: u64,
        passed: bool,
        evidence: Vec<String>,
    },
    Approve {
        revision: Option<u64>,
        actor: String,
        id: String,
        action: String,
        scope: String,
    },
    Message {
        actor: String,
        id: String,
        to: String,
        body: String,
        task: Option<String>,
        revision: Option<u64>,
    },
    Delivery {
        actor: String,
        id: String,
        status: String,
        observation: Option<Observation>,
        reason: Option<String>,
    },
    Ack {
        actor: String,
        id: String,
        observation: Option<Observation>,
        acknowledgment: Option<String>,
    },
    Outage {
        actor: String,
    },
    Reconcile {
        actor: String,
    },
    Stop {
        actor: String,
        task: String,
    },
    Resume {
        actor: String,
        task: String,
    },
    Revoke {
        actor: String,
    },
    Grant {
        actor: String,
        grant: Grant,
    },
    Budget {
        actor: String,
        task: String,
        revision: u64,
        budget: u64,
    },
    Spend {
        revision: Option<u64>,
        actor: String,
        task: String,
        amount: u64,
    },
    Block {
        revision: Option<u64>,
        actor: String,
        task: String,
        reason: String,
    },
    Direction {
        revision: u64,
        actor: String,
        task: String,
        goal: String,
        checks: Vec<String>,
    },
    Tick {
        actor: String,
    },
    Renew {
        actor: String,
        agent: String,
    },
    Retire {
        actor: String,
        agent: String,
    },
    Begin {
        actor: String,
        run: String,
    },
    End {
        actor: String,
        run: String,
    },
}
fn require(ok: bool, reason: &str) -> Result<(), String> {
    if ok { Ok(()) } else { Err(reason.to_owned()) }
}
fn nonempty(s: &str) -> bool {
    !s.trim().is_empty()
}
fn valid(xs: &[String]) -> bool {
    !xs.is_empty() && xs.iter().all(|s| nonempty(s))
}
impl Grant {
    fn validate(&self, now: u64) -> Result<(), String> {
        require(
            valid(&self.actions) && valid(&self.models) && self.max_agents > 0,
            "invalid grant",
        )?;
        require(self.expires.is_none_or(|t| t > now), "grant expired")
    }
    fn permits(&self, action: &str) -> bool {
        self.actions.iter().any(|s| s == "*" || s == action)
    }
}
impl State {
    // New writes require provenance. Replay retains compatibility with older
    // journal entries that predate recipient observations.
    pub(super) fn apply_new(&mut self, event: Value, now: u64) -> Result<(), String> {
        let op = event["op"].as_str().unwrap_or("");
        let sent = op == "delivery" && event["status"] == "sent";
        if op == "ack" || sent {
            require(
                event["observation"].is_object(),
                "recipient observation required",
            )?;
        } else if op == "delivery" {
            require(
                event["observation"].is_null(),
                "observation requires confirmed delivery",
            )?;
        }
        self.apply(event, now)
    }
    pub(super) fn apply(&mut self, mut event: Value, now: u64) -> Result<(), String> {
        require(now >= self.updated_at, "time moved backwards")?;
        let is_lease = matches!(
            event.get("op").and_then(Value::as_str),
            Some("begin" | "end")
        );
        let run = if is_lease {
            None
        } else {
            event.as_object_mut().and_then(|o| o.remove("run"))
        };
        let op = event.get("op").and_then(Value::as_str).unwrap_or("");
        let actor = event.get("actor").and_then(Value::as_str).unwrap_or("");
        if !matches!(op, "begin" | "end")
            && actor == self.orchestrator
            && !self.orchestrator.is_empty()
        {
            if let Some(token) = run.as_ref() {
                require(
                    self.lease
                        .as_ref()
                        .is_some_and(|l| l.until > now && token.as_str() == Some(&l.run)),
                    "stale management run",
                )?;
            } else {
                require(
                    self.lease.as_ref().is_none_or(|l| l.until <= now),
                    "management run token required",
                )?;
            }
        } else if !matches!(op, "begin" | "end") {
            require(run.is_none(), "unexpected management run token")?;
        } else {
            if let Some(token) = run.as_ref() {
                require(token.as_str().is_some(), "invalid run token")?;
            }
        }
        let event: Event =
            serde_json::from_value(event).map_err(|e| format!("invalid event: {e}"))?;
        let mut next = self.clone();
        next.transition(event, now)?;
        next.updated_at = now;
        *self = next;
        Ok(())
    }
    fn agent(&self, id: &str) -> Result<&Agent, String> {
        self.agents
            .get(id)
            .filter(|a| a.active)
            .ok_or_else(|| "unknown or inactive agent".into())
    }
    fn validate_observation(&self, id: &str, o: &Observation) -> Result<(), String> {
        let m = self.messages.get(id).ok_or("unknown message")?;
        let recipient = self.agent(&m.to)?;
        require(
            o.message_id == id
                && o.recipient == m.to
                && o.body == m.body
                && o.host == recipient.host
                && o.thread == recipient.thread
                && nonempty(&o.turn),
            "receipt does not match message and recipient thread",
        )?;
        require(
            m.delivery_observation
                .as_ref()
                .is_none_or(|prior| prior.turn == o.turn),
            "receipt turn differs from recorded delivery",
        )?;
        require(
            !self.messages.iter().any(|(other_id, other)| {
                other_id != id
                    && [
                        other.delivery_observation.as_ref(),
                        other.ack_observation.as_ref(),
                    ]
                    .into_iter()
                    .flatten()
                    .any(|prior| {
                        prior.host == o.host && prior.thread == o.thread && prior.turn == o.turn
                    })
            }),
            "host turn already attributed to another message",
        )
    }
    fn allowed(&self, actor: &str, op: &str, now: u64) -> Result<(), String> {
        self.agent(actor)?;
        require(
            !self.revoked && self.grant.expires.is_none_or(|t| t > now),
            "grant unavailable",
        )?;
        require(self.grant.permits(op), "operation outside grant")
    }
    fn manager(&self, actor: &str, team: &str) -> bool {
        actor == self.orchestrator || self.teams.get(team).is_some_and(|t| t.lead == actor)
    }
    fn task(&self, id: &str) -> Result<&Task, String> {
        self.tasks.get(id).ok_or_else(|| "unknown task".into())
    }
    pub(super) fn handoff_recipient<'a>(
        &'a self,
        task: &'a Task,
        verifier: &'a str,
    ) -> Option<&'a str> {
        if verifier == self.orchestrator {
            return task.owner.as_deref();
        }
        let team = self.teams.get(&task.team)?;
        if let Some(parent) = &team.parent {
            if verifier != team.lead {
                return Some(&team.lead);
            }
            let mut ancestor = Some(parent.as_str());
            while let Some(id) = ancestor {
                let parent_team = self.teams.get(id)?;
                if parent_team.lead != verifier {
                    return Some(&parent_team.lead);
                }
                ancestor = parent_team.parent.as_deref();
            }
        }
        Some(&self.orchestrator)
    }

    pub(super) fn result_handoff(&self, id: &str, t: &Task) -> Option<(&String, &Message)> {
        let verifier = t.verifier.as_ref()?;
        let recipient = self.handoff_recipient(t, verifier)?;
        self.messages.iter().find(|(_, m)| {
            m.status != "withdrawn"
                && m.task.as_deref() == Some(id)
                && m.revision == Some(t.revision)
                && m.verification_epoch == Some(t.verification_epoch)
                && &m.from == verifier
                && m.to == recipient
        })
    }
    fn allocated(&self) -> u128 {
        self.tasks
            .values()
            .map(|t| {
                if t.status == Status::Verified {
                    t.spent as u128
                } else {
                    t.budget as u128
                }
            })
            .sum()
    }
    fn ready(&self, t: &Task) -> bool {
        t.deps.iter().all(|d| {
            self.tasks
                .get(d)
                .is_some_and(|t| t.status == Status::Verified)
        })
    }
    fn revision(&self, id: &str, rev: u64) -> Result<(), String> {
        require(self.task(id)?.revision == rev, "stale assignment revision")
    }
    fn can_reopen(&self, task: &str) -> bool {
        let mut affected = BTreeSet::from([task.to_owned()]);
        loop {
            let next: Vec<_> = self
                .tasks
                .iter()
                .filter(|(id, t)| {
                    !affected.contains(*id) && t.deps.iter().any(|d| affected.contains(d))
                })
                .map(|(id, _)| id.clone())
                .collect();
            if next.is_empty() {
                break;
            }
            affected.extend(next);
        }
        let mut scopes = BTreeSet::new();
        if !affected
            .iter()
            .all(|id| scopes.insert(&self.tasks[id].scope))
        {
            return false;
        }
        !affected.iter().any(|id| {
            self.tasks.iter().any(|(other, t)| {
                !affected.contains(other)
                    && t.scope == self.tasks[id].scope
                    && t.status != Status::Verified
            })
        })
    }
    fn invalidate_dependents(&mut self, task: &str, now: u64) {
        let mut affected = BTreeSet::from([task.to_owned()]);
        loop {
            let next: Vec<_> = self
                .tasks
                .iter()
                .filter(|(id, t)| {
                    !affected.contains(*id) && t.deps.iter().any(|d| affected.contains(d))
                })
                .map(|(id, _)| id.clone())
                .collect();
            if next.is_empty() {
                break;
            }
            for id in next {
                affected.insert(id.clone());
                let t = self.tasks.get_mut(&id).unwrap();
                t.revision += 1;
                if t.status != Status::Stopped {
                    t.status = Status::Blocked;
                    t.blocker = Some("Dependency changed".into());
                }
                t.evidence.clear();
                t.verification.clear();
                t.verifier = None;
                t.updated_at = now;
                self.notify_user(&id, now, "Dependency changed. Reconcile this assignment.");
            }
        }
    }
    fn notify_user(&mut self, task: &str, now: u64, body: &str) {
        let t = &self.tasks[task];
        let mut targets = BTreeSet::from([self.orchestrator.clone()]);
        if let Some(owner) = &t.owner {
            targets.insert(owner.clone());
        }
        if let Some(team) = self.teams.get(&t.team) {
            targets.insert(team.lead.clone());
        }
        for to in targets {
            if self.agents.get(&to).is_some_and(|a| a.active) {
                let id = format!("@user/{task}/{}/{to}", t.revision);
                self.messages.insert(
                    id,
                    Message {
                        from: "user".into(),
                        to,
                        body: body.into(),
                        task: None,
                        revision: None,
                        verification_epoch: None,
                        status: "pending".into(),
                        updated_at: now,
                        delivery_observation: None,
                        ack_observation: None,
                        ack_recorded_by: None,
                        acknowledgment: None,
                        withdrawal_reason: None,
                    },
                );
            }
        }
    }
    fn transition(&mut self, event: Event, now: u64) -> Result<(), String> {
        if let Event::Init {
            project,
            orchestrator,
            grant,
            host,
            thread,
            model,
        } = event
        {
            require(self.project.is_empty(), "project already initialized")?;
            require(
                nonempty(&project) && nonempty(&orchestrator) && orchestrator != "user",
                "invalid project or orchestrator",
            )?;
            grant.validate(now)?;
            let host = host.unwrap_or_else(|| "local".into());
            let thread = thread.unwrap_or_else(|| orchestrator.clone());
            let model = model.unwrap_or_else(|| grant.models[0].clone());
            require(
                nonempty(&host) && nonempty(&thread) && grant.models.contains(&model),
                "invalid orchestrator identity",
            )?;
            self.project = project;
            self.orchestrator = orchestrator.clone();
            self.grant = grant;
            self.grant_revision = 1;
            self.online = true;
            self.agents.insert(
                orchestrator.clone(),
                Agent {
                    role: "Swarm Orchestrator".into(),
                    team: String::new(),
                    host,
                    thread,
                    model,
                    active: true,
                    last_seen: now,
                },
            );
            return Ok(());
        }
        require(!self.project.is_empty(), "project not initialized")?;
        match event {
            Event::Init { .. } => unreachable!(),
            Event::Grant { actor, grant } => {
                require(actor == "user", "user direction required")?;
                grant.validate(now)?;
                require(
                    self.agents.values().filter(|a| a.active).count() as u64 <= grant.max_agents,
                    "grant below active staffing",
                )?;
                require(self.spent <= grant.budget, "grant below spending")?;
                require(
                    self.agents
                        .values()
                        .filter(|a| a.active)
                        .all(|a| grant.models.contains(&a.model)),
                    "grant excludes active model",
                )?;
                let allocated = self.allocated();
                require(
                    allocated <= grant.budget as u128,
                    "grant below allocated budget",
                )?;
                self.grant = grant;
                self.grant_revision += 1;
                self.revoked = false;
                self.lease = None;
            }
            Event::Revoke { actor } => {
                require(actor == "user", "user direction required")?;
                self.revoked = true;
                self.grant_revision += 1;
                self.lease = None;
            }
            Event::Bind {
                actor,
                host,
                thread,
                model,
            } => {
                require(
                    !self.revoked && self.grant.expires.is_none_or(|t| t > now),
                    "grant unavailable",
                )?;
                require(actor == self.orchestrator, "orchestrator identity required")?;
                let root = self.agent(&actor)?;
                require(
                    root.host == "local" && root.thread == actor,
                    "identity already bound",
                )?;
                require(
                    nonempty(&host)
                        && host != "local"
                        && nonempty(&thread)
                        && self.grant.models.contains(&model),
                    "invalid orchestrator identity",
                )?;
                require(
                    !self
                        .agents
                        .iter()
                        .any(|(id, a)| id != &actor && a.host == host && a.thread == thread),
                    "thread already registered",
                )?;
                let root = self.agents.get_mut(&actor).unwrap();
                root.host = host;
                root.thread = thread;
                root.model = model;
            }
            Event::Begin { actor, run } => {
                self.allowed(&actor, "begin", now)?;
                require(
                    actor == self.orchestrator && nonempty(&run),
                    "invalid management run",
                )?;
                require(
                    self.lease.as_ref().is_none_or(|l| l.until <= now) && !self.runs.contains(&run),
                    "management run already active or reused",
                )?;
                self.runs.insert(run.clone());
                self.lease = Some(Lease {
                    run,
                    until: now.saturating_add(900),
                });
            }
            Event::End { actor, run } => {
                self.allowed(&actor, "end", now)?;
                require(
                    actor == self.orchestrator
                        && self
                            .lease
                            .as_ref()
                            .is_some_and(|l| l.run == run && l.until > now),
                    "stale management run",
                )?;
                self.lease = None;
            }
            Event::Stop { actor, task } => {
                if actor != "user" {
                    self.allowed(&actor, "stop", now)?;
                    let t = self.task(&task)?;
                    require(
                        t.owner.as_deref() == Some(&actor) || self.manager(&actor, &t.team),
                        "not task authority",
                    )?;
                }
                let t = self.tasks.get_mut(&task).ok_or("unknown task")?;
                require(
                    t.status != Status::Verified,
                    "verified task cannot be stopped",
                )?;
                require(
                    t.status != Status::Stopped || actor == "user",
                    "task already stopped",
                )?;
                t.status = Status::Stopped;
                t.user_stopped |= actor == "user";
                t.revision += 1;
                t.updated_at = now;
                self.invalidate_dependents(&task, now);
                if actor == "user" {
                    self.notify_user(
                        &task,
                        now,
                        "User stopped this task. Reconcile affected dependencies.",
                    );
                }
            }
            Event::Resume { actor, task } => {
                if actor != "user" {
                    self.allowed(&actor, "resume", now)?;
                    require(
                        self.manager(&actor, &self.task(&task)?.team),
                        "not task manager",
                    )?;
                }
                let t = self.tasks.get_mut(&task).ok_or("unknown task")?;
                require(t.status == Status::Stopped, "task not stopped")?;
                require(
                    !t.user_stopped || actor == "user",
                    "user stop requires user resume",
                )?;
                t.user_stopped = false;
                t.revision += 1;
                t.status = Status::Open;
                t.owner = None;
                t.reviewer = None;
                t.evidence.clear();
                t.verification.clear();
                t.verifier = None;
                t.blocker = None;
                t.updated_at = now;
                if actor == "user" {
                    self.notify_user(
                        &task,
                        now,
                        "User resumed this task. Reconcile assignment and dependencies.",
                    );
                }
            }
            Event::Team {
                actor,
                id,
                lead,
                previous_lead,
                parent,
            } => {
                self.allowed(&actor, "team", now)?;
                require(self.online, "team changes require online manager")?;
                require(
                    nonempty(&id) && nonempty(&lead) && lead != "user",
                    "invalid team",
                )?;
                if let Some(previous) = previous_lead {
                    require(
                        actor == self.orchestrator && lead == actor && parent.is_none(),
                        "only orchestrator can assume root leadership",
                    )?;
                    let current = self.teams.get(&id).ok_or("unknown team")?;
                    require(
                        current.parent.is_none() && current.lead == previous && previous != lead,
                        "expected a different current root lead",
                    )?;
                } else {
                    require(!self.teams.contains_key(&id), "team already exists")?;
                }
                if let Some(ref parent_id) = parent {
                    let parent_team = self.teams.get(parent_id).ok_or("unknown parent team")?;
                    let leader = self.agent(&lead)?;
                    require(
                        self.manager(&actor, parent_id)
                            || (actor == lead && leader.team == *parent_id),
                        "team changes require parent manager or member lead",
                    )?;
                    require(
                        lead == self.orchestrator
                            || leader.team == *parent_id
                            || parent_team.lead == lead,
                        "child lead outside parent team",
                    )?;
                } else {
                    require(
                        actor == self.orchestrator,
                        "root team requires orchestrator",
                    )?;
                    require(
                        lead == self.orchestrator || !self.agents.contains_key(&lead),
                        "root lead already registered",
                    )?;
                    require(
                        !self
                            .teams
                            .values()
                            .any(|t| t.parent.is_none() && t.lead == lead),
                        "root lead already assigned",
                    )?;
                }
                self.teams.insert(id, Team { lead, parent });
            }
            Event::Agent {
                actor,
                id,
                role,
                team,
                host,
                thread,
                model,
            } => {
                self.allowed(&actor, "agent", now)?;
                require(
                    self.online && (actor == self.orchestrator || self.manager(&actor, &team)),
                    "agent changes require online manager",
                )?;
                require(self.teams.contains_key(&team), "unknown team")?;
                require(
                    [&id, &role, &host, &thread, &model]
                        .iter()
                        .all(|s| nonempty(s))
                        && id != "user",
                    "invalid agent",
                )?;
                require(!self.agents.contains_key(&id), "agent already exists")?;
                require(
                    !self.teams.iter().any(|(k, t)| t.lead == id && k != &team),
                    "lead belongs to another team",
                )?;
                require(
                    !self
                        .agents
                        .values()
                        .any(|a| a.host == host && a.thread == thread),
                    "thread already registered",
                )?;
                require(self.grant.models.contains(&model), "model outside grant")?;
                require(
                    (self.agents.values().filter(|a| a.active).count() as u64)
                        < self.grant.max_agents,
                    "staffing limit reached",
                )?;
                self.agents.insert(
                    id,
                    Agent {
                        role,
                        team,
                        host,
                        thread,
                        model,
                        active: true,
                        last_seen: now,
                    },
                );
            }
            Event::Task {
                actor,
                id,
                team,
                goal,
                scope,
                checks,
                deps,
                budget,
            } => {
                self.allowed(&actor, "task", now)?;
                require(
                    self.online && self.manager(&actor, &team) && self.teams.contains_key(&team),
                    "task requires online team manager",
                )?;
                require(
                    nonempty(&id) && nonempty(&goal) && nonempty(&scope) && valid(&checks),
                    "invalid task",
                )?;
                require(!self.tasks.contains_key(&id), "task already exists")?;
                require(
                    !self
                        .tasks
                        .values()
                        .any(|t| t.scope == scope && t.status != Status::Verified),
                    "component already has live owner",
                )?;
                let unique: BTreeSet<_> = deps.iter().collect();
                require(
                    unique.len() == deps.len() && deps.iter().all(|d| self.tasks.contains_key(d)),
                    "invalid dependencies",
                )?;
                let allocated = self.allocated();
                require(
                    allocated + budget as u128 <= self.grant.budget as u128,
                    "project budget allocated",
                )?;
                self.tasks.insert(
                    id,
                    Task {
                        team,
                        goal,
                        scope,
                        checks,
                        deps,
                        budget,
                        spent: 0,
                        owner: None,
                        reviewer: None,
                        user_stopped: false,
                        revision: 0,
                        status: Status::Open,
                        evidence: vec![],
                        verification: vec![],
                        verifier: None,
                        verification_epoch: 0,
                        blocker: None,
                        updated_at: now,
                    },
                );
            }
            Event::Assign {
                actor,
                task,
                owner,
                revision,
                reviewer,
            } => {
                self.allowed(&actor, "assign", now)?;
                let t = self.task(&task)?;
                require(
                    self.online && self.manager(&actor, &t.team),
                    "assignment requires online manager",
                )?;
                require(
                    t.status != Status::Stopped && t.status != Status::Verified,
                    "task not assignable",
                )?;
                require(
                    revision == t.revision + 1,
                    "assignment revision must advance",
                )?;
                let owner_agent = self.agent(&owner)?;
                require(
                    owner == self.orchestrator
                        || owner_agent.team == t.team
                        || self
                            .teams
                            .get(&t.team)
                            .is_some_and(|team| team.lead == owner),
                    "owner outside team",
                )?;
                if let Some(ref r) = reviewer {
                    self.agent(r)?;
                    require(r != &owner, "reviewer must be independent")?;
                }
                require(self.ready(t), "dependencies not verified")?;
                let t = self.tasks.get_mut(&task).unwrap();
                t.owner = Some(owner);
                t.reviewer = reviewer;
                t.revision = revision;
                t.status = Status::Assigned;
                t.evidence.clear();
                t.verification.clear();
                t.verifier = None;
                t.blocker = None;
                t.updated_at = now;
            }
            Event::Submit {
                actor,
                task,
                revision,
                evidence,
            } => {
                self.allowed(&actor, "submit", now)?;
                self.revision(&task, revision)?;
                let t = self.task(&task)?;
                require(
                    t.owner.as_deref() == Some(&actor) && t.status == Status::Assigned,
                    "only assigned owner may submit",
                )?;
                require(
                    self.ready(t) && valid(&evidence),
                    "missing prerequisites or evidence",
                )?;
                let t = self.tasks.get_mut(&task).unwrap();
                t.status = Status::Submitted;
                t.evidence = evidence;
                t.updated_at = now;
            }
            Event::Verify {
                actor,
                task,
                revision,
                passed,
                evidence,
            } => {
                self.allowed(&actor, "verify", now)?;
                self.revision(&task, revision)?;
                let t = self.task(&task)?;
                require(
                    t.status == Status::Submitted && t.owner.as_deref() != Some(&actor),
                    "independent verification required",
                )?;
                require(
                    t.reviewer.as_ref().map_or_else(
                        || {
                            self.manager(&actor, &t.team)
                                || self.agent(&actor).is_ok_and(|a| a.team == t.team)
                        },
                        |r| r == &actor,
                    ),
                    "verifier outside assignment",
                )?;
                require(
                    valid(&evidence) && self.ready(t),
                    "missing verification evidence or prerequisites",
                )?;
                let t = self.tasks.get_mut(&task).unwrap();
                if passed {
                    t.budget = t.spent;
                }
                t.status = if passed {
                    Status::Verified
                } else {
                    Status::Assigned
                };
                if !passed {
                    t.revision += 1;
                    t.evidence.clear();
                }
                t.verification = evidence;
                t.verifier = Some(actor);
                t.verification_epoch += 1;
                t.updated_at = now;
            }
            Event::Approve {
                revision,
                actor,
                id,
                action,
                scope,
            } => {
                self.allowed(&actor, "approve", now)?;
                if let Some(revision) = revision {
                    self.revision(&scope, revision)?;
                }
                let t = self.task(&scope)?;
                require(
                    self.online && self.manager(&actor, &t.team),
                    "approval requires online manager",
                )?;
                require(
                    !matches!(t.status, Status::Stopped | Status::Verified) && self.ready(t),
                    "task not eligible for approval",
                )?;
                require(
                    nonempty(&id)
                        && nonempty(&action)
                        && !matches!(action.as_str(), "grant" | "revoke" | "user" | "direction")
                        && self.grant.permits(&action),
                    "approval outside grant",
                )?;
                require(!self.approvals.contains_key(&id), "approval already exists")?;
                self.approvals.insert(
                    id,
                    Approval {
                        actor,
                        action,
                        scope,
                        grant_revision: self.grant_revision,
                        revision: t.revision,
                        at: now,
                    },
                );
            }
            Event::Message {
                actor,
                id,
                to,
                body,
                task,
                revision,
            } => {
                self.allowed(&actor, "message", now)?;
                self.agent(&to)?;
                require(
                    actor != to && nonempty(&id) && !id.starts_with("@user/") && nonempty(&body),
                    "invalid message",
                )?;
                require(!self.messages.contains_key(&id), "duplicate message id")?;
                let verification_epoch = match (&task, revision) {
                    (Some(task), Some(revision)) => {
                        let t = self.task(task)?;
                        require(
                            t.status == Status::Verified
                                && t.revision == revision
                                && t.verifier.as_deref() == Some(&actor)
                                && self.handoff_recipient(t, &actor) == Some(to.as_str()),
                            "invalid result handoff",
                        )?;
                        require(
                            self.result_handoff(task, t).is_none(),
                            "duplicate result handoff",
                        )?;
                        Some(t.verification_epoch)
                    }
                    (None, None) => None,
                    _ => return Err("task and revision required together".into()),
                };
                self.messages.insert(
                    id,
                    Message {
                        from: actor,
                        to,
                        body,
                        task,
                        revision,
                        verification_epoch,
                        status: "pending".into(),
                        updated_at: now,
                        delivery_observation: None,
                        ack_observation: None,
                        ack_recorded_by: None,
                        acknowledgment: None,
                        withdrawal_reason: None,
                    },
                );
            }
            Event::Delivery {
                actor,
                id,
                status,
                observation,
                reason,
            } => {
                self.allowed(&actor, "delivery", now)?;
                require(self.online, "delivery unavailable during outage")?;
                if let Some(o) = &observation {
                    self.validate_observation(&id, o)?;
                }
                let m = self.messages.get_mut(&id).ok_or("unknown message")?;
                require(
                    m.from == actor || actor == self.orchestrator,
                    "not message sender",
                )?;
                let valid = match m.status.as_str() {
                    "pending" | "failed" => {
                        matches!(
                            status.as_str(),
                            "sent" | "failed" | "uncertain" | "withdrawn"
                        )
                    }
                    "uncertain" => matches!(status.as_str(), "sent" | "failed"),
                    _ => false,
                };
                require(valid, "invalid delivery transition")?;
                if status == "withdrawn" {
                    require(
                        m.from != "user" && !id.starts_with("@user/"),
                        "user notification cannot be withdrawn",
                    )?;
                    require(
                        reason.as_ref().is_some_and(|s| nonempty(s)),
                        "withdrawal reason required",
                    )?;
                } else {
                    require(reason.is_none(), "reason requires withdrawal")?;
                }
                m.status = status;
                m.delivery_observation = observation;
                m.withdrawal_reason = reason;
                m.updated_at = now;
            }
            Event::Ack {
                actor,
                id,
                observation,
                acknowledgment,
            } => {
                self.allowed(&actor, "ack", now)?;
                if let Some(o) = &observation {
                    self.validate_observation(&id, o)?;
                    let to = &self.messages.get(&id).ok_or("unknown message")?.to;
                    let recipient = self.agent(to)?;
                    require(
                        actor == *to || self.manager(&actor, &recipient.team),
                        "unauthorized receipt proxy",
                    )?;
                    require(
                        acknowledgment.as_ref().is_some_and(|s| nonempty(s)),
                        "recipient acknowledgment evidence required",
                    )?;
                }
                let m = self.messages.get_mut(&id).ok_or("unknown message")?;
                require(
                    (m.to == actor || observation.is_some())
                        && matches!(m.status.as_str(), "sent" | "uncertain"),
                    "message cannot be acknowledged",
                )?;
                m.status = "acknowledged".into();
                m.ack_observation = observation;
                m.ack_recorded_by = Some(actor);
                m.acknowledgment = acknowledgment;
                m.updated_at = now;
            }
            Event::Outage { actor } => {
                self.allowed(&actor, "outage", now)?;
                require(actor == self.orchestrator, "orchestrator required")?;
                self.online = false;
            }
            Event::Reconcile { actor } => {
                self.allowed(&actor, "reconcile", now)?;
                require(actor == self.orchestrator, "orchestrator required")?;
                self.online = true;
            }
            Event::Budget {
                actor,
                task,
                revision,
                budget,
            } => {
                self.allowed(&actor, "budget", now)?;
                self.revision(&task, revision)?;
                let t = self.task(&task)?;
                require(
                    self.online && self.manager(&actor, &t.team),
                    "budget requires online manager",
                )?;
                require(
                    t.status != Status::Verified && budget >= t.spent,
                    "invalid task budget",
                )?;
                let allocated = self.allocated() - t.budget as u128;
                require(
                    allocated + budget as u128 <= self.grant.budget as u128,
                    "project budget allocated",
                )?;
                let t = self.tasks.get_mut(&task).unwrap();
                t.budget = budget;
                t.updated_at = now;
            }
            Event::Spend {
                revision,
                actor,
                task,
                amount,
            } => {
                self.allowed(&actor, "spend", now)?;
                if let Some(revision) = revision {
                    self.revision(&task, revision)?;
                }
                let t = self.task(&task)?;
                require(
                    t.owner.as_deref() == Some(&actor) && t.status == Status::Assigned,
                    "only active owner may spend",
                )?;
                require(
                    amount <= t.budget.saturating_sub(t.spent),
                    "task budget exceeded",
                )?;
                require(
                    amount <= self.grant.budget.saturating_sub(self.spent),
                    "project budget exceeded",
                )?;
                let t = self.tasks.get_mut(&task).unwrap();
                t.spent += amount;
                t.updated_at = now;
                self.spent += amount;
            }
            Event::Block {
                revision,
                actor,
                task,
                reason,
            } => {
                self.allowed(&actor, "block", now)?;
                if let Some(revision) = revision {
                    self.revision(&task, revision)?;
                }
                let t = self.task(&task)?;
                require(
                    t.owner.as_deref() == Some(&actor)
                        && t.status == Status::Assigned
                        && nonempty(&reason),
                    "invalid blocker",
                )?;
                let t = self.tasks.get_mut(&task).unwrap();
                t.status = Status::Blocked;
                t.blocker = Some(reason);
                t.updated_at = now;
            }
            Event::Direction {
                revision,
                actor,
                task,
                goal,
                checks,
            } => {
                require(actor == "user", "user direction required")?;
                require(nonempty(&goal) && valid(&checks), "invalid direction")?;
                self.task(&task)?;
                require(
                    self.can_reopen(&task),
                    "component already owned by another task",
                )?;
                let t = self.tasks.get_mut(&task).ok_or("unknown task")?;
                require(t.revision == revision, "stale direction revision")?;
                t.goal = goal;
                t.checks = checks;
                t.revision += 1;
                if t.status != Status::Stopped {
                    t.status = if t.owner.is_some() {
                        Status::Assigned
                    } else {
                        Status::Open
                    };
                }
                t.evidence.clear();
                t.verification.clear();
                t.verifier = None;
                t.blocker = None;
                t.updated_at = now;
                self.invalidate_dependents(&task, now);
                self.notify_user(
                    &task,
                    now,
                    "User changed task direction. Reconcile assignment and affected dependencies.",
                );
            }
            Event::Tick { actor } => {
                self.allowed(&actor, "tick", now)?;
                self.agents.get_mut(&actor).unwrap().last_seen = now;
            }
            Event::Renew { actor, agent } => {
                self.allowed(&actor, "renew", now)?;
                let team = self.agent(&agent)?.team.clone();
                require(
                    self.online && agent != self.orchestrator && self.manager(&actor, &team),
                    "renewal requires online home manager",
                )?;
                self.agents.get_mut(&agent).unwrap().last_seen = now;
            }
            Event::Retire { actor, agent } => {
                self.allowed(&actor, "retire", now)?;
                require(
                    self.online && actor == self.orchestrator && agent != self.orchestrator,
                    "retirement requires online orchestrator",
                )?;
                self.agent(&agent)?;
                require(
                    !self.tasks.values().any(|t| {
                        t.owner.as_ref() == Some(&agent)
                            && t.status != Status::Verified
                            && t.status != Status::Stopped
                    }),
                    "agent still owns work",
                )?;
                require(
                    !self.teams.values().any(|t| t.lead == agent),
                    "agent is team lead",
                )?;
                require(
                    !self.tasks.values().any(|t| {
                        t.reviewer.as_ref() == Some(&agent)
                            && t.status != Status::Verified
                            && t.status != Status::Stopped
                    }),
                    "agent is assigned reviewer",
                )?;
                self.agents.get_mut(&agent).unwrap().active = false;
            }
        }
        Ok(())
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;
    fn apply(s: &mut State, v: Value) {
        s.apply(v, 10).unwrap();
    }
    #[test]
    fn orchestrator_takes_root_lead() {
        let mut s = State::default();
        apply(
            &mut s,
            json!({"op":"init","project":"p","orchestrator":"o","grant":{"actions":["*"],"models":["luna-medium"],"max_agents":3,"budget":0}}),
        );
        apply(
            &mut s,
            json!({"op":"team","actor":"o","id":"eng","lead":"e"}),
        );
        apply(
            &mut s,
            json!({"op":"agent","actor":"o","id":"e","team":"eng","role":"Engineer","host":"local","thread":"worker","model":"luna-medium"}),
        );
        let change = json!({"op":"team","actor":"o","id":"eng","lead":"o","previous_lead":"e"});
        for invalid in [
            json!({"actor":"e"}),
            json!({"previous_lead":"wrong"}),
            json!({"lead":"other"}),
        ] {
            let mut bad = change.clone();
            bad.as_object_mut()
                .unwrap()
                .extend(invalid.as_object().unwrap().clone());
            assert!(s.apply(bad, 10).is_err());
        }
        apply(&mut s, change.clone());
        assert!(s.apply(change, 10).is_err());
        assert_eq!(s.teams["eng"].lead, "o");
        assert!(!s.manager("e", "eng"));
        assert_eq!(s.agents["e"].team, "eng");
        assert!(s.messages.is_empty());
    }
    #[test]
    fn lease_and_revocation() {
        let mut s = State::default();
        apply(
            &mut s,
            json!({"op":"init","project":"p","orchestrator":"o","grant":{"actions":["*"],"models":["luna-medium"],"max_agents":3,"budget":100}}),
        );
        apply(&mut s, json!({"op":"begin","actor":"o","run":"a"}));
        assert!(
            s.apply(json!({"op":"begin","actor":"o","run":"b"}), 10)
                .is_err()
        );
        assert!(s.apply(json!({"op":"tick","actor":"o"}), 10).is_err());
        apply(&mut s, json!({"op":"tick","actor":"o","run":"a"}));
        apply(&mut s, json!({"op":"end","actor":"o","run":"a"}));
        assert!(
            s.apply(json!({"op":"tick","actor":"o","run":"a"}), 10)
                .is_err()
        );
        apply(&mut s, json!({"op":"revoke","actor":"user"}));
        assert!(s.apply(json!({"op":"tick","actor":"o"}), 10).is_err());
    }
    #[test]
    fn independent_review_and_user_stop() {
        let mut s = State::default();
        apply(
            &mut s,
            json!({"op":"init","project":"p","orchestrator":"o","grant":{"actions":["*"],"models":["luna-medium"],"max_agents":5,"budget":100}}),
        );
        apply(
            &mut s,
            json!({"op":"team","actor":"o","id":"eng","lead":"lead"}),
        );
        for id in ["lead", "fix"] {
            apply(
                &mut s,
                json!({"op":"agent","actor":"o","id":id,"role":"Engineer","team":"eng","host":"codex","thread":id,"model":"luna-medium"}),
            );
        }
        apply(
            &mut s,
            json!({"op":"task","actor":"lead","id":"t","team":"eng","goal":"fix","scope":"checkout","checks":["test"],"deps":[],"budget":50}),
        );
        apply(
            &mut s,
            json!({"op":"assign","actor":"lead","task":"t","owner":"fix","reviewer":"lead","revision":1}),
        );
        apply(
            &mut s,
            json!({"op":"submit","actor":"fix","task":"t","revision":1,"evidence":["test"]}),
        );
        apply(
            &mut s,
            json!({"op":"verify","actor":"lead","task":"t","revision":1,"passed":false,"evidence":["failure"]}),
        );
        assert!(
            s.apply(
                json!({"op":"submit","actor":"fix","task":"t","revision":1,"evidence":["old"]}),
                10
            )
            .is_err()
        );
        apply(&mut s, json!({"op":"stop","actor":"user","task":"t"}));
        assert!(
            s.apply(json!({"op":"resume","actor":"lead","task":"t"}), 10)
                .is_err()
        );
        assert!(s.messages.values().any(|m| m.to == "fix"));
        apply(&mut s, json!({"op":"resume","actor":"user","task":"t"}));
    }
    fn fixture() -> State {
        let mut s = State::default();
        apply(
            &mut s,
            json!({"op":"init","project":"p","orchestrator":"o","grant":{"actions":["*"],"models":["luna-medium"],"max_agents":5,"budget":100}}),
        );
        apply(
            &mut s,
            json!({"op":"team","actor":"o","id":"eng","lead":"lead"}),
        );
        for id in ["lead", "fix", "review"] {
            apply(
                &mut s,
                json!({"op":"agent","actor":"o","id":id,"role":"Engineer","team":"eng","host":"codex","thread":id,"model":"luna-medium"}),
            );
        }
        apply(
            &mut s,
            json!({"op":"task","actor":"lead","id":"t","team":"eng","goal":"fix","scope":"checkout","checks":["test"],"deps":[],"budget":50}),
        );
        apply(
            &mut s,
            json!({"op":"assign","actor":"lead","task":"t","owner":"fix","reviewer":"review","revision":1}),
        );
        s
    }
    #[test]
    fn unknown_direction_rejected() {
        let mut s = fixture();
        let event = json!({"op":"direction","actor":"user","task":"missing","revision":1,"goal":"x","checks":["x"]});
        assert_eq!(s.apply(event, 10).unwrap_err(), "unknown task");
    }
    #[test]
    fn reopening_dependency_rejects_duplicate_scope() {
        let mut s = fixture();
        apply(
            &mut s,
            json!({"op":"submit","actor":"fix","task":"t","revision":1,"evidence":["test"]}),
        );
        apply(
            &mut s,
            json!({"op":"verify","actor":"review","task":"t","revision":1,"passed":true,"evidence":["test"]}),
        );
        apply(
            &mut s,
            json!({"op":"task","actor":"lead","id":"next","team":"eng","goal":"next","scope":"checkout","checks":["test"],"deps":["t"],"budget":10}),
        );
        assert!(s.apply(json!({"op":"direction","actor":"user","task":"t","revision":1,"goal":"changed","checks":["test"]}),10).is_err());
    }
    #[test]
    fn pending_reviewer_cannot_retire() {
        let mut s = fixture();
        assert!(
            s.apply(json!({"op":"retire","actor":"o","agent":"review"}), 10)
                .is_err()
        );
    }
}
