import { SceneModal } from './src/shell/SceneModal'
import { useRoom } from './src/shell/useRoom'
import { useEffect, useState, type ReactNode } from 'react'
import { ActivityIndicator, BackHandler, Platform, ScrollView, Text, View } from 'react-native'
import { SafeAreaProvider, SafeAreaView } from 'react-native-safe-area-context'
import { StatusBar } from 'expo-status-bar'
import { MotionRoot, useReducedMotion } from './src/motion'
import { SoundRoot } from './src/sound'
import { usePlayerSettings, useLaunchScreen } from './src/mobile/preferences'
import { Sequence, type Frame } from './src/shell/Cinema'
import { useFonts } from 'expo-font'
import {
  InstrumentSerif_400Regular,
  InstrumentSerif_400Regular_Italic,
} from '@expo-google-fonts/instrument-serif'
import Ionicons from '@expo/vector-icons/Ionicons'
import { useLibrary } from './src/game/useLibrary'
import { premiere, type Listing } from './src/story/catalog'
import { ShortFinale } from './src/shell/ShortFinale'
import { story as marlow } from './src/story'
import { Ambient, Button, c, Round, s } from './src/shell/common'
import { Cover } from './src/shell/Cover'
import { Investigation } from './src/shell/Investigation'
import { Finale, type FinaleScreen } from './src/shell/Finale'
import { Opening } from './src/shell/Opening'
import { Settings } from './src/shell/Settings'
import { filmFor } from './src/world/films'

