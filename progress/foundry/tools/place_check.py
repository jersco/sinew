#!/usr/bin/env python3
"""Render place beds and measure them with reference/place.py (the owner's measure)."""
import os, sys, subprocess, importlib.util, json
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
BIN = '/private/var/folders/dd/dycw8nxd101dlvgrrt9ppwz40000gn/T/opencode/fw/foundry_cli_bin'
TMP = os.path.join(ROOT, 'progress/foundry/tmp/places'); os.makedirs(TMP, exist_ok=True)
sys.path.insert(0, os.path.join(ROOT, 'reference'))
spec = importlib.util.spec_from_file_location('place', os.path.join(ROOT, 'reference/place.py'))
place = importlib.util.module_from_spec(spec); spec.loader.exec_module(place)
REAL = os.path.join(ROOT, 'reference/real/ambience')
NAMED = {'fire': ['fire-heavy-crackle'], 'river': ['river-gentle', 'stream-gurgling'], 'rain': ['rain-kitchen-roof'],
         'wind_hill': ['wind-cold-spooky'], 'storm': ['thunder-rolling']}
ALL = ['fire', 'river', 'rain', 'wind_hill', 'storm', 'forest_day', 'forest_night', 'swamp', 'city_day', 'city_night', 'horde']
_cache = {}
def real(n):
    if n not in _cache: _cache[n] = place.look(os.path.join(REAL, n + '.wav'))
    return _cache[n]
def render(name):
    out = os.path.join(TMP, name + '.wav')
    r = subprocess.run([BIN, 'render', f'sinew/foundry/patches/{name}.json', '-o', out], capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stdout, r.stderr); raise SystemExit(1)
    return out
def main():
    names = sys.argv[1:] or ALL
    res = {}
    for n in names:
        p = render(n); m = place.look(p); res[n] = m
        print(f"{n:13} bands {m['bands']} loud {m['loud']} events {m['events']} move {m['move']} tone {m['tone']}")
        for rn in NAMED.get(n, []):
            R = real(rn); d = [m['loud'][i] - R['loud'][i] for i in range(6)]
            print(f"    vs {rn:20} loud diff {d} max|d| {max(abs(x) for x in d)}")
        ev = m['events']; mv = m['move']
        print(f"    event bands 0.5..4: {[i for i,x in enumerate(ev) if 0.5 <= x <= 4]}  move>=8 bands: {[i for i,x in enumerate(mv) if x >= 8]}")
    # pairwise loud distinctness when all are present
    have = [n for n in ALL if n in res]
    for i in range(len(have)):
        for j in range(i + 1, len(have)):
            a, b = res[have[i]]['loud'], res[have[j]]['loud']
            md = max(abs(x - y) for x, y in zip(a, b))
            if md <= 8: print(f"    CLASH {have[i]} vs {have[j]}: max loud diff {md}")
    json.dump(res, open(os.path.join(ROOT, 'progress/foundry/tmp/places_measure.json'), 'w'))
if __name__ == '__main__': main()
