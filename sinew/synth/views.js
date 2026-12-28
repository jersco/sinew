// The synth's views, drawn at the screen's own rate from the analysers, in the goth look written in look.blood:
//   Ground   the page behind everything: black with a breath of violet, oxblood candle light at the foot that wavers
//            slowly, corners in pure black, a slow drift of thin smoke.
//   Scope    the nave: strands hang between two slender pillars, organ pipes of frequency behind, a hit lights the smoke.
//   Stem     a card as a gothic window: frame, pointed arch, tracery, glass that lights from behind as it sounds, name
//            in Grenze Gotisch, the instrument's own drawing, the 18-step meter.
//   Timeline the scene bars with small pointed marks between them and a candle-flame playhead that wavers with loudness.
// Nothing here sends a message to the app.
import { S, audio, clamp, clamp01, rgbOf, rgba, lighten, mixRgb, pad2, sceneAt, reducedMotion, INSTRUMENTS, INSTRUMENT_NAMES, INST_TABLE, P, glassOf, livePos, MAXI, SLOTS } from './state.js'
import { STRAND, drawArt } from './art.js'

const FONT_SANS = 'Inter, "Helvetica Neue", Arial, sans-serif'
const FONT_MONO = 'ui-monospace, "SF Mono", Menlo, Consolas, "Liberation Mono", monospace'
const displayFont = () => `"${P.display}", Georgia, "Times New Roman", serif`
const BARS = 72
const STEPS = 18
const nameOf = (i) => { if (i >= INSTRUMENTS.length && S.piece && S.piece.caps && S.piece.caps[i - INSTRUMENTS.length]) return S.piece.caps[i - INSTRUMENTS.length].name; return (INST_TABLE[i] && INST_TABLE[i].name) || INSTRUMENT_NAMES[i] || 'Instrument' }
const ctlAt = (i, k) => { const t = INST_TABLE[i]; return t && t.controls ? t.controls[k] : null }
const scopeViews = new Set()
const stemViews = new Map(Array.from({ length: MAXI }, (_, i) => [i, new Set()]))
const timelineViews = new Set()
const groundViews = new Set()
const strandViews = new Set()
const soundViews = new Set()
const WAVES = Array.from({ length: MAXI }, () => new Float32Array(2048))
const SMOOTH = Array.from({ length: MAXI }, () => new Float32Array(2048))
const RMS = new Float32Array(MAXI)
const MOTION = Array.from({ length: MAXI }, () => ({ level: 0, avg: 0, flashAt: -1, flashPos: 0.3, hitAt: -1 }))
// A strand for each instrument of the table: the first twelve have their own place and thickness in art.js; any
// beyond are spread evenly through the nave.
const strandOf = (i, count) => {
  if (count === 12 && i < STRAND.length) return STRAND[i]
  if (i < STRAND.length && count <= 12) return STRAND[i]
  return { y: 0.07 + (i / Math.max(1, count - 1)) * 0.86, w: 1.3 + (i % 3) * 0.22 }
}
const timeData = new Float32Array(2048)
const masterWave = new Float32Array(2048)
const freqData = new Float32Array(1024)
const bandNow = new Float32Array(BARS)
const PTS = 168
const sxs = new Float32Array(PTS + 1), sys = new Float32Array(PTS + 1), shs = new Float32Array(PTS + 1)
let raf = 0
let last = 0
let groundRaf = 0

export function controlWord(i, k, v) {
  const c = ctlAt(i, k)
  if (!c) return ''
  return v >= 0.62 ? c.hi : v >= 0.38 ? c.mid : c.lo
}

/** Two or three words about how instrument `i` plays in this scene, from its controls' first points. */
export function stemWords(i) {
  if (i >= INSTRUMENTS.length) return 'From a sound'
  const p = S.piece
  if (!p || !p.scenes.length) return 'Rests this scene'
  const sc = p.scenes[Math.min(p.scenes.length - 1, sceneAt(S.pos))]
  const st = sc && sc.stems && sc.stems[i]
  if (!st || !st.on) return 'Rests this scene'
  return controlWord(i, 0, st.c0) + ' · ' + controlWord(i, 1, st.c1)
}

// ---- little canvas helpers -----------------------------------------------------------------------------------------

function spacing(ctx, px) {
  if ('letterSpacing' in ctx) ctx.letterSpacing = px + 'px'
}

function clip(ctx, text, maxW) {
  if (ctx.measureText(text).width <= maxW) return text
  let lo = 0, hi = text.length
  while (lo < hi) {
    const mid = Math.ceil((lo + hi) / 2)
    if (ctx.measureText(text.slice(0, mid).trimEnd() + '…').width <= maxW) lo = mid
    else hi = mid - 1
  }
  return lo <= 1 ? '…' : text.slice(0, lo).trimEnd() + '…'
}

function wrap(ctx, text, maxW, maxLines) {
  const words = String(text || '').split(/\s+/).filter(Boolean)
  const lines = []
  let line = ''
  for (const w of words) {
    const joined = line ? line + ' ' + w : w
    if (ctx.measureText(joined).width <= maxW || !line) line = joined
    else {
      lines.push(line)
      line = w
      if (lines.length >= maxLines) { line = ''; break }
    }
  }
  if (line && lines.length < maxLines) lines.push(line)
  return lines
}

/** A rectangle with two opposite corners cut at 45 degrees: top-left and bottom-right. */
function cutRect(ctx, x, y, w, h, c) {
  const k = Math.min(c, w / 3, h / 3)
  ctx.beginPath()
  ctx.moveTo(x + k, y)
  ctx.lineTo(x + w, y)
  ctx.lineTo(x + w, y + h - k)
  ctx.lineTo(x + w - k, y + h)
  ctx.lineTo(x, y + h)
  ctx.lineTo(x, y + k)
  ctx.closePath()
}

/** A diamond (a square stood on its corner). */
function diamond(ctx, cx, cy, r) {
  ctx.beginPath()
  ctx.moveTo(cx, cy - r); ctx.lineTo(cx + r, cy); ctx.lineTo(cx, cy + r); ctx.lineTo(cx - r, cy); ctx.closePath()
}

/** A pointed gothic arch: straight jambs up to a spring line, then two arcs meeting at a point. */
function archPath(ctx, x0, x1, yTop, ySill) {
  const w = x1 - x0, cx = (x0 + x1) / 2, h = ySill - yTop
  const spring = yTop + h * 0.42
  const shoulder = yTop + h * 0.15
  ctx.beginPath()
  ctx.moveTo(x0, ySill)
  ctx.lineTo(x0, spring)
  ctx.quadraticCurveTo(x0 + w * 0.05, shoulder + h * 0.06, cx, yTop)
  ctx.quadraticCurveTo(x1 - w * 0.05, shoulder + h * 0.06, x1, spring)
  ctx.lineTo(x1, ySill)
  ctx.closePath()
}

function pickMode(ctx, pts, mode) {
  if (mode === 'replace') { ctx.globalCompositeOperation = 'source-over' } else { ctx.globalCompositeOperation = mode }
}

/** RMS of an instrument's analyser output, scaled to what is heard. Zero when there is no audio yet. */
export function rmsOf(instrument) {
  const a = S.audio
  if (!a) return 0
  const an = a.inst[instrument] && a.inst[instrument].analyser
  if (!an) return 0
  an.getFloatTimeDomainData(timeData)
  let sum = 0
  for (let i = 0; i < timeData.length; i++) sum += timeData[i] * timeData[i]
  return Math.sqrt(sum / timeData.length) * S.liveGain
}

/** How loud the master is now, 0 to 1 (for the candle flame and the smoke). */
function loudness() {
  const a = S.audio
  if (!a) return 0
  a.scopeL.getFloatTimeDomainData(masterWave)
  let sum = 0
  for (let i = 0; i < masterWave.length; i++) sum += masterWave[i] * masterWave[i]
  return clamp01(Math.sqrt(sum / masterWave.length) * 5.5)
}

// ---- the frame loop for scope, stems and timeline -----------------------------------------------------------------

export function wake() {
  if (raf) return
  if (!scopeViews.size && !stemViews.size && !timelineViews.size && !strandViews.size && !rollViews.size) return
  last = 0
  raf = requestAnimationFrame(frame)
}

function peaksBusy() {
  if (reducedMotion()) return false
  for (let i = 0; i < BARS; i++) if (S.scope.cur[i] > 0.004 || S.scope.cap[i] > 0.004) return true
  for (let i = 0; i < SLOTS(); i++) if (S.stemPeak[i].at > 0.4) return true
  for (let i = 0; i < SLOTS(); i++) if (MOTION[i].level > 0.012 || MOTION[i].flashAt >= 0 || MOTION[i].hitAt >= 0) return true
  for (const v of timelineViews) if ((v.loud || 0) > 0.01) return true
  for (const v of strandViews) if ((v.k || 0) > 0.01) return true
  return false
}

/** Canvases that take pointer events themselves (cards, the timeline strip) hand the keyboard back to the page's
 *  touch layer, which is what hears Space, the arrows and the note keys. */
function keepKeys(canvas) {
  canvas.addEventListener('pointerdown', (e) => {
    if (e.button !== undefined && e.button !== 0) return
    e.preventDefault()
    const host = canvas.parentElement && canvas.parentElement.parentElement && canvas.parentElement.parentElement.parentElement
    const touch = host && host.querySelector('[tabindex="0"][aria-hidden="true"]')
    if (touch) touch.focus({ preventScroll: true })
  })
}

/** A moving average over the waveform: two short passes take the corners out of a strand without dulling a bass. */
function lowPass(w, out) {
  const n = 2048, half = 6, span = half * 2 + 1
  for (let pass = 0; pass < 2; pass++) {
    const src = pass === 0 ? w : out
    let sum = 0
    for (let k = -half; k <= half; k++) sum += src[k < 0 ? 0 : k > n - 1 ? n - 1 : k]
    for (let k = 0; k < n; k++) {
      out[k] = sum / span
      const add = src[k + half + 1 > n - 1 ? n - 1 : k + half + 1]
      const sub = src[k - half < 0 ? 0 : k - half]
      sum += add - sub
    }
  }
}

/** Reads every instrument once a frame: its waveform, its rms, the card's smoothed glow, and when it was hit. */
function readInstruments(dt, now) {
  const a = S.audio
  const calm = reducedMotion()
  for (let i = 0; i < SLOTS(); i++) {
    const w = WAVES[i], ws = SMOOTH[i]
    let rms = 0
    if (a && a.inst[i]) {
      a.inst[i].analyser.getFloatTimeDomainData(w)
      let sum = 0
      for (let k = 0; k < 2048; k++) sum += w[k] * w[k]
      rms = Math.sqrt(sum / 2048)
      lowPass(w, ws)
    } else { w.fill(0); ws.fill(0) }
    // The instrument analysers sit before the master gain; scale to what is heard.
    rms *= S.liveGain
    RMS[i] = rms
    // Whether it sounds matters more than how loud: a quiet instrument still lights its window and swings its strand.
    const raw = rms > 0.00035 ? clamp01(Math.sqrt(rms * 150)) : 0
    const m = MOTION[i]
    const prev = m.level
    let lv = prev
    if (calm) lv = raw
    else lv += (raw - lv) * Math.min(1, dt * (raw > lv ? 30 : 6.5))
    if (!calm && raw === 0 && lv < 0.002) lv = 0
    m.level = lv
    // The strand's own slowly adapting level: loudness stays in the glow and thickness, swing in the AGC.
    let sq = 0
    for (let k = 0; k < 2048; k += 2) sq += ws[k] * ws[k]
    const amp = Math.sqrt(sq / 1024)
    m.avg += (amp - m.avg) * Math.min(1, dt * (amp > m.avg ? 3.2 : 0.9))
    // A hard hit: a bright candle flash runs along the strand, a skin sends a ring to its rim, the smoke takes light.
    if (!calm) {
      if (raw - prev > 0.09 && raw > 0.2) {
        m.flashAt = now
        m.flashPos = 0.06 + ((i * 37) % 7) * 0.04
        m.hitAt = now
        S.scope.hitAt = now
        S.perf.flashes = (S.perf.flashes || 0) + 1
      }
      if (m.flashAt >= 0 && now - m.flashAt > 460) m.flashAt = -1
      if (m.hitAt >= 0 && now - m.hitAt > 560) m.hitAt = -1
    }
  }
}

function frame(now) {
  raf = 0
  const dt = last ? Math.min(0.1, (now - last) / 1000) : 1 / 60
  if (last && now > last) S.perf.fps = S.perf.fps ? S.perf.fps * 0.9 + (1000 / (now - last)) * 0.1 : 1000 / (now - last)
  last = now
  const t0 = performance.now()
  readInstruments(dt, now)
  if (!S.perf.skipDraw) {
    for (const v of scopeViews) drawScope(v, dt, now)
    for (const set of stemViews.values()) for (const v of set) drawStem(v, dt, now)
    for (const v of timelineViews) drawTimeline(v, dt, now)
    for (const v of strandViews) drawStrandLarge(v, dt, now)
    for (const v of rollViews) drawRoll(v)
  }
  const spent = performance.now() - t0
  S.perf.drawMs = S.perf.drawMs ? S.perf.drawMs * 0.92 + spent * 0.08 : spent
  if (S.playing || S.notes.size > 0 || peaksBusy()) raf = requestAnimationFrame(frame)
  else { last = 0; raf = 0 }
}

function fitCanvas(view) {
  const c = view.canvas
  const w = Math.max(1, Math.round(view.W)), h = Math.max(1, Math.round(view.H))
  const dpr = Math.min(2, (typeof window !== 'undefined' && window.devicePixelRatio) || 1)
  if (view.pw !== w || view.ph !== h || view.pdpr !== dpr) {
    view.pw = w; view.ph = h; view.pdpr = dpr
    c.width = Math.round(w * dpr); c.height = Math.round(h * dpr)
  }
  view.dpr = dpr
}

function resized(view) {
  const r = view.canvas.getBoundingClientRect()
  view.W = Math.max(0, r.width); view.H = Math.max(0, r.height)
  fitCanvas(view)
  if (view.kind === 'ground') wakeGround()
  else wake()
}

// ---- Ground: the page behind everything ----------------------------------------------------------------------------

const SMOKE = [0.1, 0.24, 0.39, 0.55, 0.7, 0.86, 0.33, 0.62]
let groundLast = 0

export function wakeGround() {
  if (groundRaf) return
  if (!groundViews.size) return
  groundLast = 0
  groundRaf = requestAnimationFrame(groundFrame)
}

