// Shared state and small helpers of the synth plugin. The app sends messages through calls and events; the views
// (scopes, stems) read the analysers straight from here, so nothing goes through the app at 60 frames a second.

export const SR = 48000
export const TAU = Math.PI * 2
export const MINUS_ONE_DB = Math.pow(10, -1 / 20)
// The instrument table. The one source is instruments.blood; look.blood sends it to the canvases at boot as
// `palette().inst` (and `setLook` fills the table below). These are the givens until it arrives.
export const MAXI = 64
export const INSTRUMENTS = ['piano', 'strings', 'clarinet', 'flute', 'vibes', 'harp', 'bass', 'guitar', 'brushes', 'frame', 'taiko', 'waterphone']
export const INSTRUMENT_NAMES = ['Concert piano', 'Strings', 'Bass clarinet', 'Boehm flute', 'Vibraphone', 'Concert harp', 'Upright bass', 'Noir guitar', 'Brushes & rain', 'Frame & snare', 'Taiko & thunder', 'Waterphone']
const DEFAULT_CONTROLS = [
  [['felt', 'Bare', 'Half felt', 'Felted'], ['pedal', 'Dry', 'Half pedal', 'Pedalled']],
  [['bridge', 'Sul tasto', 'Ordinario', 'Ponticello'], ['pressure', 'Light', 'Even', 'Pressed'], ['vibrato', 'Still', 'Light vibrato', 'Vibrato']],
  [['breath', 'Pure', 'Breathy', 'Breathy'], ['growl', 'Pure', 'Growl', 'Growl']],
  [['air', 'Pure', 'Airy', 'Airy'], ['flutter', 'Plain', 'Flutter', 'Flutter']],
  [['mallet', 'Soft', 'Medium', 'Hard'], ['motor', 'Still', 'Spinning', 'Spinning']],
  [['place', 'Mid', 'Mid', 'Edge'], ['harmonic', 'Open', 'Harmonic', 'Harmonic']],
  [['mute', 'Open', 'Half mute', 'Palm mute'], ['bow', 'Plucked', 'Bowed', 'Bowed']],
  [['mute', 'Open', 'Half mute', 'Palm mute'], ['drive', 'Clean', 'Driven', 'Driven']],
  [['rain', 'Dry', 'Rain', 'Rain'], ['stiff', 'Loose', 'Stiff', 'Stiff']],
  [['tension', 'Low', 'Tight', 'Tight'], ['wires', 'Dry', 'Wires', 'Wires']],
  [['size', 'Tight', 'Deep', 'Deep'], ['hit', 'Soft', 'Hard hit', 'Hard hit']],
  [['tilt', 'Flat', 'Tilted', 'Tilted'], ['bow', 'Plucked', 'Bowed', 'Bowed']],
]
const DEFAULT_PADS = [
  [], [], [], [], [], [], [], [],
  [{ key: 97, hint: 'A', name: 'Tap', note: 36 }, { key: 115, hint: 'S', name: 'Sweep', note: 38 }, { key: 100, hint: 'D', name: 'Rain', note: 42 }],
  [{ key: 97, hint: 'A', name: 'Frame drum', note: 36 }, { key: 115, hint: 'S', name: 'Snare', note: 38 }, { key: 100, hint: 'D', name: 'Rimshot', note: 37 }, { key: 102, hint: 'F', name: 'Block', note: 76 }],
  [{ key: 97, hint: 'A', name: 'Low drum', note: 36 }, { key: 115, hint: 'S', name: 'High drum', note: 38 }, { key: 100, hint: 'D', name: 'Rim', note: 41 }, { key: 102, hint: 'F', name: 'Thunder', note: 48 }],
  [],
]
export const GLASS12 = ['8fa3c4', 'b23a48', 'b5583a', '5f9c86', '8b6bb8', 'c2a14d', 'a8703c', '7f8f4e', '6f93a8', 'b9a68c', '9e2233', '3f7f86']
/** The instrument table: [{ id, name, glass, controls: [{name, lo, mid, hi}], pads: [{key, hint, name, note}], range }]. */
export const INST_TABLE = INSTRUMENTS.map((id, i) => ({
  id, name: INSTRUMENT_NAMES[i], glass: GLASS12[i],
  controls: (DEFAULT_CONTROLS[i] || []).map((c) => ({ name: c[0], lo: c[1], mid: c[2], hi: c[3], v: 0.5 })),
  pads: DEFAULT_PADS[i] || [], range: '',
}))
// The look (colours, hairlines, type faces, the instrument table) is written once, in look.blood and instruments.blood,
// and sent here at boot as JSON (`synth.Call.Look`). P holds it; these are the goth defaults until it arrives.
export const P = {
  ground: '070609', panel: '0c0a0e', panelDeep: '090709', lead: '2a2127', leadHi: '4a3a42',
  bone: 'e2d9cb', ash: '857d78', ashDim: '746c69', blood: 'c41e2c', oxblood: '3a0a12', candle: 'f0b66a', inkDark: '140507',
  display: 'Grenze Gotisch', hair: 1.0,
  glass: GLASS12.slice(),
}
let glassRgb = null

