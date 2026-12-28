#!/usr/bin/env python3
"""Design 8 variation points per hit in an approximately linear band-response space so every pair among
canonical + 8 sits around 2..5 dB."""
import os, sys, json, copy, subprocess, itertools
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, 'compose')); sys.path.insert(0, os.path.join(ROOT, 'progress/foundry/tools'))
from song import load, R
import gen_hit_variants as gv
BIN = '/private/var/folders/dd/dycw8nxd101dlvgrrt9ppwz40000gn/T/opencode/fw/foundry_cli_bin'
TMP = os.path.join(ROOT, 'progress/foundry/tmp/hittune'); os.makedirs(TMP, exist_ok=True)
EDGES = np.geomspace(40.0, 16000.0, 25)
def bands24(path):
    y = load(path); m = y.mean(1)[:int(0.3 * R)]; nf = 32768
    f = np.abs(np.fft.rfft(m * np.hanning(len(m)), nf)) ** 2; hz = np.fft.rfftfreq(nf, 1 / R)
    b = np.array([f[(hz >= EDGES[i]) & (hz < EDGES[i + 1])].sum() for i in range(24)])
    return 10 * np.log10(b / b.sum() + 1e-15)
def render(p, tag):
    path = os.path.join(TMP, tag + '.json'); wav = os.path.join(TMP, tag + '.wav')
    json.dump(p, open(path, 'w'), separators=(',', ':'))
    subprocess.run([BIN, 'render', path, '-o', wav], check=True, capture_output=True)
    return bands24(wav)
def responses(name, fn):
    src = json.load(open(os.path.join(ROOT, 'sinew/foundry/patches', name + '.json')))
    v0 = render(src, name + '_0')
    cols = []
    for dim in range(3):
        vs = []
        for sign in (+1, -1):
            p = copy.deepcopy(src)
            ab = [0.0, 0.0, 0.0]; ab[dim] = sign
            fn(p, ab[0], ab[1], ab[2], np.zeros(8))
            vs.append(render(p, f'{name}_{dim}_{sign}'))
        cols.append((vs[0] - vs[1]) / 2.0)
    return v0, np.array(cols).T  # 24 x 3

def optimize(v0, D, n=8):
    rng = np.random.default_rng(42)
    iu = np.triu_indices(n + 1, 1)
    def dist(P):
        X = P @ D.T
        allp = np.abs(X[:, None, :] - X[None, :, :]).mean(2)
        return allp[iu]
    def loss(P):
        d = dist(P)
        pen = np.sum(np.maximum(0, 2.3 - d) ** 2 + np.maximum(0, d - 4.5) ** 2) + 0.02 * np.sum((d - 3.25) ** 2)
        return float(pen), d
    best = None
    for trial in range(50):
        if trial == 0:
            Q = np.array([[0.0, 0.0, 0.0]] + [[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)] +
                         [[0, 0, 0], [0, 0, 0]], float)[:n + 1]
        else:
            Q = rng.uniform(-1.0, 1.0, (n + 1, 3)); Q[0] = 0.0
        l, _ = loss(Q); step = 0.4
        for it in range(300):
            improved = False
            for i in range(1, n + 1):
                for c in range(3):
                    for sgn in (+1, -1):
                        R = Q.copy(); R[i, c] = float(np.clip(R[i, c] + sgn * step, -1.0, 1.0))
                        lr, _ = loss(R)
                        if lr < l - 1e-9: Q = R; l = lr; improved = True
            if not improved: step *= 0.6
            if step < 0.002: break
        if best is None or l < best[0]: best = (l, Q.copy())
    l, Q = best
    _, d = loss(Q)
    return Q, d

if __name__ == '__main__':
    names = sys.argv[1:] or ['sword_clash', 'sword_flesh', 'arrow_hit', 'arrow_flesh', 'build_place_small']
    out = {}
    for name in names:
        fn = getattr(gv, name)
        v0, D = responses(name, fn)
        print(name, 'sensitivity per unit dim (mean dB):', np.round(np.mean(np.abs(D), 0), 2))
        Q, d = optimize(v0, D)
        print('  pairs min %.2f max %.2f median %.2f' % (d.min(), d.max(), np.median(d)))
        print('  points:', [[round(float(x), 3) for x in row] for row in Q])
        out[name] = Q.tolist()
    json.dump(out, open(os.path.join(ROOT, 'progress/foundry/tmp/hit_presets.json'), 'w'), indent=1)
