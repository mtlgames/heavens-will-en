# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool, not started (0 setup and 1 recon are done). Last build: a plain copy of the dump.
- **Done:**
  - Setup: hooks, guard, PPSSPP, `build.py`, `check.py`, smoke route to the title menu.
  - Recon (`docs/re/`, proven by `tools/check_recon.py`): archive, executable, dialogue table, inline commands, the
    730 scripts that say each line, charsets and fonts, graphics and movie survey. A moved `data.dat` and a re-signed
    EBOOT boot.
- **Next (phase 2):**
  - Warp to any scene from a cold boot. Leads: the script list at 0x1FFD30 (character and scene numbers), the script
    engine state at 0x8A81150-0x8A81180 (`docs/re/text.md`).
  - A blind run (START, then mashing START/CIRCLE/CROSS) reaches the first playable room by frame 3924.
  - `scenes.tsv` must cover menus, prompts, mission results, gallery and the movies too.
- **Later, from recon:**
  - Movies carry most of the burned-in text (about 25 minutes of typed boxes): re-encode and re-mux, keeping audio.
  - The executable must grow to hold the English text; a variable-width font is needed.
- **Open bugs:** none.
- **Waiting on the user:**
  - Keyboard input in the windowed PPSSPP is untested: Windows refused the focus change to an unattended script.
    Scripted input works. To check: open `tools/ppsspp/PPSSPPWindows64.exe`, load the disc, press Space (Start).
