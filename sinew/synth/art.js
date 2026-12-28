// What moves in each instrument, drawn in one hand from its analyser: a string between two pegs, a tube with its
// standing wave, a bent bar, a skin with ripples, drops and rings on glass, rods over tilting water. Also where each
// instrument's strand lies across the scope, low instruments thicker and lower down.
import { clamp, clamp01, rgba, lighten, mixRgb, reducedMotion } from './state.js'

const SLATE = [92, 82, 86] // dark lead, warm
const DEEP = [64, 56, 60]

/** Where a strand sits across the scope (0 top to 1 bottom) and how thick its fibre is. */
export const STRAND = [
  { y: 0.605, w: 1.7 },  // 0 piano
  { y: 0.41, w: 1.45 },  // 1 strings
  { y: 0.475, w: 1.55 }, // 2 clarinet
  { y: 0.15, w: 0.95 },  // 3 flute
  { y: 0.215, w: 1.05 }, // 4 vibes
  { y: 0.28, w: 1.15 },  // 5 harp
  { y: 0.865, w: 2.5 },  // 6 bass
  { y: 0.54, w: 1.3 },   // 7 guitar
  { y: 0.67, w: 0.95 },  // 8 brushes
  { y: 0.735, w: 1.95 }, // 9 frame
  { y: 0.80, w: 2.7 },   // 10 taiko
  { y: 0.345, w: 1.0 },  // 11 waterphone
]

/** A line that is slate while the instrument is silent and takes its colour, brighter, as it sounds. */
function tone(c, k, lift = 0.14) {
  const kk = clamp01(k)
  return rgba(mixRgb(SLATE, lighten(c, lift), kk), 0.62 + 0.34 * kk)
}

/** Structure (pegs, tubes, rims): a little steadier and dimmer than the moving part. */
function frameTone(c, k) {
  return rgba(mixRgb(DEEP, lighten(c, 0.04), clamp01(k * 0.9)), 0.56 + 0.26 * clamp01(k))
}

/** Strokes a path twice when it sounds: a soft wide halo, then the crisp line. */
function glowStroke(ctx, c, k, width, fill) {
  if (k > 0.03) {
    ctx.strokeStyle = rgba(c, 0.13 * clamp01(k))
    ctx.lineWidth = width * 3.4
    ctx.stroke()
  }
  ctx.strokeStyle = fill
  ctx.lineWidth = width
  ctx.stroke()
}

function ellipse(ctx, x, y, rx, ry) {
  ctx.beginPath()
  ctx.ellipse(x, y, Math.max(0.1, rx), Math.max(0.1, ry), 0, 0, Math.PI * 2)
}

// ---------------------------------------------------------------------------------------------------------------
// Strings: piano, strings, harp, bass, guitar
// ---------------------------------------------------------------------------------------------------------------

function oneString(ctx, c, k, ax0, ax1, cy, amp, wave, envPow, shift, width, lift) {
  const w = ax1 - ax0
  const n = 46
  ctx.beginPath()
  for (let j = 0; j <= n; j++) {
    const u = j / n
    const env = Math.pow(Math.sin(Math.PI * u), envPow)
    const s = clamp(wave[(Math.floor(u * 2047) + shift) & 2047] * 2.8, -1.35, 1.35)
    const x = ax0 + w * u, y = cy + s * env * amp
    if (j === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y)
  }
  ctx.lineCap = 'round'
  ctx.lineJoin = 'round'
  glowStroke(ctx, c, k, width, tone(c, k, lift))
}

function peg(ctx, c, k, x, cy, h, r) {
  ctx.fillStyle = frameTone(c, k)
  ctx.beginPath()
  ctx.roundRect(x - 1.6, cy - h / 2, 3.2, h, 1.4)
  ctx.fill()
  ellipse(ctx, x, cy, r, r)
  ctx.fill()
}

function artPiano(ctx, c, k, a) {
  const { ax0, ax1, cy, ah, wave } = a
  const amp = ah * 0.30 * (0.22 + 0.78 * k)
  peg(ctx, c, k, ax0 + 3, cy - 4, 16, 2.2)
  peg(ctx, c, k, ax1 - 3, cy - 4, 16, 2.2)
  oneString(ctx, c, k, ax0 + 8, ax1 - 8, cy - 2.2, amp, wave, 1.15, 0, 1.25, 0.16)
  oneString(ctx, c, k, ax0 + 8, ax1 - 8, cy + 2.2, amp * 0.78, wave, 1.15, 37, 1.25, 0.1)
  // the hammer's felt, a small dim block under the middle at rest
  ctx.fillStyle = frameTone(c, k)
  ctx.fillRect(a.cx - 6, cy + 9, 12, 3)
}

