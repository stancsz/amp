# Optional Range follow-up

The standard installer does not register this handler. Run the installed `scripts/install_stop.py` explicitly and review the exact command in Codex. It appends one global Stop entry and leaves trust unchanged.

The handler returns an empty object unless a local operator creates a private `amp-luna-trial/range-stop.json` in CODEX_HOME. The file must contain the exact session_id and turn_id UUID strings, the absolute Warlink root, an until timestamp in UTC epoch seconds no more than one hour ahead, read_only set to true, and prompt_sha256 of the authorized delegated input stripped of surrounding whitespace and encoded as UTF-8. Set this only for a specific, active, approved read-only diagnostic. Do not authorize a future unknown prompt. Remove the scope to disarm it. Keep the per-turn .once marker until expiry.

The handler checks for a trusted session path, matching delegated input, no further user steering, a remaining failure and an explicit next test. A continuation is a new model turn and can consume subscription usage. The fixed request limits follow-up to one local comparison. This is a prompt constraint, not an OS sandbox. No match means no continuation. Interrupts and already continued turns are excluded. The handler does not request any provider directly.

Run `python -I -B tests/range_stop.py` and `python -I -B tests/install_stop.py` for isolated checks. To verify live behavior, require an actual continuation event and the resulting measurement. File registration and offline tests alone do not establish live delivery.
Optional record_decision stores only time and decision in a private per-turn JSONL. Set allow_uncertainty to true only when the scoped request explicitly authorizes a further read-only test if uncertainty remains. Both default to off.
