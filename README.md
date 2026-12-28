# Heaven's Will English translation

Unofficial English fan translation of **Heaven's Will** (PSP, Taito / Global A Entertainment, 2006): the source text and
tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue / story | English |
| Menus, prompts and system messages | English |
| Title screen and graphics with text | English |
| Movies (boxes and captions) and staff credits | English |
| Voices | Japanese, as on the disc |

Tested in PPSSPP, not on a real PSP. Made with AI assistance.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English (added once the text is extracted). |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `asm/`, `gfx/font/` | The English text code and glyphs (Noto Sans, SIL OFL 1.1). |
| `tests/` | pytest suite (disc-dependent tests skip when the disc is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched disc

Needs Python 3.12+ and your own dump of the Japanese game.

```sh
git clone https://github.com/mtlgames/heavens-will-en
cd heavens-will-en
pip install pillow keystone-engine capstone pyeboot pytest
# copy your dump to: rom/Heavens Will.iso
#   (484,212,736 bytes, SHA-1 3f795b4cbedf1e376a1083299e389d534897ea5c; the build refuses any other dump, see rom.sha1)
python -X utf8 tools/build.py                          # -> build/heavens-will_en.iso
python -X utf8 tools/check.py                          # tests
python -X utf8 tools/release.py --version 1.0          # every gate, then release/HeavensWill_EN_v1.0.zip
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is the publisher's and is included only so
the translation can be checked against it. Heaven's Will is (c) Taito Corp. and Global A Entertainment, Inc.; this
project is not affiliated with them.
