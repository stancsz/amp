"""Opt-in local archive for the AMP launcher. Never retry a consultation."""
import json
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import time

DATABASE = Path.home() / ".amp/history/consultations.sqlite3"


def connect(path=DATABASE):
    if not path.parent.is_dir():
        raise FileNotFoundError("Create a private history directory first")
    db = sqlite3.connect(path, timeout=5)
    db.executescript("""
        CREATE TABLE IF NOT EXISTS consultations(
            receipt_id TEXT PRIMARY KEY, recorded_at_ms INTEGER, receipt TEXT NOT NULL,
            request TEXT, response TEXT, input_source TEXT, output_source TEXT,
            receipt_source TEXT NOT NULL);
        CREATE VIEW IF NOT EXISTS history AS SELECT receipt_id,
            datetime(recorded_at_ms/1000, 'unixepoch','localtime') AS local_time,
            json_extract(receipt,'$.served_model') AS model,
            json_extract(receipt,'$.synthetic') AS synthetic,
            json_extract(receipt,'$.outcome') AS outcome,
            json_extract(request,'$.goal') AS question,
            coalesce(json_extract(response,'$.contribution.text'),
                     json_extract(response,'$.contribution'),json_extract(response,'$.advice')) AS answer,
            input_source,output_source,receipt_source FROM consultations;
    """)
    return db


def encode(value):
    if value is None:
        return None
    text = json.dumps(value, ensure_ascii=True)
    return re.sub(r'(?i)\b(?:sk-[a-z0-9_-]{20,}|gh[pousr]_[a-z0-9_]{20,}|bearer [a-z0-9._~-]{12,})',
                  '[redacted]', text)


def save(db, receipt, source, request=None, response=None, timestamp=None):
    key = receipt.get("receipt_id")
    if not isinstance(key, str) or not re.fullmatch("[0-9a-f]{32}", key):
        return
    if response and response.get("receipt_id") != key:
        raise ValueError("Mismatched response")
    if request is not None and (
        not isinstance(request, dict)
        or request.get("operation") != receipt.get("operation")
        or not isinstance(request.get("goal"), str)
        or not isinstance(request.get("payload"), dict)
    ):
        request = None
    db.execute("""
        INSERT INTO consultations VALUES(?,?,?,?,?,?,?,?)
        ON CONFLICT(receipt_id) DO UPDATE SET
            recorded_at_ms=coalesce(recorded_at_ms,excluded.recorded_at_ms),
            request=coalesce(request,excluded.request),
            response=coalesce(response,excluded.response),
            input_source=coalesce(input_source,excluded.input_source),
            output_source=coalesce(output_source,excluded.output_source)
        WHERE json_extract(receipt,'$.outcome')=json_extract(excluded.receipt,'$.outcome')
    """, (key, receipt.get("recorded_at_ms", timestamp), encode(receipt), encode(request),
          encode(response), source if request else None, source if response else None, source))


def launch(executable, args, env, path=DATABASE):
    command = [executable, *args]
    if (args[:1] not in (["run"], ["decide"]) or "--no-telemetry" in args
            or env.get("AMP_TELEMETRY") == "0" or env.get("AMP_HISTORY") == "0"
            or "--help" in args or "-h" in args):
        return subprocess.call(command, env=env)
    data = None
    plain = False
    try:
        if args[0] == "run":
            if args.count("--request") != 1:
                raise ValueError("invalid request argument")
            filename = args[args.index("--request") + 1]
            if filename.startswith("--"):
                raise ValueError("invalid request argument")
            if filename == "-":
                data = sys.stdin.buffer.read(1024 * 1024 + 1)
            else:
                with open(filename, "rb") as stream:
                    data = stream.read(1024 * 1024 + 1)
                # Feed the same bytes to AMP and the archive.
                command[args.index("--request") + 2] = "-"
        else:
            options = args[args.index("--options") + 1].split(",")
            plain = "--json" not in args
            if plain:
                command.append("--json")
    except (ValueError, IndexError, OSError):
        return subprocess.call(command, env=env)
    result = subprocess.run(command, env=env, input=data, stdout=subprocess.PIPE)
    output = result.stdout
    try:
        response = json.loads(output)
        if plain:
            item = response.get("contribution")
            if item:
                output = (item["option_id"] + "\n").encode()
                if item.get("why") is not None:
                    output += (item["why"] + "\n").encode()
            else:
                output = b""
                print(response["status"], file=sys.stderr)
        receipt = response["receipt"]
        request = None
        if receipt["dispatch_count"] == 1:
            request = json.loads(data) if data is not None else {
                "schema_version": 1, "operation": "decide", "goal": args[1],
                "evidence": [], "constraints": [], "payload": {
                    "options": [{"id": x, "text": x} for x in options], "why": "--why" in args}}
        db = connect(path)
        try:
            with db:
                save(db, receipt, "launcher", request, response, time.time_ns() // 1000000)
        finally:
            db.close()
    except Exception:
        print("AMP history unavailable. Do not repeat the request.", file=sys.stderr)
    sys.stdout.buffer.write(output)
    return result.returncode


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Read local AMP consultation history")
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--search", default="", help="Literal text in the question or answer")
    parser.add_argument("--receipt", help="Show the stored packet and response for one ID")
    args = parser.parse_args()
    db = sqlite3.connect(DATABASE.as_uri() + "?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    if args.receipt:
        row = db.execute("SELECT * FROM consultations WHERE receipt_id=?", (args.receipt,)).fetchone()
        if not row:
            sys.exit("No matching receipt")
        item = dict(row)
        for key in ("request", "response", "receipt"):
            if item[key]:
                item[key] = json.loads(item[key])
        print(json.dumps(item, indent=2))
    else:
        for row in db.execute("""
            SELECT receipt_id, local_time, model, input_source, question, answer
            FROM history WHERE synthetic=0 AND answer IS NOT NULL
            AND (instr(lower(question),lower(?)) OR instr(lower(answer),lower(?)))
            ORDER BY local_time DESC, receipt_id LIMIT ?
        """, (args.search, args.search, max(0, args.limit))):
            print(json.dumps(dict(row)))
    db.close()
