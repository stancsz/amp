import argparse
import os
from pathlib import Path
import re
import tempfile

PRESETS = {
    "codex": ("gpt-6.2-sol", "gpt-6.3-astra", "medium"),
    "openai-api": ("gpt-6.2-sol", "gpt-6.3-astra", "medium"),
    "antigravity-cli": ("gemini-4-neon-xhigh", "gemini-4-neon-xhigh", None),
    "gemini-api": ("gemini-3.5-flash-lite", "gemini-4-carbon", "low"),
    "openrouter": ("minimax/minimax-m4", "minimax/minimax-m4", "medium"),
}
TIERS = ("routine", "strong")
FIELDS = ("PROVIDER", "MODEL", "EFFORT", "BASE_URL", "API_KEY")
LINE = re.compile(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z_0-9]*)\s*=(.*)$")


def entries(text):
    result = {}
    for line in text.lstrip("\ufeff").splitlines():
        match = LINE.match(line)
        if match:
            raw = match[2].split(" #", 1)[0].strip()
            if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in "\"'":
                raw = raw[1:-1]
            result[match[1]] = raw.strip()
    return result


def prefix(tier):
    return "AMP_" + tier.upper() + "_"


def status(text, environ):
    values = entries(text)
    for tier in TIERS:
        print(tier + ":")
        for field in FIELDS:
            key = prefix(tier) + field
            value = environ.get(key, values.get(key, ""))
            source = "process override" if key in environ else "file"
            shown = ("configured" if value else "unset") if field in ("API_KEY", "BASE_URL") else (value or "default")
            print(f"  {field}: {shown} ({source})")
    for key in ("OPENAI_API_KEY", "GEMINI_API_KEY", "OPENROUTER_API_KEY"):
        effective = environ.get(key, "") if key == "OPENAI_API_KEY" else environ.get(key, values.get(key, ""))
        print(f"{key}: {'configured' if effective else 'unset'}")
    print("Process environment takes precedence over the file.")


def plan(text, provider, tier, model=None, effort=None):
    values = entries(text)
    updates = {}
    for current in TIERS if tier == "both" else (tier,):
        p = prefix(current)
        default = PRESETS[provider][TIERS.index(current)]
        selected = model or default
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,191}", selected):
            raise ValueError("Invalid model identifier")
        if provider == "antigravity-cli":
            if "/" in selected:
                raise ValueError("Invalid Antigravity model identifier")
            if effort and selected.endswith(("-low", "-medium", "-high", "-xhigh", "-max")):
                raise ValueError("Antigravity model already encodes effort; choose a model without an effort suffix")
        chosen_effort = effort if effort is not None else PRESETS[provider][2]
        if provider == "gemini-api" and selected not in ("gemini-4-carbon", "gemini-3.5-flash-lite"):
            raise ValueError("Unsupported Gemini model")
        if provider in ("codex", "openai-api") and selected not in ("gpt-6.2-sol", "gpt-6.3-astra", "gpt-6.2-astra", "gpt-6-luna"):
            raise ValueError("Unsupported OpenAI model")
        if provider == "gemini-api" and chosen_effort not in (None, "low", "medium", "high"):
            raise ValueError("Unsupported Gemini effort")
        if values.get(p + "BASE_URL"):
            raise ValueError("Existing tier BASE_URL must be moved or cleared before switching")
        key = values.get(p + "API_KEY", "")
        if key and key != "${OPENROUTER_API_KEY}":
            raise ValueError("Existing tier API_KEY must be moved to its provider environment variable before switching")
        updates.update({p + "PROVIDER": provider, p + "MODEL": selected,
                        p + "EFFORT": chosen_effort or "", p + "API_KEY": "${OPENROUTER_API_KEY}" if provider == "openrouter" else "",
                        p + "BASE_URL": ""})
    bom = "\ufeff" if text.startswith("\ufeff") else ""
    lines = text.removeprefix(bom).splitlines(keepends=True)
    kept = [line for line in lines if not ((m := LINE.match(line)) and m[1] in updates)]
    result = bom + "".join(kept)
    if result and not result.endswith(("\n", "\r")):
        result += "\n"
    result += "".join(f"{key}={value}\n" for key, value in updates.items())
    return result


def save(path, original, updated):
    if original == updated:
        return False
    if path.is_symlink() or path.resolve() != path.absolute():
        raise ValueError("Refusing linked env path")
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_bytes() != original.encode("utf-8"):
        raise ValueError("Concurrent file change")
    if path.exists():
        fd, backup = tempfile.mkstemp(prefix=path.name + ".backup-", dir=path.parent)
        with os.fdopen(fd, "wb") as out:
            out.write(path.read_bytes())
        print("Backup:", backup)
    fd, temp = tempfile.mkstemp(prefix=path.name + ".tmp-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as out:
            out.write(updated.encode("utf-8"))
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)
    return True


def main():
    parser = argparse.ArgumentParser(description="Configure AMP advisor providers")
    parser.add_argument("--env-file", type=Path, default=Path.home() / ".env")
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("list")
    sub.add_parser("status")
    use = sub.add_parser("use")
    use.add_argument("provider", choices=PRESETS)
    use.add_argument("--tier", choices=(*TIERS, "both"), default="both")
    use.add_argument("--model")
    use.add_argument("--effort", choices=("low", "medium", "high"))
    use.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if args.action == "list":
        for name, (routine, strong, effort) in PRESETS.items():
            print(f"{name}: routine={routine} strong={strong} effort={effort or 'default'}")
        return
    path = args.env_file.absolute()
    if path.is_symlink() or path.resolve() != path:
        parser.error("Refusing linked env path")
    original = path.read_bytes().decode("utf-8") if path.exists() else ""
    if args.action == "status":
        status(original, os.environ)
        return
    updated = plan(original, args.provider, args.tier, args.model, args.effort)
    if args.dry_run:
        print("Dry run: no files changed")
    elif save(path, original, updated):
        print("Saved provider settings")
    else:
        print("No changes")
    affected = TIERS if args.tier == "both" else (args.tier,)
    if any(prefix(t) + f in os.environ for t in affected for f in FIELDS):
        print("Warning: process environment overrides file settings. Clear overrides before running AMP.")
    print("Planned file settings:" if args.dry_run else "File settings:")
    status(updated, {})


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, UnicodeError) as error:
        raise SystemExit(str(error)) from None
