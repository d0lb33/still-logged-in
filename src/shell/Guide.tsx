import { grabber, grabArea, useSheetDrag } from './useSheetDrag'
import { SceneModal } from './SceneModal'
import { useState } from 'react'
import { Animated, View, Pressable, Image, Text, ScrollView, StyleSheet } from 'react-native'
import Ionicons from '@expo/vector-icons/Ionicons'
import { SafeAreaView } from 'react-native-safe-area-context'
import { Enter, useReducedMotion } from '../motion'
import { art } from '../art'
import { nightShift } from '../story'
import { premiere, type Listing } from '../story/catalog'
import type { useGame } from '../game'
import { Avatar, apps, AppMark } from '../phone/device'
import { s, c, Round, Button, touch } from './common'
import { Focus } from './Projector'

type Props = {
  listing: Listing
  viewEnding: () => void
  game: ReturnType<typeof useGame>
  close: () => void
  inspect: (id: string) => void
  board: () => void
  initial: 'Help' | 'People' | 'Reel'
}
const bios: Record<string, [string, string]> = {
  maya: [
    'Maya runs the projectors. You’re looking at her spare phone, so the blue messages are hers.',
    'film',
  ],
  jules: [
    'You stayed home to look after Olive, Maya’s cat. You watched the Marlow’s final minutes online.',
    'siblings',
  ],
  ruth: ['Ruth owns the Marlow. She was supposed to take the last bow tonight.', 'mom'],
  sam: ['Sam runs sound. He and Maya have unfinished business.', 'sam'],
  kit: ['Kit manages the front of house. The last show means something different to her.', 'kit'],
  dan: ['You haven’t spoken to him since you were thirteen.', 'dad'],
}
export function Guide({ listing, game, viewEnding, close, inspect, board, initial }: Props) {
  const story = listing.episode
  const original = listing === premiere
  const tabs: Props['initial'][] = original ? ['Help', 'People', 'Reel'] : ['Help', 'People']
  const [tab, setTab] = useState(initial)
  const [links, showLinks] = useState(false)
  const { solved, readIds, hints, revealing, selected, pins, failed, projected } = game.state
  const q = story.questions[solved]
  const missing = nightShift.ids.findIndex((id) => !readIds.includes(id))
  const reel = original ? nightShift.ids.map((id) => story.items.find((i) => i.id === id)!) : []
  const open = (id: string) => {
    close()
    inspect(id)
  }
  const pending = story.items.filter((i) => (i.unlock ?? 0) <= solved && !readIds.includes(i.id))
  const unused = pins.filter((id) => !game.state.proofs.flat().includes(id))
  const first = pending.find((item) => (item.unlock ?? 0) === solved) ?? pending[0]
  const motion = useReducedMotion()
  const next = game.state.reconstructing
    ? {
        sync: 'Move the recording until the same sound lines up on both clocks. Help me align can place it for you.',
        access:
          'Find the trip that includes the fall. Start at 6 PM and follow each key through the handovers. Both steps offer hints.',
        splice:
          'Compare the two recordings. Tap the line that changed. Help me find the edit can walk you through it.',
        photo:
          'Compare the portraits with the print, then study the expressions in each frame. You can request help with either step.',
      }[q.reconstruction!]
    : game.state.ending !== null
      ? original
        ? 'Your ending is saved. Revisit your deductions or look for Maya’s lost film.'
        : 'Your ending is saved. You can reread it from the board.'
      : !q
        ? original
          ? 'Your evidence is ready. Revisit the six deductions, then choose who to accuse.'
          : 'Review your deductions on the board and answer the final question.'
        : revealing
          ? 'Read the connection you just made. Continue on the board to recover the next records.'
          : failed
            ? 'The board points out the gap. Keep the clue that fits and try a different partner.'
            : selected.length === 2
              ? 'You have a pair selected. Press Connect on the board to check the link.'
              : unused.length >= 2
                ? 'Try pairing two of your pins on the board. Use the eye beside a pin to reopen its source.'
                : unused.length
                  ? 'You have one new pin. Find a second record that supports it, then select both pins on the board.'
                  : !readIds.length
                    ? original
                      ? 'Start with Mom’s message. Pin anything worth keeping using the pin at the top of a record.'
                      : listing.firstLead
                    : !pending.length
                      ? 'You’ve read every available record. Use search to find a word shared by two accounts, then pin them.'
                      : 'Look for two sources that answer the question together. Read each one and tap Pin to case.'
  const sheet = useSheetDrag(close)
  return (
    <SceneModal visible animationType={motion ? 'none' : 'fade'} transparent onRequestClose={close}>
      <SafeAreaView style={[s.flex, s.center, { padding: 8, backgroundColor: '#06040BDA' }]}>
        <Enter
          scale={0.975}
          y={22}
          style={{
            width: '100%',
            maxWidth: 510,
            maxHeight: '98%',
          }}
        >
          <Animated.View
            style={[
              {
                flexShrink: 1,
                borderRadius: 25,
                borderWidth: 1,
                borderColor: c.line,
                backgroundColor: c.ink,
                overflow: 'hidden',
              },
              sheet.style,
            ]}
          >
            <View
              {...sheet.handlers}
              style={[s.between, grabArea, { paddingLeft: 20, paddingTop: 10, paddingRight: 12 }]}
            >
              <View style={grabber} />
              <Text style={[s.title, { fontSize: 34 }]}>Case guide</Text>
              <Round label="Close guide" icon="close" onPress={close} />
            </View>
            <View style={[s.row, { gap: 0, paddingHorizontal: 16 }]}>
              {tabs.map((t) => (
                <Pressable
                  key={t}
                  accessibilityRole="tab"
                  aria-selected={tab === t}
                  accessibilityState={{ selected: tab === t }}
                  accessibilityLabel={t}
                  onPress={() => setTab(t)}
                  style={(p) => [
                    s.center,
                    s.flex,
                    { minHeight: 47, borderBottomWidth: 2, borderColor: t === tab ? c.accent : c.line },
                    touch(p),
                  ]}
                >
                  <Text style={{ color: t === tab ? c.accent : c.quiet, fontWeight: '600' }}>
                    {t === 'Reel' ? 'Lost film' : t === 'Help' ? 'Next step' : t}
                  </Text>
                </Pressable>
              ))}
            </View>
            <ScrollView key={tab} contentContainerStyle={{ padding: 20, gap: 16 }}>
              {tab === 'Help' ? (
                <>
                  <Text style={s.eyebrow}>
                    Deduction {Math.min(solved + 1, story.questions.length)} of {story.questions.length}
                  </Text>
                  <Text style={g.lead}>{revealing ? q.title : (q?.prompt ?? listing.finalQuestion)}</Text>
                  <Text style={s.para}>{next}</Text>
                  {first && q && !revealing && (
                    <Pressable
                      accessibilityRole="button"
                      onPress={() => open(first.id)}
                      style={(p) => [s.row, g.tile, touch(p)]}
                    >
                      <AppMark app={first.app} size={36} />
                      <View style={s.flex}>
                        <Text style={s.detail}>
                          {apps[first.app].name} · {pending.length} unread on phone
                        </Text>
                        <Text style={s.para}>{first.title}</Text>
                      </View>
                      <Ionicons name="arrow-forward" size={18} color={c.paper} />
                    </Pressable>
                  )}
                  <Button
                    label="Open evidence board"
                    icon="git-network-outline"
                    onPress={() => {
                      close()
                      board()
                    }}
                  />
                  {q && !revealing && (
                    <>
                      {hints > 0 && <Text style={s.para}>{q.hints[hints - 1]}</Text>}
                      {hints < q.hints.length ? (
                        <Button
                          label={
                            hints === q.hints.length - 1
                              ? 'Reveal the clues'
                              : hints
                                ? 'Give me another hint'
                                : 'Give me a hint'
                          }
                          icon="bulb-outline"
                          outline
                          onPress={() => game.dispatch({ type: 'hint' })}
                        />
                      ) : (
                        [...new Set(q.solutions.flat())].map((id) => (
                          <Button
                            key={id}
                            label={'Open ' + story.items.find((i) => i.id === id)!.title}
                            outline
                            onPress={() => open(id)}
                          />
                        ))
                      )}
                    </>
                  )}
                  <Text style={s.detail}>
                    You can’t run out of time or lose a clue. Hints never change your ending.
                  </Text>
                  <Text style={s.eyebrow}>What happened</Text>
                  {story.intro.map((p) => (
                    <Text key={p} style={s.detail}>
                      {p}
                    </Text>
                  ))}
                </>
              ) : tab === 'People' ? (
                <>
                  {game.state.theory && game.state.theory !== 'open' && (
                    <Text style={s.detail}>
                      Your first suspect was {story.people.find((p) => p.id === game.state.theory)?.name}.{' '}
                      {solved < 6 ? 'Who else fits the evidence?' : 'How much has changed since then?'}
                    </Text>
                  )}
                  {story.people
                    .filter((p) => !original || p.id !== 'dan' || solved >= 3)
                    .map((p) => {
                      const available = story.items.filter((i) => (i.unlock ?? 0) <= solved)
                      const item = original
                        ? available.find((i) => i.id === bios[p.id]?.[1])
                        : (available.find((i) => i.from === p.id) ??
                          available.find((i) => i.lines?.some((l) => l.from === p.id)))
                      if (!item) return null
                      const note = original
                        ? bios[p.id][0]
                        : p.id === story.owner
                          ? 'The blue messages are from this phone.'
                          : undefined
                      return (
                        <Pressable
                          key={p.id}
                          accessibilityRole="button"
                          accessibilityLabel={'Read about ' + p.name}
                          onPress={() => open(item.id)}
                          style={(v) => [
                            s.row,
                            {
                              alignItems: 'flex-start',
                              borderBottomWidth: 1,
                              borderColor: c.line,
                              paddingBottom: 15,
                            },
                            touch(v),
                          ]}
                        >
                          <Avatar story={story} from={p.id} fallback={p.name} size={53} />
                          <View style={[s.flex, { gap: 4 }]}>
                            <Text style={g.lead}>{p.name}</Text>
                            <Text style={{ color: c.accent, fontSize: 13 }}>{p.role}</Text>
                            {note && <Text style={s.detail}>{note}</Text>}
                            <Text style={{ color: c.paper, fontWeight: '600', marginTop: 4 }}>
                              {apps[item.app].name} · {item.title} →
                            </Text>
                          </View>
                        </Pressable>
                      )
                    })}
                </>
              ) : (
                <>
                  <Text style={s.eyebrow}>
                    Film restoration · {reel.filter((i) => readIds.includes(i.id)).length} / 3
                  </Text>
                  <Text style={g.lead}>{nightShift.title}</Text>
                  {missing !== -1 ? (
                    <>
                      <Image source={art.stars} style={{ width: '100%', height: 122, borderRadius: 13 }} />
                      <Text style={s.para}>
                        Maya made a film for you. Find all three records and focus her projector to see the
                        extended cut at the end.
                      </Text>
                      {reel.map((item, i) => {
                        const seen = readIds.includes(item.id)
                        const locked = (item.unlock ?? 0) > solved
                        const accessible = !locked && (seen || links)
                        return (
                          <Pressable
                            key={item.id}
                            accessibilityRole="button"
                            disabled={!accessible}
                            accessibilityLabel={accessible ? 'Open ' + item.title : undefined}
                            onPress={() => open(item.id)}
                            style={(p) => [s.row, g.tile, touch(p)]}
                          >
                            <Ionicons
                              name={
                                locked ? 'lock-closed-outline' : seen ? 'checkmark-circle' : 'ellipse-outline'
                              }
                              size={21}
                              color={seen ? c.accent : c.quiet}
                            />
                            <Text style={[s.detail, s.flex, { color: locked ? c.quiet : c.paper }]}>
                              {locked
                                ? 'Available after deduction ' + item.unlock
                                : seen
                                  ? item.title
                                  : nightShift.hints[i]}
                            </Text>
                            {accessible && <Ionicons name="arrow-forward" size={18} color={c.quiet} />}
                          </Pressable>
                        )
                      })}
                      {!links &&
                        reel.some((item) => !readIds.includes(item.id) && (item.unlock ?? 0) <= solved) && (
                          <Button outline label="Show record links" onPress={() => showLinks(true)} />
                        )}
                    </>
                  ) : projected ? (
                    <>
                      <Text style={s.para}>
                        {game.state.ending !== null
                          ? 'Film restored. Maya’s extended cut is ready.'
                          : 'Film restored. You’ll see Maya’s extended cut after the case.'}
                      </Text>
                      <Image source={art.sky} style={{ borderRadius: 12, width: '100%', height: 145 }} />
                      <Button
                        label={game.state.ending !== null ? 'Watch extended cut' : 'Back to the case'}
                        onPress={game.state.ending !== null ? viewEnding : close}
                      />
                    </>
                  ) : (
                    <>
                      <Text style={s.para}>{nightShift.reveal}</Text>
                      <Text style={s.detail}>
                        {game.state.ending !== null
                          ? 'Restore the film to watch the extended cut now.'
                          : 'Restore the film to unlock the extended cut at the end of the case.'}
                      </Text>
                      <Focus done={() => game.dispatch({ type: 'project' })} />
                    </>
                  )}
                </>
              )}
            </ScrollView>
          </Animated.View>
        </Enter>
      </SafeAreaView>
    </SceneModal>
  )
}
const g = StyleSheet.create({
  lead: { fontFamily: 'InstrumentSerif', fontSize: 28, lineHeight: 32, color: c.paper },
  tile: { backgroundColor: '#FFF4DE0D', borderRadius: 15, padding: 13 },
})
