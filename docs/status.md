# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 7. Insert, fit, check, not started (0 setup, 1 recon, 2 debug tool, 3 identity build, 4 extract, 5 engine
  and 6 translate are done). `build/heavens-will_en.iso` has all the English: script, prompts, pictures and movies.
- **Done:**
  - Setup, recon (`docs/re/`), debug tool (`docs/re/debug.md`), identity build, extract, English text engine and width
    gate (`docs/re/text.md`, `docs/boxes.tsv`).
  - Script: all 1,895 dialogue lines and the system strings, reviewed per batch and per chapter (story pass, codex).
    The chapters show all 2,502 uses of the lines as the game plays them, with yes/no and party branches labelled
    (`tools/conversations.py`). Fixes go through `batches.py fix FILE --since none`; a changed chapter needs
    `storypass.py` again. A shared line must suit every use: look its id up in `work/qa/story/chapters` first.
  - Pictures: every `text` row of `docs/re/graphics.tsv` redrawn (`tools/stills.py`, `gfx/labels.tsv`), checked label
    by label in every copy.
  - The harness's review of phase 6 (2 Important, 5 Minor findings) is worked through: all fixed.
  - Movies: 256 boxes, 21 captions, the staff credits and the logo redrawn (`tools/movietext.py`, `tools/credits.py`);
    results are kept in `work/mov/en` and made again when text or painter changes (about 5 minutes for all).
- **Next (phase 7):** `romdiff`-style check that the image changes only in `data.dat`, `EBOOT.BIN` and the three PNGs;
  work through the 20 open Minors in `docs/polish.md` once (a fix needs `storypass.py` again, a movie line also a new
  render); then one command for the phase's check. Phase 6's check needs `build.py` run after any text change.
- **For phase 8:**
  - All seven English movies start and play in the emulator (`warp.py movie_op ...`, one shot each, up to 40 s in). Not
    checked in the game yet: their later parts, how each one ends, and the sound (its packets are unchanged).
  - Graphics rows with no scene yet: the leave-the-floor prompt (needs an unlocked exit), the screen that draws the 60
    `c_status` cards, and four tutorial popups beyond the one in `eo_joined_tutorial`.
- **Not tested on a real PSP:** the grown executable and the re-encoded movies run in PPSSPP only.
- **Open bugs:** none.
- **Waiting on the user:**
  - Keyboard input in the windowed PPSSPP is untested: Windows refused the focus change to an unattended script.
    Scripted input works. To check: open `tools/ppsspp/PPSSPPWindows64.exe`, load the disc, press Space (Start).
  - Readings of six staff names in the credits are the likeliest ones, not confirmed (D19). Correct them in
    `gfx/movie/finalend.tsv` if you know better.
