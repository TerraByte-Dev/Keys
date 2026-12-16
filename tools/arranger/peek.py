import mido, sys
names='C C# D Eb E F F# G Ab A Bb B'.split()
f=sys.argv[1]; m=mido.MidiFile(f); tpb=m.ticks_per_beat
for ch in [int(c) for c in sys.argv[2].split(',')]:
    ev={}
    for tr in m.tracks:
        t=0
        for x in tr:
            t+=x.time
            if x.type=='note_on' and x.velocity and x.channel==ch: ev.setdefault(t,[]).append(x.note)
    print(f'ch{ch}:',' '.join(f'{t/tpb:g}:'+'/'.join(names[n%12]+str(n//12-1) for n in sorted(v)) for t,v in sorted(ev.items())[:int(sys.argv[3]) if len(sys.argv)>3 else 20]))
