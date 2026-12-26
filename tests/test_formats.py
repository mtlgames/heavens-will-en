"""Facts about the original files that the tools rely on (docs/re/). Skipped without the unpacked disc (work/iso)."""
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
def test_dialogue_table_starts_with_the_first_line():
    elf = datfile.ELF.read_bytes()
    first, second = struct.unpack_from("<2I", elf, 0x1E9318)
    at = second - elfref.DELTA
    assert elf[at:elf.index(b"\0", at)].decode("cp932") == "私は被験者ＴＨＸ７０２１\nティアよ"
    assert elf[first - elfref.DELTA:].startswith("君は".encode("cp932"))
