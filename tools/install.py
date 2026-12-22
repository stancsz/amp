"""Install a locally built amp binary and the matching skill, or restore a saved pair."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import sys

ROOT = Path(__file__).resolve().parents[1]
EXE = "amp.exe" if os.name == "nt" else "amp"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def files(skill):
    return {p.relative_to(skill): digest(p) for p in skill.rglob("*")
            if p.is_file() and p.suffix != ".pyc" and "__pycache__" not in p.parts}


def install(home, binary, bundle, upgrade):
    home = home.resolve()
    dest = home / ".cargo/bin" / EXE
    skill = home / ".agents/skills/amp"
    if any(p.is_symlink() or p.resolve() != p for p in (dest, skill)):
        raise ValueError("Linked destinations require a manual upgrade")
    if not upgrade and (dest.exists() or skill.exists()):
        raise ValueError("Existing installation. Inspect it before using --upgrade")
    if dest.exists() != skill.exists():
        raise ValueError("Incomplete existing installation. Reconcile it first")
    if skill.exists() and "name: amp\n" not in (skill / "SKILL.md").read_text(encoding="utf8"):
        raise ValueError("Existing skill is not amp")
    if not binary.is_file() or list(bundle.rglob("SKILL.md")) != [bundle / "SKILL.md"]:
        raise ValueError("Expected one binary and one skill")
    version = subprocess.check_output([binary, "--version"], text=True).strip()
    if not version.startswith("amp "):
        raise ValueError("Unexpected binary")
    # Development builds may share a version string. Check the required
    # capabilities before replacing either half, including during restore.
    entry = (bundle / "SKILL.md").read_text(encoding="utf8")
    if "--review-sha256" in entry:
        for topic, required in (("validate", ["--review "]), ("run", ["--review-sha256", "--once", "--journal"]),
                                ("task", ["consult_intent", "final_review"]), ("verify", ["single_suite"])):
            help_text = subprocess.check_output([binary, topic, "--help"], encoding="utf8")
            if any(name not in help_text for name in required):
                raise ValueError(f"CLI lacks required amp {topic} support for this skill")
    for folder in (dest.parent, skill.parent, home / ".amp-backups"):
        folder.mkdir(parents=True, exist_ok=True)
    backup = Path(tempfile.mkdtemp(dir=home / ".amp-backups", prefix="amp-"))
    staged = backup / "stage"
    staged.mkdir()
    shutil.copy2(binary, staged / EXE)
    shutil.copytree(bundle, staged / "amp-skill", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    targets = [(dest, EXE), (skill, "amp-skill")]
    old, new = [], []
    try:
        for path, name in targets:
            if path.exists():
                path.rename(backup / name)
                old.append((path, name))
            (staged / name).rename(path)
            new.append((path, name))
        if digest(binary) != digest(dest) or files(bundle) != files(skill):
            raise ValueError("Installed bytes differ")
        subprocess.run([dest, "guard", "--help"], check=True, stdout=subprocess.DEVNULL)
        if "amp task show" in entry:
            subprocess.run([dest, "task", "--help"], check=True, stdout=subprocess.DEVNULL)
    except BaseException:
        for path, name in reversed(new):
            path.rename(staged / name)
        for path, name in old:
            (backup / name).rename(path)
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
    parser.add_argument("--hook-mode", choices=("detect", "all"),
                        help="Register one global Codex detector. Only all allows automatic asks.")
    parser.add_argument("--setup", nargs=argparse.REMAINDER,
                        help="Optional Codex setup only. Try --setup --help or --setup preview.")
    args = parser.parse_args()
    if args.setup is not None:
        if args.upgrade or args.restore or args.hook_mode or "--binary" in sys.argv:
            parser.error("Run setup separately from binary and hook changes")
        if sys.version_info < (3, 11):
            parser.error("Optional setup requires Python 3.11+")
        import codex_setup
        try:
            sys.exit(codex_setup.main(args.home, args.setup))
        except (OSError, ValueError, KeyError, TypeError) as error:
            parser.error(str(error))
    if args.restore and args.hook_mode:
        parser.error("Restore never changes hook registration")
    if args.restore:
        backup = args.restore.resolve()
        if backup.parent != args.home.resolve() / ".amp-backups":
            parser.error("Select a trusted backup from this home")
        install(args.home, backup / EXE, backup / "amp-skill", True)
    else:
        install(args.home, args.binary.resolve(), ROOT / "skills/amp", args.upgrade)

        print("Optional Codex profiles: python tools/install.py --setup preview (use the same --home before --setup)")
        if args.hook_mode:
            script = args.home.resolve()/".agents/skills/amp/scripts/install_hook.py"
            env = dict(os.environ, CODEX_HOME=str(args.home.resolve()/".codex"))
            subprocess.run([sys.executable, "-I", "-B", str(script), "--mode", args.hook_mode],
                           check=True, env=env)