function groundFrame(now) {
  groundRaf = 0
  const calm = reducedMotion()
  for (const v of groundViews) drawGround(v, calm ? 0 : now)
  if (!calm && groundViews.size) groundRaf = requestAnimationFrame(groundFrame)
}

function buildGroundBase(view) {
  const { W, H, dpr } = view
  const can = view.base || (view.base = document.createElement('canvas'))
  can.width = Math.max(1, Math.round(W * dpr)); can.height = Math.max(1, Math.round(H * dpr))
  const b = can.getContext('2d')
  b.setTransform(dpr, 0, 0, dpr, 0, 0)
  b.fillStyle = `#${P.ground}`
  b.fillRect(0, 0, W, H)
  // The corners fall to pure black: a breath of violet in the middle, nothing at the edges.
  const vg = b.createRadialGradient(W * 0.5, H * 0.42, Math.min(W, H) * 0.18, W * 0.5, H * 0.46, Math.max(W, H) * 0.72)
  vg.addColorStop(0, 'rgba(18, 13, 20, 0.55)')
  vg.addColorStop(0.55, 'rgba(8, 6, 9, 0.25)')
  vg.addColorStop(1, 'rgba(0, 0, 0, 0.96)')
  b.fillStyle = vg
  b.fillRect(0, 0, W, H)
}

/** The ground: the candle light at the foot (slow, irregular) and thin smoke drifting up behind the panels. */
function drawGround(view, now) {
  const { ctx, W, H, dpr } = view
  if (W < 8 || H < 8) return
  if (!view.base || view.bw !== W || view.bh !== H || view.bd !== dpr) { buildGroundBase(view); view.bw = W; view.bh = H; view.bd = dpr }
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
  ctx.globalCompositeOperation = 'source-over'
  ctx.clearRect(0, 0, W, H)
  ctx.drawImage(view.base, 0, 0, W, H)
  const t = now / 1000
  // Slow smoke: wide, very faint veils rising behind the panels, each on its own slow path.
  if (now > 0) {
    const sm = rgbOf('9c8d99')
    ctx.lineCap = 'round'
    for (let k = 0; k < SMOKE.length; k++) {
      const speed = 0.028 + (k % 3) * 0.011
      const baseX = W * SMOKE[k] + W * 0.05 * Math.sin(t * 0.031 + k * 1.7)
      const amp = 26 + 18 * ((k * 7) % 5) / 5 + 8 * Math.sin(t * 0.05 + k)
      const ph = t * speed + k * 1.9
      for (let pass = 0; pass < 2; pass++) {
        ctx.beginPath()
        const step = 28
        for (let y = H + 20; y >= -20; y -= step) {
          const up = (H - y) / H
          const x = baseX + Math.sin(y * 0.0085 + ph) * amp + Math.sin(y * 0.021 - ph * 1.6 + k) * amp * 0.35 + up * 30 * Math.sin(k * 2.1 + t * 0.02)
          if (y === H + 20) ctx.moveTo(x, y); else ctx.lineTo(x, y)
        }
        ctx.strokeStyle = rgba(sm, pass === 0 ? 0.04 : 0.028)
        ctx.lineWidth = pass === 0 ? 52 : 24
        ctx.stroke()
      }
    }
  }
  // The candle light: a low, wide oxblood glow at the foot of the page, about 35% strong, wavering slowly and never
  // regularly (three slow waves of unrelated periods).
  const gx = W * (0.5 + 0.04 * Math.sin(t * 0.17 + 0.6) + 0.026 * Math.sin(t * 0.31 + 2.2) + 0.014 * Math.sin(t * 0.47 + 4.0))
  const strength = 0.34 + 0.055 * Math.sin(t * 0.43 + 1.1) + 0.03 * Math.sin(t * 0.71 + 0.3) + 0.015 * Math.sin(t * 1.13 + 2.6)
  const rad = Math.min(W * 0.62, H * 0.98, 860) * (1 + 0.035 * Math.sin(t * 0.23 + 0.4))
  const ox = mixRgb(rgbOf(P.oxblood), rgbOf(P.blood), 0.32)
  ctx.save()
  ctx.translate(gx, H * 1.0)
  ctx.scale(1.9, 0.66)
  const g = ctx.createRadialGradient(0, 0, 0, 0, 0, rad)
  g.addColorStop(0, rgba(ox, clamp(strength * 1.7, 0, 0.94)))
  g.addColorStop(0.3, rgba(ox, strength * 1.12))
  g.addColorStop(0.62, rgba(ox, strength * 0.5))
  g.addColorStop(1, rgba(ox, 0))
  ctx.fillStyle = g
  ctx.beginPath(); ctx.arc(0, 0, rad, 0, Math.PI * 2); ctx.fill()
  ctx.restore()
}

export function groundView() {
  const canvas = document.createElement('canvas')
  canvas.style.cssText = 'width:100%;height:100%;display:block;outline:none;background:transparent'
  canvas.setAttribute('role', 'img')
  canvas.setAttribute('aria-label', 'Chapel night with candle light')
  const view = { kind: 'ground', canvas, ctx: canvas.getContext('2d'), W: 0, H: 0, dpr: 1, pw: 0, ph: 0, pdpr: 0 }
  groundViews.add(view)
  let ro = null
  return {
    element: canvas,
    update() {
      if (!ro) {
        ro = new ResizeObserver(() => resized(view))
        ro.observe(canvas)
      }
      resized(view)
      drawGround(view, 0)
      wakeGround()
    },
    over() {},
    gone() {
      groundViews.delete(view)
      if (ro) { ro.disconnect(); ro = null }
    },
  }
}

// ---- Scope: the nave -----------------------------------------------------------------------------------------------

function scopeScene() {
  const p = S.piece
  if (!p || !p.scenes.length) return { idx: 0, info: null }
  const idx = sceneAt(S.loop >= 0 ? S.loopStart : S.pos)
  return { idx, info: p.scenes[idx] || null }
}

function activeStems() {
  let n = 0
  for (let i = 0; i < SLOTS(); i++) if (RMS[i] > 0.0004) n++
  return n
}

function readBands() {
  const a = S.audio
  if (!a) { bandNow.fill(0); return }
  a.scopeL.getFloatFrequencyData(freqData)
  const n = freqData.length
  const hz = 24000 / n
  const lo = 30, hi = 15000
  for (let b = 0; b < BARS; b++) {
    const f0 = lo * Math.pow(hi / lo, b / BARS), f1 = lo * Math.pow(hi / lo, (b + 1) / BARS)
    const i0 = clamp(Math.floor(f0 / hz), 0, n - 1)
    const i1 = clamp(Math.max(i0 + 1, Math.ceil(f1 / hz)), 1, n)
    let mx = -160
    for (let i = i0; i < i1; i++) if (freqData[i] > mx) mx = freqData[i]
    let v = clamp01((mx + 88) / 66)
    v = Math.pow(v, 1.45) * (1 + b * 0.012)
    bandNow[b] = clamp01(v)
  }
}

function stepBands(dt) {
  const cur = S.scope.cur, cap = S.scope.cap, hold = S.scope.hold
  const calm = reducedMotion()
  for (let b = 0; b < BARS; b++) {
    const target = bandNow[b]
    if (calm) { cur[b] = target; cap[b] = target; hold[b] = 0; continue }
    cur[b] += (target - cur[b]) * Math.min(1, dt * (target > cur[b] ? 22 : 9))
    if (cur[b] > cap[b]) { cap[b] = cur[b]; hold[b] = 0.22 }
    else if (hold[b] > 0) hold[b] -= dt
    else cap[b] = Math.max(cur[b], cap[b] - dt * (0.34 + cap[b] * 0.35))
  }
}

/** A ribbon along the spine in sxs/sys, half-thickness in shs, drawn as smooth curves through midpoints. */
function ribbon(ctx, from, to, widen, grow) {
  const n = shs.length - 1
  const a = Math.max(0, Math.round(from * n)), b = Math.min(n, Math.round(to * n))
  if (b <= a) return
  const top = (j) => sys[j] - (shs[j] * widen + grow)
  const bot = (j) => sys[j] + (shs[j] * widen + grow)
  ctx.beginPath()
  ctx.moveTo(sxs[a], top(a))
  for (let j = a + 1; j < b; j++) ctx.quadraticCurveTo(sxs[j], top(j), (sxs[j] + sxs[j + 1]) / 2, (top(j) + top(j + 1)) / 2)
  ctx.lineTo(sxs[b], top(b))
  ctx.lineTo(sxs[b], bot(b))
  for (let j = b - 1; j > a; j--) ctx.quadraticCurveTo(sxs[j], bot(j), (sxs[j] + sxs[j - 1]) / 2, (bot(j) + bot(j - 1)) / 2)
  ctx.lineTo(sxs[a], bot(a))
  ctx.closePath()
}

function drawStrand(ctx, i, x0, x1, gridTop, gridBottom, now, calm) {
  const m = MOTION[i], st = strandOf(i, INSTRUMENTS.length)
  const k = clamp01(m.level * 1.3)
  const gridH = gridBottom - gridTop
  const baseY = gridTop + st.y * gridH
  const scale = clamp(gridH / 250, 0.8, 1.35)
  const baseW = st.w * scale
  // There is room for the strand's whole swing, glow included: a loud strand bends toward this limit, never reaches it.
  const room = Math.min(baseY - gridTop - 4, gridBottom - baseY - 4)
  const amp = Math.min(gridH * 0.17, room * 0.58)
  // Each strand has its own slowly adapting gain, so whatever sounds is clearly seen to move; loudness stays in the glow.
  const gate = clamp01((m.avg - 0.0005) / 0.0022)
  const norm = 1 / Math.max(0.0045, m.avg * 1.25)
  const ws = SMOOTH[i]
  const n = sxs.length - 1
  for (let j = 0; j <= n; j++) {
    const u = j / n
    const env = Math.pow(Math.sin(Math.PI * u), 1.05)
    const f = u * 2047, i0 = Math.floor(f), fr = f - i0
    const sample = ws[i0] + (ws[i0 + 1 > 2047 ? 2047 : i0 + 1] - ws[i0]) * fr
    // Soft saturation: the swing bends like a string tightening and eases toward 1.5, so it is never cut flat.
    const sv = 1.5 * Math.tanh((sample * norm) / 1.5)
    const disp = calm ? 0 : sv * env * amp * (0.06 + 0.94 * gate)
    sxs[j] = x0 + (x1 - x0) * u
    sys[j] = baseY + disp
    shs[j] = Math.max(0.32, baseW * (0.2 + 0.8 * env) * (0.8 + 0.6 * k)) * 0.5
  }
  const c = glassOf(i)
  const lit = clamp01(k * 1.15)
  // Glow first: two soft halos, then the fibre itself. Silent: a dim lead thread.
  if (k > 0.02 && !calm) {
    ribbon(ctx, 0, 1, 5.0, 2.2)
    ctx.fillStyle = rgba(c, 0.05 + 0.08 * k)
    ctx.fill()
    ribbon(ctx, 0, 1, 2.4, 1.0)
    ctx.fillStyle = rgba(c, 0.075 + 0.12 * k)
    ctx.fill()
  }
  ribbon(ctx, 0, 1, 1, 0)
  ctx.fillStyle = rgba(mixRgb([58, 50, 55], lighten(c, 0.06), lit), 0.5 + 0.46 * lit)
  ctx.fill()
  // A tiny bead at each end, where the strand is tied to the pillars.
  const bead = mixRgb([74, 64, 70], lighten(c, 0.22), lit)
  diamond(ctx, x0 + 1.5, baseY, 2.1)
  ctx.fillStyle = rgba(bead, 0.65 + 0.3 * lit)
  ctx.fill()
  diamond(ctx, x1 - 1.5, baseY, 2.1)
  ctx.fill()
  // A hard hit sends a short candle-bright flash running along the strand.
  if (m.flashAt >= 0 && !calm) {
    const p = clamp01((now - m.flashAt) / 420)
    const at = m.flashPos + (1.02 - m.flashPos) * p
    const bright = Math.pow(1 - p, 1.1)
    const candle = rgbOf(P.candle)
    ribbon(ctx, at - 0.11, at + 0.11, 3.4, 2.6)
    ctx.fillStyle = rgba(candle, 0.3 * bright)
    ctx.fill()
    ribbon(ctx, at - 0.06, at + 0.06, 1, 1.2)
    ctx.fillStyle = rgba(mixRgb(candle, rgbOf(P.bone), 0.45), 0.95 * bright)
    ctx.fill()
  }
}

function pillar(ctx, x, top, bottom, col) {
  ctx.strokeStyle = rgba(col, 0.9)
  ctx.lineWidth = 1
  ctx.beginPath()
  // two slender lines with a capital and a plinth, and a small pointed finial
  ctx.moveTo(x - 2.6, top + 5); ctx.lineTo(x - 2.6, bottom - 4)
  ctx.moveTo(x + 2.6, top + 5); ctx.lineTo(x + 2.6, bottom - 4)
  ctx.moveTo(x - 5.5, top + 5); ctx.lineTo(x + 5.5, top + 5)
  ctx.moveTo(x - 5, top - 3); ctx.lineTo(x, top - 8); ctx.lineTo(x + 5, top - 3)
  ctx.moveTo(x - 6, bottom - 4); ctx.lineTo(x + 6, bottom - 4)
  ctx.moveTo(x - 4, bottom + 1); ctx.lineTo(x + 4, bottom + 1)
  ctx.stroke()
}

