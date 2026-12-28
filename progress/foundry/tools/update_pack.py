#!/usr/bin/env python3
"""Update sinew/foundry/pack.json: variant patch lists for the widened hits and the wolf, and the new sounds."""
import os, json
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
PACK = os.path.join(ROOT, 'sinew', 'foundry', 'pack.json')
SEEDS = [1137, 1274, 1411, 1548, 1685, 1822, 2096, 2370]

def variants_for(name):
    out = []
    for k in range(1, 9):
        p = os.path.join(ROOT, 'sinew', 'foundry', 'patches', f'{name}_v{k}.json')
        seed = json.load(open(p))['seed']
        out.append({'patch': f'patches/{name}_v{k}.json', 'seed': seed, 'vary': 0.0})
    return out

def wolf_variants():
    out = []
    for k in range(1, 9):
        p = os.path.join(ROOT, 'sinew', 'foundry', 'patches', f'wolf_{k}.json')
        seed = json.load(open(p))['seed']
        out.append({'patch': f'patches/wolf_{k}.json', 'seed': seed, 'vary': 0.0})
    return out

NEW = [
    ('shield_block', 'Shield block', 'fight'), ('armor_hit', 'Armor hit', 'fight'),
    ('bone_break', 'Bone break', 'fight'), ('blood_splat', 'Blood splat', 'fight'),
    ('body_fall', 'Body fall', 'fight'), ('axe_chop_wood', 'Axe chop wood', 'fight'),
    ('gate_break', 'Gate break', 'fight'), ('footstep_mud', 'Footstep mud', 'fight'),
    ('footstep_stone', 'Footstep stone', 'fight'),
    ('ui_open', 'UI open', 'city'), ('ui_close', 'UI close', 'city'),
    ('ui_confirm', 'UI confirm', 'city'), ('ui_deny', 'UI deny', 'city'),
]

def main():
    pack = json.load(open(PACK))
    byname = {s['name']: s for s in pack['sounds']}
    for n in ('sword_clash', 'sword_flesh', 'arrow_hit', 'arrow_flesh', 'build_place_small'):
        s = byname[n]; s.pop('seeds', None); s['variants'] = variants_for(n)
    s = byname['wolf']; s.pop('seeds', None); s['variants'] = wolf_variants()
    for n, title, set_id in NEW:
        if n in byname:
            s = byname[n]; s['title'] = title; s['set'] = set_id
        else:
            s = {'name': n, 'title': title, 'set': set_id, 'patch': f'patches/{n}.json', 'vary': 0.6, 'seeds': SEEDS}
            pack['sounds'].append(s); byname[n] = s
    with open(PACK, 'w') as f:
        json.dump(pack, f, indent=1); f.write('\n')
    print('pack sounds', len(pack['sounds']))
if __name__ == '__main__': main()
