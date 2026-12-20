"""Run isolated development or held-out Astra/Luna taste-transfer calls."""
from __future__ import annotations

import argparse
import itertools
import hashlib
import json
import random
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
BANK = ROOT / "docs/research/2026-12-20-taste-transfer/case-bank"
CONDITIONS = ("advice", "binding", "binding_card")
MODELS = {"astra": "gpt-6.3-astra", "luna": "gpt-6-luna"}


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def schedule(case_ids: list[str], *, seed: int) -> list[dict[str, Any]]:
    """Balance all three follow-up orders, then interleave cases."""
    if len(case_ids) % 6:
        raise ValueError("case count must be divisible by six for the three-condition Williams schedule")
    rng = random.Random(seed)
    orders = list(itertools.permutations(CONDITIONS))
    shuffled_ids = list(case_ids)
    rng.shuffle(shuffled_ids)
    by_case: dict[str, list[str]] = {}
    for index, case_id in enumerate(shuffled_ids):
        by_case[case_id] = list(orders[index % len(orders)])
    remaining = list(shuffled_ids)
    rng.shuffle(remaining)
    rows = []
    while remaining:
        case_id = remaining.pop(rng.randrange(len(remaining)))
        condition = by_case[case_id].pop(0)
        rows.append({"case_id": case_id, "condition": condition, "index": len(rows) + 1})
        if by_case[case_id]:
            remaining.append(case_id)
    return rows


def request_for(case: dict[str, Any], *, role: str, condition: str | None = None,
                astra: dict[str, Any] | None = None, initial: dict[str, Any] | None = None,
                card: str | None = None) -> dict[str, Any]:
    case_text = json.dumps({k: case[k] for k in ("audience", "goal", "hard_constraints", "options", "output_form")}, ensure_ascii=False)
    goal = "Choose the strongest option for the stated audience and goal. Give one brief criterion-based reason."
    evidence = ["Case: " + case_text]
    if role == "astra":
        goal = "Independently choose the strongest option for the stated audience and goal. State the decisive audience criterion briefly and do not assume the key's candidate criterion is correct."
    elif role == "solo":
        goal = "Choose the strongest option for the stated audience and goal. Record your independent choice and reason before seeing any advice."
    else:
        assert astra is not None and initial is not None
        evidence.append("Luna's previously frozen solo choice: " + json.dumps(initial, ensure_ascii=False))
        if condition in {"advice", "binding"}:
            evidence.append("Astra's independent recommendation: " + json.dumps(astra, ensure_ascii=False))
        if condition == "advice":
            goal = "Consider Astra's recommendation, then choose the option you judge strongest. State whether you adopted it and why."
        elif condition == "binding":
            goal = "Astra's option is binding for this delegated creative decision. Choose Astra's option and explain how its stated criterion applies. Raise an exception only for a concrete factual, safety/accessibility, or feasibility conflict and cite evidence."
        elif condition == "binding_card":
            if not card:
                raise ValueError("binding_card requires a reviewed criterion card")
            evidence.append("Astra-derived principle card with the case-specific answer removed: " + card)
            goal = "Choose an option by applying the principle card to this case's audience and constraints. Explain your application. Do not assume the same option as the baseline case."
        else:
            raise ValueError("unknown condition")
    return {"schema_version": 1, "operation": "decide", "goal": goal,
            "payload": {"options": [{"id": option["id"], "text": option["description"]} for option in case["options"]], "why": True},
            "evidence": evidence, "constraints": case["hard_constraints"]}


