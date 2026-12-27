"""Phase 7's audit catches what it is for: a stray write, a missed reader, a branch into a replaced loop, a font or a
movie that is not the checked one."""
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import audit  # noqa: E402
import build  # noqa: E402
import engine  # noqa: E402
import english  # noqa: E402
import gametext  # noqa: E402
import movie  # noqa: E402
import movietext  # noqa: E402

needs_dump = pytest.mark.skipif(not build.ISO.exists(), reason="no dump in rom/")


@pytest.fixture(scope="module")
def built():
    original = build.read_file(build.ISO, build.PLAIN_PATH)
    expected = english.encoded(english.texts(use_marker=True))
    final, log = engine.patch(original, expected)
    return original, final, log, expected


def changed(data, at, new):
    return data[:at] + new + data[at + len(new):]


@needs_dump
def test_the_patched_executable_passes(built):
    original, final, log, expected = built
    assert audit.outside(audit.logged(log), audit.spans(original)) == []
    assert audit.layout_faults(original, final, expected) == []
    assert audit.reference_faults(original, audit.vacated(original)) == []


@needs_dump
def test_a_logged_write_outside_the_reviewed_places_is_rejected(built):
    original, _, log, expected = built
    patch = engine.Patch(original)
    patch.put(0x200, bytes([original[0x200] ^ 1]), "stray")
    assert audit.outside(audit.logged(patch.log()), audit.spans(original)) == [
        "stray writes 1 bytes at 0x200, outside the reviewed places"]
    final = built[1]
    assert audit.layout_faults(original, changed(final, 0x200, bytes([final[0x200] ^ 1])), expected) == [
        "1 bytes changed outside the reviewed places, first at 0x200"]


@needs_dump
def test_the_block_and_the_sections_behind_it_are_checked(built):
    original, final, _, expected = built
    end = 0x54 + struct.unpack_from("<I", final, 0x44)[0]
    assert audit.layout_faults(original, changed(final, engine.TAIL + 8, b"\1"), expected) == ["the .bss is not all zeros"]
    assert audit.layout_faults(original, changed(final, end + 8, bytes([final[end + 8] ^ 1])), expected) == [
        "the sections behind the segment are not the original's, moved"]
    at = audit.targets(final)["d0000"][1]
    faults = audit.layout_faults(original, changed(final, at, b"X"), expected)
    assert f"d0000: not its English at {at:#x}" in faults
    old = gametext.line_address(original, 0) + gametext.DELTA
    faults = audit.layout_faults(original, changed(final, gametext.LINE_TABLE, struct.pack("<I", old)), expected)
    assert f"d0000: points at {old - gametext.DELTA:#x}, not into the new block" in faults


@needs_dump
def test_a_second_reader_of_a_replaced_string_is_found(built):
    original = built[0]
    line = gametext.line_address(original, 5)
    at = 0x1D2000                                   # a data word nothing repoints
    other = changed(original, at, struct.pack("<I", line + gametext.DELTA))
    assert audit.reference_faults(other, audit.vacated(other)) == [
        f"the word at {at:#x} still points at the string at {line:#x}"]
    high, low = engine.hi_lo(line + gametext.DELTA)
    other = changed(original, 0x200, struct.pack("<II", 0x3C040000 | high, 0x24840000 | low))     # lui + addiu $a0
    assert audit.reference_faults(other, audit.vacated(other)) == [
        f"the code at 0x204 still loads the string at {line:#x}"]


@needs_dump
@pytest.mark.parametrize("name", engine.LOOPS)
def test_a_branch_into_a_replaced_loop_stops_the_patch(built, name):
    original, expected = built[0], built[3]
    start, end = engine.LOOPS[name][:2]
    target, at = start + 0x40, start - 0x200                                    # near enough for a branch
    for word in (0x10000000 | ((target - at - 4) // 4 & 0xFFFF),                # beq $zero, $zero
                 0x0C000000 | ((target + gametext.DELTA) >> 2 & 0x3FFFFFF)):    # jal
        other = changed(original, at, struct.pack("<I", word))
        assert engine.entries(other, start, end) == [at]
        with pytest.raises(ValueError, match="enters the replaced loop"):
            engine.patch(other, expected)


@needs_dump
def test_a_build_without_the_english_fonts_is_found():
    blobs, names = build.originals()
    old = blobs[names.index(build.FONT_PAK)]
    new = engine.patch_fonts(old)
    assert audit.pak_faults(build.FONT_PAK, old, new) == [] and audit.font_faults(build.FONT_PAK, old, new) == []
    lost = new[:0x40500] + old[0x40500:]
    assert len(audit.font_faults(build.FONT_PAK, old, lost)) == 2
    stray = changed(new, 0x50000, bytes([new[0x50000] ^ 1]))                 # the Japanese rows of the dialogue font
    assert audit.pak_faults(build.FONT_PAK, old, stray) == [
        f"{build.FONT_PAK}: 1 bytes changed outside the reviewed places, first at 0x50000"]


def test_a_damaged_cached_movie_is_not_reused(tmp_path):
    stamp, out = tmp_path / "x.key", tmp_path / "x.pms"
    out.write_bytes(b"checked movie")
    stamp.write_text(movietext.stamped("inputs", b"checked movie"))
    assert movietext.current(stamp, out, "inputs")
    out.write_bytes(b"checked movif")
    assert not movietext.current(stamp, out, "inputs")


@pytest.mark.skipif(not (ROOT / "work/dat/data/movie/end.pms").exists(), reason="needs the unpacked movies")
def test_changed_sound_and_timing_are_found():
    old = movie.source("end")
    assert movie.problems(old, old) == []
    packs = movie.packs(old)
    n, (pack, items) = next((n, p) for n, p in enumerate(packs) if any(s == 0xBD for s, *_ in p[1]))
    pay = next(pay for s, _, _, pay in items if s == 0xBD)
    at = n * movie.PACK + pay + 16
    assert movie.problems(old, changed(old, at, bytes([old[at] ^ 1]))) == ["an audio pack changed"]
    n, o = next((n, o) for n, (p, items) in enumerate(packs) if n > 10
                for s, o, *_ in items if s == 0xE0 and p[o + 7] & 0x80 and not any(x == 0xBF for x, *_ in items))
    at = n * movie.PACK + o + 9
    late = movie.ts(3, movie.pts_of(old[at:at + 5]) + 3003)
    assert movie.problems(old, changed(old, at, late)) == ["the video's timing changed"]
