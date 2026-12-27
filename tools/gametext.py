"""gametext.py: where the game's text lives in the executable, and the codec between its bytes and script/ text.

Offsets are file offsets in BOOT.BIN (docs/re/text.md). Script text is one line per string:
    \\n       line break (backslash, n)
    [0000]   inline command: four ASCII digits in the game's string (dialogue only)
    [XX]     any byte that is no printable Shift-JIS character, as two hex digits
"""
import re
import struct
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "script"
DELTA= 0x8803FAC                       # RAM address - file offset

# dialogue: a table of RAM pointers, one per line, into a block of NUL-terminated, 4-aligned strings
LINES = 1895
LINE_TABLE = 0x1E9318
DIALOGUE = (0x1D8368, 0x1E9314)
# script records {u32 script, u16 0, u16 flag, u16 character, u16 scene, u16[4] 0}; a script is 12-byte commands
RECORDS, RECORD_SIZE, RECORD_COUNT = 0x1FFD30, 20, 730
SAY, END = 9, 6

# strings outside the dialogue block: file offset -> box group
SYSTEM = {
    0x0AA724: "save_title",
    0x0B8154: "save_detail",
    0x1D228C: "prompt",
    0x1D22B0: "prompt",
    0x1D22F4: "prompt",
    0x1D231C: "prompt",
}
# left over from another game by the same developer: the only code that uses them (from 0x28620) is never called
DEAD = (0x0B818C, 0x0B81C4, 0x0B8200, 0x0B8234, 0x0B8250, 0x0B82AC, 0x0B82F0, 0x0B8310, 0x0B8334, 0x0B8368,
        0x0B8388, 0x0B8410, 0x0B84A4, 0x0B8538, 0x0B8594, 0x0B85AC, 0x0B8600, 0x0B8614, 0x0B8630, 0x0B8638,
        0x0B8644, 0x0B8654)
DEAD_REASON = "unused: left over from another game by the same developer, its code is never called (docs/re/text.md)"

# bytes that decode as Japanese but are not strings to translate
CHARSETS = {0x20364C: "dialogue font", 0x0AFB7C: "small font", 0x0B0944: "system font"}
NOT_TEXT = {
    **{at: f"character list of the {name}" for at, name in CHARSETS.items()},
    **{at: "single glyph the code draws by itself (button icons, padding)" for at in (0x0B7E08, 0x0B7E0C, 0x0B7E10, 0x0B7E54)},
    **{at: "line-break rule table: one punctuation mark each" for at in range(0x1D2250, 0x1D2271, 4)},
    0x0A8829: "binary table data", 0x0A9B48: "binary table data", 0x0AA257: "binary table data",
}
NOISE = ("環", "環#")                   # one bit pattern repeated through the model tables

# (character number, Japanese name, English name, sex): names from the c_statusNNN.gim cards, character 47's card is
# blank and takes the name it gives itself in its own lines
CAST = [(int(n), jp, en, sex) for n, jp, en, sex in (row.split() for row in """
1 ティア Tia F
2 ヒース Heath M
3 タリフ Tarif M
4 タラ Tara F
5 リル Rill M
6 ドリー Dolly F
7 ミュエ Mue M
8 ダリル Daryl F
9 トミー Tommy M
10 レイコ Reiko F
11 サリー Sally F
12 ラファ Rafa F
13 マシュー Matthew M
14 ヒュー Hugh M
15 ベン Ben M
16 イライザ Eliza F
17 ロブ Rob M
18 ルパー Luper M
19 レネ Rene F
20 ローズ Rose F
21 バリー Barry M
22 アマンダ Amanda F
23 トシ Toshi M
24 エリカ Erica F
25 マイク Mike M
26 ポール Paul M
27 ジーナ Gina F
28 ノア Noah M
29 ヘレン Helen F
30 ギャレット Garrett M
31 ジョル Jor M
32 ロビン Robin F
33 ニオ Nio M
34 ホリー Holly F
35 トマス Thomas M
36 ゼク Zek M
37 キップ Kip M
38 ユウコ Yuko F
39 ミシェル Michelle F
40 アーリー Arlie F
41 ジミー Jimmy M
42 エミー Emmy F
43 ジム Jim M
44 ウィン Wynn M
45 ジェリー Jerri F
46 エマ Emma F
47 マリー Marie F
48 ガイ Guy M
49 ココロ Kokoro M
50 マット Matt M
51 カオリ Kaori F
52 ファラ Farah F
53 アギ Agi M
54 パーエル Pael M
55 エイミー Amy F
56 ハンナ Hannah F
57 オーランド Orlando M
58 ジュゼ Jose M
59 トビー Toby M
60 フォニカ Phonica F
""".strip().splitlines())]
PLAYER = "Ness"                         # ネス: speaker 0 in the scripts

TOKEN = re.compile(r"\\n|\[([0-9]{4})\]|\[([0-9A-F]{2})\]")


def decode(raw, commands=False):
    """Script text for a string's bytes (without its NUL). commands: the dialogue's four-digit codes become tokens."""
    out, i = [], 0
    while i < len(raw):
        b = raw[i]
        if commands and 0x30 <= b <= 0x39:
            code = raw[i:i + 4]
            if len(code) != 4 or not code.isdigit():
                raise ValueError(f"digits that are no command in {raw!r}")
            out.append(f"[{code.decode()}]")
            i += 4
            continue
        size = 2 if 0x81 <= b <= 0x9F or 0xE0 <= b <= 0xFC else 1
        piece = raw[i:i + size]
        try:
            char = piece.decode("cp932")
            good = char.encode("cp932") == piece and char.isprintable() or char == "　"
        except UnicodeError:
            char, good = "", False
        if piece == b"\n":
            out.append("\\n")
        elif good and char not in "[]\\":
            out.append(char)
        else:
            out += [f"[{x:02X}]" for x in piece]
        i += len(piece)
    return "".join(out)


def encode(text, commands=False):
    """The inverse of decode. Raises on text that decode can't have written."""
    out, at = bytearray(), 0

    def plain(s):
        if any(c in "[]\\" for c in s):
            raise ValueError(f"unknown token in {text!r}")
        if commands and re.search("[0-9]", s):
            raise ValueError(f"ASCII digits would be read as a command: {text!r}")
        return s.encode("cp932")

    for m in TOKEN.finditer(text):
        out += plain(text[at:m.start()])
        if m[1]:
            out += m[1].encode()
        elif m[2]:
            out.append(int(m[2], 16))
        else:
            out.append(0x0A)
        at = m.end()
    out += plain(text[at:])
    return bytes(out)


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


def read_script(folder=SCRIPT):
    """{file name relative to script/: [row]}."""
    return {p.relative_to(folder).as_posix(): read_tsv(p) for p in sorted(folder.rglob("*.tsv"))}


def string(elf, at):
    return elf[at:elf.index(b"\0", at)]


def line_address(elf, n):
    return struct.unpack_from("<I", elf, LINE_TABLE + 4 * n)[0] - DELTA


def records(elf):
    """(character, flag, scene, [(line number, speaker)]) per script record, in list order. Flag 0: one of the two
    encounter conversations; flag 1: one of the ten in-mission talks."""
    for r in range(RECORD_COUNT):
        script, _, flag, character, scene = struct.unpack_from("<IHHHH", elf, RECORDS + RECORD_SIZE * r)
        at, said = script - DELTA, []
        while True:
            op, _, line, speaker = struct.unpack_from("<BB2h", elf, at)
            if op == SAY:
                said.append((line, speaker))
            if op == END:
                break
            at += 12
        yield character, flag, scene, said
