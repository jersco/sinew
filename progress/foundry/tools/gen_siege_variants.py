#!/usr/bin/env python3
"""Four variants for each siege sound (canonical patches untouched; 5 files per sound):
real differences in event times, counts and order (blocks 3..7, gaps, sometimes a late block),
pitches, length (+-25% where allowed) and spectral balance (low weight / bright / iron / splinter /
crack). Each variant is then steered by a small Newton fit over spectral layer groups (plus two tiny
shaping layers: a 44.5 Hz sub and a 13-16 kHz air band) to its corner of a 4-point orthogonal target
around the canonical (canonical-variant 2.35 dB, variant-variant 3.32 dB)."""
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
    e = l['exciter']; b = l.get('body'); t = e['type']
    if t == 'thump':
        if abs(e.get('hz', 100.0) - 44.5) < 0.01: return 'sub'
        return 'th_hi' if e.get('hz', 100.0) > 105 else 'th_lo'
    if t == 'noise':
        hi = e.get('hi', 0.0); lo = e.get('lo', 0.0)
        if lo >= 12000: return 'air'
        if hi <= 800: return 'n_lo'
        if hi <= 1700: return 'n_ml'
        if hi <= 3000: return 'n_m'
        if hi <= 4500: return 'n_mh'
        return 'n_hi'
    if t == 'strike':
        hz = b.get('hz', 120.0) if b else 120.0
        if b and b.get('type') in ('modes', 'plate', 'crack'):
            return 'b_' + ('lo' if hz < 100 else 'lm' if hz < 150 else 'mid' if hz < 200 else 'hi')
        return 'b_other'
    if t in ('rub', 'whoosh'): return 'rub'
    if t in ('partials', 'grit'): return t
    return t

def _basis():
    cen = np.sqrt(EDGES[:-1] * EDGES[1:])
    lg = np.log2(cen)
    def hump(c, w): return np.exp(-0.5 * ((lg - np.log2(c)) / w) ** 2)
    cand = [np.linspace(1.0, -1.0, 24), hump(300.0, 0.9), hump(2100.0, 0.8), hump(85.0, 0.65)]
    out = []
    for v in cand:
        v = v - v.mean()
        for u in out: v = v - (v @ u) * u
        out.append(v / np.linalg.norm(v))
    return np.array(out)

BASIS = _basis()
ROWS = np.array([[1, 1, 1, 1], [1, 1, -1, -1], [1, -1, 1, -1], [1, -1, -1, 1]], float) / 2.0
OFFSETS = []
for row in ROWS:
    off = RADIUS * (row @ BASIS)
    off = off - off.mean()
    OFFSETS.append(off * (RADIUS / np.linalg.norm(off)))
CANON = {}

def _bands_of(p, tag):
    pj = os.path.join(SHAPE_TMP, tag + '.json')
    ww = os.path.join(SHAPE_TMP, tag + '.wav')
    with open(pj, 'w') as f: json.dump(p, f, separators=(',', ':'))
    subprocess.run([BIN, 'render', pj, '-o', ww], check=True, capture_output=True)
    return bands_db(ww)

def add_shapers(p, seconds):
    p = copy.deepcopy(p)
    p['layers'].append({"at": 0.0, "gain": 0.003, "pan": 0.0,
                        "exciter": {"type": "thump", "hz": 44.5, "drop": 0.0, "tau": 0.6, "rise": 0.08, "vary_pitch": 0.0},
                        "dur": round(max(0.05, seconds - 0.02), 4)})
    p['layers'].append({"at": 0.0, "gain": 0.01, "pan": 0.0,
                        "exciter": {"type": "noise", "lo": 13200.0, "hi": 16000.0, "order": 4, "attack": 0.004, "tau": 0.02}})
    return p

