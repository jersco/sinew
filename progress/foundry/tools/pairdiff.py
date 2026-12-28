#!/usr/bin/env python3
"""Pairwise band difference among a sound's renders (canon + variations): 24 log bands 40 Hz..16 kHz,
first 0.3 s, loudness matched (total band energy set equal). Reports every pair's mean abs band
difference in dB, plus the summary (min / median / max)."""
import os, sys, subprocess, json
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, 'compose'))
from song import load, R
BIN = '/private/var/folders/dd/dycw8nxd101dlvgrrt9ppwz40000gn/T/opencode/fw/foundry_cli_bin'
EDGES = np.geomspace(40.0, 16000.0, 25)

def bands24(y, dur=0.3):
    m = y.mean(1)[:int(dur * R)]
    n = 4096
    if len(m) < n: m = np.pad(m, (0, n - len(m)))
    x = m * np.hanning(len(m)) if len(m) <= n else m
    # average power spectrum of frames across the 0.3 s
    nf = 1 << int(np.ceil(np.log2(len(m))))
    f = np.abs(np.fft.rfft(m, nf)) ** 2
    hz = np.fft.rfftfreq(nf, 1 / R)
    b = np.array([f[(hz >= EDGES[i]) & (hz < EDGES[i + 1])].sum() for i in range(24)])
    return b

def diffs(paths):
    spec = [bands24(load(p)) for p in paths]
    spec = [10 * np.log10(b / b.sum() + 1e-15) for b in spec]  # loudness matched
    out = []
    for i in range(len(spec)):
        for j in range(i + 1, len(spec)):
            out.append(float(np.mean(np.abs(spec[i] - spec[j]))))
    return out

def render_set(name, patch=None, seeds=None, vary=0.6, outdir=None, tag=''):
    patch = patch or f'sinew/foundry/patches/{name}.json'
    outdir = outdir or os.path.join(ROOT, 'progress/foundry/tmp/pair'); os.makedirs(outdir, exist_ok=True)
    seeds = seeds if seeds is not None else [1137, 1274, 1411, 1548, 1685, 1822, 2096, 2370]
    paths = []
    canon = os.path.join(outdir, f'{name}{tag}_c.wav')
    subprocess.run([BIN, 'render', patch, '-o', canon], check=True, capture_output=True)
    paths.append(canon)
    for k, s in enumerate(seeds):
        p = os.path.join(outdir, f'{name}{tag}_v{k+1}.wav')
        subprocess.run([BIN, 'render', patch, '-o', p, '--seed', str(s), '--vary', str(vary)], check=True, capture_output=True)
        paths.append(p)
    return paths

def main():
    names = sys.argv[1:] or ['sword_clash', 'sword_flesh', 'arrow_hit', 'arrow_flesh', 'build_place_small']
    pack = json.load(open(os.path.join(ROOT, 'sinew/foundry/pack.json')))
    byname = {s['name']: s for s in pack['sounds']}
    for n in names:
        s = byname.get(n, {})
        seeds = s.get('seeds', [1137, 1274, 1411, 1548, 1685, 1822, 2096, 2370])
        vary = s.get('vary', 0.6)
        paths = render_set(n, seeds=seeds, vary=vary)
        d = diffs(paths)
        d = np.array(d)
        print(f'{n:18} n={len(paths)} pairs={len(d)} min {d.min():.2f} median {np.median(d):.2f} max {d.max():.2f}  below2 {int((d<2).sum())} above5 {int((d>5).sum())}')
        # matrix rows
        k = len(paths)
        M = np.zeros((k, k))
        it = iter(d)
        # recompute in order
        spec = [bands24(load(p)) for p in paths]
        spec = [10 * np.log10(b / b.sum() + 1e-15) for b in spec]
        for i in range(k):
            for j in range(i + 1, k):
                M[i, j] = M[j, i] = np.mean(np.abs(spec[i] - spec[j]))
        for i in range(k):
            print('   ' + ' '.join(f'{M[i,j]:4.1f}' for j in range(k)))
        # loudness spread of renders
        lufs = []
        for p in paths:
            r = subprocess.run([BIN, 'report', os.path.join(ROOT, 'sinew/foundry/patches', n + '.json')], capture_output=True, text=True)
        # loudness via RMS of 0.3 s normalized? use band total energy vs peak? report LUFS needs per render:
        # measure A-weighted RMS on first 0.3s and whole file RMS
        rms = [20*np.log10(np.sqrt((load(p)[:int(0.3*R)]**2).mean())+1e-12) for p in paths]
        tot = [20*np.log10(np.sqrt((load(p)**2).mean())+1e-12) for p in paths]
        print(f'   rms0.3 spread {max(rms)-min(rms):.2f} dB, rms whole spread {max(tot)-min(tot):.2f} dB')
if __name__ == '__main__':
    main()
