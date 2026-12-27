"""check_insert.py: phase 7's done-when. Exit 0 when a fresh build passes every check and changes only what it should.

    python -X utf8 tools/check_insert.py

1. tools/build.py, then tools/check.py (tests, text lint with control codes, boxes) and tools/check_translated.py
   (story verdicts, every redrawn picture and movie in the image).
2. The image: outside data.dat, EBOOT.BIN and the three PNGs (their data, their directory records, the volume size)
   it is the dump, byte for byte.
3. data.dat: only the font pak, the redrawn pictures' files, the save icon and the movies changed.
4. EBOOT.BIN decrypts to the patched executable, and every byte it changes is in build/writes.txt (romdiff.py).
5. docs/polish.md has no open line."""
import io
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pyeboot

import build
import datfile
import engine
import english
import iso9660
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
    """data.dat's files that changed and should not have."""
    names = datfile.names(build.read_file(build.ISO, build.PLAIN_PATH))
    old, new = (datfile.unpack(io.BytesIO(build.read_file(iso, build.DAT_PATH)))[0] for iso in (build.ISO, build.OUT))
    if len(old) != len(new):
        return [f"{len(new)} files, the original has {len(old)}"]
    intended = {build.FONT_PAK, stills.SAVE_ICON[0], *(f"data/movie/{name}.pms" for name in movietext.ALL),
                *(source for _, source, *_ in stills.gim_keys())}
    changed = {names[i] for i in range(len(old)) if old[i] != new[i]}
    return [f"{name}: changed, nothing should" for name in sorted(changed - intended)]


def boot_faults():
    original = build.read_file(build.ISO, build.PLAIN_PATH)
    patched, log = engine.patch(original, english.encoded(english.texts()))
    out = [] if log == WRITES.read_text(encoding="utf-8") else ["build/writes.txt is not this script's build"]
    with tempfile.TemporaryDirectory() as folder:
        signed, plain, was, now = (Path(folder) / n for n in ("EBOOT.BIN", "plain.elf", "was.bin", "now.bin"))
        signed.write_bytes(build.read_file(build.OUT, build.BOOT_PATH))
        pyeboot.decrypt(str(signed), str(plain))
        if plain.read_bytes()[:len(patched)] != patched:
            out.append("EBOOT.BIN does not hold the patched executable")
        # up to TAIL: behind it the segment grows (tests/test_engine.py checks that side)
        was.write_bytes(original[:engine.TAIL])
        now.write_bytes(patched[:engine.TAIL])
        headers = ["20-23", f"{engine.PHDR + 16:X}-{engine.PHDR + 23:X}"]
        if run("tools/romdiff.py", str(was), str(now), *headers, "--writes", str(WRITES)):
            out.append("the executable changes bytes the write log does not have")
    return out


def main():
    failed = [name for name in ("tools/build.py", "tools/check.py", "tools/check_translated.py") if run(name)]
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
