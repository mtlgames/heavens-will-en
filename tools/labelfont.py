"""labelfont.py: the fonts of the redrawn graphics and movies, cut from the variable Noto fonts (docs/fonts.md).

    python -X utf8 tools/labelfont.py NotoSans.ttf NotoSerif.ttf     # the two variable fonts, from google/fonts

Writes gfx/font/label-*.ttf, which the redraw tools read."""
import sys
from functools import cache
from pathlib import Path

from PIL import ImageFont

FOLDER = Path(__file__).resolve().parents[1] / "gfx" / "font"
CHARS = "".join(map(chr, range(0x20, 0x7F))) + "×™©·•é–—‘’“”…"
CUTS = {                                                    # name: (variable font's number, axes)
    "sans": (0, {"wght": 600, "wdth": 87.5}),
    "condensed": (0, {"wght": 600, "wdth": 68}),
    "serif": (1, {"wght": 600, "wdth": 87.5}),
    "serif-condensed": (1, {"wght": 600, "wdth": 68}),
}


@cache
def font(name, size):
    return ImageFont.truetype(str(FOLDER / f"label-{name}.ttf"), size)


def main(sources):
    from fontTools import subset
    from fontTools.ttLib import TTFont
    from fontTools.varLib import instancer
    for name, (n, axes) in CUTS.items():
        cut = instancer.instantiateVariableFont(TTFont(sources[n]), axes)
        for record in cut["name"].names:
            if record.nameID in (1, 4, 16):
                record.string = f"Noto label {name}"
        options = subset.Options()
        options.name_IDs = ["*"]                            # keep the copyright and licence entries
        cutter = subset.Subsetter(options)
        cutter.populate(unicodes=map(ord, CHARS))
        cutter.subset(cut)
        missing = [c for c in CHARS if ord(c) not in cut.getBestCmap()]
        if missing:
            sys.exit(f"{sources[n]}: not in the font: {missing}")
        cut.save(FOLDER / f"label-{name}.ttf")
        print(name, (FOLDER / f"label-{name}.ttf").stat().st_size)


if __name__ == "__main__":
    main(sys.argv[1:])
