"""A listening clip of an arrangement:  python tools/arranger/render.py <file.mid> <out.wav> <from beat> <to beat> [tracks]"""
import os, sys, wave
# FluidSynth's DLLs: the folder KEYS_FLUIDSYNTH_BIN names, as Keys itself finds them.
D = os.environ.get("KEYS_FLUIDSYNTH_BIN", r"C:\tools\fluidsynth\bin")
if os.path.isdir(D):
    os.add_dll_directory(D); os.environ["PATH"] = D + ";" + os.environ["PATH"]
import fluidsynth, mido, numpy as np
SF = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "soundfonts", "GeneralUser-GS.sf2")
if not os.path.isfile(SF):
    sys.exit(f"No SoundFont at {os.path.normpath(SF)}: save GeneralUser GS there (see the Keys README).")
SR = 44100
def render(src, dst, q0, q1, tracks=None, lead=0.0):
    mid = mido.MidiFile(src); tpb = mid.ticks_per_beat
    ev = []  # (tick, msg)
    for i, tr in enumerate(mid.tracks):
        t = 0
        for m in tr:
            t += m.time
            if m.type == 'set_tempo' or (m.type in ('note_on','note_off') and (tracks is None or i in tracks)):
                ev.append((t, m))
    ev.sort(key=lambda x: x[0])
    s = fluidsynth.Synth(samplerate=SR); sf = s.sfload(SF); s.program_select(0, sf, 0, 0)
    tempo = 500000; last = 0; sec = 0.0; out = []; started = False
    t0, t1 = q0 * tpb, q1 * tpb
    def adv(dt):
        n = int(dt * SR)
        if n > 0: out.append(np.array(s.get_samples(n), dtype=np.int16))
    for tick, m in ev:
        dt = (tick - last) / tpb * tempo / 1e6; last = tick
        if tick > t0 and started: adv(dt)
        if tick >= t0: started = True
        if tick >= t1: break
        if m.type == 'set_tempo': tempo = m.tempo; continue
        if tick < t0: continue
        if m.type == 'note_on' and m.velocity > 0: s.noteon(0, m.note, m.velocity)
        else: s.noteoff(0, m.note)
    for n in range(128): s.noteoff(0, n)
    adv(1.5)
    data = np.concatenate(out)
    with wave.open(dst, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(data.tobytes())
    s.delete()
    print(dst, round(len(data)/2/SR,1), 's')
if __name__ == '__main__':
    src, dst, q0, q1 = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
    tracks = [int(x) for x in sys.argv[5].split(',')] if len(sys.argv) > 5 else None
    render(src, dst, q0, q1, tracks)
