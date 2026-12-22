import { Photo, useLoopViewport } from './ReaderText'
import { SceneModal } from '../shell/SceneModal'
import Ionicons from '@expo/vector-icons/Ionicons'
import { useEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import {
  Animated,
  Easing,
  Image,
  Keyboard,
  PanResponder,
  Platform,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from 'react-native'
import { SafeAreaView } from 'react-native-safe-area-context'
import { art } from '../art'
import type { Item, Story } from '../model'
import { Enter, nativeDriver, useReducedMotion } from '../motion'
import { AppMark, apps, byline, muted, paper } from './device'
import { useHoldReleaseGuard } from './useHoldReleaseGuard'

const actionWidth = 76
const direction = { overflow: 'hidden' as const, ...(Platform.OS === 'web' ? { touchAction: 'pan-y' } : {}) }

type RowProps = {
  item: Item
  background: string
  pinned: boolean
  label: string
  children: ReactNode
  selected: string | undefined
  select: (id?: string) => void
  onPin: () => void
  onPeek: () => void
  onOpen: () => void
}

// Only horizontal drags started toward the left claim an idle row. The
// enclosing ScrollView and the back gesture keep the other directions.
export function InboxRow(props: RowProps) {
  const { item, background, pinned, label, children, selected, select, onPin, onPeek, onOpen } = props
  const opened = selected === item.id
  const [x] = useState(() => new Animated.Value(0))
  const width = useRef(340)
  const reduced = useReducedMotion()
  const latest = useRef(props)
  latest.current = props
  const { responder, snap } = useMemo(() => {
    const snap = (open: boolean) => {
      const toValue = open ? -actionWidth : 0
      if (reduced) x.setValue(toValue)
      else
        Animated.timing(x, {
          toValue,
          easing: Easing.out(Easing.cubic),
          duration: 180,
          useNativeDriver: nativeDriver,
        }).start()
    }
    let origin = 0
    const responder = PanResponder.create({
      onMoveShouldSetPanResponderCapture: (_, { dx, dy, numberActiveTouches }) =>
        numberActiveTouches === 1 &&
        Math.abs(dx) > 10 &&
        Math.abs(dx) > 1.4 * Math.abs(dy) &&
        (dx < 0 || latest.current.selected === item.id),
      onPanResponderGrant: () => {
        x.stopAnimation()
        origin = latest.current.selected === item.id ? -actionWidth : 0
        if (!origin) latest.current.select()
      },
      onPanResponderMove: (_, { dx }) => x.setValue(Math.max(-width.current, Math.min(0, origin + dx))),
      onPanResponderRelease: (_, { dx, vx }) => {
        const distance = -(origin + dx)
        const commit = distance > Math.max(110, Math.min(258, width.current * 0.56))
        const reveal = !commit && (vx < -0.55 || (vx <= 0.45 && distance > actionWidth * 0.45))
        snap(reveal)
        latest.current.select(reveal ? item.id : undefined)
        if (commit) latest.current.onPin()
      },
      onPanResponderTerminate: () => snap(latest.current.selected === item.id),
    })
    return { responder, snap }
  }, [x, item.id, reduced])
  useEffect(() => {
    if (opened) return () => snap(false)
  }, [opened, snap])

  const pin = () => {
    select()
    onPin()
  }
  const peek = () => {
    select()
    onPeek()
  }
  const action = (pinned ? 'Unpin ' : 'Pin ') + item.title
  return (
    <View
      {...responder.panHandlers}
      onLayout={(e) => (width.current = e.nativeEvent.layout.width)}
      style={direction}
    >
      <Animated.View
        pointerEvents="none"
        style={[
          StyleSheet.absoluteFill,
          {
            backgroundColor: pinned ? '#696774' : '#EFAC28',
            opacity: x.interpolate({ inputRange: [-1, 0], outputRange: [1, 0], extrapolate: 'clamp' }),
          },
        ]}
      />
      <Animated.View
        pointerEvents={opened ? 'auto' : 'none'}
        style={[
          styles.action,
          {
            transform: [
              {
                translateX: x.interpolate({
                  inputRange: [-actionWidth, 0],
                  outputRange: [0, actionWidth],
                }),
              },
            ],
          },
        ]}
      >
        <Pressable
          accessibilityRole="button"
          accessibilityLabel={action}
          accessible={opened}
          accessibilityElementsHidden={!opened}
          aria-hidden={!opened}
          tabIndex={opened ? 0 : -1}
          onPress={pin}
          style={styles.pin}
        >
          <Ionicons
            name={pinned ? 'remove-circle-outline' : 'pin'}
            size={22}
            color={pinned ? paper : '#231C0F'}
          />
          <Text style={[styles.pinText, pinned && { color: paper }]}>{pinned ? 'Unpin' : 'Pin'}</Text>
        </Pressable>
      </Animated.View>
      <Animated.View style={{ backgroundColor: background, transform: [{ translateX: x }] }}>
        <Pressable
          accessibilityRole="button"
          accessibilityLabel={label}
          accessibilityHint="Hold to preview. Swipe left for pin options."
          accessibilityActions={[
            { name: 'preview', label: 'Preview' },
            { name: 'pin', label: action },
          ]}
          onAccessibilityAction={(e) => (e.nativeEvent.actionName === 'pin' ? pin() : peek())}
          delayLongPress={390}
          onLongPress={peek}
          onPress={() => {
            select()
            if (!opened) onOpen()
          }}
          style={({ pressed }) => pressed && styles.pressed}
        >
          {children}
        </Pressable>
      </Animated.View>
    </View>
  )
}

type PeekProps = {
  story: Story
  item: Item
  pinned: boolean
  onPin: () => void
  onOpen: () => void
  close: () => void
}

// Previewing is local to the phone. Only the explicit open and pin actions
// change the case state, so dismissing a preview leaves the unread dot intact.
export function QuickLook({ story, item, pinned, onPin, onOpen, close }: PeekProps) {
  useHoldReleaseGuard()
  const loop = item.app === 'feed' && !!item.image
  const { size, measure } = useLoopViewport(loop)
  const frame = size.width
    ? {
        width: Math.max(1, size.width - 2 * styles.textPad.paddingHorizontal),
        height: Math.max(1, size.height - styles.textPad.paddingTop - 6),
      }
    : undefined
  useEffect(() => {
    Keyboard.dismiss()
    if (Platform.OS !== 'web') return
    const escape = (event: KeyboardEvent) => {
      if (event.key !== 'Escape') return
      event.stopPropagation()
      close()
    }
    window.addEventListener('keydown', escape, true)
    return () => window.removeEventListener('keydown', escape, true)
  }, [close])
  const last = item.app === 'messages' ? item.lines?.slice(-3) : null
  const sender = byline(story, item.from)
  return (
    <SceneModal transparent visible animationType="none" onRequestClose={close}>
      <SafeAreaView style={styles.dim}>
        <Pressable style={StyleSheet.absoluteFill} accessible={false} onPress={close} />
        <Enter y={10} scale={0.94} duration={195} style={styles.preview}>
          <View style={styles.card}>
            <View style={styles.header}>
              <AppMark app={item.app} size={35} />
              <View style={{ flex: 1 }}>
                <Text numberOfLines={2} style={styles.subject}>
                  {item.title}
                </Text>
                <Text numberOfLines={1} style={styles.time}>
                  {sender && sender !== item.title ? sender : apps[item.app].name} · {item.time}
                </Text>
              </View>
              <Pressable
                accessibilityRole="button"
                accessibilityLabel="Close preview"
                onPress={close}
                style={styles.close}
              >
                <Ionicons name="close-circle" size={26} color={muted} />
              </Pressable>
            </View>
            <ScrollView onLayout={measure} style={{ flexGrow: 0 }} contentContainerStyle={styles.textPad}>
              {item.image &&
                (loop ? (
                  <Photo name={item.image} title={item.title} frame={frame} />
                ) : (
                  <Image source={art[item.image]} style={styles.image} resizeMode="cover" />
                ))}
              {last?.length ? (
                last.map((line, i) => {
                  const mine = line.from === story.owner
                  return (
                    <View key={i} style={[styles.bubble, mine && styles.mine]}>
                      {!!line.image && <Image source={art[line.image]} style={styles.attachment} />}
                      {!!line.text && (
                        <Text style={styles.message} numberOfLines={3}>
                          {line.text}
                        </Text>
                      )}
                    </View>
                  )
                })
              ) : (
                <Text style={styles.message} numberOfLines={8}>
                  {item.body?.slice(0, 420)}
                </Text>
              )}
            </ScrollView>
          </View>
          <View style={styles.actions}>
            <Pressable
              accessibilityRole="button"
              accessibilityLabel={'Open ' + item.title}
              onPress={onOpen}
              style={({ pressed }) => [styles.choice, pressed && styles.pressed]}
            >
              <Text style={styles.actionText}>Open</Text>
              <Ionicons name="open-outline" size={21} color={paper} />
            </Pressable>
            <Pressable
              accessibilityRole="button"
              accessibilityLabel={pinned ? 'Unpin evidence' : 'Pin evidence'}
              onPress={onPin}
              style={({ pressed }) => [styles.choice, styles.rule, pressed && styles.pressed]}
            >
              <Text style={styles.actionText}>{pinned ? 'Remove from case' : 'Pin to case'}</Text>
              <Ionicons name={pinned ? 'remove-circle-outline' : 'pin-outline'} size={21} color="#FFDA81" />
            </Pressable>
          </View>
        </Enter>
      </SafeAreaView>
    </SceneModal>
  )
}

const styles = StyleSheet.create({
  action: { position: 'absolute', top: 0, right: 0, bottom: 0, width: actionWidth },
  pin: { flex: 1, justifyContent: 'center', alignItems: 'center', gap: 3 },
  pinText: { color: '#231C0F', fontSize: 13, fontWeight: '600' },
  pressed: { opacity: 0.68, backgroundColor: '#88888822' },
  dim: { flex: 1, backgroundColor: '#050509A8', alignItems: 'center', justifyContent: 'center' },
  preview: { maxWidth: 420, width: '91%', maxHeight: '92%', gap: 9 },
  card: { backgroundColor: '#1D1E23', borderRadius: 24, flexShrink: 1, overflow: 'hidden' },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
    paddingLeft: 17,
    paddingRight: 6,
    paddingVertical: 12,
  },
  subject: { fontSize: 17, fontWeight: '600', color: paper },
  time: { fontSize: 13, color: muted, marginTop: 4 },
  close: { width: 44, height: 44, alignItems: 'center', justifyContent: 'center' },
  textPad: { paddingHorizontal: 16, paddingTop: 2, paddingBottom: 18, gap: 5 },
  image: { width: '100%', aspectRatio: 1.9, borderRadius: 12, marginBottom: 6 },
  attachment: { width: 120, height: 90, borderRadius: 9 },
  bubble: {
    backgroundColor: '#35363B',
    alignSelf: 'flex-start',
    maxWidth: '89%',
    paddingVertical: 8,
    paddingHorizontal: 13,
    borderRadius: 17,
  },
  mine: { backgroundColor: '#197CEB', alignSelf: 'flex-end' },
  message: { fontSize: 16, lineHeight: 21, color: paper },
  actions: {
    alignSelf: 'flex-start',
    width: '75%',
    maxWidth: 278,
    backgroundColor: '#292A2FFB',
    borderRadius: 19,
    overflow: 'hidden',
  },
  choice: {
    minHeight: 48,
    paddingHorizontal: 18,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: 12,
  },
  actionText: { fontSize: 16, color: paper },
  rule: { borderTopColor: '#FFFFFF25', borderTopWidth: StyleSheet.hairlineWidth },
})
