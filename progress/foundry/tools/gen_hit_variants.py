#!/usr/bin/env python3
"""Generate 8 variation patches for each hit that was too alike (sword_clash, sword_flesh, arrow_hit,
arrow_flesh, build_place_small). Canonical patches are untouched; each variation moves three things:
where the blow lands (formant / pitch / brightness), how long the second contact lasts (rub, crack,
pops, bone clicks, grit), and how much weight it carries (low thumps and body)."""
import os, json, copy, math
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
PATCHES = os.path.join(ROOT, 'sinew', 'foundry', 'patches')

# 8 presets over (place, contact, weight), spread around the space
PRESETS = [(-1.0, -0.8, 1.0), (1.0, 0.2, -1.0), (-0.2, 1.0, 0.9), (-1.0, 0.7, -0.2),
           (0.9, -1.0, 0.3), (0.1, -0.6, -1.0), (-0.6, 0.1, -0.9), (1.0, 1.0, 1.0)]

def mg(l, f):
    g = l['gain']
    if isinstance(g, list): l['gain'] = [[t, round(v * f, 6)] for t, v in g]
    else: l['gain'] = round(g * f, 6)

def mul_curve(l, key, f, sub=None):
    v = l[key]
    if sub is not None: v = v[sub]
    if isinstance(v, list): v = [[t, round(x * f, 6)] for t, x in v]
    else: v = v * f
    if sub is not None: l[key][sub] = v
    else: l[key] = v

def by_type(p, typ):
    return [l for l in p['layers'] if l['exciter'].get('type') == typ]

def sword_clash(p, a, b, c, j):
    L = p['layers']; ch = by_type(p, 'chatter')[0]; bl = ch['body']
    bl['peak'] = round(bl['peak'] * (1 + 0.30 * a + 0.04 * j[0]), 1)
    bl['f1'] = round(bl['f1'] * (1 + 0.14 * a + 0.02 * j[1]), 2)
    bl['second'] = round(clamp(bl['second'] * (1 + 0.30 * a), 0.35, 1.15), 3)
    bl['damp'] = round(bl['damp'] * (1 + 0.15 * c + 0.03 * j[2]), 3)
    ch['exciter']['spread'] = round(ch['exciter']['spread'] * (1 + 0.28 * b + 0.04 * j[3]), 5)
    ch['exciter']['count'] = int(clamp(round(ch['exciter']['count'] * (1 + 0.25 * b)), 5, 12))
    rub = by_type(p, 'rub')[0]
    rub['exciter']['dur'] = round(clamp(rub['exciter']['dur'] * (1 + 0.5 * b + 0.06 * j[4]), 0.09, 0.36), 4)
    rub['exciter']['f0'] = round(rub['exciter']['f0'] * (1 + 0.16 * a), 1)
    rub['exciter']['f1'] = round(rub['exciter']['f1'] * (1 + 0.16 * a), 1)
    mg(rub, 1 + 0.18 * b)
    nz = by_type(p, 'noise')[0]
    nz['exciter']['tau2'] = round(nz['exciter']['tau2'] * (1 + 0.35 * b + 0.05 * j[5]), 4)
    nz['exciter']['hi'] = round(nz['exciter']['hi'] * (1 + 0.12 * a), 0)
    mg(nz, 1.0 - 0.12 * b + 0.12 * a)
    pa = by_type(p, 'partials')[0]
    for k, q in enumerate(pa['exciter']['partials']):
        q[0] = round(q[0] * (1 + 0.09 * a + 0.01 * j[6 + k % 2]), 1)
        q[1] = round(q[1] * (1 - 0.22 * c + 0.18 * a * math.sin(1.7 * k + 0.6)), 3)
    mg(pa, 1.0 - 0.18 * c)
    th = by_type(p, 'thump')
    for k, t in enumerate(th):
        t['exciter']['hz'] = round(t['exciter']['hz'] * (1 + 0.08 * c), 1)
        mg(t, 1 + (0.32 if k == 0 else 0.34) * c + 0.05 * j[2 + k])
        t['exciter']['tau'] = round(t['exciter']['tau'] * (1 + 0.18 * c + 0.03 * j[0]), 4)

