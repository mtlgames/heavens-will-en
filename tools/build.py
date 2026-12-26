"""build.py: build build/heavens-will_en.iso from rom/Heavens Will.iso (docs/re/README.md for the formats).

    python -X utf8 tools/build.py [--out FILE]

Nothing is translated yet, so the output is a plain copy of the dump. Phase 3 adds the data.dat repack."""
import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import check_rom  # noqa: E402

ISO = ROOT / "rom" / "Heavens Will.iso"
OUT = ROOT / "build" / "heavens-will_en.iso"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args()
    check_rom.check()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ISO, args.out)
    print(f"built {args.out} ({args.out.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
