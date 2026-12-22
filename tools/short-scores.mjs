// Original seamless cues for Paloma Motor Inn and Pineglass AM.
// Run from the project root with Node and ffmpeg. All tails wrap the bar line.
import { spawnSync } from 'node:child_process'
const rate = 32000
const length = 64 * rate
const track = new Float32Array(length)
const tau = Math.PI * 2
const { sin, exp } = Math
let seed = 1978
function noise() {
  seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0
  return seed / 2147483648 - 1
}
function voice(start, key, seconds, gain, kind = 'tine') {
  const freq = 440 * 2 ** ((key - 69) / 12)
  const offset = Math.round(rate * start)
  const phase = noise() * 3
  const swell = kind === 'bow' || kind === 'carrier'
  for (let i = 0; i < seconds * rate; i++) {
    const t = i / rate
    const angle = tau * freq * t + 0.08 * sin(t * 3.1 + phase)
    const env = swell
      ? sin((Math.PI * t) / seconds) ** 2
      : (1 - exp(-120 * t)) * exp((-5.4 * t) / seconds) * (1 - t / seconds)
    let wave
    if (kind === 'carrier') {
      wave = sin(angle + 0.45 * sin(t * 0.87)) + 0.33 * sin(2.007 * angle + phase) + 0.16 * sin(4.02 * angle)
    } else if (kind === 'bow') {
      wave = sin(angle) + 0.4 * sin(angle * 1.005) + 0.24 * sin(angle * 2.001) + 0.14 * sin(3.01 * angle)
    } else if (kind === 'tine') {
      wave =
        sin(angle + 0.94 * exp(-4 * t) * sin(2.006 * angle)) +
        0.28 * sin(angle * 0.998) +
        0.08 * sin(6.72 * angle) * exp(-16 * t)
    } else {
      wave =
        sin(angle) + 0.55 * sin(angle * 2.001) * exp(-2.4 * t) + 0.18 * sin(angle * 3.002) * exp(-3.1 * t)
    }
    track[(offset + i) % length] += gain * wave * env
  }
}
function space(amount) {
  const dry = track.slice()
  for (const [delay, level] of [
    [0.073, 0.33],
    [0.173, 0.18],
    [0.559, 0.2],
    [1.095, 0.12],
    [1.72, 0.06],
  ]) {
    const offset = Math.round(delay * rate)
    for (let j = 0; j < length; j++) track[(j + offset) % length] += amount * level * dry[j]
  }
}
function print(name, gain) {
  const result = spawnSync(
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
      '-af',
      'volume=' + gain + 'dB',
      '-b:a',
      '96k',
      'assets/' + name + '.mp3',
    ],
    { input: Buffer.from(track.buffer) },
  )
  if (result.status !== 0) throw Error(result.stderr?.toString())
  track.fill(0)
}

// Tide coming in beneath a slow progression. A short four-note phrase gets
// an answer on the second pass, just before the tonic returns.
const harmony = [
  [41, 48, 57, 60, 64],
  [40, 48, 55, 60, 62],
  [38, 45, 53, 60, 64],
  [36, 43, 52, 57, 60],
  [34, 41, 50, 57, 60],
  [33, 40, 52, 55, 61],
  [38, 45, 53, 57, 64],
  [36, 43, 50, 53, 58],
]
for (let bar = 0; bar < 16; bar++) {
  const t = 4 * bar
  const [bass, fifth, ...chord] = harmony[bar % 8]
  voice(t, bass, 4.6, 0.079, 'string')
  voice(t + 2.43, fifth, 2.9, 0.046, 'string')
  chord.forEach((k, i) => {
    voice(t + 0.42 + i * 0.034, k, 3.85, 0.036 - i * 0.004)
    if (bar % 4 !== 3) voice(t + 2.95 + (2 - i) * 0.028, k, 2.48, 0.021)
  })
  if (bar % 2 === 0) voice(t + 59, fifth + 12, 11, 0.017, 'bow')
}
for (const [t, n] of [
  [0.1, 72],
  [1.5, 69],
  [3, 67],
  [4.47, 64],
  [9, 65],
  [10.43, 69],
  [12, 67],
  [18, 65],
  [19.45, 69],
  [21, 73],
  [23, 72],
  [25, 69],
  [32, 72],
  [33.5, 69],
  [35, 67],
  [36.5, 76],
  [38, 74],
  [40, 72],
  [41.45, 69],
  [43, 65],
  [48, 65],
  [49, 69],
  [51, 72],
  [52.45, 73],
  [53, 76],
  [56, 74],
  [58, 69],
  [60, 67],
  [62.45, 64],
]) {
  voice(t, n, 5, 0.051, 'string')
  voice(t + 0.024, n, 4, 0.029)
}
space(0.74)
let sea = 0,
  mist = 0
for (let j = 0; j < length; j++) {
  const t = j / rate
  sea = 0.986 * sea + 0.014 * noise()
  mist = 0.87 * mist + 0.13 * noise()
  const tide = 0.24 + 0.76 * (0.5 + 0.5 * sin((tau * t) / 8 + sin((tau * t) / 32))) ** 2
  track[j] += tide * (sea * 0.15 + mist * 0.023)
}
print('postmark', 5)

// A detuned transmission. Fall away from the expected pitch before the
// return of the carrier. No rhythmic taps that could be mistaken for clues.
for (const [t, key] of [
  [0, 35],
  [16, 36],
  [32, 30],
  [48, 35],
]) {
  voice(t + 48, key, 32, 0.073, 'bow')
  voice(t + 52, key + 12, 22, 0.032, 'carrier')
  voice(t + 61, key + 19, 18, 0.024, 'bow')
}
for (const [t, key] of [
  [0, 71],
  [2.6, 66],
  [8, 60],
  [21, 71],
  [26, 72],
  [33, 66],
  [37.25, 59],
  [48, 71],
  [50.6, 66],
  [56, 60],
  [61, 59],
]) {
  voice(t, key, 10, 0.03)
  voice(t + 59, key + 0.12, 9, 0.011, 'carrier')
  voice(t + 0.48, key - 12, 14, 0.028, 'bow')
}
let low = 0,
  band = 0
for (let j = 0; j < length; j++) {
  const t = j / rate
  low = 0.991 * low + 0.009 * noise()
  band = 0.58 * band + 0.42 * noise()
  const dial = 0.5 + 0.5 * sin((tau * t) / 16 + 1.28 * sin((tau * t) / 8))
  track[j] +=
    0.143 * low +
    0.003 * band +
    0.016 * dial ** 7 * band +
    0.006 * sin(tau * 114 * t + 2 * sin((tau * t) / 8))
}
space(1.45)
print('carrier', 1.5)
