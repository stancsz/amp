"""Evaluate supplied checkpoint evidence. The caller must authenticate it."""
from graphlib import CycleError, TopologicalSorter
import runpy
from pathlib import Path
import json
import sys

triggers = runpy.run_path(str(Path(__file__).with_name("consult.py")))["triggers"]


def decomposition(outcomes=(), *, material=False, astra_receipt=None):
    """Return a dependency order for independently verifiable outcomes."""
    if type(material) is not bool:
        raise ValueError("material must be a boolean")
    if material and not valid_astra(astra_receipt):
        return "consult", "strong"
    graph = {}
    for row in outcomes:
        name = row.get("id")
        if not name or name in graph or not row.get("check"):
            return "hold", "invalid outcome"
        graph[name] = tuple(row.get("deps", ()))
    if not graph or any(dep not in graph for deps in graph.values() for dep in deps):
        return "hold", "missing dependency"
    try:
        order = tuple(TopologicalSorter(graph).static_order())
    except CycleError:
        return "hold", "dependency cycle"
    return "ready", order


def valid_astra(receipt):
    return (isinstance(receipt, dict) and receipt.get("status") == "completed"
            and receipt.get("synthetic") is False
            and type(receipt.get("dispatch_count")) is int and receipt["dispatch_count"] == 1
            and receipt.get("provider") in {"codex", "openai-api", "openrouter", "openai-compatible"}
            and receipt.get("served_model") == "gpt-6.3-astra")


def delegated_taste(options, initial, receipt=None, override=None):
    """Model the explicit Astra-first creative mandate."""
    if (not isinstance(options, list) or len(options) < 2
            or not all(isinstance(o, str) and o.strip() for o in options)
            or len(set(options)) != len(options) or initial not in options):
        return "hold", "invalid options"
    if not valid_astra(receipt) or receipt.get("choice") not in options:
        return "hold", "missing verified Astra choice"
    if override:
        if (override.get("reason") not in {"user", "factual", "safety", "infeasible"}
                or not override.get("evidence") or override.get("approved") is not True
                or override.get("choice") not in options):
            return "hold", "unverified override"
        return "deliver", override["choice"]
    return "deliver", receipt["choice"]


def commitment(method, baseline, version):
    if (not valid_version(version) or not baseline or not valid_version(baseline.get("version"))
            or baseline.get("version") != version or not baseline.get("check")):
        return "hold", "current baseline required"
    if (not method or not method.get("objective_order")
            or not all(method.get(k) for k in ("technique", "cross_check", "recovery"))):
        return "hold", "method required"
    return "commit", baseline["check"]


def recovery(*, paused=False, authorized=True, remaining=0, settled=False,
             deciding_check=False, failures=0, minutes=0, symptoms=0,
             negligible=False, replacement=False, material=False, consequential=False, astra_receipt=None):
    if paused:
        return "stop", "paused"
    if not authorized:
        return "hold", "permission"
    if type(material) is not bool or type(consequential) is not bool:
        raise ValueError("material and consequential must be booleans")
    reasons = triggers(failures, minutes, symptoms, negligible, replacement)
    if material or consequential or reasons:
        if valid_astra(astra_receipt):
            return "local", "Astra guidance received"
        if remaining <= 0:
            return "hold", "Astra allowance required"
        return "consult", "strong"
    if settled:
        return "local", "settled"
    if deciding_check:
        return "check", "deciding check"
    return "local", "ordinary triage"


def acceptance(required, proof, version, *, paused=False, pending_receipt=False):
    if paused:
        return "stop", "paused"
    if pending_receipt:
        return "hold", "receipt pending"
    if not valid_version(version):
        return "hold", "current version required"
    if not required or len(set(required)) != len(required):
        return "hold", "invalid outcomes"
    missing = tuple(name for name in required if not proof.get(name)
                    or not valid_version(proof[name].get("version"))
                    or proof[name].get("version") != version
                    or proof[name].get("passed") is not True)
    return ("continue", missing) if missing else ("complete", tuple(required))


def valid_version(version):
    return type(version) is int and version > 0


def checkpoint(packet):
    """Evaluate all concerns in order without dispatching or modifying files."""
    checks = ((decomposition, {"ready"}), (delegated_taste, {"deliver"}),
              (commitment, {"commit"}), (recovery, {"local"}), (acceptance, {"complete"}))
    if not isinstance(packet, dict) or set(packet) != {fn.__name__ for fn, _ in checks}:
        raise ValueError("Expected inputs for all five checkpoint concerns")
    if any(not isinstance(packet[fn.__name__], dict) for fn, _ in checks):
        raise ValueError("Expected an input object for each concern")
    if packet["recovery"].get("paused") or packet["acceptance"].get("paused"):
        return dict(status="pending", concern="recovery", results={
            "recovery": dict(action="stop", detail="paused")})
    results = {}
    for fn, accepted in checks:
        inputs = packet[fn.__name__]
        if not isinstance(inputs, dict):
            raise ValueError("Expected an input object for " + fn.__name__)
        inputs = inputs.copy()
        leverage = inputs.pop("high_leverage", False)
        if fn in (commitment, acceptance):
            material = inputs.pop("material", False)
            if type(material) is not bool:
                raise ValueError("material must be a boolean")
            if material and type(leverage) is bool:
                leverage = True
        if type(leverage) is not bool:
            raise ValueError("high_leverage must be a boolean")
        receipt = inputs.pop("astra_receipt", inputs.get("receipt"))
        if fn in (decomposition, recovery):
            if leverage:
                inputs["material"] = True
            action, detail = fn(**inputs, astra_receipt=receipt)
        elif leverage and not valid_astra(receipt):
            action, detail = "consult", "strong"
        else:
            action, detail = fn(**inputs)
        results[fn.__name__] = dict(action=action, detail=detail)
        if action not in accepted:
            return dict(status="pending", concern=fn.__name__, results=results)
    return dict(status="ready", results=results)


def main():
    try:
        request = json.load(sys.stdin)
        if request["concern"] == "checkpoint":
            print(json.dumps(checkpoint(request["input"])))
            return 0
        functions = {f.__name__: f for f in
                     (decomposition, delegated_taste, commitment, recovery, acceptance)}
        action, detail = functions[request["concern"]](**request["input"])
        print(json.dumps(dict(action=action, detail=detail)))
    except (AttributeError, KeyError, TypeError, ValueError) as exc:
        print(json.dumps(dict(error=str(exc))))
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