def fit_and_write(base, k, p, iters=18):
    if os.environ.get('RAW'):
        write(f'{base}_v{k}', p); print(f'  {base}_v{k} raw sec {p["seconds"]:.2f}'); return
    p = add_shapers(p, p['seconds'])
    if base not in CANON:
        CANON[base] = _bands_of(json.load(open(os.path.join(PATCHES, base + '.json'))), base + '_canon')
    target = CANON[base] + OFFSETS[k - 1]
    keys = [group_of(l) for l in p['layers']]
    uk = sorted(set(keys)); idx = {key: i for i, key in enumerate(uk)}
    grp = [idx[key] for key in keys]; NG = len(uk)
    is_sh = [key in ('sub', 'air') for key in uk]
    def make(m):
        q = copy.deepcopy(p)
        for l, g in zip(q['layers'], grp):
            if isinstance(l['gain'], list):
                l['gain'] = [[t, round(v * m[g], 6)] for t, v in l['gain']]
            else:
                l['gain'] = round(l['gain'] * m[g], 6)
        return q
    w = [0.1 if is_sh[g] else 1.0 for g in range(NG)]
    def norm(mult):
        gm = math.exp(sum(w[g] * math.log(mult[g]) for g in range(NG)) / sum(w))
        return [m / gm for m in mult]
    mult = norm([1.0] * NG)
    tag = f'{base}_v{k}_s'
    d0 = _bands_of(make(mult), tag)
    def dist(d): return float(np.sqrt(np.mean((target - d) ** 2)))
    for it in range(iters):
        if dist(d0) < 0.06: break
        J = np.zeros((24, NG))
        for g in range(NG):
            tgt = mult.copy(); tgt[g] *= 1.08; tgt = norm(tgt)
            dg = _bands_of(make(tgt), tag)
            J[:, g] = (dg - d0) / math.log(tgt[g] / mult[g])
        res = target - d0; lam = 0.01; accepted = False
        for trial in range(8):
            A = J.T @ J + lam * np.eye(NG) + 1e-9 * np.eye(NG)
            du = np.linalg.solve(A, J.T @ res)
            du = np.clip(du, -1.2, 1.2); du -= np.mean(du)
            new = [float(np.clip(mult[g] * math.exp(float(du[g])),
                                 *((0.02, 20.0) if is_sh[g] else (0.25, 4.0)))) for g in range(NG)]
            new = norm(new)
            dn = _bands_of(make(new), tag)
            if dist(dn) < dist(d0):
                mult = new; d0 = dn; lam = max(lam * 0.4, 1e-5); accepted = True; break
            lam *= 5.0
        if not accepted: break
    out = make(mult)
    write(f'{base}_v{k}', out)
    print(f'  {base}_v{k} fit err {dist(d0):.2f} dB  sec {out["seconds"]:.2f}  groups ' + ' '.join(f'{uk[g]}:{mult[g]:.2f}' for g in range(NG)))

