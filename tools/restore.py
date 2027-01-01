"""Restore this AMP backup without requiring the original checkout."""
import argparse
from pathlib import Path
from installer import restore

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--home", type=Path, default=Path(__file__).resolve().parents[2])
    args = parser.parse_args()
    try:
        restore(args.home, Path(__file__).resolve().parent)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Restore failed: {error}\n")
