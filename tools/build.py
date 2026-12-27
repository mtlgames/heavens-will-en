"""build.py: build build/heavens-will_en.iso from rom/Heavens Will.iso (docs/re/README.md for the formats).

    python -X utf8 tools/build.py [--out FILE]
    python -X utf8 tools/build.py --identity      # no edits: the output must be the dump, byte for byte
    python -X utf8 tools/build.py --marker        # every string shows its id and filler -> build/marker.iso
    python -X utf8 tools/build.py --qa d0001=text # one string's text for this build only (repeatable)

The build unpacks data.dat from the dump, swaps in the changed files, repacks it and writes it back into a copy of
the image, with the patched and signed executable. The English movies are kept in work/mov/en and made again only when
their text or painter changed (about 5 minutes for all seven). build/writes.txt logs every write to the executable,
build/strings.tsv the RAM address of every string."""
import argparse
import filecmp
import io
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import check_rom  # noqa: E402
import datfile  # noqa: E402
import english  # noqa: E402
import iso9660  # noqa: E402

ISO = ROOT / "rom" / "Heavens Will.iso"
OUT = ROOT / "build" / "heavens-will_en.iso"
MARKER_OUT = ROOT / "build" / "marker.iso"
IDENTITY_OUT = ROOT / "work" / "identity" / "identity.iso"
DAT_PATH = "/PSP_GAME/USRDIR/data.dat"
PLAIN_PATH = "/PSP_GAME/SYSDIR/BOOT.BIN"        # the executable, not encrypted; the game boots EBOOT.BIN
BOOT_PATH = "/PSP_GAME/SYSDIR/EBOOT.BIN"
FONT_PAK = "data/adventure/adventure.pak"       # holds both font images


def read_file(iso, path):
    with open(iso, "rb") as f:
        for name, lba, size, _ in iso9660.listing(f):
            if name == path:
                f.seek(lba * 2048)
                return f.read(size)
    raise ValueError(f"{path}: not in {iso}")


def originals():
    """(files' bytes, their names) of the dump's data.dat."""
    return datfile.unpack(io.BytesIO(read_file(ISO, DAT_PATH)))[0], datfile.names(read_file(ISO, PLAIN_PATH))


def build(out, texts=None, log=None):
    """texts: {id: script text}; None changes nothing at all (the identity build)."""
    blobs, head_sectors = datfile.unpack(io.BytesIO(read_file(ISO, DAT_PATH)))
    files = {}
    if texts is not None:
        import engine                           # needs keystone, capstone, Pillow and pyeboot
        import movietext                        # needs numpy, opencv-python, ffmpeg; work/dat and work/mov/scan
        import stills
        original = read_file(ISO, PLAIN_PATH)
        names = datfile.names(original)
        entry = names.index(FONT_PAK)
        blobs[entry] = engine.patch_fonts(blobs[entry])
        stills.apply(blobs, names)
        files |= stills.disc_files(lambda path: read_file(ISO, path))
        stills.save_icon(blobs, names, files[stills.DISC["ICON0.PNG"]])
        for name in movietext.ALL:
            i, movie = names.index(f"data/movie/{name}.pms"), movietext.finished(name)
            if len(movie) != len(blobs[i]):
                raise ValueError(f"{name}: {len(movie)} bytes, the original has {len(blobs[i])}")
            blobs[i] = movie
        elf, writes = engine.patch(original, english.encoded(texts))
        files[BOOT_PATH] = engine.sign(elf)
        if log:
            log.parent.mkdir(parents=True, exist_ok=True)
            log.write_text(writes, encoding="utf-8", newline="\n")
            import audit
            places = {name: at + audit.gametext.DELTA for name, (_, at) in audit.targets(elf).items()}
            log.with_name("strings.tsv").write_text("".join(f"{name}\t{at:X}\n" for name, at in places.items()),
                                                    encoding="utf-8", newline="\n")
    files[DAT_PATH] = datfile.pack(blobs, head_sectors)
    out.parent.mkdir(parents=True, exist_ok=True)
    iso9660.patch(str(ISO), str(out), files)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--identity", action="store_true", help="build with no edits and compare with rom.sha1")
    ap.add_argument("--marker", action="store_true", help="every string is its id and filler text")
    ap.add_argument("--qa", action="append", default=[], metavar="ID=TEXT", help="this string's text, script syntax")
    args = ap.parse_args()
    check_rom.check()
    out = args.out or (IDENTITY_OUT if args.identity else MARKER_OUT if args.marker else OUT)
    if args.identity:
        build(out)
    else:
        build(out, english.texts(args.marker, args.qa), out.parent / "writes.txt" if out == OUT else None)
    print(f"built {out} ({out.stat().st_size} bytes)")
    if args.identity:
        if not filecmp.cmp(out, ISO, shallow=False):   # check_rom proved ISO matches rom.sha1
            sys.exit(f"identity build differs from the dump: compare {out} with {ISO}")
        out.unlink()
        print("identity: byte-identical to the dump; removed the copy")


if __name__ == "__main__":
    main()
