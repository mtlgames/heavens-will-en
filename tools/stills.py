"""stills.py: redraw the Japanese pictures in English, from gfx/labels.tsv and the character names.

    python -X utf8 tools/stills.py [KEY..]    redraw (all, or these images) and write work/gfx/en/KEY.png and
                                              work/gfx/cmp/KEY.png (Japanese left, English right)
    python -X utf8 tools/stills.py --index    rewrite gfx/images.tsv after adding an image to labels.tsv

labels.tsv: image = the keys of work/gim/index.tsv (or disc/NAME, PAK@OFFSET), rect = the area cleared and drawn in,
style = a STYLES name (then `center`), or a way to take the Japanese away and draw nothing (en is `-`): paint, arcs,
black. Rows of movie/ belong to tools/movietext.py. The names on the 60 status cards and the two name lists come from
gametext.CAST. The build calls apply() and disc_files()."""
import csv
import io
import sys
from functools import cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import datfile
import gametext
import gim
from labelfont import font

ROOT = Path(__file__).resolve().parents[1]
LABELS = ROOT / "gfx/labels.tsv"
IMAGES = ROOT / "gfx/images.tsv"
WHITE = (255, 255, 255)

# name: font, size, line pitch, y of the first baseline in the rect, dark edge
STYLES = {
    "help": ("serif", 14, 21, 15, False),
    "prompt": ("sans", 13, 16, 13, False),
    "tiny": ("condensed", 12, 13, 12, False),
    "status": ("sans", 11, 12, 9, True),
    "cell": ("condensed", 12, 13, 14, True),
    "mark": ("condensed", 24, 26, 39, False),
    "synopsis": ("condensed", 13, 17, 15, False),
}
# name lists: image, first cell centre x, column pitch, first cell top y, row pitch, cell size, font, size
LISTS = {
    "259_C0F00": (38, 80, 233, 16, (78, 16), "sans", 13),
    "763_D1400": (31, 64, 289, 16, (62, 16), "serif-condensed", 13),
}
NAMES = [en for _, _, en, _ in gametext.CAST]
CARD = (3, 185, 77, 16)                                     # where a status card has the name


