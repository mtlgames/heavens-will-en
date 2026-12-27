"""The game-specific part of tools/batches.py: wrapping, the slow ellipsis, the box limits."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import batches  # noqa: E402

LINE = {"id": "d0000", "box": "dialogue", "jp": "怖い"}
SLOW_LINE = {"id": "d0001", "box": "dialogue", "jp": "君は[0000]・[0000]・[0000]・[0000]"}


def test_ready_wraps_only_what_needs_it():
    assert batches.ready("I'm scared.", LINE) == "I'm scared."
    long = "I can strengthen your weapon just by staying close to you, and that will help you destroy them."
    wrapped = batches.ready(long, LINE)
    assert wrapped.replace("\\n", " ") == long and len(wrapped.split("\\n")) == 2
    assert not batches.problems(LINE, wrapped, [])
    assert batches.ready("kept\\nas written", LINE) == "kept\\nas written"


def test_slow_ellipsis():
    assert batches.ready("You're…", SLOW_LINE) == "You're[0000].[0000].[0000]."
    assert not batches.problems(SLOW_LINE, batches.ready("You're…", SLOW_LINE), [])
    assert "slow ellipsis missing" in batches.problems(SLOW_LINE, "You're...", [])[0]
    assert "slow ellipsis added" in batches.problems(LINE, batches.ready("Scared…", LINE), [])[0]
    assert "slow ellipsis added" in batches.problems(SLOW_LINE, batches.ready("You're…you…", SLOW_LINE), [])[0]
    two = dict(SLOW_LINE, jp=SLOW_LINE["jp"] + "\\n僕の" + SLOW_LINE["jp"])
    assert "slow ellipsis missing" in batches.problems(two, batches.ready("You're…me", two), [])[0]
    assert not batches.problems(two, batches.ready("You're…me…", two), [])


def test_limits():
    assert any("px limit" in p for p in batches.problems(LINE, "W" * 60, []))
    assert any("the box holds 3" in p for p in batches.problems(LINE, "a\\nb\\nc\\nd", []))
    assert not batches.needs_english({"jp": "はい", "en": "", "box": "unused"})
