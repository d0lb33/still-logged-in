import { useRoom } from './useRoom'
import { useState } from 'react'
import { ScrollView, Text, View, StyleSheet } from 'react-native'
import { SafeAreaView } from 'react-native-safe-area-context'
import { Accusation } from './Accusation'
import type { CaseCheckpoint } from '../game/engine'
import { LinearGradient } from 'expo-linear-gradient'
import { story } from '../story'
import { NightSky } from './NightSky'
import { Enter } from '../motion'
import { useCue } from '../sound'
import { Button, c, Fade, Round, s } from './common'
import { Sequence, type Frame, Still, Pulse } from './Cinema'

export type FinaleScreen = 'accuse' | 'confession' | 'ring' | 'call' | 'ending'
const scene = story.solution
const confession: Frame[] = [
  { image: 'booth', stamp: 'Files delivered', title: 'The confession', lines: scene.slice(0, 2) },
  { image: 'call', stamp: 'Mom  ·  Connected', lines: scene.slice(2, 4) },
  { image: 'call', stamp: 'Mom  ·  Connected', lines: scene.slice(4, 6) },
  { image: 'call', stamp: 'Mom  ·  Connected', lines: scene.slice(6, 7), hold: 700 },
  { image: 'house', stamp: 'Call ended', lines: scene.slice(7) },
]
function epilogue(index: number): Frame[] {
  const end = story.endings[index]
  const image = index ? 'inside' : 'outside'
  const frames: Frame[] = [
    { image: 'locket', stamp: 'Epilogue', title: end.title, lines: end.paragraphs.slice(0, 2) },
    { image, stamp: index ? 'The hearing' : 'March  ·  The Marlow', lines: end.paragraphs.slice(2, 4) },
    { image, stamp: 'One more reel', lines: end.paragraphs.slice(4) },
  ]
  return frames
}
type Props = {
  checkpoint: CaseCheckpoint | null
  saveCheckpoint: (value: CaseCheckpoint) => void
  screen: FinaleScreen
  go: (screen: FinaleScreen) => void
  finish: (index: number) => void
  ending: number | null
  projected: boolean
  directReel?: boolean
  revisit: () => void
  close: () => void
  back: () => void
  menu: () => void
  sound: boolean
  toggleSound: () => void
}
export function Finale({
  checkpoint,
  saveCheckpoint,
  screen,
  go,
  finish,
  ending,
  projected,
  directReel = false,
  revisit,
  close,
  back,
  menu,
  sound,
  toggleSound,
}: Props) {
  const { width } = useRoom()
  const [reel, showReel] = useState(directReel)
  const [resume, setResume] = useState(0)
  const cue = useCue()
  const sceneControls = { firstLabel: story.title, sound, toggleSound }
  const progress = (scene: CaseCheckpoint['scene'], frame = 0) => {
    if (checkpoint) saveCheckpoint({ ...checkpoint, scene, frame })
    go(scene)
  }
  if (screen === 'confession')
    return (
      <Sequence
        {...sceneControls}
        close={() => progress('accuse')}
        initialIndex={
          checkpoint?.scene === 'confession' ? Math.min(checkpoint.frame, confession.length - 1) : 0
        }
        onFrame={(frame) => progress('confession', frame)}
        frames={confession}
        finishLabel="Continue"
        done={() => progress('ring')}
      />
    )
  if (screen === 'ending') {
    if (reel)
      return (
        <NightSky
          ending={ending ?? 0}
          projected={projected}
          sound={sound}
          toggleSound={toggleSound}
          back={() => {
            setResume(2)
            showReel(false)
          }}
          revisit={revisit}
          close={close}
        />
      )
    return (
      <Sequence
        {...sceneControls}
        initialIndex={resume}
        close={close}
        frames={epilogue(ending ?? 0)}
        done={() => {
          cue('projector')
          showReel(true)
        }}
        finishLabel="Watch the night shift"
      />
    )
  }
  return (
    <Fade>
      <Still name={screen === 'accuse' ? 'house' : 'kitchen'} dim={screen === 'accuse' ? 0.74 : 0.62} />
      <LinearGradient style={StyleSheet.absoluteFill} colors={['#08051175', '#0D0A1011', '#0D0A10ED']} />
      <SafeAreaView style={s.flex}>
        <View
          style={[
            s.between,
            { paddingHorizontal: 18, paddingVertical: 9, width: '100%', maxWidth: 1100, alignSelf: 'center' },
          ]}
        >
          {screen === 'accuse' ? (
            <Round label="Back" icon="arrow-back" onPress={back} />
          ) : (
            <Round label="Story menu" icon="menu" onPress={menu} />
          )}
          <Text style={{ fontFamily: 'InstrumentItalic', fontSize: 22, color: c.paper }}>{story.title}</Text>
          <Round
            label={sound ? 'Mute soundtrack' : 'Play soundtrack'}
            icon={sound ? 'volume-high-outline' : 'volume-mute-outline'}
            onPress={toggleSound}
          />
        </View>
        {screen === 'accuse' ? (
          <Accusation checkpoint={checkpoint} update={saveCheckpoint} send={() => progress('confession')} />
        ) : (
          <ScrollView contentContainerStyle={{ flexGrow: 1, justifyContent: 'center' }}>
            <View style={s.wrap}>
              {screen === 'ring' ? (
                <>
                  <View style={[s.center, { gap: 22, marginBottom: 4 }]}>
                    <Text style={s.eyebrow}>Incoming call</Text>
                    <View
                      style={[
                        s.center,
                        { width: 88, height: 88, borderRadius: 44, backgroundColor: '#473244' },
                      ]}
                    >
                      <Pulse size={88} />
                      <Text style={{ fontFamily: 'InstrumentSerif', fontSize: 42, color: c.paper }}>DV</Text>
                    </View>
                    <Text style={s.title}>Daniel Vale</Text>
                  </View>
                  {story.incoming.map((p, i) => (
                    <Enter key={p} delay={i * 300 + 200}>
                      <Text style={s.para}>{p}</Text>
                    </Enter>
                  ))}
                  <Button label="Answer" icon="call" onPress={() => progress('call')} />
                </>
              ) : (
                <>
                  <Text style={s.eyebrow}>Daniel Vale · Connected</Text>
                  <Text
                    style={[
                      s.title,
                      {
                        fontSize: width < 420 ? 38 : 48,
                        lineHeight: width < 420 ? 44 : 54,
                        marginBottom: 14,
                      },
                    ]}
                  >
                    {story.dilemma}
                  </Text>
                  {story.endings.map((e, i) => (
                    <Enter key={i} delay={100}>
                      <Button label={e.choice} outline onPress={() => finish(i)} />
                    </Enter>
                  ))}
                </>
              )}
            </View>
          </ScrollView>
        )}
      </SafeAreaView>
    </Fade>
  )
}
