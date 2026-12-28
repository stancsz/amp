"""Carry the failed pre-dispatch reservation forward without changing its evidence."""
import hashlib
from pathlib import Path

CASE = "django__django-11749"
GROUP = CASE + "-amp/"
PINS = {"run.json": "e1fd0efbfb8b26ce87b4c631a045a8ac8a2c9a4bdb2b47576269e1c1e4bb096a",
        GROUP + "outcome.json": "77db44bab6000d693a426ff2cf0e84dfa74dc03de1430af8200b638f5f2694ab",
        GROUP + "context-0.json": "0eec3aae4d28fc1b48aef03284e506bc9ffd45d5b82579d0f7e033c11d6f66ab",
        GROUP + "request-0.json": "8d76b65fd6c460ac7eb4c665bdeaafd1899c59e0eb900cefed50578bf34db5d5",
        GROUP + "trace.jsonl": hashlib.sha256(b"").hexdigest(),
        GROUP + "patch.diff": hashlib.sha256(b"").hexdigest()}


def verify(root):
    root = Path(root).resolve()
    if (root / "events.jsonl").exists() or (root / "complete.json").exists():
        raise ValueError("prior run contains unexpected runtime events")
    for name, expected in PINS.items():
        if hashlib.sha256((root / name).read_bytes()).hexdigest() != expected:
            raise ValueError("prior evidence changed: " + name)
    return {(CASE, "amp"): 1}


def new_limit(case, arm, prior):
    # Match both arms on the affected case, including the reserved attempt.
    from protocol import CALLS
    return CALLS - max((n for (c, _), n in prior.items() if c == case), default=0)
