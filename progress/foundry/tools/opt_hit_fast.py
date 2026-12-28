#!/usr/bin/env python3
"""Direct hill-climb of the hit variation points against real renders (one variant render per proposal)."""
import os, sys, json, copy, subprocess
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, 'compose')); sys.path.insert(0, os.path.join(ROOT, 'progress/foundry/tools'))
from song import load, R
import gen_hit_variants as gv
BIN = '/private/var/folders/dd/dycw8nxd101dlvgrrt9ppwz40000gn/T/opencode/fw/foundry_cli_bin'
TMP = os.path.join(ROOT, 'progress/foundry/tmp/hitfast'); os.makedirs(TMP, exist_ok=True)
PRESET = os.path.join(ROOT, 'progress/foundry/tmp/hit_presets.json')
EDGES = np.geomspace(40.0, 16000.0, 25)

def bands_of(wav):
    y = load(wav); m = y.mean(1)[:int(0.3 * R)]; nf = 32768
    f = np.abs(np.fft.rfft(m * np.hanning(len(m)), nf)) ** 2; hz = np.fft.rfftfreq(nf, 1 / R)
    b = np.array([f[(hz >= EDGES[i]) & (hz < EDGES[i + 1])].sum() for i in range(24)])
    return 10 * np.log10(b / b.sum() + 1e-15)

def render_vec(name, fn, src, idx, abc, seed_j):
    p = copy.deepcopy(src)
    if abc is not None:
        fn(p, *[float(x) for x in abc], np.zeros(8))
    path = os.path.join(TMP, f'{name}_{idx}.json'); wav = os.path.join(TMP, f'{name}_{idx}.wav')
    json.dump(p, open(path, 'w'), separators=(',', ':'))
    subprocess.run([BIN, 'render', path, '-o', wav], check=True, capture_output=True)
    return bands_of(wav)

def pair_d(M):
    n = len(M); ds = []
    for i in range(n):
        for j in range(i + 1, n): ds.append(float(np.mean(np.abs(M[i] - M[j]))))
    return np.array(ds)

def loss(d):
    return float(np.sum(3.0 * np.maximum(0, 2.12 - d) ** 2 + 3.0 * np.maximum(0, d - 4.82) ** 2) + 0.015 * np.sum((d - 3.3) ** 2))

def main():
    names = sys.argv[1:] or ['sword_clash', 'sword_flesh', 'arrow_hit', 'arrow_flesh', 'build_place_small']
    allpts = json.load(open(PRESET))
    for name in names:
        fn = getattr(gv, name); src = json.load(open(os.path.join(ROOT, 'sinew/foundry/patches', name + '.json')))
        P = np.array(allpts[name], float)
        rng = np.random.default_rng(900 + len(name))
        V = [None] * 9
        V[0] = render_vec(name, fn, src, 0, None, None)
        for i in range(1, 9): V[i] = render_vec(name, fn, src, i, P[i], None)
        d = pair_d(V); cur = loss(d)
        best = (cur, P.copy(), d.copy())
        for it in range(int(sys.argv[0] == '')):
            pass
        for it in range(int(os.environ.get('HIT_ITERS', '220'))):
            i = int(rng.integers(1, 9))
            scale = 0.36 * (1.0 - it / (int(os.environ.get('HIT_ITERS', '220')) + 40.0)) + 0.05
            if rng.random() < 0.25:
                Q = P[i] * rng.uniform(0.75, 1.25)
            else:
                Q = P[i] + rng.normal(0, scale, 3)
            Q = np.clip(Q, -float(os.environ.get('HIT_BOUND','1.0')), float(os.environ.get('HIT_BOUND','1.0')))
            v = render_vec(name, fn, src, i, Q, None)
            old = V[i]; V[i] = v
            dd = pair_d(V); l = loss(dd)
            if l < cur - 1e-6:
                P[i] = Q; cur = l
                if cur < best[0]: best = (cur, P.copy(), dd.copy())
            else:
                V[i] = old
        cur, P, d = best
        allpts[name] = P.tolist(); json.dump(allpts, open(PRESET, 'w'), indent=1)
        print(f'{name:18} min {d.min():.2f} p25 {np.percentile(d,25):.2f} med {np.median(d):.2f} max {d.max():.2f}  <2:{(d<2).sum()} >5:{(d>5).sum()}', flush=True)
if __name__ == '__main__': main()
