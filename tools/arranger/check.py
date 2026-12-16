"""Check one 49-key arrangement:  python tools/arranger/check.py "<arranged file>.mid"
Prints what a person would trip over: range, notes per hand at once, widest grip, rubs
against the tune on the beat, places the left hand sits above the tune (hand collisions)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import arrange49
names = 'C C# D Eb E F F# G Ab A Bb B'.split(); nm = lambda p: names[p % 12] + str(p // 12 - 1)
tpb, ns, meta = arrange49.read(sys.argv[1])
rh = [x for x in ns if x['tr'] == 1]; lh = [x for x in ns if x['tr'] == 2]
def grips(h):
    g = {}
    for x in h: g.setdefault(x['s'], []).append(x['p'])
    return g
for label, h in (('right', rh), ('left', lh)):
    g = grips(h)
    print(f"{label:5} hand: {len(h)} notes, {nm(min(x['p'] for x in h))}-{nm(max(x['p'] for x in h))}, "
          f"at most {max(map(len, g.values()))} at once, widest grip {max(max(v) - min(v) for v in g.values())} semitones")
sounding = lambda x: [l for l in lh if l['s'] <= x['s'] < l['s'] + l['d']]
rubs = [x for x in rh if abs(x['s'] % tpb) < tpb // 8 and any((x['p'] - l['p']) % 12 in (1, 11) for l in sounding(x))]
coll = [x for x in rh if any(l['p'] >= x['p'] for l in sounding(x))]
bar = arrange49.bar_beats(meta) * tpb
print(f"on-beat rubs with the tune: {len(rubs)} (a few can be the song's own colour notes)")
print(f"hand collisions: {len(coll)}" + (" at bars " + ', '.join(str(int(x['s'] // bar) + 1) for x in coll[:10]) if coll else ''))
