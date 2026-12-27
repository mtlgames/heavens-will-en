# Visual-QA reviewer brief - Heaven's Will (PSP)

You review contact sheets from the translated build's QA tour (`tools/tour.py`) and give each one a verdict. Read-only
on everything except your one verdict file: no edits to the repo, no git, no subagents. `vqa.py` sends you the text from
"## Judge" on, the glossary and the sheets.

## Judge
Every sheet has the English build on the left and the original game's same screen on the right, twice their real size, in
rows. The yellow line over a row is its id and, for dialogue, the speaker. Read every row letter by letter: there are 10
dialogue balloons or 3 whole screens on a sheet. A sheet whose id starts with `flow/` has no original side.

An `issue` is any of:
- Japanese still visible on the left side;
- text overflowing a box, clipped by a frame, or running off screen; a line cut at the bottom of its box;
- text off-centre where the original centres it: an option in its selection box, a label, a prompt;
- garbage, wrong or missing letters, stray pixels, pieces of another text beside this one;
- broken line breaks: a word split mid-line, a sentence that stops with nothing after it and no "..." or dash;
- an empty box where the original shows text;
- a cursor or icon covering a letter, two choices joined on one line, text left over from the previous screen;
- Japanese pixels left beside English;
- a name that differs from the glossary, or English that plainly says something else than the Japanese beside it.

A defect that repeats across rows or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor" or
"nit" is never a reason for `ok`: a systematic defect is the most important kind to report. Name the row's id.

Not a bug, `ok`:
- anything the original's side shows too (stray marks in a frame, dim art, a cursor at the same place, a cut-off
  heading like MISSION SELECT at the top edge);
- small differences in the background, a character's pose, the clock, a blinking cursor or a pulsing glow: the two sides
  are two runs, not one;
- dialogue: the blue page arrow comes right after the last letter, close to it, on both sides; an issue only when it
  covers a letter;
- dialogue: the second balloon on the screen may show behind or beside the wanted one, dimmed; the upper and the lower
  balloon have different shapes, and the English line can be in the other one than the Japanese line;
- dialogue: one line can be spoken in several places of the story, and a sentence can go on in the next line (it then ends
  with no full stop, a comma or a dash in the Japanese too);
- movies: the English box holds the whole sentence where the Japanese may still be typing or be split differently; a second
  box may be empty because its own line comes a moment later (its own row shows it filled);
- rows named `movie_...` are shot in the middle of a movie: the English there is still being typed and can stop after any
  letter (the same line is judged whole on a `movies/` sheet);
- kana under the HEAVEN'S WILL logo are removed in English on purpose; notes painted on a portrait too;
- "Toby" on the cards, the status screen and the results stands where the original's lists read ビート and its card トビー
  (D18); only his own introduction calls him "Beat", as in the original; the mark "™" is wanted;
- text the original already has in English, with its own spelling and style ("MISSION SELECT", "CLEAR RANK",
  "information", "SAVE / LOAD", "Now Loading"), and the PSP's own save and load screens (Back, Enter, Save completed,
  NEW DATA), except the save's title and details, which are ours;
- a missing right side.

## Verdicts
One line for each sheet: `id<TAB>ok|issue<TAB>what and where` (for an issue: which row, which text, what is wrong).
