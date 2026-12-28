#!/usr/bin/env python3
"""Add the last five calm sounds (house_fall, ice_break, horse_neigh, horse_gallop, body_water) to pack.json.
Each sound has a canonical patch and four variant patches; the entry lists them under "variants" (each variant's
own patch seed, vary 0.0) and carries "calm": true."""
import os, json
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
PACK = os.path.join(ROOT, 'sinew', 'foundry', 'pack.json')
PATCHES = os.path.join(ROOT, 'sinew', 'foundry', 'patches')
SOUNDS = [
    ('house_fall', 'Timber house falls', 'fight'),
    ('ice_break', 'Ice breaks (thick)', 'fight'),
    ('horse_neigh', 'Horse neigh', 'creatures'),
    ('horse_gallop', 'Horse gallop (soft earth)', 'fight'),
    ('body_water', 'Body meets water', 'fight'),
]
def main():
    pack = json.load(open(PACK))
    by = {s['name']: s for s in pack['sounds']}
    for name, title, set_id in SOUNDS:
        variants = []
        for k in range(1, 5):
            vp = f'patches/{name}_v{k}.json'
            seed = json.load(open(os.path.join(PATCHES, f'{name}_v{k}.json')))['seed']
            variants.append({'patch': vp, 'seed': int(seed), 'vary': 0.0})
        e = {'name': name, 'title': title, 'set': set_id, 'patch': f'patches/{name}.json',
             'vary': 0.0, 'variants': variants, 'calm': True}
        if name in by:
            old = by[name]; old.clear(); old.update(e)
        else:
            pack['sounds'].append(e); by[name] = e
    with open(PACK, 'w') as f:
        json.dump(pack, f, indent=1); f.write('\n')
    print('pack sounds', len(pack['sounds']))
if __name__ == '__main__':
    main()
