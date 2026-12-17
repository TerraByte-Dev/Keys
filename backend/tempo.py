"""A piece's tempo changes: ritardandos, a slower middle section, a held-back ending.

A piece has one MAIN tempo -- the number on the Tempo slider -- and, only when its file
wrote them, changes around it. The changes are kept as ratios of the main tempo, so
practising at half speed still slows down where the music does.

``frontend/ghost.js`` has the same arithmetic. The falling notes and the sound run on
separate clocks, and agree only because both walk the same map: change them together.
"""

from __future__ import annotations

from bisect import bisect_right

MIN_RATIO, MAX_RATIO = 0.2, 5.0

Marks = list[tuple[float, float]]           # (quarter note, bpm), in time order


def clean(marks: Marks, total: float) -> Marks:
    """Sorted, one per position (the last written wins), no repeats, none past the end."""
    at: dict[float, float] = {}
    for q, bpm in sorted(marks, key=lambda m: m[0]):
        if bpm > 0 and (q < total or not at):
            at[round(max(0.0, q), 6)] = bpm
    out: Marks = []
    for q, bpm in at.items():
        if not out or abs(out[-1][1] - bpm) > 0.005:
            out.append((q, bpm))
    if out:
        out[0] = (0.0, out[0][1])           # nothing earlier to say otherwise
    return out


def main(marks: Marks, start: float, end: float) -> float:
    """The tempo the piece mostly goes at: the median over the time the notes cover.

    Not the first one, which can be a count-in at another speed entirely, and not the
    mean, which an ending that slows to a crawl would drag down.
    """
    if not marks:
        return 0.0
    spans: list[tuple[float, float]] = []
    for i, (q, bpm) in enumerate(marks):
        stop = marks[i + 1][0] if i + 1 < len(marks) else end
        held = min(stop, end) - max(q, start)
        if held > 0:
            spans.append((bpm, held))
    if not spans:
        return marks[0][1]
    spans.sort()
    half, run = sum(h for _, h in spans) / 2, 0.0
    for bpm, held in spans:
        run += held
        if run >= half:
            return bpm
    return spans[-1][0]


class TempoMap:
    """Turns quarter notes into "steady" quarters: how long they take at the main tempo."""

    def __init__(self, marks: Marks, base: float) -> None:
        self._q: list[float] = []
        self._w: list[float] = []
        self._r: list[float] = []
        if len(marks) > 1 and base > 0:
            w = 0.0
            for q, bpm in marks:
                if self._q:
                    w += (q - self._q[-1]) / self._r[-1]
                self._q.append(q)
                self._w.append(w)
                self._r.append(max(MIN_RATIO, min(MAX_RATIO, bpm / base)))

    def warp(self, q: float) -> float:
        if not self._q:
            return q
        i = max(0, bisect_right(self._q, q) - 1)
        return self._w[i] + (q - self._q[i]) / self._r[i]

    def unwarp(self, w: float) -> float:
        if not self._q:
            return w
        i = max(0, bisect_right(self._w, w) - 1)
        return self._q[i] + (w - self._w[i]) * self._r[i]
