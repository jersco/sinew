// Sinew's synth plugin, web side. Calls come from Blood as declared in synth.blood; views are canvases drawn from the
// analysers in views.js. Renders with engine.wasm in a pool of workers, plays with Web Audio, exports WAV and zip.
import { Failure } from 'blood'
import { S, SR, INSTRUMENTS, INST_TABLE, MAXI, clamp, clamp01, emit, audio, applyGains, livePos, sceneAt, slug, setLook } from './state.js'
import { bootPool, runJob, stopPool, poolSize } from './pool.js'
import { scopeView, stemView, timelineView, groundView, strandView, soundView, rollView, waveView, soundBytes, wake, wakeSounds } from './views.js'

// ---------------------------------------------------------------------------------------------------------------
// The score, read for timing and part content
// ---------------------------------------------------------------------------------------------------------------

const PART_FIELDS = ['instrument', 'gain', 'pan', 'controls', 'notes']

const DEFAULT_CONTROL_NAMES = [['felt', 'pedal'], ['bridge', 'pressure', 'vibrato'], ['breath', 'growl'], ['air', 'flutter'], ['mallet', 'motor'], ['place', 'harmonic'], ['mute', 'bow'], ['mute', 'drive'], ['rain', 'stiff'], ['tension', 'wires'], ['size', 'hit'], ['tilt', 'bow']]
/** The control names of instrument `inst` in engine order, from the table look.blood sent (the defaults until then). */
function controlNamesOf(inst) {
  const t = INST_TABLE[inst]
  if (t && Array.isArray(t.controls) && t.controls.length) return t.controls.map((c) => c.name)
  return DEFAULT_CONTROL_NAMES[inst] || []
}

/** The one transposition from a written key to the body note Capture plays: body note = key + (root - home). */
function capTranspose(cap, keyMidi) {
  const root = Number(cap && cap.body && cap.body.root) || 0
  const home = cap && cap.homeKey !== undefined && Number.isFinite(Number(cap.homeKey)) && Number(cap.homeKey) > 0 ? Number(cap.homeKey) : root
  return keyMidi + (root - home)
}

/** The scored notes of a learned part as Capture notes: beats -> seconds through the scene tempo, keys -> body notes. */
function capNotesJsonOf(cap, tempo) {
  const t = tempo || { bpm: 100, pts: [] }
  return JSON.stringify(cap.notes.map((n) => {
    const b0 = Number(n[0]), b1 = b0 + Number(n[1])
    const t0 = tempoSeconds(t, b0), t1 = tempoSeconds(t, b1)
    return [t0, t1 - t0, capTranspose(cap, Number(n[2])), Number(n[3])]
  }))
}

/** A scene's tempo: its bpm and optional piecewise-linear points [[beat, bpm], ...], as the engine reads them
 *  (f32 values, bpm linear in beats between points, constant outside them). */
function readTempo(sc) {
  const bpm = Math.fround(Number(sc.bpm) || 100)
  const pts = []
  if (Array.isArray(sc.tempo)) {
    for (const p of sc.tempo) {
      if (!Array.isArray(p) || p.length < 2) continue
      const beat = Number(p[0]), v = Number(p[1])
      if (Number.isFinite(beat) && Number.isFinite(v) && v > 0) pts.push([Math.fround(beat), Math.fround(v)])
    }
  }
  pts.sort((a, b) => a[0] - b[0])
  return { bpm, pts }
}

function segSeconds(a, e, va, vb, bEnd) {
  const span = bEnd - a
  if (span <= 0 || e <= a) return 0
  const k = (vb - va) / span
  if (Math.abs(k) < 1e-12) return 60 * (e - a) / va
  const re = va + k * (e - a)
  return (60 / k) * Math.log(re / va)
}

/** Seconds from beat 0 to `beat` under a scene's tempo (the integral of 60 / bpm), as the engine computes it. */
function tempoSeconds(t, beat) {
  const pts = t.pts
  if (!pts.length) return beat * (60 / t.bpm)
  if (beat <= 0) return 0
  const v0 = pts[0][1], b0 = pts[0][0]
  if (beat <= b0) return 60 * beat / v0
  let total = 60 * b0 / v0
  let curB = b0, curV = v0
  for (let i = 1; i < pts.length; i++) {
    const nb = pts[i][0], nv = pts[i][1]
    const to = beat < nb ? beat : nb
    if (to > curB) total += segSeconds(curB, to, curV, nv, nb)
    if (beat <= nb) return total
    curB = nb; curV = nv
  }
  if (beat > curB) total += 60 * (beat - curB) / curV
  return total
}

function readPiece(text) {
  const j = JSON.parse(text)
  const scenes = []
  const caps = []
  let frameAt = 0
  const src = Array.isArray(j.scenes) ? j.scenes : []
  for (let i = 0; i < src.length; i++) {
    const s = src[i] || {}
    const tempo = readTempo(s)
    const bpm = tempo.bpm
    const bpb = Math.fround(Number(s.beats_per_bar) || 4)
    const bars = Number(s.bars) || 0
    // A scene's length follows its tempo curve (bpm alone when it has none), in whole frames, as the engine's
    // Scene.frames does; scene starts are the sum of those frames.
    const frames = Math.round(tempoSeconds(tempo, bars * bpb) * SR)
    const dur = frames / SR
    const start = frameAt / SR
    const parts = []
    const stems = INSTRUMENTS.map(() => ({ on: false, c0: 0.5, c1: 0.5, c2: 0.5 }))
    for (let k = 0; k < (Array.isArray(s.parts) ? s.parts.length : 0); k++) {
      const p = s.parts[k]
      if (!p || typeof p !== 'object') continue
      if (p.instrument === 'captured') {
        // An instrument learned from a sound: its body travels inside the score, and Capture renders it.
        if (caps.length >= MAXI - INSTRUMENTS.length) {
          throw new Error('This score has too many captured parts: the audio graph has ' + MAXI + ' places and only ' + (MAXI - INSTRUMENTS.length) + ' of them are left for captured parts.')
        }
        const slot = INSTRUMENTS.length + caps.length
        const body = p.body && typeof p.body === 'object' ? p.body : {}
        const homeN = Number(p.home)
        const cap = {
          slot, id: String(p.id || ('cap' + slot)), name: String(p.name || ('Captured ' + (caps.length + 1))), color: String(p.color || 'b87a4a'),
          body, change: p.change && typeof p.change === 'object' ? p.change : {},
          notes: Array.isArray(p.notes) ? p.notes : [], scene: i, partIndex: k, part: p,
          // Home key saved beside the body: notes in the score are keys; Capture hears them transposed to the body's pitch.
          // Old scores have no home key and keep home = root, which leaves their notes sounding as before.
          home: Number.isFinite(homeN) && homeN > 0 ? homeN : null,
          hasNote: typeof p.has_note === 'boolean' ? p.has_note : null,
        }
        caps.push(cap)
        parts.push({ instrument: slot, cap: caps.length - 1, index: k, part: p })
        continue
      }
      const instrument = INSTRUMENTS.indexOf(p.instrument)
      if (instrument < 0) continue
      parts.push({ instrument, index: k, part: p })
      // Where each control starts in this scene, for the words on the card.
      if (stems[instrument].on) continue
      const st = stems[instrument]
      st.on = true
      if (p.controls && typeof p.controls === 'object') {
        for (const name of Object.keys(p.controls)) {
          const slot = controlNamesOf(instrument).indexOf(name)
          const line = p.controls[name]
          if (slot < 0 || !Array.isArray(line) || !line.length || !Array.isArray(line[0])) continue
          const v = Number(line[0][1])
          if (Number.isFinite(v)) st['c' + slot] = clamp01(v)
        }
      }
    }
    scenes.push({ index: i, name: String(s.name ?? 'Scene ' + (i + 1)), about: String(s.about ?? ''), color: String(s.color ?? '8fa3c4'), bpm, tempo, bpb, bars, start, dur, parts, stems, frames })
    frameAt += frames
  }
  const t = frameAt / SR
  const piece = { title: String(j.title ?? 'Untitled'), subtitle: String(j.subtitle ?? ''), seed: j.seed ?? 0, room: j.room ?? null, scenes, caps, capCount: caps.length, length: t }
  // What each captured body needs to render, worked out once: its notes as [[at_s, dur_s, midi, vel], ...] at the
  // scene's tempo, and its change JSON.
  for (const cap of caps) {
    const sc = scenes[cap.scene]
    const tempo = sc ? sc.tempo : { bpm: 100, pts: [] }
    cap.root = Number(cap.body.root) || 60
    cap.homeKey = cap.home !== null ? cap.home : cap.root
    cap.bodyText = JSON.stringify(cap.body)
    // The one place key notes become body notes: body note = key + (root - home); beats become seconds through the
    // scene's tempo curve (its bpm when it has none).
    cap.notesJson = capNotesJsonOf(cap, tempo)
    cap.changeJson = JSON.stringify(cap.change || {})
    cap.key = JSON.stringify(['cap', sc ? sc.tempo : null, cap.body, cap.change || {}, cap.notes, cap.homeKey])
  }
  return piece
}

/** The score as the engine sees it: captured parts (which only Capture renders) are left out of it. */
function stripCaptured(text) {
  if (!text.includes('"captured"')) return text
  try {
    const j = JSON.parse(text)
    for (const sc of j.scenes || []) if (sc && Array.isArray(sc.parts)) sc.parts = sc.parts.filter((p) => !(p && p.instrument === 'captured'))
    return JSON.stringify(j)
  } catch { return text }
}

/** The captured body rendered for one part: [at_s, dur_s, midi, vel] notes at its scene tempo. */
function capJobArgs(cap) { return { body: cap.bodyText, notes: cap.notesJson, change: cap.changeJson } }

/** Which captured part sits at slot (INSTRUMENTS.length + ordinal) in the score object. */
function locateCapture(j, slot) {
  const want = slot - INSTRUMENTS.length
  if (want < 0) return null
  let seen = 0
  for (const sc of (j && j.scenes) || []) {
    if (!sc || !Array.isArray(sc.parts)) continue
    for (const p of sc.parts) {
      if (p && p.instrument === 'captured') { if (seen === want) return { sc, part: p }; seen++ }
    }
  }
  return null
}

/** The change JSON of a captured instrument, as Capture reads it: only the fields present are kept; a missing field
 *  is the neutral value (size 1, material as recorded, hardness/place 0.5, no dirt, no added attack/release/vibrato). */
function capChange(o) {
  const out = { ...(o || {}) }
  if (out.size !== undefined && Number.isFinite(Number(out.size))) out.size = clamp(Number(out.size), 0.02, 100)
  if (out.material !== undefined && Number.isFinite(Number(out.material))) out.material = Number(out.material) >= 0 ? clamp(Number(out.material), 0, 1) : -1
  if (out.hardness !== undefined && Number.isFinite(Number(out.hardness))) out.hardness = clamp(Number(out.hardness), 0, 1)
  if (out.place !== undefined && Number.isFinite(Number(out.place))) out.place = clamp(Number(out.place), 0, 1)
  if (out.tension !== undefined && Number.isFinite(Number(out.tension))) out.tension = clamp(Number(out.tension), -0.6, 0.8)
  if (out.drive !== undefined && Number.isFinite(Number(out.drive))) out.drive = clamp(Number(out.drive), 0, 1)
  if (out.attack !== undefined && Number.isFinite(Number(out.attack))) out.attack = clamp(Number(out.attack), 0.002, 2)
  if (out.release !== undefined && Number.isFinite(Number(out.release))) out.release = clamp(Number(out.release), 0.003, 3)
  if (out.vibrato !== undefined && Number.isFinite(Number(out.vibrato))) out.vibrato = clamp(Number(out.vibrato), 0, 120)
  if (out.vibrato_hz !== undefined && Number.isFinite(Number(out.vibrato_hz)) && Number(out.vibrato_hz) > 0) out.vibrato_hz = clamp(Number(out.vibrato_hz), 0.5, 12)
  else delete out.vibrato_hz
  return out
}

/** What a part sounds like: everything in the score that changes its samples. Equal keys are never rendered twice. */
function partKey(piece, scene, part) {
  return JSON.stringify([piece.seed, piece.room, scene.tempo, scene.bpb, scene.bars, part.part])
}

// ---------------------------------------------------------------------------------------------------------------
// Load: check, render what changed, place every part on the timeline, work out the mix's one gain
// ---------------------------------------------------------------------------------------------------------------

let loadSeq = 0

/** Puts the part of scene `sc` (one per instrument in a scene) into S.buffers from the cache, and returns its buffer. */
function placePart(piece, sc, instrument, schedule) {
  const slot = sc.index + ':' + instrument
  if (S.piece !== piece) return null
  if (S.buffers.has(slot)) return S.buffers.get(slot)
  let part = null
  for (const p of sc.parts) { if (p.instrument === instrument) { part = p; break } }
  if (!part) return null
  const key = part.cap !== undefined ? piece.caps[part.cap].key : partKey(piece, sc, part)
  const data = S.cache.get(key)
  if (!data || !data.frames) return null
  const startFrame = Math.round(sc.start * SR)
  const b = { key, scene: sc.index, instrument, start: sc.start, startFrame, frames: data.frames, dur: data.frames / SR, left: data.left, right: data.right }
  S.buffers.set(slot, b)
  if (schedule) scheduleAddedBuffer(b)
  return b
}

/** A part whose buffer finished rendering after playback had already started: schedule it where it belongs, or join it
 *  at the playhead when its scene has already begun. */
function scheduleAddedBuffer(b) {
  if (!S.playing || S.loop >= 0 || !S.audio || S.status !== 'ready') return
  const ctx = S.audio.ctx, pos = livePos()
  if (b.start + b.dur <= pos + 0.015) return
  const key = b.scene + ':' + b.instrument
  for (const s of S.sources) if (s.key === key) return
  const when = ctx.currentTime + 0.02 + Math.max(0, b.start - pos)
  const offset = Math.max(0, pos - b.start)
  if (offset >= b.dur - 0.005) return
  startPart(b, when, offset, 1.0, key)
}

/** The piece's length (tail included) and its one mix gain, from the parts that are rendered so far. Exports and
 *  playback share the gain; it is worked out again, with a short ramp, when every part is in. */
function refreshMix(piece) {
  if (S.piece !== piece) return
  let endFrame = 0
  for (const b of S.buffers.values()) endFrame = Math.max(endFrame, b.startFrame + b.frames)
  const totalFrames = Math.max(Math.round(piece.length * SR), endFrame)
  let peak = 0
  if (S.buffers.size) {
    const mixL = new Float32Array(totalFrames)
    const mixR = new Float32Array(totalFrames)
    for (const b of S.buffers.values()) {
      const L = b.left, R = b.right, at = b.startFrame, n = b.frames
      for (let i = 0; i < n && at + i < totalFrames; i++) { mixL[at + i] += L[i]; mixR[at + i] += R[i] }
    }
    for (let i = 0; i < totalFrames; i++) {
      const l = Math.abs(mixL[i]), r = Math.abs(mixR[i])
      if (l > peak) peak = l
      if (r > peak) peak = r
    }
  }
  S.peak = peak
  S.mixGain = peak > 0 ? Math.min(1, 0.89 / peak) : 1
  S.total = totalFrames / SR
  applyMixGain(true)
}

function nowMs() { return (typeof performance !== 'undefined' ? performance.now() : Date.now()) }

