"""Run the complete offline suite from a checkout with vendored Rust sources."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
ENV = {key: value for key, value in os.environ.items()
       if not key.upper().startswith(("AMP_", "BABY_ASTRA_", "BABYASTRA_", "OPENAI_", "CODEX_",
                                      "PYTHONOPTIMIZE", "RUST_TEST_"))}
ENV.update(PYTHONUTF8="1", CARGO_NET_OFFLINE="true")
LOCKED = ["--locked", "--offline"]


def run(*args, capture=False):
    print("+", *args, flush=True)
    return subprocess.run(args, cwd=ROOT, env=ENV, check=True, text=True,
                          encoding="utf-8", stdout=subprocess.PIPE if capture else None).stdout


def tested(output):
    return any(int(n) for n in re.findall(r"^test result: ok\. (\d+) passed", output, re.M))


def main():
    run("cargo", "fmt", "--check")
    graph = json.loads(run("cargo", "metadata", *LOCKED, "--format-version", "1", capture=True))
    if any("sqlite" in pkg["name"] for pkg in graph["packages"]):
        raise SystemExit("Unexpected SQLite dependency")
    run("cargo", "clippy", *LOCKED, "--all-targets", "--", "-D", "warnings")
    run("cargo", "build", *LOCKED)
    ENV["AMP_BIN"] = str(Path(graph["target_directory"]) / "debug" /
                         ("amp.exe" if os.name == "nt" else "amp"))
    try:
        output = run("cargo", "test", *LOCKED, "--all-targets", capture=True)
    except subprocess.CalledProcessError as failure:
        print(failure.stdout)
        raise
    print(output)
    if tested("test result: ok. 0 passed; 0 failed; 15 filtered out") or not tested(output):
        raise SystemExit("Rust verification did not run any passing tests")
    for suite in ("contracts", "review", "solo", "install"):
        flags = {"contracts": ["--schemas"], "solo": ["--bin", ENV["AMP_BIN"]]}.get(suite, [])
        run(sys.executable, "-B", f"tests/{suite}.py", *flags)
    print("Offline checks passed.")


if __name__ == "__main__":
    main()
