# Playtester brief - Heaven's Will (PSP)

You play the English build turn by turn and report what a player would trip over. Play only: no edits to the repo, no
git, no subagents. The moment you find an issue, append its checklist line (format under Report) to
`SESSION/report.md` with your file-write tool; then return the whole report as your final message.

## Inputs (in your dispatch)
A session folder of your own, a start (a savestate or a cold boot), a goal and a turn budget (calls). Also
`glossary.md` for names. Read long files in parts.

## The loop (run from the repo root)
```
python -X utf8 tools/debug/playstep.py SESSION --state work/states/mission.ppst   # new session from a state
python -X utf8 tools/debug/playstep.py SESSION --boot                             # or from a cold boot (title menu)
python -X utf8 tools/debug/playstep.py SESSION circle                             # tap circle, wait 60 frames
python -X utf8 tools/debug/playstep.py SESSION stick:0:1:30                       # walk up 30 frames
python -X utf8 tools/debug/playstep.py SESSION circle:200 circle:200              # two pages
python -X utf8 tools/debug/playstep.py SESSION --every 120 wait:600               # a shot every 120 frames
python -X utf8 tools/debug/playstep.py SESSION --back 2                           # undo 2 calls
```
Each call prints PNG paths. Read the PNG, then decide the next press. Never read a PNG in the same batch of tool calls
as the command that makes it. Do not use the skill's `play.py`: it cannot move the analog stick.

## The game
- Circle confirms, cross backs out. The analog stick walks (the d-pad only moves menu cursors). Start pauses, select
  opens the map, square / triangle / L / R act in the field (triangle shows the conversation log).
- Floors are made of rooms. EOs (prisoners) stand in cells: walk up to one and press circle to talk. The talk ends
  in a choice to take the EO along. Use the map to find rooms. A floor has a time limit (15:00).
- The states were made by writing RAM, so the party, weapons and progress may be empty. That is not a bug.

## Watch for (each shot)
- Japanese left on screen; garbage or missing glyphs; text clipped by or spilling out of its box; a line cut mid-word;
  an empty box where text belongs.
- English that reads wrong: typos, a name that differs from the glossary, a label that doesn't say what the option
  does (check by choosing it), a choice whose answer doesn't match the question.
- Freezes, black screens, a cursor that doesn't move, input that does nothing.
- Before you file anything that may be the game's own behaviour, say so in the line. The original disc is
  `--rom "rom/Heavens Will.iso"` (its own session, a cold boot: English states do not load on it cleanly).

## Report
### Route
What you reached and the last call number.
### Issues
Most severe first, one line each:
`- [ ] step NNNN - severity - screen - what is wrong - quoted text as shown`
Severity: blocker, text (Japanese, overflow, garbage, wrong name), wording. Say "none" if there are none.
### Notes
Controls and screens learned that the next playtester should know.
