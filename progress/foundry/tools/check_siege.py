#!/usr/bin/env python3
"""Check the siege / collapse sounds: rules for canonical + 8 variations, loop seam/count for tower_roll,
and nearest real weapon measurements."""
import os, sys, json, subprocess
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, 'compose'))
from song import load, R
BIN = '/private/var/folders/dd/dycw8nxd101dlvgrrt9ppwz40000gn/T/opencode/fw/foundry_cli_bin'
TMP = os.path.join(ROOT, 'progress/foundry/tmp/siege'); os.makedirs(TMP, exist_ok=True)
NONLOOP = ['wall_fall', 'wall_crack', 'ram_hit', 'ladder_set', 'ladder_fall', 'tower_bridge']
SEEDS = [1137, 1274, 1411, 1548, 1685, 1822, 2096, 2370]
REAL = {'wall_fall': 'hitting-large-object-with-sword.wav', 'wall_crack': 'hard-arrow-thud-into-wooden-po.wav',
        'ram_hit': 'machete-hits-door-and-vibrates.wav', 'ladder_set': 'hard-arrow-thud-into-wooden-po.wav',
        'ladder_fall': 'machete-hits-door-and-vibrates.wav', 'tower_bridge': 'hitting-large-object-with-sword.wav'}

def real_stats(path):
    y = load(path); m = y.mean(1); pk = np.abs(m).max(); i0 = int(np.argmax(np.abs(m) > 0.5 * pk))
    seg = m[i0:i0 + int(0.3 * R)]
    nf = 16384; f = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), nf)) ** 2; hz = np.fft.rfftfreq(nf, 1 / R)
    b = [round(100 * f[(hz >= l) & (hz < h)].sum() / f.sum()) for l, h in [(0, 60), (60, 250), (250, 2000), (2000, 6000), (6000, 24000)]]
    s = m[i0:i0 + int(0.15 * R)]; crest = 20 * np.log10(np.abs(s).max() / (np.sqrt((s ** 2).mean()) + 1e-12) + 1e-12)
    return b, int((hz * f).sum() / f.sum()), round(float(crest), 1)

def rep(patch, seed=None, vary=0.0):
    cmd = [BIN, 'report', patch]
    if seed is not None: cmd += ['--seed', str(seed), '--vary', str(vary)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    return json.loads([x for x in r.stdout.splitlines() if x.startswith('{')][0])

def seam(x):
    d = np.abs(np.diff(x)); p99 = np.percentile(d, 99); s = abs(x[0] - x[-1]); return float(s), float(p99)

def main():
    for n in NONLOOP:
        patch = f'sinew/foundry/patches/{n}.json'
        d = rep(patch)
        allr = [d] + [rep(patch, s, 0.6) for s in SEEDS]
        nv = sum(1 for x in allr if x['violations'])
        print(f"{n:12} {d['seconds']:.2f}s {d['lufs']:.1f}LUFS pk {d['peak']:.2f}@{d['peak_time']*1000:.0f}ms bands {[round(x) for x in d['bands']]} cen {d['centroid']:.0f} crest {d['crest150']:.1f} head {d['head_db']:.1f} hp {d['hp200_loss_db']:.1f} end {d['end_db']:.0f} clicks {d['clicks']} viol {d['violations']}")
        print(f"     seeds: {9-nv}/9 renders pass; lufs {min(x['lufs'] for x in allr):.1f}..{max(x['lufs'] for x in allr):.1f}; peak times {min(x['peak_time'] for x in allr)*1000:.0f}..{max(x['peak_time'] for x in allr)*1000:.0f} ms; crest {min(x['crest150'] for x in allr):.1f}..{max(x['crest150'] for x in allr):.1f}; viol {[v for x in allr for v in x['violations']][:3]}")
        rn = REAL.get(n)
        if rn:
            rb = real_stats(os.path.join(ROOT, 'reference/real/weapons', rn))
            print(f"     vs {rn}: real bands {rb[0]} cen {rb[1]} crest {rb[2]}")
    # tower_roll loop
    patch = 'sinew/foundry/patches/tower_roll.json'
    d = rep(patch)
    wav = os.path.join(TMP, 'tower_roll.wav'); ogg = os.path.join(TMP, 'tower_roll.ogg')
    subprocess.run([BIN, 'render', patch, '-o', wav], check=True, capture_output=True)
    y = load(wav)
    print(f"tower_roll   {d['seconds']:.2f}s loop {d['lufs']:.1f}LUFS pk {d['peak']:.2f}@{d['peak_time']*1000:.0f}ms bands {[round(x) for x in d['bands']]} cen {d['centroid']:.0f} crest {d['crest150']:.1f} head {d['head_db']:.1f} hp {d['hp200_loss_db']:.1f} clicks {d['clicks']} viol {d['violations']}")
    for ch, nm in ((0, 'L'), (1, 'R')):
        s, p = seam(y[:, ch]); print(f"     wav seam {nm} {s:.5f} / p99 {p:.5f} = {s/p:.2f}")
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', wav, '-c:a', 'vorbis', '-strict', '-2', '-ac', '2', '-q:a', '5', ogg], check=True)
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', ogg, '-f', 'f32le', '-ac', '2', '-ar', '48000', '-'], capture_output=True).stdout
    O = np.frombuffer(raw, '<f4').reshape(-1, 2).astype(float)
    for ch, nm in ((0, 'L'), (1, 'R')):
        s, p = seam(O[:, ch]); print(f"     ogg seam {nm} {s:.5f} / p99 {p:.5f} = {s/p:.2f}  frames {len(O)} vs {len(y)}")
if __name__ == '__main__': main()
