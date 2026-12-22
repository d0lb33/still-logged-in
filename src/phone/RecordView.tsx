import Ionicons from '@expo/vector-icons/Ionicons'
import { useState, type ComponentRef, useRef, useEffect } from 'react'
import { Enter, nativeDriver, useReducedMotion } from '../motion'
import { Conversation } from './MessageThread'
import { Find, Highlight, useLoopViewport } from './ReaderText'
import { Document } from './Document'
import { Animated, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native'
import { PhotoPage } from './PhotoViewer'
import type { Album } from './PhotoCanvas'
import { NoteReader } from './NoteReader'
import type { Item, Story } from '../model'
import { apps, Back, clean, paper } from './device'

type Props = {
  story: Story
  item: Item
  query: string
  album?: Album
  siblings?: Item[]
  open?: (item: Item) => void
  active: boolean
  pinned: boolean
  returnLabel?: string
  onBack: () => void
  onHome: () => void
  onPin: () => void
  inspect: (name: string) => void
}

export function EvidencePin({
  pinned,
  onPress,
  compact = false,
  light = false,
}: {
  pinned: boolean
  onPress: () => void
  compact?: boolean
  light?: boolean
}) {
  return (
    <Pressable
      onPress={onPress}
      accessibilityRole="button"
      accessibilityState={{ selected: pinned }}
      accessibilityLabel={pinned ? 'Unpin evidence' : 'Pin evidence'}
      hitSlop={4}
      style={({ pressed }) => [
        s.pin,
        light && { backgroundColor: '#302534' },
        compact && { minWidth: 44, height: 44, borderRadius: 22 },
        pinned && s.pinned,
        pressed && s.pressed,
      ]}
    >
      <Ionicons
        name={pinned ? 'pin' : 'pin-outline'}
        color={pinned ? '#271E17' : '#FFDC83'}
        size={compact ? 20 : 16}
      />
      {!compact && (
        <Text style={[s.pinText, pinned && s.pinnedText]}>{pinned ? 'Pinned' : 'Pin to case'}</Text>
      )}
    </Pressable>
  )
}

export function RecordView({
  story,
  item,
  pinned,
  returnLabel,
  onBack,
  onHome,
  onPin,
  inspect,
  album,
  siblings,
  open,
  active,
  query,
}: Props) {
  const [finding, find] = useState(false)
  const list = useRef<ComponentRef<typeof ScrollView>>(null)
  const light = item.app === 'feed'
  const viewport = useLoopViewport(light)
  const reduced = useReducedMotion()
  const bump = useRef(new Animated.Value(1)).current
  const toast = useRef(new Animated.Value(0)).current

  const notice = useRef<Animated.CompositeAnimation | null>(null)
  useEffect(
    () => () => {
      notice.current?.stop()
      bump.stopAnimation()
      bump.setValue(1)
      toast.setValue(0)
    },
    [bump, item.id, toast],
  )
  function pin() {
    onPin()
    if (!reduced) {
      bump.stopAnimation()
      bump.setValue(0.86)
      Animated.spring(bump, { toValue: 1, bounciness: 14, speed: 21, useNativeDriver: nativeDriver }).start()
    }
    notice.current?.stop()
    toast.setValue(0)
    notice.current = Animated.sequence([
      Animated.timing(toast, { toValue: 1, duration: reduced ? 0 : 165, useNativeDriver: nativeDriver }),
      Animated.delay(880),
      Animated.timing(toast, { toValue: 0, duration: reduced ? 0 : 190, useNativeDriver: nativeDriver }),
    ])
    notice.current.start()
  }

  return (
    <>
      <View style={[s.nav, light && s.light]}>
        <Back
          label={returnLabel ?? apps[item.app].name}
          onPress={onBack}
          color={light ? '#6235A4' : apps[item.app].accent}
        />
        <View style={s.controls}>
          {item.app === 'notes' && (
            <Pressable
              onPress={() => find(!finding)}
              accessibilityRole="button"
              accessibilityState={{ expanded: finding }}
              accessibilityLabel={finding ? 'Close find' : 'Find in note'}
              style={({ pressed }) => [s.home, pressed && s.pressed]}
            >
              <Ionicons name={finding ? 'search' : 'search-outline'} color={apps.notes.accent} size={20} />
            </Pressable>
          )}
          <Pressable
            onPress={onHome}
            accessibilityRole="button"
            accessibilityLabel="Phone home"
            style={({ pressed }) => [s.home, pressed && s.pressed]}
          >
            <Ionicons name="home-outline" color={light ? '#28212E' : paper} size={18} />
          </Pressable>
          <Animated.View style={{ transform: [{ scale: bump }] }}>
            <EvidencePin pinned={pinned} onPress={pin} light={light} />
          </Animated.View>
        </View>
      </View>
      <Find.Provider value={clean(query.trim())}>
        {album ? (
          <PhotoPage album={album} inspect={inspect} active={active}>
            <Highlight text={item.body ?? ''} />
          </PhotoPage>
        ) : item.app === 'notes' ? (
          <NoteReader item={item} searching={finding} close={() => find(false)} />
        ) : item.app === 'messages' ? (
          <Conversation story={story} item={item} inspect={inspect} />
        ) : (
          <ScrollView
            ref={list}
            style={[s.scroll, light && s.light]}
            contentContainerStyle={s.content}
            onLayout={viewport.measure}
          >
            <Enter x={0} y={6} duration={290}>
              <Document
                story={story}
                item={item}
                inspect={inspect}
                viewport={viewport.size}
                siblings={siblings}
                open={open}
                active={active}
                jump={(y) => list.current?.scrollTo({ y, animated: !reduced })}
              />
            </Enter>
          </ScrollView>
        )}
      </Find.Provider>
      <Animated.View
        pointerEvents="none"
        accessibilityElementsHidden
        importantForAccessibility="no-hide-descendants"
        style={[
          s.toast,
          album && { top: 57, bottom: 'auto' },
          {
            opacity: toast,
            transform: [
              { translateY: toast.interpolate({ inputRange: [0, 1], outputRange: [reduced ? 0 : 14, 0] }) },
            ],
          },
        ]}
      >
        <Ionicons name={pinned ? 'checkmark-circle' : 'remove-circle-outline'} size={19} color="#F6CF72" />
        <Text style={s.toastText}>{pinned ? 'Pinned to evidence board' : 'Removed from board'}</Text>
      </Animated.View>
    </>
  )
}

const s = StyleSheet.create({
  nav: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingLeft: 8,
    paddingRight: 9,
    paddingBottom: 4,
  },
  controls: { flexDirection: 'row', alignItems: 'center', gap: 2 },
  home: { width: 44, height: 44, alignItems: 'center', justifyContent: 'center' },
  pin: {
    flexDirection: 'row',
    gap: 4,
    alignItems: 'center',
    paddingHorizontal: 8,
    minWidth: 117,
    justifyContent: 'center',
    minHeight: 35,
    borderRadius: 19,
    backgroundColor: '#FFDC831A',
    borderColor: '#FFDC8355',
    borderWidth: 1,
  },
  pinText: { color: '#FFDC83', fontSize: 14, fontWeight: '600' },
  pinned: { backgroundColor: '#FFDC83' },
  pinnedText: { color: '#271E17' },
  pressed: { opacity: 0.65 },
  scroll: { flex: 1 },
  content: { maxWidth: 600, alignSelf: 'center', width: '100%', paddingBottom: 72 },
  toast: {
    position: 'absolute',
    bottom: 16,
    alignSelf: 'center',
    flexDirection: 'row',
    gap: 7,
    paddingVertical: 10,
    paddingHorizontal: 15,
    borderRadius: 24,
    alignItems: 'center',
    backgroundColor: '#342C26',
    borderColor: '#F6CF7270',
    borderWidth: 1,
  },
  toastText: { fontSize: 14, fontWeight: '600', color: '#FFF2D4' },
  light: { backgroundColor: '#F8F6F4' },
})
