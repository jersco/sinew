#!/usr/bin/env python3
"""Eight variants for each siege sound (canonical patches untouched): real differences in event times,
counts and order (blocks 3..7, gaps, sometimes a late block), pitches, length (+-25% where allowed) and
spectral balance (low weight / bright / iron / splinter / crack). After the structure is built, four
gain groups (low / low-mid / mid-high / high) are steered by a small Newton fit so each variant sits at
a chosen direction in 24-band space (8 Hadamard corners, radius 2.35 dB), giving every pair 2..5 dB."""
import os, sys, json, copy, math, subprocess
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_new_sounds import (L, strike, modes, thump, noise, partials, grit, pops, bubbles, whoosh, rub, chatter,
                            crack_body, patch, write, PATCHES)
from sound_metrics import bands_db, EDGES
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
BIN = os.path.join(ROOT, 'foundry_cli')
SHAPE_TMP = os.path.join(ROOT, 'progress', 'foundry', 'tmp', 'sv', 'shape')
os.makedirs(SHAPE_TMP, exist_ok=True)
RADIUS = 2.35

def r(x, n=4):
    return round(float(x), n)

def group_of(l):
    e = l['exciter']; t = e['type']; b = l.get('body')
    if t == 'thump': return 0
    if t in ('rub', 'whoosh'): return 1
    if t in ('partials', 'grit'): return 2
    if t == 'noise':
        hi = e.get('hi', 0.0)
        if hi <= 1700: return 1
        if hi <= 3800: return 2
        return 3
    if t == 'strike':
        hz = b.get('hz', 120.0) if b else 120.0
        if b and b.get('type') in ('modes', 'plate'):
            if hz < 185: return 0
            if hz < 300: return 1
            return 2
        return 0
    return 1

def _basis():
    cen = np.sqrt(EDGES[:-1] * EDGES[1:])
    lg = np.log2(cen)
    def hump(c, w): return np.exp(-0.5 * ((lg - np.log2(c)) / w) ** 2)
    cand = [np.linspace(1.0, -1.0, 24), hump(300.0, 0.9), hump(2100.0, 0.8), hump(85.0, 0.65)]
    out = []
    for v in cand:
        v = v - v.mean()
        for u in out:
            v = v - (v @ u) * u
        v = v / np.linalg.norm(v)
        out.append(v)
    return np.array(out)

BASIS = _basis()
ROWS = np.array([[1, 1, 1, 1], [1, 1, -1, -1], [1, -1, 1, -1], [1, -1, -1, 1],
                 [-1, 1, 1, -1], [-1, 1, -1, 1], [-1, -1, 1, 1], [-1, -1, -1, -1]], float) / 2.0
OFFSETS = []
for row in ROWS:
    off = RADIUS * (row @ BASIS)
    off = off - off.mean()
    off = off * (RADIUS / np.linalg.norm(off))
    OFFSETS.append(off)
CANON = {}

def _bands_of(p, tag):
    pj = os.path.join(SHAPE_TMP, tag + '.json')
    ww = os.path.join(SHAPE_TMP, tag + '.wav')
    with open(pj, 'w') as f: json.dump(p, f, separators=(',', ':'))
    subprocess.run([BIN, 'render', pj, '-o', ww], check=True, capture_output=True)
    return bands_db(ww)

def shape_and_write(base, k, p):
    if base not in CANON:
        src = json.load(open(os.path.join(PATCHES, base + '.json')))
        CANON[base] = _bands_of(src, base + '_canon')
    target = CANON[base] + OFFSETS[k - 1]
    groups = [group_of(l) for l in p['layers']]
    mult = [1.0, 1.0, 1.0, 1.0]
    def make(m):
        q = copy.deepcopy(p)
        for l, g in zip(q['layers'], groups):
            if isinstance(l['gain'], list):
                l['gain'] = [[t, round(v * m[g], 6)] for t, v in l['gain']]
            else:
                l['gain'] = round(l['gain'] * m[g], 6)
        return q
    tag = f'{base}_v{k}_s'
    d0 = _bands_of(make(mult), tag)
    J = np.zeros((24, 4))
    for g in range(4):
        if any(gr == g for gr in groups):
            mp = mult.copy(); mp[g] *= 1.35
            dg = _bands_of(make(mp), tag)
            J[:, g] = (dg - d0) / math.log(1.35)
    for it in range(4):
        resid = target - d0
        if float(np.sqrt(np.mean(resid ** 2))) < 0.08: break
        A = J.T @ J + 0.02 * np.eye(4)
        du = np.linalg.solve(A, J.T @ resid)
        du = np.clip(du, -0.55, 0.55)
        for g in range(4):
            if not any(gr == g for gr in groups): continue
            newm = float(np.clip(mult[g] * math.exp(float(du[g])), 0.35, 2.8))
            mult[g] = newm
        d0 = _bands_of(make(mult), tag)
    err = float(np.sqrt(np.mean((target - d0) ** 2)))
    write(f'{base}_v{k}', make(mult))
    print(f'  {base}_v{k} shaped err {err:.2f} dB mult ' + ' '.join(f'{m:.2f}' for m in mult))

