#!/usr/bin/env python3
"""Check siege variant patches: render canonical + 8 variants, rules, pair RMS band differences,
loudness spread, durations, and for wall_fall the 100 ms level-curve correlation."""
import os, sys, json, subprocess
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sound_metrics import pair_matrix, pair_summary, curve_corr_summary, level_curve
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
BIN = os.path.join(ROOT, 'foundry_cli')
TMP = os.path.join(ROOT, 'progress/foundry/tmp/sv'); os.makedirs(TMP, exist_ok=True)

def rep(patch, seed=None, vary=0.0, extra=()):
    cmd = [BIN, 'report', patch] + list(extra)
    if seed is not None: cmd += ['--seed', str(seed), '--vary', str(vary)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    return json.loads([x for x in r.stdout.splitlines() if x.startswith('{')][0])

def render(patch, out, seed=None, vary=0.0):
    cmd = [BIN, 'render', patch, '-o', out]
    if seed is not None: cmd += ['--seed', str(seed), '--vary', str(vary)]
    subprocess.run(cmd, check=True, capture_output=True)
    return out

def check(name, verbose=True):
    paths = [f'sinew/foundry/patches/{name}.json'] + [f'sinew/foundry/patches/{name}_v{k}.json' for k in range(1, 9)]
    wavs, reps = [], []
    for i, pp in enumerate(paths):
        wav = os.path.join(TMP, f'{name}_{i}.wav')
        if not os.path.exists(pp):
            continue
        render(pp, wav)
        r = rep(pp)
        wavs.append(wav); reps.append(r)
        if r['violations']:
            print(f'  {os.path.basename(pp)} VIOLATIONS: {r["violations"]}')
    n = len(wavs)
    if n < 2:
        print(name, 'missing variants'); return
    if name in ('wall_fall', 'ladder_fall', 'ladder_set', 'tower_bridge'):
        # pair diff uses first 0.6 s as by the user's measure
        pass
    S = pair_summary(wavs, 0.6)
    lufs = [r['lufs'] for r in reps]
    print(f'{name:12} n={n} pairs min {S["min"]:.2f} med {S["med"]:.2f} max {S["max"]:.2f} '
          f'<2:{S["below2"]} >5:{S["above5"]}  LUFS {min(lufs):.1f}..{max(lufs):.1f} spread {max(lufs)-min(lufs):.2f}  '
          f'sec {min(r["seconds"] for r in reps):.2f}..{max(r["seconds"] for r in reps):.2f}  peakT {min(r["peak_time"] for r in reps)*1000:.0f}..{max(r["peak_time"] for r in reps)*1000:.0f}ms')
    if verbose:
        M = S['M']
        for i in range(n):
            print('   ' + ' '.join(f'{M[i,j]:4.1f}' for j in range(n)))
        for i, r in enumerate(reps):
            print(f'   [{i}] {os.path.basename(paths[i]):22} {r["seconds"]:.2f}s lufs {r["lufs"]:.1f} peak {r["peak"]:.2f}@{r["peak_time"]*1000:.0f}ms bands {[round(x) for x in r["bands"]]} cen {r["centroid"]:.0f} crest {r["crest150"]:.1f} head {r["head_db"]:.1f}')
        if name == 'wall_fall':
            C = curve_corr_summary(wavs, True)
            C2 = curve_corr_summary(wavs, False)
            print(f'   wall_fall 100ms curve corr pad: min {C["min"]:.2f} med {C["med"]:.2f} max {C["max"]:.2f}; common-min: max {C2["max"]:.2f}')

if __name__ == '__main__':
    names = [a for a in sys.argv[1:] if not a.startswith('-')] or ['wall_fall', 'wall_crack', 'ram_hit', 'ladder_set', 'ladder_fall', 'tower_bridge']
    verbose = '-q' not in sys.argv
    for nm in names:
        check(nm, verbose)
