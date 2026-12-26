"""gimsheets.py: labelled contact sheets of every unique GIM, for the graphics-text survey (docs/re/graphics.md).

Run `gim.py scan work/dat --out work/gim` first. Writes work/gimsheets/sheet_NN.png and pages.tsv (page, id, source).

    python -X utf8 tools/gimsheets.py
"""
import csv
import sys
from pathlib import Path

from PIL import Image, ImageDraw

from skill import SCRIPTS

sys.path.append(SCRIPTS)
import gim  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
GIMS = ROOT / "work/gim"
OUT = ROOT / "work/gimsheets"
W, H, LABEL = 1960, 1900, 14
GREY = (96, 96, 112, 255)


def unique_rows():
    with open(GIMS / "index.tsv", encoding="utf-8") as f:
        return [r for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE) if r["key"] == r["copy_of"]]


def picture(key):
    data = (GIMS / f"{key}.gim").read_bytes()
    img = gim.parse(data)[0]
    w, h, rows = gim.to_rgba(data, img)
    pic = Image.frombytes("RGBA", (w, h), b"".join(rows))
    base = Image.new("RGBA", pic.size, GREY)
    base.alpha_composite(pic)
    return base


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    pages = []
    sheet = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    x = y = row_h = 0
    used = []
    for r in unique_rows():
        key = r["key"]
        try:
            pic = picture(key)
        except Exception as e:  # an unsupported format must show up, not vanish
            print("FAILED", key, r["source"], e)
            continue
        if pic.width > W or pic.height > H - LABEL:
            pic.thumbnail((W, H - LABEL))
        cell = max(pic.width, 70)
        if x + cell > W:
            x, y, row_h = 0, y + row_h + 4, 0
        if y + pic.height + LABEL > H:
            sheet.crop((0, 0, W, y or H)).save(OUT / f"sheet_{len(pages):02d}.png")
            pages.append(used)
            sheet = Image.new("RGBA", (W, H), (0, 0, 0, 255))
            x = y = row_h = 0
            used = []
        ImageDraw.Draw(sheet).text((x, y), key, fill=(255, 255, 0, 255))
        sheet.paste(pic, (x, y + LABEL))
        used.append((key, r["source"].replace("\\", "/")))
        x += cell + 4
        row_h = max(row_h, pic.height + LABEL)
    sheet.crop((0, 0, W, min(H, y + row_h))).save(OUT / f"sheet_{len(pages):02d}.png")
    pages.append(used)
    with open(OUT / "pages.tsv", "w", encoding="utf-8", newline="\n") as f:
        for n, used in enumerate(pages):
            f.writelines(f"{n}\t{k}\t{s}\n" for k, s in used)
    print(f"{len(pages)} sheets, {sum(map(len, pages))} images")


if __name__ == "__main__":
    main()
