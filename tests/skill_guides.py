"""Check the single AMP bundle offline, including links from nested guides."""
from pathlib import Path
import posixpath
import re
import subprocess
import tempfile
from urllib.parse import unquote


def headings(body):
    # AMP uses ATX headings. Ignore headings shown inside fenced examples.
    body = re.sub(r"^ *(```|~~~).*?^ *\1 *$", "", body, flags=re.M | re.S)
    for title in re.findall(r"^#{1,6} +(.+)$", body, re.M):
        yield re.sub(r"[^\w -]", "", title.lower().strip()).replace(" ", "-")


def valid_anchor(body, anchor):
    lines = re.fullmatch(r"L([1-9]\d*)(?:-L([1-9]\d*))?", anchor)
    if lines:
        start, end = lines.groups()
        return int(start) <= int(end or start) <= len(body.splitlines())
    return anchor in headings(body)


def check_guides(root, binary=None):
    # Keep the directory's actual spelling even on case-insensitive hosts.
    files = {p.relative_to(root).as_posix(): p for p in root.rglob("*") if p.is_file()}
    docs = {}
    for name, path in files.items():
        if name.endswith(".md"):
            assert path.resolve().is_relative_to(root.resolve()), name
            docs[name] = path.read_text(encoding="utf8")
    pending = {"SKILL.md"}
    seen = set()
    while pending:
        source = pending.pop()
        seen.add(source)
        body = docs[source]
        assert "$amp-swarm" not in body, source
        for link in re.findall(r"\]\(([^)]*)\)", body):
            if re.fullmatch(r"codex://threads/[A-Za-z0-9_-]+", link):
                continue
            path, _, anchor = link.partition("#")
            target = posixpath.normpath(posixpath.join(posixpath.dirname(source), unquote(path))) if path else source
            assert link and target in files and files[target].resolve().is_relative_to(root.resolve()), (source, link)
            if anchor:
                assert valid_anchor(files[target].read_text(encoding="utf8"), unquote(anchor)), (source, link)
            if target in docs and target not in seen:
                pending.add(target)
    assert seen == docs.keys(), ("unreachable guides", docs.keys() - seen)
    if binary:
        check_commands(binary, docs)


def check_commands(binary, docs):
    # Probe help only. Never run shell text, even for examples of live calls.
    checked = set()
    for source, body in docs.items():
        for command in re.findall(r"(?:^ *|`|\| *)amp +([^`\n|]+)", body, re.M):
            words = command.split()
            assert words, (source, command)
            if words[0] == "help":
                words = words[1:]
            if words and words[0] in ("--version", "--help", "-h"):
                assert len(words) == 1, (source, command)
                args = tuple(words)
            else:
                count = 2 if words and words[0] in ("task", "verify", "swarm", "config") else 1
                args = ("help", *(w for w in words[:count] if w not in ("--help", "-h")))
            if args not in checked:
                result = subprocess.run([binary, *args], stdin=subprocess.DEVNULL, capture_output=True, timeout=10)
                assert result.returncode == 0 and result.stdout, (source, command, result.stderr)
                checked.add(args)


def fixtures():
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        (folder / "references").mkdir()
        (folder / "SKILL.md").write_text("# Decisions\n[Self](#decisions) [Guide](references/watch.md#recovery-prompt)")
        child = folder / "references/watch.md"
        (folder / "example.rs").write_text("fn main() {\n}\n")
        child.write_text("## Recovery prompt\n[Parent](../SKILL.md#decisions) [Line](../example.rs#L1) [Range](../example.rs#L1-L2)")
        check_guides(folder)
        for bad in ("[x](#absent)", "[x](../SKILL.md#absent)", "[x](missing.md)",
                    "[x](../example.rs#L0)", "[x](../example.rs#L3)", "[x](../example.rs#L2-L1)",
                    "[x](../example.rs#L1-L3)", "[x](../skill.md)", "[x](../../SKILL.md)", "$amp-swarm"):
            child.write_text("## Recovery prompt\n" + bad)
            try:
                check_guides(folder)
            except AssertionError:
                continue
            raise AssertionError(bad)


if __name__ == "__main__":
    fixtures()
    check_guides(Path(__file__).resolve().parents[1] / "skills/amp")
