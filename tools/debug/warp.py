"""warp.py: reach any scene from a cold boot, and show any dialogue line in the game's own box (docs/re/debug.md).

    python -X utf8 tools/debug/warp.py list
    python -X utf8 tools/debug/warp.py SCENE [...]          one or more scenes (proof shot + state each)
    python -X utf8 tools/debug/warp.py regen [--jobs N]     every scene in scenes.tsv; exit 1 if any is not reached
    python -X utf8 tools/debug/warp.py view IDS             string viewer: IDS like 0-20,57 or all

Options: --rom ISO (default build/heavens-will_en.iso), --out DIR (default work/qa/warp).
States land in work/states/<scene>.ppst, proof shots in OUT/<scene>.png, viewer shots in OUT/view/idNNNN.png.

A scene is a row of scenes.tsv: name, steps, proof. Steps (space separated), run from the emulator's cold start:
    boot                 tools/routes/boot.txt: logos skipped, title menu (NEW GAME / LOAD GAME)
    wait:N               N frames
    KEY or KEY:N         tap KEY (circle, cross, start, up, ...), then wait N frames (default 60)
    stick:X:Y:N          hold the analog stick for N frames
    mode:N               write the main mode byte (2 mission select, 4 load mission, 8 gallery, 10 save prompt)
    mission:N            mission number (area * 10 + floor), before mode:4
    timer:N              mission time left, in 1/30 s
    sub:N                mission sub-state (3 pause menu, 4 results)
    script:N             run record N of the script list (0x1FFD30) as a conversation
    until:ADDR=V         tap circle until the byte at ADDR is V (at most 150 taps)
    prompt:N             the next EO choice shows prompt N (0-3) of the pointer table
    poke:ADDR:HEX        write bytes
    file:A:B             data.dat entry A loads entry B's bytes
    shot:NAME            one more shot on the way, OUT/<scene>-NAME.png
    party_names          on the status screen: each EO in the party panels, three a shot (-01, -02, ...)
    lost_names           on the results screen: each EO in the list of the lost, nine a shot
    cards:N              talk to EO N with N+1, N+2 and N+3 in the party, and open the choice of whom to swap
Proof (space separated, all must hold): mode=N, sub=N, ADDR=V (a byte), prompt=ID (this prompt's text is on the
screen, letter by letter), sent=ID (a text built from this save string is in RAM); nonblank is always checked.
The strings a run proves shown go to OUT/cover/<scene>/log.txt for textcover.py (build/strings.tsv: their places).
"""
import argparse
import csv
import struct
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
import boxread  # noqa: E402
import engfont  # noqa: E402
import gametext  # noqa: E402
from game import MODE, ROOT, Game, psp  # noqa: E402

SCENES = Path(__file__).resolve().parent / "scenes.tsv"
ROM = ROOT / "build/heavens-will_en.iso"
MISSION, TIMER, SUB, SCRIPT_INDEX = 0x8A78DC4, 0x8A78DBC, 0x8A78DC8, 0x8A81188
PROMPTS = 0x89D62E8                     # four pointers to the EO choice's prompts
BALLOON = 0x8A81190                     # byte: the balloon that talks, 0 upper, 1 lower
BALLOONS, SLOT_SIZE = 0x8A81234, 0x205  # per balloon: byte open, byte done, the text, at +0x202 bytes typed so far
TYPED = BALLOONS + 0x202
SCRIPT_LIST, DELTA = 0x1FFD30, 0x8803FAC
ELF = ROOT / "work/iso/PSP_GAME/SYSDIR/BOOT.BIN"
ORIGINAL, STRINGS = ROOT / "rom/Heavens Will.iso", ROOT / "build/strings.tsv"
PROMPT_X = 108
EOS = 60
PARTY = 0x8A1FDDC                       # u32: EOs in the party, then their numbers from 0 (u32 each)
LOST, LOST_COUNT = 0x8A74BF4, 0x8A74C18
TALKING, SWAP = 0x8A81168, 0x8A8116F    # u32: the EO talked to; three bytes: the party, for the choice of whom to swap
LINES, CHUNK = 1895, 160                # dialogue lines; the viewer runs more than CHUNK of them in parallel parts


