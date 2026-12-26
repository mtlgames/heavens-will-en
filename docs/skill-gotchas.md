# Skill gotchas

- `platform-psp.md`: `pyeboot.decrypt` (0.3.0) takes two paths (source, destination), not bytes.
- `platform-psp.md`: check `SYSDIR/BOOT.BIN` first: here it is the plain ELF, byte-identical to the decrypted EBOOT.
- `platform-psp.md`: an EBOOT can be a fixed-address ELF with empty relocation sections; string references are then found by value (`tools/elfref.py`), not from relocations.
- `setup.md`: the windowed PPSSPP keyboard check fails from an unattended script: Windows refuses `SetForegroundWindow`.
