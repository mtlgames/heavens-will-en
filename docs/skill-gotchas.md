# Skill gotchas

- `platform-psp.md`: `pyeboot.decrypt` (0.3.0) takes two paths (source, destination), not bytes.
- `platform-psp.md`: check `SYSDIR/BOOT.BIN` first: here it is the plain ELF, byte-identical to the decrypted EBOOT.
- `platform-psp.md`: an EBOOT can be a fixed-address ELF with empty relocation sections; string references are then found by value (`tools/elfref.py`), not from relocations.
- `platform-psp.md`: `gim.py`'s docstring says `to_rgba(img, data)`; the function is `to_rgba(data, img)` -> (w, h, rows).
- `platform-psp.md`: movies here are `.pms`, plain MPEG program streams (no PSMF header): ffmpeg opens them directly.
- `setup.md`: the windowed PPSSPP keyboard check fails from an unattended script: Windows refuses `SetForegroundWindow`.
