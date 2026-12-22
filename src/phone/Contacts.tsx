import Ionicons from '@expo/vector-icons/Ionicons'
import { LinearGradient } from 'expo-linear-gradient'
import { useState } from 'react'
import { Keyboard, Pressable, ScrollView, StyleSheet, Text, TextInput, View } from 'react-native'
import type { Item, Person, Story } from '../model'
import { useCue } from '../sound'
import { AppMark, apps, Avatar, Back, clean, divider, Flag, ink, involves, muted, paper } from './device'
import { layerProps, Sheet, useLayer } from './Layers'

export function ContactsMark({ size }: { size: number }) {
  return (
    <LinearGradient
      colors={['#F5F5F7', '#BCBCC2']}
      style={[s.icon, { width: size, height: size, borderRadius: size * 0.245 }]}
    >
      <Ionicons
        name="person-circle"
        size={size * 0.85}
        color="#83848A"
        style={{ marginRight: size * 0.08 }}
      />
      <View style={[s.tabs, { width: size * 0.09 }]}>
        {['#FF6048', '#F5A526', '#62C55A', '#478BF5'].map((color) => (
          <View key={color} style={{ flex: 1, backgroundColor: color }} />
        ))}
      </View>
    </LinearGradient>
  )
}

type Props = {
  story: Story
  items: Item[]
  readIds: string[]
  pins: string[]
  home: () => void
  open: (item: Item) => void
  selected?: Person
  select: (person?: Person) => void
  width: number
}

export function Contacts({ story, items, readIds, pins, home, open, selected, select, width }: Props) {
  const [filter, search] = useState('')
  const cue = useCue()
  const { scene, progress } = useLayer(selected, 230)
  const back = () => select(undefined)
  // A card may only surface through a visible item. Searching cannot expose
  // a contact or their records before the relevant archive is recovered.
  const records = (id: string) =>
    items.filter(
      (item) => involves(story, item, id) || (id === story.owner && !item.from && item.app !== 'messages'),
    )
  const people = story.people
    .filter((p) => clean(p.name).includes(clean(filter.trim())) && records(p.id).length)
    .sort((a, b) => (a.id === story.owner ? -1 : b.id === story.owner ? 1 : a.name.localeCompare(b.name)))
  const links = scene ? records(scene.id) : []
  return (
    <>
      <View style={s.body} {...layerProps(!selected)}>
        <View style={s.nav}>
          <Back label="Home" onPress={home} />
        </View>
        <ScrollView
          contentContainerStyle={s.content}
          keyboardShouldPersistTaps="handled"
          keyboardDismissMode="on-drag"
        >
          <Text style={s.title}>Contacts</Text>
          <View style={s.search}>
            <Ionicons name="search" color={muted} size={19} />
            <TextInput
              value={filter}
              onChangeText={search}
              placeholder="Search"
              placeholderTextColor={muted}
              autoCorrect={false}
              accessibilityLabel="Search Contacts"
              style={s.input}
            />
            {!!filter && (
              <Pressable
                accessibilityRole="button"
                accessibilityLabel="Clear search"
                hitSlop={10}
                onPress={() => search('')}
              >
                <Ionicons name="close-circle" color={muted} size={19} />
              </Pressable>
            )}
          </View>
          {people.map((p) => {
            const self = p.id === story.owner
            return (
              <Pressable
                key={p.id}
                accessibilityRole="button"
                accessibilityLabel={p.name}
                onPress={() => {
                  Keyboard.dismiss()
                  cue('tap')
                  select(p)
                }}
                style={({ pressed }) => [s.row, self && s.self, pressed && s.pressed]}
              >
                <Avatar story={story} from={p.id} fallback={p.name} size={self ? 60 : 42} />
                <View style={s.info}>
                  <Text style={[s.name, self && { fontSize: 21 }]}>{p.name}</Text>
                  {self && <Text style={s.detail}>My Card</Text>}
                </View>
                <Ionicons name="chevron-forward" size={17} color="#717580" />
              </Pressable>
            )
          })}
          {!people.length && <Text style={s.empty}>No contacts found</Text>}
        </ScrollView>
      </View>
      {scene && (
        <Sheet back={back} width={width} progress={progress} shown={!!selected} backgroundColor={ink}>
          <View style={s.nav}>
            <Back label="Contacts" onPress={back} />
          </View>
          <ScrollView contentContainerStyle={s.content}>
            <View style={s.profile}>
              <Avatar story={story} from={scene.id} fallback={scene.name} size={84} />
              <Text style={s.profileName}>{scene.name}</Text>
              {scene.id === story.owner && <Text style={s.detail}>My Card</Text>}
            </View>
            <View style={s.group}>
              {links.map((item) => (
                <Pressable
                  accessibilityRole="button"
                  accessibilityLabel={'Open ' + item.title}
                  key={item.id}
                  style={({ pressed }) => [s.row, pressed && s.pressed]}
                  onPress={() => open(item)}
                >
                  <AppMark app={item.app} size={35} />
                  <View style={s.info}>
                    <Text style={s.name} numberOfLines={2}>
                      {item.title}
                    </Text>
                    <Text style={s.detail}>
                      {apps[item.app].name} · {item.time}
                    </Text>
                  </View>
                  <Flag pinned={pins.includes(item.id)} unread={!readIds.includes(item.id)} />
                  <Ionicons name="chevron-forward" size={15} color={muted} />
                </Pressable>
              ))}
            </View>
          </ScrollView>
        </Sheet>
      )}
    </>
  )
}
const s = StyleSheet.create({
  body: { flex: 1, backgroundColor: ink },
  icon: { alignItems: 'center', justifyContent: 'center', overflow: 'hidden' },
  tabs: { position: 'absolute', right: 0, top: 0, bottom: 0 },
  content: { paddingHorizontal: 17, paddingBottom: 26 },
  nav: { flexDirection: 'row', paddingHorizontal: 9 },
  title: { fontSize: 34, fontWeight: '700', letterSpacing: -1, color: paper },
  search: {
    marginVertical: 12,
    backgroundColor: '#272B32',
    borderRadius: 13,
    paddingHorizontal: 11,
    flexDirection: 'row',
    alignItems: 'center',
    gap: 7,
  },
  input: { flex: 1, fontSize: 17, color: paper, minHeight: 40, padding: 0 },
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
    paddingVertical: 11,
    paddingHorizontal: 3,
    borderBottomWidth: StyleSheet.hairlineWidth,
    borderColor: divider,
  },
  self: { paddingVertical: 16 },
  info: { flex: 1, gap: 3 },
  name: { color: paper, fontWeight: '600', fontSize: 17, letterSpacing: -0.3 },
  detail: { fontSize: 14, color: muted },
  profile: { alignItems: 'center', paddingVertical: 19, gap: 8 },
  profileName: { fontSize: 29, letterSpacing: -0.7, color: paper, fontWeight: '500' },
  group: { borderRadius: 18, backgroundColor: '#20232A', overflow: 'hidden', paddingHorizontal: 12 },
  pressed: { opacity: 0.58 },
  empty: { fontSize: 17, textAlign: 'center', paddingVertical: 36, color: muted },
})
