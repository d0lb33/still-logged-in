import { useRoom } from './useRoom'
import { useEffect, useRef, useState } from 'react'
import { Animated, AppState, Easing, ScrollView, StyleSheet, Text, View } from 'react-native'
import { SafeAreaView } from 'react-native-safe-area-context'
import { Enter, nativeDriver, useReducedMotion } from '../motion'
import { nightShift } from '../story'
import { useCue } from '../sound'
import { Button, Round, c, s } from './common'
import windows from './reel-windows.json'

// Each unit of film is one subtitle. Stopping the playhead freezes the lights as well as the words.
const duration = [6300, 4700, 3900, 4900, 4800, 3500, 3000, 4400]
const order = [1, 5, 0, -1, 4, 2, 6, 3]
const full = { width: '100%', height: '100%' } as const

function Projection({ t, width, restored }: { t: Animated.Value; width: number; restored: boolean }) {
  const interpolate = (inputRange: number[], outputRange: number[]) =>
    t.interpolate({ inputRange, outputRange, extrapolate: 'clamp' })
  const unit = width / 900
  return (
    <View
      pointerEvents="none"
      style={{ width, height: 440 * unit, overflow: 'hidden', backgroundColor: '#121124', borderRadius: 8 }}
    >
      <Animated.Image
        source={require('../../assets/reel-street.png')}
        style={[full, { opacity: interpolate([1.45, 2.25], [0, 1]) }]}
      />
      <Animated.Image
        source={require('../../assets/reel-stars.png')}
        style={[
          StyleSheet.absoluteFill,
          full,
          {
            opacity: interpolate([0, 0.55, 1.15, 1.9], [0.45, 1, 0.95, 0]),
            transform: [{ scale: interpolate([0, 2], [1, 1.1]) }],
          },
        ]}
      />
      {windows.map(([x, y], i) => {
        const off = 3.05 + order[i] * 0.136
        const opacity =
          i === 8
            ? interpolate([5.19, 5.44, 5.53, 5.66], [0, 1, 0.72, 1])
            : i === 3
              ? interpolate([1, 1.52, 7.05, 7.29, 8, 8.11], [0, 1, 1, 0, 0, restored ? 1 : 0])
              : interpolate([1, 1.52, off, off + 0.09], [0, 1, 1, 0])
        return (
          <Animated.Image
            key={i}
            source={require('../../assets/reel-light.png')}
            style={{
              position: 'absolute',
              left: (x - 100) * unit,
              top: (y - 100) * unit,
              width: 200 * unit,
              height: 200 * unit,
              opacity,
              transform: [
                { scale: interpolate([1.48, 2.22], [0.25, 1]) },
                { translateY: interpolate([1, 2.2], [-unit * (y - 66 - (i % 3) * 34), 0]) },
              ],
            }}
          />
        )
      })}
    </View>
  )
}