function artStrings(ctx, c, k, a) {
  const { ax0, ax1, cy, ah, wave, now, calm } = a
  const amp = ah * 0.26 * (0.2 + 0.8 * k)
  oneString(ctx, c, k, ax0 + 6, ax1 - 6, cy - 7, amp * 0.8, wave, 1.1, 19, 1.05, 0.1)
  oneString(ctx, c, k, ax0 + 6, ax1 - 6, cy, amp, wave, 1.15, 0, 1.3, 0.18)
  oneString(ctx, c, k, ax0 + 6, ax1 - 6, cy + 7, amp * 0.85, wave, 1.1, 53, 1.05, 0.1)
  // the bow: a short diagonal that rides slowly over the strings while they sound
  const bx = a.cx + (calm ? 0 : Math.sin(now * 0.0007) * a.aw * 0.16 * clamp01(k * 2))
  ctx.beginPath()
  ctx.moveTo(bx - 13, cy + 14)
  ctx.lineTo(bx + 13, cy - 14)
  ctx.lineCap = 'round'
  ctx.strokeStyle = rgba(mixRgb([88, 100, 122], [241, 233, 222], k), 0.5 + 0.42 * k)
  ctx.lineWidth = 1.5
  ctx.stroke()
  peg(ctx, c, k, ax0 + 3, cy, 22, 2)
  peg(ctx, c, k, ax1 - 3, cy, 22, 2)
}

function artHarp(ctx, c, k, a) {
  const { ax0, ax1, cy, ah, wave } = a
  const amp = ah * 0.27 * (0.2 + 0.8 * k)
  oneString(ctx, c, k, ax0 + 10, ax1 - 10, cy, amp, wave, 1.15, 0, 1.25, 0.18)
  ctx.save()
  ctx.globalAlpha = 0.55
  oneString(ctx, c, k, ax0 + 10, ax1 - 10, cy - 11, amp * 0.45, wave, 1.1, 71, 0.9, 0.06)
  oneString(ctx, c, k, ax0 + 10, ax1 - 10, cy + 11, amp * 0.45, wave, 1.1, 143, 0.9, 0.06)
  ctx.restore()
  // the harp's neck slanting up from the bass end
  ctx.beginPath()
  ctx.moveTo(ax0 + 5, cy + 15)
  ctx.lineTo(ax0 + 12, cy - 13)
  ctx.lineTo(ax1 - 8, cy - 13)
  ctx.lineTo(ax1 - 3, cy + 13)
  ctx.lineCap = 'round'; ctx.lineJoin = 'round'
  ctx.strokeStyle = frameTone(c, k)
  ctx.lineWidth = 1.3
  ctx.stroke()
  peg(ctx, c, k, ax1 - 6, cy, 26, 2)
}

function artBass(ctx, c, k, a) {
  const { ax0, ax1, cy, ah, aw, wave } = a
  const amp = ah * 0.24 * (0.22 + 0.78 * k)
  // the big body: a deep rounded bout under the string
  ctx.beginPath()
  ctx.moveTo(ax0 + aw * 0.22, cy + 12)
  ctx.bezierCurveTo(ax0 + aw * 0.2, cy + ah * 0.42, ax0 + aw * 0.44, cy + ah * 0.4, a.cx, cy + ah * 0.36)
  ctx.bezierCurveTo(ax0 + aw * 0.56, cy + ah * 0.4, ax0 + aw * 0.8, cy + ah * 0.42, ax0 + aw * 0.78, cy + 12)
  ctx.strokeStyle = frameTone(c, k)
  ctx.lineWidth = 1.4
  ctx.lineCap = 'round'
  ctx.stroke()
  peg(ctx, c, k, ax0 + 8, cy, 20, 2.4)
  peg(ctx, c, k, ax1 - 8, cy, 26, 2.8)
  oneString(ctx, c, k, ax0 + 13, ax1 - 13, cy, amp, wave, 1.2, 0, 2.5, 0.16)
}

