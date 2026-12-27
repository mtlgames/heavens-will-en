"""Phase 6's checks catch what they are for: a half-redrawn picture, a line missing from the story chapters."""
import re
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import batches  # noqa: E402
import build  # noqa: E402
import check_translated  # noqa: E402
import conversations as talk  # noqa: E402
import extract  # noqa: E402
import gametext  # noqa: E402
import movietext  # noqa: E402
import stills  # noqa: E402

needs_dump = pytest.mark.skipif(not build.ISO.exists(), reason="needs the dump")


def pictures(key, monkeypatch, without=()):
    """(original, current redraw, the redraw made without some labels), as the game would show them."""
    data = stills.original(key)
    every = stills.labels()

    def drawn():
        old = stills.picture(data)
        return stills.picture(stills.encoded(data, stills.redraw(key, old.copy()) or old))
    whole = drawn()
    monkeypatch.setattr(stills, "labels", lambda: [row for row in every if row["id"] not in without])
    part = drawn()
    monkeypatch.undo()
    return stills.picture(data), whole, part


def test_a_space_follows_an_ellipsis_and_it_has_three_dots():
    texts = [(row["id"], row["en"]) for rows in gametext.read_script().values() for row in rows]
    texts += [(row["id"], row["en"]) for name in movietext.STORY for row in movietext.rows(name)]
    for name, text in texts:
        text = (text or "").replace("[0000]", "").replace("\\n", "\n")
        assert not re.search(r"[A-Za-z]\.\.\.[A-Za-z]|\.{4}", text), name


@needs_dump
@pytest.mark.parametrize("key, label", [("000_0", "g0001"), ("150_0", "g0031"), ("259_C0F00", "g0026")])
def test_a_label_left_japanese_is_found(key, label, monkeypatch):
    old, whole, part = pictures(key, monkeypatch, {label})
    regions = stills.regions(key)
    assert check_translated.faults(regions, old, whole, whole) == []
    assert check_translated.faults(regions, old, whole, part) == [f"{label} as in the original"]


@needs_dump
def test_a_stale_label_and_a_change_outside_are_found():
    regions = [("a", (0, 0, 2, 2)), ("b", (4, 0, 2, 2))]
    import numpy as np
    old, want = np.zeros((4, 8, 4), np.uint8), np.zeros((4, 8, 4), np.uint8)
    want[:2, :2] = want[:2, 4:6] = 9
    new = want.copy()
    new[0, 4] = 5
    new[3, 7] = 1
    assert check_translated.faults(regions, old, want, new) == ["b not the current redraw",
                                                                "1 pixels changed outside the labels"]


def test_the_survey_and_the_label_list_agree(monkeypatch):
    survey = {k: v for k, v in check_translated.wanted().items() if v != ["movie"]}
    assert [f for key, labels in survey.items() for f in check_translated.unlisted(key, labels)] == []
    every = stills.labels()
    monkeypatch.setattr(stills, "labels", lambda: every[1:])
    assert check_translated.unlisted("000_0", survey["000_0"]) == ["g0001 not in gfx/labels.tsv"]


def say(*lines):
    return [(talk.SAY, [n, who, 1, 0, 0]) for n, who in lines]


def test_labels_of_a_branching_script():
    script = [*say((1, 0)), (talk.IF_WITH, [4, 24, 61, 0, 0]), *say((2, 11)), (talk.JUMP, [5, 0, 0, 0, 0]),
              *say((3, 24)), (talk.CHOICE, [0] * 5), (talk.JUMP, [8, 0, 0, 0, 0]), (talk.JUMP, [10, 0, 0, 0, 0]),
              *say((4, 11)), (talk.JUMP, [13, 0, 0, 0, 0]), *say((5, 11)), (talk.IF_WITHOUT, [13, 24, 61, 0, 0]),
              *say((6, 24)), (talk.END, [0] * 5)]
    choice = "the player chooses: take this EO along (YES) or refuse (NO)"
    assert talk.parts(script) == [
        (1, "Ness"), "only if Erica is not in the party", (2, "Sally"), "only if Erica is in the party", (3, "Erica"),
        choice, "only if the player answers YES", (4, "Sally"), "only if the player answers NO", (5, "Sally"),
        "only if the player answers NO and Erica is in the party", (6, "Erica")]


@needs_dump
def test_the_chapters_hold_every_line_the_game_says(tmp_path):
    assert batches.chapters(ROOT / "docs/synopsis.md", tmp_path) == 0
    text = "".join(p.read_text(encoding="utf-8") for p in sorted(tmp_path.glob("*.txt")))
    names = talk.NAMES
    said = Counter((f"d{line:04d}", names[who]) for *_, lines in gametext.records(extract.executable()) for line, who in lines)
    assert Counter(re.findall(r"^>> (d\d{4}) \| (\w+) \|", text, re.M)) == said and said.total() == 2502
    heath = text.split("# Heath: return visit")[1].split("\n# ")[0]
    assert re.findall(r"^>> (d\d{4})", heath, re.M) == ["d0070", "d0042", "d0066", "d0067", "d0068", "d0069"]
    assert heath.index("answers YES") < heath.index("d0066") < heath.index("answers NO") < heath.index("d0067")
