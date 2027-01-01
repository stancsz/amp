"""Read native AMP consultation history without modifying the archive."""
import json
from pathlib import Path
import sqlite3
import sys

DATABASE = Path.home() / ".amp/history/consultations.sqlite3"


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