@cache
def labels():
    with open(LABELS, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
    for row in rows:
        row["rect"] = tuple(map(int, row["rect"].split()))
        row["images"] = row["image"].split()
        row["style"] = row["style"].split()
        row["en"] = row["en"].replace("\\n", "\n")
    return rows


def ink(size, text, name, points, at, anchor="ls"):
    """Coverage (0..255) of one line of text."""
    layer = Image.new("L", size, 0)
    ImageDraw.Draw(layer).text(at, text, fill=255, font=font(name, points), anchor=anchor)
    return layer


def cross(layer, x, base):
    """The × button's mark as large as the game's own: the font's is a small multiplication sign."""
    big = Image.new("L", (40, 40), 0)
    for ends in ((3, 3, 36, 36), (36, 3, 3, 36)):
        ImageDraw.Draw(big).line(ends, fill=255, width=5)
    mark = Image.new("L", layer.size, 0)
    mark.paste(big.resize((10, 10), Image.BOX), (x, base - 10))
    return Image.fromarray(np.maximum(np.array(layer), np.array(mark)))


def lay(pic, coverage, colour=WHITE):
    """Ink over a picture, the way each works: on a clear ground alpha is the coverage and colour stays pure."""
    top = Image.merge("RGBA", (*(Image.new("L", pic.size, c) for c in colour), coverage))
    ground = np.array(pic)
    clear = ground[..., 3] == 0
    ground[clear] = (*colour, 0)
    out = Image.fromarray(ground)
    out.alpha_composite(top)
    return out


def write(pic, rect, text, style, centred):
    name, points, pitch, first, edge = STYLES[style]
    x, y, w, h = rect
    total = Image.new("L", pic.size, 0)
    for n, line in enumerate(text.split("\n")):
        width = font(name, points).getlength(line)
        if width > w or first + n * pitch > h:
            raise ValueError(f"{line!r} ({width:.0f} px) does not fit {rect}")
        at = (x + (w - round(width)) // 2 if centred else x + 1, y + first + n * pitch)
        if line.startswith("×"):
            total = cross(total, at[0], at[1])
            line, at = line[1:], (at[0] + 10, at[1])
        total = Image.fromarray(np.maximum(np.array(total), np.array(ink(pic.size, line, name, points, at))))
    if edge:
        pic = lay(pic, total.filter(ImageFilter.MaxFilter(3)).point(lambda v: v * 3 // 4), (0, 0, 0))
    return lay(pic, total)


def flat(pic, rect):
    """Fill the rect with its most common pixel: the plain ground under the text."""
    x, y, w, h = rect
    area = np.array(pic.crop((x, y, x + w, y + h)))
    values, counts = np.unique(area.reshape(-1, 4), axis=0, return_counts=True)
    pic.paste(tuple(map(int, values[counts.argmax()])), (x, y, x + w, y + h))
    return pic


def white_ink(area, low=120):
    """Mask of white or grey text and its soft edge. area: RGB."""
    area = area.astype(int)
    mask = (area.min(2) > low) & (area.max(2) - area.min(2) < 60)
    return cv2.dilate(mask.astype(np.uint8), np.ones((3, 3), np.uint8))


def paint(pic, rect, mask=None):
    """Take white text off a painting."""
    x, y, w, h = rect
    a = np.array(pic)
    full = np.zeros(a.shape[:2], np.uint8)
    full[y:y + h, x:x + w] = white_ink(a[y:y + h, x:x + w, :3]) if mask is None else mask
    a[..., :3] = cv2.inpaint(a[..., :3].copy(), full, 3, cv2.INPAINT_TELEA)
    return Image.fromarray(a)


WHEEL, BOSS, BOSS_RADIUS = (240, 218), (236.5, 149), 52      # centres of the title picture's rings


def rings(a, hidden, spoilt, centre):
    """a with each hidden pixel joined from the nearest seen ones on its own ring around centre, left and right."""
    size = (320, 4096)                                      # radius, angle
    flags = cv2.WARP_POLAR_LINEAR | cv2.INTER_LINEAR
    ring = cv2.warpPolar(a, size, centre, 320, flags)
    wide = cv2.dilate(hidden.astype(np.uint8), np.ones((5, 5), np.uint8))       # the way back mixes neighbours
    gone = cv2.warpPolar(wide * 255, size, centre, 320, flags) > 0
    seen = cv2.warpPolar(((wide == 0) & ~spoilt).astype(np.uint8) * 255, size, centre, 320, flags) == 255
    seen[:1900] = False                                     # the upper half: the lower one is lit differently
    angle = np.arange(size[1])
    for r in range(size[0]):
        if gone[:, r].any() and seen[:, r].any():
            for c in range(3):
                ring[gone[:, r], r, c] = np.interp(angle[gone[:, r]], angle[seen[:, r]], ring[seen[:, r], r, c])
    back = cv2.warpPolar(ring, a.shape[1::-1], centre, 320, flags | cv2.WARP_INVERSE_MAP)
    return np.where(hidden[..., None], back, a)


def arcs(pic, rect):
    """Take the kana and their green glow off the title picture. The wheel behind them is rings, with smaller rings
    around its boss."""
    x, y, w, h = rect
    whole = np.array(pic)
    a = whole[:272, :480, :3].astype(np.float32)
    hidden = np.zeros(a.shape[:2], bool)
    hidden[y:y + h, x:x + w] = True
    green = a[..., 1] > np.maximum(a[..., 0], a[..., 2]) + 6
    ys, xs = np.mgrid[:a.shape[0], :a.shape[1]]
    away = np.hypot(xs - BOSS[0], ys - BOSS[1])
    a = rings(a, hidden & (away >= BOSS_RADIUS), green | (away < BOSS_RADIUS), WHEEL)
    a = rings(a, hidden & (away < BOSS_RADIUS), green | (away > BOSS_RADIUS + 4), BOSS)
    whole[:272, :480, :3] = a.round().clip(0, 255)
    return Image.fromarray(whole)


def placeholder(pic, rect):
    """Two portraits are one drawing under two notes (仮 ロビン 真剣, 仮 ユウコ 真剣): what one note hides the other shows.
    Only the note's own strokes change: the two pictures' palettes differ everywhere else."""
    both = [np.array(picture(original(key))) for key in ("150_0", "164_0")]
    shown = np.minimum(*both)
    note = np.zeros(shown.shape[:2], np.uint8)
    for x, y, w, h, low in ((40, 93, 34, 32, 150), (40, 147, 54, 32, 150), (92, 150, 8, 29, 150),   # words both share
                            (40, 125, 35, 20, 150), (101, 123, 23, 24, 150),                        # crossings
                            (74, 126, 3, 12, 90), (74, 126, 6, 5, 90), (83, 127, 11, 5, 90), (78, 144, 4, 3, 90)):
        note[y:y + h, x:x + w] |= white_ink(shown[y:y + h, x:x + w, :3], low)
    shown[..., :3] = cv2.inpaint(shown[..., :3].copy(), note, 3, cv2.INPAINT_TELEA)
    x, y, w, h = rect
    a = np.array(pic)
    strokes = np.zeros(a.shape[:2], bool)
    strokes[y:y + h, x:x + w] = cv2.dilate(white_ink(a[y:y + h, x:x + w, :3], 110), np.ones((3, 3), np.uint8)) > 0
    a[strokes] = shown[strokes]
    return Image.fromarray(a)


def black(pic, rect):
    """Text on a dark, smooth ground: join each column from the rows just above and below the rect."""
    x, y, w, h = rect
    a = np.array(pic).astype(float)
    top, bottom = a[y - 1, x:x + w].copy(), a[y + h, x:x + w].copy()
    for i in range(h):
        t = (i + 1) / (h + 1)
        a[y + i, x:x + w] = top * (1 - t) + bottom * t
    return Image.fromarray(a.round().astype(np.uint8))


def list_cells(key):
    """(name, rect of its cell) for a picture with the list of 60 names."""
    x, dx, y, dy, (w, h), _, _ = LISTS[key]
    return [(name, (x + n % 6 * dx - w // 2, y + n // 6 * dy, w, h)) for n, name in enumerate(NAMES)]


def regions(key):
    """[(label id or `name WHO`, rect)]: every area redraw() changes in a picture."""
    out = [(row["id"], row["rect"]) for row in labels() if key in row["images"]]
    if key in LISTS:
        out += [(f"name {name}", rect) for name, rect in list_cells(key)]
    number = card(key)
    return out + ([(f"name {NAMES[number - 1]}", CARD)] if number else [])


def card(key):
    """The character number of a status card's key, else 0."""
    number = key.split("_")[0]
    return int(number) if key.endswith("_0") and number.isdigit() and 1 <= int(number) <= 60 else 0


def redraw(key, pic):
    """The English version of one picture (RGBA in, RGBA out), or None when it has no Japanese."""
    done = False
    for row in labels():
        if key not in row["images"]:
            continue
        done = True
        rect, (style, *more) = row["rect"], row["style"]
        if style in ("paint", "arcs", "black", "placeholder"):
            pic = globals()[style](pic, rect)
        elif style == "copy":                               # a word the sheet already has in English
            x, y = map(int, more)
            pic.paste(pic.crop((x, y, x + rect[2], y + rect[3])), rect[:2])
        else:
            pic = black(pic, rect) if style in ("cell", "status") else flat(pic, rect)
            pic = write(pic, rect, row["en"], style, "center" in more)
    if key in LISTS:
        done = True
        *_, name, points = LISTS[key]
        for text, (left, top, w, h) in list_cells(key):
            pic = flat(pic, (left, top, w, h))
            pic = lay(pic, ink(pic.size, text, name, points, (left + w // 2, top + 12), "ms"))
    if number := card(key):
        done = True
        x, y, w, h = CARD
        pic = flat(pic, CARD)
        pic = lay(pic, ink(pic.size, NAMES[number - 1], "sans", 14, (x + w // 2, y + 12), "ms"))     # room for the J's tail
    return pic if done else None


def picture(data):
    w, h, rows = gim.to_rgba(data, gim.parse(data)[0])
    return Image.frombytes("RGBA", (w, h), b"".join(rows))


def encoded(data, pic):
    """The GIM with this picture, same length. Unchanged pixels keep their exact value: the palette stays unless it
    has no fitting colours."""
    img = gim.parse(data)[0]
    raw, step = pic.tobytes(), 4 * pic.width
    return gim.encode(data, img, [raw[i:i + step] for i in range(0, len(raw), step)], repalette=False)


def png(pic, limit):
    out = io.BytesIO()
    pic.save(out, "PNG", optimize=True)
    if out.tell() > limit:
        raise ValueError(f"PNG of {out.tell()} bytes, room for {limit}")
    return out.getvalue() + bytes(limit - out.tell())       # what follows the end chunk is ignored


@cache
def gim_keys():
    """[(key, file in data.dat, offset, size, key of the first copy)] of the pictures to redraw, copies included."""
    with open(IMAGES, encoding="utf-8") as f:
        return [(r["key"], r["file"], int(r["offset"], 16), int(r["size"]), r["copy_of"])
                for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)]


@cache
def original(key):
    """The Japanese GIM of a key, from the dump."""
    import build
    blobs, names = build.originals()
    _, name, offset, size, _ = next(row for row in gim_keys() if row[0] == key)
    return blobs[names.index(name)][offset:offset + size]


def write_index():
    """gfx/images.tsv from the scan of every picture (gim.py scan work/dat --out work/gim)."""
    wanted = {key for row in labels() for key in row["images"]} | set(LISTS) | {f"{n:03d}_0" for n in range(1, 61)}
    with open(ROOT / "work/gim/index.tsv", encoding="utf-8") as f:
        rows = [(r["key"], r["source"].replace("\\", "/").removeprefix("work/dat/"), r["offset"], r["size"], r["copy_of"])
                for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE) if r["copy_of"] in wanted]
    text = "\n".join("\t".join(row) for row in [("key", "file", "offset", "size", "copy_of"), *rows]) + "\n"
    IMAGES.write_text(text, encoding="utf-8", newline="\n")
    print(f"{IMAGES}: {len(rows)} pictures")


SAVE_ICON = ("data/cmn/ss_game_save.pak", 0x40000)          # the same PNG as ICON0
DISC = {name: f"/PSP_GAME/{name}" for name in ("PIC0.PNG", "PIC1.PNG", "ICON0.PNG")}


def apply(blobs, names):
    """Write every redrawn picture into all its copies. blobs: the files of data.dat, names: their paths."""
    at = {name: i for i, name in enumerate(names)}
    done = {}
    for key, source, offset, size, first in gim_keys():
        if first not in done:
            blob = blobs[at[source]]
            data = bytes(blob[offset:offset + size])
            new = redraw(first, picture(data))
            done[first] = encoded(data, new) if new else None
        if done[first]:
            blob = bytearray(blobs[at[source]])
            blob[offset:offset + size] = done[first]
            blobs[at[source]] = bytes(blob)


def disc_files(read):
    """{path: bytes} of the redrawn PNGs on the disc. read(path) gives the original bytes."""
    out = {}
    for name, path in DISC.items():
        old = read(path)
        pic = Image.open(io.BytesIO(old))
        out[path] = png(redraw(f"disc/{name}", pic.convert("RGBA")).convert(pic.mode), len(old))
    return out


def save_icon(blobs, names, icon):
    """The save data's icon is ICON0 again, inside a pak."""
    name, offset = SAVE_ICON
    i = names.index(name)
    blob = bytearray(blobs[i])
    if blob[offset:offset + 4] != b"\x89PNG":
        raise ValueError(f"{name}: no PNG at {offset:#x}")
    blob[offset:offset + len(icon)] = icon
    blobs[i] = bytes(blob)


def main(only):
    en, compared = ROOT / "work/gfx/en", ROOT / "work/gfx/cmp"
    for folder in (en, compared):
        folder.mkdir(parents=True, exist_ok=True)
    for key, old, new in redrawn(only):
        new.save(en / f"{key.replace('/', '_')}.png")
        both = Image.new("RGBA", (old.width * 2 + 8, old.height), (255, 0, 255, 255))
        for i, each in enumerate((old, new)):
            ground = Image.new("RGBA", old.size, (96, 96, 112, 255))
            ground.alpha_composite(each)
            both.paste(ground, (i * (old.width + 8), 0))
        both.save(compared / f"{key.replace('/', '_')}.png")
        print(key)


def redrawn(only=()):
    """(key, Japanese picture, English picture) of every redrawn image, the English one as the game will show it."""
    for key, _, _, _, first in gim_keys():
        if key == first and (not only or key in only):
            data = original(key)
            old = picture(data)
            new = redraw(key, old.copy())
            if new:
                yield key, old, picture(encoded(data, new))
    for name in DISC:
        if not only or f"disc/{name}" in only:
            import build
            old = Image.open(io.BytesIO(build.read_file(build.ISO, DISC[name]))).convert("RGBA")
            yield f"disc/{name}", old, redraw(f"disc/{name}", old.copy())


if __name__ == "__main__":
    write_index() if sys.argv[1:] == ["--index"] else main(sys.argv[1:])
