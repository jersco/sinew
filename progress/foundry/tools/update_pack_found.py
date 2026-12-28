#!/usr/bin/env python3
"""Replace the four made calm sounds (ice_break, horse_neigh, horse_gallop, body_water) in pack.json with the
found recordings listed in sinew/foundry/found, and remove their made patches (today's own files)."""
import os, json, glob
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
PACK = os.path.join(ROOT, 'sinew', 'foundry', 'pack.json')
PATCHES = os.path.join(ROOT, 'sinew', 'foundry', 'patches')
FOUND = os.path.join(ROOT, 'sinew', 'foundry', 'found')
SOURCE = 'SSE Library (USC Cinema, archive.org), cut and softened'
LICENCE = 'CC0 1.0'
SOUNDS = [
    ('ice_break', 'Ice breaks', 'fight', False),
    ('horse_neigh', 'Horse neigh', 'creatures', False),
    ('horse_gallop', 'Horse gallop (soft earth)', 'fight', True),
    ('body_water', 'Body meets water', 'fight', False),
]
def main():
    pack = json.load(open(PACK))
    sounds = pack['sounds']
    removed = []
    for name, title, set_id, loop in SOUNDS:
        files = [f'found/{name}.wav'] + [f'found/{name}-{k}.wav' for k in range(1, 5)]
        for f in files:
            p = os.path.join(FOUND, f.split('/', 1)[1])
            if not os.path.exists(p):
                raise SystemExit(f'missing found file: {p}')
        e = {'name': name, 'title': title, 'set': set_id, 'found': files}
        if loop: e['loop'] = True
        e.update({'calm': True, 'source': SOURCE, 'licence': LICENCE})
        idx = [i for i, s in enumerate(sounds) if s.get('name') == name]
        if idx:
            sounds[idx[0]] = e
        else:
            sounds.append(e)
        for pat in [name] + [f'{name}_v{k}' for k in range(1, 5)]:
            fp = os.path.join(PATCHES, pat + '.json')
            if os.path.exists(fp):
                os.remove(fp); removed.append(pat + '.json')
    with open(PACK, 'w') as f:
        json.dump(pack, f, indent=1); f.write('\n')
    print('removed patches:', len(removed), removed)
    print('pack sounds', len(sounds))
    left = sorted(os.path.basename(p) for p in glob.glob(os.path.join(PATCHES, '*.json'))
                  if os.path.basename(p).startswith(('ice_break', 'horse_neigh', 'horse_gallop', 'body_water')))
    print('made patches left for the four:', left)
if __name__ == '__main__':
    main()
