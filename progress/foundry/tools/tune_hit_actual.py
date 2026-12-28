#!/usr/bin/env python3
"""Choose 8 variation points per hit by evaluating candidate layouts with the real renderer."""
import os, sys, json, copy, subprocess
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, 'compose')); sys.path.insert(0, os.path.join(ROOT, 'progress/foundry/tools'))
from song import load, R
import gen_hit_variants as gv
import tune_hit_presets as tp
BIN = '/private/var/folders/dd/dycw8nxd101dlvgrrt9ppwz40000gn/T/opencode/fw/foundry_cli_bin'
TMP = os.path.join(ROOT, 'progress/foundry/tmp/hitopt'); os.makedirs(TMP, exist_ok=True)
OUT = os.path.join(ROOT, 'progress/foundry/tmp/hit_presets.json')

def measure(name, fn, src, P):
    V = []; sset = set()
    for i in range(len(P)):
        p = copy.deepcopy(src)
        if i > 0:
            fn(p, *[float(x) for x in P[i]], np.zeros(8))
        path = os.path.join(TMP, f'{name}_{i}.json'); wav = os.path.join(TMP, f'{name}_{i}.wav')
        json.dump(p, open(path, 'w'), separators=(',', ':'))
        r = subprocess.run([BIN, 'render', path, '-o', wav, '--stats'], capture_output=True, text=True)
        V.append(tp.bands24(wav))
        for line in r.stderr.splitlines():
            if line.startswith('{'):
                d = json.loads(line); sset.update(d.get('violations', []))
    V = np.array(V); k = len(P); D = np.zeros((k, k))
    for i in range(k):
        for j in range(i + 1, k):
            D[i, j] = D[j, i] = float(np.mean(np.abs(V[i] - V[j])))
    return D, len(sset)

def closs(d, nv):
    return float(np.sum(np.maximum(0, 2.25 - d) ** 2 + np.maximum(0, d - 4.55) ** 2) + 0.1 * np.sum((d - 3.3) ** 2) + 4.0 * nv)

def main():
    names = sys.argv[1:] or ['sword_clash', 'sword_flesh', 'arrow_hit', 'arrow_flesh', 'build_place_small']
    allpts = json.load(open(OUT)) if os.path.exists(OUT) else {}
    for name in names:
        fn = getattr(gv, name)
        src = json.load(open(os.path.join(ROOT, 'sinew/foundry/patches', name + '.json')))
        v0, D = tp.responses(name, fn)
        best = None
        # include current points as candidate
        cands = []
        if name in allpts: cands.append(np.array(allpts[name], float))
        for trial in range(16):
            tp_rng_state = np.random.default_rng(100 + trial)
            # re-run optimize with different seed by patching its rng
            Q, pred = tp.optimize(v0, D)
            # perturb layout slightly for diversity
            if trial > 0:
                Q = np.clip(Q + tp_rng_state.normal(0, 0.22, Q.shape), -1, 1); Q[0] = 0.0
            cands.append(Q)
        for ci, Q in enumerate(cands):
            M, nv = measure(name, fn, src, Q); d = M[np.triu_indices(len(Q), 1)]
            l = closs(d, nv)
            if best is None or l < best[0]:
                best = (l, Q.copy(), d, nv)
            if d.min() >= 2.2 and d.max() <= 4.7 and nv == 0:
                break
        l, Q, d, nv = best
        allpts[name] = Q.tolist()
        json.dump(allpts, open(OUT, 'w'), indent=1)
        print(f'{name:18} best min {d.min():.2f} max {d.max():.2f} med {np.median(d):.2f} viol {nv}  pts {np.round(Q,2).tolist()}')
if __name__ == '__main__': main()
