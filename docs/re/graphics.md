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
letter by letter into white boxes and captions, and `end` / `finalend` show credits. So the transcript comes from the
frames, not from audio. Replacing it means repainting the boxes with English, re-encoding the video and putting it
back without touching the audio packets (`references/platform-psp.md`, Video). This is the largest single piece of
graphics work.

Watch the release patch size: re-encoded video is new data in the xdelta.

## Not containing text
Character pictures, enemy and map textures, map view shapes, effects, loading screen, and every English-only menu.
`.x2` files are models; the `BM6` byte hits in enemy paks are not images.
