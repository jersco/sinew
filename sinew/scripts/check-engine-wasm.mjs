// Node check for sinew/synth/engine.wasm: every instrument the engine knows (0..COUNT-1, including
// choir 18, horns 19 and strings 1) must play both a keyboard note (sinew_note) and a score part
// (sinew_frames + sinew_part): frames > 0 and not silent.
// Run: node scripts/check-engine-wasm.mjs   (from sinew/, after scripts/build-engine.sh)
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const here = path.dirname(fileURLToPath(import.meta.url))
const sinew = path.resolve(here, '..')
const SR = 48000

const { instance } = await WebAssembly.instantiate(fs.readFileSync(path.join(sinew, 'synth', 'engine.wasm')), {})
const E = instance.exports
if (E.__wasm_call_ctors) E.__wasm_call_ctors()
for (const name of ['memory', 'blood_alloc', 'blood_free', 'sinew_check', 'sinew_frames', 'sinew_part', 'sinew_note', 'sinew_loop', 'sinew_loop_raw']) {
  if (!(name in E)) throw new Error('engine.wasm has no ' + name)
}
function alloc(n) {
  const p = E.blood_alloc(Math.max(1, n), 16) >>> 0
  if (p === 0 || p === 0xffffffff) throw new Error('engine.wasm ran out of memory')
  return p
}
function putScore(text) {
  const bytes = new TextEncoder().encode(text)
  const p = alloc(bytes.length)
  new Uint8Array(E.memory.buffer, p, bytes.length).set(bytes)
  return [p, bytes.length]
}
const decoder = new TextDecoder()
function check(score) {
  const [sp, len] = putScore(score)
  const op = alloc(8192)
  try {
    const r = E.sinew_check(sp, len, op, 8192)
    return r > 0 ? decoder.decode(new Uint8Array(E.memory.buffer, op, Math.min(r, 8192))) : ''
  } finally {
    E.blood_free(op, 8192)
    E.blood_free(sp, Math.max(1, len))
  }
}

// One keyboard note through sinew_note, `seconds` long.
function note(instrument, midi, velocity, seconds, a, b, c) {
  const frames = Math.max(1, Math.round(seconds * SR))
  const bytes = frames * 4
  const lp = alloc(bytes), rp = alloc(bytes)
  try {
    const got = E.sinew_note(instrument, midi, velocity, seconds, a, b, c, lp, frames, rp, frames)
    if (got < 0) throw new Error(`sinew_note(${instrument}) returned ${got}`)
    const left = new Float32Array(E.memory.buffer, lp, Math.min(got, frames)).slice()
    const right = new Float32Array(E.memory.buffer, rp, Math.min(got, frames)).slice()
    return { frames: got, left, right }
  } finally {
    E.blood_free(lp, bytes)
    E.blood_free(rp, bytes)
  }
}

// One short score part through sinew_frames and sinew_part.
function part(instrumentName, instrument) {
  const inst = instrument ?? instrumentName
  const score = JSON.stringify({
    title: 'Line check', seed: 7,
    room: { size: 0.5, damp: 0.5, wet: 0 },
    scenes: [{
      name: 's', bpm: 120, beats_per_bar: 4, bars: 2,
      parts: [{ instrument: instrumentName, notes: [[0, 1, 60, 0.6], [1, 1, 62, 0.6], [2, 1, 64, 0.6]] }],
    }],
  })
  const err = check(score)
  if (err) throw new Error('sinew_check refused the check score: ' + err)
  const [sp, len] = putScore(score)
  try {
    const frames = E.sinew_frames(sp, len, 0, inst)
    if (!(frames > 0)) throw new Error(`sinew_frames(${instrumentName} ${inst}) returned ${frames}`)
    const bytes = frames * 4
    const lp = alloc(bytes), rp = alloc(bytes)
    try {
      const got = E.sinew_part(sp, len, 0, inst, lp, frames, rp, frames)
      if (!(got > 0)) throw new Error(`sinew_part(${instrumentName} ${inst}) returned ${got}`)
      const n = Math.min(got, frames)
      const left = new Float32Array(E.memory.buffer, lp, n).slice()
      const right = new Float32Array(E.memory.buffer, rp, n).slice()
      return { frames: got, left, right }
    } finally {
      E.blood_free(lp, bytes)
      E.blood_free(rp, bytes)
    }
  } finally {
    E.blood_free(sp, Math.max(1, len))
  }
}

