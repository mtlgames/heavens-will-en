# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 4. Extract, not started (0 setup, 1 recon, 2 debug tool and 3 identity build are done). Last build:
  unpacked and repacked with no edits, byte-identical to the dump.
- **Done:**
  - Setup: hooks, guard, PPSSPP, `build.py`, `check.py`, smoke route to the title menu.
  - Recon (`docs/re/`, proven by `tools/check_recon.py`): archive, executable, dialogue table, inline commands,
    scripts, charsets and fonts, graphics and movie survey. A moved `data.dat` and a re-signed EBOOT boot.
  - Debug tool (`tools/debug/`, `docs/re/debug.md`): 43 scenes from a cold boot (`warp.py regen`), and a string
    viewer that shows any of the 1,895 lines in the game's box (`warp.py view all`).
  - Identity build: `build.py` reads `data.dat` from the dump, repacks it and patches it into the image;
    `build.py --identity` proves no edits give the dump back. Changed files go in `build.replacements()`.
- **Next (phase 4):** extract the text to `script/` with a roundtrip test and full coverage of the text ranges: the
  1,895 dialogue lines (`docs/re/text.md`), then the menu and system strings of the executable.
- **Later, from recon:**
  - Movies carry most of the burned-in text (about 25 minutes of typed boxes): re-encode and re-mux, keeping audio.
  - The executable must grow to hold the English text; a variable-width font is needed.
- **Open for phase 8 (graphics rows with no scene yet):** the leave-the-floor prompt (needs an unlocked exit) and the
  screen that draws the 60 `c_status` cards. Also four tutorial popups beyond the one in `eo_joined_tutorial`.
- **Open bugs:** none.
- **Waiting on the user:**
  - Keyboard input in the windowed PPSSPP is untested: Windows refused the focus change to an unattended script.
    Scripted input works. To check: open `tools/ppsspp/PPSSPPWindows64.exe`, load the disc, press Space (Start).
