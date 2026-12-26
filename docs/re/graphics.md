# Graphics text survey (incomplete)

Images are plain GIMs. `gim.py scan work/dat --out work/gim` finds 482, 321 of them unique (`index.tsv` lists every
copy). Looked at so far: the font, the title, `adventure.pak`, 9 status cards, 12 portraits. Everything else is still
to be looked at: `net_sprt`, `mission_area_select`, `ss_now_loading`, `ss_game_base`, `ss_game_save`, `gallery`,
`ss_ending`, `effect`, `map_view`, map textures, item and enemy files.

| Source | Japanese in it | State |
|---|---|---|
| `menu/ss_title.pak`, GIM at 0x80A00 | restart / back to mission select / start mission / back to title prompts, memory stick messages, save prompt, corrupted save, はい | to redraw |
| `menu/ss_title.pak`, second GIM (id 261_0) | ヘブンズ ウィル under the English logo | to redraw (D5) |
| `adventure/adventure.pak`, GIM at 0x0 | L and R button help (EO orders, "Releace" [sic]), ✕ button labels (move, talk to EO, leave floor) | to redraw |
| `adventure/c_status001-060.gim` | the character's name in katakana on each card; the ability line is already English | to redraw, 60 images |

## Movies
`data/movie/*.pms`, 480x272 H.264: `taito`, `GAE_psp` (logos, seen: no Japanese), `op`, `hw_intro` (8 min), `close01`-`close03`,
`end`, `finalend`. Not yet checked for voices or drawn text; D5 and the subtitle rule apply if they have any.
