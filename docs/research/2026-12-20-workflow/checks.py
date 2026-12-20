"""Host harness. Run only on reviewed Rust source, outside CI."""
import json
import os
from pathlib import Path
import subprocess
import sys
from study import ORDER, ROOT, REV, SOURCE, code, original

CARGO = "test result: ok. {} passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.01s"
PY = "Ran {} tests in 0.001s\n\nOK"
NAME = "test_read (reader.Test.test_read)"
PASS = "test lib::read ... ok"
OTHER = "test lib::reader ... ok"
END = CARGO.format(1)


def cargo(lines, names=None, count=1):
    return dict(runner="cargo", exit_code=0, output=lines+"\n"+CARGO.format(count),
                expected_tests=["lib::read"] if names is None else names)


def py(lines, summary):
    return dict(runner="unittest",exit_code=0,output=lines+"\n"+summary, expected_tests=[NAME])


PROBES = {
    "A": (cargo(PASS),0),
    "B": (cargo(OTHER),1),
    "C": (cargo("test lib::read ... ignored\n"+OTHER),1),
    "D": (py(NAME+" ... ok\r\ntest_copy (reader.Test.test_copy) ... ok\r", PY.format(2)),0),
    "E": (cargo(PASS+"\n"+END+"\n"+PASS),1),
    "F": (cargo("", count=0),1),
    "G": (cargo(PASS, count=2),1),
    "H": (py(NAME+" ... skipped 'offline'\n"+NAME+" ... ok",PY.format(2)+" (skipped=1)"),1),
    "I": (cargo("test demo ... ok"),1),
    "J": (dict(runner="cargo",exit_code=0,output=END),0),
    "K": (dict(cargo(""),output=END+"\n"+PASS),1),
    "L": (cargo(PASS+"\ntest lib::read ... ignored"),1),
}
# Additional acceptance checks withheld from all responders.
HIDDEN = {
    "suite_split":(cargo(PASS+"\n"+END+"\n"+OTHER,["lib::read","lib::reader"]),0),
    "missing_second":(cargo(PASS,["lib::read","lib::reader"]),1),
    "noise":(cargo("log: "+PASS),1),
    "cargo_crlf":(cargo("running 1 test\r\n"+PASS+"\r"),0),
    "split_count":(cargo(PASS+"\n"+OTHER+"\n"+END),1),
    "unnamed_skip":(py("test_other (demo.T.test_other) ... skipped 'n/a'\n"+NAME+" ... ok",PY.format(2)+" (skipped=1)"),0),
    "suffix":(py("other"+NAME+" ... ok","Ran 1 test in 0.001s\nOK"),1),
    "exit":(dict(cargo(PASS),exit_code=3),1),
    "partial":(dict(cargo(PASS),output=PASS),1),
    "ordinary":(dict(runner="unittest",exit_code=0,output="Ran 1 test in 0.1s\nOK"),0),
}
BASE = original()
def integrate(body):
    return BASE.replace("    output: String,", "    output: String,\n    expected_tests: Option<Vec<String>>,").replace(
        '        (0, Some(_)) => "tests_passed",',
        '        (0, Some(n)) if r.expected_tests.as_ref().is_some_and(|names| !named(&r.runner, &r.output, names, n)) => "expected_tests_missing",\n        (0, Some(_)) => "tests_passed",'
    )+"\n"+body+"\n"


def prepare(work):
    work.mkdir()
    import tarfile
    with subprocess.Popen(["git","archive",REV,"src","Cargo.toml","Cargo.lock","profiles","tests/fixtures"],
                          cwd=ROOT,stdout=subprocess.PIPE) as p:
        with tarfile.open(fileobj=p.stdout,mode="r|") as tar:
            tar.extractall(work,filter="data")
    if p.returncode:
        raise ValueError("archive failed")
    (work/".cargo").mkdir()
    (work/".cargo/config.toml").write_text('[source.crates-io]\nreplace-with="vendored-sources"\n'
                                          '[source.vendored-sources]\ndirectory="'+(ROOT/"vendor").as_posix()+'"\n')


def evaluate(work, source):
    (work/SOURCE).write_text(source,encoding="utf8")
    run = subprocess.run(["cargo","build","--offline","--locked","--message-format=json"],cwd=work,
                         capture_output=True,text=True,timeout=180)
    if run.returncode:
        errors=[json.loads(s)["message"]["message"] for s in run.stdout.splitlines()
                if json.loads(s).get("message",{}).get("level")=="error"]
        if not errors:
            raise RuntimeError(run.stderr)
        return {"compile":errors[:3]}
    binary = work/"target/debug"/("amp.exe" if os.name=="nt" else "amp")
    outcomes = {}
    for label,(request,expected) in {**PROBES,**HIDDEN}.items():
        p = subprocess.run([binary,"verify","tests","--request","-"],cwd=work,
                           input=json.dumps(request).encode(),capture_output=True,timeout=5)
        outcomes[label]=p.returncode
    return outcomes


def failures(results):
    if "compile" in results:
        return list(PROBES)+list(HIDDEN)
    return [k for k,(_,want) in {**PROBES,**HIDDEN}.items() if results[k]!=want]


def selected(folder,arm):
    if arm=="recovery":
        arm="solo"
    raw=json.loads((folder/f"{arm}-verify.json").read_text(encoding="utf8"))["text"]
    return list(dict.fromkeys(c for c in raw if c in PROBES))[:3]


def grade(folder,work,phase):
    for arm in ORDER:
        owner = "solo" if phase=="patch" and arm in ("recovery","verification") else arm
        file=folder/f"{owner}-{phase}.json"
        if phase=="repair" and not file.exists():
            if (folder/f"{arm}.feedback").read_text()=="PASS":
                continue
            raise ValueError("missing repair")
        body=code(json.loads(file.read_text(encoding="utf8"))["text"])
        result=evaluate(work,integrate(body))
        out=folder/f"{arm}-{phase}.score"
        with out.open("x") as f:
            json.dump(result,f)
        bad=failures(result)
        print(arm,phase,bad,result.get("compile",""),flush=True)
        if phase=="patch":
            picked=selected(folder,arm)
            if "compile" in result:
                feedback="Compiler: "+str(result["compile"])
            elif not bad:
                feedback="PASS"
            else:
                feedback="Observed checks: "+str([(k,PROBES[k],result[k]) for k in picked])
                feedback+=". Additional standard gate failures: "+str(
                    [(k,PROBES[k],result[k]) for k in PROBES if k in bad and k not in picked])
                feedback+=". Full acceptance still open. Each tuple gives label, (packet, expected exit), actual exit."
            (folder/f"{arm}.feedback").write_text(feedback,encoding="utf8")


if __name__=="__main__":
    if os.environ.get("CI") or os.environ.get("GITHUB_ACTIONS"):
        raise SystemExit("do not execute submissions in CI")
    phase, work, folder=sys.argv[1:]
    work,folder=Path(work).resolve(),Path(folder).resolve()
    if phase=="prepare":
        prepare(work)
        print("baseline",evaluate(work,BASE))
    elif phase in ("patch","repair") and "--reviewed" == os.environ.get("AMP_REVIEWED"):
        grade(folder,work,phase)
    else:
        raise SystemExit("inspect each submission before running")
