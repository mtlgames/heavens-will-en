# Synopsis - Heaven's Will

Read from the script and the story movies (transcripts: `gfx/movie/*.tsv`). `scripts:` lines feed `batches.py chapters`.

## The story
- **Setting:** about 2117. Wars never stop; arms makers profit from them. ORIZON, an arms maker tied to the military
  and the government, runs the Hyper Cylinder, a secret underground tower. Kidnapped or lab-bred people aged about 10
  to 29, the EOs (Experiment Objects), are kept there, each alone in a cell behind a protective barrier. Each has a
  THX number and one ability. ORIZON clones some of them and turns some into mimics, living weapons that can pose as
  humans.
- **Intro (movie):** a young man wakes in a metal room in a strange black suit, with no memory of his name. A masked
  face on a screen, Butterfly, makes him play a survival game: climb from the lowest floor to Butterfly before each
  floor's time runs out. If time runs out a bomb in his head goes off; if he dies, gas kills every EO on the floor.
  Win, and he goes free with his memories back. Butterfly names him Nameless: Ness.
- **The game:** on each floor Ness finds EOs in their cells. Each conversation ends in a choice: take the EO along or
  refuse. Taken EOs strengthen his weapons or suit, or map and scan the floor, and he must protect them.
- **Ending 1 (`close01`):** Ness walks free and drags himself home, but at the door he can't recall his own name.
  Butterfly: the game goes on.
- **Ending 2 (`close02`):** Butterfly congratulates him: it was an experiment to learn human nature, which shows only
  when facing death, and how he treated other people's lives. He is released with this memory erased, wakes in a
  hospital three days later, and sees Butterfly's face again.
- **Ending 3, the true one (`close03`):** the dying Butterfly, a monster, tells Ness that **Ness himself is Dr.
  Mengele**: he started the SS (Super Soldier) Project, moved his brain into a younger body, erased his memory and
  designed the game to make himself the strongest being. Butterfly was only a tool made in his image. But Ness could
  not treat the EOs as tools, and grieved for the dead: "very human", Butterfly says. A button behind his neck would
  bring the memories back; he doesn't press it, and leaves with the surviving EOs to change the world.

## Late reveals: never give these away in the dialogue
- Several EOs say Butterfly is Dr. Mengele, or that Mengele runs the place. They believe it: translate as said. No
  line may hint that Ness is Mengele beyond what the Japanese says (Ness was "watched since childhood", "a match for
  the project").
- Mimics are made from EOs. Early lines call them monsters (化け物) or living weapons; only some EOs suspect the truth.
- Some EOs have clones in the building: "the same face as mine" is a clone, not a sister, unless the line says so.

## How the lines are used
- `meet0` is the first meeting, `meet1` a second visit after a refusal. Both end in a yes/no choice: after Ness's
  request comes the EO's answer to **yes**, then Ness's refusal, then the EO's answer to **no**. Some files list only
  the answers: a glad short line answers yes, a hurt or angry one answers no.
- `talk0`-`talk9` are single remarks after a floor is cleared, not a conversation.
- Lines with another speaker's name play only when that EO (a sibling or clone) is already in the party.

## Siblings (all twins unless noted)
Emma (elder) and Dolly; Sally (elder) and Erica; Hugh (elder) and Barry; Thomas (elder) and Mike; Jose (elder) and Noah;
Kokoro (elder brother) and Jim; Jerri (elder) and Emmy; Agi (elder) and Luper (a first line has Luper call him "Hayden"
by mistake of memory). Clones: Tara, Daryl, Gina, Arlie, Jimmy, Farah, Hannah, Garrett, Matt.

## EOs 1-10
scripts: script/dialogue/c0[0-9]_*.tsv script/dialogue/c10_*.tsv
## EOs 11-20
scripts: script/dialogue/c1[1-9]_*.tsv script/dialogue/c20_*.tsv
## EOs 21-30
scripts: script/dialogue/c2[1-9]_*.tsv script/dialogue/c30_*.tsv
## EOs 31-40
scripts: script/dialogue/c3[1-9]_*.tsv script/dialogue/c40_*.tsv
## EOs 41-50
scripts: script/dialogue/c4[1-9]_*.tsv script/dialogue/c50_*.tsv
## EOs 51-60 and system text
scripts: script/dialogue/c5[1-9]_*.tsv script/dialogue/c60_*.tsv script/system.tsv gfx/labels.tsv
## Movies
scripts: gfx/movie/hw_intro.tsv gfx/movie/close01.tsv gfx/movie/close02.tsv gfx/movie/close03.tsv gfx/movie/end.tsv gfx/movie/finalend.tsv
