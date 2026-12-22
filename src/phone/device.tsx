import Ionicons from '@expo/vector-icons/Ionicons'
import { LinearGradient } from 'expo-linear-gradient'
import { useState } from 'react'
import { Image, type ImageProps, Platform, Pressable, StyleSheet, Text, View } from 'react-native'
import { art } from '../art'
import type { AppId, Item, Story } from '../model'

export const ink = '#101318'
export const paper = '#F6F6F9'
export const muted = '#A8ADB8'
export const divider = '#30343B'
export const blue = '#74B8FF'

type AppDesign = { name: string; colors: [string, string]; accent: string }
export const apps: Record<AppId, AppDesign> = {
  messages: { name: 'Messages', colors: ['#69E882', '#0BB566'], accent: blue },
  photos: { name: 'Photos', colors: ['#FFF', '#EAEAEF'], accent: '#EAA1D2' },
  mail: { name: 'Mail', colors: ['#0567EF', '#56C9FF'], accent: '#6BC5FF' },
  notes: { name: 'Notes', colors: ['#FFF', '#F5F2E8'], accent: '#F5C44D' },
  feed: { name: 'Loop', colors: ['#5D41E9', '#E33D84'], accent: '#CAA4FF' },
  audio: { name: 'Memos', colors: ['#363337', '#15111B'], accent: '#FE7C78' },
}

export const appIds = Object.keys(apps) as AppId[]

// Preserve the frame between the first paint and bitmap decode. RN Web can
// serve cached assets whose load event carries no dimensions.
const framing: Record<string, number> = {
  tidePool: 3 / 4,
  tideSea: 3 / 4,
  signalTower: 3 / 4,
  tideKey: 4 / 3,
  signalStudio: 4 / 3,
  signalTape: 4 / 3,
  house: 3 / 2,
  strip: 3 / 2,
  sky: 3 / 2,
  night: 1672 / 941,
  marquee: 2 / 3,
  booth: 2 / 3,
}
export function useAspectRatio(name: string) {
  const source = art[name]
  const [ratio, setRatio] = useState(() => {
    if (source && typeof source === 'object' && 'width' in source && source.width && source.height)
      return source.width / source.height
    return framing[name] ?? 0.8
  })
  const loaded: ImageProps['onLoad'] = (e) => {
    if (Platform.OS === 'web') {
      // React Native Web sends the image element's DOM load event.
      const img = ((e.nativeEvent as unknown as Event)?.target ?? e.target) as HTMLImageElement | null
      if (img?.naturalHeight) setRatio(img.naturalWidth / img.naturalHeight)
    } else {
      const { width, height } = e.nativeEvent.source
      if (height) setRatio(width / height)
    }
  }
  return { ratio, loaded }
}

export const clean = (text: string) => text.toLowerCase().replace(/[’‘]/g, "'")
export const person = (story: Story, from?: string) => story.people.find((p) => p.id === from)
export const byline = (story: Story, from?: string) => person(story, from)?.name ?? from ?? ''
export function involves(story: Story, item: Item, id: string) {
  return (
    item.from === id ||
    item.lines?.some((l) => l.from === id) ||
    item.from?.split(' • ')[0] === byline(story, id)
  )
}

export function preview(item: Item) {
  const line = item.lines?.[item.lines.length - 1]
  const text = item.app === 'messages' ? line?.text || item.body : item.body || line?.text
  return (text || (line?.image ? 'Photo' : '')).replace(/\s+/g, ' ').trim()
}

export function Avatar({
  story,
  from,
  fallback,
  size = 44,
}: {
  story: Story
  from?: string
  fallback: string
  size?: number
}) {
  const contact = person(story, from)
  const name = byline(story, from) || fallback
  const initials = name
    .split('•')[0]
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((s) => s[0])
    .join('')
    .toUpperCase()
  const circle = { width: size, height: size, borderRadius: size / 2 }
  const palette: [string, string][] = [
    ['#907A8B', '#554055'],
    ['#738F9D', '#3A5066'],
    ['#8F7D73', '#5B4E44'],
    ['#7F9789', '#365453'],
    ['#A5817D', '#754D55'],
  ]
  return contact?.avatar && art[contact.avatar] ? (
    <Image source={art[contact.avatar]} style={circle} />
  ) : (
    <LinearGradient
      colors={palette[name.charCodeAt(0) % palette.length] ?? palette[0]}
      style={[circle, styles.center]}
    >
      <Text style={{ color: '#fff', fontWeight: '600', fontSize: size * 0.37 }}>{initials}</Text>
    </LinearGradient>
  )
}

