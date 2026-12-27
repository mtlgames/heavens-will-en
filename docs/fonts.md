# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `gfx/font/NotoSans-SemiBold.ttf` | Noto Sans, `ofl/notosans/NotoSans[wdth,wght].ttf` from https://github.com/google/fonts (2026-12-27) | SIL OFL 1.1 (`gfx/font/OFL.txt`) | yes | source of the two sheets below | weight 600 instance, cut to the characters in `tools/engfont.py` |
| `gfx/font/label-sans.ttf`, `label-condensed.ttf` | Noto Sans, the same variable font | SIL OFL 1.1 (`gfx/font/OFL.txt`) | yes | text in pictures and movies (`tools/labelfont.py`) | weight and width instances, cut to the characters used |
| `gfx/font/label-serif.ttf`, `label-serif-condensed.ttf` | Noto Serif, `ofl/notoserif/NotoSerif[wdth,wght].ttf` from https://github.com/google/fonts (2026-12-27) | SIL OFL 1.1 (`gfx/font/OFL.txt`, the same text) | yes | synopsis picture, movie captions | as above |
| `gfx/font/dialogue.png`, `prompt.png`, `widths.tsv` | drawn by `tools/makefont.py` from the font above | as above | yes | dialogue (13 px, dark outline) and prompts (14 px) | rendered glyphs |
