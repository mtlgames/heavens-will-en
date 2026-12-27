"""mips.py: read the game's code (BOOT.BIN is linked at a fixed address, RAM = file offset + 0x8803FAC).

    python -X utf8 tools/mips.py f 0x88a1a70 [...]     disassemble the function holding each address
    python -X utf8 tools/mips.py callers 0x88a1a70     every jal/j to a function, and words holding its address
    python -X utf8 tools/mips.py refs 0x8a81180        every lui+low pair and data word that names an address

Addresses are RAM addresses; a value below 0x8000000 is taken as a file offset. Resolved lui pairs are annotated
with the address and, when it points at text, the string.
"""
import struct
import sys
from pathlib import Path

import capstone

sys.path.append(str(Path(__file__).resolve().parent))
from elfref import DELTA, ELF, TEXT, code_refs, data_refs  # noqa: E402

elf = ELF.read_bytes()


def word(off):
    return struct.unpack_from("<I", elf, off)[0]


def func_bounds(off):
    """File offsets [start, end) of the function around off: functions end in jr $ra + delay slot."""
    start = off
    while start > TEXT[0] and word(start - 8) != 0x03E00008:
        start -= 4
    end = off
    while end < TEXT[1] and word(end - 4) != 0x03E00008:
        end += 4
    return start, end + 4


def text_at(addr):
    off = addr - DELTA
    if not 0 <= off < len(elf):
        return ""
    raw = elf[off:off + 60].split(b"\0")[0]
    if len(raw) < 3:
        return ""
    try:
        s = raw.decode("cp932")
    except UnicodeDecodeError:
        return ""
    return repr(s) if s.isprintable() or "\n" in s else ""


def dis(off):
    start, end = func_bounds(off)
    md = capstone.Cs(capstone.CS_ARCH_MIPS, capstone.CS_MODE_MIPS32 +capstone.CS_MODE_LITTLE_ENDIAN)
    md.skipdata = True
    high = {}
    print(f"--- function {start + DELTA:#x} ({(end - start) // 4} instructions)")
    for ins in md.disasm(elf[start:end], start + DELTA):
        w = word(ins.address - DELTA)
        op, rs, rt, low = w >> 26, w >> 21 & 31, w >> 16 & 31, w & 0xFFFF
        note = ""
        if op == 15:
            high[rt] = low << 16
        elif rs in high and (op in (8, 9, 13) or 0x20 <= op <= 0x2E or op in (0x31, 0x39)):
            value = high[rs] + low - (0x10000 if low & 0x8000 and op != 13 else 0)
            note = f"  ; {value:#x} {text_at(value)}"
            if op < 0x28:
                high.pop(rt, None)
        print(f"{ins.address:x}  {ins.mnemonic} {ins.op_str}{note}")


def callers(addr):
    jal = 0x0C000000 | (addr >> 2 & 0x3FFFFFF)
    for off in range(TEXT[0], TEXT[1], 4):
        if word(off) in (jal, jal ^ 0x04000000):
            print(f"{off + DELTA:x} in {func_bounds(off)[0] + DELTA:x} {'jal' if word(off) == jal else 'j'}")
    refs(addr)


def refs(addr):
    off = addr - DELTA
    for at in data_refs(elf)[off]:
        print(f"data word at {at + DELTA:x}")
    for lui, low in code_refs(elf)[off]:
        print(f"code {low + DELTA:x} in {func_bounds(low)[0] + DELTA:x}")


def main():
    cmd, *args = sys.argv[1:]
    for a in args:
        v = int(a, 16)
        if v < 0x8000000:
            v += DELTA
        if cmd == "f":
            dis(v - DELTA)
        else:
            {"callers": callers, "refs": refs}[cmd](v)


if __name__ == "__main__":
    main()