def scenes():
    with SCENES.open(encoding="utf-8", newline="") as f:
        rows = [r for r in csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE) if r and not r[0].startswith("#")]
    out = {}
    for name, steps, proof in rows:
        assert name not in out, f"scene {name} twice"
        out[name] = (steps.split(), proof.split())
    return out


def script_address(record):
    return struct.unpack_from("<I", ELF.read_bytes(), SCRIPT_LIST + record * 20)[0]


def run_step(g, step):
    name, _, rest = step.partition(":")
    args = rest.split(":") if rest else []
    if name == "boot":
        g.boot_to_title_menu()
    elif name == "wait":
        g.step(int(args[0]))
    elif name in psp.BUTTONS:
        g.tap(name, int(args[0]) if args else 60)
    elif name == "stick":
        g.stick(float(args[0]), float(args[1]))
        g.step(int(args[2]))
        g.stick(0, 0)
    elif name == "mode":
        g.poke(MODE, [int(args[0])])
    elif name == "mission":
        g.poke(MISSION, int(args[0]).to_bytes(4, "little"))
    elif name == "timer":
        g.poke(TIMER, int(args[0]).to_bytes(4, "little"))
    elif name == "sub":
        g.poke(SUB, [int(args[0])])
    elif name == "script":
        g.start_script(script_address(int(args[0])))
    elif name == "until":
        addr, value = rest.split("=")
        for _ in range(150):
            if g.u8(int(addr, 16)) == int(value):
                return
            g.tap("circle", 30)
        raise RuntimeError(f"{step}: never happened")
    elif name == "prompt":
        g.poke(PROMPTS, g.mem(PROMPTS + 4 * int(args[0]), 4))
    elif name == "poke":
        g.poke(int(args[0], 16), bytes.fromhex(args[1]))
    elif name == "file":
        g.redirect_file(int(args[0]), int(args[1]))
    elif name == "shot":
        extra_shot(g, rest)
    elif name == "party_names":
        for first in range(0, EOS, 3):
            g.poke(PARTY, words(3, first, first + 1, first + 2))
            g.step(8)
            extra_shot(g, f"{first + 1:02d}")
    elif name == "lost_names":
        for first in range(0, EOS, 9):
            lost = range(first, min(first + 9, EOS))
            g.poke(LOST, words(*lost))
            g.poke(LOST_COUNT, words(len(lost)))
            g.step(8)
            extra_shot(g, f"{first + 1:02d}")
    elif name == "cards":
        eo = int(args[0])
        g.start_script(script_address((eo - 1) * 12))
        g.poke(TALKING, words(eo))
        g.poke(SWAP, [(eo + i) % EOS + 1 for i in range(3)])
        for part in ("until:8a81154=1", "wait:60", "left:40", "circle:60", "left:40", "circle:180"):
            run_step(g, part)
    else:
        raise ValueError(f"unknown step {step}")


def words(*values):
    return b"".join(v.to_bytes(4, "little") for v in values)


def extra_shot(g, name):
    (g.shots / f"{g.scene}-{name}.png").write_bytes(Path(g.shot("step.png")).read_bytes())


def english_of(name):
    return next(row["en"] for row in gametext.read_script()["system.tsv"] if row["id"] == name)


def prompt_drawn(g, name, shot):
    """None, or why the prompt string `name` is not on the screen."""
    raw = g.mem(g.u32(PROMPTS), 256).split(b"\0")[0]            # the scenes put the prompt they want in entry 0
    want = engfont.encode(english_of(name))
    if raw != want:
        return "another prompt is up"
    best = min(max(boxread.share(shot, line, (PROMPT_X, y), "prompt") for y in range(48, 130))
               for line in want.split(b"\n"))
    return None if best >= 0.99 else f"drawn {best:.3f}"


