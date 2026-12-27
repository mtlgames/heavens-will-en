"""check_qa.py: phase 8's done-when. Exit 0 when the built game was toured whole and every sheet of the tour passed.

    python -X utf8 tools/check_qa.py

1. The smoke test: the build boots to its title menu.
2. The tour (tools/tour.py) was shot whole on this very build, and qa_gate.py finds a passing visual-QA verdict for
   every contact sheet: all dialogue, every screen, the movies, what follows the endings, the stress scenes.
3. textcover.py: every string was on the screen, from the logs the string viewer and the prompt scenes write.
4. docs/re/graphics_shown.tsv names a shot of every redrawn label, or says why the game cannot show it; the names have
   a shot on the cards, the status screen and the results.
5. Every movie text was shot with its own frame on the screen.
6. inkbox.py: the centred prompts, and the names in their boxes, are centred."""
import csv
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools/debug")]
import tour  # noqa: E402
import warp  # noqa: E402
from skill import SCRIPTS  # noqa: E402

sys.path.append(SCRIPTS)
import inkbox  # noqa: E402

SHOWN, LABELS = ROOT / "docs/re/graphics_shown.tsv", ROOT / "gfx/labels.tsv"
WHITE = (255, 255, 255)
OFF = 2.5                                       # px the text's middle may be from the original's
CENTRED = {                                     # shot: the area of its centred text, where the Japanese has its middle
    "messages-retry": ((110, 120, 262, 32), 237.5), "messages-area": ((110, 115, 262, 34), 241.5),
    "messages-start": ((110, 114, 262, 34), 238), "messages-title": ((100, 106, 282, 50), 244.5),
    "messages-save": ((110, 122, 262, 18), 238.5), "messages-corrupted": ((110, 121, 262, 18), 237),
    "leave_floor": ((90, 100, 302, 34), 238), "leave_floor-no": ((90, 100, 302, 34), 238),
}
# the same for the names' places; the middle is the mean of all 60 Japanese names
STATUS, RESULTS, CARDS = 391, (366, 433), (68, 222, 317, 411)


def skill(script, *args):
    r = subprocess.run([sys.executable, "-X", "utf8", str(Path(SCRIPTS) / script), *map(str, args)], cwd=ROOT,
                       stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8")
    return [f"{script}: {line}" for line in r.stdout.strip().splitlines()[-12:]] if r.returncode else []


def table(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


def unshown():
    """Redrawn pictures without a shot or a reason."""
    rows = {row["label"]: row for row in table(SHOWN)}
    out = [f"{row['id']}: not in {SHOWN.name}" for row in table(LABELS) if row["id"] not in rows]
    for name, row in rows.items():
        shots = [] if row["shots"] == "-" else row["shots"].split()
        if row["note"].startswith("in the game") and not shots:
            out.append(f"{name}: no shot")
        out += [f"{name}: no shot {shot}" for shot in shots if not (tour.EN / f"{shot}.png").exists()]
    want = [f"swap_{n:02d}" for n in range(1, 60, 4)] + [f"status_names-{n:02d}" for n in range(1, 60, 3)] \
        + [f"results_names-{n:02d}" for n in range(1, 60, 9)]
    return out + [f"names: no shot {shot}" for shot in want if not (tour.EN / f"{shot}.png").exists()]


def movie_faults():
    out = []
    for run, (_, names, _) in tour.RUNS.items():
        with (tour.EN / f"movies/{run}.tsv").open(encoding="utf-8") as f:
            seen = [row for row in csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE)]
        for name in names:
            shot = {int(row[1]) for row in seen if row[0] == name}
            out += [f"{run}: {name} frame {n} not shot" for n in tour.targets(name) if n not in shot]
        out += [f"{run}: {row[0]} frame {row[1]} not on the screen" for row in seen if not tour.in_step(row)]
    return out


def off_centre():
    """The texts that are not in the middle of their box: prompts, and all 60 names in the three places they show."""
    places = {shot: [place] for shot, place in CENTRED.items()}
    for first in range(1, warp.EOS + 1, 3):
        places[f"status_names-{first:02d}"] = [((342, 3 + 87 * n, 101, 13), STATUS) for n in range(3)]
    for first in range(1, warp.EOS + 1, 9):
        places[f"results_names-{first:02d}"] = [((334 + 67 * (n // 6), 98 + 16 * (n % 6), 63, 13), RESULTS[n // 6])
                                                for n in range(min(9, warp.EOS + 1 - first))]
    for first in range(1, warp.EOS + 1, 4):
        places[f"swap_{first:02d}"] = [((x - 33, 209, 67, 12), x) for x in CARDS]
    out = []
    for shot, boxes in places.items():
        _, _, bpp, rows = inkbox.read_png(str(tour.EN / f"{shot}.png"))
        for box, middle in boxes:
            margins = inkbox.margins(rows, bpp, box, 75, None, WHITE)
            if margins is None:
                out.append(f"{shot} {box}: no text")
            elif abs(got := box[0] + (margins[0] + box[2] - 1 - margins[1]) / 2 - middle) > OFF:
                out.append(f"{shot} {box}: {got:+} px from the middle")
    return out


def main():
    build = ROOT / "build/heavens-will_en.iso"
    jobs = {
        "smoke": lambda: skill("emu.py", build, "--out", "work/qa/smoke", "--route", "tools/routes/boot.txt", "--smoke"),
        "tour": lambda: [f"{part}: not shot on this build" for part in tour.stale()],
        "verdicts": lambda: skill("qa_gate.py", "check", "work/qa/manifest.tsv", "work/qa/verdicts"),
        "strings": lambda: skill("textcover.py", tour.EN / "cover", "build/strings.tsv"),
        "graphics": unshown, "movies": movie_faults, "centred": off_centre,
    }
    with ThreadPoolExecutor() as pool:
        results = dict(zip(jobs, pool.map(lambda job: job(), jobs.values())))
    for name, faults in results.items():
        print(f"{name}: {f'{len(faults)} faults' if faults else 'ok'}", *faults[:40], sep="\n  ")
    sys.exit(1 if any(results.values()) else 0)


if __name__ == "__main__":
    main()
