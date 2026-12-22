import { grabber, grabArea, useSheetDrag } from './useSheetDrag'
import { useRoom } from './useRoom'
import { SceneModal } from './SceneModal'
import { useEffect, useState } from 'react'
import Ionicons from '@expo/vector-icons/Ionicons'
import { Animated, Image, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native'
import { LinearGradient } from 'expo-linear-gradient'
import { SafeAreaView } from 'react-native-safe-area-context'
import { catalog, canPlay, type Listing } from '../story/catalog'
import { readProgress } from '../game/useGame'
import type { GameState } from '../game/engine'
import { art } from '../art'
import { Enter, useReducedMotion } from '../motion'
import { c, Round, s, touch } from './common'

const products = new Set<string>()
type Props = { open: (listing: Listing) => void; close: () => void; current: Listing }
export const storyAction = (started: boolean, finished: boolean) =>
  finished ? 'View ending' : started ? 'Resume story' : 'Begin story'

export function Library({ open, close, current }: Props) {
  const { height } = useRoom()
  const reduced = useReducedMotion()
  const sheet = useSheetDrag(close)
  const [slots, setSlots] = useState<Record<string, GameState>>({})
  useEffect(() => {
    let live = true
    Promise.all(
      catalog.map(
        async (entry) =>
          [entry.episode.id, await readProgress(entry.episode).catch(() => undefined)] as const,
      ),
    ).then((rows) => {
      if (live) setSlots(Object.fromEntries(rows.filter(([, save]) => !!save)) as Record<string, GameState>)
    })
    return () => {
      live = false
    }
  }, [])
  const compact = height < 680
  return (
    <SceneModal transparent visible animationType={reduced ? 'none' : 'fade'} onRequestClose={close}>
      <View style={[s.flex, { backgroundColor: '#080510BD' }]}>
        <Pressable accessible={false} onPress={close} style={StyleSheet.absoluteFill} />
        <SafeAreaView
          style={[s.flex, { justifyContent: height > 780 ? 'center' : 'flex-end' }]}
          pointerEvents="box-none"
        >
          <Enter y={55} duration={300} style={g.sheet}>
            <Animated.View style={[g.surface, sheet.style]}>
              <View
                {...sheet.handlers}
                style={[s.between, grabArea, { paddingTop: 15, paddingBottom: 9, paddingHorizontal: 18 }]}
              >
                <View style={grabber} />
                <Text accessibilityRole="header" style={[s.title, { fontSize: 36, lineHeight: 43 }]}>
                  Story library
                </Text>
                <Round label="Close library" icon="close" onPress={close} />
              </View>
              <ScrollView contentContainerStyle={{ paddingHorizontal: 12, paddingBottom: 18, gap: 12 }}>
                {catalog.map((entry) => {
                  const episode = entry.episode
                  const state = slots[episode.id]
                  const finished = state?.ending != null
                  const available = canPlay(entry, products)
                  const action = storyAction(!!state?.started, finished)
                  return (
                    <Pressable
                      key={episode.id}
                      accessibilityRole="button"
                      accessibilityLabel={action + ' · ' + episode.title}
                      accessibilityState={{ selected: entry === current }}
                      disabled={!available}
                      onPress={() => open(entry)}
                      style={(p) => [
                        g.ticket,
                        { borderColor: entry === current ? entry.accent + '9A' : c.line },
                        touch(p),
                      ]}
                    >
                      <Image source={art[entry.artwork]} style={g.photo} />
                      <LinearGradient
                        start={{ x: 0, y: 0.5 }}
                        end={{ x: 1, y: 0.5 }}
                        colors={['#090910FC', '#0D0C16D9', '#14152020']}
                        locations={[0, 0.46, 1]}
                        style={StyleSheet.absoluteFill}
                      />
                      <View style={{ flex: 1, gap: 5, padding: compact ? 12 : 16 }}>
                        <Text style={[s.eyebrow, { fontSize: 10, letterSpacing: 1.2, color: entry.accent }]}>
                          {entry.number} {entry.genre}
                        </Text>
                        <Text
                          style={[s.title, { fontSize: compact ? 30 : 34, lineHeight: compact ? 33 : 37 }]}
                        >
                          {episode.title}
                        </Text>
                        <Text style={{ color: '#FFFAF1', fontSize: 14, lineHeight: 18, maxWidth: '83%' }}>
                          {episode.teaser}
                        </Text>
                        <View style={[s.row, { marginTop: 6, gap: 7 }]}>
                          <Ionicons name={finished ? 'book' : 'play'} size={13} color={entry.accent} />
                          <Text style={{ color: entry.accent, fontSize: 14, fontWeight: '700' }}>
                            {available ? action : 'Additional story'}
                          </Text>
                          <Text style={{ color: c.quiet, fontSize: 13 }}>
                            {state?.started && !finished
                              ? state.solved + ' / ' + episode.questions.length + ' solved'
                              : entry.minutes}
                          </Text>
                        </View>
                      </View>
                    </Pressable>
                  )
                })}
                <Text style={[s.detail, { textAlign: 'center', fontSize: 13 }]}>
                  Each story saves separately on this device.
                </Text>
              </ScrollView>
            </Animated.View>
          </Enter>
        </SafeAreaView>
      </View>
    </SceneModal>
  )
}
const g = StyleSheet.create({
  sheet: { alignSelf: 'center', width: '100%', maxWidth: 560, maxHeight: '96%' },
  surface: {
    flexShrink: 1,
    borderRadius: 25,
    backgroundColor: c.ink,
    borderWidth: 1,
    borderColor: c.line,
    overflow: 'hidden',
  },
  ticket: { borderWidth: 1, borderRadius: 18, overflow: 'hidden', backgroundColor: '#14111B' },
  photo: { position: 'absolute', top: 0, bottom: 0, right: 0, width: '68%', height: '100%' },
})
