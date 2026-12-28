"""Resolve public image metadata without pulling or running containers."""
import argparse
import json
from pathlib import Path
import subprocess


def resolve(case):
    tag = "swebench/sweb.eval.x86_64." + case.replace("__", "_1776_") + ":latest"
    p = subprocess.run(["docker", "manifest", "inspect", "--verbose", tag],
                       capture_output=True, text=True, check=True, timeout=90)
    data = json.loads(p.stdout)
    items = data if isinstance(data, list) else [data]
    matches = [x for x in items if x.get("Descriptor", {}).get("platform", {}).get("architecture") == "amd64"
               and x["Descriptor"]["platform"].get("os") == "linux"]
    if len(matches) != 1:
        raise ValueError("expected one linux/amd64 manifest: " + case)
    item = matches[0]
    layers = {x["digest"]: x["size"] for x in item["OCIManifest"]["layers"]}
    return {"image": tag.removesuffix(":latest") + "@" + item["Descriptor"]["digest"],
            "layers": layers}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("selection", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    ids = json.loads(args.selection.read_text(encoding="utf8"))["ids"]
    images = {}
    for case in ids:
        images[case] = resolve(case)
        print("Resolved", len(images), "/", len(ids), flush=True)
    unique = {k: v for image in images.values() for k, v in image["layers"].items()}
    with args.output.open("x", encoding="utf8") as f:
        json.dump({"images": images, "unique_compressed_bytes": sum(unique.values())}, f, indent=2)
    print("Unique compressed bytes", sum(unique.values()))


if __name__ == "__main__":
    main()
