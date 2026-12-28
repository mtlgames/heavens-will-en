# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D9 come from the owner's standing answers for unattended runs (2026-12-27).

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-27 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first). |
| D2 | 2026-12-27 | Romanization source for names | official, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. Most names here are foreign ones in katakana (ティア, ヒース): spell those as the natural Western name. |
| D3 | 2026-12-27 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-27 | Abbreviations | engine work first (default), abbreviate | Engine work first; abbreviate only as a flagged last resort (skill default). |
| D5 | 2026-12-27 | Graphics text left in Japanese | none (default), list | Translate all of it. A Japanese logo stays only if it has no official English version; the title art here already carries "HEAVEN'S WILL" above the kana. |
| D6 | 2026-12-27 | Specs and plans | need approval, pre-approved | Pre-approved: go through every checkpoint without asking. |
| D7 | 2026-12-27 | Saves or savestates | - | None provided; build the debug tool. |
| D8 | 2026-12-27 | Review agent | claude, codex, opencode, antigravity | codex, through the skill's `scripts/review_agent.py` (the harness's setting wins over this file). |
| D9 | 2026-12-27 | Publishing | - | Stop at a built and verified release zip: never `gh release create`, never change the repo's visibility. |
| D10 | 2026-12-27 | Save editor in the debug tool | save editor, RAM pokes | RAM pokes (agent's call, pre-approved D6): PSP saves are encrypted, every screen a test needs is set in RAM, and the save and load screens are shot with a save the game writes in the same run. |
| D11 | 2026-12-27 | Strings left over from another game | translate, leave | Leave the 22 Japanese strings no code path reaches (agent's call, D6): nothing can draw them. They are in `script/system.tsv` and listed in `script/keep_jp.txt`. |
| D12 | 2026-12-27 | Character 59 is "Toby" on the card, "Beat" (ビート) in the self-introduction | unify, keep both | Keep the original's two names (agent's call, D6): line d1833 says Beat. |
| D13 | 2026-12-27 | English font and text engine | half-width cells, variable width | Variable width, Noto Sans SemiBold 13 px with the dark outline of the Japanese font (agent's call, D4 and D6): about 50 letters a line and 3 lines, so nothing needs abbreviating. |
| D14 | 2026-12-27 | Slow ellipsis | keep the pauses, drop them | Keep them: an English line writes `[0000].[0000].[0000].` where the Japanese types its dots slowly (agent's call, D6). |
| D15 | 2026-12-27 | Story movies | subtitles over the Japanese, redraw the boxes | Redraw (agent's call, D5 and D6): the Japanese is taken out of each box and caption, and the English is typed in its place at the same pace, whole a second before the box closes. Where the Japanese starts too late for that, the English line is there from the box's first frame; three boxes (h003, b042, c002: "Ah!") are on screen for less than a second in the original, so their line shows for the whole of it. Audio, length and file size stay as they were. |
| D16 | 2026-12-27 | Kana under the HEAVEN'S WILL logo | redraw as English, remove | Remove everywhere (title, icon, background, save icon, end of `op`): it only repeats the logo (agent's call, D5). |
| D17 | 2026-12-27 | Portraits 122, 150 and 164 with a placeholder note (仮) painted on them | translate the note, remove it | Remove the note, keep the art (agent's call, D6): it was the artists' reminder, not game text. |
| D18 | 2026-12-27 | Status card 47 has no name; name list entry 59 reads ビート for Toby | keep, correct | Card 47 now says Marie, the name from her own lines; the lists say Toby like the card (agent's call, D6). Line d1833 still says Beat (D12). |
| D19 | 2026-12-27 | Staff names in the credits | - | Hepburn, given name first (D1, D2). No official spelling was found; readings of rare names (Norimitsu Hiramatsu, Teppei Akehira, Kazutaka Soekawa, Akihito Sakuragi, Yu Shimaka, Myungsun Lee) are the likeliest ones, not confirmed. |
| D20 | 2026-12-27 | Some EOs call Ness by name before he gives it (d0232, d0736, d0750, d0915) | keep, drop the name | Keep, as in the Japanese (agent's call, D6): it happens with several EOs, and nothing shows it is a slip of the translation. |
| D21 | 2026-12-27 | Story-pass Minors that keep appearing on each new review round | fix every round, waive after real slips | Fix the first round (20) and the real slips of the second (6); waive the rest with the reason in `docs/polish.md` (agent's call, D6): every chapter is `ok`, what is left is taste, and any change re-opens its chapter. |
| D22 | 2026-12-27 | Six redrawn labels the game never shows (g0016, g0028-g0032) | drop, keep | Keep the redraws and waive their in-game shot (agent's call, D6): the reasons are in `docs/re/graphics_shown.tsv`. |
| D23 | 2026-12-27 | How the tour compares with the original | separate Japanese sheets, pairs on one sheet | Pairs (agent's call, D8): every row of `work/qa/tour` has the original's same screen to its right, so the reviewer can tell the game's own marks from ours. |
| D24 | 2026-12-27 | Space after an ellipsis inside a line | none ("I'm...Ness"), one | One space everywhere, as the movies already had (agent's call, D6): the visual QA flagged "here...I'm scared", and 145 lines were written that way beside 109 with the space. |
| D25 | 2026-12-27 | Re-encoded movies in the release patch | raise the patch audit's 16 MB limit, leave the movies Japanese, subtitle them at run time (engine work) | Raise the limit to 170 MB (agent's call, D6; `tools/release.py`): the patch carries 159 MB of its own, nearly all of it the movie segments redrawn in English (D15). Only changed segments are re-encoded, but their pictures are still the game's footage: check this before publishing the patch. |
| D26 | 2026-12-28 | Publish v1.0 | - | The owner asked to publish after the release report named the re-encoded movie footage (D25) and the PPSSPP-only testing: repo public and release v1.0 under `mtlgames`. This lifts D9 for v1.0 only; ask again for a later release. |
