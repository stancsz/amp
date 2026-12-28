"""Run the installable amp creative-choice gate from the research folder."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "skills" / "amp" / "scripts"))
from taste_gate import evaluate, main


if __name__ == "__main__":
    sys.exit(main())
