"""Narrow file and test operations inside an isolated SWE-bench container."""
import json
from pathlib import Path
import re
import subprocess
import sys

"""Research-only atomic syntax validation for Python text replacements."""


def propose(source, old, new, path):
    if not isinstance(old, str) or not isinstance(new, str) or not old or source.count(old) != 1:
        return source, {"error": "old text must occur exactly once"}
    candidate = source.replace(old, new, 1)
    if path.endswith(".py"):
        try:
            compile(candidate, path, "exec", dont_inherit=True)
        except (SyntaxError, ValueError) as exc:
            return source, {"error": "invalid Python syntax", "line": getattr(exc, "lineno", None),
                            "detail": str(getattr(exc, "msg", exc))[:160]}
    return candidate, {"updated": path}


ROOT = Path("/testbed").resolve()
PYTHON = "/opt/miniconda3/envs/testbed/bin/python"


def path_for(value):
    if not isinstance(value, str) or not value or ".git" in Path(value).parts:
        raise ValueError("invalid path")
    p = (ROOT / value).resolve()
    if not p.is_relative_to(ROOT) or ".git" in p.relative_to(ROOT).parts:
        raise ValueError("path outside repository")
    return p


def main(q):
    op = q["op"]
    if op == "list":
        p = path_for(q.get("path", "."))
        return {"entries": sorted(x.name + ("/" if x.is_dir() else "") for x in p.iterdir()
                                  if x.name != ".git")[:180]}
    if op == "read":
        p = path_for(q["path"])
        lines = p.read_text(encoding="utf8").splitlines()
        start = max(1, int(q.get("start", 1)))
        end = min(len(lines), start + 199, int(q.get("end", start + 199)))
        return {"text": "\n".join(lines[start-1:end])[:10000], "start": start,
                "total_lines": len(lines)}
    if op == "search":
        query = q["query"]
        if not isinstance(query, str) or not 1 <= len(query) <= 120:
            raise ValueError("invalid search")
        p = path_for(q.get("path", "."))
        r = subprocess.run(["git", "grep", "-n", "-I", "-F", "-e", query, "--",
                            str(p.relative_to(ROOT))], cwd=ROOT, capture_output=True, text=True, timeout=30)
        return {"matches": r.stdout[:10000], "exit": r.returncode}
    if op in ("replace", "create"):
        p = path_for(q["path"])
        text = q.get("new") if op == "replace" else q.get("text")
        if not isinstance(text, str) or len(text) > 16000:
            raise ValueError("invalid text")
        if op == "replace":
            original = p.read_text(encoding="utf8")
            old = q["old"]
            if not old or original.count(old) != 1:
                raise ValueError("old text must occur exactly once")
            candidate, result = propose(original, old, text, str(p.relative_to(ROOT)))
            if "error" in result:
                return result
            p.write_text(candidate, encoding="utf8")
        else:
            with p.open("x", encoding="utf8") as f:
                f.write(text)
            subprocess.run(["git", "add", "-N", "--", str(p.relative_to(ROOT))],
                           cwd=ROOT, check=True, capture_output=True, timeout=30)
        return {"updated": str(p.relative_to(ROOT))}
    if op == "test":
        selector = q["path"]
        if not isinstance(selector, str) or not re.fullmatch(r"[A-Za-z0-9_./:\[\],=\-]+", selector) or selector.startswith("-"):
            raise ValueError("invalid test selector")
        path_for(selector.split("::")[0])
        if (ROOT / "sympy").is_dir() and (ROOT / "bin/test").exists():
            cmd = [PYTHON, "bin/test", selector]
        else:
            cmd = [PYTHON, "-m", "pytest", "-q", "--", selector]
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=90)
        return {"exit": r.returncode, "output": (r.stdout + r.stderr)[-10000:]}
    raise ValueError("unknown operation")


if __name__ == "__main__":
    try:
        result = main(json.load(sys.stdin))
    except (ValueError, KeyError, OSError, subprocess.SubprocessError) as e:
        result = {"error": type(e).__name__, "detail": str(e)[:300]}
    print(json.dumps(result))