function drawScope(view, dt, now) {
  const { ctx, W, H, dpr } = view
  if (W < 8 || H < 8) return
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
  ctx.globalCompositeOperation = 'source-over'
  ctx.clearRect(0, 0, W, H)
  const c = rgbOf(view.color)
  const calm = reducedMotion()
  const narrow = W < 640
  const bone = rgbOf(P.bone), ash = rgbOf(P.ash)
  const lead = rgbOf(P.lead), leadHi = rgbOf(P.leadHi)

  // Ground: the panel's near-black, a touch translucent so the foot's candle light warms its lower edge.
  ctx.fillStyle = rgba(rgbOf(P.panel), 0.8)
  ctx.fillRect(0, 0, W, H)
  const vg = ctx.createLinearGradient(0, 0, 0, H)
  vg.addColorStop(0, 'rgba(0,0,0,0.25)'); vg.addColorStop(0.35, 'rgba(0,0,0,0)'); vg.addColorStop(1, rgba(c, 0.03))
  ctx.fillStyle = vg
  ctx.fillRect(0, 0, W, H)

  readBands()
  stepBands(dt)
  S.scope.ready = true

  const { idx, info } = scopeScene()
  const active = activeStems()
  const pad = narrow ? 12 : 22
  const sceneName = info ? info.name : 'No score'
  const rightText = `ACTIVE STEMS: ${pad2(active)}/${pad2(INSTRUMENTS.length)}  ·  STEREO 48 kHz`

  // Badge: "01 // First Light", the number in the mono and the scene's name in Grenze Gotisch.
  const numText = `${pad2(idx + 1)} //`
  const bFont = narrow ? 10 : 11.5
  ctx.textBaseline = 'middle'
  ctx.textAlign = 'left'
  ctx.font = `600 ${bFont}px ${FONT_MONO}`
  spacing(ctx, 0.7)
  const numW = ctx.measureText(numText).width
  spacing(ctx, 0.1)
  const nFont = narrow ? 16 : 19
  ctx.font = `700 ${nFont}px ${displayFont()}`
  const nameW = ctx.measureText(sceneName).width
  const bh = narrow ? 25 : 28
  const bw = Math.min(W - pad * 2, numW + 7 + nameW + (narrow ? 18 : 24))
  const bx = pad, by = narrow ? 11 : 16
  ctx.fillStyle = rgba(rgbOf(P.panelDeep), 0.72)
  ctx.fillRect(bx + 0.5, by + 0.5, bw, bh)
  ctx.strokeStyle = rgba(mixRgb(c, ash, 0.35), 0.7)
  ctx.lineWidth = P.hair
  ctx.strokeRect(bx + 0.5, by + 0.5, bw, bh)
  ctx.font = `600 ${bFont}px ${FONT_MONO}`
  spacing(ctx, 0.7)
  ctx.fillStyle = rgba(mixRgb(c, bone, 0.35), 0.95)
  ctx.fillText(numText, bx + 10, by + bh / 2 + 0.8)
  ctx.font = `700 ${nFont}px ${displayFont()}`
  spacing(ctx, 0.1)
  const room = Math.max(0, bw - numW - 16)
  ctx.fillStyle = rgba(bone, 0.97)
  ctx.fillText(clip(ctx, sceneName, room), bx + 10 + numW + 6, by + bh / 2 + 1.5)

  // The scene's sentence (Inter, bone) and the active-stems label (mono, ash).
  const sentence = info ? info.about : 'No score is loaded. Open one, or write one in the editor.'
  let gridTop
  if (narrow) {
    spacing(ctx, 0)
    ctx.textBaseline = 'alphabetic'
    ctx.font = `700 13.5px ${FONT_SANS}`
    const lines = wrap(ctx, sentence, W - pad * 2, 2)
    let y = by + bh + 18
    ctx.fillStyle = rgba(bone, 0.96)
    for (const line of lines) { ctx.fillText(line, pad, y); y += 17 }
    ctx.font = `600 8.5px ${FONT_MONO}`
    spacing(ctx, 0.5)
    ctx.fillStyle = rgba(ash, 0.95)
    ctx.fillText(rightText.replace('  ·  ', ' · '), pad, y + 2)
    spacing(ctx, 0)
    gridTop = y + 12
  } else {
    ctx.font = `600 10.5px ${FONT_MONO}`
    spacing(ctx, 0.6)
    const rw = ctx.measureText(rightText).width
    ctx.textAlign = 'right'
    ctx.fillStyle = rgba(ash, 0.95)
    ctx.fillText(rightText, W - pad, by + bh / 2 + 0.6)
    spacing(ctx, 0)
    const sx = bx + bw + 14
    const avail = W - pad - rw - 22 - sx
    ctx.textAlign = 'left'
    let size = 15
    ctx.font = `700 ${size}px ${FONT_SANS}`
    while (size > 12.5 && ctx.measureText(sentence).width > avail) { size -= 0.5; ctx.font = `700 ${size}px ${FONT_SANS}` }
    ctx.fillStyle = rgba(bone, 0.96)
    ctx.fillText(clip(ctx, sentence, avail), sx, by + bh / 2 + 1)
    gridTop = 56
  }
  const gridBottom = H - (narrow ? 24 : 32)
  const gridH = Math.max(20, gridBottom - gridTop)
  const pillarPad = narrow ? 9 : 16
  const gx0 = pillarPad + 10, gx1 = W - pillarPad - 10

  // The two slender pillars the strands hang between.
  const pcol = mixRgb(leadHi, c, 0.22)
  pillar(ctx, pillarPad, gridTop, gridBottom, pcol)
  pillar(ctx, W - pillarPad, gridTop, gridBottom, pcol)

  // A few hairline ledges; the dark between them is the nave.
  ctx.lineWidth = 1
  ctx.strokeStyle = rgba(leadHi, 0.34)
  ctx.beginPath()
  for (let i = 1; i <= 3; i++) { const y = Math.round(gridTop + gridH * i / 4) + 0.5; ctx.moveTo(gx0 + 4, y); ctx.lineTo(gx1 - 4, y) }
  ctx.stroke()

  // 72 organ pipes behind the strands, rising from the floor, very faint; their tops are the caps, which hold and fall.
  const slot = (gx1 - gx0) / BARS
  const pw = Math.max(1.4, slot * 0.56)
  for (let b = 0; b < BARS; b++) {
    const x = gx0 + b * slot + (slot - pw) / 2
    const h = Math.max(2.5, S.scope.cur[b] * gridH * 0.58 + 2.5)
    const top = gridBottom - h
    ctx.fillStyle = rgba(lighten(c, 0.1), 0.05 + 0.075 * S.scope.cur[b])
    ctx.beginPath()
    ctx.moveTo(x, gridBottom)
    ctx.lineTo(x, top + pw / 2)
    ctx.arc(x + pw / 2, top + pw / 2, pw / 2, Math.PI, 0)
    ctx.lineTo(x + pw, gridBottom)
    ctx.closePath()
    ctx.fill()
    const cap = S.scope.cap[b]
    if (cap > 0.02) {
      const capTop = gridBottom - (cap * gridH * 0.58 + 2.5)
      ctx.fillStyle = rgba(lighten(c, 0.2), 0.16)
      ctx.fillRect(x - 0.5, capTop - 1.5, pw + 1, 1.5)
    }
  }

  // A hard hit lights the smoke in the nave for a moment.
  if (!calm && S.scope.hitAt >= 0) {
    const age = now - S.scope.hitAt
    if (age >= 0 && age < 520) {
      const d = Math.pow(1 - age / 520, 1.3)
      const hg = ctx.createRadialGradient(W * 0.5, (gridTop + gridBottom) / 2, 0, W * 0.5, (gridTop + gridBottom) / 2, Math.max(W * 0.36, 240))
      hg.addColorStop(0, rgba(rgbOf(P.candle), 0.075 * d))
      hg.addColorStop(0.6, rgba(rgbOf(P.candle), 0.035 * d))
      hg.addColorStop(1, rgba(rgbOf(P.candle), 0))
      ctx.fillStyle = hg
      ctx.fillRect(gx0, gridTop, gx1 - gx0, gridH)
    }
  }

  // Twelve sinews, one per instrument, stretched pillar to pillar.
  for (let i = 0; i < INSTRUMENTS.length; i++) drawStrand(ctx, i, gx0 + 3, gx1 - 3, gridTop, gridBottom, now, calm)

  // Foot labels.
  ctx.textBaseline = 'alphabetic'
  ctx.font = `600 ${narrow ? 8.5 : 9.5}px ${FONT_MONO}`
  spacing(ctx, 0.9)
  ctx.textAlign = 'left'
  ctx.fillStyle = rgba(ash, 0.9)
  const sinews = INSTRUMENTS.length
  ctx.fillText(narrow ? `${sinews} SINEWS · 72 PIPES` : `${sinews} SINEWS  ·  ONE PER INSTRUMENT  ·  72 PIPES`, pad, H - (narrow ? 9 : 12))
  ctx.textAlign = 'right'
  const bpm = info ? Math.round(info.bpm) : 0
  ctx.fillStyle = rgba(mixRgb(ash, c, 0.35), 0.95)
  ctx.fillText(info ? `TEMPO ${bpm} BPM` : 'NO SCORE', W - pad, H - (narrow ? 9 : 12))
  ctx.textAlign = 'left'
  spacing(ctx, 0)

  // Edge, a hairline in the scene's colour.
  ctx.strokeStyle = rgba(mixRgb(lead, c, 0.5), 0.95)
  ctx.lineWidth = 1
  ctx.strokeRect(0.5, 0.5, W - 1, H - 1)
}

export function scopeView() {
  const canvas = document.createElement('canvas')
  canvas.style.cssText = 'width:100%;height:100%;display:block;outline:none;background:transparent'
  canvas.setAttribute('role', 'img')
  canvas.setAttribute('aria-label', 'Scope')
  const view = { canvas, ctx: canvas.getContext('2d'), W: 0, H: 0, dpr: 1, color: '8fa3c4', pw: 0, ph: 0, pdpr: 0 }
  scopeViews.add(view)
  let ro = null
  return {
    element: canvas,
    update(args) {
      view.color = (args && args.color) || '8fa3c4'
      if (!ro) {
        ro = new ResizeObserver(() => resized(view))
        ro.observe(canvas)
      }
      resized(view)
    },
    over() {},
    gone() {
      scopeViews.delete(view)
      if (ro) { ro.disconnect(); ro = null }
    },
  }
}

// ---- Stem: a card as a gothic window -------------------------------------------------------------------------------

function drawStem(view, dt, now) {
  const { ctx, W, H, dpr, instrument: i } = view
  if (W < 8 || H < 8) return
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
  ctx.globalCompositeOperation = 'source-over'
  ctx.clearRect(0, 0, W, H)
  const c = rgbOf(view.color || '8fa3c4')
  const calm = reducedMotion()
  const m = MOTION[i]
  const k = clamp01(m.level * 1.35)
  const rms = RMS[i]
  const live = rms > 0.0004
  const bone = rgbOf(P.bone), ash = rgbOf(P.ash), ashDim = rgbOf(P.ashDim), lead = rgbOf(P.lead), leadHi = rgbOf(P.leadHi)
  const panel = rgbOf(P.panel)

  // The card: a pane of dark stone, a touch translucent so the foot's candle light warms the lower rows; two opposite
  // corners cut at 45 degrees.
  cutRect(ctx, 0.5, 0.5, W - 1, H - 1, 7)
  ctx.fillStyle = rgba(panel, 0.8)
  ctx.fill()
  // Glass light spilling a little on the frame when it sounds.
  if (k > 0.02) {
    cutRect(ctx, 0.5, 0.5, W - 1, H - 1, 7)
    ctx.strokeStyle = rgba(c, 0.24 * k)
    ctx.lineWidth = 3.2
    ctx.stroke()
  }
  cutRect(ctx, 0.5, 0.5, W - 1, H - 1, 7)
  ctx.strokeStyle = rgba(mixRgb(lead, c, 0.8 * k), 0.88 + 0.12 * k)
  ctx.lineWidth = 1
  ctx.stroke()

  const pad = clamp(W * 0.048, 9, 12)
  const compact = W < 200 || H < 126

  // The lancet window: a tall pointed arch on the left. At these heights a two-centred arch is only pointed when its
  // span is no wider than its rise, so the window is tall and the name, words and meter stand beside it.
  const winW = clamp(W * (compact ? 0.35 : 0.37), 56, 92)
  const wx0 = pad - 1, wx1 = wx0 + winW, wcx = (wx0 + wx1) / 2
  const wy0 = pad - 3, wy1 = H - pad + 2
  const wh = wy1 - wy0
  const rise = wh * 0.47
  const spring = wy0 + rise
  const arch = (inset = 0) => {
    const x0 = wx0 + inset, x1 = wx1 - inset, cx = wcx, top = wy0 + inset, sp = spring + inset * 0.4
    ctx.beginPath()
    ctx.moveTo(x0, wy1)
    ctx.lineTo(x0, sp)
    ctx.quadraticCurveTo(x0 + (x1 - x0) * 0.02, top + (sp - top) * 0.34, cx, top)
    ctx.quadraticCurveTo(x1 - (x1 - x0) * 0.02, top + (sp - top) * 0.34, x1, sp)
    ctx.lineTo(x1, wy1)
    ctx.closePath()
  }
  const ay0 = wy0 + rise * 0.58
  const ay1 = wy1 - 4
  // Glass: dark lead while silent; when it sounds, light from behind, strongest in the middle.
  arch()
  ctx.fillStyle = rgba(lighten(c, 0.1), 0.028 + 0.03 * k)
  ctx.fill()
  ctx.save()
  arch()
  ctx.clip()
  if (k > 0.004) {
    const rg = ctx.createRadialGradient(wcx, wy0 + wh * 0.56, 0, wcx, wy0 + wh * 0.56, winW * 0.9)
    rg.addColorStop(0, rgba(c, 0.62 * k))
    rg.addColorStop(0.5, rgba(c, 0.3 * k))
    rg.addColorStop(1, rgba(c, 0.07 * k))
    ctx.fillStyle = rg
    ctx.fillRect(wx0, wy0, winW, wh)
  }
  drawArt(ctx, i, { ax0: wx0 + 7, ax1: wx1 - 7, ay0, ay1, aw: winW - 14, ah: ay1 - ay0, cx: wcx, cy: (ay0 + ay1) / 2, c, k, lit: clamp01(k * 1.15), wave: WAVES[i], now, calm, m, i })
  ctx.restore()

  // Tracery: two lancet lights under a roundel, in lead, over the glass.
  const tr = rgba(mixRgb(leadHi, c, 0.34 * k), 0.95)
  ctx.strokeStyle = tr
  ctx.lineWidth = 1
  const subSpring = spring + rise * 0.2
  const subTop = wy0 + rise * 0.58
  ctx.beginPath()
  for (const side of [-1, 1]) {
    const edge = side < 0 ? wx0 : wx1
    const apex = wcx + side * winW * 0.25
    ctx.moveTo(edge, subSpring)
    ctx.quadraticCurveTo(edge - side * winW * 0.01, subTop + rise * 0.34, apex, subTop)
    ctx.quadraticCurveTo(wcx + side * winW * 0.02, subTop + rise * 0.34, wcx, subSpring)
  }
  ctx.moveTo(wcx + 0.5, subSpring); ctx.lineTo(wcx + 0.5, wy1)
  ctx.stroke()
  ctx.beginPath()
  ctx.arc(wcx + 0.5, wy0 + rise * 0.30, Math.max(2.6, winW * 0.075), 0, Math.PI * 2)
  ctx.stroke()

  // The arch outline in lead, with a soft spill of glass light outside it while it sounds, and its sill.
  if (k > 0.02) {
    arch()
    ctx.strokeStyle = rgba(c, 0.22 * k)
    ctx.lineWidth = 2.8
    ctx.stroke()
  }
  arch()
  ctx.strokeStyle = rgba(mixRgb(leadHi, c, 0.66 * k), 0.84 + 0.16 * k)
  ctx.lineWidth = 1.1
  ctx.stroke()
  ctx.beginPath()
  ctx.moveTo(wx0 - 2.5, wy1 + 2.5); ctx.lineTo(wx1 + 2.5, wy1 + 2.5)
  ctx.strokeStyle = rgba(mixRgb(leadHi, c, 0.42 * k), 0.86)
  ctx.lineWidth = 1
  ctx.stroke()

  // Beside the window: the name in Grenze Gotisch (as written), the words in Inter, a cut gem, and the meter.
  const tx0 = wx1 + (compact ? 7 : 9), tx1 = W - pad
  const tw = tx1 - tx0
  const nameSize = compact ? 14.6 : 17.5
  const subSize = compact ? 8.6 : 9.6
  const base1 = pad + nameSize * 0.74
  const base2 = base1 + subSize + 4.8
  ctx.textBaseline = 'alphabetic'
  ctx.textAlign = 'left'
  ctx.fillStyle = rgba(mixRgb(ash, bone, clamp01(k * 1.35)), 1)
  // The name in Grenze Gotisch, made a little smaller if it must be so that no instrument name is cut.
  let fs = nameSize
  ctx.font = `700 ${fs}px ${displayFont()}`
  spacing(ctx, 0.1)
  while (fs > 11 && ctx.measureText(nameOf(i)).width > tw - 11) { fs -= 0.4; ctx.font = `700 ${fs}px ${displayFont()}` }
  ctx.fillText(clip(ctx, nameOf(i), tw - 11), tx0, base1)
  spacing(ctx, 0.1)
  ctx.font = `600 ${subSize}px ${FONT_SANS}`
  ctx.fillStyle = rgba(mixRgb(ashDim, mixRgb(ash, c, 0.35), clamp01(k * 1.2)), 1)
  ctx.fillText(clip(ctx, stemWords(i), tw), tx0, base2)
  spacing(ctx, 0)
  // The lamp: a small cut gem of the instrument's glass that lights when it sounds.
  diamond(ctx, tx1 - 3.5, pad + 4, 3.4)
  ctx.fillStyle = rgba(mixRgb(leadHi, lighten(c, 0.15), clamp01(k * 1.25)), 0.95)
  ctx.fill()
  if (k > 0.03) {
    diamond(ctx, tx1 - 3.5, pad + 4, 6.2)
    ctx.fillStyle = rgba(c, 0.2 * k)
    ctx.fill()
  }

  // Meter: 18 steps along the foot of the text side, with a bone peak that holds and falls.
  const gap = compact ? 1.7 : 2.2
  const stepW = Math.max(1.4, (tw - gap * (STEPS - 1)) / STEPS)
  const my = H - pad - 3
  const litSteps = live ? Math.round(clamp01(Math.pow(rms * 30, 0.45)) * STEPS) : 0
  const pk = S.stemPeak[i]
  if (litSteps > pk.at) { pk.at = litSteps; pk.hold = 0.6 }
  else if (!calm) {
    if (pk.hold > 0) pk.hold -= dt
    else pk.at = Math.max(litSteps, pk.at - dt * 13)
  } else pk.at = litSteps
  const peakStep = Math.round(pk.at)
  for (let s = 0; s < STEPS; s++) {
    const x = tx0 + s * (stepW + gap)
    let color
    if (s === peakStep && peakStep > 0) color = rgba(bone, 0.96)
    else if (s < litSteps) color = rgba(lighten(c, 0.08), 0.96)
    else color = rgba(mixRgb(leadHi, c, 0.16 * k), 0.6 + 0.2 * k)
    ctx.fillStyle = color
    ctx.fillRect(x, my, stepW, 4)
  }
}

