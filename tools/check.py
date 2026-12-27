"""check.py: the repo's one-command check (the pre-commit hook runs it): the tests, and every English string against its
box in pixels. Exit code 0 only when all pass.

    python -X utf8 tools/check.py

Tests that need the dump or the unpacked files skip when those are absent. Later phases add the text lint here."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

if __name__ == "__main__":
    import check_boxes
    errors = [e for row in check_boxes.text_rows() for e in check_boxes.fit_errors(row)]
    print("\n".join(errors + [f"fit: {len(errors)} English strings do not fit"]), flush=True)
    # one pytest per file, side by side: they share no output files
    files = sorted((ROOT / "tests").glob("test_*.py"))
    runs = [subprocess.Popen([sys.executable, "-X", "utf8", "-m", "pytest", "-q", str(f)], cwd=ROOT, text=True,
                             encoding="utf-8", stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT) for f in files]
    failed = bool(errors) or not files
    for f, run in zip(files, runs):
        said = run.communicate()[0].strip()
        print(f"{f.name}: {said if run.returncode else said.splitlines()[-1]}")
        failed |= run.returncode != 0
    sys.exit(failed)