/** Takes the palette from look.blood (and with it the instrument table from instruments.blood): the same colours,
 *  hairlines, type and instruments the Blood UI draws with. */
export function setLook(json) {
  try {
    const j = JSON.parse(json)
    Object.assign(P, j)
    if (Array.isArray(j.inst) && j.inst.length) {
      INST_TABLE.length = 0
      INSTRUMENTS.length = 0
      INSTRUMENT_NAMES.length = 0
      for (const it of j.inst) {
        INST_TABLE.push({ id: it.id, name: it.name, glass: it.glass, controls: it.controls || [], pads: it.pads || [], range: it.range || '' })
        INSTRUMENTS.push(it.id)
        INSTRUMENT_NAMES.push(it.name)
      }
      P.glass = j.inst.map((it) => it.glass)
    }
    glassRgb = P.glass.map((h) => rgbOf(h))
    return true
  } catch { return false }
}

/** Instrument `i`'s stained-glass colour as [r, g, b]. */
export function glassOf(i) {
  if (!glassRgb) glassRgb = P.glass.map((h) => rgbOf(h))
  return glassRgb[i] || glassRgb[0] || [133, 125, 120]
}

export const clamp = (x, a, b) => (x < a ? a : x > b ? b : x)
export const clamp01 = (x) => (x < 0 ? 0 : x > 1 ? 1 : x)
export const rgbOf = (hex) => {
  const n = parseInt(String(hex || '5aa9e6').replace(/[^0-9a-fA-F]/g, '').padEnd(6, '0').slice(0, 6), 16) >>> 0
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255]
}
export const rgba = (c, a) => `rgba(${c[0]},${c[1]},${c[2]},${a})`
export const lighten = (c, t) => [Math.round(c[0] + (255 - c[0]) * t), Math.round(c[1] + (255 - c[1]) * t), Math.round(c[2] + (255 - c[2]) * t)]
export const mixRgb = (a, b, t) => [Math.round(a[0] + (b[0] - a[0]) * t), Math.round(a[1] + (b[1] - a[1]) * t), Math.round(a[2] + (b[2] - a[2]) * t)]
export const pad2 = (n) => (n < 10 ? '0' + n : '' + n)
export const reducedMotion = () => typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches

/** Everything the plugin keeps while the page lives. */
export const S = {
  host: null,
  look: false, // whether look.blood's palette has arrived
  scoreText: '',
  piece: null, // { title, subtitle, seed, room, scenes: [{ name, about, color, bpm, bpb, bars, start, dur, parts: [{ instrument, index, part }] , frames }], total }
  status: 'empty', // empty | loading | ready | failed
  total: 0,
  pos: 0,
  playing: false,
  loop: -1,
  loopStart: 0,
  loopDur: 0,
  loopFrom: 0,
  startPos: 0,
  startCtx: 0,
  mixGain: 1, // the piece's one gain: min(1, 0.89 / peak of the whole mix)
  peak: 0, // the raw peak of the summed parts, before that gain
  liveGain: 1, // what the master gain is set to now: mixGain, or 1 while a loop (already normalised) plays
  levels: Array.from({ length: MAXI }, () => 1),
  mutes: Array.from({ length: MAXI }, () => false),
  solos: Array.from({ length: MAXI }, () => false),
  // Rendered parts of the piece in play: "s:i" -> { key, scene, instrument, start, frames, dur, left, right }
  buffers: new Map(),
  // Content cache of rendered parts: key -> { left, right, frames }. A part whose content did not change is not
  // rendered again.
  cache: new Map(),
  cacheBytes: 0,
  cacheLimit: 640 * 1024 * 1024,
  // AudioBuffers made from cached parts, keyed by content key.
  audioBuffers: new Map(),
  // Loop buffers by scene: scene -> Map(instrument -> { left, right, frames })
  loops: new Map(),
  loopAll: new Map(),
  audio: null, // AudioContext and nodes, made at the first sound
  sources: [],
  notes: new Set(),
  ticker: 0,
  rendering: { done: 0, total: 0 },
  wake: null,
  scope: { cur: new Float32Array(72), cap: new Float32Array(72), hold: new Float32Array(72), ready: false },
  stemPeak: Array.from({ length: MAXI }, () => ({ at: 0, hold: 0 })),
  // How the views are doing: frames a second, the milliseconds one frame's drawing took, and how many part renders
  // were asked of the engine (so a check can see that a control change renders only what changed).
  perf: { fps: 0, drawMs: 0, partsRendered: 0 },
  // The Foundry's sounds: the manifest, its sounds by name, decoded buffers, WAV bytes, waveform peaks, and what is
  // sounding now (name -> { at, dur } in performance milliseconds).
  sounds: null,
  soundByName: new Map(),
  soundBytes: new Map(),
  soundPeaks: new Map(),
  soundPeaksBusy: new Set(),
  soundBuffers: new Map(),
  soundNow: new Map(),
  soundBus: null,
  // A control changed while the music plays: the newest ask per instrument, rendered once the slider rests a moment.
  liveAsk: new Map(),
  liveTimer: 0,
  // Capture: the sound being turned into an instrument (its take and learned body) while the New instrument panel is open.
  capture: { take: null, learned: null, recorder: null, stream: null },
  capSeq: 0,
}

