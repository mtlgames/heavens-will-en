"""engine.py: the executable's side of the translation: the English text engine and the moved strings.

patch(elf, english) returns the patched plain ELF:
  - the one program segment grows past the .bss to hold a new block at 0x8A82700: the width tables and the strings;
  - the loops that draw dialogue and prompts are replaced by asm/*.s: one byte per character, variable width;
  - every reference to a translated string (pointer table word, lui + addiu pair) points at its English.
patch_fonts(pak) draws the English glyphs into the two font images of adventure.pak.
Every write goes through Patch.put, which checks the bytes it replaces and logs the write for romdiff.py.
"""
import re
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

import capstone
import keystone
from PIL import Image

import elfref
import engfont
import gametext
import gim

ROOT = Path(__file__).resolve().parents[1]
DELTA = gametext.DELTA                              # RAM address - file offset, also for the new block
PHDR = 0x34                                         # the only program header: file size at +16, memory size at +20
SEGMENT = (0x54, 0x203CF0, 0x27E700)                # file offset, bytes in the file, bytes in memory
TAIL = 0x203D44                                     # what follows the segment in the file: comment, section headers
BLOCK = SEGMENT[0] + SEGMENT[2]                     # file offset of the new block (RAM 0x8A82700)
SPARE = 0x200000                                    # the game leaves 3 MB unused between its heap and the RAM's end

DRAW_SPRITE = 0x8834D8C
LOOPS = {                                           # asm file: (first, end) file offsets, font, first cell
    "dialogue_loop.s": (0xA20E0, 0xA23C8, "dialogue", 896),
    "prompt_loop.s": (0xA1D70, 0xA1FE0, "prompt", 0),
}
# the prompts start 8 px further right: the Japanese started on the panel's very edge (addiu $a2, $zero, x)
PROMPT_X = (0xA076C, 100, 108)
PROMPT_TABLE = 0x1D233C                             # four pointers
# strings the code loads by address: string offset -> (lui offset, addiu offset)
PAIRS = {0x0AA724: (0x30AE0, 0x30AF4), 0x0B8154: (0x30B94, 0x30BC4)}
FONT_IMAGES = {"dialogue": (0x44680, 28), "prompt": (0x40500, 0)}       # offset in adventure.pak, first cell row

LONGEST = 250                                       # bytes: the game counts typed bytes in one byte and copies to 256


def hi_lo(address):
    """The immediates of a lui + addiu/lbu pair (the low half is signed)."""
    return (address + 0x8000) >> 16, address & 0xFFFF


class Patch:
    def __init__(self, elf):
        self.original, self.elf, self.writes = bytes(elf), bytearray(elf), []

    def put(self, at, data, by, expect=None):
        """Write data at a file offset of the original executable. expect: what the original must hold there."""
        old = self.original[at:at + len(data)]
        if expect is not None and old != expect:
            raise ValueError(f"{by}: {old.hex()} at {at:#x}, expected {expect.hex()}")
        for start, size, other in self.writes:
            if at < start + size and start < at + len(data):
                raise ValueError(f"{by} at {at:#x} overwrites {other}")
        self.writes.append((at, len(data), by))
        self.elf[at:at + len(data)] = data

    def log(self):
        return "".join(f"{at:X} {self.original[at:at + size].hex()} {self.elf[at:at + size].hex()} "
                       f"{by.replace(' ', '_')}\n" for at, size, by in sorted(self.writes))


def assemble(name, address, symbols):
    source = (ROOT / "asm" / name).read_text(encoding="utf-8")
    lines = [line.split("#")[0].strip() for line in source.splitlines()]
    lines = [line for line in lines if line]
    for symbol, value in symbols.items():
        lines = [re.sub(rf"\b{symbol}\b", hex(value), line) for line in lines]
    code, _ = keystone.Ks(keystone.KS_ARCH_MIPS, keystone.KS_MODE_MIPS32).asm("\n".join(lines), address)
    code = bytes(code)
    wanted = [line for line in lines if not line.endswith(":") and not line.startswith(".")]
    if len(code) != 4 * len(wanted):
        raise ValueError(f"{name}: {len(code) // 4} instructions from {len(wanted)} source lines")
    return code


