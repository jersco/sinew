// The worker pool: module workers that each load engine.wasm once and answer jobs (check, part, loop, note).
import { clamp } from './state.js'

const pool = { workers: [], idle: [], queue: [], booted: null, nextId: 1, size: 0 }

export function poolSize() {
  const hc = (typeof navigator !== 'undefined' && navigator.hardwareConcurrency) || 4
  return clamp(hc - 2, 1, 8)
}

/** Starts the workers once; answers how many are ready. Throws a Failure-like Error when the engine cannot load. */
export function bootPool() {
  if (pool.booted) return pool.booted
  pool.booted = new Promise((resolve, reject) => {
    const n = poolSize()
    pool.size = n
    let ready = 0
    let settled = false
    const fail = (message) => {
      if (settled) return
      settled = true
      for (const w of pool.workers) { try { w.terminate() } catch {} }
      pool.workers = []
      pool.idle = []
      pool.booted = null
      reject(new Error(message))
    }
    for (let i = 0; i < n; i++) {
      let worker
      try {
        worker = new Worker(new URL('./worker.js', import.meta.url), { type: 'module' })
      } catch (e) {
        fail('This browser could not start a module worker: ' + (e && e.message ? e.message : e))
        return
      }
      const slot = { worker, job: null, dead: false }
      pool.workers.push(slot)
      worker.onmessage = (ev) => {
        const m = ev.data || {}
        if (m.booted !== undefined && !slot.up) {
          if (!m.booted) { fail(m.error || 'The sound engine could not be loaded.'); return }
          slot.up = true
          ready++
          pool.idle.push(slot)
          pump()
          if (ready === n && !settled) { settled = true; resolve(n) }
          return
        }
        if (m.id === undefined) return
        const job = slot.job
        slot.job = null
        if (slot.dead) return
        pool.idle.push(slot)
        if (job) {
          if (m.ok) job.resolve(m)
          else job.reject(new Error(m.error || 'The sound engine failed.'))
        }
        pump()
      }
      worker.onerror = (ev) => {
        const why = (ev && ev.message) || 'A sound worker stopped.'
        if (!slot.up) { fail(why); return }
        // A worker that died after boot: fail the job it held and replace it.
        slot.dead = true
        if (slot.job) { slot.job.reject(new Error(why)); slot.job = null }
        const at = pool.workers.indexOf(slot)
        if (at >= 0) pool.workers.splice(at, 1)
        try { worker.terminate() } catch {}
        replace(slot)
      }
    }
  })
  return pool.booted
}

function replace(old) {
  let worker
  try { worker = new Worker(new URL('./worker.js', import.meta.url), { type: 'module' }) } catch { return }
  const slot = { worker, job: null, dead: false }
  pool.workers.push(slot)
  worker.onmessage = (ev) => {
    const m = ev.data || {}
    if (m.booted !== undefined) { if (m.booted) pool.idle.push(slot); pump(); return }
    const job = slot.job
    slot.job = null
    pool.idle.push(slot)
    if (job) { if (m.ok) job.resolve(m); else job.reject(new Error(m.error || 'The sound engine failed.')) }
    pump()
  }
}

function pump() {
  while (pool.queue.length && pool.idle.length) {
    const slot = pool.idle.pop()
    if (!slot || slot.dead) continue
    const job = pool.queue.shift()
    slot.job = job
    slot.worker.postMessage({ id: job.id, op: job.op, ...job.args })
  }
}

/** Runs one job on the pool. `args` are plain values (the score text is sent each time: it is small). */
export function runJob(op, args) {
  return new Promise((resolve, reject) => {
    if (!pool.workers.length) { reject(new Error('The sound workers are not running.')); return }
    pool.queue.push({ id: pool.nextId++, op, args, resolve, reject })
    pump()
  })
}

/** Ends every worker (the page is going away, or the plugin is gone). */
export function stopPool() {
  for (const w of pool.workers) { try { w.terminate() } catch {} }
  pool.workers = []
  pool.idle = []
  pool.queue = []
  pool.booted = null
}
