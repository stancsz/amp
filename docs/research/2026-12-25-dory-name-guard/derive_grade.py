"""Derive a UTF-8 startup-log view for the unchanged bound grader."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def write(path, data):
    path.write_text(json.dumps(data, indent=2), encoding="utf8")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("source", type=Path)
    p.add_argument("destination", type=Path)
    a = p.parse_args()
    src, dst = a.source.resolve(), a.destination.resolve()
    case = "pytest-dev__pytest-5631-dory"
    group = src / case
    att = read(group / "attestation.json")
    cap = read(group / "capture.json")
    runtime = read(group / "runtime.json")
    def verify(ref):
        path = (src / ref["path"]).resolve()
        if not path.is_relative_to(src) or sha(path) != ref["sha256"]:
            raise ValueError("original reference mismatch")
    verify(att["capture"])
    verify(cap["runtime_log"])
    for ref in runtime["startup_evidence"].values():
        verify(ref)
    if sha(group / "trace.jsonl") != att["trace_sha256"] or sha(group / "patch.diff") != att["patch_sha256"]:
        raise ValueError("original trace or patch mismatch")
    raw = (src / "startup-evidence.log").read_bytes()
    bad = []
    for i, line in enumerate(raw.splitlines(), 1):
        try:
            line.decode("utf8")
        except UnicodeDecodeError:
            if b"tokenizer.ggml.merges" not in line:
                raise ValueError("malformed non-tokenizer line")
            bad.append(i)
    if not bad:
        raise ValueError("expected malformed tokenizer metadata")
    clean = raw.decode("utf8", errors="replace").encode("utf8")
    identity = (b"general.architecture", b"dory2.num_loops", b"offloaded 53/53 layers",
                b"flash_attn", b"CUDA0 KV buffer size", b"model loaded")
    for marker in identity:
        before = [line for line in raw.splitlines() if marker in line]
        after = [line for line in clean.splitlines() if marker in line]
        if not before or before != after:
            raise ValueError("identity lines changed or absent")
    dst.mkdir(exist_ok=False)
    (dst / case).mkdir()
    for name in ("prompts.json", "grader-dataset.json", "images.json", "gguf-guard.json"):
        shutil.copyfile(src / name, dst / name)
    for name in ("trace.jsonl", "patch.diff"):
        shutil.copyfile(group / name, dst / case / name)
    (dst / "startup-evidence.log").write_bytes(clean)
    runtime["startup_evidence"]["server_log"]["sha256"] = sha(dst / "startup-evidence.log")
    write(dst / case / "runtime.json", runtime)
    cap["runtime_log"]["sha256"] = sha(dst / case / "runtime.json")
    write(dst / case / "capture.json", cap)
    att["capture"]["sha256"] = sha(dst / case / "capture.json")
    write(dst / case / "attestation.json", att)
    write(dst / "derivation.json", {
        "source": str(src), "malformed_tokenizer_lines": bad,
        "transformation": "UTF-8 decode with replacement, then UTF-8 encode; rehash dependent references",
        "original_log_sha256": sha(src / "startup-evidence.log"),
        "derived_log_sha256": sha(dst / "startup-evidence.log"),
        "identity_lines_byte_identical": True,
        "original_attestation_sha256": sha(group / "attestation.json"),
        "derived_attestation_sha256": sha(dst / case / "attestation.json")})


if __name__ == "__main__":
    main()
