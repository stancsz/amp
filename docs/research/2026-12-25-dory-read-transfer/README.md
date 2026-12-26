# Read canonicalization transfer replay

The fixed [read rule](../2026-12-25-dory-read-canonicalization/replay.py) was applied to 15 separate historical issue-confirmation pairs. None of those traces were used to select the rule in the preceding replay. They were already consumed for model evaluation and are not fresh confirmation for a new model experiment.

The results (local evidence: `results.json`) show 220 missing Dory reads, eight routed, 212 unresolved. All eight routes were the same request on one issue. No candidate was successfully read by the other arm, so all eight are unverified. Luna had no missing-file reads under this definition. The candidate `sym.py` to `isympy.py` is a likely false semantic match. The issue concerns polynomial substitution and the candidate is the interactive SymPy shell. The other arm read `sympy/polys/polytools.py`. Intent cannot be determined from spelling alone.

The earlier replay's apparent gains therefore do not transfer reliably. Do not infer repaired issues or saved time from these counts. A routed action changes the subsequent conversation. There is no true-intent annotation and no measured false-correction rate.

## Reproduce

Run `python -B transfer.py PRIVATE` with the private task directory containing the historical confirmation traces and inventories. On a separate private copy with the pinned images available, add `--collect` to create the inventories in isolated network-disabled containers. Existing inventories are never overwritten. The fixed rule's ambiguity and unsafe-operation controls are in the [preceding study](../2026-12-25-dory-read-canonicalization/README.md).

The approved 24-hour research window does not supply a compute-dollar allowance. No separate authorization for a new paid run was established in the local records. No model calls or official grading were performed for this replay. A new matched live test requires separate compute authorization, fresh cases and a decision on the observed semantic risk.
