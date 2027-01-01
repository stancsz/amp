"""Run local checks from a Windows or Linux checkout."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
OFFLINE = """
cargo fmt --check
cargo clippy --locked --offline --all-targets -- -D warnings
cargo test --locked --offline
python tests/contracts.py
python -B tests/consultation_archive.py
python tests/starters.py
python tests/evaluation.py
python -B tests/m7a.py
python -B tests/continuity.py
python -B tests/evidence.py
python -B tests/review.py
python -I -B tests/install.py
python -B tests/install_hook_feature.py
python -B tests/thread_guard.py
python -I -B tests/install_stop.py
python -I -B tests/range_stop.py
python -B tests/skill_guides.py
python -B tests/cost_setup.py
python -B tests/delivery_evidence.py
python -B tests/verification_loop.py
python -B tests/product_quality.py
python -B tests/checkpoints.py
python -B tests/quality.py
python -B tests/checkpoint_integration.py
python -B experiments/boundary/test_study.py
python -B experiments/boundary/test_harness.py
python -B tests/watch.py
cargo build --offline --locked --example swarm_sim_state
python -B tests/swarm_simulator.py
python -B tests/test_codex_setup.py
python -B tests/test_provider_setup.py
python -B tests/test_semantic_setup.py
python -B tests/rule_matrix.py
python -B skills/amp/scripts/test_review.py
cargo clippy --locked --offline --all-targets --all-features -- -D warnings
cargo test --locked --offline --all-features
python -I -B tests/starters.py
python -X utf8 tests/replay.py
cargo build --offline --locked --features codex,openrouter
python -B tests/tiers.py target/debug/amp codex,openrouter
python -B tests/tiers.py target/debug/amp
cargo build --offline --locked --features codex,openrouter,openai-api
python -B tests/tiers.py target/debug/amp codex,openrouter,openai-api
python -B tests/tiers.py target/debug/amp --context-only
python -B tests/ci_modes.py
python -B tests/archive.py
""".strip().splitlines()


FAST = ["python -B tests/skill_guides.py", "python -B tests/cost_setup.py", "python -B tests/ci_modes.py"]


def commands_for(fast=False, schemas=False):
    if fast and schemas:
        raise ValueError("Choose fast or schemas")
    if schemas:
        return ["python tests/contracts.py --schemas"]
    return FAST if fast else OFFLINE


def run(*args):
    print("+", *args, flush=True)
    result = subprocess.run(args, cwd=ROOT)
    if result.returncode:
        sys.exit(result.returncode)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--schemas", action="store_true", help="Run only the schema consumer job")
    modes.add_argument("--fast", action="store_true", help="Run focused Python checks")
    args = parser.parse_args()
    commands = commands_for(args.fast, args.schemas)
    inputs = ["Cargo.toml", "Cargo.lock", *[word for cmd in commands
                                         for word in cmd.split() if word.endswith(".py")]]
    for name in inputs:
        if not (ROOT / name).is_file():
            sys.exit(f"Missing CI input: {name}")

    with tempfile.TemporaryDirectory() as temp:
        os.environ.update(CI="true", CARGO_NET_OFFLINE="true", CARGO_HOME=str(Path(temp) / "cargo"))
        if args.schemas:
            env = Path(temp) / "validator"
            run(sys.executable, "-m", "venv", env)
            python = env / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
            run(python, "-m", "pip", "install", "jsonschema==4.25.1")
            run("cargo", "build", "--locked", "--offline")
            run(python, "tests/contracts.py", "--schemas")
            return

        for command in commands:
            program, *flags = command.split()
            run(sys.executable if program == "python" else program, *flags)


if __name__ == "__main__":
    main()
