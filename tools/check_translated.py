"""check_translated.py: phase 6's done-when. Exit 0 when the text lint is clean, every story chapter has a current
ok/fixed verdict, and everything the graphics survey (docs/re/graphics.tsv) calls `text` is English in the built image.

    python -X utf8 tools/check_translated.py

A picture passes label by label, in every copy: each label the survey lists is in gfx/labels.tsv, its area in the build
is the current redraw's and no longer the original's (a removed label too), and nothing outside the labels changed.
A movie passes when it is the current English one. Build first (tools/build.py). Not covered: whether a redraw looks
right (phase 8 judges the game's screens)."""
import csv
import io
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

import build
import datfile
import movietext
import stills

ROOT = Path(__file__).resolve().parents[1]
SURVEY = ROOT / "docs/re/graphics.tsv"
SAVE_ICON = "cmn/ss_game_save.pak@40000"                    # its key in the survey and gfx/labels.tsv


def run(*args):
    done = subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT, encoding="utf-8", stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    return done.returncode, done.stdout.strip()


def wanted():
    """{key: names of its labels} of the survey's text rows: pictures as in gfx/images.tsv, disc/NAME, FILE@OFFSET,
    movie/NAME. The survey's `labels` column: g ids and ranges, `names` (stills.regions), or `movie`."""
    out = {}
    with open(SURVEY, encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
            if row["verdict"] != "text":
                continue
            labels = []
            for part in row["labels"].split(","):
                lo, _, hi = part.partition("-")
                labels += [f"g{n:04d}" for n in range(int(lo[1:]), int((hi or lo)[1:]) + 1)] if lo[1:].isdigit() else [part]
            for part in row["ids"].split(","):
                lo, _, hi = part.partition("-")
                for key in [f"{n:03d}_0" for n in range(int(lo), int(hi or lo) + 1)] if lo.isdigit() else [part]:
                    out[key] = labels
    return out


def unlisted(key, expected):
    """Labels the survey found in a picture that nothing redraws, and redraws the survey does not know."""
    have = {"names" if name.startswith("name ") else name for name, _ in stills.regions(key)}
    return [f"{label} not in gfx/labels.tsv" for label in expected if label not in have] + \
        [f"{label} not in the survey" for label in sorted(have - set(expected))]


def faults(regions, old, want, new):
    """What is wrong with one copy of a picture: old the original, want the current redraw, new the build's (RGBA)."""
    old, want, new = (np.where(a[..., 3:] == 0, 0, a) for a in map(np.asarray, (old, want, new)))  # clear: no colour
    if old.shape != new.shape:
        return ["another size"]
    out, rest = [], (old != new).any(2)
    for name, (x, y, w, h) in regions:
        area = slice(max(y, 0), y + h), slice(max(x, 0), x + w)
        if (new[area] == old[area]).all():
            out.append(f"{name} as in the original")
        elif (new[area] != want[area]).any():
            out.append(f"{name} not the current redraw")
        rest[area] = False
    return out + [f"{rest.sum()} pixels changed outside the labels"] * bool(rest.any())


def png(data):
    return Image.open(io.BytesIO(data)).convert("RGBA")


def look(key, was, built):
    """The faults of one picture's copies. was: the original GIM, built: {where a copy is: its bytes in the build}."""
    old = stills.picture(was)
    want = stills.picture(stills.encoded(was, stills.redraw(key, old.copy())))
    found = {data: faults(stills.regions(key), old, want, stills.picture(data)) for data in set(built.values())}
    return [f"{key} ({where}): {fault}" for where, data in built.items() for fault in found[data]]


def look_at_pngs(old, new):
    """The same for the disc's PNGs and the save icon. old, new: {path: bytes} of data.dat's files."""
    drawn = stills.disc_files(lambda path: build.read_file(build.ISO, path))
    pngs = [(f"disc/{name}", build.read_file(build.ISO, path), drawn[path], build.read_file(build.OUT, path))
            for name, path in stills.DISC.items()]
    name, offset = stills.SAVE_ICON
    pngs.append((SAVE_ICON, old[name][offset:], drawn[stills.DISC["ICON0.PNG"]], new[name][offset:]))
    return {key: [f"{key}: {fault}" for fault in faults(stills.regions(key), *map(png, each))] for key, *each in pngs}


def undrawn():
    """(number of copies and movies looked at, what is not English in the built image)."""
    names = datfile.names(build.read_file(build.ISO, build.PLAIN_PATH))
    old, new = ({n: bytes(b) for n, b in zip(names, datfile.unpack(io.BytesIO(build.read_file(iso, build.DAT_PATH)))[0])}
                for iso in (build.ISO, build.OUT))
    originals, built = {}, {}
    for _, name, offset, size, key in stills.gim_keys():
        was = old[name][offset:offset + size]
        if was != originals.setdefault(key, was):
            raise ValueError(f"{name}@{offset:X} is no copy of {key}: rerun tools/stills.py --index")
        built.setdefault(key, {})[f"{name}@{offset:X}"] = new[name][offset:offset + size]
    with ProcessPoolExecutor(6) as pool:
        out = [fault for found in pool.map(look, originals, originals.values(), built.values()) for fault in found]
    pngs = look_at_pngs(old, new)
    out += [fault for found in pngs.values() for fault in found]
    survey, seen = wanted(), originals.keys() | pngs.keys()
    count = sum(map(len, built.values())) + len(pngs)
    for key, labels in survey.items():
        if labels == ["movie"]:
            count += 1
            name = f"data/{key}.pms"
            if old[name] == new[name] or new[name] != movietext.finished(key.removeprefix("movie/")):
                out.append(f"{key}: not the current English movie")
        else:
            out += [f"{key}: {fault}" for fault in unlisted(key, labels)]
            if key not in seen:
                out.append(f"{key}: no copy in gfx/images.tsv")
    return count, out


def main():
    with ThreadPoolExecutor(3) as pool:
        lint = pool.submit(run, "tools/batches.py", "check")
        story = pool.submit(run, "tools/storypass.py", "--check")
        count, left = pool.submit(undrawn).result()
        results = [lint.result(), story.result()]
    for code, said in results:
        print(said[-1500:])
    print(f"graphics: {count} copies of pictures and movies with text, {len(left)} faults")
    print("\n".join(left[:50]))
    return 1 if left or any(code for code, _ in results) else 0


if __name__ == "__main__":
    sys.exit(main())
