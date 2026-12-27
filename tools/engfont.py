"""engfont.py: the English fonts: which byte is which character, how wide it is, and its place in the game's font images.

English text is one byte per character (docs/re/text.md, "English text"). A byte is also the character's cell number,
so the drawing code needs no lookup:
    ASCII            itself, except the digits: 0x30-0x39 start an inline command, so digits are 0x10-0x19
    EXTRA            the punctuation and accents below, in the free codes under 0x20 and 0x7F
Sheets: gfx/font/dialogue.png and prompt.png, 32 x 4 cells of 16 px, drawn by tools/makefont.py. widths.tsv holds each
character's advance in both.
"""
import functools
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SHEETS = ROOT / "gfx/font"
CELL, COLUMNS, CELLS = 16, 32, 128
FONTS = ("dialogue", "prompt")

EXTRA = {
    "“": 0x01, "”": 0x02, "‘": 0x03, "’": 0x04, "…": 0x05, "—": 0x06, "–": 0x07, "é": 0x08, "è": 0x09,
    "ê": 0x0B, "á": 0x0C, "ö": 0x0D, "ü": 0x0E, "ñ": 0x0F, "ç": 0x1A, "à": 0x1B, "É": 0x1C, "ï": 0x1D,
    "ó": 0x1E, "í": 0x1F, "°": 0x7F,
}
CODES = {chr(c): c for c in range(0x20, 0x7F) if not chr(c).isdigit()} | \
        {str(d): 0x10 + d for d in range(10)} | EXTRA
assert len(set(CODES.values())) == len(CODES) and 0x0A not in CODES.values() and 0 not in CODES.values()


@functools.cache
def widths():
    """{font: {character: advance in px}}."""
    out = {name: {} for name in FONTS}
    for row in (SHEETS / "widths.tsv").read_text(encoding="utf-8").split("\n")[1:]:
        if row:
            code, *advance = row.split("\t")
            char = next(c for c, v in CODES.items() if v == int(code, 16))
            for name, a in zip(FONTS, advance):
                out[name][char] = int(a)
    return out


def encode(text):
    """The game's bytes for English script text: \\n breaks the line, [0000] is the slow-typing pause."""
    out = bytearray()
    for token in re.findall(r"\\n|\[[0-9]{4}\]|.", text, re.S):
        if token == "\\n":
            out.append(0x0A)
        elif len(token) == 6:
            out += token[1:5].encode()
        elif token in CODES:
            out.append(CODES[token])
        else:
            raise ValueError(f"no glyph for {token!r} in {text!r}")
    return bytes(out)


def drawn(text):
    """The lines the game draws: breaks split, pause commands gone."""
    return re.sub(r"\[[0-9]{4}\]", "", text).split("\\n")


def width(line, advance):
    """Pixels of one drawn line. advance: one font's table from widths()."""
    return sum(advance[c] for c in line)


def width_table(name):
    """128 bytes: the advance of each code (0 for codes with no character)."""
    table = bytearray(CELLS)
    for char, advance in widths()[name].items():
        table[CODES[char]] = advance
    return bytes(table)
