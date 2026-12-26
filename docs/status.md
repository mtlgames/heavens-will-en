# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon in progress (phase 0, setup, is done). Last build: a plain copy of the dump (2026-12-27).
- **Done:**
  - Setup: hooks, guard, PPSSPP, `build.py`, `check.py`, smoke route to the title menu.
  - Recon so far, in `docs/re/`: `data.dat` layout and names, executable address map, dialogue encoding and pointer
    table, delay digits, charset strings and font images. All dialogue is Shift-JIS in the executable, about 39,000
    characters.
- **Next (rest of phase 1):**
  - Finish the graphics survey: look at every unique GIM (`docs/re/graphics.md` lists what is left) and all movies.
  - Read the scripts that use the dialogue table: who speaks, choices, box and line limits.
  - Check the two data-file kana hits and whether the 大江戸 system strings can ever appear.
  - Test that a changed `data.dat` and a re-signed EBOOT boot.
  - A blind run (START, then mashing START/CIRCLE/CROSS) reaches the first playable room by frame 3924.
- **Open bugs:** none.
- **Waiting on the user:**
  - Keyboard input in the windowed PPSSPP is untested: Windows refused the focus change to an unattended script.
    Scripted input works. To check: open `tools/ppsspp/PPSSPPWindows64.exe`, load the disc, press Space (Start).
