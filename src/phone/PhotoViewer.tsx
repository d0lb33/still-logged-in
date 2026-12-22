import { SceneModal } from '../shell/SceneModal'
import Ionicons from '@expo/vector-icons/Ionicons'
import { useLayoutEffect, useRef, useState, type ComponentRef, type ReactNode } from 'react'
import { Image, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native'
import { SafeAreaView } from 'react-native-safe-area-context'
import { art } from '../art'
import { Enter, useReducedMotion } from '../motion'
import { muted, paper } from './device'
import { PhotoCanvas, type Album } from './PhotoCanvas'

type Props = { image: string; title: string; close: () => void; album?: Album; pin?: ReactNode }
const thumb = 44

function Filmstrip({ photos, index, show }: Album) {
  const list = useRef<ComponentRef<typeof ScrollView>>(null)
  const [width, setWidth] = useState(0)
  const reduced = useReducedMotion()
  useLayoutEffect(() => {
    const max = thumb * photos.length - width
    if (width && max > 0) {
      list.current?.scrollTo({
        x: Math.min(max, Math.max(0, thumb * (index + 0.5) - width / 2)),
        animated: !reduced,
      })
    }
  }, [index, width, photos.length, reduced])
  if (photos.length < 2) return null
  return (
    <ScrollView
      ref={list}
      horizontal
      showsHorizontalScrollIndicator={false}
      onLayout={(e) => setWidth(e.nativeEvent.layout.width)}
      style={s.strip}
      contentContainerStyle={s.frames}
    >
      {photos.map((pic, i) => (
        <Pressable
          key={pic.id}
          accessibilityRole="button"
          accessibilityLabel={'Show ' + pic.title}
          accessibilityState={{ selected: index === i }}
          style={({ pressed }) => [s.thumb, pressed && s.pressed]}
          onPress={() => {
            if (i !== index) show(pic)
          }}
        >
          <View style={[s.frame, index === i && s.selected]}>
            <Image source={art[pic.image!]} style={s.preview} fadeDuration={0} />
          </View>
        </Pressable>
      ))}
    </ScrollView>
  )
}

export function PhotoPage({
  album,
  inspect,
  active,
  children,
}: {
  album: Album
  inspect: (image: string) => void
  active: boolean
  children: ReactNode
}) {
  const { photos, index } = album
  const item = photos[index]
  const [height, setHeight] = useState(600)
  const [expanded, setExpanded] = useState(false)
  const compact = height < 475
  const captionHeight = compact ? 44 : height < 600 ? 66 : 88
  const [bodyHeight, setBodyHeight] = useState(0)
  useLayoutEffect(() => setExpanded(false), [item.id])
  const long = bodyHeight > captionHeight + 1
  return (
    <View style={s.page} onLayout={(e) => setHeight(e.nativeEvent.layout.height)}>
      <PhotoCanvas
        image={item.image!}
        title={item.title}
        album={album}
        active={active}
        enlarge={() => inspect(item.image!)}
      />
      <Filmstrip {...album} />
      <View style={s.info}>
        <Pressable
          accessibilityRole={long ? 'button' : undefined}
          disabled={!long}
          accessibilityLabel={long ? (expanded ? 'Collapse caption' : 'Expand caption') : undefined}
          accessibilityState={{ expanded: expanded && long }}
          style={s.heading}
          onPress={() => setExpanded(!expanded)}
        >
          <View style={s.name}>
            <Text style={s.title} numberOfLines={2} accessibilityLiveRegion="polite">
              {item.title}
            </Text>
            <Text style={s.date}>
              {item.time} · {index + 1} of {photos.length}
            </Text>
          </View>
          {long && (
            <Ionicons
              name={expanded ? 'chevron-down-circle-outline' : 'chevron-up-circle-outline'}
              size={25}
              color={muted}
            />
          )}
        </Pressable>
        <ScrollView
          key={item.id}
          style={{
            height: expanded && long ? Math.min(height * 0.4, bodyHeight) : captionHeight,
            flexGrow: 0,
          }}
          onContentSizeChange={(_, h) => setBodyHeight(h)}
          showsVerticalScrollIndicator={long}
        >
          <Text selectable style={s.caption}>
            {children}
          </Text>
        </ScrollView>
      </View>
    </View>
  )
}

// Isolated attachments get the same inspection tools without access to the library.
export function PhotoViewer({ image, title, close, album, pin }: Props) {
  const [hidden, hide] = useState(false)
  return (
    <SceneModal visible transparent animationType="none" onRequestClose={close}>
      <SafeAreaView style={s.modal}>
        {!hidden && (
          <View style={s.tools}>
            <View style={s.name}>
              <Text style={s.title} numberOfLines={2} accessibilityLiveRegion="polite">
                {title}
              </Text>
              {album && (
                <Text style={s.date}>
                  {album.photos[album.index].time} · {album.index + 1} of {album.photos.length}
                </Text>
              )}
            </View>
            {pin}
            <Pressable
              accessibilityRole="button"
              accessibilityLabel="Close photo"
              onPress={close}
              style={({ pressed }) => [s.close, pressed && s.pressed]}
            >
              <Ionicons name="close" size={24} color={paper} />
            </Pressable>
          </View>
        )}
        <Enter scale={0.965} y={0} duration={215} style={{ flex: 1 }}>
          <PhotoCanvas
            image={image}
            title={title}
            album={album}
            dismiss={close}
            toolsHidden={hidden}
            toggleTools={() => hide(!hidden)}
          />
        </Enter>
        {!hidden && album && <Filmstrip {...album} />}
      </SafeAreaView>
    </SceneModal>
  )
}

const s = StyleSheet.create({
  page: { flex: 1, backgroundColor: '#0B0B10' },
  modal: { flex: 1, backgroundColor: '#050507' },
  tools: { paddingHorizontal: 16, paddingVertical: 8, flexDirection: 'row', alignItems: 'center', gap: 10 },
  name: { flex: 1, gap: 3 },
  title: { color: paper, fontSize: 17, lineHeight: 21, fontWeight: '600', letterSpacing: -0.32 },
  date: { color: muted, fontSize: 13, lineHeight: 16, fontVariant: ['tabular-nums'] },
  info: { alignSelf: 'center', width: '100%', maxWidth: 620, paddingHorizontal: 18, paddingBottom: 10 },
  caption: { color: '#E4E3EB', fontSize: 15, lineHeight: 22 },
  heading: { flexDirection: 'row', alignItems: 'center', gap: 8, paddingTop: 3, paddingBottom: 7 },
  close: {
    width: 44,
    height: 44,
    borderRadius: 22,
    backgroundColor: '#ffffff1f',
    alignItems: 'center',
    justifyContent: 'center',
  },
  strip: { height: 66, flexGrow: 0, flexShrink: 0 },
  frames: { flexGrow: 1, alignItems: 'center', justifyContent: 'center' },
  thumb: { width: thumb, height: 60, justifyContent: 'center', alignItems: 'center' },
  frame: { width: 37, height: 42, opacity: 0.68, borderRadius: 5, overflow: 'hidden' },
  selected: {
    width: 42,
    height: 54,
    borderWidth: 2,
    borderRadius: 7,
    padding: 1,
    borderColor: '#FFDAF4',
    opacity: 1,
  },
  preview: { width: '100%', height: '100%', borderRadius: 4 },
  pressed: { opacity: 0.56 },
})
