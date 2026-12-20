"""Compatibility adapter for amp guard. Requires v0.2 on PATH."""
import argparse
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timeout", default="60")
    args = parser.parse_args()
    try:
        return subprocess.call(["amp", "guard", "--request", "-", "--timeout", args.timeout])
    except OSError as error:
        print(f"Cannot launch amp v0.2 guard: {error}", file=sys.stderr)
        return 126


if __name__ == "__main__":
    sys.exit(main())
