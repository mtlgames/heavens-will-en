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
  without the digit commands. The box's real width is not measured yet (phase 5).

## Inline commands (verified from the disassembly, not yet watched in game)
- Four ASCII digits are an index into an 8-byte command table at 0x1EB0B8 (`u16 type, u16 arg, u16 value, u16 0`).
  The drawing code (0xA1898) strips the digits; type 0 records style the following characters (position, arg, value
  go to the draw call).
- The only index the dialogue uses is `0000`: type 1, argument 10 (guess: a 10-frame pause, read by the typing code at
  0x88A5938 / 0x88A4294). It appears as `0000・0000・0000・0000・`, a slowly typed ellipsis.
- So an English line writes its slow ellipsis as `0000` before each dot, and must not use ASCII digits as text
  (they would be read as a command).

## Scripts (verified: the test above; command meanings beyond 9 are guesses)
- Script list: 730 records of 20 bytes from 0x1FFD30: `u32 script pointer, u16 0, u16 flag, u16 character number,
  u16 scene number, u16[4] 0`. Character numbers match `adventure/c_statusNNN.gim` (1 = ティア); 0 is shared scenes.
  Each of the 60 characters has 12 records: flag 0, scenes 0-1 (the encounter conversations) and flag 1, scenes 0-9
  (the in-mission talks); character 0 has 10.
- A script is a list of 12-byte commands, 0x1EB0C0-0x1FFD30: opcode, then arguments (`debug.md`).
- **Opcode 9 says line N** of the pointer table; every line is said by some script. So the script list gives each line
  its partner character and scene, in reading order.
- Guesses: opcode 1 waits for a button and 10 sets a flag. Opcode 3 is the take-this-EO choice and 4 its branch
  targets (seen in game). Both sides of a conversation are opcode 9 lines; its second argument is the speaker's
  character number, 0 for Ness, the player. 20 lines are said by more than one speaker.
- Other command handlers read the line index at 0xA1864 (draws with the dialogue font, strips the digits) and
  0x9EAF4.

## Drawing
- 0x88A5FBC draws a string: a0 = text, a1 = charset string, a2 = -1 or a line number, then position and colour. The
  position of a character in the charset string is its cell in the font image (guess from the call and the matching
  order; confirm by swapping two charset characters and booting).
- Charset strings: dialogue 0x20364C (878 characters, used by code at 0xA0340 and 0xA19EC); a small set 0xAFB7C
  (`？３ＥＯいえか...`, code 0xA0754); system font 0xB0944.
- Font images: dialogue = the GIM at 0x44680 in `adventure.pak`, 32 cells of 16 px per row, about 28 of 32 rows used;
  small set = the GIM at 0x40500 there; system = `data/cmn/font.gim`. All are full-width cells, so English needs a
  variable-width patch or half-width cells (phase 5).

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
- **Punctuation table** 0x1D2250-0x1D2270 (`（「。、）」？！` and the full-width space, one string each), used by the
  drawing code at 0xA1DC4-0xA1EE0 and 0xA2150-0xA21A8. Guess: pauses or line-break rules while typing. Phase 5 has to
  read it before choosing the English punctuation codes.

## Space
- The dialogue block is 69,552 bytes and Japanese fills it. English will not fit in place; the pointer table lets
  strings move anywhere in the loaded segment.
- No zero run in `.data` is a safe home (the long ones sit inside tables at 0xDBF79-0x1D0855; unverified whether they
  are used). Plan: grow the executable's one segment past its memory size (0x27E700) and put the new text there, then
  re-sign. Phase 5 proves it boots.
