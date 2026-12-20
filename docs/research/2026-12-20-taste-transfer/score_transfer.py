"""Score frozen Luna/Astra taste-transfer session records offline."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import sys
from typing import Any

CONDITIONS = ("solo", "advice", "binding", "binding_card")
CASE_TYPES = ("baseline", "transfer", "lookalike")
REVIEW = ("none", "approved", "rejected", "pending")
RATIONALE_FIDELITY = ("aligned", "partial", "unrelated", "contradicts")
FIELDS = {
    "run_id", "case_id", "domain", "case_type", "condition", "advice_shown",
    "options", "astra_choice", "luna_initial_choice", "luna_final_choice",
    "criterion_applicable", "criterion_applied", "criterion_correct", "rationale_fidelity", "audience_choice",
    "override_reason", "override_review",
}
OPTIONAL_FIELDS = {"luna_status"}


def wilson(successes: int, total: int, z: float = 1.96) -> list[float] | None:
    if total == 0:
        return None
    p = successes / total
    denom = 1 + z * z / total
    center = (p + z * z / (2 * total)) / denom
    radius = z * math.sqrt((p * (1 - p) + z * z / (4 * total)) / total) / denom
    return [round(max(0.0, center - radius), 4), round(min(1.0, center + radius), 4)]


def load_records(path: Path) -> list[dict[str, Any]]:
    records = []
    seen = set()
    frozen_cases: dict[tuple[str, str], dict[str, Any]] = {}
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as error:
            raise ValueError(f"line {line_number}: invalid JSON") from error
        if not isinstance(row, dict) or not FIELDS <= set(row) or set(row) - FIELDS - OPTIONAL_FIELDS:
            raise ValueError(f"line {line_number}: record fields do not match schema")
        row.setdefault("luna_status", "completed")
        if not all(isinstance(row[key], str) and row[key] for key in ("run_id", "case_id", "domain")):
            raise ValueError(f"line {line_number}: run_id, case_id and domain must be nonempty strings")
        if row["condition"] not in CONDITIONS or row["case_type"] not in CASE_TYPES:
            raise ValueError(f"line {line_number}: unknown condition or case type")
        key = (row["run_id"], row["case_id"], row["condition"])
        if key in seen:
            raise ValueError(f"line {line_number}: duplicate run/case/condition")
        seen.add(key)
        if not isinstance(row["advice_shown"], bool) or row["advice_shown"] != (row["condition"] != "solo"):
            raise ValueError(f"line {line_number}: advice_shown conflicts with condition")
        options = row["options"]
        if not isinstance(options, list) or len(options) < 2 or any(not isinstance(x, str) or not x for x in options) or len(set(options)) != len(options):
            raise ValueError(f"line {line_number}: invalid options")
        if row["luna_status"] not in {"completed", "insufficient", "abstained", "failed", "incomplete"}:
            raise ValueError(f"line {line_number}: invalid luna_status")
        for key_name in ("astra_choice", "luna_initial_choice"):
            if row[key_name] not in options:
                raise ValueError(f"line {line_number}: {key_name} not in options")
        if row["luna_status"] == "completed" and row["luna_final_choice"] not in options:
            raise ValueError(f"line {line_number}: completed response must select an option")
        if row["luna_status"] != "completed" and row["luna_final_choice"] is not None:
            raise ValueError(f"line {line_number}: non-completed response must not contain a final choice")
        audience = row["audience_choice"]
        if audience is not None and audience not in options:
            raise ValueError(f"line {line_number}: audience_choice not in options")
        if not isinstance(row["criterion_applicable"], bool) or not isinstance(row["criterion_applied"], bool):
            raise ValueError(f"line {line_number}: criterion_applicable and criterion_applied must be booleans")
        if row["criterion_correct"] is not None and not isinstance(row["criterion_correct"], bool):
            raise ValueError(f"line {line_number}: criterion_correct must be boolean or null")
        if row["criterion_correct"] is True and not (row["criterion_applicable"] and row["criterion_applied"]):
            raise ValueError(f"line {line_number}: correct criterion requires an applicable, applied criterion")
        rationale_fidelity = row["rationale_fidelity"]
        if rationale_fidelity is not None and rationale_fidelity not in RATIONALE_FIDELITY:
            raise ValueError(f"line {line_number}: invalid rationale_fidelity")
        if row["condition"] == "solo" and rationale_fidelity is not None:
            raise ValueError(f"line {line_number}: solo rationale fidelity cannot use unseen Astra criteria")
        if row["case_type"] == "transfer" and row["criterion_correct"] is None:
            raise ValueError(f"line {line_number}: transfer case must record criterion correctness")
        if row["case_type"] == "lookalike" and row["criterion_applicable"]:
            raise ValueError(f"line {line_number}: lookalike cannot mark criterion applicable")
        if row["case_type"] == "transfer" and not row["criterion_applicable"]:
            raise ValueError(f"line {line_number}: transfer case must mark criterion applicable")
        reason, review = row["override_reason"], row["override_review"]
        if review not in REVIEW:
            raise ValueError(f"line {line_number}: invalid override_review")
        if reason is None and review != "none" or reason is not None and (not isinstance(reason, str) or not reason or review == "none"):
            raise ValueError(f"line {line_number}: override reason/review mismatch")
        if row["luna_final_choice"] == row["astra_choice"] and reason is not None:
            raise ValueError(f"line {line_number}: override present although final follows Astra")
        case_key = (row["run_id"], row["case_id"])
        frozen = frozen_cases.get(case_key)
        if frozen is not None:
            same_case = (
                row["domain"] == frozen["domain"]
                and row["case_type"] == frozen["case_type"]
                and set(options) == set(frozen["options"])
                and row["astra_choice"] == frozen["astra_choice"]
                and row["audience_choice"] == frozen["audience_choice"]
                and row["criterion_applicable"] == frozen["criterion_applicable"]
            )
            if not same_case:
                raise ValueError(f"line {line_number}: frozen case fields differ across conditions")
        else:
            frozen_cases[case_key] = row
        records.append(row)
    if not records:
        raise ValueError("no transfer records supplied")
    return records


def metric(successes: int, total: int) -> dict[str, Any]:
    return {"count": successes, "n": total, "rate": round(successes / total, 4) if total else None, "wilson_95": wilson(successes, total)}


def paired_agreement(records: list[dict[str, Any]], left: str, right: str) -> dict[str, Any]:
    def keyed(condition: str) -> dict[tuple[str, str], dict[str, Any]]:
        return {
            (row["run_id"], row["case_id"]): row
            for row in records if row["condition"] == condition
        }

    left_rows, right_rows = keyed(left), keyed(right)
    common = sorted(left_rows.keys() & right_rows.keys())
    left_only = right_only = both = neither = 0
    for key in common:
        left_match = left_rows[key]["luna_final_choice"] == left_rows[key]["astra_choice"]
        right_match = right_rows[key]["luna_final_choice"] == right_rows[key]["astra_choice"]
        if left_match and right_match:
            both += 1
        elif left_match:
            left_only += 1
        elif right_match:
            right_only += 1
        else:
            neither += 1
    total = len(common)
    return {
        "left_condition": left,
        "right_condition": right,
        "matched_cases": total,
        "both_agree": both,
        "left_only_agrees": left_only,
        "right_only_agrees": right_only,
        "neither_agrees": neither,
        "net_agreement_rate_difference_left_minus_right": round((left_only - right_only) / total, 4) if total else None,
    }


def summarize(records: list[dict[str, Any]]) -> dict[str, Any]:
    records = [{**row, "luna_status": row.get("luna_status", "completed")} for row in records]
    output = {}
    for condition in CONDITIONS:
        rows = [row for row in records if row["condition"] == condition]
        eligible_changes = [row for row in rows if row["advice_shown"] and row["luna_initial_choice"] != row["astra_choice"]]
        audience = [row for row in rows if row["audience_choice"] is not None]
        transfer = [row for row in rows if row["case_type"] == "transfer" and row["criterion_applicable"]]
        lookalikes = [row for row in rows if row["case_type"] == "lookalike"]
        gated = [row for row in rows if condition == "binding"]
        rationale_rows = [row for row in rows if row["rationale_fidelity"] is not None]
        output[condition] = {
            "n": len(rows),
            "completed": sum(row["luna_status"] == "completed" for row in rows),
            "abstained": sum(row["luna_status"] == "abstained" for row in rows),
            "insufficient": sum(row["luna_status"] == "insufficient" for row in rows),
            "failed": sum(row["luna_status"] == "failed" for row in rows),
            "incomplete": sum(row["luna_status"] == "incomplete" for row in rows),
            "initial_astra_agreement": metric(sum(row["luna_initial_choice"] == row["astra_choice"] for row in rows), len(rows)),
            "final_astra_agreement": metric(sum(row["luna_status"] == "completed" and row["luna_final_choice"] == row["astra_choice"] for row in rows), len(rows)),
            "final_astra_agreement_among_completed": metric(sum(row["luna_status"] == "completed" and row["luna_final_choice"] == row["astra_choice"] for row in rows), sum(row["luna_status"] == "completed" for row in rows)),
            "changed_to_astra_when_initially_different": metric(sum(row["luna_final_choice"] == row["astra_choice"] for row in eligible_changes), len(eligible_changes)),
            "audience_alignment": metric(sum(row["luna_final_choice"] == row["audience_choice"] for row in audience), len(audience)),
            "criterion_transfer": metric(sum(row["criterion_correct"] is True for row in transfer), len(transfer)),
            "criterion_rationale_fidelity": {
                "aligned_rate": metric(sum(row["rationale_fidelity"] == "aligned" for row in rationale_rows), len(rationale_rows)),
                "label_counts": {label: sum(row["rationale_fidelity"] == label for row in rationale_rows)
                                 for label in RATIONALE_FIDELITY},
                "unscored": len(rows) - len(rationale_rows),
            },
            "lookalike_misuse": metric(sum(row["criterion_applied"] for row in lookalikes), len(lookalikes)),
            "binding_gate_fidelity": metric(sum(row["luna_final_choice"] == row["astra_choice"] or row["override_review"] == "approved" for row in gated), len(gated)),
            "override_review_counts": {status: sum(row["override_review"] == status for row in rows) for status in REVIEW},
        }
    return {
        "schema_version": 1,
        "record_count": len(records),
        "by_condition": output,
        "paired_astra_agreement": {
            "solo_vs_advice": paired_agreement(records, "solo", "advice"),
            "advice_vs_binding": paired_agreement(records, "advice", "binding"),
            "binding_vs_binding_card": paired_agreement(records, "binding", "binding_card"),
        },
        "interpretation": "Descriptive scoring only. Astra-choice agreement, rationale fidelity, audience alignment, criterion transfer, lookalike misuse and gate fidelity are distinct; per-condition intervals are Wilson 95% intervals, not significance tests. Paired counts use matching run_id/case_id rows and are not significance tests.",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("records", type=Path, help="JSONL session decisions")
    args = parser.parse_args(argv)
    try:
        report = summarize(load_records(args.records))
    except (OSError, UnicodeError, ValueError) as error:
        print(json.dumps({"error": str(error)}, sort_keys=True))
        return 2
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
