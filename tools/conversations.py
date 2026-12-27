"""conversations.py: the dialogue as the game plays it, from the script records (docs/re/text.md, "Scripts").

    python -X utf8 tools/conversations.py 51        # character 51's conversations: labels, line ids, speakers

script/ holds each line once, at its first use; the game says many lines in several conversations. scenes() walks every
record and gives each use of a line under a label that says when it plays: after a yes or a no, with or without another
EO in the party. The story pass reads its chapters from here."""
import itertools
import struct
import sys
from functools import cache
from pathlib import Path
from typing import NamedTuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gametext  # noqa: E402

CHOICE, JUMP, END, IF_WITH, SAY, IF_WITHOUT = 3, 4, 6, 7, 9, 8
NOBODY = 61                             # the empty second character of IF_WITH and IF_WITHOUT
YES = "yes"                             # the player's answer, beside the characters in a path's facts
NAMES = {0: gametext.PLAYER, **{n: en for n, _, en, _ in gametext.CAST}}


class Say(NamedTuple):
    line: int
    speaker: str


class Scene(NamedTuple):
    character: int
    title: str
    parts: list                         # labels (str) and lines (Say), in script order


def commands(elf, script):
    """[(opcode, args)] of a script."""
    at, out = script - gametext.DELTA, []
    while not out or out[-1][0] != END:
        op, _, *args = struct.unpack_from("<BB5h", elf, at)
        out.append((op, args))
        at += 12
    return out


def run(script, facts):
    """The command numbers one play-through executes. facts: {character: in the party?, YES: the answer}."""
    at, seen = 0, []
    while True:
        if at in seen:
            raise ValueError(f"the script loops at command {at}")
        seen.append(at)
        op, args = script[at]
        if op == END:
            return seen
        if op == CHOICE:                # the next command is the jump for yes, the one after it the jump for no
            at += 1 if facts[YES] else 2
        elif op == JUMP:
            at = args[0]
        elif op in (IF_WITH, IF_WITHOUT):
            there = any(facts[c] for c in args[1:3] if c != NOBODY)
            at = args[0] if there == (op == IF_WITH) else at + 1
        else:
            at += 1


def when(facts, played):
    """The label of what plays only on some paths: the value of each fact that matters. played: a set of tuples of
    True/False in the order of facts."""
    everything = set(itertools.product((True, False), repeat=len(facts)))
    if played == everything:
        return "always"
    said = []
    people = [n for n, fact in enumerate(facts) if fact != YES]
    parties = {tuple(p[n] for n in people) for p in played}
    answers = {p[facts.index(YES)] for p in played} if YES in facts else {True, False}
    if len(played) != len(parties) * (len(answers) if YES in facts else 1):
        raise ValueError(f"the party and the answer decide together: {facts} {sorted(played)}")
    if len(answers) == 1:
        said.append("the player answers YES" if True in answers else "the player answers NO")
    if len(parties) < 2 ** len(people):
        names = [NAMES[facts[n]] for n in people]
        need = [n for n in range(len(people)) if len({p[n] for p in parties}) == 1]
        if len(parties) == 2 ** (len(people) - len(need)):
            said += [f"{names[n]} is {'' if next(iter(parties))[n] else 'not '}in the party" for n in need]
        elif len(parties) == 2 ** len(people) - 1 and not any(all(not v for v in p) for p in parties):
            said.append(f"{' or '.join(names)} is in the party")
        else:
            raise ValueError(f"no words for {names} {sorted(parties)}")
    return "only if " + " and ".join(said)


def parts(script):
    """Labels and lines of one script. A label holds until the next one."""
    facts = sorted({c for op, args in script if op in (IF_WITH, IF_WITHOUT) for c in args[1:3] if c != NOBODY})
    facts += [YES] * any(op == CHOICE for op, _ in script)
    played = {}
    for values in itertools.product((True, False), repeat=len(facts)):
        for at in run(script, dict(zip(facts, values))):
            played.setdefault(at, set()).add(values)
    out, now = [], "always"
    for at, (op, args) in enumerate(script):
        if op == CHOICE:
            out.append("the player chooses: take this EO along (YES) or refuse (NO)")
        if op == SAY:
            if at not in played:
                raise ValueError(f"no path reaches command {at}")
            label = when(facts, played[at])
            if label != now:
                out.append(label)
                now = label
            out.append(Say(args[0], NAMES[args[1]]))
    return out


@cache
def scenes(elf):
    """Every script record as a Scene, by character, first meeting first."""
    out = []
    for n in range(gametext.RECORD_COUNT):
        script, _, talk, character, number = struct.unpack_from("<IHHHH", elf, gametext.RECORDS + gametext.RECORD_SIZE * n)
        title = f"{NAMES[character]}: {['first visit', 'return visit, after a refusal'][number]}" if not talk else \
            f"{NAMES[character] if character else 'Ness, alone in the party'}: remark {number}, after a floor"
        out.append(((character, talk, number), Scene(character, title, parts(commands(elf, script)))))
    return [scene for _, scene in sorted(out, key=lambda item: item[0])]


if __name__ == "__main__":
    import extract
    for scene in scenes(extract.executable()):
        if str(scene.character) in sys.argv[1:]:
            print(f"# {scene.title}")
            for part in scene.parts:
                print(f"  -- {part}" if isinstance(part, str) else f"  d{part.line:04d} {part.speaker}")
