#!/usr/bin/env python3
"""Coordinate-descent tuning of the gore calibration knobs so each rebuilt variant matches the sketch kind
mean (hit_shape bands <= 12 pts, 20ms env <= 4 dB) and variant pairs land 2..6 dB apart."""
import os, sys, json, copy, subprocess, random
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_gore as G
import check_gore as C
from sound_metrics import bands_db, ROOT
BIN = os.path.join(ROOT, 'foundry_cli')
TMP = os.path.join(ROOT, 'progress/foundry/tmp/gore')
CFGP = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gore_cfg.json')

SPLAT_KNOBS = {
    'f_mul': (0.9, 1.15), 'low_mul': (0.25, 1.6), 'slap_mul': (0.25, 2.5), 'wet_mul': (0.4, 3.5),
    'sq_bright': (0.9, 3.5), 'sq_tail': (0.2, 0.45), 'spray_mul': (0.3, 3.0), 'lump_mul': (0.2, 1.5),
    'dirt': (0.15, 1.5), 'clean': (0.1, 0.7), 'lo_add': (-60.0, 120.0), 'hi_add': (-150.0, 350.0),
    'room': (0.04, 0.3), 'decay': (0.3, 0.9),
}
FALL_KNOBS = {
    'f_mul': (0.9, 1.12), 'hit_mul': (0.6, 1.8), 'thump_mul': (0.5, 1.6), 'lo_noise_mul': (0.3, 2.0),
    'mid_noise_mul': (0.3, 2.5), 'mud_mul': (0.4, 2.5), 'cloth_mul': (0.2, 2.5), 'mail_mul': (0.2, 2.5),
    'dirt': (0.15, 1.6), 'clean': (0.1, 0.7), 'sq_bright': (0.15, 1.2), 'sq_lo_add': (-80.0, 120.0),
    'sq_hi_add': (-150.0, 400.0), 'cwet_mul': (0.0, 2.0), 'cwet_bright': (0.15, 1.5), 'cwet_lo_add': (-80.0, 150.0),
    'cwet_hi_add': (-150.0, 400.0), 'cspray_mul': (0.0, 2.0), 'room': (0.04, 0.3), 'decay': (0.3, 1.0),
}

def render_patch(p, tag):
    pj = os.path.join(TMP, tag + '.json'); ww = os.path.join(TMP, tag + '.wav')
    with open(pj, 'w') as f: json.dump(p, f, separators=(',', ':'))
    subprocess.run([BIN, 'render', pj, '-o', ww], check=True, capture_output=True)
    return ww

def eval_patch(p, tag, kind, fam, tb, te, other_wavs, other_ok=False):
    w = render_patch(p, tag)
    bands, al, pk = C.shape(w)
    mx = 0.0
    for z in range(3):
        for i in range(6):
            mx = max(mx, abs(bands[z][i] - tb[z][i]))
    L = min(len(al), len(te)); me = float(np.mean(np.abs(al[:L] - te[:L])))
    bd = bands_db(w)
    dists = [float(np.sqrt(np.mean((bd - o) ** 2))) for o in other_wavs]
    # objective: band and env tolerances, plus pairwise window 2..6
    obj = 0.0
    obj += max(0.0, mx - 8.5) ** 2 * 1.2 + max(0.0, me - 2.8) ** 2 * 8.0 + 0.02 * mx + 0.15 * me
    for d in dists:
        obj += max(0.0, 2.4 - d) ** 2 * 6.0 + max(0.0, d - 5.6) ** 2 * 6.0
    return obj, mx, me, dists, w, bd

