import { useState } from 'react'
import { ScrollView, Text, View, Pressable, StyleSheet } from 'react-native'
import { SafeAreaView } from 'react-native-safe-area-context'
import Ionicons from '@expo/vector-icons/Ionicons'
import { LinearGradient } from 'expo-linear-gradient'
import type { useGame } from '../game'
import { radio, type Listing } from '../story/catalog'
import { Enter } from '../motion'
import { useCue } from '../sound'
import { Avatar } from '../phone/device'
import { Sequence, Still } from './Cinema'
import { Button, Round, c, s, touch } from './common'
import { useRoom } from './useRoom'
import type { FinaleScreen } from './Finale'

type Props = {
  listing: Listing
  scene: FinaleScreen
  game: ReturnType<typeof useGame>
  go: (scene: FinaleScreen) => void
  close: () => void
  back: () => void
  revisit: () => void
  menu: () => void
  sound: boolean
  toggleSound: () => void
}

export function ShortFinale({
  listing,
  scene,
  game,
  go,
  close,
  back,
  menu,
  revisit,
  sound,
  toggleSound,
}: Props) {
  const { episode: story, accent, venue, frames } = listing
  const { ending, checkpoint } = game.state
  const { height } = useRoom()
  const [choice, choose] = useState('')
  const [mistake, miss] = useState('')
  const cue = useCue()
  const broadcast = listing === radio
  function save(step: 'confession' | 'call', frame = 0) {
    game.dispatch({
      type: 'checkpoint',
      value: { suspect: story.culprit, scene: step, adjustment: 0, frame },
    })
  }
  function check() {
    if (choice !== story.culprit) {
      cue('miss')
      miss(choice)
      return
    }
    cue('solve')
    save('confession')
    go('confession')
  }
  const end = ending === null ? null : story.endings[ending]
  if (scene === 'ending' && end) {
    return (
      <Sequence
        {...{ sound, toggleSound, close, accent }}
        firstLabel={story.title}
        frames={end.paragraphs.map((p, i) => ({
          image: frames[(i + 1) % 3],
          stamp: i === 0 ? 'Afterward' : venue,
          title: i === 0 ? end.title : undefined,
          lines: [p],
        }))}
        finishLabel="Return to title"
        done={close}
      >
        <Button label="Revisit the phone" icon="phone-portrait-outline" outline onPress={revisit} />
      </Sequence>
    )
  }
  if (scene === 'confession') {
    return (
      <Sequence
        {...{ sound, toggleSound, accent }}
        firstLabel={story.title}
        initialIndex={Math.min(checkpoint?.frame ?? 0, story.solution.length - 1)}
        onFrame={(i) => save('confession', i)}
        frames={story.solution.map((line, i) => ({
          image: frames[(i + 2) % 3],
          stamp: venue,
          lines: [line],
        }))}
        finishLabel={broadcast ? 'Pick up the phone' : 'Go back to the pool'}
        close={back}
        done={() => {
          save('call')
          cue('message')
          go('call')
        }}
      />
    )
  }
  const deciding = scene === 'call'
  const compact = height < 675
  return (
    <View style={[s.flex, { backgroundColor: c.deep }]}>
      <View style={StyleSheet.absoluteFill}>
        <Still name={deciding ? frames[2] : listing.artwork} />
      </View>
      <LinearGradient colors={['#09091384', '#0B0C13DC', '#0B0911FA']} style={StyleSheet.absoluteFill} />
      <SafeAreaView style={s.flex}>
        <View style={[s.between, { paddingVertical: 6, paddingHorizontal: 16 }]}>
          <Round
            label={deciding ? 'Read again' : 'Review evidence'}
            icon="chevron-back"
            onPress={() => {
              if (!deciding) return back()
              save('confession', story.solution.length - 1)
              go('confession')
            }}
          />
          <Text style={[s.eyebrow, { color: accent }]}>{venue}</Text>
          <Round label="Story menu" icon="menu" onPress={menu} />
        </View>
        <ScrollView contentContainerStyle={{ flexGrow: 1, justifyContent: 'center' }}>
          <Enter style={[s.wrap, { gap: compact ? 12 : 16, padding: compact ? 16 : 23 }]}>
            {deciding ? (
              <>
                <Ionicons name={broadcast ? 'call' : 'mail-open'} size={30} color={accent} />
                {story.incoming.map((line, i) => (
                  <Enter key={line} delay={100 * i}>
                    <Text style={s.para}>{line}</Text>
                  </Enter>
                ))}
                <Text style={[s.title, { fontSize: 34, lineHeight: 38 }]}>{story.dilemma}</Text>
                {story.endings.map((e, i) => (
                  <Button
                    key={e.title}
                    accent={accent}
                    outline={!!i}
                    label={e.choice}
                    onPress={() => {
                      cue('switch')
                      game.finish(i)
                      go('ending')
                    }}
                  />
                ))}
              </>
            ) : (
              <>
                <Text style={[s.eyebrow, { color: accent }]}>Final question</Text>
                <Text style={[s.title, { fontSize: compact ? 35 : 46, lineHeight: compact ? 39 : 49 }]}>
                  {listing.finalQuestion}
                </Text>
                {story.suspects.map((id) => {
                  const p = story.people.find((person) => person.id === id)!
                  const selected = choice === id
                  return (
                    <Pressable
                      key={id}
                      accessibilityRole="button"
                      accessibilityLabel={p.name}
                      accessibilityState={{ selected }}
                      onPress={() => {
                        cue('tap')
                        miss('')
                        choose(id)
                      }}
                      style={(v) => [
                        s.row,
                        {
                          padding: 12,
                          borderRadius: 17,
                          borderWidth: 1,
                          borderColor: selected ? accent : c.line,
                          backgroundColor: selected ? accent + '21' : '#0E1018BE',
                        },
                        touch(v),
                      ]}
                    >
                      <Avatar story={story} from={id} fallback={p.name} size={42} />
                      <View style={s.flex}>
                        <Text style={[s.para, { fontWeight: '600' }]}>{p.name}</Text>
                        <Text style={s.detail}>{p.role}</Text>
                      </View>
                      <Ionicons
                        name={selected ? 'checkmark-circle' : 'ellipse-outline'}
                        size={23}
                        color={selected ? accent : c.quiet}
                      />
                    </Pressable>
                  )
                })}
                {mistake ? (
                  <Text accessibilityLiveRegion="polite" style={s.para}>
                    {story.rebuttals[mistake]}
                  </Text>
                ) : choice ? (
                  <Button label="Check my answer" icon="arrow-forward" accent={accent} onPress={check} />
                ) : null}
                <Button label="Review the board" outline onPress={back} />
              </>
            )}
          </Enter>
        </ScrollView>
      </SafeAreaView>
    </View>
  )
}
