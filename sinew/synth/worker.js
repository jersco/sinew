// One module worker of the synth pool. It loads engine.wasm once and answers jobs: check a score, render a scene's
// part for one instrument, render a seamless scene loop, or render one keyboard note. Buffers go back zero-copy.
const SR = 48000

let E = null
const ready = (async () => {
  const url = new URL('./engine.wasm', import.meta.url)
  const res = await fetch(url)
  if (!res.ok) throw new Error(`engine.wasm could not be loaded (${res.status}).`)
  const bytes = await res.arrayBuffer()
  const { instance } = await WebAssembly.instantiate(bytes, {})
  E = instance.exports
  if (E.__wasm_call_ctors) E.__wasm_call_ctors()
  for (const name of ['memory', 'blood_alloc', 'blood_free', 'sinew_check', 'sinew_frames', 'sinew_part', 'sinew_note', 'sinew_loop']) {
    if (!(name in E)) throw new Error(`engine.wasm has no ${name}.`)
  }
})()

// capture.wasm (Capture): learn a body from a recording, render notes on a learned body. Loaded beside the engine.
const C = { E: null }
const captureReady = (async () => {
  try {
    const url = new URL('./capture.wasm', import.meta.url)
    const res = await fetch(url)
    if (!res.ok) return false
    const { instance } = await WebAssembly.instantiate(await res.arrayBuffer(), {})
    const E = instance.exports
    if (E.__wasm_call_ctors) E.__wasm_call_ctors()
    for (const name of ['memory', 'blood_alloc', 'blood_free', 'capture_learn', 'capture_frames', 'capture_render']) if (!(name in E)) return false
    C.E = E
    return true
  } catch { return false }
})()

ready.then(
  () => self.postMessage({ booted: true }),
  (e) => self.postMessage({ booted: false, error: String((e && e.message) || e) }),
)

const decoder = new TextDecoder()

function alloc(n) { return allocIn(E, n) }
function allocIn(E, n) {
  const p = E.blood_alloc(n, 16) >>> 0
  if (p === 0 || p === 0xffffffff) throw new Error('The sound engine ran out of memory.')
  return p
}

/** Puts the score's bytes in the engine's memory. Returns [pointer, length]. */
function putScore(text) {
  const bytes = new TextEncoder().encode(text)
  const p = alloc(Math.max(1, bytes.length))
  new Uint8Array(E.memory.buffer, p, bytes.length).set(bytes)
  return [p, bytes.length]
}

function check(score) {
  const [sp, len] = putScore(score)
  const op = alloc(8192)
  try {
    const r = E.sinew_check(sp, len, op, 8192)
    if (r > 0) return { error: decoder.decode(new Uint8Array(E.memory.buffer, op, Math.min(r, 8192))) }
    if (r < 0) return { error: 'The score could not be read.' }
    return { error: '' }
  } finally {
    E.blood_free(op, 8192)
    E.blood_free(sp, Math.max(1, len))
  }
}

/** Renders `frames` frames with `call(leftPtr, rightPtr, frames)`, copying them out. */
function render(frames, call) {
  const bytes = frames * 4
  const lp = alloc(bytes)
  const rp = alloc(bytes)
  try {
    const r = call(lp, rp, frames)
    if (r < 0) throw new Error('The sound engine could not render this.')
    const n = Math.max(0, Math.min(r, frames))
    const left = new Float32Array(E.memory.buffer, lp, n).slice()
    const right = new Float32Array(E.memory.buffer, rp, n).slice()
    return { frames: n, left: left.buffer, right: right.buffer }
  } finally {
    E.blood_free(lp, bytes)
    E.blood_free(rp, bytes)
  }
}

function part(score, scene, instrument) {
  const [sp, len] = putScore(score)
  try {
    const frames = E.sinew_frames(sp, len, scene, instrument)
    if (frames === 0) return { frames: 0, left: new ArrayBuffer(0), right: new ArrayBuffer(0) }
    if (frames < 0) throw new Error('The sound engine could not read this score.')
    return render(frames, (lp, rp, n) => E.sinew_part(sp, len, scene, instrument, lp, n, rp, n))
  } finally {
    E.blood_free(sp, Math.max(1, len))
  }
}

function loop(score, scene, instrument, frames) {
  const [sp, len] = putScore(score)
  try {
    return render(frames, (lp, rp, n) => E.sinew_loop(sp, len, scene, instrument, lp, n, rp, n))
  } finally {
    E.blood_free(sp, Math.max(1, len))
  }
}

