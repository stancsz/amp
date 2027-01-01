"""Install a locally built amp binary and the matching skill, or restore a saved pair."""
import argparse
import hashlib
import os
import re
from pathlib import Path
import shutil
import subprocess
import tempfile
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
EXE = "amp.exe" if os.name == "nt" else "amp"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def files(skill):
    return {p.relative_to(skill): digest(p) for p in skill.rglob("*")
            if p.is_file() and p.suffix != ".pyc" and "__pycache__" not in p.parts}


def rename_with_retry(source, destination):
    # Windows scanners can briefly hold newly installed directories open.
    for attempt in range(5):
        try:
            source.rename(destination)
            return
        except PermissionError as error:
            if os.name != "nt" or getattr(error, "winerror", None) not in (5, 32) or attempt == 4:
                raise
            time.sleep(0.1 * (attempt + 1))


# Only retire the published alias or the complete standalone skill.
# Match normalized text across Git checkouts with different line endings.
SWARM_ALIAS = {"SKILL.md": "08f82d92e7294e6c869ded8f492e035025d4baec1a111f4ac2a42fce23048ce1"}
SWARM_BUNDLE = {
    "SKILL.md": "dbefae94984006bf1f7cc171b1a2d83106bc5f56e5fdb1ead0968bbe647ad715",
    "journal.md": "f532d73987dd3e3387200a3c4ebe53e0cc8c37c6a78d0dd00d403f482d3fb32f",
    "watch.md": "005d7d3ea348c42d200e595a4896eb853e1ea2067b32347d99c505d75453e730",
    "references": None,
    "references/heartbeat.md": "81d7d4beec0299481b66ca705c7a6845cfce2b4dbcdacc13d4b479af6a1a8b10",
}


def known_swarm(folder):
    manifest = {}
    for path in folder.rglob("*"):
        name = path.relative_to(folder).as_posix()
        if name not in SWARM_BUNDLE or path.is_symlink() or path.resolve() != path:
            return False
        if path.is_dir():
            manifest[name] = None
        elif path.is_file():
            data = path.read_bytes().replace(b"\r\n", b"\n")
            manifest[name] = hashlib.sha256(data).hexdigest()
        else:
            return False
    return manifest in (SWARM_ALIAS, SWARM_BUNDLE)


def enabled_providers(binary):
    help_text = subprocess.check_output([binary, "run", "--help"], encoding="utf8")
    statuses = re.findall(r"^([\w][\w -]*?) provider: (enabled|disabled)\b",
                          help_text, re.IGNORECASE | re.MULTILINE)
    if not statuses:
        raise ValueError("Cannot determine provider capabilities from amp run --help")
    return {name.lower() for name, status in statuses if status.lower() == "enabled"}


CHECKPOINT_HEADING = "## Proactive decision checkpoints"


def check_checkpoint_bundle(bundle, previous=None):
    entry = (bundle / "SKILL.md").read_text(encoding="utf8")
    previously_enabled = previous and (previous / "SKILL.md").is_file() and (
        CHECKPOINT_HEADING in (previous / "SKILL.md").read_text(encoding="utf8")
    )
    if CHECKPOINT_HEADING not in entry:
        if previously_enabled:
            raise ValueError("Replacement would remove proactive decision checkpoints")
        return
    required = {
        "references/checkpoints.md": ("decomposition", "acceptance"),
        "scripts/checkpoints.py": ("audit", "evaluate"),
        "scripts/consult.py": ("checkpoint_decision",),
        "scripts/auto_amp.py": ("checkpoint_signal",),
        "scripts/workspace.py": ("checkpoints",),
        "scripts/delivery_gate.py": ("checkpoint_gate",),
    }
    for name, markers in required.items():
        path = bundle / name
        if not path.is_file() or any(marker.casefold() not in path.read_text(encoding="utf8").casefold() for marker in markers):
            raise ValueError(f"Proactive checkpoint enforcement missing from {name}")
    for marker in ("Decomposition", "Delegated taste", "Commitment", "Recovery", "Uncertain acceptance"):
        if marker not in entry:
            raise ValueError(f"Proactive checkpoint guidance missing: {marker}")


