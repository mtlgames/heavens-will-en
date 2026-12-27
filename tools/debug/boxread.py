"""boxread.py: is this text drawn, whole and in place, in this screenshot? The warp tool's `view` asks it of every box.

The text is drawn again from the glyph sheets (tools/engfont.py) where the game should have drawn it, and every pixel
that is solid white in the letters must be white in the shot. A missing, moved, cut or different letter fails."""
import sys
from pathlib import Path

from PIL import Image

sys.path.append(str(Path(__file__).resolve().parents[1]))
import engfont  # noqa: E402

# text start of the two conversation balloons and of the log (docs/re/text.md)
BALLOONS, LOG = ((80, 96), (63, 194)), (84, 199)
LINE = 18
SOLID, WHITE = 240, 215
DOT, DOT_SHOWN = 205, 160               # the balloon behind takes a third of a dot's upper row


def ink(raw, font="dialogue", solid_from=SOLID):
    """[(x, y)] of the solid pixels of the game's bytes `raw`, from the text's start. Pause commands draw nothing."""
    sheet = Image.open(engfont.SHEETS / f"{font}.png").convert("RGBA")
    advance = engfont.width_table(font)
    solid, x, y, at = [], 0, 0, 0
    while at < len(raw):
        code = raw[at]
        if 0x30 <= code <= 0x39:
            at += 4
            continue
        at += 1
        if code == 0x0A:
            x, y = 0, y + LINE
            continue
        left, top = code % engfont.COLUMNS * engfont.CELL, code // engfont.COLUMNS * engfont.CELL
        cell = sheet.crop((left, top, left + engfont.CELL, top + engfont.CELL)).load()
        solid += [(x + i, y + j) for j in range(engfont.CELL) for i in range(engfont.CELL)
                  if cell[i, j][3] >= min(solid_from, 255) and cell[i, j][0] >= solid_from]
        x += advance[code]
    return solid


def share(shot, raw, start, font="dialogue"):
    """Share (0-1) of the letters' solid pixels that are white in the shot."""
    pixels = Image.open(shot).convert("RGB").load()
    points, white = ink(raw, font), WHITE
    if not points:                              # nothing but dots, whose core is softer than a letter's
        points, white = ink(raw, font, DOT), DOT_SHOWN
    if not points:
        raise ValueError("no letters to look for")
    return sum(min(pixels[start[0] + x, start[1] + y]) >= white for x, y in points) / len(points)
