// A 64-second original loop for the Marlow. Run with Node and ffmpeg.
import { spawnSync } from 'node:child_process'
const hz = 32000,
  len = hz * 64,
  track = new Float32Array(len)
const tau = 2 * Math.PI
let seed = 1954
function noise() {
  seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0
  return seed / 2147483648 - 1
}
function tone(start, note, amp, life, pad = false) {
  const f = 440 * 2 ** ((note - 69) / 12)
  const offset = Math.round(hz * start)
  const phase = noise() * 3
  for (let j = 0; j < life * hz; j++) {
    const t = j / hz,
      a = tau * f * t + 0.08 * Math.sin(t * 2.7 + phase)
    const env = pad
      ? Math.sin((Math.PI * t) / life) ** 2
      : (1 - Math.exp(-80 * t)) * Math.exp((-5 * t) / life) * (1 - t / life)
    const timbre = pad
      ? Math.sin(a) + 0.45 * Math.sin(a * 1.004) + 0.12 * Math.sin(a * 2)
      : Math.sin(a) +
        0.35 * Math.sin(a * 2.002) * Math.exp(-1.8 * t) +
        0.11 * Math.sin(a * 3.013) * Math.exp(-3 * t) +
        0.22 * Math.sin(a * 1.001)
    track[(j + offset) % len] += amp * env * timbre
  }
}
for (const [idx, chord] of [
  [38, 45, 53, 64],
  [34, 41, 50, 57],
  [31, 43, 53, 58],
  [33, 45, 52, 58],
].entries()) {
  chord.forEach((n, i) => tone(idx * 16 + 53 + i * 0.73, n, 0.066 - i * 0.012, 26, true))
}
for (const [t, n] of [
  [0, 69],
  [1.25, 65],
  [3, 64],
  [7, 62],
  [14, 57],
  [17, 69],
  [18.25, 65],
  [20, 64],
  [24, 60],
  [29, 53],
  [31, 57],
  [34, 62],
  [35, 69],
  [40, 70],
  [41, 69],
  [45, 65],
  [47, 64],
  [49, 61],
  [55, 57],
  [58, 64],
]) {
  tone(t, n, 0.086, 9)
  tone(t + 0.017, n - 12, 0.021, 8)
  tone(t + 1.1, n, 0.014, 9)
  tone(t + 2.3, n, 0.007, 10)
}
let slow = 0,
  air = 0
for (let j = 0; j < len; j++) {
  const t = j / hz
  air = 0.71 * air + 0.29 * noise()
  slow = 0.993 * slow + 0.007 * noise()
  const reel = Math.exp(-50 * (t % 0.125)) * noise()
  track[j] += (0.017 + 0.009 * Math.sin((tau * t) / 16)) * air + 0.11 * slow + 0.008 * reel
}
const res = spawnSync(
  'ffmpeg',
  [
    '-hide_banner',
    '-loglevel',
    'error',
    '-y',
    '-f',
    'f32le',
    '-ar',
    String(hz),
    '-ac',
    '1',
    '-i',
    'pipe:0',
    '-b:a',
    '96k',
    'assets/after-hours.mp3',
  ],
  { input: Buffer.from(track.buffer) },
)
if (res.status) throw Error(String(res.stderr))
// The caller uses the score’s falling three-note phrase. End on silence if unanswered.
track.fill(0)
for (const t of [0, 4.1, 8.2]) {
  for (const [n, dt] of [
    [81, 0],
    [77, 0.22],
    [76, 0.46],
  ]) {
    tone(t + dt, n, 0.065, 1.2)
    tone(t + dt + 0.004, n - 12, 0.045, 1.3)
  }
}
const call = spawnSync(
  'ffmpeg',
  [
    '-hide_banner',
    '-loglevel',
    'error',
    '-y',
    '-f',
    'f32le',
    '-ar',
    String(hz),
    '-ac',
    '1',
    '-i',
    'pipe:0',
    '-b:a',
    '96k',
    'assets/incoming.mp3',
  ],
  { input: Buffer.from(track.subarray(0, 10 * hz).buffer, 0, 10 * hz * 4) },
)
if (call.status) throw Error(String(call.stderr))
