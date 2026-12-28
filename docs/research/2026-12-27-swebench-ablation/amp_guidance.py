"""Pinned excerpts of actual AMP skill and relevant guides, within a context cap."""
import hashlib
import json
from pathlib import Path

from transport import AMP_SYSTEM, messages_for_direct

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PIN = json.loads((HERE / "guidance.json").read_text(encoding="utf8"))
INPUT_BYTE_CAP = 8192 - 2304 - 512
GUIDANCE = "\nAMP guidance excerpts:\n" + "\n\n".join(PIN["excerpts"])


def verify_sources():
    for name, expected in PIN["sources"].items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != expected:
            raise ValueError("AMP guidance changed: " + name)


def enabled(packet):
    return {**packet, "payload": {**packet["payload"], "task": packet["payload"]["task"] + GUIDANCE}}


def input_bytes(packet):
    # UTF-8 byte count conservatively bounds ordinary text tokens. Reserve 512
    # tokens separately for the model's chat template and special tokens.
    user = messages_for_direct(packet)[0]["content"]
    return len(user.encode("utf8")) + len(AMP_SYSTEM.encode("utf8"))


def check_context(packet):
    if input_bytes(enabled(packet)) > INPUT_BYTE_CAP:
        raise ValueError("conservative context bound exceeded")
