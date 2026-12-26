"""Offline research helpers. No dispatch, filesystem writes, or path rewriting."""
from pathlib import Path, PurePosixPath, PureWindowsPath

CODES = frozenset({"provider_failure", "provider_authentication_failed",
                   "transport_uncertain", "timeout_after_dispatch", "interrupted",
                   "invalid_contribution", "served_model_mismatch"})
STATUSES = frozenset({"failed", "uncertain", "incomplete", "rejected", "insufficient",
                      "abstained", "completed"})


def dispatch_category(response, exit_code):
    """Only copy known enum values. Never include provider text or stderr."""
    if not isinstance(response, dict):
        response = {}
    status = response.get("status")
    code = response.get("code")
    return {"status": status if isinstance(status, str) and status in STATUSES else "unknown",
            "code": code if isinstance(code, str) and code in CODES else "unclassified",
            "exit_code": exit_code if type(exit_code) is int and 0 <= exit_code <= 255 else None}


def repo_path(root, value):
    """Return an existing or future path inside root, or generic guidance."""
    guidance = "Use a repository-relative path such as src/module.py."
    if (not isinstance(value, str) or not value or len(value) > 512 or
            chr(92) in value or chr(0) in value or PurePosixPath(value).is_absolute() or
            PureWindowsPath(value).drive or ".." in PurePosixPath(value).parts or
            ".git" in PurePosixPath(value).parts):
        return None, guidance
    try:
        root = Path(root).resolve()
        target = (root / value).resolve()
        relative = target.relative_to(root)
        if ".git" in relative.parts:
            return None, guidance
    except (OSError, RuntimeError, ValueError):
        return None, guidance
    return target, None
