# Product Quality Gate (PQG)

PQG is an **evidence-based local review candidate**, not a new model, hook, budget or release authority. It applies to the end product: game feel, readable interface, visual fidelity, audio intelligibility, useful report, etc. Choose a few user-defined criteria appropriate to the product. A game passing its compile and scripted driving checks does not prove the controls feel good, the scenery matches the reference or the loop is fun.

On the first actual product sample, material iteration, technical pass without its user-experience check, or before costly expansion/integration, write/update `product-quality.json` alongside the current task's `SCRATCH.md` (see `workspace.py`). This is an observation interface for the worker or a trusted local producer; arbitrary command success does not establish a milestone. Before expensive work, produce the plan record **before** executing the expensive action. The existing PostToolUse hook examines this manifest on the next scoped parent event. No extra hooks or calls are needed. Without a manifest/producer there is no automatic product checkpoint; use the skill's local checks rather than inventing evidence.

Use the producer interface from the project root to validate and atomically record an explicit checkpoint (stdin is the JSON below). It performs no model call and does not declare acceptance:

```sh
python "<amp-skill-dir>/scripts/product_quality.py" record --scratch "<current SCRATCH.md>" --project-root "<scoped project root>" < checkpoint.json
```

A minimal example, with placeholders replaced by actual paths/digests from this exact version:

```json
{
  "version": 1,
  "criterion": {
    "id": "bridge-realism",
    "target": "At the fixed bridge camera, road lanes, bridge and shoreline match the licensed local reference",
    "modality": "visual",
    "required": true
  },
  "artifact": {"scope": "project", "path": "QA/bridge-candidate.png", "sha256": "<64 lowercase hex>"},
  "baseline": {"scope": "project", "path": "QA/bridge-target.png", "sha256": "<64 lowercase hex>"},
  "direct": {
    "artifact_sha256": "<same candidate SHA-256>",
    "evidence": {"scope": "project", "path": "QA/bridge-candidate.png", "sha256": "<actual SHA-256>"},
    "modality": "visual",
    "result": "below_target",
    "change": "unknown"
  },
  "technical": {
    "artifact_sha256": "<same candidate SHA-256>",
    "evidence": {"scope": "project", "path": "QA/test-capture.json", "sha256": "<actual SHA-256>"},
    "passed": true
  },
  "planned": {
    "artifact_sha256": "<same candidate SHA-256>",
    "evidence": {"scope": "project", "path": "QA/build-plan.json", "sha256": "<actual SHA-256>"},
    "operation": "integration",
    "estimated_seconds": 600,
    "threshold_seconds": 300
  },
  "options": ["Try a matched local render with corrected bridge geometry", "Continue to complete packaging"]
}
```

- Stable criterion ID, target, required flag and direct evidence modality (`visual`, `audio`, `interaction`, `user`, `performance`) are required. The modality must match the criterion: a performance trace does not certify appearance or playability. Change the criterion only when the real requirement changes.
- Reference `scope: project` is relative to the scoped project root; `scope: task` is relative to the task folder under `pqg-evidence/`. Preserve an original authorized sample or a bounded capture/receipt of the intended version there if large assets live on another disk. The manifest is limited to 32 KiB and each evidence file to 16 MiB. Use a matched still, short clip, trace, or receipt rather than full game archives. References bind actual SHA-256 bytes. They cannot authenticate a producer's semantic claims; the reviewer must inspect the original evidence and its association to the build/version, not just trust a hash.
- `baseline`, `direct`, `technical` and `planned` may be omitted/null. Technical and direct observations must reference the same exact candidate identity. For successive directly observed candidate versions, add `comparison_sha256` of the previous candidate and `change: unchanged|worse|improved|unknown`; only actual matched comparisons count. A missing original is unknown, not a passed product sample.
- The plan supplies an explicit observed/estimated time and project-agreed threshold, along with a source record; valid operations: `scale`, `integration`, `release`, `expensive_rework`. Unknown cost is not zero or permission. A validated high-cost plan with a baseline and genuine alternatives can justify planning-only review before a direct sample exists; this cannot certify eventual product experience. Rewriting the time estimate for the same candidate and operation does not issue another decision.
- Up to four genuinely distinct candidate directions; no paid consultation simply to confirm a settled choice.

The deterministic router checks first direct sample, two consecutive **distinct** below-target versions with matched unchanged/worse evidence, passed technical check without conclusive matching direct experience, or a planned operation at/above its declared threshold. Single updates that do not cross a checkpoint do not alert. Evidence errors produce one local correction, never a fabricated pass. Durable evidence-based deduplication is in the existing task's `auto-amp.json` and lock; no new spending ledger. Coalesce an overlapping recovery signal into the same recommendation. No automatic call is made by PQG, including in selected/all hook modes.

## Act on the candidate

1. Inspect the source artifact and reference with the applicable product criterion. Does this evidence actually represent the delivered version and intended user journey? If missing, gather the cheapest authorized direct sample, or proceed independently where possible. Never claim a required quality property verified solely because technical tests pass.
2. If there is a **material unresolved choice**, use the existing consultation path (the same task, shared slots/receipts, existing authorization and provider checks). Use strong tier for a high-impact judgment. Include the target, matched original evidence and baseline, alternatives, observed user/performance measures and explicit unknowns, and the executor's proposal **after** the evidence. Attach only authorized, supported media. A text-only advisor cannot see/hear/play the artifact from a summary, and a still cannot certify controller feel. Scope, permissions, unknown receipts and spend ceilings still govern all dispatch.
3. Ask: "What is the largest material gap against this user's criterion? Which next reversible step gives the largest expected product improvement for time/cost? What concrete acceptance observation and falsifier should we use?" Record the consultation receipt, selected direction, criterion, falsifier, action and actual result in the same SCRATCH.md. If the advisor cannot evaluate the artifact, record that limitation, not approval.
4. Verify the result on the exact version and reopen stale claims. Missing optional reviewer/evidence never creates a new blocker or permits a fabricated pass; continue independent authorized work. Existing required product, user approval, safety and delivery gates remain binding. PQG is not an automatic acceptance gate and cannot waive them.

No private manifest text or artifact is sent by the hook. Manual advice uses the existing reviewed request/attachment API and its authority checks. A local decision candidate alone is not a consultation, proof of quality or proof of subsequent model execution.
