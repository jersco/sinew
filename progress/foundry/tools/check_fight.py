#!/usr/bin/env python3
"""Check the fight sounds against the owner's sketches: bands (20-120,120-350,350-1k,1-2.5k,2.5-5k,5-10k)
in dB within 6 dB of the sketch mean (6 seeds), t20 within 40 %, canonical + 8 variations."""
import os, sys, json, subprocess, importlib.util
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, 'compose')); sys.path.insert(0, os.path.join(ROOT, 'progress/foundry'))
from song import load, R
import fight_stats as fs
BIN = '/private/var/folders/dd/dycw8nxd101dlvgrrt9ppwz40000gn/T/opencode/fw/foundry_cli_bin'
SEEDS = [1137, 1274, 1411, 1548, 1685, 1822, 2096, 2370]
spec = importlib.util.spec_from_file_location('sk', os.path.join(ROOT, 'reference/fight_sketch.py'))
sk = importlib.util.module_from_spec(spec); spec.loader.exec_module(sk)
sketches = {
    'sword_clash': (lambda r: sk.clash('B', r), 100), 'great_blow': (lambda r: sk.clash('C', r), 100),
    'sword_flesh': (lambda r: sk.cut('B', r), 200), 'sword_flesh_heavy': (lambda r: sk.cut('C', r), 200),
    'bow_shot': (sk.bow, 300), 'arrow_fly': (sk.fly, 300), 'arrow_hit': (sk.wood, 300),
    'arrow_flesh': (sk.body, 300), 'arrow_volley': (sk.volley, 300),
}
def sk_stats(name):
    fn, base = sketches[name]
    arr = [fs.stats(fn(np.random.default_rng(base + i))) for i in range(6)]
    b = np.mean([a[0] for a in arr], 0); t20 = np.mean([a[1] for a in arr])
    return 10 * np.log10(b + 1e-12), t20
def main():
    out = {}
    for name in (sys.argv[1:] or sketches.keys()):
        tb, tt = sk_stats(name)
        rows = []
        for tag, seed, vary in [('c', None, 0.0)] + [(f'v{i+1}', s, 0.6) for i, s in enumerate(SEEDS)]:
            cmd = [BIN, 'render', f'sinew/foundry/patches/{name}.json', '-o', f'progress/foundry/tmp/chk_{name}_{tag}.wav', '--vary', str(vary)]
            if seed is not None: cmd += ['--seed', str(seed)]
            subprocess.run(cmd, capture_output=True, check=True)
            y = load(f'progress/foundry/tmp/chk_{name}_{tag}.wav'); b, t20, t20p, cen = fs.stats(y)
            d = 10 * np.log10(b + 1e-12) - tb
            rows.append((tag, d, t20 / tt, cen, (y ** 2).mean()))
        maxd = max(np.abs(r[1]).max() for r in rows); tlo = min(r[2] for r in rows); thi = max(r[2] for r in rows)
        cens = [r[3] for r in rows]
        print(f"{name:18} max|band diff| {maxd:.2f} dB  t20 ratio {tlo:.2f}..{thi:.2f}  centroid spread {100*(max(cens)-min(cens))/np.mean(cens):.1f}%  band dB diffs canonical {np.round(rows[0][1],2).tolist()}")
        out[name] = [(r[0], [float(x) for x in r[1]], float(r[2]), float(r[3]), float(r[4])) for r in rows]
    json.dump(out, open(os.path.join(ROOT, 'progress/foundry/fight_check.json'), 'w'))
if __name__ == '__main__': main()
