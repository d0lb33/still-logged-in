import Ionicons from '@expo/vector-icons/Ionicons'
import { type ComponentRef, useEffect, useMemo, useRef, useState } from 'react'
import { Animated, PanResponder, Platform, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native'
import { Enter, nativeDriver, useReducedMotion } from '../motion'
import { useCue } from '../sound'
import { Avatar, blue, byline, ink, muted, paper } from './device'
import { Highlight, Photo, type ContentProps } from './ReaderText'

const threadSurface = Platform.OS === 'web' ? { width: '100%' as const, touchAction: 'pan-y' } : undefined
const gutter = 65

function useTimePeek() {
  const reduced = useReducedMotion()
  const [offset] = useState(() => new Animated.Value(0))
  useEffect(() => () => offset.stopAnimation(), [offset])
  return useMemo(() => {
    const reset = () => {
      if (reduced) offset.setValue(0)
      else
        Animated.spring(offset, {
          toValue: 0,
          overshootClamping: true,
          speed: 22,
          useNativeDriver: nativeDriver,
        }).start()
    }
    const responder = PanResponder.create({
      onMoveShouldSetPanResponderCapture: (_, g) =>
        g.numberActiveTouches === 1 && g.dx < -7 && -g.dx > 1.5 * Math.abs(g.dy),
      onPanResponderGrant: () => offset.stopAnimation(),
      onPanResponderMove: (_, g) => offset.setValue(Math.min(1, Math.max(0, -g.dx / gutter))),
      onPanResponderRelease: reset,
      onPanResponderTerminate: reset,
    })
    return {
      handlers: responder.panHandlers,
      shift: offset.interpolate({ inputRange: [0, 1], outputRange: [0, -gutter] }),
      peek: offset.interpolate({ inputRange: [0, 0.35, 1], outputRange: [0, 0, 1] }),
    }
  }, [offset, reduced])
}

// The archive has gaps. Reveal only the times saved with individual bubbles.
// The clock button keeps them in view without holding a drag.
export function Conversation({ story, item, inspect }: ContentProps) {
  const list = useRef<ComponentRef<typeof ScrollView>>(null)
  const position = useRef({ atEnd: true, viewport: 0, content: 0 })
  const [compact, setCompact] = useState(false)
  // Wait for layout, including any reflow as the keyboard closes. Once the
  // reader scrolls up, changes to timestamps or pane size must not pull them back.
  function followLatest() {
    if (position.current.atEnd) list.current?.scrollToEnd({ animated: false })
  }
  const lines = item.lines ?? []
  const senders = [...new Set(lines.filter((l) => l.from !== story.owner).map((l) => l.from))]
  const group = senders.length > 1
  const [details, expand] = useState(false)
  const [times, toggleTimes] = useState(false)
  const { handlers, shift, peek } = useTimePeek()
  const cue = useCue()
  const stamped = lines.some((l) => l.time)
  const startTime = !stamped ? item.time : times ? undefined : lines[0]?.time
  return (
    <View style={s.thread} onLayout={({ nativeEvent }) => setCompact(nativeEvent.layout.height < 420)}>
      <View style={[s.head, compact && s.shortHead]}>
        <Pressable
          accessibilityRole="button"
          accessibilityLabel={details ? 'Hide conversation details' : 'Show conversation details'}
          accessibilityState={{ expanded: details }}
          onPress={() => {
            cue('tap')
            expand(!details)
          }}
          style={({ pressed }) => [s.person, compact && s.shortPerson, pressed && s.pressed]}
        >
          <View style={s.faces}>
            {senders.map((sender) => (
              <View key={sender} style={group && s.stack}>
                <Avatar story={story} from={sender} fallback={sender} size={compact ? 32 : group ? 39 : 52} />
              </View>
            ))}
          </View>
          <View style={s.headline}>
            <Text style={s.title} numberOfLines={2}>
              {item.title}
            </Text>
            <Ionicons name={details ? 'chevron-down' : 'chevron-forward'} size={14} color={muted} />
          </View>
        </Pressable>
        {stamped && (
          <Pressable
            style={({ pressed }) => [s.clock, compact && { top: 2 }, pressed && s.pressed]}
            accessibilityRole="button"
            accessibilityLabel={times ? 'Hide timestamps' : 'Show timestamps'}
            accessibilityState={{ selected: times }}
            onPress={() => {
              cue('tap')
              toggleTimes(!times)
            }}
          >
            <Ionicons name={times ? 'time' : 'time-outline'} size={23} color={blue} />
          </Pressable>
        )}
      </View>
      {details && (
        <ScrollView style={s.contactList}>
          <Enter y={-7} duration={180} style={s.details}>
            {senders.map((id) => {
              const person = story.people.find((p) => p.id === id)
              return (
                <View key={id} style={s.contact}>
                  <Avatar story={story} from={id} fallback={id} size={35} />
                  <View style={s.info}>
                    <Text style={s.contactName}>{byline(story, id)}</Text>
                    {person && <Text style={s.aside}>{person.role.split(' · ').pop()}</Text>}
                  </View>
                </View>
              )
            })}
            <Text style={s.aside}>
              {lines.length} messages · {item.time}
            </Text>
          </Enter>
        </ScrollView>
      )}
      <ScrollView
        ref={list}
        testID="message-history"
        style={s.history}
        contentContainerStyle={s.transcript}
        onLayout={followLatest}
        onContentSizeChange={followLatest}
        scrollEventThrottle={16}
        onScroll={({ nativeEvent: { contentOffset, layoutMeasurement, contentSize } }) => {
          const viewport = layoutMeasurement.height
          const content = contentSize.height
          if (!viewport || !content) return
          // WebKit also emits scroll events while it rewraps messages on resize.
          // Those intermediate offsets are not a user leaving the latest text.
          const previous = position.current
          const reflow = previous.viewport !== viewport || previous.content !== content
          const atEnd = content - viewport - contentOffset.y <= 2
          position.current = { viewport, content, atEnd: reflow ? previous.atEnd : atEnd }
          if (reflow && !atEnd) followLatest()
        }}
      >
        {startTime && <Text style={s.stamp}>{startTime}</Text>}
        <View
          {...(stamped && !times ? handlers : {})}
          style={[s.messages, threadSurface]}
          testID="thread-messages"
        >
          {lines.map((line, i) => {
            const mine = line.from === story.owner
            const first = lines[i - 1]?.from !== line.from
            const last = lines[i + 1]?.from !== line.from || !!lines[i + 1]?.time
            return (
              <View key={i}>
                {!times && !!line.time && i > 0 && <Text style={s.stamp}>{line.time}</Text>}
                <View style={[s.row, first && s.first]}>
                  {!times && !!line.time && (
                    <Animated.Text
                      accessible={false}
                      aria-hidden
                      adjustsFontSizeToFit
                      numberOfLines={1}
                      style={[s.peek, { opacity: peek }]}
                    >
                      {line.time.split(', ').pop()}
                    </Animated.Text>
                  )}
                  <Animated.View
                    style={[
                      s.message,
                      mine ? s.right : s.left,
                      mine && { transform: [{ translateX: shift }] },
                    ]}
                  >
                    {group && first && !mine && <Text style={s.speaker}>{byline(story, line.from)}</Text>}
                    {line.image && <Photo name={line.image} title="attachment" inspect={inspect} compact />}
                    {!!line.text && (
                      <View style={[s.bubble, mine && s.outgoing]}>
                        {last && (
                          <View pointerEvents="none" style={[s.tail, mine ? s.tailRight : s.tailLeft]}>
                            <View style={[s.cut, mine ? { right: -8 } : { left: -8 }]} />
                          </View>
                        )}
                        <Text selectable style={s.bubbleText}>
                          <Highlight text={line.text} />
                        </Text>
                      </View>
                    )}
                    {times && !!line.time && <Text style={s.sentAt}>{line.time}</Text>}
                  </Animated.View>
                </View>
              </View>
            )
          })}
          {item.body && (
            <Text selectable style={s.note}>
              <Highlight text={item.body} />
            </Text>
          )}
        </View>
      </ScrollView>
    </View>
  )
}

const s = StyleSheet.create({
  thread: { flex: 1, width: '100%', maxWidth: 600, alignSelf: 'center' },
  history: { flex: 1 },
  transcript: { paddingBottom: 12 },
  contactList: { maxHeight: '45%', flexGrow: 0 },
  shortHead: { paddingVertical: 5, minHeight: 48, justifyContent: 'center' },
  shortPerson: { flexDirection: 'row' },
  head: {
    alignItems: 'center',
    paddingVertical: 9,
    paddingHorizontal: 52,
    borderBottomWidth: StyleSheet.hairlineWidth,
    borderColor: '#2A2E36',
  },
  person: { alignItems: 'center', maxWidth: '100%', gap: 7 },
  faces: { flexDirection: 'row', alignItems: 'center' },
  stack: { marginHorizontal: -4, borderWidth: 2, borderColor: ink, borderRadius: 24 },
  headline: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#FFFFFF0C',
    gap: 2,
    paddingVertical: 4,
    paddingHorizontal: 11,
    borderRadius: 17,
  },
  title: { color: paper, fontWeight: '600', fontSize: 15, textAlign: 'center', flexShrink: 1 },
  clock: {
    position: 'absolute',
    top: 9,
    right: 11,
    width: 44,
    height: 44,
    alignItems: 'center',
    justifyContent: 'center',
  },
  pressed: { opacity: 0.6 },
  details: {
    gap: 10,
    marginTop: 10,
    marginHorizontal: 16,
    backgroundColor: '#20242D',
    padding: 13,
    borderRadius: 18,
  },
  contact: { flexDirection: 'row', alignItems: 'center', gap: 10 },
  info: { flex: 1, gap: 1 },
  contactName: { fontSize: 16, color: paper, fontWeight: '600' },
  aside: { color: muted, fontSize: 13 },
  messages: { paddingHorizontal: 17, paddingBottom: 4 },
  stamp: {
    color: muted,
    fontSize: 12,
    fontWeight: '500',
    textAlign: 'center',
    marginTop: 14,
    marginBottom: 3,
  },
  row: { marginTop: 3, justifyContent: 'center' },
  first: { marginTop: 10 },
  message: { maxWidth: '77%' },
  right: { alignSelf: 'flex-end', alignItems: 'flex-end' },
  left: { alignSelf: 'flex-start', alignItems: 'flex-start' },
  speaker: { fontSize: 12, color: muted, marginLeft: 10, marginBottom: 5 },
  bubble: { backgroundColor: '#2C3038', borderRadius: 19, paddingHorizontal: 13, paddingVertical: 7 },
  outgoing: { backgroundColor: '#106FE5' },
  tail: { position: 'absolute', bottom: 0, width: 14, height: 17 },
  tailRight: { right: -4, backgroundColor: '#106FE5', borderBottomLeftRadius: 14 },
  tailLeft: { left: -4, backgroundColor: '#2C3038', borderBottomRightRadius: 14 },
  cut: {
    position: 'absolute',
    width: 13,
    height: 24,
    bottom: 0,
    borderRadius: 11,
    backgroundColor: ink,
  },
  bubbleText: { fontSize: 16.5, lineHeight: 21.5, letterSpacing: -0.2, color: '#FFF' },
  sentAt: { color: muted, fontSize: 12, marginTop: 5, marginHorizontal: 4 },
  peek: {
    position: 'absolute',
    right: -4,
    color: muted,
    fontSize: 11.5,
    textAlign: 'right',
    width: 62,
    fontVariant: ['tabular-nums'],
  },
  note: { fontSize: 13, lineHeight: 19, color: muted, textAlign: 'center', marginTop: 15 },
})
