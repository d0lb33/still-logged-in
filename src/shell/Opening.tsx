import { useEffect, useRef, useState } from 'react'
import { Animated, Pressable, StyleSheet, Text, View } from 'react-native'
import { SafeAreaView } from 'react-native-safe-area-context'
import type { Listing } from '../story/catalog'
import { filmFor } from '../world/films'
import { WorldView } from '../world/View'
import type { Quality } from '../world/stage'
import { nativeDriver } from '../motion'
import { useScore } from '../sound'
import { c, s, touch } from './common'

// What a player who cannot see or hear the film would want to know. Each line
// starts at its time in seconds.
const captions: Record<string, [number, string][]> = {
  marlow: [
    [0.2, 'A projector threads itself and whirs to life.'],
    [5.4, 'Three. Two. One. The countdown plays to an empty house.'],
    [7.7, 'Row by row, the seats fold up.'],
    [11.1, 'The title appears. The film sticks and burns.'],
    [14.9, 'Rain on the Marlow. The marquee goes dark, one bank at a time.'],
    [20.2, 'A phone buzzes against a tin. A black cat opens its eyes.'],
  ],
  tide: [
    [0.2, 'A rubber stamp comes down on a postcard to Nell.'],
    [4.8, 'Postcards sway on a string of lights by the sea.'],
    [9.6, 'Dusk at the Paloma Motor Inn. The neon stutters on.'],
    [15.4, 'A coral key tag drops to the tiles. A door closes.'],
    [20.5, 'A postcard drifts on the pool, then sinks.'],
  ],
  pineglass: [
    [0.2, 'A radio mast blinks red above a foggy valley.'],
    [5.7, 'A car radio searches for a station. The clock turns to 1:17.'],
    [11.1, 'Tape reels turn. A second voice joins, and the ON AIR lamp lights.'],
    [16.7, 'A telephone receiver swings on its cord in an empty booth.'],
    [22.6, 'A hold light blinks, then goes out.'],
  ],
}

export function Opening({
  listing,
  paused,
  captioned,
  quality,
  done,
}: {
  listing: Listing
  paused: boolean
  captioned: boolean
  quality: Quality
  done: () => void
}) {
  const film = filmFor[listing.episode.id]
  const [phase, setPhase] = useState<'loading' | 'playing'>('loading')
  const [line, say] = useState(-1)
  const finished = useRef(false)
  const veil = useRef(new Animated.Value(1)).current
  const breathe = useRef(new Animated.Value(0)).current
  const score = useScore()
  const lines = captions[film]
  const finish = () => {
    if (finished.current) return
    finished.current = true
    score.stop()
    done()
  }
  useEffect(() => {
    const pulse = Animated.loop(
      Animated.sequence([
        Animated.timing(breathe, { toValue: 1, duration: 900, useNativeDriver: nativeDriver }),
        Animated.timing(breathe, { toValue: 0.2, duration: 900, useNativeDriver: nativeDriver }),
      ]),
    )
    pulse.start()
    // A phone that cannot open the scene still gets the story.
    const limit = setTimeout(() => phase === 'loading' && finish(), 20000)
    return () => {
      pulse.stop()
      clearTimeout(limit)
    }
  }, [phase])
  useEffect(() => () => score.stop(), [])
  useEffect(() => {
    if (phase === 'playing') score.hold(paused)
  }, [paused, phase])
  return (
    <View style={[s.flex, { backgroundColor: '#000' }]}>
      <WorldView
        film={film}
        paused={paused}
        quality={quality}
        onReady={() => {
          setPhase('playing')
          score.play(film)
          Animated.timing(veil, { toValue: 0, duration: 260, useNativeDriver: nativeDriver }).start()
        }}
        onTime={(at) => {
          score.sync(at)
          let now = -1
          lines.forEach(([from], i) => at >= from && (now = i))
          say(now)
        }}
        onEnd={finish}
        onError={(error) => {
          if (__DEV__) console.warn('Opening skipped:', error)
          finish()
        }}
      />
      <Animated.View pointerEvents="none" style={[StyleSheet.absoluteFill, s.center, { backgroundColor: '#000', opacity: veil }]}>
        <Animated.View
          style={{ width: 9, height: 9, borderRadius: 5, backgroundColor: listing.accent, opacity: breathe }}
        />
      </Animated.View>
      <SafeAreaView style={[s.flex, { justifyContent: 'space-between' }]} pointerEvents="box-none">
        <View style={{ alignItems: 'flex-end', padding: 16 }} pointerEvents="box-none">
          <Pressable
            accessibilityRole="button"
            accessibilityLabel="Skip opening"
            onPress={finish}
            style={(p) => [style.skip, touch(p)]}
          >
            <Text style={style.skipText}>Skip</Text>
          </Pressable>
        </View>
        <View pointerEvents="none" style={{ alignItems: 'center', padding: 24, minHeight: 90 }}>
          {line >= 0 && (
            <Text accessibilityLiveRegion="polite" style={captioned ? style.caption : style.hidden}>
              {lines[line][1]}
            </Text>
          )}
        </View>
      </SafeAreaView>
    </View>
  )
}
const style = StyleSheet.create({
  skip: {
    minHeight: 44,
    minWidth: 64,
    paddingHorizontal: 18,
    borderRadius: 22,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: '#00000066',
    borderWidth: 1,
    borderColor: '#FFFFFF33',
  },
  skipText: { color: c.paper, fontSize: 15, fontWeight: '600' },
  caption: {
    color: '#fff',
    fontSize: 16,
    lineHeight: 22,
    textAlign: 'center',
    maxWidth: 520,
    backgroundColor: '#000000B0',
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 6,
    overflow: 'hidden',
  },
  hidden: { position: 'absolute', width: 1, height: 1, opacity: 0.01, overflow: 'hidden' },
})