def make_wall_fall():
    # blocks (count, times, pitches, gains order); len; balance (w low, b bright, c crack, p pitch, dust)
    V = [
      dict(seconds=2.30, times=[0.09, 0.42, 0.86, 1.40], hz=[92, 74, 104, 66], gains=[0.90, 0.72, 0.82, 0.62],
           pan=[-0.15, 0.20, -0.25, 0.28], w=1.42, b=0.60, p=1.00, c=0.85, dust=1.1),
      dict(seconds=3.35, times=[0.10, 0.34, 0.62, 0.98, 1.42, 1.92, 2.48], hz=[112, 96, 128, 84, 120, 76, 104],
           gains=[0.80, 0.92, 0.66, 1.0, 0.72, 0.60, 0.85], pan=[0.12, -0.2, 0.26, -0.08, 0.3, -0.3, 0.15],
           w=0.66, b=1.45, p=1.00, c=1.30, dust=1.3),
      dict(seconds=2.12, times=[0.11, 0.55, 1.02], hz=[124, 106, 88], gains=[0.92, 0.78, 0.64],
           pan=[-0.1, 0.22, -0.24], w=0.86, b=0.86, p=1.28, c=0.75, dust=0.85),
      dict(seconds=2.95, times=[0.08, 0.30, 0.66, 1.12, 1.74], hz=[104, 80, 118, 92, 70],
           gains=[0.88, 0.70, 0.96, 0.76, 0.62], pan=[0.16, -0.22, 0.06, -0.28, 0.24],
           w=1.24, b=1.20, p=1.00, c=1.15, dust=1.0),
      dict(seconds=3.05, times=[0.16, 0.38, 0.64, 1.06, 1.52, 2.14], hz=[72, 88, 66, 96, 76, 84],
           gains=[0.70, 0.84, 0.64, 0.92, 0.74, 0.58], pan=[-0.26, 0.12, 0.3, -0.16, 0.2, -0.06],
           w=0.92, b=0.92, p=0.79, c=0.70, dust=0.7),
      dict(seconds=2.58, times=[0.09, 0.40, 0.84, 1.94], late=3, hz=[98, 82, 116, 72],
           gains=[0.86, 0.72, 0.94, 0.66], pan=[0.06, -0.26, 0.24, 0.10],
           w=1.05, b=1.52, p=1.04, c=1.05, dust=1.15),
      dict(seconds=2.22, times=[0.06, 0.24, 0.44, 0.68, 0.96, 1.28, 1.64], hz=[88, 108, 76, 118, 94, 68, 102],
           gains=[0.78, 0.62, 0.94, 0.70, 0.86, 0.58, 0.76], pan=[-0.3, 0.1, 0.28, -0.12, 0.2, -0.22, 0.04],
           w=0.60, b=1.12, p=1.22, c=1.35, dust=0.9),
      dict(seconds=3.40, times=[0.10, 0.36, 0.70, 1.12, 2.44], late=4, hz=[108, 90, 74, 114, 80],
           gains=[0.82, 0.96, 0.70, 0.62, 0.90], pan=[0.14, -0.18, 0.26, -0.3, -0.08],
           w=1.36, b=0.68, p=0.96, c=0.90, dust=1.2),
    ]
    for ki, s in enumerate(V):
        k = ki + 1
        sec = s['seconds']; w = s['w']; b = s['b']; p = s['p']; c = s['c']; d = s['dust']
        Ls = []
        Ls.append(L(0.0, r(0.95 * (0.75 + 0.3 * c)), 0.0, strike(0.56, 3.0, 4.0), modes('plate', 'stone', r(132 * p), 0.9, 26, 1.9)))
        Ls.append(L(0.0, r(1.5 * (0.65 + 0.4 * c)), 0.0, noise(r(480 * (0.85 + 0.15 * b)), r(4200 * b ** 0.5), 0.014, 0.0007, 2, 0.05, 0.18)))
        Ls.append(L(0.0, r(0.55 * b), 0.06, noise(r(2500 * (0.9 + 0.15 * b)), r(min(7200 * b ** 0.4, 9000)), 0.005, 0.0004, 2)))
        Ls.append(L(0.02, r(0.8 * (0.7 + 0.3 * c)), -0.05, strike(0.55, 2.8, 4.5), crack_body('stone', 'plate', r(104 * p), 0.9, 30, 1.6, 7, 0.33, 0.86), dur=max(0.6, sec - 0.3)))
        for j, (t, hz, g, pan) in enumerate(zip(s['times'], s['hz'], s['gains'], s['pan'])):
            late = (s.get('late') == j)
            gg = g * (1.18 if late else 1.0)
            Ls.append(L(t, r(gg * 0.92), pan, strike(0.48, 2.8, 4.6), modes('plate', 'stone', hz, 0.9, 22, 1.45), dur=1.1))
            Ls.append(L(t, r(gg * 0.30 * w), pan, thump(r(hz * 0.86), 0.85, 0.09, 0.003), dur=0.8))
            Ls.append(L(t, r(gg * 0.86 * (0.55 + 0.45 * w)), pan, noise(r(220 * (0.85 + 0.15 * p)), r(1500 * b ** 0.4), 0.05, 0.0014, 2, 0.11, 0.16), dur=0.8))
            Ls.append(L(t, r(gg * 0.62 * b), pan + 0.1, noise(r(900 * (0.85 + 0.2 * b)), r(min(4200 * (0.8 + 0.2 * b), 8000)), 0.022, 0.0008, 2), dur=0.3))
            Ls.append(L(t + 0.006, r(gg * 0.42 * b), pan, grit(230, 0.008, 0.9, 0.10, 0.5), laws={"dirt": 0.22}, dur=0.7))
        # rubble and small stones running down after
        Ls.append(L(0.18, r(0.95 * (0.55 + 0.45 * b)), 0.0, grit(300, 0.010, 0.9, 0.48, 0.5), laws={"dirt": 0.25}, dur=max(0.5, sec - 0.45)))
        Ls.append(L(0.45, r(0.68 * (0.55 + 0.45 * b)), 0.3, grit(230, 0.016, 1.0, 0.55, 0.45), laws={"dirt": 0.2}, dur=max(0.4, sec - 0.65)))
        # small ticks scattered over the fall
        nt = 5 + (ki % 3)
        for j in range(nt):
            tt = 0.20 + (sec - 0.55) * ((j + 0.37 + 0.13 * ki) / nt)
            g = (0.16 + 0.10 * ((j * 3 + ki) % 4) / 3.0) * (0.6 + 0.4 * b)
            pan = -0.3 + 0.6 * (((j * 5 + ki) % 7) / 6.0)
            Ls.append(L(r(tt), r(g), r(pan), noise(r(760 * (0.85 + 0.2 * b)), r(min(2900 * b ** 0.4, 7000)), 0.012, 0.0006, 2), dur=0.09))
            Ls.append(L(r(tt), r(g * 0.6), r(pan), thump(r((180 + 60 * g / 0.25) * p), 0.6, 0.016, 0.0014), dur=0.08))
        # dust rolling out
        Ls.append(L(0.15, r(0.36 * d * (0.7 + 0.4 * w)), 0.0, noise(r(170 * p), r(900 * (0.8 + 0.2 * b)), max(0.3, sec * 0.2), 0.12, 1), dur=max(0.5, sec - 0.35)))
        Ls.append(L(0.3, r(0.34 * d * b), 0.12, noise(r(600 * (0.8 + 0.2 * b)), r(3000 * b ** 0.4), max(0.25, sec * 0.15), 0.10, 1), dur=max(0.4, sec - 0.6)))
        src = json.load(open(os.path.join(PATCHES, 'wall_fall.json')))
        out = {kk: copy.deepcopy(vv) for kk, vv in src.items() if kk != 'layers'}
        out['seed'] = 211 + 101 * k; out['seconds'] = sec; out['layers'] = Ls
        shape_and_write('wall_fall', k, out)

