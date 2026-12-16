"""Checks for the 49-key arranger (tools/arranger), on an original four-bar example.

    .venv\\Scripts\\python.exe tools\\arranger_check.py

The example (tools/arranger/example.py) is written to fail in the ways real band files did: a tune
that climbs past C6, a bass that hammers 8ths under the bottom key, pads, and a drum track. Each rule
below is one a player found by ear before it was written down.
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "arranger"))

import arrange49  # noqa: E402
import example  # noqa: E402
import mido  # noqa: E402

ok = True


def step(label: str, passed: bool, detail: str = "") -> None:
    global ok
    ok = ok and passed
    print(f"  [{'PASS' if passed else 'FAIL'}] {label}" + (f" -- {detail}" if detail else ""))


def grips(notes):
    g = {}
    for n in notes:
        g.setdefault(n["s"], []).append(n)
    return g


BAND = {"mode": "band", "melody": [0], "bass": [1], "harmony": [2]}

with tempfile.TemporaryDirectory() as tmp:
    src = Path(tmp) / "example_band.mid"
    m = mido.MidiFile(ticks_per_beat=480)
    for i, (txt, ch) in enumerate(((example.TUNE, 0), (example.BASS, 1), (example.PADS, 2), (example.DRUM, 9))):
        m.tracks.append(example.track(txt, ch, i == 0))
    m.save(str(src))
    tpb, source, _ = arrange49.read(str(src))
    tune = sorted((n for n in source if n["ch"] == 0), key=lambda n: n["s"])

    for name, spec in (("busy", BAND), ("held", dict(BAND, lh="held"))):
        out = Path(tmp) / f"{name}.mid"
        arrange49.main(str(src), str(out), spec)
        _, notes, _ = arrange49.read(str(out))
        rh = sorted((n for n in notes if n["tr"] == 1), key=lambda n: n["s"])
        lh = [n for n in notes if n["tr"] == 2]
        print(f"{name} left hand:")
        step("every note is on a 49-key board (C2-C6)", all(36 <= n["p"] <= 84 for n in notes))
        step("no drum hit reaches the keys", len(rh) == len(tune) and all(n["ch"] != 9 for n in notes))
        shape = [b["p"] - a["p"] for a, b in zip(tune, tune[1:])]
        got = [b["p"] - a["p"] for a, b in zip(rh, rh[1:])]
        step("the tune keeps its shape (whole phrases move, never single notes)", got == shape,
             f"moved {rh[0]['p'] - tune[0]['p']:+d} semitones")
        for label, hand in (("right", rh), ("left", lh)):
            g = grips(hand).values()
            step(f"{label} hand: at most 4 notes at once, within an octave",
                 all(len(v) <= 4 and max(x["p"] for x in v) - min(x["p"] for x in v) <= 12 for v in g))
        step("the hands never cross (left under the tune)",
             all(l["p"] < r["p"] for r in rh for l in lh if l["s"] <= r["s"] < l["s"] + l["d"]))
        step("the bass's 8ths became at most one strike a beat",
             all(b - a >= tpb for a, b in zip(sorted(grips(lh)), sorted(grips(lh))[1:])))
        step("the tune leads (louder than the left hand)",
             sum(n["v"] for n in rh) / len(rh) > sum(n["v"] for n in lh) / len(lh))
        if name == "held":
            starts = sorted(grips(lh))
            step("held: one strike per chord change (C, G, Am, F, G)", [s // tpb for s in starts] == [0, 4, 8, 12, 14],
                 f"strikes at beats {[s // tpb for s in starts]}")

print("\nALL PASS" if ok else "\nFAILURES ABOVE")
sys.exit(0 if ok else 1)
