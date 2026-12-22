import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  useRef,
  type ReactNode,
} from 'react'
import { Platform, Pressable, StyleSheet, Text, View, type GestureResponderEvent } from 'react-native'
import * as Haptics from 'expo-haptics'
import waves from './waveforms.json'
import Ionicons from '@expo/vector-icons/Ionicons'
import { useAudioPlayer, useAudioPlayerStatus } from 'expo-audio'
import { Mixer, type Effect, type Levels, type Mood } from './audio'
import type { Film } from './world/films'

export type Cue = Effect | 'solve'
export type HapticLevel = 'off' | 'light' | 'full'
type Score = { play: (film: Film) => void; hold: (held: boolean) => void; stop: () => void; sync: (seconds: number) => void }
const SoundContext = createContext<(kind: Cue) => void>(() => {})
const ScoreContext = createContext<Score>({ play() {}, hold() {}, stop() {}, sync() {} })
const Paused = createContext(false)
const Duck = createContext<(playing: boolean) => void>(() => {})
export const useCue = () => useContext(SoundContext)
// The soundtrack of an opening, which replaces the score while it plays.
export const useScore = () => useContext(ScoreContext)

const { Success, Warning } = Haptics.NotificationFeedbackType
const { Light, Medium, Rigid, Soft } = Haptics.ImpactFeedbackStyle
const pulses: Partial<Record<Cue, (full: boolean) => Promise<void>>> = {
  solve: (full) => (full ? Haptics.notificationAsync(Success) : Haptics.impactAsync(Light)),
  miss: (full) => (full ? Haptics.notificationAsync(Warning) : Haptics.selectionAsync()),
  pin: (full) => Haptics.impactAsync(full ? Medium : Light),
  connect: (full) => Haptics.impactAsync(full ? Rigid : Light),
  unlock: (full) => Haptics.impactAsync(full ? Rigid : Light),
  open: (full) => (full ? Haptics.impactAsync(Soft) : Haptics.selectionAsync()),
  projector: () => Haptics.impactAsync(Light),
  message: () => Haptics.impactAsync(Light),
  notify: () => Haptics.impactAsync(Light),
  unpin: () => Haptics.selectionAsync(),
  switch: () => Haptics.selectionAsync(),
}
// What plays where. The phone call at the end is heard on its own.
const moods: Record<string, [Mood | null, number]> = {
  cover: ['theme', 0.8],
  opening: [null, 0],
  intro: ['search', 1],
  investigate: ['search', 0.8],
  accuse: ['press', 0.5],
  verdict: ['press', 0.4],
  ring: [null, 0.6],
  call: [null, 0.35],
}

export function SoundRoot({
  film,
  children,
  levels,
  haptics = 'off',
  scene,
  paused,
  active,
}: {
  film: Film
  children: ReactNode
  levels: Levels
  haptics?: HapticLevel
  scene: string
  // A menu stops recordings. Leaving the app stops everything.
  paused: boolean
  active: boolean
}) {
  const ring = useAudioPlayer(require('../assets/incoming.mp3'))
  const mixer = useRef<Mixer>(undefined)
  const [quiet, duck] = useState(false)
  useEffect(() => {
    const made = new Mixer()
    mixer.current = made
    if (Platform.OS === 'web') made.waitForTouch()
    else made.preload()
    return () => made.dispose()
  }, [])
  const { on, master, music, effects, ambience } = levels
  useEffect(() => {
    mixer.current?.set({ on, master, music, effects, ambience })
  }, [on, master, music, effects, ambience])
  useEffect(() => {
    const [mood, air] = moods[scene] ?? ['end', 0.7]
    mixer.current?.scene(film, mood, air)
  }, [film, scene])
  useEffect(() => mixer.current?.duck(quiet), [quiet])
  useEffect(() => mixer.current?.pause(!active), [active])
  useEffect(() => {
    if (!on || scene !== 'ring' || paused) return
    ring.volume = master
    ring.play()
    return () => {
      ring.pause()
      void ring.seekTo(0)
    }
  }, [on, master, ring, scene, paused])
  const cue = useCallback(
    (kind: Cue) => {
      if (!active) return
      // Unsupported haptics must never interrupt an action or a sound cue.
      if (haptics !== 'off') void pulses[kind]?.(haptics === 'full').catch(() => {})
      mixer.current?.effect(kind)
    },
    [haptics, active],
  )
  const score = useMemo<Score>(
    () => ({
      play: (name) => mixer.current?.openingStart(name),
      hold: (held) => mixer.current?.openingHold(held),
      stop: () => mixer.current?.openingStop(),
      sync: (seconds) => mixer.current?.openingSync(seconds),
    }),
    [],
  )
  return (
    <SoundContext.Provider value={cue}>
      <ScoreContext.Provider value={score}>
        <Paused.Provider value={paused}>
          <Duck.Provider value={duck}>{children}</Duck.Provider>
        </Paused.Provider>
      </ScoreContext.Provider>
    </SoundContext.Provider>
  )
}

