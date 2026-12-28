# Piano v3 fit (smooth curves over the keyboard)

- `piano_v3_tables.json`: the per-note tables in sinew/engine/piano.blood after the fit, with
  VEL_SENS[A4]=0.9 and T60_AFTER[A6]=12.0/12.6-era final values (see piano.blood for the truth).
- `piano_v3_curves.json`: the 60-61 global curve numbers the tables were built from
  (16 voicing parameters, each 2-6 control points over pitch, plus five board parameters).
- `smooth.mjs`, `fit_smooth.mjs`, `sim.mjs`, `real.json`: a faster JS port of engine body + piano
  used to fit one smooth set of parameter curves to A1-A6 only, with D3, F4 and C5 held out.
  Board: wood 0.774, shape -0.25, seed 46, low-pass 1769 Hz, low-frequency shelf 6.0 @ 300 Hz,
  radiation high-pass 68.9 Hz (fourth order), 5% direct, 12% from common to own L/R (0.88 hc + 0.475 hl/hr).