function artGuitar(ctx, c, k, a) {
  const { ax0, ax1, cy, ah, wave } = a
  const amp = ah * 0.26 * (0.2 + 0.8 * k)
  peg(ctx, c, k, ax0 + 5, cy, 18, 2.2)
  peg(ctx, c, k, ax1 - 5, cy, 18, 2.2)
  // pickup under the string
  ctx.fillStyle = frameTone(c, k)
  ctx.beginPath()
  ctx.roundRect(a.cx - 12, cy - 7, 24, 14, 3)
  ctx.fill()
  oneString(ctx, c, k, ax0 + 10, ax1 - 10, cy, amp, wave, 1.15, 0, 1.7, 0.2)
  // spring reverb: a small coil past the right peg
  ctx.beginPath()
  const sx = ax1 - 16
  for (let j = 0; j <= 8; j++) { const x = sx + j * 1.6, y = cy + 13 + (j % 2 === 0 ? -2.4 : 2.4) * (0.6 + 0.4 * k); if (j === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y) }
  ctx.strokeStyle = frameTone(c, k)
  ctx.lineWidth = 1.1
  ctx.stroke()
}

// ---------------------------------------------------------------------------------------------------------------
// Tubes: clarinet (odd harmonics, closed at the mouthpiece) and flute (open, with puffs of air)
// ---------------------------------------------------------------------------------------------------------------

function artTube(ctx, c, k, a, lobes, isFlute) {
  const { ax0, ax1, cy, ah, wave, now, calm } = a
  const tx0 = ax0 + 16, tx1 = ax1 - (isFlute ? 18 : 14)
  const tw = tx1 - tx0
  const half = Math.min(11, ah * 0.16)
  // the tube: two walls and its ends
  ctx.strokeStyle = frameTone(c, k)
  ctx.lineWidth = 1.35
  ctx.lineCap = 'round'
  ctx.beginPath()
  ctx.moveTo(tx0, cy - half); ctx.lineTo(tx1, cy - half)
  ctx.moveTo(tx0, cy + half); ctx.lineTo(tx1, cy + half)
  ctx.moveTo(tx0, cy - half - 2); ctx.lineTo(tx0, cy + half + 2)
  ctx.stroke()
  if (isFlute) {
    ellipse(ctx, tx0 + tw * 0.14, cy - half - 1, 3.2, 2.4)
    ctx.fillStyle = frameTone(c, k)
    ctx.fill()
    // air leaving the far end: three small puffs
    if (k > 0.05 && !calm) {
      for (let j = 0; j < 3; j++) {
        const f = ((now * 0.0012 + j / 3) % 1)
        const px = tx1 + 3 + f * 13
        const py = cy + Math.sin(f * 5 + j * 2) * (2.5 + 3 * k)
        ellipse(ctx, px, py, 1.4, 1.4)
        ctx.fillStyle = rgba(lighten(c, 0.2), (1 - f) * 0.65 * k)
        ctx.fill()
      }
    }
  } else {
    // the bell, flaring at the far end
    ctx.beginPath()
    ctx.moveTo(tx1, cy - half); ctx.quadraticCurveTo(tx1 + 7, cy - half, tx1 + 9, cy - half - 5)
    ctx.moveTo(tx1, cy + half); ctx.quadraticCurveTo(tx1 + 7, cy + half, tx1 + 9, cy + half + 5)
    ctx.strokeStyle = frameTone(c, k)
    ctx.lineWidth = 1.35
    ctx.stroke()
  }
  // the standing wave inside: lobes of the bore, breathing with the sample
  const amp = (half - 1.5) * (0.2 + 0.8 * k)
  const n = 40
  ctx.beginPath()
  for (let j = 0; j <= n; j++) {
    const u = j / n
    const env = Math.pow(Math.sin(Math.PI * u), 0.75)
    const s = clamp(wave[(Math.floor(u * 2047)) & 2047] * 3.4, -1.2, 1.2)
    const swing = 0.45 * Math.sin(lobes * Math.PI * u) + 0.55 * s * Math.sin(lobes * Math.PI * u + 0.6)
    const x = tx0 + tw * u, y = cy + swing * env * amp
    if (j === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y)
  }
  ctx.lineCap = 'round'
  ctx.lineJoin = 'round'
  glowStroke(ctx, c, k, 1.5, tone(c, k, 0.2))
}

// ---------------------------------------------------------------------------------------------------------------
// Vibraphone: a bent bar over its resonator tubes
// ---------------------------------------------------------------------------------------------------------------

