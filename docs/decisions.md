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
