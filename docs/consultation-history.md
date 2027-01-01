# Private consultation history

The Rust CLI can store requests and responses for `amp run` and `amp decide`
in `~/.amp/history/consultations.sqlite3`. It handles direct invocations,
launchers, plain selections, JSON output and custom receipt files.
`telemetry.jsonl` continues to hold only receipt metadata.

## Enable locally

Create a user-only `~/.amp/history` directory. Its presence enables capture
on the next call. AMP never creates this directory automatically. On Unix
use `mkdir -p -m 700 ~/.amp/history` and ensure existing directories are
private. On Windows restrict access to your account and SYSTEM before use.
The CLI checks Unix mode bits. Windows access depends on directory ACLs.

If upgrading from the Python launcher helper, remove its `launch` call and
invoke the native binary directly with the launcher's usual environment.
The existing database and history view remain compatible. Only binaries
with native history support write records.

## What gets saved

Each record uses the receipt ID as its primary key. AMP saves the validated
request for dispatched consultations and the final structured response,
including failures. A rejected request can leave a response with no input.
The archive excludes attachment file contents, provider traffic and process
environment variables. Text supplied inside the request is retained.
A write failure warns on stderr and never retries the consultation.

Set `AMP_HISTORY=0` to skip only the archive. `AMP_TELEMETRY=0` and
`--no-telemetry` also disable history. A custom receipt path alone keeps
history enabled.

The database is plaintext and retained until removed. The CLI masks some
common token formats, but private text and secrets can remain. Keep the
database and backups outside repositories and shared directories.
Disable capture before submitting sensitive content.

## Read the archive

Python is optional. The read-only query tool supports these commands.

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

Run `python -B tests/consultation_archive.py` after building the debug CLI,
or supply a native AMP executable as the first argument. Tests use fake only.
