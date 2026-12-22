import { useRoom } from './useRoom'
import { useEffect, useRef, useState, type ReactNode } from 'react'
import {
  Animated,
  Easing,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  useWindowDimensions,
  View,
} from 'react-native'
import { LinearGradient } from 'expo-linear-gradient'
import { SafeAreaView } from 'react-native-safe-area-context'
import Ionicons from '@expo/vector-icons/Ionicons'
import { art } from '../art'
import { Enter, nativeDriver, useReducedMotion } from '../motion'
import { useCue } from '../sound'
import { Button, c, s, touch } from './common'

const fit = StyleSheet.absoluteFill
const full = { height: '100%', width: '100%' } as const
function useLoop(ms: number, once = false) {
  const reduced = useReducedMotion()
  const value = useRef(new Animated.Value(0)).current
  useEffect(() => {
    value.setValue(0)
    if (reduced) return
    const tween = Animated.timing(value, {
      toValue: 1,
      duration: ms,
      easing: once ? Easing.out(Easing.cubic) : Easing.linear,
      useNativeDriver: nativeDriver,
      isInteraction: false,
    })
    const run = once ? tween : Animated.loop(tween)
    run.start()
    return () => run.stop()
  }, [ms, value, reduced, once])
  return value
}
export function Still({ name, dim = 0 }: { name: string; dim?: number }) {
  const t = useLoop(14500, true)
  return (
    <View style={[fit, { overflow: 'hidden', backgroundColor: '#090811' }]} pointerEvents="none">
      <Animated.Image
        source={art[name]}
        style={[
          full,
          {
            opacity: 1 - dim,
            transform: [{ scale: t.interpolate({ inputRange: [0, 1], outputRange: [1, 1.074] }) }],
          },
        ]}
      />
    </View>
  )
}
// Each depth plane moves as a single layer. Repeating tiles keep the crossing at its edge seamless.
function RainPlane({ near }: { near: boolean }) {
  const { width, height } = useWindowDimensions()
  const t = useLoop(near ? 660 : 1030)
  const drops = Math.ceil(width / (near ? 19 : 7))
  const wind = height * 0.15
  const rand = (n: number) => Math.abs(Math.sin(n * 78.357 + 34.23) * 43123.57) % 1
  return (
    <Animated.View
      style={[
        fit,
        {
          left: -wind,
          right: -wind,
          bottom: -height,
          transform: [
            { translateY: t.interpolate({ inputRange: [0, 1], outputRange: [-height, 0] }) },
            { translateX: t.interpolate({ inputRange: [0, 1], outputRange: [wind, 0] }) },
          ],
        },
      ]}
      renderToHardwareTextureAndroid
    >
      {[0, 1].map((row) => (
        <View
          key={row}
          style={{
            position: 'absolute',
            left: -wind * row,
            top: row * height,
            height,
            width: width + wind * 3,
          }}
        >
          {Array.from({ length: drops }, (_, i) => (
            <View
              key={i}
              style={{
                position: 'absolute',
                left: rand(i + 342) * (width + wind * 3),
                top: rand(i * 4 + 34) * height,
                height: (near ? 24 : 8) * (1 + rand(i)),
                width: 1,
                transform: [{ rotate: '8.5deg' }],
                backgroundColor: '#DEF3FF',
                opacity: (near ? 0.115 : 0.07) * (rand(i + 451) + 0.19),
              }}
            />
          ))}
        </View>
      ))}
    </Animated.View>
  )
}
export function Rain() {
  const reduced = useReducedMotion()
  const t = useLoop(13500)
  if (reduced) return null
  return (
    <View pointerEvents="none" style={[fit, { overflow: 'hidden' }]}>
      <RainPlane near={false} />
      <RainPlane near />
      <Animated.View
        style={[
          fit,
          {
            backgroundColor: '#82bbdb',
            opacity: t.interpolate({
              inputRange: [0, 0.48, 0.52, 0.56, 0.66, 1],
              outputRange: [0, 0.006, 0.061, 0.042, 0, 0],
            }),
          },
        ]}
      />
    </View>
  )
}
export function Pulse({ color = c.accent, size = 80 }: { color?: string; size?: number }) {
  const t = useLoop(2100)
  if (useReducedMotion()) return null
  return (
    <Animated.View
      pointerEvents="none"
      style={{
        position: 'absolute',
        width: size,
        height: size,
        borderRadius: size,
        borderWidth: 1,
        borderColor: color,
        opacity: t.interpolate({ inputRange: [0, 0.18, 1], outputRange: [0, 0.68, 0] }),
        transform: [{ scale: t.interpolate({ inputRange: [0, 1], outputRange: [0.86, 1.43] }) }],
      }}
    />
  )
}
export type Frame = { image: string; stamp: string; lines: string[]; title?: string; hold?: number }