async function load({ score }) {
  const seq = ++loadSeq
  const tLoad = nowMs()
  S.perf.loadStart = tLoad
  S.perf.firstReadyMs = null
  S.perf.allReadyMs = null
  S.status = 'loading'
  try {
    await bootPool()
    const stripped = stripCaptured(score)
    const checked = await runJob('check', { score: stripped })
    if (checked.error) throw new Failure('failed', checked.error)
    const piece = readPiece(score)
    if (seq !== loadSeq) return { ready: { seconds: S.total || piece.length } }

    // One job for each distinct part whose content is not in the cache yet.
    const jobs = []
    const seen = new Set()
    const keep = new Set()
    for (const sc of piece.scenes) {
      const doneHere = new Set()
      for (const p of sc.parts) {
        if (doneHere.has(p.instrument)) continue // one part per instrument in a scene
        doneHere.add(p.instrument)
        const key = p.cap !== undefined ? piece.caps[p.cap].key : partKey(piece, sc, p)
        keep.add(key)
        if (!S.cache.has(key) && !seen.has(key)) {
          seen.add(key)
          jobs.push({ key, scene: sc.index, instrument: p.instrument, cap: p.cap, changeJson: p.cap !== undefined ? piece.caps[p.cap].changeJson : null })
        }
      }
    }
    jobs.sort((a, b) => a.scene - b.scene || a.instrument - b.instrument)
    const total = jobs.length
    S.rendering = { done: 0, total }
    if (total > 0) emit({ rendering: { done: 0, total } })

    // Put the new piece in place at once: playback can begin as soon as its first scene's parts are rendered, while
    // the scenes after it render on the workers and join the timeline as they are done.
    stopSources()
    stopTicker()
    S.playing = false
    S.piece = piece
    S.scoreText = score
    S.buffers = new Map()
    S.mixGain = 1
    S.peak = 0
    S.total = piece.length
    S.pos = 0
    S.loopFrom = 0
    S.startPos = 0
    S.audioBuffers = new Map()
    S.loops = new Map()
    S.loopAll = new Map()
    rawLoops.clear()
    loopPreparing.clear()
    S.liveAsk.clear()
    if (S.loop >= 0 && S.loop >= piece.scenes.length) S.loop = -1
    S.startCtx = S.audio ? S.audio.ctx.currentTime : 0
    applyMixGain(true)
    wake()

    // Whatever is already cached for the scenes in order goes in now.
    for (const sc of piece.scenes) {
      const doneHere = new Set()
      for (const p of sc.parts) {
        if (doneHere.has(p.instrument)) continue
        doneHere.add(p.instrument)
        const key = p.cap !== undefined ? piece.caps[p.cap].key : partKey(piece, sc, p)
        if (S.cache.has(key)) placePart(piece, sc, p.instrument, false)
      }
    }

    // Parts of scene 0 that are cached are already placed; only its uncached jobs count down.
    let firstRemaining = jobs.reduce((n, j) => n + (j.scene === 0 ? 1 : 0), 0)
    let firstResolved = false
    let firstResolve, firstReject
    const firstReady = new Promise((res, rej) => { firstResolve = res; firstReject = rej })
    let finalized = false
    const finalize = () => {
      if (finalized) return
      finalized = true
      if (seq !== loadSeq) return
      refreshMix(piece)
      pruneCache(keep)
      S.perf.allReadyMs = nowMs() - tLoad
      S.perf.allReadyAt = nowMs()
    }
    let next = 0
    let lastSaid = 0
    const runOne = async () => {
      for (;;) {
        const at = next++
        if (at >= jobs.length) return
        const job = jobs[at]
        let res
        try {
          res = job.cap !== undefined ? await runJob('capPart', capJobArgs(piece.caps[job.cap])) : await runJob('part', { score: stripped, scene: job.scene, instrument: job.instrument })
        } catch (e) {
          throw new Failure('failed', 'Rendering scene ' + (job.scene + 1) + ', instrument ' + INSTRUMENTS[job.instrument] + ': ' + ((e && e.message) || e))
        }
        if (seq !== loadSeq) return
        S.perf.partsRendered = (S.perf.partsRendered || 0) + 1
        // A learned part whose change was moved while this render ran is rendered again by the change itself; do not
        // put the stale render in the cache.
        const stale = job.cap !== undefined && S.piece === piece && piece.caps[job.cap].changeJson !== job.changeJson
        if (!stale) {
          if (res.frames > 0) {
            const entry = { left: new Float32Array(res.left), right: new Float32Array(res.right), frames: res.frames }
            S.cache.set(job.key, entry)
            S.cacheBytes += res.frames * 8
          } else {
            S.cache.set(job.key, { left: new Float32Array(0), right: new Float32Array(0), frames: 0 })
          }
          if (S.piece === piece) placePart(piece, piece.scenes[job.scene], job.instrument, S.status === 'ready')
        }
        S.rendering.done++
        const now = typeof performance !== 'undefined' ? performance.now() : Date.now()
        if (S.rendering.done === total || now - lastSaid > 70) {
          lastSaid = now
          emit({ rendering: { done: S.rendering.done, total } })
        }
        let saidFirst = false
        if (S.rendering.done === total) {
          if (S.piece === piece) finalize()
          if (!firstResolved) {
            firstResolved = true
            if (S.status !== 'ready') S.status = 'ready'
            if (S.perf.firstReadyMs === null) S.perf.firstReadyMs = nowMs() - tLoad
            saidFirst = true
            firstResolve()
          }
        } else if (job.scene === 0) {
          firstRemaining--
          if (firstRemaining <= 0 && !firstResolved) {
            firstResolved = true
            saidFirst = true
            refreshMix(piece)
            S.status = 'ready'
            S.perf.firstReadyMs = nowMs() - tLoad
            firstResolve()
          }
        }
        if (S.rendering.done === total && firstResolved && !saidFirst && S.piece === piece) emit({ ready: { seconds: S.total } })
      }
    }
    const lanes = Math.max(1, Math.min(poolSize(), total || 1))
    const all = Promise.all(Array.from({ length: lanes }, () => runOne()))
    all.catch((e) => {
      if (seq !== loadSeq) return
      if (!firstResolved) {
        firstResolved = true
        S.status = S.piece === piece ? 'failed' : (S.piece ? 'ready' : 'failed')
        firstReject(e instanceof Failure ? e : new Failure('failed', String((e && e.message) || e)))
      } else {
        emit({ failed: { code: 'failed', words: String((e && e.message) || e) } })
      }
    })
    S.renderPromise = all.then(() => {}, () => {})
    if (firstRemaining <= 0 && !firstResolved) {
      firstResolved = true
      refreshMix(piece)
      S.status = 'ready'
      if (total === 0) finalize()
      if (S.perf.firstReadyMs === null) S.perf.firstReadyMs = nowMs() - tLoad
      firstResolve()
    }
    await firstReady
    if (seq !== loadSeq) return { ready: { seconds: S.total || piece.length } }
    return { ready: { seconds: S.total } }
  } catch (e) {
    if (seq === loadSeq) S.status = S.piece ? 'ready' : 'failed'
    if (e instanceof Failure) throw e
    throw new Failure('failed', String((e && e.message) || e))
  }
}

/** Lets go of cached parts that are not in the piece on screen when the cache is over its limit. */
function pruneCache(keep) {
  if (S.cacheBytes <= S.cacheLimit) return
  for (const [key, entry] of S.cache) {
    if (S.cacheBytes <= S.cacheLimit * 0.75) break
    if (keep.has(key)) continue
    S.cache.delete(key)
    S.cacheBytes -= entry.frames * 8
  }
}

// ---------------------------------------------------------------------------------------------------------------
// Playback
// ---------------------------------------------------------------------------------------------------------------

/** Puts the piece's gain on the master: mixGain for the piece, 1 while a loop plays (the engine already normalised
 *  it). A change, such as after an edit, moves there over 50 ms. */
function applyMixGain(ramp) {
  const target = S.loop >= 0 ? 1 : S.mixGain
  S.liveGain = target
  const a = S.audio
  if (!a) return
  const g = a.master.gain, now = a.ctx.currentTime
  g.cancelScheduledValues(now)
  g.setValueAtTime(ramp ? g.value : target, now)
  if (ramp) g.linearRampToValueAtTime(target, now + 0.05)
}

/** Stops every playing source at once, or fades them out over `fade` seconds first (6 ms) so nothing clicks. */
function stopSources(fade = 0) {
  const a = S.audio
  if (a && fade > 0) {
    const now = a.ctx.currentTime
    for (const s of S.sources) {
      try {
        const gn = s.gain.gain
        gn.cancelScheduledValues(now)
        gn.setValueAtTime(gn.value, now)
        gn.linearRampToValueAtTime(0, now + fade)
        s.src.onended = () => { try { s.src.disconnect() } catch {}; try { s.gain.disconnect() } catch {} }
        s.src.stop(now + fade + 0.012)
      } catch {}
    }
    S.sources = []
    return
  }
  for (const s of S.sources) {
    try { s.src.onended = null; s.src.stop() } catch {}
    try { s.src.disconnect() } catch {}
    try { s.gain.disconnect() } catch {}
  }
  S.sources = []
}

function stopTicker() {
  if (S.ticker) { clearInterval(S.ticker); S.ticker = 0 }
}

function startTicker() {
  stopTicker()
  S.ticker = setInterval(tick, 100)
}

function emitAt(seconds) {
  S.pos = seconds
  emit({ at: { seconds } })
}

function tick() {
  if (!S.playing) return
  const p = livePos()
  if (S.loop < 0 && p >= S.total - 0.004) {
    S.pos = S.total
    stopSources()
    stopTicker()
    S.playing = false
    emitAt(S.total)
    emit('ended')
    wake()
    return
  }
  emitAt(p)
}

function audioBufferOf(key, data) {
  const a = audio()
  // Keys beginning with 'live' are new each time and are never reused, so they are not kept in the map.
  const live = typeof key === 'string' && key.startsWith('live')
  let buf = live ? null : S.audioBuffers.get(key)
  if (!buf) {
    buf = a.ctx.createBuffer(2, data.frames, SR)
    buf.copyToChannel(data.left, 0)
    buf.copyToChannel(data.right, 1)
    if (!live) S.audioBuffers.set(key, buf)
  }
  return buf
}

const FADE = 0.006 // 6 ms: the fade in when playback starts and the fade out on pause and seek

function startPart(b, when, offset, gainValue, key) {
  const a = audio()
  const src = a.ctx.createBufferSource()
  src.buffer = audioBufferOf(b.key, b)
  const g = a.ctx.createGain()
  // Fade in over 6 ms from the exact start, so starting in the middle of the music never clicks.
  g.gain.setValueAtTime(0, when)
  g.gain.linearRampToValueAtTime(gainValue, when + FADE)
  src.connect(g)
  g.connect(a.inst[b.instrument].gain)
  src.start(when, offset)
  S.sources.push({ src, gain: g, key: key || '', frames: true })
}

function playFrom(pos) {
  const a = audio()
  if (!a) return
  if (a.ctx.state === 'suspended') a.ctx.resume().catch(() => {})
  // A short fade out of what was playing (a seek, a restart), never a cut.
  stopSources(0.006)
  stopTicker()
  if (!S.piece || S.status !== 'ready') { S.playing = false; return }
  let from = clamp(Number(pos) || 0, 0, S.total)
  if (S.loop < 0 && from >= S.total - 0.02) from = 0
  S.playing = true
  S.perf.playAskedAt = nowMs()
  S.startCtx = a.ctx.currentTime + 0.03
  S.perf.audioStartAt = S.startCtx
  if (S.loop >= 0) {
    const info = S.piece.scenes[S.loop]
    const start = info ? info.start : 0
    S.loopStart = start
    S.loopFrom = clamp(from - start, 0, Math.max(0, S.loopDur - 0.001))
    S.startPos = from
    S.pos = from
    const bufs = S.loops.get(S.loop)
    if (bufs) {
      const re = rawLoops.get(S.loop)
      const gScale = re && re.piece === S.piece && re.mix ? re.mix.scale : 1
      for (const [instrument, data] of bufs) {
        const src = a.ctx.createBufferSource()
        src.buffer = audioBufferOf('loop:' + S.loop + ':' + instrument, data)
        src.loop = true
        src.loopStart = 0
        src.loopEnd = data.frames / SR
        const g = a.ctx.createGain()
        g.gain.setValueAtTime(0, S.startCtx)
        g.gain.linearRampToValueAtTime(1, S.startCtx + FADE)
        src.connect(g)
        g.connect(a.inst[instrument].gain)
        src.start(S.startCtx, Math.min(S.loopFrom, data.frames / SR - 0.001))
        S.sources.push({ src, gain: g, key: 'loop:' + S.loop + ':' + instrument, frames: false, loopScale: gScale })
      }
    } else {
      const want = S.loop
      prepareLoop(want).then(() => { if (S.playing && S.loop === want && S.loops.get(want)) playFrom(S.pos) }).catch((e) => { if (typeof console !== 'undefined') console.warn('Sinew loop: ' + ((e && e.message) || e)) })
    }
  } else {
    S.startPos = from
    S.pos = from
    for (const b of S.buffers.values()) {
      if (b.start + b.dur <= from + 0.001) continue
      const when = S.startCtx + Math.max(0, b.start - from)
      const offset = Math.max(0, from - b.start)
      startPart(b, when, offset, 1.0, b.scene + ':' + b.instrument)
    }
  }
  startTicker()
  emitAt(S.pos)
  wake()
}

function pause() {
  if (!S.playing) { emitAt(S.pos); return }
  const p = S.loop >= 0 ? livePos() : Math.min(S.total, livePos())
  stopSources(0.006)
  stopTicker()
  S.playing = false
  emitAt(p)
  wake()
}

function seek({ at }) {
  const p = clamp(Number(at) || 0, 0, S.total)
  if (S.playing) {
    if (S.loop >= 0 && S.piece && S.piece.scenes[S.loop]) {
      const info = S.piece.scenes[S.loop]
      playFrom(clamp(p, info.start, info.start + info.dur - 0.001))
    } else playFrom(p)
  } else {
    emitAt(p)
    wake()
  }
}

function level({ instrument, gain }) {
  const i = Math.round(instrument)
  if (i < 0 || i >= MAXI) return
  S.levels[i] = clamp01(Number(gain) || 0)
  applyGains()
}

function mute({ instrument, on }) {
  const i = Math.round(instrument)
  if (i < 0 || i >= MAXI) return
  S.mutes[i] = !!on
  applyGains()
}

function solo({ instrument, on }) {
  const i = Math.round(instrument)
  if (i < 0 || i >= MAXI) return
  S.solos[i] = !!on
  applyGains()
}

// ---------------------------------------------------------------------------------------------------------------
// Loops
// ---------------------------------------------------------------------------------------------------------------

/** The one shared loop peak (engine.PEAK_LIMIT): when the summed folded loop peaks above 0.89, every stem and the
 *  mix are multiplied by 0.89 / peak, so the stems add up exactly to the loop. */
const LOOP_PEAK = 0.89

/** Raw (unscaled) folded loops kept per scene:
 *    scene -> { piece, frames, raw: Map(inst -> {left,right,frames}), pending: Map(inst -> Promise), mix: null | {left,right,frames,scale} }
 *  Each instrument's raw loop is rendered once (sinew_loop_raw through the worker pool, all together; learned bodies
 *  through Capture folded). Scaled copies are made from these, never stored over them, so changing one instrument
 *  renders only that instrument again. */
const rawLoops = new Map()
const loopPreparing = new Map()

/** One instrument's raw loop job (counted in S.perf.loopRawJobs so a check can see only one instrument render). */
function loopRawJob(args) {
  S.perf.loopRawJobs = (S.perf.loopRawJobs || 0) + 1
  return runJob('loopRaw', args)
}

