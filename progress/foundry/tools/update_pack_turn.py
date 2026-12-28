#!/usr/bin/env python3
"""Update pack.json for this turn: siege sounds and blood_splat/body_fall use 4 variant patches (5 files)."""
import os, json
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
PACK = os.path.join(ROOT, 'sinew', 'foundry', 'pack.json')
PATCHES = os.path.join(ROOT, 'sinew', 'foundry', 'patches')

def variants_for(name):
    out = []
    for k in range(1, 5):
        p = os.path.join(PATCHES, f'{name}_v{k}.json')
        seed = json.load(open(p))['seed']
        out.append({'patch': f'patches/{name}_v{k}.json', 'seed': seed, 'vary': 0.0})
    return out

def main():
    pack = json.load(open(PACK))
    byname = {s['name']: s for s in pack['sounds']}
    for n in ('wall_fall', 'wall_crack', 'ram_hit', 'ladder_set', 'ladder_fall', 'tower_bridge',
              'blood_splat', 'body_fall'):
        s = byname[n]
        s.pop('seeds', None)
        s['variants'] = variants_for(n)
        s['vary'] = 0.6
    # flesh sounds touched with squelch: keep canonical + 4 (at most 5 files per sound)
    s = byname['sword_flesh_heavy']
    s.pop('variants', None)
    s['seeds'] = [1137, 1548, 1685, 1822]
    s = byname['arrow_flesh']
    s.pop('seeds', None)
    s['variants'] = [{'patch': f'patches/arrow_flesh_v{k}.json', 'seed': json.load(open(os.path.join(PATCHES, f'arrow_flesh_v{k}.json')))['seed'], 'vary': 0.0} for k in (1, 3, 5, 8)]
    with open(PACK, 'w') as f:
        json.dump(pack, f, indent=1); f.write('\n')
    print('pack sounds', len(pack['sounds']))
if __name__ == '__main__':
    main()
