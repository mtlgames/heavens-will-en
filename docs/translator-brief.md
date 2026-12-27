# Translator brief - Heaven's Will (PSP)

You translate part of the Japanese script of Heaven's Will into English for a fan patch: a grim science-fiction
survival game in which Ness, who has lost his memory, talks captive test subjects into helping him escape a lab.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the
next. Do all translation yourself; do not dispatch subagents. Don't edit anything but your output files.
Read files over ~4 KB in parts (Read with offset/limit); a whole read of a big file may come back cut.

## Read first
1. `docs/style-reference.md` - fixed phrasings, the voice of each speaker, example pairs. Match them.
2. `build/terms_<batch>.txt` - binding glossary rows for this batch (full table: `glossary.md`).
3. `docs/synopsis.md` - plot, who is who, how the lines are used (yes and no answers!), late reveals.

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>box<TAB>scene<TAB>Japanese`. `\n` is a line break: translate the row as one utterance. Rows are in
play order inside one character; a new character starts at the next `meet0`. `A/B` in the speaker column: several
people say this same row, so it must fit all of them. Rows after a yes/no choice are alternatives, not a sequence.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order. Straight quotes, `--`, ASCII.
- `…` (one character) is an ellipsis the game types slowly. Where the Japanese row has `…`, the English has at least one
  `…`, at the matching place; where it has none, write `...` if you need an ellipsis. No space before `…`, a
  space after it (`I'm… Ness.`) except where it opens the line (`…I see.`) or a mark follows (D24).
- Don't write `\n`: the tool wraps the text to the box (3 lines of about 50 letters). Aim for 100 characters or
  fewer. Write `\n` by hand only where a line must break.

## Validate
Run `python -X utf8 tools/batches.py check <batch>` from the repo root and fix every reported id until it prints OK.
Dry-run one line with `python -X utf8 tools/batches.py fit --id d0001 "text"`.

## Style
- Faithful: keep the information and order of ideas; adapt idiom, not meaning; add nothing, skip nothing.
- Dropped subjects: work out who is meant from the neighbours before writing I, you or they.
- Keep the speaker audible: turn the Japanese register into the English devices of the voice table. A line any
  speaker could have said is a mistake, but don't overdo an accent.
- The same Japanese by the same speaker gets the same English (many talk rows repeat).
- Names and terms exactly as in the glossary; never abbreviate. If a line can't fit without losing meaning, keep the
  meaning and report it as `LONG: id`.
- Honorifics: kept, hyphenated (-san). Names in Western order.
- THX numbers: `THX7021`, digits together.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`.
