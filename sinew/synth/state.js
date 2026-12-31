// Shared state and small helpers of the synth plugin. The app sends messages through calls and events; the
// analysers' frames go back as Live events for Blood's painters, so nothing else reads them.

export const SR = 48000
// The instruments in the engine's order (the same ids as instruments.blood's table).
export const MAXI = 64
export const INSTRUMENTS = ['piano', 'strings', 'clarinet', 'flute', 'vibes', 'harp', 'bass', 'guitar', 'brushes', 'frame', 'taiko', 'waterphone', 'lute', 'recorder', 'dulcimer', 'hurdygurdy', 'shawm', 'bells', 'choir', 'horns', 'cello', 'greatbell', 'growl']
export const clamp = (x, a, b) => (x < a ? a : x > b ? b : x)
export const clamp01 = (x) => (x < 0 ? 0 : x > 1 ? 1 : x)

/** Everything the plugin keeps while the page lives. */
export const S = {
  host: null,
  piece: null, // the plan's piece: { title, subtitle, length, scenes: [{ name, about, color, bpm, bpb, bars, start, dur, frames, stems }], caps, capCount, placements, engineScore, export }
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
  // Each instrument's decided gain node value (level, mute and solo folded in by the app, in Blood).
  gains: Array.from({ length: MAXI }, () => 1),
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
  // How the synth is doing: how many part renders
  // were asked of the engine (so a check can see that a control change renders only what changed).
  perf: { fps: 0, drawMs: 0, partsRendered: 0 },
  // The Foundry's sounds: the manifest, its sounds by name, decoded buffers, WAV bytes, waveform peaks, and what is
  // sounding now (name -> { at, dur } in performance milliseconds).
  sounds: null,
  soundByName: new Map(),
  soundIndex: new Map(),
  soundBytes: new Map(),
  soundBuffers: new Map(),
  soundNow: new Map(),
  soundBus: null,
  // Capture: the sound being turned into an instrument (its take and learned body) while the New instrument panel is open.
  capture: { take: null, learned: null, recorder: null, stream: null },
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
  const inst = Array.from({ length: MAXI }, (_, i) => {
    const gain = ctx.createGain()
    gain.gain.value = S.gains[i] !== undefined ? S.gains[i] : 1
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
  return S.audio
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

