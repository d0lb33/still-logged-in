// Extract 100ms RMS windows. The detail players and the reconstruction use the
// same measured peaks, with no runtime audio analysis or device permission.
import { execFileSync } from 'node:child_process'
import { writeFileSync } from 'node:fs'
const result = {}
for (const name of [
  'rain',
  'van',
  'ovation',
  'take',
  'signal-monitor',
  'signal-test',
  'tide-speech',
  'tide-film',
]) {
  const pcm = execFileSync('ffmpeg', [
    '-loglevel',
    'error',
    '-i',
    'assets/' + name + '.mp3',
    '-ac',
    '1',
    '-ar',
    '16000',
    '-f',
    'f32le',
    '-',
  ])
  const samples = new Float32Array(pcm.buffer, pcm.byteOffset, pcm.byteLength / 4)
  const windows = []
  for (let i = 0; i < samples.length; i += 1600) {
    const block = samples.subarray(i, i + 1600)
    windows.push(Math.sqrt(block.reduce((sum, v) => sum + v * v, 0) / block.length))
  }
  const peak = Math.max(...windows)
  result[name] = windows.map((v) => Math.round((v / peak) * 100))
}
writeFileSync('src/waveforms.json', JSON.stringify(result, null, 0) + '\n')
