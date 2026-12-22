import { useRoom } from './useRoom'
import { useState } from 'react'
import { Library, storyAction } from './Library'
import { catalog, premiere, seaside, radio, type Listing } from '../story/catalog'
import { Pressable, ScrollView, StyleSheet, Text, View } from 'react-native'
import { LinearGradient } from 'expo-linear-gradient'
import Ionicons from '@expo/vector-icons/Ionicons'
import { SafeAreaView } from 'react-native-safe-area-context'
import { Still, Rain } from './Cinema'
import { Enter } from '../motion'
import { Button, c, Logo, Round, s, touch } from './common'

type CoverProps = {
  started: boolean
  solved: number
  finished: boolean
  open: (listing: Listing) => void
  browse: (listing: Listing) => void
  listing: Listing
  menu: () => void
  sound: boolean
  toggleSound: () => void
}
export function Cover({
  listing,
  browse,
  started,
  solved,
  finished,
  open,
  menu,
  sound,
  toggleSound,
}: CoverProps) {
  const story = listing.episode
  const original = listing === premiere
  const index = catalog.indexOf(listing)
  const { width, height } = useRoom()
  const compact = height < 715
  const wide = width >= 565 && width / height > 1.09
  const pad = wide ? Math.min(90, width * 0.07) : Math.min(width * 0.07, 40)
  const size = wide
    ? Math.min(146, height * 0.164, width * 0.112)
    : Math.min(106, width * 0.204, height * (compact ? 0.1 : 0.113))
  const progress = started && !finished
  const [library, setLibrary] = useState(false)
  return (
    <View style={[s.flex, { backgroundColor: c.deep }]}>
      <View style={StyleSheet.absoluteFill} key={story.id}>
        <Still name={wide && original ? 'night' : listing.artwork} />
        {original && <Rain />}
        {wide && (
          <LinearGradient
            style={StyleSheet.absoluteFill}
            start={{ x: 0, y: 0.5 }}
            end={{ x: 1, y: 0.5 }}
            colors={[c.deep, '#0D0A10bb', '#0D0A1000']}
            locations={[0, 0.22, 0.63]}
          />
        )}
      </View>
      <LinearGradient
        style={StyleSheet.absoluteFill}
        colors={
          wide
            ? ['#0D0A1077', '#0D0A1000', '#0D0A1000', '#0D0A10aa']
            : ['#0D0A10eb', '#0D0A1000', '#0D0A10bf', c.deep]
        }
        locations={wide ? [0, 0.24, 0.6, 1] : compact ? [0, 0.21, 0.47, 0.85] : [0, 0.25, 0.55, 0.9]}
      />
      <SafeAreaView style={s.flex}>
        <View style={[s.between, { paddingHorizontal: pad, paddingVertical: compact ? 9 : wide ? 25 : 14 }]}>
          <Logo />
          <View style={[s.row, { gap: 7 }]}>
            <Round
              label={sound ? 'Mute soundtrack' : 'Play soundtrack'}
              icon={sound ? 'volume-high-outline' : 'volume-mute-outline'}
              onPress={toggleSound}
            />
            <Round label="Story menu" icon="ellipsis-horizontal" onPress={menu} />
          </View>
        </View>
        <ScrollView
          contentContainerStyle={{
            flexGrow: 1,
            paddingHorizontal: pad,
            justifyContent: wide ? 'center' : 'flex-end',
            paddingTop: wide ? 8 : compact ? height * 0.08 : height * 0.18,
            paddingBottom: compact ? 16 : wide ? 60 : 30,
          }}
        >
          <Enter
            key={story.id}
            duration={480}
            y={20}
            style={{ maxWidth: wide ? Math.max(305, width * 0.44) : 490, alignItems: 'flex-start' }}
          >
            <View style={[s.between, { width: '100%', gap: 4 }]}>
              <Pressable
                accessibilityLabel="Story library"
                accessibilityRole="button"
                onPress={() => setLibrary(true)}
                style={(p) => [s.row, { gap: 8, minHeight: 44, marginBottom: wide ? 4 : 0 }, touch(p)]}
              >
                <Ionicons name="albums-outline" size={18} color={listing.accent} />
                <Text style={[s.eyebrow, { color: listing.accent, fontSize: 11, letterSpacing: 1.4 }]}>
                  Library · {catalog.length} stories
                </Text>
              </Pressable>
              <View style={[s.row, { gap: 0 }]}>
                {([-1, 1] as const).map((step) => (
                  <Pressable
                    key={step}
                    accessibilityRole="button"
                    accessibilityLabel={step === 1 ? 'Next story' : 'Previous story'}
                    onPress={() => browse(catalog[(index + catalog.length + step) % catalog.length])}
                    style={(p) => [s.center, { width: 44, height: 44 }, touch(p)]}
                  >
                    <Ionicons
                      name={step === 1 ? 'chevron-forward-circle-outline' : 'chevron-back-circle-outline'}
                      size={30}
                      color={c.paper}
                    />
                  </Pressable>
                ))}
              </View>
            </View>
            <Text
              accessibilityRole="header"
              style={{
                fontFamily: 'InstrumentSerif',
                fontSize: size,
                lineHeight: size * 0.98,
                letterSpacing: -size * 0.025,
                color: c.paper,
                paddingRight: 12,
                paddingBottom: size * 0.09,
              }}
            >
              {listing.title[0]}
              {'\n'}
              <Text style={{ fontFamily: 'InstrumentItalic', color: original ? c.paper : listing.accent }}>
                {listing.title[1]}
              </Text>
            </Text>
            <View style={[s.row, { gap: 9, marginTop: 8 }]}>
              <Ionicons
                name={
                  listing === radio
                    ? 'radio-outline'
                    : listing === seaside
                      ? 'mail-open-outline'
                      : 'film-outline'
                }
                size={17}
                color={c.quiet}
              />
              <Text style={s.detail}>
                {listing.number} · {listing.genre} · {listing.minutes}
              </Text>
            </View>
            <Text
              style={[
                s.para,
                {
                  maxWidth: 390,
                  fontSize: compact ? 16 : wide ? 20 : 17,
                  lineHeight: compact ? 21 : wide ? 30 : 24,
                  marginTop: compact ? 8 : wide ? 20 : 13,
                  marginBottom: compact ? 13 : wide ? 30 : 24,
                },
              ]}
            >
              {story.teaser}
            </Text>
            <Enter delay={140} duration={530} style={{ width: wide ? 242 : '100%' }}>
              <Button
                label={storyAction(started, finished)}
                icon={finished ? 'book-outline' : 'play'}
                accent={listing.accent}
                onPress={() => open(listing)}
              />
            </Enter>
            {progress && (
              <Text style={[s.detail, { marginTop: 12 }]}>
                {solved} of {story.questions.length} deductions made
              </Text>
            )}
          </Enter>
        </ScrollView>
      </SafeAreaView>
      {library && (
        <Library
          current={listing}
          close={() => setLibrary(false)}
          open={(selected) => {
            setLibrary(false)
            open(selected)
          }}
        />
      )}
    </View>
  )
}
