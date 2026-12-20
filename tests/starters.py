"""One isolated amp installation covers every guide. No credentials or network required."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
binary = Path(os.environ.get("BABYASTRA_BIN", root / "target/debug/babyastra")).resolve()
if os.name == "nt":
    binary = binary.with_suffix(".exe")
env = {k: v for k, v in os.environ.items() if not k.startswith("BABY_ASTRA_")}
pilot = root / "docs/research/2026-12-19-initial-pilot/fixtures"
ask = {"schema_version": 1, "operation": "ask", "goal": "What is visible?", "payload": {}}


def invoke(cwd, req, *files, command="validate", provider=None, expect=0):
    args = [binary, command, "--request", "-"]
    for f in files:
        args.extend(["--attach", f])
    if provider:
        args.extend(["--provider", provider])
    result = subprocess.run(args, input=json.dumps(req).encode(), cwd=cwd,
                            capture_output=True, timeout=20, env={**env, "CODEX_HOME": str(cwd / "empty")})
    assert result.returncode == expect, (result.returncode, result.stdout, result.stderr)
    assert b"PRIVATE_CANARY" not in result.stdout + result.stderr
    return json.loads(result.stdout)


with tempfile.TemporaryDirectory() as temp:
    cwd = Path(temp)
    folder = shutil.copytree(root / "skills/amp", cwd / "amp")
    assert list((root / "skills").rglob("SKILL.md")) == [root / "skills/amp/SKILL.md"]
    entry = folder / "SKILL.md"
    main = entry.read_text(encoding="utf8")
    assert main.startswith('---\nname: amp\ndescription: "amp: baby astra')
    for doc in ("README.md", "README.zh-CN.md", "skills/README.md"):
        assert "amp: baby astra" in (root / doc).read_text(encoding="utf8")
    guides = set((folder / "references").rglob("*.md"))
    assert {p.stem for p in guides} >= {"engineering", "product", "recovery", "teach", "visual", "audio", "video"}
    assert {folder / link for link in re.findall(r"\]\((references/[^)]+)\)", main)} == guides
    for path in [entry, *sorted(guides)]:
        body = path.read_text(encoding="utf8")
        for link in re.findall(r"\]\(([^)]+)\)", body):
            target = (path.parent / link).resolve()
            assert target.is_relative_to(folder.resolve()) and target.is_file(), target
        if path.stem == "video":
            assert (folder / "scripts/grid.py").is_file()
            continue
        example, = re.findall(r"\x60{3}json\n(.*?)\n\x60{3}", body, re.S)
        request = json.loads(example)
        assert invoke(cwd, request)["valid"]
        r = invoke(cwd, request, command="run", provider="fake")
        assert r["receipt"]["dispatch_count"] == 1 and r["receipt"]["synthetic"]

with tempfile.TemporaryDirectory() as temp:
    cwd = Path(temp)
    code = cwd / "PRIVATE_CANARY.py"
    code.write_text("print('PRIVATE_CANARY')\n", encoding="utf8")
    png, wav = pilot / "visual/cue.png", pilot / "audio/fixture3.wav"
    cue = dict(ask, goal="Does the tutorial cue align with the visual change?",
               evidence=["Frame and audio timestamps share the same source origin."],
               constraints=["Report uncertainty and propose a regression check."])
    pair = invoke(cwd, cue, png, wav)["attachments"]
    assert [a["kind"] for a in pair] == ["image", "audio"]
    result = invoke(cwd, cue, png, wav, command="run", provider="fake")
    receipt = result["receipt"]
    assert receipt["synthetic"] and receipt["dispatch_count"] == 1
    assert receipt["attachments"] == pair
    files = (png, wav, code, root / "assets/baby-astra.jpg")
    info = invoke(cwd, ask, *files)["attachments"]
    assert [a["kind"] for a in info] == ["image", "audio", "text", "image"]
    assert info[1]["frames"] == 48000 and info[3]["width"] == 1280
    r = invoke(cwd, ask, *files, command="run", provider="fake")
    assert r["receipt"]["attachments"] == info and r["receipt"]["dispatch_count"] == 1
    assert "4 attachments" in r["contribution"]["text"]
    no_login = invoke(cwd, ask, code, command="run", provider="codex", expect=4)
    assert no_login["receipt"]["dispatch_count"] == 0
    assert no_login["code"] in ("codex_feature_disabled", "codex_login_required")
    for name, data in [("empty.txt", b""), ("binary.rs", b"\0x"), ("invalid.py", b"\xff"),
                       ("bad.wav", b"RIFF"), ("fake.jpg", png.read_bytes()),
                       ("auth.json", b"{}"), ("large.md", b"x"*65537),
                       ("bad.png", b"\x89PNG\r\n\x1a\nbad"), ("test.mp4", b"abc")]:
        bad = cwd / name
        bad.write_bytes(data)
        assert invoke(cwd, ask, bad, command="run", provider="fake", expect=4)["receipt"]["dispatch_count"] == 0
    for batch in [(cwd,), ("https://example.invalid/x.png",), (pilot / "audio/fixture30.wav",),
                  (pilot / "audio/fixture15.wav", wav), files + (png,)]:
        invoke(cwd, ask, *batch, expect=4)
    invoke(cwd, dict(ask, attachments=[str(code)]), expect=4)
print("One amp bundle, seven packets, offline attachments and fail-closed checks passed.")

# The local execution gate must fail closed before launching broad commands.
with tempfile.TemporaryDirectory() as temp:
    cwd = Path(temp)
    gate = root / "skills" / "amp" / "scripts" / "recovery_gate.py"
    sentinel = cwd / "broad-ran"
    broad = [sys.executable, "-c", "from pathlib import Path; Path('broad-ran').touch()"]
    for prerequisite, timeout, expected in (
        ([sys.executable, "-c", "raise SystemExit(17)"], "10", 17),
        ([sys.executable, "-c", "import time; time.sleep(3)"], "0.1", 124),
        ([str(cwd / "missing-executable")], "10", 126),
        ([], "10", 2),
        (broad, "10", 2),
    ):
        result = subprocess.run([sys.executable, gate, "--timeout", timeout],
                                input=json.dumps({"preflight": prerequisite, "broad": broad}).encode(),
                                cwd=cwd, capture_output=True, timeout=15)
        assert result.returncode == expected, (result.returncode, result.stderr)
        assert not sentinel.exists()
    result = subprocess.run([sys.executable, gate],
                            input=json.dumps({"preflight": [sys.executable, "-c", "print('identity')"],
                                              "broad": broad}).encode(),
                            cwd=cwd, capture_output=True, timeout=15)
    assert result.returncode == 0 and sentinel.exists()
    assert b"identity" in result.stdout
    result = subprocess.run([sys.executable, gate],
                            input=json.dumps({"preflight": [sys.executable, "-c", "pass"],
                                              "broad": [sys.executable, "-c", "raise SystemExit(23)"]}).encode(),
                            cwd=cwd, capture_output=True, timeout=15)
    assert result.returncode == 23
print("Recovery gate blocked failure, timeout, launch error and malformed input; preserved broad status.")