def sent(g, name):
    """None, or why no text made from the save string `name` is in RAM (the game hands it to the PSP's save screen)."""
    text = english_of(name).split("%")[0].encode("ascii")
    ram = b"".join(g.mem(at, 0x100000) for at in range(0x8800000, 0xA000000, 0x100000))
    return None if ram.count(text) >= 2 else "only the string itself is in RAM"


def cover(out, run, ids):
    """Log strings as shown, for textcover.py: TEXT <address>, from the build's own list."""
    places = dict(line.split("\t") for line in STRINGS.read_text(encoding="utf-8").splitlines())
    folder = out / "cover" / run
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "log.txt").write_text("".join(f"TEXT {places[i]}\n" for i in ids), encoding="utf-8", newline="\n")
    (folder / "strings.tsv").write_bytes(STRINGS.read_bytes())


def unmet(g, proof, shot):
    bad = []
    for p in proof:
        key, value = p.split("=")
        if key in ("prompt", "sent"):
            why = prompt_drawn(g, value, shot) if key == "prompt" else sent(g, value)
            bad += [f"{p}: {why}"] if why else []
            continue
        addr = {"mode": MODE, "sub": SUB}.get(key) or int(key, 16)
        got = g.u8(addr)
        if got != int(value):
            bad.append(f"{key}={got}, want {value}")
    return bad


def reach(name, steps, proof, rom, out):
    """Cold boot, run the steps, check the proof, keep a shot and a state. Returns the failure, or None."""
    g = Game(rom, out / "runs" / name)
    g.scene, g.shots = name, out
    try:
        for step in steps:
            run_step(g, step)
        shot = Path(g.shot("proof.png"))
        (out / f"{name}.png").write_bytes(shot.read_bytes())
        english = Path(rom) != ORIGINAL
        bad = unmet(g, proof if english else [p for p in proof if p[:7] != "prompt=" and p[:5] != "sent="], shot)
        if psp.blank(str(shot)):
            bad.append("blank screen")
        if not bad and english:
            g.save_state(str(ROOT / "work/states" / f"{name}.ppst"))
            if shown := [p.split("=")[1] for p in proof if p.startswith(("prompt=", "sent="))]:
                cover(out, name, shown)
        return ", ".join(bad) or None
    finally:
        g.close()


def parse_ids(text, count):
    if text == "all":
        return list(range(count))
    ids = []
    for part in text.split(","):
        lo, _, hi = part.partition("-")
        ids.extend(range(int(lo), int(hi or lo) + 1))
    return ids


