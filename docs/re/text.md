# Text

All game text found so far is in the executable (offsets are file offsets in BOOT.BIN / the decrypted EBOOT).
The two kana-run hits in data files (`cmn/ss_game_save.pak`, `map100/map02_02.gim`) are noise in binary data
(checked 2026-12-27; the pak also holds the save icon PNG).

## Dialogue (verified: `tests/test_formats.py`)
- 1,895 NUL-terminated Shift-JIS strings, 4-byte aligned, 0x1D8368-0x1E9314. `\n` breaks the line.
- **Pointer table:** 1,895 32-bit RAM addresses at 0x1E9318 (table address loaded at 0x9DAC4 into 0x8A81180). The word
  at 0x1EB0B4 points to 0x1E9314.
- Every string is referenced, so strings can move.
- **Limits in the original:** 1 to 3 lines per box (1,151 / 700 / 44 strings), longest line 23 full-width characters
  without the digit commands. The English limits are in `docs/boxes.tsv`.

## English text (verified: `tests/test_engine.py`, `tools/check_boxes.py --game`)
- One byte per character (`tools/engfont.py`): ASCII, except the digits, which are 0x10-0x19 because 0x30-0x39 start an
  inline command. Punctuation and accents use the free codes under 0x20. `script/` holds plain text; the build encodes.
- The byte is the cell number: 128 cells of 16 px, drawn from Noto Sans (`gfx/font/`, `tools/makefont.py`) into rows
  28-31 of the dialogue font image, which were empty, and over the whole small font image.
- `asm/dialogue_loop.s` and `asm/prompt_loop.s` replace the character loops of the two draw functions, in place. Each
  byte advances by its own width (128-byte tables in the new block). Untranslated Shift-JIS lines still draw as before;
  the prompt loop draws English only, so a prompt with no English shows its marker.
- Lines break only at `\n`: the script must hold the breaks. The Japanese wrap at 21 characters does not apply.
- **250 bytes a string at most** (pause commands included): the game counts typed bytes in one byte and copies to
  256-byte stack buffers (0x88A4124, 0x88A564C). A longer string would never finish typing.
- Typing adds two bytes a frame, so English types two letters at a time, as fast as the Japanese in bytes. A pause at
  an odd place still works (torture line d0000).

## Inline commands (verified from the disassembly; the pause was watched in game)
- Four ASCII digits are an index into an 8-byte command table at 0x1EB0B8 (`u16 type, u16 arg, u16 value, u16 0`).
  The drawing code (0xA1898) strips the digits; type 0 records style the following characters (position, arg, value
  go to the draw call). The table has one entry, so no text has a style; the English draw loop dropped them.
- The only index the dialogue uses is `0000`: type 1, argument 10: the typing code (0x88A3E64) waits 10 steps before
  the next character. It appears as `0000・0000・0000・0000・`, a slowly typed ellipsis.
- So an English line writes its slow ellipsis in `script/` as `[0000]` before each dot. Digits are safe to write: the
  encoder gives them their own codes.

## Scripts (verified: the test above; command meanings beyond 9 are guesses)
- Script list: 730 records of 20 bytes from 0x1FFD30: `u32 script pointer, u16 0, u16 flag, u16 character number,
  u16 scene number, u16[4] 0`. Character numbers match `adventure/c_statusNNN.gim` (1 = ティア); 0 is shared scenes.
  Each of the 60 characters has 12 records: flag 0, scenes 0-1 (the encounter conversations) and flag 1, scenes 0-9
  (the in-mission talks); character 0 has 10.
- A script is a list of 12-byte commands, 0x1EB0C0-0x1FFD30: opcode, then arguments (`debug.md`).
- **Opcode 9 says line N** of the pointer table; every line is said by some script. So the script list gives each line
  its partner character and scene, in reading order.
- **Flow** (read from the step function 0x88A1F4C and its handlers): 4 `N` jumps to command N of the script. 3 is the
  take-this-EO choice: yes runs the next command, no the one after it (both are jumps). 7 `N A B` jumps to N when
  character A or B is in the party (61 = nobody), 8 `N A B` when neither is. 6 ends. Every jump goes forward.
- Both sides of a conversation are opcode 9 lines; its second argument is the speaker's character number, 0 for Ness,
  the player. The 730 records say 2,502 lines: 1,895 different ones, 20 of them by more than one speaker.
