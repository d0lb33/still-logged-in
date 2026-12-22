import Ionicons from '@expo/vector-icons/Ionicons'
import { useContext, useEffect, useRef, useState, type ComponentRef } from 'react'
import { Pressable, ScrollView, StyleSheet, Text, TextInput, View } from 'react-native'
import { Enter, useReducedMotion } from '../motion'
import type { Item } from '../model'
import { Find, Highlight, occurrences } from './ReaderText'
import { apps, clean, muted, paper } from './device'

const gold = apps.notes.accent
export function NoteReader({
  item,
  searching,
  close,
}: {
  item: Item
  searching: boolean
  close: () => void
}) {
  const sourceQuery = useContext(Find)
  const [term, change] = useState(sourceQuery)
  const [index, pick] = useState(0)
  const input = useRef<ComponentRef<typeof TextInput>>(null)
  const list = useRef<ComponentRef<typeof ScrollView>>(null)
  const positions = useRef<{ y: number; height: number }[]>([])
  const [height, setHeight] = useState(0)
  const scrollY = useRef(0)
  const reduced = useReducedMotion()
  const query = searching ? clean(term.trim()) : sourceQuery
  const blocks = [item.title, ...(item.body ?? '').split('\n')]
  let count = 0
  const matches = blocks.map((block) => {
    const offset = count
    count += occurrences(block, query).length
    return offset
  })
  const row = matches.findIndex((offset, i) => offset <= index && index < (matches[i + 1] ?? count))
  useEffect(() => {
    if (!searching || row < 0 || !height) return
    const frame = requestAnimationFrame(() => {
      const block = positions.current[row]
      if (!block) return
      const top = scrollY.current
      if (block.y >= top && block.y + block.height <= top + height - 8) return
      const context = Math.max(0, (height - block.height) / 2)
      list.current?.scrollTo({ y: Math.max(0, block.y - context), animated: !reduced })
    })
    return () => cancelAnimationFrame(frame)
  }, [searching, row, index, query, reduced, height])
  return (
    <Find.Provider value={query}>
      {searching && (
        <Enter y={-6} duration={170} style={s.toolbar}>
          <View style={s.field}>
            <Ionicons name="search" color={muted} size={17} />
            <TextInput
              ref={input}
              autoFocus
              selectTextOnFocus
              autoCorrect={false}
              autoCapitalize="none"
              placeholder="Find"
              placeholderTextColor={muted}
              selectionColor={gold}
              returnKeyType="search"
              accessibilityLabel="Find text in note"
              style={s.input}
              value={term}
              onChangeText={(v) => {
                change(v)
                pick(0)
              }}
              onSubmitEditing={() => {
                if (count) pick((index + 1) % count)
              }}
            />
            {!!query && (
              <Text style={s.count} accessibilityLiveRegion="polite">
                {count ? index + 1 + '/' + count : '0'}
              </Text>
            )}
            {!!term && (
              <Pressable
                hitSlop={5}
                accessibilityRole="button"
                accessibilityLabel="Clear note search"
                onPress={() => {
                  change('')
                  pick(0)
                  input.current?.focus()
                }}
              >
                <Ionicons name="close-circle" color={muted} size={19} />
              </Pressable>
            )}
          </View>
          {([-1, 1] as const).map((direction) => (
            <Pressable
              key={direction}
              style={s.control}
              disabled={count < 2}
              accessibilityRole="button"
              accessibilityLabel={direction === 1 ? 'Next match' : 'Previous match'}
              onPress={() => pick((index + count + direction) % count)}
            >
              <Ionicons
                name={direction === 1 ? 'chevron-down' : 'chevron-up'}
                color={count > 1 ? gold : muted}
                size={22}
              />
            </Pressable>
          ))}
          <Pressable
            accessibilityRole="button"
            accessibilityLabel="Done finding"
            style={s.control}
            onPress={close}
          >
            <Ionicons name="checkmark-circle" color={gold} size={26} />
          </Pressable>
        </Enter>
      )}
      <ScrollView
        ref={list}
        onLayout={(e) => setHeight(e.nativeEvent.layout.height)}
        scrollEventThrottle={32}
        onScroll={(e) => {
          scrollY.current = e.nativeEvent.contentOffset.y
        }}
        keyboardShouldPersistTaps="handled"
        keyboardDismissMode="on-drag"
        contentContainerStyle={s.page}
      >
        <Text style={s.date}>{item.time}</Text>
        {blocks.map((block, i) => (
          <Text
            key={i}
            selectable
            onLayout={(e) => {
              positions.current[i] = e.nativeEvent.layout
            }}
            style={i === 0 ? s.title : !block ? s.space : s.body}
          >
            <Highlight text={block} selected={searching && i === row ? index - matches[i] : -1} />
          </Text>
        ))}
      </ScrollView>
    </Find.Provider>
  )
}
const s = StyleSheet.create({
  page: { paddingHorizontal: 21, paddingBottom: 80, maxWidth: 630, width: '100%', alignSelf: 'center' },
  toolbar: { flexDirection: 'row', alignItems: 'center', paddingLeft: 10, paddingRight: 5, paddingBottom: 6 },
  field: {
    flexDirection: 'row',
    flex: 1,
    gap: 6,
    backgroundColor: '#24262C',
    alignItems: 'center',
    borderRadius: 17,
    height: 38,
    paddingHorizontal: 10,
  },
  input: { fontSize: 16, color: paper, flex: 1, minWidth: 0, padding: 0 },
  count: { color: muted, fontVariant: ['tabular-nums'], fontSize: 12 },
  control: { width: 44, height: 44, alignItems: 'center', justifyContent: 'center' },
  date: { color: muted, fontSize: 13, textAlign: 'center', paddingTop: 10, paddingBottom: 15 },
  title: {
    fontSize: 27,
    lineHeight: 32,
    fontWeight: '700',
    letterSpacing: -0.6,
    color: paper,
    marginBottom: 13,
  },
  body: { fontSize: 17, lineHeight: 24, color: '#F6F2EB', letterSpacing: -0.15 },
  space: { height: 16 },
})
