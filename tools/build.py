"""build.py: build build/heavens-will_en.iso from rom/Heavens Will.iso (docs/re/README.md for the formats).

    python -X utf8 tools/build.py [--out FILE]
    python -X utf8 tools/build.py --identity      # no edits: the output must be the dump, byte for byte

The build unpacks data.dat from the dump, swaps in the changed files, repacks it and writes it back into a copy of
the image. Nothing is translated yet, so `replacements()` is empty."""
import argparse
import filecmp
import io
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import check_rom  # noqa: E402
import datfile  # noqa: E402
import iso9660  # noqa: E402

ISO = ROOT / "rom" / "Heavens Will.iso"
OUT = ROOT / "build" / "heavens-will_en.iso"
IDENTITY_OUT = ROOT / "work" / "identity" / "identity.iso"
DAT_PATH = "/PSP_GAME/USRDIR/data.dat"


def read_file(iso, path):
    with open(iso, "rb") as f:
        for name, lba, size, _ in iso9660.listing(f):
            if name == path:
                f.seek(lba * 2048)
                return f.read(size)
    raise ValueError(f"{path}: not in {iso}")


def replacements():
    """{data.dat entry index: new bytes}."""
    return {}


def build(out, changed):
    blobs, head_sectors = datfile.unpack(io.BytesIO(read_file(ISO, DAT_PATH)))
    for index, data in changed.items():
        blobs[index] = data
    out.parent.mkdir(parents=True, exist_ok=True)
    iso9660.patch(str(ISO), str(out), {DAT_PATH: datfile.pack(blobs, head_sectors)})


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--identity", action="store_true", help="build with no edits and compare with rom.sha1")
    args = ap.parse_args()
    check_rom.check()
    out = args.out or (IDENTITY_OUT if args.identity else OUT)
    build(out, {} if args.identity else replacements())
    print(f"built {out} ({out.stat().st_size} bytes)")
    if args.identity:
        if not filecmp.cmp(out, ISO, shallow=False):   # check_rom proved ISO matches rom.sha1
            sys.exit(f"identity build differs from the dump: compare {out} with {ISO}")
        out.unlink()
        print("identity: byte-identical to the dump; removed the copy")


if __name__ == "__main__":
    main()
