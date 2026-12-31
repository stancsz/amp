## When Luna gets stuck

### Automatic stall detection

The automatic handler requests the routine tier for diagnosis. Escalate consequential recovery to the strong tier when Sol fails to resolve it or the recovery threshold is reached. Verify the served model from the receipt.

Codex installation enables the Amp hooks by default. The installer registers SessionStart, UserPromptSubmit, SubagentStart, PreToolUse, PostToolUse and Stop. Use `--no-hook` to leave hook registration unchanged. The hooks provide context and detect relevant signals when Codex surfaces events. They cannot guarantee that an agent follows instructions. Review hook trust in Codex. For selected project scope, run `python skills/amp/scripts/install_hook.py --mode selected --project-root PATH` from the checkout. Add `--project-cwd PATH` for each permitted nested directory. Use absolute paths to existing directories. Choose `--mode all` only to permit consultations across projects. Avoid duplicate registrations.

### Initialize a Codex thread

Review the six AMP entries in `/hooks` after installation or upgrade and restart Codex to reload cached commands. SessionStart and UserPromptSubmit supply guidance. SubagentStart links a worker to its parent. Each worker, including Luna, must load $amp, declare its own task and execute with AMP under the parent grant. Never borrow the parent's plan as initialization.

Use the exact command supplied by the hook in a standalone shell call. Replace the task slug, goal and acceptance checks with the current assignment. For example, from the repository root

~~~text
python -I -B "skills/amp/scripts/thread_guard.py" plan --task retry-fix --goal 'Fix retry handling' --checks 'Retry regression passes'
~~~

PreToolUse binds the declaration to the host session and agent. In a current, identified work turn, an undeclared action beyond limited reads triggers one reminder. It may already have run. Check its effects, use the absolute command supplied by the hook, and continue within the existing grant. The reminder creates no plan, child assignment or extra consultations.

A matching active Codex handoff can start a new turn automatically. The old plan and pending assignments expire. For a stale turn, verify the current session, workspace and active handoff before retrying. For a missing parent link, check the parent's declaration and SubagentStart. Keep scheduled [Watch](references/watch.md) checks thread-only. Continue independent authorized work while resolving a missing link.

### Stop follow-up

Stop is registered by default and stays inactive without an explicitly approved private scope. The versioned scope binds a read-only diagnostic to the exact session, turn, delegated input and allowed working directories for at most one hour. A matching unfinished check may request one local read-only comparison. Respect pauses and approvals. Do not create a scope for an unknown future prompt. Registration grants no permission.

### PostToolUse detection

The handler checks for repeated failures, ineffective changes and related regressions after tool results. A successful rerun clears the failed operation. The handler cannot see a final answer written after the last tool call. Before ending a turn, compare the actual outcome with the request. If a local check passed but the result still fails, report what changed, what remains wrong and which check would distinguish the remaining causes. Test any advice before acting on it.

Create .codex/NO_AUTO_AMP in a working directory to opt out of automatic consultation. This does not disable the initialization guard. NO_DISPATCH on its own line in task scratch holds calls. A fresh thread without kickoff gets a private ledger at its first signal. Keep the same task across retries. An active journal, conflicting receipts or missing evidence require manual reconciliation. When a host does not surface hook events, use the manual check below.

At each failed prediction, resume and ten-minute checkpoint, update the same symptom's consecutive ineffective attempts, related symptoms and minutes of active debugging since measurable progress. Reframing the same edit, compiling or changing agents does not reset them. Run the offline check (`scripts/consult.py`) before another edit. Example with two affected regions and a weak result:

```sh
python "<amp-skill-dir>/scripts/consult.py" SCRATCH.md --failures 1 --minutes 8 --symptoms 2 --negligible
```

Supply the full task scratch path. Exit 2 with consult-before-edit blocks speculative edits. Two failed fixes or 15 stalled minutes trigger Sol diagnosis. Consequential recovery unresolved after Sol, or three failures or 20 stalled minutes, triggers Astra when authorized. Negligible improvement or related symptoms also warrant a distinguishing check. Add `--replacement` for multiple new defects after substitution. Exit 0 without a slot means ordinary triage. Errors never authorize an edit.

Honor pauses, user choices, privacy, confirmed facts, budget and prior receipts first. Follow the [decision checkpoints](references/checkpoints.md) before the next fix. For an unresolved trigger **consult before the next fix**. Ask whether to abandon the approach, what shared stage could explain the symptoms, and which reversible comparison distinguishes causes. Challenge the architecture for replacement failures. Combine simultaneous triggers. A known decisive check may run immediately. If inconclusive, consult before tuning. If unavailable, record why, preserve the open question and perform independent checks. Do not ask again without a different decision or materially changed evidence.

Use a v1 ask packet with target, last passing control, one change, prediction versus observation, competing causes and unknowns. Request predictions, a falsifier and an inconclusive result. For visual problems compare matched frames, camera, scale, solver inputs and measured landmarks. Attach only approved, relevant evidence in control/test order using repeated `--attach`. State missing evidence. For example, weak finger relaxation plus wrist distortion warrants a shared deformation test. Another cap tweak would not distinguish causes. A clean bind pose alone cannot verify a driven pose.

After reconciling authorization and the applicable allowance below, pipe the approved JSON to the same check with `--authorized-slot 1` for ordinary slot 01 (substitute the actual available slot). Include `--journal PATH` for an active journal. Use this route for diagnostic asks. It resolves the model, validates locally and passes the identical bytes, profile, ordered attachments and complete fingerprint directly into one run. Never retype a digest. Other operations and reserved reviews retain their own flow below. This helper cannot infer permission or remaining allowance from files alone.

- **inspect-and-revalidate** requires a matching rejection receipt, zero dispatch, no served model and absent marker. Inspect packet, profile, attachments and fingerprint. Reconcile journal and prior intent. Only after correcting the discrepancy and confirming no dispatch, explicitly rerun validation through the helper with the same slot. Never retry automatically.
- **spent** includes interrupted dispatch. Record it and continue independent work. **unknown**, missing output, conflicting evidence or an unmatched marker blocks further calls pending reconciliation. Never replace an intent marker.
- **advice-pending-verification** requires a matching private receipt and one completed live answer from the selected model. Inspect relevance. Record each proposed test, run the smallest authorized one, restore the control and mark verified, contradicted with evidence or pending. Do not equate a receipt with a fix.

In scratch record decision, trigger, receipt ID, dispatch count, usable response, action changed, observed outcome, corrections, time to acceptance, tokens and confirmed cost. At handoff total distinct receipts, usable answers per dispatch, accepted changes and unresolved checks. Include failed calls. Compare with matched local work when available. Keep unknowns unknown and label estimated savings. No raw conversations or secrets.
