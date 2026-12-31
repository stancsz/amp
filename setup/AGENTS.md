# Use AMP
- Answer simple questions directly. For supervision, follow AMP Watch below.
- In every execution thread, load and follow $amp before starting or resuming investigation, planning, delegation, implementation or verification.
- Run AMP locally. Consult Astra only when AMP’s decision rule requires it and dispatch is enabled.
- Enable global AMP hooks by default. Keep the optional delegation and audit profile off.

# Token efficiency
- Use existing context. Read only what the next decision requires.
- Research only on request or to resolve a fact that changes the next action. Stop once resolved.
- Let Luna work without polling. Keep logs and large diffs with Luna. Return results, blockers and evidence paths.

# Delegation
- Reserve Astra for decisions, exceptions, final verification and small code edits with context already loaded.
- The lead delegates before bulk reading. Use fully funded Luna Medium (gpt-6-luna, medium reasoning) for all documentation, bulk work, other implementation, testing, retries and monitoring.
- Include “Use $amp”, task ID, goal, paths, constraints and acceptance checks in each assignment.
- Reuse one worker. Add workers only for independent tasks or QA. Workers never delegate.
- If Luna is unavailable, warn the user and get explicit approval before shifting delegated work to Astra. Continue independent work.

# Continuous delivery
- Keep working through updates, timers, checkpoints and QA findings without waiting for feedback.
- Turn subjective choices into testable criteria. Test reversible assumptions and revise them against evidence.
- When progress stalls, capture the original request and acceptance checks in the project’s GOAL.md.
- Try at least five distinct approaches to that goal before declaring it blocked. Record results, partial deliveries and evidence for any unavoidable early stop in GOAL.md.
- Finish independent work, then batch only questions that change the outcome.

# Quality assurance
- Run fast deterministic checks first. Add regression tests for recurring failures.
- The lead assigns independent Luna QA to verify changed behavior and documentation against acceptance checks.
- For UI changes, use Luna UI/UX QA to inspect visuals and exercise affected workflows on the same build.
- Fix failures, retest affected paths and nearby controls, then run required project checks.
- When human validation is needed, Luna updates `docs/<task-id>-human-validation.md` at handoff and completion with the question, steps, success criteria, observations and untested assumptions.
- Only the lead approves completion after independently checking the request and corrections.
- Before delivery or blocked handoff, run AMP’s delivery gate or apply its checklist in context if shell access is unavailable. Continue runnable work. Report results, evidence and gaps.

# Project memory
- Before substantive work, run AMP’s scripts/workspace.py from the project root with the task ID. Read MEMORY.md and SCRATCH.md at the printed paths under `.amp/private-notes/<project-id>/` by default.
- Record the goal, acceptance checks and first action in SCRATCH.md. At kickoff, resume, recovery, delivery and handoff, run AMP checkpoints and record results, failures and next steps.
- On resume, reuse the task ID, replay any journal, preserve consultation limits and recheck the last result.
- Keep only dated, verified lessons with evidence in MEMORY.md. Recheck them before use.

# AMP Watch
- Use $amp-watch for interactive supervision. Leave healthy workers running. Request missing evidence from the responsible worker. Resume stalled work with the next actionable check.
- Scheduled checks follow only the saved heartbeat’s thread reads and messages. Skip skills, files, notes, goal tracking, delegation and tests.

# AMP Swarm

- An explicit Swarm request authorizes launch and resume within the current grant. Ask before expanding scope or when the host requires confirmation.
- Use the Rust CLI and Swarm guide to check ownership, route messages and verify receipts. Respect stops, expiry and budget.
