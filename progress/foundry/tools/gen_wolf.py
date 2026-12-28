#!/usr/bin/env python3
"""wolf: a pure howl that swells in from nothing, glides up, holds with a slow waver and falls at the end.
Real wolf howls measure 99 % of their energy in 350..1000 Hz and tone 1.0."""
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
def thump(hz, tau=30.0, am_hz=0.0, am_depth=0.0, vary_pitch=0.0, rebase=1.0):
    # `rebase` is applied through the initial hz curve point instead of per-sample drop
    return {"type": "thump", "hz": hz, "drop": 0.0, "tau": tau, "rise": 0.0006, "am_hz": am_hz, "am_depth": am_depth, "vary_pitch": vary_pitch}
S = 3.8
# main howl: F4 swells in, glides up through A4 to Bb4, holds with a slow waver, then falls back toward F4
main_hz = [[0.0, 349.23], [0.50, 352.0], [0.80, 392.0], [1.15, 440.0], [1.50, 466.16], [1.85, 470.0], [2.20, 464.0],
           [2.55, 470.5], [2.85, 466.16], [3.15, 440.0], [3.40, 392.0], [3.62, 352.0], [3.80, 349.23]]
main_g  = [[0.0, 0.0], [0.06, 0.008], [0.14, 0.035], [0.22, 0.10], [0.30, 0.24], [0.37, 0.48], [0.43, 0.74], [0.50, 0.9], [0.60, 1.0],
           [1.4, 1.0], [1.9, 0.86], [2.4, 0.96], [2.8, 0.84], [3.1, 0.62], [3.35, 0.32], [3.55, 0.11], [3.72, 0.02], [3.80, 0.0]]
# a second voice a hair sharp (a young wolf in the pack), entering a little later and leaving a little sooner
second_hz = [[0.0, 440.0], [0.55, 445.0], [0.9, 493.88], [1.25, 523.25], [1.6, 523.25], [2.0, 527.0], [2.4, 520.0], [2.8, 523.25],
             [3.15, 466.16], [3.45, 392.0], [3.70, 349.23]]
second_g  = [[0.0, 0.0], [0.30, 0.0], [0.45, 0.03], [0.6, 0.12], [0.8, 0.3], [1.0, 0.42], [1.4, 0.46], [2.1, 0.4], [2.7, 0.36],
             [3.0, 0.22], [3.25, 0.1], [3.5, 0.03], [3.7, 0.0], [3.8, 0.0]]
# a low shadow voice an octave below the first part (still above 350 Hz) that lifts the howl as it rises
shadow_hz = [[0.0, 349.23], [0.7, 349.23], [1.2, 392.0], [1.6, 440.0], [2.4, 440.0], [2.8, 466.16], [3.2, 440.0], [3.6, 392.0], [3.8, 349.23]]
shadow_g  = [[0.0, 0.0], [0.25, 0.02], [0.55, 0.12], [0.9, 0.2], [1.5, 0.24], [2.2, 0.2], [2.8, 0.16], [3.2, 0.09], [3.5, 0.03], [3.7, 0.0], [3.8, 0.0]]
patch = {
    "name": "wolf", "seconds": S, "seed": 101, "lufs": -20.0, "set": "creatures", "heavy": False,
    "layers": [
        {"at": 0.0, "gain": main_g, "pan": -0.12, "exciter": thump(main_hz, am_hz=3.6, am_depth=0.14, vary_pitch=0.012)},
        {"at": 0.0, "gain": second_g, "pan": 0.22, "exciter": thump(second_hz, am_hz=4.3, am_depth=0.12, vary_pitch=0.012)},
        {"at": 0.0, "gain": shadow_g, "pan": 0.05, "exciter": thump(shadow_hz, am_hz=2.7, am_depth=0.1, vary_pitch=0.012)},
    ],
    "space": {"room": 0.16, "room_decay": 1.6, "width": 1.5}
}
with open(os.path.join(ROOT, 'sinew', 'foundry', 'patches', 'wolf.json'), 'w') as f:
    json.dump(patch, f, indent=1); f.write('\n')
print('wolf written')