def optimize_slot(fam, slot, kind, seed, base_cfg, other_wavs, other_bds, rng_seed=1):
    knobs = SPLAT_KNOBS if fam == 'splat' else FALL_KNOBS
    mk = G.make_splat if fam == 'splat' else G.make_fall
    name = 'blood_splat' if fam == 'splat' else 'body_fall'
    tb, te = C.sketch_mean(fam, kind)
    cur = dict(base_cfg)
    for k, (lo, hi) in knobs.items():
        cur[k] = float(np.clip(cur.get(k, 1.0 if k not in ('dirt', 'clean', 'room', 'decay') else {'dirt': 0.5, 'clean': 0.3, 'room': 0.15, 'decay': 0.6}[k]), lo, hi))
    def make_p(cfg):
        r2 = np.random.default_rng([seed, 11 if fam == 'splat' else 13, 2 if fam == 'splat' else 4])
        return mk(name, kind, r2, seed, slot, cfg)
    p = make_p(cur)
    best = eval_patch(p, f'{fam}_{slot}', kind, fam, tb, te, other_bds)
    best_cfg = dict(cur)
    rng = random.Random(rng_seed)
    for it in range(5):
        improved = False
        for k in rng.sample(list(knobs.keys()), len(knobs)):
            lo, hi = knobs[k]
            step = (hi - lo) * (0.16 / (1 + 0.35 * it))
            for sgn in (1, -1):
                cand = dict(best_cfg)
                v = best_cfg[k] + sgn * step * rng.uniform(0.6, 1.4)
                if k in ('dirt', 'clean', 'room', 'decay', 'f_mul', 'sq_bright', 'sq_tail', 'slap_mul', 'low_mul', 'wet_mul', 'spray_mul', 'lump_mul', 'hit_mul', 'thump_mul', 'lo_noise_mul', 'mid_noise_mul', 'mud_mul', 'cloth_mul', 'mail_mul', 'cwet_mul', 'cspray_mul'):
                    v = best_cfg[k] * (1 + sgn * 0.22 / (1 + 0.4 * it) * rng.uniform(0.6, 1.4))
                v = float(np.clip(v, lo, hi))
                cand[k] = v
                ev = eval_patch(make_p(cand), f'{fam}_{slot}', kind, fam, tb, te, other_bds)
                if ev[0] < best[0] - 1e-4:
                    best = ev; best_cfg = cand; improved = True
                    print(f'  {fam} {slot} {k}->{v:.3f} obj {best[0]:.2f} maxband {best[1]:.0f} env {best[2]:.2f} dist {[round(x,1) for x in best[3]]}', flush=True)
                    break
        if not improved:
            pass
    return best_cfg, best

def main():
    fam = sys.argv[1] if len(sys.argv) > 1 else 'splat'
    cfg = json.load(open(CFGP))
    kind_for = {'canon': 'C', 'v1': 'A', 'v2': 'B', 'v3': 'B', 'v4': 'C'}
    seed_for = {'splat': {'canon': 73, 'v1': 101, 'v2': 102, 'v3': 103, 'v4': 104},
                'fall': {'canon': 79, 'v1': 201, 'v2': 202, 'v3': 203, 'v4': 204}}[fam]
    other_wavs, other_bds = [], []
    base = cfg[fam]['C'].copy()
    for slot in ('canon', 'v1', 'v2', 'v3', 'v4'):
        kind = kind_for[slot]
        init = dict(cfg[fam][kind])
        if slot == 'v2': init = dict(cfg[fam]['B'])
        if slot == 'v3': init = dict(cfg[fam]['B'])
        if slot == 'v4': init = dict(cfg[fam]['C'])
        # include known knobs defaults
        init.setdefault('sq_bright', 2.0 if fam == 'splat' else 0.5)
        if fam == 'splat': init.setdefault('sq_tail', 0.27)
        if fam == 'fall': init.update({'thump_mul': 1.0, 'lo_noise_mul': 1.0, 'mid_noise_mul': 1.0})
        best_cfg, best = optimize_slot(fam, slot, kind, seed_for[slot], init, other_bds, other_bds, rng_seed=hash(slot) % 1000)
        cfg[f'{fam}_{slot}'] = best_cfg
        # re-render with final cfg and store wav/bands (using gen_gore plan seed & rng)
        r2 = np.random.default_rng([seed_for[slot], 11 if fam == 'splat' else 13, 2 if fam == 'splat' else 4])
        mk = G.make_splat if fam == 'splat' else G.make_fall
        name = 'blood_splat' if fam == 'splat' else 'body_fall'
        p = mk(name, kind, r2, seed_for[slot], slot, best_cfg)
        w = render_patch(p, f'{fam}_{slot}_final')
        other_wavs.append(w); other_bds.append(bands_db(w))
        print(f'== {fam} {slot} kind {kind} maxband {best[1]:.0f} env {best[2]:.2f} dist {[round(x,1) for x in best[3]]}', flush=True)
        json.dump(cfg, open(CFGP, 'w'), indent=1)
    json.dump(cfg, open(CFGP, 'w'), indent=1)

if __name__ == '__main__':
    main()
