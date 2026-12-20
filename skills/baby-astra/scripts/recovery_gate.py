"""Run a narrow preflight before a broad command, without invoking a shell."""
import argparse
import json
import subprocess
import sys


def command(value):
    if not isinstance(value, list) or not value or not all(
        isinstance(arg, str) and arg for arg in value
    ):
        raise ValueError("each command must be a nonempty array of nonempty strings")
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timeout", type=float, default=60,
                        help="per-command timeout in seconds")
    args = parser.parse_args()
    if not 0 < args.timeout < float("inf"):
        parser.error("--timeout must be positive and finite")
    try:
        packet = json.load(sys.stdin)
        if not isinstance(packet, dict) or set(packet) != {"preflight", "broad"}:
            raise ValueError("expected exactly preflight and broad")
        preflight = command(packet["preflight"])
        broad = command(packet["broad"])
        if preflight == broad:
            raise ValueError("preflight and broad must be different commands")
    except (ValueError, TypeError) as error:
        parser.error(str(error))

    for stage, argv in (("preflight", preflight), ("broad", broad)):
        print(f"recovery gate: {stage}", file=sys.stderr, flush=True)
        try:
            result = subprocess.run(argv, timeout=args.timeout, shell=False)
        except subprocess.TimeoutExpired:
            print(f"recovery gate: {stage} timed out", file=sys.stderr)
            return 124
        except OSError as error:
            print(f"recovery gate: {stage} could not start: {error}", file=sys.stderr)
            return 126
        if result.returncode:
            return result.returncode
    return 0


if __name__ == "__main__":
    sys.exit(main())