function artVibes(ctx, c, k, a) {
  const { ax0, ax1, cy, ah, aw, wave, now, calm } = a
  const bx0 = ax0 + 14, bx1 = ax1 - 14, bw = bx1 - bx0
  const barY = cy - ah * 0.1
  const amp = ah * 0.16 * (0.2 + 0.8 * k)
  // resonator tubes under the bar
  ctx.strokeStyle = frameTone(c, k)
  ctx.lineWidth = 1.25
  ctx.lineCap = 'round'
  for (const u of [0.27, 0.73]) {
    const x = bx0 + bw * u
    const pulse = calm ? 0 : Math.sin(now * 0.008 + u * 6) * 1.2 * k
    ctx.beginPath()
    ctx.moveTo(x, barY + 8)
    ctx.lineTo(x, cy + ah * 0.3)
    ctx.stroke()
    ellipse(ctx, x, cy + ah * 0.3, 4 + 2.5 * k + pulse, 2.4)
    ctx.stroke()
  }
  // posts of the bar
  ctx.beginPath()
  ctx.moveTo(bx0 + bw * 0.24, barY + 4); ctx.lineTo(bx0 + bw * 0.24, barY + 9)
  ctx.moveTo(bx0 + bw * 0.76, barY + 4); ctx.lineTo(bx0 + bw * 0.76, barY + 9)
  ctx.lineWidth = 1.2
  ctx.stroke()
  // the bar bends: free ends one way, the middle the other
  const n = 36
  ctx.beginPath()
  for (let j = 0; j <= n; j++) {
    const u = j / n
    const mode = (2 * u - 1) * (2 * u - 1) - 1 / 3
    const s = clamp(wave[(Math.floor(u * 2047) + 300) & 2047] * 2.6, -1.1, 1.1) + 0.25 * Math.sin(u * Math.PI)
    const x = bx0 + bw * u, y = barY + mode * s * amp * 1.8
    if (j === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y)
  }
  ctx.lineCap = 'round'; ctx.lineJoin = 'round'
  glowStroke(ctx, c, k, 3.4, tone(c, k, 0.16))
}

// ---------------------------------------------------------------------------------------------------------------
// Skins: frame drum and taiko, seen at an angle, with ripples
// ---------------------------------------------------------------------------------------------------------------

function artSkin(ctx, c, k, a, big) {
  const { cx, cy, ah, aw, wave, now, calm, m } = a
  const rx = aw * (big ? 0.27 : 0.33), ry = ah * (big ? 0.16 : 0.17)
  const py = cy - 1
  // the drum's body below the skin
  ctx.strokeStyle = frameTone(c, k)
  ctx.lineWidth = 1.4
  ctx.lineCap = 'round'
  if (big) {
    ctx.beginPath()
    ctx.moveTo(cx - rx, py); ctx.lineTo(cx - rx * 0.9, py + ah * 0.3)
    ctx.moveTo(cx + rx, py); ctx.lineTo(cx + rx * 0.9, py + ah * 0.3)
    ctx.moveTo(cx - rx * 0.9, py + ah * 0.3); ctx.quadraticCurveTo(cx, py + ah * 0.3 + ry * 1.15, cx + rx * 0.9, py + ah * 0.3)
    ctx.stroke()
  }
  // the skin
  ellipse(ctx, cx, py, rx, ry)
  ctx.fillStyle = rgba(c, 0.035 + 0.075 * clamp01(k))
  ctx.fill()
  ctx.save()
  if (k > 0.03) { ctx.shadowColor = rgba(c, 0.7 * clamp01(k)); ctx.shadowBlur = 9 * clamp01(k) }
  ellipse(ctx, cx, py, rx, ry)
  ctx.strokeStyle = tone(c, k, 0.12)
  ctx.lineWidth = 1.6
  ctx.stroke()
  ctx.restore()
  // tacks around a frame drum's rim
  if (!big) {
    ctx.fillStyle = frameTone(c, k)
    for (let j = 0; j < 8; j++) {
      const th = (j / 8) * Math.PI * 2 + 0.3
      ellipse(ctx, cx + Math.cos(th) * rx * 1.06, py + Math.sin(th) * ry * 1.08, 1.15, 1.15)
      ctx.fill()
    }
  }
  // ripples from the centre: a steady pair while it sounds, and a ring that runs out to the rim after a hit
  const drive = clamp01(k * 1.3)
  for (let j = 0; j < 2; j++) {
    const phase = calm ? 0.62 : 0.5 + 0.24 * Math.sin(now * 0.0105 + j * 1.9 + a.i)
    const f = clamp01(phase + j * 0.16) * (0.35 + 0.3 * drive)
    ctx.beginPath()
    ctx.ellipse(cx, py + 0.5, rx * f, ry * f, 0, 0, Math.PI * 2)
    ctx.strokeStyle = rgba(lighten(c, 0.2), (0.25 + 0.55 * drive) * (1 - j * 0.35))
    ctx.lineWidth = 1.2
    ctx.stroke()
  }
  if (m.hitAt >= 0) {
    const age = (now - m.hitAt) / 1000
    if (age >= 0 && age < 0.5) {
      const f = 0.22 + 0.78 * (age / 0.5)
      const al = (1 - age / 0.5) * 0.85
      ctx.beginPath()
      ctx.ellipse(cx, py + 0.5, rx * f, ry * f, 0, 0, Math.PI * 2)
      ctx.strokeStyle = rgba(lighten(c, 0.62), al)
      ctx.lineWidth = 1.8
      ctx.stroke()
    }
  }
}

