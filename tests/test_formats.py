"""Facts about the original files that the tools rely on (docs/re/). Skipped without the unpacked disc (work/iso)."""
import re
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import datfile  # noqa: E402
import elfref  # noqa: E402

needs_disc = pytest.mark.skipif(not datfile.DAT.exists(), reason="disc not unpacked to work/iso")


@needs_disc
def test_every_dat_entry_has_a_name_and_fits():
    with open(datfile.DAT, "rb") as f:
        rows = datfile.table(f)
    assert len(rows) == len(datfile.names(datfile.ELF.read_bytes())) == 774
    end = datfile.DAT.stat().st_size
    at = rows[0][0]
    for sector, size in rows:
        assert sector == at, "files are stored back to back, each padded to a sector"
        at = sector + -(-size // datfile.SECTOR)
    assert at * datfile.SECTOR == end


@needs_disc
def test_every_line_is_said_by_a_script_command():
    """docs/re/text.md: 1895 pointers, each used by opcode 9 of the scripts; 730 script records."""
    elf = datfile.ELF.read_bytes()
    said = set()
    for at in range(0x1EB0C0, 0x1FFD30, 4):
        op, arg = struct.unpack_from("<2H", elf, at)
        if op == 9:
            said.add(arg)
    assert said == set(range(1895))
    starts = [struct.unpack_from("<I", elf, at)[0] - elfref.DELTA for at in range(0x1FFD30, 0x203625, 20)]
    assert len(starts) == len(set(starts)) == 730
    assert all(0x1EB0C0 <= s < 0x1FFD30 for s in starts)


@needs_disc
def test_the_only_digits_in_dialogue_are_command_zero():
    elf = datfile.ELF.read_bytes()
    runs = set()
    for at in range(0x1E9318, 0x1E9318 + 1895 * 4, 4):
        s = struct.unpack_from("<I", elf, at)[0] - elfref.DELTA
        assert 0x1D8368 <= s < 0x1E9318
        runs.update(re.findall(rb"[0-9]+", elf[s:elf.index(b"\0", s)]))
    assert runs == {b"0000"}
    assert struct.unpack_from("<2H", elf, 0x1EB0B8) == (1, 10)


@needs_disc
def test_dialogue_table_starts_with_the_first_line():
    elf = datfile.ELF.read_bytes()
    first, second = struct.unpack_from("<2I", elf, 0x1E9318)
    at = second - elfref.DELTA
    assert elf[at:elf.index(b"\0", at)].decode("cp932") == "私は被験者ＴＨＸ７０２１\nティアよ"
    assert elf[first - elfref.DELTA:].startswith("君は".encode("cp932"))