def disassemble(code, address):
    md = capstone.Cs(capstone.CS_ARCH_MIPS, capstone.CS_MODE_MIPS32)
    return [f"{i.address:x} {i.mnemonic} {i.op_str}".strip() for i in md.disasm(code, address)]


class Block:
    """The new block at the end of the segment: equal data is stored once, each item 4-aligned."""
    def __init__(self):
        self.data, self.at = bytearray(), {}

    def add(self, item):
        if item not in self.at:
            self.data += bytes(-len(self.data) % 4)
            self.at[item] = BLOCK + len(self.data) + DELTA
            self.data += item
        return self.at[item]


def grow(elf, block):
    """The ELF with `block` appended to its segment, past the .bss, whose bytes are now in the file as zeros."""
    start, in_file, in_memory = SEGMENT
    assert struct.unpack_from("<2I", elf, PHDR + 16) == (in_file, in_memory) and start + in_file == TAIL
    block = bytes(block) + bytes(-len(block) % 16)
    size = in_memory + len(block)
    out = bytearray(elf[:TAIL]) + bytes(in_memory - in_file) + block
    moved = len(out) - TAIL
    struct.pack_into("<2I", out, PHDR + 16, size, size)
    out += elf[TAIL:]
    headers = struct.unpack_from("<I", elf, 0x20)[0] + moved
    struct.pack_into("<I", out, 0x20, headers)
    entry, count = struct.unpack_from("<2H", elf, 0x2E)
    for i in range(count):
        at = headers + i * entry + 16
        offset, = struct.unpack_from("<I", out, at)
        if offset > TAIL:
            struct.pack_into("<I", out, at, offset + moved)
    return bytes(out)


def entries(elf, start, end):
    """Where the program enters (start, end) from outside: branches, jumps and calls, words and lui + low pairs that
    hold an address in it. Entering at `start` itself is fine, the new code begins there."""
    inside = range(start + 4, end)
    out = []
    for at, (word,) in zip(range(elfref.TEXT[0], elfref.TEXT[1], 4),
                           struct.iter_unpack("<I", elf[elfref.TEXT[0]:elfref.TEXT[1]])):
        if start <= at < end:
            continue
        op, rs, rt = word >> 26, word >> 21 & 31, word >> 16 & 31
        if op in (2, 3):
            target = (((at + DELTA) & 0xF0000000) | (word & 0x3FFFFFF) << 2) - DELTA
        elif op in (4, 5, 6, 7, 20, 21, 22, 23) or op == 1 and rt in (0, 1, 2, 3, 16, 17, 18, 19) \
                or op in (0x10, 0x11, 0x12) and rs == 8:
            target = at + 4 + 4 * ((word & 0xFFFF) - ((word & 0x8000) << 1))
        else:
            continue
        if target in inside:
            out.append(at)
    words = struct.iter_unpack("<I", elf[elfref.DATA[0]:elfref.DATA[1] - (elfref.DATA[1] - elfref.DATA[0]) % 4])
    out += [elfref.DATA[0] + 4 * i for i, (word,) in enumerate(words) if word - DELTA in inside]
    out += [low for target, users in elfref.code_refs(elf).items() if target in inside
            for lui, low in users if not start <= lui < end]
    return sorted(out)


