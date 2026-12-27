"""check_insert.py: phase 7's done-when. Exit 0 when a fresh build passes every check and changes only what it should.

    python -X utf8 tools/check_insert.py

1. tools/build.py, then tools/check.py (tests, text lint with control codes, boxes), tools/check_boxes.py (the full
   box gate) and tools/check_translated.py (story verdicts, every redrawn picture and movie in the image).
2. The image: outside data.dat, EBOOT.BIN and the three PNGs (their data, their directory records, the volume size)
   it is the dump, byte for byte.
3. data.dat: only the font pak, the redrawn pictures' files, the save icon and the movies changed, the first three
   only inside those pictures and font cells; the fonts are English, the movies keep their sound and timing.
4. EBOOT.BIN decrypts to the patched executable, which changes only the places audit.py lists (and the ones logged in
   build/writes.txt): every slot points at its English in the new block, nothing else refers to a replaced string,
   and jp_left.py finds no Japanese.
5. docs/polish.md has no open line."""
import io
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pyeboot

import audit
import build
import datfile
import engine
import english
import iso9660
import movie
import movietext
import stills

ROOT = Path(__file__).resolve().parents[1]
WRITES = ROOT / "build/writes.txt"
CHANGED = {build.DAT_PATH, build.BOOT_PATH, *stills.DISC.values()}
CHUNK = 1 << 20


def run(*args):
    print(f"--- {' '.join(args)}", flush=True)
    return subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT, stdin=subprocess.DEVNULL).returncode


def listing(path):
    with open(path, "rb") as f:
        return {name: (lba, size, record) for name, lba, size, record in iso9660.listing(f)}


def extent(lba, size):
    return lba * 2048, lba * 2048 + -(-size // 2048) * 2048


def image_faults(original, built):
    old, new = listing(original), listing(built)
    if old.keys() != new.keys():
        return ["another set of files"]
    out = [f"{name}: moved or resized" for name in old.keys() - CHANGED if old[name] != new[name]]
    allowed = [(16 * 2048 + 80, 16 * 2048 + 88)]                                   # the volume size
    for name in CHANGED:
        allowed += [extent(*old[name][:2]), extent(*new[name][:2]), (new[name][2] + 2, new[name][2] + 18)]
    length, end = original.stat().st_size, built.stat().st_size
    appended = sum(b - a for a, b in (extent(*new[n][:2]) for n in CHANGED) if a >= length)
    if end - length != appended:
        out.append(f"{end - length} bytes appended, the moved files take {appended}")
    with open(original, "rb") as a, open(built, "rb") as b:
        for at in range(0, length, CHUNK):
            x, y = a.read(CHUNK), b.read(len(range(at, min(at + CHUNK, length))))
            if x == y:
                continue
            differs = np.frombuffer(x, np.uint8) != np.frombuffer(y, np.uint8)
            for lo, hi in allowed:
                differs[max(lo - at, 0):max(hi - at, 0)] = False
            if differs.any():
                out.append(f"{differs.sum()} bytes changed at {at + int(differs.argmax()):#x}, outside the files")
    return out


def data_faults():
    """data.dat: only the intended files changed, each only where its pictures and font cells are; the fonts are
    English; the movies keep the original's sound and timing."""
    names = datfile.names(build.read_file(build.ISO, build.PLAIN_PATH))
    old, new = (datfile.unpack(io.BytesIO(build.read_file(iso, build.DAT_PATH)))[0] for iso in (build.ISO, build.OUT))
    if len(old) != len(new):
        return [f"{len(new)} files, the original has {len(old)}"]
    movies = {f"data/movie/{name}.pms" for name in movietext.ALL}
    intended = {build.FONT_PAK, stills.SAVE_ICON[0], *movies, *(source for _, source, *_ in stills.gim_keys())}
    changed = {names[i] for i in range(len(old)) if old[i] != new[i]}
    out = [f"{name}: changed, nothing should" for name in sorted(changed - intended)]
    for name in sorted(changed & intended - movies):
        out += audit.pak_faults(name, old[names.index(name)], new[names.index(name)])
    font = names.index(build.FONT_PAK)
    out += audit.font_faults(build.FONT_PAK, old[font], new[font])
    for name in sorted(movies):
        i = names.index(name)
        out += [f"{name}: {fault}" for fault in movie.problems(old[i], new[i])]
    return out


def japanese_faults(plain, final, folder):
    """The skill's jp_left.py over the built executable: the strings the live slots point at and the regions text
    lives in (strictly: short runs, kanji and half-width kana too), then everything but what stays Japanese."""
    text, whole = audit.japanese_ranges(final)
    slots = folder / "slots.txt"
    slots.write_text("".join(f"{slot:X} {at:X}\n" for slot, at in audit.targets(final).values()), encoding="utf-8")
    strict = ["--min", "2", "--kanji-runs", "--halfwidth"]
    ranges = lambda spans: [arg for lo, hi in spans for arg in ("--range", f"{lo:X}-{hi - 1:X}")]
    runs = {"the live slots": [*strict, "--slots", str(slots)], "the text regions": [*strict, *ranges(text)],
            "the executable": ranges(whole)}
    return [f"Japanese left in {where}" for where, args in runs.items()
            if run("tools/skill.py", "jp_left.py", str(plain), "--sjis", *args)]


def boot_faults():
    original = build.read_file(build.ISO, build.PLAIN_PATH)
    expected = english.encoded(english.texts())
    patched, log = engine.patch(original, expected)
    out = [] if log == WRITES.read_text(encoding="utf-8") else ["build/writes.txt is not this script's build"]
    out += audit.outside(audit.logged(log), audit.spans(original))
    out += audit.reference_faults(original, audit.vacated(original))
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        signed, plain, was, now = (folder / n for n in ("EBOOT.BIN", "plain.elf", "was.bin", "now.bin"))
        signed.write_bytes(build.read_file(build.OUT, build.BOOT_PATH))
        pyeboot.decrypt(str(signed), str(plain))
        final = plain.read_bytes()
        if final != patched:
            out.append("EBOOT.BIN does not hold the patched executable")
        out += audit.layout_faults(original, final, expected)
        # the write log: no overlaps, each write found what it expected, and nothing else changed up to TAIL
        was.write_bytes(original[:engine.TAIL])
        now.write_bytes(final[:engine.TAIL])
        headers = [f"{lo:X}-{hi - 1:X}" for lo, hi in audit.HEADERS]
        if run("tools/romdiff.py", str(was), str(now), *headers, "--writes", str(WRITES)):
            out.append("the executable changes bytes the write log does not have")
        out += japanese_faults(plain, final, folder)
    return out


def main():
    steps = ("tools/build.py", "tools/check.py", "tools/check_boxes.py", "tools/check_translated.py")
    failed = [name for name in steps if run(name)]
    if "tools/build.py" in failed:
        return 1
    print("--- the image", flush=True)
    faults = image_faults(build.ISO, build.OUT) + data_faults() + boot_faults()
    polish = (ROOT / "docs/polish.md").read_text(encoding="utf-8").splitlines()
    faults += [f"open in docs/polish.md: {line[6:80]}" for line in polish if line.startswith("- [ ]")]
    faults += [f"{name} failed" for name in failed]
    print("\n".join(faults[:50]))
    print(f"phase 7: {len(faults)} faults")
    return bool(faults)


if __name__ == "__main__":
    sys.exit(main())
