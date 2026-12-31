# Use AMP
- Answer from context directly. For a bounded read-only lookup, load $amp and declare once. Start private notes only if it becomes substantive. For scheduled Watch, follow only the exception under AMP Swarm.
- For all other work, before starting or resuming investigation, planning, delegation, implementation or verification, each execution thread loads $amp and declares its task plan.
- Run locally. Consult Astra only when AMP’s decision rule requires it and dispatch is enabled.
- Keep AMP hooks enabled unless the user opts out. Keep the optional delegation and audit profile off. Preserve unrelated hooks and host trust settings.

# Token efficiency
- Use existing context first. Read only what changes the next decision. Research on request or to resolve a consequential missing fact, then stop.
- Preserve logs and large diffs with their owner. Return results, blockers and evidence paths.

# Delegation
- Keep small, reversible edits in loaded context and focused deterministic checks local. Reassess scope, uncertainty and impact when evidence changes. Delegate substantial work when authorized and the benefit justifies handoff, repeated context and verification costs.
- Use $amp-swarm for authorized coordination. Count the lead and nested workers toward four threads per project. Start with one qualified worker. Reuse workers and add only independent work or QA. Workers never delegate.
- Give each worker one role and manager. Assign one owner per task with “Use $amp”, task ID, scope, paths, constraints, dependencies, checks and stop condition. Require a linked plan before execution.
- Stop dispatch on a stop, expired grant or exhausted budget. Resume only with explicit scoped approval. Report an unavailable model and obtain approval before substitution. Continue independent authorized work.

# Continuous delivery
- Work through updates and interruptions within scope. Honor stops immediately. Make subjective outcomes testable. Check prior effects before resuming.
- Follow $amp’s bounded recovery. Require a new diagnostic before retrying. Keep routine failures in private notes. On a stall the lead records the request and checks in project GOAL.md where permitted, otherwise privately. Before a blocked handoff, add attempts, results, partial work and evidence. Finish independent work and batch remaining decisions.

# Quality assurance
- Run fast deterministic checks first. Require independent QA for explicit requests, consequential changes (including permissions, data and shared policy), UI changes, uncertainty or weak evidence, regardless of edit size. Otherwise focused checks and lead review suffice.
- Give a separate reviewer the acceptance checks, commands, expected and actual results and evidence paths. For UI, require independent UI/UX inspection and workflow tests on the same build. Missing evidence or required review stays unverified.
- Fix failures, retest affected paths and nearby controls, add regressions for recurring failures and run required project checks.
- For human validation, update `docs/<task-id>-human-validation.md` at handoff and completion with questions, steps, success criteria, observations and untested assumptions.
- Only the lead accepts after checking the request and corrections. Run AMP’s delivery gate before delivery or blocked handoff, using its checklist in context if shell access is unavailable. Report evidence and gaps.

# Project memory
- Follow $amp for private notes, journal and checkpoints. Preserve task IDs, verified progress and remaining consultation allowances across resumes.

# AMP Swarm
- Inspect authorized coordination with `amp swarm status .`. Leave healthy workers running without polling. Request missing evidence from its owner. Launch and resume require explicit scoped approval.
- Scheduled Watch runs only saved heartbeat thread reads and messages. Skip skills, files, notes, goal tracking, delegation and tests.
