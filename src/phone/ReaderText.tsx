import Ionicons from '@expo/vector-icons/Ionicons'
import { createContext, useContext, useState, type ReactNode } from 'react'
import { Image, Pressable, StyleSheet, Text, View, type LayoutChangeEvent } from 'react-native'
import { art } from '../art'
import type { Item, Story } from '../model'
import type { Size } from './photoMotion'
import { clean, useAspectRatio } from './device'

export type ContentProps = {
  story: Story
  item: Item
  inspect: (name: string) => void
}

// Measure the phone's actual scroll area after the status, navigation, home
// and case controls have taken their space. It can be one of two panes.
export function useLoopViewport(enabled: boolean) {
  const [size, setSize] = useState<Size>({ width: 0, height: 0 })
  function measure({ nativeEvent: { layout } }: LayoutChangeEvent) {
    if (layout.width > 0 && layout.height > 0)
      setSize({ width: Math.min(layout.width, 600), height: layout.height })
  }
  return { size, measure: enabled ? measure : undefined }
}

// Feed rows and the full post share the same image treatment. In a short,
// wide pane the byline and caption can sit beside the image instead.
export function LoopPost({
  viewport,
  item,
  inspect,
  header,
  children,
}: {
  viewport: Size
  item: Item
  inspect?: ContentProps['inspect']
  header: ReactNode
  children: ReactNode
}) {
  const [bylineHeight, setBylineHeight] = useState(0)
  if (!item.image)
    return (
      <>
        {header}
        {children}
      </>
    )
  const side = viewport.width >= 448 && viewport.height < viewport.width * 0.9
  // Show the first caption line on a tall screen. Keep a smaller inset for
  // the opening motion on screens where the photo needs every available point.
  const space = side ? viewport.height : viewport.height - bylineHeight
  const frame = {
    width: viewport.width * (side ? 0.52 : 1),
    height: Math.max(1, space - (side || space < 330 ? 8 : 44)),
  }
  return (
    <View style={side && s.split}>
      {!side && <View onLayout={(e) => setBylineHeight(e.nativeEvent.layout.height)}>{header}</View>}
      <View>
        <Photo name={item.image} title={item.title} inspect={inspect} frame={frame} />
      </View>
      <View style={side && s.column}>
        {side && header}
        {children}
      </View>
    </View>
  )
}

export function Photo({
  name,
  title,
  inspect,
  compact = false,
  frame,
}: {
  name: string
  title: string
  inspect?: ContentProps['inspect']
  compact?: boolean
  frame?: Size
}) {
  const { ratio, loaded } = useAspectRatio(name)
  const width = frame ? Math.min(frame.width, frame.height * ratio) : 0
  const shape = frame
    ? { width, height: width / ratio, borderRadius: width < frame.width - 12 ? 12 : 0 }
    : { aspectRatio: Math.max(0.8, ratio) }
  const image = (
    <Image source={art[name]} resizeMode="contain" style={s.image} onLoad={loaded} fadeDuration={0} />
  )
  if (!inspect)
    return (
      <View testID="loop-preview" style={[s.imageWrap, s.fitted, shape]}>
        {image}
      </View>
    )
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={'Enlarge ' + title}
      onPress={() => inspect(name)}
      style={({ pressed }) => [
        s.imageWrap,
        frame && s.fitted,
        shape,
        compact && s.compact,
        pressed && s.pressed,
      ]}
    >
      {image}
      <View style={s.expand}>
        <Ionicons name="expand" color="white" size={16} />
      </View>
    </Pressable>
  )
}

export const Find = createContext('')

export function occurrences(text: string, query: string) {
  const result: number[] = []
  if (query) {
    const target = clean(text)
    for (let i = target.indexOf(query); i !== -1; i = target.indexOf(query, i + query.length)) result.push(i)
  }
  return result
}

export function Highlight({ text, selected = -1 }: { text: string; selected?: number }) {
  const query = useContext(Find)
  if (!query) return <>{text}</>
  const parts = []
  let offset = 0
  for (const [i, start] of occurrences(text, query).entries()) {
    parts.push(text.slice(offset, start))
    offset = start + query.length
    parts.push(
      <Text key={start} style={[s.match, selected === i && s.current]}>
        {text.slice(start, offset)}
      </Text>,
    )
  }
  return (
    <>
      {parts}
      {text.slice(offset)}
    </>
  )
}

const s = StyleSheet.create({
  split: { flexDirection: 'row', alignItems: 'flex-start', paddingTop: 4 },
  column: { flex: 1 },
  fitted: { alignSelf: 'center', overflow: 'hidden' },
  imageWrap: { backgroundColor: '#07080B', width: '100%' },
  compact: { width: 193, borderRadius: 14, overflow: 'hidden', marginBottom: 4 },
  pressed: { opacity: 0.75 },
  image: { width: '100%', height: '100%' },
  expand: {
    position: 'absolute',
    bottom: 11,
    right: 11,
    backgroundColor: '#0009',
    width: 32,
    height: 32,
    borderRadius: 16,
    alignItems: 'center',
    justifyContent: 'center',
  },
  match: { color: '#211A14', backgroundColor: '#FFE797', fontWeight: '600' },
  current: { backgroundColor: '#FFA52C' },
})
