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
