# Global AMP setup

Install the [skills](../skills/README.md#install) first. Global instructions are optional and require authorization. Installation alone leaves them unchanged.

## Configure once

Back up the current instructions. Merge the [shared prefix](AGENTS.md) once into `~/.codex/AGENTS.md`. Preserve its heading and dash bullet. Keep personal preferences below it and project rules in the project.

For a workstation managed by `agents-md`, edit `managed/codex/AGENTS.md` for personal preferences. The manifest supplies the shared prefix. From that checkout run

```powershell
./scripts/agents-sync.ps1 status -Id codex-global
./scripts/agents-sync.ps1 sync -Id codex-global
./scripts/agents-sync.ps1 status -Id codex-global
```

Reconcile divergent edits before syncing. Preserve unrelated instructions, hooks, trust and approvals. Keep AMP hooks in detection mode by default and respect opt-outs. Leave delegation and audit profiles off unless requested.

## Verify

Check the installed text for duplicates. In a fresh session, expect direct answers and autonomous routine edits with proportionate verification. Recovery starts locally. Follow [AMP decisions](../skills/amp/SKILL.md#decisions) for consultation. Delegate only when authorized and useful. [Continuity notes](../skills/amp/workspace.md) are optional.

## Update or remove

Review the diff against the backup. Replace or remove only AMP's instructions at their source and sync again if managed. Preserve subsequent edits. Manage skills and hooks separately.