// ---------------------------------------------------------------------------------------------------------------
// Brushes and rain: drops falling to a pane of glass, rings opening where they land
// ---------------------------------------------------------------------------------------------------------------

function artGlass(ctx, c, k, a) {
  const { ax0, ax1, ay0, ay1, aw, wave, now, calm, i } = a
  const gy = ay1 - 5
  const live = k > 0.04
  const ta = live && !calm ? now : 0
  // the pane
  ctx.strokeStyle = frameTone(c, k)
  ctx.lineWidth = 1.1
  ctx.lineCap = 'round'
  ctx.beginPath()
  ctx.moveTo(ax0 + 2, gy + 1); ctx.lineTo(ax1 - 2, gy + 1)
  ctx.stroke()
  // steady rain: small rings opening on the glass, and falling drops
  const drops = 5
  for (let j = 0; j < drops; j++) {
    const dx = ax0 + 10 + ((j * 0.197 + 0.07 + i * 0.03) % 1) * (aw - 20)
    const period = 0.85 + j * 0.11
    const cyc = ((ta * 0.00105) / period + j * 0.37) % 1
    if (cyc < 0.42) {
      // a drop on its way down
      const f = cyc / 0.42
      const y = ay0 + 2 + (gy - ay0 - 4) * f * f
      const wob = clamp(wave[(200 + j * 290 + Math.floor(f * 30) * 7) & 2047] * 2.6, -1, 1)
      const x = dx + wob * 2.2 * k
      ctx.beginPath()
      ctx.moveTo(x, y - 4.5); ctx.lineTo(x, y)
      ctx.strokeStyle = tone(c, k, 0.22)
      ctx.lineWidth = 1.25
      ctx.stroke()
      ellipse(ctx, x, y, 1.5, 1.5)
      ctx.fillStyle = tone(c, k, 0.3)
      ctx.fill()
    } else {
      // the ring where it landed
      const f = (cyc - 0.42) / 0.58
      const rx = 2.5 + 13 * f * (0.55 + 0.45 * k)
      ellipse(ctx, dx, gy + 1, rx, rx * 0.4)
      ctx.strokeStyle = rgba(lighten(c, 0.18), (1 - f) * (0.3 + 0.55 * k))
      ctx.lineWidth = 1.15
      ctx.stroke()
    }
  }
  // a phrase from the analyser: one ring that breathes with the sound
  const rx = 5 + 15 * clamp01(k * 1.1) + (calm ? 0 : Math.sin(now * 0.006) * 1.4 * k)
  ellipse(ctx, a.cx + 4, gy + 1, rx, rx * 0.4)
  ctx.strokeStyle = rgba(lighten(c, 0.2), 0.2 + 0.6 * clamp01(k))
  ctx.lineWidth = 1.3
  ctx.stroke()
}

// ---------------------------------------------------------------------------------------------------------------
// Waterphone: rods over a pan of water that tilts with the sound
// ---------------------------------------------------------------------------------------------------------------

