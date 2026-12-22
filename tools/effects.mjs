// Foleys for the Marlow. Run from the project root with node tools/effects.mjs.
// Each clue pair uses the exact same performance, heard through two different spaces.
import { spawnSync } from 'node:child_process'
const rate = 44100
const tau = Math.PI * 2
let seed = 4419
function noise() {
  seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0
  return seed / 2147483648 - 1
}
const random = () => (1 + noise()) / 2
const samples = (t) => Math.round(t * rate)
const buffer = (sec) => new Float32Array(samples(sec))
const hz = (n) => 440 * 2 ** ((n - 69) / 12)
const rise = (x) => 1 - Math.exp(-Math.max(0, x))
const window = (t, d, a = 0.01, r = 0.015) => rise(t / a) * rise((d - t) / r)
function draw(out, start, duration, fn) {
  const at = samples(start)
  const n = Math.min(samples(duration), out.length - at)
  for (let i = 0; i < n; i++) out[at + i] += fn(i / rate, i)
}
function mix(out, source, gain = 1, delay = 0) {
  const at = samples(delay)
  for (let i = at; i < out.length; i++) out[i] += gain * source[i - at]
}
function low(cut) {
  const k = 1 - Math.exp((-tau * cut) / rate)
  let prev = 0
  return (x) => (prev += k * (x - prev))
}
function band(f, q = 0.9) {
  const w = (tau * f) / rate
  const a = Math.sin(w) / (2 * q)
  const b = a / (1 + a),
    c = (2 * Math.cos(w)) / (1 + a),
    d = (a - 1) / (a + 1)
  let x1 = 0,
    x2 = 0,
    y1 = 0,
    y2 = 0
  return (x) => {
    const y = b * (x - x2) + c * y1 + d * y2
    x2 = x1
    x1 = x
    y2 = y1
    y1 = y
    return y
  }
}
function ring(out, start, f, gain, decay, attack = 0.0007) {
  draw(out, start, decay * 7, (t) => gain * rise(t / attack) * Math.exp(-t / decay) * Math.sin(tau * f * t))
}
function hiss(out, start, d, f, gain, decay = d, attack = 0.001, q = 0.9) {
  const filter = band(f, q)
  draw(out, start, d, (t) => gain * window(t, d, attack) * Math.exp(-t / decay) * filter(noise()))
}
// Early reflections plus four damped delay lines. Stronger, slower and darker in the theater.
function room(dry, wet, size = 1, feedback = 0.42) {
  const out = dry.slice()
  for (const [dt, g] of [
    [0.011, 0.34],
    [0.019, -0.17],
    [0.031, 0.24],
  ])
    mix(out, dry, wet * g, dt * size)
  for (const seconds of [0.0371, 0.0418, 0.0493, 0.0579]) {
    const echo = new Float32Array(dry.length)
    const n = samples(seconds * size),
      blur = low(4100)
    for (let i = n; i < dry.length; i++) echo[i] = blur(dry[i - n] + feedback * echo[i - n])
    mix(out, echo, wet * 0.23)
  }
  return out
}

function write(id, source, peakDb, drive = 1.2) {
  let peak = 0
  for (const v of source) peak = Math.max(peak, Math.abs(v))
  if (!(peak > 0)) throw Error('Invalid track ' + id)
  const signal = source.map((v, i) => {
    const fade = window(i / rate, source.length / rate, 0.001, Math.min(0.014, source.length / rate / 12))
    return ((fade * Math.tanh((v * drive) / peak)) / Math.tanh(drive)) * 10 ** (peakDb / 20)
  })
  const result = spawnSync(
    'ffmpeg',
    [
      '-hide_banner',
      '-loglevel',
      'error',
      '-y',
      '-f',
      'f32le',
      '-ar',
      String(rate),
      '-ac',
      '1',
      '-i',
      'pipe:0',
      '-b:a',
      '128k',
      'assets/' + id + '.mp3',
    ],
    { input: Buffer.from(signal.buffer) },
  )
  if (result.status !== 0) throw Error(String(result.stderr || result.error))
}

