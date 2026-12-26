"""check.py: the repo's one-command check (the pre-commit hook runs it). Exit code is pytest's.

    python -X utf8 tools/check.py

Tests that need the dump or the unpacked files skip when those are absent. Later phases add the text lint here."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

if __name__ == "__main__":
    sys.exit(subprocess.call([sys.executable, "-X", "utf8", "-m", "pytest", "-q", str(ROOT / "tests")], cwd=ROOT))
