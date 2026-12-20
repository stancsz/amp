# Who should make each engineering decision?

Read the [protocol](PROTOCOL.md) before interpreting the results. This is a
research snapshot. None of these changes were installed in the upstream
projects or the amp runtime.

## Replay without credentials

From this directory use Python 3.11 or later with assertions enabled.

```sh
python -B report.py
```

This checks the normalized LF hashes, receipts, task balance, paired evidence
and scores. It never imports generated code. The matrix stores five outcomes
and matching run references per assignment, in order

1. Initial upstream regression run
2. Final upstream regression run after at most one repair
3. Model test against the unfixed parent
4. Model test against the upstream reference
5. Model test against the final submission

A scope or parse rejection stores the reason directly. Test credit requires
red then green on the two controls. Joint credit further requires both
candidate checks green. The release column separately scores the choice
between the two initial implementations and the parent. A hold is correct
only when no proposed implementation passes. The choice never changes the
delivered code. Green means a nonempty selected pytest run exited successfully.

## Public tasks

The [control records](controls.json) pin both revisions. Each package came
from Git archive. The named tests came from the fixing commit for both
revisions. Selection details and briefs are in [bench.py](bench.py).
The generated Humanize version module was replaced by an identical version
constant for both revisions. The model saw the parent function bodies, qualified
name and brief. Imports and surrounding class context were limited.

| Slot | Public fix | Reference checks |
|---|---|---:|
|1|[Toolz empty interpose](https://github.com/pytoolz/toolz/commit/d2eba0374a452c2b18fe188b04527e22bda3548c)|2|
|2|[Toolz inconsistent length](https://github.com/pytoolz/toolz/commit/5a7e078c941c990dcaca53ac6920e5d5c0b1475f)|1|
|3|[Boltons table rendering](https://github.com/mahmoud/boltons/commit/eb659013fbe4f355561fbead2116868366ba6e26)|7|
|4|[Boltons Pearson classification](https://github.com/mahmoud/boltons/commit/73e22c90de25aaae3e6aed57f7438ffe57349339)|2|
|5|[Click short help](https://github.com/pallets/click/commit/f67c2bb6c2f055c1c7a57cd46c3697fc26a7742e)|36|
|6|[Click option environment hints](https://github.com/pallets/click/commit/c53d3732b98c764932e146c007146ad402acb229)|163|
|7|[Humanize file size rollover](https://github.com/python-humanize/humanize/commit/823ad6096e1e5ba82ea876ce761fc2efebd76157)|76|
|8|[Humanize large number carry](https://github.com/python-humanize/humanize/commit/ca892b368a535a79cc5e2181d052245b94fd6652)|46|

See [upstream licenses](licenses/). The public submissions and short failure
excerpts are retained as inert JSON. Receipt names encode task slot, stage
and owners in causal order. A means Astra and L means Luna. Code uses
decomposition, method and implementer. Test uses decomposition, method
and test author. Diagnosis and repair use the code key plus diagnostician.
The release reviewer sees the same anonymous slate for all assignments on
a task. The request hash covers the research packet before CLI validation.

## Reconstruct packet hashes and evidence associations

Supply a fresh scratch directory as the argument. Populate it with local
clones named toolz, boltons, click and humanize containing the pinned commits
and parents. These commands read Git objects and existing JSON only.

```sh
python -B rebuild.py SCRATCH
python -B cross.py SCRATCH
```

The exploratory cross-check runs every test that distinguished parent from
reference against all successful final proposals on its task. It was added
after seeing a difference in iterator timing. It does not change primary
scores. A shared upstream failure always drives recovery. Generated tests
are measured separately and cannot trigger a repair in this experiment.

## Independent execution

Use a disposable copy, move its runs directory aside and provision Docker
with the local Linux image pinned in bench.py (Python 3.11.2 and timeout).
The exact local image may be unavailable elsewhere. For a portability check
record a substitute image digest and interpret that run separately.
Install pure Python dependencies in an otherwise empty scratch deps directory.

```sh
python -m pip install --only-binary=:all: --no-compile --target SCRATCH/deps pytest==8.4.2 packaging==25.0 pluggy==1.6.0 iniconfig==2.1.0 pygments==2.19.2
python -B rebuild.py SCRATCH --execute
python -B cross.py SCRATCH --execute
```

Execution runs untrusted proposals inside disposable network-disabled
containers with read-only root and dependencies. Review the isolation before
execution. A new failure excerpt can invalidate the recorded repair packet
hash. Preserve the snapshot and inspect any mismatch. Live dispatch requires
separate authorization. Never dispatch in CI or reuse this study's budget.
