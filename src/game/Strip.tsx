import { useState } from 'react'
import { Image, Pressable, StyleSheet, Text, View } from 'react-native'
import Ionicons from '@expo/vector-icons/Ionicons'
import { art } from '../art'
import { Enter } from '../motion'
import { PhotoViewer } from '../phone/PhotoViewer'
import { c, touch } from '../shell/common'

export function Strip({ confirmed = true }: { confirmed?: boolean }) {
  const [zoom, setZoom] = useState(false)
  const description = confirmed
    ? 'Four photographs of Kit and Sam in the lobby photo booth.'
    : 'All four show short hair, hoops and red eyeliner on the left, round glasses and a beard on the right. In the last two they kiss.'

  if (!art.strip) return null
  return (
    <Enter
      delay={confirmed ? 90 : 0}
      duration={confirmed ? 650 : 240}
      scale={0.94}
      y={-15}
      style={confirmed ? s.stripWrap : { width: '100%', maxWidth: 480, alignSelf: 'center' }}
    >
      <Pressable
        accessibilityRole="button"
        accessibilityLabel="Enlarge recovered photo strip"
        accessibilityHint={description}
        aria-describedby="strip-description"
        onPress={() => setZoom(true)}
        style={(p) => [s.print, touch(p)]}
      >
        <Text nativeID="strip-description" style={{ display: 'none' }}>
          {description}
        </Text>
        <View style={s.strip}>
          <Image
            source={art.strip}
            style={{ width: '100%', height: '100%' }}
            resizeMode="contain"
            accessible={false}
          />
        </View>
        <View style={s.zoom}>
          <Ionicons name="expand-outline" size={18} color={c.paper} />
        </View>
      </Pressable>
      {zoom && <PhotoViewer image="strip" title="Lobby photo booth" close={() => setZoom(false)} />}
    </Enter>
  )
}

const s = StyleSheet.create({
  stripWrap: { marginTop: 6, marginBottom: 18, alignSelf: 'center', width: '90%', maxWidth: 420 },
  print: { backgroundColor: '#F9EDD4', padding: 5, borderRadius: 2, transform: [{ rotate: '-1.75deg' }] },
  strip: { width: '100%', aspectRatio: 1.5, backgroundColor: c.ink },
  zoom: {
    position: 'absolute',
    right: 12,
    bottom: 12,
    width: 35,
    height: 35,
    borderRadius: 20,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: '#16111BCF',
  },
})