function wood(out, start, f, gain) {
  for (const [ratio, amp, life] of [
    [1, 1, 0.019],
    [1.57, 0.42, 0.014],
    [3.79, 0.25, 0.008],
    [6.16, 0.12, 0.006],
  ]) {
    ring(out, start, f * ratio, gain * amp, life)
  }
  hiss(out, start, 0.025, 1270, gain, 0.003)
}
function projector(out, d) {
  ring(out, 0.04, 72, 0.1, d, 0.06)
  ring(out, 0.01, 144, 0.064, d, 0.06)
  hiss(out, 0, d, 480, 0.42, d, 0.018)
  for (let i = 0; i < 24 * d; i++) {
    const at = 0.002 + i / 24 + 0.00035 * noise()
    const gain = 0.29 + noise() * 0.055 + (i % 4 === 0 ? 0.1 : 0)
    hiss(out, at, 0.021, 2700, gain, 0.005)
    ring(out, at, 383, gain * 0.21, 0.007)
    hiss(out, at + 0.012, 0.012, 1000, gain, 0.003)
  }
}
function interfaceCues() {
  const tap = buffer(0.13)
  wood(tap, 0.005, 695, 0.6)
  write('tap', tap, -24)
  const pin = buffer(0.36)
  wood(pin, 0.006, 908, 0.42)
  wood(pin, 0.061, 337, 0.92)
  ring(pin, 0.065, 1370, 0.14, 0.04)
  write('pin', room(pin, 0.24, 0.45), -17)
  const swipe = buffer(0.24)
  hiss(swipe, 0.003, 0.206, 1100, 0.86, 0.055, 0.08)
  wood(swipe, 0.102, 486, 0.08)
  write('switch', swipe, -24)
  const miss = buffer(0.46)
  wood(miss, 0.004, 307, 0.68)
  wood(miss, 0.106, 202, 0.47)
  ring(miss, 0.026, 140, 0.45, 0.125, 0.016)
  write('miss', miss, -19)
  const cue = buffer(0.87)
  for (const [t, n] of [
    [0.005, 81],
    [0.105, 77],
    [0.184, 76],
  ]) {
    ring(cue, t, hz(n), 0.45, 0.145, 0.004)
    ring(cue, t, hz(n - 12), 0.27, 0.12, 0.002)
    ring(cue, t, hz(n) * 3.02, 0.095, 0.055)
  }
  write('message', room(cue, 0.33), -20)
  const success = buffer(2.8)
  // Turn the incoming call's falling phrase around, over a muted D minor chord.
  wood(success, 0.01, 274, 0.83)
  for (const [t, n, a] of [
    [0.008, 38, 0.62],
    [0.039, 45, 0.32],
    [0.08, 53, 0.25],
    [0.03, 64, 0.29],
    [0.16, 65, 0.25],
    [0.32, 69, 0.48],
  ]) {
    const f = hz(n)
    ring(success, t, f, a, 0.54, 0.009)
    ring(success, t, f * 1.004, a * 0.55, 0.7, 0.03)
    ring(success, t, f * 2.001, a * 0.48, 0.34)
    ring(success, t, f * 3.009, a * 0.22, 0.13)
    ring(success, t + 0.23, f * 4, a * 0.072, 0.65, 0.1)
  }
  hiss(success, 0.11, 0.69, 3700, 0.32, 0.24, 0.18)
  write('solve', room(success, 0.86, 1.23, 0.69), -14.5)
  const mech = buffer(1.38)
  projector(mech, 1.08)
  wood(mech, 0.018, 236, 0.53)
  wood(mech, 1.098, 307, 0.44)
  write('projector', room(mech, 0.33), -19)
}