# ---------------------------------------------------------------------------
def make_wall_fall():
    V = [
      dict(seconds=3.15, times=[0.07, 0.48, 1.45, 2.55], hz=[92, 74, 104, 66], gains=[0.90, 0.72, 0.82, 0.62],
           pan=[-0.15, 0.20, -0.25, 0.28], w=1.36, b=0.82, p=1.00, c=1.08, dust=1.15),
      dict(seconds=3.38, times=[0.05, 0.22, 0.40, 2.10, 2.26, 2.68, 2.87], hz=[106, 94, 118, 86, 112, 78, 100],
           gains=[0.82, 0.92, 0.68, 1.0, 0.74, 0.62, 0.86], pan=[0.12, -0.2, 0.26, -0.08, 0.3, -0.3, 0.15],
           w=0.80, b=1.26, p=1.02, c=1.12, dust=1.2),
      dict(seconds=3.35, times=[0.22, 2.15, 2.95], hz=[100, 86, 74], gains=[0.92, 0.78, 0.64],
           pan=[-0.1, 0.22, -0.24], w=1.30, b=0.72, p=1.04, c=0.52, dust=1.50),
      dict(seconds=3.40, times=[0.08, 0.33, 0.82, 1.19, 2.28], late=4, hz=[104, 88, 76, 110, 82],
           gains=[0.86, 0.96, 0.72, 0.64, 0.90], pan=[0.14, -0.18, 0.26, -0.3, -0.08],
           w=0.72, b=0.76, p=0.96, c=1.45, dust=0.65),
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
            Ls.append(L(t, r(gg * 0.92 * (0.60 + 0.40 * w)), pan, strike(0.48, 2.8, 4.6), modes('plate', 'stone', hz, 0.9, 22, 1.45), dur=1.1))
            Ls.append(L(t, r(gg * 0.30 * w), pan, thump(r(hz * 0.86), 0.85, 0.09, 0.003), dur=0.8))
            Ls.append(L(t, r(gg * 0.86 * (0.55 + 0.45 * w)), pan, noise(r(220 * (0.85 + 0.15 * p)), r(1500 * b ** 0.4), 0.05, 0.0014, 2, 0.11, 0.16), dur=0.8))
            Ls.append(L(t, r(gg * 0.62 * b), pan + 0.1, noise(r(900 * (0.85 + 0.2 * b)), r(min(4200 * (0.8 + 0.2 * b), 8000)), 0.022, 0.0008, 2), dur=0.3))
            Ls.append(L(t + 0.006, r(gg * 0.42 * b), pan, grit(230, 0.008, 0.9, 0.10, 0.5), laws={"dirt": 0.22}, dur=0.7))
        Ls.append(L(0.18, r(0.95 * (0.55 + 0.45 * b)), 0.0, grit(300, 0.010, 0.9, 0.48, 0.5), laws={"dirt": 0.25}, dur=max(0.5, sec - 0.45)))
        Ls.append(L(0.45, r(0.68 * (0.55 + 0.45 * b)), 0.3, grit(230, 0.016, 1.0, 0.55, 0.45), laws={"dirt": 0.2}, dur=max(0.4, sec - 0.65)))
        nt = 5 + (ki % 3)
        for j in range(nt):
            tt = 0.20 + (sec - 0.55) * ((j + 0.37 + 0.13 * ki) / nt)
            g = (0.16 + 0.10 * ((j * 3 + ki) % 4) / 3.0) * (0.6 + 0.4 * b)
            pan = -0.3 + 0.6 * (((j * 5 + ki) % 7) / 6.0)
            Ls.append(L(r(tt), r(g), r(pan), noise(r(760 * (0.85 + 0.2 * b)), r(min(2900 * b ** 0.4, 7000)), 0.012, 0.0006, 2), dur=0.09))
            Ls.append(L(r(tt), r(g * 0.6), r(pan), thump(r((180 + 60 * g / 0.25) * p), 0.6, 0.016, 0.0014), dur=0.08))
        Ls.append(L(0.15, r(0.36 * d * (0.7 + 0.4 * w)), 0.0, noise(r(170 * p), r(900 * (0.8 + 0.2 * b)), max(0.3, sec * 0.2), 0.12, 1), dur=max(0.5, sec - 0.35)))
        Ls.append(L(0.3, r(0.34 * d * b), 0.12, noise(r(600 * (0.8 + 0.2 * b)), r(3000 * b ** 0.4), max(0.25, sec * 0.15), 0.10, 1), dur=max(0.4, sec - 0.6)))
        src = json.load(open(os.path.join(PATCHES, 'wall_fall.json')))
        out = {kk: copy.deepcopy(vv) for kk, vv in src.items() if kk != 'layers'}
        out['seed'] = 211 + 101 * k; out['seconds'] = sec; out['layers'] = Ls
        fit_and_write('wall_fall', k, out)

def make_wall_crack():
    V = [
      dict(seconds=1.00, p=0.99, w=1.20, b=0.84, c=0.90, ticks=[0.16, 0.29, 0.44], dust=1.0),
      dict(seconds=1.18, p=1.02, w=0.88, b=1.18, c=1.06, ticks=[0.14, 0.28, 0.42, 0.58, 0.74, 0.92], dust=1.1),
      dict(seconds=0.82, p=1.01, w=1.04, b=0.95, c=0.98, ticks=[0.15, 0.30], dust=0.8),
      dict(seconds=1.20, p=1.00, w=0.90, b=1.16, c=1.30, ticks=[0.18, 0.38, 0.60, 0.84], dust=0.7),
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
        fit_and_write('wall_crack', k, out)

def make_ram_hit():
    V = [
      dict(seconds=1.90, pw=1.00, pi=1.00, w=1.22, iron=1.42, spl=0.76, gro=0.90, th=1.15, lufs=-16.6),
      dict(seconds=1.96, pw=1.02, pi=0.98, w=0.80, iron=0.62, spl=1.42, gro=1.10, th=0.80),
      dict(seconds=1.80, pw=0.98, pi=1.01, w=1.28, iron=0.56, spl=0.70, gro=1.40, th=1.28),
      dict(seconds=1.94, pw=1.01, pi=0.99, w=0.78, iron=1.45, spl=1.38, gro=0.68, th=0.78, lufs=-16.35),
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
        if spl > 1.05:
            Ls.append(L(0.03, r(0.42 * (spl - 0.75)), 0.1, noise(780, r(3200 * spl ** 0.4), 0.008, 0.0005, 2), dur=0.22))
            Ls.append(L(0.09, r(0.26 * (spl - 0.75)), -0.1, noise(1000, 2800, 0.005, 0.0004, 2), dur=0.14))
        if iron > 1.05:
            Ls.append(L(0.01, r(0.55 * (iron - 0.75)), 0.12, partials([(r(2140 * pi), .7, .03), (r(2860 * pi), .5, .02), (r(3650 * pi), .35, .014)]), dur=0.3))
            Ls.append(L(0.06, r(0.4 * (iron - 0.75)), 0.1, noise(1200, 5200, 0.03, 0.003, 2, gate_hz=47, gate=0.5), dur=0.4))
        if iron > 1.2:
            Ls.append(L(0.0, r(0.34 * (iron - 0.9)), 0.08, noise(1100, 5200, 0.006, 0.0004, 2), dur=0.12))
        src = json.load(open(os.path.join(PATCHES, 'ram_hit.json')))
        out = {kk: copy.deepcopy(vv) for kk, vv in src.items() if kk != 'layers'}
        out['seed'] = 227 + 101 * k; out['seconds'] = sec; out['layers'] = Ls
        if 'lufs' in s: out['lufs'] = s['lufs']
        fit_and_write('ram_hit', k, out)

def make_ladder_set():
    V = [
      dict(seconds=1.02, p=1.00, w=1.24, b=0.82, sc=0.75, bounces=[(0.13, 0.56, 280)], settle=0.70),
      dict(seconds=1.50, p=0.99, w=0.80, b=1.28, sc=1.15, bounces=[(0.14, 0.50, 270), (0.25, 0.38, 278), (0.37, 0.26, 284), (0.50, 0.16, 290)], settle=0.96),
      dict(seconds=1.32, p=1.01, w=1.16, b=1.18, sc=0.65, bounces=[(0.19, 0.44, 282), (0.36, 0.30, 288), (0.52, 0.18, 294)], settle=0.84),
      dict(seconds=1.08, p=1.05, w=0.50, b=0.55, sc=2.20, bounces=[(0.13, 0.52, 282), (0.24, 0.32, 290)], settle=0.68),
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
        t_sc = min(0.26, s['bounces'][-1][0] + 0.02)
        Ls.append(L(r(t_sc), r(0.42 * sc), -0.06, rub(0.52, r(560 * p), r(250 * p), slip=88, slip_depth=0.62, q=0.3, attack=0.035), dur=min(sec * 0.85, 1.0)))
        Ls.append(L(r(t_sc + 0.02), r(0.36 * sc * b), -0.04, grit(150, 0.006, 0.85, 0.2, 0.5), laws={"dirt": 0.2}, dur=min(sec * 0.7, 0.85)))
        Ls.append(L(s['settle'], r(0.24 * (0.6 + 0.5 * w)), 0.04, thump(r(112 * p), 0.6, 0.05, 0.003), dur=min(0.3, sec - s['settle'] + 0.1)))
        Ls.append(L(s['settle'], r(0.24 * (0.7 + 0.3 * b)), 0.04, noise(r(380 * p), r(1800 * b ** 0.4), 0.03, 0.002, 2), dur=min(0.25, sec - s['settle'] + 0.05)))
        src = json.load(open(os.path.join(PATCHES, 'ladder_set.json')))
        out = {kk: copy.deepcopy(vv) for kk, vv in src.items() if kk != 'layers'}
        out['seed'] = 229 + 101 * k; out['seconds'] = sec; out['layers'] = Ls
        fit_and_write('ladder_set', k, out)

def make_ladder_fall():
    V = [
        dict(seconds=1.26, p=1.00, w=1.32, b=0.77, sc=0.66,
             land=[(0.09, 1.0, 176, 0.0, 0.36), (0.28, 0.72, 196, 0.16, 0.26)],
             clack=[(0.18, 0.52, 288, 0.12), (0.44, 0.40, 250, -0.16)]),
        dict(seconds=1.82, p=0.99, w=0.68, b=1.38, sc=1.22,
             land=[(0.14, 0.92, 166, 0.0, 0.32), (0.36, 1.0, 174, -0.16, 0.40), (0.60, 0.78, 182, 0.16, 0.30), (0.86, 0.54, 190, -0.12, 0.0)],
             clack=[(0.25, 0.54, 260, 0.12), (0.47, 0.50, 276, -0.2), (0.72, 0.46, 290, 0.18), (0.98, 0.40, 270, -0.1), (1.16, 0.32, 300, 0.08)]),
        dict(seconds=1.62, p=1.01, w=1.28, b=1.26, sc=0.52,
             land=[(0.11, 1.0, 170, 0.0, 0.34), (0.34, 0.78, 184, 0.14, 0.28), (0.62, 0.58, 192, -0.18, 0.0)],
             clack=[(0.22, 0.56, 292, 0.16), (0.48, 0.52, 274, -0.14), (0.86, 0.40, 286, -0.12)]),
        dict(seconds=1.22, p=0.99, w=0.66, b=0.75, sc=1.55,
             land=[(0.13, 0.90, 162, 0.0, 0.34), (0.38, 1.0, 174, -0.14, 0.32), (0.60, 0.56, 182, 0.16, 0.0)],
             clack=[(0.26, 0.52, 256, 0.1), (0.50, 0.46, 272, -0.18), (0.78, 0.38, 248, 0.14)]),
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
        fit_and_write('ladder_fall', k, out)

def make_tower_bridge():
    V = [
      dict(seconds=1.28, ts=0.28, p=1.00, w=1.26, b=0.80, ch=0.75, sl=1.10,
           links=[(0.05, 0.42), (0.11, 0.34), (0.17, 0.28)]),
      dict(seconds=1.72, ts=0.50, p=0.99, w=0.88, b=1.26, ch=1.20, sl=0.90,
           links=[(0.05, 0.38), (0.11, 0.34), (0.18, 0.30), (0.26, 0.28), (0.34, 0.24), (0.42, 0.20)]),
      dict(seconds=1.55, ts=0.42, p=1.01, w=1.28, b=1.24, ch=1.42, sl=0.86,
           links=[(0.06, 0.42), (0.13, 0.34), (0.21, 0.30), (0.30, 0.24), (0.36, 0.20)]),
      dict(seconds=1.20, ts=0.24, p=0.99, w=0.86, b=0.84, ch=1.35, sl=1.05,
           links=[(0.04, 0.40), (0.10, 0.32), (0.17, 0.26)]),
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
        fit_and_write('tower_bridge', k, out)

if __name__ == '__main__':
    which = sys.argv[1:] or ['wall_fall', 'wall_crack', 'ram_hit', 'ladder_set', 'ladder_fall', 'tower_bridge']
    fns = dict(wall_fall=make_wall_fall, wall_crack=make_wall_crack, ram_hit=make_ram_hit,
               ladder_set=make_ladder_set, ladder_fall=make_ladder_fall, tower_bridge=make_tower_bridge)
    for w in which:
        fns[w](); print(w, 'variants written')
