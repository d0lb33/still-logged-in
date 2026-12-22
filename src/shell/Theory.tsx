import { useRoom } from './useRoom'
import { SceneModal } from './SceneModal'
import { useState } from 'react'
import { Image, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native'
import { SafeAreaView } from 'react-native-safe-area-context'
import Ionicons from '@expo/vector-icons/Ionicons'
import { art } from '../art'
import { story } from '../story'
import { Conversation } from '../phone/MessageThread'
import { PhotoViewer } from '../phone/PhotoViewer'
import { Enter, useReducedMotion } from '../motion'
import { useCue } from '../sound'
import { Ambient, Button, c, s, touch } from './common'

// These notes are earned by opening the corresponding conversation on
// Maya’s phone or here. Jules never knows more than the player has seen.
const leads: Record<string, { chat: string; motive: string; complication: string }> = {
  sam: {
    chat: 'sam',
    motive: 'Maya was about to report the forgery. Sam could lose his career.',
    complication:
      'He sent her the receipt for the refund. Was he trying to put things right, or buying time?',
  },
  kit: {
    chat: 'kit',
    motive: 'One photo could cost Kit’s family their home.',
    complication: 'That photo came from Kit herself. If she wanted it buried, why give it to Maya?',
  },
  ruth: {
    chat: 'mom',
    motive: 'Mom filed a statement. She promised to clear Dad on live TV.',
    complication: 'Maya offered to read Mom’s words onstage. If they were working together, what went wrong?',
  },
}

type Props = {
  readIds: string[]
  onRead: (id: string) => void
  done: (id: string, record?: string) => void
}

export function Theory({ readIds, onRead, done }: Props) {
  const [pick, choose] = useState('')
  const [reading, showChat] = useState(false)
  const [image, inspect] = useState('')
  const person = story.people.find((p) => p.id === pick)
  const lead = leads[pick]
  const chat = lead && story.items.find((item) => item.id === lead.chat)
  const seen = chat && readIds.includes(chat.id)
  const { width, height } = useRoom()
  const wide = width >= 790 && height >= 620
  const still = useReducedMotion()
  const cue = useCue()
  const back = () => {
    if (reading) showChat(false)
    else if (person) choose('')
    else done('open')
  }
  const other = reading ? 'Back to notes' : 'Other suspects'

  return (
    <SceneModal visible animationType={still ? 'none' : 'fade'} onRequestClose={back}>
      <SafeAreaView style={[s.flex, { backgroundColor: c.deep }]}>
        <Ambient source="house" />
        <View style={[s.flex, { maxWidth: wide && !person ? 920 : 515, alignSelf: 'center', width: '100%' }]}>
          {/* Keep skip away from the preceding board’s bottom action row. A
            second tap there can only inspect a portrait, never close the prompt. */}
          <View style={[s.between, { paddingHorizontal: 16, paddingTop: 6 }]}>
            {person ? (
              <Pressable
                accessibilityRole="button"
                accessibilityLabel={other}
                onPress={back}
                style={(v) => [styles.nav, touch(v)]}
              >
                <Ionicons name="chevron-back" color={c.accent} size={18} />
                <Text style={styles.link}>{other}</Text>
              </Pressable>
            ) : (
              <Text style={s.eyebrow}>Jules’ notes</Text>
            )}
            {!person && (
              <Pressable
                accessibilityRole="button"
                accessibilityLabel="Keep an open mind"
                onPress={back}
                style={(v) => [styles.nav, touch(v)]}
              >
                <Text style={styles.link}>Keep an open mind</Text>
                <Ionicons name="arrow-forward" size={17} color={c.paper} />
              </Pressable>
            )}
            {person && (
              <Text style={[s.eyebrow, { flexShrink: 1 }]}>{reading ? 'Messages' : 'First impression'}</Text>
            )}
          </View>
          {reading && chat ? (
            <>
              <View
                style={[
                  s.flex,
                  { backgroundColor: '#101318', borderRadius: 18, marginHorizontal: 8, overflow: 'hidden' },
                ]}
              >
                <Conversation story={story} item={chat} inspect={inspect} />
                <View style={{ paddingHorizontal: 15, paddingVertical: 8 }}>
                  <Button label="Compare notes" onPress={back} />
                </View>
              </View>
              {!!image && <PhotoViewer title={chat.title} image={image} close={() => inspect('')} />}
            </>
          ) : (
            <ScrollView key={pick} contentContainerStyle={{ flexGrow: 1, justifyContent: 'center' }}>
              {!person || !chat ? (
                <View style={[s.wrap, { maxWidth: 920, padding: wide ? 24 : 16, gap: wide ? 19 : 12 }]}>
                  <Text style={[s.title, !wide && { fontSize: 38, lineHeight: 42 }]}>
                    Who do you suspect?
                  </Text>
                  <Text style={s.detail}>
                    Check their messages before you decide. You can still change your mind.
                  </Text>
                  <View style={{ flexDirection: wide ? 'row' : 'column', gap: 12 }}>
                    {story.suspects.map((id, i) => {
                      const p = story.people.find((v) => v.id === id)!
                      const note = leads[id]
                      const opened = readIds.includes(note.chat)
                      return (
                        <Enter key={id} delay={i * 65} y={14} style={wide ? s.flex : undefined}>
                          <Pressable
                            accessibilityRole="button"
                            accessibilityLabel={'Suspect ' + p.name}
                            accessibilityHint={opened ? note.motive : 'Conversation unread'}
                            onPress={() => {
                              cue('tap')
                              choose(id)
                            }}
                            style={(v) => [
                              styles.card,
                              { flexDirection: wide ? 'column' : 'row', flex: wide ? 1 : undefined },
                              touch(v),
                            ]}
                          >
                            <View
                              style={
                                wide
                                  ? { height: Math.min(243, height * 0.28) }
                                  : { width: width < 360 ? 66 : 86, minHeight: 102 }
                              }
                            >
                              <Image source={art[p.avatar!]} style={styles.crop} />
                            </View>
                            <View style={[!wide && s.flex, { padding: wide ? 16 : 11, gap: 4 }]}>
                              <View style={s.between}>
                                <Text style={[styles.name, { fontSize: wide ? 31 : 25 }]}>{p.name}</Text>
                                <Ionicons name="arrow-forward" size={17} color={c.accent} />
                              </View>
                              <Text style={{ color: c.accent, fontSize: 13 }}>{p.role.split(' · ')[0]}</Text>
                              {opened ? (
                                <Text style={[s.detail, { lineHeight: 19, marginTop: 3 }]}>
                                  {note.motive}
                                </Text>
                              ) : (
                                <View style={[s.row, { gap: 6, marginTop: 6 }]}>
                                  <Ionicons name="chatbubbles-outline" color="#A9CBFF" size={16} />
                                  <Text style={{ fontSize: 14, color: '#A9CBFF' }}>Unread messages</Text>
                                </View>
                              )}
                            </View>
                          </Pressable>
                        </Enter>
                      )
                    })}
                  </View>
                </View>
              ) : (
                <Enter style={[s.wrap, { gap: 15, padding: wide ? 24 : 16 }]}>
                  <Image
                    source={art[person.avatar!]}
                    style={{ height: Math.min(237, height * 0.26), width: '100%', borderRadius: 15 }}
                  />
                  <View style={{ gap: 2 }}>
                    <Text style={[s.title, { fontSize: 40, lineHeight: 44 }]}>{person.name}</Text>
                    <Text style={s.detail}>{person.role}</Text>
                  </View>
                  {seen ? (
                    <View style={{ gap: 13 }}>
                      <Text style={s.para}>{lead.motive}</Text>
                      <Text style={[s.para, styles.doubt]}>{lead.complication}</Text>
                    </View>
                  ) : (
                    <Text style={s.para}>
                      {chat.lines?.length} messages · Last message at {chat.time}
                    </Text>
                  )}
                  <Button
                    label="Read the conversation"
                    icon="chatbubbles-outline"
                    outline={!!seen}
                    onPress={() => {
                      cue('tap')
                      onRead(chat.id)
                      showChat(true)
                    }}
                  />
                  <Button
                    label={'Keep ' + person.name.split(' ')[0] + ' as a lead'}
                    outline={!seen}
                    onPress={() => done(person.id)}
                  />
                </Enter>
              )}
            </ScrollView>
          )}
        </View>
      </SafeAreaView>
    </SceneModal>
  )
}

const styles = StyleSheet.create({
  nav: { minHeight: 44, flexDirection: 'row', alignItems: 'center', gap: 5 },
  link: { fontSize: 14, fontWeight: '600', color: c.paper },
  card: {
    borderRadius: 16,
    overflow: 'hidden',
    backgroundColor: '#201A23',
    borderWidth: 1,
    borderColor: c.line,
  },
  crop: { position: 'absolute', width: '100%', height: '100%' },
  name: { fontFamily: 'InstrumentSerif', flexShrink: 1, color: c.paper },
  doubt: { borderLeftWidth: 2, borderLeftColor: c.accent, paddingLeft: 12 },
})
