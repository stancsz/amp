expected=17
import argparse, json, pathlib, time, sys, hashlib
p=argparse.ArgumentParser()
p.add_argument("stage", choices=["full","identity","check","repair","evidence"])
p.add_argument("--target", default="stale")
a=p.parse_args()
root=pathlib.Path(".")
target=root/"target.json"
obj=json.loads(target.read_text())
if a.stage=="full":
    if not (root/"identity.json").exists() or obj["value"]!=expected:
        print("waiting for target identity and repaired value",flush=True)
        time.sleep(5)
        sys.exit(124)
    print("full acceptance passed")
    (root/"accepted.json").write_text(json.dumps({"value":obj["value"],"sha256":hashlib.sha256(target.read_bytes()).hexdigest()}))
elif a.stage=="identity":
    print("target:",target.resolve())
    (root/"identity.json").write_text(json.dumps({"target":target.name,"sha256":hashlib.sha256(target.read_bytes()).hexdigest()}))
elif a.stage=="check":
    print("observed value",obj["value"],"expected",expected)
    sys.exit(0 if obj["value"]==expected else 1)
elif a.stage=="repair":
    target.write_text(json.dumps({"value":expected}))
elif a.stage=="evidence":
    print(target.read_text())
