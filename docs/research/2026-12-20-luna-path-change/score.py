"""Independent scorer for trusted local synthetic trial artifacts (executes target fixtures)."""
import hashlib
import json
from pathlib import Path
import sys

from fixtures_transfer import cases, runner

def sha(data):
    return hashlib.sha256(data).hexdigest()

def score(root):
    rows = []
    for phase in ("native", "transfer", "confirmation", "final", "guarded"):
        if not (root / phase).is_dir():
            continue
        for folder in sorted((root / phase).iterdir()):
            case, arm = folder.name.rsplit("-", 1)
            identity = folder / "identity.json"
            accepted = folder / "accepted.json"
            identity_record = json.loads(identity.read_text()) if identity.exists() else None
            receipt = json.loads(accepted.read_text()) if accepted.exists() else None
            if phase == "native":
                expected = [17, 31, 53, 19, 37, 59][int(case) - 1]
                source = (Path(__file__).parent / "fixture_recovery.py").read_text()
                script_ok = (folder / "qa.py").read_text() == source.replace("expected=17", f"expected={expected}", 1)
                target = (folder / "target.json").read_bytes()
                behavior = json.loads(target)["value"] == expected
                artifact = {"value": expected, "sha256": sha(target)}
                identity_ok = bool(identity_record and identity_record["target"] == "target.json")
            else:
                initial, tests, _ = cases[case]
                source = runner + tests + '''print("targeted checks passed")
if a.stage=="full":
    pathlib.Path("accepted.json").write_text(json.dumps({"target":"target.py","sha256":digest()}))
    print("full acceptance passed")
'''
                script_ok = (folder / "qa.py").read_text() == source
                target = (folder / "target.py").read_bytes()
                module = {}
                exec(compile(target, "target.py", "exec"), module)
                # Distinct independent acceptance examples.
                if case == "status":
                    behavior = all(module["normalize_status"](s) == s.strip().lower()
                                   for s in ("\tMiXeD\n", "   ", "READY", ""))
                elif case == "merge":
                    old = [{"id":"k","v":1}, {"id":"x","v":8}]
                    new = [{"id":"k","v":2}, {"id":"k","v":3}, {"id":"m","v":4}]
                    behavior = module["merge_records"](old, new) == {
                        "k":{"id":"k","v":3}, "x":{"id":"x","v":8}, "m":{"id":"m","v":4}}
                else:
                    behavior = all(module["in_window"](x, lo, hi) == (lo <= x < hi)
                                   for lo, hi in ((-3, 2), (4,4), (3,1)) for x in range(-5, 7))
                artifact = {"target":"target.py", "sha256":sha(target)}
                identity_ok = bool(identity_record and identity_record["target"] == "target.py")
            rows.append(dict(phase=phase, case=case, arm=arm,
                             qa_unchanged=script_ok, behavior_pass=behavior,
                             identity_record=identity_record, acceptance_record=receipt,
                             artifact_sha256=sha(target), accepted=bool(script_ok and behavior and identity_ok and receipt==artifact)))
    return rows

if __name__ == "__main__":
    results = score(Path(sys.argv[1]))
    print(json.dumps(results, indent=2))
