# ✦ Baby Astra

**Borrow frontier intelligence in its smallest useful form.**

Big brain. Baby context.

Sometimes an agent needs one decision to keep working. Baby Astra will send a focused question, return the contribution and leave execution with the caller.

**Pre-alpha · M0** — The Rust binary prints a status message. The following example illustrates the intended interface.

```console
$ babyastra decide "Which approach should I take?" --options A,B,C,D
C
```

| Planned command | Contribution |
|---|---|
| decide | Choose among options or abstain |
| improve | Fix the weakest part of a draft |
| prompt | Write instructions for another tool |
| ask | Supply one missing insight |
| look | Inspect a selected image or crop |
| listen | Hear a short audio passage |

## Start here

[Read the pilot](docs/research/2026-12-19-initial-pilot/README.md) · [Explore the design](docs/README.md) · [See the roadmap](docs/ROADMAP.md)

With stable Rust (edition 2024) and Python 3.10+, run `cargo run --locked --offline` for the scaffold and `python tests/archive.py` to check the evidence. Neither command needs credentials.
