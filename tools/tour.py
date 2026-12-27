"""tour.py: the phase 8 tour: shoot every line, screen and movie text of the built game, then lay them out for review.

    python -X utf8 tools/tour.py scenes [NAME..]     every scene of tools/debug/scenes.tsv (or these)
    python -X utf8 tools/tour.py view [IDS]          every dialogue line in its balloon (or 0-20,57)
    python -X utf8 tools/tour.py movies [RUN..]      the movies where the game plays them, one shot for each text
    python -X utf8 tools/tour.py sheets              work/qa/tour/**.png: English left, the original right
    python -X utf8 tools/tour.py jp                  the same scenes and lines of the original, once (work/qa/raw/jp)

Shots go to work/qa/raw/en. A movie run starts cold and lets the game play its movies whole, in the order it plays them
(the intro from NEW GAME; each ending, its credits and the save question from the mode the last mission enters). Each
shot is compared with the English movie decoded by ffmpeg: it says which frame is on the screen, so a text is shot six
frames before it closes, and a movie that stops, skips or falls out of step fails the run. The original's side of a
movie sheet is that same frame of its movie."""
import argparse
import csv
import hashlib
import io
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools/debug")]
import build  # noqa: E402
import gametext  # noqa: E402
import movie # noqa: E402
import movietext  # noqa: E402
import stills  # noqa: E402
import warp # noqa: E402
from game import Game  # noqa: E402
from labelfont import font  # noqa: E402

RAW, TOUR = ROOT / "work/qa/raw", ROOT / "work/qa/tour"
EN, JP, REFERENCE = RAW / "en", RAW / "jp", RAW / "movies"
W, H = 480, 272
TICK = 60 / (30000 / 1001)                      # emulator frames per movie frame
RUNS = {                                        # steps to the first movie (warp.py's words), the movies, steps after
    "opening": ("wait:600 start:300 start:20", ["op"], "wait:300 shot:title"),
    "intro": ("boot circle:20", ["hw_intro"], "wait:120 shot:after wait:600 shot:game"),
    **{f"ending{n}": (f"boot mission:{mission} mode:10 wait:20", movies,
                      "wait:120 shot:after wait:300 shot:question left:40 shot:yes circle:200 shot:save left:60 "
                      "circle:400 shot:saved cross:300 shot:next wait:300 shot:next2")
       for n, mission, movies in ((1, 9, ["close01", "end"]), (2, 19, ["close02", "end"]),
                                  (3, 29, ["close03", "finalend"]))},
}


# ---- movies

def targets(name):
    """{frame: ids of the texts to read in it}: just before a box closes, where a caption is known to be up."""
    if name == "op":                            # no text but the logo at its end
        return {2000: ["logo"], 2050: ["logo_end"]}
    out = {}
    for row, box in movietext.boxes(name) if name in movietext.STORY else ():
        out.setdefault(max(box["last"] - 6, box["first"]), []).append(row["id"])
    for row in movietext.rows(name):
        if row["box"] == "caption":
            out.setdefault(int(row["at"]), []).append(row["id"])
    if name == "finalend":                      # the credits scroll 1.65 px a frame: a screen is 165 frames
        out |= {f: [f"credits{f:04d}"] for f in range(60, 1420, 130)}
    return dict(sorted(out.items()))


def thumb(picture):
    return cv2.resize(cv2.cvtColor(picture, cv2.COLOR_RGB2GRAY), (48, 27), interpolation=cv2.INTER_AREA)


def reference(name):
    """(thumbnail of every English frame, {frame: (English, Japanese)} of the targets), decoded once a build."""
    path, english = REFERENCE / f"{name}.npz", movietext.finished(name)
    wanted = list(targets(name))
    if not path.exists() or path.stat().st_mtime < (movietext.OUT / f"{name}.pms").stat().st_mtime \
            or list(np.load(path)["frames"]) != wanted:
        small, new = [], {}
        for f, picture in enumerate(movie.frames(english)):
            small.append(thumb(picture))
            if f in wanted:
                new[f] = picture
        old = {f: picture for f, picture in enumerate(movie.frames(movie.source(name))) if f in new}
        path.parent.mkdir(parents=True, exist_ok=True)
        np.savez(path, frames=wanted, small=np.stack(small), new=np.stack(list(new.values())),
                 old=np.stack([old[f] for f in new]))
    data = np.load(path)
    small = data["small"].astype(np.int16)
    return small, dict(zip(wanted, zip(data["new"], data["old"])))


def look(g):
    return np.asarray(Image.open(g.shot("now.png")).convert("RGB"))


def distance(picture, small):
    return np.abs(small - thumb(picture).astype(np.int16)).mean((1, 2))


def find_start(g, name, small):
    """The emulator frame the movie's frame 0 was shown at: two shots 12 frames apart must agree."""
    before = None
    for _ in range(150):
        g.step(12)
        error = distance(look(g), small)
        best = int(error.argmin())
        start = g.f - best * TICK
        if error[best] < 6 and (error < error[best] + 0.5).sum() < 8:
            if before is not None and abs(start - before) < 8:
                return start
            before = start
        else:
            before = None
    raise RuntimeError(f"{name} did not start")


