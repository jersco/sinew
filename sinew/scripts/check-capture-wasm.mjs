// Node check for sinew/synth/capture.wasm: renders the recorder tune through capture_render and
// compares it with the CLI's progress/capture/recorder-tune.wav (must match within 0.1 dB); also
// learns progress/capture/recorder-1-original.wav through capture_learn.
// Run: node scripts/check-capture-wasm.mjs   (from sinew/, after scripts/build-capture-wasm.sh)
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const here = path.dirname(fileURLToPath(import.meta.url))
const sinew = path.resolve(here, '..')
const root = path.resolve(sinew, '..')
const cap = path.join(root, 'progress', 'capture')
const SR = 48000

function decodeWav24(file) {
  const b = fs.readFileSync(file)
  if (b.toString('ascii', 0, 4) !== 'RIFF' || b.toString('ascii', 8, 12) !== 'WAVE') throw new Error('not a WAV: ' + file)
  let at = 12, fmt = null, data = null
  while (at + 8 <= b.length) {
    const id = b.toString('ascii', at, at + 4)
    const size = b.readUInt32LE(at + 4)
    const body = b.subarray(at + 8, at + 8 + size)
    if (id === 'fmt ') fmt = { channels: body.readUInt16LE(2), rate: body.readUInt32LE(4), bits: body.readUInt16LE(14) }
    else if (id === 'data') data = body
    at += 8 + size + (size & 1)
  }
  if (!fmt || !data || fmt.bits !== 24 || fmt.channels !== 2 || fmt.rate !== SR) throw new Error('expected stereo 24-bit 48 kHz WAV: ' + file)
  const frames = data.length / 6
  const left = new Float32Array(frames), right = new Float32Array(frames)
  for (let i = 0; i < frames; i++) {
    const l = data.readIntLE(i * 6, 3) / 8388607
    const r = data.readIntLE(i * 6 + 3, 3) / 8388607
    left[i] = l; right[i] = r
  }
  return { left, right, frames }
}

const { instance } = await WebAssembly.instantiate(fs.readFileSync(path.join(sinew, 'synth', 'capture.wasm')), {})
const E = instance.exports
if (E.__wasm_call_ctors) E.__wasm_call_ctors()
for (const name of ['memory', 'blood_alloc', 'blood_free', 'capture_learn', 'capture_frames', 'capture_render']) {
  if (!(name in E)) throw new Error('capture.wasm has no ' + name)
}
function alloc(n) {
  const p = E.blood_alloc(Math.max(1, n), 16) >>> 0
  if (p === 0 || p === 0xffffffff) throw new Error('capture.wasm ran out of memory')
  return p
}
function putBytes(bytes) {
  const p = alloc(bytes.length)
  new Uint8Array(E.memory.buffer, p, bytes.length).set(bytes)
  return [p, bytes.length]
}
const decoder = new TextDecoder()
function readCString(p, cap) {
  const u = new Uint8Array(E.memory.buffer, p, cap)
  const e = u.indexOf(0)
  return decoder.decode(u.subarray(0, e < 0 ? cap : e))
}

// ---- capture_render: the recorder tune ----
const body = fs.readFileSync(path.join(cap, 'recorder.body.json'))
const notes = fs.readFileSync(path.join(cap, 'recorder-tune-notes.json'))
const changeText = fs.readFileSync(path.join(cap, 'recorder-tune-change.json'), 'utf8').trim() || '{}'
const change = Buffer.from(changeText)
const [bp, bl] = putBytes(body)
const [np, nl] = putBytes(notes)
const [cp, cl] = putBytes(change)
const needed = E.capture_frames(bp, bl, np, nl, cp, cl)
if (needed <= 0) throw new Error('capture_frames failed: ' + needed)
const bytes = needed * 4
const lp = alloc(bytes), rp = alloc(bytes)
const got = E.capture_render(bp, bl, np, nl, cp, cl, lp, needed, rp, needed)
if (got !== needed) throw new Error(`capture_render returned ${got}, expected ${needed}`)
const wl = new Float32Array(E.memory.buffer, lp, needed).slice()
const wr = new Float32Array(E.memory.buffer, rp, needed).slice()
const cli = decodeWav24(path.join(cap, 'recorder-tune.wav'))
if (cli.frames !== needed) throw new Error(`CLI wav has ${cli.frames} frames, wasm rendered ${needed}`)
let err = 0, sig = 0, wasmPow = 0, cliPow = 0
for (let i = 0; i < needed; i++) {
  const dl = wl[i] - cli.left[i], dr = wr[i] - cli.right[i]
  err += dl * dl + dr * dr
  sig += cli.left[i] ** 2 + cli.right[i] ** 2
  wasmPow += wl[i] ** 2 + wr[i] ** 2
  cliPow += cli.left[i] ** 2 + cli.right[i] ** 2
}
const errorDb = 10 * Math.log10(err / sig + 1e-30)
const levelDb = Math.abs(10 * Math.log10((wasmPow + 1e-30) / (cliPow + 1e-30)))
console.log(`capture_render: ${needed} frames (${(needed / SR).toFixed(2)} s), error ${errorDb.toFixed(1)} dB relative, level difference ${levelDb.toFixed(4)} dB`)
if (!(errorDb < -40 && levelDb < 0.1)) throw new Error('wasm render does not match the CLI within 0.1 dB')