const tracks: Record<string, [number, string]> = {
  'signal-monitor': [
    require('../assets/signal-monitor.mp3'),
    'The humming voice changes. Two taps, a metallic scrape and two more taps.',
  ],
  'signal-test': [
    require('../assets/signal-test.mp3'),
    'Three test tones, each higher than the last, with a switch clicking between them.',
  ],
  'tide-speech': [
    require('../assets/tide-speech.mp3'),
    'A spoon strikes the rim of a glass. The note lingers.',
  ],
  'tide-film': [
    require('../assets/tide-film.mp3'),
    'A clap. The air conditioner cuts out. A chair scrapes and a door shuts.',
  ],
  take: [require('../assets/take.mp3'), 'Spoon on tile, two mews, a snort.'],
  ovation: [
    require('../assets/ovation.mp3'),
    'Metal clatter, two high mews and a snort over the house speakers.',
  ],
  rain: [require('../assets/rain.mp3'), 'Projector, rain, shattering glass and a distant five-note horn.'],
  van: [require('../assets/van.mp3'), 'Glass breaking inside the van, then a five-note alarm.'],
}
export const hasSound = (id: string) => Object.hasOwn(tracks, id)

const rates = [1, 1.5, 0.5, 0.75]
const trackSurface = Platform.OS === 'web' ? { height: 54, touchAction: 'none' } : { height: 54 }
function time(seconds: number) {
  return '0:' + Math.max(0, seconds).toFixed(1).padStart(4, '0')
}

