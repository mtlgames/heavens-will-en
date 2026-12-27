# Disc, archive, executable

## Disc
- ULJM05186 v1.01, "HEAVEN'S WILL", Taito / Global A Entertainment, 2006. CRC32 a4b250b5, MD5
  6a16f45f2d85851adaae3bb7b64d8035, SHA-1 in `rom.sha1`. Not yet compared with Redump.
- Game data is one file, `PSP_GAME/USRDIR/data.dat` (437,358,592 bytes).
- No earlier translation patch found (one web search, 2026-12-27).

## data.dat (verified: `tests/test_formats.py`)
- Starts with (u32 sector, u32 size) pairs, offset = sector * 2048. The first entry's sector (8) ends the table.
- 774 entries, back to back, each padded to a sector. No names inside: the executable holds 774 `data/...` strings in
  the same order (`tools/datfile.py list`).
- 9 movies (`.pms`, PSMF), 21 `.at3` music files, 410 `.x2`, 284 `.gim`, 50 `.pak`.
- `.pak` holds several blocks with no header found yet; GIMs sit inside at 128-byte or larger steps.
- The game reads the table from `data.dat` (verified by boot, 2026-12-27): a test image with the first file grown by
  4 KB (so every later file moved), a band painted into `ss_title.pak`'s title picture, a re-signed EBOOT
  (`pyeboot.sign(elf, out, "1")`) and a zeroed BOOT.BIN booted to the title with the band showing. Only the files
  seen up to the title are proven to load after moving; the identity build (phase 3) and QA cover the rest.

## Repacking (`tools/build.py`; verified: `tests/test_identity.py`)
- `data.dat` is reproduced by its table and files alone: the table region is zero after the last row, every file's
  sector padding is zero, and the first file starts at sector 8.
- `tools/iso9660.py` (the skill's) rewrites a file in place, or appends it to the image if it needs more sectors. With
  unchanged bytes the image is the dump, byte for byte.

## Executable
- `SYSDIR/BOOT.BIN` is the plain ELF (2,114,148 bytes); `EBOOT.BIN` is the same program encrypted (`~PSP`). Equality is
  verified: `pyeboot.decrypt(src_path, dst_path)` gives BOOT.BIN byte for byte.
- Linked at a fixed address with empty relocation sections: RAM address = file offset + 0x8803FAC (verified by every
  string reference below). `.text` 0x54-0xA72EC, `.data` 0xA8500-0x203D44; the one segment has file size 0x203CF0 and
  memory size 0x27E700.
- References are found by value with `tools/elfref.py`: words in `.data`, lui + low-half pairs in `.text`.
