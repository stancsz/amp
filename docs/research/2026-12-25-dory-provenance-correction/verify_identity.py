"""Check the recorded GPU pilot's model identity without loading the model."""
import argparse
import hashlib
import json
from pathlib import Path
import struct

HERE = Path(__file__).resolve().parent
OFFICIAL_GGUF_SHA256 = "9cbc59e3100d768affe4372fb0cc5cbc2ed28c3e19529171aadd254f344ccd17"


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def header(path):
    with path.open("rb") as f:
        def number(fmt):
            return struct.unpack("<" + fmt, f.read(struct.calcsize("<" + fmt)))[0]

        def string():
            size = number("Q")
            if size > 1024 * 1024:
                raise ValueError("Unexpected header string length")
            return f.read(size).decode("utf8")

        assert f.read(4) == b"GGUF"
        version, tensors, entries = number("I"), number("Q"), number("Q")
        fields = {}
        # The recorded artifact starts with scalar general metadata.
        for _ in range(min(entries, 7)):
            key, kind = string(), number("I")
            if kind == 8:
                value = string()
            elif kind == 4:
                value = number("I")
            else:
                raise ValueError("Unexpected metadata type in initial entries")
            fields[key] = value
        return {"version": version, "tensors": tensors, "entries": entries,
                "architecture": fields["general.architecture"], "name": fields["general.name"]}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("model", type=Path)
    parser.add_argument("private_gpu_run", type=Path)
    args = parser.parse_args()
    protocol = json.loads((HERE.parent / "2026-12-25-dory-gpu-attested/protocol.json").read_text(encoding="utf8"))
    evidence = json.loads((HERE.parent / "2026-12-25-dory-gpu-attested/runtime-evidence.json").read_text(encoding="utf8"))
    model_sha = sha(args.model)
    assert model_sha == protocol["runtime"]["gguf_sha256"]
    log = args.private_gpu_run / "server.log"
    assert sha(log) == evidence["private_evidence_sha256"]["server.log"]
    text = log.read_text(encoding="utf8")
    metadata = header(args.model)
    assert metadata["architecture"] == "qwen3"
    assert metadata["name"] == "Qwen3 4B Thinking 2507"
    assert model_sha in text and "Qwen3 4B Thinking 2507" in text
    assert model_sha != OFFICIAL_GGUF_SHA256
    print(json.dumps({"model_sha256": model_sha, "header": metadata,
                      "server_log_sha256": sha(log), "official_bf16_gguf_sha256": OFFICIAL_GGUF_SHA256,
                      "identity": "Qwen3, not the official Dory2 BF16 GGUF"}, indent=2))


if __name__ == "__main__":
    main()
