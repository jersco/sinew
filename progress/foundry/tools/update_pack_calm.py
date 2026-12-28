#!/usr/bin/env python3
"""Add the calm set to pack.json: eight soft blows (pack soft stage), four touches and battle_calm."""
import os, json
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
PACK = os.path.join(ROOT, 'sinew', 'foundry', 'pack.json')
SOFT = [('sword_clash', 7, 8, .30, 1.0), ('shield_block', 6, 13, .26, 1.0), ('armor_hit', 6, 13, .24, 1.0),
        ('sword_flesh', 8, 8, .26, 1.0), ('bone_break', 5, 17, .18, 1.0), ('bow_shot', 5, 6, .24, 1.0),
        ('arrow_hit', 5, 6, .24, 1.0), ('body_fall', 9, 6, .50, .9)]
TITLES = {'sword_clash': 'Sword clash (soft)', 'shield_block': 'Shield block (soft)', 'armor_hit': 'Armor hit (soft)',
          'sword_flesh': 'Sword flesh (soft)', 'bone_break': 'Bone break (soft)', 'bow_shot': 'Bow shot (soft)',
          'arrow_hit': 'Arrow hit (soft)', 'body_fall': 'Body fall (soft)'}
def main():
    pack = json.load(open(PACK))
    by = {s['name']: s for s in pack['sounds']}
    for src, ms, cut, ln, w in SOFT:
        n = src + '_soft'
        e = {'name': n, 'title': TITLES[src], 'set': by[src]['set'], 'from': src,
             'soft': {'attack_ms': ms, 'cut': cut, 'length': ln, 'width': w, 'level': -27}, 'calm': True}
        if n in by: by[n].update(e)
        else: pack['sounds'].append(e); by[n] = e
    for kind in ('wood', 'stone', 'cloth', 'iron'):
        n = 'touch_' + kind
        seeds = [624, 632, 634] if kind == 'cloth' else [601, 602, 603]
        e = {'name': n, 'title': f'Touch: {kind}', 'set': 'city', 'patch': f'patches/touch_{kind}.json',
             'vary': 0.6, 'seeds': seeds, 'calm': True}
        if n in by: by[n].update(e)
        else: pack['sounds'].append(e); by[n] = e
    n = 'battle_calm'
    e = {'name': n, 'title': 'Battle (calm, far)', 'set': 'city', 'patch': 'patches/battle_calm.json',
         'vary': 0.6, 'seeds': [], 'calm': True}
    if n in by: by[n].update(e)
    else: pack['sounds'].append(e); by[n] = e
    with open(PACK, 'w') as f:
        json.dump(pack, f, indent=1); f.write('\n')
    print('pack sounds', len(pack['sounds']))
if __name__ == '__main__':
    main()
