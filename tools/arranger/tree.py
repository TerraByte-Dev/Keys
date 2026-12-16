"""O Christmas Tree as a slow jazz waltz, written here: the old folk tune (nobody owns it) with our own
jazz chords. Run from a folder of your own:  python <Keys>/tools/arranger/tree.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import arrange49 as a, mido
from starters import midi
T = 480; L, S = 2 / 3, 1 / 3                    # a swung pair of eighths
A = [('F4', L), ('F4', S), ('F4', 1), ('G4', 1), ('A4', L), ('A4', S), ('A4', 1 + L), ('A4', S),
     ('G4', L), ('A4', S), ('Bb4', 1), ('E4', 1), ('G4', 1), ('F4', 1)]
B = [('C5', L), ('A4', S), ('D5', 1 + L), ('C5', S), ('C5', L), ('Bb4', S), ('Bb4', 1 + L), ('Bb4', S),
     ('Bb4', L), ('G4', S), ('C5', 1 + L), ('Bb4', S), ('Bb4', L), ('A4', S), ('A4', 1)]
A[6] = ('A4', 1 + L); UP, UPB = [('C4', 1)], [('r', L), ('C5', S)]
A2, AB = [(5, '6', 3), (2, '7', 3), (7, 'm7', 2), (0, '7', 1), (5, '6', 2), (0, '7', 1)], None
BC = [(5, 'maj7', 3), (7, 'm7', 3), (0, '7', 3), (5, 'maj7', 2), (0, '7', 1)]
VAMP = [(5, 'maj7', 3), (10, 'maj7', 3), (5, 'maj7', 3), (10, 'maj7', 2), (0, '7', 1)]
tune = [('r', 11)] + UP; chords = list(VAMP)
for time in (1, 2):
    tune += A + UP + A + UPB + B + UP + A + (UP if time == 1 else [])
    chords += A2 * 2 + BC + (A2 if time == 1 else A2[:-2] + [(5, '6', 3)])
tune[-1] = ('F4', 2); tune = [x for x in tune]
def line(seq):
    t, out = 0., []
    for n, d in seq:
        if n != 'r': out.append(dict(s=round(t * T), d=round(d * T * .95), p=midi(n) if 'b' not in n else midi(n.replace('b', '')) - 1, v=80, ch=0, tr=1))
        t += d
    return out, t
rh, end = line(tune)
ch, t = [], 0
for r, q, d in chords: ch.append([t * T, r, q, d * T]); t += d
assert abs(end - t) < .01 and t % 3 == 0, (end, t)
lh = a.comp(ch, rh, T, 3, 'stride')
meta = [(0, mido.MetaMessage('set_tempo', tempo=mido.bpm2tempo(104))), (0, mido.MetaMessage('time_signature', numerator=3, denominator=4)), (0, mido.MetaMessage('key_signature', key='F'))]
a.write('O Christmas Tree.mid', T, meta, rh, lh, channels=True); print('tree', t / 3, 'bars')
