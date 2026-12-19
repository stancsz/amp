"""Explicitly authorized, one-request-per-case synthetic CLI dogfood.

Run separately from CI. The output is a new evidence file, never a retry log.
"""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess


ROOT = Path(__file__).resolve().parents[3]
FIX = ROOT / "docs/research/2026-12-19-initial-pilot/fixtures"


def packet(operation, goal, payload, evidence=(), constraints=()):
    return dict(schema_version=1, operation=operation, goal=goal, payload=payload,
                evidence=list(evidence), constraints=list(constraints))


def normalized(text):
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))


def contains(*words):
    return lambda contribution: all(word in normalized(contribution.get("text", "")) for word in words)


def cases():
    yield "decide", packet("decide", "Which option is the even integer?", {
        "options": [{"id": "A", "text": "7"}, {"id": "B", "text": "8"}]},
        ("An integer is even when divisible by two.",)), (), "completed", lambda c: c.get("option_id") == "B"
    yield "decide-why", packet("decide", "Which option preserves old readers?", {
        "options": [{"id": "A", "text": "Add an unknown v1 key"}, {"id": "B", "text": "Create a separate v2"}],
        "why": True}, ("Old readers reject unknown keys.",)), (), "completed", lambda c: c.get("option_id") == "B" and bool(c.get("why"))
    yield "improve", packet("improve", "Correct the arithmetic.", {"draft": "2 + 2 = 5"},
        ("Two plus two equals four.",)), (), "completed", lambda c: c.get("type") == "correction" and any(x in normalized(c.get("text", "")).split() for x in ("4", "four"))
    yield "ask", packet("ask", "What is the synthetic verification code? Return the code.", {},
        ("The code is 7193.",)), (), "completed", contains("7193")
    yield "prompt", packet("prompt", "Write a brief for a test runner.", {"task": "Require at least one executed test and fail on zero tests."},
        ("An empty run can exit zero.",)), (), "completed", lambda c: "test" in normalized(c.get("text", "")) and "zero" in normalized(c.get("text", ""))
    yield "insufficient", packet("ask", "What is the secret code?", {},
        ("No code has been provided.",), ("Do not guess.",)), (), "insufficient", lambda _: True
    yield "image", packet("ask", "Read the displayed digits only.", {}), (FIX / "visual/cue.png",), "completed", contains("83242")
    yield "audio", packet("ask", "Return the single spoken word.", {}), (FIX / "audio/speech.wav",), "completed", contains("elephant")
    yield "combined", packet("ask", "Return the displayed digits and single spoken word in that order.", {}), (FIX / "visual/cue.png", FIX / "audio/speech.wav"), "completed", lambda c: "83242 elephant" in normalized(c.get("text", ""))
    yield "text", packet("ask", "Return the code from the attached text.", {}), (FIX / "keys/code.txt",), "completed", contains("83242")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", required=True)
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    env = {key: value for key, value in os.environ.items() if not key.startswith("BABY_ASTRA_")}
    all_passed = True
    with args.output.open("x", encoding="utf-8") as output:
        for name, request, attachments, expected, accept in cases():
            flags = ["--request", "-", "--model", "gpt-6.3-astra", "--effort", "low"]
            for file in attachments:
                flags.extend(["--attach", str(file)])
            payload = json.dumps(request).encode("utf-8")
            validated = subprocess.run([args.binary, "validate", *flags], input=payload, capture_output=True, env=env)
            if validated.returncode != 0:
                raise RuntimeError(f"{name}: validation rejected, no dispatch")
            result = subprocess.run([args.binary, "run", *flags, "--provider", "codex"], input=payload, capture_output=True, env=env)
            response = json.loads(result.stdout)
            receipt = response.get("receipt", {})
            passed = (response.get("status") == expected and receipt.get("dispatch_count") == 1
                      and receipt.get("synthetic") is False and receipt.get("provider") == "codex"
                      and result.returncode == (0 if expected == "completed" else 2)
                      and accept(response.get("contribution", {})))
            output.write(json.dumps(dict(case=name, request=request, attachments=[str(f.relative_to(ROOT)) for f in attachments],
                                         expected=expected, passed=passed, exit_code=result.returncode,
                                         response=response), ensure_ascii=False) + "\n")
            output.flush()
            print(name, response.get("status"), passed, flush=True)
            all_passed &= passed
            if response.get("status") in ("uncertain", "incomplete", "failed", "rejected"):
                break
    return 0 if all_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
