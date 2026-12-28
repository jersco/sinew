SWORD = dict(at=0.093, gain=2.4, dur=0.62, rate=240, lo=340, hi=1550, bright=2.5, tail=0.50, layer_dur=0.70)
ARROW = dict(at=0.006, gain=1.8, dur=0.55, rate=230, lo=340, hi=1550, bright=2.5, tail=0.48, layer_dur=0.61)
ARROW_EXTRA = {f'arrow_flesh_v{k}.json': {'gain': g} for k, g in zip(range(1,9),[0.78,0.92,1.15,0.86,1.28,0.82,1.06,1.20])}
