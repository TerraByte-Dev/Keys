"""Arrange a song for a 49-key board (C2-C6, MIDI 36-84) as two hands.

Rules:
- The melody is never dropped. A melody passage that does not fit moves by an octave
  AS A WHOLE passage, so its shape (rising, falling) is kept.
- A passage = consecutive notes in one hand with no rest >= half a beat and no leap
  >= a fifth in its outer voice (top for the right hand, bottom for the left).
  Leaps and rests are where a player would naturally re-octave.
- Out-of-range notes that only double a note already in range are dropped.
- Out-of-range inner chord notes are dropped; the outer voice is kept by moving its
  passage.
- Each hand plays at most 4 notes at once, within an octave (a stretch a hand can
  reach); extra inner notes are dropped first.
- Band files (bass, pads, drums...): right hand = the melody line; left hand = the
  bass line plus up to two chord tones from the band's harmony, only when the chord
  changes. Drums and extra layers are dropped.
"""
import json, sys, os
import mido

LO, HI = 36, 84
MAX_HAND, SPAN = 4, 12

def read(path):
    m = mido.MidiFile(path)
    notes, meta = [], []
    for ti, t in enumerate(m.tracks):
        now, on = 0, {}
        for x in t:
            now += x.time
            if x.is_meta and x.type in ('set_tempo', 'time_signature', 'key_signature'):
                meta.append((now, x))
            if x.type == 'note_on' and x.velocity > 0:
                on[(x.channel, x.note)] = (now, x.velocity)
            elif x.type in ('note_off', 'note_on'):
                s = on.pop((x.channel, x.note), None)
                if s and now > s[0]:
                    notes.append(dict(s=s[0], d=now - s[0], p=x.note, v=s[1], ch=x.channel, tr=ti))
    return m.ticks_per_beat, notes, meta

def onsets(hand, tol):
    """Group a hand's notes into onsets (chords), sorted in time."""
    hand = sorted(hand, key=lambda n: (n['s'], n['p']))
    groups = []
    for n in hand:
        if groups and n['s'] - groups[-1][0]['s'] <= tol:
            groups[-1].append(n)
        else:
            groups.append([n])
    return groups

def outer(g, rh):
    return max(g, key=lambda n: n['p']) if rh else min(g, key=lambda n: n['p'])

def fit_hand(hand, rh, tpb, rep):
    tol = tpb // 16
    groups = onsets(hand, tol)
    # 1. drop out-of-range doublings and out-of-range inner notes
    for g in groups:
        o = outer(g, rh)
        keep = []
        for n in g:
            out = not (LO <= n['p'] <= HI)
            if out and n is not o:
                rep['dropped'] += 1
                continue
            if out and any(m is not n and m['p'] % 12 == n['p'] % 12 and LO <= m['p'] <= HI for m in g):
                rep['dropped'] += 1
                continue
            keep.append(n)
        g[:] = keep
    groups = [g for g in groups if g]
    # 2. passages
    passages, cur = [], []
    for g in groups:
        if cur:
            prev = cur[-1]
            end = max(n['s'] + n['d'] for n in prev)
            gap = g[0]['s'] - end
            leap = abs(outer(g, rh)['p'] - outer(prev, rh)['p'])
            if gap >= tpb // 2 or leap >= 7:
                passages.append(cur); cur = []
        cur.append(g)
    if cur:
        passages.append(cur)
    # 3. move whole passages that do not fit
    for pas in passages:
        ps = [n['p'] for g in pas for n in g]
        if LO <= min(ps) and max(ps) <= HI:
            continue
        for s in sorted((12, -12, 24, -24, 36, -36), key=abs):
            if LO <= min(ps) + s and max(ps) + s <= HI:
                for g in pas:
                    for n in g: n['p'] += s
                rep['moved_passages'] += 1
                rep['moved_notes'] += len(ps)
                break
        else:
            # Too wide to move whole: shift the out-of-range part of the passage by
            # the octave that brings it in, as one block, from the first stray note on.
            for g in pas:
                for n in list(g):
                    if not (LO <= n['p'] <= HI):
                        if len(g) > 1:
                            g.remove(n); rep['dropped'] += 1
                        else:
                            while n['p'] < LO: n['p'] += 12
                            while n['p'] > HI: n['p'] -= 12
                            rep['folded'] += 1
    # 4. what a hand can hold: <= MAX_HAND notes within SPAN of the outer voice
    out = []
    for pas in passages:
        for g in pas:
            g = list({n['p']: n for n in g}.values())          # one of each key
            o = outer(g, rh)
            far = [n for n in g if abs(n['p'] - o['p']) > SPAN]
            rep['dropped'] += len(far)
            g = [n for n in g if n not in far]
            g.sort(key=lambda n: -abs(n['p'] - o['p']))   # widest first = the shape
            if len(g) > MAX_HAND:
                rep['dropped'] += len(g) - MAX_HAND
                g = [o] + [n for n in g if n is not o][:MAX_HAND - 1]
            out.extend(g)
    return out

