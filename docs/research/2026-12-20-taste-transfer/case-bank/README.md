# 48-case taste-transfer bank · draft

This is a draft stimulus bank, not a frozen benchmark or study result. It was assembled without live model calls. It contains 48 cases in four domains, arranged as 16 baseline/transfer/lookalike clusters. Each domain has one development cluster (3 cases) and three held-out clusters (9 cases), for 12 development and 36 held-out cases total.

- `prompts.jsonl` contains only the case ID, domain, audience, goal, hard constraints, options and output form. Send this file's individual prompt rows to models or participants. It deliberately omits role, split, cluster and candidate criterion.
- `design-key.jsonl` contains the split, cluster, role and candidate criterion. Keep it out of participant and model request packets. The candidate criterion is a hypothesis for constructing a transfer relationship, not a gold Astra preference or proof that the expected criterion is correct.
- `build_case_bank.py` deterministically regenerates both JSONL files.
- `case_bank_test.py` checks counts, domain/split balance, three-role clusters, hidden metadata and deterministic reproduction.
- `make_schedule.py` builds one condition assignment per case/arm using a seeded, split-stratified balanced Williams order, then interleaves the case runs.
- `schedule_test.py` checks the 192 assignments, per-split sequence balance, transition balance, deterministic seeds and invalid input rejection.
- `review.html` is an offline case-quality review page. It reads only `prompts.jsonl`, randomizes case order and exports anonymous structured answers without names or comments.
- `analyze_reviews.py` summarizes independent review CSVs. A case is screening-ready only with at least two distinct session IDs and unanimous positive labels across clarity, constraints, option feasibility, plausible tradeoff and audience fit.
- `review_page_test.py` checks the page's local/blinded form; `analyze_reviews_test.py` covers review aggregation, disagreements and malformed rows.

Before any held-out run, independent reviewers must inspect each prompt for ambiguity, feasibility, audience fit and whether its candidate criterion really applies to the transfer case and not the lookalike. Record revisions and then freeze hashes. The transfer target should come from Astra's baseline rationale; if Astra chooses another criterion, mark the cluster unscorable or revise it before seeing Luna results. Do not use an expected choice as a gold label.

The options are text treatments and creative briefs. They are not finished visuals, game flows, copy placements or audio. Render the relevant artifacts before collecting audience ratings; all audio cases explicitly require a render. Audience votes, accessibility review and Astra's rankings remain independent evidence streams.

Run offline checks from the repository root:

```powershell
python docs/research/2026-12-20-taste-transfer/case-bank/build_case_bank.py
python -X utf8 docs/research/2026-12-20-taste-transfer/case-bank/case_bank_test.py
python -X utf8 docs/research/2026-12-20-taste-transfer/case-bank/schedule_test.py
python -X utf8 docs/research/2026-12-20-taste-transfer/case-bank/review_page_test.py
python -X utf8 docs/research/2026-12-20-taste-transfer/case-bank/analyze_reviews_test.py
```

For each independent reviewer, open `review.html`, load only `prompts.jsonl`, review every case, and download the CSV. Do not share `design-key.jsonl` with reviewers. Combine exports with `python docs/research/2026-12-20-taste-transfer/case-bank/analyze_reviews.py prompts.jsonl review1.csv review2.csv`. Disagreement requires a third reviewer; unanimous problems require case revision and a fresh freeze. Random review-session IDs do not prove the reviewers are different people.

After independent review and freeze, choose and record the seed before any outcomes, then build a schedule. Example only: `python docs/research/2026-12-20-taste-transfer/case-bank/make_schedule.py docs/research/2026-12-20-taste-transfer/case-bank/prompts.jsonl docs/research/2026-12-20-taste-transfer/case-bank/design-key.jsonl --seed 271828 --run-id transfer-v1 --output schedule.jsonl`. A schedule is an assignment plan, not a model run; it contains no Astra or Luna output.

Passing tests verifies the bank's structure only. It does not validate taste, audience benefit, case difficulty or transfer.
