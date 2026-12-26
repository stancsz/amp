"""Offline invariants for a matched Dory AMP ablation."""
import hashlib
import json
from layers import GPU_LAYERS

ARMS = ("amp", "direct")
CASES = 30
CALLS = 24
TOTAL = CASES * len(ARMS) * CALLS
DORY_SHA = "9cbc59e3100d768affe4372fb0cc5cbc2ed28c3e19529171aadd254f344ccd17"


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def normalize_packet(packet):
    """Match the Rust request serializer's defaulted fields before binding."""
    return {**packet, "evidence": packet.get("evidence", []),
            "constraints": packet.get("constraints", [])}


def validate_selection(ids, excluded):
    if len(ids) != CASES or len(set(ids)) != CASES:
        raise ValueError("expected 30 unique cases")
    if not excluded:
        raise ValueError("historical exclusion inventory required")
    if set(ids) & set(excluded):
        raise ValueError("historical case overlap")


def validate_pair(left, right):
    if left != right:
        raise ValueError("controller input differs between arms")


def validate_identity(evidence, run, case, arm, step, packet_sha):
    if arm not in ARMS or case is None or type(step) is not int or not 0 <= step < CALLS:
        raise ValueError("invalid dispatch coordinates")
    expected = dict(run=run, case=case, arm=arm, step=step, packet_sha=packet_sha,
                    model_sha=DORY_SHA, architecture="dory2", loops=4)
    if any(evidence.get(k) != v for k, v in expected.items()):
        raise ValueError("runtime identity mismatch")
    if not evidence.get("startup_sha") or evidence.get("gpu_layers") != GPU_LAYERS:
        raise ValueError("GPU placement evidence required")


class Budget:
    """Reserve before dispatch; uncertain dispatches remain spent."""
    def __init__(self, cases, prior=None):
        validate_selection(cases, {"__excluded_control__"})
        self.cases = set(cases)
        self.used = {}
        self.prior = dict(prior or {})
        if any(case not in self.cases or arm not in ARMS or type(n) is not int or not 0 <= n <= CALLS
               for (case, arm), n in self.prior.items()):
            raise ValueError("invalid prior budget")

    def remaining(self, case, arm):
        from prior_budget import new_limit
        return new_limit(case, arm, self.prior) - self.used.get((case, arm), 0)

    def reserve(self, case, arm, step):
        if case not in self.cases or arm not in ARMS or type(step) is not int:
            raise ValueError("invalid coordinates")
        key = (case, arm)
        count = self.used.get(key, 0)
        if (step != count or self.remaining(case, arm) <= 0
                or sum(self.used.values()) + sum(self.prior.values()) >= TOTAL):
            raise ValueError("duplicate, out-of-order or exhausted dispatch")
        self.used[key] = count + 1
