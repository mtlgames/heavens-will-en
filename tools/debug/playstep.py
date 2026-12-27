"""playstep.py: play the built game turn by turn, for an agent playtester (the skill's play.py cannot move the analog
stick, and the game walks only with it).

    python -X utf8 tools/debug/playstep.py SESSION --state work/states/mission.ppst      new session from a state
    python -X utf8 tools/debug/playstep.py SESSION --boot                               new session from a cold boot
    python -X utf8 tools/debug/playstep.py SESSION circle down:30 stick:0:1:40 wait:200
    python -X utf8 tools/debug/playstep.py SESSION --back 2                             undo the last 2 calls

Presses: KEY or KEY:N (tap, then wait N frames, 60 by default; circle cross square triangle start select up down left
right ltrigger rtrigger), stick:X:Y:N (hold the stick N frames; X right, Y up, -1..1), wait:N. --every N shoots every
N frames of the waits too. Every call starts from the last state, ends with a shot and a new state, and prints the
shots' paths. SESSION holds NNNN.ppst, NNNN.png and log.tsv (call, presses)."""
import argparse
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import warp  # noqa: E402
from game import Game, psp  # noqa: E402

BUILT = warp.ROOT / "build/heavens-will_en.iso"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("session", type=Path)
    ap.add_argument("presses", nargs="*")
    ap.add_argument("--state")
    ap.add_argument("--boot", action="store_true")
    ap.add_argument("--rom", default=str(BUILT))
    ap.add_argument("--back", type=int)
    ap.add_argument("--every", type=int)
    a = ap.parse_args()
    for press in a.presses:
        name = press.split(":")[0]
        if name not in psp.BUTTONS and name not in ("stick", "wait"):
            sys.exit(f"{press}: not a press")
    a.session.mkdir(parents=True, exist_ok=True)
    log = a.session / "log.tsv"
    rows = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
    if a.back:
        rows = rows[:max(1, len(rows) - a.back)]
        log.write_text("".join(f"{r}\n" for r in rows), encoding="utf-8", newline="\n")
        print(a.session / f"{len(rows) - 1:04d}.png")
        return
    new = a.state or a.boot
    if not rows and not new:
        sys.exit("a new session needs --state or --boot")
    n = 0 if new else len(rows)
    state = a.state if new else str(a.session / f"{n - 1:04d}.ppst")
    g = Game(a.rom, a.session / "run", state)
    g.scene, g.shots = "step", a.session
    try:
        if a.boot:
            g.boot_to_title_menu()
        elif new:
            g.step(2)
        shots = []

        def shoot(name):
            Path(g.shot("step.png")).replace(a.session / name)
            shots.append(a.session / name)

        for press in a.presses:
            name, _, rest = press.partition(":")
            if a.every and name == "wait":
                for k in range(int(rest) // a.every):
                    g.step(a.every)
                    shoot(f"{n:04d}-{len(shots):02d}.png")
                g.step(int(rest) % a.every)
            else:
                warp.run_step(g, press)
        shoot(f"{n:04d}.png")
        g.save_state(str(a.session / f"{n:04d}.ppst"))
    finally:
        g.close()
    rows = rows if not new else []
    log.write_text("".join(f"{r}\n" for r in [*rows, f"{n:04d}\t{' '.join(a.presses)}"]), encoding="utf-8", newline="\n")
    print(*shots, sep="\n")


if __name__ == "__main__":
    main()