export function stemView(opts) {
  const say = opts && opts.say
  const canvas = document.createElement('canvas')
  canvas.style.cssText = 'width:100%;height:100%;display:block;outline:none;background:transparent;cursor:pointer'
  canvas.setAttribute('role', 'img')
  canvas.setAttribute('aria-label', 'Stem')
  const view = { canvas, ctx: canvas.getContext('2d'), W: 0, H: 0, dpr: 1, color: '8fa3c4', instrument: 0, pw: 0, ph: 0, pdpr: 0 }
  // The view lies over the page (over: true) and takes the click itself: it tells the app which card was picked.
  keepKeys(canvas)
  canvas.addEventListener('click', () => { if (say) say({ picked: { instrument: view.instrument } }) })
  let ro = null
  let current = -1
  return {
    element: canvas,
    update(args) {
      const inst = clamp(Math.round((args && args.instrument) || 0), 0, MAXI - 1)
      if (inst !== current) {
        if (current >= 0) stemViews.get(current).delete(view)
        current = inst
        stemViews.get(inst).add(view)
      }
      view.instrument = inst
      view.color = (args && args.color) || '8fa3c4'
      if (!ro) {
        ro = new ResizeObserver(() => resized(view))
        ro.observe(canvas)
      }
      resized(view)
    },
    over() {},
    gone() {
      if (current >= 0) stemViews.get(current).delete(view)
      current = -1
      if (ro) { ro.disconnect(); ro = null }
    },
  }
}

// ---- Timeline: scene bars with pointed marks, and a candle-flame playhead ------------------------------------------

/** Brings any scene colour down to the dusty stained glass of the twelve instruments: quiet saturation, low light. */
function dustyGlass(c) {
  const r = c[0] / 255, g = c[1] / 255, b = c[2] / 255
  const mx = Math.max(r, g, b), mn = Math.min(r, g, b), d = mx - mn
  const l0 = (mx + mn) / 2
  let h = 0, s0 = 0
  if (d > 1e-6) {
    s0 = l0 > 0.5 ? d / (2 - mx - mn) : d / (mx + mn)
    h = mx === r ? (g - b) / d + (g < b ? 6 : 0) : mx === g ? (b - r) / d + 2 : (r - g) / d + 4
    h /= 6
  }
  const s = Math.min(s0, 0.34), l = Math.min(l0, 0.58)
  const q = l < 0.5 ? l * (1 + s) : l + s - l * s, p0 = 2 * l - q
  const hue = (t) => { t = (t + 1) % 1; return t < 1 / 6 ? p0 + (q - p0) * 6 * t : t < 0.5 ? q : t < 2 / 3 ? p0 + (q - p0) * (2 / 3 - t) * 6 : p0 }
  const hsl = s === 0 ? [l * 255, l * 255, l * 255] : [hue(h + 1 / 3) * 255, hue(h) * 255, hue(h - 1 / 3) * 255]
  return mixRgb(hsl, rgbOf(P.ash), 0.24)
}

function drawTimeline(view, dt, now) {
  const { ctx, W, H, dpr } = view
  if (W < 8 || H < 8) return
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
  ctx.globalCompositeOperation = 'source-over'
  ctx.clearRect(0, 0, W, H)
  const p = S.piece
  const calm = reducedMotion()
  const bone = rgbOf(P.bone), ash = rgbOf(P.ash), leadHi = rgbOf(P.leadHi), candle = rgbOf(P.candle)
  // The strip is transparent: the panel's ground shows through around the bars.
  const loud = loudness()
  view.loud = calm ? 0 : (view.loud || 0) + (loud - (view.loud || 0)) * Math.min(1, dt * (loud > (view.loud || 0) ? 14 : 3.2))
  if (!p || !p.scenes.length) return

  const top = 7, bottom = H - 7, cy = H / 2
  const gap = 7, cut = 4
  const usable = W - gap * (p.scenes.length - 1)
  const total = Math.max(0.001, p.total || p.length)
  const pos = clamp(livePos(), 0, total)
  const cur = S.loop >= 0 ? S.loop : sceneAt(pos)
  let x = 0
  for (let i = 0; i < p.scenes.length; i++) {
    const sc = p.scenes[i]
    const w = Math.max(6, usable * sc.dur / total)
    const c = dustyGlass(rgbOf(sc.color))
    const x0 = x, x1 = x + w
    const lc = i === 0 ? 0 : cut, rc = i === p.scenes.length - 1 ? 0 : cut
    // the bar, cut at its ends
    const barPath = () => {
      ctx.beginPath()
      ctx.moveTo(x0 + lc, top); ctx.lineTo(x1 - rc, top)
      if (rc) ctx.lineTo(x1, cy)
      ctx.lineTo(x1 - rc, bottom); ctx.lineTo(x0 + lc, bottom)
      if (lc) ctx.lineTo(x0, cy)
      ctx.closePath()
    }
    barPath()
    ctx.fillStyle = rgba(mixRgb(c, P.panel ? rgbOf(P.panel) : [12, 10, 14], 0.6), 0.86)
    ctx.fill()
    // played part: the glass lit from behind, still dusty (never whitened); unplayed: the same glass in shadow.
    const played = clamp01((pos - sc.start) / sc.dur)
    if (played > 0) {
      ctx.save()
      barPath(); ctx.clip()
      ctx.fillStyle = rgba(mixRgb(c, bone, 0.06), i === cur ? 0.92 : 0.8)
      ctx.fillRect(x0, top, w * played, bottom - top)
      ctx.restore()
    }
    // the current scene's bar is outlined in a hairline of its colour
    barPath()
    ctx.strokeStyle = rgba(mixRgb(c, bone, 0.12), i === cur ? 0.8 : 0.32)
    ctx.lineWidth = 1
    ctx.stroke()
    // the small pointed mark that cuts it from the next
    if (i < p.scenes.length - 1) {
      const mx = x1 + gap / 2
      ctx.beginPath()
      ctx.moveTo(mx - 2.2, cy - 4.2); ctx.lineTo(mx + 2.2, cy); ctx.lineTo(mx - 2.2, cy + 4.2)
      ctx.strokeStyle = rgba(mixRgb(ash, c, 0.3), 0.9)
      ctx.lineWidth = 1.2
      ctx.lineJoin = 'miter'
      ctx.stroke()
    }
    x += w + gap
  }

  // The playhead: a small candle flame that wavers with the loudness.
  const px = clamp(pos / total, 0, 1) * W
  const l = calm ? 0.25 : view.loud || 0
  const t = calm ? 0 : now / 1000
  const flick = 1 + 0.1 * Math.sin(t * 11.3) + 0.06 * Math.sin(t * 17.1 + 1.2)
  const sway = calm ? 0 : (0.9 + 1.6 * l) * Math.sin(t * 7.3 + 0.6) + 0.8 * Math.sin(t * 13.7 + 2.0)
  const fh = (13 + 8 * l) * flick
  const fw = 4.6 + 1.6 * l
  const by = cy + 8.5
  // warm halo
  const hg = ctx.createRadialGradient(px, cy + 1, 0, px, cy + 1, 16 + 10 * l)
  hg.addColorStop(0, rgba(candle, 0.34 + 0.25 * l)); hg.addColorStop(1, rgba(candle, 0))
  ctx.fillStyle = hg
  ctx.beginPath(); ctx.arc(px, cy + 1, 16 + 10 * l, 0, Math.PI * 2); ctx.fill()
  // flame body: a teardrop, round at the foot, drawn to a wavering tip
  ctx.beginPath()
  ctx.moveTo(px + sway, by - fh)
  ctx.bezierCurveTo(px + fw * 0.5 + sway * 0.4, by - fh * 0.55, px + fw, by - fh * 0.22, px + fw * 0.72, by - 1)
  ctx.quadraticCurveTo(px + fw * 0.5, by + 2.4, px, by + 2.4)
  ctx.quadraticCurveTo(px - fw * 0.5, by + 2.4, px - fw * 0.72, by - 1)
  ctx.bezierCurveTo(px - fw, by - fh * 0.22, px - fw * 0.5 + sway * 0.4, by - fh * 0.55, px + sway, by - fh)
  ctx.closePath()
  const fg = ctx.createLinearGradient(px, by - fh, px, by + 2)
  fg.addColorStop(0, rgba(mixRgb(candle, bone, 0.55), 0.98))
  fg.addColorStop(0.55, rgba(candle, 0.98))
  fg.addColorStop(1, rgba(mixRgb(candle, rgbOf(P.oxblood), 0.35), 0.95))
  ctx.fillStyle = fg
  ctx.fill()
  // dark core low in the flame
  ctx.beginPath()
  ctx.ellipse(px, by + 1.2, fw * 0.34, 1.7, 0, 0, Math.PI * 2)
  ctx.fillStyle = 'rgba(40, 18, 10, 0.85)'
  ctx.fill()
}

export function timelineView(opts) {
  const say = opts && opts.say
  const canvas = document.createElement('canvas')
  canvas.style.cssText = 'width:100%;height:100%;display:block;outline:none;background:transparent;cursor:pointer;touch-action:none'
  canvas.setAttribute('role', 'img')
  canvas.setAttribute('aria-label', 'Scene timeline')
  const view = { canvas, ctx: canvas.getContext('2d'), W: 0, H: 0, dpr: 1, loud: 0, pw: 0, ph: 0, pdpr: 0 }
  timelineViews.add(view)
  let ro = null
  // Clicking or dragging the strip scrubs: the view says where, and the app seeks there (and leaves a loop if outside it).
  let down = false, lastSaid = 0
  const at = (e) => {
    const r = canvas.getBoundingClientRect()
    const f = clamp01((e.clientX - r.left) / Math.max(1, r.width))
    return f * (S.total || 0)
  }
  const tell = (e, force) => {
    const now = performance.now()
    if (!force && now - lastSaid < 40) return
    lastSaid = now
    if (say) say({ scrubbed: { seconds: at(e) } })
  }
  keepKeys(canvas)
  canvas.addEventListener('pointerdown', (e) => { down = true; try { canvas.setPointerCapture(e.pointerId) } catch {} tell(e, true) })
  canvas.addEventListener('pointermove', (e) => { if (down) tell(e, false) })
  const up = (e) => { if (!down) return; down = false; tell(e, true) }
  canvas.addEventListener('pointerup', up)
  canvas.addEventListener('pointercancel', () => { down = false })
  return {
    element: canvas,
    update() {
      if (!ro) {
        ro = new ResizeObserver(() => resized(view))
        ro.observe(canvas)
      }
      resized(view)
    },
    over() {},
    gone() {
      timelineViews.delete(view)
      if (ro) { ro.disconnect(); ro = null }
    },
  }
}