function artWater(ctx, c, k, a) {
  const { ax0, ax1, ay0, ay1, aw, wave, now, calm } = a
  const x0 = ax0 + 4, x1 = ax1 - 4, w = x1 - x0
  const wy = ay1 - 9
  const tilt = clamp(wave[40] * 3.2 + wave[90] * 2.2, -1.3, 1.3) * 0.11 * (0.25 + 0.75 * clamp01(k * 1.4))
  const bob = calm ? 0 : Math.sin(now * 0.0016) * 1.1 * (0.3 + 0.7 * k)
  const waveAt = (u) => wy + (u - 0.5) * w * Math.sin(tilt) + bob + (calm ? 0 : Math.sin(u * 9 + now * 0.0022) * 1.2 * (0.35 + 0.65 * k))
  // water: the surface line and a faint body below it
  ctx.beginPath()
  const n = 30
  for (let j = 0; j <= n; j++) { const u = j / n, x = x0 + w * u, y = waveAt(u); if (j === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y) }
  ctx.lineTo(x1, ay1 + 3); ctx.lineTo(x0, ay1 + 3); ctx.closePath()
  ctx.fillStyle = rgba(c, 0.05 + 0.1 * clamp01(k))
  ctx.fill()
  ctx.beginPath()
  for (let j = 0; j <= n; j++) { const u = j / n, x = x0 + w * u, y = waveAt(u); if (j === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y) }
  ctx.lineCap = 'round'; ctx.lineJoin = 'round'
  glowStroke(ctx, c, k, 1.5, tone(c, k, 0.18))
  // rods of different lengths rising from the pan
  const rods = [0.2, 0.34, 0.47, 0.6, 0.72, 0.84]
  for (let j = 0; j < rods.length; j++) {
    const u = rods[j]
    const x = x0 + w * u
    const top = ay0 + 3 + (j % 2) * (a.ah * 0.17) + (j === 2 || j === 4 ? a.ah * 0.08 : 0)
    const sway = clamp(wave[((j * 271 + 130) & 2047)] * 3, -1.3, 1.3) * 3.4 * (0.25 + 0.75 * clamp01(k * 1.4)) + (calm ? 0 : Math.sin(now * 0.0013 + j * 1.7) * 0.8 * k)
    ctx.beginPath()
    ctx.moveTo(x, waveAt(u) + 1)
    ctx.quadraticCurveTo(x, (waveAt(u) + top) / 2, x + sway, top)
    ctx.lineWidth = 1.3
    ctx.lineCap = 'round'
    ctx.strokeStyle = tone(c, k, 0.1)
    ctx.stroke()
    ellipse(ctx, x + sway, top, 2.1, 2.1)
    ctx.fillStyle = tone(c, k, 0.24)
    ctx.fill()
  }
}

/** Draws what moves in instrument `i` inside the box [ax0, ay0]-[ax1, ay1]. `a` carries the frame's numbers. */
export function drawArt(ctx, i, a) {
  const ctx2 = ctx
  switch (i) {
    case 0: artPiano(ctx2, a.c, a.k, a); break
    case 1: artStrings(ctx2, a.c, a.k, a); break
    case 2: artTube(ctx2, a.c, a.k, a, 3, false); break
    case 3: artTube(ctx2, a.c, a.k, a, 2, true); break
    case 4: artVibes(ctx2, a.c, a.k, a); break
    case 5: artHarp(ctx2, a.c, a.k, a); break
    case 6: artBass(ctx2, a.c, a.k, a); break
    case 7: artGuitar(ctx2, a.c, a.k, a); break
    case 8: artGlass(ctx2, a.c, a.k, a); break
    case 9: artSkin(ctx2, a.c, a.k, a, false); break
    case 10: artSkin(ctx2, a.c, a.k, a, true); break
    case 11: artWater(ctx2, a.c, a.k, a); break
    // Later instruments of the table share the drawings of their families until one of their own is drawn.
    case 12: artGuitar(ctx2, a.c, a.k, a); break          // lute
    case 13: artTube(ctx2, a.c, a.k, a, 2, true); break   // recorder
    case 14: artHarp(ctx2, a.c, a.k, a); break            // dulcimer
    case 15: artStrings(ctx2, a.c, a.k, a); break         // hurdy-gurdy
    case 16: artTube(ctx2, a.c, a.k, a, 3, false); break  // shawm
    case 17: artVibes(ctx2, a.c, a.k, a); break           // bells
    case 18: artStrings(ctx2, a.c, a.k, a); break         // choir
    case 19: artTube(ctx2, a.c, a.k, a, 3, false); break  // horns
    case 20: artStrings(ctx2, a.c, a.k, a); break          // cello
    case 21: artVibes(ctx2, a.c, a.k, a); break            // great bell
    case 22: artTube(ctx2, a.c, a.k, a, 3, false); break   // growl
    default: artWater(ctx2, a.c, a.k, a); break
  }
}
