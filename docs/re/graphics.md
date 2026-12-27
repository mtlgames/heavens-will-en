# Graphics text survey (complete, 2026-12-27)

`graphics.tsv` has a verdict for every unique GIM (321 of 482 copies), the non-GIM images and all nine movies;
`tools/check_recon.py` fails when one is missing. Sheets: `gim.py scan work/dat --out work/gim`, then
`python -X utf8 tools/gimsheets.py`. A redraw must be written to every copy listed in `work/gim/index.tsv`.

Rows marked `text` are all to be translated (D5):

- **Prompts** (two sheets of the same sentences, several copies), status screen labels, leave-floor prompt, button help.
- **Names:** 60 status cards and two katakana name lists (mission results, leave-floor sheet).
- **Small marks:** gallery type labels, おや/こ, three portraits with a placeholder caption painted on them.
- **Logos:** kana under HEAVEN'S WILL on the title, XMB icon and background, save icon and the end of `op`.
- **XMB synopsis:** `PIC0.PNG`.

## Movies
`data/movie/*.pms` are MPEG program streams with H.264 video (480x272, 29.97 fps). ffmpeg lists only the video; the
credits name voice actors, so there is probably ATRAC3+ audio in private stream 0xBD that must survive a re-mux.

The story text is burned into the picture: `hw_intro` (8 min) and `close01`-`close03` (2.4, 5 and 9 min) type it
letter by letter into white boxes and captions, `end` / `finalend` show credits, and `op` ends on the logo.

How they are redrawn, in order:

1. `tools/moviescan.py NAME` finds the boxes: place, first and last frame, how far the ink reaches in each frame
   (`work/mov/scan/NAME.json`; `--merged NAME` lists them after joining broken tracks).
2. `gfx/movie/NAME.tsv` has one row per box, in that order, then the captions (`at` = a frame where it is shown) and, in
   `finalend`, the scrolling credits (`at` = the row in the strip; 1.65 px a frame).
3. `tools/movietext.py make` paints the English (`tools/credits.py` for the last three) and `tools/movie.py` encodes the
   changed GOPs into the same packs: same size, audio and clocks byte for byte. `movie.problems` checks that.
4. `tools/movietext.py sheet` puts each line's Japanese and English side by side. `tools/build.py` puts the movies in the
   image.

Watch the release patch size: re-encoded video is new data in the xdelta.

## Pictures
`gfx/labels.tsv` has the text, place and style of every redrawn label (`-`: only removed); `gfx/images.tsv` every copy of
each picture (`tools/stills.py --index`). `python -X utf8 tools/stills.py [KEY..]` writes comparisons to `work/gfx/cmp`.
The 60 names on the status cards and both name lists come from `gametext.CAST`.

The `labels` column of `graphics.tsv` names what each `text` row holds: ids of `gfx/labels.tsv`, `names`, or `movie`.
`tools/check_translated.py` compares each of these areas, in every copy in the built image, with the original and the
current redraw, and fails on any pixel changed outside them.

`graphics_shown.tsv` names, for each label, the scene shots that show it in the game, or why it never shows (six labels:
an unused question, the two ad-hoc marks, three unused portraits). `tools/sprites.py` lists the sprites the code draws
with fixed coordinates: what part of a picture a message really uses. `tools/check_qa.py` checks the shots exist.

## Not containing text
Character pictures, enemy and map textures, map view shapes, effects, loading screen, and every English-only menu.
`.x2` files are models; the `BM6` byte hits in enemy paks are not images.