// ---- Strand: one instrument's strand alone and large, across the top of its panel -------------------------------

function drawStrandLarge(view, dt, now) {
  const { ctx, W, H, dpr, instrument: i } = view
  if (W < 8 || H < 8) return
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
  ctx.clearRect(0, 0, W, H)
  const calm = reducedMotion()
  const m = MOTION[i], c = rgbOf(view.color || '8fa3c4')
  const k = clamp01(m.level * 1.3)
  view.k = k
  const x0 = 8, x1 = W - 8, baseY = H * 0.52
  const room = Math.min(baseY - 3, H - baseY - 3)
  const amp = Math.min(H * 0.36, room * 0.56)
  const gate = clamp01((m.avg - 0.0005) / 0.0022)
  const norm = 1 / Math.max(0.0045, m.avg * 1.25)
  const ws = SMOOTH[i]
  const n = sxs.length - 1
  for (let j = 0; j <= n; j++) {
    const u = j / n
    const env = Math.pow(Math.sin(Math.PI * u), 0.85)
    const f = u * 2047, i0 = Math.floor(f), fr = f - i0
    const sample = ws[i0] + (ws[i0 + 1 > 2047 ? 2047 : i0 + 1] - ws[i0]) * fr
    const sv = 1.5 * Math.tanh((sample * norm) / 1.5)
    sxs[j] = x0 + (x1 - x0) * u
    sys[j] = baseY + (calm ? 0 : sv * env * amp * (0.04 + 0.96 * gate))
    shs[j] = 0.55 + 0.8 * env * (0.5 + 0.5 * k)
  }
  // a faint hairline where the strand rests
  ctx.strokeStyle = rgba(mixRgb(rgbOf(P.lead), c, 0.25 + 0.35 * k), 0.7)
  ctx.lineWidth = 1
  ctx.beginPath(); ctx.moveTo(x0, Math.round(baseY) + 0.5); ctx.lineTo(x1, Math.round(baseY) + 0.5); ctx.stroke()
  const lit = clamp01(k * 1.2)
  if (k > 0.015 && !calm) {
    ribbon(ctx, 0, 1, 7.0, 4.0)
    ctx.fillStyle = rgba(c, 0.045 + 0.075 * k)
    ctx.fill()
    ribbon(ctx, 0, 1, 3.2, 1.8)
    ctx.fillStyle = rgba(c, 0.07 + 0.12 * k)
    ctx.fill()
  }
  ribbon(ctx, 0, 1, 1, 0)
  ctx.fillStyle = rgba(mixRgb([58, 50, 55], lighten(c, 0.06), lit), 0.55 + 0.42 * lit)
  ctx.fill()
  if (m.flashAt >= 0 && !calm) {
    const p = clamp01((now - m.flashAt) / 420), at = m.flashPos + (1.02 - m.flashPos) * p, bright = Math.pow(1 - p, 1.1)
    const candle = rgbOf(P.candle)
    ribbon(ctx, at - 0.11, at + 0.11, 4.2, 4.0)
    ctx.fillStyle = rgba(candle, 0.28 * bright)
    ctx.fill()
    ribbon(ctx, at - 0.06, at + 0.06, 1, 1.6)
    ctx.fillStyle = rgba(mixRgb(candle, rgbOf(P.bone), 0.45), 0.95 * bright)
    ctx.fill()
  }
}

export function strandView(initial) {
  const canvas = document.createElement('canvas')
  canvas.style.cssText = 'width:100%;height:100%;display:block;outline:none;background:transparent'
  canvas.setAttribute('role', 'img')
  canvas.setAttribute('aria-label', 'Strand')
  const view = { canvas, ctx: canvas.getContext('2d'), W: 0, H: 0, dpr: 1, color: (initial && initial.color) || '8fa3c4', instrument: clamp(Math.round((initial && initial.instrument) || 0), 0, MAXI - 1), k: 0, pw: 0, ph: 0, pdpr: 0 }
  strandViews.add(view)
  let ro = null
  return {
    element: canvas,
    update(args) {
      view.instrument = clamp(Math.round((args && args.instrument) || 0), 0, MAXI - 1)
      view.color = String((args && args.color) || view.color)
      if (!ro) {
        ro = new ResizeObserver(() => resized(view))
        ro.observe(canvas)
      }
      resized(view)
      drawStrandLarge(view, 0, 0)
      wake()
    },
    over() {},
    gone() {
      strandViews.delete(view)
      if (ro) { ro.disconnect(); ro = null }
    },
  }
}

// ---- Sound: a Foundry sound as a gothic window --------------------------------------------------------------------

const SOUND_BINS = 128

