"""elfref.py: find what references each address in the game's executable (docs/re/executable.md).

The ELF is linked at a fixed address (RAM = file offset + DELTA) and ships without relocations, so references are found
by value: 32-bit words in .data, and lui + addiu/ori/load pairs in .text.

    python -X utf8 tools/elfref.py 0x1d8384 0xb8154     (file offsets: prints every reference)
    python -X utf8 tools/elfref.py --strings            (reference counts for work/re/elf_strings.txt)
"""
import struct
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ELF = ROOT / "work/iso/PSP_GAME/SYSDIR/BOOT.BIN"
DELTA = 0x8803FAC
TEXT = (0x54, 0xA72EC)
DATA = (0xA8500, 0x203D44)
LOW_USERS = {8, 9, 13, *range(0x20, 0x2F), 0x31, 0x39}


def data_refs(elf):
    """{target file offset: [offset of the word]}"""
    refs = defaultdict(list)
    for at in range(DATA[0], DATA[1] - 3, 4):
        v = struct.unpack_from("<I", elf, at)[0] - DELTA
        if TEXT[0] <= v < DATA[1]:
            refs[v].append(at)
    return refs


def code_refs(elf, reach=48):
    """{target file offset: [(lui offset, low-half offset)]}: each lui followed to its users, within reach instructions."""
    words = struct.unpack_from(f"<{(TEXT[1] - TEXT[0]) // 4}I", elf, TEXT[0])
    refs = defaultdict(list)
    for i, w in enumerate(words):
        if w >> 26 != 15 or not 0x880 <= w & 0xFFFF <= 0x8A8:     # up to the end of .bss, 0x8A826AC
            continue
        reg, high = w >> 16 & 31, (w & 0xFFFF) << 16
        for j in range(i + 1, min(i + reach, len(words))):
            u = words[j]
            op, rs, rt = u >> 26, u >> 21 & 31, u >> 16 & 31
            if op in LOW_USERS and rs == reg:
                low = u & 0xFFFF
                v = high + low - (0x10000 if low & 0x8000 and op != 13 else 0) - DELTA
                refs[v].append((TEXT[0] + i * 4, TEXT[0] + j * 4))
                if rt == reg and op in (8, 9, 13):
                    break
            elif op == 15 and rt == reg:
                break
    return refs


def main():
    elf = ELF.read_bytes()
    dref, cref = data_refs(elf), code_refs(elf)
    if sys.argv[1:] == ["--strings"]:
        count = defaultdict(int)
        for line in (ROOT / "work/re/elf_strings.txt").read_text(encoding="utf-8").splitlines():
            at, _, text = line.split("\t")
            key = len(dref[int(at, 16)]), len(cref[int(at, 16)])
            count[key] += 1
            if key == (0, 0):
                print("unreferenced", at, text[:60])
        for key, n in sorted(count.items()):
            print("data refs, code refs", key, n)
        return
    for a in sys.argv[1:]:
        v = int(a, 16)
        print(a, "data", [hex(x) for x in dref[v]], "code", [(hex(x), hex(y)) for x, y in cref[v]])


if __name__ == "__main__":
    main()