def view(ids, rom, out):
    """Overwrite the first script with one `say` per wanted id, run it during mission 1 and shoot every box. An
    English line is also read back from its shot (boxread.py). Returns how many were not drawn as they should be."""
    elf = ELF.read_bytes()
    table = 0x1E9318
    records = [struct.unpack_from("<I", elf, SCRIPT_LIST + i * 20)[0] - DELTA for i in range(730)]
    say = {}
    for at in range(min(records), SCRIPT_LIST, 12):
        if elf[at] == 9:
            say.setdefault(struct.unpack_from("<h", elf, at + 2)[0], elf[at:at + 12])
    assert len(say) == LINES, len(say)
    first = min(records)                        # script 0: two portrait commands, the lines, an end command
    end = next(at for at in range(first, SCRIPT_LIST, 12) if elf[at] == 6)
    script = elf[first:first + 24] + b"".join(say[i] for i in ids) + elf[end:end + 12]
    assert first + len(script) <= SCRIPT_LIST
    shots = out / "view"
    shots.mkdir(parents=True, exist_ok=True)
    g = Game(rom, out / "runs" / f"view{ids[0]:04d}")
    log, bad = (shots / f"view{ids[0]:04d}.log").open("w", encoding="utf-8"), 0
    try:
        for step in scenes()["mission"][0]:
            run_step(g, step)
        g.poke(first + DELTA, script)
        g.start_script(first + DELTA)
        for n, i in enumerate(ids):
            want = n + 2
            for _ in range(20):
                if g.u32(SCRIPT_INDEX) >= want:
                    break
                g.tap("circle", 20)
            if g.u32(SCRIPT_INDEX) != want:
                raise RuntimeError(f"id {i}: the script is at command {g.u32(SCRIPT_INDEX)}, not {want}")
            raw = g.mem(g.u32(table + DELTA + i * 4), 256).split(b"\0")[0]
            for _ in range(30):                 # until a balloon has opened and holds this line
                g.step(6)
                slot = g.u8(BALLOON)
                if g.mem(BALLOONS + SLOT_SIZE * slot, len(raw) + 3)[2:] == raw + b"\0":
                    break
            else:
                raise RuntimeError(f"id {i}: no balloon holds it")
            g.poke(TYPED + SLOT_SIZE * slot, [len(raw)])
            g.step(12)
            shot = shots / f"id{i:04d}.png"
            g.shot(shot.name)
            Path(g.out, shot.name).replace(shot)
            english = all(b < 0x80 for b in raw)
            if english:
                got = boxread.share(shot, raw, boxread.BALLOONS[slot])
                bad += got < 0.99
            log.write(f"{i}\t{slot}\t{f'{got:.3f}' if english else 'jp'}\t{raw.decode('cp932', 'replace')!r}\n")
            g.tap("circle", 10)
        if Path(rom) == ROM:
            cover(out, f"view{ids[0]:04d}", [f"d{i:04d}" for i in ids])
        print(f"view: {len(ids)} lines in {shots}, {bad} not drawn as the glyph sheet says")
        return bad
    finally:
        log.close()
        g.close()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", nargs="+", help="list | regen | view IDS | scene names")
    ap.add_argument("--rom", type=Path, default=ROM)
    ap.add_argument("--out", type=Path, default=ROOT / "work/qa/warp")
    ap.add_argument("--jobs", type=int, default=8)
    a = ap.parse_args()
    out = a.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    rom = a.rom.resolve()
    table = scenes()
    if a.what == ["list"]:
        print("\n".join(table))
        return
    if a.what[0] == "view":
        ids = parse_ids(a.what[1], LINES)
        if len(ids) <= CHUNK:
            sys.exit(1 if view(ids, rom, out) else 0)
        parts = [ids[i:i + CHUNK] for i in range(0, len(ids), CHUNK)]

        def part(chunk):
            cmd = [sys.executable, "-X", "utf8", __file__, "view", ",".join(map(str, chunk)), "--rom", str(rom),
                   "--out", str(out)]
            r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", timeout=900,
                               stdin=subprocess.DEVNULL)
            return r.returncode, (r.stdout + r.stderr).strip().splitlines()[-1]

        with ThreadPoolExecutor(a.jobs) as pool:
            results = list(pool.map(part, parts))
        print("\n".join(line for code, line in results if code))
        failed = sum(bool(code) for code, _ in results)
        print(f"view: {len(ids)} lines, {failed} of {len(parts)} parts failed")
        sys.exit(1 if failed else 0)
    if a.what == ["regen"]:
        # one process per scene: a hung or crashed emulator fails only its own row
        def one(name):
            cmd = [sys.executable, "-X", "utf8", __file__, name, "--rom", str(rom), "--out", str(out)]
            try:
                r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", timeout=1800,
                                   stdin=subprocess.DEVNULL)
            except subprocess.TimeoutExpired:
                return name, "timeout"
            return name, None if r.returncode == 0 else (r.stdout + r.stderr).strip().splitlines()[-1]

        with ThreadPoolExecutor(a.jobs) as pool:
            results = list(pool.map(one, table))
        failed = [(n, why) for n, why in results if why]
        for n, why in failed:
            print(f"FAIL {n}: {why}")
        print(f"regen: {len(results) - len(failed)}/{len(results)} scenes reached")
        sys.exit(1 if failed else 0)
    code = 0
    for name in a.what:
        steps, proof = table[name]
        why = reach(name, steps, proof, rom, out)
        print(f"{'FAIL' if why else 'ok'} {name}{': ' + why if why else ''}", flush=True)
        code |= bool(why)
    sys.exit(code)


if __name__ == "__main__":
    main()
