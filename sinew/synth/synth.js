// Sinew's synth plugin, web side: the thin browser layer. Blood (the app's play plan, live plans and export
// plans) decides everything musical; this file only starts workers, runs their plain jobs, plays buffers on the
// AudioContext clock, picks and records files, and offers finished bytes as downloads. Sample sums, peaks,
// folds, WAV and zip bytes are computed in Blood inside engine.wasm (see wasm/wasm.blood and worker.js).
import { Failure } from 'blood'
import { S, SR, MAXI, INSTRUMENTS, SLOTS, clamp, emit, audio, livePos } from './state.js'
import { bootPool, runJob, stopPool, poolSize, packWorker } from './pool.js'

const FADE = 0.006 // 6 ms: the fade in when playback starts and the fade out on pause and seek
let loadSeq = 0
let liveSeq = 0
let capSeq = 0
const liveToken = new Map()
const liveBusy = new Set()
const liveAsk = new Map()
let liveTimer = 0
let liveFinalTimer = 0
let mixPromise = null
const rawLoops = new Map()
const loopPreparing = new Map()

function nowMs() { return (typeof performance !== 'undefined' ? performance.now() : Date.now()) }
function capsOf() { return (S.piece && S.piece.caps) || [] }
function capBySlot(slot) { return capsOf().find((c) => c.slot === slot) || null }
function instName(slot) {
  if (slot < INSTRUMENTS.length) return INSTRUMENTS[slot]
  const c = capBySlot(slot)
  return (c && c.name) || 'captured'
}
function dosStamp() {
  const now = new Date()
  return {
    time: ((now.getHours() & 31) << 11) | ((now.getMinutes() & 63) << 5) | ((now.getSeconds() >> 1) & 31),
    date: (((now.getFullYear() - 1980) & 127) << 9) | (((now.getMonth() + 1) & 15) << 5) | (now.getDate() & 31),
  }
}

// ---------------------------------------------------------------------------------------------------------------
// Load: run the plan's jobs, place every buffer where the plan says, work out the mix's one gain in the worker
// ---------------------------------------------------------------------------------------------------------------

function placePlacement(piece, pl, schedule) {
  const slot = pl.scene + ':' + pl.slot
  if (S.piece !== piece) return null
  if (S.buffers.has(slot)) return S.buffers.get(slot)
  const data = S.cache.get(pl.key)
  if (!data || !data.frames) return null
  const b = { key: pl.key, scene: pl.scene, instrument: pl.slot, start: pl.start, startFrame: pl.startFrame, frames: data.frames, dur: data.frames / SR, left: data.left, right: data.right }
  S.buffers.set(slot, b)
  if (schedule) scheduleAddedBuffer(b)
  return b
}

/** A part whose buffer finished rendering after playback had already started: schedule it where it belongs, or join it
 *  at the playhead when its scene has already begun. */
function scheduleAddedBuffer(b) {
  if (!S.playing || S.loop >= 0 || !S.audio || S.status !== 'ready') return
  const T = (S.piece && S.piece.timing) || {}
  const ctx = S.audio.ctx, pos = livePos()
  if (b.start + b.dur <= pos + (T.addedGuard !== undefined ? T.addedGuard : 0.015)) return
  const key = b.scene + ':' + b.instrument
  for (const s of S.sources) if (s.key === key) return
  const when = ctx.currentTime + (T.addedDelay !== undefined ? T.addedDelay : 0.02) + Math.max(0, b.start - pos)
  const offset = Math.max(0, pos - b.start)
  if (offset >= b.dur - (T.endGuard !== undefined ? T.endGuard : 0.005)) return
  startPart(b, when, offset, 1.0, key)
}

/** The piece's length (tail included) and its one mix gain, from the parts placed so far: the summing and peak
 *  happen in engine.wasm (sinew_sum_gain); only the gain number crosses back. */
async function refreshMix(piece) {
  if (S.piece !== piece) return
  if (mixPromise) return mixPromise
  mixPromise = (async () => {
    let endFrame = 0
    const bufs = [...S.buffers.values()]
    for (const b of bufs) endFrame = Math.max(endFrame, b.startFrame + b.frames)
    const totalFrames = Math.max(Math.round(piece.length * SR), endFrame)
    let gain = 1, peak = 0
    if (bufs.length) {
      try {
        const r = await runJob('sumGain', { parts: bufs.map((b) => ({ at: b.startFrame, left: b.left, right: b.right })), total: totalFrames })
        gain = r.gain; peak = r.peak || 0
      } catch { gain = 1; peak = 0 }
    }
    if (S.piece !== piece) return
    S.peak = peak
    S.mixGain = gain
    S.total = totalFrames / SR
    applyMixGain(true)
  })()
  try { await mixPromise } finally { mixPromise = null }
}