// These are short, isolated background clips, not the full memo transcript.
// Drag on the actual clip waveform and seek once when the finger lifts.
export function SoundDetail({ id, active = true }: { id: string; active?: boolean }) {
  const bars = waves[id as keyof typeof waves]
  const [src, description] = tracks[id]
  // Preload these small samples on web so even hosts without byte ranges can seek.
  const clip = useAudioPlayer(src, { updateInterval: 60, downloadFirst: Platform.OS === 'web' })
  const { playing, currentTime, duration, didJustFinish } = useAudioPlayerStatus(clip)
  const duck = useContext(Duck)
  const paused = useContext(Paused) || !active
  const [rate, setRate] = useState(0)
  const [started, setStarted] = useState(false)
  const [position, preview] = useState<number>()
  const scrubbing = useRef<{ resume: boolean; target: number } | null>(null)
  const width = useRef(1)
  const length = duration || bars.length / 10
  const elapsed = position ?? Math.min(currentTime, length)
  const fraction = elapsed / length
  const dragging = position !== undefined

  useEffect(() => {
    if (paused) {
      scrubbing.current = null
      preview(undefined)
      clip.pause()
    }
  }, [clip, paused])
  useEffect(() => {
    duck(playing || (dragging && !!scrubbing.current?.resume))
    return () => duck(false)
  }, [duck, playing, dragging])

  const seek = (seconds: number) => void clip.seekTo(Math.max(0, Math.min(length, seconds)), 0, 0)
  const move = (e: GestureResponderEvent) => {
    const current = scrubbing.current
    if (!current) return
    current.target = Math.min(1, Math.max(0, e.nativeEvent.locationX / width.current)) * length
    preview(current.target)
  }
  const finish = (commit: boolean) => {
    const current = scrubbing.current
    if (!current) return
    scrubbing.current = null
    preview(undefined)
    if (commit) seek(current.target)
    if (current.resume && !paused) clip.play()
  }
  return (
    <View style={s.player}>
      <View style={s.labelRow}>
        <Ionicons name="pulse" size={18} color="#FF766D" />
        <Text style={s.label}>Sound highlights</Text>
        <Pressable
          accessibilityRole="button"
          accessibilityLabel="Playback speed"
          aria-valuetext={rates[rate] + '×'}
          onPress={() => {
            const next = (rate + 1) % rates.length
            clip.setPlaybackRate(rates[next], 'high')
            setRate(next)
          }}
          style={({ pressed }) => [s.speed, pressed && s.pressed]}
        >
          <Text style={s.rate}>{rates[rate]}×</Text>
        </Pressable>
      </View>
      <View
        accessible
        accessibilityRole="adjustable"
        accessibilityLabel="Seek sound clue"
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={Math.round(100 * fraction)}
        aria-valuetext={time(elapsed) + ' of ' + time(length)}
        accessibilityActions={[{ name: 'increment' }, { name: 'decrement' }]}
        onAccessibilityAction={(e) => seek(elapsed + (e.nativeEvent.actionName === 'increment' ? 0.5 : -0.5))}
        onLayout={(e) => {
          width.current = e.nativeEvent.layout.width
        }}
        onStartShouldSetResponder={() => true}
        onResponderTerminationRequest={() => false}
        onResponderGrant={(e) => {
          scrubbing.current = { resume: playing, target: elapsed }
          if (playing) clip.pause()
          move(e)
        }}
        onResponderMove={move}
        onResponderRelease={() => finish(true)}
        onResponderTerminate={() => finish(false)}
        style={trackSurface}
      >
        <View pointerEvents="none" style={s.bars}>
          {bars.map((amp, i) => (
            <View
              key={i}
              style={[
                s.bar,
                {
                  height: 3 + amp * 0.39,
                  backgroundColor: i / bars.length < fraction ? '#FF766D' : '#8E8995',
                },
              ]}
            />
          ))}
          <View style={[s.head, { left: (fraction * 100 + '%') as `${number}%` }]} />
        </View>
      </View>
      <View style={s.controls}>
        <Text style={s.clock}>{time(elapsed)}</Text>
        <Pressable
          accessibilityRole="button"
          accessibilityLabel="Restart sound clue"
          onPress={() => seek(0)}
          style={({ pressed }) => [s.control, pressed && s.pressed]}
        >
          <Ionicons name="play-skip-back" size={21} color="#FAF6FA" />
        </Pressable>
        <Pressable
          accessibilityRole="button"
          accessibilityLabel={playing ? 'Pause sound clue' : 'Play sound clue'}
          onPress={() => {
            setStarted(true)
            if (playing) clip.pause()
            else {
              if (didJustFinish || fraction >= 0.99) seek(0)
              clip.play()
            }
          }}
          style={({ pressed }) => [s.control, pressed && s.pressed]}
        >
          <Ionicons name={playing ? 'pause' : 'play'} size={31} color="#FAF6FA" />
        </Pressable>
        <Pressable
          accessibilityRole="button"
          accessibilityLabel="Skip ahead one second"
          onPress={() => seek(elapsed + 1)}
          style={({ pressed }) => [s.control, pressed && s.pressed]}
        >
          <Ionicons name="play-forward" size={23} color="#FAF6FA" />
        </Pressable>
        <Text style={[s.clock, { textAlign: 'right' }]}>−{time(length - elapsed)}</Text>
      </View>
      <Text style={s.caption}>{started ? description : 'Short clip with dialogue and pauses cut.'}</Text>
    </View>
  )
}

const s = StyleSheet.create({
  player: { backgroundColor: '#212027', borderRadius: 19, paddingHorizontal: 15, paddingBottom: 7 },
  labelRow: { flexDirection: 'row', alignItems: 'center', gap: 6 },
  label: { color: '#E5DFEA', fontSize: 14, fontWeight: '600', flex: 1 },
  speed: { minWidth: 44, minHeight: 44, justifyContent: 'center', alignItems: 'flex-end' },
  rate: { fontSize: 14, color: '#FF928A', fontWeight: '600' },
  bars: { height: 54, flexDirection: 'row', gap: 2, alignItems: 'center' },
  bar: { flex: 1, borderRadius: 2 },
  head: {
    height: 52,
    width: 2,
    borderRadius: 1,
    backgroundColor: '#FF594E',
    position: 'absolute',
    marginLeft: -1,
  },
  controls: { minHeight: 48, flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  control: { width: 44, height: 44, alignItems: 'center', justifyContent: 'center' },
  clock: { color: '#C5C1CF', fontVariant: ['tabular-nums'], fontSize: 11.5, flex: 1 },
  pressed: { opacity: 0.55 },
  caption: { fontSize: 14, lineHeight: 19, color: '#E5DFEA', paddingBottom: 8 },
})
