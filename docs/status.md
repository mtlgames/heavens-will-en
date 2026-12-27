# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release, not started (0 setup, 1 recon, 2 debug tool, 3 identity build, 4 extract, 5 engine,
  6 translate, 7 insert and 8 QA are done). `build/heavens-will_en.iso` has all the English: script, prompts, pictures
  and movies.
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
  - Phase 7: `tools/check_insert.py` builds, runs every check and audits the image (it differs from the dump only in
    `data.dat`, `EBOOT.BIN` and the three PNGs). `docs/polish.md` has no open line (D21).
  - The harness's review of phase 7 (4 Important, 1 Minor) is worked through: all fixed. `tools/audit.py` states apart
    from the patcher where a build may write (a new write needs its place added there), decodes every slot of the built
    executable, looks for other readers of replaced strings, checks the fonts and each container's untouched bytes;
    `engine.patch` refuses a branch into a replaced loop; a cached movie carries a digest; `jp_left.py` and
    `check_boxes.py` run inside `check_insert.py`.
  - Phase 8: the final build was toured whole and laid beside the original (`tools/tour.py`): all 1,895 lines in their
    balloons, 76 scenes with every menu, message box, hint, name and swap card, the stress cases, and all seven story
    and credit movies played to their end where the game plays them, up to the save after each ending. codex passed
    every sheet (`docs/visual-qa-brief.md`); `tools/check_qa.py` is the gate. Fixed on the way: cut and doubled memory
    stick messages, button hints that sat too high, an off-centre heading, movie boxes that ate the border of the next
    one, ellipses with no space after them (D24).
- **Next (phase 9):** `tools/release.py` from the skill's `assets/release.py`, README, the 4 page shots, the agent
  playtest. A change to the text, a picture or a movie needs `tools/build.py`, the three parts of `tools/tour.py`, then
  verdicts for the changed sheets (AGENTS.md, Tour and QA gate).
- **Not checked by the tour:** the sound of the movies was not listened to (its packets are the original's, byte for
  byte), and `net_sprt.gim`'s two marks were never seen in the game (`docs/re/graphics_shown.tsv`).
- **Not tested on a real PSP:** the grown executable and the re-encoded movies run in PPSSPP only.
- **Open bugs:** none.
- **Waiting on the user:**
  - Keyboard input in the windowed PPSSPP is untested: Windows refused the focus change to an unattended script.
    Scripted input works. To check: open `tools/ppsspp/PPSSPPWindows64.exe`, load the disc, press Space (Start).
  - Readings of six staff names in the credits are the likeliest ones, not confirmed (D19). Correct them in
    `gfx/movie/finalend.tsv` if you know better.
