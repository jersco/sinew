#!/usr/bin/env python3
"""Render place beds, measure with reference/place.py, the 50 ms loudest-event level, the loop seam and rules.
Usage: eval_places.py [--save-baseline] [--no-render] [names...]"""
import os, sys, subprocess, importlib.util, json, numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
BIN = '/private/var/folders/dd/dycw8nxd101dlvgrrt9ppwz40000gn/T/opencode/fw/foundry_cli_bin'
TMP = os.path.join(ROOT, 'progress/foundry/tmp/places'); os.makedirs(TMP, exist_ok=True)
sys.path.insert(0, os.path.join(ROOT, 'reference')); sys.path.insert(0, os.path.join(ROOT, 'compose'))
from song import load, R
spec = importlib.util.spec_from_file_location('place', os.path.join(ROOT, 'reference/place.py'))
place = importlib.util.module_from_spec(spec); spec.loader.exec_module(place)
ALL = ['fire', 'river', 'rain', 'wind_hill', 'storm', 'forest_day', 'forest_night', 'swamp', 'city_day', 'city_night', 'horde']
BASE = os.path.join(ROOT, 'progress/foundry/tmp/places_baseline.json')
LIM_MOVE = {n: 20 for n in ALL}; LIM_MOVE['storm'] = 26
LIM_EV = {n: 10 for n in ALL}; LIM_EV['storm'] = 16

def event50(y):
    m = y.mean(1); w = int(0.05 * R); hop = int(0.025 * R)
    e = np.array([np.sqrt((m[i:i + w] ** 2).mean() + 1e-18) for i in range(0, len(m) - w + 1, hop)])
    db = 20 * np.log10(e + 1e-12)
    return float(np.max(db) - np.median(db))

def seam(y):
    m = y.mean(1); return float(abs(m[0] - m[-1]))

def evaluate(names, render=True):
    out = {}
    for n in names:
        p = os.path.join(TMP, n + '.wav')
        if render:
            r = subprocess.run([BIN, 'render', f'sinew/foundry/patches/{n}.json', '-o', p], capture_output=True, text=True)
            if r.returncode != 0: print(n, r.stdout, r.stderr); continue
        m = place.look(p); y = load(p); m['ev50'] = round(event50(y), 1); m['seam'] = round(seam(y), 5)
        m['seconds'] = len(y) / R
        r = subprocess.run([BIN, 'report', f'sinew/foundry/patches/{n}.json'], capture_output=True, text=True)
        d = json.loads([x for x in r.stdout.splitlines() if x.startswith('{')][0])
        m['viol'] = d['violations']; m['crest'] = d['crest150']; m['head'] = d['head_db']; m['lufs'] = d['lufs']
        out[n] = m
    return out

def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    names = args or ALL
    save = '--save-baseline' in sys.argv
    if save:
        res = evaluate(names, render=True)
        json.dump(res, open(BASE, 'w'), indent=1); print('saved baseline', BASE); return
    base = json.load(open(BASE)) if os.path.exists(BASE) else {}
    res = evaluate(names, render=('--no-render' not in sys.argv))
    allok = True
    for n in names:
        if n not in res: continue
        m = res[n]; b = base.get(n, {})
        okm = max(m['move']) <= LIM_MOVE[n]; oke = m['ev50'] <= LIM_EV[n]; okv = len(m['viol']) == 0
        okev = all(m['events'][i] >= b.get('events', [0]*6)[i] - 0.05 for i in range(6)) if b else True
        allok = allok and okm and oke and okv and okev
        print(f"{n:13} move {m['move']} {'OK' if okm else 'HIGH'} ev50 {m['ev50']:4.1f} {'OK' if oke else 'HIGH'} bands {m['bands']} loud {m['loud']} tone {m['tone']} events {m['events']} {'(ev>=base OK)' if okev else '(ev<base '+str(b.get('events'))+')'} seam {m['seam']} viol {len(m['viol'])} {m['viol'][:2]}")
    print('ALL OK' if allok else 'NOT ALL OK')
    json.dump(res, open(os.path.join(ROOT, 'progress/foundry/tmp/places_eval.json'), 'w'), indent=1)
if __name__ == '__main__': main()
