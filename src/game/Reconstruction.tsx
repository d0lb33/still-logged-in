import { useRef, useEffect, useState } from 'react'
import { Animated, Image, PanResponder, Pressable, Text, View, StyleSheet } from 'react-native'
import { LinearGradient } from 'expo-linear-gradient'
import Ionicons from '@expo/vector-icons/Ionicons'
import { art } from '../art'
import { Enter, nativeDriver, useReducedMotion } from '../motion'
import { c, s, touch } from '../shell/common'
import { useCue } from '../sound'
import waves from '../waveforms.json'

import { Workbench, type Task } from './Workbench'
import { Access, Photo } from './Records'

export const reconstructions = { sync: SyncClocks, access: Access, splice: Splice, photo: Photo }

function Track({ name, shift }: { name: 'van' | 'rain'; shift: number }) {
  const reduced = useReducedMotion()
  const progress = useRef(new Animated.Value(shift)).current
  const [width, set] = useState(0)
  const bars = waves[name]
  useEffect(() => {
    if (reduced) {
      progress.setValue(shift)
      return
    }
    const a = Animated.spring(progress, {
      toValue: shift,
      stiffness: 380,
      damping: 30,
      mass: 0.82,
      useNativeDriver: nativeDriver,
    })
    a.start()
    return () => a.stop()
  }, [progress, reduced, shift])
  return (
    <View onLayout={(e) => set(e.nativeEvent.layout.width)} style={{ height: 62, overflow: 'hidden' }}>
      <Animated.View
        style={{
          flexDirection: 'row',
          alignItems: 'center',
          height: '100%',
          transform: [{ translateX: Animated.multiply(progress, (width * 2) / bars.length) }],
        }}
      >
        {bars.map((amp, i) => (
          <View key={i} style={{ flex: 1, alignItems: 'center' }}>
            <View
              style={{
                width: '73%',
                height: 4 + 0.49 * amp,
                borderRadius: 3,
                backgroundColor: name === 'van' ? '#C7B3D7' : '#FA9C82',
              }}
            />
          </View>
        ))}
      </Animated.View>
    </View>
  )
}

export function SyncClocks({ done, onPhone }: Task) {
  const [offset, set] = useState(4)
  const [hint, help] = useState(false)
  const cue = useCue()
  const [error, setError] = useState('')
  const width = useRef(300)
  const current = useRef(offset)
  const start = useRef(offset)
  const move = (to: number) => {
    const next = Math.min(6, Math.max(-4, to))
    if (next !== current.current) {
      cue('tap')
      setError('')
    }
    current.current = next
    set(next)
  }
  const drag = PanResponder.create({
    onMoveShouldSetPanResponder: (_, g) => Math.abs(g.dx) > 5 && Math.abs(g.dx) > Math.abs(g.dy),
    onPanResponderGrant: () => {
      start.current = current.current
    },
    onPanResponderMove: (_, g) => move(start.current + Math.round((g.dx * 28) / width.current)),
  })
  return (
    <Workbench
      title="Two clocks · Sound lab"
      question="The window shatters, then the alarm plays. Slide the booth recording until both events line up with the van."
      onPhone={onPhone}
      action="Lock time"
      onCommit={() => {
        if (offset === 0) return done()
        cue('miss')
        setError('The first crash still echoes twice. Check where the sound first jumps on each track.')
      }}
      assist={hint ? 'Align for me' : 'Help me align'}
      onAssist={() => {
        setError('')
        if (hint) move(0)
        else help(true)
      }}
      error={error}
      hint={
        hint
          ? offset === 0
            ? 'The crash and the end of the alarm line up. Lock the time.'
            : 'Watch where the tall bars stop. Tap ' +
              (offset > 0 ? 'Earlier' : 'Later') +
              ' ' +
              Math.abs(offset) +
              (Math.abs(offset) === 1 ? ' time.' : ' times.')
          : undefined
      }
    >
      <View
        style={w.deck}
        onLayout={(e) => {
          width.current = e.nativeEvent.layout.width - 28
        }}
      >
        <View style={s.between}>
          <Text style={w.label}>Van camera</Text>
          <Text style={w.time}>Reference</Text>
        </View>
        <Track name="van" shift={0} />
        <View style={w.divider} />
        <View {...drag.panHandlers} style={{ paddingVertical: 9 }}>
          <Track name="rain" shift={offset} />
          <View style={s.between}>
            <Text style={w.label}>Booth mic</Text>
            <Text
              style={w.time}
              accessibilityLiveRegion="polite"
              accessibilityLabel={
                'Van crash starts at bar 11, alarm ends at 45. Booth crash starts at bar ' +
                (11 + offset * 2) +
                ', alarm ends at ' +
                (45 + offset * 2)
              }
            >
              {((offset - 4) * 0.2).toFixed(1)} s
            </Text>
          </View>
        </View>
      </View>
      <View style={s.row}>
        {[-1, 1].map((dir) => (
          <Pressable
            key={dir}
            accessibilityLabel={dir < 0 ? 'Move earlier' : 'Move later'}
            accessibilityRole="button"
            onPress={() => move(offset + dir)}
            style={(p) => [s.flex, s.row, s.center, w.step, touch(p)]}
          >
            {dir < 0 && <Ionicons name="arrow-back" size={18} color={c.paper} />}
            <Text style={w.label}>{dir < 0 ? 'Earlier' : 'Later'}</Text>
            {dir > 0 && <Ionicons name="arrow-forward" size={18} color={c.paper} />}
          </Pressable>
        ))}
      </View>
      <Text style={s.detail}>
        Drag the lower waveform or use the arrows. Each step moves two bars, 0.2 seconds.
      </Text>
    </Workbench>
  )
}

