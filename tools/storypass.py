"""storypass.py: the story pass of phase 6 (docs/story-reviewer-brief.md), through the review agent.

    python -X utf8 tools/storypass.py [CHAPTER_NUMBER..]   # regenerate the chapters, review the ones with no current
                                                           # verdict (all, or only these numbers), write the verdicts
    python -X utf8 tools/storypass.py --check              # exit 0 when every chapter has a current ok/fixed

Reports: work/qa/story/reports/<chapter>.md. After fixing a chapter's issues run it again: a changed chapter needs a
new review. Minors go to docs/polish.md."""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STORY = ROOT / "work/qa/story"
MANIFEST, VERDICTS, CHAPTERS, REPORTS = STORY / "manifest.tsv", STORY / "verdicts", STORY / "chapters", STORY / "reports"
AGENT = os.environ.get("REVIEW_AGENT", "codex")         # docs/decisions.md
INPUTS = ("docs/story-reviewer-brief.md", "docs/synopsis.md", "docs/style-reference.md", "glossary.md")


def run(*args, **kw):
    return subprocess.run([sys.executable, "-X", "utf8", *map(str, args)], cwd=ROOT, encoding="utf-8",
                          capture_output=True, **({"stdin": subprocess.DEVNULL} if "input" not in kw else {}), **kw)


def gate(*args):
    return run("tools/skill.py", "qa_gate.py", *args)


def refresh():
    made = run("tools/batches.py", "chapters")
    if made.returncode:
        sys.exit(made.stdout + made.stderr)
    VERDICTS.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(exist_ok=True)
    gate("init", MANIFEST, CHAPTERS, "--glob", "*.txt")


def review(chapter):
    parts = ["You are the reviewer the brief below describes. Every input is in this message; answer with the report only."]
    parts += [f"===== {p} =====\n{(ROOT / p).read_text(encoding='utf-8')}" for p in INPUTS]
    parts.append(f"===== THE CHAPTER: {chapter} =====\n{(CHAPTERS / f'{chapter}.txt').read_text(encoding='utf-8')}")
    report = REPORTS / f"{chapter}.md"
    done = run("tools/skill.py", "review_agent.py", AGENT, "--out", report, input="\n\n".join(parts))
    return f"{chapter}: the review failed\n{done.stdout[-500:]}{done.stderr[-500:]}" if done.returncode else ""


def record(chapter):
    """The verdict file and the Minors of a finished review. One at a time: each appends to docs/polish.md."""
    report = REPORTS / f"{chapter}.md"
    verdict = gate("verdict", report, VERDICTS / f"{chapter}.tsv", "--polish", "docs/polish.md")
    return f"{chapter}: {verdict.stdout.strip()} {verdict.stderr.strip()}"


def main(argv):
    refresh()
    if argv == ["--check"]:
        checked = gate("check", MANIFEST, VERDICTS)
        print(checked.stdout + checked.stderr)
        return checked.returncode
    todo = {line.split("\t")[0] for line in gate("todo", MANIFEST, VERDICTS, "--size", "1").stdout.splitlines()}
    names = [p.stem for p in sorted(CHAPTERS.glob("*.txt")) if p.stem in todo and (not argv or str(int(p.stem[:2])) in argv)]
    print("to review:", " ".join(names) or "none")
    with ThreadPoolExecutor(4) as pool:                     # the skill's limit (references/translation.md)
        failed = 0
        for name, failure in zip(names, pool.map(review, names)):
            print(failure or record(name), flush=True)
            failed |= bool(failure)
    return int(failed)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
