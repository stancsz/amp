"""Pull only the frozen public image digests. Never starts a container."""
import argparse
import json
from pathlib import Path
import subprocess


def main():
    p = argparse.ArgumentParser()
    p.add_argument("images", type=Path)
    p.add_argument("log", type=Path)
    p.add_argument("--execute", action="store_true")
    args = p.parse_args()
    if not args.execute:
        p.error("explicit --execute required")
    images = json.loads(args.images.read_text(encoding="utf8"))["images"]
    with args.log.open("x", encoding="utf8") as log:
        for case, record in images.items():
            image = record["image"]
            if not image.startswith("swebench/sweb.eval.x86_64.") or "@sha256:" not in image:
                raise ValueError("invalid image")
            result = subprocess.run(["docker", "pull", "--platform", "linux/amd64", image],
                                    capture_output=True, text=True)
            log.write(json.dumps({"case": case, "image": image, "exit": result.returncode}) + "\n")
            log.flush()
            if result.returncode:
                raise RuntimeError("docker pull failed for " + case + ": " + result.stderr[-1000:])
            print("Pulled", case, flush=True)


if __name__ == "__main__":
    main()
