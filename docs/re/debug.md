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
- `0x8A1FE40` u32, gallery unlock bits.
- `0x8A2754C` files of data.dat loaded so far, one bit each (test `0x8832238`; `0x8832300(file, address)` starts a
  load). Setting them all breaks the title screen.
- `0x8A2354C` data.dat's (sector, size) table. Copying one entry over another makes a menu load another file
  (`file:A:B` step): that is how the gallery plays the movies it does not list.
- `0x8A7A448` party array, 0x74 bytes a member (guess: +0x69 state).

## Conversations (the script engine)
- State `0x8A8115C` (engine step), `0x8A8115D` (running), `0x8A8115E` (which update function), `0x8A81174` (script
  pointer), `0x8A81188` (command index), `0x8A81154` (step of the take-this-EO choice).
- A command is 12 bytes: `u8 opcode, u8 0, s16 args[5]`. Opcode 9 = say line `args[0]`, spoken by character
  `args[1]` (0 = Ness, the player); the other opcodes are in `text.md`, "Scripts".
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

## Boxes and hints (poked by the scenes `messages`, `hud_hints`, `popup_*`, `leave_floor`, `mission_clear`)
A poke is on the screen some 6 to 8 frames later: wait before the shot.
- `0x8A74B51` byte, message of the confirmation box (table `0x88AE7BE`): 0 retry, 1 back to area select, 2 start the
  mission, 3 back to the title, 4 memory stick check error, 5 save corrupted, 6 no memory stick, 7-9 not enough space
  for 48, 64, 128 KB, 10 save the progress. `0x8A74B50` cursor, `0x8A74B52` YES/NO shown, `0x8A74B53` box up. Messages
  6-9 are put together from two pieces of the picture, so their labels end where a piece ends (`gfx/labels.tsv`).
- `0x8A74BCC` help popup: 1 L button, 2 R button. `0x8A74BCE` hint: 1 move, 2-4 KEY LOCK red, blue, green, 5 LOCK;
  `0x8A74BCF` leave the floor; `0x8A74BD0` talk to the EO. The game clears the hints every frame at `0x884126C`,
  `0x8841274`, `0x884127C`, `0x886D2FC` and `0x886D304`: the scene replaces these five stores with NOPs at the title,
  before the code first runs.
- `0x8A75543` leave-the-floor box: 1 and 2 the prompt with the cursor on YES or NO, 3 MISSION CLEAR (`0x8A74C20` fade).

## Party, names and results
- `0x8A1FDDC` u32 party size, then the EOs' numbers from 0 (u32 each): the names on the status screen.
- `0x8A1FDEC` five bytes, weapon levels; `0x8A1FDFC` nine bytes, item levels (up to 4).
- `0x8A74C18` number of lost EOs, `0x8A74BF4` their numbers from 0 (u32, nine at most); `0x8A7991C` number of items got,
  `0x8A79920` their ids (byte each).
- The 60 `c_status` cards are the choice of whom to swap when the party is full: `0x8A81168` the EO talked to, `0x8A8116F`
  the three in the party (numbers from 1), then YES and YES (`cards:N` step).
- `0x8A1FE44` play time in 1/30 s, `0x8A1FE3B` finished playthroughs, `0x8A1FE31` ten bytes, areas cleared: the text of
  the save. All of them at their largest: scenes `stress_*`.

## Endings
Mode 10 goes to the "save your progress" question; with mission 9, 19 or 29 it first plays `close01`, `close02` or
`close03`, then `end` (`finalend` after `close03`). NO goes on to the hub, or to the title after the third.
`tools/tour.py movies` plays all of them whole, as well as `op` (idle at the start) and `hw_intro` (NEW GAME).

## PSP input
The player walks with the analog stick (`input.analog.send`); the d-pad does not move it. SELECT opens the map.
