# Heaven's Will (PSP) English translation

Skill: translate-retro-game (Claude Code: plugin, enabled in .claude/settings.json; other agents: its SKILL.md); `python tools/skill.py` prints its folder. Read it before disc, text or QA work. `"$(python tools/skill.py)"` works in bash and PowerShell; never paste a `plugins/cache/<hash>` path.

## Commands (run from repo root)
- Hooks:    `git config core.hooksPath tools/hooks` (once per clone)
- Unpack:   `python -X utf8 "$(python tools/skill.py)/scripts/iso9660.py" x "rom/Heavens Will.iso" work/iso`, then `python -X utf8 tools/datfile.py x work/dat`
- Build:    `python -X utf8 tools/build.py`    -> build/heavens-will_en.iso (checks the dump against `rom.sha1` first; `--identity`: no edits, must equal the dump)
- Check:    `python -X utf8 tools/check.py`    (tests; the pre-commit hook runs this)
- Insert:   `python -X utf8 tools/check_insert.py` (phase 7: fresh build, all checks, image differs only where intended)
- Text:     `python -X utf8 tools/extract.py` (rewrites script/, keeps English); `--check`: roundtrip and coverage
- Graphics: `python -X utf8 tools/stills.py` (pictures); movies: `tools/moviescan.py hw_intro close01 close02 close03` once, then `tools/movietext.py fit|make|sheet` (docs/re/graphics.md)
- Story:    `python -X utf8 tools/storypass.py [--check]` (chapter reviews); `tools/check_translated.py` (phase 6)
- Recon:    `python -X utf8 tools/check_recon.py` (phase 1; needs `gim.py scan work/dat --out work/gim`)
- Smoke:    `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/heavens-will_en.iso --out work/qa/smoke --route tools/routes/boot.txt --smoke` (ends on NEW GAME / LOAD GAME)
- Warp:     `python -X utf8 tools/debug/warp.py list|SCENE...|regen|view IDS` (docs/re/debug.md); never ask the user to play to a scene
- Boxes:    `python -X utf8 tools/check_boxes.py` (every English line against its box in pixels; `--game`: marker build, all lines read back from the screen); one line's text: `build.py --qa d0001=text`
- Tour:     `python -X utf8 tools/tour.py scenes|view|movies` (three runs at once, about 10 minutes; one NAME: only that), then `sheets` (English beside the original in work/qa/tour); `jp`: the original's shots, once
- QA gate:  `python -X utf8 tools/check_qa.py` (phase 8); new sheets first need `skill.py qa_gate.py init|todo` and `skill.py vqa.py codex` (docs/visual-qa-brief.md)
- Release:  `python -X utf8 tools/release.py --version X.Y [--force]` -> release/*.zip (runs every gate; never publish without the user)
- Playtest: `python -X utf8 tools/debug/playstep.py SESSION --state S|--boot|PRESS...` (turn by turn with the analog stick; docs/playtester-brief.md)
- Clean:    `python -X utf8 "$(python tools/skill.py)/scripts/clean.py" .` (published projects: lists rebuildable/downloadable files; `--yes` deletes); never `tools/clean.py`, an older copy that also deletes QA records

## Paths
- Original disc: `rom/Heavens Will.iso` (ULJM05186 v1.01, gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`).
- Emulator: PPSSPPHeadless QA fork `qa-4` (one per machine, `fetch_emu.py ppsspp-headless`) for `emu.py`; windowed PPSSPP v2.0.2 in `tools/ppsspp/` for people (`fetch_emu.py ppsspp`). No Lua on PSP. Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/` (tsv: one file per character, `system.tsv`; codec `tools/gametext.py`). Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- English text is one byte per character from `tools/engfont.py`; write plain text (digits too) in `script/`, `\n` where a line breaks, `[0000]` before each dot of a slow ellipsis. At most 3 lines of 346 px and 250 bytes (`docs/boxes.tsv`).
- BOOT.BIN on the disc is the plain executable; the game boots the encrypted EBOOT.BIN, so patches go there, re-signed.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
