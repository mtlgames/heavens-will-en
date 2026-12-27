"""extract.py: write the game's text to script/, and prove script/ against the dump.

    python -X utf8 tools/extract.py          # (re)write script/*.tsv; English already there is kept
    python -X utf8 tools/extract.py --check  # phase 4's done-when: roundtrip and coverage, exit 0

script/dialogue/cNN_name.tsv holds the lines first said in character NN's scripts, in the order the scripts say them;
script/system.tsv holds the executable's other strings. Columns: id, speaker, box, scene, max, jp, en.
A dialogue id is d + the line's number in the pointer table; a system id is x + the string's file offset.
speaker lists everyone who says the line (Ness is the player); scene is where it is first said (meet0/meet1: the two
encounter conversations, talk0-talk9: the in-mission talks).

--check reads the dump itself (checked against rom.sha1) and fails on: a string that does not encode back to its
bytes, a byte of the dialogue block no line covers, a line number missing or listed twice, a Japanese-looking string
elsewhere in the executable that is neither extracted nor listed in gametext.NOT_TEXT, or prose in data.dat."""
import argparse
import io
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import check_rom  # noqa: E402
import datfile  # noqa: E402
import gametext  # noqa: E402

SCRIPT = ROOT / "script"
KEEP = SCRIPT / "keep_jp.txt"
FIELDS = ["id", "speaker", "box", "scene", "max", "jp", "en"]
EXE_PATH = "/PSP_GAME/SYSDIR/BOOT.BIN"
TEXT_END = 0xA72EC                      # strings live after the code
KANA = re.compile("[ぁ-ゖァ-ヺ]")
# prose in a data file: 6+ kana with 2+ hiragana and 4+ different ones (pixel data repeats one or two byte pairs)
DATA_KANA = re.compile(rb"(?:\x82[\x9f-\xf1]|\x83[\x40-\x7e\x80-\x96]){6,}")
DATA_NOISE = {"data/cmn/ss_game_save.pak": 1}


def executable():
    check_rom.check()
    return build.read_file(build.ISO, EXE_PATH)


def dialogue_files(elf):
    """{file name: [row]}: each line in the file of the first script that says it."""
    speakers, first = {}, {}
    names = {n: en for n, _, en, _ in gametext.CAST}
    names[0] = gametext.PLAYER
    for character, flag, scene, said in gametext.records(elf):
        label = f"{'talk' if flag else 'meet'}{scene}"
        for position, (line, speaker) in enumerate(said):
            speakers.setdefault(line, {})[names[speaker]] = None
            key = (character, flag, scene, position)
            if line not in first or key < first[line][0]:
                first[line] = (key, label)
    files = {}
    for line, (key, label) in sorted(first.items(), key=lambda item: item[1][0]):
        character = key[0]
        stem = f"c{character:02d}_{names[character].lower() if character else 'common'}"
        files.setdefault(f"dialogue/{stem}.tsv", []).append({
            "id": f"d{line:04d}", "speaker": "/".join(speakers[line]), "box": "dialogue", "scene": label, "max": "",
            "jp": gametext.decode(gametext.string(elf, gametext.line_address(elf, line)), commands=True), "en": ""})
    return files


def system_rows(elf):
    boxes = {**gametext.SYSTEM, **dict.fromkeys(gametext.DEAD, "unused")}
    return [{"id": f"x{at:06X}", "speaker": "", "box": box, "scene": "", "max": "",
             "jp": gametext.decode(gametext.string(elf, at)), "en": ""} for at, box in sorted(boxes.items())]


def read_tsv(path):
    lines = path.read_text(encoding="utf-8").split("\n")
    head = lines[0].split("\t")
    rows = []
    for line in filter(None, lines[1:]):
        cells = line.split("\t")
        if len(cells) != len(head):
            raise ValueError(f"{path.name}: {len(cells)} columns, expected {len(head)}: {line!r}")
        rows.append(dict(zip(head, cells)))
    return rows


def read_script():
    """{file name relative to script/: [row]}."""
    return {p.relative_to(SCRIPT).as_posix(): read_tsv(p) for p in sorted(SCRIPT.rglob("*.tsv"))}


def extracted(elf):
    return {**dialogue_files(elf), "system.tsv": system_rows(elf)}


def write(elf):
    old = {r["id"]: r for rows in read_script().values() for r in rows}
    new = extracted(elf)
    for rows in new.values():
        for r in rows:
            was = old.pop(r["id"], None)
            if was and was["en"]:
                if was["jp"] != r["jp"]:
                    sys.exit(f"{r['id']}: the Japanese changed and it has English: resolve by hand")
                r["en"] = was["en"]
    if lost := [i for i, r in old.items() if r["en"]]:
        sys.exit(f"English for ids the extractor no longer writes: {lost[:8]}")
    for path in SCRIPT.rglob("*.tsv"):
        if path.relative_to(SCRIPT).as_posix() not in new:
            path.unlink()
    for name, rows in new.items():
        path = SCRIPT / name
        path.parent.mkdir(parents=True, exist_ok=True)
        text = "".join("\t".join(r[f] for f in FIELDS) + "\n" for r in rows)
        path.write_text("\t".join(FIELDS) + "\n" + text, encoding="utf-8", newline="\n")
    KEEP.write_text("".join(f"x{at:06X} {gametext.DEAD_REASON}\n" for at in gametext.DEAD), encoding="utf-8",
                    newline="\n")
    print(f"wrote {sum(map(len, new.values()))} strings in {len(new)} files under {SCRIPT}")


