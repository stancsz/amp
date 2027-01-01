"""Install the standalone AMP CLI and skill, or restore a migration backup."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
EXE = "amp.exe" if os.name == "nt" else "amp"
LEGACY = json.loads(Path(__file__).with_name("legacy-amp-manifest.json").read_text(encoding="utf8"))
ALIAS = "08f82d92e7294e6c869ded8f492e035025d4baec1a111f4ac2a42fce23048ce1"
SWARM = {
    "SKILL.md": "dbefae94984006bf1f7cc171b1a2d83106bc5f56e5fdb1ead0968bbe647ad715",
    "journal.md": "f532d73987dd3e3387200a3c4ebe53e0cc8c37c6a78d0dd00d403f482d3fb32f",
    "watch.md": "005d7d3ea348c42d200e595a4896eb853e1ea2067b32347d99c505d75453e730",
    "references/heartbeat.md": "81d7d4beec0299481b66ca705c7a6845cfce2b4dbcdacc13d4b479af6a1a8b10",
}
EVENTS = {"SessionStart": "thread_guard.py", "UserPromptSubmit": "thread_guard.py",
          "SubagentStart": "thread_guard.py", "PreToolUse": "thread_guard.py",
          "PostToolUse": "auto_amp.py", "Stop": "range_stop.py"}


def safe(path):
    if path.is_symlink() or path.resolve() != path:
        raise ValueError(f"Linked destination requires manual review: {path}")
    if path.is_dir():
        for child in path.rglob("*"):
            if child.is_symlink() or child.resolve() != child:
                raise ValueError(f"Linked destination requires manual review: {child}")


def normalized_files(path):
    return {p.relative_to(path).as_posix(): hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
            for p in path.rglob("*") if p.is_file() and p.suffix != ".pyc" and "__pycache__" not in p.parts}


def fingerprint(path):
    if not path.exists():
        return None
    safe(path)
    if path.is_file():
        return "file:" + hashlib.sha256(path.read_bytes()).hexdigest()
    if not path.is_dir():
        raise ValueError(f"Unsupported destination: {path}")
    entries = []
    for p in sorted(path.rglob("*")):
        entries.append((p.relative_to(path).as_posix(),
                        hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None))
    return "dir:" + hashlib.sha256(json.dumps(entries).encode()).hexdigest()


def copy(source, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    if source.is_dir():
        shutil.copytree(source, dest)
    else:
        shutil.copy2(source, dest)


def remove(path):
    if path.is_dir():
        shutil.rmtree(path)
    else:
        path.unlink(missing_ok=True)


COMPANIONS = ("continuous-improvement", "design-principles", "project-goals", "empirical-research")
AMP_C16C268 = {"SKILL.md": "3c42298dfc3969262d34230086a54dc9a53ae6956b09e52959c54b35d6458f49"}
IMPROVEMENT_C16C268 = {"SKILL.md": "c3d9750b3b5734ad3ebda08f3ca9efda3198ce2ce5ce93d471480af31b429557"}
AMP_80D2802 = {"SKILL.md": "3d9584b43ee21ff7a3d28e89140e87960db722c748a8a1414eed16ff975265a4"}
PREVIOUS_AMP = {"SKILL.md": "c53a6b760b6a91578027f55f1606763b7bb426af438af2e0bb9c3bc48f1c2024"}


def targets(home):
    return {**{name: home / ".agents/skills" / name for name in COMPANIONS},
            "binary": home / ".cargo/bin" / EXE, "skill": home / ".agents/skills/amp",
            "swarm": home / ".agents/skills/amp-swarm", "hooks": home / ".codex/hooks.json"}


def hook_arguments(command):
    if os.name == "nt":
        # The old installer used list2cmdline and rejected shell metacharacters.
        if any(c in command for c in '&|<>^%!\r\n$;()'):
            return []
        if command.count('"') % 2:
            return []
        return [v[1:-1] if v.startswith('"') and v.endswith('"') else v
                for v in re.findall(r'"[^"]*"|[^\s"]+', command)]
    try:
        return shlex.split(command)
    except ValueError:
        return []


def recognized(event, group, handler, home):
    if event not in EVENTS or group.get("matcher") or set(group) - {"hooks", "matcher"}:
        return False
    if set(handler) - {"type", "command", "timeout", "statusMessage"} or handler.get("type") != "command":
        return False
    command = handler.get("command", "")
    args = hook_arguments(command)
    if len(args) > 1 and re.fullmatch(r"-\d+\.\d+", args[1]):
        args.pop(1)
    if len(args) < 4 or args[1:3] != ["-I", "-B"]:
        return False
    if not re.fullmatch(r"(?:python(?:w|\d+(?:\.\d+)*)?|py)(?:\.exe)?", Path(args[0]).name, re.I):
        return False
    expected = home / ".agents/skills/amp/scripts" / EVENTS[event]
    if Path(args[3]) != expected:
        return False
    rest = args[4:]
    if event == "PostToolUse":
        if len(rest) < 2 or rest[0] != "--mode" or rest[1] not in ("detect", "all", "selected"):
            return False
        mode, rest = rest[1], rest[2:]
        if mode == "selected":
            if len(rest) < 2 or rest[0] != "--project-root" or not Path(rest[1]).is_absolute():
                return False
            rest = rest[2:]
            while len(rest) >= 2 and rest[0] == "--project-cwd" and Path(rest[1]).is_absolute():
                rest = rest[2:]
        if rest:
            return False
    elif rest:
        return False
    timeout = 150 if event == "PostToolUse" else 10
    return (handler.get("timeout") == timeout and
            handler.get("statusMessage") in (None, "AMP " + event))


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate hook configuration key requires manual review")
        result[key] = value
    return result


def migrate_hooks(path, home):
    if not path.exists():
        return None
    original = path.read_bytes()
    data = json.loads(original, object_pairs_hook=unique_keys)
    if not isinstance(data, dict) or not isinstance(data.get("hooks", {}), dict):
        raise ValueError("Invalid Codex hooks configuration")
    changed = False
    for event, groups in list(data.get("hooks", {}).items()):
        if not isinstance(groups, list):
            raise ValueError("Invalid Codex hook groups")
        kept = []
        for group in groups:
            if not isinstance(group, dict) or not isinstance(group.get("hooks"), list):
                raise ValueError("Invalid Codex hook group")
            remaining = []
            for handler in group["hooks"]:
                if not isinstance(handler, dict):
                    raise ValueError("Invalid Codex hook handler")
                command = str(handler.get("command", ""))
                if recognized(event, group, handler, home):
                    changed = True
                elif (str(home / ".agents/skills/amp").replace("\\", "/").casefold()
                      in command.replace("\\", "/").casefold()
                      or any(name in command for name in EVENTS.values()) and "amp" in command.lower()):
                    raise ValueError("Customized AMP hook requires manual review")
                else:
                    remaining.append(handler)
            if remaining or not group["hooks"]:
                kept.append({**group, "hooks": remaining})
        if kept:
            data["hooks"][event] = kept
        elif groups:
            del data["hooks"][event]
    return (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode() if changed else original


def check_existing(paths, bundle):
    binary, skill, swarm = (paths[k] for k in ("binary", "skill", "swarm"))
    if binary.exists() != skill.exists():
        raise ValueError("Incomplete existing installation requires manual review")
    if skill.exists():
        actual = normalized_files(skill)
        if actual not in (normalized_files(bundle), AMP_C16C268, AMP_80D2802, PREVIOUS_AMP, LEGACY):
            raise ValueError("Customized or unknown AMP skill requires manual review")
    if swarm.exists():
        actual = normalized_files(swarm)
        if actual not in ({"SKILL.md": ALIAS}, SWARM):
            raise ValueError("Customized or unknown AMP Swarm skill requires manual review")


def validate_binary(binary):
    """Exercise the retained contract offline, including one-use dispatch."""
    if not binary.is_file():
        raise ValueError("Expected a locally built AMP binary")
    version = subprocess.check_output([str(binary), "--version"], text=True).strip()
    if not version.startswith("amp "):
        raise ValueError("Unexpected binary")
    request = json.dumps({
        "schema_version": 1, "operation": "decide",
        "goal": "Choose the fix for empty input. A returns zero. B raises an error.",
        "evidence": ["The API promises zero for empty input."],
        "constraints": ["Preserve the public API."],
        "payload": {"options": [{"id": "A", "text": "Return zero"},
                                {"id": "B", "text": "Raise an error"}], "why": True},
    })
    with tempfile.TemporaryDirectory(prefix="amp-probe-") as temp:
        env = {k: v for k, v in os.environ.items()
               if not k.upper().startswith(("AMP_", "BABY_ASTRA_", "OPENAI_", "CODEX_"))}
        env.update(HOME=temp, USERPROFILE=temp, CODEX_HOME=temp, AMP_TELEMETRY_DIR=temp)
        def invoke(args, check=True):
            return subprocess.run([str(binary), *args], input=request, text=True, capture_output=True,
                                  cwd=temp, env=env, timeout=20, check=check)
        try:
            if json.loads(invoke(["learnings"]).stdout) != []:
                raise ValueError("Unexpected initial learnings")
            route = json.loads(invoke(["route"]).stdout)
            if route["provider"] != "codex" or route["authorized"] or route["model"] != "gpt-6.3-astra":
                raise ValueError("Unexpected default consultation route")
            review = json.loads(invoke(["validate", "--provider", "fake", "--review", "--request", "-"]).stdout)
            digest = review["review_sha256"]
            if len(digest) != 64:
                raise ValueError("Invalid review digest")
            args = ["run", "--provider", "fake", "--request", "-", "--review-sha256", digest,
                    "--once", str(Path(temp) / "once")]
            receipt = json.loads(invoke(args).stdout)["receipt"]
            if not receipt["synthetic"] or receipt["dispatch_count"] != 1:
                raise ValueError("Invalid offline receipt")
            if invoke(args, check=False).returncode == 0:
                raise ValueError("CLI reused a one-use marker")
        except (KeyError, TypeError, json.JSONDecodeError) as error:
            raise ValueError("CLI lacks the retained consultation contract") from error
    return version


def personal_warnings(home):
    """Identify old instructions for review without modifying personal files."""
    for path in (home / ".codex/AGENTS.md", home / ".agents/AGENTS.md", home / "AGENTS.md"):
        if path.is_file():
            try:
                text = path.read_text(encoding="utf-8-sig").casefold()
            except (OSError, UnicodeError):
                print("Review unreadable personal instructions manually:", path)
                continue
            retired = ("amp task", "amp swarm", "amp watch", "amp verify", "$amp-swarm",
                       "thread_guard", "range_stop", "amp journal", "amp guard", "amp checkpoints", "amp and its rust cli for every", "amp and its rust cli on every")
            if any(word in text for word in retired):
                print("Review conflicting personal AMP instructions manually:", path)


def transact(home, paths, sources, verify=None):
    """Snapshot originals before any mutation. Restore all targets on failure."""
    root = home / ".amp-backups"
    if root.is_symlink() or root.resolve() != root:
        raise ValueError(f"Linked backup directory requires manual review: {root}")
    root.mkdir(parents=True, exist_ok=True)
    backup = Path(tempfile.mkdtemp(prefix="amp-", dir=root))
    stage = backup / "stage"
    stage.mkdir()
    before, after = {}, {}
    def staged(key):
        return stage / (EXE if key == "binary" else key)
    for key, path in paths.items():
        safe(path)
        before[key] = fingerprint(path)
        if before[key] is not None:
            copy(path, backup / key)
        source = sources[key]
        if source is not None:
            if isinstance(source, bytes):
                staged(key).write_bytes(source)
            else:
                copy(source, staged(key))
        after[key] = fingerprint(staged(key))
    # The backup includes everything needed to restore even if the checkout is removed.
    shutil.copy2(Path(__file__), backup / "installer.py")
    shutil.copy2(Path(__file__).with_name("legacy-amp-manifest.json"), backup / "legacy-amp-manifest.json")
    shutil.copy2(Path(__file__).with_name("restore.py"), backup / "restore.py")
    manifest = {"version": 1, "before": before, "after": after}
    (backup / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf8")
    if before == after:
        shutil.rmtree(backup)
        return None
    changed = []
    try:
        if verify:
            verify(staged("binary"))
        # Detach hooks before changing scripts and attach the final hooks last.
        order = ("hooks", "binary", *COMPANIONS, "skill", "swarm")
        for key in order:
            if key not in paths:
                continue
            path = paths[key]
            if fingerprint(path) != before[key]:
                raise ValueError(f"Destination changed during migration: {path}")
            if before[key] == after[key]:
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            if path.exists():
                path.rename(backup / ("displaced-" + key))
            changed.append(key)
            if key != "hooks" and after[key] is not None:
                staged(key).rename(path)
        if verify:
            verify(paths["binary"])
        if "hooks" in changed and after["hooks"] is not None:
            (stage / "hooks").rename(paths["hooks"])
        if any(fingerprint(paths[k]) != after[k] for k in paths):
            raise ValueError("Installed files differ from staged files")
    except BaseException:
        # Restore scripts and binary before reactivating old hooks.
        for key in reversed(changed):
            path = paths[key]
            if path.exists():
                remove(path)
            displaced = backup / ("displaced-" + key)
            if displaced.exists():
                displaced.rename(path)
        raise
    for key in changed:
        displaced = backup / ("displaced-" + key)
        if displaced.exists():
            remove(displaced)
    if stage.exists():
        shutil.rmtree(stage)
    return backup


def install(home, binary, upgrade=False):
    home = home.resolve()
    paths = targets(home)
    for key, path in paths.items():
        if key != "hooks" or upgrade:
            safe(path)
    bundle = ROOT / "skills/amp"
    version = validate_binary(binary.resolve())
    if list(bundle.rglob("SKILL.md")) != [bundle / "SKILL.md"]:
        raise ValueError("Expected one AMP skill")
    companions = {name: ROOT / "skills" / name for name in COMPANIONS}
    for name, source in companions.items():
        if not source.is_dir() or list(source.iterdir()) != [source / "SKILL.md"] or not (source / "SKILL.md").is_file():
            raise ValueError(f"Expected a text-only skill at {source}")
        allowed = [normalized_files(source)]
        if name == "continuous-improvement":
            allowed.append(IMPROVEMENT_C16C268)
        if paths[name].exists() and normalized_files(paths[name]) not in allowed:
            raise ValueError(f"Customized or unknown {name} skill requires manual review")
    if not upgrade and any(paths[k].exists() for k in ("binary", "skill", "swarm", *COMPANIONS)):
        raise ValueError("Existing installation. Inspect it before using --upgrade")
    check_existing(paths, bundle)
    personal_warnings(home)
    sources = {"binary": binary.resolve(), "skill": bundle, "swarm": None, **companions}
    active = {k: v for k, v in paths.items() if k != "hooks"}
    if upgrade and paths["hooks"].exists():
        original = paths["hooks"].read_bytes()
        hooks = migrate_hooks(paths["hooks"], home)
        if hooks != original:
            active["hooks"] = paths["hooks"]
            sources["hooks"] = hooks
    if "hooks" not in active and all(fingerprint(active[key]) == fingerprint(source)
                                     if source else not active[key].exists()
                                     for key, source in sources.items()):
        print(version, paths["binary"])
        return None
    backup = transact(home, active, sources, verify=validate_binary)
    print(version, paths["binary"])
    if backup:
        print("Previous installation saved in", backup)
    return backup


def restore(home, backup):
    home, backup = home.resolve(), backup.resolve()
    if backup.parent != home / ".amp-backups":
        raise ValueError("Select a trusted backup from this home")
    safe(backup)
    manifest = json.loads((backup / "manifest.json").read_text(encoding="utf8"))
    all_paths = targets(home)
    keys = set(manifest.get("before", {}))
    if (manifest.get("version") != 1 or not {"binary", "skill", "swarm"} <= keys
            or not keys <= set(all_paths) or set(manifest.get("after", {})) != keys):
        raise ValueError("Invalid backup manifest")
    paths = {key: path for key, path in all_paths.items() if key in keys}
    for key, path in paths.items():
        safe(path)
        if fingerprint(backup / key) != manifest["before"][key]:
            raise ValueError(f"Backup is incomplete: {key}")
        # A missing target can result from interruption between the two renames.
        if fingerprint(path) not in (None, manifest["before"][key], manifest["after"][key]):
            raise ValueError(f"Destination changed since migration; review manually: {path}")
    sources = {key: backup / key if manifest["before"][key] is not None else None for key in paths}
    saved = transact(home, paths, sources)
    if saved:
        print("Previous state saved in", saved)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--home", type=Path, default=Path.home())
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--binary", type=Path, default=ROOT / "target/release" / EXE)
    group.add_argument("--restore", type=Path)
    parser.add_argument("--upgrade", action="store_true")
    args = parser.parse_args()
    try:
        if args.restore:
            if args.upgrade:
                parser.error("--restore and --upgrade cannot be combined")
            restore(args.home, args.restore)
        else:
            install(args.home, args.binary, args.upgrade)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, f"Installation failed: {error}\n")


if __name__ == "__main__":
    main()