async function load({ plan }) {
  const seq = ++loadSeq
  const tLoad = nowMs()
  S.perf.loadStart = tLoad
  S.perf.firstReadyMs = null
  S.perf.allReadyMs = null
  S.status = 'loading'
  try {
    await bootPool()
    let planJ
    try { planJ = JSON.parse(plan || '{}') } catch { throw new Failure('failed', 'The score could not be read.') }
    if (planJ.error) throw new Failure('failed', String(planJ.error))
    const piece = {
      title: planJ.title || 'Untitled', subtitle: planJ.subtitle || '', length: planJ.length || 0,
      scenes: planJ.scenes || [], caps: planJ.caps || [], capCount: (planJ.caps || []).length,
      placements: planJ.placements || [], engineScore: planJ.engineScore || '', export: planJ.export || {}, timing: planJ.timing || {},
    }
    if (seq !== loadSeq) return { ready: { seconds: S.total || piece.length } }
    const jobs = planJ.jobs || []
    const placements = planJ.placements || []
    const total = jobs.length
    const keep = new Set(placements.map((p) => p.key))
    S.rendering = { done: 0, total }
    if (total > 0) emit({ rendering: { done: 0, total } })
    // The new piece in place at once: playback can begin as soon as its first scene's parts are rendered, while
    // the scenes after it render on the workers and join the timeline as they are done.
    stopSources()
    stopTicker()
    S.playing = false
    S.piece = piece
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
    liveToken.clear()
    liveAsk.clear()
    if (S.loop >= 0 && S.loop >= piece.scenes.length) S.loop = -1
    S.startCtx = S.audio ? S.audio.ctx.currentTime : 0
    applyMixGain(true)
    liveWake()
    for (const pl of placements) placePlacement(piece, pl, false)
    let firstRemaining = jobs.reduce((n, j) => n + (j.scene === 0 ? 1 : 0), 0)
    let firstResolved = false
    let firstResolve, firstReject
    const firstReady = new Promise((res, rej) => { firstResolve = res; firstReject = rej })
    let finalized = false
    const finalize = async () => {
      if (finalized) return
      finalized = true
      if (seq !== loadSeq) return
      await refreshMix(piece)
      if (seq !== loadSeq) return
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
          if (job.cap) {
            const cap = capBySlot(job.slot)
            job._change = cap ? cap.change : null
            res = await runJob('capPart', { body: cap.body, notes: cap.notes, change: cap.change })
          } else {
            res = await runJob('part', { score: piece.engineScore, scene: job.scene, instrument: job.slot })
          }
        } catch (e) {
          throw new Failure('failed', 'Rendering scene ' + (job.scene + 1) + ', instrument ' + instName(job.slot) + ': ' + ((e && e.message) || e))
        }
        if (seq !== loadSeq) return
        S.perf.partsRendered = (S.perf.partsRendered || 0) + 1
        // A learned part whose change was moved while this render ran is rendered again by the change itself; do not
        // put the stale render in the cache.
        const capNow = job.cap ? capBySlot(job.slot) : null
        const stale = job.cap && S.piece === piece && (!capNow || capNow.change !== job._change)
        if (!stale) {
          const entry = { left: new Float32Array(res.left), right: new Float32Array(res.right), frames: res.frames }
          S.cache.set(job.key, entry)
          S.cacheBytes += res.frames * 8
          if (S.piece === piece) {
            for (const pl of placements) if (pl.key === job.key) placePlacement(piece, pl, S.status === 'ready')
          }
        }
        S.rendering.done++
        const now = nowMs()
        if (S.rendering.done === total || now - lastSaid > 70) {
          lastSaid = now
          emit({ rendering: { done: S.rendering.done, total } })
        }
        let saidFirst = false
        if (S.rendering.done === total) {
          if (S.piece === piece) await finalize()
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
            await refreshMix(piece)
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
      await refreshMix(piece)
      S.status = 'ready'
      if (total === 0) await finalize()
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
// Playback (the AudioContext is the browser's own: nodes, clock and scheduling live here, nothing musical does)
// ---------------------------------------------------------------------------------------------------------------

/** Puts the piece's gain on the master: mixGain for the piece, 1 while a loop plays (the engine already normalised
 *  it). A change, such as after an edit, moves there over 50 ms. */
function applyMixGain(ramp) {
  const target = S.loop >= 0 ? 1 : S.mixGain
  S.liveGain = target
  const a = S.audio
  if (!a) return
  const g = a.master.gain, now = a.ctx.currentTime
  const rampSecs = S.piece && S.piece.timing && S.piece.timing.mixRamp !== undefined ? S.piece.timing.mixRamp : 0.05
  g.cancelScheduledValues(now)
  g.setValueAtTime(ramp ? g.value : target, now)
  if (ramp) g.linearRampToValueAtTime(target, now + rampSecs)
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

function stopTicker() { if (S.ticker) { clearInterval(S.ticker); S.ticker = 0 } }
function startTicker() {
  stopTicker()
  const ms = S.piece && S.piece.timing && S.piece.timing.tickMs !== undefined ? S.piece.timing.tickMs : 100
  S.ticker = setInterval(tick, ms)
}
function emitAt(seconds) { S.pos = seconds; emit({ at: { seconds } }) }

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
    liveWake()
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
      const e = rawLoops.get(S.loop)
      const gScale = e && e.piece === S.piece && e.mix ? e.mix.scale : 1
      for (const [instrument, data] of bufs) {
        const src = a.ctx.createBufferSource()
        src.buffer = audioBufferOf('live-loop:' + S.loop + ':' + instrument, data)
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
  liveWake()
}

function pause() {
  if (!S.playing) { emitAt(S.pos); return }
  const p = S.loop >= 0 ? livePos() : Math.min(S.total, livePos())
  stopSources(0.006)
  stopTicker()
  S.playing = false
  emitAt(p)
  liveWake()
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
    liveWake()
  }
}

/** One instrument's decided gain node (level, mute and solo were folded in by the app): stored until the audio
 *  graph exists, then set on its node as the synth always smoothed it. */
function gain({ instrument, gain: g }) {
  const i = Math.round(instrument)
  if (i < 0 || i >= MAXI) return
  S.gains[i] = clamp(Number(g) || 0, 0, 1)
  const a = S.audio
  const smooth = S.piece && S.piece.timing && S.piece.timing.gainSmooth !== undefined ? S.piece.timing.gainSmooth : 0.012
  if (a) a.inst[i].gain.gain.setTargetAtTime(S.gains[i], a.ctx.currentTime, smooth)
}

// ---------------------------------------------------------------------------------------------------------------
// Loops: raw loops are kept here unscaled; the shared gain, the scaled mix and stems are Blood's (sinew_loop_build)
// ---------------------------------------------------------------------------------------------------------------

/** One instrument's raw loop job (counted in S.perf.loopRawJobs so a check can see only one instrument render). */
function loopRawJob(args) {
  S.perf.loopRawJobs = (S.perf.loopRawJobs || 0) + 1
  return runJob('loopRaw', args)
}

function ensureRawEntry(scene) {
  const piece = S.piece, info = piece.scenes[scene]
  let e = rawLoops.get(scene)
  if (!e || e.piece !== piece) {
    e = { piece, frames: info.frames, raw: new Map(), pending: new Map(), mix: null, stems: null, scale: 1, mixBuilt: false }
    rawLoops.set(scene, e)
  }
  return e
}

/** A captured body rendered whole for one part (cached by its content key), folded onto a loop in the worker. */
async function capFull(cap) {
  if (S.cache.has(cap.key)) return S.cache.get(cap.key)
  const res = await runJob('capPart', { body: cap.body, notes: cap.notes, change: cap.change })
  const entry = { left: new Float32Array(res.left), right: new Float32Array(res.right), frames: res.frames }
  S.cache.set(cap.key, entry)
  S.cacheBytes += res.frames * 8
  return entry
}

async function capFullFold(cap, frames) {
  const entry = await capFull(cap)
  const res = await runJob('fold', { left: entry.left, right: entry.right, frames })
  return { left: new Float32Array(res.left), right: new Float32Array(res.right), frames: res.frames }
}

/** Raw loops of every instrument in `scene`: starts the missing ones together in the worker pool, waits for all,
 *  then builds the scaled mix and stems in the worker (once, until a raw loop changes). */
async function ensureRawLoops(scene) {
  const piece = S.piece, info = piece && piece.scenes[scene]
  if (!info) throw new Error('There is no scene ' + scene + ' to loop.')
  const e = ensureRawEntry(scene)
  const frames = e.frames
  const seen = new Set()
  for (const pl of piece.placements) {
    if (pl.scene !== scene) continue
    const inst = pl.slot
    if (seen.has(inst)) continue
    seen.add(inst)
    if (e.raw.has(inst) || e.pending.has(inst)) continue
    const cap = capBySlot(inst)
    let job
    if (cap) {
      job = capFullFold(cap, frames).then((entry) => { if (S.piece === piece) e.raw.set(inst, entry) })
    } else {
      job = loopRawJob({ score: piece.engineScore, scene, instrument: inst, frames }).then((res) => {
        if (S.piece === piece) e.raw.set(inst, { left: new Float32Array(res.left), right: new Float32Array(res.right), frames: res.frames })
      })
    }
    job = job.then(() => { e.pending.delete(inst) }, (err) => { e.pending.delete(inst); throw err })
    e.pending.set(inst, job)
  }
  if (e.pending.size) await Promise.all([...e.pending.values()])
  if (S.piece !== piece) throw new Error('The score changed while its loop was rendering.')
  await computeLoopMix(e)
  return e
}

/** The scaled mix and stems of the kept raw loops, and their one shared gain, from sinew_loop_build. */
async function computeLoopMix(e) {
  if (e.mixBuilt) return
  const frames = e.frames
  const entries = [...e.raw.entries()]
  if (!entries.length) {
    e.mix = { left: new Float32Array(frames), right: new Float32Array(frames), frames, scale: 1 }
    e.stems = new Map()
    e.scale = 1
    e.mixBuilt = true
    return
  }
  const res = await runJob('loopBuild', { frames, parts: entries.map(([, b]) => ({ left: b.left, right: b.right })) })
  const slab = new Float32Array(res.slab)
  e.scale = res.scale
  e.mix = { left: slab.subarray(0, frames), right: slab.subarray(frames, 2 * frames), frames, scale: res.scale }
  e.stems = new Map(entries.map(([inst], i) => [inst, {
    left: slab.subarray((1 + i) * 2 * frames, (1 + i) * 2 * frames + frames),
    right: slab.subarray((1 + i) * 2 * frames + frames, (2 + i) * 2 * frames),
    frames,
  }]))
  e.mixBuilt = true
}

function buildLoopMap(e) {
  const map = new Map()
  if (e.stems) for (const [inst, b] of e.stems) map.set(inst, b)
  return map
}

const LOOP_FADES = { fadeOut: 0.035, stopAfter: 0.055, startDelay: 0.02, fadeIn: FADE }
function fadesOf(p) {
  return {
    fadeOut: p && p.fadeOut !== undefined ? p.fadeOut : LOOP_FADES.fadeOut,
    stopAfter: p && p.stopAfter !== undefined ? p.stopAfter : LOOP_FADES.stopAfter,
    startDelay: p && p.startDelay !== undefined ? p.startDelay : LOOP_FADES.startDelay,
    fadeIn: p && p.fadeIn !== undefined ? p.fadeIn : LOOP_FADES.fadeIn,
    gainEpsilon: p && p.gainEpsilon !== undefined ? p.gainEpsilon : 1e-9,
  }
}

/** Puts one instrument's new raw loop into the kept raw loops (no rendering here), recomputes the shared gain in
 *  the worker, refreshes the scaled playback map, and cross-fades the playing loop's source for that instrument;
 *  if the shared gain moved, the other playing loop sources' gain is corrected by the same ratio. */
async function updateLoopRaw(scene, instrument, rawBuf, plan) {
  const piece = S.piece
  const info = piece && piece.scenes[scene]
  if (!info) return
  let e = rawLoops.get(scene)
  if (!e || e.piece !== piece) {
    e = { piece, frames: info.frames, raw: new Map(), pending: new Map(), mix: null, stems: null, scale: 1, mixBuilt: false }
    rawLoops.set(scene, e)
  }
  const hadMix = !!e.mix
  const oldG = e.mix ? e.mix.scale : 1
  e.raw.set(instrument, rawBuf)
  e.mixBuilt = false
  if (!hadMix) return
  await computeLoopMix(e)
  if (S.piece !== piece) return
  const g = e.mix.scale
  const map = buildLoopMap(e)
  S.loops.set(scene, map)
  S.loopAll.delete(scene)
  if (!(S.playing && S.loop === scene && S.audio)) return
  const f = fadesOf(plan)
  const ctx = S.audio.ctx, now = ctx.currentTime, key = 'loop:' + scene + ':' + instrument
  for (const s of S.sources) {
    if (s.key !== key) continue
    s.key = ''
    s.retired = true
    try {
      const gn = s.gain.gain
      gn.cancelScheduledValues(now); gn.setValueAtTime(gn.value, now); gn.linearRampToValueAtTime(0, now + f.fadeOut)
      s.src.stop(now + f.stopAfter)
      s.src.onended = () => { try { s.src.disconnect() } catch {}; try { s.gain.disconnect() } catch {} }
    } catch {}
  }
  S.sources = S.sources.filter((s) => !s.retired)
  if (Math.abs(g - oldG) > f.gainEpsilon) {
    const prefix = 'loop:' + scene + ':'
    for (const s of S.sources) {
      if (!s.key || !s.key.startsWith(prefix)) continue
      const base = s.loopScale || oldG || 1
      const target = g / base
      try {
        const gn = s.gain.gain
        gn.cancelScheduledValues(now); gn.setValueAtTime(gn.value, now); gn.linearRampToValueAtTime(target, now + f.fadeOut)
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
  const gainNode = ctx.createGain()
  const when = now + f.startDelay
  const inLoop = clamp(livePos() - S.loopStart, 0, Math.max(0, S.loopDur - 0.001))
  gainNode.gain.setValueAtTime(0, when); gainNode.gain.linearRampToValueAtTime(1, when + f.fadeIn)
  src.connect(gainNode); gainNode.connect(S.audio.inst[instrument].gain)
  src.start(when, Math.min(inLoop, data.frames / SR - 0.001))
  S.sources.push({ src, gain: gainNode, key, frames: false, loopScale: g })
  S.liveSwaps = (S.liveSwaps || 0) + 1
  S.perf.controlSwapped = performance.now()
  liveWake()
}

/** Drops one instrument's kept raw loop (its control changed while not looping): the next loop renders only it. */
function invalidateLoopInstrument(scene, instrument) {
  const e = rawLoops.get(scene)
  if (e && e.piece === S.piece) { e.raw.delete(instrument); e.mix = null; e.stems = null; e.mixBuilt = false }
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
    liveWake()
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
    liveWake()
  } else {
    S.pos = clamp(S.pos, info.start, info.start + info.dur)
    emitAt(S.pos)
    liveWake()
  }
}

/** One scene's loop mix, scaled by the one shared gain, built from the kept raw loops. */
async function loopBuffers(scene) {
  const e = await ensureRawLoops(scene)
  return e.mix
}

/** Every stem of a scene's loop, scaled by the same shared gain, built from the kept raw loops. */
async function loopStemList(scene) {
  const piece = S.piece
  const e = await ensureRawLoops(scene)
  if (S.piece !== piece) throw new Error('The score changed while its loop stems were rendering.')
  const out = []
  for (const [inst, b] of e.stems) out.push({ instrument: inst, left: b.left, right: b.right, frames: b.frames })
  return out
}

// ---------------------------------------------------------------------------------------------------------------
// Keyboard notes
// ---------------------------------------------------------------------------------------------------------------

function note({ instrument, midi, velocity, seconds, a, b, c }) {
  const inst = Math.round(instrument)
  if (inst < 0 || inst >= MAXI || !S.status) return
  const au = audio()
  if (!au || !au.inst[inst]) return
  if (au.ctx.state === 'suspended') au.ctx.resume().catch(() => {})
  runJob('note', { instrument: inst, midi: Number(midi), velocity: Number(velocity), seconds: Number(seconds) || 3.0, a: Number(a), b: Number(b), c: Number(c) }).then((res) => {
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
    liveWake()
  }).catch(() => {})
}

// ---------------------------------------------------------------------------------------------------------------
// Export: the worker writes the WAV and zip bytes in Blood (sinew_wav_mix, sinew_zip); names come from the plan;
// this side only offers the finished bytes as a download.
// ---------------------------------------------------------------------------------------------------------------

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

async function exportFile({ what, scene }) {
  if (!S.piece || S.status !== 'ready') throw new Failure('unavailable', 'There is no rendered score to export yet.')
  if (S.renderPromise) await S.renderPromise
  if (!S.piece || S.status !== 'ready' || !S.buffers.size) throw new Failure('unavailable', 'There is no rendered score to export yet.')
  const ex = S.piece.export || {}
  const kind = String(what || 'mix')
  const bufs = [...S.buffers.values()]
  let total = 0
  for (const b of bufs) total = Math.max(total, b.startFrame + b.frames)
  const placed = (list) => list.map((b) => ({ at: b.startFrame || 0, left: b.left, right: b.right }))
  if (kind === 'mix') {
    const res = await runJob('wavMix', { parts: placed(bufs), total, gain: S.mixGain, loop: false })
    download(new Uint8Array(res.bytes), ex.mix, 'audio/wav')
    return { exported: { name: ex.mix } }
  }
  if (kind === 'stems') {
    const files = []
    for (const stem of ex.stems || []) {
      const first = bufs.find((b) => b.instrument === stem.slot)
      if (!first) continue
      const parts = bufs.filter((b) => b.key === first.key)
      const res = await runJob('wavMix', { parts: placed(parts), total, gain: S.mixGain, loop: false })
      files.push({ name: stem.file, bytes: new Uint8Array(res.bytes) })
    }
    const { time, date } = dosStamp()
    const res = await runJob('zipFiles', { files, time, date })
    download(new Uint8Array(res.bytes), ex.stemsZip, 'application/zip')
    return { exported: { name: ex.stemsZip } }
  }
  if (kind === 'loop' || kind === 'loop_stems') {
    const sc = Math.round(Number(scene))
    if (!S.piece.scenes[sc]) throw new Failure('unavailable', 'There is no scene ' + (sc + 1) + ' to loop.')
    const names = (ex.loops || [])[sc] || {}
    if (kind === 'loop') {
      const data = await loopBuffers(sc)
      const res = await runJob('wavMix', { parts: [{ at: 0, left: data.left, right: data.right }], total: data.frames, gain: 1, loop: true })
      download(new Uint8Array(res.bytes), names.wav, 'audio/wav')
      return { exported: { name: names.wav } }
    }
    const stems = await loopStemList(sc)
    const bySlot = new Map(stems.map((s) => [s.instrument, s]))
    const files = []
    for (const stem of names.stems || []) {
      const s = bySlot.get(stem.slot)
      if (!s) continue
      const res = await runJob('wavMix', { parts: [{ at: 0, left: s.left, right: s.right }], total: s.frames, gain: 1, loop: true })
      files.push({ name: stem.file, bytes: new Uint8Array(res.bytes) })
    }
    // The loop points in words beside the stems: the same forward loop every WAV carries in its smpl chunk.
    files.push({ name: names.loopJsonName, bytes: new TextEncoder().encode(names.loopText || '') })
    const { time, date } = dosStamp()
    const res = await runJob('zipFiles', { files, time, date })
    download(new Uint8Array(res.bytes), names.zip, 'application/zip')
    return { exported: { name: names.zip } }
  }
  throw new Failure('unavailable', 'Unknown export "' + kind + '".')
}

// ---------------------------------------------------------------------------------------------------------------
// Controls changed while the music plays: run Blood's live plan (whole part, loop, or slices) and cross-fade it
// in on the audio clock with the plan's times, no gap.
// ---------------------------------------------------------------------------------------------------------------

/** Asks for Blood's live plan to run. Only this instrument's part of this scene is rendered; the latest value
 *  wins, and a slider's stream of plans is gathered for a moment first. */
function control({ plan }) {
  let p
  try { p = JSON.parse(plan || '{}') } catch { return }
  if (!S.piece || S.status !== 'ready' || !p || p.instrument === undefined || p.scene === undefined) return
  S.perf.controlAsked = nowMs()
  liveAsk.set(p.instrument, { plan: p, token: ++liveSeq, asked: S.perf.controlAsked })
  runLiveControl(p.instrument)
}

function runLiveControl(inst) {
  if (liveBusy.has(inst)) return
  const ask = liveAsk.get(inst)
  if (!ask) return
  liveAsk.delete(inst)
  liveBusy.add(inst)
  const done = () => {
    liveBusy.delete(inst)
    if (liveAsk.has(inst) && !liveTimer) {
      liveTimer = setTimeout(() => { liveTimer = 0; for (const i of [...liveAsk.keys()]) runLiveControl(i) }, 25)
    }
  }
  renderLiveControl(inst, ask).then(done, done)
}

async function renderLiveControl(inst, ask) {
  if (!ask || !S.piece || S.status !== 'ready') return
  const p = ask.plan
  const piece = S.piece
  const info = piece.scenes[p.scene]
  if (!info) return
  liveToken.set(inst, ask.token)
  const stale = () => S.piece !== piece || liveToken.get(inst) !== ask.token
  if (p.mode === 'loop') {
    let res
    try { res = await loopRawJob({ score: p.score, scene: p.scene, instrument: inst, frames: p.frames }) } catch { return }
    if (!res.frames || stale()) return
    S.perf.partsRendered = (S.perf.partsRendered || 0) + 1
    S.perf.controlRendered = nowMs()
    await updateLoopRaw(p.scene, inst, { left: new Float32Array(res.left), right: new Float32Array(res.right), frames: res.frames }, p)
    return
  }
  invalidateLoopInstrument(p.scene, inst)
  if (p.mode === 'background') {
    let res
    try { res = await runJob('part', { score: p.score, scene: p.scene, instrument: inst }) } catch { return }
    if (res.frames <= 0 || stale()) return
    S.perf.partsRendered = (S.perf.partsRendered || 0) + 1
    S.buffers.set(p.scene + ':' + inst, { key: 'live:' + ask.token + ':' + p.scene + ':' + inst, scene: p.scene, instrument: inst, start: info.start, startFrame: p.startFrame !== undefined ? p.startFrame : Math.round(info.start * SR), frames: res.frames, dur: res.frames / SR, left: new Float32Array(res.left), right: new Float32Array(res.right) })
    return
  }
  // Playing: the slices Blood planned, rendered side by side, so the change is heard in a few hundred
  // milliseconds instead of after one whole-part render. Only this instrument's part of this scene is rendered.
  const jobs = (p.chunks || []).map((c) => runJob('part', { score: c.text, scene: 0, instrument: inst }).then((res) => ({ c, res })).catch(() => null))
  S.perf.partsRendered = (S.perf.partsRendered || 0) + (p.chunks || []).length
  const done = await Promise.all(jobs)
  if (stale()) return
  const chunks = []
  for (const d of done) {
    if (!d || !d.res || d.res.frames <= 0) continue
    const skip = Math.round(d.c.skip), want = Math.round(d.c.want)
    const n = Math.max(0, Math.min(d.res.frames - skip, want))
    if (n <= 0) continue
    chunks.push({ a: d.c.a, b: d.c.b, frames: n, left: new Float32Array(d.res.left, skip * 4, n), right: new Float32Array(d.res.right, skip * 4, n) })
  }
  S.perf.controlRendered = nowMs()
  scheduleLiveChunks(inst, info, chunks, p)
  S.liveSwaps = (S.liveSwaps || 0) + 1
  S.perf.controlSwapped = nowMs()
  liveWake()
  // Once the slider rests, the whole part is rendered once in the background, so a pause, a seek or a play from the
  // start has the new setting too. It is not started while another change may be coming: the slices need the workers.
  if (liveFinalTimer) clearTimeout(liveFinalTimer)
  liveFinalTimer = setTimeout(() => {
    liveFinalTimer = 0
    const token = ask.token
    runJob('part', { score: p.score, scene: p.scene, instrument: inst }).then((res) => {
      if (!res.frames || !S.piece || S.piece.scenes[p.scene] !== info || liveToken.get(inst) !== token) return
      S.perf.partsRendered = (S.perf.partsRendered || 0) + 1
      S.buffers.set(p.scene + ':' + inst, { key: 'livefull:' + token + ':' + p.scene + ':' + inst, scene: p.scene, instrument: inst, start: info.start, startFrame: p.startFrame !== undefined ? p.startFrame : Math.round(info.start * SR), frames: res.frames, dur: res.frames / SR, left: new Float32Array(res.left), right: new Float32Array(res.right) })
    }).catch(() => {})
  }, 900)
}

/** Cross-fades the freshly rendered slices in where the old source is, with the plan's times: the old fades out
 *  over fadeOut, the first slice rises at once, and the slices overlap at the edges so nothing clicks. */
function scheduleLiveChunks(inst, info, chunks, p) {
  if (!S.playing || S.loop >= 0 || !S.audio || !chunks.length) return
  const f = fadesOf(p)
  const X = p.overlap !== undefined ? p.overlap : 0.04
  const ctx = S.audio.ctx, now = ctx.currentTime
  const srcKey = S.piece.scenes.indexOf(info) + ':' + inst
  for (const s of S.sources) {
    if (s.key !== srcKey) continue
    s.key = ''
    s.retired = true
    try {
      const gn = s.gain.gain
      gn.cancelScheduledValues(now)
      gn.setValueAtTime(gn.value, now)
      gn.linearRampToValueAtTime(0, now + f.fadeOut)
      s.src.stop(now + f.stopAfter)
      s.src.onended = () => { try { s.src.disconnect() } catch {}; try { s.gain.disconnect() } catch {} }
    } catch {}
  }
  S.sources = S.sources.filter((s) => !s.retired)
  const when0 = now + (p.chunkDelay !== undefined ? p.chunkDelay : f.fadeOut)
  const atWhen = livePos() + (p.chunkDelay !== undefined ? p.chunkDelay : f.fadeOut)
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
    S.sources.push({ src, gain: g, key: srcKey, frames: true })
  })
}

// ---------------------------------------------------------------------------------------------------------------
// Capture: a new instrument learned from a sound (capture.wasm) — pick, record, learn; the score writes and the
// summaries are Blood's. This side keeps the take, renders plain jobs, and plays.
// ---------------------------------------------------------------------------------------------------------------

/** Keeps one take (mono samples at its own rate) and the peaks the waveform view draws: the downmix and the
 *  measuring happen in Blood in the worker (sinew_mono, sinew_take_peaks). */
async function decodeTake(arrayBuffer, name) {
  const au = audio()
  if (!au) throw new Failure('unavailable', 'There is no audio here to read a sound with.')
  let buf
  try { buf = await au.ctx.decodeAudioData(arrayBuffer.slice(0)) } catch (e) { throw new Failure('failed', 'That file could not be read as wav, mp3 or ogg.') }
  if (!buf || !buf.length) throw new Failure('failed', 'That sound is empty.')
  const chans = []
  for (let c = 0; c < buf.numberOfChannels; c++) chans.push(buf.getChannelData(c))
  const res = await runJob('takePrep', { chans, rate: buf.sampleRate })
  S.capture.take = { name, samples: new Float32Array(res.samples), rate: buf.sampleRate, seconds: res.seconds, peaks: new Float32Array(res.peaks), peak: res.peak }
  S.capture.learned = null
  return { take: { name, seconds: res.seconds, peaks: [...new Float32Array(res.peaks)] } }
}

/** capture_learn on the chosen cut of the take; answers Learned with the body's JSON for Blood to word. */
async function captureLearn({ start, end }) {
  const take = S.capture.take
  if (!take) throw new Failure('unavailable', 'Pick a sound file or record from the microphone first.')
  const s0 = clamp(Math.floor(Number(start) * take.rate), 0, Math.max(0, take.samples.length - 1))
  const s1 = clamp(Math.ceil(Number(end) * take.rate), s0 + 64, take.samples.length)
  const sub = take.samples.slice(s0, s1)
  if (sub.length < 400) throw new Failure('failed', 'That part of the sound is too short to learn.')
  const res = await runJob('capLearn', { samples: sub, rate: take.rate })
  const sure = Number.isFinite(Number(res.sure)) ? Number(res.sure) : 0
  S.capture.learned = { bodyText: res.body, sure }
  return { learned: { summary: '', sure, body: res.body } }
}

/** One note played on a learned instrument at once (its note path; `midi` is already the body note). */
async function captureNote({ slot, midi, velocity, seconds, change }) {
  try {
    const sl = Math.round(Number(slot))
    const cap = capBySlot(sl)
    if (!cap) return
    const au = audio()
    if (!au) return
    if (au.ctx.state === 'suspended') au.ctx.resume().catch(() => {})
    const ch = (change === undefined || change === null || String(change).trim() === '') ? (cap.change || '{}') : String(change)
    const notes = JSON.stringify([[0, Number(seconds) || 2.6, Number(midi), Number(velocity) || 0.8]])
    const res = await runJob('capPart', { body: cap.body, notes, change: ch })
    S.perf.captureNote = { key: Number(midi), frames: res.frames }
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
    liveWake()
  } catch (e) { if (typeof console !== 'undefined') console.warn('Sinew capture note: ' + ((e && e.message) || e)) }
}

/** Replaces the playing buffer of a learned part with `entry`, cross-fading the old one out at the playhead
 *  with the plan's times. */
function installCaptureBuffer(slot, scene, info, entry, p) {
  S.buffers.set(scene + ':' + slot, entry)
  if (!S.playing || S.loop >= 0 || !S.audio) return
  const f = fadesOf(p)
  const joinFade = p && p.joinFade !== undefined ? p.joinFade : 0.025
  const ctx = S.audio.ctx, now = ctx.currentTime, key = scene + ':' + slot
  const rel = livePos() - info.start
  if (rel >= entry.dur - (p && p.tailGuard !== undefined ? p.tailGuard : 0.01)) return
  for (const s of S.sources) {
    if (s.key !== key) continue
    s.key = ''; s.retired = true
    try {
      const gn = s.gain.gain
      gn.cancelScheduledValues(now); gn.setValueAtTime(gn.value, now); gn.linearRampToValueAtTime(0, now + f.fadeOut)
      s.src.stop(now + f.stopAfter)
      s.src.onended = () => { try { s.src.disconnect() } catch {}; try { s.gain.disconnect() } catch {} }
    } catch {}
  }
  S.sources = S.sources.filter((s) => !s.retired)
  // A change streaming in while the playhead is before the part starts waits for it; otherwise it joins at the playhead.
  if (rel < -(p && p.waitBefore !== undefined ? p.waitBefore : 0.05)) return
  const when = now + f.startDelay
  const startAt = when + Math.max(0, -rel)
  const offset = Math.max(0, rel)
  if (offset >= entry.dur - (p && p.endGuard !== undefined ? p.endGuard : 0.005)) return
  const src = ctx.createBufferSource()
  src.buffer = audioBufferOf(entry.key, entry)
  const g = ctx.createGain()
  g.gain.setValueAtTime(0, startAt)
  g.gain.linearRampToValueAtTime(1, startAt + joinFade)
  src.connect(g)
  g.connect(S.audio.inst[slot].gain)
  src.start(startAt, Math.min(offset, entry.dur - 0.001))
  S.sources.push({ src, gain: g, key, frames: true })
}

/** A learned part's change or home changed in the score (written in Blood): its plain job from the plan is
 *  rendered again, swapped in live while playing, and kept in the raw loops when they are kept. */
async function captureRender({ plan }) {
  let p
  try { p = JSON.parse(plan || '{}') } catch { return }
  const cap = capBySlot(p.slot)
  if (!cap || !S.piece) return
  const piece = S.piece
  cap.body = p.body; cap.notes = p.notes; cap.change = p.change; cap.key = p.key; cap.scene = p.scene
  const seq = ++capSeq
  try {
    const res = await runJob('capPart', { body: p.body, notes: p.notes, change: p.change })
    if (S.piece !== piece || seq !== capSeq || !res.frames) return
    const info = S.piece.scenes[p.scene]
    if (!info) return
    const entry = { key: 'livecap:' + p.slot + ':' + seq, scene: p.scene, instrument: p.slot, start: info.start, startFrame: p.startFrame, frames: res.frames, dur: res.frames / SR, left: new Float32Array(res.left), right: new Float32Array(res.right) }
    S.liveSwaps = (S.liveSwaps || 0) + 1
    installCaptureBuffer(p.slot, p.scene, info, entry, p)
    const re = rawLoops.get(p.scene)
    if (re && re.piece === S.piece) {
      const folded = await runJob('fold', { left: entry.left, right: entry.right, frames: re.frames })
      if (S.piece === piece && seq === capSeq) {
        await updateLoopRaw(p.scene, p.slot, { left: new Float32Array(folded.left), right: new Float32Array(folded.right), frames: folded.frames }, p)
      }
    } else if (S.loop >= 0) {
      S.loops.delete(p.scene); S.loopAll.delete(p.scene)
      if (S.loop === p.scene && S.playing) playFrom(S.pos)
    }
    liveWake()
  } catch (e) { if (typeof console !== 'undefined') console.warn('Sinew capture render: ' + ((e && e.message) || e)) }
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

/** Plays the learned body rebuilt from the cut: neutral change, one note at its root for `dur` seconds. */
async function captureHearRebuilt({ body, root, dur }) {
  if (!body) throw new Failure('unavailable', 'Learn the sound first.')
  const au = audio()
  if (!au) throw new Failure('unavailable', 'There is no audio here to play a sound with.')
  const res = await runJob('capPart', { body: String(body), notes: JSON.stringify([[0, Number(dur) || 1.5, Number(root) || 60, 0.7]]), change: '{}' })
  if (!res.frames) return
  const buf = au.ctx.createBuffer(2, res.frames, SR)
  buf.copyToChannel(new Float32Array(res.left), 0)
  buf.copyToChannel(new Float32Array(res.right), 1)
  playHearBuffer(buf)
}

// ---------------------------------------------------------------------------------------------------------------
// File picking (open a score, pick a sound, import a pack folder): the browser's own pickers, kept in the page
// so a check can hand them a file too. Microphone recording likewise.
// ---------------------------------------------------------------------------------------------------------------

const pickers = new Map()
function pickFiles(id, accept, multiple, directory) {
  return new Promise((resolve, reject) => {
    if (typeof document === 'undefined') { reject(new Failure('unavailable', 'Files cannot be picked here.')); return }
    let inp = pickers.get(id)
    if (inp && inp._waiter) { inp._waiter.reject(new Failure('cancelled', 'Another file was asked for.')); inp._waiter = null }
    if (!inp) {
      inp = document.createElement('input')
      inp.type = 'file'
      inp.id = id
      inp.accept = accept
      if (multiple) inp.multiple = true
      if (directory) inp.setAttribute('webkitdirectory', '')
      inp.setAttribute('aria-label', directory ? 'Sounds pack folder' : 'File')
      inp.style.cssText = 'position:fixed;left:-1000px;top:-1000px;width:1px;height:1px;opacity:0'
      document.body.append(inp)
      inp.addEventListener('change', () => {
        const w = inp._waiter; inp._waiter = null
        const fl = inp.files
        try { inp.value = '' } catch {}
        if (!w) return
        if (!fl || !fl.length) { w.reject(new Failure('cancelled', 'No file was chosen.')); return }
        w.resolve([...fl])
      })
      inp.addEventListener('cancel', () => { const w = inp._waiter; inp._waiter = null; if (w) w.reject(new Failure('cancelled', 'No file was chosen.')) })
      pickers.set(id, inp)
    }
    inp._waiter = { resolve, reject }
    inp.value = ''
    inp.click()
  })
}

function saveScore({ text, name }) {
  download(new TextEncoder().encode(String(text ?? '')), String(name || 'score.json'), 'application/json')
  return { exported: { name: String(name || 'score.json') } }
}

async function openScore() {
  const files = await pickFiles('sinew-open-score', '.json,application/json,text/plain', false, false)
  let score
  try { score = await files[0].text() } catch (e) { throw new Failure('failed', 'The file could not be read: ' + ((e && e.message) || e)) }
  return { opened: { name: files[0].name, score } }
}

async function pickSound() {
  const files = await pickFiles('sinew-sound-file', '.wav,.mp3,.ogg,audio/wav,audio/mpeg,audio/ogg,audio/*', false, false)
  emit({ reading: {} })
  return decodeTake(await files[0].arrayBuffer(), files[0].name)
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

// ---------------------------------------------------------------------------------------------------------------
// Foundry sounds: the manifest and WAVs shipped in assets/sounds/, or an imported pack remembered in this
// browser (IndexedDB). Playing decodes in the browser; making WAVs and the zip is Blood's in the worker.
// ---------------------------------------------------------------------------------------------------------------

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

/** Takes a manifest's text as the wall's sounds for the views: rebuilds the name map and lets them load anew.
 *  (What the manifest may be, and what its source is called, Blood decides in hear_sounds.) */
function setManifest(text) {
  S.sounds = null
  S.soundByName = new Map()
  S.soundIndex = new Map()
  S.soundBytes = new Map()
  S.soundBuffers = new Map()
  S.soundNow = new Map()
  try {
    const j = JSON.parse(text)
    S.sounds = j
    ;(j.sounds || []).forEach((e, i) => { S.soundByName.set(e.name, e); S.soundIndex.set(e.name, i) })
  } catch {}
  liveWake()
}

let pendingPack = null
/** Gathers a folder's pack (manifest.json and the WAV files beside it) for the app to judge; `keepPack` keeps it. */
async function adoptPack(fileList) {
  const files = [...(fileList || [])]
  const byName = new Map()
  for (const f of files) {
    byName.set(String(f.name).toLowerCase() === 'manifest.json' ? 'manifest.json' : f.name, f)
  }
  if (!byName.has('manifest.json')) throw new Failure('failed', 'That folder has no manifest.json in it.')
  const mf = byName.get('manifest.json')
  const text = await mf.text()
  const rel = mf.webkitRelativePath || ''
  const folder = rel.includes('/') ? rel.split('/')[0] : ''
  const fileMap = {}
  for (const [name, f] of byName) if (name !== 'manifest.json') fileMap[name] = f
  pendingPack = { source: String(folder), manifestText: text, files: fileMap }
  return { sounds: { json: text, source: String(folder), pack: true } }
}

/** The app found the folder just read good: it becomes the sounds in use and is remembered by the browser. */
async function keepPack() {
  const record = pendingPack
  pendingPack = null
  if (!record) return
  S.pack = { source: record.source, manifestText: record.manifestText, files: new Map(Object.entries(record.files)) }
  setManifest(record.manifestText)
  try { await packDbSet(record) } catch {}
}

async function loadSounds() {
  const rec = await packDbGet()
  if (rec && rec.manifestText) {
    S.pack = { source: rec.source || '', manifestText: rec.manifestText, files: new Map(Object.entries(rec.files || {})) }
    setManifest(rec.manifestText)
    return { sounds: { json: rec.manifestText, source: rec.source || '', pack: true } }
  }
  S.pack = null
  const text = await builtinText()
  setManifest(text)
  return { sounds: { json: text, source: '', pack: false } }
}

async function forgetPack() {
  try { await packDbSet(null) } catch {}
  S.pack = null
  const text = await builtinText()
  setManifest(text)
  return { sounds: { json: text, source: '', pack: false } }
}

async function importPack() {
  const files = await pickFiles('sinew-import-pack', '.json,.wav,application/json,audio/wav', true, true)
  return adoptPack(files)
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
      try { emit(await adoptPack(files)) }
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
    // The raw chord goes to Blood, which words it as undo or redo there; here only the DOM facts are encoded.
    if (k === 'z') {
      e.preventDefault(); e.stopPropagation(); e.stopImmediatePropagation()
      emit({ chord: { name: e.shiftKey ? 'meta+shift+z' : 'meta+z' } })
    } else if (k === 'y' && !e.shiftKey) {
      e.preventDefault(); e.stopPropagation(); e.stopImmediatePropagation()
      emit({ chord: { name: 'meta+y' } })
    }
  }, true)
}

/** Fetches one sound file under assets/sounds/, once (or from the imported pack's files). */
async function soundBytes(file) {
  if (S.soundBytes.has(file)) return S.soundBytes.get(file)
  let buf
  if (S.pack && S.pack.files && S.pack.files.has(file)) buf = await S.pack.files.get(file).arrayBuffer()
  else {
    const res = await fetch(new URL('assets/sounds/' + encodeURIComponent(file), document.baseURI).href)
    if (!res.ok) throw new Error('Sound file ' + file + ' could not be loaded (' + res.status + ').')
    buf = await res.arrayBuffer()
  }
  S.soundBytes.set(file, buf)
  return buf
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

/** The bytes of one manifest sound file made into a 24-bit WAV by the worker (sinew_wav_data), with its name. */
async function soundAsWav(file, wav) {
  const bytes = await soundBytes(file)
  if (/\.wav$/i.test(String(file))) return { name: wav, bytes: new Uint8Array(bytes) }
  const ab = await decodeSound48(bytes)
  const chans = []
  for (let c = 0; c < Math.max(1, Math.min(2, ab.numberOfChannels)); c++) chans.push(ab.getChannelData(c))
  const res = await runJob('wavData', { chans, rate: Math.round(ab.sampleRate) || 48000 })
  return { name: wav, bytes: new Uint8Array(res.bytes) }
}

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
      const bytes = await soundBytes(pick)
      buf = await au.ctx.decodeAudioData(bytes.slice(0))
      S.soundBuffers.set(pick, buf)
    }
    const src = au.ctx.createBufferSource()
    src.buffer = buf
    src.connect(S.soundBus)
    src.start()
    S.soundNow.set(entry.name, { at: typeof performance !== 'undefined' ? performance.now() : Date.now(), dur: buf.duration * 1000, file: pick, dry: !!(dry && dr.length) })
    S.perf.soundsPlayed = (S.perf.soundsPlayed || 0) + 1
    liveWake()
  } catch (e) {
    const msg = String((e && e.message) || e)
    if (typeof console !== 'undefined') console.warn('Sinew sound: ' + msg)
    if (/decode|ogg|vorbis|audio/i.test(msg) || (e && e.name === 'EncodingError')) {
      try { emit({ failed: new Failure('unavailable', OGG_WORDS) }) } catch {}
      throw new Failure('unavailable', OGG_WORDS)
    }
  }
}

/** Saves one sound file as a WAV made in the worker (file and wav name decided in Blood). */
async function exportSound({ file, wav }) {
  const made = await soundAsWav(String(file), String(wav))
  download(made.bytes, made.name, 'audio/wav')
  return { exported: { name: made.name } }
}

/** Saves every sound of the manifest as one stored zip of WAVs with the manifest, following Blood's plan:
 *  each file is fetched and decoded here, made into a WAV and packed in the worker file by file on one pinned
 *  worker, so no decoded sound waits in the page. */
async function exportSounds({ plan }) {
  let p
  try { p = JSON.parse(plan || '{}') } catch { throw new Failure('failed', 'The sounds export plan could not be read.') }
  await bootPool()
  const slot = packWorker()
  if (!slot) throw new Failure('unavailable', 'The sound workers are not running.')
  for (const f of p.files || []) {
    const made = await soundAsWav(f.from, f.to)
    await runJob('zipAdd', { name: made.name, bytes: made.bytes }, slot)
  }
  const extra = p.manifest ? new TextEncoder().encode(p.manifest) : null
  const { time, date } = dosStamp()
  const res = await runJob('zipFinish', { time, date, extraName: extra ? 'manifest.json' : null, extraBytes: extra }, slot)
  downloadBlob(new Blob([res.bytes], { type: 'application/zip' }), 'sinew_sounds.zip')
  return { exported: { name: 'sinew_sounds.zip' } }
}

// ---------------------------------------------------------------------------------------------------------------
// Live frames: the analysers packed once a frame for Blood's painters (see sinew/live.blood for the format).
// One compact Live event at most per drawn frame, only while something sounds or a short tail after it stops
// (3.5 s, while the glow Blood works out falls away).
// ---------------------------------------------------------------------------------------------------------------

let liveRaf = 0
let liveLastLoud = -1e9
const liveBuf = new Float32Array(2048)
const liveFreq = new Float32Array(1024)

function liveByte(v) { return Math.round(Math.min(255, Math.max(0, v))) }
function liveSampleByte(s) { return liveByte((Math.min(1, Math.max(-1, s)) * 0.5 + 0.5) * 255) }

function liveDownsample(buf, out, n) {
  // n samples over the 2048 window, each the mean of five at its stride centre (picking-down; the smoothing
  // of levels, waves and bands happens in Blood).
  for (let i = 0; i < n; i++) {
    const c = Math.min(2046, Math.floor(((i + 0.5) / n) * 2048))
    let sum = 0
    for (let k = -2; k <= 2; k++) sum += buf[Math.min(2047, Math.max(0, c + k))]
    out.push(liveSampleByte(sum / 5))
  }
}

function livePack(now) {
  const a = S.audio
  if (!a) return null
  const out = []
  const instAt = out.length
  out.push(1, 0) // version, entry count (filled below)
  let entries = 0
  let loud = false
  const slots = SLOTS()
  for (let i = 0; i < slots; i++) {
    const an = a.inst[i] && a.inst[i].analyser
    if (!an) continue
    an.getFloatTimeDomainData(liveBuf)
    let sum = 0
    for (let k = 0; k < 2048; k++) sum += liveBuf[k] * liveBuf[k]
    const rms = Math.sqrt(sum / 2048) * S.liveGain
    if (rms <= 0.00035) continue
    loud = true
    out.push(i, liveByte((rms / 0.2) * 255))
    liveDownsample(liveBuf, out, 128)
    entries++
  }
  out[instAt + 1] = entries
  a.scopeL.getFloatTimeDomainData(liveBuf)
  let msum = 0
  for (let k = 0; k < 2048; k++) msum += liveBuf[k] * liveBuf[k]
  const mixRms = Math.sqrt(msum / 2048)
  if (mixRms * 5.5 > 0.01) loud = true
  out.push(liveByte(Math.min(1, mixRms * 5.5) * 255))
  liveDownsample(liveBuf, out, 96)
  a.scopeL.getFloatFrequencyData(liveFreq)
  out.push(1024 & 255, (1024 >> 8) & 255)
  for (let g = 0; g < 1024; g++) {
    const byte = liveByte(((liveFreq[g] + 100) / 94) * 255)
    if (byte > 2) loud = true
    out.push(byte)
  }
  const sndAt = out.length
  out.push(0)
  let sndEntries = 0
  for (const [name, s] of S.soundNow) {
    const idx = S.soundIndex && S.soundIndex.get(name)
    if (idx === undefined) continue
    const age = now - s.at
    if (age < 0 || age >= s.dur + 400) continue
    const on = age < s.dur
    if (on) loud = true
    out.push(idx & 255, (idx >> 8) & 255, liveByte(Math.min(1, age / Math.max(1, s.dur)) * 255), on ? 1 : 0)
    sndEntries++
  }
  out[sndAt] = sndEntries
  if (loud) liveLastLoud = now
  return new Uint8Array(out)
}

function liveFrame(now) {
  liveRaf = 0
  if (!S.audio) return
  const sounding = S.playing || S.notes.size > 0
  if (!sounding && now - liveLastLoud >= 3500) return
  const packed = livePack(now)
  if (packed) emit({ live: { data: packed } })
  if (S.playing || S.notes.size > 0 || now - liveLastLoud < 3500) liveRaf = requestAnimationFrame(liveFrame)
}

function liveWake() {
  if (!S.audio) return
  // A wake means something may sound now (a note, a sound of the page): prime the tail so the first frame packs.
  liveLastLoud = Math.max(liveLastLoud, typeof performance !== 'undefined' ? performance.now() : Date.now())
  if (liveRaf) return
  liveRaf = requestAnimationFrame(liveFrame)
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
  gain,
  loop,
  note,
  control,
  export: exportFile,
  saveScore,
  openScore,
  loadSounds,
  playSound,
  exportSound,
  exportSounds,
  importPack,
  keepPack,
  forgetPack,
  pickSound,
  micStart,
  micStop,
  captureLearn,
  captureNote,
  captureRender,
  captureHearCut,
  captureHearRebuilt,
}