/** One instrument's raw (unscaled) loop of a scene, folded to its exact length: fast, renders only that instrument. */
function loopRaw(score, scene, instrument, frames) {
  if (typeof E.sinew_loop_raw !== 'function') throw new Error('engine.wasm has no sinew_loop_raw.')
  const [sp, len] = putScore(score)
  try {
    return render(frames, (lp, rp, n) => E.sinew_loop_raw(sp, len, scene, instrument, lp, n, rp, n))
  } finally {
    E.blood_free(sp, Math.max(1, len))
  }
}

function note({ instrument, midi, velocity, seconds, a, b, c }) {
  const frames = Math.max(1, Math.round(seconds * SR))
  return render(frames, (lp, rp, n) => E.sinew_note(instrument, midi, velocity, seconds, a, b, c, lp, n, rp, n))
}

/** capture_learn on mono samples: the body JSON text, the notes text and the sure value. */
function capLearn({ samples, rate }) {
  const E = C.E
  if (!E) throw new Error('capture.wasm is not loaded.')
  const sp = allocIn(E, samples.byteLength)
  new Float32Array(E.memory.buffer, sp, samples.length).set(samples)
  const ob = allocIn(E, 262144), on = allocIn(E, 8192)
  try {
    const sure = E.capture_learn(sp, samples.length, rate, ob, 262144, on, 8192)
    const read = (p, cap) => { const u = new Uint8Array(E.memory.buffer, p, cap); const e = u.indexOf(0); return decoder.decode(u.subarray(0, e < 0 ? cap : e)) }
    const body = read(ob, 262144), notes = read(on, 8192)
    if (sure < 0) throw new Error(notes || 'The sound could not be learned.')
    return { sure, body, notes }
  } finally {
    E.blood_free(sp, samples.byteLength); E.blood_free(ob, 262144); E.blood_free(on, 8192)
  }
}

/** capture_frames / capture_render: body, notes [[at_s, dur_s, midi, vel]...] and change JSON text. */
function capPart({ body, notes, change }) {
  const E = C.E
  if (!E) throw new Error('capture.wasm is not loaded.')
  const enc = new TextEncoder()
  const put = (text) => { const u = enc.encode(text); const p = allocIn(E, Math.max(1, u.length)); if (u.length) new Uint8Array(E.memory.buffer, p, u.length).set(u); return [p, u.length] }
  const [bp, bl] = put(body), [np, nl] = put(notes), [cp, cl] = put(change || '{}')
  try {
    const frames = E.capture_frames(bp, bl, np, nl, cp, cl)
    if (frames <= 0) return { frames: 0, left: new ArrayBuffer(0), right: new ArrayBuffer(0) }
    const bytes = frames * 4
    const lp = allocIn(E, bytes), rp = allocIn(E, bytes)
    try {
      const got = E.capture_render(bp, bl, np, nl, cp, cl, lp, frames, rp, frames)
      if (got < 0) throw new Error('The captured body could not be rendered.')
      const n = Math.max(0, Math.min(got, frames))
      return { frames: n, left: new Float32Array(E.memory.buffer, lp, n).slice().buffer, right: new Float32Array(E.memory.buffer, rp, n).slice().buffer }
    } finally {
      E.blood_free(lp, bytes); E.blood_free(rp, bytes)
    }
  } finally {
    E.blood_free(bp, Math.max(1, bl)); E.blood_free(np, Math.max(1, nl)); E.blood_free(cp, Math.max(1, cl))
  }
}

function handle(job) {
  switch (job.op) {
    case 'check':
      return { out: check(job.score), transfer: [] }
    case 'part':
      return { out: part(job.score, job.scene, job.instrument), transfer: ['left', 'right'] }
    case 'loop':
      return { out: loop(job.score, job.scene, job.instrument, job.frames), transfer: ['left', 'right'] }
    case 'loopRaw':
      return { out: loopRaw(job.score, job.scene, job.instrument, job.frames), transfer: ['left', 'right'] }
    case 'note':
      return { out: note(job), transfer: ['left', 'right'] }
    case 'capPart':
      return { out: capPart(job), transfer: ['left', 'right'] }
    case 'capLearn':
      return { out: capLearn(job), transfer: [] }
    default:
      throw new Error(`Unknown job ${job.op}.`)
  }
}

self.onmessage = async (ev) => {
  const job = ev.data || {}
  try {
    await ready
    if (job.op === 'capPart' || job.op === 'capLearn') await captureReady
    const { out, transfer } = handle(job)
    self.postMessage({ id: job.id, ok: true, ...out }, transfer.map((k) => out[k]))
  } catch (e) {
    self.postMessage({ id: job.id, ok: false, error: String((e && e.message) || e) })
  }
}
