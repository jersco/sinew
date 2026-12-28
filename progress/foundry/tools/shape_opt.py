#!/usr/bin/env python3
"""Steer the 24-band spectra of a canonical + 4 variant patch family so that every pair sits in a
comfortable 2..5 dB window (tetrahedral target: canonical-variant ~2.45 dB, variant-variant ~3.45 dB).
Each layer belongs to a spectral group by type/band; the group gains are optimized with
Levenberg-Marquardt on the rendered band spectra (approximate Jacobians refreshed per outer step)."""
import os, sys, json, copy, math, subprocess, itertools
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sound_metrics import bands_db, EDGES
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
BIN = os.path.join(ROOT, 'foundry_cli')
TMP = os.path.join(ROOT, 'progress', 'foundry', 'tmp', 'shapeopt')
os.makedirs(TMP, exist_ok=True)

def key_of(l):
    e = l['exciter']; b = l.get('body'); t = e['type']
    if t == 'noise':
        hi = e.get('hi', 0); lo = e.get('lo', 0)
        if hi <= 70: return 'sub'
        if lo >= 8000: return 'air'
        if hi <= 800: return 'n_lo'
        if hi <= 1700: return 'n_ml'
        if hi <= 3000: return 'n_m'
        if hi <= 4500: return 'n_mh'
        return 'n_hi'
    if t == 'thump': return 'th_hi' if e.get('hz', 100) > 105 else 'th_lo'
    if t == 'strike':
        if b and b.get('type') in ('modes', 'plate', 'crack'):
            hz = b.get('hz', 120)
            return 'b_' + ('lo' if hz < 100 else 'lm' if hz < 150 else 'mid' if hz < 200 else 'hi')
        return 'b_other'
    if t in ('rub', 'whoosh'): return 'rub'
    if t in ('partials', 'grit', 'flow', 'bubbles', 'pops', 'throat', 'chatter'): return t
    return t

def render_bytes(p, tag):
    pj = os.path.join(TMP, tag + '.json'); ww = os.path.join(TMP, tag + '.wav')
    with open(pj, 'w') as f: json.dump(p, f, separators=(',', ':'))
    subprocess.run([BIN, 'render', pj, '-o', ww], check=True, capture_output=True)
    return ww

def bands_of_patch(p, tag):
    return bands_db(render_bytes(p, tag))

def add_shapers(p, sub_gain=0.01, air_gain=0.004):
    p = copy.deepcopy(p)
    sec = p['seconds']
    p['layers'].append({"at": 0.0, "gain": sub_gain, "pan": 0.0,
                        "exciter": {"type": "noise", "lo": 34.0, "hi": 62.0, "order": 2, "attack": max(0.05, min(0.25, sec * 0.2)), "tau": 0.0},
                        "dur": round(max(0.05, sec - 0.12), 4)})
    p['layers'].append({"at": 0.0, "gain": air_gain, "pan": 0.0,
                        "exciter": {"type": "noise", "lo": 8500.0, "hi": 16000.0, "order": 2, "attack": 0.004, "tau": 0.025}})
    return p