def install(home, binary, bundle, upgrade, restore_alias=None, restoring=False, swarm=None):
    home = home.resolve()
    dest = home / ".cargo/bin" / EXE
    skill = home / ".agents/skills/amp"
    sibling = skill.parent / "amp-swarm"
    if any(p.is_symlink() or p.resolve() != p for p in (dest, skill, sibling)):
        raise ValueError("Linked destinations require a manual upgrade")
    if not upgrade and (dest.exists() or skill.exists() or sibling.exists()):
        raise ValueError("Existing installation. Inspect it before using --upgrade")
    if dest.exists() != skill.exists():
        raise ValueError("Incomplete existing installation. Reconcile it first")
    if skill.exists() and "name: amp\n" not in (skill / "SKILL.md").read_text(encoding="utf8"):
        raise ValueError("Existing skill is not amp")
    if sibling.exists() and (not skill.exists() or not known_swarm(sibling)):
        raise ValueError("Unpaired or customized amp-swarm skill. Review manually before upgrading")
    if swarm is not None and (not (swarm / "SKILL.md").is_file()
                              or list(swarm.rglob("SKILL.md")) != [swarm / "SKILL.md"]
                              or "name: amp-swarm\n" not in (swarm / "SKILL.md").read_text(encoding="utf8")):
        raise ValueError("Expected one amp-swarm skill")
    if not binary.is_file() or list(bundle.rglob("SKILL.md")) != [bundle / "SKILL.md"]:
        raise ValueError("Expected one binary and one skill")
    version = subprocess.check_output([binary, "--version"], text=True).strip()
    if not version.startswith("amp "):
        raise ValueError("Unexpected binary")
    if dest.exists():
        lost = enabled_providers(dest) - enabled_providers(binary)
        if lost:
            raise ValueError(f"Replacement would disable providers: {', '.join(sorted(lost))}")
    # Development builds may share a version string. Check the required
    # capabilities before replacing either half, including during restore.
    entry = (bundle / "SKILL.md").read_text(encoding="utf8")
    check_checkpoint_bundle(bundle, skill if skill.exists() and not restoring else None)
    if (bundle / "journal.md").is_file():
        for command, marker in (("task append", "JOURNAL --request"), ("swarm attention", "attention"),
                                ("watch", "$amp watch")):
            try:
                usage = subprocess.check_output([binary, "help", *command.split()], encoding="utf8",
                                                stderr=subprocess.PIPE)
            except subprocess.CalledProcessError:
                usage = ""
            if marker not in usage:
                raise ValueError(f"CLI lacks amp {command} help. Rebuild the matching binary before installing.")
    if "--review-sha256" in entry:
        for topic, required in (("validate", ["--review "]), ("run", ["--review-sha256", "--once", "--journal"]),
                                ("task", ["consult_intent", "final_review"]), ("verify", ["single_suite"])):
            help_text = subprocess.check_output([binary, topic, "--help"], encoding="utf8")
            if any(name not in help_text for name in required):
                raise ValueError(f"CLI lacks required amp {topic} support for this skill")
    if restore_alias is not None and swarm is not None:
        raise ValueError("Backup contains conflicting Swarm skills")
    for folder in (dest.parent, skill.parent, home / ".amp-backups"):
        folder.mkdir(parents=True, exist_ok=True)
    backup = Path(tempfile.mkdtemp(dir=home / ".amp-backups", prefix="amp-"))
    staged = backup / "stage"
    staged.mkdir()
    intended = digest(binary), files(bundle)
    shutil.copy2(binary, staged / EXE)
    shutil.copytree(bundle, staged / "amp-skill", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    if swarm is not None:
        shutil.copytree(swarm, staged / "amp-swarm", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    elif restore_alias is not None:
        (staged / "amp-swarm").mkdir()
        shutil.copy2(restore_alias, staged / "amp-swarm/SKILL.md")
    targets = [(dest, EXE), (skill, "amp-skill"), (sibling, "amp-swarm")]
    old, new = [], []
    try:
        for path, name in targets:
            if path.exists():
                rename_with_retry(path, backup / name)
                old.append((path, name))
            if (staged / name).exists():
                rename_with_retry(staged / name, path)
                new.append((path, name))
        if intended != (digest(dest), files(skill)) or intended != (digest(binary), files(bundle)):
            raise ValueError("Installed bytes differ")
        if swarm is not None and files(swarm) != files(sibling):
            raise ValueError("Installed Swarm bytes differ")
        subprocess.run([dest, "guard", "--help"], check=True, stdout=subprocess.DEVNULL)
        if "amp task show" in entry:
            subprocess.run([dest, "task", "--help"], check=True, stdout=subprocess.DEVNULL)
    except BaseException:
        for path, name in reversed(new):
            rename_with_retry(path, staged / name)
        for path, name in old:
            rename_with_retry(backup / name, path)
        raise
    print(version, dest)
    if old:
        print("Previous pair saved in", backup)
    return backup


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--home", type=Path, default=Path.home())
    parser.add_argument("--upgrade", action="store_true")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--binary", type=Path, default=ROOT / "target/release" / EXE)
    group.add_argument("--restore", type=Path)
    hooks = parser.add_mutually_exclusive_group()
    hooks.add_argument("--hook-mode", choices=("detect", "all"),
                       help="Register AMP hooks and set the detector mode (default: detect). Only all allows automatic asks.")
    hooks.add_argument("--no-hook", action="store_true", help="Leave hook registration unchanged.")
    parser.add_argument("--setup", nargs=argparse.REMAINDER,
                        help="Optional Codex setup only. Try --setup --help or --setup preview.")
    args = parser.parse_args()
    if args.setup is not None:
        if args.upgrade or args.restore or args.hook_mode or args.no_hook or "--binary" in sys.argv:
            parser.error("Run setup separately from binary and hook changes")
        if sys.version_info < (3, 11):
            parser.error("Optional setup requires Python 3.11+")
        import codex_setup
        try:
            sys.exit(codex_setup.main(args.home, args.setup))
        except (OSError, ValueError, KeyError, TypeError) as error:
            parser.error(str(error))
    if not args.restore and not args.no_hook and args.hook_mode is None and sys.version_info < (3, 11):
        parser.error("Default Codex hooks require Python 3.11+. Use --no-hook to leave hooks unchanged.")
    if args.restore and (args.hook_mode or args.no_hook):
        parser.error("Restore never changes hook registration")
    if args.restore:
        backup = args.restore.resolve()
        if backup.parent != args.home.resolve() / ".amp-backups":
            parser.error("Select a trusted backup from this home")
        saved_alias = backup / "amp-swarm-SKILL.md"
        saved_swarm = backup / "amp-swarm"
        install(args.home, backup / EXE, backup / "amp-skill", True,
                saved_alias if saved_alias.is_file() else None, restoring=True,
                swarm=saved_swarm if saved_swarm.is_dir() else None)
    else:
        install(args.home, args.binary.resolve(), ROOT / "skills/amp", args.upgrade)

        print("Optional Codex profiles: python tools/install.py --setup preview (use the same --home before --setup)")
        if not args.no_hook:
            script = args.home.resolve()/".agents/skills/amp/scripts/install_hook.py"
            env = dict(os.environ, CODEX_HOME=str(args.home.resolve()/".codex"))
            command = [sys.executable, "-I", "-B", str(script), "--mode", args.hook_mode or "detect"]
            if args.hook_mode is None:
                command.extend(["--preserve-existing", "--enable-feature"])
            else:
                # Explicit detector registration retains the host's existing feature setting.
                command.append("--no-enable-feature")
            subprocess.run(command,
                           check=True, env=env)
