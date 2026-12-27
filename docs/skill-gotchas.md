# Skill gotchas

- `platform-psp.md`: `pyeboot.decrypt` (0.3.0) takes two paths (source, destination), not bytes.
- `platform-psp.md`: check `SYSDIR/BOOT.BIN` first: here it is the plain ELF, byte-identical to the decrypted EBOOT.
- `platform-psp.md`: an EBOOT can be a fixed-address ELF with empty relocation sections; string references are then found by value (`tools/elfref.py`), not from relocations.
- `platform-psp.md`: `gim.py`'s docstring says `to_rgba(img, data)`; the function is `to_rgba(data, img)` -> (w, h, rows).
- `platform-psp.md`: movies here are `.pms`, plain MPEG program streams (no PSMF header): ffmpeg opens them directly.
- `platform-psp.md`: PPSSPPHeadless qa-4 never hits `cpu.breakpoint.add` breakpoints (JIT and `--cpu=interpreter`), and `cpu.resume` sends no reply (`WS.call` hangs): warp by `memory.write` instead.
- `platform-psp.md`: a PSP game may walk only with the analog stick: `psp.py` has no analog input (`input.analog.send`).
- `platform-psp.md`: copying one (sector, size) entry of the in-RAM file table over another is a cheap warp to movies and images no menu reaches.
- `emulator-qa.md`: `capstone` has no `CS_MODE_MIPS32R2`; use `CS_MODE_MIPS32`.
- `setup.md`: the windowed PPSSPP keyboard check fails from an unattended script: Windows refuses `SetForegroundWindow`.
- `platform-psp.md`: growing a fixed-address ELF needs no relocation work: put the `.bss` in the file as zeros, append the block, raise both sizes of the one program header, shift `e_shoff` and the later sections; `pyeboot.sign` takes the result.
- `platform-psp.md`: `gim.encode` maps transparent pixels to the first transparent palette index, so untouched cells change bytes; to add glyphs to a font image, write only the new cells (4bpp swizzled rows are contiguous per 8 rows).
- `platform-psp.md`: `newlib` heap size is a plain word in `.data` (`sce_newlib_heap_kb_size`): it tells how much RAM a grown executable may take.