type Props = {
  ending: number
  projected: boolean
  sound: boolean
  toggleSound: () => void
  back: () => void
  revisit: () => void
  close: () => void
}
export function NightSky({ ending, projected, sound, toggleSound, back, revisit, close }: Props) {
  const { width, height } = useRoom()
  const compact = height < 690
  const size = Math.min(width - 24, Math.max(340, (height - 355) * 2), 980)
  const coda = nightShift.codas[ending]
  const captions = [
    projected
      ? coda[0]
      : 'Weeks later you find a strip of film in a biscuit tin. In Maya’s hand, “For Jules. Watch all the way to the end this time.”',
    'After the fire, you slept in your shoes. Every night Maya put stars on your ceiling.',
    'The last eight stars were windows on your street. One for each kid.',
    'As each kid fell asleep, Maya turned their light out.',
    'She left hers on. If you woke up scared, you knew someone else was awake.',
    projected ? coda[1] : 'You always fell asleep before this part. A new light comes on over the bakery.',
    'Your window.',
    'For the first time in eighteen years, your sister turns hers off.',
    ...(projected ? [coda[2]] : []),
  ]
  const reduced = useReducedMotion()
  const [index, show] = useState(0)
  const [held, hold] = useState(false)
  useEffect(() => {
    const sub = AppState.addEventListener('change', (state) => {
      if (state !== 'active') hold(true)
    })
    return () => sub.remove()
  }, [])
  const t = useRef(new Animated.Value(0)).current
  const position = useRef(0)
  const last = index === captions.length - 1
  const cue = useCue()
  useEffect(() => {
    if (reduced) {
      t.setValue(index + 0.96)
      return
    }
    if (held) return
    const remaining = Math.max(0, index + 1 - position.current)
    const anim = Animated.timing(t, {
      toValue: index + 1,
      duration: (duration[index] ?? 1200) * remaining,
      easing: Easing.linear,
      useNativeDriver: nativeDriver,
    })
    anim.start(({ finished }) => {
      if (finished && !last) {
        position.current = index + 1
        show(index + 1)
      }
    })
    return () => {
      anim.stop()
      t.stopAnimation((v) => {
        position.current = v
      })
    }
  }, [index, held, last, t, reduced])
  const seek = (n: number) => {
    if (n < 0) return back()
    const dest = n === 0 ? 0 : n + (held || reduced ? 0.96 : 0)
    t.setValue(dest)
    position.current = dest
    show(n)
    if (!n) {
      hold(false)
      cue('projector')
    }
  }
  return (
    <SafeAreaView style={[s.flex, { backgroundColor: c.deep }]}>
      <ScrollView
        contentContainerStyle={{ flexGrow: 1, alignItems: 'center', paddingVertical: compact ? 8 : 16 }}
      >
        <View style={[s.between, { width: '100%', paddingHorizontal: 18, maxWidth: 1030 }]}>
          <Round label="Previous frame" icon="arrow-back" onPress={() => seek(index - 1)} />
          <Text style={{ fontFamily: 'InstrumentItalic', fontSize: 25, color: c.paper }}>
            {nightShift.title}
          </Text>
          <Round
            label={sound ? 'Mute soundtrack' : 'Play soundtrack'}
            icon={sound ? 'volume-high-outline' : 'volume-mute-outline'}
            onPress={toggleSound}
          />
        </View>
        <View
          style={[
            s.center,
            { width: '100%', flexGrow: 1, gap: compact ? 8 : 16, paddingTop: compact ? 6 : 14 },
          ]}
        >
          <Projection width={size} t={t} restored={projected} />
          <View style={[s.center, { width: Math.min(width - 40, 710), minHeight: compact ? 120 : 146 }]}>
            <Enter key={index} duration={300} y={0}>
              <Text
                accessibilityLiveRegion="polite"
                style={{
                  textAlign: 'center',
                  color: c.paper,
                  fontFamily: 'InstrumentSerif',
                  fontSize: width > 750 ? 32 : compact ? 22 : 25,
                  lineHeight: width > 750 ? 39 : compact ? 26 : 30,
                }}
              >
                {captions[index]}
              </Text>
            </Enter>
          </View>
          {last ? (
            <View style={{ width: '100%', alignItems: 'center', gap: 10, paddingHorizontal: 16 }}>
              {!projected && (
                <Text style={[s.detail, { textAlign: 'center' }]}>
                  Find Maya’s notes and restore the film to watch it with Dad.
                </Text>
              )}
              <View style={[s.row, { flexWrap: 'wrap', justifyContent: 'center' }]}>
                <Round label="Replay film" icon="refresh" onPress={() => seek(0)} />
                <Button
                  label={projected ? 'Revisit Maya’s phone' : 'Find Maya’s film'}
                  outline
                  onPress={revisit}
                />
                <Button label="Return to title" onPress={close} />
              </View>
            </View>
          ) : (
            <View style={[s.row, { justifyContent: 'center' }]}>
              {!reduced && (
                <Round
                  label={held ? 'Play film' : 'Pause film'}
                  icon={held ? 'play' : 'pause'}
                  onPress={() => hold(!held)}
                />
              )}
              <View style={{ flexDirection: 'row', gap: 5 }}>
                {captions.map((_, n) => (
                  <View
                    key={n}
                    style={{
                      height: 3,
                      width: width < 360 ? 9 : 14,
                      backgroundColor: n <= index ? c.paper : c.line,
                    }}
                  />
                ))}
              </View>
              <Round label="Next frame" icon="play-forward" onPress={() => seek(index + 1)} />
            </View>
          )}
        </View>
      </ScrollView>
    </SafeAreaView>
  )
}