def sword_flesh(p, a, b, c, j):
    th = by_type(p, 'thump')
    th[0]['exciter']['hz'] = round(th[0]['exciter']['hz'] * (1 + 0.10 * c + 0.02 * j[0]), 2)
    mg(th[0], 1 + 0.34 * c + 0.05 * j[1])
    th[0]['exciter']['tau'] = round(th[0]['exciter']['tau'] * (1 + 0.18 * c), 4)
    th[1]['exciter']['hz'] = round(th[1]['exciter']['hz'] * (1 + 0.13 * a + 0.02 * j[2]), 2)
    mg(th[1], 1 + 0.28 * c - 0.08 * a + 0.05 * j[3])
    nz = by_type(p, 'noise')
    nz[0]['exciter']['lo'] = round(clamp(nz[0]['exciter']['lo'] * (1 + 0.18 * a), 280, 900), 0)
    nz[0]['exciter']['hi'] = round(clamp(nz[0]['exciter']['hi'] * (1 + 0.20 * a), 1800, 5200), 0)
    nz[0]['exciter']['tau'] = round(nz[0]['exciter']['tau'] * (1 + 0.45 * b), 4)
    mg(nz[0], 1.0 - 0.12 * c + 0.08 * a)
    mg(nz[1], 1.0 + 0.45 * a + 0.25 * b)
    nz[1]['exciter']['tau'] = round(nz[1]['exciter']['tau'] * (1 + 0.4 * b), 4)
    pops = by_type(p, 'pops')[0]
    pops['exciter']['count'] = int(clamp(round(pops['exciter']['count'] * (1 + 0.45 * b + 0.04 * j[4])), 20, 66))
    pops['exciter']['dur'] = round(pops['exciter']['dur'] * (1 + 0.35 * b), 4)
    pops['exciter']['lo'] = round(pops['exciter']['lo'] * (1 + 0.16 * a), 0)
    pops['exciter']['hi'] = round(pops['exciter']['hi'] * (1 + 0.20 * a), 0)
    pops['exciter']['len_hi'] = round(pops['exciter']['len_hi'] * (1 + 0.2 * b), 4)
    mg(pops, (1 + 0.35 * b) * (1 + 0.28 * c))
    # the three bone clicks after the hit
    clicks = [l for l in p['layers'] if l['exciter'].get('type') == 'noise' and abs(l['at'] - 0.085) > 0.001 and l['at'] < 0.5 and l.get('dur') == 0.03]
    for k, l in enumerate(clicks):
        mg(l, (1 + 0.75 * b) * (1 + 0.22 * c) + 0.15 * j[5 + k])
    ring = [l for l in p['layers'] if l['exciter'].get('type') == 'partials'][0]
    for k, q in enumerate(ring['exciter']['partials']):
        q[0] = round(q[0] * (1 + 0.11 * a), 0)
    mg(ring, (1 + 0.75 * b) * (1 + 0.18 * c) + 0.12 * a)
    who = by_type(p, 'whoosh')[0]
    who['exciter']['f1'] = round(who['exciter']['f1'] * (1 + 0.25 * a), 0)
    mg(who, 1 + 0.15 * a)

def arrow_hit(p, a, b, c, j):
    pa = by_type(p, 'partials')[0]
    for k, q in enumerate(pa['exciter']['partials']):
        q[0] = round(q[0] * (1 + 0.085 * a + 0.008 * j[k % 3]), 1)
        q[2] = round(q[2] * (1 + 0.42 * b), 4)
        # shape the mode weights: low modes carry weight, upper modes carry the strike place
        lo_w = 1 + 0.60 * c if k < 3 else 1.0
        hi_w = 1 + 0.35 * a if k >= 3 else 1.0
        q[1] = round(q[1] * lo_w * hi_w, 3)
    nz = by_type(p, 'noise')
    nz[0]['exciter']['tau2'] = round(nz[0]['exciter']['tau2'] * (1 + 0.75 * b + 0.05 * j[3]), 4)
    nz[0]['exciter']['tau'] = round(nz[0]['exciter']['tau'] * (1 + 0.35 * b), 5)
    nz[0]['exciter']['hi'] = round(nz[0]['exciter']['hi'] * (1 + 0.15 * a), 0)
    mg(nz[0], 1 + 0.30 * c + 0.15 * a)
    mg(nz[1], 1 + 0.5 * a - 0.25 * c)
    th = by_type(p, 'thump')[0]
    th['exciter']['tau'] = round(th['exciter']['tau'] * (1 + 0.55 * b), 4)
    th['exciter']['buzz_hz'] = [[t, round(f * (1 + 0.25 * b), 3)] for t, f in th['exciter']['buzz_hz']]
    mg(th, 1 + 0.7 * c - 0.15 * b)

