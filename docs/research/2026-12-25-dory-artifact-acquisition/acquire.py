"""Download the pinned public GGUF by HTTP ranges. No inference is performed."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import subprocess

URL = ("https://huggingface.co/nvidia/NVIDIA-Nemotron-Labs-Dory2.0-4B-GGUF/resolve/"
       "a08b6fd522cfca5b2a5d63cb075073da944125c9/"
       "NVIDIA-Nemotron-Labs-Dory2.0-4B-BF16.gguf")
SIZE = 8243634912
SHA = "9cbc59e3100d768affe4372fb0cc5cbc2ed28c3e19529171aadd254f344ccd17"
CHUNK = 64 * 1024 * 1024


def fetch(path, start):
    end = min(start + CHUNK, SIZE) - 1
    cmd = ["curl.exe", "--fail", "--location", "--silent", "--show-error", "--max-time", "180",
           "--range", f"{start}-{end}", "--max-filesize", str(end - start + 1),
           "--write-out", "%{stderr}%{http_code}", URL]
    with path.open("r+b", buffering=0) as out:
        out.seek(start)
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        written = 0
        try:
            while True:
                data = proc.stdout.read(1024 * 1024)
                if not data:
                    break
                if written + len(data) > end - start + 1:
                    raise ValueError("range exceeded")
                if out.write(data) != len(data):
                    raise OSError("short file write")
                written += len(data)
            status = proc.stderr.read().decode("utf8", errors="replace")
            code = proc.wait()
            if code or written != end - start + 1 or status.strip() != "206":
                raise ValueError(f"range {start} failed, exit {code}, bytes {written}")
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("directory", type=Path)
    p.add_argument("--download", action="store_true")
    args = p.parse_args()
    if not args.download:
        p.error("explicit --download required")
    if (args.directory / "official.gguf").exists():
        p.error("destination already exists")
    partial = args.directory / "official.gguf.partial"
    with partial.open("xb") as f:
        f.truncate(SIZE)
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda offset: fetch(partial, offset), range(0, SIZE, CHUNK)))
    digest = hashlib.sha256()
    with partial.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest() != SHA:
        raise ValueError("download SHA-256 mismatch")
    partial.rename(args.directory / "official.gguf")
    print(json.dumps({"size": SIZE, "sha256": SHA, "revision": URL.split("/resolve/")[1].split("/")[0]}))


if __name__ == "__main__":
    main()
