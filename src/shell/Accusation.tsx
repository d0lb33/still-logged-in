import { useRoom } from './useRoom'
import { useRef, useState } from 'react'
import { Image, Pressable, ScrollView, StyleSheet, Text, View, Platform } from 'react-native'
import Ionicons from '@expo/vector-icons/Ionicons'
import { LinearGradient } from 'expo-linear-gradient'
import type { CaseCheckpoint } from '../game/engine'
import { art } from '../art'
import { story } from '../story'
import { closure, adjustTime, drift, suspicion } from '../story/lastReceipt'
import { useCue } from '../sound'
import { Enter } from '../motion'
import { Button, Round, c, s, touch } from './common'
import { PhotoViewer } from '../phone/PhotoViewer'

type Props = {
  checkpoint: CaseCheckpoint | null
  update: (value: CaseCheckpoint) => void
  send: () => void
}
const people = story.suspects.map((id) => story.people.find((p) => p.id === id)!)
const nameOf = (id: string) => people.find((p) => p.id === id)!.name
const butter = '#FFE7BE'
const charcoal = '#2F1E1B'
const stamp = '#87422A'
const amber = '#FFC57D'
const full = { width: '100%', height: '100%' } as const
const mono = Platform.select({ ios: 'Menlo', android: 'monospace', default: 'monospace' })

