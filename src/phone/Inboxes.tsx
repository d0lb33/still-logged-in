import Ionicons from '@expo/vector-icons/Ionicons'
import { type ComponentRef, useEffect, useRef, useState } from 'react'
import { Enter, nativeDriver, useReducedMotion } from '../motion'
import { Animated, Image, Pressable, ScrollView, StyleSheet, Text, TextInput, View } from 'react-native'
import { LinearGradient } from 'expo-linear-gradient'
import { art } from '../art'
import type { AppId, Item, Story } from '../model'
import { useCue } from '../sound'
import waves from '../waveforms.json'
import {
  AppMark,
  apps,
  Avatar,
  Back,
  clean,
  byline,
  divider,
  Flag,
  ink,
  involves,
  muted,
  paper,
  preview,
} from './device'
import { LoopPost, useLoopViewport } from './ReaderText'
import { InboxRow, QuickLook } from './InboxActions'

type Props = {
  app: AppId | 'search'
  items: Item[]
  story: Story
  pins: string[]
  readIds: string[]
  query: string
  onQuery: (value: string) => void
  onPin: (id: string) => void
  open: (item: Item) => void
  home: () => void
  active?: boolean
}

function searchText(story: Story, item: Item) {
  return [
    apps[item.app].name,
    item.title,
    item.time,
    byline(story, item.from),
    item.body,
    ...(item.lines ?? []).map((line) => [byline(story, line.from), line.text, line.time].join(' ')),
  ]
    .filter(Boolean)
    .join(' ')
    .replace(/\s+/g, ' ')
}

// Bound the actual string as well as its line count. A screen reader
// shouldn't read an entire email when scrolling past a closed message.
function snippet(text: string, query: string, fallback: string) {
  const offset = query ? clean(text).indexOf(query) : -1
  if (offset < 0) return shorten(fallback, 108)
  const start = Math.max(0, offset - 24)
  return (
    <>
      {start ? '…' : ''}
      {text.slice(start, offset)}
      <Text style={s.match}>{text.slice(offset, offset + query.length)}</Text>
      {shorten(text.slice(offset + query.length), 72)}
    </>
  )
}
const shorten = (text: string, max: number) => (text.length > max ? text.slice(0, max).trimEnd() + '…' : text)
const titles = {
  messages: 'Messages',
  mail: 'Inbox',
  photos: 'Library',
  feed: 'loop',
  audio: 'Voice Memos',
  notes: 'Notes',
  search: 'Search',
}

function ConversationAvatar({ story, item }: { story: Story; item: Item }) {
  const people = [...new Set(item.lines?.map((l) => l.from).filter((id) => id && id !== story.owner))]
  if (people.length < 2) return <Avatar story={story} from={item.from} fallback={item.title} size={48} />
  return (
    <View style={s.group}>
      {people.slice(0, 2).map((from, i) => (
        <View key={from} style={i === 0 ? s.front : s.back}>
          <Avatar story={story} from={from} fallback={byline(story, from)} size={30} />
        </View>
      ))}
    </View>
  )
}

function Memo({ item }: { item: Item }) {
  const bars = waves[item.id as keyof typeof waves]
  if (!bars)
    return (
      <View style={s.inline}>
        <Ionicons name="text-outline" size={15} color={muted} />
        <Text style={s.time}>Transcript</Text>
      </View>
    )
  return (
    <View style={s.inline}>
      <View style={s.wave}>
        {bars.map((v, i) => (
          <View key={i} style={[s.bar, { height: 3 + v * 0.22 }]} />
        ))}
      </View>
      <Text style={s.time}>0:{String(Math.ceil(bars.length / 10)).padStart(2, '0')}</Text>
    </View>
  )
}

