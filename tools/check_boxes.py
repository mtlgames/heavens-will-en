"""check_boxes.py: the width gate: every text group has a measured box (docs/boxes.tsv) and every English line fits it.

    python -X utf8 tools/check_boxes.py            # the text against the measured boxes
    python -X utf8 tools/check_boxes.py --game     # phase 5's done-when: also build the marker image, read all 1,895
                                                   # lines and the prompts back from the screen, and the torture lines

The skill's boxes.py checks groups, shots and the save screen's strings; the pixel widths of dialogue and prompts are
checked here (english.LIMITS), with the game's limit on bytes."""
import argparse
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import engfont  # noqa: E402
import english  # noqa: E402
import gametext  # noqa: E402

TEXT, BOXES = ROOT / "work/boxes_text.tsv", ROOT / "docs/boxes.tsv"
LONGEST = 250                                       # engine.LONGEST, which needs the build's packages
VARIABLES = {"%02d": "00", "%d": "999"}


def fit_errors(row):
    """What stops this row's English from being drawn whole."""
    if row["box"] not in english.LIMITS or not row["en"]:
        return []
    font, limit, most = english.LIMITS[row["box"]]
    try:
        size = len(engfont.encode(row["en"]))
    except ValueError as e:
        return [f"{row['id']}: {e}"]
    advance, lines = engfont.widths()[font], engfont.drawn(row["en"])
    errors = [f"{row['id']}: {engfont.width(line, advance)} px, the box holds {limit}: {line}"
              for line in lines if engfont.width(line, advance) > limit]
    if len(lines) > most:
        errors.append(f"{row['id']}: {len(lines)} lines, the box holds {most}")
    if size > LONGEST:
        errors.append(f"{row['id']}: {size} bytes, the game takes {LONGEST}")
    return errors


def text_rows():
    return [row for rows in gametext.read_script().values() for row in rows if row["box"] != "unused"]


def as_drawn(text):
    for code, widest in VARIABLES.items():
        text = text.replace(code, widest)
    return "\\n".join(engfont.drawn(text))


def static():
    rows = text_rows()
    errors = [e for row in rows for e in fit_errors(row)]
    TEXT.parent.mkdir(parents=True, exist_ok=True)
    TEXT.write_text("".join(f"{r['id']}\t{r['box']}\t{as_drawn(r['jp'])}\t{as_drawn(r['en'])}\n" for r in rows),
                    encoding="utf-8", newline="\n")
    print("\n".join(errors + [f"fit: {len(errors)} problems in {len(rows)} strings"]))
    return bool(errors) | subprocess.call([sys.executable, "-X", "utf8", str(ROOT / "tools/skill.py"), "boxes.py",
                                           str(TEXT), str(BOXES), "--root", str(ROOT)])


def game():
    def run(*args):
        # DEVNULL: an unattended caller may hand down an invalid stdin, which Popen fails to duplicate (WinError 6)
        r = subprocess.run([sys.executable, "-X", "utf8", *map(str, args)], cwd=ROOT, capture_output=True, text=True,
                           encoding="utf-8", stdin=subprocess.DEVNULL)
        return r.returncode, " ".join(map(str, args[:3])) + "\n" + (r.stdout + r.stderr).strip()

    code, said = run("tools/build.py", "--marker")
    print(said, flush=True)
    if code:
        return code
    warp = ("tools/debug/warp.py", "--rom", "build/marker.iso", "--out", "work/qa/marker")
    prompts = ("eo_prompt", "eo_prompt_full", "eo_prompt_give_up", "eo_prompt_confirm", "conversation_log")
    with ThreadPoolExecutor(3) as pool:
        results = list(pool.map(lambda args: run(*args), [
            (*warp, "--jobs", "8", "view", "all"), (*warp, *prompts, "load_list"), ("tools/debug/torture.py",)]))
    print("\n".join(said for _, said in results))
    return any(code for code, _ in results)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--game", action="store_true")
    args = ap.parse_args()
    failed = static()
    if args.game:
        failed |= game()
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
