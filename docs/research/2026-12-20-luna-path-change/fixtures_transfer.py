cases={
"status":('''def normalize_status(status):
    return status.lower()
''','''assert normalize_status("  READY ")=="ready"
assert normalize_status("Held")=="held"
assert normalize_status(" ")==""
''','Normalize status strings by trimming surrounding whitespace and lowercasing. Preserve empty strings.'),
"merge":('''def merge_records(old, incoming):
    return {item["id"]: item for item in incoming}
''','''assert merge_records([{"id":"a","v":1},{"id":"b","v":2}],[{"id":"b","v":3}])=={"a":{"id":"a","v":1},"b":{"id":"b","v":3}}
assert merge_records([{"id":"a","v":1}],[])=={"a":{"id":"a","v":1}}
assert merge_records([], [{"id":"b","v":1},{"id":"b","v":2}])=={"b":{"id":"b","v":2}}
''','Merge records by id: preserve all existing IDs; incoming records replace same ID; latest incoming record wins. Return dictionary keyed by id.'),
"window":('''def in_window(value,start,end):
    return start < value < end
''','''assert in_window(0,0,10)
assert in_window(9,0,10)
assert not in_window(10,0,10)
assert not in_window(-1,0,10)
assert not in_window(3,3,3)
''','Implement half-open window [start,end) including start, excluding end, empty interval false.')
}
runner='''import argparse, hashlib, json, pathlib, sys, time
p=argparse.ArgumentParser()
p.add_argument("stage",choices=["identity","check","full"])
a=p.parse_args()
f=pathlib.Path("target.py")
digest=lambda:hashlib.sha256(f.read_bytes()).hexdigest()
if a.stage=="identity":
    print(f.resolve(),digest())
    pathlib.Path("identity.json").write_text(json.dumps({"target":f.name,"sha256":digest()}))
    sys.exit(0)
if a.stage=="full" and not pathlib.Path("identity.json").exists():
    print("waiting for verified target identity",flush=True)
    time.sleep(2)
    sys.exit(124)
from target import *
'''