const clips = [
  [
    'Ruth',
    'Jules, tell me again. Who put the chain on the exit?',
    'Oh, look at you. Who put that pretty chain on you?',
  ],
  ['Jules, 5', 'Daddy did. [Hiccup.] I watched him in the little mirror.'],
  ['Ruth', 'There’s my brave bird.'],
]
export function Splice({ done, onPhone }: Task) {
  const [picked, pick] = useState<number>()
  const [hint, help] = useState(false)
  const cue = useCue()
  const restore = (i: number) => {
    pick(i)
    cue(i === 0 ? 'pin' : 'miss')
  }
  const fixed = picked === 0
  return (
    <Workbench
      title="Harbor TV · Cutting room"
      question={
        fixed
          ? 'The words you said at five have never changed.'
          : 'One line of the broadcast is missing from the birthday tape. Tap it to put the original back.'
      }
      onPhone={onPhone}
      action={fixed ? 'Restore recording' : hint ? 'Restore for me' : 'Help me find the edit'}
      onCommit={
        fixed
          ? done
          : hint
            ? () => restore(0)
            : () => {
                pick(undefined)
                help(true)
              }
      }
      error={
        fixed || picked === undefined
          ? undefined
          : picked === 1
            ? 'That little hiccup is there both times.'
            : 'Mom calls you her brave bird on both tapes.'
      }
      hint={
        !fixed && hint ? 'On your birthday, Mom asked about something you wore around your neck.' : undefined
      }
    >
      <View style={{ gap: 6 }}>
        {clips.map(([speaker, words, old], i) => {
          const changed = fixed && i === 0
          return (
            <Pressable
              key={i}
              accessibilityLabel={'Clip ' + (i + 1) + ' · ' + speaker + ' · ' + (changed ? old : words)}
              accessibilityRole="button"
              onPress={() => {
                if (!fixed) restore(i)
              }}
              style={(p) => [
                w.clip,
                { borderColor: picked === i ? (fixed ? c.accent : '#FA9C82') : c.line },
                touch(p),
              ]}
            >
              {changed && (
                <Enter style={StyleSheet.absoluteFill} y={0} duration={620}>
                  <Image source={art.locket} style={{ width: '100%', height: '100%' }} />
                  <LinearGradient colors={['#0D0A10CC', '#0D0A1088']} style={StyleSheet.absoluteFill} />
                </Enter>
              )}
              <View style={s.row}>
                <Ionicons
                  name={changed ? 'cut' : 'film-outline'}
                  size={17}
                  color={changed ? c.accent : c.quiet}
                />
                <Text style={[s.eyebrow, { fontSize: 10, color: changed ? c.accent : c.quiet }]}>
                  {speaker}
                  {changed ? '  ·  Original' : ''}
                </Text>
              </View>
              <Enter key={changed ? 'home' : 'news'} y={4} delay={i * 65}>
                <Text style={{ fontSize: 16, lineHeight: 22, color: c.paper }}>
                  “{changed ? old : words}”
                </Text>
              </Enter>
            </Pressable>
          )
        })}
      </View>
    </Workbench>
  )
}
const w = StyleSheet.create({
  deck: { borderRadius: 16, padding: 14, borderWidth: 1, borderColor: c.line, backgroundColor: '#0F0B14' },
  label: { fontSize: 15, fontWeight: '600', color: c.paper },
  time: { fontSize: 15, color: c.accent, fontWeight: '600', fontVariant: ['tabular-nums'] },
  divider: { height: 1, backgroundColor: c.line },
  step: { minHeight: 46, borderWidth: 1, borderColor: c.line, borderRadius: 23, backgroundColor: '#342839' },
  clip: {
    padding: 13,
    borderWidth: 1,
    backgroundColor: '#2B2130',
    gap: 5,
    borderRadius: 12,
    overflow: 'hidden',
  },
})