- Scene 0 of flag 0 is the first visit, 1 the visit after a refusal; only first visits look at the party.
  `tools/conversations.py` walks the scripts and labels what plays when; the story pass reads its chapters from it.
- Guesses: opcode 1 changes the portrait, 0 shows and 2 hides one, 10 waits for or closes a balloon.
- Other command handlers read the line index at 0xA1864 (draws with the dialogue font, strips the digits) and
  0x9EAF4.

## Drawing
- 0x88A5FBC draws a string: a0 = text, a1 = charset string, a2 = -1 or a line number, then position and colour. The
  position of a character in the charset string is its cell in the font image (verified: the replaced loop keeps
  that rule and the Japanese lines still draw right).
- Charset strings: dialogue 0x20364C (878 characters, used by code at 0xA0340 and 0xA19EC); a small set 0xAFB7C
  (`？３ＥＯいえか...`, code 0xA0754); system font 0xB0944.
- Font images: dialogue = the GIM at 0x44680 in `adventure.pak`, 32 cells of 16 px per row, about 28 of 32 rows used;
  small set = the GIM at 0x40500 there; system = `data/cmn/font.gim`. All are full-width cells.
- Where dialogue is drawn: 0x88A4124 the two balloons, upper text at (80, 96), lower at (63, 194), lines 18 px apart;
  the balloon is 46 px tall, 64 when the text typed so far holds two `\n`. 0x88A564C the conversation log (triangle
  during a talk, L/R to page), text at (84, 199). 0x88A5C7C the four prompts, lines 32 px apart.
- One balloon is 0x205 bytes from 0x8A81234: open, done, the text, +0x202 bytes typed. 0x8A81190 = the one talking.
- 0x8834D8C draws a sprite; a frame takes at most 1,200. Two full balloons are about 300.

## Other strings in the executable
- Four in-game prompts in the dialogue font, 0x1D228C-0x1D231C (`このＥＯを戦闘に連れて行きますか？` and three
  more about taking an EO along). To translate.
- 0xB8154: `プレイ時間 %02d:%02d:%02d / %d周目 / %dステージクリア`, the save data description shown by the system save
  dialog. To translate (keep the format codes in order).
- 0xAA724: セーブデータ (save data title). To translate.
- 0xB818C-0xB86D4: prompts naming 大江戸ランド / 大江戸千両箱 and a name-entry screen, left over from another game by the
  same developer. Their only user is the code from 0x28620, which nothing calls or points to (static search of
  `jal`, `j`, data words and `lui` pairs): treated as dead, not translated.
- 0xB7E08 `Ａ`, 0xB7E0C-0xB7E4C button glyph codes and 0x1D2254 `「`: single characters used by code.

## Extraction (`tools/extract.py --check`; verified)
- `script/dialogue/cNN_name.tsv` (1,895 lines, 1,723 different strings: several pointers share one) and
  `script/system.tsv` (4 prompts, save title, save description, and the 22 dead strings, listed in
  `script/keep_jp.txt`). `tools/gametext.py` holds the addresses and the codec.
- Every string encodes back to its bytes, every byte of the dialogue block is a line or padding, and after `.text`
  no other string holds kana or is made only of the three charsets' glyphs, except the listed non-text
  (`gametext.NOT_TEXT`). No kana runs built as instruction immediates (one scan of `li` values, 2026-12-27).
- Outside the executable nothing is text: no prose in `data.dat` (checked), no Japanese in the other disc files.
- **Punctuation table** 0x1D2250-0x1D2270 (`（「。、）」？！` and the full-width space, one string each): line-break
  rules of the two draw loops (`、` and `。` may hang past the last column; read from the disassembly). The English
  loops don't use it.

## Space
- The dialogue block is 69,552 bytes and Japanese fills it. English will not fit in place; the pointer table lets
  strings move anywhere in the loaded segment.
- **The executable's one segment is grown** past its memory size (0x27E700): the `.bss` becomes zeros in the file and a
  new block follows at RAM 0x8A82700 with the width tables and every English string (`tools/engine.py`; verified: the
  marker build's 289 KB block boots and every line shows).
- The game's heap is a fixed 19,000 KB (`0x89D6118`), so about 3 MB stay free after it; the build refuses a block over
  2 MB.
- The old dialogue block is wiped as its lines get English. The save strings are loaded by `lui` + `addiu` pairs, which
  the build repoints; they are ASCII, drawn by the PSP's own save screen.