def play(run):
    """One cold boot. Returns [(movie, frame wanted, frame on the screen, ids, error)]."""
    steps, movies, after = RUNS[run]
    out = EN / "movies"
    out.mkdir(parents=True, exist_ok=True)
    seen = []
    g = Game(warp.ROM, EN / "runs" / f"movie_{run}")
    g.scene, g.shots = run, out
    try:
        for step in steps.split():
            warp.run_step(g, step)
        for name in movies:
            small, _ = reference(name)
            start = find_start(g, name, small)
            for frame, ids in targets(name).items():
                due = round(start + (frame + 0.5) * TICK)
                if due < g.f - 4:
                    seen.append((name, frame, -1, ids, 99))
                    continue
                g.step(max(due - g.f, 0))
                picture = look(g)
                error = distance(picture, small)
                near = slice(max(frame - 30, 0), frame + 31)
                best = near.start + int(error[near].argmin())
                shown = frame if error[min(frame, len(error) - 1)] < error[best] + 1.5 else best
                start += (frame - shown) * TICK         # out of step: go on from what the screen shows
                Image.fromarray(picture).save(out / f"{run}-{name}-{frame:05d}.png")
                seen.append((name, frame, shown, ids, float(error[shown])))
            g.step(max(round(start + len(small) * TICK) - g.f, 0))
        for step in after.split():
            warp.run_step(g, step)
    finally:
        g.close()
    with (out / f"{run}.tsv").open("w", encoding="utf-8", newline="\n") as f:
        f.writelines(f"{n}\t{a}\t{b}\t{','.join(ids)}\t{e:.2f}\n" for n, a, b, ids, e in seen)
    return seen


def in_step(row):
    """Did the screen show the frame it should? row: (movie, wanted, shown, ids, error), also as text. Over a still
    or slowly scrolling picture the thumbnails tell the frame only to within a few."""
    return abs(int(row[1]) - int(row[2])) <= 8 and float(row[4]) <= 6


