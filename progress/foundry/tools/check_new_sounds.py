#!/usr/bin/env python3
"""Report the new gameplay and UI sounds: rules, measurements, and comparison to real weapon recordings."""
import os, sys, json, subprocess
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, 'compose'))
from song import load, R
BIN = '/private/var/folders/dd/dycw8nxd101dlvgrrt9ppwz40000gn/T/opencode/fw/foundry_cli_bin'
TMP = os.path.join(ROOT, 'progress/foundry/tmp/newsnd'); os.makedirs(TMP, exist_ok=True)
NAMES = ['shield_block', 'armor_hit', 'bone_break', 'blood_splat', 'body_fall', 'axe_chop_wood', 'gate_break',
         'footstep_mud', 'footstep_stone', 'ui_open', 'ui_close', 'ui_confirm', 'ui_deny']
REAL = {
    'shield_block': 'hitting-large-object-with-sword.wav', 'armor_hit': 'light-swords-fencing.wav',
    'axe_chop_wood': 'machete-hits-door-and-vibrates.wav', 'bone_break': 'hard-arrow-thud-into-wooden-po.wav',
    'blood_splat': 'shooting-person-with-arrow.wav', 'gate_break': 'arrow-being-shot-into-hard-wood.wav',
}

def real_stats(path):
    y = load(path); m = y.mean(1); pk = np.abs(m).max(); i0 = int(np.argmax(np.abs(m) > 0.5 * pk))
    seg = m[i0:i0 + int(0.3 * R)]
    nf = 16384; f = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), nf)) ** 2; hz = np.fft.rfftfreq(nf, 1 / R)
    b = [round(100 * f[(hz >= l) & (hz < h)].sum() / f.sum()) for l, h in [(0, 60), (60, 250), (250, 2000), (2000, 6000), (6000, 24000)]]
    s = m[i0:i0 + int(0.15 * R)]; crest = 20 * np.log10(np.abs(s).max() / (np.sqrt((s ** 2).mean()) + 1e-12) + 1e-12)
    return b, int((hz * f).sum() / f.sum()), round(float(crest), 1)

def check(name, seeds=None):
    patch = f'sinew/foundry/patches/{name}.json'
    r = subprocess.run([BIN, 'report', patch], capture_output=True, text=True)
    d = json.loads([x for x in r.stdout.splitlines() if x.startswith('{')][0])
    seeds = seeds if seeds is not None else [1137, 1274, 1411, 1548, 1685, 1822, 2096, 2370]
    bad = [d['violations']]
    out = []
    for i, s in enumerate(seeds):
        rr = subprocess.run([BIN, 'report', patch, '--seed', str(s), '--vary', '0.6'], capture_output=True, text=True)
        dd = json.loads([x for x in rr.stdout.splitlines() if x.startswith('{')][0])
        out.append(dd); bad.append(dd['violations'])
    return d, out, bad

def main():
    seeds_arg = '--seeds' in sys.argv
    names = [a for a in sys.argv[1:] if not a.startswith('--')] or NAMES
    for n in names:
        d, vs, bad = check(n)
        print(f"{n:15} {d['seconds']:.2f}s {d['lufs']:.1f}LUFS pk {d['peak']:.2f}@{d['peak_time']*1000:.0f}ms bands {[round(x) for x in d['bands']]} cen {d['centroid']:.0f} crest {d['crest150']:.1f} head {d['head_db']:.1f} hp {d['hp200_loss_db']:.1f} end {d['end_db']:.0f} clicks {d['clicks']} viol {d['violations']}")
        if n in REAL:
            rb = real_stats(os.path.join(ROOT, 'reference/real/weapons', REAL[n]))
            print(f"     vs {REAL[n]}: real bands {rb[0]} cen {rb[1]} crest {rb[2]}")
        nb = sum(1 for v in bad if v)
        print(f"     seeds: {sum(len(v)==0 for v in bad)}/{len(bad)} pass; lufs {min(v['lufs'] for v in vs):.1f}..{max(v['lufs'] for v in vs):.1f}; peak times {min(v['peak_time'] for v in vs)*1000:.0f}..{max(v['peak_time'] for v in vs)*1000:.0f} ms; worst viol {[x for v in bad for x in v][:4]}")
if __name__ == '__main__': main()
