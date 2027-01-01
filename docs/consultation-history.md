# Private consultation history

The optional Python launcher helper keeps request and response content in
`~/.amp/history/consultations.sqlite3`. Telemetry stays metadata-only.
The standalone Rust binary does not install this helper or depend on Python.

## Enable in a local launcher

Create a private, user-only directory at `~/.amp/history` before enabling.
Copy `tools/consultation_history.py` alongside the trusted launcher. After
resolving the real executable and configuring the child environment, use
`return consultation_history.launch(executable, command, env)` in place of
the direct subprocess call. Pass the absolute native executable and a list
of arguments beginning with the subcommand. Avoid recursive launcher calls.

The helper runs AMP once. For run it forwards the request bytes on stdin.
For plain decide it requests JSON and emits the selection and optional reason.
It saves the submitted packet for a dispatched request and stores the CLI
response, including failed outcomes when a receipt exists. It does not copy
attachment files, provider traffic, or environment variables. A failed write
warns on stderr and never initiates another dispatch.

Set `AMP_HISTORY=0` to skip the archive. The helper also honors
`AMP_TELEMETRY=0` and `--no-telemetry`. A custom receipt file still permits
archiving. Direct native calls and other launchers bypass this helper.

## Read the archive

```powershell
python tools/consultation_history.py --limit 5
python tools/consultation_history.py --search "routing"
python tools/consultation_history.py --receipt <receipt_id>
```

The default listing excludes synthetic results. The SQLite view `history`
exposes the goal as `question` and the contribution as `answer`. Use
`consultations` for the JSON packets. Missing fields remain NULL.
Check `input_source` before treating historical prompts as original text.
A `reconstructed:` prefix identifies a derived prompt.

The database is plaintext and retained until removed. The helper masks
some common token formats, but private text and secrets can remain. Keep
the database and backups outside repositories and shared directories.
Disable capture before submitting sensitive content.

Run `python -B tests/consultation_archive.py` after building the debug CLI,
or supply a native AMP executable as the first argument. Tests use fake only.
