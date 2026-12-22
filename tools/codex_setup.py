"""Opt-in local Codex configuration, separate from binary installation."""

import argparse
import difflib
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading
import tomllib

LIMIT = "model_auto_compact_token_limit"
PERCENT = "model_post_turn_compact_threshold_percent"
PROFILES = {
    "balanced": (
        "astra-review,creative-ownership,luna-execution,amp-usage,project-memory,context",
        160000,
        50,
    ),
    "economy": ("economy,amp-usage,project-memory,context", 100000, 40),
    "solo": ("solo,project-memory", None, None),
    "custom": ("", None, None),
}
MODULES = {
    "astra-review",
    "creative-ownership",
    "luna-execution",
    "amp-usage",
    "project-memory",
    "goal-audit",
    "context",
    "economy",
    "solo",
}


def settings(values):
    return "".join(f"{k} = {v}\n" for k, v in values.items())


def probe(exe, values):
    """Only accept fields echoed by an isolated app server."""
    with tempfile.TemporaryDirectory(dir=Path.home()) as tmp:
        Path(tmp, "config.toml").write_text(settings(values), encoding="utf8")
        with subprocess.Popen(
            [exe, "app-server"],
            cwd=tmp,
            env=dict(os.environ, CODEX_HOME=tmp),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        ) as proc:
            timer = threading.Timer(8, proc.kill)
            timer.start()
            try:
                for request in [
                    dict(
                        id=1,
                        method="initialize",
                        params=dict(clientInfo=dict(name="amp", version="1")),
                    ),
                    dict(method="initialized"),
                    dict(id=2, method="config/read", params={}),
                ]:
                    proc.stdin.write((json.dumps(request) + "\n").encode())
                proc.stdin.flush()
                for line in proc.stdout:
                    reply = json.loads(line)
                    if reply.get("id") == 2:
                        config = reply.get("result", {}).get("config", {})
                        return {k: v for k, v in values.items() if config.get(k) == v}
            finally:
                proc.stdin.close()
                try:
                    proc.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    proc.kill()
                timer.cancel()
    return {}


def environment(home, args, values):
    codex = home / ".codex"
    info = dict(
        bundle=(home / ".agents/skills/amp/SKILL.md").is_file(),
        agents=(codex / "AGENTS.md").exists(),
        config=(codex / "config.toml").exists(),
    )
    cache = codex / "models_cache.json"
    if cache.is_file():
        models = json.loads(cache.read_bytes()).get("models", [])
        info["cached_windows"] = {
            m.get("slug"): m.get("context_window") for m in models
        }
    if args.support:
        info["unverified_override"] = args.support
        return info, {
            k: v
            for k, v in values.items()
            if args.support == "both" or (args.support == "tokens" and k == LIMIT)
        }
    supported = values.copy()
    for label, exe in [("CLI", shutil.which("codex")), ("Desktop", args.desktop)]:
        info[label] = "unverified"
        if not exe:
            if label == "CLI" and not args.desktop:
                supported.clear()
            continue
        try:
            version = subprocess.check_output(
                [exe, "--version"], timeout=5, stderr=subprocess.DEVNULL
            )
            echo = probe(exe, values)
            if LIMIT in values and LIMIT not in echo and PERCENT in values:
                echo = probe(exe, {LIMIT: values[LIMIT]})
            info[label] = dict(version=version.decode().strip(), isolated_readback=echo)
            supported = {k: v for k, v in supported.items() if k in echo}
        except (OSError, ValueError, subprocess.SubprocessError):
            supported.clear()
    return info, supported


def checked(path):
    if path.is_symlink() or path.resolve() != path:
        raise ValueError("Refusing linked path: " + str(path))
    return path


def read(path):
    return checked(path).read_bytes() if checked(path).exists() else None


def sha(data):
    return hashlib.sha256(data).hexdigest() if data is not None else None