def roundtrip_errors(elf, script):
    """Every extracted string encodes back to the original bytes, ids are complete and unique, and the rows still
    hold what the extractor reads from the dump."""
    errors, ids = [], []
    for name, rows in script.items():
        for r in rows:
            ids.append(r["id"])
            dialogue = r["id"].startswith("d")
            at = gametext.line_address(elf, int(r["id"][1:])) if dialogue else int(r["id"][1:], 16)
            try:
                same = gametext.encode(r["jp"], commands=dialogue) == gametext.string(elf, at)
            except ValueError as e:
                errors.append(f"{r['id']}: {e}")
                continue
            if not same:
                errors.append(f"{r['id']}: jp does not encode to the original bytes")
    errors += [f"{i}: listed twice" for i, n in Counter(ids).items() if n > 1]
    have, expect = ({name: [{k: r[k] for k in FIELDS if k not in ("max", "en")} for r in rows]
                     for name, rows in files.items()} for files in (script, extracted(elf)))
    errors += [f"{n}: differs from what the extractor writes" for n in sorted(set(have) | set(expect))
               if have.get(n) != expect.get(n)]
    return errors


def coverage_errors(elf, script):
    errors = []
    ids = {r["id"] for rows in script.values() for r in rows}
    errors += [f"line {n}: not in script/" for n in range(gametext.LINES) if f"d{n:04d}" not in ids]

    # the dialogue block: every byte is in a line's string or is the zero padding after one
    lo, hi = gametext.DIALOGUE
    left = bytearray(elf[lo:hi])
    for n in range(gametext.LINES):
        at = gametext.line_address(elf, n)
        size = len(gametext.string(elf, at))
        if not lo <= at and at + size < hi:
            errors.append(f"line {n}: outside the dialogue block")
            continue
        left[at - lo:at - lo + size] = bytes(size)
    errors += [f"dialogue block: bytes no line covers at {lo + m.start():#x}" for m in re.finditer(rb"[^\0]+", left)]

    # elsewhere after the code: a string with kana, or made only of glyphs a game font has, is text or is listed
    glyphs = set("".join(gametext.string(elf, at).decode("cp932") for at in gametext.CHARSETS))
    known = {int(i[1:], 16) for i in ids if i.startswith("x")} | set(gametext.NOT_TEXT)
    for m in re.finditer(rb"[^\0]+", elf[TEXT_END:]):
        at = TEXT_END + m.start()
        if lo <= at < hi or at in known:
            continue
        try:
            s = m.group().decode("cp932")
        except UnicodeDecodeError:
            continue
        wide = [c for c in s if ord(c) > 0x7F]
        if not wide or s in gametext.NOISE or any(c < " " and c != "\n" for c in s):
            continue
        if KANA.search(s) or all(c in glyphs for c in wide):
            errors.append(f"{at:#x}: Japanese string neither extracted nor in NOT_TEXT: {s[:40]!r}")
    return errors


def data_errors():
    """No prose in data.dat: all the game's strings are in the executable."""
    blobs, _ = datfile.unpack(io.BytesIO(build.read_file(build.ISO, build.DAT_PATH)))
    names = datfile.names(build.read_file(build.ISO, EXE_PATH))
    errors = []
    for name, blob in zip(names, blobs):
        hits = []
        for m in DATA_KANA.finditer(blob):
            s = m.group().decode("cp932")
            if sum("ぁ" <= c <= "ん" for c in s) >= 2 and len(set(s)) >= 4:
                hits.append(s)
        if len(hits) > DATA_NOISE.get(name, 0):
            errors.append(f"{name}: looks like Japanese prose: {hits[:3]}")
    return errors


def check():
    elf = executable()
    script = read_script()
    errors = roundtrip_errors(elf, script) + coverage_errors(elf, script) + data_errors()
    keep = [line.split(None, 1)[0] for line in KEEP.read_text(encoding="utf-8").splitlines() if line.strip()]
    ids = {r["id"] for rows in script.values() for r in rows}
    errors += [f"keep_jp.txt: {i}: no such id" for i in keep if i not in ids]
    print("\n".join(errors[:50]))
    print(f"extract: {len(ids)} strings in {len(script)} files, {len(errors)} errors")
    return 1 if errors else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true")
    if ap.parse_args().check:
        sys.exit(check())
    write(executable())


if __name__ == "__main__":
    main()