/** The bytes of one sound file under assets/sounds/, fetched once. */
export async function soundBytes(file) {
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

/** What a WAV file holds: channels, sample rate, bits and where its PCM starts. */
export function wavInfo(buf) {
  const dv = new DataView(buf)
  const tag = (at) => String.fromCharCode(dv.getUint8(at), dv.getUint8(at + 1), dv.getUint8(at + 2), dv.getUint8(at + 3))
  if (buf.byteLength < 12 || tag(0) !== 'RIFF' || tag(8) !== 'WAVE') throw new Error('Not a WAV file.')
  let at = 12, fmt = null, data = null
  while (at + 8 <= buf.byteLength) {
    const id = tag(at), size = dv.getUint32(at + 4, true)
    if (id === 'fmt ') fmt = { format: dv.getUint16(at + 8, true), channels: dv.getUint16(at + 10, true), rate: dv.getUint32(at + 12, true), align: dv.getUint16(at + 20, true), bits: dv.getUint16(at + 22, true) }
    else if (id === 'data') { data = { at: at + 8, size: Math.min(size, buf.byteLength - at - 8) }; break }
    at += 8 + size + (size & 1)
  }
  if (!fmt || !data || !fmt.align) throw new Error('The WAV file has no fmt or data chunk.')
  return { ...fmt, dataAt: data.at, dataSize: data.size, frames: Math.floor(data.size / fmt.align) }
}

/** `bins` peak heights (0..1) across a WAV, for the window's waveform. */
export function wavPeaks(buf, bins = SOUND_BINS) {
  const info = wavInfo(buf)
  const dv = new DataView(buf)
  const out = new Float32Array(bins)
  const { channels, bits, format, dataAt, frames, align } = info
  const bytes = bits >> 3
  for (let b = 0; b < bins; b++) {
    const f0 = Math.floor((b * frames) / bins), f1 = Math.max(f0 + 1, Math.floor(((b + 1) * frames) / bins))
    const step = Math.max(1, Math.floor((f1 - f0) / 96))
    let mx = 0
    for (let f = f0; f < f1; f += step) {
      for (let c = 0; c < channels; c++) {
        const at = dataAt + f * align + c * bytes
        if (at + bytes > buf.byteLength) continue
        let v = 0
        if (format === 3 && bits === 32) v = dv.getFloat32(at, true)
        else if (bits === 16) v = dv.getInt16(at, true) / 32768
        else if (bits === 24) { const raw = dv.getUint8(at) | (dv.getUint8(at + 1) << 8) | (dv.getUint8(at + 2) << 16); v = (raw & 0x800000 ? raw - 0x1000000 : raw) / 8388608 }
        else if (bits === 32) v = dv.getInt32(at, true) / 2147483648
        else if (bits === 8) v = (dv.getUint8(at) - 128) / 128
        const a = Math.abs(v)
        if (a > mx) mx = a
      }
    }
    out[b] = Math.min(1, mx)
  }
  return out
}

/** `bins` peak heights (0..1) of a decoded sound (OGG), averaged over its channels, for a window's waveform. */
export function bufferPeaks(ab, bins = SOUND_BINS) {
  const out = new Float32Array(bins)
  const n = ab.length, ch = ab.numberOfChannels
  if (!n || !ch) return out
  const data = []
  for (let c = 0; c < ch; c++) data.push(ab.getChannelData(c))
  for (let b = 0; b < bins; b++) {
    const f0 = Math.floor((b * n) / bins), f1 = Math.max(f0 + 1, Math.floor(((b + 1) * n) / bins))
    const step = Math.max(1, Math.floor((f1 - f0) / 96))
    let mx = 0
    for (let f = f0; f < f1; f += step) for (let c = 0; c < ch; c++) { const a = Math.abs(data[c][f]); if (a > mx) mx = a }
    out[b] = Math.min(1, mx)
  }
  const top = Math.max(1e-6, ...out)
  for (let b = 0; b < bins; b++) out[b] /= top
  return out
}

/** Peaks of an OGG file's bytes, decoded by the browser. */
export async function decodedPeaks(buf) {
  const au = audio()
  if (!au) throw new Error('This browser has no audio decoder.')
  const ab = await au.ctx.decodeAudioData(buf.slice(0))
  return bufferPeaks(ab)
}

let soundRaf = 0

/** Lets the sound windows animate while a sound plays (and its light falls away after). */
export function wakeSounds() {
  if (soundRaf) return
  if (!soundViews.size) return
  soundRaf = requestAnimationFrame(soundFrame)
}

function soundFrame(now) {
  soundRaf = 0
  for (const v of soundViews) drawSound(v, now)
  let busy = false
  for (const v of soundViews) if ((v.k || 0) > 0.008) busy = true
  for (const s of S.soundNow.values()) if (now >= s.at && now - s.at < s.dur + 80) busy = true
  if (soundViews.size && busy) soundRaf = requestAnimationFrame(soundFrame)
}

function drawSound(view, now) {
  const { ctx, W, H, dpr } = view
  if (W < 8 || H < 8) return
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
  ctx.globalCompositeOperation = 'source-over'
  ctx.clearRect(0, 0, W, H)
  const c = rgbOf(view.color)
  const bone = rgbOf(P.bone), ash = rgbOf(P.ash), lead = rgbOf(P.lead), leadHi = rgbOf(P.leadHi), panel = rgbOf(P.panel)
  const act = S.soundNow.get(view.name)
  const on = !!(act && now >= act.at && now < act.at + act.dur)
  const target = on ? 1 : 0
  view.k = (view.k || 0) + (target - (view.k || 0)) * (on ? 0.55 : 0.13)
  if (view.k < 0.002 && !on) view.k = 0
  const k = clamp01(view.k * 1.35)
  // The card: a pane of dark stone with two opposite corners cut, like the stem cards.
  cutRect(ctx, 0.5, 0.5, W - 1, H - 1, 6)
  ctx.fillStyle = rgba(panel, 0.8)
  ctx.fill()
  if (k > 0.02) {
    cutRect(ctx, 0.5, 0.5, W - 1, H - 1, 6)
    ctx.strokeStyle = rgba(c, 0.22 * k)
    ctx.lineWidth = 3.0
    ctx.stroke()
  }
  cutRect(ctx, 0.5, 0.5, W - 1, H - 1, 6)
  ctx.strokeStyle = rgba(mixRgb(lead, c, 0.75 * k), 0.86 + 0.14 * k)
  ctx.lineWidth = 1
  ctx.stroke()

  const pad = clamp(W * 0.048, 8, 11)
  // The lancet window on the left: pointed arch, dark lead while silent, lit from behind while it plays.
  const winW = clamp(W * 0.4, 56, 92)
  const wx0 = pad - 1, wx1 = wx0 + winW, wcx = (wx0 + wx1) / 2
  const wy0 = pad - 4, wy1 = H - pad + 3, wh = wy1 - wy0, rise = wh * 0.45, spring = wy0 + rise
  const arch = (inset = 0) => {
    const x0 = wx0 + inset, x1 = wx1 - inset, cx = wcx, top = wy0 + inset, sp = spring + inset * 0.4
    ctx.beginPath()
    ctx.moveTo(x0, wy1)
    ctx.lineTo(x0, sp)
    ctx.quadraticCurveTo(x0 + (x1 - x0) * 0.02, top + (sp - top) * 0.34, cx, top)
    ctx.quadraticCurveTo(x1 - (x1 - x0) * 0.02, top + (sp - top) * 0.34, x1, sp)
    ctx.lineTo(x1, wy1)
    ctx.closePath()
  }
  arch()
  ctx.fillStyle = rgba(lighten(c, 0.1), 0.03 + 0.035 * k)
  ctx.fill()
  ctx.save()
  arch()
  ctx.clip()
  if (k > 0.004) {
    const rg = ctx.createRadialGradient(wcx, wy0 + wh * 0.56, 0, wcx, wy0 + wh * 0.56, winW * 0.95)
    rg.addColorStop(0, rgba(c, 0.6 * k))
    rg.addColorStop(0.55, rgba(c, 0.28 * k))
    rg.addColorStop(1, rgba(c, 0.06 * k))
    ctx.fillStyle = rg
    ctx.fillRect(wx0, wy0, winW, wh)
  }
  const pk = S.soundPeaks.get(view.name)
  const base = wy1 - 5, top = wy0 + rise * 0.52, mid = (top + base) / 2
  if (pk) {
    const n = pk.length, bw = Math.max(1, (winW - 12) / n)
    let mx = 0.0001
    for (let b = 0; b < n; b++) if (pk[b] > mx) mx = pk[b]
    const prog = on ? clamp01((now - act.at) / Math.max(1, act.dur)) : 0
    for (let b = 0; b < n; b++) {
      const h = Math.max(0.8, Math.pow(pk[b] / mx, 0.72) * (base - top) * 0.46)
      const x = wx0 + 6 + b * bw
      const lit = on && (b + 0.5) / n <= prog
      ctx.fillStyle = lit ? rgba(lighten(c, 0.14), 0.95) : rgba(mixRgb(leadHi, c, 0.4 + 0.5 * k), 0.72 + 0.26 * k)
      ctx.fillRect(x, mid - h, Math.max(1, bw - 0.8), h * 2)
    }
    if (on) {
      const px = wx0 + 6 + prog * (winW - 12)
      ctx.fillStyle = rgba(rgbOf(P.candle), 0.9)
      ctx.fillRect(px - 0.6, top, 1.2, base - top)
    }
  } else {
    ctx.fillStyle = rgba(ash, 0.55)
    ctx.font = `600 9px ${FONT_MONO}`
    ctx.textAlign = 'center'
    ctx.fillText('…', wcx, mid)
    ctx.textAlign = 'left'
  }
  ctx.restore()
  if (k > 0.02) {
    arch()
    ctx.strokeStyle = rgba(c, 0.2 * k)
    ctx.lineWidth = 2.6
    ctx.stroke()
  }
  arch()
  ctx.strokeStyle = rgba(mixRgb(leadHi, c, 0.66 * k), 0.84 + 0.16 * k)
  ctx.lineWidth = 1.1
  ctx.stroke()
  ctx.beginPath()
  ctx.moveTo(wx0 - 2.5, wy1 + 2.5); ctx.lineTo(wx1 + 2.5, wy1 + 2.5)
  ctx.strokeStyle = rgba(mixRgb(leadHi, c, 0.42 * k), 0.86)
  ctx.lineWidth = 1
  ctx.stroke()
  // The name in Grenze Gotisch (up to two lines), and the key cap at the right, lit in the set's glass while it plays.
  const tx0 = wx1 + 9, tw = W - pad - tx0
  if (tw > 20) {
    ctx.textBaseline = 'alphabetic'
    ctx.textAlign = 'left'
    let fs = clamp(W * 0.066, 12.5, 16.5)
    ctx.font = `700 ${fs}px ${displayFont()}`
    let lines = wrap(ctx, view.title || view.name, Math.max(20, tw - 22), 2)
    if (lines.length > 1) { fs = Math.min(fs, 14.2); ctx.font = `700 ${fs}px ${displayFont()}`; lines = wrap(ctx, view.title || view.name, Math.max(20, tw - 4), 2) }
    ctx.fillStyle = rgba(mixRgb(ash, bone, clamp01(0.45 + k * 0.55)), 1)
    ctx.fillText(lines[0] || '', tx0, pad + fs * 0.9)
    if (lines[1]) { ctx.font = `700 ${Math.min(fs, 14.2)}px ${displayFont()}`; ctx.fillText(lines[1], tx0, pad + fs * 0.9 + Math.min(fs, 14.2) * 1.08) }
  }
  const ks = 19
  const kx = W - pad - ks + 1, ky = pad - 2
  cutRect(ctx, kx + 0.5, ky + 0.5, ks - 1, ks - 1, 4)
  ctx.fillStyle = rgba(mixRgb(panel, c, 0.22 + 0.68 * k), 0.96)
  ctx.fill()
  ctx.strokeStyle = rgba(mixRgb(lead, c, 0.6 + 0.3 * k), 0.9)
  ctx.lineWidth = 1
  ctx.stroke()
  ctx.font = `600 10px ${FONT_MONO}`
  ctx.textAlign = 'center'
  ctx.textBaseline = 'middle'
  ctx.fillStyle = rgba(mixRgb(ash, bone, clamp01(0.55 + 0.45 * k)), 1)
  ctx.fillText(view.keyText || '', kx + ks / 2, ky + ks / 2 + 0.5)
  ctx.textAlign = 'left'
  ctx.textBaseline = 'alphabetic'
}

export function soundView(initial) {
  const say = initial && initial.say
  const canvas = document.createElement('canvas')
  canvas.style.cssText = 'width:100%;height:100%;display:block;outline:none;background:transparent;cursor:pointer'
  canvas.setAttribute('role', 'img')
  canvas.setAttribute('aria-label', 'Sound window')
  const view = { canvas, ctx: canvas.getContext('2d'), W: 0, H: 0, dpr: 1, name: '', color: '857d78', keyText: '', title: '', k: 0, pw: 0, ph: 0, pdpr: 0, instrument: 0 }
  soundViews.add(view)
  // The window lies over the page (over: true) and takes the click itself: it tells the app which sound was tapped.
  keepKeys(canvas)
  canvas.addEventListener('click', () => { if (say && view.name) say({ played: { name: view.name } }) })
  let ro = null
  return {
    element: canvas,
    update(args) {
      const a = args || {}
      view.name = String(a.name || '')
      view.color = String(a.color || '857d78')
      view.keyText = String(a.key || '')
      const e = S.soundByName.get(view.name)
      view.title = e && e.title ? e.title : view.name
      if (e && !S.soundPeaks.has(view.name) && !S.soundPeaksBusy.has(view.name)) {
        if (Array.isArray(e.peaks) && e.peaks.length) {
          S.soundPeaks.set(view.name, Float32Array.from(e.peaks))
        } else {
          S.soundPeaksBusy.add(view.name)
          const f0 = (e.files && e.files[0]) || view.name + '.ogg'
          soundBytes(f0)
            .then(async (buf) => {
              if (/\.wav$/i.test(f0)) return wavPeaks(buf)
              return await decodedPeaks(buf)
            })
            .then((pk) => { S.soundPeaks.set(view.name, pk); wakeSounds() })
            .catch(() => {})
            .finally(() => S.soundPeaksBusy.delete(view.name))
        }
      }
      if (!ro) {
        ro = new ResizeObserver(() => resized(view))
        ro.observe(canvas)
      }
      resized(view)
      wakeSounds()
    },
    over() {},
    gone() {
      soundViews.delete(view)
      if (ro) { ro.disconnect(); ro = null }
    },
  }
}


// ---- Roll: the song view, a plain piano roll -----------------------------------------------------------------------

const rollViews = new Set()
const PITCH_NAMES = ['C', 'C#', 'D', 'Eb', 'E', 'F', 'F#', 'G', 'Ab', 'A', 'Bb', 'B']
const BLACK_KEYS = new Set([1, 3, 6, 8, 10])
const pitchName = (m) => PITCH_NAMES[((m % 12) + 12) % 12] + (Math.floor(m / 12) - 1)
const round6 = (x) => Math.round(x * 1e6) / 1e6

function rollLayout(v) {
  const padL = v.W < 520 ? 34 : 44, padR = 8, padT = 20, padB = 6
  let lo = 48, hi = 72
  if (v.notes.length) {
    let mn = 127, mx = 0
    for (const n of v.notes) { if (n.m < mn) mn = n.m; if (n.m > mx) mx = n.m }
    lo = mn - 2; hi = mx + 2
  }
  if (hi - lo < 16) { const mid = Math.round((lo + hi) / 2); lo = mid - 8; hi = mid + 8 }
  lo = Math.max(0, lo); hi = Math.min(127, hi)
  const rows = hi - lo + 1
  const gw = Math.max(40, v.W - padL - padR), gh = Math.max(40, v.H - padT - padB)
  const rowH = gh / rows
  const pxb = gw / Math.max(0.25, v.viewBeats)
  return { padL, padR, padT, padB, lo, hi, rows, gw, gh, rowH, pxb, beatW: pxb }
}

/** The beat at the playhead in this scene, if the playhead is in it now: for the candle that runs through the roll. */
function rollPlayheadBeat(v) {
  const S_ = S
  if (!S_.piece || !S_.piece.scenes[v.scene]) return null
  const info = S_.piece.scenes[v.scene]
  if (S_.loop >= 0 && S_.loop === v.scene) {
    const pos = S_.playing ? livePos() : S_.pos
    return clamp(((pos - info.start) * info.bpm) / 60, 0, v.beats)
  }
  const pos = S_.playing ? livePos() : S_.pos
  if (pos >= info.start - 0.002 && pos < info.start + info.dur) return clamp(((pos - info.start) * info.bpm) / 60, 0, v.beats)
  return null
}

/** One note as it is shown now: what is being dragged (or was just edited, waiting for the answer), else the stored note. */
function effNote(v, i) {
  if (v.drag && v.drag.map && v.drag.map.has(i)) return v.drag.map.get(i)
  if (v.over.has(i)) return v.over.get(i)
  return v.notes[i]
}

function effectiveNotes(v) {
  const out = new Array(v.notes.length)
  for (let i = 0; i < v.notes.length; i++) out[i] = effNote(v, i)
  return out
}

function setOf(v) { return v.sel }

function rollHit(v, x, y) {
  const L = rollLayout(v), list = effectiveNotes(v)
  for (let i = list.length - 1; i >= 0; i--) {
    const n = list[i]
    if (!n) continue
    const x0 = L.padL + (n.b - v.viewStart) * L.pxb, w = Math.max(4, n.l * L.pxb)
    const x1 = x0 + w
    const top = L.padT + (L.hi - n.m) * L.rowH, h = Math.max(3, L.rowH - 1)
    if (x < x0 - 2 || x > x1 + 5 || y < top - 1 || y > top + h + 1) continue
    if (x < L.padL || x > L.padL + L.gw) continue
    let mode = 'move'
    const rz = Math.min(7, Math.max(3, w * 0.35))
    if (x >= x1 - rz) mode = 'resize'
    else if (h >= 7 && y >= top + h - Math.max(3, Math.min(6, h * 0.35))) mode = 'vel'
    return { i, mode }
  }
  return null
}

function drawRoll(v) {
  const { ctx, W, H, dpr } = v
  if (W < 8 || H < 8) return
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
  ctx.globalCompositeOperation = 'source-over'
  ctx.clearRect(0, 0, W, H)
  const L = rollLayout(v)
  v.geom = L
  const c = rgbOf(v.color)
  const panel = rgbOf(P.panelDeep), lead = rgbOf(P.lead), leadHi = rgbOf(P.leadHi), bone = rgbOf(P.bone), ash = rgbOf(P.ash), candle = rgbOf(P.candle)
  ctx.fillStyle = rgba(panel, 0.97)
  ctx.fillRect(0, 0, W, H)
  // pitch rows and the key strip on the left
  for (let r = 0; r < L.rows; r++) {
    const m = L.hi - r, pc = ((m % 12) + 12) % 12
    const y = L.padT + r * L.rowH
    const black = BLACK_KEYS.has(pc)
    ctx.fillStyle = black ? 'rgba(0,0,0,0.36)' : (pc === 0 ? 'rgba(255,255,255,0.04)' : 'rgba(255,255,255,0.014)')
    ctx.fillRect(L.padL, y, L.gw, L.rowH + 0.5)
    ctx.fillStyle = black ? rgba(mixRgb(lead, [0, 0, 0], 0.4), 0.9) : rgba(mixRgb(leadHi, bone, 0.32), 0.45)
    ctx.fillRect(2, y + 0.4, L.padL - 7, Math.max(1, L.rowH - 0.8))
    if (pc === 0 && L.rowH >= 5.5) {
      ctx.fillStyle = rgba(bone, 0.8)
      ctx.font = `600 ${Math.min(9, L.rowH + 2.5)}px ${FONT_MONO}`
      ctx.textAlign = 'right'; ctx.textBaseline = 'middle'
      ctx.fillText('C' + (Math.floor(m / 12) - 1), L.padL - 9, y + L.rowH / 2 + 0.5)
    }
  }
  // vertical grid: the visible span only (scrolled and zoomed by the wheel or a pinch)
  const total = Math.max(1, v.beats), bar = Math.max(1, v.bpb)
  const bEnd = Math.min(total, v.viewStart + v.viewBeats)
  const xOf = (b) => L.padL + (b - v.viewStart) * L.pxb
  ctx.save()
  ctx.beginPath(); ctx.rect(L.padL, L.padT, L.gw, L.gh); ctx.clip()
  // faint notes of the other instruments, behind everything
  if (v.ghosts.length) {
    ctx.fillStyle = rgba(mixRgb(ash, panel, 0.45), 0.22)
    for (const g of v.ghosts) {
      if (g.b + g.l < v.viewStart || g.b > bEnd) continue
      const y = L.padT + (L.hi - g.m) * L.rowH
      const x = xOf(g.b), w = Math.max(2, g.l * L.pxb)
      ctx.fillRect(x, y + Math.max(1, L.rowH * 0.28), w, Math.max(1.5, L.rowH * 0.44))
    }
  }
  // grid lines: bars, beats, and the smallest step that is at least 5 px apart
  const baseStep = v.grid > 0 ? v.grid : 0.25
  let step = baseStep
  while (step * L.pxb < 5 && step < 1) step *= 2
  if (step < 0.25) step = 0.25
  const first = Math.floor(v.viewStart / step) * step
  for (let b = first; b <= bEnd + 1e-6; b += step) {
    if (b < -1e-6) continue
    const isBar = Math.abs(b / bar - Math.round(b / bar)) < 1e-6
    const isBeat = Math.abs(b - Math.round(b)) < 1e-6
    const x = Math.round(xOf(b)) + 0.5
    ctx.strokeStyle = rgba(isBar ? mixRgb(leadHi, bone, 0.22) : isBeat ? leadHi : lead, isBar ? 0.9 : isBeat ? 0.5 : 0.3)
    ctx.lineWidth = 1
    ctx.beginPath(); ctx.moveTo(x, L.padT); ctx.lineTo(x, L.padT + L.gh); ctx.stroke()
    if (isBar && b < total - 1e-6) {
      ctx.fillStyle = rgba(ash, 0.95); ctx.font = `600 8.5px ${FONT_MONO}`; ctx.textAlign = 'left'; ctx.textBaseline = 'alphabetic'
      ctx.fillText('BAR ' + (Math.round(b / bar) + 1), x + 4, 13)
    }
  }
  // notes
  const list = effectiveNotes(v)
  const sel = v.sel
  if (!list.length) {
    ctx.fillStyle = rgba(ash, 0.95); ctx.font = `600 11px ${FONT_SANS}`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'
    ctx.fillText('No notes for this instrument in this scene', L.padL + L.gw / 2, L.padT + L.gh / 2 - 6)
    ctx.fillStyle = rgba(ash, 0.85); ctx.font = `600 9px ${FONT_MONO}`
    ctx.fillText('CLICK THE GRID TO ADD ONE', L.padL + L.gw / 2, L.padT + L.gh / 2 + 10)
  }
  for (let i = 0; i < list.length; i++) {
    const n = list[i]
    if (!n) continue
    if (n.b + n.l < v.viewStart - 0.1 || n.b > bEnd + 0.1) continue
    const x0 = xOf(n.b), x1 = xOf(n.b + n.l)
    const w = Math.max(4, x1 - x0)
    const y = L.padT + (L.hi - n.m) * L.rowH
    const h = Math.max(3, L.rowH - 1)
    const on = sel.has(i) || (v.marquee && v.marquee.hit && v.marquee.hit.has(i))
    ctx.fillStyle = on ? rgba(mixRgb(c, bone, 0.5), 0.98) : rgba(lighten(c, 0.08), Math.min(1, 0.42 + 0.56 * n.v))
    ctx.fillRect(x0, y + 0.5, w, h)
    ctx.strokeStyle = on ? rgba(candle, 0.95) : rgba(mixRgb(c, panel, 0.3), 0.9)
    ctx.lineWidth = on ? 1.4 : 1
    ctx.strokeRect(x0 + 0.5, y + 1, Math.max(1, w - 1), Math.max(1, h - 1))
    // velocity: a thin track along the bottom of the note, filled by the velocity (drag it up or down)
    if (h >= 6) {
      const vy = y + h - 2.4, vw = Math.max(0, w - 4)
      ctx.fillStyle = rgba(panel, 0.6); ctx.fillRect(x0 + 2, vy, vw, 1.6)
      ctx.fillStyle = rgba(on ? candle : bone, 0.8); ctx.fillRect(x0 + 2, vy, vw * clamp01(n.v), 1.6)
    }
    if (w > 26 && h >= 11) {
      ctx.fillStyle = rgba(panel, 0.88); ctx.font = `600 ${Math.min(9, h - 4)}px ${FONT_MONO}`; ctx.textAlign = 'left'; ctx.textBaseline = 'middle'
      ctx.fillText(pitchName(n.m), x0 + 4, y + h / 2 + 0.5)
    }
  }
  // rubber band over empty space
  if (v.marquee && v.marquee.moved) {
    const m = v.marquee
    const x = Math.min(m.sx, m.x), y = Math.min(m.sy, m.y), w = Math.abs(m.x - m.sx), h = Math.abs(m.y - m.sy)
    ctx.fillStyle = rgba(candle, 0.08); ctx.fillRect(x, y, w, h)
    ctx.strokeStyle = rgba(candle, 0.85); ctx.lineWidth = 1; ctx.setLineDash([4, 3]); ctx.strokeRect(x + 0.5, y + 0.5, w, h); ctx.setLineDash([])
  }
  // the playhead: a candle line that runs through the roll while the music plays
  const hb = rollPlayheadBeat(v)
  v.headBeat = hb
  if (hb !== null && hb >= v.viewStart - 1e-6 && hb <= bEnd + 1e-6) {
    const px = Math.round(xOf(hb)) + 0.5
    const live = S.playing && (S.loop < 0 || S.loop === v.scene)
    ctx.strokeStyle = rgba(candle, live ? 0.92 : 0.6); ctx.lineWidth = live ? 1.6 : 1
    ctx.beginPath(); ctx.moveTo(px, L.padT); ctx.lineTo(px, L.padT + L.gh); ctx.stroke()
    ctx.fillStyle = rgba(candle, live ? 0.98 : 0.7)
    ctx.beginPath(); ctx.moveTo(px, L.padT - 1); ctx.lineTo(px - 4, L.padT - 10); ctx.lineTo(px, L.padT - 7); ctx.lineTo(px + 4, L.padT - 10); ctx.closePath(); ctx.fill()
  }
  ctx.restore()
  ctx.strokeStyle = rgba(leadHi, 0.9); ctx.lineWidth = 1
  ctx.strokeRect(L.padL + 0.5, L.padT + 0.5, L.gw - 1, L.gh - 1)
  // what a drag is doing, in words at the top right
  if (v.drag && v.drag.items && v.drag.items.length) {
    const it = v.drag.items[0]
    const n = it.cur
    let txt = v.drag.items.length > 1 ? v.drag.items.length + ' NOTES' : ''
    if (v.drag.mode === 'vel') txt = (txt ? txt + ' · ' : '') + `VELOCITY ${Math.round(n.v * 100)}%`
    else if (v.drag.mode === 'resize') txt = (txt ? txt + ' · ' : '') + `LENGTH ${n.l.toFixed(2)}`
    else txt = (txt ? txt + ' · ' : '') + `${pitchName(n.m)} · BEAT ${(n.b + 1).toFixed(2)}`
    ctx.fillStyle = rgba(candle, 0.95); ctx.font = `600 9px ${FONT_MONO}`; ctx.textAlign = 'right'; ctx.textBaseline = 'alphabetic'
    ctx.fillText(txt, L.padL + L.gw - 6, 13)
  } else if (v.beats > v.viewBeats + 0.01) {
    // zoomed in: say which beats are on screen
    ctx.fillStyle = rgba(ash, 0.9); ctx.font = `600 8.5px ${FONT_MONO}`; ctx.textAlign = 'right'; ctx.textBaseline = 'alphabetic'
    ctx.fillText(`BEATS ${(v.viewStart + 1).toFixed(1)}–${(Math.min(v.beats, v.viewStart + v.viewBeats) + 1).toFixed(1)}`, L.padL + L.gw - 6, 13)
  }
  ctx.textAlign = 'left'; ctx.textBaseline = 'alphabetic'
}

export function rollView(initial) {
  const say = initial && initial.say
  const canvas = document.createElement('canvas')
  canvas.style.cssText = 'width:100%;height:100%;display:block;outline:none;background:transparent;cursor:default;touch-action:none'
  canvas.setAttribute('role', 'img')
  canvas.setAttribute('aria-label', 'Piano roll')
  canvas.tabIndex = 0
  const v = {
    canvas, ctx: canvas.getContext('2d'), W: 0, H: 0, dpr: 1, pw: 0, ph: 0, pdpr: 0,
    color: '8fa3c4', beats: 16, bpb: 4, grid: 0, notes: [], ghosts: [], sel: new Set(), drag: null, marquee: null,
    over: new Map(), wantSel: null, instrument: 0, scene: 0, start: 0, bpm: 100,
    viewStart: 0, viewBeats: 16, clip: null, pasteNext: 0, pointers: new Map(), pinch: null,
  }
  rollViews.add(v)
  let ro = null
  let lastData = ''
  let lastGhosts = ''
  const at = (e) => { const r = canvas.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top] }
  const minView = () => Math.max(0.5, v.beats / 8)
  const clampView = () => {
    v.viewBeats = clamp(v.viewBeats, minView(), v.beats)
    v.viewStart = clamp(v.viewStart, 0, Math.max(0, v.beats - v.viewBeats))
  }
  const snapStep = () => (v.grid > 0 ? v.grid : 1 / 24)
  const emitEdit = (kind, n, index) => { if (say) say({ rollEdit: { kind, index: index || 0, beat: round6(n.b), beats: round6(n.l), midi: Math.round(n.m), velocity: n.v } }) }
  const emitMany = (kind, arr) => { if (say) say({ rollMany: { kind, data: JSON.stringify(arr) } }) }
  const emitPlay = (n) => { if (say) say({ rollEdit: { kind: 'play', index: 0, beat: 0, beats: 0, midi: Math.round(n.m), velocity: n.v } }) }
  const selList = () => [...v.sel].filter((i) => i >= 0 && i < v.notes.length).sort((a, b) => a - b)
  /** Notes that would be made by an add at (beat, pitch) on the click. */
  const addAt = (x, y) => {
    const L = rollLayout(v)
    const rawB = v.viewStart + (x - L.padL) / L.pxb
    const step = snapStep()
    const len = v.grid > 0 ? v.grid : 1
    const b = clamp(Math.round(rawB / step) * step, 0, Math.max(0, v.beats - len))
    const row = Math.floor((y - L.padT) / L.rowH)
    const m = clamp(L.hi - row, 0, 127)
    v.wantSel = [{ b, m }]
    v.over.clear(); v.sel.clear()
    emitEdit('add', { b, l: len, m, v: 0.8 }, 0)
  }
  const endDrag = (cancelled) => {
    const d = v.drag
    v.drag = null
    if (!d) return
    if (cancelled) { drawRoll(v); return }
    const changed = d.items.some((it) => it.cur.b !== it.orig.b || it.cur.l !== it.orig.l || it.cur.m !== it.orig.m || it.cur.v !== it.orig.v)
    if (!changed) { drawRoll(v); return }
    for (const it of d.items) v.over.set(it.i, it.cur)
    v.wantSel = d.items.map((it) => ({ b: it.cur.b, m: it.cur.m }))
    if (d.items.length === 1) emitEdit('set', d.items[0].cur, d.items[0].i)
    else emitMany('set', d.items.map((it) => [it.i, round6(it.cur.b), round6(it.cur.l), Math.round(it.cur.m), it.cur.v]))
    if (d.mode === 'move') { const g = d.items[0]; emitPlay(g.cur) }
    drawRoll(v)
  }
  canvas.addEventListener('pointerdown', (e) => {
    const [x, y] = at(e)
    v.pointers.set(e.pointerId, { x, y, sx: x, sy: y })
    canvas.focus({ preventScroll: true })
    try { canvas.setPointerCapture(e.pointerId) } catch {}
    if (v.pointers.size === 2) {
      // a second finger: pinch zoom around the two fingers, no drag or marquee
      v.drag = null; v.marquee = null
      const [a, b] = [...v.pointers.values()]
      const mid = (a.x + b.x) / 2, dist = Math.hypot(a.x - b.x, a.y - b.y) || 1
      const L = rollLayout(v)
      v.pinch = { d0: dist, vb0: v.viewBeats, vs0: v.viewStart, beat0: v.viewStart + (mid - L.padL) / L.pxb }
      drawRoll(v)
      return
    }
    if (v.pointers.size > 2) return
    if (e.button !== undefined && e.button !== 0) return
    e.preventDefault()
    const L = rollLayout(v)
    if (x < L.padL || x > L.padL + L.gw || y < L.padT || y > L.padT + L.gh) return
    const hit = rollHit(v, x, y)
    if (hit) {
      if (e.shiftKey) {
        if (v.sel.has(hit.i)) v.sel.delete(hit.i); else v.sel.add(hit.i)
        drawRoll(v)
        return
      }
      if (!v.sel.has(hit.i)) v.sel = new Set([hit.i])
      const order = [hit.i, ...selList().filter((i) => i !== hit.i)]
      const items = order.map((i) => { const n = effNote(v, i); return { i, orig: { ...n }, cur: { ...n } } })
      v.drag = { mode: hit.mode, sz: x, sy: y, grab: items[0], items, map: new Map(items.map((it) => [it.i, it.cur])) }
      // a click on a note sounds it (the note path, with its velocity as written)
      emitPlay(items[0].orig)
      drawRoll(v)
      return
    }
    // Empty space: a click adds a note; a drag (Shift or not) makes a rubber band that selects the notes it touches.
    v.marquee = { sx: x, sy: y, x, y, moved: false, additive: e.shiftKey, base: new Set(v.sel), hit: null }
    drawRoll(v)
  })
  canvas.addEventListener('pointermove', (e) => {
    const [x, y] = at(e)
    if (v.pointers.has(e.pointerId)) { v.pointers.set(e.pointerId, { x, y, sx: v.pointers.get(e.pointerId).sx, sy: v.pointers.get(e.pointerId).sy }) }
    if (v.pinch && v.pointers.size >= 2) {
      const [a, b] = [...v.pointers.values()]
      const mid = (a.x + b.x) / 2, dist = Math.hypot(a.x - b.x, a.y - b.y) || 1
      const L = rollLayout(v)
      v.viewBeats = clamp(v.pinch.vb0 * (v.pinch.d0 / dist), minView(), v.beats)
      const pxb = L.gw / v.viewBeats
      v.viewStart = v.pinch.beat0 - (mid - L.padL) / pxb
      clampView()
      drawRoll(v)
      return
    }
    const mq = v.marquee
    if (mq) {
      mq.x = x; mq.y = y
      if (!mq.moved && (Math.abs(x - mq.sx) > 3 || Math.abs(y - mq.sy) > 3)) mq.moved = true
      if (mq.moved) {
        const L = rollLayout(v)
        const x0 = Math.min(mq.sx, x), x1 = Math.max(mq.sx, x), y0 = Math.min(mq.sy, y), y1 = Math.max(mq.sy, y)
        const b0 = v.viewStart + (x0 - L.padL) / L.pxb, b1 = v.viewStart + (x1 - L.padL) / L.pxb
        const hit = new Set()
        const list = effectiveNotes(v)
        for (let i = 0; i < list.length; i++) {
          const n = list[i]; if (!n) continue
          const nx0 = L.padL + (n.b - v.viewStart) * L.pxb, nx1 = nx0 + Math.max(4, n.l * L.pxb)
          const ny0 = L.padT + (L.hi - n.m) * L.rowH, ny1 = ny0 + Math.max(3, L.rowH - 1)
          if (nx1 >= x0 && nx0 <= x1 && ny1 >= y0 && ny0 <= y1 && n.b + n.l >= b0 - 1e-6 && n.b <= b1 + 1e-6) hit.add(i)
        }
        mq.hit = hit
        drawRoll(v)
      }
      return
    }
    const d = v.drag
    if (!d) {
      const hit = rollHit(v, x, y)
      canvas.style.cursor = hit ? (hit.mode === 'resize' ? 'ew-resize' : hit.mode === 'vel' ? 'ns-resize' : 'move') : 'crosshair'
      return
    }
    const L = rollLayout(v)
    const dx = x - d.sz, dy = y - d.sy
    const step = snapStep()
    const dBeat = dx / L.pxb
    if (d.mode === 'move') {
      const g = d.grab.orig
      const db = Math.round((g.b + dBeat) / step) * step - g.b
      const dm = -Math.round(dy / L.rowH)
      for (const it of d.items) {
        const o = it.orig
        it.cur.b = round6(clamp(o.b + db, 0, Math.max(0, v.beats - o.l)))
        it.cur.m = clamp(o.m + dm, 0, 127)
      }
    } else if (d.mode === 'resize') {
      const g = d.grab.orig
      const wantEnd = Math.round((g.b + g.l + dBeat) / step) * step
      const dl = wantEnd - (g.b + g.l)
      for (const it of d.items) {
        const o = it.orig
        it.cur.l = round6(Math.max(step, Math.min(v.beats - o.b, o.l + dl)))
      }
    } else {
      const dv = -dy / 90
      for (const it of d.items) it.cur.v = Math.round(clamp(it.orig.v + dv, 0.05, 1) * 100) / 100
    }
    drawRoll(v)
  })
  const release = (e) => {
    v.pointers.delete(e.pointerId)
    if (v.pinch) {
      if (v.pointers.size < 2) v.pinch = null
      return
    }
    if (v.marquee) {
      const mq = v.marquee
      v.marquee = null
      if (!mq.moved) {
        const L = rollLayout(v)
        if (mq.sx >= L.padL && mq.sx <= L.padL + L.gw && mq.sy >= L.padT && mq.sy <= L.padT + L.gh) { addAt(mq.sx, mq.sy); return }
      } else {
        const hit = mq.hit || new Set()
        v.sel = mq.additive ? new Set([...mq.base, ...hit]) : new Set(hit)
      }
      drawRoll(v)
      return
    }
    if (v.drag) endDrag(false)
  }
  canvas.addEventListener('pointerup', release)
  canvas.addEventListener('pointercancel', (e) => { v.pointers.delete(e.pointerId); if (v.pinch) v.pinch = null; if (v.marquee) v.marquee = null; if (v.drag) endDrag(true) })
  canvas.addEventListener('wheel', (e) => {
    e.preventDefault()
    const [x] = at(e)
    const L = rollLayout(v)
    const dx = Math.abs(e.deltaX) > Math.abs(e.deltaY) ? e.deltaX : 0
    const dy = dx ? 0 : e.deltaY
    if (e.ctrlKey || e.metaKey) {
      // zoom around the pointer; keeps the beat under it in place
      const beat = v.viewStart + clamp(x - L.padL, 0, L.gw) / L.pxb
      const f = Math.exp(-dy * 0.0022)
      v.viewBeats = clamp(v.viewBeats / f, minView(), v.beats)
      const pxb = L.gw / v.viewBeats
      v.viewStart = beat - (clamp(x - L.padL, 0, L.gw)) / pxb
      clampView()
    } else {
      // scroll through time (a plain wheel scrolls too, as most mice have only one)
      const shift = dx || dy
      v.viewStart += (shift * 2.2) / L.pxb
      clampView()
    }
    drawRoll(v)
  }, { passive: false })
  canvas.addEventListener('keydown', (e) => {
    // The canvas sits over the page's touch layer, which is what hears the app's shortcuts: undo, redo, play and
    // Escape are handed on as the synth's Chord event.
    if ((e.metaKey || e.ctrlKey) && !e.altKey) {
      const k = String(e.key || '').toLowerCase()
      if (k === 'z' || (k === 'y' && !e.shiftKey)) {
        e.preventDefault(); e.stopPropagation()
        if (say) say({ chord: { name: k === 'z' && !e.shiftKey ? 'undo' : 'redo' } })
        return
      }
      if (k === 'c' || k === 'v') {
        e.preventDefault(); e.stopPropagation()
        if (k === 'c') {
          const ids = selList()
          if (!ids.length) return
          const notes = ids.map((i) => effNote(v, i))
          const minB = Math.min(...notes.map((n) => n.b))
          const maxEnd = Math.max(...notes.map((n) => n.b + n.l))
          v.clip = notes.map((n) => ({ db: n.b - minB, l: n.l, m: n.m, v: n.v }))
          v.pasteNext = maxEnd + (v.grid > 0 ? v.grid : 0.25)
        } else if (v.clip && v.clip.length) {
          const step = snapStep()
          const span = Math.max(0.25, Math.max(...v.clip.map((n) => n.db + n.l)))
          const anchor = clamp(Math.round(v.pasteNext / step) * step, 0, Math.max(0, v.beats - 0.25))
          const placed = v.clip.map((n) => ({ b: round6(anchor + n.db), l: n.l, m: n.m, v: n.v })).filter((n) => n.b >= 0 && n.b < v.beats)
          if (!placed.length) return
          v.over.clear()
          v.wantSel = placed.map((n) => ({ b: n.b, m: n.m }))
          v.pasteNext = anchor + span
          emitMany('add', placed.map((n) => [n.b, n.l, n.m, n.v]))
        }
        return
      }
    }
    if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); if (say) say({ chord: { name: 'close' } }); return }
    if (e.key === ' ' || e.code === 'Space') { e.preventDefault(); e.stopPropagation(); if (say) say({ chord: { name: 'play' } }); return }
    const ids = selList()
    if (!ids.length) return
    if (e.key === 'Delete' || e.key === 'Backspace') {
      v.sel = new Set()
      v.over.clear()
      emitMany('delete', ids)
      drawRoll(v); e.preventDefault(); e.stopPropagation()
      return
    }
    const step = v.grid > 0 ? v.grid : 0.25
    const moves = { ArrowLeft: [-step, 0, false], ArrowRight: [step, 0, false], ArrowUp: [0, 1, true], ArrowDown: [0, -1, true] }
    const mv = moves[e.key]
    if (!mv) return
    let [db, dm, pitch] = mv
    if (e.shiftKey && e.key === 'ArrowUp') { db = 0; dm = 12; pitch = true }
    else if (e.shiftKey && e.key === 'ArrowDown') { db = 0; dm = -12; pitch = true }
    else if (e.shiftKey && (e.key === 'ArrowLeft' || e.key === 'ArrowRight')) {
      // Shift+Left/Right makes the selected notes shorter or longer by one step
      const dl = e.key === 'ArrowLeft' ? -step : step
      const changed = []
      v.wantSel = []
      for (const i of ids) {
        const n = effNote(v, i)
        const nl = round6(Math.max(step, Math.min(v.beats - n.b, n.l + dl)))
        if (nl === n.l) continue
        const m = { b: n.b, l: nl, m: n.m, v: n.v }
        v.over.set(i, m); changed.push([i, round6(m.b), m.l, Math.round(m.m), m.v]); v.wantSel.push({ b: m.b, m: m.m })
      }
      if (changed.length) { if (changed.length === 1) emitEdit('set', effNote(v, ids[0]), ids[0]); else emitMany('set', changed) }
      drawRoll(v); e.preventDefault(); e.stopPropagation()
      return
    }
    const changed = []
    v.wantSel = []
    for (const i of ids) {
      const n = effNote(v, i)
      let nb = n.b, nl = n.l
      if (db) { nb = clamp(n.b + db, 0, Math.max(0, v.beats - n.l)); if (nb + nl > v.beats) nl = Math.max(step, v.beats - nb) }
      const nm = clamp(n.m + dm, 0, 127)
      const m = { b: round6(nb), l: round6(nl), m: nm, v: n.v }
      v.over.set(i, m); changed.push([i, m.b, m.l, m.m, m.v]); v.wantSel.push({ b: m.b, m: m.m })
    }
    if (changed.length) {
      if (changed.length === 1) emitEdit('set', effNote(v, ids[0]), ids[0])
      else emitMany('set', changed)
      if (pitch) emitPlay(effNote(v, ids[0]))
    }
    drawRoll(v); e.preventDefault(); e.stopPropagation()
  })
  return {
    element: canvas,
    update(a) {
      const args = a || {}
      const data = String(args.data || '')
      const ghosts = String(args.ghosts || '')
      const prevBeats = v.beats, prevScene = v.scene, prevInst = v.instrument, prevGrid = v.grid
      v.color = String(args.color || v.color)
      v.beats = Number(args.beats) || 16; v.bpb = Number(args.bpb) || 4; v.grid = Number(args.grid) || 0
      v.instrument = Number(args.instrument) || 0; v.scene = Number(args.scene) || 0
      v.start = Number(args.start) || 0; v.bpm = Number(args.bpm) || 100
      if (data !== lastData) {
        lastData = data
        v.over.clear()
        v.notes = data.split(';').filter(Boolean).map((part) => {
          const [b, l, m, vv] = part.split(',').map(Number)
          return { b: b || 0, l: l || 0.25, m: m || 60, v: Number.isFinite(vv) ? vv : 0.8 }
        })
        v.notes.sort((x, y) => x.b - y.b || x.m - y.m)
        if (v.wantSel) {
          const next = new Set()
          for (const want of v.wantSel) {
            let best = -1, bd = 1e9
            v.notes.forEach((n, i) => { if (next.has(i)) return; const d = Math.abs(n.b - want.b) + Math.abs(n.m - want.m) * 0.01; if (d < bd) { bd = d; best = i } })
            if (best >= 0 && bd < 0.3) next.add(best)
          }
          v.sel = next
          v.wantSel = null
        } else {
          v.sel = new Set([...v.sel].filter((i) => i < v.notes.length))
        }
      }
      if (ghosts !== lastGhosts) {
        lastGhosts = ghosts
        v.ghosts = ghosts.split(';').filter(Boolean).map((part) => { const [m, b, l, vv] = part.split(',').map(Number); return { b: b || 0, l: l || 0.25, m: m || 60, v: Number.isFinite(vv) ? vv : 0.8 } })
      }
      // The whole scene fits when it first appears or when another scene or instrument is chosen; zoom is kept otherwise.
      if (!v.fitted || prevBeats !== v.beats || prevScene !== v.scene || prevInst !== v.instrument) { v.viewBeats = v.beats; v.viewStart = 0; v.fitted = true }
      clampView()
      if (!ro) {
        ro = new ResizeObserver(() => { resized(v); drawRoll(v) })
        ro.observe(canvas)
      }
      resized(v)
      drawRoll(v)
    },
    over() {},
    gone() {
      rollViews.delete(v)
      if (ro) { ro.disconnect(); ro = null }
    },
  }
}



