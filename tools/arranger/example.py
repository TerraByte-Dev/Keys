"""An original four-bar band file, written for these checks (it is no song): a tune that climbs
past C6, a bass hammering 8ths under the keyboard, pad chords and a drum on every beat.
    python tools/arranger/example.py <out.mid>"""
import mido
PC = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
def midi(n): return PC[n[0]] + 12 * (int(n[1:]) + 1)
TUNE = 'E5:1 G5:1 A5:1 C6:1 D6:2 C6:1 B5:.5 r:.5 A5:1 G5:1 E5:1 G5:1 C6:4'
BASS = ' '.join(['C2:.5'] * 8 + ['B1:.5'] * 8 + ['A1:.5'] * 8 + ['F1:.5'] * 4 + ['G1:.5'] * 4)
DRUM = ' '.join(['C2:1'] * 16)       # channel 10: must never reach the keys
PADS = 'C4+E4+G4:2 C4+E4+G4:2 B3+D4+G4:2 B3+D4+G4:2 A3+C4+E4:2 A3+C4+E4:2 F3+A3+C4:2 G3+B3+D4:2'
def track(text, ch, first=False):
    t, ev, now = mido.MidiTrack(), [], 0
    if first:
        t.append(mido.MetaMessage('set_tempo', tempo=mido.bpm2tempo(90)))
        t.append(mido.MetaMessage('time_signature', numerator=4, denominator=4))
    for tok in text.split():
        names, beats = tok.split(':'); d = int(float(beats) * 480)
        if names != 'r':
            for n in names.split('+'):
                ev += [(now, 1, midi(n)), (now + d, 0, midi(n))]
        now += d
    last = 0
    for at, on, p in sorted(ev, key=lambda e: (e[0], e[1])):
        t.append(mido.Message('note_on' if on else 'note_off', channel=ch, note=p, velocity=90 if on else 0, time=at - last)); last = at
    return t
if __name__ == '__main__':
    import sys
    m = mido.MidiFile(ticks_per_beat=480)
    for i, (txt, ch) in enumerate(((TUNE, 0), (BASS, 1), (PADS, 2), (DRUM, 9))):
        m.tracks.append(track(txt, ch, i == 0))
    m.save(sys.argv[1] if len(sys.argv) > 1 else 'example_band.mid')
