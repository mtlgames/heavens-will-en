# Text

All text found so far is in the executable (offsets are file offsets in BOOT.BIN / the decrypted EBOOT). A kana-run
scan of every unpacked data file found two hits (`cmn/ss_game_save.pak`, `map100/map02_02.gim`), not looked at yet.

## Dialogue
- About 1,700 NUL-terminated Shift-JIS strings, 4-byte aligned, 0x1D8368-0x1E9314. `\n` breaks the line. Verified:
  decoded, first line `tests/test_formats.py`.
- **Pointer table:** 32-bit RAM addresses from 0x1E9318 to 0x1EB0B4 (1,895 entries). The code loads the table address at
  0x9DAC4/0x9DAC8. The word at 0x1EB0B4 points to 0x1E9314.
- Every string found has at least one reference in `.data` or `.text` (`tools/elfref.py --strings`; the single
  exception, 0xAA257, is noise). So strings can move.
- **Delay digits** (read from the disassembly, not yet watched in game): ASCII digits before a character are a number,
  the wait before that character is typed; `0000・` is a zero wait. The code at 0x88A5938 and 0x88A4294 drops bytes
  0x30-0x39 before drawing; 0x88A435C parses the number, default 9999. English text cannot use ASCII digits as text.
- **Not read yet:** the scripts that pick table entries (who speaks, choices), the line and box limits.

## Drawing
- 0x88A5FBC draws a string: a0 = text, a1 = charset string, a2 = -1 or a line number, then position and colour. The
  position of a character in the charset string is its cell in the font image (guess from the call and the matching
  order; confirm by swapping two charset characters and booting).
- Charset strings: dialogue 0x20364C (878 characters, used by code at 0xA0340 and 0xA19EC); a small set 0xAFB7C
  (`？３ＥＯいえか...`, code 0xA0754); system font 0xB0944.
- Font images: dialogue = the GIM at 0x44680 in `adventure.pak`, 32 cells of 16 px per row, about 28 of 32 rows used;
  small set = the GIM at 0x40500 there; system = `data/cmn/font.gim`. All are full-width cells, so English needs a
  variable-width patch or half-width cells (phase 5).

## System strings
- 0xB8154-0xB8654: save and quit prompts that name 大江戸ランド / 大江戸千両箱. They look like leftovers of another game
  by the same developer (guess): this game's own prompts are pictures in `menu/ss_title.pak`. Check whether any can
  appear before spending work on them.
- 0xAA724: セーブデータ (save data).
- 0xB7E08 `Ａ` and 0x1D2254 `「`: single characters used by code.