// ---- Wave: the take being learned from, with its start and end handles to cut it --------------------------------

const waveViews = new Set()

function drawWave(v) {
  const { ctx, W, H, dpr } = v
  if (W < 8 || H < 8) return
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
  ctx.globalCompositeOperation = 'source-over'
  ctx.clearRect(0, 0, W, H)
  const panel = rgbOf(P.panelDeep), leadHi = rgbOf(P.leadHi), ash = rgbOf(P.ash), candle = rgbOf(P.candle), bone = rgbOf(P.bone), c = rgbOf(v.color || P.glass[0])
  ctx.fillStyle = rgba(panel, 0.96); ctx.fillRect(0, 0, W, H)
  const take = S.capture.take
  const pad = 10, mid = H / 2, half = H / 2 - 12
  const xOf = (sec) => pad + (sec / Math.max(0.001, v.total)) * (W - 2 * pad)
  const sx = xOf(v.a), ex = xOf(v.b)
  if (take && take.peaks && take.peaks.length) {
    const n = take.peaks.length, bw = (W - 2 * pad) / n
    for (let b = 0; b < n; b++) {
      const t = (b + 0.5) / n * v.total
      const inside = t >= v.a - 1e-6 && t <= v.b + 1e-6
      const h = Math.max(1, take.peaks[b] * half)
      const x = pad + b * bw
      ctx.fillStyle = inside ? rgba(lighten(c, 0.12), 0.95) : rgba(mixRgb(ash, panel, 0.45), 0.55)
      ctx.fillRect(x, mid - h, Math.max(1, bw - 0.6), h * 2)
    }
  } else {
    ctx.fillStyle = rgba(ash, 0.8); ctx.font = `600 10px ${FONT_SANS}`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'
    ctx.fillText('No sound yet. Pick a wav, mp3 or ogg file, or record from the microphone.', W / 2, mid)
  }
  ctx.strokeStyle = rgba(leadHi, 0.8); ctx.lineWidth = 1; ctx.strokeRect(0.5, 0.5, W - 1, H - 1)
  if (take) {
    for (const [x, which] of [[sx, 'start'], [ex, 'end']]) {
      ctx.strokeStyle = rgba(candle, 0.95); ctx.lineWidth = 1.6
      ctx.beginPath(); ctx.moveTo(Math.round(x) + 0.5, 3); ctx.lineTo(Math.round(x) + 0.5, H - 3); ctx.stroke()
      ctx.fillStyle = rgba(candle, 0.98)
      ctx.fillRect(Math.round(x) - 4, mid - 9, 8, 5); ctx.fillRect(Math.round(x) - 4, mid + 4, 8, 5)
      ctx.fillStyle = rgba(candle, 0.9); ctx.font = `600 8.5px ${FONT_MONO}`; ctx.textAlign = which === 'start' ? 'left' : 'right'; ctx.textBaseline = 'alphabetic'
      const label = `${which === 'start' ? 'START' : 'END'} ${v[which === 'start' ? 'a' : 'b'].toFixed(2)} s`
      ctx.fillText(label, which === 'start' ? x + 8 : Math.min(W - 4, x - 8), H - 6)
    }
  }
  ctx.textAlign = 'left'; ctx.textBaseline = 'alphabetic'
}

