#!/usr/bin/env python3
"""Pick later block times (after 0.6 s, so the first-0.6 s band spectra stay fixed) for wall_fall
variants 1..4 so every pair of 100 ms level curves (dB, floor -60) is well under 0.85 correlated."""
import os, sys, json, copy, random, subprocess
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sound_metrics import curve_corr, level_curve
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
BIN = os.path.join(ROOT, 'foundry_cli')
P = os.path.join(ROOT, 'sinew', 'foundry', 'patches')
TMP = os.path.join(ROOT, 'progress', 'foundry', 'tmp', 'sv', 'ws'); os.makedirs(TMP, exist_ok=True)

def block_starts(p):
    out = []
    for i, l in enumerate(p['layers']):
        if i >= 4 and l['exciter']['type'] == 'strike' and l.get('body', {}).get('shape') == 'plate' and l.get('body', {}).get('material') == 'stone' and l['gain'] < 0.95:
            out.append(i)
    return out

def render(p, tag):
    pj = os.path.join(TMP, tag + '.json'); ww = os.path.join(TMP, tag + '.wav')
    with open(pj, 'w') as f: json.dump(p, f, separators=(',', ':'))
    subprocess.run([BIN, 'render', pj, '-o', ww], check=True, capture_output=True)
    return ww

def main():
    canon = json.load(open(os.path.join(P, 'wall_fall.json')))
    cw = render(canon, 'canon')
    rng = random.Random(4242)
    fixed = [cw]
    for k in (1, 2, 3, 4):
        p = json.load(open(os.path.join(P, f'wall_fall_v{k}.json')))
        bs = block_starts(p)
        times = [p['layers'][b]['at'] for b in bs]
        early = [t for t in times if t < 0.62]
        late = [t for t in times if t >= 0.62]
        sec = p['seconds']
        best = None
        N = 120
        for trial in range(N):
            if k == 1:
                cand = [rng.uniform(0.70, 1.55)]
            elif k == 2:
                cand = sorted(rng.uniform(0.68, 2.95) for _ in range(4))
                cand = [cand[0]] + [cand[i] + 0.08 * i for i in range(1, 4)]
            elif k == 3:
                cand = sorted([rng.uniform(0.72, 1.55), rng.uniform(0.72, 1.55)])
            else:
                a = sorted(rng.uniform(0.70, 1.60) for _ in range(2))
                last = rng.uniform(2.10, min(2.95, sec - 0.42))
                cand = a + [last]
            # min gap clamp
            cand = sorted(cand)
            ok = all((cand[i + 1] - cand[i]) > 0.12 for i in range(len(cand) - 1))
            if not ok: continue
            q = copy.deepcopy(p)
            newtimes = early + cand
            for b, t in zip(bs, newtimes):
                for j in range(b, b + 5):
                    q['layers'][j]['at'] = round(t, 4)
            w = render(q, f'v{k}_{trial}')
            cs = [max(curve_corr(w, f, True), curve_corr(w, f, False)) for f in fixed]
            score = max(cs)
            if best is None or score < best[0]:
                best = (score, cand, newtimes, w)
                print(f'v{k} trial {trial}: best max corr {score:.2f} (pad/min) times {[round(x,2) for x in newtimes]}', flush=True)
        # save best into patch file
        q = copy.deepcopy(p)
        bs = block_starts(p)
        for b, t in zip(bs, best[2]):
            for j in range(b, b + 5):
                q['layers'][j]['at'] = round(t, 4)
        with open(os.path.join(P, f'wall_fall_v{k}.json'), 'w') as f:
            json.dump(q, f, separators=(',', ':')); f.write('\n')
        fixed.append(best[3])
        print(f'== v{k} chosen {[round(x,2) for x in best[2]]} maxcorr {best[0]:.2f}', flush=True)
if __name__ == '__main__':
    main()