function ensureRawEntry(scene) {
  const piece = S.piece, info = piece.scenes[scene]
  let e = rawLoops.get(scene)
  if (!e || e.piece !== piece) {
    e = { piece, frames: info.frames, raw: new Map(), pending: new Map(), mix: null }
    rawLoops.set(scene, e)
  }
  return e
}

/** Raw loops of every instrument in `scene`: starts the missing ones together in the worker pool, waits for all. */
async function ensureRawLoops(scene) {
  const piece = S.piece, info = piece && piece.scenes[scene]
  if (!info) throw new Error('There is no scene ' + scene + ' to loop.')
  const e = ensureRawEntry(scene)
  const frames = e.frames
  const engineText = stripCaptured(S.scoreText)
  const seen = new Set()
  for (const p of info.parts) {
    if (seen.has(p.instrument)) continue
    seen.add(p.instrument)
    const inst = p.instrument
    if (e.raw.has(inst) || e.pending.has(inst)) continue
    let job
    if (p.cap !== undefined) {
      job = capFull(piece, piece.caps[p.cap]).then((entry) => {
        if (S.piece === piece) e.raw.set(inst, foldToLoop(entry, frames))
      })
    } else {
      job = loopRawJob({ score: engineText, scene, instrument: inst, frames }).then((res) => {
        if (S.piece === piece) e.raw.set(inst, { left: new Float32Array(res.left), right: new Float32Array(res.right), frames: res.frames })
      })
    }
    job = job.then(() => { e.pending.delete(inst) }, (err) => { e.pending.delete(inst); throw err })
    e.pending.set(inst, job)
  }
  if (e.pending.size) await Promise.all([...e.pending.values()])
  if (S.piece !== piece) throw new Error('The score changed while its loop was rendering.')
  computeLoopMix(e)
  return e
}

/** Sums the kept raw loops into one raw mix and finds the shared gain (0.89 / peak when peak > 0.89, else 1). */
function computeLoopMix(e) {
  const frames = e.frames
  const left = new Float32Array(frames), right = new Float32Array(frames)
  for (const b of e.raw.values()) {
    const n = Math.min(frames, b.frames)
    for (let i = 0; i < n; i++) { left[i] += b.left[i]; right[i] += b.right[i] }
  }
  let peak = 0
  for (let i = 0; i < frames; i++) {
    const l = Math.abs(left[i]), r = Math.abs(right[i])
    if (l > peak) peak = l
    if (r > peak) peak = r
  }
  e.mix = { left, right, frames, scale: peak > LOOP_PEAK ? LOOP_PEAK / peak : 1 }
}

/** A scaled copy of a buffer: the kept raw loops are never scaled in place. */
function scaledCopy(b, g) {
  const n = b.frames
  const left = new Float32Array(n), right = new Float32Array(n)
  if (g === 1) { left.set(b.left); right.set(b.right) } else {
    for (let i = 0; i < n; i++) { left[i] = b.left[i] * g; right[i] = b.right[i] * g }
  }
  return { left, right, frames: n }
}

/** The scaled playing buffers of a scene: every instrument's raw loop times the one shared gain. */
function buildLoopMap(e) {
  const g = e.mix ? e.mix.scale : 1
  const map = new Map()
  for (const [inst, b] of e.raw) map.set(inst, scaledCopy(b, g))
  return map
}

/** Puts one instrument's new raw loop into the kept raw loops (no rendering here), recomputes the shared gain and
 *  mix, refreshes the scaled playback map, and cross-fades the playing loop's source for that instrument; if the
 *  shared gain moved, the other playing loop sources' gain is corrected by the same ratio. */
function updateLoopRaw(scene, instrument, rawBuf) {
  const piece = S.piece
  const info = piece && piece.scenes[scene]
  if (!info) return
  let e = rawLoops.get(scene)
  if (!e || e.piece !== piece) {
    e = { piece, frames: info.frames, raw: new Map(), pending: new Map(), mix: null }
    rawLoops.set(scene, e)
  }
  if (!e.mix) { e.raw.set(instrument, rawBuf); return }
  const oldG = e.mix.scale
  e.raw.set(instrument, rawBuf)
  computeLoopMix(e)
  const g = e.mix.scale
  const map = buildLoopMap(e)
  S.loops.set(scene, map)
  S.loopAll.delete(scene)
  if (!(S.playing && S.loop === scene && S.audio)) return
  const ctx = S.audio.ctx, now = ctx.currentTime, key = 'loop:' + scene + ':' + instrument
  for (const s of S.sources) {
    if (s.key !== key) continue
    s.key = ''
    s.retired = true
    try {
      const gn = s.gain.gain
      gn.cancelScheduledValues(now); gn.setValueAtTime(gn.value, now); gn.linearRampToValueAtTime(0, now + 0.035)
      s.src.stop(now + 0.055)
      s.src.onended = () => { try { s.src.disconnect() } catch {}; try { s.gain.disconnect() } catch {} }
    } catch {}
  }
  S.sources = S.sources.filter((s) => !s.retired)
  if (Math.abs(g - oldG) > 1e-9) {
    const prefix = 'loop:' + scene + ':'
    for (const s of S.sources) {
      if (!s.key || !s.key.startsWith(prefix)) continue
      const base = s.loopScale || oldG || 1
      const target = g / base
      try {
        const gn = s.gain.gain
        gn.cancelScheduledValues(now); gn.setValueAtTime(gn.value, now); gn.linearRampToValueAtTime(target, now + 0.035)
      } catch {}
    }
  }
  const data = map.get(instrument)
  if (!data || !data.frames) return
  const buf = ctx.createBuffer(2, data.frames, SR)
  buf.copyToChannel(data.left.subarray(0, data.frames), 0)
  buf.copyToChannel(data.right.subarray(0, data.frames), 1)
  const src = ctx.createBufferSource()
  src.buffer = buf; src.loop = true; src.loopStart = 0; src.loopEnd = data.frames / SR
  const gain = ctx.createGain()
  const when = now + 0.02
  const inLoop = clamp(livePos() - S.loopStart, 0, Math.max(0, S.loopDur - 0.001))
  gain.gain.setValueAtTime(0, when); gain.gain.linearRampToValueAtTime(1, when + FADE)
  src.connect(gain); gain.connect(S.audio.inst[instrument].gain)
  src.start(when, Math.min(inLoop, data.frames / SR - 0.001))
  S.sources.push({ src, gain, key, frames: false, loopScale: g })
  S.liveSwaps = (S.liveSwaps || 0) + 1
  S.perf.controlSwapped = performance.now()
  wake()
}

/** Drops one instrument's kept raw loop (its control changed while not looping): the next loop renders only it. */
function invalidateLoopInstrument(scene, instrument) {
  const e = rawLoops.get(scene)
  if (e && e.piece === S.piece) { e.raw.delete(instrument); e.mix = null }
  S.loops.delete(scene)
  S.loopAll.delete(scene)
}

function prepareLoop(scene) {
  const piece = S.piece
  if (!piece || !piece.scenes[scene]) return Promise.resolve()
  if (S.loops.get(scene)) return Promise.resolve()
  if (loopPreparing.has(scene)) return loopPreparing.get(scene)
  S.loops.set(scene, null)
  const p = ensureRawLoops(scene).then((e) => {
    if (S.piece !== piece) return
    S.loops.set(scene, buildLoopMap(e))
    S.loopDur = e.frames / SR
  }).catch((err) => {
    S.loops.delete(scene)
    throw err
  })
  const settled = p.finally(() => { loopPreparing.delete(scene) })
  loopPreparing.set(scene, settled)
  return settled
}

function loop({ scene }) {
  const want = Math.round(scene)
  if (want < 0) {
    S.loop = -1
    applyMixGain(true)
    if (S.playing) playFrom(S.pos)
    wake()
    return
  }
  if (!S.piece || !S.piece.scenes[want]) { S.loop = -1; return }
  const info = S.piece.scenes[want]
  S.loop = want
  applyMixGain(true)
  S.loopStart = info.start
  S.loopDur = info.frames / SR
  if (S.playing) {
    // Hold the old sound until the loop's buffers are here, then continue inside the loop.
    stopSources()
    stopTicker()
    const at = clamp(S.pos, info.start, info.start + info.dur - 0.001)
    S.loopFrom = clamp(at - info.start, 0, info.dur - 0.001)
    S.startCtx = S.audio ? S.audio.ctx.currentTime + 0.03 : 0
    S.startPos = at
    S.pos = at
    prepareLoop(want).then(() => { if (S.loop === want && S.playing) playFrom(S.pos) }).catch((e) => { if (typeof console !== 'undefined') console.warn('Sinew loop: ' + ((e && e.message) || e)) })
    wake()
  } else {
    S.pos = clamp(S.pos, info.start, info.start + info.dur)
    emitAt(S.pos)
    wake()
  }
}

// ---------------------------------------------------------------------------------------------------------------
// Keyboard notes
// ---------------------------------------------------------------------------------------------------------------

function note({ instrument, midi, velocity, a, b, c }) {
  const inst = Math.round(instrument)
  if (inst < 0 || inst >= INSTRUMENTS.length || !S.status) return
  const au = audio()
  if (!au) return
  if (au.ctx.state === 'suspended') au.ctx.resume().catch(() => {})
  const seconds = inst >= 4 && inst <= 5 || inst === 11 ? 3.6 : inst >= 8 && inst <= 10 ? 2.2 : 3.0
  runJob('note', { instrument: inst, midi: Number(midi), velocity: Number(velocity), seconds, a: Number(a), b: Number(b), c: Number(c) }).then((res) => {
    if (!res.frames) return
    const buf = au.ctx.createBuffer(2, res.frames, SR)
    buf.copyToChannel(new Float32Array(res.left), 0)
    buf.copyToChannel(new Float32Array(res.right), 1)
    const src = au.ctx.createBufferSource()
    src.buffer = buf
    const g = au.ctx.createGain()
    g.gain.value = 0.8
    src.connect(g)
    g.connect(au.inst[inst].gain)
    src.start()
    S.notes.add(src)
    src.onended = () => { S.notes.delete(src); try { g.disconnect() } catch {} }
    wake()
  }).catch(() => {})
}

// ---------------------------------------------------------------------------------------------------------------
// Export: 24-bit WAV, stems as one uncompressed zip
// ---------------------------------------------------------------------------------------------------------------

function mixOf(key) {
  const bufs = [...S.buffers.values()]
  let frames = 0
  for (const b of bufs) frames = Math.max(frames, b.startFrame + b.frames)
  const left = new Float32Array(frames)
  const right = new Float32Array(frames)
  for (const b of bufs) {
    if (key !== 'mix' && b.key !== key) continue
    for (let i = 0; i < b.frames; i++) { left[b.startFrame + i] += b.left[i]; right[b.startFrame + i] += b.right[i] }
  }
  return { left, right, frames }
}

function writeStr(out, at, s) { for (let i = 0; i < s.length; i++) out[at + i] = s.charCodeAt(i) }

/** 24-bit PCM stereo WAV at 48 kHz; loops carry a `smpl` chunk with one forward loop over the whole file. */
function wavBytes(left, right, frames, gain, loop) {
  const dataLen = frames * 6
  const smpl = loop ? 68 : 0
  const out = new Uint8Array(44 + smpl + dataLen)
  const dv = new DataView(out.buffer)
  writeStr(out, 0, 'RIFF')
  dv.setUint32(4, 36 + smpl + dataLen, true)
  writeStr(out, 8, 'WAVE')
  writeStr(out, 12, 'fmt ')
  dv.setUint32(16, 16, true)
  dv.setUint16(20, 1, true) // PCM
  dv.setUint16(22, 2, true) // stereo
  dv.setUint32(24, SR, true)
  dv.setUint32(28, SR * 6, true)
  dv.setUint16(32, 6, true)
  dv.setUint16(34, 24, true)
  let at = 36
  if (loop) {
    writeStr(out, at, 'smpl')
    dv.setUint32(at + 4, 60, true)
    dv.setUint32(at + 8, 0, true) // manufacturer
    dv.setUint32(at + 12, 0, true) // product
    dv.setUint32(at + 16, Math.round(1e9 / SR), true) // sample period, ns
    dv.setUint32(at + 20, 60, true) // MIDI unity note
    dv.setUint32(at + 24, 0, true)
    dv.setUint32(at + 28, 0, true)
    dv.setUint32(at + 32, 0, true)
    dv.setUint32(at + 36, 1, true) // one loop
    dv.setUint32(at + 40, 0, true) // sampler data
    dv.setUint32(at + 44, 0, true) // cue point id
    dv.setUint32(at + 48, 0, true) // forward
    dv.setUint32(at + 52, 0, true) // start
    dv.setUint32(at + 56, Math.max(0, frames - 1), true) // end
    dv.setUint32(at + 60, 0, true)
    dv.setUint32(at + 64, 0, true) // play once, then loop forever
    at += 68
  }
  writeStr(out, at, 'data')
  dv.setUint32(at + 4, dataLen, true)
  at += 8
  const L = left, R = right, g = gain
  for (let i = 0, o = at; i < frames; i++, o += 6) {
    let l = Math.round(clamp(L[i] * g, -1, 1) * 8388607)
    let r = Math.round(clamp(R[i] * g, -1, 1) * 8388607)
    if (l < 0) l += 0x1000000
    if (r < 0) r += 0x1000000
    out[o] = l & 255; out[o + 1] = (l >> 8) & 255; out[o + 2] = (l >> 16) & 255
    out[o + 3] = r & 255; out[o + 4] = (r >> 8) & 255; out[o + 5] = (r >> 16) & 255
  }
  return out
}

const CRC_TABLE = (() => {
  const t = new Uint32Array(256)
  for (let n = 0; n < 256; n++) {
    let c = n
    for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1
    t[n] = c >>> 0
  }
  return t
})()

function crc32(bytes) {
  let c = 0xffffffff
  for (let i = 0; i < bytes.length; i++) c = CRC_TABLE[(c ^ bytes[i]) & 255] ^ (c >>> 8)
  return (c ^ 0xffffffff) >>> 0
}

/** An uncompressed (stored) zip of [{ name, bytes }]. */
function zipBytes(files) {
  const enc = new TextEncoder()
  const now = new Date()
  const time = ((now.getHours() & 31) << 11) | ((now.getMinutes() & 63) << 5) | ((now.getSeconds() >> 1) & 31)
  const date = (((now.getFullYear() - 1980) & 127) << 9) | (((now.getMonth() + 1) & 15) << 5) | (now.getDate() & 31)
  const parts = []
  const central = []
  let offset = 0
  for (const f of files) {
    const name = enc.encode(f.name)
    const crc = crc32(f.bytes)
    const size = f.bytes.length
    const local = new Uint8Array(30 + name.length)
    const dv = new DataView(local.buffer)
    dv.setUint32(0, 0x04034b50, true)
    dv.setUint16(4, 20, true)
    dv.setUint16(6, 0, true)
    dv.setUint16(8, 0, true) // stored
    dv.setUint16(10, time, true)
    dv.setUint16(12, date, true)
    dv.setUint32(14, crc, true)
    dv.setUint32(18, size, true)
    dv.setUint32(22, size, true)
    dv.setUint16(26, name.length, true)
    dv.setUint16(28, 0, true)
    local.set(name, 30)
    parts.push(local, f.bytes)
    const c = new Uint8Array(46 + name.length)
    const cv = new DataView(c.buffer)
    cv.setUint32(0, 0x02014b50, true)
    cv.setUint16(4, 20, true)
    cv.setUint16(6, 20, true)
    cv.setUint16(8, 0, true)
    cv.setUint16(10, 0, true)
    cv.setUint16(12, time, true)
    cv.setUint16(14, date, true)
    cv.setUint32(16, crc, true)
    cv.setUint32(20, size, true)
    cv.setUint32(24, size, true)
    cv.setUint16(28, name.length, true)
    cv.setUint32(42, offset, true)
    c.set(name, 46)
    central.push(c)
    offset += local.length + size
  }
  let centralSize = 0
  for (const c of central) centralSize += c.length
  const end = new Uint8Array(22)
  const ev = new DataView(end.buffer)
  ev.setUint32(0, 0x06054b50, true)
  ev.setUint16(8, files.length, true)
  ev.setUint16(10, files.length, true)
  ev.setUint32(12, centralSize, true)
  ev.setUint32(16, offset, true)
  const out = new Uint8Array(offset + centralSize + 22)
  let at = 0
  for (const p of parts) { out.set(p, at); at += p.length }
  for (const c of central) { out.set(c, at); at += c.length }
  out.set(end, at)
  return out
}

