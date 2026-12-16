"""The starter songs, written out by hand: old tunes nobody owns, one new skill each.
Run from a folder of your own:  python <Keys>/tools/arranger/starters.py   (writes the source .mid files there)
A note is name+octave:beats, r is a rest, a chord is joined with +."""
import mido
PC = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
midi = lambda n: PC[n[0]] + 12 * (int(n[1:]) + 1)
ODE_A = 'E4:1 E4:1 F4:1 G4:1 G4:1 F4:1 E4:1 D4:1 C4:1 C4:1 D4:1 E4:1 '
ODE_B = 'D4:1 D4:1 E4:1 C4:1 D4:1 E4:.5 F4:.5 E4:1 C4:1 D4:1 E4:.5 F4:.5 E4:1 D4:1 C4:1 D4:1 G3:2 '
END1, END2 = 'E4:1.5 D4:.5 D4:2 ', 'D4:1.5 C4:.5 C4:2 '
TW_A = 'C4:1 C4:1 G4:1 G4:1 A4:1 A4:1 G4:2 F4:1 F4:1 E4:1 E4:1 D4:1 D4:1 C4:2 '
TW_B = 'G4:1 G4:1 F4:1 F4:1 E4:1 E4:1 D4:2 '
C2, F2, G2 = 'C3+G3:2 ', 'C3+A3:2 ', 'B2+G3:2 '
TWL_A, TWL_B = C2 * 2 + F2 + C2 + F2 + C2 + G2 + C2, C2 + F2 + C2 + G2
SAINTS = ('r:1 C4:1 E4:1 F4:1 G4:4 r:1 C4:1 E4:1 F4:1 G4:4 r:1 C4:1 E4:1 F4:1 G4:2 E4:2 C4:2 E4:2 D4:4 '
          'r:1 E4:1 E4:1 D4:1 C4:3 C4:1 E4:2 G4:1 G4:1 F4:4 r:2 E4:1 F4:1 G4:2 E4:2 C4:2 D4:2 C4:4 ')
C3, F3, G3 = 'C3+E3+G3', 'C3+F3+A3', 'B2+D3+G3'
SAINTS_L = ('r:4 ' + f'{C3}:4 ' * 6 + f'{G3}:4 {G3}:4 {C3}:4 {C3}:4 {F3}:4 {F3}:4 {C3}:4 {C3}:2 {G3}:2 {C3}:4 ')
SONGS = {
    # right hand stays on five keys (one reach), left hand one key per bar
    'Ode to Joy': (90, ODE_A + END1 + ODE_A + END2 + ODE_B + ODE_A + END2,
                   'C3:4 G2:4 C3:4 G2:4 ' + 'C3:4 G2:4 C3:4 G2:2 C3:2 ' + 'G2:4 ' * 4 + 'C3:4 G2:4 C3:4 G2:2 C3:2 '),
    # left hand: two keys, only one finger moves per change
    'Twinkle Twinkle': (90, TW_A + TW_B * 2 + TW_A, TWL_A + TWL_B * 2 + TWL_A),
    # left hand: full three-note chords; right hand comes in after the beat
    'When the Saints Go Marching In': (120, SAINTS * 2, SAINTS_L * 2),
}
if __name__ == '__main__':
    for name, (bpm, *hands) in SONGS.items():
        m = mido.MidiFile(ticks_per_beat=480); ends = []
        for ch, text in enumerate(hands):
            t = mido.MidiTrack(); m.tracks.append(t); now = last = 0; ev = []
            if ch == 0:
                t.append(mido.MetaMessage('set_tempo', tempo=mido.bpm2tempo(bpm)))
                t.append(mido.MetaMessage('time_signature', numerator=4, denominator=4))
            for tok in text.split():
                names, beats = tok.split(':'); d = int(float(beats) * 480)
                if names != 'r':
                    for n in names.split('+'):
                        ev += [(now, 1, midi(n)), (now + d, 0, midi(n))]
                now += d
            for at, on, p in sorted(ev):
                t.append(mido.Message('note_on' if on else 'note_off', note=p, velocity=80 if on else 0, channel=ch, time=at - last)); last = at
            ends.append(now / 480)
        assert ends[0] == ends[1] and ends[0] % 4 == 0, (name, ends)
        m.save(name + '.mid'); print(name, ends[0] / 4, 'bars')
