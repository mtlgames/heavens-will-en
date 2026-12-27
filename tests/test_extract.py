"""The text codec (gametext.py) and the extracted script (extract.py). Disc tests skip without the dump."""
import copy
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import extract  # noqa: E402
import gametext  # noqa: E402

needs_dump = pytest.mark.skipif(not build.ISO.exists(), reason="no dump in rom/")


@pytest.mark.parametrize("raw", [
    "君は".encode("cp932") + b"0000" + "・".encode("cp932") + b"\n" + "ティアよ".encode("cp932"),
    b"a[b]\\n\t\x80\x87\x40\xfa\x4a\x81",       # brackets, backslash, controls, bytes cp932 can't give back
])
def test_decode_then_encode_gives_the_bytes_back(raw):
    for commands in (False, True) if not any(0x30 <= b <= 0x39 for b in raw) else (True,):
        text = gametext.decode(raw, commands)
        assert "\n" not in text and "\t" not in text
        assert gametext.encode(text, commands) == raw


def test_digits_are_commands_in_dialogue_only():
    assert gametext.decode(b"0000", commands=True) == "[0000]"
    assert gametext.encode("%02d") == b"%02d"
    with pytest.raises(ValueError):
        gametext.encode("THX1", commands=True)


@pytest.fixture(scope="module")
def dump():
    return extract.executable(), extract.read_script()


@needs_dump
def test_script_roundtrips_and_covers_the_text(dump):
    elf, script = dump
    assert extract.roundtrip_errors(elf, script) == []
    assert extract.coverage_errors(elf, script) == []
    assert sum(r["id"].startswith("d") for rows in script.values() for r in rows) == gametext.LINES


@needs_dump
def test_the_check_sees_a_changed_line_and_a_missing_one(dump):
    elf, script = dump
    broken = copy.deepcopy(script)
    broken["system.tsv"] = [r for r in broken["system.tsv"] if r["id"] != "x1D228C"]
    broken["dialogue/c01_tia.tsv"][0]["jp"] += "。"
    gone = broken["dialogue/c01_tia.tsv"].pop(1)["id"]
    errors = "\n".join(extract.roundtrip_errors(elf, broken) + extract.coverage_errors(elf, broken))
    assert "does not encode to the original bytes" in errors
    assert f"line {int(gone[1:])}: not in script/" in errors
    assert "0x1d228c: Japanese string neither extracted nor in NOT_TEXT" in errors


def test_english_survives_a_rewrite(tmp_path, monkeypatch):
    rows = [dict.fromkeys(extract.FIELDS, "")]
    rows[0].update(id="x000001", jp="あ")
    monkeypatch.setattr(extract, "SCRIPT", tmp_path)
    monkeypatch.setattr(extract, "KEEP", tmp_path / "keep_jp.txt")
    monkeypatch.setattr(extract, "extracted", lambda elf: {"system.tsv": copy.deepcopy(rows)})
    extract.write(b"")
    path = tmp_path / "system.tsv"
    path.write_text(path.read_text(encoding="utf-8").replace("あ\t", "あ\tA"), encoding="utf-8")
    extract.write(b"")
    assert extract.read_script()["system.tsv"][0]["en"] == "A"