def mono(line, rh):
    """One note at a time: the top (melody) or bottom (bass) note at each onset,
    cut short where the next one starts."""
    by = {}
    for n in line:
        b = by.get(n['s'])
        if b is None or (n['p'] > b['p'] if rh else n['p'] < b['p']):
            by[n['s']] = n
    seq = [dict(by[s]) for s in sorted(by)]
    for a, b in zip(seq, seq[1:]):
        a['d'] = min(a['d'], b['s'] - a['s'])
    return [n for n in seq if n['d'] > 0]

def pulse_to_beats(line, tpb, rep):
    """A band's bass often hammers one note in 8ths or 16ths -- a drum-like pulse that
    is tiring and unrealistic on a piano. Repeats of the same note faster than a beat
    collapse into one note per beat, held; a change of note always comes through."""
    out = []
    for n in sorted(line, key=lambda n: n['s']):
        last = out[-1] if out else None
        if last and n['p'] == last['p'] and n['s'] - last['s'] < tpb * 0.9:
            last['d'] = max(last['d'], n['s'] + n['d'] - last['s'])
            rep['pulse_merged'] = rep.get('pulse_merged', 0) + 1
            continue
        out.append(dict(n))
    return out

def held_chords(bass_src, harm, rh, tpb, beats, rep, triad_root=False, bar=4, pulse=False):
    """A light left hand: one chord per chord change, held, re-struck only at the top
    of a bar. Root from the band's lowest note, plus the third and fifth when the root
    is high enough that a close chord does not turn to mud."""
    win = int(beats * tpb)
    end = max(n['s'] + n['d'] for n in rh + bass_src)
    out, prev, prev_root = [], None, 45
    t = 0
    while t < end:
        sounding = lambda ns: [n for n in ns if n['s'] < t + win and n['s'] + n['d'] > t]
        b = sounding(bass_src)
        h = sounding(harm)
        if not b:
            t += win; prev = None; continue
        # the bass note heard most in this window is the root
        weight = {}
        for n in b:
            weight[n['p'] % 12] = weight.get(n['p'] % 12, 0) + min(n['s'] + n['d'], t + win) - max(n['s'], t)
        hp = {n['p'] % 12 for n in h}
        if triad_root:
            # A bass that bounces root-fifth (Jingle Bell Rock's G-D) would read as two
            # chords: prefer the bass note whose third the band is actually playing.
            root = max(weight, key=lambda pc: (((pc + 4) % 12 in hp) or ((pc + 3) % 12 in hp), weight[pc]))
        else:
            root = max(weight, key=weight.get)
        pcs = hp | {root}
        third = next((i for i in (4, 3) if (root + i) % 12 in pcs), None)
        fifth = 7 if (root + 7) % 12 in pcs or third is None else None
        chord = (root, third, fifth)
        top_of_bar = t % int(bar * tpb) == 0       # bar = quarter notes in a bar (3 in a waltz)
        if chord == prev and not top_of_bar and not pulse:   # pulse: strike every window (Imagine)
            out[-1]['hold'] += win          # same chord: keep holding it
        else:
            # root in C2..E3, the octave closest to the last one (smooth, no jumping)
            p = min((p for p in range(36, 53) if p % 12 == root), key=lambda p: abs(p - prev_root))
            prev_root = p
            notes = [p] + ([p + 7] if fifth or p < 45 else []) + ([p + third] if third and p >= 45 else [])
            if fifth is None and p < 45 and third:
                notes = [p, p + 7]
            top_rh = min((n['p'] for n in rh if n['s'] <= t < n['s'] + n['d']), default=HI + 1)
            ps = [q for q in sorted(set(notes)) if q < top_rh and q <= HI]
            if triad_root and (root + 7) % 12 not in pcs and len(ps) < 3:
                ps = [p]          # no fifth in the band: a passing bass note (G-Ab-A), not a chord
            elif triad_root and len(ps) == 3 and out and len(out[-1]['ps']) >= 2:
                # Close voicing: the inversion nearest the last chord, so a quick
                # Am-D-Am-D is A-C-E to A-D-F#, a finger move, not a hand jump.
                last = out[-1]['ps']
                cands = []
                for lo in range(43, 56):
                    v = sorted(lo + ((pc - lo) % 12) for pc in {q % 12 for q in ps})
                    if lo % 12 in {q % 12 for q in ps} and v[-1] < top_rh and v[-1] <= 60 and v[-1] - v[0] <= 9:
                        cands.append(v)
                if cands:
                    ps = min(cands, key=lambda v: sum(min(abs(x - y) for y in last) for x in v))
            out.append(dict(hold=win, ps=ps, s=t))
            prev = chord
        # A walking bass: when the real low bass steps to a new note inside this chord
        # (Let It Be's F-E-D-C), play the step as a single note -- the movement that
        # carries the song into the next chord. Low register only, on a beat or half
        # beat, at least half a beat long, so broken-chord notes and grace notes are not
        # mistaken for it.
        walk = sorted((n for n in bass_src
                       if t < n['s'] < t + win and n['p'] < 48 and n['p'] % 12 != root
                       and not (triad_root and n['p'] % 12 == (root + 7) % 12)  # the bounce, not a walk
                       and n['s'] % (tpb // 2) == 0 and n['d'] >= tpb // 2),
                      key=lambda n: n['s'])
        last_pc = root
        for n in walk:
            if n['p'] % 12 == last_pc: continue
            last_pc = n['p'] % 12
            q = min((q for q in range(36, 53) if q % 12 == last_pc), key=lambda q: abs(q - prev_root))
            prev_root = q
            out[-1]['hold'] = n['s'] - out[-1]['s']           # the chord gives way
            out.append(dict(hold=t + win - n['s'], ps=[q], s=n['s']))
            prev = None                                      # next window strikes again
            rep['walk_notes'] = rep.get('walk_notes', 0) + 1
        t += win
    res = []
    for c in out:
        for q in c['ps']:
            res.append(dict(s=c['s'], d=c['hold'], p=q, v=62, ch=0, tr=0))
    rep['lh_chords'] = len(out)
    return res

def ground(spec, rh, tpb):
    """A repeating bass (a 'ground', like Pachelbel's Canon): the given notes, each
    `beats` long, from `offset`, under the right hand until it ends. Each bass note
    gets its fifth above, the core of the chord."""
    end = max(n['s'] + n['d'] for n in rh)
    step = int(spec['beats'] * tpb)
    t, i, out = int(spec.get('offset', 0) * tpb), 0, []
    cycle = len(spec['bass']) * step
    while t < end or i % len(spec['bass']):
        p = spec['bass'][i % len(spec['bass'])]
        for q in (p, p + 7):
            out.append(dict(s=t, d=step, p=q, v=70, ch=0, tr=0))
        t += step; i += 1
    # close on the home chord
    out.append(dict(s=t, d=2 * step, p=spec['bass'][0], v=70, ch=0, tr=0))
    out.append(dict(s=t, d=2 * step, p=spec['bass'][0] + 7, v=70, ch=0, tr=0))
    _ = cycle
    return out

def place(line, lo, hi):
    """Move a whole line by the octave that puts the most of it in lo..hi."""
    if not line: return 0
    best = max(range(-36, 37, 12), key=lambda s: (sum(lo <= n['p'] + s <= hi for n in line), -abs(s)))
    for n in line: n['p'] += best
    return best

def chord_tones(harm, bass, rh, tpb, rep):
    """Left-hand chord core: when the band's chord changes, add up to two chord
    tones within an octave above the bass note, below the right hand."""
    beats = {}
    for n in harm:
        b0, b1 = n['s'] // tpb, (n['s'] + n['d'] - 1) // tpb
        for b in range(b0, min(b1, b0 + 8) + 1):
            beats.setdefault(b, set()).add(n['p'] % 12)
    bass_at = sorted(bass, key=lambda n: n['s'])
    rh_sorted = sorted(rh, key=lambda n: n['s'])
    add, prev = [], None
    for b in sorted(beats):
        pcs = beats[b]
        if pcs == prev or len(pcs) < 2: prev = pcs; continue
        prev = pcs
        t = b * tpb
        bn = next((n for n in reversed(bass_at) if n['s'] <= t < n['s'] + n['d'] + tpb), None)
        if bn is None: continue
        root = bn['p'] % 12
        want = [i for i in (7, 4, 3, 10, 11, 9, 2, 5) if (root + i) % 12 in pcs][:2]
        top_rh = min((n['p'] for n in rh_sorted if n['s'] <= t < n['s'] + n['d']), default=HI + 1)
        # hold until the next beat where the chord changes (at most a bar)
        dur = tpb
        nb = b + 1
        while beats.get(nb) == pcs and dur < 4 * tpb: dur += tpb; nb += 1
        for i in want:
            p = bn['p'] + i
            if p <= HI and p < top_rh:
                add.append(dict(s=t, d=dur, p=p, v=int(bn['v'] * 0.8), ch=0, tr=0))
    rep['chord_tones'] = len(add)
    return add

def write(path, tpb, meta, rh, lh, channels=False):
    m = mido.MidiFile(ticks_per_beat=tpb)
    def track(evs, name):
        t = mido.MidiTrack(); t.append(mido.MetaMessage('track_name', name=name, time=0))
        now = 0
        for at, msg in sorted(evs, key=lambda e: (e[0], 0 if e[1].type == 'note_off' else 1)):
            t.append(msg.copy(time=at - now)); now = at
        m.tracks.append(t)
    seen, cond = set(), []
    for at, x in sorted(meta, key=lambda e: e[0]):
        k = (at, x.type)
        if k in seen: continue
        seen.add(k); cond.append((at, x))
    track(cond, 'conductor')
    for ch, (notes, name) in enumerate(((rh, 'Right hand'), (lh, 'Left hand'))):
        ch = ch if channels else 0
        evs = []
        for n in notes:
            evs.append((n['s'], mido.Message('note_on', channel=ch, note=n['p'], velocity=max(1, min(127, n['v'])))))
            evs.append((n['s'] + n['d'], mido.Message('note_off', channel=ch, note=n['p'], velocity=0)))
        track(evs, name)
    m.save(path)

def broken(src, tpb, beats):
    """The song's rolling left hand, simplified: root, fifth, octave (two 8ths, then held),
    once per `beats` window. Keeps every chord change and the roll; the hand spans an octave."""
    step, out, wins = int(beats * tpb), [], {}
    for n in src: wins.setdefault(n['s'] // step, []).append(n)
    for w, ns in sorted(wins.items()):
        root = min(ns, key=lambda n: n['p'])
        pcs = {(n['p'] - root['p']) % 12 for n in ns}
        fifth = 7 if 7 in pcs or not pcs & {6, 8} else (6 if 6 in pcs else 8)
        p = root['p']
        while p < LO: p += 12
        e = tpb // 2
        for k, (iv, d) in enumerate(((0, e), (fifth, e), (12, step - 2 * e))):
            out.append(dict(root, s=w * step + k * e, d=int(d * .95), p=p + iv))
    return out

def bar_beats(meta):
    """Beats (quarter notes) in a bar, from the file's first time signature; 4 if none."""
    ts = next((x for _, x in sorted(meta, key=lambda m: m[0]) if x.type == 'time_signature'), None)
    return ts.numerator * 4 / ts.denominator if ts else 4

KEYS_MAJ = ['C', 'Db', 'D', 'Eb', 'E', 'F', 'F#', 'G', 'Ab', 'A', 'Bb', 'B']
KEYS_MIN = ['Cm', 'C#m', 'Dm', 'Ebm', 'Em', 'Fm', 'F#m', 'Gm', 'G#m', 'Am', 'Bbm', 'Bm']
def transpose(notes, meta, k):
    """The whole song into a nearby key, so a tune one or two notes too wide for the board
    keeps its shape instead of dropping a phrase an octave."""
    pc = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
    def key(x):
        if x.type != 'key_signature': return x
        n = x.key.rstrip('m'); r = (pc[n[0]] + n.count('#') - n[1:].count('b') + k) % 12
        return x.copy(key=(KEYS_MIN if x.key.endswith('m') else KEYS_MAJ)[r])
    return [dict(n, p=n['p'] + k) for n in notes], [(t, key(x)) for t, x in meta]

# How loud each role is. A pianist brings the tune out and keeps the rest under it.
TUNE, UNDER, ANSWER, SOLO = 92, 62, 72, 86
def balance(rh, lh, tpb, spec):
    """Give every note a volume by what its hand is doing at that moment:
    - the tune (the right hand's top note) leads; the notes under it in a chord sit back;
    - the left hand stays under the tune, and its bass note is a touch stronger;
    - while the right hand holds a note or pauses and the left hand moves, the left hand comes
      up to answer; when the right hand rests altogether, the left hand leads.
    The source's own louds and softs stay on top, up to 8 either way. `levels` in songs.json
    changes a role for one song (a bass line that is itself the hook: "under": 74)."""
    lv = dict(tune=TUNE, under=UNDER, answer=ANSWER, solo=SOLO, fill=76, inner=14); lv.update(spec.get('levels', {}))
    def own(hand):                      # each note against its hand's average in the source
        m = sum(n['v'] for n in hand) / len(hand) if hand else 0
        return lambda n: max(-8, min(8, (n['v'] - m) * .5))
    rown, lown = own(rh), own(lh)
    rg = onsets(rh, tpb // 16); starts = [g[0]['s'] for g in rg]
    import bisect
    def role(t):
        i = bisect.bisect_right(starts, t + tpb // 16) - 1
        nxt = starts[i + 1] if i + 1 < len(starts) else t + 99 * tpb
        if i < 0: return 'solo' if nxt - t > tpb else 'under'
        if rg[i][0].get('fill'): return 'solo'          # the right hand is only filling in
        ends = max(n['s'] + n['d'] for n in rg[i])
        if nxt - max(ends, starts[i]) >= 3 * tpb and t >= ends: return 'solo' if nxt - t > tpb else 'under'
        if t - starts[i] >= 1.5 * tpb and nxt - t >= .5 * tpb: return 'answer'
        return 'under'
    out_r, out_l = [], []
    held = []
    for g in rg:
        top = max(n['p'] for n in g); base = lv['fill'] if g[0].get('fill') else lv['tune']
        held = [h for h in held if h['s'] + h['d'] > g[0]['s'] + tpb // 8]
        if any(h['p'] > top for h in held): base = lv['under'] + 4      # struck beneath a tune note still ringing
        held += g
        out_r += [dict(n, v=round(base + rown(n) - (0 if n['p'] == top else lv['inner']))) for n in g]
    level = None
    for g in onsets(lh, tpb // 16):
        want = lv[role(g[0]['s'])]
        level = want if level is None else level + max(-14, min(14, want - level))     # no sudden jumps
        low = min(n['p'] for n in g)
        out_l += [dict(n, v=round(level + lown(n) + (4 if n['p'] == low and len(g) > 1 else 0))) for n in g]
    return out_r, out_l

QUAL = {'maj': (0, 4, 7), 'm': (0, 3, 7), '7': (0, 4, 7, 10), 'maj7': (0, 4, 7, 11), 'm7': (0, 3, 7, 10),
        '6': (0, 4, 7, 9), 'm6': (0, 3, 7, 9), 'dim7': (0, 3, 6, 9), 'm7b5': (0, 3, 6, 10)}

def swing(line, tpb):
    """The tune on a swung beat: off-beats land two thirds through, as they are played. Also
    tidies a loosely played line, and drops grace notes too short to read."""
    out = []
    line = sorted(line, key=lambda n: n['s'])
    for i, n in enumerate(line):
        if i + 1 < len(line) and line[i + 1]['s'] - n['s'] < .17 * tpb: continue
        b, f = divmod(n['s'] / tpb, 1)
        f = 0 if f < .17 else 1 / 3 if f < .45 else 2 / 3 if f < .85 else 1
        s = round((b + f) * tpb)
        if out and s <= out[-1]['s']: s = out[-1]['s'] + round(tpb / 3)
        out.append(dict(n, s=s))
    for a, b in zip(out, out[1:]):
        gap = b['s'] - a['s']
        a['d'] = gap if a['d'] > gap - tpb * .4 else min(a['d'], gap)
    return out

def read_chords(bass, harm, mel, tpb, step, key, end, fix={}):
    """Name the chord in every `step` beats: the quality that covers what the band plays, leaning on
    the bass. A plain triad gets the 7th a jazz player would add: minor -> m7, the home and
    fourth chords -> maj7 (or 6 when the tune is on the root, where a maj7 would grate), others -> 7."""
    win, out = int(step * tpb), []
    for k in range(0, end, win):
        def heard(ns):
            w = {}
            for n in ns:
                o = min(n['s'] + n['d'], k + win) - max(n['s'], k)
                if o > tpb * .1: w[n['p'] % 12] = w.get(n['p'] % 12, 0) + o
            return w
        h, b = heard(harm), heard(bass)
        low = min((n for n in bass if n['s'] < k + win and n['s'] + n['d'] > k + tpb * .1), key=lambda n: (max(n['s'], k), n['p']), default=None)
        if not h: h = b
        if not h: continue
        tot = sum(h.values()); best = None
        for r in range(12):
            for q, iv in QUAL.items():
                pcs = {(r + i) % 12 for i in iv}
                sc = sum(v if pc in pcs else -.8 * v for pc, v in h.items()) - .12 * tot * sum(pc not in h for pc in pcs)
                if low: sc += tot * (.5 if low['p'] % 12 == r else .08 if low['p'] % 12 in pcs else -.1)
                if len(iv) == 4: sc -= .05 * tot
                if best is None or sc > best[0]: best = (sc, r, q)
        _, r, q = best
        tune = {n['p'] % 12 for n in mel if n['s'] < k + win and n['s'] + n['d'] > k}
        if q == 'm': q = 'm7'
        if q in ('maj', 'maj7') and r in (key, (key + 5) % 12): q = '6' if r in tune else 'maj7'
        elif q == 'maj' or (q == '6' and r == (key + 7) % 12): q = '7'
        name = fix.get(f'{k / tpb:g}')
        if name:
            q = next(x for x in sorted(QUAL, key=len, reverse=True) if name.endswith(x)); r = KEYS_MAJ.index(name[:-len(q)])
        if out and out[-1][1:3] == [r, q] and out[-1][0] + out[-1][3] == k: out[-1][3] += win
        else: out.append([k, r, q, win])
    return out

def comp(chords, rh, tpb, bar, style):
    """A jazz left hand. The 3rd and 7th carry the colour, so they always stay; the 5th goes.
    shell:  root, 3rd, 7th together, on each change and at the top of each bar.
    stride: root on the beat, then 3rd and 7th a beat later, held. Slow songs and waltzes."""
    bar, out, last = int(bar * tpb), [], 53
    for k, r, q, length in chords:
        iv = QUAL[q]; third, sev = iv[1], iv[3]
        t = k
        while t < k + length:
            end = min(k + length, (t // bar + 1) * bar); d = end - t
            tune = min((n['p'] for n in rh if n['s'] < end and n['s'] + n['d'] > t), default=99)
            def put(ps, at, dur):
                for p in ps: out.append(dict(s=at, d=int(dur * .97), p=p, v=62, ch=0, tr=2))
            lows = [p for p in range(36, 53) if p % 12 == r]
            if style == 'stride' and d >= 1.5 * tpb:
                root = min(lows, key=lambda p: (abs(p - 43), p))
                pairs = [(a, b) for a in range(46, 60) for b in range(a + 1, 62) if b - a <= 8 and b < tune and {a % 12, b % 12} == {(r + third) % 12, (r + sev) % 12}]
                put([root], t, tpb)
                if pairs:
                    pr = min(pairs, key=lambda x: abs(sum(x) / 2 - last)); last = sum(pr) / 2
                    put(pr, t + tpb, d - tpb)
            else:
                cands = [[p, p + third, p + sev] for p in lows if p + third >= 45] + [[p, p + sev] for p in lows] + [[p, p + third] for p in lows if p + third >= 45]
                cands = [c for c in cands if c[-1] < tune] or [[p] for p in lows]
                c = min(cands, key=lambda c: (-len(c), abs(c[-1] - last))); last = c[-1]
                put(c, t, d)
            t = end
    return out

def trim(notes, meta, at):
    """Start the song at tick `at` (an empty or drums-only intro), keeping the tempo and
    time signature that were in force there."""
    notes = [dict(n, s=n['s'] - at) for n in notes if n['s'] >= at]
    live = {}
    for t, x in sorted(meta, key=lambda e: e[0]):
        if t <= at: live[x.type] = (0, x)
    return notes, list(live.values()) + [(t - at, x) for t, x in meta if t > at]

def fill_gaps(mel, other, tpb, beats=6):
    """Where the tune rests for `beats` or more, the right hand plays the band's own hook."""
    out, end = list(mel), 0
    spans = []
    for n in mel + [dict(s=max(x['s'] + x['d'] for x in mel + other), d=0)]:
        if n['s'] - end >= beats * tpb: spans.append((end, n['s']))
        end = max(end, n['s'] + n['d'])
    for n in mono(other, True):
        if any(a <= n['s'] and n['s'] + tpb / 4 <= b for a, b in spans):
            b = next(b for a, b in spans if a <= n['s'] < b)
            out.append(dict(n, d=min(n['d'], b - n['s']), fill=True))
    return sorted(out, key=lambda n: n['s'])

def one_grip(lh, tpb):
    """Two-hand chords played by one: drop the lowest note when the next is its octave.
    A bare octave gets its fifth, so a chorus the band fills in is still a chord."""
    out = []
    for g in onsets(lh, tpb // 16):
        g = sorted({n['p']: n for n in g}.values(), key=lambda n: n['p'])
        if len(g) == 2 and g[1]['p'] - g[0]['p'] == 12:
            g.insert(1, dict(g[0], p=g[0]['p'] + 7))
        out += g[1:] if len(g) > 3 and g[1]['p'] - g[0]['p'] == 12 else g
    return out

def main(src, dst, spec):
    tpb, notes, meta = read(src)
    rep = dict(dropped=0, moved_passages=0, moved_notes=0, folded=0)
    notes = [n for n in notes if n['ch'] != 9]                    # never drums
    if 'bpm' in spec: meta = [(0, mido.MetaMessage('set_tempo', tempo=mido.bpm2tempo(spec['bpm'])))] + [e for e in meta if e[1].type != 'set_tempo']
    if 'transpose' in spec: notes, meta = transpose(notes, meta, spec['transpose'])
    if 'to' in spec:                          # stop here, on a bar line
        stop = int(spec['to'] * tpb)
        notes = [dict(n, d=min(n['d'], stop - n['s'])) for n in notes if n['s'] < stop]
        meta = [e for e in meta if e[0] < stop]
    if 'from' in spec: notes, meta = trim(notes, meta, int(spec['from'] * tpb))
    rep['source_notes'] = len(notes)
    if spec['mode'] == 'band':
        mel = mono([n for n in notes if n['ch'] in spec['melody']], True)
        bas = pulse_to_beats(mono([n for n in notes if n['ch'] in spec['bass'] and n['p'] < 60 + spec.get('transpose', 0)], False), tpb, rep)
        harm = [n for n in notes if n['ch'] in spec['harmony']]
        rep['melody_octave'] = place(mel, 60, HI) // 12
        if 'fill' in spec: mel = fill_gaps(mel, [n for n in notes if n['ch'] in spec['fill']], tpb)
        rep['bass_octave'] = place(bas, LO, 55) // 12 if bas else None
        if spec.get('swing'): mel = swing(mel, tpb)
        rh = fit_hand(mel, True, tpb, rep)
        if spec.get('lh') in ('shell', 'stride'):
            low = [n for n in notes if n['ch'] in spec['bass']]
            stop = max(n['s'] + n['d'] for n in low + rh)
            chords = read_chords(low, harm, rh, tpb, spec.get('chord_beats', 2), KEYS_MAJ.index(spec['key']), int(stop), spec.get('chord_fix', {}))
            rep['chords'] = [f"{k / tpb:g}:{KEYS_MAJ[r]}{q}" for k, r, q, _ in chords]
            lh = comp(chords, rh, tpb, bar_beats(meta), spec['lh'])
        elif spec.get('lh') == 'held':
            raw_bass = [n for n in notes if n['ch'] in spec['bass'] and n['p'] < 60 + spec.get('transpose', 0)]
            lh = held_chords(raw_bass, harm, rh, tpb, spec.get('chord_beats', 2), rep,
                              spec.get('root') == 'triad', bar_beats(meta), spec.get('pulse', False))
        else:
            lh = fit_hand(bas, False, tpb, rep)
            lh += chord_tones(harm, lh, rh, tpb, rep)
    elif spec['mode'] == 'ground':
        rh = fit_hand(list(notes), True, tpb, rep)
        lh = ground(spec, rh, tpb)
    else:
        if spec.get('split') == 'tracks':
            trs = sorted({n['tr'] for n in notes}, key=lambda t: -sum(n['p'] for n in notes if n['tr'] == t) / sum(1 for n in notes if n['tr'] == t))
            rh = [n for n in notes if n['tr'] == trs[0]]
            lh = [n for n in notes if n['tr'] != trs[0]]
        elif 'rh' in spec:
            # The file already has the hands on their own channels: name them.
            rh = [n for n in notes if n['ch'] in spec['rh'] and n['p'] >= spec.get('rh_min', 0)]
            lh = [n for n in notes if n['ch'] in spec['lh']]
            # rh_octave: the tune sits an octave off in the file (River's piano track is an
            # octave under Yiruma's); the whole hand moves, then fit_hand trims phrases.
            rh = [dict(n, p=n['p'] + 12 * spec.get('rh_octave', 0)) for n in rh]
            lh = [dict(n, p=n['p'] + 12 * spec.get('lh_octave', 0)) for n in lh]
            if 'fill' in spec: rh = fill_gaps(mono(rh, True), [n for n in notes if n['ch'] in spec['fill']], tpb)
            if spec.get('one_grip'): lh = one_grip(lh, tpb)
        else:
            keep = [n for n in notes if n['ch'] in spec.get('channels', [n['ch']])]
            rh = [n for n in keep if n['p'] >= 60]
            lh = [n for n in keep if n['p'] < 60]
        rh = fit_hand(rh, True, tpb, rep)
        lh = broken(lh, tpb, spec['broken']) if 'broken' in spec else fit_hand(lh, False, tpb, rep)
    # the same key in both hands at once: the left hand gives it up
    rset = {(n['s'], n['p']) for n in rh}
    lh = [n for n in lh if (n['s'], n['p']) not in rset]
    fix = {int(k): v for k, v in spec.get('rh_fix', {}).items()}      # a wrong key in the source's tune
    rh = [dict(n, p=fix.get(n['p'], n['p'])) for n in rh]
    rh, lh = balance(rh, lh, tpb, spec)
    allp = [n['p'] for n in rh + lh]
    assert all(LO <= p <= HI for p in allp), 'out of range'
    rep['result_notes'] = len(allp)
    write(dst, tpb, meta, rh, lh)
    return rep

if __name__ == '__main__':
    src, dst, spec = sys.argv[1], sys.argv[2], json.loads(sys.argv[3])
    print(json.dumps(main(src, dst, spec)))
