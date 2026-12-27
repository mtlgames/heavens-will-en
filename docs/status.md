# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 3. Identity build, not started (0 setup, 1 recon and 2 debug tool are done). Last build: a plain copy of
  the dump.
- **Done:**
  - Setup: hooks, guard, PPSSPP, `build.py`, `check.py`, smoke route to the title menu.
  - Recon (`docs/re/`, proven by `tools/check_recon.py`): archive, executable, dialogue table, inline commands,
    scripts, charsets and fonts, graphics and movie survey. A moved `data.dat` and a re-signed EBOOT boot.
  - Debug tool (`tools/debug/`, `docs/re/debug.md`): 43 scenes from a cold boot (`warp.py regen`), and a string
    viewer that shows any of the 1,895 lines in the game's box (`warp.py view all`).
- **Next (phase 3):** unpack and repack `data.dat` and the ISO with no edits, byte-identical, as a test.
- **Later, from recon:**
  - Movies carry most of the burned-in text (about 25 minutes of typed boxes): re-encode and re-mux, keeping audio.
  - The executable must grow to hold the English text; a variable-width font is needed.
- **Open for phase 8 (graphics rows with no scene yet):** the leave-the-floor prompt (needs an unlocked exit) and the
  screen that draws the 60 `c_status` cards. Also four tutorial popups beyond the one in `eo_joined_tutorial`.
- **Open bugs:** none.
- **Waiting on the user:**
  - Keyboard input in the windowed PPSSPP is untested: Windows refused the focus change to an unattended script.
    Scripted input works. To check: open `tools/ppsspp/PPSSPPWindows64.exe`, load the disc, press Space (Start).
