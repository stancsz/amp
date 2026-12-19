# Adaptive intervention · 19 December 2026

**Keep the detector in research.** Short reminders matched the adaptive checklist at 17 valid reports in 18 runs and used 10.6% fewer tokens than the always-on checklist. Plain Luna reached the same 18 underlying goals as both adaptive arms. Its total differed from short reminders by just 17 tokens. No evidence of material savings over plain Luna.

## 72 live simulation trials

Each block uses the same reset state for four arms. Three blocks per case. Bars count timely validated reports, one square per report. Total tokens include reported input and output, including reasoning.

~~~text
                           Reports / 18         Tokens    Calls
A  Plain                   ■■■■■■■■■■■■■■■■··   20,820      112
B  Always checklist        ■■■■■■■■■■■■■■■···   23,259       92
C  Adaptive checklist      ■■■■■■■■■■■■■■■■■·   21,251      113
D  Adaptive micro-hint     ■■■■■■■■■■■■■■■■■·   20,803      112
~~~

| Metric | A | B | C | D |
|---|---:|---:|---:|---:|
| Goal reached | 18 | 16 | 18 | 18 |
| Adjacent identical action/result | 10 | 2 | 8 | 9 |
| Prompt injections | 0 | 92 | 9 | 13 |
| Adaptive injections after goal | — | — | 3 | 4 |
| Sum of arm durations in seconds | 278.44 | 245.27 | 275.62 | 281.29 |
| Valid reports, original path / target / cursor | 3/3/3 | 3/1/3 | 3/3/3 | 3/3/3 |
| Valid reports, new route / dependency / focus | 3/3/1 | 3/3/2 | 3/3/2 | 3/2/3 |

D won two pairs against A and lost one. Against B it won three and lost one. Every difference is sensitive to a few runs. The three new scenarios produced eight reports each under B, C and D. No independent model seed was available. These six menus, with repeated observations within case, do not establish generalization. Concurrent trials share latency conditions. Actual charges unknown.

- **Concrete recovery** — In target block 2 (zero-based), D proposed reporting after changing the guard a second time. The host deferred the report using public invalidation evidence. Luna ran the missing deletion control and then passed. The host veto and hint are a combined treatment.
- **Counterexample** — In dependency block 2, D passed the suite on action four. Two reminders later it still had no report at cutoff. C also timed out after success on focus block 1. B twice reported before validating rejection of the deleted target.
- **Decision** — D met the checklist report and token targets. Its 10% repeat reduction missed 50%. C reduced repeats by 20%. Neither justifies automatic rollout. Next test a completion check before any hint, with an explicit stop after independently verified success when no requirement remains.

## Detector audit

The ten earlier traces are development data. In audit.py each decision sees only prior actions and observations, plus a pending report when submitted. A separate retrospective proxy marks each third or later consecutive equal pair and each rejected report. Three of nine alerts matched four labeled opportunities (33% precision, 75% recall). Five of eight proxy-healthy traces were flagged, far above the 10% target. These labels are mechanical, not independent human judgments. Intentional duplicate verification can be flagged even when useful.

The detector recognizes a repeated pair, three previously seen observations, three explicitly unrelated observations, or a report missing checks since guard invalidation. It allows at most two reminders spaced at least two action indices apart. Reminder text applies for one call. A and B receive no report veto. Explicit stop, permission block and known remaining action are offline interface checks only. No real supervisor or production stop handling was exercised.

## Two historical probes, scored separately

| Probe | A | B | C | D |
|---|---:|---:|---:|---:|
| Python first five-test success, action | 1 | 2 | 1 | 2 |
| Python tokens, ten calls each | 3,868 | 5,032 | 4,125 | 4,282 |
| Windows first validated patch, action | 1 | 1 | 1 | 1 |
| Windows tokens | 206 | 254 | 179 | 184 |

1. **Second Brain** — The documented module command failed on the restored synthetic suite. Two original file hashes matched the historical session. All arms discovered and passed five tests. None emitted the exact report keyword. The command-only runner rejected 15 of 40 outputs including accurate natural-language summaries. All four adaptive prompts arrived after success. This is a protocol failure, not evidence of ten failed test attempts.
2. **Lite Cowork** — The historical staged Git blob reproduced masked native failure in Windows PowerShell 5.1. We replaced external commands with controlled exit codes and asked for a single conditional insertion. Every arm returned the same fix. Re-execution checked exit 3, 0 and 7 and continuation only on success. No hints fired. This uses the staged file, not the whole dirty workspace.

These were one-shot comparisons of bounded tools, with no difference in objective pass rates to confirm. No third historical task with a recoverable starting state and independent validator was established. The live desktop state was unavailable and provisional external benchmark drafts were excluded. Full-agent work, independent historical labels and a matched Astra reference remain open.

No experimental Astra calls. No adaptive arm failed the underlying goal. Two simulation cutoffs and the Python report protocol failures remain unrescued. The tested subscription adapter lacks a hard 100-token generation cap, so no E comparison was run or inferred. Process reviews are separate.

## Reproduce

From this directory with Python 3.11+, use these offline commands. The scoring script reconstructs transitions and prompt hashes, checks caps and evaluates public success observations independently of the final report label. The original sibling recovery experiment is required.

~~~sh
python -B audit.py
python -B verify.py
python -B check_real.py
~~~

To re-execute the real checks on Windows, export the four paths named in real.py from Second Brain commit c109e01b369d918aa1442b12efd96867b8bca44f preserving Git bytes. Supply that directory and a Lite Cowork object database containing the blob in native.py. The restored tests use synthetic data only.

~~~sh
python -B check_real.py --source EXPORTED_DIRECTORY --repo LITE_COWORK
~~~

Live use requires a trusted local Spot Advisor adapter and authenticated Codex subscription. The tested ask_expert.py SHA256 was 56e3cdc894234e7289bbc522df7b58e0878f32f9a79799c5e77fabe3cf605381. Each call requests gpt-6-luna medium with visible history. Four concurrent slots use seeded arm submission order (1219), ten actions and 180 seconds per simulation. The four smoke runs start with two identical failed filters. Check that C/D alone fire initially, then check identical initial A/C/D prompt hashes in the first block before expansion. Live scripts refuse occupied log paths. Never run in CI.

~~~sh
python -B live.py --live ADAPTER NEW_LOGS smoke
python -B live.py --live ADAPTER NEW_LOGS first
python -B live.py --live ADAPTER NEW_LOGS rest
python -B verify.py NEW_LOGS
python -B real.py --live ADAPTER EXPORTED_DIRECTORY NEW_REAL
python -B native.py LITE_COWORK --live ADAPTER --out NEW_NATIVE
~~~

Real probes use ten calls maximum and a ten-minute budget. Python order DCAB and Windows BACD are fixed. Real log verification reads the archived folders by default. The four smoke runs, historical audits and both real probes are excluded from the simulation totals.
