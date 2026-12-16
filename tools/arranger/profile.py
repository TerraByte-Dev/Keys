import mido, sys, statistics as S
GM='Piano,Piano,Piano,Piano,EPiano,EPiano,Harpsi,Clav,Celesta,Glock,MusicBox,Vibes,Marimba,Xylo,Bells,Dulcimer,Organ,Organ,Organ,Organ,Organ,Accordion,Harmonica,Bandoneon,Guitar,Guitar,Guitar,Guitar,Guitar,Guitar,Guitar,Guitar,Bass,Bass,Bass,Bass,Bass,Bass,SynBass,SynBass,Violin,Viola,Cello,Contrabass,Strings,Strings,Harp,Timpani,Strings,Strings,SynStr,SynStr,Choir,Voice,SynVoice,OrchHit,Trumpet,Trombone,Tuba,MutedTpt,Horn,Brass,SynBrass,SynBrass,Sax,Sax,Sax,Sax,Oboe,EngHorn,Bassoon,Clarinet,Piccolo,Flute,Recorder,PanFlute,Bottle,Shaku,Whistle,Ocarina,Lead,Lead,Lead,Lead,Lead,Lead,Lead,Lead,Pad,Pad,Pad,Pad,Pad,Pad,Pad,Pad'.split(',')
m=mido.MidiFile(sys.argv[1]); tpb=m.ticks_per_beat
# notes per channel with absolute ticks
ch={}; prog={}
for t in m.tracks:
    now=0; on={}
    for x in t:
        now+=x.time
        if x.type=='program_change': prog.setdefault(x.channel,x.program)
        if x.type=='note_on' and x.velocity>0: on[(x.channel,x.note)]=now
        elif x.type in('note_off','note_on'):
            s=on.pop((x.channel,x.note),None)
            if s is not None: ch.setdefault(x.channel,[]).append((s,now-s,x.note))
for c,ns in sorted(ch.items()):
    if c==9: print(f'ch{c:2} DRUMS n={len(ns)}'); continue
    starts={}
    for s,d,n in ns: starts.setdefault(s,[]).append(n)
    poly=sum(len(v)>1 for v in starts.values())/len(starts)
    first=min(s for s,_,_ in ns)/tpb; last=max(s for s,_,_ in ns)/tpb
    print(f'ch{c:2} {(GM[prog.get(c,0)] if prog.get(c,0)<len(GM) else "prog"+str(prog.get(c,0))):9} n={len(ns):5} onsets={len(starts):5} chordy={poly:.0%} pitch {min(n for *_,n in ns)}-{max(n for *_,n in ns)} mean {S.mean(n for *_,n in ns):.0f}  beats {first:.0f}-{last:.0f}')
