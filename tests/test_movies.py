"""The movie painter's rules (tools/movietext.py), without decoding a movie."""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import movie  # noqa: E402
import movietext  # noqa: E402


def box(first, last):
    row = {"id": "x", "en": "Wake up."}
    return movietext.Box(row, {"first": first, "last": last, "box": (100, 50, 200, 34)})


def test_a_line_is_whole_before_its_box_closes():
    each = box(0, 100)
    typed = each.pace({f: f * 2 for f in range(101)})                   # the Japanese ends with the box
    assert typed[100 - movietext.READ] == 1
    assert typed[20] < 0.5


def test_a_line_that_starts_late_is_whole_for_a_second():
    typed = box(0, 44).pace({f: max(f - 10, 0) * 2 for f in range(45)})
    assert sum(v == 1 for v in typed.values()) == movietext.READ + 1


def test_a_box_too_short_to_type_in_shows_its_line_at_once():
    each = box(0, 25)
    typed = each.pace({f: max(f - 6, 0) * 2 for f in range(26)})
    assert list(typed.values()) == [1] * 26 and each.early > each.last


@pytest.mark.parametrize("name", movietext.STORY)
def test_every_line_can_be_read_for_a_second(name):
    """The schedules the shipped movies were painted with. A box on screen for less than a second is whole all along."""
    path = movietext.OUT / f"{name}.json"
    if not path.exists():
        pytest.skip("needs tools/movietext.py make")
    holds = json.loads(path.read_text(encoding="utf-8"))
    assert holds.keys() == {r["id"] for r in movietext.rows(name) if r["box"] == "movie"}
    assert {i: h for i, h in holds.items() if h[1] < min(movietext.READ, h[0])} == {}


def readable(name):
    """{id: [is the whole line dark on its ground?, for each frame of its track]}, seen in the encoded movie."""
    boxes = [movietext.Box(*pair) for pair in movietext.boxes(name)]
    letters = [movietext.typed((b.rect[2] - 2 * movietext.SKIN, b.rect[3] - 2 * movietext.SKIN), 6, b.lines, b.face,
                               b.bases, 1) > 0.9 for b in boxes]
    out = {b.row["id"]: [] for b in boxes}
    for f, picture in enumerate(movie.frames((movietext.OUT / f"{name}.pms").read_bytes())):
        for b, full in zip(boxes, letters):
            if b.first <= f <= b.last:
                area = picture[b.inside].mean(2)
                out[b.row["id"]].append((area[full] < 0.55 * np.median(area)).mean() > 0.8)
    return out


def test_every_line_is_seen_for_a_second():
    if not all((movietext.OUT / f"{name}.pms").exists() for name in movietext.STORY):
        pytest.skip("needs tools/movietext.py make")
    with ThreadPoolExecutor(4) as pool:                                 # ffmpeg does the work
        seen = {i: s for movie_ in pool.map(readable, movietext.STORY) for i, s in movie_.items()}
    assert len(seen) == 256
    assert {i: (sum(s), len(s)) for i, s in seen.items() if sum(s) < min(movietext.READ, len(s))} == {}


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
