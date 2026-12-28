#!/usr/bin/env python3
import os, sys, json, random, subprocess
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_gore as G, check_gore as C
from sound_metrics import bands_db, ROOT
CFGP = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gore_cfg.json')
TMP = os.path.join(ROOT, 'progress/foundry/tmp/gore'); BIN = os.path.join(ROOT, 'foundry_cli')
KNOBS = {
    'f_mul': (0.72, 1.12), 'hit_mul': (0.5, 2.0), 'thump_mul': (0.4, 1.8), 'lo_noise_mul': (0.2, 2.4),
    'mid_noise_mul': (0.2, 3.0), 'mud_mul': (0.3, 3.0), 'cloth_mul': (0.1, 3.0), 'mail_mul': (0.1, 3.0),
    'dirt': (0.1, 1.8), 'clean': (0.06, 0.8), 'sq_bright': (0.08, 1.4), 'sq_lo_add': (-100.0, 160.0),
    'sq_hi_add': (-180.0, 500.0), 'cwet_mul': (0.0, 2.4), 'cwet_bright': (0.08, 1.8), 'cwet_lo_add': (-100.0, 190.0),
    'cwet_hi_add': (-180.0, 500.0), 'cspray_mul': (0.0, 2.4), 'room': (0.03, 0.32), 'decay': (0.25, 1.0),
    'seconds': (1.0, 1.42),
}
def render(p, tag):
    pj = os.path.join(TMP, tag + '.json'); ww = os.path.join(TMP, tag + '.wav')
    json.dump(p, open(pj, 'w'), separators=(',', ':'))
    subprocess.run([BIN, 'render', pj, '-o', ww], check=True, capture_output=True)
    return ww
def ev(p, tag, kind, others):
    w = render(p, tag)
    bands, al, pk = C.shape(w); tb, te = C.sketch_mean('fall', kind)
    mx = max(abs(bands[z][i] - tb[z][i]) for z in range(3) for i in range(6))
    me = float(np.mean(np.abs(al[:15] - te[:15])))
    bd = bands_db(w); ds = [float(np.sqrt(np.mean((bd - o) ** 2))) for o in others]
    obj = (max(0, mx - 10.0) ** 2 * 25 + max(0, me - 3.2) ** 2 * 40 + 0.02 * mx + 0.2 * me)
    for d in ds:
        obj += max(0, 2.25 - d) ** 2 * 40 + max(0, d - 5.55) ** 2 * 40
    return obj, mx, me, ds, bd
def polish(cfg, slot, kind, seed, others, passes=6):
    cur = dict(cfg['fall_' + slot]); rng = random.Random(987 + seed)
    def mk(c):
        return G.make_fall('body_fall', kind, np.random.default_rng([seed, 13, 4]), seed, slot, c)
    best = ev(mk(cur), 'ps_' + slot, kind, others); bc = dict(cur)
    print('start', slot, seed, 'obj', round(best[0], 1), 'maxband', round(best[1]), 'env', round(best[2], 2), 'dist', [round(x, 1) for x in best[3]], flush=True)
    for it in range(passes):
        for k in rng.sample(list(KNOBS.keys()), len(KNOBS)):
            lo, hi = KNOBS[k]
            for sgn in (1, -1):
                cand = dict(bc)
                if k in ('dirt','clean','room','decay','f_mul','hit_mul','thump_mul','lo_noise_mul','mid_noise_mul','mud_mul','cloth_mul','mail_mul','sq_bright','cwet_mul','cwet_bright','cspray_mul'):
                    v = bc[k] * (1 + sgn * 0.18 / (1 + 0.3 * it) * rng.uniform(0.6, 1.4))
                else:
                    v = bc[k] + sgn * (hi - lo) * 0.13 / (1 + 0.3 * it) * rng.uniform(0.6, 1.4)
                v = float(np.clip(v, lo, hi)); cand[k] = v
                e = ev(mk(cand), 'ps_' + slot, kind, others)
                if e[0] < best[0] - 1e-4:
                    best = e; bc = cand
                    print(' ', slot, k, round(v, 2), 'obj', round(best[0], 2), 'maxband', round(best[1]), 'env', round(best[2], 2), 'dist', [round(x, 1) for x in best[3]], flush=True)
                    break
        cfg['fall_' + slot] = bc; json.dump(cfg, open(CFGP, 'w'), indent=1)
    return bc, best
if __name__ == '__main__':
    cfg = json.load(open(CFGP))
    others = []
    for slot, seed, kind in (('canon', 79, 'C'), ('v1', 201, 'A'), ('v2', 202, 'B')):
        p = G.make_fall('body_fall', kind, np.random.default_rng([seed, 13, 4]), seed, slot, cfg['fall_' + slot])
        w = render(p, 'solid_' + slot); others.append(bands_db(w))
    bc3, b3 = polish(cfg, 'v3', 'B', 303, others, passes=6)
    # update others with v3
    p3 = G.make_fall('body_fall', 'B', np.random.default_rng([303, 13, 4]), 303, 'v3', bc3)
    others[2]  # others currently [canon,v1,v2]
    others_for_v4 = others + [bands_db(render(p3, 'solid_v3'))]
    bc4, b4 = polish(cfg, 'v4', 'C', 204, others_for_v4, passes=7)
    json.dump(cfg, open(CFGP, 'w'), indent=1)
    print('DONE v3', [round(x,1) for x in b3[3]], 'maxband', round(b3[1]), 'env', round(b3[2],2))
    print('DONE v4', [round(x,1) for x in b4[3]], 'maxband', round(b4[1]), 'env', round(b4[2],2))