export function Inboxes({
  app,
  story,
  items,
  pins,
  readIds,
  query,
  onQuery,
  onPin,
  open,
  home,
  active = true,
}: Props) {
  const [contact, setContact] = useState<string>()
  const [onlyNew, setOnlyNew] = useState(false)
  const [selected, select] = useState<string>()
  const [previewId, peek] = useState<string>()
  const [focused, setFocused] = useState(false)
  const [grid, setGrid] = useState(false)
  const [short, setShort] = useState(false)
  const list = useRef<ComponentRef<typeof ScrollView>>(null)
  const field = useRef<ComponentRef<typeof TextInput>>(null)
  const [offset] = useState(() => new Animated.Value(0))
  const reduced = useReducedMotion()
  const cue = useCue()
  const loop = app === 'feed'
  const viewport = useLoopViewport(loop)
  const [filtersHeight, setFiltersHeight] = useState(0)
  const search = app === 'search'
  const gallery = app === 'photos'
  const notes = app === 'notes'
  const cards = notes && grid
  const term = clean(query.trim())
  const people = search
    ? story.people.filter((p) => p.id !== story.owner && items.some((i) => involves(story, i, p.id)))
    : []
  const results = items.filter(
    (item) =>
      (search || item.app === app) &&
      (!contact || involves(story, item, contact)) &&
      (!onlyNew || !readIds.includes(item.id)) &&
      (!term || clean(searchText(story, item)).includes(term)),
  )
  // A blank search is an index. Sorting by title hides which evidence arrived together.
  if (search && !term) results.sort((a, b) => a.title.localeCompare(b.title))
  const accent = loop ? '#64379A' : search ? paper : apps[app].accent
  const background = loop ? '#F8F6F4' : notes || app === 'audio' ? '#08080A' : ink
  const current = previewId && active && items.find((item) => item.id === previewId)
  const placeholder = search ? 'Search all apps' : 'Search ' + apps[app].name
  const resetScroll = () => {
    select(undefined)
    list.current?.scrollTo({ y: 0, animated: false })
  }
  useEffect(() => {
    if (!active) {
      peek(undefined)
      select(undefined)
    }
  }, [active])
  const change = (v: string) => {
    onQuery(v)
    resetScroll()
  }
  const bar = (
    <View style={[s.searchBar, loop && s.loopBar, focused && { borderColor: accent + '8A' }]}>
      <Ionicons name="search" color={loop ? '#746B7D' : muted} size={19} />
      <TextInput
        ref={field}
        autoFocus={search && active}
        value={query}
        onChangeText={change}
        onFocus={() => {
          select(undefined)
          setFocused(true)
        }}
        onBlur={() => setFocused(false)}
        style={[s.input, loop && s.dark]}
        returnKeyType="search"
        autoCorrect={false}
        autoCapitalize="none"
        placeholder={placeholder}
        placeholderTextColor={loop ? '#746B7D' : muted}
        accessibilityLabel={placeholder}
      />
      {!!query && (
        <Pressable
          accessibilityRole="button"
          accessibilityLabel="Clear search"
          hitSlop={5}
          style={s.clear}
          onPress={() => {
            change('')
            field.current?.focus()
          }}
        >
          <Ionicons name="close-circle" size={19} color={loop ? '#746B7D' : muted} />
        </Pressable>
      )}
    </View>
  )
  const contacts = search && (
    <ScrollView
      horizontal
      showsHorizontalScrollIndicator={false}
      keyboardShouldPersistTaps="handled"
      style={s.personRow}
      contentContainerStyle={s.people}
    >
      {people.map((p) => (
        <Pressable
          key={p.id}
          accessibilityRole="button"
          accessibilityLabel={'Filter by ' + p.name}
          accessibilityState={{ selected: contact === p.id }}
          style={({ pressed }) => [s.person, contact === p.id && s.selected, pressed && s.pressed]}
          onPress={() => {
            setContact(contact === p.id ? undefined : p.id)
            resetScroll()
            cue('tap')
          }}
        >
          <Avatar story={story} from={p.id} fallback={p.name} size={25} />
          <Text style={s.personName}>{p.name.split(' ')[0]}</Text>
          {contact === p.id && <Ionicons name="close" size={15} color="#E5DABD" />}
        </Pressable>
      ))}
    </ScrollView>
  )
  return (
    <View
      style={[s.root, { backgroundColor: background }]}
      onLayout={(e) => setShort(e.nativeEvent.layout.height < 352)}
    >
      <View style={s.nav}>
        <Back label="Home" onPress={home} color={accent} />
        {search ? (
          <Text style={s.number}>
            {results.length} {results.length === 1 ? 'result' : 'results'}
          </Text>
        ) : (
          <>
            {!gallery && (
              <Animated.Text
                numberOfLines={1}
                style={[
                  s.compactTitle,
                  loop && s.dark,
                  {
                    opacity: short
                      ? 1
                      : reduced
                        ? 0
                        : offset.interpolate({
                            inputRange: [26, 51],
                            outputRange: [0, 1],
                            extrapolate: 'clamp',
                          }),
                  },
                ]}
              >
                {titles[app]}
              </Animated.Text>
            )}
            <View style={s.controls}>
              {notes && (
                <Pressable
                  accessibilityRole="button"
                  accessibilityLabel={cards ? 'List view' : 'Gallery view'}
                  style={s.switcher}
                  onPress={() => {
                    setGrid(!grid)
                    resetScroll()
                    cue('tap')
                  }}
                >
                  <Ionicons name={cards ? 'list' : 'grid-outline'} color={accent} size={20} />
                </Pressable>
              )}
              <Pressable
                accessibilityRole="button"
                accessibilityLabel={onlyNew ? 'Show all' : 'Show unread'}
                accessibilityState={{ selected: onlyNew }}
                onPress={() => {
                  setOnlyNew(!onlyNew)
                  resetScroll()
                  cue('tap')
                }}
                style={({ pressed }) => [s.filter, pressed && s.pressed]}
              >
                <Ionicons
                  name={onlyNew ? 'close-circle' : 'filter-circle-outline'}
                  size={20}
                  color={accent}
                />
                <Text style={[s.number, { color: accent }]}>
                  {onlyNew
                    ? 'Unread only'
                    : results.filter((item) => !readIds.includes(item.id)).length + ' unread'}
                </Text>
              </Pressable>
            </View>
          </>
        )}
      </View>
      {search && bar}
      {!short && contacts}
      <Animated.ScrollView
        ref={list}
        onLayout={viewport.measure}
        keyboardShouldPersistTaps="handled"
        keyboardDismissMode="on-drag"
        onScrollBeginDrag={() => select(undefined)}
        onScroll={
          gallery || search || reduced
            ? undefined
            : Animated.event([{ nativeEvent: { contentOffset: { y: offset } } }], {
                useNativeDriver: nativeDriver,
              })
        }
        scrollEventThrottle={16}
        style={s.scroll}
        contentContainerStyle={[s.content, gallery && s.gallery]}
      >
        {short && contacts}
        {!search && (!short || gallery) && (
          <View style={s.heading}>
            {loop && (
              <LinearGradient colors={apps.feed.colors} style={s.loop}>
                <Ionicons
                  name="infinite"
                  size={23}
                  color="white"
                  style={{ transform: [{ rotate: '-30deg' }] }}
                />
              </LinearGradient>
            )}
            <Text accessibilityRole="header" style={[s.title, loop && s.loopBrand]}>
              {titles[app]}
            </Text>
          </View>
        )}
        {loop ? (
          <View onLayout={({ nativeEvent: { layout } }) => setFiltersHeight(layout.y + layout.height)}>
            {bar}
          </View>
        ) : (
          !gallery && !search && bar
        )}
        {!results.length && (
          <View style={s.empty}>
            <Ionicons
              name={onlyNew && !term ? 'checkmark-circle-outline' : 'search'}
              size={40}
              color={loop ? '#695879' : muted}
            />
            <Text style={[s.emptyTitle, loop && s.dark]}>
              {onlyNew && !term ? 'All caught up' : 'No matches'}
            </Text>
            {onlyNew || term || contact ? (
              <Pressable
                accessibilityRole="button"
                onPress={() => {
                  setOnlyNew(false)
                  setContact(undefined)
                  change('')
                }}
                style={s.filter}
              >
                <Text style={{ color: accent, fontSize: 16 }}>View all</Text>
              </Pressable>
            ) : null}
          </View>
        )}
        {gallery ? (
          results.map((item, index) => (
            <Enter
              key={item.id}
              delay={Math.min(index * 32, 130)}
              duration={300}
              y={10}
              scale={0.98}
              style={s.tile}
            >
              <Pressable
                accessibilityRole="button"
                accessibilityLabel={item.title}
                onPress={() => open(item)}
                style={({ pressed }) => [s.shrink, pressed && s.pressed]}
              >
                {item.image && <Image source={art[item.image]} style={s.photo} />}
                <LinearGradient style={s.photoCaption} colors={['transparent', '#05060aD9']}>
                  <Text numberOfLines={2} style={s.photoTitle}>
                    {item.title}
                  </Text>
                  <Flag pinned={pins.includes(item.id)} unread={!readIds.includes(item.id)} />
                </LinearGradient>
              </Pressable>
            </Enter>
          ))
        ) : (
          <View style={[notes && s.notes, cards && s.cards]}>
            {results.map((item, index) => {
              const pinned = pins.includes(item.id)
              const unread = !readIds.includes(item.id)
              const flag = <Flag pinned={pinned} unread={unread} />
              const from = byline(story, item.from)
              const description = snippet(term ? searchText(story, item) : '', term, preview(item))
              const mail = app === 'mail'
              const messages = app === 'messages'
              const audio = app === 'audio'
              const onPeek = () => {
                peek(item.id)
                cue('open')
              }
              return (
                <View key={item.id} style={cards && s.noteCard}>
                  <InboxRow
                    item={item}
                    label={item.title}
                    pinned={pinned}
                    background={notes ? '#1C1C1E' : background}
                    selected={selected}
                    select={select}
                    onOpen={() => open(item)}
                    onPeek={onPeek}
                    onPin={() => onPin(item.id)}
                  >
                    {loop ? (
                      <LoopPost
                        item={item}
                        viewport={{
                          width: viewport.size.width,
                          height: viewport.size.height - (index === 0 ? filtersHeight : 0),
                        }}
                        header={
                          <View style={s.poster}>
                            <Avatar story={story} from={item.from} fallback={item.title} size={36} />
                            <View style={s.shrink}>
                              <Text style={s.postName}>{from || item.title}</Text>
                              <Text style={[s.time, s.faded]}>{item.time}</Text>
                            </View>
                            {flag}
                            <Ionicons name="chevron-forward" size={16} color="#73667C" />
                          </View>
                        }
                      >
                        <Text numberOfLines={item.image ? 3 : 5} style={s.caption}>
                          <Text style={{ fontWeight: '700' }}>{item.title} </Text>
                          {description}
                        </Text>
                        <View style={s.social}>
                          <Ionicons name="chatbubbles-outline" color="#726676" size={17} />
                          <Text style={s.socialLine}>
                            {item.lines?.length
                              ? item.lines.length + (item.lines.length === 1 ? ' comment' : ' comments')
                              : 'No comments'}
                          </Text>
                          <Text style={s.more}>Read post</Text>
                          <Ionicons name="arrow-forward" color="#653B8C" size={16} />
                        </View>
                      </LoopPost>
                    ) : cards ? (
                      <View style={s.noteGrid}>
                        <View style={s.topLine}>
                          <Text style={s.time}>{item.time}</Text>
                          {flag}
                        </View>
                        <Text style={s.subject} numberOfLines={2}>
                          {item.title}
                        </Text>
                        <Text style={s.summary} numberOfLines={3}>
                          {term ? description : item.body?.slice(0, 100)}
                        </Text>
                      </View>
                    ) : (
                      <View style={s.row}>
                        <View style={s.flag}>{flag}</View>
                        {messages && (
                          <View style={s.leading}>
                            <ConversationAvatar story={story} item={item} />
                          </View>
                        )}
                        {search && (
                          <View style={s.leading}>
                            <AppMark app={item.app} size={37} />
                          </View>
                        )}
                        <View style={[s.main, notes && s.note]}>
                          <View style={s.topLine}>
                            <Text style={s.subject} numberOfLines={2}>
                              {mail && from ? from : item.title}
                            </Text>
                            {!notes && (
                              <Text numberOfLines={1} style={s.time}>
                                {item.time}
                              </Text>
                            )}
                            {!notes && !audio && (
                              <Ionicons name="chevron-forward" size={14} color="#71727A" />
                            )}
                          </View>
                          {mail && from && (
                            <Text style={s.mailTitle} numberOfLines={2}>
                              {item.title}
                            </Text>
                          )}
                          {audio && !term ? (
                            <Memo item={item} />
                          ) : (
                            <Text style={s.summary} numberOfLines={notes ? 1 : 2}>
                              {notes && <Text style={s.noteTime}>{item.time} </Text>}
                              {description}
                            </Text>
                          )}
                        </View>
                      </View>
                    )}
                  </InboxRow>
                </View>
              )
            })}
          </View>
        )}
      </Animated.ScrollView>
      {!!current && (
        <QuickLook
          item={current}
          story={story}
          pinned={pins.includes(current.id)}
          onOpen={() => {
            peek(undefined)
            open(current)
          }}
          onPin={() => {
            peek(undefined)
            onPin(current.id)
          }}
          close={() => peek(undefined)}
        />
      )}
    </View>
  )
}

