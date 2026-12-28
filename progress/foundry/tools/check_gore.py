#!/usr/bin/env python3
"""Compare rebuilt blood_splat / body_fall to the gore sketches with hit_shape's measures."""
import os, sys, json, glob, subprocess, itertools
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sound_metrics import pair_matrix, EDGES, ROOT
sys.path.insert(0, os.path.join(ROOT, 'compose'))
from song import load, R
BIN = os.path.join(ROOT, 'foundry_cli')
TMP = os.path.join(ROOT, 'progress/foundry/tmp/gore'); os.makedirs(TMP, exist_ok=True)
SK = os.path.join(ROOT, 'progress/foundry/gore_sketches')
CUTS = ((40, 150), (150, 400), (400, 1000), (1000, 2500), (2500, 6000), (6000, 16000))

def band(m):
    F = abs(np.fft.rfft(m * np.hanning(len(m)))) ** 2; f = np.fft.rfftfreq(len(m), 1 / R); s = F[(f > 40) & (f < 16000)].sum() + 1e-12
    return [100 * F[(f >= a) & (f < b)].sum() / s for a, b in CUTS]

def shape(path):
    m = load(path).mean(1); m = m / abs(m).max(); n = R // 50
    e = 20 * np.log10(np.sqrt((m[:len(m) // n * n].reshape(-1, n) ** 2).mean(1)) + 1e-5)
    p = int(e.argmax()); a = max(0, (p - 2) * n)
    bands = [band(m[a + int(u * R):a + int(v * R)]) for u, v in ((0, .06), (.06, .16), (.16, .36)) if a + int(v * R) <= len(m)]
    alp = int(p - 2)
    al = np.array(e[max(0, alp):max(0, alp) + 15])
    return bands, al, p * 20

def sketch_mean(fam, kind):
    fs = sorted(glob.glob(os.path.join(SK, f'{fam}_{kind}-*.wav')))
    sh = [shape(f) for f in fs]
    bands = [np.mean([s[0][z] for s in sh], 0) for z in range(3)]
    L = min(len(s[1]) for s in sh)
    env = np.mean([s[1][:L] for s in sh], 0)
    return bands, env

def main():
    verbose = '-q' not in sys.argv
    for fam, base in (('splat', 'blood_splat'), ('fall', 'body_fall')):
        kinds = ['C', 'A', 'B', 'B', 'C']
        paths = [os.path.join(ROOT, 'sinew/foundry/patches', f'{base}.json')] + [os.path.join(ROOT, 'sinew/foundry/patches', f'{base}_v{k}.json') for k in range(1, 5)]
        wavs, reps = [], []
        for i, p in enumerate(paths):
            w = os.path.join(TMP, f'{base}_{i}.wav')
            subprocess.run([BIN, 'render', p, '-o', w], check=True, capture_output=True)
            r = subprocess.run([BIN, 'report', p], capture_output=True, text=True)
            d = json.loads([x for x in r.stdout.splitlines() if x.startswith('{')][0])
            wavs.append(w); reps.append(d)
        M = pair_matrix(wavs, 0.6); ds = M[np.triu_indices(5, 1)]
        lufs = [d['lufs'] for d in reps]
        print(f'== {base}: pairs min {ds.min():.2f} med {np.median(ds):.2f} max {ds.max():.2f} (<2:{int((ds<2).sum())} >6:{int((ds>6).sum())})  LUFS spread {max(lufs)-min(lufs):.2f}  violations {sum(len(d["violations"]) for d in reps)}')
        for d in reps:
            if d['violations']: print('   VIOL', d['name'], d['violations'])
        sm = {k: sketch_mean(fam, k) for k in 'ABC'}
        worst_b = 0; worst_env = 0
        for i, (w, kind) in enumerate(zip(wavs, kinds)):
            bands, al, pk = shape(w)
            tb, te = sm[kind]
            mx = 0
            dmat = []
            for z in range(min(3, len(bands))):
                dd = np.array(bands[z]) - tb[z]; dmat.append([round(float(x), 0) for x in dd]); mx = max(mx, float(np.max(np.abs(dd))))
            L = min(len(al), len(te)); me = float(np.mean(np.abs(al[:L] - te[:L])))
            worst_b = max(worst_b, mx); worst_env = max(worst_env, me)
            tag = 'canon' if i == 0 else f'v{i}'
            r = reps[i]
            print(f'  {tag:5} kind {kind} {r["seconds"]:.2f}s lufs {r["lufs"]:.1f} pk {pk}ms bands maxdiff {mx:.0f} envdiff {me:.1f} dB  crest {r["crest150"]:.1f} head {r["head_db"]:.1f} hp {r["hp200_loss_db"]:.1f} end {r["end_db"]:.0f} clicks {r["clicks"]} cen {r["centroid"]:.0f}  banddiff {dmat}')
        print(f'  worst band diff {worst_b:.0f} (limit 12), worst env diff {worst_env:.1f} dB (limit 4)')
        if verbose:
            print('  pair matrix:')
            for i in range(5): print('    ' + ' '.join(f'{M[i,j]:4.1f}' for j in range(5)))

if __name__ == '__main__':
    main()
