# Heaven's Will - English translation v{VERSION}

Unofficial English fan translation of **Heaven's Will** (PSP, Taito / Global A Entertainment, 2006, ULJM05186 v1.01).

This zip holds a patch only. You need your own dump of the Japanese game. No pre-patched disc images are offered.

## What is translated

| Part | Status |
|---|---|
| Dialogue / story | English |
| Menus, prompts and system messages | English |
| Title screen and graphics with text | English |
| Movies (boxes and captions) and staff credits | English |
| Voices | Japanese, as on the disc |

Honorifics are kept and names are in Western order (given name first).

## The disc you need

```
{BASE}
```

The patched image:

```
{PATCHED}
```

## How to patch

With [xdelta3](https://github.com/jmacd/xdelta-gpl/releases), in the folder holding your dump and the patch:

```
xdelta3 -d -s "Heavens Will.iso" HeavensWill_EN_v{VERSION}.xdelta "Heavens Will (EN).iso"
```

A graphical xdelta tool such as Delta Patcher works too. If the tool refuses, check your dump's size and SHA-1
against the ones above.

## Playing

- Tested in PPSSPP. It has **not** been tested on a real PSP.
- Boot the game and use its own saves. Do not load emulator savestates made on the Japanese disc: they keep the old
  text and pictures in memory.

## Known issues

- The readings of six staff names in the credits are the likeliest ones, not confirmed.
- Character 59's card says Toby, and Toby calls himself Beat once, as in the Japanese.

Report bugs at <https://github.com/mtlgames/heavens-will-en/issues>. Attaching a savestate helps most.

## Credits

Translation and tools: MTL Games, made with AI assistance (translation, graphics, review and testing were done by AI
agents). English font: Noto Sans (SIL Open Font License 1.1).

Heaven's Will is (c) Taito Corp. and Global A Entertainment, Inc. This project is not affiliated with them.