def make_wall_crack():
    V = [
      dict(seconds=1.00, p=1.00, w=1.40, b=1.00, c=0.80, ticks=[0.16, 0.29, 0.44], dust=1.0),
      dict(seconds=1.18, p=0.84, w=0.70, b=1.45, c=1.25, ticks=[0.14, 0.28, 0.42, 0.58, 0.74, 0.92], dust=1.1),
      dict(seconds=0.80, p=1.28, w=1.00, b=0.72, c=1.00, ticks=[0.15, 0.30], dust=0.8),
      dict(seconds=1.08, p=1.10, w=0.78, b=1.22, c=0.75, ticks=[0.18, 0.34, 0.52, 0.70], dust=1.25),
      dict(seconds=0.90, p=0.90, w=1.25, b=0.88, c=1.35, ticks=[0.13, 0.24, 0.38, 0.52], dust=0.7),
      dict(seconds=1.22, p=1.00, w=0.72, b=0.78, c=0.65, ticks=[0.18, 0.44, 0.76], dust=1.3),
      dict(seconds=0.84, p=1.18, w=1.12, b=1.35, c=1.15, ticks=[0.12, 0.24, 0.38, 0.52, 0.66], dust=0.9),
      dict(seconds=1.14, p=0.80, w=1.45, b=0.66, c=0.90, ticks=[0.24], dust=1.15),
    ]
    for ki, s in enumerate(V):
        k = ki + 1; sec = s['seconds']; p = s['p']; w = s['w']; b = s['b']; c = s['c']
        Ls = [
            L(0.0, 1.0, 0.0, strike(0.58, 3.0, 4.6), modes('plate', 'stone', r(158 * p), 0.72, 26, 2.0)),
            L(0.0, r(1.65 * (0.65 + 0.35 * c)), 0.0, noise(r(470 * (0.85 + 0.15 * b)), r(min(4300 * b ** 0.45, 9000)), 0.012, 0.0006, 2, 0.055, 0.2)),
            L(0.0, r(0.62 * b), 0.05, noise(r(2400 * (0.9 + 0.1 * b)), r(min(7000 * b ** 0.4, 10000)), 0.006, 0.0004, 2)),
            L(0.0, r(0.6 * w), 0.0, thump(r(108 * p), 0.85, 0.06, 0.0028)),
            L(0.0, r(0.38 * (0.6 + 0.5 * c)), 0.06, partials([(r(330 * p), 1.0, .08), (r(540 * p), .8, .06), (r(880 * p), .55, .04), (r(1450 * p), .35, .024)])),
            L(0.012, r(0.6 * c), -0.04, strike(0.58, 2.6, 2.6), crack_body('stone', 'plate', r(168 * p), 0.5, 24, 2.0, 3 + (ki % 2), r(0.06 + 0.02 * (ki % 3)), 0.72), dur=min(sec - 0.05, 0.72)),
            L(0.014, r(0.72 * (0.55 + 0.45 * b)), 0.0, grit(270, 0.006, 0.9, 0.11, 0.5), laws={"dirt": 0.22}, dur=min(sec - 0.1, 0.55)),
            L(0.02, r(0.46 * b), 0.1, noise(r(1900 * (0.85 + 0.15 * b)), r(min(6400 * b ** 0.4, 9500)), 0.018, 0.001, 2), dur=0.3),
            L(r(min(0.24, sec * 0.25)), r(0.42 * s['dust'] * (0.6 + 0.4 * w)), 0.0, noise(r(250 * p), r(1400 * (0.8 + 0.2 * b)), max(0.15, sec * 0.25), 0.045, 1), dur=max(0.2, sec * 0.85)),
        ]
        for j, t in enumerate(s['ticks']):
            g = (0.24 - 0.025 * j) * (0.65 + 0.35 * b) * (0.85 + 0.15 * c)
            pan = 0.22 if j % 2 == 0 else -0.18
            Ls.append(L(t, r(g), pan, noise(r(800 * (0.85 + 0.15 * p)), r(min(3200 * b ** 0.5, 7000)), 0.012, 0.0006, 2), dur=0.08))
            Ls.append(L(t, r(g * 0.55), pan, thump(r((300 + 40 * j) * p * (0.9 + 0.1 * c)), 0.6, 0.018, 0.0014), dur=0.08))
        src = json.load(open(os.path.join(PATCHES, 'wall_crack.json')))
        out = {kk: copy.deepcopy(vv) for kk, vv in src.items() if kk != 'layers'}
        out['seed'] = 223 + 101 * k; out['seconds'] = sec; out['layers'] = Ls
        shape_and_write('wall_crack', k, out)