def patch(elf, english):
    """(patched ELF, write log). english: {"lines": {number: bytes}, "strings": {file offset: bytes}}, without NULs."""
    p, block = Patch(elf), Block()
    for name, (start, end, font, first_cell) in LOOPS.items():
        if found := entries(elf, start, end):
            raise ValueError(f"{name}: the code enters the replaced loop from {', '.join(hex(a) for a in found[:8])}")
        high, low = hi_lo(block.add(engfont.width_table(font)))
        code = assemble(name, start + DELTA, {"WIDTHS_HI": high, "WIDTHS_LO": low - (low >> 15 << 16),
                                              "FIRST_CELL": first_cell, "DRAW_SPRITE": DRAW_SPRITE})
        if start + len(code) > end:
            raise ValueError(f"{name}: {len(code)} bytes in a space of {end - start}")
        p.put(start, code.ljust(end - start, b"\0"), name)

    at, old, new = PROMPT_X
    p.put(at, struct.pack("<I", 0x24060000 | new), "prompt x", struct.pack("<I", 0x24060000 | old))

    def pointer(slot, old, text, by):
        if len(text) > LONGEST:
            raise ValueError(f"{by}: {len(text)} bytes, the game takes {LONGEST}")
        p.put(slot, struct.pack("<I", block.add(text + b"\0")), by, struct.pack("<I", old + DELTA))

    for line, text in english["lines"].items():
        pointer(gametext.LINE_TABLE + 4 * line, gametext.line_address(elf, line), text, f"d{line:04d}")
    prompts = sorted(at for at, box in gametext.SYSTEM.items() if box == "prompt")
    for at, text in english["strings"].items():
        if at in prompts:
            pointer(PROMPT_TABLE + 4 * prompts.index(at), at, text, f"x{at:06X}")
            continue
        for offset, new, old in zip(PAIRS[at], hi_lo(block.add(text + b"\0")), hi_lo(at + DELTA)):
            p.put(offset, struct.pack("<H", new), f"x{at:06X}", struct.pack("<H", old))

    # wipe the Japanese nothing points at any more
    kept = {gametext.line_address(elf, n) for n in range(gametext.LINES) if n not in english["lines"]}
    gone = {gametext.line_address(elf, n) for n in english["lines"]} - kept
    for at in sorted(gone | set(english["strings"])):
        p.put(at, bytes(len(gametext.string(elf, at))), "wipe")
    if len(block.data) > SPARE:
        raise ValueError(f"the new block is {len(block.data)} bytes")
    return grow(bytes(p.elf), block.data), p.log()


def patch_fonts(pak):
    """Only the English cells' bytes change: the images are 4 bits a pixel in 8-row strips, and a cell row is two."""
    out = bytearray(pak)
    for font, (at, first_row) in FONT_IMAGES.items():
        data = bytes(pak[at:at + struct.unpack_from("<I", pak, at + 0x14)[0] + 16])
        image = gim.parse(data)[0]
        sheet = Image.open(engfont.SHEETS / f"{font}.png").convert("RGBA")
        assert (image.fmt, image.swz, image.w) == (4, 1, sheet.width)
        palette = gim.palette(data, image)
        # the index the game's own empty pixels have (the last cell is empty in both images)
        clear = data[image.pix_end - 1] & 15
        assert palette[clear][3] == 0
        nearest, pixels = {}, list(struct.iter_unpack("4B", sheet.tobytes()))
        for r, g, b, a in set(pixels):
            nearest[r, g, b, a] = clear if a == 0 else min(
                (i for i in range(16) if palette[i][3]),
                key=lambda i: sum((p * a - q * palette[i][3]) ** 2 for p, q in zip((r, g, b), palette[i])) / 255 ** 2
                + 3 * (a - palette[i][3]) ** 2)
        index = [nearest[p] for p in pixels]
        packed = bytes(low | high << 4 for low, high in zip(index[::2], index[1::2]))
        row_bytes = sheet.width // 2
        start = at + image.pix + first_row * engfont.CELL * row_bytes
        out[start:start + len(packed)] = gim.swizzle(packed, row_bytes, sheet.height)
    return bytes(out)


def sign(elf):
    """The signed EBOOT.BIN of a plain ELF, decrypted again to prove it holds the same program."""
    with tempfile.TemporaryDirectory() as folder:
        plain, signed, back = (Path(folder) / n for n in ("plain.elf", "EBOOT.BIN", "back.elf"))
        plain.write_bytes(elf)
        # pyeboot prints from C, so it runs in a process of its own
        script = "import sys, pyeboot; pyeboot.sign(sys.argv[1], sys.argv[2], '1'); pyeboot.decrypt(sys.argv[2], sys.argv[3])"
        subprocess.run([sys.executable, "-c", script, str(plain), str(signed), str(back)], check=True,
                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
        if back.read_bytes()[:len(elf)] != elf:
            raise ValueError("the signed EBOOT does not decrypt to the patched executable")
        return signed.read_bytes()
