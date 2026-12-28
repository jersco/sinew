#!/usr/bin/env python3
"""Check the hit variation patches: render canonical + 8 variants, check rules, loudness spread within 2 dB,
and pairwise 24-log-band differences (first 0.3 s, loudness matched)."""
import os, sys, subprocess, json
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, 'compose'))
from song import load, R
BIN = '/private/var/folders/dd/dycw8nxd101dlvgrrt9ppwz40000gn/T/opencode/fw/foundry_cli_bin'
TMP = os.path.join(ROOT, 'progress/foundry/tmp/hitvar'); os.makedirs(TMP, exist_ok=True)
EDGES = np.geomspace(40.0, 16000.0, 25)

def bands24(y, dur=0.3):
    m = y.mean(1)[:int(dur * R)]; nf = 32768
    if len(m) < 64: m = np.pad(m, (0, 64 - len(m)))
    f = np.abs(np.fft.rfft(m * np.hanning(len(m)), nf)) ** 2
    hz = np.fft.rfftfreq(nf, 1 / R)
    b = np.array([f[(hz >= EDGES[i]) & (hz < EDGES[i + 1])].sum() for i in range(24)])
    return 10 * np.log10(b / b.sum() + 1e-15)

def main():
    names = sys.argv[1:] or ['sword_clash', 'sword_flesh', 'arrow_hit', 'arrow_flesh', 'build_place_small']
    for n in names:
        paths = [f'sinew/foundry/patches/{n}.json'] + [f'sinew/foundry/patches/{n}_v{k}.json' for k in range(1, 9)]
        specs, lufs, viol, cents = [], [], [], []
        for i, pp in enumerate(paths):
            wav = os.path.join(TMP, f'{n}_{i}.wav')
            subprocess.run([BIN, 'render', pp, '-o', wav], check=True, capture_output=True)
            r = subprocess.run([BIN, 'report', pp], capture_output=True, text=True)
            d = json.loads([x for x in r.stdout.splitlines() if x.startswith('{')][0])
            specs.append(bands24(load(wav))); lufs.append(d['lufs']); viol.append(d['violations']); cents.append(d['centroid'])
        k = len(paths); M = np.zeros((k, k))
        for i in range(k):
            for j in range(i + 1, k):
                M[i, j] = M[j, i] = float(np.mean(np.abs(specs[i] - specs[j])))
        d = M[np.triu_indices(k, 1)]
        nbad = sum(len(v) for v in viol)
        print(f'{n:18} pairs min {d.min():.2f} p25 {np.percentile(d,25):.2f} med {np.median(d):.2f} max {d.max():.2f}  <2: {int((d<2).sum())} >5: {int((d>5).sum())}  lufs spread {max(lufs)-min(lufs):.2f}  centroids {min(cents):.0f}..{max(cents):.0f}  violations {nbad}')
        for v in viol:
            for x in v: print('    VIOLATION', x)
        for i in range(k):
            print('   ' + ' '.join(f'{M[i,j]:4.1f}' for j in range(k)))
        json.dump({'matrix': M.tolist(), 'lufs': lufs, 'centroids': cents, 'violations': viol}, open(os.path.join(TMP, n + '.json'), 'w'), indent=1)
if __name__ == '__main__': main()
