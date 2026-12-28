"""Filesystem-only path suggestions for the isolated issue-repair tool."""
import difflib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path("/testbed").resolve()


def suggestions(root, requested, limit=5):
    """Rank existing tracked paths without reading file contents."""
    if not isinstance(requested, str) or not requested or len(requested) > 400:
        return []
    parts = Path(requested).parts
    if Path(requested).is_absolute() or ".." in parts or ".git" in parts:
        return []
    proc = subprocess.run(["git", "ls-files", "-z"], cwd=root, capture_output=True,
                          text=True, encoding="utf8", timeout=15, check=True)
    files = [s for s in proc.stdout.split("\0") if s and (root / s).is_file()
             and (root / s).resolve().is_relative_to(root.resolve())]
    candidates = set(files)
    for name in files:
        candidates.update(str(p).replace("\\", "/") + "/" for p in Path(name).parents
                          if str(p) != ".")
    def score(candidate):
        a, b = requested.rstrip("/").lower(), candidate.rstrip("/").lower()
        base = difflib.SequenceMatcher(None, Path(a).name, Path(b).name).ratio()
        full = difflib.SequenceMatcher(None, a, b).ratio()
        return (0.55 * base + 0.45 * full, candidate)
    return [c for c in sorted(candidates, key=score, reverse=True) if score(c)[0] >= .35][:limit]


def enrich(query, result, root=ROOT):
    path = query.get("path")
    if query.get("op") not in ("read", "list", "replace", "create", "test", "search"):
        return result
    if not isinstance(path, str):
        return result
    target = path.split("::", 1)[0] if query.get("op") == "test" else path
    candidate = (root / target).resolve()
    if not candidate.is_relative_to(root.resolve()) or ".git" in Path(target).parts:
        return result
    if candidate.exists():
        return result
    result["path_suggestions"] = suggestions(root, target)
    result["path_feedback"] = "Requested path does not exist. Inspect a suggested path or list its parent."
    return result


if __name__ == "__main__":
    import container_tool
    query = json.load(sys.stdin)
    try:
        result = container_tool.main(query)
    except (ValueError, KeyError, OSError, subprocess.SubprocessError) as exc:
        result = {"error": type(exc).__name__, "detail": str(exc)[:300]}
    try:
        result = enrich(query, result)
    except (ValueError, OSError, subprocess.SubprocessError):
        pass
    print(json.dumps(result))