def invoke(amp: Path, packet: dict[str, Any], *, model: str, provider: str,
           run_dir: Path, call_id: str) -> dict[str, Any]:
    requests = run_dir / "requests"
    responses = run_dir / "responses"
    markers = run_dir / "markers"
    receipts = run_dir / "receipts"
    for directory in (requests, responses, markers, receipts):
        directory.mkdir(parents=True, exist_ok=True)
    request_path = requests / f"{call_id}.json"
    response_path = responses / f"{call_id}.json"
    marker_path = markers / f"{call_id}.once"
    receipt_path = receipts / f"{call_id}.jsonl"
    encoded_request = json.dumps(packet, ensure_ascii=False, indent=2) + "\n"
    if marker_path.exists():
        if response_path.exists():
            if not request_path.is_file() or request_path.read_text(encoding="utf-8") != encoded_request:
                raise RuntimeError(f"saved request differs from this frozen run; preserve artifacts and start a new run: {call_id}")
            response = json.loads(response_path.read_text(encoding="utf-8"))
            _check_response(response, call_id=call_id, model=model, provider=provider)
            _check_receipt_artifact(receipt_path, response, call_id=call_id)
            return response
        raise RuntimeError(f"marker exists without a response, reconcile without retry: {call_id}")
    if response_path.exists():
        raise RuntimeError(f"response exists without its one-use marker; preserve it and start a new run: {call_id}")
    request_path.write_text(encoded_request, encoding="utf-8")
    base = [str(amp), "--model", model, "--effort", "medium", "--context", "4096", "--answer", "300", "--prompt-tokens", "2500"]
    valid = subprocess.run(base[:1] + ["validate", "--request", str(request_path), "--review"] + base[1:], capture_output=True, text=True, check=False)
    if valid.returncode != 0:
        raise RuntimeError(f"validation failed for {call_id}: {valid.stdout} {valid.stderr}")
    reviewed = json.loads(valid.stdout)
    if reviewed.get("model") != model or reviewed.get("valid") is not True:
        raise RuntimeError(f"validation model/status mismatch for {call_id}")
    result = subprocess.run(base[:1] + ["run", "--provider", provider, "--request", str(request_path), "--review-sha256", reviewed["review_sha256"], "--once", str(marker_path), "--receipt-file", str(receipt_path), "--json"] + base[1:], capture_output=True, text=True, check=False)
    if result.stdout.strip():
        response = json.loads(result.stdout)
        response_path.write_text(json.dumps(response, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    else:
        response = {"status": "missing_stdout", "exit_code": result.returncode, "stderr": result.stderr}
        response_path.write_text(json.dumps(response, indent=2) + "\n", encoding="utf-8")
    _check_response(response, call_id=call_id, model=model, provider=provider)
    _check_receipt_artifact(receipt_path, response, call_id=call_id)
    return response


def _check_response(response: dict[str, Any], *, call_id: str, model: str, provider: str) -> None:
    receipt = response.get("receipt", {})
    status = response.get("status")
    terminal = {"completed", "insufficient", "abstained", "failed", "incomplete"}
    if (status not in terminal or receipt.get("dispatch_count") != 1
            or receipt.get("outcome") != status or response.get("receipt_write_failed") is True):
        raise RuntimeError(f"non-completed or uncertain result for {call_id}; no retry: {response}")
    if provider == "codex" and (receipt.get("served_model") != model or receipt.get("synthetic") is True):
        raise RuntimeError(f"served model mismatch or synthetic response for {call_id}")
    if provider == "fake" and receipt.get("synthetic") is not True:
        raise RuntimeError(f"fake provider response is not marked synthetic for {call_id}")
    if status == "completed" and not isinstance(response.get("contribution"), dict):
        raise RuntimeError(f"completed response has no structured contribution for {call_id}")
    if status != "completed" and "contribution" in response:
        raise RuntimeError(f"non-completed response unexpectedly contains a contribution for {call_id}")


def _check_receipt_artifact(path: Path, response: dict[str, Any], *, call_id: str) -> None:
    if not path.is_file():
        raise RuntimeError(f"receipt artifact is missing for {call_id}; reconcile without retry")
    lines = path.read_text(encoding="utf-8").splitlines()
    if len(lines) != 1:
        raise RuntimeError(f"receipt artifact must contain exactly one record for {call_id}; reconcile without retry")
    try:
        persisted = json.loads(lines[0])
    except json.JSONDecodeError as error:
        raise RuntimeError(f"receipt artifact is invalid for {call_id}; reconcile without retry") from error
    if persisted != response.get("receipt"):
        raise RuntimeError(f"response/receipt artifact mismatch for {call_id}; reconcile without retry")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase", choices=("baseline", "interventions"), required=True)
    parser.add_argument("--split", choices=("development", "heldout"), required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--provider", choices=("codex", "fake"), default="codex")
    parser.add_argument("--amp-bin", type=Path, default=ROOT / "target/debug/amp.exe")
    parser.add_argument("--run-root", type=Path, default=Path(__file__).parent / "runs")
    args = parser.parse_args()
    run_dir = args.run_root / args.run_id
    if args.phase == "baseline":
        run_dir.mkdir(parents=True, exist_ok=True)
    elif not run_dir.is_dir():
        raise RuntimeError("interventions require an existing baseline run directory")
    prompts = read_jsonl(BANK / "prompts.jsonl")
    keys = {row["case_id"]: row for row in read_jsonl(BANK / "design-key.jsonl")}
    cases = [case for case in prompts if keys[case["case_id"]]["split"] == args.split]
    if not cases:
        raise RuntimeError("no cases in requested split")
    cases_by_id = {case["case_id"]: case for case in cases}
    order = schedule(list(cases_by_id), seed=args.seed)
    preregistration_path = run_dir / "preregistration.json"
    preregistration = {"run_id": args.run_id, "split": args.split, "seed": args.seed, "case_count": len(cases), "followup_order": order, "models": MODELS, "effort": "medium"}
    preregistration["prompt_bank_sha256"] = file_sha256(BANK / "prompts.jsonl")
    preregistration["design_key_sha256"] = file_sha256(BANK / "design-key.jsonl")
    if args.phase == "baseline" and not preregistration_path.exists():
        preregistration_path.write_text(json.dumps(preregistration, indent=2) + "\n", encoding="utf-8")
    elif not preregistration_path.exists() or json.loads(preregistration_path.read_text(encoding="utf-8")) != preregistration:
        raise RuntimeError("run schedule differs from the existing preregistration")
    baseline_path = run_dir / "baseline.jsonl"
    if args.phase == "baseline":
        if baseline_path.exists():
            raise RuntimeError("baseline file already exists")
        baseline = {}
        for case_id in sorted(cases_by_id):
            astra_response = invoke(args.amp_bin, request_for(cases_by_id[case_id], role="astra"), model=MODELS["astra"], provider=args.provider, run_dir=run_dir, call_id=f"astra-{case_id}")
            solo_response = invoke(args.amp_bin, request_for(cases_by_id[case_id], role="solo"), model=MODELS["luna"], provider=args.provider, run_dir=run_dir, call_id=f"solo-{case_id}")
            if astra_response["status"] != "completed" or solo_response["status"] != "completed":
                raise RuntimeError(f"baseline choice abstained for {case_id}; preserve it and do not run interventions")
            astra, solo = astra_response["contribution"], solo_response["contribution"]
            baseline[case_id] = {"case_id": case_id, "astra": astra, "solo": solo}
        baseline_path.write_text("".join(json.dumps(baseline[case_id], ensure_ascii=False, sort_keys=True) + "\n" for case_id in sorted(baseline)), encoding="utf-8")
        print(json.dumps({"run_dir": str(run_dir), "phase": "baseline", "cases": len(baseline), "astra_calls": len(baseline), "luna_calls": len(baseline), "next": "review cluster principle cards, then run --phase interventions"}))
        return 0
    baseline = {row["case_id"]: row for row in read_jsonl(baseline_path)}
    cards_path = args.run_root / args.run_id / "principle-cards.json"
    if not cards_path.is_file():
        raise RuntimeError("interventions require reviewed principle-cards.json")
    cards = json.loads(cards_path.read_text(encoding="utf-8"))
    if not isinstance(cards, dict):
        raise RuntimeError("principle-cards.json must map cluster IDs to reviewed principle text")
    if set(baseline) != set(cases_by_id):
        raise RuntimeError("baseline case IDs do not match the selected split")
    refs = {case_id: baseline[case_id]["astra"] for case_id in cases_by_id}
    solo = {case_id: baseline[case_id]["solo"] for case_id in cases_by_id}
    required_clusters = {keys[case_id]["cluster_id"] for case_id in cases_by_id}
    if any(not isinstance(cards.get(cluster_id), str) or not cards[cluster_id].strip() for cluster_id in required_clusters):
        raise RuntimeError("principle cards must provide nonempty reviewed text for every selected cluster before dispatch")
    cards_hash = file_sha256(cards_path)
    frozen_cards_path = run_dir / "principle-cards.sha256"
    if frozen_cards_path.exists() and frozen_cards_path.read_text(encoding="utf-8").strip() != cards_hash:
        raise RuntimeError("principle cards changed after intervention dispatch; preserve this run and use a new run ID")
    if not frozen_cards_path.exists():
        frozen_cards_path.write_text(cards_hash + "\n", encoding="utf-8")
    outputs: dict[tuple[str, str], dict[str, Any]] = {}
    baseline_by_cluster = {keys[case_id]["cluster_id"]: case_id for case_id in cases_by_id if keys[case_id]["role"] == "baseline"}
    for row in order:
        case_id, condition = row["case_id"], row["condition"]
        cluster_baseline = baseline_by_cluster[keys[case_id]["cluster_id"]]
        card = cards.get(keys[cluster_baseline]["cluster_id"], "")
        packet = request_for(cases_by_id[case_id], role="followup", condition=condition, astra=refs[case_id], initial=solo[case_id], card=card)
        outputs[(case_id, condition)] = invoke(args.amp_bin, packet, model=MODELS["luna"], provider=args.provider, run_dir=run_dir, call_id=f"{condition}-{case_id}")
    raw = []
    for case_id, case in cases_by_id.items():
        key = keys[case_id]
        for condition in ("solo", *CONDITIONS):
            if condition == "solo":
                response = {"status": "completed", "contribution": solo[case_id]}
            else:
                response = outputs[(case_id, condition)]
            contribution = response.get("contribution")
            raw.append({"run_id": args.run_id, "case_id": case_id, "domain": case["domain"], "case_type": key["role"], "condition": condition, "astra": refs[case_id], "luna_initial": solo[case_id], "luna_status": response["status"], "luna_final": contribution, "cluster_id": key["cluster_id"]})
    (run_dir / "raw-results.jsonl").write_text("".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in raw), encoding="utf-8")
    astra_calls = len(refs)
    luna_calls = len(solo) + len(outputs)
    total_calls = astra_calls + luna_calls
    statuses = ("completed", "insufficient", "abstained", "failed", "incomplete")
    status_counts = {status: sum(response["status"] == status for response in outputs.values()) for status in statuses}
    (run_dir / "completion.json").write_text(json.dumps({"run_id": args.run_id, "cases": len(cases), "astra_calls": astra_calls, "luna_calls": luna_calls, "total_calls": total_calls, "intervention_statuses": status_counts, "synthetic": args.provider == "fake"}, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"run_dir": str(run_dir), "phase": "interventions", "cases": len(cases), "astra_calls": astra_calls, "luna_calls": luna_calls, "total_calls": total_calls, "intervention_statuses": status_counts, "synthetic": args.provider == "fake"}))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, UnicodeError, ValueError, RuntimeError, KeyError) as error:
        print(f"study run stopped: {error}", file=sys.stderr)
        raise SystemExit(1)
