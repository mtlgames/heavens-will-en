"""check_translated.py: phase 6's done-when. Exit 0 when the text lint is clean, every story chapter has a current
ok/fixed verdict, and every `text` row of the graphics survey (docs/re/graphics.tsv) is redrawn in the built image.

    python -X utf8 tools/check_translated.py

Build first (tools/build.py). Not covered: whether a redraw looks right (phase 8 judges the game's screens)."""
import csv
import io
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import build
import datfile
import movietext
import stills

ROOT = Path(__file__).resolve().parents[1]
SURVEY = ROOT / "docs/re/graphics.tsv"


def run(*args):
    done = subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT, encoding="utf-8", stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    return done.returncode, done.stdout.strip()


def wanted():
    """The keys of the survey's text rows: pictures as in gfx/images.tsv, disc/NAME, FILE@OFFSET, movie/NAME."""
    with open(SURVEY, encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
            if row["verdict"] == "text":
                for part in row["ids"].split(","):
                    lo, _, hi = part.partition("-")
                    yield from [f"{n:03d}_0" for n in range(int(lo), int(hi or lo) + 1)] if lo.isdigit() else [part]


def undrawn():
    """What the survey lists and the built image still has as in the dump."""
    names = datfile.names(build.read_file(build.ISO, build.PLAIN_PATH))
    old, new = ({n: bytes(b) for n, b in zip(names, datfile.unpack(io.BytesIO(build.read_file(iso, build.DAT_PATH)))[0])}
                for iso in (build.ISO, build.OUT))
    places = {}
    for key, name, offset, size, first in stills.gim_keys():
        places.setdefault(first, []).append((name, offset, size))
    out = []
    for key in wanted():
        if key.startswith("disc/"):
            path = stills.DISC[key[5:]]
            same = build.read_file(build.ISO, path) == build.read_file(build.OUT, path)
        elif key.startswith("movie/"):
            name = f"data/{key}.pms"
            same = old[name] == new[name] or new[name] != movietext.finished(key[6:])
        else:
            if "@" in key:
                name, offset = stills.SAVE_ICON
                spots = [(name, offset, 1024)]
            else:
                spots = places.get(key, [])
            same = not spots or any(old[n][o:o + s] == new[n][o:o + s] for n, o, s in spots)
        if same:
            out.append(key)
    return out


def main():
    with ThreadPoolExecutor(3) as pool:
        lint = pool.submit(run, "tools/batches.py", "check")
        story = pool.submit(run, "tools/storypass.py", "--check")
        left = pool.submit(undrawn).result()
        results = [lint.result(), story.result()]
    for code, said in results:
        print(said[-1500:])
    print(f"graphics: {len(list(wanted()))} pictures and movies with text, {len(left)} not redrawn {' '.join(left)}")
    return 1 if left or any(code for code, _ in results) else 0


if __name__ == "__main__":
    sys.exit(main())