def movies(names):
    def one(run):
        done = subprocess.run([sys.executable, "-X", "utf8", __file__, "movies", run], cwd=ROOT, encoding="utf-8",
                              stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        print(done.stdout.strip().splitlines()[-1], flush=True)
        return done.returncode

    if len(names) != 1:
        for name in {m for run in names or RUNS for m in RUNS[run][1]}:
            reference(name)
        with ThreadPoolExecutor(5) as pool:
            return any(list(pool.map(one, names or RUNS)))
    seen = play(names[0])
    bad = [s for s in seen if not in_step(s)]
    print(f"{names[0]}: {len(seen)} shots, {len(bad)} not the frame they should be"
          + "".join(f"\n  {n} {ids} wanted {a}, on screen {b}, error {e:.1f}" for n, a, b, ids, e in bad))
    return bool(bad)


# ---- sheets

def rows():
    return [row for each in gametext.read_script().values() for row in each if row["box"] == "dialogue"]


def sheet(path, cells):
    """cells: [(caption, English picture, Japanese one or None)]: one pair a row, both twice as large."""
    path.parent.mkdir(parents=True, exist_ok=True)
    width = max(en.width for _, en, _ in cells) * 4 + 12
    out = Image.new("RGB", (width, sum(en.height * 2 + 24 for _, en, _ in cells)), (64, 0, 64))
    y = 0
    for caption, en, jp in cells:
        ImageDraw.Draw(out).text((4, y + 17), caption, fill=(255, 255, 0), font=font("sans", 16), anchor="ls")
        for x, picture in ((0, en), (width // 2 + 6, jp)):
            if picture:
                out.paste(picture.resize((picture.width * 2, picture.height * 2), Image.NEAREST), (x, y + 22))
        y += en.height * 2 + 24
    out.save(path)


def picture(path, box=None):
    if not path.exists():
        return None
    shot = Image.open(path).convert("RGB")
    return shot.crop(box) if box else shot


def pages(folder, cells, size):
    """Sheets of `size` pairs, named by their first and last cell. cells: [(name, caption, English, Japanese)]"""
    for i in range(0, len(cells), size):
        part = cells[i:i + size]
        name = part[0][0] if len(part) == 1 else f"{part[0][0]}_{part[-1][0]}"
        sheet(TOUR / folder / f"{name}.png", [cell[1:] for cell in part])
    return -(-len(cells) // size)


BALLOON = {0: (60, 84, 460, 160), 1: (40, 182, 440, 258)}       # the area of the upper and the lower balloon


def dialogue_cells():
    slot = {}
    for log in sorted((EN / "view").glob("view*.log"), key=lambda p: p.stat().st_mtime):
        for line in log.read_text(encoding="utf-8").splitlines():
            number, which, *_ = line.split("\t")
            slot[int(number)] = int(which)
    cast, out = {row[0]: row[2] for row in gametext.CAST} | {0: "Ness"}, []
    for row in sorted(rows(), key=lambda r: r["id"]):
        n = int(row["id"][1:])
        box = BALLOON[slot[n]]
        out.append((row["id"], f"{row['id']} {row['speaker']}", picture(EN / f"view/id{n:04d}.png", box),
                    jp_balloon(n)))
    return out


def jp_balloon(n):
    """The original's balloon: the side it is on can differ from the English run's."""
    path = JP / f"view/id{n:04d}.png"
    if not path.exists():
        return None
    for log in (JP / "view").glob("view*.log"):
        for line in log.read_text(encoding="utf-8").splitlines():
            number, which, *_ = line.split("\t")
            JP_SLOT.setdefault(int(number), int(which))
    return picture(path, BALLOON[JP_SLOT[n]])


JP_SLOT = {}


def disc_pictures():
    """The three pictures the PSP's own menu shows, which PPSSPP has not: taken from both images."""
    for name, path in stills.DISC.items():
        for folder, iso in ((EN, build.OUT), (JP, build.ISO)):
            shot = Image.open(io.BytesIO(build.read_file(iso, path))).convert("RGBA")
            back = Image.new("RGBA", shot.size, (40, 40, 40, 255))
            Image.alpha_composite(back, shot).convert("RGB").save(folder / f"xmb-{Path(name).stem}.png")
        yield f"xmb-{Path(name).stem}"


def scene_cells():
    out = [(name, name, picture(EN / f"{name}.png"), picture(JP / f"{name}.png")) for name in disc_pictures()]
    for name in warp.scenes():
        shots = sorted(EN.glob(f"{name}-*.png")) + [EN / f"{name}.png"]
        out += [(p.stem, p.stem, picture(p), picture(JP / p.name)) for p in shots if p.exists()]
    return out


def movie_cells():
    out, after = [], []
    for run, (_, names, steps) in RUNS.items():
        with (EN / f"movies/{run}.tsv").open(encoding="utf-8") as f:
            shots = [r for r in csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE)]
        for name in names:
            _, pictures = reference(name)
            for _, frame, _, ids, _ in (s for s in shots if s[0] == name):
                shot = picture(EN / f"movies/{run}-{name}-{int(frame):05d}.png")
                if shot:
                    out.append((f"{run}-{name}-{int(frame):05d}", f"{name} {ids}", shot,
                                Image.fromarray(pictures[int(frame)][1])))
        after += [(f"{run}-{s[5:]}", f"{run}: {s[5:]}", picture(EN / f"movies/{run}-{s[5:]}.png"), None)
                  for s in steps.split() if s.startswith("shot:")]
    return out, after


def sheets():
    for old in TOUR.rglob("*.png"):
        old.unlink()
    story, after = movie_cells()
    counts = {"dialogue": pages("dialogue", dialogue_cells(), 10), "screens": pages("screens", scene_cells(), 3),
              "movies": pages("movies", story, 3), "flow": pages("flow", after, 3)}
    print("sheets:", ", ".join(f"{n} {name}" for name, n in counts.items()))


# ---- runs

def call(*args):
    return subprocess.call([sys.executable, "-X", "utf8", warp.__file__, *map(str, args)], cwd=ROOT,
                           stdin=subprocess.DEVNULL)


def digest():
    with warp.ROM.open("rb") as f:
        return hashlib.file_digest(f, "sha1").hexdigest()


def stamp(what, code):
    """After a whole part of the tour went well, note which build it was."""
    if not code:
        (EN / f"{what}.build").write_text(digest(), encoding="ascii")
    return code


def stale():
    """The parts of the tour that were not shot whole on the current build."""
    now = digest()
    return [what for what in ("scenes", "view", "movies")
            if not (EN / f"{what}.build").exists() or (EN / f"{what}.build").read_text(encoding="ascii") != now]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("scenes", "view", "movies", "sheets", "jp"))
    ap.add_argument("names", nargs="*")
    ap.add_argument("--jobs", type=int, default=8)
    a = ap.parse_args()
    if a.what == "scenes":
        if a.names:
            sys.exit(call(*a.names, "--out", EN))
        for old in EN.glob("*.png"):            # a scene may have lost a step since the last tour
            old.unlink()
        sys.exit(stamp("scenes", call("regen", "--jobs", a.jobs, "--out", EN)))
    if a.what == "view":
        if a.names:
            sys.exit(call("view", *a.names, "--out", EN))
        sys.exit(stamp("view", call("view", "all", "--jobs", a.jobs, "--out", EN)))
    if a.what == "jp":
        side = ("--rom", warp.ORIGINAL, "--out", JP, "--jobs", a.jobs)
        sys.exit(call("view", "all", *side) | call("regen", *side))
    if a.what == "movies":
        sys.exit(movies(a.names) if a.names else stamp("movies", movies(a.names)))
    if old := stale():
        sys.exit(f"shoot these again first, they show another build: {', '.join(old)}")
    sheets()


if __name__ == "__main__":
    main()
