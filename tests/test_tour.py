"""The phase 8 tour (tools/tour.py): every movie text has a frame to be shot in, and a wrong frame is noticed."""
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools/debug")]
import credits  # noqa: E402
import movietext  # noqa: E402
import tour # noqa: E402


@pytest.mark.parametrize("name", [n for n in movietext.ALL if n != "op"])
def test_every_text_is_shot(name):
    if any(r["box"] == "movie" for r in movietext.rows(name)) and not (ROOT / f"work/mov/scan/{name}.json").exists():
        pytest.skip("needs tools/moviescan.py's scans")
    shots = tour.targets(name)
    shot = {i for ids in shots.values() for i in ids}
    for row in movietext.rows(name):
        if row["box"] == "credit":              # whole on the screen in one of the shots
            assert any(0 <= int(row["at"]) - credits.SPEED * f <= tour.H - 20 for f in shots), row["id"]
        else:
            assert row["id"] in shot


def test_every_movie_is_played():
    assert {name for _, names, _ in tour.RUNS.values() for name in names} == set(movietext.ALL)


def test_wrong_frame_fails():
    assert tour.in_step(("op", "100", "103", "logo", "1.2"))
    assert not tour.in_step(("op", "100", "120", "logo", "1.2"))
    assert not tour.in_step(("op", "100", "100", "logo", "9.0"))
    assert not tour.in_step(("op", "20", "-1", "logo", "99"))


def test_distance_finds_the_frame():
    frames = np.random.default_rng(1).integers(0, 255, (5, 27, 48), dtype=np.int16)
    big = np.repeat(np.repeat(np.repeat(frames[3][..., None], 3, 2), 10, 0), 10, 1).astype(np.uint8)
    assert tour.distance(big, frames).argmin() == 3
