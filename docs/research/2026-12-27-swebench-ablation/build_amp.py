"""Build an isolated experimental AMP copy using the historical scoped patch.

No changes to the checkout, host controls, credentials or global installation.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[3]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("destination", type=Path)
    args = p.parse_args()
    dest = args.destination.resolve()
    dest.mkdir(exist_ok=False, parents=True)
    for name in ("Cargo.toml", "Cargo.lock"):
        shutil.copy2(ROOT / name, dest / name)
    for name in ("src", "profiles", "schemas"):
        shutil.copytree(ROOT / name, dest / name)
    def change(name, old, new):
        path = dest / name
        content = path.read_text(encoding="utf8")
        if old not in content:
            raise ValueError("patch target missing: " + name)
        path.write_text(content.replace(old, new), encoding="utf8")
    change("src/config.rs", '"nemotron-3.5-bolt:e4b"', '"nemotron-3.5-bolt:e4b" | "dory2:bf16"')
    change("src/ollama.rs", "127.0.0.1:11434/api/chat", "127.0.0.1:11435/api/chat")
    change("src/ollama.rs", '"gemma4:e4b" | "nemotron-3.5-bolt:e4b")',
           '"gemma4:e4b" | "nemotron-3.5-bolt:e4b" | "dory2:bf16")')
    files = {str(p.relative_to(dest)): hashlib.sha256(p.read_bytes()).hexdigest()
             for p in dest.rglob("*") if p.is_file()}
    (dest / "source-manifest.json").write_text(json.dumps(files, indent=2), encoding="utf8")
    subprocess.run(["cargo", "+1.95-x86_64-pc-windows-msvc", "build", "--offline", "--locked",
                    "--features", "ollama"], cwd=dest, check=True)
    exe = dest / "target/debug/amp.exe"
    print("Built", exe, "SHA256", hashlib.sha256(exe.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
