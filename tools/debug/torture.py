"""torture.py: build and shoot the font's worst cases (docs/boxes.tsv, docs/re/text.md).

    python -X utf8 tools/debug/torture.py      -> work/qa/torture/view/id*.png, prompt.png, typed.png; exit 1 on a miss

d0000 types by itself, with pauses, at odd and even places; d0001-d0003 hold every glyph and double spaces; d0004 is
exactly as wide as the box allows; d0005 is the longest string in bytes; the first prompt holds the ASCII glyphs."""
import subprocess
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
sys.path.append(str(Path(__file__).resolve().parent))
import boxread  # noqa: E402
import build  # noqa: E402
import engfont  # noqa: E402
import english  # noqa: E402
import engine  # noqa: E402
from game import ROOT, Game  # noqa: E402
import warp  # noqa: E402

OUT, ISO = ROOT / "work/qa/torture", ROOT / "build/torture.iso"


def wrap(chars, font, limit):
    advance, lines = engfont.widths()[font], [""]
    for char in chars:
        if engfont.width(lines[-1] + char, advance) > limit:
            lines.append("")
        lines[-1] += char
    return "\\n".join(lines)


def exact(font, limit):
    """A line of exactly `limit` px."""
    advance = engfont.widths()[font]
    text = "Wide "
    while limit - engfont.width(text, advance) > 40:
        text += "m"
    fill = {advance[c]: c for c in "ilj.trsneo"}
    while rest := limit - engfont.width(text, advance):
        text += next(c for w, c in fill.items() if w == rest or rest - w >= min(fill))
    return text


def main():
    font, limit, lines = english.LIMITS["dialogue"]
    glyphs = wrap("".join(engfont.CODES) + "  a  b  c", font, limit).split("\\n")
    thin = exact(font, limit)
    longest = "\\n".join(["i" * ((engine.LONGEST - 2) // 3)] * 3)
    assert len(glyphs) <= 3 * lines
    texts = {"d0000": "Odd[0000].[0000].[0000]. Even[0000].[0000].[0000].\\nAre you[0000].[0000].[0000]. No, wait!",
             **{f"d{1 + i:04d}": "\\n".join(glyphs[i * lines:(i + 1) * lines]) or "x" for i in range(3)},
             "d0004": "\\n".join([thin] * lines), "d0005": longest,
             "x1D228C": "\\n".join(wrap("".join(map(chr, range(33, 127))), *english.LIMITS["prompt"][:2]).split("\\n")[:2])}
    build.build(ISO, {**english.texts(use_marker=True), **texts})
    OUT.mkdir(parents=True, exist_ok=True)
    bad = 0
    # typed at the game's own speed: nothing is poked, so a pause the typing code trips over would leave text missing
    g = Game(ISO, OUT / "runs/typed")
    try:
        for step in warp.scenes()["mission"][0] + ["script:0", "wait:420"]:
            warp.run_step(g, step)
        shot = Path(g.shot("typed.png")).replace(OUT / "typed.png")
        got = boxread.share(shot, engfont.encode(texts["d0000"]), boxread.BALLOONS[0])
        print(f"typed with pauses: {got:.3f}")
        bad += got < 0.99
    finally:
        g.close()
    for args in (["view", "0-5"], ["eo_prompt"]):
        bad += subprocess.call([sys.executable, "-X", "utf8", warp.__file__, *args, "--rom", str(ISO), "--out", str(OUT)])
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