// A first pick is intentionally reversible. The late receipt is identical
// for everyone and the clock never signals that a name is right or wrong.
export function Accusation({ checkpoint, update, send }: Props) {
  const { width, height } = useRoom()
  const wide = width >= 752 && height >= 480
  const [draft, setDraft] = useState(checkpoint?.suspect ?? '')
  const [choosing, pick] = useState(!checkpoint)
  const [mistake, fail] = useState('')
  const [help, hint] = useState(0)
  const [zoom, showZoom] = useState(false)
  const cue = useCue()
  const scroll = useRef<React.ComponentRef<typeof ScrollView>>(null)
  const adjust = checkpoint?.adjustment ?? 0
  const suspect = checkpoint?.suspect ?? ''
  const compact = width < 360 || height < 690
  const select = (id: string) => {
    setDraft(id)
    cue('tap')
  }
  if (choosing || !checkpoint)
    return (
      <>
        <ScrollView contentContainerStyle={styles.center}>
          <View style={[styles.wrap, { maxWidth: wide ? 910 : 510, gap: compact ? 10 : 16 }]}>
            <Text style={s.eyebrow}>The accusation</Text>
            <Text
              style={[
                s.title,
                { fontSize: wide ? 62 : compact ? 35 : 43, lineHeight: wide ? 67 : compact ? 40 : 48 },
              ]}
            >
              Who killed Maya?
            </Text>
            <Text style={s.detail}>
              One visitor. Three people with access. Choose whose story you want to test.
            </Text>
            <View style={{ flexDirection: wide ? 'row' : 'column', gap: 10 }}>
              {people.map((p, i) => {
                const active = draft === p.id
                return (
                  <Enter key={p.id} y={12} delay={i * 75} style={wide ? s.flex : undefined}>
                    <Pressable
                      accessibilityRole="radio"
                      aria-checked={active}
                      accessibilityState={{ checked: active }}
                      accessibilityLabel={p.name}
                      onPress={() => select(p.id)}
                      style={(v) => [
                        styles.person,
                        {
                          flexDirection: wide ? 'column' : 'row',
                          borderColor: active ? amber : c.line,
                          backgroundColor: active ? '#352627' : '#1D161F',
                        },
                        touch(v),
                      ]}
                    >
                      <View
                        style={
                          wide
                            ? { width: '100%', height: Math.min(224, height * 0.24) }
                            : { width: compact ? 66 : 84, minHeight: 85 }
                        }
                      >
                        <Image source={art[p.avatar!]} style={[StyleSheet.absoluteFill, full]} />
                        <LinearGradient
                          colors={['transparent', '#160F18A8']}
                          style={StyleSheet.absoluteFill}
                        />
                      </View>
                      <View style={[!wide && s.flex, { gap: 4, padding: wide ? 15 : 10 }]}>
                        <View style={s.between}>
                          <Text
                            style={{
                              fontFamily: 'InstrumentSerif',
                              fontSize: wide ? 31 : 25,
                              color: c.paper,
                            }}
                          >
                            {p.name}
                          </Text>
                          <Ionicons
                            color={active ? amber : c.quiet}
                            size={20}
                            name={active ? 'checkmark-circle' : 'ellipse-outline'}
                          />
                        </View>
                        <Text style={[s.detail, { lineHeight: 19 }]}>{suspicion[p.id][0]}</Text>
                      </View>
                    </Pressable>
                  </Enter>
                )
              })}
            </View>
          </View>
        </ScrollView>
        <View style={[styles.foot, { maxWidth: wide ? 900 : 514 }]}>
          {draft ? (
            <Enter key={draft} y={4} style={{ gap: 12 }}>
              <Text style={[s.detail, { textAlign: 'center', color: amber }]}>{suspicion[draft][1]}</Text>
              <Button
                label="Test my case"
                icon="finger-print-outline"
                onPress={() => {
                  cue('message')
                  update({ scene: 'accuse', suspect: draft, adjustment: adjust, frame: 0 })
                  pick(false)
                  fail('')
                }}
              />
            </Enter>
          ) : (
            <Text style={[s.detail, { textAlign: 'center', paddingVertical: 12 }]}>
              You can change your mind before sending the files.
            </Text>
          )}
        </View>
      </>
    )
  function change(next: number) {
    cue('tap')
    fail('')
    update({ scene: 'accuse', suspect, adjustment: Math.max(-15, Math.min(15, next)), frame: 0 })
  }
  const check = () => {
    if (adjust !== drift) {
      cue('miss')
      fail(
        'The two stamps record one instant. Apply the difference to all four flashes before you send the file.',
      )
    } else if (suspect !== story.culprit) {
      cue('miss')
      fail(story.rebuttals[suspect])
    } else {
      cue('solve')
      send()
    }
  }
  const receipt = (
    <Enter style={[{ gap: 11 }, wide && s.flex]} y={-18} duration={410}>
      <Text style={[s.eyebrow, { color: amber }]}>New mail · Four for a Dollar</Text>
      <Text style={[s.title, { fontSize: wide ? 48 : 34, lineHeight: wide ? 51 : 38 }]}>
        One last receipt
      </Text>
      <Text style={[s.detail, { color: c.paper }]}>
        “Found this in my coat. When I close the booth, both clocks stamp the slip at once. The card reader
        gets its time from the bank.”
      </Text>
      <View style={styles.thermal}>
        <Text style={[styles.type, { fontWeight: '700', color: stamp }]}>
          BOOTH {closure.booth} / SESSION {closure.session} / CLOSE
        </Text>
        <View style={styles.row}>
          {[
            ['CAMERA', closure.camera],
            ['BANK  ·  LOCAL', closure.terminal],
          ].map(([title, value]) => (
            <View key={title} style={{ gap: 3 }}>
              <Text style={styles.type}>{title}</Text>
              <Text style={[styles.digits, { color: charcoal, fontSize: compact ? 19 : 23 }]}>{value}</Text>
            </View>
          ))}
        </View>
        <View style={{ flexDirection: 'row', justifyContent: 'space-between', marginHorizontal: -6 }}>
          {Array.from({ length: 26 }, (_, i) => (
            <View
              key={i}
              style={{ width: 6, height: 6, backgroundColor: '#18121C', transform: [{ rotate: '45deg' }] }}
            />
          ))}
        </View>
      </View>
    </Enter>
  )
  const photos = (
    <Enter style={[{ gap: 10 }, wide && s.flex]} y={8} duration={360}>
      <View style={s.between}>
        <Text style={s.eyebrow}>
          Film {closure.file}
          {width >= 425 && ' · Booth ' + closure.booth}
        </Text>
        {help < 2 && (
          <Pressable
            accessibilityRole="button"
            accessibilityLabel={help ? 'Set time for me' : 'Help with the clocks'}
            onPress={() => {
              if (help === 1) change(drift)
              hint(help + 1)
              requestAnimationFrame(() => scroll.current?.scrollToEnd({ animated: false }))
            }}
            style={(v) => [s.row, { gap: 4, minHeight: 40 }, touch(v)]}
          >
            <Ionicons name="bulb-outline" color={amber} size={16} />
            <Text style={s.detail}>{help ? 'Set time for me' : 'Hint'}</Text>
          </Pressable>
        )}
        <Pressable
          accessibilityRole="button"
          accessibilityLabel="Enlarge recovered photo strip"
          onPress={() => showZoom(true)}
          style={(v) => [s.row, { gap: 6, minHeight: 36 }, touch(v)]}
        >
          <Ionicons name="expand-outline" size={15} color={c.paper} />
          {width >= 360 && <Text style={s.detail}>Enlarge</Text>}
        </Pressable>
      </View>
      <Pressable
        accessibilityRole="button"
        accessibilityLabel="View contact sheet"
        onPress={() => showZoom(true)}
        style={(v) => [styles.strip, touch(v)]}
      >
        {closure.exposures.map((t, i) => (
          <View key={t} style={s.flex}>
            <View style={{ width: '100%', aspectRatio: 1.23, overflow: 'hidden' }}>
              <Image
                accessible={false}
                source={art.strip}
                style={{
                  position: 'absolute',
                  width: '200%',
                  height: '200%',
                  left: i % 2 ? '-100%' : '0%',
                  top: i > 1 ? '-100%' : '0%',
                }}
              />
            </View>
            <Text
              numberOfLines={1}
              adjustsFontSizeToFit
              style={[
                styles.digits,
                { fontSize: width < 355 ? 11 : 13, textAlign: 'center', paddingVertical: 6 },
              ]}
            >
              {adjustTime(t, adjust)}
            </Text>
          </View>
        ))}
      </Pressable>
      <Text style={[s.detail, { color: c.paper }]}>
        Set the four pictures to local time. The glass broke at {closure.fall}. The stairs take a minute each
        way.
      </Text>
      <View style={[s.between, { gap: 4 }]}>
        <Round label="Subtract a minute" icon="remove" onPress={() => change(adjust - 1)} />
        <View style={s.center}>
          <Text style={[styles.digits, { fontSize: 18, color: amber }]} accessibilityLiveRegion="polite">
            {adjust > 0 ? '+' : ''}
            {adjust} min
          </Text>
          <Text style={{ color: c.quiet, fontSize: 12 }}>Camera adjustment</Text>
        </View>
        <Round label="Add a minute" icon="add" onPress={() => change(adjust + 1)} />
      </View>
      {help > 0 && (
        <Text style={s.detail}>
          {help === 1
            ? 'At closing time, which clock was behind? Move the photo times by that many minutes.'
            : 'The bank was seven minutes ahead of the booth. Add seven minutes to the pictures. Who was upstairs when the glass broke?'}
        </Text>
      )}
    </Enter>
  )
  return (
    <>
      <ScrollView ref={scroll} contentContainerStyle={styles.center}>
        <View
          style={[
            styles.wrap,
            wide
              ? { maxWidth: 930, flexDirection: 'row', gap: 42, alignItems: 'center' }
              : { maxWidth: 520, gap: 4 },
          ]}
        >
          {receipt}
          {photos}
        </View>
      </ScrollView>
      <View style={[styles.foot, { maxWidth: wide ? 820 : 520 }]}>
        {!!mistake && (
          <Text style={[s.detail, { color: amber }]} accessibilityLiveRegion="assertive">
            {mistake}
          </Text>
        )}
        <View style={[s.row, { gap: 5 }]}>
          {people.map((p) => (
            <Pressable
              key={p.id}
              accessibilityRole="radio"
              aria-checked={p.id === suspect}
              accessibilityState={{ checked: p.id === suspect }}
              accessibilityLabel={p.name}
              onPress={() => {
                select(p.id)
                fail('')
                update({ ...checkpoint, suspect: p.id })
              }}
              style={(v) => [
                s.flex,
                s.center,
                styles.select,
                p.id === suspect && { backgroundColor: '#402E2B', borderColor: amber },
                touch(v),
              ]}
            >
              <Image source={art[p.avatar!]} style={{ width: 26, height: 26, borderRadius: 13 }} />
              <Text style={{ color: p.id === suspect ? amber : c.paper, fontSize: 14, fontWeight: '600' }}>
                {p.name.split(' ')[0]}
              </Text>
            </Pressable>
          ))}
        </View>
        <View style={[s.row, { gap: 8 }]}>
          <Round icon="people-outline" label="Review suspects" onPress={() => pick(true)} />
          <View style={s.flex}>
            <Button label={'Accuse ' + nameOf(suspect)} onPress={check} icon="paper-plane-outline" />
          </View>
        </View>
      </View>
      {zoom && <PhotoViewer image="strip" title="Lobby photo booth" close={() => showZoom(false)} />}
    </>
  )
}
const styles = StyleSheet.create({
  center: { flexGrow: 1, justifyContent: 'center' },
  wrap: { alignSelf: 'center', width: '100%', paddingHorizontal: 16, paddingTop: 6, paddingBottom: 12 },
  person: { overflow: 'hidden', borderRadius: 14, borderWidth: 1 },
  foot: {
    alignSelf: 'center',
    width: '100%',
    paddingHorizontal: 14,
    paddingVertical: 10,
    borderTopWidth: 1,
    borderColor: c.line,
    backgroundColor: '#130E17EB',
    gap: 8,
  },
  thermal: {
    backgroundColor: butter,
    paddingHorizontal: 16,
    paddingTop: 14,
    overflow: 'hidden',
    gap: 9,
    transform: [{ rotate: '-0.8deg' }],
  },
  type: { fontFamily: mono, fontSize: 11, letterSpacing: 0.5, color: charcoal },
  row: { ...s.between, paddingTop: 9, borderTopWidth: 1, borderColor: '#A5805A', borderStyle: 'dashed' },
  digits: { fontFamily: mono, fontVariant: ['tabular-nums'], color: butter, fontWeight: '600' },
  strip: {
    flexDirection: 'row',
    paddingTop: 5,
    paddingHorizontal: 5,
    backgroundColor: '#0C090B',
    gap: 4,
    borderRadius: 5,
    borderWidth: 1,
    borderColor: '#514045',
  },
  select: {
    borderWidth: 1,
    borderColor: c.line,
    minHeight: 45,
    borderRadius: 13,
    flexDirection: 'row',
    gap: 7,
  },
})
