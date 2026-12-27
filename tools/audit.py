"""audit.py: what check_insert.py compares the built executable and archive with, stated apart from the code that
writes them: the offsets below are the reviewed places a build may touch (docs/re/text.md, docs/re/graphics.md), not
whatever the patcher logged. A new write needs its place added here."""
import struct

import capstone

import elfref
import engfont
import engine
import gametext
import stills

# ---- the executable, as file offsets of BOOT.BIN
LOOPS = {"dialogue": (0xA20E0, 0xA23C8), "prompt": (0xA1D70, 0xA1FE0)}     # the two replaced character loops, by font
PAIRS = {0x0AA724: (0x30AE0, 0x30AF4), 0x0B8154: (0x30B94, 0x30BC4)}      # save strings: (lui, addiu)
LINES, LINE_TABLE = 1895, 0x1E9318
DIALOGUE = (0x1D8368, 0x1E9314)
PROMPTS, PROMPT_TABLE = (0x1D228C, 0x1D22B0, 0x1D22F4, 0x1D231C), 0x1D233C
CODE = [*LOOPS.values(), (0xA076C, 0xA0770),                               # prompt x
        *((at, at + 2) for pair in PAIRS.values() for at in pair)]          # the pairs' immediates
HEADERS = [(0x20, 0x24), (0x44, 0x4C)]                                      # e_shoff, p_filesz and p_memsz
TAIL, BSS_END, MEMORY = 0x203D44, 0x27E754, 0x27E700                        # segment: file end, memory end, size
# Japanese that stays: the three charsets and the other game's dead strings (D11)
KEPT_JAPANESE = [(0x0AFB7C, 0x0AFD00), (0x0B0944, 0x0B0C00), (0x0B818C, 0x0B8700), (0x20364C, 0x203D44)]

# ---- the archive
FONT_CELLS = {0x40500: (0x40580, 0x44580), 0x44680: (0x60700, 0x64700)}     # image: its English cells' bytes
PICTURE = 263376


def string_end(elf, at):
    return elf.index(b"\0", at)


def spans(original):
    """[(first, end)] of every byte before TAIL that a build may change."""
    return [*HEADERS, *CODE, DIALOGUE, (LINE_TABLE, LINE_TABLE + 4 * LINES), (PROMPT_TABLE, PROMPT_TABLE + 16),
            *((at, string_end(original, at)) for at in (*PROMPTS, *PAIRS))]


def outside(writes, allowed):
    """Logged writes [(offset, size, writer)] that are not wholly inside one reviewed span."""
    return [f"{by} writes {size} bytes at {at:#x}, outside the reviewed places" for at, size, by in writes
            if not any(lo <= at and at + size <= hi for lo, hi in allowed)]


