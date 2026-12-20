"""Recheck all twelve development selections in four fixed Astra batches."""
import json
import os
from pathlib import Path

from experiment_runner import BANK, MODELS, ROOT, invoke, read_jsonl


def main():
    if os.environ.get("CI"):
        raise SystemExit("Live review disabled in CI")
    runs = Path(__file__).parent / "runs"
    rows = read_jsonl(runs / "bible-dev-002/raw-results.jsonl")
    prompts = {p["case_id"]: p for p in read_jsonl(BANK / "prompts.jsonl")}
    for cluster in ("A01", "C01", "G01", "V01"):
        cases = []
        for row in rows:
            if row["condition"] != "binding" or row["cluster_id"] != cluster:
                continue
            card = next(r for r in rows if r["condition"] == "binding_card" and r["case_id"] == row["case_id"])
            cases.append(dict(case=prompts[row["case_id"]], directive=row["astra"],
                              initial=row["luna_initial"], candidate=row["luna_final"],
                              alternative=card["luna_final"], alternative_status=card["luna_status"]))
        if len(cases) != 3:
            raise ValueError(cluster)
        packet = dict(schema_version=1, operation="decide",
                      goal="Audit all three candidate choices and reasons against their directives. Hold the batch on any uncertainty, unsupported claim, drift or missed constraint. Explain by case ID. Flag alternative failures separately. Judge text only.",
                      evidence=[json.dumps(c, ensure_ascii=False) for c in cases],
                      constraints=["Alternatives are diagnostics only and cannot authorize a substitution."],
                      payload=dict(options=[dict(id="approve", text="All three candidates faithfully implement the directives"),
                                            dict(id="hold", text="Withhold clearance for the batch")], why=True))
        result = invoke(ROOT / "target/x86_64-pc-windows-msvc/debug/amp.exe", packet,
                        model=MODELS["astra"], provider="codex", run_dir=runs / "binding-review-001", call_id=cluster)
        print(cluster, result.get("contribution", result["status"]))


if __name__ == "__main__":
    main()
