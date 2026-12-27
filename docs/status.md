# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translate, not started (0 setup, 1 recon, 2 debug tool, 3 identity build, 4 extract and 5 engine and
  marker build are done). Last build: no English yet; the marker build boots, tours and shows every line.
- **Done:**
  - Setup: hooks, guard, PPSSPP, `build.py`, `check.py`, smoke route to the title menu.
  - Recon (`docs/re/`, proven by `tools/check_recon.py`): archive, executable, dialogue table, inline commands,
    scripts, charsets and fonts, graphics and movie survey.
  - Debug tool (`tools/debug/`, `docs/re/debug.md`): 44 scenes from a cold boot (`warp.py regen`), and a string
    viewer that shows any of the 1,895 lines in the game's box and reads the English back (`warp.py view all`).
  - Identity build: `build.py --identity` proves no edits give the dump back.
  - Extract: `script/` holds the 1,895 dialogue lines (31,900 characters with the system strings, one file per
    character) and the executable's 28 other strings (22 of them unused). The glossary has the cast.
  - Engine (`tools/engine.py`, `asm/`, `docs/re/text.md` "English text"): variable-width English font, strings in a
    block added to the executable, re-signed EBOOT. `build.py` inserts whatever English `script/` has; lines without
    English stay Japanese, prompts without English show their marker.
  - Width gate: `docs/boxes.tsv`, `tools/check_boxes.py`. Dialogue 3 lines of 346 px (about 50 letters each) and 250
    bytes, prompts 2 lines of 264 px, save strings 38 letters.
- **Next (phase 6):** set up the batches and translate; redraw the graphics rows beside them (`docs/re/graphics.md`).
  - Copying `batches.py`: skip box `unused` in `needs_english`, add `[0000]` to `FREE`, make `story()` read TSV (it
    reads JSON only), and take `width()` and the limits from `engfont.py` and `english.LIMITS`. Lines break only at a
    stored `\n`, so wrap the English before it goes into `script/`.
  - The harness runs the checks with an invalid stdin: every `subprocess` call that redirects output needs
    `stdin=subprocess.DEVNULL` (or `input=`), else it dies with WinError 6.
  - The save description's `%02d:%02d:%02d`, `%d`, `%d` must stay in order.
- **Later, from recon:**
  - Movies carry most of the burned-in text (about 25 minutes of typed boxes): re-encode and re-mux, keeping audio.
- **Open for phase 8 (graphics rows with no scene yet):** the leave-the-floor prompt (needs an unlocked exit) and the
  screen that draws the 60 `c_status` cards. Also four tutorial popups beyond the one in `eo_joined_tutorial`.
- **Not tested on a real PSP:** the grown executable runs in PPSSPP only so far.
- **Open bugs:** none.
- **Waiting on the user:**
  - Keyboard input in the windowed PPSSPP is untested: Windows refused the focus change to an unattended script.
    Scripted input works. To check: open `tools/ppsspp/PPSSPPWindows64.exe`, load the disc, press Space (Start).