def logged(log):
    return [(int(at, 16), len(old) // 2, by) for at, old, _, by in (line.split(" ") for line in log.splitlines())]


def stray(old, new, allowed, base=0):
    """[] or one line: the bytes of old[base:...] that differ from new outside the allowed (first, end) spans."""
    at = [base + i for i, (a, b) in enumerate(zip(old, new)) if a != b]
    bad = [i for i in at if not any(lo <= i < hi for lo, hi in allowed)]
    return [f"{len(bad)} bytes changed outside the reviewed places, first at {bad[0]:#x}"] if bad else []


def width_table_at(final, font):
    """The file offset of the width table the replaced loop reads: its lui $v0 + lbu pair."""
    lo, hi = LOOPS[font]
    high = None
    for i in range(lo, hi, 4):
        word, = struct.unpack_from("<I", final, i)
        if word >> 26 == 15:
            high = (word & 0xFFFF) << 16
        elif word >> 26 == 0x24 and high is not None:
            return high + (word & 0xFFFF) - ((word & 0x8000) << 1) - gametext.DELTA
    raise ValueError(f"{font} loop: no width table is read")


def targets(final):
    """{string: (slot, file offset it points at)} of every live slot, read from the executable itself. A pair's slot
    is its lui."""
    out = {}
    for n in range(LINES):
        out[f"d{n:04d}"] = LINE_TABLE + 4 * n, gametext.line_address(final, n)
    for i, at in enumerate(PROMPTS):
        out[f"x{at:06X}"] = PROMPT_TABLE + 4 * i, struct.unpack_from("<I", final, PROMPT_TABLE + 4 * i)[0] - gametext.DELTA
    for at, (lui, low) in PAIRS.items():
        high, rest = (struct.unpack_from("<H", final, o)[0] for o in (lui, low))
        out[f"x{at:06X}"] = lui, (high << 16) + rest - ((rest & 0x8000) << 1) - gametext.DELTA
    return out


def layout_faults(original, final, english):
    """The final executable against the expected layout: the original up to TAIL (bar the reviewed places), the .bss
    as zeros, a block holding the width tables and each slot's English and nothing else, then what followed the segment,
    moved. english: english.encoded()."""
    if len(final) < BSS_END:
        return ["the executable is shorter than its memory image"]
    size, memory = struct.unpack_from("<2I", final, 0x44)
    out = stray(original[:TAIL], final[:TAIL], spans(original))
    if size != memory or size < MEMORY or size % 16:
        return out + [f"segment of {size:#x} bytes in the file, {memory:#x} in memory"]
    end = 0x54 + size
    moved = end - TAIL
    if len(final) != len(original) + moved:
        return out + [f"{len(final)} bytes, expected {len(original) + moved}"]
    if any(final[TAIL:BSS_END]):
        out.append("the .bss is not all zeros")
    # what followed the segment: only the section headers' file offsets move
    tail = bytearray(original[TAIL:])
    headers, = struct.unpack_from("<I", original, 0x20)
    entry, count = struct.unpack_from("<2H", original, 0x2E)
    for i in range(count):
        at = headers + i * entry + 16
        offset, = struct.unpack_from("<I", original, at)
        if offset > TAIL:
            struct.pack_into("<I", tail, at - TAIL, offset + moved)
    if final[end:] != tail:
        out.append("the sections behind the segment are not the original's, moved")
    if struct.unpack_from("<I", final, 0x20)[0] != headers + moved:
        out.append("the header does not point at the moved section headers")

    wanted = {f"d{n:04d}": text for n, text in english["lines"].items()}
    wanted |= {f"x{at:06X}": text for at, text in english["strings"].items()}
    found = targets(final)
    out += [f"{name}: no English for this slot" for name in found.keys() - wanted.keys()]
    used = bytearray(end - BSS_END)

    def item(name, at, data):
        if at % 4 or not BSS_END <= at <= end - len(data):
            out.append(f"{name}: points at {at:#x}, not into the new block")
        elif final[at:at + len(data)] != data:
            out.append(f"{name}: not its English at {at:#x}")
        else:
            used[at - BSS_END:at - BSS_END + len(data)] = b"\1" * len(data)

    for font in LOOPS:
        item(f"{font} widths", width_table_at(final, font), engfont.width_table(font))
    for name, (_, at) in found.items():
        if name in wanted:
            item(name, at, wanted[name] + b"\0")
    spare = sum(1 for byte, ours in zip(final[BSS_END:end], used) if byte and not ours)
    if spare:
        out.append(f"{spare} bytes of the new block belong to nothing")
    return out


def reference_faults(original, vacated):
    """References into a string the build wipes or replaces, other than the slots it repoints: words anywhere in the
    segment and lui + low-half pairs. vacated: [(first, end)]."""
    inside = {i for lo, hi in vacated for i in range(lo, hi)}
    slots = set(range(LINE_TABLE, LINE_TABLE + 4 * LINES, 4)) | set(range(PROMPT_TABLE, PROMPT_TABLE + 16, 4))
    out = [f"the word at {at:#x} still points at the string at {target:#x}"
           for at in range(0x54, TAIL - 3, 4)
           if (target := struct.unpack_from("<I", original, at)[0] - gametext.DELTA) in inside and at not in slots]
    pairs = set(PAIRS.values())
    for target, users in elfref.code_refs(original).items():
        if target in inside:
            out += [f"the code at {low:#x} still loads the string at {target:#x}"
                    for lui, low in users if (lui, low) not in pairs]
    return out


def vacated(original):
    """[(first, end)] of the Japanese strings the English replaces."""
    starts = {gametext.line_address(original, n) for n in range(LINES)} | set(PROMPTS) | set(PAIRS)
    return [(at, string_end(original, at)) for at in sorted(starts)]


def japanese_ranges(final):
    """(where text lives, the whole executable without what stays Japanese) as [(first, end)] for jp_left.py."""
    text = [DIALOGUE, (BSS_END, len(final))]
    whole, at = [], 0
    for lo, hi in KEPT_JAPANESE:
        whole.append((at, lo))
        at = hi
    end = 0x54 + struct.unpack_from("<I", final, 0x44)[0]
    text[1] = (BSS_END, end)
    return text, whole + [(at, len(final))]


def listing(code, address):
    md = capstone.Cs(capstone.CS_ARCH_MIPS, capstone.CS_MODE_MIPS32)
    return [f"{i.address:x} {i.mnemonic} {i.op_str}".strip() for i in md.disasm(code, address)]


# ---- the archive's containers
def pak_spans(name, original):
    """[(first, end)] a build may change in a file of data.dat."""
    out = [(offset, offset + size) for _, source, offset, size, _ in stills.gim_keys() if source == name]
    if name == "data/adventure/adventure.pak":
        out += [(0, PICTURE), *FONT_CELLS.values()]
    if name == stills.SAVE_ICON[0]:
        at = stills.SAVE_ICON[1]
        out.append((at, original.index(b"IEND\xaeB`\x82", at) + 8))
    return out


def pak_faults(name, old, new):
    """What changed in a file of data.dat outside its redrawn pictures and font cells."""
    if len(old) != len(new):
        return [f"{name}: {len(new)} bytes, the original has {len(old)}"]
    return [f"{name}: {fault}" for fault in stray(old, new, pak_spans(name, old))]


def font_faults(name, old, new):
    """The font images of adventure.pak must hold the English cells the sheets give."""
    cells = engine.patch_fonts(old)
    return [f"{name}: the font image at {image:#x} does not hold the English cells"
            for image, (lo, hi) in FONT_CELLS.items() if new[lo:hi] != cells[lo:hi] or new[lo:hi] == old[lo:hi]]