type Scene = 'cover' | 'opening' | 'intro' | 'investigate' | FinaleScreen
const marlowIntro: Frame[] = [
  { image: 'curtain', stamp: marlow.date, lines: [marlow.intro[0]] },
  { image: 'house', stamp: '9:23 PM  ·  The Marlow', lines: [marlow.intro[1]] },
  { image: 'kitchen', stamp: '11:08 PM  ·  At home', lines: [marlow.intro[2]] },
]
// Reduced motion comes from the device as well as from our own setting.
function OpeningGate({ skip, children }: { skip: () => void; children: ReactNode }) {
  const still = useReducedMotion()
  useEffect(() => {
    if (still) skip()
  }, [still])
  return still ? null : children
}
function Episode() {
  const { game, listing, choose, ready: bookReady } = useLibrary()
  const story = listing.episode
  const original = listing === premiere
  const owner = story.people.find((p) => p.id === story.owner)!.name.split(' ')[0]
  const intro: Frame[] = original
    ? marlowIntro
    : story.intro.map((line, i) => ({
        image: listing.frames[i],
        stamp: [story.date, listing.venue, story.clock][i],
        lines: [line],
      }))
  const [launching, setLaunching] = useState(false)
  const { started, solved, ending, revealing } = game.state
  const [scene, go] = useState<Scene>('cover')
  const [menu, show] = useState<'menu' | 'reset' | 'briefing' | 'settings' | null>(null)
  const [board, setBoard] = useState(false)
  const { settings, active, change, ready: settingsReady } = usePlayerSettings()
  const { sound, still, haptics } = settings
  // Where to go when an opening ends. A replay returns to wherever it was started.
  const [after, setAfter] = useState<'intro' | 'cover'>('intro')
  const [directReel, setDirectReel] = useState(false)
  const [initialReel, reel] = useState(false)
  const toggleSound = () => change({ sound: !sound })
  const begin = () => {
    const played = settings.seen.includes(story.id)
    setAfter('intro')
    go(settings.openings === 'always' || (settings.openings === 'once' && !played) ? 'opening' : 'intro')
  }
  const investigate = (showReel = false, showBoard = false) => {
    setDirectReel(false)
    reel(showReel)
    setBoard(showBoard)
    go('investigate')
  }
  const [loaded, error] = useFonts({
    InstrumentSerif: InstrumentSerif_400Regular,
    InstrumentItalic: InstrumentSerif_400Regular_Italic,
    ...Ionicons.font,
  })
  const { wide } = useRoom()
  const popup = () => show('menu')
  const close = () => {
    show(null)
    go('cover')
  }
  const enter = () => {
    setDirectReel(false)
    if (ending !== null) go('ending')
    else if (!started) begin()
    else if (game.state.checkpoint) go(game.state.checkpoint.scene)
    else {
      investigate(false, !!revealing || solved === story.questions.length)
    }
  }
  function openListing(next: Listing) {
    if (next === listing) return enter()
    setLaunching(true)
    choose(next)
  }
  useEffect(() => {
    if (launching && bookReady) {
      setLaunching(false)
      enter()
    }
  }, [launching, bookReady])
  const back = () => {
    if (menu) {
      show(null)
      return true
    }
    if (scene === 'cover') return false
    if (scene === 'investigate') {
      if (board && !wide) setBoard(false)
      else popup()
    } else if (scene === 'accuse') {
      investigate(false, true)
    } else if (scene === 'opening') go(after)
    else if (scene === 'intro' || scene === 'ending') close()
    else popup()
    return true
  }
  useEffect(() => {
    if (Platform.OS !== 'android' || (scene === 'investigate' && (!board || wide))) return
    const sub = BackHandler.addEventListener('hardwareBackPress', back)
    return () => sub.remove()
  }, [scene, board, menu, wide])
  const ready = Boolean(loaded || error) && bookReady && settingsReady
  useLaunchScreen(ready)
  if (!ready || launching)
    return (
      <View style={[s.flex, s.center]}>
        <ActivityIndicator color={c.accent} />
      </View>
    )
  return (
    <MotionRoot still={still}>
      <SoundRoot
        film={filmFor[story.id]}
        levels={{ ...settings, on: sound }}
        haptics={haptics}
        scene={scene}
        paused={!!menu || !active}
        active={active}
      >
        <StatusBar style="light" hidden={scene === 'investigate' && !wide} />
        {scene === 'cover' ? (
          <Cover
            {...{ started, solved, sound, toggleSound }}
            finished={ending !== null}
            menu={popup}
            listing={listing}
            open={openListing}
            browse={choose}
          />
        ) : scene === 'opening' ? (
          <OpeningGate skip={() => go(after)}>
            <Opening
              listing={listing}
              paused={!!menu || !active}
              captioned={settings.captions}
              quality={settings.quality}
              done={() => {
                if (!settings.seen.includes(story.id)) change({ seen: [...settings.seen, story.id] })
                go(after)
              }}
            />
          </OpeningGate>
        ) : scene === 'intro' ? (
          <Sequence
            frames={intro}
            firstLabel={story.title}
            accent={listing.accent}
            finishLabel={'Open ' + owner + '’s phone'}
            done={() => {
              game.start()
              investigate()
            }}
            {...{ close, sound, toggleSound }}
          >
            <View
              style={{
                borderLeftWidth: 2,
                borderColor: listing.accent,
                paddingLeft: 14,
                gap: 5,
                marginVertical: 6,
              }}
            >
              <Text style={[s.eyebrow, { color: listing.accent }]}>First lead</Text>
              <Text style={s.para}>{listing.firstLead}</Text>
            </View>
          </Sequence>
        ) : scene === 'investigate' ? (
          <>
            {wide && <Ambient source={listing.wallpaper} />}
            <SafeAreaView style={s.flex}>
              <Investigation
                listing={listing}
                {...{ game, board, setBoard, initialReel }}
                menu={popup}
                menuOpen={!!menu}
                viewReel={() => {
                  setDirectReel(true)
                  go('ending')
                }}
                accuse={() => go(ending !== null ? 'ending' : 'accuse')}
              />
            </SafeAreaView>
          </>
        ) : !original ? (
          <ShortFinale
            key={scene}
            {...{ listing, game, scene, go, close, sound, toggleSound }}
            back={() => investigate(false, true)}
            menu={popup}
            revisit={() => investigate()}
          />
        ) : (
          <Finale
            key={scene}
            screen={scene}
            directReel={directReel}
            checkpoint={game.state.checkpoint}
            saveCheckpoint={(value) => game.dispatch({ type: 'checkpoint', value })}
            {...{ go, ending, back, close, sound, toggleSound }}
            menu={popup}
            projected={game.state.projected}
            revisit={() => investigate(!game.state.projected)}
            finish={(i) => {
              game.finish(i)
              go('ending')
            }}
          />
        )}
        {game.storageError && <Text style={[s.detail, { textAlign: 'center' }]}>{game.storageError}</Text>}
        <SceneModal
          transparent
          animationType={still ? 'none' : 'fade'}
          visible={!!menu}
          onRequestClose={() => show(null)}
        >
          <SafeAreaView style={[s.flex, { backgroundColor: '#09070BEF' }]}>
            <ScrollView contentContainerStyle={{ flexGrow: 1, justifyContent: 'center' }}>
              <View style={s.wrap}>
                <View style={s.between}>
                  <Text style={s.eyebrow}>Still Logged In</Text>
                  <Round icon="close" label="Close menu" onPress={() => show(null)} />
                </View>
                {menu === 'reset' ? (
                  <>
                    <Text style={s.title}>Start over?</Text>
                    <Text style={s.para}>
                      This will erase your pins, deductions and ending for {story.title} on this device.
                    </Text>
                    <Button label="Keep my progress" onPress={() => show(null)} />
                    <Button
                      label="Erase and restart"
                      outline
                      onPress={() => {
                        game.reset()
                        show(null)
                        begin()
                      }}
                    />
                  </>
                ) : menu === 'settings' ? (
                  <>
                    <Settings
                      settings={settings}
                      change={change}
                      replay={
                        scene === 'cover' && !still
                          ? () => {
                              show(null)
                              setAfter('cover')
                              go('opening')
                            }
                          : undefined
                      }
                    />
                    <Button label="Done" onPress={() => show('menu')} />
                  </>
                ) : menu === 'briefing' ? (
                  <>
                    <Text style={s.title}>The case</Text>
                    {story.intro.map((p, i) => (
                      <Text key={i} style={s.para}>
                        {p}
                      </Text>
                    ))}
                    <Text style={s.detail}>
                      Pin records on the phone. Choose the pair that answers the current question on the
                      evidence board, then tap Connect. If you get stuck, reveal one hint at a time. Each
                      deduction brings you closer to the final question.
                    </Text>
                    <Text style={s.detail}>
                      Pull down from the middle of the home screen to search, or tap the clock for unread
                      notifications. Open Contacts to follow one person across apps. Hold an app in the dock
                      for shortcuts. Swipe from the left edge to go back or up from the home bar to leave an
                      app.
                    </Text>
                    <Text style={s.detail}>
                      In Photos, swipe between pictures. Pinch or double-tap to zoom, then drag to inspect a
                      detail. Tap a picture to open it full screen.
                    </Text>
                    <Button label="Close" onPress={() => show(null)} />
                  </>
                ) : (
                  <>
                    <Text style={s.title}>{story.title}</Text>
                    <Text style={s.para}>{story.teaser}</Text>
                    <Text style={s.detail}>
                      {original
                        ? 'Contains family loss, murder and references to a fatal fire. '
                        : listing.genre + ' · ' + listing.minutes + '. '}
                      All characters and records are fictional. Progress saves on this device.
                    </Text>
                    <Button
                      label={scene === 'cover' ? (started ? 'Continue' : 'Begin story') : 'Return to story'}
                      icon="play"
                      onPress={() => {
                        show(null)
                        if (scene === 'cover') enter()
                      }}
                    />
                    <Button
                      label={sound ? 'Mute soundtrack' : 'Play soundtrack'}
                      outline
                      icon={sound ? 'volume-high-outline' : 'volume-mute-outline'}
                      onPress={toggleSound}
                    />
                    <Button
                      label="Settings"
                      icon="options-outline"
                      outline
                      onPress={() => show('settings')}
                    />
                    {ending !== null && scene === 'cover' && (
                      <Button
                        label={'Revisit ' + owner + '’s phone'}
                        icon="phone-portrait-outline"
                        onPress={() => {
                          show(null)
                          investigate()
                        }}
                        outline
                      />
                    )}
                    <Button
                      label="Case & how to play"
                      outline
                      icon="help-circle-outline"
                      onPress={() => show('briefing')}
                    />
                    {scene !== 'cover' && <Button label="Return to title" outline onPress={close} />}
                    {started && <Button label="Restart story" outline onPress={() => show('reset')} />}
                  </>
                )}
              </View>
            </ScrollView>
          </SafeAreaView>
        </SceneModal>
      </SoundRoot>
    </MotionRoot>
  )
}
export default function App() {
  return (
    <SafeAreaProvider style={{ backgroundColor: c.ink }}>
      <Episode />
    </SafeAreaProvider>
  )
}