def make_ram_hit():
    # iron: steel bar + partials + strap rattle; splinter: wood crack / high wood noise / grit; weight low
    V = [
      dict(seconds=1.95, pw=1.00, pi=1.00, w=1.00, iron=1.00, spl=1.00, gro=1.00, th=1.00),
      dict(seconds=1.88, pw=0.86, pi=1.00, w=1.25, iron=1.55, spl=0.62, gro=0.85, th=1.45),
      dict(seconds=1.96, pw=1.12, pi=1.00, w=0.80, iron=0.52, spl=1.60, gro=1.15, th=0.72),
      dict(seconds=1.78, pw=0.92, pi=1.22, w=0.95, iron=1.28, spl=0.80, gro=1.35, th=1.10),
      dict(seconds=1.94, pw=1.20, pi=0.84, w=1.05, iron=0.68, spl=1.30, gro=0.70, th=0.90),
      dict(seconds=1.90, pw=0.80, pi=1.10, w=0.72, iron=1.10, spl=1.15, gro=1.25, th=0.68),
      dict(seconds=1.82, pw=1.05, pi=0.90, w=1.40, iron=0.85, spl=0.72, gro=0.95, th=1.55),
      dict(seconds=1.92, pw=0.96, pi=1.00, w=0.90, iron=0.55, spl=1.42, gro=0.80, th=0.86),
    ]
    for ki, s in enumerate(V):
        k = ki + 1; sec = s['seconds']; pw = s['pw']; pi = s['pi']; w = s['w']; iron = s['iron']; spl = s['spl']; gro = s['gro']; th = s['th']
        dur = sec - 0.02
        Ls = [
            L(0.0, r(1.0 * (0.72 + 0.28 * w)), 0.0, strike(0.5, 3.2, 6.0), modes('plate', 'wood', r(124 * pw), 0.96, 28, 1.65)),
            L(0.0, r(1.0 * (0.72 + 0.28 * spl)), 0.0, strike(0.5, 2.8, 4.0), modes('plate', 'wood', r(236 * pw), 0.8, 24, 1.6)),
            L(0.0, r(0.18 * th * 1.6), 0.0, thump(r(86 * pw), 0.82, 0.09, 0.0035)),
            L(0.0, r(1.28 * (0.62 + 0.38 * w)), 0.0, noise(r(180 * pw), r(1300 * (0.85 + 0.15 * spl)), 0.055, 0.0015, 2, 0.11, 0.18)),
            L(0.0, r(1.45 * spl * 0.85), 0.0, noise(r(520 * (0.85 + 0.15 * pw)), r(min(3600 * (0.75 + 0.25 * spl), 8000)), 0.018, 0.0007, 2)),
            L(0.0, r(0.5 * iron), 0.05, strike(0.82, 2.2, 0.8), modes('bar', 'steel', r(232 * pi), 0.2, 14, 2.6)),
            L(0.004, r(0.98 * iron * 0.9), 0.06, partials([(r(268 * pi), 1.0, .14), (r(436 * pi), .84, .11), (r(690 * pi), .64, .08), (r(1080 * pi), .46, .055), (r(1720 * pi), .32, .036)])),
            L(0.016, r(0.66 * spl), 0.08, grit(250, 0.007, 0.85, 0.17, 0.52), laws={"dirt": 0.22}, dur=1.1),
            L(0.02, r(0.62 * iron), -0.06, noise(900, r(min(4600 * (0.8 + 0.2 * spl), 8000)), 0.045, 0.004, 2, gate_hz=29, gate=0.55), dur=0.55),
            L(0.12, r(0.56 * gro), -0.06, rub(0.72, r(110 * pw), r(66 * pw), slip=14, slip_depth=0.86, q=0.24, attack=0.07), dur=min(dur - 0.12, 1.35)),
            L(0.13, r(0.36 * gro), -0.06, rub(0.72, r(215 * pw), r(125 * pw), slip=20, slip_depth=0.8, q=0.3, attack=0.05), dur=min(dur - 0.13, 1.35)),
            L(0.40, r(0.3 * gro), 0.08, rub(0.5, r(124 * pw), r(76 * pw), slip=10, slip_depth=0.82, q=0.26, attack=0.06), dur=min(dur - 0.40, 1.0)),
            L(0.18, r(0.3 * w * 0.8), 0.0, noise(r(210 * pw), r(1100 * (0.8 + 0.2 * spl)), 0.36, 0.05, 1), dur=min(dur - 0.18, 1.4)),
            L(0.52, r(0.24 * spl), 0.0, grit(160, 0.009, 0.8, 0.16, 0.5), laws={"dirt": 0.18}, dur=min(dur - 0.52, 0.85)),
        ]
        # splinter extras: quick sharp wood-tear noise after the blow
        if spl > 1.0:
            Ls.append(L(0.03, r(0.42 * (spl - 0.75)), 0.1, noise(780, r(3200 * spl ** 0.4), 0.008, 0.0005, 2), dur=0.22))
            Ls.append(L(0.09, r(0.26 * (spl - 0.75)), -0.1, noise(1000, 2800, 0.005, 0.0004, 2), dur=0.14))
        # more iron: extra steel partials higher up and a second rattle
        if iron > 1.0:
            Ls.append(L(0.01, r(0.55 * (iron - 0.75)), 0.12, partials([(r(2140 * pi), .7, .03), (r(2860 * pi), .5, .02), (r(3650 * pi), .35, .014)]), dur=0.3))
            Ls.append(L(0.06, r(0.4 * (iron - 0.75)), 0.1, noise(1200, 5200, 0.03, 0.003, 2, gate_hz=47, gate=0.5), dur=0.4))
        src = json.load(open(os.path.join(PATCHES, 'ram_hit.json')))
        out = {kk: copy.deepcopy(vv) for kk, vv in src.items() if kk != 'layers'}
        out['seed'] = 227 + 101 * k; out['seconds'] = sec; out['layers'] = Ls
        shape_and_write('ram_hit', k, out)

