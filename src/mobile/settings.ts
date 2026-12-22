// What a player can change, and how it is read back. No React here, so it can be tested.
export type Settings = {
  sound: boolean
  master: number
  music: number
  effects: number
  ambience: number
  still: boolean
  haptics: 'off' | 'light' | 'full'
  openings: 'always' | 'once' | 'never'
  captions: boolean
  quality: 'low' | 'medium' | 'high'
  // Stories whose opening has been seen.
  seen: string[]
}
export const settingsKey = 'still-logged-in/settings/v2'
export const settingsKeyV1 = 'still-logged-in/settings/v1'
export const defaults: Settings = {
  sound: true,
  master: 1,
  music: 0.8,
  effects: 0.9,
  ambience: 0.7,
  still: false,
  haptics: 'full',
  openings: 'always',
  captions: false,
  quality: 'medium',
  seen: [],
}

const parse = (raw: string | null): Record<string, unknown> => {
  try {
    const value = raw ? JSON.parse(raw) : null
    return value && typeof value === 'object' ? value : {}
  } catch {
    return {}
  }
}
export function readSettings(raw: string | null, old: string | null): Settings {
  const v1 = parse(old)
  const saved = raw
    ? parse(raw)
    : {
        // Sound used to start off, so an old "off" was never a choice. Motion and haptics were.
        still: v1.still === true,
        haptics: v1.haptics === false ? 'off' : 'full',
      }
  const level = (key: 'master' | 'music' | 'effects' | 'ambience') => {
    const v = saved[key as keyof typeof saved] as unknown
    return typeof v === 'number' && v >= 0 && v <= 1 ? v : defaults[key]
  }
  const pick = <K extends 'haptics' | 'openings' | 'quality'>(key: K, allowed: readonly Settings[K][]) => {
    const v = (saved as Record<string, unknown>)[key] as Settings[K]
    return allowed.includes(v) ? v : defaults[key]
  }
  const flag = (key: 'sound' | 'still' | 'captions') => {
    const v = (saved as Record<string, unknown>)[key]
    return typeof v === 'boolean' ? v : defaults[key]
  }
  const seen = (saved as Record<string, unknown>).seen
  return {
    sound: flag('sound'),
    master: level('master'),
    music: level('music'),
    effects: level('effects'),
    ambience: level('ambience'),
    still: flag('still'),
    haptics: pick('haptics', ['off', 'light', 'full']),
    openings: pick('openings', ['always', 'once', 'never']),
    captions: flag('captions'),
    quality: pick('quality', ['low', 'medium', 'high']),
    seen: Array.isArray(seen) ? seen.filter((x): x is string => typeof x === 'string') : [],
  }
}
