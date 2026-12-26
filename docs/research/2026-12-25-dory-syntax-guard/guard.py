"""Research-only pre-finish Python syntax feedback. No model or code execution."""
from pathlib import Path


def check_sources(sources):
    """Compile bounded (relative path, bytes) pairs without executing them."""
    errors = []
    if len(sources) > 64:
        return [{"error": "too many changed Python files"}]
    for name, source in sources:
        if len(source) > 1_048_576:
            errors.append({"path": name, "error": "file too large"})
            continue
        try:
            compile(source, name, "exec", dont_inherit=True)
        except (SyntaxError, ValueError) as exc:
            errors.append({"path": name, "line": getattr(exc, "lineno", None),
                           "error": str(getattr(exc, "msg", exc))[:160]})
    return errors[:8]


def check_files(root, changed):
    root = Path(root).resolve()
    sources = []
    for name in sorted(set(changed)):
        path = Path(name)
        if path.suffix != ".py":
            continue
        if path.is_absolute() or ".." in path.parts or ".git" in path.parts:
            return [{"error": "unsafe changed path"}]
        resolved = (root / path).resolve()
        if not resolved.is_relative_to(root) or ".git" in resolved.relative_to(root).parts:
            return [{"error": "unsafe changed path"}]
        if not resolved.is_file():
            return [{"path": name, "error": "changed file unavailable"}]
        if resolved.stat().st_size > 1_048_576:
            return [{"path": name, "error": "file too large"}]
        sources.append((name, resolved.read_bytes()))
        if len(sources) > 64:
            return [{"error": "too many changed Python files"}]
    return check_sources(sources)


class FinishGuard:
    """Use the caller's existing action budget. Never accept invalid syntax."""
    def __init__(self, feedback_limit=2):
        self.remaining = feedback_limit
        self.calls = 0

    def action(self):
        """Call once per model action, including finish attempts."""
        if self.calls >= 24:
            return False
        self.calls += 1
        return True

    def finish(self, errors):
        if not errors:
            return {"status": "accept"}
        if self.remaining <= 0:
            return {"status": "blocked"}
        self.remaining -= 1
        return {"status": "feedback", "errors": errors}
