"""Configure an Astra-only compaction limit from Codex's stock model cache.

Preview by default. Use --apply to configure, or --refresh to update an already
configured managed catalog. No credentials, inference, or network are needed.
"""
import argparse
import copy
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import uuid

LIMIT = 64000
CATALOG = "amp-astra-64k-models.json"


def read_json(data):
    return json.loads(data.decode("utf-8"))


def model_map(catalog):
    models = catalog.get("models") if isinstance(catalog, dict) else None
    if not isinstance(models, list) or not models:
        raise ValueError("Invalid model catalog")
    result = {}
    for model in models:
        if not isinstance(model, dict) or not isinstance(model.get("slug"), str):
            raise ValueError("Invalid model entry")
        slug = model["slug"]
        if not slug or slug in result:
            raise ValueError("Duplicate or empty model slug")
        result[slug] = model
    if not any(slug.endswith("-astra") for slug in result):
        raise ValueError("Stock catalog does not include an Astra model")
    return result


def make_catalog(cache, now, max_age):
    if max_age <= timedelta(0):
        raise ValueError("Maximum cache age must be positive")
    stamp = cache.get("fetched_at") if isinstance(cache, dict) else None
    try:
        fetched = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
        if fetched.tzinfo is None:
            raise ValueError
    except (AttributeError, TypeError, ValueError):
        raise ValueError("Stock cache has no valid timezone-aware fetched_at") from None
    age = now - fetched
    if age < -timedelta(minutes=5) or age > max_age:
        raise ValueError("Stock cache is stale or dated in the future. Refresh it with stock Codex first")
    model_map(cache)
    catalog = {"models": copy.deepcopy(cache["models"])}
    for slug, model in model_map(catalog).items():
        if slug.endswith("-astra"):
            model["auto_compact_token_limit"] = LIMIT
    return catalog


def parse_config(data):
    return tomllib.loads(data.decode("utf-8"))


def catalog_path(config, home):
    value = config.get("model_catalog_json")
    if value is None:
        return None
    if not isinstance(value, str) or not value:
        raise ValueError("Invalid model_catalog_json")
    path = Path(value)
    return (path if path.is_absolute() else home / path).resolve()


def change_config(data, home, remove_global):
    config = parse_config(data)
    managed = (home / CATALOG).resolve()
    current = catalog_path(config, home)
    if current is not None and current != managed:
        raise ValueError("An unrelated custom model catalog is configured. Refusing to replace it")
    if "model_auto_compact_token_limit" in config and not remove_global:
        raise ValueError("A global compaction limit conflicts. Use --remove-global-limit to remove it")
    expected = dict(config)
    if remove_global:
        expected.pop("model_auto_compact_token_limit", None)
    if current is None:
        expected["model_catalog_json"] = managed.as_posix()
    lines = data.decode("utf-8").splitlines(keepends=True)
    if remove_global and "model_auto_compact_token_limit" in config:
        # Only remove a simple root assignment. Parse below verifies the result.
        root = True
        kept = []
        removed = 0
        for line in lines:
            if re.match(r"^\s*\[", line):
                root = False
            if root and re.match(r"^\s*model_auto_compact_token_limit\s*=", line):
                removed += 1
            else:
                kept.append(line)
        if removed != 1:
            raise ValueError("Cannot safely remove the global limit assignment")
        lines = kept
    if current is None:
        newline = "\r\n" if b"\r\n" in data else "\n"
        lines.insert(0, "model_catalog_json = " + json.dumps(managed.as_posix(), ensure_ascii=False) + newline)
    updated = "".join(lines).encode("utf-8")
    if parse_config(updated) != expected:
        raise ValueError("Configuration edit changed unrelated settings")
    return updated


def safe_file(path):
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise ValueError(f"Refusing linked or non-file target: {path.name}")


