// Original mono foley for the short cases. Run from the project root, then
// run node tools/waveforms.mjs. Spoken lines stay in the written transcripts.
import { execFileSync } from 'node:child_process'

const rate = 44100
const tau = 2 * Math.PI
const sine = (cycles) => Math.sin(tau * cycles)
const samples = (seconds) => Math.round(rate * seconds)
const track = (seconds) => new Float32Array(samples(seconds))
let seed = 11706
function noise() {
  seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0
  return seed / 2147483648 - 1
}

function layer(out, start, duration, source, attack = 0.001, release = 0.012) {
  const offset = samples(start)
  const n = Math.min(samples(duration), out.length - offset)
  for (let i = 0; i < n; i++) {
    const envelope = Math.min(1, i / samples(attack), (n - i) / samples(release))
    out[offset + i] += envelope * source(i / rate)
  }
}

// Narrow resonant noise for rubbing surfaces, airflow, breath and line hiss.
function resonator(hz, width) {
  const r = Math.exp((-Math.PI * width) / rate)
  const a = 2 * r * Math.cos((tau * hz) / rate)
  const gain = Math.sqrt(6 * (1 - r * r)) * Math.sin((tau * hz) / rate)
  let last = 0,
    older = 0
  return () => {
    const y = gain * noise() + a * last - r * r * older
    older = last
    last = y
    return y
  }
}

function strike(out, start, gain, modes) {
  for (const [hz, balance, decay] of modes) {
    layer(out, start, 7 * decay, (t) => gain * balance * Math.exp(-t / decay) * sine(hz * t), 0.0004)
  }
  layer(out, start, 0.022, (t) => 0.74 * gain * noise() * Math.exp(-t / 0.004), 0.0001)
}

function save(name, dry, roomSize, peakDb = -10) {
  const mix = dry.slice()
  for (const [ms, level] of [
    [9, 0.28],
    [17, -0.17],
    [28, 0.23],
    [41, 0.15],
    [60, -0.09],
  ]) {
    const delay = samples((ms * roomSize) / 1000)
    let reflected = 0
    for (let i = delay; i < dry.length; i++) {
      reflected += 0.48 * (dry[i - delay] - reflected)
      mix[i] += level * reflected
    }
  }
  const peak = mix.reduce((high, v) => Math.max(high, Math.abs(v)), 0)
  if (!Number.isFinite(peak) || peak < 0.01) throw Error('Bad render ' + name)
  const headroom = 10 ** (peakDb / 20) / Math.tanh(1.7)
  const pcm = mix.map((v) => headroom * Math.tanh((1.7 * v) / peak))
  execFileSync(
    'ffmpeg',
    [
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
      'assets/' + name + '.mp3',
    ],
    { input: Buffer.from(pcm.buffer) },
  )
}

const relay = [
  [418, 0.51, 0.005],
  [1224, 0.37, 0.006],
  [3168, 0.26, 0.003],
]
function receiver(out) {
  const hiss = resonator(2150, 1650)
  layer(
    out,
    0,
    out.length / rate,
    (t) => 0.013 * hiss() + 0.016 * sine(120 * t) + 0.006 * sine(240 * t),
    0.02,
    0.14,
  )
}

// Keep the vocal folds in continuous motion across notes. Pitch slides,
// breath and the balance of the nasal resonances change with each singer.
function hum(out, start, notes, high) {
  const duration = notes.reduce((d, note) => d + note[1], 0)
  const breath = resonator(high ? 1740 : 1220, 580)
  const jitter = resonator(8, 6)
  let phase = 0,
    elapsed = 0,
    index = 0
  let pitch = notes[0][0] * 0.93
  layer(
    out,
    start,
    duration,
    (t) => {
      if (t >= elapsed + notes[index][1] && index < notes.length - 1) {
        elapsed += notes[index++][1]
      }
      const [hz, length] = notes[index]
      pitch += (hz - pitch) * (high ? 0.00072 : 0.001)
      const swell = 0.78 + 0.22 * sine((0.5 * (t - elapsed)) / length)
      const vibrato = (high ? 0.012 : 0.006) * sine((high ? 5.8 : 4.7) * t)
      phase += (pitch / rate) * (1 + vibrato + 0.003 * jitter() + 0.007 * noise())
      const low = sine(phase) + 0.36 * sine(2 * phase) + 0.26 * sine(3 * phase) + 0.17 * sine(5 * phase)
      const airy = sine(phase) + 0.13 * sine(2 * phase) + 0.31 * sine(4 * phase) + 0.07 * sine(7 * phase)
      return 0.22 * swell * (high ? airy : low) + (high ? 0.017 : 0.008) * breath()
    },
    high ? 0.074 : 0.046,
    high ? 0.16 : 0.006,
  )
}

