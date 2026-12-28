#!/usr/bin/env python3
"""Rotate a bed's event schedule (floors stay) so its loudest moment rings into the loop start: the loop is
crossfaded (output time 0 is the continuation at S), so an event's onset is put just before S. Searches a few
anchor events and offsets for one that passes the rules (incl. crest/head), has a tiny mono seam step, and keeps
the place measurements."""
import os, sys, json, subprocess, copy, numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, 'compose')); from song import load, R
BIN = '/private/var/folders/dd/dycw8nxd101dlvgrrt9ppwz40000gn/T/opencode/fw/foundry_cli_bin'
TMP = os.path.join(ROOT, 'progress/foundry/tmp/places'); os.makedirs(TMP, exist_ok=True)
NAMES = ['fire', 'river', 'rain', 'wind_hill', 'storm', 'forest_day', 'forest_night', 'swamp', 'city_day', 'city_night', 'horde']
SHIFTS = [0.012, 0.03, 0.06, 0.10, 0.02, 0.045, 0.08, 0.14, 0.20]

def rotate(p, S, offset):
    q = copy.deepcopy(p)
    for l in q['layers']:
        if 'dur' in l:
            t = (l['at'] - offset) % S; t = round(t, 4)
            if t >= S: t = 0.0
            l['at'] = t
    q['layers'].sort(key=lambda l: (l['at'], 0 if 'dur' not in l else 1))
    return q

def evaluate(p, name):
    path = os.path.join(TMP, name + '.json'); out = os.path.join(TMP, name + '.wav')
    json.dump(p, open(path, 'w'), separators=(',', ':'))
    r = subprocess.run([BIN, 'report', path], capture_output=True, text=True)
    d = json.loads([x for x in r.stdout.splitlines() if x.startswith('{')][0])
    subprocess.run([BIN, 'render', path, '-o', out], capture_output=True, check=True)
    y = load(out).mean(1); seam = float(abs(y[0] - y[-1]))
    return d, seam, path

def anchor(name):
    path = os.path.join(ROOT, 'sinew/foundry/patches', name + '.json')
    base = json.load(open(path)); S = base['seconds']
    # loudest 20 ms moment in the unrotated loop
    out = os.path.join(TMP, name + '_base.wav')
    subprocess.run([BIN, 'render', path, '-o', out], capture_output=True, check=True)
    y = load(out).mean(1); w = 960
    e = np.array([np.sqrt((y[i:i+w] ** 2).mean()) for i in range(0, len(y) - w, 480)])
    t_pk = (int(np.argmax(e)) * 480 + w / 2) / R
    cands = []
    for l in base['layers']:
        if 'dur' not in l or not isinstance(l['gain'], (int, float)): continue
        d = l.get('distance', 0.0); delay = d / 343.0
        t0 = l['at'] + delay; t1 = t0 + l['dur']
        if t0 - 0.03 <= t_pk <= t1 + 0.03:
            base_g = l['gain'] * (1.0 + 0.0)
            score = abs(t0 - t_pk) - 0.4 * base_g - 0.02 * l['dur'] + 0.015 * d
            cands.append((score, l['at'], delay, l['exciter']['type'], l['gain']))
    cands.sort()
    cands = cands[:8]
    # plus the strongest few events as fallbacks
    strong = sorted([(l['gain'] / (1 + 0.05 * l.get('distance', 0.0)), l['at'], l.get('distance', 0.0) / 343.0, l['exciter']['type'], l['gain'])
                     for l in base['layers'] if 'dur' in l and isinstance(l['gain'], (int, float))], reverse=True)[:4]
    seen = set(); trials = []
    for c in cands + strong:
        key = (c[1], c[4], c[3])
        if key in seen: continue
        seen.add(key); trials.append(c)
    best = None
    for c in trials[:10]:
        at, delay = c[1], c[2]
        for sh in SHIFTS:
            offset = at - (S - sh - delay)
            q = rotate(base, S, offset)
            d, seam, tpath = evaluate(q, name)
            ok = (len(d['violations']) == 0 and d['crest150'] >= 9.3 and d['head_db'] >= -10.0 and seam <= 0.0030)
            score = 0 if ok else 1
            # prefer ok; among ok prefer lower seam and head closer to -4; else prefer fewer violations and better seam/head
            rank = (score, 0 if len(d['violations']) == 0 else 1, seam if ok else max(0, -d['head_db'] - 10) * 10 + seam + (9.3 - min(9.3, d['crest150'])) * 5)
            if best is None or rank < best[0]:
                best = (rank, ok, q, d, seam, c, sh)
            if ok and seam <= 0.0015:
                break
        if best is not None and best[1] and best[4] <= 0.0015:
            break
    rank, ok, q, d, seam, c, sh = best
    json.dump(q, open(path, 'w'), separators=(',', ':')); open(path, 'a').write('\n')
    print(f"{name:13} {'OK ' if ok else 'best'} anchor {c[3]:8} at {c[1]:.2f} shift {sh:.3f} -> seam {seam:.5f} crest {d['crest150']:.2f} head {d['head_db']:.1f} viol {len(d['violations'])}")
    return ok

if __name__ == '__main__':
    for n in (sys.argv[1:] or NAMES):
        anchor(n)