const s = StyleSheet.create({
  root: { flex: 1 },
  nav: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingLeft: 8,
    paddingRight: 16,
  },
  controls: { flexDirection: 'row', alignItems: 'center' },
  number: { fontSize: 13, color: muted },
  filter: { flexDirection: 'row', alignItems: 'center', gap: 4, minHeight: 44 },
  switcher: { width: 43, height: 44, alignItems: 'center', justifyContent: 'center' },
  compactTitle: { flexShrink: 1, fontSize: 16, fontWeight: '600', color: paper, marginHorizontal: 7 },
  searchBar: {
    backgroundColor: '#232429',
    marginHorizontal: 16,
    marginBottom: 12,
    paddingLeft: 10,
    paddingRight: 3,
    borderWidth: 1,
    borderColor: 'transparent',
    borderRadius: 14,
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
  },
  loopBar: { backgroundColor: '#EDE9EF' },
  clear: { width: 35, height: 39, alignItems: 'center', justifyContent: 'center' },
  input: {
    flex: 1,
    color: paper,
    fontSize: 16,
    paddingVertical: 9,
    outlineWidth: 0,
    outlineStyle: 'solid',
    outlineColor: 'transparent',
  },
  match: { color: '#191512', backgroundColor: '#F6CA6F', fontWeight: '600' },
  scroll: { flex: 1 },
  content: { maxWidth: 600, alignSelf: 'center', width: '100%', paddingBottom: 26 },
  heading: {
    paddingHorizontal: 19,
    paddingBottom: 10,
    paddingTop: 1,
    width: '100%',
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  title: { fontSize: 34, fontWeight: '700', color: paper, letterSpacing: -1.1 },
  loopBrand: { color: ink, fontSize: 34, fontWeight: '800', letterSpacing: -1.8 },
  loop: { borderRadius: 9, width: 30, height: 30, alignItems: 'center', justifyContent: 'center' },
  empty: { padding: 24, marginTop: 22, gap: 8, alignItems: 'center' },
  emptyTitle: { fontSize: 19, color: paper, fontWeight: '600' },
  notes: { marginHorizontal: 14, borderRadius: 16, overflow: 'hidden' },
  cards: { flexDirection: 'row', flexWrap: 'wrap', justifyContent: 'space-between' },
  noteCard: { width: '48.5%', marginBottom: 10, borderRadius: 16, overflow: 'hidden' },
  noteGrid: { height: 158, padding: 13, gap: 9 },
  note: { paddingVertical: 13 },
  noteTime: { fontVariant: ['tabular-nums'], color: '#CAC9CE' },
  personRow: { flexGrow: 0, flexShrink: 0, height: 46 },
  people: { paddingHorizontal: 16, alignItems: 'flex-start', gap: 6 },
  person: {
    backgroundColor: '#24272F',
    flexDirection: 'row',
    alignItems: 'center',
    padding: 4,
    paddingRight: 10,
    gap: 6,
    borderRadius: 19,
    borderWidth: 1,
    borderColor: 'transparent',
  },
  personName: { fontSize: 14, color: paper, fontWeight: '500' },
  selected: { backgroundColor: '#483F33', borderColor: '#F7D680' },
  wave: { flexDirection: 'row', height: 27, alignItems: 'center', gap: 1, flex: 1, maxWidth: 220 },
  bar: { maxWidth: 3, flex: 1, borderRadius: 2, backgroundColor: '#FF716A' },
  inline: { flexDirection: 'row', alignItems: 'center', gap: 10, marginTop: 6 },
  postName: { fontSize: 15, color: ink, fontWeight: '700' },
  social: { paddingHorizontal: 18, flexDirection: 'row', alignItems: 'center', gap: 6, marginVertical: 13 },
  socialLine: { fontSize: 14, color: '#685D6E', flex: 1 },
  more: { fontSize: 14, color: '#653B8C', fontWeight: '600' },
  dark: { color: ink },
  faded: { color: '#685D6E' },
  poster: { flexDirection: 'row', alignItems: 'center', gap: 10, paddingHorizontal: 18, paddingVertical: 10 },
  caption: { fontSize: 15, lineHeight: 21, color: ink, marginHorizontal: 18, marginTop: 10 },
  row: { flexDirection: 'row', alignItems: 'center' },
  flag: { width: 22, alignItems: 'center' },
  leading: { marginRight: 11 },
  group: { width: 48, height: 48 },
  front: { position: 'absolute', left: 0, top: 0 },
  back: { position: 'absolute', right: 0, bottom: 0, borderWidth: 2, borderRadius: 20, borderColor: ink },
  main: {
    flex: 1,
    borderBottomColor: divider,
    borderBottomWidth: StyleSheet.hairlineWidth,
    paddingVertical: 11,
    paddingRight: 15,
    gap: 3,
  },
  topLine: { flexDirection: 'row', alignItems: 'center', gap: 5 },
  subject: { fontSize: 17, fontWeight: '600', color: paper, letterSpacing: -0.27, flex: 1 },
  shrink: { flex: 1 },
  mailTitle: { fontSize: 15.5, color: paper, fontWeight: '500', letterSpacing: -0.2 },
  summary: { fontSize: 15, lineHeight: 19.5, color: muted },
  time: { fontSize: 13, color: muted, fontVariant: ['tabular-nums'] },
  pressed: { opacity: 0.65, backgroundColor: '#ffffff0b' },
  gallery: { flexDirection: 'row', flexWrap: 'wrap' },
  tile: { width: '50%', aspectRatio: 1, padding: 1 },
  photo: { flex: 1, width: '100%', backgroundColor: divider },
  photoCaption: {
    position: 'absolute',
    bottom: 1,
    left: 1,
    right: 1,
    padding: 10,
    paddingTop: 35,
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
  },
  photoTitle: { fontSize: 13, color: 'white', flex: 1, fontWeight: '600' },
})