function download(bytes, name, type) {
  const blob = new Blob([bytes], { type })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = name
  a.rel = 'noopener'
  a.style.display = 'none'
  document.body.append(a)
  a.click()
  a.remove()
  setTimeout(() => URL.revokeObjectURL(url), 60000)
}

/** A captured body rendered whole for one part (cached by its content key). */
async function capFull(piece, cap) {
  if (S.cache.has(cap.key)) return S.cache.get(cap.key)
  const res = await runJob('capPart', capJobArgs(cap))
  const entry = { left: new Float32Array(res.left), right: new Float32Array(res.right), frames: res.frames }
  S.cache.set(cap.key, entry)
  S.cacheBytes += res.frames * 8
  return entry
}

/** Folds a rendered part of any length onto a loop of `frames`: what falls past the end is added to the start. */
function foldToLoop(entry, frames) {
  const left = new Float32Array(frames), right = new Float32Array(frames)
  for (let i = 0; i < entry.frames; i++) { const j = i % frames; left[j] += entry.left[i]; right[j] += entry.right[i] }
  return { left, right, frames }
}

function scaleBuf(b, k) { for (let i = 0; i < b.left.length; i++) { b.left[i] *= k; b.right[i] *= k } }

/** One scene's loop, scaled by the one shared gain (0.89 / peak when peak > 0.89), built from the kept raw loops. */
function loopBuffers(scene) {
  if (S.loopAll.has(scene)) return Promise.resolve(S.loopAll.get(scene))
  const piece = S.piece, info = piece.scenes[scene]
  return ensureRawLoops(scene).then((e) => {
    const g = e.mix.scale
    const data = scaledCopy(e.mix, g)
    data.scale = g
    if (S.piece === piece && S.piece.scenes[scene] === info) S.loopAll.set(scene, data)
    return data
  })
}

/** Every stem of a scene's loop, scaled by the same shared gain, built from the kept raw loops. */
function loopStemBuffers(scene) {
  const piece = S.piece
  return ensureRawLoops(scene).then((e) => {
    if (S.piece !== piece) throw new Error('The score changed while its loop stems were rendering.')
    const g = e.mix.scale
    const out = []
    for (const [inst, b] of e.raw) {
      const c = scaledCopy(b, g)
      out.push({ instrument: inst, left: c.left, right: c.right, frames: c.frames })
    }
    return out
  })
}

/** The name an instrument's stem file carries: its id in the table, or `captured_<name>` for a learned body. */
function instSlug(slot) {
  if (slot < INSTRUMENTS.length) return INSTRUMENTS[slot]
  const c = S.piece && S.piece.caps && S.piece.caps[slot - INSTRUMENTS.length]
  return 'captured_' + slug((c && c.name) || 'sound', 'sound')
}

async function exportFile({ what, scene }) {
  if (!S.piece || S.status !== 'ready') throw new Failure('unavailable', 'There is no rendered score to export yet.')
  if (S.renderPromise) await S.renderPromise
  if (!S.piece || S.status !== 'ready' || !S.buffers.size) throw new Failure('unavailable', 'There is no rendered score to export yet.')
  const base = slug(S.piece.title, 'sinew')
  const kind = String(what || 'mix')
  let bytes, name, type
  if (kind === 'mix') {
    const mix = mixOf('mix')
    bytes = wavBytes(mix.left, mix.right, mix.frames, S.mixGain, false)
    name = base + '_mix.wav'
    type = 'audio/wav'
  } else if (kind === 'stems') {
    const files = []
    const seen = new Set()
    for (const b of S.buffers.values()) {
      if (seen.has(b.instrument)) continue
      seen.add(b.instrument)
      const stem = mixOf(b.key)
      const data = wavBytes(stem.left, stem.right, stem.frames, S.mixGain, false)
      files.push({ name: base + '_stems/' + String(b.instrument + 1).padStart(2, '0') + '_' + instSlug(b.instrument) + '.wav', bytes: data })
    }
    files.sort((a, b) => (a.name < b.name ? -1 : 1))
    bytes = zipBytes(files)
    name = base + '_stems.zip'
    type = 'application/zip'
  } else if (kind === 'loop' || kind === 'loop_stems') {
    const sc = Math.round(Number(scene))
    if (!S.piece.scenes[sc]) throw new Failure('unavailable', 'There is no scene ' + (sc + 1) + ' to loop.')
    const info = S.piece.scenes[sc]
    const sname = slug(info.name, 'scene_' + (sc + 1))
    if (kind === 'loop') {
      const data = await loopBuffers(sc)
      bytes = wavBytes(data.left, data.right, data.frames, 1, true)
      name = base + '_loop_' + sname + '.wav'
      type = 'audio/wav'
    } else {
      const stems = await loopStemBuffers(sc)
      const dir = base + '_loop_' + sname + '_stems/'
      const files = stems.map((st) => ({ name: dir + String(st.instrument + 1).padStart(2, '0') + '_' + instSlug(st.instrument) + '.wav', bytes: wavBytes(st.left, st.right, st.frames, 1, true) }))
      files.sort((a, b) => (a.name < b.name ? -1 : 1))
      // The loop points in words beside the stems: the same forward loop every WAV carries in its smpl chunk.
      const points = { scene: info.name, bpm: info.bpm, bars: info.bars, beats_per_bar: info.bpb, sample_rate: SR, frames: info.frames, loop_start_frames: 0, loop_end_frames: Math.max(0, info.frames - 1), loop_start_seconds: 0, loop_end_seconds: +(info.frames / SR).toFixed(6), format: 'WAV 24-bit stereo, smpl chunk: forward loop, play once then loop forever' }
      files.push({ name: dir + 'loop.json', bytes: new TextEncoder().encode(JSON.stringify(points, null, 1) + '\n') })
      bytes = zipBytes(files)
      name = base + '_loop_' + sname + '_stems.zip'
      type = 'application/zip'
    }
  } else {
    throw new Failure('unavailable', 'Unknown export "' + kind + '".')
  }
  download(bytes, name, type)
  return { exported: { name } }
}

// ---------------------------------------------------------------------------------------------------------------
// Recording: put a played note into the scene, in time with it, as a note in the score
// ---------------------------------------------------------------------------------------------------------------

/** Appends one note to the scene's part for the instrument (making the part if the scene has none), and answers the
 *  whole score text with its formatting kept. The note is [beat, beats, midi, velocity]; a new part takes its controls
 *  from the panel's three values `a`, `b`, `c`. */
function record({ score, scene, instrument, beat, beats, midi, velocity, a, b, c }) {
  let j
  try { j = JSON.parse(String(score ?? '')) } catch (e) { throw new Failure('failed', 'The score is not valid JSON: ' + ((e && e.message) || e)) }
  const inst = Math.round(Number(instrument))
  const sc = j && Array.isArray(j.scenes) ? j.scenes[Math.round(Number(scene))] : null
  const capture = inst >= INSTRUMENTS.length
  if (!sc || inst < 0 || (!capture && inst >= INSTRUMENTS.length)) throw new Failure('unavailable', 'That scene or instrument is not in the score.')
  if (!Array.isArray(sc.parts)) sc.parts = []
  const id = capture ? '' : INSTRUMENTS[inst]
  const r3 = (x) => Math.round(x * 1000) / 1000
  const note = [r3(Number(beat) || 0), r3(Number(beats) || 1), Math.round(Number(midi) || 60), r3(clamp(Number(velocity) || 0.8, 0.05, 1))]
  let part = capture ? (locateCapture(j, inst) || {}).part : sc.parts.find((p) => p && p.instrument === id)
  if (capture && !part) throw new Failure('unavailable', 'That learned instrument is not in the score.')
  if (!part) {
    const controls = {}
    const names = controlNamesOf(inst)
    const values = [a, b, c].map((v, k) => (Number.isFinite(Number(v)) ? clamp01(Number(v)) : 0.5))
    const totalBeats = (Number(sc.bars) || 0) * (Number(sc.beats_per_bar) || 4)
    for (let k = 0; k < names.length; k++) controls[names[k]] = [[0, values[k]], [totalBeats, values[k]]]
    part = { instrument: id, gain: 0.85, pan: 0.0, controls, notes: [] }
    sc.parts.push(part)
  }
  if (!Array.isArray(part.notes)) part.notes = []
  part.notes.push(note)
  part.notes.sort((x, y) => (Number(x[0]) - Number(y[0])) || (Number(x[2]) - Number(y[2])))
  return { recorded: { score: JSON.stringify(j, null, 1) + '\n' } }
}

/** Adds, changes or deletes one note of a scene's part for an instrument in the score text (the song view's piano
 *  roll writes through here, the same JSON the score editor shows). Answers the whole text. */
function editNote({ score, scene, instrument, action, index, beat, beats, midi, velocity, a, b, c }) {
  let j
  try { j = JSON.parse(String(score ?? '')) } catch (e) { throw new Failure('failed', 'The score is not valid JSON: ' + ((e && e.message) || e)) }
  const inst = Math.round(Number(instrument))
  const sc = j && Array.isArray(j.scenes) ? j.scenes[Math.round(Number(scene))] : null
  const capture = inst >= INSTRUMENTS.length
  if (!sc || inst < 0 || (!capture && inst >= INSTRUMENTS.length)) throw new Failure('unavailable', 'That scene or instrument is not in the score.')
  if (!Array.isArray(sc.parts)) sc.parts = []
  const id = capture ? '' : INSTRUMENTS[inst]
  // Six decimals of a beat: a written breath (a fraction of a beat) keeps its place and its length untouched.
  const r3 = (x) => Math.round(x * 1e6) / 1e6
  const act = String(action || 'set')
  let part = capture ? (locateCapture(j, inst) || {}).part : sc.parts.find((p) => p && p.instrument === id)
  if (capture) {
    // A learned instrument: notes are edited in its captured part exactly as in any other part.
    if (act === 'addpart' || !part) return { edited: { score: JSON.stringify(j, null, 1) + '\n' } }
    if (!Array.isArray(part.notes)) part.notes = []
    const sortNotes = (arr) => arr.sort((x, y) => (Number(x[0]) - Number(y[0])) || (Number(x[2]) - Number(y[2])))
    sortNotes(part.notes)
    if (act === 'add') part.notes.push([r3(Number(beat) || 0), r3(Number(beats) || 0.5), Math.round(Number(midi) || 60), r3(clamp(Number(velocity) || 0.8, 0.05, 1))])
    else if (act === 'delete') { const idx = Math.round(Number(index)); if (idx >= 0 && idx < part.notes.length) part.notes.splice(idx, 1) }
    else { const idx = Math.round(Number(index)); if (idx >= 0 && idx < part.notes.length) part.notes[idx] = [r3(Number(beat) || 0), r3(Math.max(0.03, Number(beats) || 0.5)), Math.round(Number(midi) || 60), r3(clamp(Number(velocity) || 0.8, 0.05, 1))] }
    sortNotes(part.notes)
    return { edited: { score: JSON.stringify(j, null, 1) + '\n' } }
  }
  // Notes are kept in the order the song view shows them (beat, then pitch), so an index always means the same note.
  const sortNotes = (arr) => arr.sort((x, y) => (Number(x[0]) - Number(y[0])) || (Number(x[2]) - Number(y[2])))
  if (act === 'addpart') {
    // The Add instrument window: an empty part for this instrument in this scene, its controls at the middle.
    if (!part) {
      const controls = {}
      const names = controlNamesOf(inst)
      const values = [a, b, c].map((v) => (Number.isFinite(Number(v)) ? clamp01(Number(v)) : 0.5))
      const totalBeats = (Number(sc.bars) || 0) * (Number(sc.beats_per_bar) || 4)
      for (let k = 0; k < names.length; k++) controls[names[k]] = [[0, values[k]], [totalBeats, values[k]]]
      sc.parts.push({ instrument: id, gain: 0.85, pan: 0.0, controls, notes: [] })
    }
    return { edited: { score: JSON.stringify(j, null, 1) + '\n' } }
  }
  if (part && Array.isArray(part.notes)) sortNotes(part.notes)
  if (act === 'add') {
    if (!part) {
      const controls = {}
      const names = controlNamesOf(inst)
      const values = [a, b, c].map((v) => (Number.isFinite(Number(v)) ? clamp01(Number(v)) : 0.5))
      const totalBeats = (Number(sc.bars) || 0) * (Number(sc.beats_per_bar) || 4)
      for (let k = 0; k < names.length; k++) controls[names[k]] = [[0, values[k]], [totalBeats, values[k]]]
      part = { instrument: id, gain: 0.85, pan: 0.0, controls, notes: [] }
      sc.parts.push(part)
    }
    if (!Array.isArray(part.notes)) part.notes = []
    part.notes.push([r3(Number(beat) || 0), r3(Number(beats) || 0.5), Math.round(Number(midi) || 60), r3(clamp(Number(velocity) || 0.8, 0.05, 1))])
    part.notes.sort((x, y) => (Number(x[0]) - Number(y[0])) || (Number(x[2]) - Number(y[2])))
  } else if (act === 'delete') {
    if (!part || !Array.isArray(part.notes)) throw new Failure('unavailable', 'There is no note to delete there.')
    const idx = Math.round(Number(index))
    if (idx < 0 || idx >= part.notes.length) throw new Failure('unavailable', 'There is no note to delete there.')
    part.notes.splice(idx, 1)
  } else {
    if (!part || !Array.isArray(part.notes)) throw new Failure('unavailable', 'There is no note to change there.')
    const idx = Math.round(Number(index))
    if (idx < 0 || idx >= part.notes.length) throw new Failure('unavailable', 'There is no note to change there.')
    part.notes[idx] = [r3(Number(beat) || 0), r3(Math.max(0.03, Number(beats) || 0.5)), Math.round(Number(midi) || 60), r3(clamp(Number(velocity) || 0.8, 0.05, 1))]
    sortNotes(part.notes)
  }
  return { edited: { score: JSON.stringify(j, null, 1) + '\n' } }
}