// Mount the control only after the dialogue appears. A transparent button still accepts taps.
function Advance({ children, hold }: { children: ReactNode; hold?: number }) {
  const delay = useReducedMotion() ? 0 : (hold ?? 210)
  const [ready, enable] = useState(!delay)
  useEffect(() => {
    if (!delay) return
    const timer = setTimeout(() => enable(true), delay)
    return () => clearTimeout(timer)
  }, [delay])
  return ready || !delay ? (
    <Enter duration={150} y={0}>
      {children}
    </Enter>
  ) : (
    <View style={{ height: 54 }} />
  )
}

export function Sequence({
  frames,
  initialIndex = 0,
  onFrame,
  done,
  finishLabel,
  children,
  close,
  sound,
  toggleSound,
  firstLabel,
  accent = c.accent,
}: {
  accent?: string
  frames: Frame[]
  initialIndex?: number
  onFrame?: (index: number) => void
  done: () => void
  finishLabel: string
  children?: ReactNode
  close: () => void
  sound: boolean
  toggleSound: () => void
  firstLabel: string
}) {
  const { width, height } = useRoom()
  const wide = width >= 565 && width / height > 1.1
  const smallWide = wide && (height < 620 || width < 880)
  const [index, page] = useState(initialIndex)
  const frame = frames[index]
  const last = index === frames.length - 1
  const cue = useCue()
  const gutter = Math.max(20, Math.min(100, width * 0.064))
  const move = (n: number) => {
    cue('switch')
    page(n)
    onFrame?.(n)
  }
  const compact = height < 650
  const dense = frame.lines.length >= 3 || frame.lines.join('').length > 240
  const tight = compact || (dense && height < 790)
  return (
    <View style={[s.flex, { backgroundColor: c.deep }]}>
      <View style={[fit, wide ? { left: '32%' } : { bottom: '28%' }]}>
        <Enter key={frame.image} style={fit} duration={600} y={0}>
          <Still name={frame.image} />
        </Enter>
        {wide && (
          <LinearGradient
            style={fit}
            start={{ x: 0, y: 0.5 }}
            end={{ x: 1, y: 0.5 }}
            colors={[c.deep, '#0D0A10CC', '#0D0A1000']}
            locations={[0, 0.19, 0.55]}
          />
        )}
      </View>
      <LinearGradient
        style={fit}
        colors={
          wide
            ? ['#0D0A10AA', '#0D0A1000', '#0D0A1011', '#0D0A10CA']
            : ['#0D0A10D9', '#0D0A1000', '#0D0A10CB', c.deep]
        }
        locations={wide ? [0, 0.24, 0.61, 1] : dense ? [0, 0.13, 0.35, 0.62] : [0, 0.19, 0.45, 0.71]}
      />
      <SafeAreaView style={s.flex}>
        <View style={[s.between, { paddingHorizontal: gutter, paddingVertical: compact ? 8 : 18 }]}>
          <Pressable
            accessibilityRole="button"
            accessibilityLabel={index ? 'Previous frame' : 'Back'}
            onPress={() => (index ? move(index - 1) : close())}
            style={(p) => [s.round, touch(p)]}
          >
            <Ionicons name="arrow-back" color={c.paper} size={20} />
          </Pressable>
          <View style={{ alignItems: 'center', gap: 8 }}>
            <Text style={{ fontFamily: 'InstrumentItalic', fontSize: 22, color: c.paper }}>{firstLabel}</Text>
            <View style={{ flexDirection: 'row', gap: 5 }}>
              {frames.map((_, i) => (
                <View
                  key={i}
                  style={{ width: 21, height: 2, backgroundColor: i <= index ? accent : '#ffffff40' }}
                />
              ))}
            </View>
          </View>
          <Pressable
            accessibilityRole="button"
            accessibilityLabel={sound ? 'Mute soundtrack' : 'Play soundtrack'}
            style={(p) => [s.round, touch(p)]}
            onPress={toggleSound}
          >
            <Ionicons
              color={c.paper}
              size={19}
              name={sound ? 'volume-high-outline' : 'volume-mute-outline'}
            />
          </Pressable>
        </View>
        <ScrollView
          key={index}
          contentContainerStyle={{
            flexGrow: 1,
            justifyContent: 'flex-end',
            paddingHorizontal: gutter,
            paddingTop: wide ? 18 : height * (tight ? 0.155 : 0.22),
            paddingBottom: compact ? 14 : 28,
          }}
        >
          <View
            style={{
              flexGrow: 1,
              justifyContent: wide ? 'center' : 'flex-end',
              paddingBottom: smallWide ? 15 : wide ? 42 : 22,
            }}
          >
            <View
              style={{
                width: smallWide ? '58%' : wide ? '48%' : '100%',
                maxWidth: 560,
                gap: tight ? 12 : 16,
              }}
            >
              <Enter y={6} duration={380}>
                <Text style={[s.eyebrow, { color: accent }]}>{frame.stamp}</Text>
              </Enter>
              {frame.title && (
                <Enter duration={480}>
                  <Text
                    style={[
                      s.title,
                      {
                        fontSize: smallWide ? 40 : wide ? 68 : 43,
                        lineHeight: smallWide ? 43 : wide ? 74 : 48,
                      },
                    ]}
                  >
                    {frame.title}
                  </Text>
                </Enter>
              )}
              {frame.lines.map((p, i) => {
                const display = p.startsWith('“') || (!frame.title && frame.lines.length === 1)
                return (
                  <Enter key={i} y={4} duration={210}>
                    <Text
                      style={
                        display
                          ? {
                              fontFamily: p.startsWith('“') ? 'InstrumentItalic' : 'InstrumentSerif',
                              fontSize: smallWide ? 24 : wide ? 36 : tight ? 25 : 29,
                              lineHeight: smallWide ? 29 : wide ? 43 : tight ? 30 : 35,
                              color: c.paper,
                            }
                          : [
                              s.para,
                              {
                                fontSize: smallWide ? 16 : wide ? 20 : tight ? 16 : 17,
                                lineHeight: smallWide ? 22 : wide ? 29 : tight ? 23 : 25,
                              },
                            ]
                      }
                    >
                      {p}
                    </Text>
                  </Enter>
                )
              })}
              {last && children}
            </View>
          </View>
          <View
            style={{
              alignItems: wide ? 'flex-start' : 'stretch',
            }}
          >
            <Advance key={index} hold={frame.hold}>
              <Button
                accent={accent}
                label={last ? finishLabel : 'Continue'}
                icon={last && finishLabel.startsWith('Open') ? 'phone-portrait-outline' : 'arrow-forward'}
                onPress={() => (last ? done() : move(index + 1))}
              />
            </Advance>
          </View>
        </ScrollView>
      </SafeAreaView>
    </View>
  )
}
