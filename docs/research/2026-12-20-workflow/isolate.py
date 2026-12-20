"""Post-hoc mechanism check. These are researcher edits, never solver responses."""
import json
from pathlib import Path
import os
import subprocess
import sys
import tempfile
from cross import test
from ownership import LOG, read
from study import code


def variants():
    luna = code(read("lead-patch"))
    astra = code(read("direct-patch"))
    yield "detailed", luna
    yield "reference", astra
    count = luna
    for old,new in [
        ("cargo_summary(line: &str) -> Option<u64>", "cargo_summary(line: &str) -> Option<(u64,u64)>"),
        ('for suffix in [" ignored", " measured", " filtered out"]',
         'let ignored = fields.next()?.strip_suffix(" ignored")?.parse::<u64>().ok()?;\n        for suffix in [" measured", " filtered out"]'),
        ("\n        Some(count)\n", "\n        Some((count,ignored))\n"),
        ("let mut suite_has_records", "let mut skipped=0u64;\n            let mut suite_has_records"),
        ("let Some(count) = cargo_summary", "let Some((count,ignored)) = cargo_summary"),
        ("if pending != count {", "if pending != count || skipped != ignored {"),
        ("pending = 0;\n                    suite_has_records", "pending = 0; skipped=0;\n                    suite_has_records"),
        ("// An ignored test is observed, but never satisfies a requirement.", "skipped += 1;"),
    ]:
        if count.count(old)!=1:
            raise ValueError(old)
        count=count.replace(old,new)
    yield "count",count
    for name,source in [("syntax",luna),("both",count)]:
        yield name,source.replace('result.starts_with("ignored ")','result.starts_with("ignored, ")')
    yield "remove-count",astra.replace(" || ignored != Some(suite_skipped)", "")


def capture():
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        (root/"src").mkdir()
        (root/"Cargo.toml").write_text('[package]\nname="sample"\nversion="0.1.0"\nedition="2021"\n')
        (root/"src/lib.rs").write_text('#[test] fn read() {}\n#[test] #[ignore = "offline"] fn remote() {}\n')
        p=subprocess.run(["cargo","test","--lib","--offline","--","--test-threads=1"],
                         cwd=root,text=True,capture_output=True,check=True)
        if "read ... ok" not in p.stdout or "remote ... ignored" not in p.stdout:
            raise ValueError("unexpected output")
        return p.stdout


if __name__=="__main__":
    if os.environ.get("CI") or os.environ.get("GITHUB_ACTIONS") or os.environ.get("AMP_REVIEWED")!="--reviewed":
        raise SystemExit("manual review required")
    work=Path(sys.argv[1]).resolve()
    binary=work/"target/debug"/("amp.exe" if os.name=="nt" else "amp")
    reason=LOG/"reason.txt"
    if not reason.exists():
        real=capture()
        with reason.open("x") as f:
            json.dump(real,f)
    real=json.loads(reason.read_text())
    print(real,flush=True)
    for name,body in variants():
        if (LOG/(name+".reason")).exists():
            continue
        test(work,name,body)
        exits=[]
        for label in ["read","remote"]:
            packet=dict(runner="cargo",expected_tests=[label],exit_code=0,output=real)
            run=subprocess.run([binary,"verify","tests","--request","-"],input=json.dumps(packet).encode(),
                               capture_output=True,timeout=10)
            exits.append(run.returncode)
        with (LOG/(name+".reason")).open("x") as f:
            json.dump(exits,f)
        print(name,exits,flush=True)