/** Changes several notes of one part at once (a group moved, deleted or pasted in the song view), in one answer. */
function editMany({ score, scene, instrument, action, data }) {
  let j
  try { j = JSON.parse(String(score ?? '')) } catch (e) { throw new Failure('failed', 'The score is not valid JSON: ' + ((e && e.message) || e)) }
  const inst = Math.round(Number(instrument))
  const sc = j && Array.isArray(j.scenes) ? j.scenes[Math.round(Number(scene))] : null
  const capture = inst >= INSTRUMENTS.length
  if (!sc || inst < 0 || (!capture && inst >= INSTRUMENTS.length)) throw new Failure('unavailable', 'That scene or instrument is not in the score.')
  if (!Array.isArray(sc.parts)) sc.parts = []
  const id = capture ? '' : INSTRUMENTS[inst]
  const r6 = (x) => Math.round(x * 1e6) / 1e6
  let items
  try { items = JSON.parse(String(data ?? '[]')) } catch { items = [] }
  if (!Array.isArray(items)) items = []
  const sortNotes = (arr) => arr.sort((x, y) => (Number(x[0]) - Number(y[0])) || (Number(x[2]) - Number(y[2])))
  let part = capture ? (locateCapture(j, inst) || {}).part : sc.parts.find((p) => p && p.instrument === id)
  if (capture && !part) throw new Failure('unavailable', 'That learned instrument is not in the score.')
  const act = String(action || 'set')
  if (act === 'add') {
    if (!part) { part = { instrument: id, gain: 0.85, pan: 0.0, controls: {}, notes: [] }; sc.parts.push(part) }
    if (!Array.isArray(part.notes)) part.notes = []
    for (const n of items) {
      if (!Array.isArray(n)) continue
      part.notes.push([r6(Number(n[0]) || 0), r6(Math.max(0.03, Number(n[1]) || 0.5)), Math.round(Number(n[2]) || 60), r6(clamp(Number(n[3]) || 0.8, 0.05, 1))])
    }
    sortNotes(part.notes)
  } else if (act === 'delete') {
    if (!part || !Array.isArray(part.notes)) throw new Failure('unavailable', 'There are no notes to delete there.')
    sortNotes(part.notes)
    const drop = new Set(items.map((x) => Math.round(Number(x))).filter((x) => x >= 0 && x < part.notes.length))
    part.notes = part.notes.filter((_, i) => !drop.has(i))
  } else {
    if (!part || !Array.isArray(part.notes)) throw new Failure('unavailable', 'There are no notes to change there.')
    sortNotes(part.notes)
    for (const it of items) {
      if (!Array.isArray(it)) continue
      const idx = Math.round(Number(it[0]))
      if (idx < 0 || idx >= part.notes.length) continue
      part.notes[idx] = [r6(Number(it[1]) || 0), r6(Math.max(0.03, Number(it[2]) || 0.5)), Math.round(Number(it[3]) || 60), r6(clamp(Number(it[4]) || 0.8, 0.05, 1))]
    }
    sortNotes(part.notes)
  }
  return { edited: { score: JSON.stringify(j, null, 1) + '\n' } }
}

// ---------------------------------------------------------------------------------------------------------------
// Controls changed while the music plays: re-render that one part in the scene and cross-fade it in, no gap
// ---------------------------------------------------------------------------------------------------------------

let liveSeq = 0

/** Asks for a control change on the instrument playing now. Only this instrument's part of this scene is rendered;
 *  the latest value wins, and a slider's stream of values is gathered for a moment first. */
function control({ instrument, k, value }) {
  const inst = Math.round(Number(instrument)), kk = Math.round(Number(k))
  if (!Number.isFinite(inst) || inst < 0 || inst >= INSTRUMENTS.length || kk < 0 || kk >= 3) return
  if (!S.piece || S.status !== 'ready') return
  const names = controlNamesOf(inst)
  if (!names || kk >= names.length) return
  const scene = S.loop >= 0 ? S.loop : sceneAt(livePos())
  const info = S.piece.scenes[scene]
  if (!info) return
  S.perf.controlAsked = performance.now()
  S.liveAsk.set(inst, { scene, k: kk, name: names[kk], value: clamp01(Number(value) || 0), token: ++liveSeq, asked: S.perf.controlAsked })
  // The first change of a drag is rendered at once, before the page redraws for the new slider value; changes that
  // arrive while that render runs are gathered, and the latest one follows as soon as it is done.
  runLiveControl(inst)
}

/** Starts rendering the latest ask for `inst` unless that instrument is already being rendered. */
function runLiveControl(inst) {
  if (!S.liveBusy) S.liveBusy = new Set()
  if (S.liveBusy.has(inst)) return
  const ask = S.liveAsk.get(inst)
  if (!ask) return
  S.liveAsk.delete(inst)
  S.liveBusy.add(inst)
  const done = () => {
    S.liveBusy.delete(inst)
    if (S.liveAsk.has(inst) && !S.liveTimer) {
      S.liveTimer = setTimeout(() => { S.liveTimer = 0; for (const i of [...S.liveAsk.keys()]) runLiveControl(i) }, 25)
    }
  }
  renderLiveControl(inst, ask).then(done, done)
}

/** One control line ([[beat, value], ...] in the score's beats) as [[second * bpb, value], ...] for a chunk that
 *  starts at `t0` seconds of the scene and is `dur` seconds long, ending at beat `newTotal`. Beats become seconds
 *  through the scene's tempo curve, as the engine reads them. */
function shiftLine(line, tempo, t0, dur, bpb, newTotal) {
  const pts = []
  for (const p of line || []) if (Array.isArray(p) && p.length >= 2 && Number.isFinite(Number(p[0]))) pts.push([tempoSeconds(tempo, Number(p[0])), Number(p[1])])
  if (!pts.length) return [[0, 0.5], [newTotal, 0.5]]
  pts.sort((x, y) => x[0] - y[0])
  const valAt = (t) => {
    if (t <= pts[0][0]) return pts[0][1]
    for (let i = 1; i < pts.length; i++) if (t <= pts[i][0]) return pts[i - 1][1] + ((pts[i][1] - pts[i - 1][1]) * (t - pts[i - 1][0])) / Math.max(1e-9, pts[i][0] - pts[i - 1][0])
    return pts[pts.length - 1][1]
  }
  const out = [[0, valAt(t0)]]
  for (const p of pts) if (p[0] > t0 + 1e-6 && p[0] < t0 + dur - 1e-6) out.push([(p[0] - t0) * bpb, p[1]])
  out.push([newTotal, valAt(t0 + dur)])
  return out
}

/** A short score for one slice of the scene: from `a - lookback` to `b` seconds, in a tempo whose bar is one second
 *  (so the slice is a whole number of bars), with the notes and control lines of the instrument moved with it. The
 *  room and seed are the piece's, so it renders like the part it replaces. */
function chunkScore(j, sceneIdx, inst, a, b, lookback) {
  const src = j.scenes[sceneIdx]
  const tempo = readTempo(src), bpb = Number(src.beats_per_bar) || 4
  const part = (src.parts || []).find((p) => p && p.instrument === INSTRUMENTS[inst])
  if (!part) return null
  const t0 = a - lookback, dur = (b - a) + lookback
  const bars = Math.max(1, Math.ceil(dur - 1e-6)), newTotal = bars * bpb, sbpm = bpb * 60
  const controls = {}
  for (const [name, line] of Object.entries(part.controls || {})) controls[name] = shiftLine(line, tempo, t0, dur, bpb, newTotal)
  const notes = []
  for (const n of part.notes || []) {
    const beat = Number(n[0]) || 0, len = Number(n[1]) || 0
    const onset = tempoSeconds(tempo, beat), off = tempoSeconds(tempo, beat + len)
    if (onset < t0 - 1e-3 || onset > t0 + dur + 1e-3) continue
    notes.push([Math.max(0, (onset - t0) * bpb), Math.max(0.02, (off - onset) * bpb), n[2], n[3]])
  }
  return { title: 'live', subtitle: '', seed: j.seed, room: j.room, scenes: [{ name: 'live', about: '', color: src.color, bpm: sbpm, beats_per_bar: bpb, bars, parts: [{ instrument: INSTRUMENTS[inst], gain: part.gain ?? 1, pan: part.pan ?? 0, controls, notes }] }] }
}

async function renderLiveControl(inst, ask) {
  if (!ask || !S.piece || S.status !== 'ready') return
  const info = S.piece.scenes[ask.scene]
  if (!info) return
  let j
  try { j = JSON.parse(S.scoreText) } catch { return }
  const sc = j && j.scenes && j.scenes[ask.scene]
  const part = sc && Array.isArray(sc.parts) ? sc.parts.find((p) => p && p.instrument === INSTRUMENTS[inst]) : null
  if (!part) return
  const totalBeats = (Number(sc.bars) || 0) * (Number(sc.beats_per_bar) || 4)
  if (!part.controls || typeof part.controls !== 'object') part.controls = {}
  // A flat line from the start to the end of the scene: the control at this value all the way through.
  part.controls[ask.name] = [[0, ask.value], [totalBeats, ask.value]]
  if (!S.liveToken) S.liveToken = new Map()
  S.liveToken.set(inst, ask.token)
  // While a scene loops: render that instrument's loop again (the engine wraps its tail onto its start) and swap the
  // looping source at the same place, cross-faded, so the change is heard inside the loop.
  if (S.loop >= 0 && S.loop === ask.scene) {
    // While a scene loops: render ONLY this instrument's raw loop again, keep it in the raw loops, recompute the one
    // shared gain and cross-fade this instrument's playing source (correcting the others if the gain moved).
    let res
    try { res = await loopRawJob({ score: JSON.stringify(j), scene: ask.scene, instrument: inst, frames: info.frames }) } catch { return }
    if (!res.frames || !S.piece || S.piece.scenes[ask.scene] !== info || S.liveToken.get(inst) !== ask.token) return
    S.perf.partsRendered = (S.perf.partsRendered || 0) + 1
    S.perf.controlRendered = performance.now()
    const rawBuf = { left: new Float32Array(res.left), right: new Float32Array(res.right), frames: res.frames }
    updateLoopRaw(ask.scene, inst, rawBuf)
    return
  }
  // Not looping that scene: the next loop must render this instrument again (not the others, which stay raw-cached).
  invalidateLoopInstrument(ask.scene, inst)
  const pos = livePos()
  const rel = pos - info.start
  const normalPlay = S.playing && S.loop < 0 && S.audio && rel >= -0.02 && rel < info.dur - 0.02

  if (!normalPlay) {
    // Not playing that scene now: render the one part in the background so the next play has the new setting.
    let res
    try { res = await runJob('part', { score: JSON.stringify(j), scene: ask.scene, instrument: inst }) } catch { return }
    if (res.frames <= 0 || !S.piece || S.piece.scenes[ask.scene] !== info || S.liveToken.get(inst) !== ask.token) return
    S.perf.partsRendered = (S.perf.partsRendered || 0) + 1
    S.buffers.set(ask.scene + ':' + inst, { key: 'live:' + ask.token + ':' + ask.scene + ':' + inst, scene: ask.scene, instrument: inst, start: info.start, startFrame: Math.round(info.start * SR), frames: res.frames, dur: res.frames / SR, left: new Float32Array(res.left), right: new Float32Array(res.right) })
    return
  }

  // Playing: the rest of the scene, in slices rendered side by side, so the change is heard in a few hundred
  // milliseconds instead of after one whole-part render. Only this instrument's part of this scene is rendered.
  const origin = Math.max(0, rel), D = info.dur, LOOKBACK = 1.0
  const count = Math.max(1, Math.min(5, Math.ceil((D - origin) / 2.6)))
  const advance = (D - origin) / count
  const plan = []
  for (let i = 0; i < count; i++) {
    const a = origin + i * advance, b = i === count - 1 ? D : a + advance
    if (b - a > 0.01) plan.push({ a, b, lb: Math.min(LOOKBACK, a) })
  }
  const jobs = plan.map((c) => {
    const score = chunkScore(j, ask.scene, inst, c.a, c.b, c.lb)
    return score ? runJob('part', { score: JSON.stringify(score), scene: 0, instrument: inst }).then((res) => ({ c, res })).catch(() => null) : Promise.resolve(null)
  })
  S.perf.partsRendered = (S.perf.partsRendered || 0) + plan.length
  const done = await Promise.all(jobs)
  if (!S.piece || S.piece.scenes[ask.scene] !== info || S.liveToken.get(inst) !== ask.token) return
  const chunks = []
  for (const d of done) {
    if (!d || !d.res || d.res.frames <= 0) continue
    const skip = Math.round(d.c.lb * SR)
    const want = Math.round((d.c.b - d.c.a) * SR) + Math.round(0.06 * SR)
    const n = Math.max(0, Math.min(d.res.frames - skip, want))
    if (n <= 0) continue
    chunks.push({ a: d.c.a, b: d.c.b, lb: d.c.lb, frames: n, left: new Float32Array(d.res.left, skip, n), right: new Float32Array(d.res.right, skip, n) })
  }
  S.perf.controlRendered = performance.now()
  scheduleLiveChunks(inst, info, chunks)
  S.liveSwaps = (S.liveSwaps || 0) + 1
  S.perf.controlSwapped = performance.now()
  wake()
  // Once the slider rests, the whole part is rendered once in the background, so a pause, a seek or a play from the
  // start has the new setting too. It is not started while another change may be coming: the slices need the workers.
  if (S.liveFinal) clearTimeout(S.liveFinal)
  S.liveFinal = setTimeout(() => {
    S.liveFinal = 0
    const token = ask.token
    runJob('part', { score: JSON.stringify(j), scene: ask.scene, instrument: inst }).then((res) => {
      if (!res.frames || !S.piece || S.piece.scenes[ask.scene] !== info || S.liveToken.get(inst) !== token) return
      S.perf.partsRendered = (S.perf.partsRendered || 0) + 1
      S.buffers.set(ask.scene + ':' + inst, { key: 'livefull:' + token + ':' + ask.scene + ':' + inst, scene: ask.scene, instrument: inst, start: info.start, startFrame: Math.round(info.start * SR), frames: res.frames, dur: res.frames / SR, left: new Float32Array(res.left), right: new Float32Array(res.right) })
    }).catch(() => {})
  }, 900)
}

/** Cross-fades the freshly rendered slices in where the old source is: the old fades out over 35 ms, the first slice
 *  rises over 25 ms, and the slices overlap for 40 ms each so nothing clicks and nothing is missing. */
function scheduleLiveChunks(inst, info, chunks) {
  if (!S.playing || S.loop >= 0 || !S.audio || !chunks.length) return
  const ctx = S.audio.ctx, key = info.index + ':' + inst
  const now = ctx.currentTime
  for (const s of S.sources) {
    if (s.key !== key) continue
    s.key = ''
    s.retired = true
    try {
      const gn = s.gain.gain
      gn.cancelScheduledValues(now)
      gn.setValueAtTime(gn.value, now)
      gn.linearRampToValueAtTime(0, now + 0.035)
      s.src.stop(now + 0.055)
      s.src.onended = () => { try { s.src.disconnect() } catch {}; try { s.gain.disconnect() } catch {} }
    } catch {}
  }
  S.sources = S.sources.filter((s) => !s.retired)
  const when0 = now + 0.035
  const atWhen = livePos() + 0.035
  const X = 0.04
  chunks.forEach((c) => {
    const absStart = info.start + c.a, absEnd = info.start + c.b, dur = c.frames / SR
    if (absEnd <= atWhen) return
    const startAt = when0 + Math.max(0, absStart - atWhen)
    const offset = Math.max(0, atWhen - absStart)
    if (offset >= dur - 0.005) return
    const buf = ctx.createBuffer(2, c.frames, SR)
    buf.copyToChannel(c.left.subarray(0, c.frames), 0)
    buf.copyToChannel(c.right.subarray(0, c.frames), 1)
    const src = ctx.createBufferSource()
    src.buffer = buf
    const g = ctx.createGain()
    const endAt = startAt + (dur - offset)
    const first = absStart <= atWhen + 0.001
    const last = absEnd >= info.start + info.dur - 0.001
    g.gain.setValueAtTime(first ? 1 : 0, startAt)
    if (!first) g.gain.linearRampToValueAtTime(1, startAt + X)
    if (!last) {
      g.gain.setValueAtTime(1, Math.max(startAt, endAt - X))
      g.gain.linearRampToValueAtTime(0, endAt)
    }
    src.connect(g)
    g.connect(S.audio.inst[inst].gain)
    src.start(startAt, offset)
    S.sources.push({ src, gain: g, key, frames: true })
  })
}

