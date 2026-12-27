# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| `disc.md` | disc files, `data.dat` archive, the executable's address map | verified |
| `text.md` | dialogue encoding, pointer table, inline commands, scripts, system strings, fonts, space | verified except where marked guess |
| `graphics.md`, `graphics.tsv` | images and movies that carry Japanese | complete |
| `debug.md` | warp tool, game state addresses, script commands, string viewer | verified except where marked guess |
