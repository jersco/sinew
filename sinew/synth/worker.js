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
  for (const name of ['memory', 'blood_alloc', 'blood_free', 'sinew_check', 'sinew_frames', 'sinew_part', 'sinew_note', 'sinew_loop', 'sinew_sum_gain', 'sinew_fold_stereo', 'sinew_scale_stereo', 'sinew_loop_build', 'sinew_wav_mix', 'sinew_wav_data', 'sinew_zip', 'sinew_mono', 'sinew_take_peaks']) {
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

// ---- Packed buffers for the Blood sample maths (sinew_sum_gain and friends in wasm/wasm.blood) ----
// The worker only packs copies into the engine's memory and reads results back; every sum, peak, scale, fold,
// WAV byte and zip byte is computed in Blood.

function putF32(arr) {
  const p = alloc(Math.max(4, arr.byteLength))
  if (arr.length) new Float32Array(E.memory.buffer, p, arr.length).set(arr)
  return p
}
function putF64(v) {
  const p = alloc(8)
  new Float64Array(E.memory.buffer, p, 1)[0] = v
  return p
}
function putU32(arr) {
  const p = alloc(Math.max(4, arr.byteLength))
  new Uint32Array(E.memory.buffer, p, arr.length).set(arr)
  return p
}
function putBytes(bytes) {
  const p = alloc(Math.max(1, bytes.byteLength))
  if (bytes.length) new Uint8Array(E.memory.buffer, p, bytes.length).set(bytes)
  return p
}
function freeAll(list) { for (const [p, n] of list) E.blood_free(p, Math.max(1, n)) }

/** Packs placed parts ([{at, left, right}]) back to back; returns pointers and the offset/length tables. */
function packParts(parts) {
  const totalL = parts.reduce((a, p) => a + p.left.length, 0)
  const pl = new Float32Array(totalL), pr = new Float32Array(totalL)
  const off = new Uint32Array(parts.length), len = new Uint32Array(parts.length)
  let at = 0
  parts.forEach((p, i) => { off[i] = p.at; len[i] = p.left.length; pl.set(p.left, at); pr.set(p.right, at); at += p.left.length })
  const lp = putF32(pl), rp = putF32(pr), op = putU32(off), np = putU32(len)
  return { lp, rp, op, np, off, len, pl, pr, ptrs: [[lp, pl.byteLength], [rp, pr.byteLength], [op, off.byteLength], [np, len.byteLength]] }
}

/** The one mix gain of the placed parts summed to `total` frames (sinew_sum_gain). */
function sumGain({ parts, total }) {
  const pk = packParts(parts)
  const gp = alloc(16)
  try {
    const r = E.sinew_sum_gain(pk.lp, pk.pl.length, pk.rp, pk.pr.length, pk.op, pk.off.length, pk.np, pk.len.length, total, gp, 2)
    if (r !== 0) throw new Error('The sound engine could not sum this mix.')
    const gv = new Float64Array(E.memory.buffer, gp, 2); return { gain: gv[0], peak: gv[1] }
  } finally { freeAll([...pk.ptrs, [gp, 16]]) }
}

/** Folds one rendered part onto a loop of `frames` (sinew_fold_stereo), returning the loop's buffers. */
function foldBuf({ left, right, frames }) {
  const lp = putF32(left), rp = putF32(right)
  try {
    const r = E.sinew_fold_stereo(lp, left.length, rp, right.length, frames)
    if (r !== frames) throw new Error('The sound engine could not fold this loop.')
    return { frames, left: new Float32Array(E.memory.buffer, lp, frames).slice().buffer, right: new Float32Array(E.memory.buffer, rp, frames).slice().buffer }
  } finally { freeAll([[lp, left.byteLength], [rp, right.byteLength]]) }
}

/** A scaled copy of one buffer (sinew_scale_stereo). */
function scaleBuf({ left, right, gain }) {
  const lp = putF32(left), rp = putF32(right), gp = putF64(gain)
  try {
    const r = E.sinew_scale_stereo(lp, left.length, rp, right.length, gp, 1)
    if (r !== 0) throw new Error('The sound engine could not scale this sound.')
    return { frames: left.length, left: new Float32Array(E.memory.buffer, lp, left.length).slice().buffer, right: new Float32Array(E.memory.buffer, rp, right.length).slice().buffer }
  } finally { freeAll([[lp, left.byteLength], [rp, right.byteLength], [gp, 8]]) }
}

/** The scaled loop mix and stems of packed raw loops (sinew_loop_build): one slab, mix first then stems. */
function loopBuild({ parts, frames }) {
  const count = parts.length
  const pl = new Float32Array(count * frames), pr = new Float32Array(count * frames)
  parts.forEach((p, i) => { pl.set(p.left.subarray(0, frames), i * frames); pr.set(p.right.subarray(0, frames), i * frames) })
  const lp = putF32(pl), rp = putF32(pr), gp = putF64(0)
  const need = (count + 1) * frames * 2
  const op = alloc(Math.max(4, need * 4))
  try {
    const r = E.sinew_loop_build(lp, pl.length, rp, pr.length, frames, count, gp, 1, op, need)
    if (r !== 0) throw new Error('The sound engine could not build this loop.')
    return { frames, scale: new Float64Array(E.memory.buffer, gp, 1)[0], slab: new Float32Array(E.memory.buffer, op, need).slice().buffer }
  } finally { freeAll([[lp, pl.byteLength], [rp, pr.byteLength], [gp, 8], [op, need * 4]]) }
}

/** A 24-bit WAV of placed parts at `gain`, two passes (sinew_wav_mix asks its size first). */
function wavMix({ parts, total, gain, loop }) {
  const pk = packParts(parts)
  const gp = putF64(gain)
  try {
    const need = E.sinew_wav_mix(pk.lp, pk.pl.length, pk.rp, pk.pr.length, pk.op, pk.off.length, pk.np, pk.len.length, total, gp, 1, loop ? 1 : 0, 0, 0)
    if (!(need > 0)) throw new Error('The sound engine could not write this WAV.')
    const op = alloc(need)
    try {
      const r = E.sinew_wav_mix(pk.lp, pk.pl.length, pk.rp, pk.pr.length, pk.op, pk.off.length, pk.np, pk.len.length, total, gp, 1, loop ? 1 : 0, op, need)
      if (r !== need) throw new Error('The sound engine could not write this WAV.')
      return { bytes: new Uint8Array(E.memory.buffer, op, need).slice().buffer }
    } finally { freeAll([[op, need]]) }
  } finally { freeAll([...pk.ptrs, [gp, 8]]) }
}

/** A 24-bit WAV of decoded channels (sinew_wav_data), two passes. */
function wavData({ chans, rate }) {
  const frames = chans[0].length
  const packed = new Float32Array(frames * chans.length)
  chans.forEach((c, i) => packed.set(c, i * frames))
  const pp = putF32(packed)
  try {
    const need = E.sinew_wav_data(pp, packed.length, frames, chans.length, rate, 0, 0)
    if (!(need > 0)) throw new Error('The sound engine could not write this WAV.')
    const op = alloc(need)
    try {
      const r = E.sinew_wav_data(pp, packed.length, frames, chans.length, rate, op, need)
      if (r !== need) throw new Error('The sound engine could not write this WAV.')
      return { bytes: new Uint8Array(E.memory.buffer, op, need).slice().buffer }
    } finally { freeAll([[op, need]]) }
  } finally { freeAll([[pp, packed.byteLength]]) }
}

/** A stored zip of [{name, bytes}] stamped with DOS `time`/`date` (sinew_zip), two passes. */
function zipOf(files, time, date) {
  const enc = new TextEncoder()
  let total = 0
  const names = files.map((f) => enc.encode(f.name))
  files.forEach((f, i) => { total += names[i].length + f.bytes.length })
  const packed = new Uint8Array(total)
  const table = new Uint32Array(files.length * 4)
  let at = 0
  files.forEach((f, i) => {
    table[i * 4] = at; packed.set(names[i], at); at += names[i].length
    table[i * 4 + 1] = names[i].length; table[i * 4 + 2] = at; packed.set(f.bytes, at); table[i * 4 + 3] = f.bytes.length; at += f.bytes.length
  })
  const pp = putBytes(packed), tp = putU32(table)
  try {
    const need = E.sinew_zip(pp, packed.length, tp, table.length, time, date, 0, 0)
    if (!(need > 0)) throw new Error('The sound engine could not write this zip.')
    const op = alloc(need)
    try {
      const r = E.sinew_zip(pp, packed.length, tp, table.length, time, date, op, need)
      if (r !== need) throw new Error('The sound engine could not write this zip.')
      return { bytes: new Uint8Array(E.memory.buffer, op, need).slice().buffer }
    } finally { freeAll([[op, need]]) }
  } finally { freeAll([[pp, packed.byteLength], [tp, table.byteLength]]) }
}

function zipFiles({ files, time, date }) {
  return zipOf(files.map((f) => ({ name: f.name, bytes: f.bytes instanceof Uint8Array ? f.bytes : new Uint8Array(f.bytes) })), time, date)
}

// The sounds zip is built file by file on one pinned worker (zipAdd…zipFinish): each decoded sound's WAV joins
// the pack as its own chunk, so no decoded sound waits in the page. The zip bytes themselves are Blood's.
let packChunks = []
function zipAdd({ name, bytes }) {
  packChunks.push({ name, bytes: bytes instanceof Uint8Array ? bytes : new Uint8Array(bytes) })
  return {}
}
function zipFinish({ time, date, extraName, extraBytes }) {
  const files = [...packChunks]
  packChunks = []
  if (extraName) files.push({ name: extraName, bytes: extraBytes instanceof Uint8Array ? extraBytes : new Uint8Array(extraBytes) })
  return zipOf(files, time, date)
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

/** A decoded take prepared for the wave view: downmixed to mono and its peaks measured, both in Blood
 *  (sinew_mono, sinew_take_peaks). Channels arrive as decoded channel data. */
function takePrep({ chans, rate }) {
  const frames = chans[0].length
  const packed = new Float32Array(frames * chans.length)
  chans.forEach((c, i) => packed.set(c, i * frames))
  const pp = putF32(packed)
  const mp = alloc(Math.max(4, frames * 4))
  const kp = alloc(Math.max(4, 240 * 4))
  const ep = alloc(8)
  try {
    if (E.sinew_mono(pp, packed.length, chans.length, frames, mp, frames) !== 0) throw new Error('The sound engine could not read this take.')
    const got = E.sinew_take_peaks(mp, frames, kp, 240, ep, 1)
    if (got !== frames) throw new Error('The sound engine could not read this take.')
    return {
      samples: new Float32Array(E.memory.buffer, mp, frames).slice().buffer,
      peaks: new Float32Array(E.memory.buffer, kp, 240).slice().buffer,
      peak: new Float32Array(E.memory.buffer, ep, 1)[0],
      seconds: frames / rate,
    }
  } finally { freeAll([[pp, packed.byteLength], [mp, frames * 4], [kp, 240 * 4], [ep, 8]]) }
}

function handle(job) {
  switch (job.op) {
    case 'check':
      return { out: check(job.score), transfer: [] }
    case 'part':
      return { out: part(job.score, job.scene, job.instrument), transfer: ['left', 'right'] }
    case 'sumGain':
      return { out: sumGain(job), transfer: [] }
    case 'fold':
      return { out: foldBuf(job), transfer: ['left', 'right'] }
    case 'scaleBuf':
      return { out: scaleBuf(job), transfer: ['left', 'right'] }
    case 'loopBuild':
      return { out: loopBuild(job), transfer: ['slab'] }
    case 'wavMix':
      return { out: wavMix(job), transfer: ['bytes'] }
    case 'wavData':
      return { out: wavData(job), transfer: ['bytes'] }
    case 'zipFiles':
      return { out: zipFiles(job), transfer: ['bytes'] }
    case 'zipAdd':
      return { out: zipAdd(job), transfer: [] }
    case 'zipFinish':
      return { out: zipFinish(job), transfer: ['bytes'] }
    case 'loopRaw':
      return { out: loopRaw(job.score, job.scene, job.instrument, job.frames), transfer: ['left', 'right'] }
    case 'note':
      return { out: note(job), transfer: ['left', 'right'] }
    case 'capPart':
      return { out: capPart(job), transfer: ['left', 'right'] }
    case 'takePrep':
      return { out: takePrep(job), transfer: ['samples', 'peaks'] }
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