/** The studio's own debug handle, for a browser's console and for checking a build. */
if (typeof window !== 'undefined') window.__sinew = S

/** Says an event to the app. */
export function emit(event) {
  if (S.host) S.host.emit(event)
}

/** A soft limiter curve for the live path: identity up to 0.9, then a tanh shoulder that never passes 0.976. */
function softLimitCurve() {
  const n = 4097, curve = new Float32Array(n), thr = 0.9, rest = 1 - thr
  for (let i = 0; i < n; i++) {
    const x = (i / (n - 1)) * 2 - 1, a = Math.abs(x)
    curve[i] = a <= thr ? x : Math.sign(x) * (thr + rest * Math.tanh((a - thr) / rest))
  }
  return curve
}

/** The AudioContext, and the pieces' chain: source -> instrument gain (level, mute, solo) -> analyser -> master (the
 *  piece's gain) -> soft limiter -> out. */
export function audio() {
  if (S.audio) return S.audio
  const AC = typeof window !== 'undefined' && (window.AudioContext || window.webkitAudioContext)
  if (!AC) return null
  const ctx = new AC({ latencyHint: 'interactive' })
  // The piece's one gain sits on the master. After it, on the live path only, a soft limiter catches live notes
  // stacked on the mix; below 0.9 it is the identity, so the mix itself passes untouched (0.89 peak at most).
  const master = ctx.createGain()
  master.gain.value = S.loop >= 0 ? 1 : S.mixGain
  S.liveGain = master.gain.value
  const limiter = ctx.createWaveShaper()
  limiter.curve = softLimitCurve()
  limiter.oversample = 'none'
  master.connect(limiter)
  limiter.connect(ctx.destination)
  // True stereo for the two scope waveforms: one analyser for the left channel and one for the right.
  const split = ctx.createChannelSplitter(2)
  master.connect(split)
  const scopeL = ctx.createAnalyser()
  const scopeR = ctx.createAnalyser()
  for (const a of [scopeL, scopeR]) {
    a.fftSize = 2048
    a.smoothingTimeConstant = 0.8
    a.minDecibels = -100
    a.maxDecibels = -6
  }
  split.connect(scopeL, 0)
  split.connect(scopeR, 1)
  const inst = Array.from({ length: MAXI }, () => {
    const gain = ctx.createGain()
    gain.gain.value = 1
    const analyser = ctx.createAnalyser()
    analyser.fftSize = 2048
    analyser.smoothingTimeConstant = 0.74
    analyser.minDecibels = -100
    analyser.maxDecibels = -6
    gain.connect(analyser)
    analyser.connect(master)
    return { gain, analyser }
  })
  S.audio = { ctx, master, limiter, scopeL, scopeR, inst }
  applyGains()
  return S.audio
}

/** What each instrument's gain is now: its level, silent when muted or when something else is soloed. */
export function applyGains() {
  const a = S.audio
  if (!a) return
  const soloing = S.solos.slice(0, SLOTS()).some(Boolean)
  for (let i = 0; i < SLOTS(); i++) {
    const audible = !S.mutes[i] && (!soloing || S.solos[i])
    const target = audible ? clamp01(S.levels[i]) : 0
    a.inst[i].gain.gain.setTargetAtTime(target, a.ctx.currentTime, 0.012)
  }
}

/** How many instruments can sound now: the table's, plus one for each instrument learned from a sound in the piece. */
export function SLOTS() { return INSTRUMENTS.length + ((S.piece && S.piece.capCount) || 0) }

/** Where playback is right now, from the AudioContext's clock. */
export function livePos() {
  if (!S.playing) return S.pos
  const a = S.audio
  if (!a) return S.pos
  const el = Math.max(0, a.ctx.currentTime - S.startCtx)
  if (S.loop >= 0 && S.loopDur > 0) return S.loopStart + ((S.loopFrom + el) % S.loopDur)
  return Math.min(S.total, S.startPos + el)
}

/** The scene playing at `pos` (or the looped one). */
export function sceneAt(pos) {
  const p = S.piece
  if (!p || !p.scenes.length) return 0
  if (S.loop >= 0 && S.loop < p.scenes.length) return S.loop
  for (let i = p.scenes.length - 1; i >= 0; i--) if (pos >= p.scenes[i].start - 1e-6) return i
  return 0
}

/** A file name made from the title: "Night Watch" -> "night_watch". */
export function slug(text, fallback = 'sinew') {
  const s = String(text || '').toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(/^_+|_+$/g, '')
  return s || fallback
}