def optimize(canon_patch, variants, target_c=2.45, target_v=3.45, iters=12, tag='o', verbose=True, bounds=(0.15, 6.0)):
    """variants: list of patch dicts (4). Returns (optimized patches, band vectors, pair matrix)."""
    canon_bands = bands_of_patch(canon_patch, tag + '_canon')
    vs = []
    for v in variants:
        v = copy.deepcopy(v)
        keys = [key_of(l) for l in v['layers']]
        uk = sorted(set(keys))
        idx = {k: i for i, k in enumerate(uk)}
        grp = [idx[k] for k in keys]
        vs.append(dict(p=v, keys=uk, grp=grp, ng=len(uk), mult=np.ones(len(uk))))
    def make(vs_i):
        v = vs_i['p']; q = copy.deepcopy(v)
        for l, g in zip(q['layers'], vs_i['grp']):
            if isinstance(l['gain'], list):
                l['gain'] = [[t, round(val * vs_i['mult'][g], 6)] for t, val in l['gain']]
            else:
                l['gain'] = round(l['gain'] * vs_i['mult'][g], 6)
        return q
    def eval_all(vs, d_only=False):
        ds = []
        for i, v in enumerate(vs):
            ds.append(bands_of_patch(make(v), f'{tag}_v{i}'))
        return ds
    ds = eval_all(vs)
    def residuals(ds):
        r = []
        for k in range(len(vs)):
            dist = float(np.sqrt(np.mean((ds[k] - canon_bands) ** 2)))
            r.append(dist - target_c)
        for k in range(len(vs)):
            for j in range(k + 1, len(vs)):
                dist = float(np.sqrt(np.mean((ds[k] - ds[j]) ** 2)))
                r.append(dist - target_v)
        return np.array(r)
    r = residuals(ds)
    E = float(np.sum(r * r))
    if verbose: print(f'  [{tag}] start max abs res {np.max(np.abs(r)):.2f} E {E:.2f}')
    lam = 0.05
    for outer in range(iters):
        if np.max(np.abs(r)) < 0.15 and E < 0.15: break
        # Jacobian of bands wrt each variant's multipliers (forward difference 1.04)
        Jb = []
        for i, v in enumerate(vs):
            ng = v['ng']; Ji = np.zeros((24, ng))
            base = v['mult'].copy()
            for g in range(ng):
                m2 = base.copy(); m2[g] *= 1.04
                saved = v['mult']; v['mult'] = m2
                dg = bands_of_patch(make(v), f'{tag}_v{i}')
                v['mult'] = saved
                Ji[:, g] = (dg - ds[i]) / math.log(1.04)
            Jb.append(Ji)
        # Jacobian of residuals
        npar = [v['ng'] for v in vs]
        offs = np.cumsum([0] + npar)
        m = len(r); ntot = int(offs[-1])
        Jr = np.zeros((m, ntot))
        for k in range(len(vs)):
            for g in range(npar[k]):
                # d variant k wrt its g
                dk = Jb[k][:, g]
                # residual canonical-k: d dist / d d_k = (d_k - canon)/(24*dist)
                dist = float(np.sqrt(np.mean((ds[k] - canon_bands) ** 2))) + 1e-9
                Jr[k, offs[k] + g] = float(np.dot((ds[k] - canon_bands) / (24 * dist), dk))
                # residual pair (k,j) indices
                row = len(vs) + (k * (2 * len(vs) - k - 1) // 2) + 0  # compute carefully below
                for j in range(len(vs)):
                    if j == k: continue
                    a, b = min(k, j), max(k, j)
                    row = len(vs) + a * (2 * len(vs) - a - 1) // 2 + (b - a - 1)
                    dist2 = float(np.sqrt(np.mean((ds[a] - ds[b]) ** 2))) + 1e-9
                    sign = 1.0 if k == a else -1.0
                    Jr[row, offs[k] + g] += sign * float(np.dot((ds[a] - ds[b]) / (24 * dist2), dk))
        accepted = False
        for trial in range(8):
            A = Jr.T @ Jr + lam * np.eye(ntot)
            step = -np.linalg.solve(A, Jr.T @ r)
            # trust region
            mx = np.max(np.abs(step))
            if mx > 1.0: step *= 1.0 / mx
            # apply
            old = [v['mult'].copy() for v in vs]
            for i, v in enumerate(vs):
                s = step[offs[i]:offs[i + 1]]
                nm = np.clip(v['mult'] * np.exp(s), bounds[0], bounds[1])
                nm = nm / np.exp(np.mean(np.log(nm)))
                v['mult'] = nm
            nds = eval_all(vs)
            nr = residuals(nds)
            nE = float(np.sum(nr * nr))
            if nE < E - 1e-6:
                ds = nds; r = nr; E = nE; lam = max(lam * 0.4, 1e-4); accepted = True
                break
            for i, v in enumerate(vs):
                v['mult'] = old[i]
            lam = min(lam * 4.0, 200.0)
        if verbose:
            print(f'  [{tag}] outer {outer} E {E:.3f} max res {np.max(np.abs(r)):.2f} lam {lam:.3g} ok {accepted}')
        if not accepted: break
    # final patches
    outs = [make(v) for v in vs]
    M = np.zeros((len(vs) + 1, len(vs) + 1))
    allb = [canon_bands] + ds
    for i in range(len(vs) + 1):
        for j in range(i + 1, len(vs) + 1):
            M[i, j] = M[j, i] = float(np.sqrt(np.mean((allb[i] - allb[j]) ** 2)))
    if verbose:
        print(f'  [{tag}] final bands dist matrix:')
        for i in range(len(vs) + 1):
            print('     ' + ' '.join(f'{M[i,j]:4.1f}' for j in range(len(vs) + 1)))
    return outs, allb, M
