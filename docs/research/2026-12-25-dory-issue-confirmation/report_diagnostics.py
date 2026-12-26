"""Post-run diagnostics for inference failures and paired sensitivity."""
import argparse
import json
from pathlib import Path

from score_confirmation import paired_quality


def diagnose(results, ids):
    cases = results["cases"]
    failures = {k: {"status": v["status"], "missing_receipts": v["missing_receipts"]}
                for k, v in cases.items() if v["status"] == "inference_failure" or v["missing_receipts"]}
    excluded = [i for i in ids if any(i + "/" + a in failures or
        cases[i + "/" + a]["grade"] == "grader_error" for a in ("dory", "luna"))]
    return {"inference_failures": failures, "excluded_sensitivity_ids": excluded,
            "paired_complete_inference_and_grading": paired_quality(
                cases, [i for i in ids if i not in excluded])}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--results", type=Path, required=True)
    p.add_argument("--protocol", type=Path, required=True)
    a = p.parse_args()
    results = json.loads(a.results.read_text(encoding="utf-8-sig"))
    protocol = json.loads(a.protocol.read_text(encoding="utf8"))
    print(json.dumps(diagnose(results, protocol["eligible"]), indent=2))