// Voice-like sound synthesis with a continuous pitch sweep through moving resonances.
// The cat opens its mouth on the rising part of each call, then closes it into a hum.
function mew(out, start, d, pitch) {
  let phase = 0
  const air = band(2400, 1.7)
  const bell = (x, center, width) => Math.exp(-(((x - center) / width) ** 2))
  draw(out, start, d, (t) => {
    const u = t / d
    const open = bell(u, 0.43, 0.25)
    const f =
      pitch *
      (0.45 + 0.63 * rise(u / 0.12) - 0.61 * u ** 2.35 + 0.021 * Math.sin(tau * 7 * t) + 0.018 * noise())
    phase += (tau * f) / rate
    let voice = 0
    for (let h = 1; h <= 10; h++) {
      const freq = f * h
      const shape =
        0.45 * bell(freq, 480 + 480 * open, 340) +
        0.3 * bell(freq, 1260 + 1190 * open, 490) +
        0.13 * bell(freq, 3420, 760)
      voice += (shape + 0.35 / h) * Math.sin(h * phase + 0.08 * h * h)
    }
    return 0.53 * window(t, d, 0.039, 0.068) * (0.78 + 0.22 * open) * (voice + 0.33 * air(noise()))
  })
}
function kitchen() {
  const dry = buffer(4.8)
  // Two ends of a steel spoon strike the tile alternately as it settles.
  for (const [i, t] of [
    0.286, 0.322, 0.498, 0.53, 0.646, 0.717, 0.756, 0.803, 0.834, 0.861, 0.881,
  ].entries()) {
    const gain = 0.92 * Math.exp(-i * 0.19)
    wood(dry, t, 521, gain * 0.52)
    for (const [f, a, life] of [
      [946, 0.41, 0.058],
      [1671, 0.38, 0.077],
      [3118, 0.31, 0.076],
      [4064, 0.21, 0.06],
      [6293, 0.13, 0.024],
    ]) {
      ring(dry, t, f + noise() * 3, gain * a * (i % 2 === 0 ? 1 : 0.53), life)
    }
    hiss(dry, t, 0.025, 5730, gain * 1.66, 0.008)
  }
  hiss(dry, 0.345, 0.58, 3780, 0.61, 0.25, 0.05)
  mew(dry, 1.16, 0.77, 633)
  mew(dry, 2.155, 0.553, 750)
  // A two-part breath catching through the nose, no recorded voice.
  const throat = band(586, 2.1),
    nose = band(1190, 1.8),
    air = band(2830, 0.75)
  draw(dry, 3.16, 0.42, (t) => {
    const n = noise()
    const flutter = 0.74 + 0.19 * Math.sin(tau * (59 * t - 63 * t * t)) + 0.07 * noise()
    const puff = Math.exp(-t / 0.123) + 0.37 * rise((t - 0.175) / 0.017) * Math.exp(-(t - 0.175) / 0.047)
    return 3.4 * window(t, 0.42, 0.024) * puff * flutter * (throat(n) + 0.52 * nose(n) + 0.32 * air(n))
  })
  const take = room(dry, 0.42, 0.47)
  hiss(take, 0, 4.8, 903, 0.052, 40)
  write('take', take, -11, 1.8)
  const cabinet = band(1100, 0.49),
    cone = low(3520)
  const replay = take.map((v) => Math.tanh(cone(0.75 * v + 0.83 * cabinet(v)) * 1.26))
  const hall = room(replay, 1.38, 1.87, 0.74)
  hiss(hall, 0, 4.8, 370, 0.24, 7)
  // Scattered handclaps as the room begins to stand.
  for (let i = 0; i < 34; i++) {
    const t = 4 + random() * 0.76
    hiss(hall, t, 0.094, 850 + random() * 2000, 0.22 + random() * 0.28, 0.013)
  }
  write('ovation', hall, -12, 1.65)
}

function alley() {
  const glass = buffer(5.6)
  // Hollow thump, sharp crack, then progressively smaller pieces of safety glass.
  for (const f of [93, 147, 222, 341]) ring(glass, 1.026, f, 0.28, 0.077)
  hiss(glass, 1.064, 0.553, 4910, 1.14, 0.115)
  hiss(glass, 1.048, 0.36, 1450, 1.85, 0.042)
  for (let i = 0; i < 177; i++) {
    const t = 1.065 + 0.83 * random() ** 2
    const f = 1250 + random() * 5000
    const a = (0.055 + 0.12 * random()) * Math.exp(-(t - 1.065) * 2.33)
    ring(glass, t, f, a, 0.019 + random() * 0.071)
    ring(glass, t, f * 1.846, a * 0.43, 0.034)
  }
  const horn = buffer(5.6)
  for (const [start, n, d] of [
    [1.98, 67, 0.32],
    [2.361, 67, 0.109],
    [2.502, 69, 0.44],
    [3.019, 67, 0.448],
    [3.536, 72, 0.98],
  ]) {
    const f = hz(n)
    draw(horn, start, d, (t) => {
      const phase = tau * f * (t - 0.00076 * rise(t / 0.014)) + 0.055 * Math.sin(tau * 6 * t)
      const reed =
        Math.sin(phase) +
        0.59 * Math.sin(phase * 2) +
        0.42 * Math.sin(phase * 3) +
        0.26 * Math.sin(phase * 4) +
        0.083 * Math.sin(phase * 7)
      return (
        0.36 *
        window(t, d, 0.012, 0.011) *
        (0.7 + 0.3 * Math.exp(-9 * t)) *
        (reed + 0.4 * Math.sin(phase * 1.011))
      )
    })
  }
  const cab = glass.slice()
  mix(cab, horn, 0.96)
  hiss(cab, 0, 5.6, 880, 0.13, 14)
  write('van', room(cab, 0.45, 0.28), -11, 2.3)
  const booth = buffer(5.6)
  projector(booth, 5.6)
  hiss(booth, 0, 5.6, 4690, 0.126, 18)
  for (let i = 0; i < 530; i++) hiss(booth, 5.58 * random(), 0.02, 1600 + random() * 4300, 0.19, 0.003)
  // Canvas tears above the vehicle before the impact reaches the alley.
  for (let i = 0; i < 37; i++)
    hiss(booth, 0.59 + i * 0.012, 0.04, 730 + random() * 1020, 0.35 + random() * 0.69, 0.009)
  const outside = glass.slice()
  mix(outside, horn, 0.735)
  const wall = low(2360)
  mix(booth, room(outside.map(wall), 1.16, 1.55, 0.52), 0.91, 0.023)
  write('rain', booth, -13.7, 1.48)
}
interfaceCues()
kitchen()
alley()
