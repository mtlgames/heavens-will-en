"""movietext.py: put the English of gfx/movie/NAME.tsv into the story movies.

    python -X utf8 tools/movietext.py fit                  # does every line fit its box? (no movie is decoded)
    python -X utf8 tools/movietext.py make [NAME..]        # write work/mov/en/NAME.pms (all, or these) and check it
    python -X utf8 tools/movietext.py sheet [NAME..]       # work/mov/en/NAME_NN.png: each line, Japanese and English

Boxes (box `movie`): the scan (tools/moviescan.py) gives each box's place and first frame. A box opens empty in one
frame, then its line is typed; so the brightest value of each pixel is the empty box, the frame divided by it shows the
ink, and the ink is taken off where it is and the English typed at the same pace. Captions: white brush letters over
the picture; `at` is a frame where one is fully shown. finalend's credits scroll: see tools/credits.py."""
import csv
import hashlib
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

import movie
import moviescan
from labelfont import FOLDER, font

ROOT = Path(__file__).resolve().parents[1]
TEXT, OUT = ROOT / "gfx/movie", ROOT / "work/mov/en"
STORY = ("hw_intro", "close03", "close02", "close01")
ALL = (*STORY, "finalend", "end", "op")
SKIN = 3                                        # a box's dark frame, not touched
INK = 24                                        # grey of the letters in a box
# a box whose edge runs into the torn white border, or into light art: its real place
PLACES = {"hw_intro": {"h005": (152, 31, 316, 34)},
          "close01": {"a006": (21, 227, 446, 34), "a015": (14, 229, 418, 34)}}
CAPTION_FONT = ("serif", 16)
BAND = (200, 266)                               # rows the captions are in
AHEAD = 420                                     # longest a box stays after its track ended (another box covers it)
BEFORE = 12                                     # frames before a track's first one in which its box may be open already
READ = 30                                       # the English is all there this many frames before the box closes


@cache
def rows(name):
    with open(TEXT / f"{name}.tsv", encoding="utf-8", newline="") as f:
        out = list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
    for row in out:
        row["lines"] = row["en"].replace("\\n", "\n").split("\n")
    return out


def boxes(name):
    """[(row, scanned box)] in order of appearance."""
    found, wanted = moviescan.merged(name), [r for r in rows(name) if r["box"] == "movie"]
    if len(found) != len(wanted):
        raise ValueError(f"{name}: {len(found)} boxes found, {len(wanted)} rows")
    out = []
    for row, box in zip(wanted, found):
        x, y, w, h = PLACES.get(name, {}).get(row["id"], box["box"])
        out.append((row, dict(box, box=(max(x, 0), y, min(w, movie.W - x), h))))
    return out


def split(text, face, width):
    """The text in two lines, as even as possible, or None."""
    words, best = text.split(" "), None
    for i in range(1, len(words)):
        pair = " ".join(words[:i]), " ".join(words[i:])
        widest = max(face.getlength(p) for p in pair)
        if widest <= width and (best is None or widest < best[0]):
            best = widest, pair
    return best and list(best[1])


