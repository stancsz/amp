# Bounded local work

Follow these steps in order. Batch related shell commands. Run the helper directly, skip reading its source. From the project root run `python -I -B scripts/focus.py TASK` with the actual script path. Read both returned notes and compare prior evidence. Write notes explicitly as UTF-8, including from Windows Python. Preserve scratch headings, marker and ledger. Under ## Outcomes put one `- [ ] Label` per requested outcome in order. Record goal, checks, deciding baseline, remaining allowance and next action elsewhere in scratch before editing. Keep changes in scope.

Use Python -I for AMP helpers only. For trusted project imports from stdin or -c, use the project's normal interpreter (python -B), since -I excludes the working directory. Run the baseline once before edits. Use an unchanged input as FILE. If none exists, save the observed diagnostic as text beside SCRATCH.md (PowerShell Set-Content with literal text, avoid native output redirection). Record the plan and decisions before editing. **Never point these records at code, tests or notes you will edit.** Their hashes are checked again at delivery.

Only if focus lists missing_checkpoints entries, record each real decision at its boundary. Use this command with a stable project evidence file, actual choice and observed result. Choose --routine for nonmaterial decisions or --material for material ones resolved by the local check.

`python -I -B scripts/focus.py TASK --record KIND FILE 'choice' 'result or reason' --routine`

- Before editing, run these three commands together with the plan write. Substitute actual judgments, materiality and stable FILE. Check that all succeeded before editing.

```text
python -I -B scripts/focus.py TASK --record decomposition FILE 'split' 'reason' --routine
python -I -B scripts/focus.py TASK --record taste FILE 'choice' 'reason' --routine --technical
python -I -B scripts/focus.py TASK --record commitment FILE 'decision' 'result' --material
```

- Expected reproduction is evidence. Fix and retest with regressions and a known-good control. For recovery add --no-stall only for zero failures and stall minutes with all recovery flags false. For full recovery follow stalls.md and references/checkpoints.md. Include a reason, stable `attempt` ID, actual `failures` and `minutes`, and booleans for `related`, `negligible`, `sol_failed` and `consequential`. Update the existing outcome in place. Skip the zero-failure recovery command below, even after fixing the error.
- Check corrections, scope, required reviews and every output against fresh evidence before acceptance. Record acceptance. Any unresolved judgment or nonzero command outside expected reproduction requires full guidance.

On the zero-failure path, batch both final records with the scratch update and focus refresh. Supply both recovery flags. Check each command's exit code, since a successful refresh can hide an earlier error.

```text
python -I -B scripts/focus.py TASK --record recovery FILE 'choice' 'reason' --routine --no-stall
python -I -B scripts/focus.py TASK --record acceptance FILE 'decision' 'result' --material
```

Use current, verified output evidence for acceptance. Skip all five commands when the installation has no ledger.
Update scratch to `- [x] Label | proof` for each verified outcome. Record results, next action and limitations. Promote only new reusable verified lessons to memory. Refresh focus and ensure no open outcomes or missing checkpoints. Pipe this JSON shape with all labels in order, matching proof exactly, to `python -I -B scripts/delivery_gate.py --task TASK --revision REV` using the fresh revision.

```json
{"required":["Label"],"outcomes":{"Label":{"state":"verified","current":true,"evidence":"proof"}}}
```

Use only this guide on the successful local path. Only COMPLETE covers this revision and scope. For gaps or required receipts use completion.md and delivery.md. Report evidence and limitations to the owner.
