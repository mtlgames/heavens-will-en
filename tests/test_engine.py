"""The English text engine: the glyph codes, the patched executable (every changed byte logged, every pointer on its
string, the code whole) and the font images."""
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import check_boxes  # noqa: E402
import datfile  # noqa: E402
import engfont  # noqa: E402
import engine  # noqa: E402
import english  # noqa: E402
import gametext  # noqa: E402

needs_dump = pytest.mark.skipif(not build.ISO.exists(), reason="no dump in rom/")


def test_a_digit_is_never_a_command_and_a_pause_is():
    assert engfont.encode("THX7021\\nHi[0000].") == b"THX\x17\x10\x12\x11\nHi0000."
    assert engfont.drawn("A\\nB[0000].") == ["A", "B."]
    with pytest.raises(ValueError):
        engfont.encode("日本")


def test_every_glyph_fits_its_cell_with_its_outline():
    from PIL import Image
    for font in engfont.FONTS:
        sheet = Image.open(engfont.SHEETS / f"{font}.png")
        assert sheet.size == (engfont.CELL * engfont.COLUMNS, engfont.CELL * engfont.CELLS // engfont.COLUMNS)
        table = engfont.width_table(font)
        for char, code in engfont.CODES.items():
            assert 0 < table[code] <= engfont.CELL, char


def test_the_marker_fills_each_box_and_no_more():
    for row in check_boxes.text_rows():
        assert check_boxes.fit_errors({**row, "en": english.marker(row)}) == [], row["id"]


def test_the_width_gate_catches_each_way_to_overflow():
    row = {"id": "d0000", "box": "dialogue"}
    assert "px, the box holds" in check_boxes.fit_errors({**row, "en": "W" * 40})[0]
    assert "4 lines" in check_boxes.fit_errors({**row, "en": "a\\nb\\nc\\nd"})[0]
    assert "bytes" in check_boxes.fit_errors({**row, "en": "\\n".join(["i" * 84] * 3)})[0]
    assert "no glyph" in check_boxes.fit_errors({**row, "en": "♪"})[0]


@pytest.fixture(scope="module")
def patched():
    elf = build.read_file(build.ISO, build.PLAIN_PATH)
    texts = english.texts(use_marker=True)
    new, log = engine.patch(elf, english.encoded(texts))
    return elf, new, log, texts


@needs_dump
def test_only_logged_bytes_change(patched):
    elf, new, log, _ = patched
    allowed = set(range(0x20, 0x24)) | set(range(engine.PHDR + 16, engine.PHDR + 24))
    for line in log.splitlines():
        at, old, now, _ = line.split(" ")
        at, old, now = int(at, 16), bytes.fromhex(old), bytes.fromhex(now)
        assert elf[at:at + len(old)] == old and new[at:at + len(now)] == now
        allowed.update(range(at, at + len(now)))
    assert not [hex(i) for i in range(engine.TAIL) if elf[i] != new[i] and i not in allowed]


@needs_dump
def test_the_grown_segment_and_the_sections_behind_it(patched):
    elf, new, _, _ = patched
    in_file, in_memory = struct.unpack_from("<2I", new, engine.PHDR + 16)
    assert in_file == in_memory
    assert not any(new[engine.TAIL:engine.BLOCK])
    headers, = struct.unpack_from("<I", new, 0x20)
    assert headers == engine.SEGMENT[0] + in_file and len(new) - headers == len(elf) - engine.TAIL
    names = struct.unpack_from("<I", new, headers + 40 * struct.unpack_from("<H", new, 0x32)[0] + 16)[0]
    assert b".rel.sceStub.text\0" in new[names:names + 0x139]


@needs_dump
def test_every_string_is_reached_from_its_pointer(patched):
    _, new, _, texts = patched
    english_bytes = english.encoded(texts)
    assert len(english_bytes["lines"]) == gametext.LINES
    for line, text in english_bytes["lines"].items():
        assert gametext.string(new, gametext.line_address(new, line)) == text
    for at, text in english_bytes["strings"].items():
        if at in engine.PAIRS:
            high, low = (struct.unpack_from("<H", new, offset)[0] for offset in engine.PAIRS[at])
            address = (high << 16) + low - (low >> 15 << 16)
        else:
            slot = sorted(a for a, box in gametext.SYSTEM.items() if box == "prompt").index(at)
            address, = struct.unpack_from("<I", new, engine.PROMPT_TABLE + 4 * slot)
        assert gametext.string(new, address - engine.DELTA) == text
    first, last = gametext.DIALOGUE
    assert not any(new[first:last]), "Japanese dialogue left in the block nothing points at"


@needs_dump
def test_untranslated_lines_keep_their_japanese():
    elf = build.read_file(build.ISO, build.PLAIN_PATH)
    new, _ = engine.patch(elf, english.encoded({"d0002": "What are you doing here?"}))
    for line in (0, 1, 3, 1894):
        at = gametext.line_address(elf, line)
        assert gametext.line_address(new, line) == at and gametext.string(new, at) == gametext.string(elf, at)


@needs_dump
@pytest.mark.skipif(not datfile.DAT.exists(), reason="disc not unpacked to work/iso")
def test_the_font_images_hold_the_sheets_and_keep_the_japanese():
    blobs, _ = datfile.unpack(open(datfile.DAT, "rb"))
    pak = blobs[datfile.names(build.read_file(build.ISO, build.PLAIN_PATH)).index(build.FONT_PAK)]
    new = engine.patch_fonts(pak)
    assert len(new) == len(pak)
    at = engine.FONT_IMAGES["dialogue"][0]
    rows = 28 * engfont.CELL * 256                  # 4 bits a pixel: the Japanese rows come first, whole
    assert new[at:at + 0x80 + rows] == pak[at:at + 0x80 + rows]
    assert new[at + 0x80 + rows:at + 0x80 + rows + 4096] != pak[at + 0x80 + rows:at + 0x80 + rows + 4096]


@needs_dump
def test_the_signed_executable_decrypts_to_itself(patched):
    signed = engine.sign(patched[1])                # raises when it does not
    assert signed[:4] == b"~PSP"