function monitor() {
  const out = track(6)
  receiver(out)
  hum(
    out,
    0.055,
    [
      [220, 0.44],
      [247, 0.24],
      [261.63, 0.46],
      [247, 0.38],
    ],
    false,
  )
  strike(out, 1.576, 0.59, relay)
  strike(out, 1.614, 0.29, relay)
  hum(
    out,
    1.67,
    [
      [392, 0.51],
      [349.23, 0.32],
      [329.63, 0.45],
    ],
    true,
  )
  // A wedding band contacts a hard plastic telephone shell. A sustained
  // drag along the grille separates the two pairs of taps.
  const shell = [
    [510, 0.73, 0.009],
    [867, 0.5, 0.012],
    [1729, 0.36, 0.016],
    [3810, 0.19, 0.023],
  ]
  for (const t of [3.03, 3.23, 4.66, 4.88]) strike(out, t, 0.65 + 0.06 * noise(), shell)
  const rasp = resonator(2440, 930),
    rub = resonator(735, 195)
  layer(
    out,
    3.55,
    0.82,
    (t) => {
      const ridges = 0.68 + 0.32 * sine(22 * t + 16 * t * t)
      return ridges * (0.086 * rasp() + 0.102 * rub() + 0.086 * sine(2050 * t - 344 * t * t))
    },
    0.07,
    0.12,
  )
  const inhale = resonator(1340, 500)
  layer(out, 5.04, 0.27, (t) => 0.054 * inhale() * sine(t / 0.54))
  hum(
    out,
    5.31,
    [
      [329.63, 0.4],
      [370, 0.23],
    ],
    true,
  )
  save('signal-monitor', out, 0.46)
}

function cableTest() {
  const out = track(3.9)
  receiver(out)
  for (const [i, hz] of [518, 653, 776].entries()) {
    const start = 0.29 + i * 1.17
    strike(out, start - 0.064, 0.29, relay)
    layer(
      out,
      start,
      0.48,
      (t) => {
        const phase = hz * t + 0.015 * sine(13 * t)
        return 0.27 * sine(phase) + 0.034 * sine(phase * 2) + 0.017 * sine(phase * 3)
      },
      0.017,
      0.035,
    )
    strike(out, start + 0.483, 0.22, relay)
  }
  save('signal-test', out, 0.52, -15)
}

function glass() {
  const out = track(3.2)
  const air = resonator(470, 360)
  layer(out, 0, 3.2, () => 0.01 * air(), 0.2, 0.22)
  // A slightly uneven rim splits its main resonance into two near pitches.
  const rim = [
    [1136, 0.43, 0.56],
    [1140, 0.37, 0.41],
    [2473, 0.38, 0.32],
    [3793, 0.24, 0.22],
    [5171, 0.21, 0.085],
  ]
  strike(out, 0.45, 0.65, rim)
  strike(out, 0.51, 0.15, rim)
  strike(out, 0.87, 0.82, rim)
  save('tide-speech', out, 1.24, -9)
}

function postcard() {
  const out = track(5.4)
  const wind = resonator(350, 241),
    fan = resonator(675, 360)
  layer(
    out,
    0,
    2.17,
    (t) => {
      const flutter = 0.84 + 0.16 * sine(22 * t)
      return 0.15 * sine(120 * t) + 0.075 * sine(240 * t) + flutter * (0.06 * wind() + 0.025 * fan())
    },
    0.15,
    0.055,
  )
  const palms = resonator(1130, 920)
  layer(out, 0.57, 0.16, (t) => 0.33 * palms() * Math.exp(-t / 0.024), 0.0005)
  strike(out, 2.14, 0.42, relay)
  layer(out, 2.14, 0.41, (t) => 0.12 * sine(242 * t - 175 * t * t) * Math.exp(-7 * t), 0.012)
  const floor = resonator(380, 85),
    grit = resonator(1630, 1080)
  const wood = [
    [109, 0.49, 0.039],
    [228, 0.27, 0.028],
    [583, 0.16, 0.011],
  ]
  strike(out, 2.95, 0.26, wood)
  layer(
    out,
    3.02,
    0.78,
    (t) => {
      const stutter = 0.63 + 0.29 * sine(36 * t - 15 * t * t) + 0.08 * noise()
      const squeal = 164 * t + 95 * t * t + 0.18 * sine(13 * t)
      return stutter * (0.145 * floor() + 0.077 * grit() + 0.16 * sine(squeal) + 0.09 * sine(3 * squeal))
    },
    0.04,
    0.11,
  )
  strike(out, 3.82, 0.4, wood)
  strike(out, 4.49, 0.46, relay)
  strike(out, 4.533, 0.79, wood)
  const panel = resonator(129, 74),
    frame = resonator(437, 210)
  layer(out, 4.52, 0.39, (t) => (0.35 * panel() + 0.19 * frame()) * Math.exp(-t / 0.065), 0.012)
  strike(out, 4.624, 0.2, relay)
  save('tide-film', out, 0.92)
}

monitor()
cableTest()
glass()
postcard()
