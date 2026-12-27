"""The scene list parses and uses only step words warp.py knows (no emulator: `warp.py regen` runs the scenes)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools/debug"))
import warp  # noqa: E402

WORDS = {"boot", "wait", "stick", "mode", "mission", "timer", "sub", "script", "until", "prompt", "poke", "file", "shot",
         "party_names", "lost_names", "cards"}


def test_scene_list():
    table = warp.scenes()
    assert table
    for name, (steps, proof) in table.items():
        assert proof, name
        for step in steps:
            word = step.partition(":")[0]
            assert word in WORDS or word in warp.psp.BUTTONS, f"{name}: {step}"
        for p in proof:
            key, value = p.split("=")
            if key in ("prompt", "sent"):
                assert warp.english_of(value), f"{name}: {p}"
                continue
            assert key in ("mode", "sub") or int(key, 16) >= 0x8800000, f"{name}: {p}"
            int(value)
