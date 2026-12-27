# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release, done (all phases 0-9 pass). `release/HeavensWill_EN_v1.0.zip` (patch + README) is built and
  verified, not published. `build/heavens-will_en.iso` is the patched image it makes.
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
  - Phase 9: `tools/release.py`, the zip's README (`docs/release/README.md`), the 4 page shots, and an agent playtest
    (`docs/bugs.md`; `tools/debug/playstep.py` plays turn by turn with the analog stick). It found two stiff movie
    lines, fixed. In area 3 no playtester could reach an EO on foot, so one area-3 talk and its log were started by the
    debug tool and read.
- **Next:** nothing planned. Publishing is the owner's call. A change to the text, a picture or a movie needs
  `tools/build.py`, the three parts of `tools/tour.py`, verdicts for the changed sheets (AGENTS.md, Tour and QA gate),
  then `tools/release.py`.
- **Not checked by the tour:** the sound of the movies was not listened to (its packets are the original's, byte for
  byte), and `net_sprt.gim`'s two marks were never seen in the game (`docs/re/graphics_shown.tsv`).
- **Not tested on a real PSP:** the grown executable and the re-encoded movies run in PPSSPP only.
- **Open bugs:** none.
- **Waiting on the user:**
  - Before publishing: the patch is 160 MB because it carries the redrawn movie segments, which hold the game's own
    footage re-encoded. The release limit was raised from 16 MB to 170 MB for this (D25). If you would rather not
    distribute that, the other choices are Japanese movies or run-time subtitles (engine work).
  - Keyboard input in the windowed PPSSPP is untested: Windows refused the focus change to an unattended script.
    Scripted input works. To check: open `tools/ppsspp/PPSSPPWindows64.exe`, load the disc, press Space (Start).
  - Readings of six staff names in the credits are the likeliest ones, not confirmed (D19). Correct them in
    `gfx/movie/finalend.tsv` if you know better.