const flower = ['#FC4C58', '#FF8E21', '#EFC813', '#76BE31', '#1CBC93', '#198DDE', '#774DCC', '#DE4FA9']
export function AppMark({ app, size = 54 }: { app: AppId; size?: number }) {
  return (
    <LinearGradient
      colors={apps[app].colors}
      style={[styles.center, { width: size, height: size, borderRadius: size * 0.245, overflow: 'hidden' }]}
    >
      {app === 'messages' && <Ionicons name="chatbubble" size={size * 0.67} color="white" />}
      {app === 'mail' && <Ionicons name="mail" size={size * 0.79} color="white" />}
      {app === 'feed' && (
        <Ionicons
          name="infinite"
          size={size * 0.78}
          color="white"
          style={{ transform: [{ rotate: '-30deg' }] }}
        />
      )}
      {app === 'photos' &&
        flower.map((color, i) => (
          <View
            key={color}
            style={[
              StyleSheet.absoluteFill,
              { alignItems: 'center', transform: [{ rotate: i * 45 + 'deg' }] },
            ]}
          >
            <View
              style={{
                marginTop: size * 0.09,
                backgroundColor: color,
                opacity: 0.81,
                width: size * 0.245,
                height: size * 0.4,
                borderRadius: size,
              }}
            />
          </View>
        ))}
      {app === 'notes' && (
        <>
          <LinearGradient colors={['#FFDC5A', '#F7B828']} style={{ width: '100%', height: '30%' }} />
          <View style={{ width: '100%', flex: 1, justifyContent: 'space-evenly' }}>
            {[1, 2, 3, 4].map((n) => (
              <View key={n} style={{ height: 1, backgroundColor: '#C9C7C0' }} />
            ))}
          </View>
        </>
      )}
      {app === 'audio' && (
        <View style={styles.row}>
          {[0.12, 0.25, 0.42, 0.18, 0.32, 0.72, 0.38, 0.23, 0.51, 0.3, 0.17].map((height, i) => (
            <View
              key={i}
              style={{
                height: size * height,
                width: size * 0.04,
                marginHorizontal: size * 0.016,
                borderRadius: 3,
                backgroundColor: i > 2 && i < 8 ? '#FF4B5B' : '#F9F4F2',
              }}
            />
          ))}
        </View>
      )}
      <LinearGradient
        pointerEvents="none"
        colors={['#ffffff36', 'transparent', '#00000010']}
        style={[
          StyleSheet.absoluteFill,
          { borderWidth: StyleSheet.hairlineWidth, borderColor: '#ffffff52', borderRadius: size * 0.245 },
        ]}
      />
    </LinearGradient>
  )
}

export function Status({
  story,
  home = false,
  alerts = 0,
  light = false,
}: {
  story: Story
  home?: boolean
  alerts?: number
  light?: boolean
}) {
  const tone = light ? ink : paper
  return (
    <View style={styles.status}>
      <View style={[styles.row, { gap: 5 }]}>
        <Text numberOfLines={1} style={[styles.statusText, { color: tone }]}>
          {home ? byline(story, story.owner).split(' ')[0] + '’s phone' : story.clock}
        </Text>
        {home && (
          <Ionicons name={alerts ? 'notifications' : 'notifications-outline'} color={tone} size={13} />
        )}
        {home && !!alerts && <Text style={[styles.statusText, { color: tone }]}>{alerts}</Text>}
      </View>
      <View style={[styles.row, { gap: 6 }]}>
        <Ionicons name="cellular" color={tone} size={15} />
        <Ionicons name="wifi" color={tone} size={16} />
        <Ionicons name="battery-half" color={tone} size={22} />
      </View>
    </View>
  )
}

export function Back({
  label,
  onPress,
  color = blue,
}: {
  label: string
  onPress: () => void
  color?: string
}) {
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={'Back to ' + label}
      onPress={onPress}
      style={({ pressed }) => [styles.row, { paddingRight: 8, minHeight: 44, opacity: pressed ? 0.58 : 1 }]}
    >
      <Ionicons name="chevron-back" color={color} size={23} />
      <Text style={{ fontSize: 16, color, fontWeight: '500' }}>{label}</Text>
    </Pressable>
  )
}

export function Flag({ pinned, unread }: { pinned: boolean; unread: boolean }) {
  if (pinned) return <Ionicons name="pin" size={15} color="#FFD778" accessibilityLabel="Pinned" />
  return unread ? <View style={styles.dot} accessibilityLabel="Unread" /> : null
}

const styles = StyleSheet.create({
  center: { alignItems: 'center', justifyContent: 'center' },
  row: { flexDirection: 'row', alignItems: 'center' },
  status: {
    paddingHorizontal: 21,
    height: 32,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  statusText: { fontSize: 13.5, fontWeight: '600', color: paper, letterSpacing: -0.2, flexShrink: 1 },
  dot: { backgroundColor: '#55A5FF', width: 8, height: 8, borderRadius: 5 },
})
