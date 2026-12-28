#!/usr/bin/env python3
import os, sys, json, copy, random
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_gore as G, check_gore as C
from sound_metrics import bands_db, ROOT
CFGP = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gore_cfg.json')
TMP = os.path.join(ROOT, 'progress/foundry/tmp/gore')
BIN = os.path.join(ROOT, 'foundry_cli')
import subprocess
KNOBS = {
    'f_mul': (0.72, 1.12), 'hit_mul': (0.55, 1.9), 'thump_mul': (0.45, 1.7), 'lo_noise_mul': (0.25, 2.2),
    'mid_noise_mul': (0.25, 2.8), 'mud_mul': (0.35, 2.8), 'cloth_mul': (0.15, 2.8), 'mail_mul': (0.15, 2.8),
    'dirt': (0.12, 1.7), 'clean': (0.08, 0.75), 'sq_bright': (0.1, 1.3), 'sq_lo_add': (-90.0, 140.0),
    'sq_hi_add': (-170.0, 450.0), 'cwet_mul': (0.0, 2.2), 'cwet_bright': (0.1, 1.6), 'cwet_lo_add': (-90.0, 170.0),
    'cwet_hi_add': (-170.0, 450.0), 'cspray_mul': (0.0, 2.2), 'room': (0.04, 0.3), 'decay': (0.3, 1.0),
    'seconds': (1.0, 1.42),
}
def render_patch(p, tag):
    pj = os.path.join(TMP, tag + '.json'); ww = os.path.join(TMP, tag + '.wav')
    with open(pj, 'w') as f: json.dump(p, f, separators=(',', ':'))
    subprocess.run([BIN, 'render', pj, '-o', ww], check=True, capture_output=True)
    return ww
def ev(p, tag, kind, other_bds):
    w = render_patch(p, tag)
    bands, al, pk = C.shape(w)
    tb, te = C.sketch_mean('fall', kind)
    mx = max(abs(bands[z][i] - tb[z][i]) for z in range(3) for i in range(6))
    L = min(len(al), len(te)); me = float(np.mean(np.abs(al[:L] - te[:L])))
    bd = bands_db(w)
    ds = [float(np.sqrt(np.mean((bd - o) ** 2))) for o in other_bds]
    obj = 0.0
    obj += max(0, mx - 9.5) ** 2 * 1.5 + max(0, me - 3.0) ** 2 * 8 + 0.015 * mx + 0.12 * me
    for d in ds:
        obj += max(0, 2.3 - d) ** 2 * 10 + max(0, d - 5.55) ** 2 * 14
    return obj, mx, me, ds, bd
def main():
    cfg = json.load(open(CFGP))
    kinds = {'canon': 'C', 'v1': 'A', 'v2': 'B', 'v3': 'B', 'v4': 'C'}
    seeds = {'canon': 79, 'v1': 201, 'v2': 202, 'v3': 203, 'v4': 204}
    # canonical fixed bands
    fixed = {}
    for slot in ('canon',):
        r2 = np.random.default_rng([seeds[slot], 13, 4])
        p = G.make_fall('body_fall', 'C', r2, seeds[slot], slot, cfg['fall_'+slot])
        w = render_patch(p, 'rf_' + slot); fixed[slot] = bands_db(w)
    slots = sys.argv[1:] or ['v1', 'v2', 'v3', 'v4']
    for slot in slots:
        kind = kinds[slot]
        cur = dict(cfg['fall_' + slot])
        rng = random.Random(1234 + hash(slot) % 99)
        def mk(c):
            r2 = np.random.default_rng([seeds[slot], 13, 4])
            return G.make_fall('body_fall', kind, r2, seeds[slot], slot, c)
        others = [fixed[k] for k in fixed if k != slot]
        best = ev(mk(cur), 'rf_' + slot, kind, others); best_cfg = dict(cur)
        print('start', slot, round(best[0], 2), 'maxband', round(best[1]), 'env', round(best[2], 2), 'dist', [round(x, 1) for x in best[3]], flush=True)
        for it in range(6):
            improved = False
            for k in rng.sample(list(KNOBS.keys()), len(KNOBS)):
                lo, hi = KNOBS[k]
                for sgn in (1, -1):
                    cand = dict(best_cfg)
                    if k in ('dirt','clean','room','decay','f_mul','hit_mul','thump_mul','lo_noise_mul','mid_noise_mul','mud_mul','cloth_mul','mail_mul','sq_bright','cwet_mul','cwet_bright','cspray_mul'):
                        v = best_cfg[k] * (1 + sgn * 0.20 / (1 + 0.35 * it) * rng.uniform(0.6, 1.4))
                    else:
                        v = best_cfg[k] + sgn * (hi - lo) * 0.14 / (1 + 0.35 * it) * rng.uniform(0.6, 1.4)
                    v = float(np.clip(v, lo, hi)); cand[k] = v
                    e = ev(mk(cand), 'rf_' + slot, kind, others)
                    if e[0] < best[0] - 1e-4:
                        best = e; best_cfg = cand; improved = True
                        print(' ', slot, k, '->', round(v, 3), 'obj', round(best[0], 2), 'maxband', round(best[1]), 'env', round(best[2], 2), 'dist', [round(x, 1) for x in best[3]], flush=True)
                        break
        cfg['fall_' + slot] = best_cfg
        fixed[slot] = best[3] if False else ev(mk(best_cfg), 'rf_' + slot, kind, others)[4]
        json.dump(cfg, open(CFGP, 'w'), indent=1)
        print('== refined', slot, 'maxband', round(best[1]), 'env', round(best[2], 2), 'dist', [round(x, 1) for x in best[3]], flush=True)
if __name__ == '__main__':
    main()
