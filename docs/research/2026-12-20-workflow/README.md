# Where should amp intervene?

[Observed workflow differences](FINDINGS.md) · [Decision ownership experiment](OWNERSHIP.md)

Replay the retained results offline with `python -B replay.py`. Only the
sections below describe the original collection procedure. Reproduce live
work in a fresh study directory with separate authorization.

20 December 2026. Frozen before collecting answers. [North Star](../../NORTH_STAR.md).

Use the actual amp verify tests module at d1410aa. The host applies identical
request parsing and call-site scaffolding. Each solver supplies the Rust function
that determines whether a named test prerequisite actually passed. The original
CLI rejects the new request field. Build against the real repository and vendored
dependencies. Never run generated code in CI.

| Arm | What changes from solo Luna |
|---|---|
| solo | No advisor |
| direct | Astra owns all four stages |
| decompose | Astra suggests work units before Luna plans |
| method | Same solo plan, Astra challenges the technique before coding |
| verification | Same solo plan and patch, Astra advises before probe selection |
| recovery | Same solo plan, patch, selection and feedback, Astra diagnoses before repair |
| director | Reuse direct Astra's work order verbatim. Luna implements it. Astra chooses probes and directs repair if needed. |

Each solver gets the same task, source, verification menu and feedback rules.
Use fresh single-dispatch subscription requests at medium effort. Each stage sees
the prior public outputs for that arm. No tool access for models. The host runs
the checks and supplies results. A plan is self-report. Compare actual functions,
probe choices, compilations, failures, preserved passes and regressions. Exclude
the ten withheld controls from feedback. All arms receive all public failures
after choosing three probes. Stop successful arms. One repair per failing arm.
Count actual CLI exit codes against 12 public and 10 hidden controls. A compile
failure scores zero. Require all 22 for acceptance. Compare stages with solo and
direct, reporting both gains and losses. Inspect results before crediting a method.
One problem and one sample per distinct stage cannot establish general effects.

Run checks.py prepare with a fresh work directory and a record directory. Run
study.py with --live pointing to the amp binary, --out pointing to the record
directory and --through verify. Inspect proposals locally before running
checks.py patch with the same two directories and AMP_REVIEWED=--reviewed.
Review sanitized feedback before --through repair and inspect all new proposals
before checks.py repair. Retain partial runs. Never retry unknown dispatches.
Budget 32 real-task calls including final review, 45 minutes, no paid API.
No live or generated-code step belongs in CI.
