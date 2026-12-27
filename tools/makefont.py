"""makefont.py: draw the English glyph sheets from the font in gfx/font/ (docs/fonts.md).

    python -X utf8 tools/makefont.py                     rewrite dialogue.png, prompt.png and widths.tsv
    python -X utf8 tools/makefont.py --sample OUT.png    a zoomed sample of both, to judge a size or weight

The build reads the committed sheets, not the font, so a different Pillow or FreeType can't change the patch.
"""
import argparse
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from engfont import CELL, CELLS, CODES, COLUMNS, FONTS, SHEETS

FONT = SHEETS / "NotoSans-SemiBold.ttf"
SIZE = {"dialogue": 13, "prompt": 14}
OUTLINE = {"dialogue": True, "prompt": False}       # as the Japanese fonts: dialogue has a dark edge, prompts none
BASELINE = 12                                       # row the letters stand on, in a 16 px cell
SAMPLE = ["I'm test subject THX7021, Tia.", "What are you doing here? “Quick” (fox) jumps…",
          "Wm lazy dog; 0123456789 +50% & é – J/Q@#"]


def glyph(font, char, outlined):
    """(cell image RGBA, advance). The ink starts at column 1 at the earliest, so the outline fits."""
    ink = Image.new("L", (CELL * 2, CELL), 0)
    ImageDraw.Draw(ink).text((8, BASELINE), char, fill=255, font=font, anchor="ls")
    advance = round(font.getlength(char))
    box = ink.point(lambda v: 255 if v > 40 else 0).getbbox()
    shift = 1 - 8
    if box:
        shift = max(shift, 1 - box[0])
        advance = max(advance, box[2] + shift)      # at least one clear column before the next letter's ink
    ink = ImageChops.offset(ink, shift, 0).crop((0, 0, CELL, CELL))
    if box and box[2] + shift > CELL - 1:
        raise ValueError(f"{char!r} is {box[2] - box[0]} px wide: too wide for a cell")
    if not outlined:
        cell = Image.merge("RGBA", (ink, ink, ink, ink))
        return cell, advance
    edge = ink.filter(ImageFilter.MaxFilter(3)).point(lambda v: v * 3 // 4)
    cell = Image.merge("RGBA", (ink, ink, ink, ImageChops.lighter(edge, ink)))
    return cell, advance


def draw(name):
    font = ImageFont.truetype(str(FONT), SIZE[name])
    sheet = Image.new("RGBA", (CELL * COLUMNS, CELL * CELLS // COLUMNS))
    advance = {}
    for char, code in CODES.items():
        cell, advance[char] = glyph(font, char, OUTLINE[name])
        sheet.paste(cell, (code % COLUMNS * CELL, code // COLUMNS * CELL))
    return sheet, advance


def line(sheet, advance, text, onto, x, y):
    for char in text:
        code = CODES[char]
        at = code % COLUMNS * CELL, code // COLUMNS * CELL
        onto.alpha_composite(sheet.crop((*at, at[0] + CELL, at[1] + CELL)), (x, y))
        x += advance[char]
    return x


def cut(variable):
    """Write FONT: the SemiBold instance of the variable Noto Sans, with only the characters in CODES."""
    from fontTools import subset
    from fontTools.ttLib import TTFont
    from fontTools.varLib import instancer
    font = instancer.instantiateVariableFont(TTFont(variable), {"wght": 600, "wdth": 100}, updateFontNames=True)
    options = subset.Options()
    options.name_IDs = ["*"]                        # keep the copyright and licence entries
    cutter = subset.Subsetter(options)
    cutter.populate(unicodes=[ord(c) for c in CODES])
    cutter.subset(font)
    missing = {c for c in CODES if ord(c) not in font.getBestCmap()}
    if missing:
        raise ValueError(f"not in the font: {missing}")
    font.save(FONT)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sample", type=Path)
    ap.add_argument("--cut", type=Path, metavar="VARIABLE.ttf", help="first make the font file from Noto Sans")
    args = ap.parse_args()
    if args.cut:
        cut(args.cut)
    drawn = {name: draw(name) for name in FONTS}
    if args.sample:
        out = Image.new("RGBA", (360, 120), (130, 62, 20, 255))
        for i, text in enumerate(SAMPLE):
            line(*drawn["dialogue"], text, out, 4, 2 + 18 * i)
            line(*drawn["prompt"], text, out, 4, 60 + 18 * i)
        out.resize((1080, 360), Image.Resampling.NEAREST).save(args.sample)
        return
    for name in FONTS:
        drawn[name][0].save(SHEETS / f"{name}.png")
    rows = ["\t".join(("code", *FONTS))]
    rows += ["\t".join((f"{code:02X}", *(str(drawn[name][1][char]) for name in FONTS)))
             for char, code in sorted(CODES.items(), key=lambda kv: kv[1])]
    (SHEETS / "widths.tsv").write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
    print(f"drew {len(CODES)} characters in {', '.join(FONTS)}")


if __name__ == "__main__":
    main()
