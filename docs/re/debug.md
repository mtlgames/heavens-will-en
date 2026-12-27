# Debug tool and game state

`tools/debug/warp.py` reaches every scene in `tools/debug/scenes.tsv` from a cold boot by driving PPSSPPHeadless and
writing RAM (PPSSPP has no Lua; breakpoints never fire in the headless build, tried with the JIT and the interpreter,
so nothing relies on them). Usage is in the file's docstring. Addresses below are RAM, verified by using them unless
marked guess.

## Addresses
- `0x8A71B80` byte, main mode, jump table `0x88AE78C` (dispatcher `0x88358C8`): 1 title, 2 then 3 mission select,
  4 then 5 mission, 8 then 9 gallery, 10 then 11 "save this far?" prompt. Writing 2, 4, 8 or 10 from the title menu
  enters that screen.
- `0x8A78DC4` u32, mission number (area * 10 + floor; write before mode 4). 0 is the tutorial room, without a timer.
- `0x8A78DBC` u32, mission time left in 1/30 s (15:00 = 27000). Near 0 gives GAME OVER.
- `0x8A78DC8` byte, mission sub-state, table `0x88AE934`: 0 play, 2 pause closing, 3 pause menu, 4 results, 5 status.
- `0x8A74B5E` / `0x8A74B5F` hub cursor (0-5) and open submenu (2 status, 3 save/load, 4 option).
- `0x8A74B51` byte, set while a hub confirmation box is up.
- `0x8A1FE40` u32, gallery unlock bits.
- `0x8A2754C` event flags, one bit each (test `0x8832238`, set-and-show-tutorial `0x8832300`). Setting them all breaks
  the title screen.
- `0x8A2354C` data.dat's (sector, size) table. Copying one entry over another makes a menu load another file
  (`file:A:B` step): that is how the gallery plays the movies it does not list.
- `0x8A7A448` party array, 0x74 bytes a member (guess: +0x69 state).

## Conversations (the script engine)
- State `0x8A8115C` (engine step), `0x8A8115D` (running), `0x8A8115E` (which update function), `0x8A81174` (script
  pointer), `0x8A81188` (command index), `0x8A81154` (step of the take-this-EO choice).
- A command is 12 bytes: `u8 opcode, u8 0, s16 args[5]`. Opcode 9 = say line `args[0]`, spoken by character
  `args[1]` (0 = Ness, the player); 6 = end; 3 = the "take this EO?" choice, followed by opcode 4 branch targets.
  This corrects the 4-byte guess in `text.md`.
- `Game.start_script` does by pokes what `0x88A1E48(script, 0)` does. It works during a mission.
- Script records with flag 0 are a character's two encounter conversations; flag 1 records are the ten in-mission
  talks, picked by mission number mod 10 (`0x88A1854`).
- The four prompts at `0x89D62E8` (pointer table) are drawn for the EO choice; pointing entry 0 at another shows it.

## String viewer
`warp.py view IDS` overwrites script record 0 with one `say` command per wanted line (the command copied from the
game's own scripts, so the speaker is kept), runs it in mission 1 and shoots each box. It sets the balloon's typed
count instead of waiting for the typing. An English line is then read back: `boxread.py` draws it again from the glyph
sheet and wants every solid pixel white in the shot. `view all` takes about 3 minutes and fails on any miss.
`torture.py` does the same for the font's worst cases, and lets one line type by itself.

## Saves
The game's own saves are used (`save_done`, `load_list` save and then list them). There is no save editor: every
state a test needs is set in RAM.

## Not reached yet
- The leave-the-floor prompt (graphics, in `ss_game_base.pak`): needs an unlocked exit. The door shows LOCK.
- Where the game draws the 60 `c_status` cards: not on the status screen, even with an EO in the party.
Both are redraws from the graphics survey, so phase 8 needs a shot of each: find them before then.

## PSP input
The player walks with the analog stick (`input.analog.send`); the d-pad does not move it. SELECT opens the map.
