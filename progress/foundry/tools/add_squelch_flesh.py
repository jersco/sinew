#!/usr/bin/env python3
"""Add the squelch exciter to sword_flesh_heavy and arrow_flesh (their hit_shape shows the wet-splat fault:
almost no 2.5-6 kHz and a drum-like decay). Idempotent: replaces a previous squelch layer with the same key."""
import os, sys, json
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
PATCHES = os.path.join(ROOT, 'sinew', 'foundry', 'patches')

def sq(dur, rate, lo, hi, bright, tail, drive=3.2, bias=0.1):
    return {"type": "squelch", "dur": round(float(dur), 4), "rate": round(float(rate), 2), "lo": round(float(lo), 1),
            "hi": round(float(hi), 1), "bright": round(float(bright), 3), "tail": round(float(tail), 3),
            "drive": round(float(drive), 3), "bias": round(float(bias), 3)}

def add_layer(p, name, cfg):
    p['layers'] = [l for l in p['layers'] if l['exciter'].get('type') != 'squelch' or not l.get('_sq')]
    # store marker? unknown fields are not allowed in patch JSON, so identify by exciter type + at/dur instead
    sqs = [l for l in p['layers'] if l['exciter'].get('type') == 'squelch']
    if sqs:
        p['layers'] = [l for l in p['layers'] if l['exciter'].get('type') != 'squelch']
    l = {"at": round(cfg['at'], 4), "gain": round(cfg['gain'], 3), "pan": 0.0,
         "exciter": sq(cfg['dur'], cfg['rate'], cfg['lo'], cfg['hi'], cfg['bright'], cfg['tail']),
         "dur": round(cfg['layer_dur'], 4), "raw": True}
    if cfg.get('raw', True) is False:
        l.pop('raw')
    p['layers'].append(l)

def apply(target, pattern, cfg, variants=None, extra=None):
    files = [f'{target}.json'] + [v for v in (variants or [])]
    for i, fn in enumerate(files):
        path = os.path.join(PATCHES, fn)
        p = json.load(open(path))
        c = dict(cfg)
        if extra:
            for k, v in extra.get(fn, {}).items():
                c[k] = c[k] * v if k in ('gain',) else c[k] + v
        add_layer(p, fn, c)
        with open(path, 'w') as f: json.dump(p, f, separators=(',', ':')); f.write('\n')

if __name__ == '__main__':
    import gore_flesh_cfg as gc
    # sword_flesh_heavy: canonical only (seed variations use the same patch)
    apply('sword_flesh_heavy', None, gc.SWORD)
    # arrow_flesh: canonical + its 8 variant patches
    apply('arrow_flesh', None, gc.ARROW, variants=[f'arrow_flesh_v{k}.json' for k in range(1, 9)], extra=gc.ARROW_EXTRA)
    print('squelch layers placed')