def set_box(text, w, h):
    """(lines, font, baselines) of a box line in a box of w x h, or None if it does not fit."""
    room = w - 2 * SKIN - 10
    for name, size in (("sans", 14), ("sans", 13)):
        if font(name, size).getlength(text) <= room:
            return [text], font(name, size), [h // 2 + 5]
    for name, size in (("sans", 12), ("condensed", 12)):
        if lines := split(text, font(name, size), room):
            return lines, font(name, size), [h // 2 - 2, h // 2 + 11]
    return None


def typed(size, x, lines, face, baselines, share):
    """Coverage 0..1 of the first `share` of the letters."""
    layer = Image.new("L", size, 0)
    left = round(share * sum(map(len, lines)))
    for line, base in zip(lines, baselines):
        if left > 0:
            ImageDraw.Draw(layer).text((x, base), line[:left], fill=255, font=face, anchor="ls")
        left -= len(line)
    return np.asarray(layer, np.float32) / 255


class Box:
    """One box line: what its empty box looks like, and the painter of a frame of it."""

    def __init__(self, row, scanned):
        self.row, self.first, self.last = row, scanned["first"], scanned["last"]
        x, y, w, h = self.rect = scanned["box"]
        self.inside = slice(y + SKIN, y + h - SKIN), slice(x + SKIN, x + w - SKIN)
        self.empty = None
        self.typed = {}                         # frame -> how much of the line is typed, 0..1
        self.early = 0                          # before this frame the line shows even where the Japanese does not
        self.previous, self.over = None, False
        fitted = set_box(row["en"], w, h)
        if not fitted:
            raise ValueError(f"{row['id']}: does not fit {w}x{h}: {row['en']!r}")
        self.lines, self.face, self.bases = fitted[0], fitted[1], [b - SKIN for b in fitted[2]]

    def learn(self, f, picture):
        if self.first <= f <= self.last:
            area = picture[self.inside]
            self.empty = area.copy() if self.empty is None else np.maximum(self.empty, area)

    def ready(self):
        """After learning: the empty box, without letters that were there from the first frame and without the coding
        noise that a maximum collects."""
        filled = cv2.morphologyEx(self.empty, cv2.MORPH_CLOSE, np.ones((21, 21), np.uint8))
        letters = (self.empty.mean(2) < 0.8 * filled.mean(2)).astype(np.uint8)
        if letters.any():
            self.empty = cv2.inpaint(self.empty, cv2.dilate(letters, np.ones((5, 5), np.uint8)), 3, cv2.INPAINT_TELEA)
        self.empty = cv2.GaussianBlur(self.empty, (0, 0), 1.2).astype(np.float32).clip(40)

    def pace(self, reached):
        """How much of the line is typed at each frame it is on screen: with the Japanese, but whole READ frames before
        the box goes. If the Japanese starts too late for that, the line is there from the box's first frame."""
        frames, farthest, far = sorted(reached), 0, {}
        for f in frames:
            if reached[f] <= farthest + 40 or f < self.last - 6:       # else a flash when the next box opens
                farthest = max(farthest, reached[f])
            far[f] = farthest
        started = next((f for f in frames if far[f]), None)
        if started is None:
            return {}
        if self.last - READ < started:
            self.early = self.last + 1          # not `started`: noise in an empty box can pass for its first letter
            return dict.fromkeys(frames, 1)
        whole = min(next(f for f in frames if far[f] == farthest), self.last - READ)
        end = max(v for f, v in far.items() if f <= whole)
        return {f: min(v / end, 1) for f, v in far.items() if v}

    def opened(self, area):
        """Is the box there, before its track starts?"""
        return np.median(np.abs(area.astype(np.float32) - self.empty)) < 14

    def ink(self, area):
        """(light of the frame against the empty box, 0..1 ink)"""
        ratio = (area.astype(np.float32) / self.empty).mean(2)
        clear = (ratio > 0.86 * np.percentile(ratio, 90)).astype(np.float32)
        total = cv2.GaussianBlur(clear, (0, 0), 9) + 1e-3
        light = (cv2.GaussianBlur(ratio * clear, (0, 0), 9) / total).clip(0.01)
        return light, (1 - ratio / light).clip(0, 1)

    def alive(self, area, seen):
        """Is this frame still showing the box? seen: pixels no later box covers."""
        grey = area.mean(2)
        if self.previous is None:
            same = True
        elif seen.mean() < 0.12:
            return False
        else:
            a, b = grey[seen], self.previous[seen]
            a, b = a - a.mean(), b - b.mean()
            same = (a * b).sum() > 0.8 * np.sqrt((a * a).sum() * (b * b).sum() + 1)
        if same:
            self.previous = grey
        return same


def reach(ink, seen):
    """Right edge (px) of the ink."""
    columns = np.nonzero(((ink > 0.45) & seen).sum(0) >= 1)[0]
    return int(columns[-1]) + 1 if len(columns) else 0


class Caption:
    """A line of white brush letters over the picture, or dark-edged ones on a white screen."""

    def __init__(self, row, band=BAND, plain=False):
        self.row, self.at, self.band, self.plain = row, int(row["at"]), band, plain     # plain: company credits
        self.strength = {}


def series(frames, mask, ring, white):
    """How strongly the letters show in each frame: letters against the pixels round them."""
    letters, ground = frames[:, mask].mean(1), frames[:, ring].mean(1)
    return ground - letters if white else letters - ground


def study(cap, frames, start):
    """Find a caption's letters, its frames and its strength. frames: darkest channel of BAND for start.."""
    i = cap.at - start
    cap.white = np.median(frames[i]) > 200
    wide = np.ones((9, 9), np.uint8)
    a, b = i, i + 1
    for reach, share in ((500, 10), (160, 25), (160, 25)):      # letters -> frames they show in -> cleaner letters
        shown = frames[a:b]
        if cap.white:
            mask = frames[i] < 200
            near = mask
        else:
            lowest = np.percentile(shown, 8, axis=0)
            far = np.concatenate([frames[max(0, a - reach):max(0, a - 6)], frames[b + 6:b + reach]])
            mask = (lowest > 125) & (np.percentile(far, share, axis=0) < 120)
            near = mask
        mask = mask.copy()
        mask[:, :18] = mask[:, 456:] = False
        _, labels, stats, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8))
        streak = (stats[:, cv2.CC_STAT_WIDTH] > 45) & (stats[:, cv2.CC_STAT_HEIGHT] < 9)       # of light, no letter
        mask &= ~streak[labels]
        near = near.astype(np.uint8)
        ring = (cv2.dilate(near, wide) > 0) & ~(cv2.dilate(near, np.ones((3, 3), np.uint8)) > 0)
        level = series(frames, mask, ring, cap.white)
        full = np.median(level[a:b])
        a = b = i
        while a > 0 and level[a - 1] > 0.45 * full:
            a -= 1
        while b < len(level) - 1 and level[b] > 0.45 * full:
            b += 1
    while a > 0 and 0.05 * full < level[a - 1] < level[a]:                      # a fade goes on below that
        a -= 1
    while b < len(level) - 1 and 0.05 * full < level[b] < level[b - 1]:
        b += 1
    if cap.white:                               # wiped in: at first only a few of its letters show
        def shows(n):
            return np.median(frames[n]) > 200 and frames[n][mask].min() < 240
        while a > 0 and shows(a - 1):
            a -= 1
        while b < len(level) - 1 and shows(b):
            b += 1
    cap.mask, cap.first, cap.last = mask, start + a, start + b - 1
    cap.strength = {start + n: float(min(level[n] / full, 1)) for n in range(a, b)}
    if cap.white:                               # wiped in from the left, faded out
        cap.reach, columns = {}, np.nonzero(mask.any(0))[0]
        for n in range(a, b):
            dark = np.nonzero((frames[n] < 215).any(0) & mask.any(0))[0]
            cap.reach[start + n] = (dark[-1] - columns[0] + 1) / (columns[-1] - columns[0] + 1) if len(dark) else 0
            cap.strength[start + n] = float(((255 - frames[n].min()) / 255).clip(0, 1))
    ys = np.nonzero(mask.sum(1) > 0.25 * mask.sum(1).max())[0]
    cap.rows = ys[0] + cap.band[0], ys[-1] + cap.band[0]


