"""The repack side of the build: data.dat's packer on made-up files, then the identity build of the whole image
(`python -X utf8 tools/build.py --identity` by hand)."""
import filecmp
import io
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import datfile  # noqa: E402

needs_disc = pytest.mark.skipif(not datfile.DAT.exists(), reason="disc not unpacked to work/iso")
needs_dump = pytest.mark.skipif(not build.ISO.exists(), reason="no dump in rom/")


def test_pack_then_unpack_gives_the_same_files():
    blobs = [b"a" * 2048, b"b", b"c" * 4097]
    dat = datfile.pack(blobs, 8)
    assert len(dat) == (8 + 1 + 1 + 3) * 2048
    assert datfile.unpack(io.BytesIO(dat)) == (blobs, 8)


def test_the_table_grows_when_the_entries_need_more_than_the_original_head():
    blobs = [b"x"] * 257
    assert datfile.unpack(io.BytesIO(datfile.pack(blobs, 1))) == (blobs, 2)


@needs_disc
def test_repacked_data_dat_is_byte_identical():
    with open(datfile.DAT, "rb") as f:
        blobs, head_sectors = datfile.unpack(f)
        f.seek(0)
        original = f.read()
    assert datfile.pack(blobs, head_sectors) == original


@needs_dump
def test_the_build_with_no_edits_is_the_dump():
    out = build.IDENTITY_OUT.with_name("test.iso")
    try:
        build.build(out, {})
        assert filecmp.cmp(out, build.ISO, shallow=False)
    finally:
        out.unlink(missing_ok=True)
