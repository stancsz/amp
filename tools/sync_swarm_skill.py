"""Preview or safely merge the verified Swarm skill into an existing install."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import tempfile

ROOT = Path(__file__).resolve().parents[1]


class Planned(dict):
    """Destination bytes with the fingerprints observed during planning."""


def section(text, heading):
    match = re.search(r"(?m)^" + re.escape(heading) + r"\s*\n", text)
    if not match:
        raise ValueError(f"Missing section {heading}")
    following = re.search(r"(?m)^## ", text[match.end():])
    end = match.end() + following.start() if following else len(text)
    return text[match.start():end], match.start(), end


def merge_section(original, source, old_heading, new_heading=None):
    _, start, end = section(original, old_heading)
    replacement, _, _ = section(source, new_heading or old_heading)
    return original[:start] + replacement + original[end:]


def fingerprint(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None


def plan(home):
    home = home.resolve()
    skill = home / ".agents/skills/amp"
    source = ROOT / "skills/amp"
    changes = Planned()
    for relative, headings in {
        "SKILL.md": [("## AMP Swarm", None), ("## Swarm intents", None)],
        "references/swarm.md": [(None, None)],
    }.items():
        path = skill / relative
        text = path.read_text(encoding="utf8")
        new = (source / relative).read_text(encoding="utf8")
        if relative == "references/swarm.md":
            if not any(marker in text for marker in ("## Codex runtime authorization", "## Codex runtime approval", "# AMP Swarm")):
                raise ValueError("Customized Swarm guide requires manual review")
            # The full previous guide is retained by apply() in the backup.
            text = new
        else:
            for old, replacement in headings:
                text = merge_section(text, new, old, replacement)
        changes[path] = text.encode()
    sibling = home / ".agents/skills/amp-swarm/SKILL.md"
    if sibling.exists():
        text = sibling.read_text(encoding="utf8")
        old = ("Only propose a Swarm for extended projects. Keep small or simple tasks local without prompting. "
               "Before every launch or resume, including the first, explain the goal, project, roles, permissions and limits. "
               "Ask in the active Codex thread and wait for explicit scoped approval. Do not show a separate desktop dialog. "
               "A skill invocation or standing grant alone never authorizes a launch. If the user declines or does not answer, "
               "stay local. Heartbeats within an approved run continue under its existing limits.")
        new = ("Keep small tasks local. Follow the linked Swarm playbook for an explicit user "
               "/goal run swarm invocation and its bounded workspace grant. Other launches "
               "require scoped approval in the active thread. Recover only while the original "
               "grant is current. Respect stops, expiry, budget and host permissions.")
        if new in text:
            pass
        elif old not in text:
            raise ValueError("Customized sibling entrypoint requires manual review")
        else:
            changes[sibling] = text.replace(old, new).encode()
    for path in changes:
        if path.resolve() != path or not path.is_relative_to(home):
            raise ValueError(f"Linked or external destination: {path}")
    changes.before = {path: fingerprint(path) for path in changes}
    return changes


def apply(home, changes):
    home = home.resolve()
    before = changes.before
    if any(fingerprint(path) != digest for path, digest in before.items()):
        raise ValueError("Destination changed after planning; preview again")
    base = home / ".codex/archive/amp"
    base.mkdir(parents=True, exist_ok=True)
    archive = Path(tempfile.mkdtemp(prefix="swarm-sync-", dir=base))
    manifest = []
    for path, digest in before.items():
        saved = archive / "files" / path.relative_to(home)
        if digest is not None:
            saved.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, saved)
        manifest.append({"original": str(path), "archive": str(saved) if digest else None,
                         "sha256": digest, "timestamp": datetime.now(timezone.utc).isoformat(),
                         "reason": "Sync verified Swarm skill"})
    (archive / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf8")
    written = []
    try:
        for path, data in changes.items():
            if fingerprint(path) != before[path]:
                raise ValueError(f"Destination changed during staging: {path}")
            path.parent.mkdir(parents=True, exist_ok=True)
            fd, name = tempfile.mkstemp(prefix=".swarm-sync-", dir=path.parent)
            temp = Path(name)
            try:
                with os.fdopen(fd, "wb") as stream:
                    stream.write(data)
                os.replace(temp, path)
            finally:
                temp.unlink(missing_ok=True)
            written.append(path)
        if any(path.read_bytes() != data for path, data in changes.items()):
            raise ValueError("Installed readback differs")
    except BaseException:
        for path in reversed(written):
            if fingerprint(path) != hashlib.sha256(changes[path]).hexdigest():
                continue  # Preserve a concurrent edit for manual recovery.
            if before[path] is None:
                path.unlink()
            else:
                shutil.copy2(archive / "files" / path.relative_to(home), path)
        raise
    return archive


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--home", type=Path, default=Path.home())
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    changes = plan(args.home)
    for path in changes:
        print(path)
    if args.apply:
        print("Archive:", apply(args.home, changes))
    else:
        print("Preview only. Use --apply after QA.")
