"""Check sanitized recovery observations. No commands or raw logs as evidence."""
import json
import sys


def verify(case):
    # The caller independently observes the same target before and after each step.
    # The expected and observed values are opaque fingerprints, never file contents.
    source, result = case["input"], case["output"]
    target = source["trigger"]
    actual = source.get("observed_trigger", target)
    expected = source["expected"]
    before, after = result["before"], result["after"]
    if ("failed" in source) != ("retry" in result):
        raise ValueError("Report the failed approach and its result together")
    retry = result.get("retry", before)
    control = source["control"]
    for value in (expected, before, retry, after, control, result["control"]):
        if not isinstance(value, str) or not value or len(value) > 128:
            raise ValueError("Missing observation")
    if before == expected or retry != before or control != result["control"]:
        raise ValueError("No unchanged failure or preservation check failed")
    if actual != target:
        # A different cause must be demonstrated by a successful alternative.
        if after == expected or result["alternative"] != expected:
            raise ValueError("Unverified counterexample")
        verdict = "exclude"
    elif after == expected:
        verdict = "support"
    elif result.get("alternative") == expected:
        verdict = "conflict"
    else:
        raise ValueError("Unresolved")
    if source.get("failed") == source["diagnostic"]:
        raise ValueError("Diagnostic must distinguish the failed approach")
    return {"pass": True, "trigger": target, "other": actual, "failed": source.get("failed"),
            "diagnostic": source["diagnostic"], "incident": source["incident"],
            "sample": [actual, expected, before], "verdict": verdict}


if __name__ == "__main__":
    try:
        print(json.dumps(verify(json.load(sys.stdin))))
    except (ValueError, KeyError, TypeError, AttributeError):
        print(json.dumps({"pass": False}))
