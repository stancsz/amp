# Local task continuity

Use a private path outside the repository. The Rust CLI runs offline and stores only
the events you append or opt into with `run --journal`. Use sanitized labels, short observation references
and opaque receipt IDs. Keep private conversations, credentials and artifact contents
out of journals. No global hooks, providers or background jobs are involved.

For daily work, [set up the private Markdown workspace](../../skills/README.md). The agent uses `SCRATCH.md` for the current plan and `MEMORY.md` for verified project lessons. The helper never opens or creates a journal. The following commands apply only when using a separate journal.

## First handoff

Run these commands from PowerShell or a POSIX shell with a fresh path.

```sh
echo '{"seq":1,"event":{"kind":"start","objective":"Verify export after restart","outcomes":[{"id":"export","checks":["app.ready=yes","file.opens=yes"]}]}}' | amp task append private.jsonl --request -
echo '{"seq":2,"event":{"kind":"observe","fact":"app.ready=yes","version":1,"source":"restart check"}}' | amp task append private.jsonl --request -
amp task show private.jsonl
```

Expect CONTINUE with file.opens=yes still missing. After actually testing the file,
record the observation with sequence 3. A later change to app reopens the dependent
file check. Separate unrelated checks into different outcomes.

## Contract v1

An entry consists of the next integer seq and an event with kind plus the following
fields. Names are case sensitive. Facts have the form target.property=value.
Targets start at version 1. Each outcome has a nonempty ordered list of checks.
A newer observation of the same property replaces its previous value.

| Kind | Fields and behavior |
|---|---|
| start | objective, outcomes (each has a distinct id and checks). First entry only. |
| method | outcome, objective_order (priority list), technique, cross_check, recovery. Preserve the latest work plan per outcome across restarts. A method supplies no proof. |
| observe | fact, version, source. Provide an independent observation at the current target version. |
| change | target. Increment its version and invalidate previous observations of that target. |
| recommend | id, outcome, action, proof. Use a distinct recommendation ID and a fact to verify. |
| act | id. Requires subsequent evidence for verification. |
| reject | id, contrary. Reference a current contrary fact. The caller must establish relevance. |
| block | outcome, evidence. Reference an observed dependency fact. A changed or replaced fact releases the block. |
| job | outcome, handle. Record one active owner per outcome. Reconcile actual job status before reuse. |
| finish | handle. Releases the job without granting proof. |
| pause / resume | No additional fields. Honor user instructions. A pause suppresses next actions. |
| reserve | Reserve a separate final review once, only on explicit user request. |
| consult_intent | receipt, final_review. Recorded automatically before sending with `--journal`. |
| consult_result | receipt, status, synthetic. Recorded automatically after dispatch. |
| reviewed | receipt. Confirm the completed non-synthetic reserved review after checking it independently. |
| supersede | outcome, reason. Use only for a user withdrawal. Retired items earn no delivery credit. |
| usage | receipt, elapsed_ms, optional advice ID in advice, input_tokens, output_tokens, confirmed_usd. Copy receipt fields only. Keep unknowns null and never count reasoning twice. |

Exit 0 means successful replay. Inspect decision and next. CONTINUE identifies a
runnable check, advice to reconcile or a job to inspect. BLOCKED requires all
remaining work to be blocked. PAUSED wins over other decisions. COMPLETE requires
all active outcomes verified, recommendations accounted for and no outstanding
jobs. Compare accepted and requested to see the effect of withdrawals. Join usage
to advice by ID and from there to outcomes. Never infer savings from null charges.

The caller is responsible for trusted observations, authorizations, time and
dependency relevance. A stored handle does not prove a live process. No action
is executed by replay. Use [native checks](EXECUTION.md) before recording proof.

## Consultation recovery

Use `amp task --help` to replay a self-contained example. A reservation stays
open until the other evidence is ready and `next.final_review` is true. Use the
[review workflow](CONTRACTS.md) with `--once FILE --journal JOURNAL` and add
`--final-review` only for that reservation. Use a separate marker beside scratch.
The CLI appends numbered intent and result events. Read the new sequence before
recording usage, advice or verification. When `next.verify_review` appears,
check the answer and append a `reviewed` event with that receipt ID.

Check `consultation.allowance` on resume. Use a fresh one-use marker per decision. Each distinct ordinary receipt, including usage-only records, counts once toward 20. Check `consultation.remaining` even when reserved. A requested final review has its own slot. An unmatched intent or uncertain result means unknown. Treat both
spent and unknown as unavailable. A marker blocks a second attempt even if
the journal write was interrupted. Check handoff evidence before trusting
available on older journals. A failed or synthetic answer cannot satisfy a
required review. Continue independent authorized work. Never retry to repair a log.

Changing a target or contradicting a fact invalidates dependent blocks and
rejections. Returning to the old value does not restore those decisions.
Record a fresh disposition if the reason still applies.
Changing reviewed evidence also reopens the local check of the same review
after the affected outcomes are verified again. The allowance stays spent.

## Recovery and distribution

A journal is one sequence of newline-terminated JSON records, up to 32 MiB.
Use a single trusted local filesystem. Writers acquire an exclusive lock,
validate replay, append one record and flush it to disk. Repeating the identical
last entry is idempotent. Conflicts and malformed or incomplete tails exit 2.
After an interruption, inspect with show before any more work. Preserve a damaged
original and recover only independently reconciled complete entries in a new file.
Never redispatch a job or consultation to repair a log.

Build with `cargo build --release --offline --locked`. Add `--features codex`
only for the subscription adapter. Run `python tools/install.py` from the root
for a paired installation in ~/.cargo/bin and ~/.agents/skills/amp. Use a dedicated
home with --home for staging. Inspect conflicts first. Use --upgrade for a matching
existing pair. The installer prints a backup path outside discovery. Restore a
trusted saved pair with `python tools/install.py --restore BACKUP_PATH`. This
copies a built executable directly and does not change Cargo's package registry or
shell configuration. Confirm PATH, amp --version, amp task --help and skill discovery.