// ---- capture_learn: the recorder recording ----
const wav = decodeWav24(path.join(cap, 'recorder-1-original.wav'))
const mono = new Float32Array(wav.frames)
for (let i = 0; i < wav.frames; i++) mono[i] = 0.5 * (wav.left[i] + wav.right[i])
const sp = alloc(mono.byteLength)
new Float32Array(E.memory.buffer, sp, mono.length).set(mono)
const ob = alloc(262144), on = alloc(8192)
const sure = E.capture_learn(sp, mono.length, SR, ob, 262144, on, 8192)
if (!(sure > 0.5)) throw new Error('capture_learn failed with sure ' + sure + ': ' + readCString(on, 8192))
const learned = JSON.parse(readCString(ob, 262144))
const text = readCString(on, 8192)
console.log(`capture_learn: ${learned.kind}, sure ${sure.toFixed(2)}, root ${learned.root.toFixed(2)}, notes: ${text.split('\n')[0]}`)
if (learned.kind !== 'held') throw new Error('capture_learn did not find the recorder held')
if (learned.hits > 1) throw new Error('recorder should not be several hits, got ' + learned.hits)
if (!(learned.pitch_sure >= 0.5)) throw new Error('recorder should have a clear pitch, got ' + learned.pitch_sure)

// ---- capture_learn on an anvil: one hit, unclear pitch ----
function learnSamples(mono, rate) {
  const sp = alloc(mono.byteLength)
  new Float32Array(E.memory.buffer, sp, mono.length).set(mono)
  const ob = alloc(262144), on = alloc(8192)
  const t0 = performance.now()
  const sure = E.capture_learn(sp, mono.length, rate, ob, 262144, on, 8192)
  const ms = performance.now() - t0
  const bodyText = readCString(ob, 262144)
  const notes = readCString(on, 8192)
  E.blood_free(sp, mono.byteLength); E.blood_free(ob, 262144); E.blood_free(on, 8192)
  let body = null
  try { body = JSON.parse(bodyText) } catch {}
  return { sure, body, bodyText, notes, ms }
}
function wavMono(file) {
  const w = decodeWav24(file)
  const mono = new Float32Array(w.frames)
  for (let i = 0; i < w.frames; i++) mono[i] = 0.5 * (w.left[i] + w.right[i])
  return mono
}
const anvil = learnSamples(wavMono(path.join(root, 'reference', 'real', 'bells-and-steel', 'Anvil_Hit2_v3_rr1_Mid.wav')), SR)
if (!anvil.body || anvil.body.kind !== 'struck') throw new Error('anvil should learn as struck: ' + anvil.notes)
if (anvil.body.hits !== 1) throw new Error('anvil should be one hit, got ' + anvil.body.hits)
if (!(anvil.body.pitch_sure < 0.55)) throw new Error('anvil pitch should be unclear, got ' + anvil.body.pitch_sure)
if (anvil.body.family !== 'loudest partial') throw new Error('anvil family should be loudest partial, got ' + anvil.body.family)
if (!/family: loudest partial\n/.test(anvil.notes)) throw new Error('anvil notes have no family line: ' + anvil.notes)
if (!/hits: 1, pitch sure: [0-9.]+ \(unclear pitch\)/.test(anvil.notes)) throw new Error('anvil notes: ' + anvil.notes)
console.log(`capture_learn anvil: ${anvil.body.kind}, hits ${anvil.body.hits}, pitch sure ${Number(anvil.body.pitch_sure).toFixed(2)}, ${anvil.ms.toFixed(0)} ms`)

// ---- capture_learn on both gongs: under 4 dB and under 10 s through wasm ----
for (const name of ['gong_f', 'gong_2_f']) {
  const g = learnSamples(wavMono(path.join(root, 'reference', 'real', 'bells-and-steel', name + '.wav')), SR)
  if (!g.body || g.body.kind !== 'struck') throw new Error(name + ' should learn as struck: ' + g.notes)
  if (g.body.hits !== 1 || !(g.body.pitch_sure < 0.55)) throw new Error(name + ' verdict wrong: ' + g.notes)
  if (g.body.family !== 'loudest partial') throw new Error(name + ' family should be loudest partial, got ' + g.body.family)
  const m = g.notes.match(/rebuilt: mean log-spectrogram difference ([0-9.]+) dB/)
  if (!m) throw new Error(name + ' notes have no rebuilt difference: ' + g.notes)
  const diff = Number(m[1])
  if (!(diff < 4.0)) throw new Error(name + ' rebuilt difference ' + diff + ' dB is not under 4 dB')
  if (!(g.ms < 10000)) throw new Error(name + ' learning took ' + g.ms.toFixed(0) + ' ms (limit 10 s)')
  console.log(`capture_learn ${name}: struck, ${diff.toFixed(2)} dB, hits ${g.body.hits}, pitch sure ${Number(g.body.pitch_sure).toFixed(2)}, ${g.ms.toFixed(0)} ms`)
}

// ---- a file with several hits: refused in words with the count ----
const mh = new Float32Array(Math.round(2.6 * SR))
for (let i = 0; i < mh.length; i++) {
  const t = i / SR, t2 = t - 1.0
  const s1 = 0.5 * Math.exp(-Math.log(1000) * t / 0.6) * Math.cos(2 * Math.PI * 330 * t)
  const s2 = t2 >= 0 ? 0.5 * Math.exp(-Math.log(1000) * t2 / 0.6) * Math.cos(2 * Math.PI * 330 * t2) : 0
  mh[i] = s1 + s2
}
const multi = learnSamples(mh, SR)
if (multi.sure >= 0 || !/2 separate attacks/.test(multi.notes)) throw new Error('two hits should be refused with the count: ' + multi.notes)
console.log(`capture_learn several hits: refused, "${multi.notes.split(':')[0]} ..."`)
console.log('CAPTURE WASM CHECK PASSED')
