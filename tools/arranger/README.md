# 49-key arranger

Turns a MIDI file into a two-hand piano part that fits a 49-key keyboard (C2–C6, MIDI 36–84),
ready to import into Keys. It was built while arranging songs for an Alesis V49, one song at a
time, and every rule below came from hearing a first version that was wrong.

Run everything with Keys' own Python (`.venv\Scripts\python.exe`). It needs only `mido`, which
Keys already has. `render.py` also uses FluidSynth, `numpy` and `soundfonts/GeneralUser-GS.sf2`.

```
python tools/arranger/profile.py song.mid                 # what each channel is: instrument, range, how chordy
python tools/arranger/peek.py song.mid 0,1 20             # the first 20 notes of channels 0 and 1
python tools/arranger/arrange49.py song.mid out.mid '{"mode": "band", "melody": [0], "bass": [1], "harmony": [2], "lh": "held"}'
python tools/arranger/check.py out.mid                    # range, notes at once, widest grip, rubs, hand collisions
python tools/arranger/render.py out.mid clip.wav 0 32     # a listening clip of beats 0-32
python tools/arranger_check.py                            # the checks, on an original four-bar example
```

Use files you have the right to use. `starters.py` writes three public-domain tunes (Ode to
Joy, Twinkle Twinkle, When the Saints) and `tree.py` writes O Christmas Tree with original jazz
chords, so there is always something to try it on. `example.py` writes the four-bar test example.

## The rules

1. **The song's core sound comes first.** Before simplifying, name what makes it recognisable:
   the tune, every chord change, any signature pattern (a rolling left hand, a walk-down).
   Those stay. Simplify a signature pattern by slowing or narrowing it, never by removing it.
   After arranging, compare the chord changes with the source.
2. **Move whole phrases, never single notes.** A phrase that does not fit moves an octave as a
   whole, so a rising line still rises. Phrases break at a rest of half a beat or more, or at a
   leap of a fifth or more (where a player would re-octave anyway). Folding single notes is
   what broke the first versions: a climbing line dropped an octave at its peak.
3. **No phrase drops an octave under its neighbours.** If the tune is a note or two too wide
   for the keys, transpose the whole song to a near key (`"transpose": -2`) so the shape
   survives.
4. **Drop drums and extra layers.** Right hand = the melody line. Left hand = the bass, plus up
   to two chord tones where the chord changes. Channel 10 never reaches the keys.
5. **Make the rhythm playable.** A bass hammering one note in 8ths or 16ths becomes one note per
   beat: same push, realistic on a piano. Fast notes in the tune are kept; only the
   accompaniment is simplified.
6. **A hand plays at most 4 notes, within an octave**, and the two hands never cross.
7. **Hands are balanced like a pianist's.** The tune leads (velocity about 92). The left hand
   sits under it (about 62), comes up when it moves while the tune holds, and leads when the
   right hand rests (`balance`; `"levels"` overrides it for one song).
8. **Tempo changes come only from the file.** Its tempo map is copied as is; no added rubato.

## Modes and options (`spec`)

| Option | What it does |
| --- | --- |
| `"mode": "band"` with `melody`, `bass`, `harmony` channels | a band file: tune in the right hand, bass + chord tones in the left |
| `"lh": "held"` | a light left hand: one chord per change, held, struck again at the top of a bar; a bass that walks inside a chord is kept as single steps |
| `"root": "triad"` (with `held`) | a bass bouncing root–fifth is read as one chord, not two; quick changes use the nearest inversion |
| `"pulse": true` (with `held`) | strike the chord every window, for songs whose feel is the beat |
| `"lh": "shell"` / `"stride"` + `"key"` | jazz: root, 3rd and 7th together, or the root then 3rd and 7th a beat later; `"swing": true` swings the off-beats |
| `"mode": "piano"` with `rh` / `lh` channels | the file is already piano; `"broken": 2` keeps a rolling left hand as root–fifth–octave every 2 beats; `"one_grip": true` merges two-hand chords into one hand |
| `"mode": "ground"` with a `bass` list | a single melody over a repeating ground bass |
| `"rh_octave"`, `"lh_octave"`, `"transpose"`, `"bpm"`, `"from"`, `"to"` | move a hand or the song, fix the speed, skip an intro or stop early (beats) |
| `"fill": [ch]` | where the tune rests 6 beats or more, the right hand plays that channel's hook |
| `"rh_fix": {"71": 72}`, `"chord_fix"`, `"rh_min"` | correct a wrong note in the source (only with evidence), a misread chord, or left-hand notes on the tune's channel |
| `"chord_beats": 3` | one chord per waltz bar; the bar length otherwise comes from the time signature |

## Checking by ear

`check.py` finds what a player trips over; it does not say whether it sounds like the song.
Render a clip, then play it in Keys with **Listen**. Rubs that are the song's own colour (a
major 7th it is known for) stay. If something sounds wrong, change the rule or option that
caused it for that song: feedback on one song is not a new default for all of them.
