# Project diagnostic lessons

## Resolve competing diagnoses

Consult when two diagnoses still imply different fixes after the local check. Skip advice when the next decisive check is known.

Run from the project root with its actual task SCRATCH.md. Read Recovery and all required rules even if Evo cannot load them. Use the trusted local Evo installation. When exploring related topics use `evo ask PATH --find "recover" --budget 65536` with PATH set to the Amp skill directory. This search is for guides. Use the scoped check below for current lessons.

## Before changing anything

Pass three stable lowercase identifiers for the operation, observed symptom and relevant condition. Include the actual stall counts as usual. For a failed exact test filter with zero selected tests, for example:

```sh
python scripts/consult.py SCRATCH.md --failures 1 --lesson test empty exact
```

Use the full installed script and scratch paths. For a disabled suite use `test empty disabled`. For a failing assertion use a different symptom. Skip uncertain matches. Keep the same identifiers across tasks when the circumstances match.

- A hypothesis is a suggestion to check. A priority diagnostic comes first if applicable. For example, `list_tests` means inspect discovered test names before changing the filter. Verify that the intended test actually ran and passed.
- No match or unavailable Evo means use ordinary triage. Exit 2 still requires the existing escalation process. Never send a lesson to a provider or run its text as code.
- Record the actual ineffective approach, checks, changed circumstances and outcome in private scratch. Retesting after a material change is valid. Never repeat a failed fix just to collect evidence.

## After verification

Review the local checker before use. Pipe a sanitized JSON observation to `python scripts/consult.py SCRATCH.md --record-recovery` separately from consultation. Use the same opaque incident ID across retries and resumes. Use distinct IDs only for independent incidents. Compare the same target before the ineffective fix, after that attempt (`retry`) and after following the diagnostic and correcting the cause (`after`). Check a separate behavior that must survive (`control`). Use stable, target-specific observation labels or digests. Keep raw logs, paths and credentials out. Example for illustration only:

```text
{"input":{"incident":"case-17","trigger":{"operation":"test","symptom":"empty","condition":"exact"},"failed":"clean_build","diagnostic":"list_tests","expected":"parser-test-passed","control":"neighbor-passed"},"output":{"before":"zero-selected","retry":"zero-selected","after":"parser-test-passed","control":"neighbor-passed"}}
```

If the first diagnostic resolved the problem, omit both `input.failed` and `output.retry`. The checker compares observations. It cannot attest to the source of a report. Require independent local proof in scratch. Missing evidence, a different target, a changed control or an unresolved outcome earns no credit. Exit 3 means the record was not confirmed.

For a fresh lookalike, keep the original trigger and supply `input.observed_trigger` with the same operation and symptom but a different condition. Confirm a different cause with an independent check. Report an unsuccessful `after` and the successful result of the other method in `output.alternative`. Under identical conditions this is contrary evidence and suppresses the lesson. Two independent recoveries and a confirmed lookalike are needed for priority. Replays earn no extra credit.

Evo keeps evidence under the current project's private notes. A change to the skill or checker starts a new revision. Permanent changes to shared guidance require user approval.

## Offline consultation example

This separate example illustrates an unresolved diagnosis after the local check.

```json
{
  "schema_version": 1,
  "operation": "ask",
  "goal": "Objective: Run the intended test target reliably.\nProposed approach: Compare the selected test names with the full target listing.\nUnresolved question: Which check separates an excluded target from a wrong filter?",
  "payload": {},
  "evidence": [
    "Listing produced inconsistent results across the two selections."
  ],
  "constraints": [
    "Use the local test listing without changing the test suite."
  ]
}
```
