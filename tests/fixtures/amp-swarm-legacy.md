---
name: amp-swarm
description: "AMP Swarm coordinates project agents through one Orchestrator. Only for extended projects after explicit human confirmation. Keep small or simple tasks local."
---

# AMP Swarm

Treat `$amp-swarm` as `$amp swarm`. Load [AMP](../amp/SKILL.md) and follow the [Swarm playbook](../amp/references/swarm.md) from the installed skill. Resolve paths relative to this file.

Only propose a Swarm for extended projects. Keep small or simple tasks local without prompting. Before every launch or resume, including the first, explain the goal, project, roles, permissions and limits. Ask in the active Codex thread and wait for explicit scoped approval. Do not show a separate desktop dialog. A skill invocation or standing grant alone never authorizes a launch. If the user declines or does not answer, stay local. Heartbeats within an approved run continue under its existing limits.

Check the current project and journal before starting work. Reuse the active Orchestrator. Require explicit human confirmation for each additional concurrent Swarm, even under a standing grant.

For an authorized three-thread Codex work loop, run the [installed runtime](../amp/scripts/swarm_runtime.py) with Python. Inspect its `--help` first. It runs in the foreground by default and supervises scoped implementation and independent verification. Confirm the intended project, grant and action limits before live work.

For thread-only supervision, use [Swarm monitor](../amp/references/swarm.md). Preserve saved grants, pauses and checkpoints. Update schedules only with explicit authorization. Never recreate deleted schedules.

For background supervision include --detach in the approved proposal and launch. Keep the task open until the verified result reaches its authorized requester, manager or Orchestrator and delivery is confirmed. Reconcile uncertain delivery before retrying.
