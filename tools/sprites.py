"""sprites.py: which part of which picture does the code draw, and where on the screen?

    python -X utf8 tools/sprites.py            every sprite draw with the arguments that are constants
    python -X utf8 tools/sprites.py 144 160    only the draws whose area of the picture holds this point (u, v)

The game's sprite calls take (x, y, w, h, u, v, picture w, picture h, colour...). `?` is a value the code computes."""
import struct
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
from elfref import DELTA, ELF, TEXT  # noqa: E402

DRAWS = (0x8834D8C, 0x8835684)
NAMES = {4: "x", 5: "y", 6: "w", 7: "h", 8: "u", 9: "v", 10: "uw", 11: "vh"}
STORES = {0x28, 0x29, 0x2B, 0x39, 1, 2, 4, 5, 6, 7, 20, 21, 22, 23}     # and branches: they set no register


def signed(v):
    return v - 0x10000 if v & 0x8000 else v


def step(op, regs):
    """Run one instruction on the registers whose value is known."""
    kind, rs, rt, rd, imm = op >> 26, op >> 21 & 31, op >> 16 & 31, op >> 11 & 31, op & 0xFFFF
    a, b = regs.get(rs), regs.get(rt)
    if kind in (8, 9):
        regs[rt] = None if a is None else a + signed(imm)
    elif kind == 13:
        regs[rt] = None if a is None else a | imm
    elif kind == 15:
        regs[rt] = imm << 16
    elif kind == 0:
        known = op & 63 in (0x21, 0x25) and a is not None and b is not None
        regs[rd] = (a + b if op & 63 == 0x21 else a | b) if known else None
    elif kind == 3:                                     # a call: only the saved registers survive
        for r in (*range(2, 16), 24, 25):
            regs[r] = None
    elif kind not in STORES:
        regs[rt] = None
    regs[0] = 0


def draws():
    """(address of the call, {argument: value or None})"""
    elf = ELF.read_bytes()
    words = struct.unpack_from(f"<{(TEXT[1] - TEXT[0]) // 4}I", elf, TEXT[0])
    calls = {0x0C000000 | (at & 0xFFFFFFF) >> 2 for at in DRAWS}
    regs, pending = {0: 0}, None
    for i, op in enumerate(words):
        if op >> 26 == 3:
            pending = i
            continue
        step(op, regs)
        if pending is not None:                         # the delay slot runs before the call
            if words[pending] in calls:
                yield TEXT[0] + pending * 4 + DELTA, {name: regs.get(r) for r, name in NAMES.items()}
            step(words[pending], regs)
            pending = None
        elif i and words[i - 1] == 0x03E00008:
            regs = {0: 0}


def main():
    point = list(map(int, sys.argv[1:3]))
    for at, args in draws():
        if point:
            if None in (args["u"], args["v"], args["uw"], args["vh"]):
                continue
            if not (args["u"] <= point[0] < args["u"] + args["uw"] and args["v"] <= point[1] < args["v"] + args["vh"]):
                continue
        print(f"{at:x}", " ".join(f"{name}={'?' if v is None else v}" for name, v in args.items()))


if __name__ == "__main__":
    main()
