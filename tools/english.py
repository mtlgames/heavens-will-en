"""english.py: the English text a build inserts, as the game's bytes: from script/, or the marker text.

The marker text replaces every string the game can show by its id and filler, as wide and as tall as its box allows,
so a tour shows at once which string a box holds, whether it fits, and any text that was not extracted."""
import engfont
import gametext

FILLER = "The quick brown fox jumps over the lazy dog while seven wizards mix big jugs of quartz vodka, " * 4
# box: (font, widest line in px, lines). Measured in game: docs/boxes.tsv
LIMITS = {"dialogue": ("dialogue", 346, 3), "prompt": ("prompt", 264, 2)}
# the save strings are drawn by the PSP's own save screen; the format codes must stay, in order
SYSTEM_MARKER = {"x0AA724": "(x0AA724) The quick brown fox jumps over",
                 "x0B8154": "(x0B8154) Time %02d:%02d:%02d the quick\\nPlaythrough %d the quick brown fox jumps\\n"
                            "%d stages cleared the quick brown fox j\\n"}


def fill(start, font, limit, lines):
    """start and filler words, broken into exactly `lines` lines, each filled to the last pixel that still fits."""
    advance = engfont.widths()[font]
    text, out = start + FILLER, []
    for _ in range(lines):
        text = text.lstrip()
        n = 1
        while engfont.width(text[:n + 1], advance) <= limit:
            n += 1
        out.append(text[:n])
        text = text[n:]
    return "\\n".join(out)


def marker(row):
    if row["id"] in SYSTEM_MARKER:
        return SYSTEM_MARKER[row["id"]]
    return fill(f"({row['id']}) ", *LIMITS[row["box"]])


def system_bytes(text):
    """The save strings go through sprintf and the PSP's own font: plain ASCII, digits as they are."""
    return text.replace("\\n", "\n").encode("ascii")


def texts(use_marker=False, overrides=()):
    """{id: script text} of the strings that have English. overrides: "ID=text" strings that win over both."""
    out = {}
    for rows in gametext.read_script().values():
        for row in rows:
            if row["box"] == "unused":
                continue
            # the new prompt code draws no Japanese: a prompt with no English yet shows its marker, not nothing
            text = marker(row) if use_marker or row["box"] == "prompt" and not row["en"] else row["en"]
            if text:
                out[row["id"]] = text
    for item in overrides:
        name, _, text = item.partition("=")
        out[name] = text
    return out


def encoded(by_id):
    """engine.patch's argument from {id: script text}."""
    lines, strings = {}, {}
    for name, text in by_id.items():
        number = int(name[1:], 10 if name[0] == "d" else 16)
        if name[0] == "d":
            lines[number] = engfont.encode(text)
        elif gametext.SYSTEM[number] == "prompt":
            strings[number] = engfont.encode(text)
        else:
            strings[number] = system_bytes(text)
    return {"lines": lines, "strings": strings}
