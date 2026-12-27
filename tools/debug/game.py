"""game.py: drive the game in PPSSPPHeadless and read its state (PPSSPP has no Lua: the debugger WebSocket instead).

The warp tool and the probes import Game from here.
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

sys.path.append(os.path.join(str(SKILL), "scripts"))
import psp  # noqa: E402

MODE = 0x8A71B80        # byte: the main loop's mode, jump table at 0x88AE78C (docs/re/debug.md)
TOC = 0x8A2354C         # data.dat's (sector, size) table in RAM


class Game(psp.Run):
    def __init__(self, iso, out, state=None, memstick=None):
        super().__init__(psp.find_emu(None), str(iso), str(out), state, memstick)
        self.ws.s.settimeout(120)
        self.f = 0

    def step(self, frames, keys=()):
        """Hold keys for frames frames."""
        self.press(set(keys))
        self.f += frames
        self.run_to(self.f)

    def tap(self, key, after=30, hold=6):
        self.step(hold, {key})
        self.step(after)

    def stick(self, x, y):
        """Hold the analog stick (-1..1, y up is positive): the game walks with it, not with the d-pad."""
        self.ws.call("input.analog.send", x=x, y=y, stick="left")

    def mem(self, addr, size):
        return self.ws.mem(addr, size)

    def u8(self, addr):
        return self.mem(addr, 1)[0]

    def u32(self, addr):
        return int.from_bytes(self.mem(addr, 4), "little")

    def poke(self, addr, data):
        import base64
        self.ws.call("memory.write", address=addr, base64=base64.b64encode(bytes(data)).decode())

    def start_script(self, script):
        """Show the dialogue script at address `script`, as the game's own starter (0x88A1E48) does, during a mission.
        Pokes, not a call: headless PPSSPP never stops on a breakpoint."""
        self.poke(0x8A8116C, [0, 0xFF, 0x20, 0x3D, 0x3D, 0x3D, 0, 0x3D])
        self.poke(0x8A81174, script.to_bytes(4, "little"))
        self.poke(0x8A81188, bytes(4))
        self.poke(0x8A8115C, [0, 1, 0])     # state, active, update function 0

    def redirect_file(self, entry, source):
        """Make data.dat entry `entry` load entry `source`'s bytes (a poke of the in-RAM (sector, size) table).
        It reaches files no menu path leads to: a movie in the gallery's place, another character's card."""
        self.poke(TOC + entry * 8, self.mem(TOC + source * 8, 8))

    def mode(self):
        return self.u8(MODE)

    def boot_to_title_menu(self):
        """Cold boot to NEW GAME / LOAD GAME (tools/routes/boot.txt)."""
        for n, keys in psp.parse_route((ROOT / "tools/routes/boot.txt").read_text(encoding="utf-8")):
            self.step(n, keys)
