# Which decisions should Luna give to Astra?

**Start by asking Astra what existing behavior could silently change. Let Luna
write the smallest regression test. Run it before anyone recommends release.**
The test-design result is the strongest evidence here. The preservation step
is a hypothesis from one striking failure. This study does not establish that
Luna plus amp matches direct Astra.

## The 64 assignments

Eight real upstream fixes each received all eight assignments. In the
directed condition Astra made the plan, selected the method, designed the
test, diagnosed failures and reviewed anonymous alternatives. Luna wrote
the initial patch and any repair. In each handback row only the named
decision returned to Luna. A changed plan could change downstream artifacts.
All comparisons reuse identical upstream decisions where possible.

| Decision owners | First pass | After one repair | Discriminating test | Joint pass |
|---|---:|---:|---:|---:|
| Astra directs, Luna implements | 6/8 | 7/8 | 1/8 | 1/8 |
| Return decomposition | 6/8 | 8/8 | 2/8 | 2/8 |
| Return method | 6/8 | 8/8 | 2/8 | 2/8 |
| Return test design | 6/8 | 7/8 | **4/8** | **4/8** |
| Return diagnosis | 6/8 | 6/8 | 1/8 | 1/8 |
| Return release | 6/8 | 7/8 | 1/8 | 1/8 |
| Luna alone | 6/8 | 7/8 | 4/8 | 3/8 |
| Astra alone | 6/8 | 8/8 | 1/8 | 1/8 |

First and final pass require the selected upstream tests to succeed.
A discriminating test fails on the parent for the relevant reason and passes
on the upstream fix. Joint pass also requires that test to pass on the final
patch alongside upstream acceptance. We inspected the parent failures of
all 13 discriminating test submissions. A single incompatible parameter
disqualifies a whole submission. Broad tests have more chances to disagree
with the reference. A disagreement can expose a problem in the specification.

## What changed when ownership moved?

**Decomposition changed the implementation even with Astra choosing the
method.** On Toolz, [Astra's plan](calls/1-planA.json) identified the exact
time the iterator consumes its first item. [Luna's plan](calls/1-planL.json)
protected against losing it. With Luna's plan, [Astra recommended a lazy
slice](calls/1-methodLA.json). [Luna implemented it](calls/1-codeLAL.json).
That deferred consumption until iteration. Solo Luna did the same with a
generator. The directed implementation changed only how exhaustion was handled.
All five initial proposals passed upstream. In an [exploratory cross-check](cross.json),
all four discriminating probes rejected both timing changes and accepted
the other three proposals. Across the eight tasks, 55/63 patch and probe
combinations passed. Three tasks had no discriminating probe.

**Method and decomposition each gained the same ambiguous task.** Either
handback rescued Click short help with no upstream losses. Both changes
produced a different patch and repair. The directed repair passed 32/36
checks, failing only width two and negative width with and without a marker.
[Click requires three dots](https://github.com/pallets/click/blob/f67c2bb6c2f055c1c7a57cd46c3697fc26a7742e/tests/test_utils/test_make_default_short_help.py)
even below width three. Our brief said to respect the limit including the
ellipsis. In a [post hoc width-two check](sensitivity.json) only the directed
repair and its Luna-diagnosis counterpart satisfied the literal bound.
Direct Astra and the reference both exceeded it. Excluding this disputed
task, directed, direct, method handback and decomposition handback each
finished 7/7. Solo Luna finished 6/7.

**Test design gave the cleanest paired improvement.** On identical code,
Luna retained the Toolz iterator success and gained inconsistent lengths,
file size rollover and large number carry. No joint passes were lost.
For example, [Luna's test](calls/8-testAAL.json) checked both signs near
a real carry boundary. [Astra's test](calls/8-testAAA.json) also asked for
a carry across the exceptional jump to googol, which the reference failed.
Astra's other mismatches included treating an internal padding sentinel as
user data, assuming access to a removed class method and expecting support
for a prefixed numeric format. Generated tests never drove repairs. The
observed gain measures test compatibility with fixed patches. It cannot
show how many defects test-driven repair would prevent.

**Diagnosis had only two opportunities.** On Click options the initial
directed patch added a helper outside the two permitted functions.
[Astra](calls/6-diagnosisAALA.json) and [Luna](calls/6-diagnosisAALL.json)
both identified the scope issue. Luna's repair after Astra advice passed
163 checks. Its [other repair](calls/6-repairAALL.json) contained an invalid
nested f-string. That is an execution failure. Both routes missed the
short-help reference. Directed recovery was 1/2, Luna-diagnosis recovery
0/2 and direct Astra recovery 2/2. There is too little evidence to assign
recovery permanently. Solo and directed each finished 7/8 but exchanged
one success and one failure.

**Release judgment needs evidence.** Reviewers agreed on 7/8 choices.
Both selected an acceptable patch in 6/8 and failed to hold on the same
two Click tasks where neither proposal passed. One involved scope limits
absent from the review prompt. They saw no execution results. Six slates
had two passing proposals, two had none and zero had exactly one. This
cannot distinguish their ability to choose the only correct fix or establish
whose design taste is better. Release was shared across arms and never
changed an implementation score.

## Next engineering experiment

1. On fresh tasks freeze the brief, scope and acceptance examples together.
   Resolve contradictory examples before scoring. Include ordinary cases
   where consultation should make no difference.
2. Randomize within task. Compare Luna with and without an Astra preservation
   review before coding. Require an observable example of the behavior at risk.
   Let Luna write the focused test, prove it exercises the defect and run it
   on the candidate. Keep direct Astra as a reference.
3. On identical failed patches cross Luna and Astra diagnoses with repeated
   Luna repairs. Check syntax and edit scope separately. Give both reviewers
   the actual evidence, include exactly-one-pass slates and measure unsafe
   approvals, unnecessary holds and successful repairs.
4. Track joint passes gained and lost, with independent adjudication of
   equally correct alternatives. Require repeated gains on held-out tasks
   before changing the installed workflow.

## Evidence and limits

[Reproduce](README.md) the [frozen protocol](PROTOCOL.md), [64 rows](matrix.json),
[paired counts](metrics.json) and [final review](calls/9-reviewA.json).
The 168 stage calls plus one final review used subscription models
gpt-6-luna and gpt-6.3-astra with medium effort. Four workers ran task
blocks, with separate blind reviews. Directed runs came first. The cyclic
positions in the matrix are design labels. The actual start times are in
the receipts. There are eight paired tasks across four Python packages,
with one generation per distinct stage input and possible prior exposure.
The host ran tests in isolated containers. Models worked from excerpts.
This measures observable decisions under constrained editing. It leaves
repository navigation, autonomous execution and broader transfer open.