// ---------------------------------------------------------------------------------------------------------------
// Foundry sounds: the manifest and WAVs shipped in assets/sounds/, or an imported pack remembered in this browser
// ---------------------------------------------------------------------------------------------------------------

const SOUND_SETS = ['fight', 'magic', 'creatures', 'building', 'city', 'nature', 'music']
const PACK_DB = 'sinew-sounds-pack'
let builtinManifest = ''

function openPackDb() {
  return new Promise((resolve, reject) => {
    if (typeof indexedDB === 'undefined') { reject(new Error('This browser cannot remember packs.')); return }
    const r = indexedDB.open(PACK_DB, 1)
    r.onupgradeneeded = () => { if (!r.result.objectStoreNames.contains('pack')) r.result.createObjectStore('pack') }
    r.onsuccess = () => resolve(r.result)
    r.onerror = () => reject(r.error || new Error('Pack storage could not be opened.'))
  })
}

async function packDbGet() {
  try {
    const db = await openPackDb()
    return await new Promise((resolve) => {
      const r = db.transaction('pack', 'readonly').objectStore('pack').get('sounds')
      r.onsuccess = () => resolve(r.result || null)
      r.onerror = () => resolve(null)
    })
  } catch { return null }
}

async function packDbSet(value) {
  const db = await openPackDb()
  await new Promise((resolve, reject) => {
    const tx = db.transaction('pack', 'readwrite')
    if (value) tx.objectStore('pack').put(value, 'sounds'); else tx.objectStore('pack').delete('sounds')
    tx.oncomplete = () => resolve(); tx.onerror = () => reject(tx.error)
  })
}

async function builtinText() {
  if (builtinManifest) return builtinManifest
  const res = await fetch(new URL('assets/sounds/manifest.json', document.baseURI).href)
  if (!res.ok) throw new Failure('unavailable', 'The sounds manifest could not be loaded (' + res.status + ').')
  builtinManifest = await res.text()
  return builtinManifest
}

/** Takes a manifest's text as the wall's sounds: rebuilds the name map and lets the views load the new files. */
function setManifest(text) {
  const j = JSON.parse(text)
  S.sounds = j
  S.soundByName = new Map()
  for (const e of j.sounds || []) S.soundByName.set(e.name, e)
  S.soundPeaks = new Map()
  S.soundPeaksBusy = new Set()
  S.soundBytes = new Map()
  S.soundBuffers = new Map()
  S.soundNow = new Map()
  wakeSounds()
}

/** Remembers a folder's pack (manifest.json and the WAV files beside it) in the browser, and makes it the wall. */
async function adoptPack(fileList) {
  const files = [...(fileList || [])]
  const byName = new Map()
  for (const f of files) {
    const rel = f.webkitRelativePath || f.name
    byName.set(String(f.name).toLowerCase() === 'manifest.json' ? 'manifest.json' : f.name, f)
  }
  if (!byName.has('manifest.json')) throw new Failure('failed', 'That folder has no manifest.json in it.')
  const mf = byName.get('manifest.json')
  const text = await mf.text()
  let j
  try { j = JSON.parse(text) } catch (e) { throw new Failure('failed', 'The pack\'s manifest.json is not JSON: ' + ((e && e.message) || e)) }
  if (!j || !Array.isArray(j.sounds)) throw new Failure('failed', 'The pack\'s manifest.json has no sounds list.')
  const rel = (mf.webkitRelativePath || '') + ''
  const folder = rel.includes('/') ? rel.split('/')[0] : (j.title || 'imported pack')
  const stored = { ...j, source: String(folder) }
  const storedText = JSON.stringify(stored, null, 1) + '\n'
  const fileMap = {}
  for (const [name, f] of byName) if (name !== 'manifest.json') fileMap[name] = f
  const record = { source: String(folder), manifestText: storedText, files: fileMap }
  try { await packDbSet(record) } catch {}
  S.pack = { source: record.source, manifestText: storedText, files: new Map(Object.entries(fileMap)) }
  setManifest(storedText)
  return storedText
}

async function loadSounds() {
  const rec = await packDbGet()
  if (rec && rec.manifestText) {
    S.pack = { source: rec.source || '', manifestText: rec.manifestText, files: new Map(Object.entries(rec.files || {})) }
    setManifest(rec.manifestText)
    return { sounds: { json: rec.manifestText } }
  }
  S.pack = null
  const text = await builtinText()
  setManifest(text)
  return { sounds: { json: text } }
}

/** The manifest's text right now: the imported pack, or the sounds shipped with the build. */
async function currentManifestText() {
  const rec = await packDbGet()
  if (rec && rec.manifestText) {
    if (!S.pack) S.pack = { source: rec.source || '', manifestText: rec.manifestText, files: new Map(Object.entries(rec.files || {})) }
    return rec.manifestText
  }
  S.pack = null
  return await builtinText()
}

let packInput = null
let packWaiter = null

/** Asks for a folder (its manifest.json and WAV files) and adopts it. Answered with Sounds, or a cancelled Failed. */
function importPack() {
  return new Promise((resolve, reject) => {
    if (typeof document === 'undefined') { reject(new Failure('unavailable', 'Packs cannot be imported here.')); return }
    if (packWaiter) { packWaiter.reject(new Failure('cancelled', 'Another folder was asked for.')); packWaiter = null }
    if (!packInput) {
      packInput = document.createElement('input')
      packInput.type = 'file'
      packInput.id = 'sinew-import-pack'
      packInput.multiple = true
      packInput.setAttribute('accept', '.json,.wav,application/json,audio/wav')
      packInput.setAttribute('webkitdirectory', '')
      packInput.setAttribute('aria-label', 'Sounds pack folder')
      packInput.style.cssText = 'position:fixed;left:-1000px;top:-1000px;width:1px;height:1px;opacity:0'
      document.body.append(packInput)
      const finish = async () => {
        const waiter = packWaiter
        packWaiter = null
        if (!waiter) return
        const fl = packInput.files
        if (!fl || !fl.length) { waiter.reject(new Failure('cancelled', 'No folder was chosen.')); return }
        try { const text = await adoptPack([...fl]); waiter.resolve({ sounds: { json: text } }) }
        catch (e) { waiter.reject(e instanceof Failure ? e : new Failure('failed', 'The pack could not be read: ' + ((e && e.message) || e))) }
      }
      packInput.addEventListener('change', () => { finish().finally(() => { try { packInput.value = '' } catch {} }) })
      packInput.addEventListener('cancel', () => { const w = packWaiter; packWaiter = null; if (w) w.reject(new Failure('cancelled', 'No folder was chosen.')) })
    }
    packWaiter = { resolve, reject }
    packInput.value = ''
    packInput.click()
  })
}

async function forgetPack() {
  try { await packDbSet(null) } catch {}
  S.pack = null
  const text = await builtinText()
  setManifest(text)
  return { sounds: { json: text } }
}

/** Reads a dropped entry (a file, or a folder gone through recursively for its files). */
async function readDropEntry(entry, out) {
  if (!entry) return
  if (entry.isFile) {
    await new Promise((resolve) => entry.file((f) => { out.push(f); resolve() }, () => resolve()))
  } else if (entry.isDirectory) {
    const reader = entry.createReader()
    for (;;) {
      const batch = await new Promise((resolve) => reader.readEntries((list) => resolve(list), () => resolve([])))
      if (!batch.length) break
      for (const e of batch) await readDropEntry(e, out)
    }
  }
}

