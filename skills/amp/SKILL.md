---
name: amp
description: Work through a task as one agent, verify the result locally, and optionally consult Astra about a specific unresolved question.
---

# AMP

At the start of every AMP task, including routine requests, read [Continuous improvement](../continuous-improvement/SKILL.md) once relative to this file and apply it throughout.

Own the task from start to finish. Define what the user needs and what would demonstrate success. Check the current state, preserve unrelated work, investigate plausible alternatives, and make the smallest change that solves the problem.

Run relevant checks directly. Confirm that tests actually ran. An empty selection, a skipped check or a command that never reached the affected behavior leaves a gap. Inspect the result and report what changed, what passed and what remains uncertain. Routine work requires no AMP command or journal.

## If work may be interrupted

Save a short private note outside the project only when useful. Record the goal, last verified state with revision and checks, remaining constraints and next check. On resume, inspect the working tree, compare it with the note and rerun affected checks. Keep consultation markers separate. Never repeat a possibly dispatched consultation after an interruption.

## On-demand skills

Handle routine work directly. When a decision needs one of the following skills, read its linked file relative to this SKILL.md and apply it yourself. Load only what the task needs, once per task. Honor explicit skill requests.

- [Design principles](../design-principles/SKILL.md) when two worthwhile outcomes conflict and the priority is unclear.
- [Project goals](../project-goals/SKILL.md) when a new project or substantial change needs success criteria or guardrails.
- [Empirical research](../empirical-research/SKILL.md) when a consequential assumption can be tested or an improvement needs evidence.

If several apply, resolve the trade-off, define success, then test the uncertain claim. Skip settled steps. Keep decisions in the current task unless the project calls for durable documentation.

## Optional Astra advice

Consult only when an independent answer could improve the decision and the user has authorized the selected provider and material. Keep ownership of the work. Never send secrets, private data without permission, or unreviewed files.

1. Run `amp route`. A configured `OPENAI_API_KEY` selects the OpenAI API. Only an absent key selects Codex subscription. Stop on invalid settings or any failure. Never retry through another provider. Both accept text and PNG/JPEG images. WAV requires Codex. If the API is configured, report the audio limitation and continue locally without submitting the question.
2. Prepare a private JSON request. For `ask`, write three separate goal lines labeled `Objective:`, `Proposed approach:` and `Unresolved question:`. Include distinct evidence and constraints. Review the complete question and each attachment. Set `AMP_SOURCE_REVISION` to an accurate identifier for the reviewed state.
3. Run `amp validate --review --request question.json`, appending one `--attach FILE` per file. Confirm provider, model, attachments and digest. Recheck the inputs if the state changes.
4. Only with authorization, set `AMP_AUTHORIZED_PROVIDER` for this invocation to the selected `openai-api` or `codex`. Run `amp run --request question.json --review-sha256 DIGEST --once PRIVATE_MARKER` with the same attachments in order. Use a new private marker path for this consultation and retain it even on timeout. Never replace a spent marker to retry.
5. Check the receipt, served model, status and dispatch count. Only a completed, non-synthetic response from the reviewed provider and Astra model supplies advice. Verify it against local evidence. If advice is unavailable or inconclusive, continue within existing authority and report the gap. Distinguish your own conclusions from Astra's.