def make_ladder_set():
    V = [
      dict(seconds=1.25, p=1.00, w=1.00, b=1.00, sc=1.00, bounces=[(0.17, 0.52, 282), (0.29, 0.34, 300)], settle=0.76),
      dict(seconds=1.02, p=1.24, w=1.38, b=0.70, sc=0.72, bounces=[(0.13, 0.56, 322)], settle=0.70),
      dict(seconds=1.50, p=0.82, w=0.68, b=1.45, sc=1.30, bounces=[(0.14, 0.50, 244), (0.25, 0.38, 262), (0.37, 0.26, 276), (0.50, 0.16, 288)], settle=0.96),
      dict(seconds=1.36, p=1.08, w=0.88, b=1.18, sc=1.15, bounces=[(0.19, 0.44, 300), (0.36, 0.30, 318), (0.52, 0.18, 334)], settle=0.84),
      dict(seconds=0.98, p=0.90, w=1.42, b=0.64, sc=0.80, bounces=[(0.15, 0.60, 252)], settle=0.62),
      dict(seconds=1.44, p=1.15, w=0.74, b=1.28, sc=1.22, bounces=[(0.12, 0.46, 312), (0.40, 0.28, 336)], settle=0.96),
      dict(seconds=1.12, p=0.78, w=1.15, b=0.92, sc=0.60, bounces=[(0.16, 0.50, 226), (0.28, 0.30, 244), (0.41, 0.18, 256)], settle=0.74),
      dict(seconds=1.46, p=1.04, w=1.05, b=1.22, sc=0.92, bounces=[(0.21, 0.42, 292), (0.38, 0.32, 310), (0.56, 0.20, 326), (0.72, 0.12, 340)], settle=0.98),
    ]
    for ki, s in enumerate(V):
        k = ki + 1; sec = s['seconds']; p = s['p']; w = s['w']; b = s['b']; sc = s['sc']
        Ls = [
            L(0.0, r(0.86 * (0.72 + 0.28 * w)), 0.0, strike(0.56, 2.8, 2.2), modes('bar', 'wood', r(246 * p), 0.46, 20, 2.1)),
            L(0.0, r(0.72 * (0.65 + 0.35 * w)), 0.04, partials([(r(214 * p), 1.0, .075), (r(368 * p), .86, .058), (r(620 * p), .62, .042), (r(990 * p), .42, .028), (r(1560 * p), .27, .017)])),
            L(0.0, r(1.12 * b * 0.85), 0.0, noise(r(520 * (0.85 + 0.15 * b)), r(min(3400 * b ** 0.45, 7500)), 0.012, 0.0006, 2, 0.04, 0.14)),
            L(0.0, r(0.4 * w * 1.5), 0.0, thump(r(122 * p), 0.7, 0.05, 0.0022)),
            L(0.0, r(1.12 * b), 0.0, noise(r(850 * (0.85 + 0.15 * b)), r(min(4200 * b ** 0.4, 8500)), 0.018, 0.0012, 2)),
            L(0.0, r(0.7 * b), 0.08, grit(220, 0.0065, 0.85, 0.08, 0.55), laws={"dirt": 0.2}, dur=0.4),
        ]
        for j, (t, g, hz) in enumerate(s['bounces']):
            pan = 0.05 if j % 2 == 0 else -0.04
            Ls.append(L(t, r(g), pan, strike(0.52 - 0.01 * j, 2.0, 1.2), modes('bar', 'wood', hz, 0.38, 16, 2.3), dur=0.35))
            Ls.append(L(t, r(g * 0.88 * b), pan, noise(r(620 * (0.85 + 0.15 * b)), r(min(2800 * b ** 0.4, 7000)), 0.014, 0.0008, 2), dur=0.18))
            Ls.append(L(t, r(g * 0.42 * w), pan, thump(r(hz * 0.5), 0.6, 0.04, 0.002)))
        # scrape and settle
        t_sc = min(0.26, s['bounces'][-1][0] + 0.02)
        Ls.append(L(r(t_sc), r(0.42 * sc), -0.06, rub(0.52, r(560 * p), r(250 * p), slip=88, slip_depth=0.62, q=0.3, attack=0.035), dur=min(sec * 0.85, 1.0)))
        Ls.append(L(r(t_sc + 0.02), r(0.36 * sc * b), -0.04, grit(150, 0.006, 0.85, 0.2, 0.5), laws={"dirt": 0.2}, dur=min(sec * 0.7, 0.85)))
        Ls.append(L(s['settle'], r(0.24 * (0.6 + 0.5 * w)), 0.04, thump(r(112 * p), 0.6, 0.05, 0.003), dur=min(0.3, sec - s['settle'] + 0.1)))
        Ls.append(L(s['settle'], r(0.24 * (0.7 + 0.3 * b)), 0.04, noise(r(380 * p), r(1800 * b ** 0.4), 0.03, 0.002, 2), dur=min(0.25, sec - s['settle'] + 0.05)))
        src = json.load(open(os.path.join(PATCHES, 'ladder_set.json')))
        out = {kk: copy.deepcopy(vv) for kk, vv in src.items() if kk != 'layers'}
        out['seed'] = 229 + 101 * k; out['seconds'] = sec; out['layers'] = Ls
        shape_and_write('ladder_set', k, out)