/** Dropping a folder (or its manifest.json and WAV files) on the page imports the pack too. */
function installDrop() {
  if (typeof window === 'undefined' || window.__sinewDrop) return
  window.__sinewDrop = true
  window.addEventListener('dragover', (e) => { if (e.dataTransfer && [...e.dataTransfer.types].includes('Files')) e.preventDefault() })
  window.addEventListener('drop', (e) => {
    const dt = e.dataTransfer
    if (!dt) return
    e.preventDefault()
    const collect = async () => {
      const out = []
      if (dt.items && dt.items.length && dt.items[0].webkitGetAsEntry) {
        const entries = []
        for (const it of dt.items) { const en = it.webkitGetAsEntry && it.webkitGetAsEntry(); if (en) entries.push(en) }
        for (const en of entries) await readDropEntry(en, out)
      }
      if (!out.length && dt.files) out.push(...dt.files)
      return out
    }
    collect().then(async (files) => {
      if (!files.length) return
      const names = files.map((f) => String(f.name || '').toLowerCase())
      // A sound dropped on the page (no manifest.json with it): a take for the New instrument from a sound panel.
      if (!names.includes('manifest.json')) {
        const aud = files.find((f) => /\.(wav|mp3|ogg|m4a|flac|aac|opus)$/.test(String(f.name || '').toLowerCase()) || /^audio\//.test(f.type || ''))
        if (aud) {
          emit({ reading: {} })
          try { const r = await decodeTake(await aud.arrayBuffer(), aud.name); emit({ take: r.take }) }
          catch (e) { emit({ failed: { code: 'failed', words: (e && e.message) || 'That file could not be read as a sound.' } }) }
          return
        }
      }
      try { const text = await adoptPack(files); emit({ sounds: { json: text } }) }
      catch (e) { if (typeof console !== 'undefined') console.warn('Sinew pack: ' + ((e && e.message) || e)) }
    })
  })
}

/** Cmd/Ctrl+Z and Shift while typing in the editor's text field come here, so the app's undo reaches the editor
 *  even when the field's own history has run out (after Apply, for one). */
function installEditorKeys() {
  if (typeof window === 'undefined' || window.__sinewKeys) return
  window.__sinewKeys = true
  window.addEventListener('keydown', (e) => {
    if (!(e.metaKey || e.ctrlKey) || e.altKey) return
    const t = e.target
    const editable = t && (t.tagName === 'TEXTAREA' || t.isContentEditable)
    // Also when nothing holds the keyboard (the page body): after a score loads or the editor closes, Space and the
    // chords would otherwise be lost until a click on the page.
    const idle = !t || t === document.body || t === document.documentElement
    if (!editable && !idle) return
    if (idle && (e.key === ' ' || e.code === 'Space') && !e.metaKey && !e.ctrlKey && !e.altKey) {
      e.preventDefault(); e.stopPropagation(); e.stopImmediatePropagation()
      emit({ chord: { name: 'play' } })
      return
    }
    if (!(e.metaKey || e.ctrlKey) || e.altKey) return
    const k = String(e.key || '').toLowerCase()
    if (k === 'z') {
      e.preventDefault(); e.stopPropagation(); e.stopImmediatePropagation()
      emit({ chord: { name: e.shiftKey ? 'redo' : 'undo' } })
    } else if (k === 'y' && !e.shiftKey) {
      e.preventDefault(); e.stopPropagation(); e.stopImmediatePropagation()
      emit({ chord: { name: 'redo' } })
    }
  }, true)
}

/** Fetches one sound file: from the imported pack when it has it, else from assets/sounds/. */
async function soundArrayBuffer(file) {
  if (S.pack && S.pack.files && S.pack.files.has(file)) return await S.pack.files.get(file).arrayBuffer()
  return await soundBytes(file)
}

const OGG_WORDS = 'This browser cannot decode OGG sounds (older Safari cannot). Use a current browser, or Import pack with WAV files.'

/** Decodes a sound (OGG shipped with the build, or a WAV of an imported pack) to 48 kHz, for making a WAV on export. */
async function decodeSound48(bytes) {
  const u8 = bytes instanceof Uint8Array ? bytes : new Uint8Array(bytes)
  try {
    const AC = typeof window !== 'undefined' && (window.OfflineAudioContext || window.webkitOfflineAudioContext)
    if (AC) {
      const oc = new AC(1, 1, 48000)
      return await oc.decodeAudioData(u8.slice().buffer)
    }
    const au = audio()
    if (!au) throw new Error('no audio')
    return await au.ctx.decodeAudioData(u8.slice().buffer)
  } catch (e) {
    throw new Failure('unavailable', OGG_WORDS)
  }
}

/** A 24-bit stereo PCM WAV of a decoded sound (48 kHz), as the Foundry's WAVs are: 44-byte header then samples. */
function encodeWav24(ab) {
  const ch = Math.max(1, Math.min(2, ab.numberOfChannels))
  const frames = ab.length, rate = Math.round(ab.sampleRate) || 48000
  const dataBytes = frames * ch * 3
  const out = new Uint8Array(44 + dataBytes)
  const dv = new DataView(out.buffer)
  const tag = (at, t) => { for (let i = 0; i < 4; i++) out[at + i] = t.charCodeAt(i) }
  tag(0, 'RIFF'); dv.setUint32(4, 36 + dataBytes, true); tag(8, 'WAVE')
  tag(12, 'fmt '); dv.setUint32(16, 16, true); dv.setUint16(20, 1, true); dv.setUint16(22, ch, true)
  dv.setUint32(24, rate, true); dv.setUint32(28, rate * ch * 3, true); dv.setUint16(32, ch * 3, true); dv.setUint16(34, 24, true)
  tag(36, 'data'); dv.setUint32(40, dataBytes, true)
  const chans = []
  for (let c = 0; c < ch; c++) chans.push(ab.getChannelData(c))
  let o = 44
  for (let i = 0; i < frames; i++) {
    for (let c = 0; c < ch; c++) {
      let v = chans[c][i]
      if (!Number.isFinite(v)) v = 0
      v = v < -1 ? -1 : v > 1 ? 1 : v
      let n = Math.round(v * 8388607)
      if (n < 0) n += 0x1000000
      out[o++] = n & 255; out[o++] = (n >> 8) & 255; out[o++] = (n >> 16) & 255
    }
  }
  return out
}

/** The bytes of one manifest sound file made into a 24-bit WAV, with the WAV file's name. */
async function soundAsWav(file) {
  const bytes = await soundArrayBuffer(file)
  const ab = await decodeSound48(bytes)
  let name = String(file)
  if (/\.wav$/i.test(name)) return { name, bytes: new Uint8Array(bytes) }
  name = name.replace(/\.[a-z0-9]+$/i, '') + '.wav'
  return { name, bytes: encodeWav24(ab) }
}

let soundSeq = 0

/** Plays one sound of the manifest (wet, at a random variation, or its dry version), through its own bus into the
 *  soft limiter. */
async function playSound({ name, dry }) {
  try {
    const entry = S.soundByName.get(String(name))
    if (!entry) return
    const au = audio()
    if (!au) return
    if (au.ctx.state === 'suspended') au.ctx.resume().catch(() => {})
    if (!S.soundBus) {
      S.soundBus = au.ctx.createGain()
      S.soundBus.gain.value = 1
      S.soundBus.connect(au.limiter)
    }
    const wet = Array.isArray(entry.files) && entry.files.length ? entry.files : [entry.name + '.wav']
    const dr = Array.isArray(entry.dry) && entry.dry.length ? entry.dry : []
    const files = dry && dr.length ? dr : wet
    const pick = files.length > 1 ? files[1 + Math.floor(Math.random() * (files.length - 1))] : files[0]
    let buf = S.soundBuffers.get(pick)
    if (!buf) {
      const bytes = await soundArrayBuffer(pick)
      buf = await au.ctx.decodeAudioData(bytes.slice(0))
      S.soundBuffers.set(pick, buf)
    }
    const src = au.ctx.createBufferSource()
    src.buffer = buf
    src.connect(S.soundBus)
    src.start()
    S.soundNow.set(entry.name, { at: typeof performance !== 'undefined' ? performance.now() : Date.now(), dur: buf.duration * 1000, file: pick, dry: !!(dry && dr.length) })
    S.perf.soundsPlayed = (S.perf.soundsPlayed || 0) + 1
    wakeSounds()
  } catch (e) {
    const msg = String((e && e.message) || e)
    if (typeof console !== 'undefined') console.warn('Sinew sound: ' + msg)
    if (/decode|ogg|vorbis|audio/i.test(msg) || (e && e.name === 'EncodingError')) {
      try { emit({ failed: new Failure('unavailable', OGG_WORDS) }) } catch {}
      throw new Failure('unavailable', OGG_WORDS)
    }
  }
}

/** Saves one sound of the manifest as a WAV made here in the browser: the OGG is decoded and written as 24-bit PCM
 *  WAV at 48 kHz (`file` 0 is the base file, 1.. its variations; `dry`: its dry version). */
async function exportSound({ name, file, dry }) {
  const entry = S.soundByName.get(String(name))
  if (!entry) throw new Failure('unavailable', 'There is no sound called "' + name + '".')
  const dr = Array.isArray(entry.dry) && entry.dry.length ? entry.dry : []
  const wet = Array.isArray(entry.files) && entry.files.length ? entry.files : [entry.name + '.ogg']
  const files = dry && dr.length ? dr : wet
  const at = clamp(Math.round(Number(file) || 0), 0, files.length - 1)
  const made = await soundAsWav(files[at])
  download(made.bytes, made.name, 'audio/wav')
  return { exported: { name: made.name } }
}

/** Starts a stored (uncompressed) zip: one header and each file's bytes go in as parts as they are ready, so the
 *  archive is never held in memory whole. `add(name, bytes)` returns the bytes so the caller can let go of them. */
function zipStream() {
  const enc = new TextEncoder()
  const now = new Date()
  const time = ((now.getHours() & 31) << 11) | ((now.getMinutes() & 63) << 5) | ((now.getSeconds() >> 1) & 31)
  const date = (((now.getFullYear() - 1980) & 127) << 9) | (((now.getMonth() + 1) & 15) << 5) | (now.getDate() & 31)
  const locals = []
  const central = []
  let centralSize = 0
  let offset = 0
  let count = 0
  const add = (name, bytes) => {
    const nm = enc.encode(name)
    const size = bytes.length
    const crc = crc32(bytes)
    const local = new Uint8Array(30 + nm.length)
    const dv = new DataView(local.buffer)
    dv.setUint32(0, 0x04034b50, true); dv.setUint16(4, 20, true); dv.setUint16(6, 0, true); dv.setUint16(8, 0, true)
    dv.setUint16(10, time, true); dv.setUint16(12, date, true); dv.setUint32(14, crc, true)
    dv.setUint32(18, size, true); dv.setUint32(22, size, true); dv.setUint16(26, nm.length, true); dv.setUint16(28, 0, true)
    local.set(nm, 30)
    const c = new Uint8Array(46 + nm.length)
    const cv = new DataView(c.buffer)
    cv.setUint32(0, 0x02014b50, true); cv.setUint16(4, 20, true); cv.setUint16(6, 20, true); cv.setUint16(8, 0, true); cv.setUint16(10, 0, true)
    cv.setUint16(12, time, true); cv.setUint16(14, date, true); cv.setUint32(16, crc, true)
    cv.setUint32(20, size, true); cv.setUint32(24, size, true); cv.setUint16(28, nm.length, true); cv.setUint32(42, offset, true)
    c.set(nm, 46)
    // The file's bytes go into the archive as their own blob part (the browser keeps them out of the JS heap).
    locals.push(local, new Blob([bytes]))
    central.push(c)
    centralSize += c.length
    offset += local.length + size
    count += 1
  }
  const finish = () => {
    const end = new Uint8Array(22)
    const ev = new DataView(end.buffer)
    ev.setUint32(0, 0x06054b50, true); ev.setUint16(8, count, true); ev.setUint16(10, count, true); ev.setUint32(12, centralSize, true); ev.setUint32(16, offset, true)
    return new Blob([...locals, ...central, end], { type: 'application/zip' })
  }
  return { add, finish }
}

/** Saves every sound of the manifest (base files, variations and dry versions) as one stored zip of WAVs with the
 *  manifest, written in pieces: each OGG is fetched, decoded to a 24-bit WAV here and handed to the archive as a blob
 *  part, then let go. */
async function exportSounds() {
  const j = S.sounds
  if (!j) throw new Failure('unavailable', 'The sounds manifest has not been read yet.')
  const enc = new TextEncoder()
  const zip = zipStream()
  const order = (s) => SOUND_SETS.indexOf(s.set)
  const sounds = [...(j.sounds || [])].sort((x, y) => order(x) - order(y) || (x.name < y.name ? -1 : 1))
  for (const e of sounds) {
    for (const f of [...(e.files || []), ...(e.dry || [])]) {
      const made = await soundAsWav(f)
      zip.add(e.set + '/' + made.name, made.bytes)
    }
  }
  // The manifest inside the zip names the WAV files beside it.
  const jm = JSON.parse(JSON.stringify(j))
  for (const e of jm.sounds || []) {
    const toWav = (f) => (/\.[a-z0-9]+$/i.test(String(f)) ? String(f).replace(/\.[a-z0-9]+$/i, '') + '.wav' : String(f) + '.wav')
    if (Array.isArray(e.files)) e.files = e.files.map(toWav)
    if (Array.isArray(e.dry)) e.dry = e.dry.map(toWav)
  }
  zip.add('manifest.json', enc.encode(JSON.stringify(jm, null, 1) + '\n'))
  downloadBlob(zip.finish(), 'sinew_sounds.zip')
  return { exported: { name: 'sinew_sounds.zip' } }
}

function downloadBlob(blob, name) {
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = name
  a.rel = 'noopener'
  a.style.display = 'none'
  document.body.append(a)
  a.click()
  a.remove()
  setTimeout(() => URL.revokeObjectURL(url), 120000)
}

// ---------------------------------------------------------------------------------------------------------------
// Score files: save the score as a .json download, open one chosen from the device
// ---------------------------------------------------------------------------------------------------------------

function saveScore({ text, name }) {
  const file = slug(name || 'score', 'score') + '.json'
  download(new TextEncoder().encode(String(text ?? '')), file, 'application/json')
  return { exported: { name: file } }
}

let fileInput = null
let fileWaiter = null

/** Asks for a .json file. The hidden input stays in the page so that a browser check can hand it a file too. */
function openScore() {
  return new Promise((resolve, reject) => {
    if (typeof document === 'undefined') { reject(new Failure('unavailable', 'Files cannot be opened here.')); return }
    if (fileWaiter) { fileWaiter.reject(new Failure('cancelled', 'Another file was asked for.')); fileWaiter = null }
    if (!fileInput) {
      fileInput = document.createElement('input')
      fileInput.type = 'file'
      fileInput.accept = '.json,application/json,text/plain'
      fileInput.id = 'sinew-open-score'
      fileInput.setAttribute('aria-label', 'Score file')
      fileInput.style.cssText = 'position:fixed;left:-1000px;top:-1000px;width:1px;height:1px;opacity:0'
      document.body.append(fileInput)
      const finish = async () => {
        const waiter = fileWaiter
        fileWaiter = null
        if (!waiter) return
        const f = fileInput.files && fileInput.files[0]
        if (!f) { waiter.reject(new Failure('cancelled', 'No file was chosen.')); return }
        try { const score = await f.text(); waiter.resolve({ opened: { name: f.name, score } }) }
        catch (e) { waiter.reject(new Failure('failed', 'The file could not be read: ' + ((e && e.message) || e))) }
      }
      fileInput.addEventListener('change', () => { finish().finally(() => { try { fileInput.value = '' } catch {} }) })
      fileInput.addEventListener('cancel', () => { const w = fileWaiter; fileWaiter = null; if (w) w.reject(new Failure('cancelled', 'No file was chosen.')) })
    }
    fileWaiter = { resolve, reject }
    fileInput.value = ''
    fileInput.click()
  })
}

// ---------------------------------------------------------------------------------------------------------------
// Capture: a new instrument learned from a sound (capture.wasm) — pick, record, cut, learn, add, play, control
// ---------------------------------------------------------------------------------------------------------------

const NOTE_NAMES = ['C', 'C#', 'D', 'Eb', 'E', 'F', 'F#', 'G', 'Ab', 'A', 'Bb', 'B']
function noteName(midi) { const m = Math.round(midi); return NOTE_NAMES[((m % 12) + 12) % 12] + (Math.floor(m / 12) - 1) }

/** Keeps one take (mono samples at its own rate) and the peaks the waveform view draws. */
function setTake(name, samples, rate) {
  let peak = 0
  for (let i = 0; i < samples.length; i += 7) { const a = Math.abs(samples[i]); if (a > peak) peak = a }
  const bins = 240, peaks = new Float32Array(bins)
  const per = Math.max(1, Math.floor(samples.length / bins))
  for (let b = 0; b < bins; b++) {
    let mx = 0
    const s0 = b * per, s1 = Math.min(samples.length, s0 + per)
    for (let i = s0; i < s1; i += 3) { const a = Math.abs(samples[i]); if (a > mx) mx = a }
    peaks[b] = peak > 1e-6 ? Math.min(1, mx / peak) : 0
  }
  S.capture.take = { name, samples, rate, seconds: samples.length / rate, peaks, peak }
  S.capture.learned = null
}

function monoOf(buf) {
  const n = buf.length, ch = buf.numberOfChannels, out = new Float32Array(n)
  for (let c = 0; c < ch; c++) { const d = buf.getChannelData(c); for (let i = 0; i < n; i++) out[i] += d[i] / ch }
  return out
}

async function decodeTake(arrayBuffer, name) {
  const au = audio()
  if (!au) throw new Failure('unavailable', 'There is no audio here to read a sound with.')
  let buf
  try { buf = await au.ctx.decodeAudioData(arrayBuffer.slice(0)) } catch (e) { throw new Failure('failed', 'That file could not be read as wav, mp3 or ogg.') }
  if (!buf || !buf.length) throw new Failure('failed', 'That sound is empty.')
  setTake(name, monoOf(buf), buf.sampleRate)
  return { take: { name, seconds: S.capture.take.seconds } }
}

let soundInput = null
let soundWaiter = null

/** Picks a sound file (wav, mp3 or ogg): the browser decodes it and keeps it as the take. Answered with Take. */
function pickSound() {
  return new Promise((resolve, reject) => {
    if (typeof document === 'undefined') { reject(new Failure('unavailable', 'Files cannot be picked here.')); return }
    if (soundWaiter) { soundWaiter.reject(new Failure('cancelled', 'Another sound was asked for.')); soundWaiter = null }
    if (!soundInput) {
      soundInput = document.createElement('input')
      soundInput.type = 'file'
      soundInput.id = 'sinew-sound-file'
      soundInput.accept = '.wav,.mp3,.ogg,audio/wav,audio/mpeg,audio/ogg,audio/*'
      soundInput.setAttribute('aria-label', 'Sound file')
      soundInput.style.cssText = 'position:fixed;left:-1000px;top:-1000px;width:1px;height:1px;opacity:0'
      document.body.append(soundInput)
      const finish = async () => {
        const waiter = soundWaiter
        soundWaiter = null
        if (!waiter) return
        const f = soundInput.files && soundInput.files[0]
        if (!f) { waiter.reject(new Failure('cancelled', 'No file was chosen.')); return }
        emit({ reading: {} })
        try { waiter.resolve(await decodeTake(await f.arrayBuffer(), f.name)) }
        catch (e) { waiter.reject(e instanceof Failure ? e : new Failure('failed', 'The file could not be read: ' + ((e && e.message) || e))) }
      }
      soundInput.addEventListener('change', () => { finish().finally(() => { try { soundInput.value = '' } catch {} }) })
      soundInput.addEventListener('cancel', () => { const w = soundWaiter; soundWaiter = null; if (w) w.reject(new Failure('cancelled', 'No file was chosen.')) })
    }
    soundWaiter = { resolve, reject }
    soundInput.value = ''
    soundInput.click()
  })
}

/** Starts recording from the microphone. Only ever called by the Record key (never at boot or by itself). */
function micStart() {
  if (typeof navigator === 'undefined' || !navigator.mediaDevices || !navigator.mediaDevices.getUserMedia || typeof MediaRecorder === 'undefined') {
    emit({ failed: { code: 'unavailable', words: 'This browser cannot record from the microphone.' } })
    return
  }
  navigator.mediaDevices.getUserMedia({ audio: true }).then((stream) => {
    try {
      const rec = new MediaRecorder(stream)
      const chunks = []
      rec.ondataavailable = (e) => { if (e.data && e.data.size) chunks.push(e.data) }
      rec.onstop = async () => {
        try {
          for (const t of stream.getTracks()) t.stop()
          S.capture.recorder = null
          S.capture.stream = null
          const blob = new Blob(chunks, { type: rec.mimeType || 'audio/webm' })
          const r = await decodeTake(await blob.arrayBuffer(), 'Microphone take')
          emit({ take: r.take })
        } catch (e) {
          emit({ failed: { code: 'failed', words: (e && e.message) || 'The recording could not be read.' } })
        }
      }
      rec.start()
      S.capture.recorder = rec
      S.capture.stream = stream
    } catch (e) {
      for (const t of stream.getTracks()) t.stop()
      emit({ failed: { code: 'unavailable', words: 'The microphone could not be recorded: ' + ((e && e.message) || e) } })
    }
  }).catch((e) => {
    emit({ failed: { code: 'unavailable', words: 'The microphone could not be opened: ' + ((e && e.message) || e) } })
  })
}

function micStop() {
  const rec = S.capture.recorder
  if (rec && rec.state !== 'inactive') { try { rec.stop() } catch {} }
}

/** Plain words about what was learned. Only a recording with several hits is spoken of as several sounds; one hit is
 *  a struck or held sound with what is known of its pitch and the note it will play tuned to. */
function learnedSummary(body, sure) {
  const kind = String(body.kind || 'struck')
  const root = Number(body.root)
  const X = Number.isFinite(root) && root > 0 ? noteName(root) : 'its own pitch'
  const hitsN = Number(body.hits)
  const hits = Number.isFinite(hitsN) ? Math.max(1, Math.round(hitsN)) : 1
  let pitchClear = null
  if (body.pitch_sure !== undefined && body.pitch_sure !== null) {
    pitchClear = typeof body.pitch_sure === 'boolean' ? body.pitch_sure : Number(body.pitch_sure) >= 0.5
  }
  if (hits > 1) return 'Several sounds at once (' + hits + ' hits found). It will play tuned to about ' + X + '.'
  if (kind === 'held') {
    if (pitchClear === false) return 'A held sound without a clear pitch. It will play tuned to about ' + X + '.'
    return 'A held sound. It will play tuned to about ' + X + '.'
  }
  if (pitchClear === true) return 'A struck sound with a clear pitch. It will play tuned to about ' + X + '.'
  return 'A struck sound without a clear pitch. It will play tuned to about ' + X + '.'
}

/** capture_learn on the chosen cut of the take; answers Learned with plain words about what was found. */
async function captureLearn({ start, end }) {
  const take = S.capture.take
  if (!take) throw new Failure('unavailable', 'Pick a sound file or record from the microphone first.')
  const s0 = clamp(Math.floor(Number(start) * take.rate), 0, Math.max(0, take.samples.length - 1))
  const s1 = clamp(Math.ceil(Number(end) * take.rate), s0 + 64, take.samples.length)
  const sub = take.samples.slice(s0, s1)
  if (sub.length < 400) throw new Failure('failed', 'That part of the sound is too short to learn.')
  const res = await runJob('capLearn', { samples: sub, rate: take.rate })
  let body
  try { body = JSON.parse(res.body) } catch { throw new Failure('failed', 'The sound could not be learned.') }
  const kind = String(body.kind || 'struck')
  const sure = Number.isFinite(Number(res.sure)) ? Number(res.sure) : Number(body.sure) || 0
  const summary = learnedSummary(body, sure)
  S.capture.learned = { body, bodyText: res.body, notes: res.notes, sure, kind, root: Number(body.root) || 0, summary }
  return { learned: { summary, sure } }
}

/** Adds the learned sound to the score as a normal part (its body saved inside the score), with one first note and the
 *  change JSON its sliders stand at ({} is neutral: as recorded). */
function captureAdd({ score, scene, name, color, change }) {
  const learned = S.capture.learned
  if (!learned) throw new Failure('unavailable', 'Learn a sound first.')
  let j
  try { j = JSON.parse(String(score ?? '')) } catch { throw new Failure('failed', 'The score is not valid JSON.') }
  const sc = j && Array.isArray(j.scenes) ? j.scenes[Math.round(Number(scene))] : null
  if (!sc) throw new Failure('unavailable', 'There is no scene to add the instrument to.')
  if (!Array.isArray(sc.parts)) sc.parts = []
  const used = new Set()
  for (const s2 of j.scenes || []) for (const p of (s2 && s2.parts) || []) if (p && p.instrument === 'captured' && p.id) used.add(p.id)
  let id = '', n = 1
  do { id = 'cap_' + n; n++ } while (used.has(id))
  const clean = String(name || '').trim() || 'My sound'
  // Home key: C4 (60) when the body's pitch is unclear (pitch_sure < 0.5), so C4 plays the sound as recorded; when the
  // pitch is clear, the rounded root itself, so the written notes stay true notes.
  const root = Number(learned.body && learned.body.root) || 60
  const pitchSure = Number(learned.body && learned.body.pitch_sure)
  const sure = Number.isFinite(pitchSure) ? pitchSure : 1
  const home = sure < 0.5 ? 60 : clamp(Math.round(root), 0, 127)
  let ch = {}
  try { ch = capChange(JSON.parse(String(change || '{}'))) } catch {}
  sc.parts.push({ instrument: 'captured', id, name: clean, color: String(color || 'b87a4a'), body: learned.body, home, has_note: sure >= 0.5, change: ch, gain: 0.85, pan: 0.0, controls: {}, notes: [[0, 2, home, 0.65]] })
  return { edited: { score: JSON.stringify(j, null, 1) + '\n' } }
}

function capBySlot(slot) { return (S.piece && S.piece.caps || []).find((c) => c.slot === slot) || null }

/** A change JSON text (or object) merged onto a learned part's own change: the app sends the whole desired change. */
function capChangeOf(cap, change) {
  let own = {}
  try { own = typeof change === 'string' ? JSON.parse(change || '{}') : (change || {}) } catch {}
  return capChange(own)
}

/** One note played on a learned instrument's keys at once (through Capture, into its level and analyser). */
async function captureNote({ slot, midi, velocity, seconds, change }) {
  try {
    const sl = Math.round(Number(slot))
    const cap = capBySlot(sl)
    if (!cap) return
    const au = audio()
    if (!au) return
    if (au.ctx.state === 'suspended') au.ctx.resume().catch(() => {})
    const ch = (change === undefined || change === null || String(change).trim() === '') ? (cap.change || {}) : capChangeOf(cap, change)
    const bodyMidi = capTranspose(cap, Number(midi))
    const notes = JSON.stringify([[0, Number(seconds) || 2.6, bodyMidi, Number(velocity) || 0.8]])
    const res = await runJob('capPart', { body: cap.bodyText, notes, change: JSON.stringify(ch) })
    S.perf.captureNote = { key: Number(midi), body: bodyMidi, root: cap.root, home: cap.homeKey, frames: res.frames }
    if (!res.frames) return
    const buf = au.ctx.createBuffer(2, res.frames, SR)
    buf.copyToChannel(new Float32Array(res.left), 0)
    buf.copyToChannel(new Float32Array(res.right), 1)
    const src = au.ctx.createBufferSource()
    src.buffer = buf
    const g = au.ctx.createGain()
    g.gain.value = 0.8
    src.connect(g)
    g.connect(au.inst[sl].gain)
    src.start()
    S.notes.add(src)
    src.onended = () => { S.notes.delete(src); try { g.disconnect() } catch {} }
    wake()
  } catch (e) { if (typeof console !== 'undefined') console.warn('Sinew capture note: ' + ((e && e.message) || e)) }
}

/** Replaces the playing buffer of a learned part with `entry`, cross-fading the old one out at the playhead. */
function installCaptureBuffer(cap, info, entry, streaming) {
  S.buffers.set(cap.scene + ':' + cap.slot, entry)
  if (!S.playing || S.loop >= 0 || !S.audio) return
  const ctx = S.audio.ctx, now = ctx.currentTime, key = cap.scene + ':' + cap.slot
  const rel = livePos() - info.start
  if (rel >= entry.dur - 0.01) return
  // Fade out each old source of this part for 35 ms; the new one rises in the same 35 ms.
  for (const s of S.sources) {
    if (s.key !== key) continue
    s.key = ''; s.retired = true
    try {
      const gn = s.gain.gain
      gn.cancelScheduledValues(now); gn.setValueAtTime(gn.value, now); gn.linearRampToValueAtTime(0, now + 0.035)
      s.src.stop(now + 0.055)
      s.src.onended = () => { try { s.src.disconnect() } catch {}; try { s.gain.disconnect() } catch {} }
    } catch {}
  }
  S.sources = S.sources.filter((s) => !s.retired)
  // A change streaming in while the playhead is before the part starts waits for it; otherwise it joins at the playhead.
  if (streaming && rel < -0.05) return
  const when = now + 0.02
  const startAt = when + Math.max(0, -rel)
  const offset = Math.max(0, rel)
  if (offset >= entry.dur - 0.005) return
  const src = ctx.createBufferSource()
  src.buffer = audioBufferOf(entry.key, entry)
  const g = ctx.createGain()
  g.gain.setValueAtTime(0, startAt)
  g.gain.linearRampToValueAtTime(1, startAt + 0.025)
  src.connect(g)
  g.connect(S.audio.inst[cap.slot].gain)
  src.start(startAt, Math.min(offset, entry.dur - 0.001))
  S.sources.push({ src, gain: g, key, frames: true })
}

/** A control of a learned instrument changed: the `change` JSON replaces the part's change, the part is rendered
 *  again with it, swapped in live while playing, and the score text keeps the change. */
async function captureControl({ slot, change }) {
  const piece = S.piece
  const sl = Math.round(Number(slot))
  const cap = capBySlot(sl)
  if (!cap) return
  const ch = capChangeOf(cap, typeof change === 'string' ? change : JSON.stringify(change || {}))
  cap.change = ch
  cap.changeJson = JSON.stringify(ch)
  if (S.piece && S.piece.scenes[cap.scene]) {
    const sc = S.piece.scenes[cap.scene]
    cap.key = JSON.stringify(['cap', sc.tempo, cap.body, cap.change, cap.notes, cap.homeKey])
  }
  try {
    const j = JSON.parse(S.scoreText)
    const loc = locateCapture(j, sl)
    if (loc) { loc.part.change = ch; S.scoreText = JSON.stringify(j, null, 1) + '\n'; emit({ captureSet: { score: S.scoreText } }) }
  } catch {}
  const seq = (S.capture.ctlSeq = (S.capture.ctlSeq || 0) + 1)
  S.capture.ctlLate = (S.capture.ctlLate || 0) + 1
  try {
    const res = await runJob('capPart', { body: cap.bodyText, notes: cap.notesJson, change: cap.changeJson })
    S.capture.ctlLate--
    if (S.piece !== piece) return
    if (seq !== S.capture.ctlSeq) return
    if (!res.frames || !S.piece) return
    const info = S.piece.scenes[cap.scene]
    if (!info) return
    const entry = { key: 'livecap:' + sl + ':' + seq, scene: cap.scene, instrument: sl, start: info.start, startFrame: Math.round(info.start * SR), frames: res.frames, dur: res.frames / SR, left: new Float32Array(res.left), right: new Float32Array(res.right) }
    S.liveSwaps = (S.liveSwaps || 0) + 1
    installCaptureBuffer(cap, info, entry, true)
    // If this scene's raw loops are kept, put the learned body's new raw loop in (no rendering needed: `entry` is the
    // full part already rendered by Capture) and recompute the shared gain. Otherwise drop the loop cache.
    const re = rawLoops.get(cap.scene)
    if (re && re.piece === S.piece) {
      updateLoopRaw(cap.scene, sl, foldToLoop(entry, re.frames))
    } else if (S.loop >= 0) {
      S.loops.delete(cap.scene); S.loopAll.delete(cap.scene)
      if (S.loop === cap.scene && S.playing) playFrom(S.pos)
    }
    wake()
  } catch (e) {
    S.capture.ctlLate = Math.max(0, (S.capture.ctlLate || 1) - 1)
  }
}

/** A learned instrument's note switch or home note changed: write `home` and `has_note` beside its body in the
 *  score, rebuild its notes with the new transposition, render and swap the part in live (and keep its loop raw). */
async function captureHome({ slot, home, hasNote }) {
  const piece = S.piece
  const sl = Math.round(Number(slot))
  const cap = capBySlot(sl)
  if (!cap) return
  const root = Number(cap.body && cap.body.root) || 60
  cap.home = Number.isFinite(Number(home)) && Number(home) > 0 ? Number(home) : null
  cap.homeKey = cap.home !== null ? cap.home : root
  cap.hasNote = !!hasNote
  const sc = S.piece && S.piece.scenes[cap.scene]
  if (sc) {
    cap.notesJson = capNotesJsonOf(cap, sc.tempo)
    cap.key = JSON.stringify(['cap', sc.tempo, cap.body, cap.change, cap.notes, cap.homeKey])
  }
  try {
    const j = JSON.parse(S.scoreText)
    const loc = locateCapture(j, sl)
    if (loc) {
      loc.part.home = cap.homeKey
      loc.part.has_note = cap.hasNote
      S.scoreText = JSON.stringify(j, null, 1) + '\n'
      emit({ captureSet: { score: S.scoreText } })
    }
  } catch {}
  const seq = (S.capture.ctlSeq = (S.capture.ctlSeq || 0) + 1)
  try {
    const res = await runJob('capPart', { body: cap.bodyText, notes: cap.notesJson, change: cap.changeJson })
    if (S.piece !== piece) return
    if (seq !== S.capture.ctlSeq) return
    if (!res.frames || !S.piece) return
    const info = S.piece.scenes[cap.scene]
    if (!info) return
    const entry = { key: 'livecap:' + sl + ':' + seq, scene: cap.scene, instrument: sl, start: info.start, startFrame: Math.round(info.start * SR), frames: res.frames, dur: res.frames / SR, left: new Float32Array(res.left), right: new Float32Array(res.right) }
    S.liveSwaps = (S.liveSwaps || 0) + 1
    installCaptureBuffer(cap, info, entry, true)
    const re = rawLoops.get(cap.scene)
    if (re && re.piece === S.piece) {
      updateLoopRaw(cap.scene, sl, foldToLoop(entry, re.frames))
    } else if (S.loop >= 0) {
      S.loops.delete(cap.scene); S.loopAll.delete(cap.scene)
      if (S.loop === cap.scene && S.playing) playFrom(S.pos)
    }
    wake()
  } catch (e) {}
}

/** Stops whatever the New instrument window was last hearing (cut or rebuilt sound). */
function stopHear() {
  const h = S.capture.hear
  if (h) {
    try { h.onended = null; h.stop() } catch {}
    try { h.disconnect && h.disconnect() } catch {}
    S.capture.hear = null
  }
  if (S.capture.hearGain) { try { S.capture.hearGain.disconnect() } catch {}; S.capture.hearGain = null }
}

function playHearBuffer(buf) {
  const au = audio()
  if (!au) throw new Failure('unavailable', 'There is no audio here to play a sound with.')
  if (au.ctx.state === 'suspended') au.ctx.resume().catch(() => {})
  stopHear()
  const g = au.ctx.createGain()
  g.gain.value = 0.85
  g.connect(au.limiter || au.ctx.destination)
  const src = au.ctx.createBufferSource()
  src.buffer = buf
  src.connect(g)
  src.onended = () => { if (S.capture.hear === src) { S.capture.hear = null; try { g.disconnect() } catch {} } }
  S.capture.hear = src
  S.capture.hearGain = g
  src.start()
}

/** Plays the cut of the recording being learned: the sound as it was picked or recorded, between start and end. */
function captureHearCut({ start, end }) {
  const take = S.capture.take
  if (!take) throw new Failure('unavailable', 'Pick a sound file or record from the microphone first.')
  const au = audio()
  if (!au) throw new Failure('unavailable', 'There is no audio here to play a sound with.')
  const s0 = clamp(Math.floor(Number(start) * take.rate), 0, Math.max(0, take.samples.length - 1))
  const s1 = clamp(Math.ceil(Number(end) * take.rate), s0 + 1, take.samples.length)
  const n = Math.max(1, s1 - s0)
  const buf = au.ctx.createBuffer(1, n, take.rate)
  buf.copyToChannel(take.samples.subarray(s0, s1), 0)
  playHearBuffer(buf)
}

/** Plays the learned body rebuilt from the cut: neutral change, one note at its root for the length of the cut. */
async function captureHearRebuilt({ start, end }) {
  const learned = S.capture.learned
  if (!learned) throw new Failure('unavailable', 'Learn the sound first.')
  const au = audio()
  if (!au) throw new Failure('unavailable', 'There is no audio here to play a sound with.')
  const dur = clamp(Number(end) - Number(start) || 1.5, 0.15, 8)
  // The body's own root (its loudest partial) is the note that plays the recording at its recorded pitch.
  const rootMidi = Number(learned.body && learned.body.root) || 60
  const res = await runJob('capPart', { body: learned.bodyText, notes: JSON.stringify([[0, dur, rootMidi, 0.7]]), change: '{}' })
  if (!res.frames) return
  S.capture.hearSeq = (S.capture.hearSeq || 0) + 1
  const buf = au.ctx.createBuffer(2, res.frames, SR)
  buf.copyToChannel(new Float32Array(res.left), 0)
  buf.copyToChannel(new Float32Array(res.right), 1)
  playHearBuffer(buf)
}

// ---------------------------------------------------------------------------------------------------------------
// The plugin object
// ---------------------------------------------------------------------------------------------------------------

export default {
  start() { S.host = this; installEditorKeys(); installDrop() },
  gone() { stopSources(); stopTicker(); stopPool() },
  load,
  play({ from }) { playFrom(Number(from) || 0) },
  pause,
  seek,
  level,
  mute,
  solo,
  loop,
  note,
  export: exportFile,
  saveScore,
  openScore,
  loadSounds,
  playSound,
  exportSound,
  exportSounds,
  importPack,
  forgetPack,
  record,
  editNote,
  editMany,
  control,
  pickSound,
  micStart,
  micStop,
  captureLearn,
  captureAdd,
  captureNote,
  captureControl,
  captureHome,
  captureHearCut,
  captureHearRebuilt,
  look({ palette }) {
    S.look = setLook(palette)
    wake()
  },
  views: {
    scope() { return scopeView() },
    stem(opts) { return stemView(opts) },
    timeline(opts) { return timelineView(opts) },
    ground() { return groundView() },
    strand(args) { return strandView(args) },
    sound(args) { return soundView(args) },
    roll(args) { return rollView(args) },
    wave(args) { return waveView(args) },
  },
}
