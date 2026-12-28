#!/usr/bin/env python3
import os, sys, json, random, subprocess
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_gore as G, check_gore as C
from sound_metrics import bands_db, ROOT
CFGP = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gore_cfg.json')
TMP = os.path.join(ROOT, 'progress/foundry/tmp/gore'); BIN = os.path.join(ROOT, 'foundry_cli')
KNOBS = {
    'f_mul': (0.88, 1.16), 'low_mul': (0.2, 1.8), 'slap_mul': (0.2, 2.8), 'wet_mul': (0.35, 3.8),
    'sq_bright': (0.8, 3.8), 'sq_tail': (0.18, 0.48), 'spray_mul': (0.25, 3.5), 'lump_mul': (0.15, 1.8),
    'dirt': (0.12, 1.6), 'clean': (0.08, 0.75), 'lo_add': (-70.0, 130.0), 'hi_add': (-170.0, 400.0),
    'room': (0.04, 0.32), 'decay': (0.25, 0.95),
}
def render(p, tag):
    pj = os.path.join(TMP, tag + '.json'); ww = os.path.join(TMP, tag + '.wav')
    json.dump(p, open(pj, 'w'), separators=(',', ':'))
    subprocess.run([BIN, 'render', pj, '-o', ww], check=True, capture_output=True)
    return ww
def ev(p, tag, kind, others):
    w = render(p, tag)
    bands, al, pk = C.shape(w); tb, te = C.sketch_mean('splat', kind)
    mx = max(abs(bands[z][i] - tb[z][i]) for z in range(3) for i in range(6))
    me = float(np.mean(np.abs(al[:15] - te[:15])))
    bd = bands_db(w); ds = [float(np.sqrt(np.mean((bd - o) ** 2))) for o in others]
    obj = (max(0, mx - 9.5) ** 2 * 25 + max(0, me - 3.0) ** 2 * 40 + 0.02 * mx + 0.2 * me)
    for d in ds:
        obj += max(0, 2.25 - d) ** 2 * 40 + max(0, d - 5.55) ** 2 * 40
    return obj, mx, me, ds, bd
def main():
    cfg = json.load(open(CFGP))
    slots = dict(canon=('C', 73), v1=('A', 201), v2=('B', 102), v3=('B', 103), v4=('C', 104))
    slot = sys.argv[1] if len(sys.argv) > 1 else 'v1'
    others = []
    for sl, (kind0, seed0) in slots.items():
        if sl == slot: continue
        p = G.make_splat('blood_splat', kind0, np.random.default_rng([seed0, 11, 2]), seed0, sl, cfg['splat_' + sl])
        others.append(bands_db(render(p, 'ss_' + sl)))
    kind, seed = slots[slot]
    cur = dict(cfg['splat_' + slot]); rng = random.Random(555 + seed)
    def mk(c): return G.make_splat('blood_splat', kind, np.random.default_rng([seed, 11, 2]), seed, slot, c)
    best = ev(mk(cur), 'ss_' + slot, kind, others); bc = dict(cur)
    print('start', round(best[0], 1), 'maxband', round(best[1]), 'env', round(best[2], 2), 'dist', [round(x, 1) for x in best[3]], flush=True)
    for it in range(6):
        for k in rng.sample(list(KNOBS.keys()), len(KNOBS)):
            lo, hi = KNOBS[k]
            for sgn in (1, -1):
                cand = dict(bc)
                if k in ('f_mul','low_mul','slap_mul','wet_mul','sq_bright','sq_tail','spray_mul','lump_mul','dirt','clean','room','decay'):
                    v = bc[k] * (1 + sgn * 0.18 / (1 + 0.3 * it) * rng.uniform(0.6, 1.4))
                else:
                    v = bc[k] + sgn * (hi - lo) * 0.13 / (1 + 0.3 * it) * rng.uniform(0.6, 1.4)
                v = float(np.clip(v, lo, hi)); cand[k] = v
                e = ev(mk(cand), 'ss_' + slot, kind, others)
                if e[0] < best[0] - 1e-4:
                    best = e; bc = cand
                    print(' ', k, round(v, 2), 'obj', round(best[0], 2), 'maxband', round(best[1]), 'env', round(best[2], 2), 'dist', [round(x, 1) for x in best[3]], flush=True)
                    break
        cfg['splat_' + slot] = bc; json.dump(cfg, open(CFGP, 'w'), indent=1)
    print('DONE', round(best[1]), round(best[2], 2), [round(x, 1) for x in best[3]])
if __name__ == '__main__':
    main()