def replace(path, data):
    checked(path)
    if data is None:
        path.unlink(missing_ok=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(data)
    try:
        os.replace(f.name, path)
    finally:
        Path(f.name).unlink(missing_ok=True)


def commit(base, before, after):
    changed = [p for p in after if before[p] != after[p]]
    if not changed:
        print("No changes")
        return
    base.mkdir(parents=True, exist_ok=True, mode=0o700)
    backup = Path(tempfile.mkdtemp(prefix="backup-", dir=base))
    for p in changed:
        if before[p] is not None:
            replace(backup / p.name, before[p])
    replace(
        backup / "manifest.json",
        json.dumps({p.name: [sha(before[p]), sha(after[p])] for p in changed}).encode(),
    )
    print("Backup:", backup)
    written = []
    try:
        for p in changed:
            if read(p) != before[p]:
                raise ValueError("Concurrent edit detected")
            replace(p, after[p])
            written.append(p)
            if read(p) != after[p]:
                raise ValueError("Readback mismatch")
    except BaseException:
        for p in reversed(written):
            replace(p, before[p])
        raise
    print("Verified saved files. Restart Codex to reload.")


def rollback(base, before):
    backups = sorted(base.glob("backup-*"), key=lambda p: p.stat().st_mtime_ns)
    if not backups:
        raise ValueError("No backup available")
    backup = checked(backups[-1])
    manifest = json.loads(read(backup / "manifest.json"))
    restore = {}
    for path, data in before.items():
        if path.name not in manifest:
            continue
        old = read(backup / path.name)
        if manifest[path.name] != [sha(old), sha(data)]:
            raise ValueError("Backup or current files changed. Inspect manually.")
        restore[path] = old
    commit(base, before, restore)


def choose():
    print(
        "balanced = Astra authors and reviews + Luna executes, solo = Astra alone, economy = Luna, custom = select modules"
    )
    mode = input("Profile [balanced] (cancel to exit): ").strip() or "balanced"
    if mode == "cancel":
        return None
    if mode not in PROFILES:
        raise ValueError("Unknown profile")
    defaults, limit, percent = PROFILES[mode]
    print("Available:", ", ".join(sorted(MODULES)))
    names = input(f"Exact module list [{defaults}]: ").strip() or defaults
    result = ["--mode", mode, "--modules", names]
    if "context" in names.split(","):
        for flag, default in [("--tokens", limit), ("--percent", percent)]:
            value = input(f"{flag} [{default or 'skip'}]: ").strip()
            if value:
                result.extend([flag, value])
    return result


def main(home, argv):
    parser = argparse.ArgumentParser(prog="install.py --setup")
    parser.add_argument(
        "action",
        nargs="?",
        default="preview",
        choices=["guided", "preview", "apply", "status", "rollback", "uninstall"],
    )
    parser.add_argument("--mode", choices=PROFILES, default="balanced")
    parser.add_argument(
        "--modules",
        help="Exact comma-separated selection: " + ", ".join(sorted(MODULES)),
    )
    parser.add_argument(
        "--support", choices=["both", "tokens", "none"], help="Override runtime probe"
    )
    parser.add_argument(
        "--desktop", type=Path, help="Trusted desktop Codex runtime executable"
    )
    parser.add_argument("--tokens", type=int)
    parser.add_argument("--percent", type=int)
    args = parser.parse_args(argv)
    if args.action == "guided":
        selection = choose()
        if selection is None:
            return
        args = parser.parse_args(["preview", *selection, *argv[1:]])
        args.action = "guided"
    home = home.resolve()
    root = checked(home / ".codex")
    base = checked(root / "setup-backups")
    agents, config, record = [
        root / f for f in ("AGENTS.md", "config.toml", "amp-setup.json")
    ]
    before = {p: read(p) for p in (agents, config, record)}
    if args.action == "rollback":
        return rollback(base, before)
    defaults, limit, percent = PROFILES[args.mode]
    names = set((args.modules if args.modules is not None else defaults).split(","))
    if not names <= MODULES:
        parser.error("Choose valid modules. Custom mode requires --modules.")
    if {"creative-ownership", "economy"} <= names:
        parser.error("Creative Ownership requires an Astra lead")
    if (
        names & {"solo", "economy"}
        and len(names & {"solo", "economy", "astra-review", "luna-execution"}) > 1
    ):
        parser.error("Conflicting execution policies")
    limit = args.tokens if args.tokens is not None else limit
    percent = args.percent if args.percent is not None else percent
    if (limit is not None and limit <= 0) or (
        percent is not None and not 1 <= percent <= 100
    ):
        parser.error("Expected positive tokens and percentage 1..100")
    values = {k: v for k, v in [(LIMIT, limit), (PERCENT, percent)] if v is not None}
    if "context" in names and not values:
        parser.error("Set --tokens or --percent for custom context")
    state = json.loads(before[record] or b"{}")
    original, old = {}, {}
    for path in (agents, config):
        data = before[path] or b""
        entry = state.get(path.name, {})
        managed = entry.get("block", "").encode()
        if managed:
            start, end = (
                (b"<!-- amp-setup:begin -->", b"<!-- amp-setup:end -->")
                if path == agents
                else (b"# amp-setup:begin", b"# amp-setup:end")
            )
            if not (
                managed.strip().startswith(start) and managed.strip().endswith(end)
            ):
                raise ValueError("Invalid ownership record")
            if data.count(managed) != 1:
                raise ValueError("Managed block edited or missing in " + path.name)
            data = data.replace(managed, b"", 1)
        if b"amp-setup:" in data:
            raise ValueError("Untracked or duplicate setup markers in " + path.name)
        original[path], old[path] = data, managed
    parsed = tomllib.loads(original[config].decode("utf-8-sig"))
    if args.action == "uninstall":
        guidance = ""
        names, supported = set(), {}
    else:
        from semantic_rules import reconcile

        guidance, coverage = reconcile(names, original[agents].decode("utf-8-sig"))
        info, supported = environment(home, args, values)
        current = tomllib.loads((before[config] or b"").decode("utf-8-sig"))
        for k in (LIMIT, PERCENT):
            info[k] = dict(
                present=k in current, user_owned=k in parsed, supported=k in supported
            )
        info["semantic_rules"] = coverage
        info["manual_policy_overlap"] = [
            key
            for key in ["Astra", "Luna", "MEMORY.md", "SCRATCH.md"]
            if key.encode() in original[agents]
        ]
        info["managed_modules"] = state.get("modules", [])
        print(json.dumps(info, indent=2))
        if args.action == "status":
            return
        if "context" in names and supported != values:
            print(
                "Unsupported or unverified fields skipped:",
                sorted(values.keys() - supported.keys()),
            )
            if old[config] and any(
                (k + " =").encode() in old[config]
                for k in values.keys() - supported.keys()
            ):
                raise ValueError(
                    "Preserving prior managed context. Verify the runtime before upgrading."
                )
    proposed = {
        k: v for k, v in supported.items() if k not in parsed and "context" in names
    }
    after = {}
    new = {"modules": sorted(names if proposed else names - {"context"})}
    for path, body in [(agents, guidance), (config, settings(proposed))]:
        data = original[path]
        existed = state.get(path.name, {}).get("existed", before[path] is not None)
        text = ""
        if body:
            if path == agents:
                prefix = "\n" if data and not data.endswith(b"\n") else ""
                text = (
                    prefix
                    + "<!-- amp-setup:begin -->\n"
                    + body
                    + "<!-- amp-setup:end -->\n"
                )
                data += text.encode()
            else:
                text = "# amp-setup:begin\n" + body + "# amp-setup:end\n"
                pos = 3 if data.startswith(b"\xef\xbb\xbf") else 0
                data = data[:pos] + text.encode() + data[pos:]
                if tomllib.loads(data.decode("utf-8-sig")) != {**parsed, **proposed}:
                    raise ValueError("Unexpected TOML change")
            new[path.name] = dict(block=text, existed=existed)
        after[path] = data if data or existed else None
        print(
            "".join(
                difflib.unified_diff(
                    old[path].decode().splitlines(True),
                    text.splitlines(True),
                    path.name,
                    path.name,
                )
            ),
            end="",
        )
    after[record] = json.dumps(new, sort_keys=True).encode() if len(new) > 1 else None
    if (
        args.action == "guided"
        and input("Apply this diff? [y/N] ").strip().lower() != "y"
    ):
        return
    if args.action != "preview":
        commit(base, before, after)