def atomic_write(path, data):
    fd, name = tempfile.mkstemp(prefix="." + path.name + "-", dir=path.parent)
    tmp = Path(name)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def verify_codex(codex, catalog, cache_bytes):
    # Isolate configuration and authentication. The custom catalog is resolved
    # locally. Block proxies as an additional guard against refresh traffic.
    with tempfile.TemporaryDirectory(prefix="amp-cost-check-") as temp:
        home = Path(temp)
        target = home / CATALOG
        (home / "models_cache.json").write_bytes(cache_bytes)
        (home / "config.toml").write_text(
            "model_catalog_json = " + json.dumps(target.as_posix(), ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        allowed = ("PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "HOME", "USERPROFILE",
                   "COMSPEC", "PATHEXT", "APPDATA", "LOCALAPPDATA")
        env = {key: os.environ[key] for key in allowed if key in os.environ}
        env.update(CODEX_HOME=str(home), HTTP_PROXY="http://127.0.0.1:9",
                   HTTPS_PROXY="http://127.0.0.1:9", ALL_PROXY="http://127.0.0.1:9", NO_PROXY="")
        def observe(value):
            target.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
            result = subprocess.run([codex, "debug", "models"], env=env, capture_output=True,
                                    text=True, encoding="utf-8", timeout=60)
            if result.returncode:
                raise ValueError("Codex could not read the staged catalog")
            return read_json(result.stdout.encode("utf-8"))

        # Codex normalizes fields such as base_instructions while reading.
        # Compare two reads of the same stock source through that normalization.
        stock = observe({"models": read_json(cache_bytes)["models"]})
        if model_map(stock).keys() != model_map(read_json(cache_bytes)).keys():
            raise ValueError("Codex dropped models from the stock catalog")
        for slug, model in model_map(stock).items():
            if slug.endswith("-astra"):
                model["auto_compact_token_limit"] = LIMIT
        observed = observe(catalog)
        if observed.get("models") != stock["models"]:
            raise ValueError("Codex catalog readback differs from the staged catalog")


def transact(changes):
    # Changes are ordered catalog first, config second. Keep backups even when a
    # write fails. Do not overwrite a concurrent edit during rollback.
    if not changes:
        return None
    home = changes[0][0].parent
    backup = home / ("cost-setup-backup-" + uuid.uuid4().hex)
    backup.mkdir(mode=0o700)
    for path, old, _ in changes:
        if old is not None:
            (backup / path.name).write_bytes(old)
    written = []
    try:
        for path, old, new in changes:
            safe_file(path)
            actual = path.read_bytes() if path.exists() else None
            if actual != old:
                raise ValueError(f"{path.name} changed during setup")
            atomic_write(path, new)
            written.append((path, old, new))
            if path.read_bytes() != new:
                raise ValueError(f"{path.name} readback failed")
    except BaseException:
        for path, old, new in reversed(written):
            if path.exists() and not path.is_symlink() and path.read_bytes() == new:
                if old is None:
                    path.unlink()
                else:
                    atomic_write(path, old)
        raise
    return backup


def run(home, codex, apply=False, refresh=False, remove_global=False, max_age=timedelta(days=7),
        verifier=verify_codex, now=None):
    home = home.resolve()
    config_file, catalog_file, cache_file = (home / "config.toml", home / CATALOG, home / "models_cache.json")
    for path in (config_file, catalog_file, cache_file):
        safe_file(path)
    config_bytes = config_file.read_bytes() if config_file.exists() else b""
    config = parse_config(config_bytes)
    current = catalog_path(config, home)
    if refresh and current != catalog_file:
        raise ValueError("The managed catalog is not configured. Refresh will not enable it")
    if refresh and "model_auto_compact_token_limit" in config:
        raise ValueError("Global limit conflicts with refresh. Reapply with --remove-global-limit")
    if current is not None and current != catalog_file:
        raise ValueError("An unrelated custom model catalog is configured. Refusing to replace it")
    old_catalog = catalog_file.read_bytes() if catalog_file.exists() else None
    if old_catalog is not None:
        if current != catalog_file:
            raise ValueError("An unreferenced managed catalog exists. Inspect it before proceeding")
        existing = read_json(old_catalog)
        astra = [m for slug, m in model_map(existing).items() if slug.endswith("-astra")]
        if any(m.get("auto_compact_token_limit") != LIMIT for m in astra):
            raise ValueError("Existing catalog is not recognized as the managed Astra catalog")
    if not cache_file.is_file():
        raise ValueError("Stock models_cache.json is missing")
    cache_bytes = cache_file.read_bytes()
    catalog = make_catalog(read_json(cache_bytes), now or datetime.now(timezone.utc), max_age)
    new_config = config_bytes if refresh else change_config(config_bytes, home, remove_global)
    new_catalog = (json.dumps(catalog, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    if not apply and not refresh:
        return f"Preview. Astra limit {LIMIT}; {len(catalog['models'])} stock models. Use --apply to write."
    if not codex:
        raise ValueError("Codex executable not found. Supply --codex")
    verifier(codex, catalog, cache_bytes)
    # Refuse edits made while validating, including removal of the opt-in.
    if (config_file.read_bytes() if config_file.exists() else b"") != config_bytes:
        raise ValueError("Configuration changed during validation")
    if (catalog_file.read_bytes() if catalog_file.exists() else None) != old_catalog:
        raise ValueError("Managed catalog changed during validation")
    if cache_file.read_bytes() != cache_bytes:
        raise ValueError("Stock cache changed during validation. Retry with the latest cache")
    old_config = config_bytes if config_file.exists() else None
    changes = [(path, old, new) for path, old, new in
               ((catalog_file, old_catalog, new_catalog), (config_file, old_config, new_config))
               if old != new]
    backup = transact(changes)
    return f"Verified Astra limit {LIMIT}. " + (f"Backup: {backup}" if backup else "No changes.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--home", type=Path, default=Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")))
    parser.add_argument("--codex", default=shutil.which("codex"), help="Codex executable for isolated readback")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true")
    mode.add_argument("--refresh", action="store_true", help="Refresh only an already configured catalog")
    parser.add_argument("--remove-global-limit", action="store_true")
    parser.add_argument("--max-cache-age-hours", type=float, default=168)
    args = parser.parse_args()
    if args.remove_global_limit and not args.apply:
        parser.error("--remove-global-limit requires --apply")
    try:
        print(run(args.home, args.codex, args.apply, args.refresh, args.remove_global_limit,
                  timedelta(hours=args.max_cache_age_hours)))
    except (OSError, ValueError, subprocess.SubprocessError, OverflowError) as error:
        print(f"Cost setup failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
