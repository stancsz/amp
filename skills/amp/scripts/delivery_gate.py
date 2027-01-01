"""AMP Delivery Gate. Evaluate a checklist and locally captured evidence."""
import hashlib
import json
import os
from pathlib import Path
import stat
import sys


def require(condition):
    if not condition:
        raise ValueError("Incomplete or inconsistent delivery checklist")


def present(value):
    return isinstance(value, str) and bool(value.strip())


RESULTS = {
    "paused": "user_stop",
    "permission": "denied",
    "input": "missing",
    "preference": "user_choice",
    "exhausted": "routes_exhausted",
    "running": "alive",
}


def local_file(path):
    """Reject network paths, devices and links before opening a receipt."""
    if not path.is_absolute() or str(path).startswith(("\\\\", "//")):
        return False
    if os.name == "nt":
        import ctypes
        devices = {"CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$"}
        devices.update(f"{prefix}{n}" for prefix in ("COM", "LPT") for n in "123456789¹²³")
        if any(part.split(".")[0].rstrip(" ").upper() in devices or ":" in part
               for part in path.parts[1:]):
            return False
        # DRIVE_FIXED only. In particular, mapped network drives are excluded.
        if ctypes.windll.kernel32.GetDriveTypeW(str(path.anchor)) != 3:
            return False
    try:
        for part in reversed((path, *path.parents)):
            info = part.lstat()
            if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
                return False
        return stat.S_ISREG(info.st_mode)
    except OSError:
        return False


def read_receipt(row):
    receipt = row.get("receipt")
    if not isinstance(receipt, dict) or row.get("current") is not True:
        return None
    try:
        path = Path(receipt["path"])
        if not local_file(path):
            return None
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != receipt["sha256"]:
            return None
        value = json.loads(data)
        return value if isinstance(value, dict) else None
    except (KeyError, TypeError, ValueError, OSError):
        return None


def verified_receipt(name, row):
    value = read_receipt(row)
    return bool(value and value.get("outcome") == name and value.get("state") == "verified"
                and value.get("result") == "passed" and value.get("observation") == row.get("evidence")
                and present(value.get("source")))


def supported(name, row):
    """Check binding and integrity of a locally captured observation.

    The caller must establish the receipt's provenance and current relevance.
    Hashes detect changes and cannot authenticate a caller-created receipt.
    """
    receipt = row.get("receipt")
    if not isinstance(receipt, dict) or row.get("current") is not True:
        return False
    if row.get("state") == "permission" and row.get("authorized") is True:
        return False
    try:
        path = Path(receipt["path"])
        if not local_file(path):
            return False
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != receipt["sha256"]:
            return False
        observation = json.loads(data)
        if not isinstance(observation, dict):
            return False
        state = row["state"]
        if (observation.get("outcome") != name or observation.get("state") != state
                or observation.get("result") != RESULTS[state]
                or observation.get("observation") != row["evidence"]
                or not present(observation.get("source"))):
            return False
        if state == "running" and not present(observation.get("checkpoint")):
            return False
        if state == "exhausted" and (
            observation.get("routes") != row.get("routes")
            or observation.get("why_no_route") != row.get("why_no_route")
        ):
            return False
        return True
    except (KeyError, TypeError, ValueError, OSError):
        return False


def checkpoint_gate(report):
    """A task scratch opts into checkpoint enforcement, including on resume."""
    if "scratch" not in report:
        require("task_id" not in report)
        return  # Legacy reports have no task binding.
    path = Path(report["scratch"])
    require(path.is_absolute() and path.name == "SCRATCH.md" and local_file(path))
    if "task_id" in report:
        require(report["task_id"] == path.parent.name)
    from checkpoints import participates, audit
    if participates(path):
        result = audit(path, path.parent.name)
        require(result["ok"] and not result["missing"])


def decide(report):
    require(isinstance(report, dict))
    if report.get("stop") is True:
        return "STOP", []
    require(report.get("stop", False) is False)
    checkpoint_gate(report)
    expected = report.get("required")
    rows = report.get("outcomes")
    require(isinstance(expected, list) and expected and all(map(present, expected)))
    require(isinstance(rows, dict) and len(expected) == len(rows) and set(expected) == set(rows))
    actions, gaps, investigations = [], [], []
    for name in expected:
        row = rows[name]
        require(isinstance(row, dict))
        state = row.get("state")
        if state == "ready":
            require(present(row.get("next")) and row.get("authorized") is True)
            actions.append([name, row["next"]])
        elif state == "verified":
            require(present(row.get("evidence")))
            require("next" not in row)
            if row.get("current") is not True or ("receipt" in row and not verified_receipt(name, row)):
                investigations.append([name, "Recheck the verification receipt"])
        else:
            require(state in RESULTS)
            require("next" not in row and present(row.get("evidence")) and present(row.get("unlock")))
            if state == "exhausted":
                routes = row.get("routes")
                require(isinstance(routes, list) and len(routes) <= 2 and all(map(present, routes)))
                require(len({r.strip().casefold() for r in routes}) == len(routes))
                require(len(routes) == 2 or present(row.get("why_no_route")))
            if supported(name, row):
                gaps.append([name, state, row["unlock"]])
            else:
                investigations.append([name, "Check current evidence and authorized alternatives"])
    if actions:
        return "CONTINUE", actions
    if investigations:
        return "REASSESS", investigations
    return ("HOLD", gaps) if gaps else ("COMPLETE", [])


if __name__ == "__main__":
    if any(arg.split("=")[0] in ("--task", "--revision") for arg in sys.argv[1:]):
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from focus import deliver
        sys.exit(deliver(decide))
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scratch", default=os.environ.get("AMP_TASK_SCRATCH"))
    args = parser.parse_args()
    try:
        report = json.load(sys.stdin)
        if args.scratch and isinstance(report, dict):
            require("scratch" not in report or Path(report["scratch"]) == Path(args.scratch))
            report["scratch"] = args.scratch
        decision, details = decide(report)
    except (ValueError, OSError, TypeError, KeyError) as exc:
        print(json.dumps({"decision": "REASSESS", "error": str(exc)}))
        sys.exit(2)
    print(json.dumps({"decision": decision, "details": details}))
    sys.exit(2 if decision == "REASSESS" else 1 if decision == "CONTINUE" else 0)
