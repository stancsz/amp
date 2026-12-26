"""Post-run trace diagnostic for missing-file reads. Does not dispatch models."""
import json
from pathlib import Path
import sys

private = Path(sys.argv[1])
protocol = json.loads(Path(__file__).with_name("protocol.json").read_text(encoding="utf8"))
result = {}
for mode, arm in protocol["order"]:
    label = mode + "-" + arm
    cases = {}
    for ident in protocol["eligible"]:
        group = private / "runs" / (ident + "-" + label)
        assert (group / "complete.json").exists()
        rows = [json.loads(line) for line in (group / "trace.jsonl").read_text(encoding="utf8").splitlines()]
        missing = [r for r in rows if r["action"].get("op") == "read"
                   and r["result"].get("error") == "FileNotFoundError"]
        cases[ident] = {"missing_file_reads": len(missing),
                        "with_suggestions": sum("path_suggestions" in r["result"] for r in missing)}
    result[label] = {"cases": cases, "missing_file_reads": sum(r["missing_file_reads"] for r in cases.values()),
                     "with_suggestions": sum(r["with_suggestions"] for r in cases.values())}
print(json.dumps(result, indent=2))