def caption_layers(cap):
    """(letters, dark edge), 0..1, whole frame."""
    face, lines = font(*(("sans", 14) if cap.plain else CAPTION_FONT)), cap.row["lines"]
    if len(lines) == 1 and face.getlength(lines[0]) > 440:
        lines = split(lines[0], face, 440)
    if not lines or max(face.getlength(line) for line in lines) > 446:
        raise ValueError(f"{cap.row['id']}: too wide")
    letters = Image.new("L", (movie.W, movie.H), 0)
    middle = sum(cap.rows) / 2 if cap.rows else 240
    for n, line in enumerate(lines):
        if cap.plain:
            base = cap.band[0] + 17 + 23 * n
        else:
            base = min(round(middle + 6 + (n - (len(lines) - 1) / 2) * 20), 258 - 20 * (len(lines) - 1 - n))
        ImageDraw.Draw(letters).text((movie.W // 2, base), line, fill=255, font=face, anchor="ms")
    solid = np.asarray(letters, np.float32) / 255
    if cap.plain or getattr(cap, "white", False):
        return solid, cv2.dilate(solid, np.ones((3, 3), np.uint8))
    edge = cv2.dilate(solid, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    return solid, cv2.GaussianBlur(edge, (0, 0), 0.8)


def show(picture, cap, f):
    """Take the Japanese caption out of a frame and draw the English one."""
    strength = cap.strength[f]
    band = picture[slice(*cap.band)]
    if cap.white:
        band[cv2.dilate(cap.mask.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0] = 255
        share = cap.reach[f]
    else:
        holes = cv2.dilate(cap.mask.astype(np.uint8), np.ones((5, 5), np.uint8))
        band[:] = cv2.inpaint(band.copy(), holes, 3, cv2.INPAINT_TELEA)
        share = 1
    solid, edge = cap.layers
    if share < 1:
        xs = np.nonzero(edge.max(0) > 0.1)[0]
        stop = int(xs[0] + share * (xs[-1] - xs[0] + 1))
        solid, edge = solid.copy(), edge.copy()
        solid[:, stop:] = edge[:, stop:] = 0
    strength = 1 if strength > 0.85 else strength
    out = picture.astype(np.float32)
    out *= 1 - (edge * 0.9 * strength)[..., None]
    out += (255 - out) * (solid * strength)[..., None]
    picture[:] = out.round().clip(0, 255).astype(np.uint8)


class Painter:
    """Edits a story movie's frames in order. Two passes over the movie come first."""

    def __init__(self, name):
        data = movie.source(name)
        self.boxes = [Box(*pair) for pair in boxes(name)]
        self.captions = [Caption(r) for r in rows(name) if r["box"] == "caption"]
        self.count = 0
        starts = [c.at for c in self.captions]
        lo, hi = (max(min(starts) - 420, 0), max(starts) + 520) if starts else (0, -1)
        bands = []
        for f, picture in enumerate(movie.frames(data)):
            for box in self.boxes:
                box.learn(f, picture)
            if lo <= f <= hi:
                bands.append(picture[BAND[0]:BAND[1]].min(2))
            self.count = f + 1
        for box in self.boxes:
            box.ready()
        if bands:
            bands = np.stack(bands)
            for cap in self.captions:
                study(cap, bands, lo)
                cap.layers = caption_layers(cap)
            for a, b in zip(self.captions, self.captions[1:]):          # neighbours' faded ends must not cross
                for f in [f for f in a.strength if f in b.strength]:
                    del (a if a.strength[f] < b.strength[f] else b).strength[f]
        self.log = {}
        for f, picture in enumerate(movie.frames(data)):                # how far each line is typed, frame by frame
            for box, area, seen in self.shown(f, picture):
                _, ink = box.ink(area)
                self.log.setdefault(box.row["id"], {})[f] = reach(ink, seen)
        for box in self.boxes:
            box.typed = box.pace(self.log.get(box.row["id"], {}))

    def shown(self, f, picture):
        """(box, its area, pixels no later box covers) of the boxes on screen, oldest first."""
        live = []
        for box in self.boxes:
            if box.first - BEFORE <= f <= box.last + AHEAD and not box.over:
                if f < box.first and (not box.opened(picture[box.inside])
                                      or any(moviescan.overlap(b.rect, box.rect) > 0.5 for b in live)):
                    continue
                live.append(box)
        out = []
        for n, box in enumerate(live):
            x, y, w, h = box.rect
            seen = np.ones((h, w), bool)
            for later in live[n + 1:]:
                X, Y, W, H = later.rect
                seen[max(Y - 2 - y, 0):max(Y + H + 2 - y, 0), max(X - 2 - x, 0):max(X + W + 2 - x, 0)] = False
            seen = seen[SKIN:h - SKIN, SKIN:w - SKIN]
            area = picture[box.inside]
            if f > box.last and not box.alive(area, seen):
                box.over = True
                continue
            if f <= box.last:
                box.previous = area.mean(2)
            out.append((box, area, seen))
        return out

    def edit(self, f, picture):
        changed = False
        for box in self.boxes:
            if f in box.typed:
                area = picture[box.inside]
                changed |= self.paint(box, f, area)
        for cap in self.captions:
            if f in cap.strength:
                show(picture, cap, f)
                changed = True
        return picture if changed else None

    def covered(self, box, f):
        """Pixels of a box that a later box on screen covers."""
        x, y, w, h = box.rect
        seen = np.ones((h, w), bool)
        for later in self.boxes[self.boxes.index(box) + 1:]:
            if f in self.log.get(later.row["id"], {}):          # on screen, its line begun or not
                X, Y, W, H = later.rect
                seen[max(Y - 2 - y, 0):max(Y + H + 2 - y, 0), max(X - 2 - x, 0):max(X + W + 2 - x, 0)] = False
        return seen[SKIN:h - SKIN, SKIN:w - SKIN]

    def paint(self, box, f, area):
        seen = self.covered(box, f)
        light, ink = box.ink(np.where(seen[..., None], area, box.empty.astype(np.uint8)))
        strong = np.percentile(ink[ink > 0.3], 90) if (ink > 0.3).sum() > 8 else 0.0
        strength = min(strong / 0.8, 1)
        if strength > 0.85 or f < box.early:
            strength = 1
        near = cv2.dilate((ink > 0.10).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
        clean = np.where((near & seen)[..., None], box.empty * light[..., None], area.astype(np.float32))
        letters = typed((area.shape[1], area.shape[0]), 6, box.lines, box.face, box.bases, box.typed[f])
        letters = np.where(seen, letters, 0)[..., None] * strength
        area[:] = (clean * (1 - letters) + INK * light[..., None] * letters).round().clip(0, 255).astype(np.uint8)
        return True


def hold(box):
    """[frames a box is on screen, frames its whole English line is], up to the end of its track."""
    shown = [f for f in box.typed if f <= box.last]
    return [len(shown), sum(box.typed[f] == 1 for f in shown)]


def key(name):
    """Changes with anything the movie is made from."""
    h = hashlib.sha1()
    own = (Path(moviescan.__file__),) if name in STORY else (ROOT / "tools/credits.py", ROOT / "tools/stills.py")
    for path in (TEXT / f"{name}.tsv", ROOT / f"work/mov/scan/{name}.json", Path(__file__), Path(movie.__file__),
                 *own, *sorted(FOLDER.glob("label-*.ttf"))):
        if path.exists():
            h.update(path.read_bytes().replace(b"\r\n", b"\n") if path.suffix != ".ttf" else path.read_bytes())
    return h.hexdigest()


def painter(name):
    if name in STORY:
        return Painter(name)
    import credits
    return credits.Logo(name) if name == "op" else credits.Credits(name)


def finished(name):
    """The English movie; made first where something changed since the last time (minutes for a long one)."""
    print(make(name), flush=True)
    return (OUT / f"{name}.pms").read_bytes()


def stamped(made_from, data):
    """What a movie's .key file holds: what it was made from, and a digest of the movie that passed its checks."""
    return f"{made_from} {hashlib.sha1(data).hexdigest()}"


def current(stamp, out, made_from):
    """Is the cached movie the one that was checked, made from these inputs?"""
    return stamp.exists() and out.exists() and stamp.read_text() == stamped(made_from, out.read_bytes())


def make(name, jobs=6):
    old = movie.source(name)
    stamp, out = OUT / f"{name}.key", OUT / f"{name}.pms"
    made_from = key(name)                       # now, not at the end: the text may change while this runs
    if current(stamp, out, made_from):
        return f"{name}: up to date"
    artist = painter(name)
    new, worst = movie.rebuild(old, artist.edit, jobs)
    bad = movie.problems(old, new)
    if bad:
        raise ValueError(f"{name}: {bad}")
    OUT.mkdir(parents=True, exist_ok=True)
    if name in STORY:                           # tests/test_movies.py checks how long each line can be read
        (OUT / f"{name}.json").write_text(json.dumps({b.row["id"]: hold(b) for b in artist.boxes}), encoding="utf-8")
    out.write_bytes(new)
    stamp.write_text(stamped(made_from, new))
    return f"{name}: written, worst crf {worst}"


def sheet(name):
    """Each line at its last frame: Japanese movie left, English one right, 10 lines a sheet."""
    wanted = {}
    for row, box in boxes(name) if (ROOT / f"work/mov/scan/{name}.json").exists() else ():
        x, y, w, h = box["box"]
        wanted.setdefault(max(box["last"] - 3, box["first"]), []).append((row["id"], (max(y - 6, 0), min(y + h + 6, movie.H))))
    for row in rows(name):
        if row["box"] == "caption":
            wanted.setdefault(int(row["at"]), []).append((row["id"], BAND))
    cells = []
    pairs = zip(movie.frames(movie.source(name)), movie.frames((OUT / f"{name}.pms").read_bytes()))
    for f, (old, new) in enumerate(pairs):
        for id_, (a, b) in wanted.get(f, ()):
            cells.append((id_, np.hstack([old[a:b], np.full((b - a, 6, 3), (255, 0, 255), np.uint8), new[a:b]])))
    for n in range(0, len(cells), 14):
        part = cells[n:n + 14]
        out = Image.new("RGB", (40 + 966, sum(c.shape[0] + 4 for _, c in part)))
        y = 0
        for id_, cell in part:
            ImageDraw.Draw(out).text((2, y + 8), id_, fill=(255, 255, 0))
            out.paste(Image.fromarray(cell), (40, y))
            y += cell.shape[0] + 4
        out.save(OUT / f"{name}_{n // 14 + 1:02d}.png")
    return f"{name}: {len(cells)} lines on {-(-len(cells) // 14)} sheets"


def fit():
    bad = 0
    for name in STORY:
        for row, box in boxes(name):
            if not set_box(row["en"], *box["box"][2:]):
                bad += 1
                room = box["box"][2] - 2 * SKIN - 10
                print(f"{row['id']} {box['box'][2]} px: {font('condensed', 12).getlength(row['en']) / room / 2:.2f} full: {row['en']}")
        for row in rows(name):
            if row["box"] == "caption":
                cap = Caption(row)
                cap.rows = (221, 259)
                try:
                    caption_layers(cap)
                except ValueError as e:
                    bad += 1
                    print(e)
    print(f"{bad} lines do not fit")
    return bad


def main(argv):
    command, names = argv[0], argv[1:] or (ALL if argv[0] == "make" else STORY)
    if command == "fit":
        return 1 if fit() else 0
    with ProcessPoolExecutor(2) as pool:                    # each one encodes on several cores
        for line in pool.map({"make": make, "sheet": sheet}[command], names):
            print(line, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
