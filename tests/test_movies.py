"""The movie painter's rules (tools/movietext.py), without decoding a movie."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import movietext  # noqa: E402


def box(first, last):
    row = {"id": "x", "en": "Wake up."}
    return movietext.Box(row, {"first": first, "last": last, "box": (100, 50, 200, 34)})


def test_a_line_is_whole_before_its_box_closes():
    each = box(0, 100)
    typed = each.pace({f: f * 2 for f in range(101)})                   # the Japanese ends with the box
    assert typed[100 - movietext.READ] == 1
    assert typed[20] < 0.5


def test_a_flash_at_the_end_is_not_typing():
    each = box(0, 100)
    typed = each.pace({f: 190 if f == 100 else min(f * 2, 80) for f in range(101)})
    assert typed[41] == 1


def test_a_long_line_gets_two_lines_and_a_too_long_one_none():
    assert len(movietext.set_box("Wake up.", 200, 34)[0]) == 1
    assert len(movietext.set_box("You are now going to play a game.", 160, 34)[0]) == 2
    assert movietext.set_box("You are now going to play a survival game. " * 4, 160, 34) is None


@pytest.mark.skipif(not (ROOT / "work/mov/scan/close01.json").exists(), reason="needs tools/moviescan.py's scans")
def test_every_line_fits_its_box():
    assert movietext.fit() == 0