def make_ladder_fall():
    # landings: (time, gain, hz, pan, flesh gain)
    V = [
      dict(seconds=1.50, p=1.00, w=1.00, b=1.00, sc=1.00,
           land=[(0.12, 1.0, 172, 0.0, 0.36), (0.34, 0.82, 194, 0.14, 0.30), (0.52, 0.56, 212, -0.12, 0.0)],
           clack=[(0.24, 0.58, 286, 0.10), (0.42, 0.55, 318, 0.20), (0.68, 0.46, 248, -0.18)]),
      dict(seconds=1.22, p=1.24, w=1.36, b=0.68, sc=0.75,
           land=[(0.09, 1.0, 214, 0.0, 0.40), (0.28, 0.70, 238, 0.18, 0.26)],
           clack=[(0.18, 0.52, 350, 0.14), (0.44, 0.40, 306, -0.16)]),
      dict(seconds=1.82, p=0.82, w=0.68, b=1.45, sc=1.25,
           land=[(0.14, 0.92, 142, 0.0, 0.32), (0.36, 1.0, 158, -0.16, 0.42), (0.60, 0.78, 174, 0.16, 0.30), (0.86, 0.54, 188, -0.12, 0.0)],
           clack=[(0.25, 0.56, 236, 0.12), (0.47, 0.52, 262, -0.2), (0.72, 0.48, 288, 0.18), (0.98, 0.42, 252, -0.1), (1.16, 0.34, 302, 0.08)]),
      dict(seconds=1.64, p=1.08, w=0.86, b=1.18, sc=1.12,
           land=[(0.11, 1.0, 186, 0.0, 0.34), (0.30, 0.74, 208, 0.14, 0.28), (0.55, 0.88, 172, -0.18, 0.24), (0.74, 0.50, 228, 0.1, 0.0)],
           clack=[(0.21, 0.60, 310, 0.16), (0.43, 0.54, 274, -0.14), (0.66, 0.50, 342, 0.2), (0.9, 0.38, 296, -0.12)]),
      dict(seconds=1.16, p=0.90, w=1.40, b=0.62, sc=0.85,
           land=[(0.10, 1.0, 154, 0.0, 0.42), (0.31, 0.62, 176, 0.16, 0.22)],
           clack=[(0.22, 0.48, 256, 0.1), (0.46, 0.36, 288, -0.16)]),
      dict(seconds=1.74, p=1.16, w=0.74, b=1.30, sc=1.20,
           land=[(0.08, 0.95, 200, 0.0, 0.30), (0.26, 0.80, 222, 0.16, 0.36), (0.48, 0.64, 190, -0.14, 0.22), (0.70, 0.48, 244, 0.1, 0.0)],
           clack=[(0.18, 0.58, 334, 0.12), (0.38, 0.50, 296, -0.2), (0.60, 0.46, 366, 0.18), (0.84, 0.40, 318, -0.1)]),
      dict(seconds=1.38, p=0.78, w=1.06, b=0.94, sc=0.62,
           land=[(0.13, 0.90, 134, 0.0, 0.34), (0.38, 1.0, 150, -0.14, 0.32), (0.60, 0.56, 164, 0.16, 0.0)],
           clack=[(0.26, 0.54, 222, 0.1), (0.50, 0.48, 254, -0.18), (0.78, 0.40, 206, 0.14)]),
      dict(seconds=1.86, p=1.04, w=1.04, b=1.22, sc=0.95,
           land=[(0.15, 1.0, 178, 0.0, 0.38), (0.40, 0.70, 196, 0.16, 0.26), (0.66, 0.58, 214, -0.16, 0.0)],
           clack=[(0.27, 0.56, 296, 0.12), (0.52, 0.52, 330, 0.2), (0.80, 0.46, 260, -0.18), (1.04, 0.38, 310, 0.1)]),
    ]
    for ki, s in enumerate(V):
        k = ki + 1; sec = s['seconds']; p = s['p']; w = s['w']; b = s['b']; sc = s['sc']
        Ls = [
            L(0.0, r(0.9 * b * 0.85), 0.0, noise(r(430 * (0.85 + 0.15 * b)), r(min(3100 * b ** 0.4, 7500)), 0.02, 0.0008, 2, 0.055, 0.16)),
            L(0.0, 0.56, 0.0, strike(0.52, 2.4, 2.0), modes('bar', 'wood', r(228 * p), 0.5, 20, 2.0)),
            L(0.0, r(0.48 * sc), 0.0, rub(0.28, r(460 * p), r(190 * p), slip=42, slip_depth=0.82, q=0.3, attack=0.02), dur=0.35),
            L(0.0, r(0.34 * w * 1.3), 0.0, thump(r(124 * p), 0.7, 0.05, 0.0022)),
        ]
        for j, (t, g, hz, pan, fg) in enumerate(s['land']):
            Ls.append(L(t, r(g), pan, strike(0.52, 2.6, 3.0), modes('plate', 'wood', hz, 0.78, 24, 1.75), dur=max(0.4, sec - t)))
            Ls.append(L(t, r(g * 0.42 * w), pan, thump(r(hz * 0.56), 0.9, 0.068, 0.003)))
            if fg > 0:
                Ls.append(L(t, r(fg * g * 1.5), pan, strike(0.36, 2.2, 3.6), modes('membrane', 'flesh', r(hz * 0.63), 0.55, 10, 1.4)))
            Ls.append(L(t, r(g * 1.1 * (0.6 + 0.4 * w)), pan, noise(r(260 * (0.85 + 0.15 * p)), r(1900 * (0.85 + 0.15 * b)), 0.042, 0.0014, 2, 0.1, 0.18)))
            Ls.append(L(t, r(g * 0.72 * b), pan, noise(r(760 * (0.85 + 0.15 * b)), r(min(3600 * b ** 0.4, 8000)), 0.02, 0.0008, 2)))
        for j, (t, g, hz, pan) in enumerate(s['clack']):
            Ls.append(L(r(t), r(g), pan, partials([(r(hz), 1.0, .065), (r(hz * 1.7), .8, .048), (r(hz * 2.76), .56, .032), (r(hz * 4.4), .38, .02)]), dur=0.3))
        Ls.append(L(0.14, r(0.82 * (0.55 + 0.45 * b)), 0.0, grit(240, 0.007, 0.9, 0.2, 0.52), laws={"dirt": 0.22}, dur=max(0.4, min(sec - 0.18, 1.1))))
        Ls.append(L(0.16, r(0.34 * (0.6 + 0.4 * w)), 0.04, noise(r(200 * p), r(1100 * (0.85 + 0.15 * b)), max(0.18, sec * 0.25), 0.045, 1), dur=max(0.4, sec - 0.3)))
        src = json.load(open(os.path.join(PATCHES, 'ladder_fall.json')))
        out = {kk: copy.deepcopy(vv) for kk, vv in src.items() if kk != 'layers'}
        out['seed'] = 233 + 101 * k; out['seconds'] = sec; out['layers'] = Ls
        shape_and_write('ladder_fall', k, out)

