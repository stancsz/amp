"""Export a synthetic development trace without provider identifiers or paths."""
import argparse
import json
from pathlib import Path


def sanitize(row):
    if row["set"] != "dev":
        raise ValueError("only synthetic development traces may be exported")
    keys = ("set", "case", "arm", "step", "packet_version", "packet_sha256",
            "source", "tool", "finished", "status", "exit_code", "elapsed_ms")
    result = {key: row[key] for key in keys if key in row}
    receipt = row["receipt"]
    result["receipt"] = {key: receipt.get(key) for key in
                         ("dispatch_count", "synthetic", "served_model", "outcome",
                          "elapsed_ms", "input_tokens", "output_tokens", "reasoning_tokens")}
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    rows = [sanitize(json.loads(line)) for line in args.input.read_text(encoding="utf-8").splitlines()]
    with args.output.open("x", encoding="utf-8") as out:
        for row in rows:
            out.write(json.dumps(row) + "\n")


if __name__ == "__main__":
    main()