def arrow_flesh(p, a, b, c, j):
    th = by_type(p, 'thump')
    th[0]['exciter']['hz'] = round(th[0]['exciter']['hz'] * (1 + 0.11 * c + 0.02 * j[0]), 2)
    mg(th[0], 1 + 0.38 * c + 0.05 * j[1])
    th[1]['exciter']['hz'] = round(th[1]['exciter']['hz'] * (1 + 0.15 * a), 2)
    mg(th[1], 1 + 0.30 * c - 0.1 * a)
    nz = by_type(p, 'noise')
    nz[0]['exciter']['lo'] = round(nz[0]['exciter']['lo'] * (1 + 0.22 * a), 0)
    nz[0]['exciter']['hi'] = round(nz[0]['exciter']['hi'] * (1 + 0.20 * a), 0)
    mg(nz[0], 1 - 0.12 * c + 0.10 * a)
    mg(nz[1], 1 + 0.55 * a + 0.7 * b)
    nz[1]['exciter']['tau'] = round(nz[1]['exciter']['tau'] * (1 + 0.4 * b), 5)
    pops = by_type(p, 'pops')[0]
    pops['exciter']['count'] = int(clamp(round(pops['exciter']['count'] * (1 + 0.5 * b + 0.05 * j[2])), 22, 70))
    pops['exciter']['dur'] = round(pops['exciter']['dur'] * (1 + 0.28 * b), 4)
    pops['exciter']['lo'] = round(pops['exciter']['lo'] * (1 + 0.22 * a), 0)
    pops['exciter']['hi'] = round(pops['exciter']['hi'] * (1 + 0.22 * a), 0)
    pops['exciter']['len_hi'] = round(pops['exciter']['len_hi'] * (1 + 0.25 * b), 4)
    mg(pops, 1 + 0.45 * b - 0.10 * c)

def build_place_small(p, a, b, c, j):
    L = p['layers']
    # membrane pitches (place)
    for k in (0, 1, 3, 4):
        hz = L[k]['body']['hz']
        f = (1 + 0.11 * a) if k in (0, 3) else (1 + 0.09 * a)
        L[k]['body']['hz'] = round(hz * f, 2)
        mg(L[k], 1 + 0.36 * c * (1.0 if k in (0, 3) else 0.85) + 0.04 * j[k])
    # second landing time (contact length: gap between corner and weight)
    gap = round(clamp(0.034 * (1 + 0.34 * b + 0.04 * j[4]), 0.018, 0.052), 4)
    for k in (3, 4, 5, 6, 7):
        L[k]['at'] = gap
    # flows / dust (strike place air)
    for k in (2, 5):
        L[k]['exciter']['size'] = round(L[k]['exciter']['size'] * (1 + 0.22 * a), 5)
        mg(L[k], 1 + 0.35 * b + 0.15 * a)
    # grit: steel bits and the dust settle
    for k in (6, 7, 8, 9):
        L[k]['exciter']['density'] = round(L[k]['exciter']['density'] * (1 + 0.25 * b), 0)
        mg(L[k], 1 + 0.42 * b - 0.22 * c + 0.10 * j[k - 4])
    L[8]['body']['hz'] = round(L[8]['body']['hz'] * (1 + 0.14 * a), 1)
    L[9]['body']['hz'] = round(L[9]['body']['hz'] * (1 + 0.14 * a), 1)
    mg(L[10], 1 + 0.45 * b - 0.15 * c + 0.12 * a)

def clamp(x, lo, hi): return max(lo, min(hi, x))

STRENGTH = {'sword_clash': (0.55, 0.55, 0.55), 'sword_flesh': (0.8, 0.8, 0.75),
            'arrow_hit': (0.42, 0.42, 0.42), 'arrow_flesh': (0.42, 0.42, 0.42),
            'build_place_small': (0.7, 0.7, 0.35)}

PRESET_FILE = os.path.join(ROOT, 'progress', 'foundry', 'tmp', 'hit_presets.json')

def make(name, fn):
    src = json.load(open(os.path.join(PATCHES, name + '.json')))
    pts = json.load(open(PRESET_FILE))[name][1:] if os.path.exists(PRESET_FILE) else [list(x) for x in PRESETS]
    for k in range(8):
        a, b, c = pts[k]
        rng = np.random.default_rng(7700 + 31 * k + len(name))
        j = rng.uniform(-1, 1, 8) * 0.15
        p = copy.deepcopy(src)
        fn(p, a, b, c, j)
        p['name'] = src['name']; p['seed'] = int(src['seed']) + 1 + k
        with open(os.path.join(PATCHES, f'{name}_v{k + 1}.json'), 'w') as f:
            json.dump(p, f, separators=(',', ':')); f.write('\n')
    print(name, 'variants written')

if __name__ == '__main__':
    make('sword_clash', sword_clash)
    make('sword_flesh', sword_flesh)
    make('arrow_hit', arrow_hit)
    make('arrow_flesh', arrow_flesh)
    make('build_place_small', build_place_small)
