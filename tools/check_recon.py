"""check_recon.py: phase 1's done-when. Exit 0 when the facts in docs/re/ hold on the dump and the graphics survey
(docs/re/graphics.tsv) gives a verdict for every unique GIM and every movie.

    python -X utf8 tools/check_recon.py

Needs work/iso, work/dat and work/gim (AGENTS.md "Unpack", then `gim.py scan work/dat --out work/gim`)."""
import csv
import subprocess
import sys
from pathlib import Path

import datfile

ROOT = Path(__file__).resolve().parents[1]
SURVEY = ROOT / "docs/re/graphics.tsv"
INDEX = ROOT / "work/gim/index.tsv"
VERDICTS = {"text", "font", "none"}


def read_tsv(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


def survey_errors(rows, keys, movies):
    """Exact keys beat file-index ranges; every GIM and movie needs a verdict and every row must match something."""
    exact, ranges, errors = {}, [], []
    for n, row in enumerate(rows):
        if row["verdict"] not in VERDICTS or not row["what"]:
            errors.append(f"bad row: {row}")
        for part in row["ids"].split(","):
            if "_" in part or "/" in part:
                if part in exact:
                    errors.append(f"listed twice: {part}")
                exact[part] = n
            else:
                lo, _, hi = part.partition("-")
                ranges.append((int(lo), int(hi or lo), n))
    used = set()
    for key in keys:
        if key in exact:
            used.add(exact[key])
            continue
        index = int(key.split("_")[0])
        hits = [n for lo, hi, n in ranges if lo <= index <= hi]
        if len(hits) != 1:
            errors.append(f"{key}: {len(hits)} survey rows")
        used.update(hits)
    for movie in movies:
        if movie not in exact:
            errors.append(f"{movie}: no survey row")
        else:
            used.add(exact[movie])
    for key, n in exact.items():
        if key[0].isdigit() and key not in keys:
            errors.append(f"{key}: no such unique GIM")
    for n, row in enumerate(rows):
        if n not in used and not row["ids"].startswith(("disc/", "cmn/")):
            errors.append(f"row matches nothing: {row['ids']}")
    return errors


def main():
    if not INDEX.exists() or not datfile.DAT.exists():
        sys.exit("unpack first: see this file's docstring")
    keys = {r["key"] for r in read_tsv(INDEX) if r["key"] == r["copy_of"]}
    movies = [f"movie/{Path(n).stem}" for n in datfile.names(datfile.ELF.read_bytes()) if n.endswith(".pms")]
    rows = read_tsv(SURVEY)
    errors = survey_errors(rows, keys, movies)
    for e in errors:
        print(e)
    print(f"survey: {len(keys)} GIMs, {len(movies)} movies, {len(errors)} errors")
    tests = subprocess.call([sys.executable, "-X", "utf8", "-m", "pytest", "-q", "-rs", str(ROOT / "tests")], cwd=ROOT)
    sys.exit(1 if errors or tests else 0)


if __name__ == "__main__":
    main()
