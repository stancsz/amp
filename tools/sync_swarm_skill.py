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


LEGACY_SIBLING_BODY = (
    "Only propose a Swarm for extended projects. Keep small or simple tasks local without prompting. "
    "Before every launch or resume, including the first, explain the goal, project, roles, permissions and limits. "
    "Ask in the active Codex thread and wait for explicit scoped approval. Do not show a separate desktop dialog. "
    "A skill invocation or standing grant alone never authorizes a launch. If the user declines or does not answer, "
    "stay local. Heartbeats within an approved run continue under its existing limits."
)

# Normalized UTF-8 hashes of the previously shipped entries.
KNOWN_SIBLING = {"fe0e861744934fc9b9ca1ca54337664bc6ff6934f5414e9d900fde96ca147178"}
KNOWN_WATCH = {"4b4c3c1dcae8245516036c943fb4fb6c4b8eb0c32eef38a8402f8cef08499766"}


def normalized_hash(data):
    return hashlib.sha256(data.decode("utf8").replace("\r\n", "\n").encode()).hexdigest()


def require_known(path, content, known, label):
    if path.exists():
        previous = path.read_bytes()
        if normalized_hash(previous) not in known | {normalized_hash(content)}:
            raise ValueError(f"Customized {label} requires manual review")


def recognized_legacy_sibling(data):
    text = data.decode("utf8").replace("\r\n", "\n")
    match = re.fullmatch(r"---\s*\nname: amp-swarm\n[^\n]*\n---\s*\n(.*)", text, re.DOTALL)
    if not match:
        return False
    body = re.sub(r"^# AMP Swarm\s*", "", match.group(1).strip())
    return " ".join(body.split()) == LEGACY_SIBLING_BODY


def plan(home):
    home = home.resolve()
    skill = home / ".agents/skills/amp"
    source = ROOT / "skills/amp"
    entry = skill / "SKILL.md"
    text = entry.read_text(encoding="utf8")
    new = (source / "SKILL.md").read_text(encoding="utf8")
    text = merge_section(text, new, "## AMP Swarm")
    if re.search(r"(?m)^## Swarm intents\s*$", text):
        _, start, end = section(text, "## Swarm intents")
        text = text[:start] + text[end:]
    changes = Planned({entry: text.encode()})
    legacy = skill / "references/swarm.md"
    if legacy.exists():
        old = legacy.read_text(encoding="utf8")
        if not any(marker in old for marker in ("## Codex runtime authorization", "## Codex runtime approval", "# AMP Swarm")):
            raise ValueError("Customized Swarm guide requires manual review")
        changes[legacy] = None
    sibling = home / ".agents/skills/amp-swarm/SKILL.md"
    content = (ROOT / "skills/amp-swarm/SKILL.md").read_bytes()
    if sibling.exists():
        previous = sibling.read_bytes()
        if (normalized_hash(previous) not in KNOWN_SIBLING | {normalized_hash(content)}
                and not recognized_legacy_sibling(previous)):
            raise ValueError("Customized sibling entrypoint requires manual review")
    changes[sibling] = content
    for relative, known, label in (
        ("amp-swarm/journal.md", set(), "journal guide"),
        ("amp-swarm/watch.md", set(), "watch guide"),
        ("amp/references/watch.md", KNOWN_WATCH, "Watch reference"),
        ("amp-swarm/references/heartbeat.md", set(), "heartbeat reference"),
    ):
        destination = home / ".agents/skills" / relative
        content = (ROOT / "skills" / relative).read_bytes()
        require_known(destination, content, known, label)
        changes[destination] = content
    for path in changes:
        if path.resolve() != path or not path.is_relative_to(home):
            raise ValueError(f"Linked or external destination: {path}")
    changes = Planned({path: data for path, data in changes.items()
                       if (path.read_bytes() if path.exists() else None) != data})
    changes.before = {path: fingerprint(path) for path in changes}
    return changes


def apply(home, changes):
    home = home.resolve()
    if not changes:
        return None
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
            if data is None:
                path.unlink(missing_ok=True)
                written.append(path)
                continue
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
        if any((path.read_bytes() if path.exists() else None) != data for path, data in changes.items()):
            raise ValueError("Installed readback differs")
    except BaseException:
        for path in reversed(written):
            if fingerprint(path) != (hashlib.sha256(changes[path]).hexdigest() if changes[path] is not None else None):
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
