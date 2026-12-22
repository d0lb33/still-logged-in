// Camera and network terminal print the same batch-close event.
// Only the machine times are known until Jules tests an accusation.
export const closure = {
  file: '4419',
  booth: '03',
  session: '62',
  camera: '9:08:00',
  terminal: '9:15:00',
  exposures: ['9:05:10', '9:05:14', '9:05:18', '9:05:22'],
  fall: '9:12:16',
}

function seconds(stamp: string) {
  const [hour, minute, second] = stamp.split(':').map(Number)
  return hour * 3600 + minute * 60 + second
}

export function adjustTime(stamp: string, minutes: number) {
  const t = seconds(stamp) + minutes * 60
  const pad = (n: number) => String(n).padStart(2, '0')
  return Math.floor(t / 3600) + ':' + pad(Math.floor(t / 60) % 60) + ':' + pad(t % 60)
}

export const drift = (seconds(closure.terminal) - seconds(closure.camera)) / 60

export const suspicion: Record<string, [string, string]> = {
  sam: [
    'His name is on the pass that went up at 9:09.',
    'He left it in the cash office. Anyone with a key could have used it.',
  ],
  kit: [
    'She returned pass 24 at 9:16, two minutes after it came down.',
    'She collected everyone’s keys. Who left it in her tray?',
  ],
  ruth: [
    'Maya could prove what she did the night Inez died.',
    'Harbor TV confirmed she sent in her own duty sheet. Why volunteer that?',
  ],
}