def make_tower_bridge():
    V = [
      dict(seconds=1.40, ts=0.36, p=1.00, w=1.00, b=1.00, ch=1.00, sl=1.00,
           links=[(0.055, 0.40), (0.11, 0.34), (0.17, 0.30), (0.23, 0.26)]),
      dict(seconds=1.26, ts=0.28, p=1.22, w=1.38, b=0.68, ch=0.75, sl=1.15,
           links=[(0.05, 0.44), (0.11, 0.36), (0.17, 0.30)]),
      dict(seconds=1.72, ts=0.50, p=0.84, w=0.68, b=1.42, ch=1.35, sl=0.90,
           links=[(0.05, 0.38), (0.11, 0.34), (0.18, 0.30), (0.26, 0.28), (0.34, 0.24), (0.42, 0.20)]),
      dict(seconds=1.54, ts=0.42, p=1.08, w=0.88, b=1.18, ch=1.10, sl=0.92,
           links=[(0.06, 0.42), (0.13, 0.34), (0.21, 0.30), (0.30, 0.24), (0.36, 0.20)]),
      dict(seconds=1.18, ts=0.24, p=0.90, w=1.42, b=0.62, ch=0.85, sl=1.20,
           links=[(0.04, 0.40), (0.10, 0.32), (0.17, 0.26)]),
      dict(seconds=1.64, ts=0.46, p=1.14, w=0.74, b=1.30, ch=1.55, sl=0.78,
           links=[(0.05, 0.42), (0.11, 0.36), (0.18, 0.32), (0.25, 0.28), (0.32, 0.24), (0.39, 0.20)]),
      dict(seconds=1.34, ts=0.32, p=0.78, w=1.06, b=0.92, ch=0.65, sl=1.00,
           links=[(0.06, 0.40), (0.14, 0.32), (0.22, 0.26), (0.28, 0.22)]),
      dict(seconds=1.50, ts=0.40, p=1.04, w=1.05, b=1.22, ch=0.92, sl=0.68,
           links=[(0.05, 0.40), (0.12, 0.34), (0.20, 0.28), (0.28, 0.24), (0.35, 0.20)]),
    ]
    for ki, s in enumerate(V):
        k = ki + 1; sec = s['seconds']; ts = s['ts']; p = s['p']; w = s['w']; b = s['b']; ch = s['ch']; sl = s['sl']
        Ls = []
        Ls.append(L(0.0, r(1.7 * ch * (0.55 + 0.45 * b)), 0.0, noise(r(900 * (0.85 + 0.15 * b)), r(min(4800 * b ** 0.4, 8500)), 0.014, 0.0005, 2)))
        Ls.append(L(0.0, r(0.92 * ch), 0.04, strike(0.82, 2.2, 0.9), modes('bar', 'steel', r(360 * p), 0.2, 14, 2.4), dur=0.4))
        Ls.append(L(0.0, r(0.86 * ch * 0.85), 0.04, partials([(r(288 * p), 1.0, .1), (r(476 * p), .82, .08), (r(770 * p), .58, .055), (r(1220 * p), .42, .035), (r(1850 * p), .28, .022)]), dur=0.4))
        Ls.append(L(0.0, r(0.86 * ch * b), 0.0, grit(270, 0.006, 0.9, 0.11, 0.55), laws={"dirt": 0.22}, dur=min(0.5, ts - 0.02)))
        for jj, (t, g) in enumerate(s['links']):
            pan = 0.06 if jj % 2 == 0 else -0.05
            Ls.append(L(t, r(g * ch * b), pan, noise(r(1400 * (0.85 + 0.15 * b)), r(min(5600 * b ** 0.35, 9000)), 0.008, 0.0004, 2), dur=0.06))
            Ls.append(L(t, r(g * ch * 0.6), pan, partials([(r((640 + 90 * (t * 100 % 3)) * p), .9, .04), (r(1080 * p), .6, .03)]), dur=0.1))
        # air as the bridge swings down: ends just before the slam
        w0 = max(0.05, ts - 0.36)
        Ls.append(L(r(w0), r(0.34 * (0.6 + 0.4 * ch)), 0.0, whoosh(r(ts - 0.05), 0.14, r(100 * p), r(360 * p), q=0.48), dur=min(0.55, ts + 0.05)))
        Ls.append(L(ts, r(0.95 * sl * (0.72 + 0.28 * w)), 0.0, strike(0.5, 3.0, 5.6), modes('plate', 'wood', r(96 * p), 1.05, 28, 1.65)))
        Ls.append(L(ts, r(0.56 * sl), 0.0, strike(0.56, 2.8, 4.0), modes('plate', 'stone', r(172 * p), 0.8, 22, 1.9)))
        Ls.append(L(ts, r(0.5 * sl * w), 0.0, thump(r(68 * p), 0.9, 0.11, 0.0032)))
        Ls.append(L(ts, r(1.25 * sl * (0.6 + 0.4 * w)), 0.0, noise(r(190 * (0.85 + 0.15 * p)), r(1500 * (0.85 + 0.15 * b)), 0.05, 0.0012, 2, 0.11, 0.18)))
        Ls.append(L(ts, r(1.35 * sl * b), 0.0, noise(r(640 * (0.85 + 0.15 * b)), r(min(4200 * b ** 0.4, 8500)), 0.018, 0.0007, 2)))
        Ls.append(L(r(ts + 0.006), r(0.46 * ch), 0.05, strike(0.8, 2.0, 0.8), modes('bar', 'steel', r(246 * p), 0.2, 12, 2.5), dur=min(0.5, sec - ts - 0.02)))
        Ls.append(L(r(ts + 0.01), r(0.86 * sl * b), 0.0, grit(250, 0.008, 0.95, 0.24, 0.5), laws={"dirt": 0.24}, dur=min(0.85, sec - ts - 0.02)))
        Ls.append(L(r(ts + 0.08), r(0.36 * sl * (0.6 + 0.4 * w)), 0.0, noise(r(210 * p), r(1200 * (0.85 + 0.15 * b)), max(0.15, (sec - ts) * 0.28), 0.04, 1), dur=max(0.2, sec - ts - 0.07)))
        src = json.load(open(os.path.join(PATCHES, 'tower_bridge.json')))
        out = {kk: copy.deepcopy(vv) for kk, vv in src.items() if kk != 'layers'}
        out['seed'] = 241 + 101 * k; out['seconds'] = sec; out['layers'] = Ls
        shape_and_write('tower_bridge', k, out)

if __name__ == '__main__':
    which = sys.argv[1:] or ['wall_fall', 'wall_crack', 'ram_hit', 'ladder_set', 'ladder_fall', 'tower_bridge']
    fns = dict(wall_fall=make_wall_fall, wall_crack=make_wall_crack, ram_hit=make_ram_hit,
               ladder_set=make_ladder_set, ladder_fall=make_ladder_fall, tower_bridge=make_tower_bridge)
    for w in which:
        fns[w](); print(w, 'variants written')
