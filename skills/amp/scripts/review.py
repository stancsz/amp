"""AMP local review gate. Trusts local files and session logs."""

import argparse
import hashlib
import json
import re
import secrets
import sys
from urllib.parse import quote
from pathlib import Path


def need(ok, why):
    if not ok:
        raise ValueError(why)


def receipt(log, token, suffix=None):
    model = ""
    with log.open(encoding="utf8") as f:
        meta = json.loads(next(f))
        need(
            meta["type"] == "session_meta"
            and meta["payload"]["source"] in ("vscode", "cli", "exec", "appServer"),
            "Main session required",
        )
        for line in f:
            row = json.loads(line)
            p = row["payload"]
            if row["type"] == "turn_context":
                model = p.get("model", "")
            if (
                row["type"] == "response_item"
                and p.get("role") == "assistant"
                and re.fullmatch(r"gpt-[0-9]+(?:\.[0-9]+)*-(astra|luna)", model)
            ):
                for block in p.get("content", []):
                    for s in block.get("text", "").splitlines():
                        if (s.startswith(token + " ")
                            and s[len(token):].strip()
                            and (suffix is None or (
                                s.endswith(suffix)
                                and s[len(token) + 1:-len(suffix)].strip()
                            ))):
                            return s
    raise ValueError("Missing main agent verdict and observation: " + token)


def ticket(root, state, stage):
    entry = state[stage]
    files = [Path(x) for x in entry["files"]]
    if stage == "final":
        files.extend(
            root / n
            for n in ["SCRATCH.md", "evidence.json", "candidates.json"]
            if (root / n).exists()
        )
    sha = hashlib.sha256(
        json.dumps(
            [str(root.resolve()), state["plan"], stage, entry], sort_keys=True
        ).encode()
    )
    for path in files:
        sha.update(str(path).encode())
        with path.open("rb") as f:
            sha.update(hashlib.file_digest(f, "sha256").digest())
    return sha.hexdigest()


def receipt_file(root, state, stage, key=None):
    key = key or ticket(root, state, stage)
    path = root / "review-receipts" / (key + ".json")
    data = dict(stage=stage, digest=key, files=state[stage]["files"])
    return path, data


def receipt_link(path):
    return quote(path.resolve().as_posix(), safe="/:")


def approve(log, root, state, stage):
    key = ticket(root, state, stage)
    if state[stage].get("format") != 2:
        return receipt(log, "AMP-APPROVE " + stage + " " + key)
    path, data = receipt_file(root, state, stage, key)
    need(path.is_file(), "Missing review receipt")
    need(json.loads(path.read_text(encoding="utf8")) == data, "Receipt content mismatch")
    label = "Sample" if stage == "sample" else "Final"
    prefix = "**AMP · " + label + " ✓** "
    suffix = "[" + key[-4:] + "](" + receipt_link(path) + ")"
    # Reuse the main-session identity checks; validate the complete line here.
    line = receipt(log, prefix.strip(), suffix)
    need(line.startswith(prefix) and line.endswith(suffix), "Review link mismatch")
    finding = line[len(prefix):-len(suffix)].strip()
    need(finding and "\n" not in finding, "Missing review finding")
    return line


def gate(root, stage="final"):
    state = json.loads((root / "review.json").read_text(encoding="utf8"))
    plan = state["plan"]
    if plan["risk"] == "routine":
        return
    log = Path(plan["log"]).resolve()
    need(
        log.is_relative_to((Path.home() / ".codex/sessions").resolve())
        and log.name.startswith("rollout-"),
        "Invalid rollout",
    )
    for step in ("sample", "final"):
        need(step in state, "Submit " + step + " evidence")
        approve(log, root, state, step)
        print("Verified main agent approval:", step)
        if step == stage:
            return


def main():
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("action", choices=["init", "sample", "final", "check", "scale"])
    p.add_argument(
        "--risk", choices=["routine", "judgment", "visual", "shared", "high"]
    )
    p.add_argument("--brief")
    p.add_argument("--pick")
    p.add_argument("--log", type=Path)
    p.add_argument("--files", nargs="+", type=Path)
    a = p.parse_args()
    root = a.folder.resolve()
    dest = root / "review.json"
    if a.action in ("check", "scale"):
        return gate(root, "sample" if a.action == "scale" else "final")
    if a.action == "init":
        need(a.risk and a.brief and a.brief.strip(), "Specify risk and criteria")
        need(
            a.risk == "routine"
            or (a.log and a.log.is_file() and a.pick and a.pick.strip()),
            "Need parent rollout and main-agent-selected check",
        )
        plan = dict(
            risk=a.risk,
            brief=a.brief,
            pick=a.pick,
            log=str(a.log.resolve()) if a.log else None,
        )
        with dest.open("x", encoding="utf8") as f:
            json.dump(dict(plan=plan), f)
        return
    state = json.loads(dest.read_text(encoding="utf8"))
    plan = state["plan"]
    need(plan["risk"] != "routine", "Routine tasks use ordinary checks")
    if a.action == "final":
        gate(root, "sample")
    else:
        state.pop("final", None)
    files = list(dict.fromkeys(str(x.resolve(strict=True)) for x in a.files or []))
    need(files, "Supply versioned evidence")
    if plan["risk"] == "visual":
        need(
            any(
                Path(x).suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")
                for x in files
            ),
            "Rendered evidence missing",
        )
    if plan["risk"] == "shared":
        need(len(files) >= 2, "Supply independent control")
    state[a.action] = dict(files=files, nonce=secrets.token_hex(16), format=2)
    key = ticket(root, state, a.action)
    path, data = receipt_file(root, state, a.action, key)
    path.parent.mkdir(exist_ok=True)
    with path.open("x", encoding="utf8") as f:
        json.dump(data, f, indent=2)
        f.write("\n")
    tmp = dest.with_suffix(".tmp")
    tmp.write_text(json.dumps(state), encoding="utf8")
    tmp.replace(dest)
    print(a.action.capitalize() + " submitted · [" + key[-4:] + "](" + receipt_link(path) + ")")
    if a.action == "sample" and plan["risk"] == "visual":
        try:
            import product_quality
            if product_quality.produce_visual_sample(root, Path.cwd(), files, plan["brief"]):
                print("PQG visual sample recorded; actual product judgment still unverified.")
        except (OSError, ValueError, TypeError, KeyError):
            # Existing sample receipt and independent lead review remain intact.
            print("PQG local sample unavailable; retain original review and gather authorized evidence. No new blocker.")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf8")
    try:
        main()
    except (OSError, ValueError, KeyError, StopIteration) as e:
        raise SystemExit("Review blocked: " + str(e))