function peakOf(r) {
  let p = 0, bad = false
  for (let i = 0; i < r.frames; i++) {
    const a = r.left[i], b = r.right[i]
    if (!Number.isFinite(a) || !Number.isFinite(b)) bad = true
    if (Math.abs(a) > p) p = Math.abs(a)
    if (Math.abs(b) > p) p = Math.abs(b)
  }
  if (bad) throw new Error('rendered sound is not finite')
  return p
}

// Instruments 12..22 (the stock ones, choir and horns) and all twenty-three: note and part must sound.
const all = [
  ['piano', 0], ['strings', 1], ['clarinet', 2], ['flute', 3], ['vibes', 4], ['harp', 5],
  ['bass', 6], ['guitar', 7], ['brushes', 8], ['frame', 9], ['taiko', 10], ['waterphone', 11],
  ['lute', 12], ['recorder', 13], ['dulcimer', 14], ['hurdygurdy', 15], ['shawm', 16], ['bells', 17],
  ['choir', 18], ['horns', 19],
  ['cello', 20], ['greatbell', 21], ['growl', 22],
]
for (const [name, idx] of all) {
  const n = note(idx, 60, 0.6, 0.7, 0.5, 0.5, 0.5)
  const np = peakOf(n)
  if (!(n.frames > 0) || !(np > 0.001)) throw new Error(`sinew_note(${idx} ${name}) is silent: frames ${n.frames}, peak ${np}`)
  const p = part(name, idx)
  const pp = peakOf(p)
  if (!(p.frames > 0) || !(pp > 0.001)) throw new Error(`sinew_part(${name}) is silent: frames ${p.frames}, peak ${pp}`)
  console.log(`${name.padEnd(11)} note ${String(n.frames).padStart(6)} frames peak ${np.toFixed(3)} | part ${String(p.frames).padStart(7)} frames peak ${pp.toFixed(3)}`)
}
// ---- Raw loop stems (sinew_loop_raw) ----
function sceneFrames(sc) {
  const bpm = Number(sc.bpm)
  const pts = Array.isArray(sc.tempo) ? sc.tempo : []
  const beat = Number(sc.bars) * Number(sc.beats_per_bar)
  const secondsAt = (b) => {
    if (pts.length === 0) return b * (60 / bpm)
    if (b <= 0) return 0
    const v0 = pts[0][1], b0 = pts[0][0]
    if (b <= b0) return 60 * b / v0
    let total = 60 * b0 / v0, cb = b0, cv = v0
    for (let i = 1; i < pts.length; i++) {
      const nb = pts[i][0], nv = pts[i][1]
      const to = Math.min(b, nb)
      if (to > cb) {
        const span = nb - cb, k = (nv - cv) / span
        if (Math.abs(k) < 1e-12) total += 60 * (to - cb) / cv
        else total += (60 / k) * Math.log((cv + k * (to - cb)) / cv)
      }
      if (b <= nb) return total
      cb = nb; cv = nv
    }
    if (b > cb) total += 60 * (b - cb) / cv
    return total
  }
  return Math.round(secondsAt(beat) * 48000)
}
function loopCall(sp, sl, scene, instrument, frames, raw) {
  const bytes = frames * 4
  const lp = alloc(bytes), rp = alloc(bytes)
  try {
    const t0 = performance.now()
    const got = raw
      ? E.sinew_loop_raw(sp, sl, scene, instrument, lp, frames, rp, frames)
      : E.sinew_loop(sp, sl, scene, instrument, lp, frames, rp, frames)
    const ms = performance.now() - t0
    if (got !== frames) throw new Error(`${raw ? 'sinew_loop_raw' : 'sinew_loop'}(${scene}, ${instrument}) returned ${got}, wanted ${frames}`)
    return {
      ms,
      left: new Float32Array(E.memory.buffer, lp, frames).slice(),
      right: new Float32Array(E.memory.buffer, rp, frames).slice(),
    }
  } finally {
    E.blood_free(lp, bytes)
    E.blood_free(rp, bytes)
  }
}
function maxAbsDiff(a, b, n) {
  let m = 0
  for (let i = 0; i < n; i++) {
    const dl = Math.abs(a.left[i] - b.left[i])
    const dr = Math.abs(a.right[i] - b.right[i])
    if (dl > m) m = dl
    if (dr > m) m = dr
  }
  return m
}
function peakOfLR(left, right) {
  let p = 0
  for (let i = 0; i < left.length; i++) {
    const a = Math.abs(left[i]), b = Math.abs(right[i])
    if (a > p) p = a
    if (b > p) p = b
  }
  return p
}
{
  // Scene 3 of the piece: prove raw loops + one shared gain == sinew_loop, and time both ways.
  const scoreText = fs.readFileSync(path.join(sinew, 'scores', 'blood_vigil.json'), 'utf8')
  const parsed = JSON.parse(scoreText)
  const sceneIdx = 3
  const scene = parsed.scenes[sceneIdx]
  const frames = sceneFrames(scene)
  const idOf = new Map(all.map(([name, idx]) => [name, idx]))
  const instruments = [...new Set(scene.parts.map((p) => typeof p.instrument === 'number' ? Math.round(p.instrument) : idOf.get(p.instrument)))]
    .filter((x) => x !== undefined)
    .sort((a, b) => a - b)
  const [sp, sl] = putScore(scoreText)
  try {
    // Old way: Studio calls sinew_loop once per instrument in the scene; every call renders all.
    let oldMs = 0
    const oldStems = new Map()
    for (const inst of instruments) {
      const r = loopCall(sp, sl, sceneIdx, inst, frames, false)
      oldMs += r.ms
      oldStems.set(inst, r)
    }
    // New way: sinew_loop_raw once per instrument, sum, peak, one shared gain.
    const tNew0 = performance.now()
    const rawStems = new Map()
    const sumL = new Float32Array(frames), sumR = new Float32Array(frames)
    for (const inst of instruments) {
      const r = loopCall(sp, sl, sceneIdx, inst, frames, true)
      rawStems.set(inst, r)
      for (let i = 0; i < frames; i++) {
        sumL[i] = sumL[i] + r.left[i]
        sumR[i] = sumR[i] + r.right[i]
      }
    }
    const peak = peakOfLR(sumL, sumR)
    const limit = Math.fround(0.89)
    const g = peak > limit ? Math.fround(limit / peak) : 1.0
    const scaledL = new Float32Array(frames), scaledR = new Float32Array(frames)
    for (let i = 0; i < frames; i++) {
      scaledL[i] = sumL[i] * g
      scaledR[i] = sumR[i] * g
    }
    const newMs = performance.now() - tNew0
    // Every raw stem times the shared gain must equal sinew_loop's stem for that instrument.
    let worst = 0
    for (const inst of instruments) {
      const raw = rawStems.get(inst)
      const scaled = {
        left: raw.left.map((v) => v * g),
        right: raw.right.map((v) => v * g),
      }
      const d = maxAbsDiff(scaled, oldStems.get(inst), frames)
      if (d > worst) worst = d
    }
    // The summed raw loops times the shared gain must equal the all-instrument sinew_loop.
    const whole = loopCall(sp, sl, sceneIdx, -1, frames, false)
    const mixDiff = maxAbsDiff({ left: scaledL, right: scaledR }, whole, frames)
    if (mixDiff > 1e-5) worst = mixDiff
    if (worst >= 1e-5) {
      throw new Error(`raw loop stems do not match sinew_loop: max difference ${worst}`)
    }
    console.log(`scene 3 loop: ${instruments.length} instruments, ${frames} frames, shared gain ${g.toFixed(6)}, max diff ${worst.toExponential(2)}`)
    console.log(`scene 3 loop timing: sinew_loop per instrument x${instruments.length} = ${oldMs.toFixed(1)} ms; sinew_loop_raw x${instruments.length} + sum/peak/gain = ${newMs.toFixed(1)} ms (${(oldMs / newMs).toFixed(2)}x faster)`)
  } finally {
    E.blood_free(sp, Math.max(1, sl))
  }
}

// A wrong tempo is refused by sinew_check with a plain message naming the field.
{
  const bad = JSON.stringify({
    title: 'Bad tempo', scenes: [{ name: 'A', bpm: 120, tempo: [[0, 120], [4, 0]], beats_per_bar: 4, bars: 1, parts: [] }],
  })
  const msg = check(bad)
  if (!msg || !msg.includes('tempo') || !msg.includes('bpm')) throw new Error('sinew_check did not name the wrong tempo in plain words: ' + msg)
  console.log('sinew_check wrong tempo: ' + msg)
}

// One past the engine's count is refused.
{
  const [sp, len] = putScore('{"title":"T","scenes":[{"name":"A","bpm":120,"beats_per_bar":4,"bars":1,"parts":[]}]}')
  const r = E.sinew_frames(sp, len, 0, 23)
  E.blood_free(sp, Math.max(1, len))
  if (r !== -1) throw new Error('instrument 23 (past the engine count) was accepted by sinew_frames: ' + r)
}
console.log('ENGINE WASM CHECK PASSED')
