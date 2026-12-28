# Read-path canonicalization replay

This is a research-only counterfactual over recorded GPU-attested and path-feedback traces. No model was called and no repair was executed. Previous results remain unchanged.

## Rule

For a missing read only, find tracked files in the base checkout with the same parent and suffix. Require a basename SequenceMatcher ratio of at least 0.75 and a length difference of at most three. Route only when exactly one file qualifies. Reject absolute, traversal, Git metadata and noncanonical paths. Mutations, tests, searches and listings never route.

Earlier path feedback returned a ranked list without reading a candidate. The typed controller checked tool structure and state. This replay instead measures the opportunity for a narrowly bounded read to return a sibling's contents. It does not simulate the resulting conversation.

## Results

The results (local evidence: `results.json`) aggregate missing reads against inventories from the digest-pinned images at the recorded base commits. The GPU Dory arm had 38 missing reads. Eleven repeated requests for `sympy/polys/monoms.py` uniquely matched `sympy/polys/monomials.py`, which the other arm successfully read. Twenty-seven remain unresolved. This is one distinct candidate, not eleven independent fixes. In the prior path-feedback baseline, one of 27 missing reads matched `sympy/solvers/diophantine.py`, also read by the other arm. The other 26 remain unresolved. The feedback condition had 14 missing reads and none routed.

Cross-arm reads corroborate plausibility and existence. True intent and false-correction rates cannot be established from these traces. The synthetic tests include a unique but semantically wrong spelling match to show that false routing remains possible. The rule refuses ambiguous and unsafe paths. A routed read might change all subsequent actions, so these counts do not predict repair quality, wall time or parity.

## Reproduce

From this directory, run `python -B -m unittest discover -s . -p "test_*.py"`. The replay takes the private task directory as its argument. `python -B summarize.py PRIVATE` rebuilds the aggregate from recorded traces and stored base inventories. To collect inventories on a new private copy, run `python -B replay.py PRIVATE --collect` first. Collection creates and removes isolated, network-disabled containers from the pinned images, resets each to the recorded base commit and records `git ls-files`. It refuses to overwrite an inventory. Collection requires the historical private prompts and local images.

The [verification record](verification.json) identifies the local checks. No live inference, official regrading or confirmation was run for this replay.
