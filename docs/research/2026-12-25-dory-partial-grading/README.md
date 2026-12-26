# Official grading of saved Dory pilot patches

The original pilot stopped on the last Luna dispatch. This study grades the five saved groups after the existing per-group identity, trace, patch and runtime checks. The original complete-bundle gate remains unchanged. The reconstructed index uses recorded capture times only to bound validation and does not recover missing execution timestamps or receipts.

| Development case | Dory | Luna |
|---|---|---|
| pytest-5631 | Unresolved | Resolved |
| sympy-13372 | Resolved | Resolved |
| sphinx-7590 | Empty patch | Dispatch failed, no patch |

The two gradeable pairs score 1/2 and 2/2 respectively. Dory has one resolved of three saved patches, including one empty patch. Luna has two resolved of two saved patches and one unavailable result. These small, incomplete observations do not establish parity. The pilot's call and latency measurements remain in the original report.

The first grading pass encountered Windows encoding errors for both pytest patches. A UTF-8 pass graded those same saved patches under separate run IDs. No model calls were retried. The official report summaries and their hashes are in official-reports.json (local evidence: `official-reports.json`). Full logs and patches remain in the private task evidence.

Use the existing task's issue-repair virtual environment. Run `grade_partial.py --base PILOT --output NEW_DIRECTORY` for validation only. Grading additionally requires `--execute-grading`. The optional `--case` restricts grading to one case. The output directory must be new. The trusted capture records are assumed authentic as in the original bound gate. This wrapper cannot establish independent authenticity of those records.
