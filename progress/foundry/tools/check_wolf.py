#!/usr/bin/env python3
"""Render wolf canonical + 8 variants, measure length, pitch top/min, bands/tone (place.py), rule report."""
import os, sys, json, subprocess, importlib.util
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, 'compose'))
from song import load, R
BIN = '/private/var/folders/dd/dycw8nxd101dlvgrrt9ppwz40000gn/T/opencode/fw/foundry_cli_bin'
TMP = os.path.join(ROOT, 'progress/foundry/tmp/wolf'); os.makedirs(TMP, exist_ok=True)
spec = importlib.util.spec_from_file_location('place', os.path.join(ROOT, 'reference/place.py'))
place = importlib.util.module_from_spec(spec); spec.loader.exec_module(place)

def pitch_path(wav):
    y = load(wav).mean(1); n = 4096; hop = 1024
    fr = np.lib.stride_tricks.sliding_window_view(y, n)[::hop] * np.hanning(n)
    S = np.abs(np.fft.rfft(fr, axis=1)); hz = np.fft.rfftfreq(n, 1 / R)
    band = (hz >= 180) & (hz <= 900); i0 = np.where(band)[0][0]
    rms = np.sqrt((fr ** 2).mean(1)); loud = rms > rms.max() * 0.18
    pk = S[:, band].argmax(1) + i0
    f = hz[pk]
    # fundamental = strongest partial; wolf fundamental is lowest strong partial
    fl = f[loud]
    return float(np.percentile(fl, 2)), float(np.max(fl)), float(np.median(fl)), [round(float(x), 0) for x in f[::max(1, len(f) // 8)]]

def main():
    names = ['wolf'] + [f'wolf_{i}' for i in range(1, 9)]
    for n in names:
        patch = f'sinew/foundry/patches/{n}.json'
        wav = os.path.join(TMP, n + '.wav')
        subprocess.run([BIN, 'render', patch, '-o', wav], check=True, capture_output=True)
        r = subprocess.run([BIN, 'report', patch], capture_output=True, text=True)
        d = json.loads([x for x in r.stdout.splitlines() if x.startswith('{')][0])
        m = place.look(wav); y = load(wav); dur = len(y) / R
        lo, hi, med, path = pitch_path(wav)
        print(f"{n:7} {dur:4.2f}s pitch_lo {lo:5.0f} top {hi:5.0f} med {med:5.0f}  bands {m['bands']} tone {m['tone']} lufs {d['lufs']} peak {d['peak']} crest {d['crest150']} head {d['head_db']} viol {d['violations']}")
        print('        path', path)
    rw = place.look(os.path.join(ROOT, 'reference/real/ambience/wolf-howls.wav'))
    print('real wolf-howls', rw)
if __name__ == '__main__': main()
