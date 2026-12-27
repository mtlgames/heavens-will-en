"""moviescan.py: find the text boxes burned into the story movies, to write and check gfx/movie/*.tsv.

    python -X utf8 tools/moviescan.py NAME ...    # work/mov/scan/NAME.json, and sheets of each box's last text

A box is a pale grey gradient rectangle with a dark edge that pops up in place, gets its text typed letter by letter and
goes. Per box: its inside rectangle, first and last frame, and per frame the right edge of the typed text."""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

import movie

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "work/mov/scan"
INK = 95                    # text is darker than this; the box is 150-235


def boxes(frame):
    """Inside rectangles (x, y, w, h) of the boxes in one RGB frame."""
    lo, hi = frame.min(2), frame.max(2)
    pale = ((lo > 118) & (hi.astype(np.int16) - lo < 40)).astype(np.uint8)
    n, _, stats, _ = cv2.connectedComponentsWithStats(pale, connectivity=4)
    out = []
    fits = (stats[:, 3] >= 26) & (stats[:, 3] <= 46) & (stats[:, 2] >= 80)
    fits[0] = False                                     # the background
    for x, y, w, h, area in stats[fits]:
        # the rows above and below the text are unbroken, the edge around the box is darker than the box
        rows = pale[y:y + h, x:x + w].mean(1)
        if (rows > 0.97).sum() < 10 or area < 0.72 * w * h:
            continue
        out.append((int(x), int(y), int(w), int(h)))
    return out


def ink_edge(frame, box):
    """Right edge of the typed text, in pixels from the box's left side (0: no text)."""
    x, y, w, h = box
    dark = (frame[y + 4:y + h - 4, x + 4:x + w - 4].max(2) < INK).any(0)
    at = np.nonzero(dark)[0]
    return int(at[-1]) + 5 if len(at) else 0


def near(a, b):
    return all(abs(p - q) <= 3 for p, q in zip(a, b))


def scan(name):
    live, done = [], []
    crops = {}
    for f, frame in enumerate(movie.frames(movie.source(name))):
        found = boxes(frame)
        for ev in live[:]:
            hit = next((b for b in found if near(b, ev["box"])), None)
            if hit is None:
                ev["miss"] += 1
                if ev["miss"] > 2:
                    live.remove(ev)
                    done.append(ev)
                continue
            found.remove(hit)
            edge = ink_edge(frame, ev["box"])
            if edge + 12 < ev["edges"][-1][1]:      # the text started over: another line in the same place
                live.remove(ev)
                done.append(ev)
                found.append(hit)
                continue
            ev["miss"], ev["last"] = 0, f
            ev["edges"].append((f, edge))
            x, y, w, h = ev["box"]
            if edge >= ev["edges"][-2][1]:
                crops[ev["id"]] = frame[max(0, y - 2):y + h + 2, max(0, x - 2):x + w + 2].copy()
        for b in found:
            ev = {"id": len(live) + len(done), "box": b, "first": f, "last": f, "miss": 0,
                  "edges": [(f, ink_edge(frame, b))]}
            live.append(ev)
            x, y, w, h = b
            crops[ev["id"]] = frame[max(0, y - 2):y + h + 2, max(0, x - 2):x + w + 2].copy()
    events = sorted((e for e in done + live if e["last"] - e["first"] >= 5), key=lambda e: e["first"])
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for n, e in enumerate(events, 1):
        steps = [e["edges"][0]] + [b for a, b in zip(e["edges"], e["edges"][1:]) if b[1] != a[1]]
        e["n"] = n
        rows.append({"n": n, "box": e["box"], "first": e["first"], "last": e["last"], "edges": steps})
    (OUT / f"{name}.json").write_text(json.dumps(rows), encoding="utf-8")
    per = 26
    for page in range(0, len(events), per):
        sheet = np.full((per // 2 * 50, 2 * 470, 3), 60, np.uint8)
        for k, e in enumerate(events[page:page + per]):
            crop = crops[e["id"]]
            yy, xx = k // 2 * 50, k % 2 * 470
            cv2.putText(sheet, str(e["n"]), (xx + 2, yy + 26), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 1)
            crop = crop[:48, :425]
            sheet[yy:yy + crop.shape[0], xx + 40:xx + 40 + crop.shape[1]] = crop
        cv2.imwrite(str(OUT / f"{name}_{page // per + 1:02d}.png"), sheet[..., ::-1])
    print(f"{name}: {len(events)} boxes")


def overlap(a, b):
    """Shared area of two rectangles over the smaller one's."""
    w = min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])
    h = min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1])
    return max(w, 0) * max(h, 0) / min(a[2] * a[3], b[2] * b[3])


def merged(name):
    """The scanned boxes, each once: the track of a box breaks where the picture around it runs into the box. Edges are
    screen x here. parts: the numbers of the joined tracks (the sheets' numbers)."""
    out = []
    for row in json.loads((OUT / f"{name}.json").read_text(encoding="utf-8")):
        x = row["box"][0]
        row["edges"] = [[f, x + e if e else 0] for f, e in row["edges"]]
        row["parts"] = [row.pop("n")]
        for old in reversed(out[-3:]):
            typed = max(e for _, e in old["edges"])
            if (old["box"] == row["box"] and row["first"] - old["last"] <= 4 and row["edges"][0][1] > x + 40
                    or overlap(old["box"], row["box"]) > 0.8 and abs(old["box"][2] - row["box"][2]) < 40
                    and row["first"] - old["last"] <= 26 and max(e for _, e in row["edges"]) >= typed - 20
                    and row["edges"][0][1] >= old["edges"][-1][1] - 20):
                old["last"], old["parts"] = max(old["last"], row["last"]), old["parts"] + row["parts"]
                old["edges"] += [e for e in row["edges"] if e[0] > old["edges"][-1][0]]
                if row["box"][2] * row["box"][3] < old["box"][2] * old["box"][3]:
                    old["box"] = row["box"]             # the tighter one: the other took in a piece of the picture
                break
        else:
            out.append(row)
    return out


if __name__ == "__main__":
    if sys.argv[1] == "--merged":                       # what a movie's boxes are after joining the tracks
        for each in sys.argv[2:]:
            for k, r in enumerate(merged(each), 1):
                print(each, k, r["parts"], r["box"], r["first"], r["last"], "typed", r["edges"][-1])
        sys.exit()
    for each in sys.argv[1:]:
        scan(each)
