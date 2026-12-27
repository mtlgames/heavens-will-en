# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build, not started (0 setup, 1 recon, 2 debug tool, 3 identity build and
  4 extract are done). Last build: unpacked and repacked with no edits, byte-identical to the dump.
- **Done:**
  - Setup: hooks, guard, PPSSPP, `build.py`, `check.py`, smoke route to the title menu.
  - Recon (`docs/re/`, proven by `tools/check_recon.py`): archive, executable, dialogue table, inline commands,
    scripts, charsets and fonts, graphics and movie survey. A moved `data.dat` and a re-signed EBOOT boot.
  - Debug tool (`tools/debug/`, `docs/re/debug.md`): 43 scenes from a cold boot (`warp.py regen`), and a string
    viewer that shows any of the 1,895 lines in the game's box (`warp.py view all`).
  - Identity build: `build.py` reads `data.dat` from the dump, repacks it and patches it into the image;
    `build.py --identity` proves no edits give the dump back. Changed files go in `build.replacements()`.
  - Extract: `script/` holds the 1,895 dialogue lines (31,900 characters with the system strings, one file per
    character) and the executable's 28 other strings (22 of them unused); `tools/extract.py --check` proves
    roundtrip and coverage. The glossary has the cast.
- **Next (phase 5):** the width gate and the marker build. Font decision (all glyph cells are full-width: variable
  width or half-width cells), grow the executable and relocate the strings (`docs/re/text.md` "Space"), read the
  punctuation table's code (0x1D2250), measure every box group (`dialogue`, `prompt`, `save_detail`, `save_title`).
- **For phase 6:** when copying `batches.py`, skip box `unused` in `needs_english`, add `[0000]` to `FREE`, and make
  `story()` read TSV (it reads JSON only).
- **Later, from recon:**
  - Movies carry most of the burned-in text (about 25 minutes of typed boxes): re-encode and re-mux, keeping audio.
  - The executable must grow to hold the English text; a variable-width font is needed.
- **Open for phase 8 (graphics rows with no scene yet):** the leave-the-floor prompt (needs an unlocked exit) and the
  screen that draws the 60 `c_status` cards. Also four tutorial popups beyond the one in `eo_joined_tutorial`.
- **Open bugs:** none.
- **Waiting on the user:**
  - Keyboard input in the windowed PPSSPP is untested: Windows refused the focus change to an unattended script.
    Scripted input works. To check: open `tools/ppsspp/PPSSPPWindows64.exe`, load the disc, press Space (Start).