/** A take's waveform with two handles (start and end) dragged to cut it: the cut goes to the app as WaveRange. */
export function waveView(initial) {
  const say = initial && initial.say
  const canvas = document.createElement('canvas')
  canvas.style.cssText = 'width:100%;height:100%;display:block;outline:none;background:transparent;cursor:ew-resize;touch-action:none'
  canvas.setAttribute('role', 'img')
  canvas.setAttribute('aria-label', 'Sound wave to cut')
  const v = { canvas, ctx: canvas.getContext('2d'), W: 0, H: 0, dpr: 1, pw: 0, ph: 0, pdpr: 0, color: '8fa3c4', a: 0, b: 1, total: 1, drag: 0 }
  waveViews.add(v)
  let ro = null
  const at = (e) => { const r = canvas.getBoundingClientRect(); return e.clientX - r.left }
  const xOf = (sec, W) => 10 + (sec / Math.max(0.001, v.total)) * (W - 20)
  const secAt = (x) => clamp((x - 10) / Math.max(1, v.W - 20) * v.total, 0, v.total)
  const emitRange = () => { if (say) say({ waveRange: { start: Math.round(v.a * 1000) / 1000, end: Math.round(v.b * 1000) / 1000 } }) }
  const pos = (e) => {
    const sec = secAt(at(e))
    const minLen = Math.min(0.03, v.total)
    if (v.drag === 1) v.a = clamp(sec, 0, v.b - minLen)
    else if (v.drag === 2) v.b = clamp(sec, v.a + minLen, v.total)
    else return
    drawWave(v)
    emitRange()
  }
  canvas.addEventListener('pointerdown', (e) => {
    e.preventDefault()
    const x = at(e)
    const ds = Math.abs(x - xOf(v.a, v.W)), de = Math.abs(x - xOf(v.b, v.W))
    v.drag = ds <= de ? 1 : 2
    try { canvas.setPointerCapture(e.pointerId) } catch {}
    pos(e)
  })
  canvas.addEventListener('pointermove', pos)
  canvas.addEventListener('pointerup', () => { v.drag = 0 })
  canvas.addEventListener('pointercancel', () => { v.drag = 0 })
  return {
    element: canvas,
    update(args) {
      const a = args || {}
      v.color = String(a.color || v.color)
      const take = S.capture.take
      v.total = take ? Math.max(0.01, take.seconds) : 1
      v.a = clamp(Number(a.start) || 0, 0, v.total)
      v.b = clamp(Number(a.end) || v.total, v.a, v.total)
      if (!v.drag) { /* follow the app */ }
      if (!ro) { ro = new ResizeObserver(() => { resized(v); drawWave(v) }); ro.observe(canvas) }
      resized(v)
      drawWave(v)
    },
    over() {},
    gone() { waveViews.delete(v); if (ro) { ro.disconnect(); ro = null } },
  }
}

S.wake = wake
// Handles for a browser check: what the views read this frame.
S.motion = MOTION
S.rms = RMS
S.smooth = SMOOTH
S.waves = WAVES
S.readBands = readBands
S.rolls = rollViews
S.waveViews = waveViews
wakeGround()
