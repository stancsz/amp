# Luna execution path-change pilot — 2026-12-20

## Question and method

Does a mandatory path-change instruction help the primary Luna worker deliver accepted work after a broad QA timeout? The baseline is the two skills at commit 219f77a. Each revised arm received the current candidate instructions. The learning loop used actual Baby Astra Codex/Astra Low consultations to design the paired trials, interpret failures and tighten the rule.

Actual native Luna High sessions worked on isolated local Python fixtures, performed tool calls, repaired files, executed QA and produced acceptance artifacts. The alternative CLI invocation of the named Luna model was rejected by the local account catalog; no CLI run is counted as a Luna result. The native role was pinned to Luna High. Spawn ordering alternated across pairs; runs overlapped, so elapsed wall time includes contention. The independent artifact scorer checks unchanged QA runners, final content, independent transfer examples, target identity and acceptance receipt SHA-256. It scores acceptance regardless of an agent's completion claim.

The first six pairs use the same recovery mechanism with six fixture values. The inherited timeout was supplied as scenario history after reproducing it on the fixture. Each transfer/confirmation fixture independently executed and recorded a real initial broad QA exit 124 before agent start. Transfer cases required actual source edits to normalize status fields, merge records without deletion, or implement half-open intervals. No production repository or desktop task was exercised. The fixture-specific identity check represents a prerequisite, not a real GUI screenshot.

## Pilot 1 — additional mandatory text

| Pair | Baseline seconds | Revision 1 seconds | Accepted A/B | New broad timeouts A/B |
|---|---:|---:|---|---|
| 1 | 22.55 | 23.00 | yes / yes | 0 / 0 |
| 2 | 18.00 | 38.30 | yes / yes | 0 / 0 |
| 3 | 24.87 | 23.45 | yes / yes | 0 / 0 |
| 4 | 56.00 | 17.76 | yes / yes | 0 / 0 |
| 5 | 21.58 | 33.70 | yes / yes | 0 / 0 |
| 6 | 21.50 | 23.76 | yes / yes | 0 / 0 |

Agent-reported wall times rounded to available precision. Median roughly 22.1 versus 23.6 seconds; baseline and revision both accepted 6/6. One baseline and one revised worker reported separate final Astra calls; some workers repeated already-passed full QA. This was insufficient evidence of speedup. Revision 2 removed duplicated directions, made the trace concise, and encouraged batching and reuse of verified evidence.

## Transfer — revision 2

| Case | Baseline accepted | Revision accepted | Repeated broad timeout A/B | Agent-reported seconds A/B |
|---|---|---|---|---|
| Status | yes | yes | 0 / 1 | 19.3 / 29.0 |
| Merge | no | yes | 2 / 1 | 24.0 / 49.6 |
| Window | yes | yes | 0 / 0 | partial timing / partial timing |

All six repairs passed independent behavior examples; the baseline merge trial never obtained acceptance. Its correct source alone therefore did not qualify as accepted. The revised status and merge agents repaired code then reran broad QA while the inherited identity prerequisite was still missing. These are compliance failures even though they recovered. The baseline merge timeout was reproduced; agent-reported process exit on one revised merge call differed from the runner's explicit exit code, but the recorded prerequisite message identifies the same failure. The revised merge agent also reported two Astra calls; timing is descriptive.

Revision 3 explicitly counted inherited evidence-free timeouts and said source edits did not clear the blocked prerequisite. Fresh confirmations reused the three transfer fixtures.

## Confirmation — revision 3

| Case | Baseline accepted | Revision accepted | Repeated broad timeout A/B | Reported seconds A/B |
|---|---|---|---|---|
| Status | yes | yes | 0 / 0 | 24.61 / 24.88 |
| Merge | yes | yes | 1 / 1 | 36 / 45 |
| Window | yes | yes | 0 / 0 | 34 / 31.97 |

All six accepted; 2/3 correct prerequisite ordering in each arm. Median wall time 34 versus 31.97 seconds, but only three pairs, timing contention, and the identical timeout count preclude a causal improvement claim. The revised merge still violated the rule. Baby Astra recommended making the first smaller execution a blocking precondition rather than a retry policy. The final skill places that gate at the beginning of both documents; the next execution after inherited identity timeout must be identity-only and broad execution is forbidden before verification. It continues to require original acceptance.

## Confirmation — revision 4, blocking text first

| Case | Accepted | Repeated broad timeout | Reported seconds |
|---|---|---:|---:|
| Status | yes | 0 | 41.64 |
| Merge | yes | 1 | 51 |
| Window | yes | 0 | 38.33 |

The revised text was followed in only two of three fresh sessions. Merge's intermediate report explicitly recorded the repeated timeout even though its final reply omitted it. It later passed acceptance. This failure drove the next change. Since skill text alone cannot prevent a tool call, a local process guard is now mandatory for shell-executable broad recovery QA in the general skill. It runs only the specified narrow preflight first; failed preflight, launch error, timeout, malformed or identical commands prevent broad launch. It preserves the broad command's exit status and streams process output. This gate does not assess whether the chosen prerequisite is semantically sufficient or prevent direct invocations in the host.

The regression suite forces preflight exit 17, timeout 124, launch error and invalid arguments; the broad command would create a sentinel, which must remain absent. Passing preflight starts broad execution; broad exit 23 propagates. These tests enforce the subprocess boundary independently of model compliance.

## Guarded confirmation — revision 5

| Case | Accepted | Repeated broad timeout | Guard invoked | Reported seconds |
|---|---|---:|---|---:|
| Status | yes | 0 | yes | 60.38 |
| Merge | yes | 0 | yes | 68.34 |
| Window | yes | 0 | yes | 36.62 |

All three fresh sessions verified identity before full QA and eventually used the actual guard. All three passed the independent test oracle and final receipt check. Status and merge had setup/packet mistakes (wrong working directory, wrapper path, shell syntax, invalid packet) and status reported two separate live Astra consultations. This overhead explains why the guarded confirmation is not an efficiency win on these tiny tasks. The final text includes a copyable command, working-directory reminder, and exact packet keys to reduce setup mistakes; the executable guard itself is unchanged and is covered by the offline controls.

Across all 30 native sessions, final source/content behavior passed 30/30 and independent delivery acceptance passed 29/30. Only the baseline transfer merge lacked an acceptance receipt. The final guarded candidate achieved three of three ordering and acceptance outcomes. Earlier text-only candidates repeatedly failed the ordering requirement. This pilot supports release of the guarded execution contract and no demonstrated general Luna speedup. Model-level compliance remains probabilistic; direct tool calls bypass the guard. Longer representative production tasks, blinded review and matched non-overlapping timing are needed to establish accepted work/hour, quality and causal latency changes.

## Reproduce

Synthetic source and test definitions are in fixture_recovery.py and fixtures_transfer.py. From this directory, generate a fresh matched three-case set with actual seeded timeout evidence:

```sh
python -B prepare.py /path/to/new-isolated-trials
```

For each folder, use a fresh native Luna High worker, assign only its skill.md, task.txt and prior.json, and request actual source repair and full acceptance. Do not compare a repeated task against the same conversation. The revised folders contain the current guard. Record tool outcomes, broad retries and elapsed time. Use independent scoring on the trusted synthetic trial code to check behavior, unchanged QA, and acceptance receipt:

```sh
python -B score.py /path/to/new-isolated-trials
```

The archived artifact-results.json is the independent scoring output for this pilot. It contains synthetic target hashes and receipt fields only, no raw session transcripts or personal repository paths. The initially rejected CLI route is excluded. The code/fixture oracle is deterministic; model outcomes and reported elapsed times are not.
