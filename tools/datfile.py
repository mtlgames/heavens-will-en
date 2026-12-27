"""datfile.py: list and unpack PSP_GAME/USRDIR/data.dat.

data.dat starts with a table of (u32 sector, u32 size) pairs, sector * 2048 = offset in the file, up to the first
file's data. The file names are strings in the executable, in table order (docs/re/data-dat.md).

    python -X utf8 tools/datfile.py list
    python -X utf8 tools/datfile.py x work/dat
"""
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DAT = ROOT / "work/iso/PSP_GAME/USRDIR/data.dat"
ELF = ROOT / "work/iso/PSP_GAME/SYSDIR/BOOT.BIN"
SECTOR = 2048


def table(f):
    f.seek(0)
    first = struct.unpack("<I", f.read(4))[0]
    f.seek(0)
    head = f.read(first * SECTOR)
    rows = [struct.unpack_from("<II", head, i) for i in range(0, len(head), 8)]
    while rows and rows[-1] == (0, 0):
        rows.pop()
    return rows


def names(elf):
    return [m.group(1).decode("ascii") for m in re.finditer(rb"(data/[\x21-\x7e]+)\0", elf)]


def pack(blobs, head_sectors):
    """A data.dat image from the files' bytes in table order: the table, then each file padded to a sector. The table
    keeps head_sectors sectors (the original's first file offset) unless more entries need more."""
    head_sectors = max(head_sectors, -(-len(blobs) * 8 // SECTOR))
    out = bytearray(head_sectors * SECTOR)
    for i, blob in enumerate(blobs):
        struct.pack_into("<II", out, i * 8, len(out) // SECTOR, len(blob))
        out += blob
        out += bytes(-len(blob) % SECTOR)
    return out


def unpack(f):
    """(files' bytes in table order, head_sectors) of the data.dat open at f."""
    rows = table(f)
    blobs = []
    for sector, size in rows:
        f.seek(sector * SECTOR)
        blobs.append(f.read(size))
    return blobs, rows[0][0]


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "list"
    found = names(ELF.read_bytes())
    with open(DAT, "rb") as f:
        rows = table(f)
        print(f"# {len(rows)} entries, {len(found)} names", file=sys.stderr)
        for i, (sector, size) in enumerate(rows):
            name = found[i] if i < len(found) else f"unnamed/{i:04d}"
            f.seek(sector * SECTOR)
            if cmd == "x":
                out = Path(sys.argv[2]) / name
                if out.exists():
                    out = out.with_name(f"{out.name}.{i:04d}")
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_bytes(f.read(size))
            else:
                print(f"{i:4d} {sector:7d} {size:9d} {f.read(8).hex()} {name}")


if __name__ == "__main__":
    main()
