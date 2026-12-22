import Ionicons from '@expo/vector-icons/Ionicons'
import { useRef, useState } from 'react'
import { Pressable, StyleSheet, Text, View } from 'react-native'
import type { Item } from '../model'
import { Enter } from '../motion'
import { hasSound, SoundDetail, useCue } from '../sound'
import { apps, Avatar, byline, divider, muted, paper } from './device'
import type { Size } from './photoMotion'
import { type ContentProps, Highlight, LoopPost, Photo } from './ReaderText'

type DocumentProps = ContentProps & {
  viewport: Size
  active: boolean
  siblings?: Item[]
  open?: (item: Item) => void
  jump: (y: number) => void
}

function MailHeader({ story, item, siblings, open }: DocumentProps) {
  const [details, expand] = useState(false)
  const cue = useCue()
  const sender = byline(story, item.from)
  const owner = byline(story, story.owner)
  const mail = siblings?.filter((i) => i.app === 'mail') ?? []
  const index = mail.findIndex((i) => i.id === item.id)
  return (
    <View style={s.header}>
      <View style={s.row}>
        <Pressable
          accessibilityRole="button"
          accessibilityLabel={details ? 'Hide mail details' : 'Show mail details'}
          accessibilityState={{ expanded: details }}
          onPress={() => {
            cue('tap')
            expand(!details)
          }}
          style={({ pressed }) => [s.row, s.from, pressed && s.pressed]}
        >
          <Avatar story={story} from={item.from} fallback={item.title} size={42} />
          <View style={s.info}>
            <Text style={s.name}>
              <Highlight text={sender || item.title} />
            </Text>
            <View style={s.metaRow}>
              <Text style={s.time}>{item.time}</Text>
              <Ionicons
                name={details ? 'chevron-down' : 'chevron-forward'}
                size={13}
                color={apps.mail.accent}
              />
            </View>
          </View>
        </Pressable>
        {open && index >= 0 && mail.length > 1 && (
          <View style={s.arrows}>
            {([-1, 1] as const).map((delta) => {
              const next = mail[index + delta]
              return (
                <Pressable
                  accessibilityRole="button"
                  key={delta}
                  disabled={!next}
                  accessibilityState={{ disabled: !next }}
                  accessibilityLabel={delta < 0 ? 'Previous email' : 'Next email'}
                  onPress={() => open(next)}
                  style={({ pressed }) => [s.arrow, pressed && s.pressed]}
                >
                  <Ionicons
                    name={delta < 0 ? 'chevron-up' : 'chevron-down'}
                    color={next ? apps.mail.accent : '#707680'}
                    size={21}
                  />
                </Pressable>
              )
            })}
          </View>
        )}
      </View>
      {details && (
        <Enter y={-5} duration={160} style={s.addresses}>
          {[
            ['From', sender],
            ['To', owner],
            ['Date', item.time],
          ].map(([label, value]) =>
            value ? (
              <View key={label} style={s.row}>
                <Text style={s.field}>{label}</Text>
                <Text selectable style={s.address}>
                  {value}
                </Text>
              </View>
            ) : null,
          )}
        </Enter>
      )}
    </View>
  )
}

// Time markers belong to the transcript. Any listenable sample has its own shorter timeline.
function Transcript({ item }: { item: Item }) {
  return (
    <>
      <View style={s.metaRow}>
        <Ionicons name="reader-outline" color={apps.audio.accent} size={18} />
        <Text style={s.transcript}>Full transcript</Text>
      </View>
      {item.body?.split('\n\n').map((part, i) => {
        const stamp = part.match(/^([0-9]{2}:[0-9]{2})\s+/)
        const text = stamp ? part.slice(stamp[0].length) : part
        return (
          <View key={i} style={s.segment}>
            {stamp && (
              <Text style={s.cue}>
                <Highlight text={stamp[1]} />
              </Text>
            )}
            <Text selectable style={[s.body, s.prose, text.startsWith('[') && s.ambient]}>
              <Highlight text={text} />
            </Text>
          </View>
        )
      })}
    </>
  )
}

function Post({ story, item, active, inspect, jump, viewport }: DocumentProps) {
  const commentsY = useRef(0)
  const comments = item.lines ?? []
  return (
    <>
      <LoopPost
        item={item}
        viewport={viewport}
        inspect={inspect}
        header={
          <View style={[s.header, s.row, s.postHeader]}>
            <Avatar story={story} from={item.from} fallback={item.title} size={42} />
            <View style={s.info}>
              <Text style={[s.name, s.dark]}>
                <Highlight text={byline(story, item.from) || item.title} />
              </Text>
              <Text style={[s.time, s.faded]}>{item.time}</Text>
            </View>
            {!!comments.length && (
              <Pressable
                accessibilityRole="button"
                accessibilityLabel="Jump to comments"
                style={({ pressed }) => [s.comments, pressed && s.pressed]}
                onPress={() => jump(commentsY.current)}
              >
                <Ionicons name="chatbubble-outline" color="#634094" size={19} />
                <Text style={s.count}>{comments.length}</Text>
              </Pressable>
            )}
          </View>
        }
      >
        <View style={s.post}>
          <Text selectable style={[s.title, s.postTitle, s.dark]}>
            <Highlight text={item.title} />
          </Text>
          {hasSound(item.id) && <SoundDetail key={item.id} id={item.id} active={active} />}
          {item.body && (
            <Text selectable style={[s.body, s.dark]}>
              <Highlight text={item.body} />
            </Text>
          )}
        </View>
      </LoopPost>
      {!!comments.length && (
        <View
          style={s.conversation}
          onLayout={(e) => {
            commentsY.current = e.nativeEvent.layout.y
          }}
        >
          <View style={s.row}>
            <Text style={[s.name, s.dark, s.info]}>Comments · {comments.length}</Text>
            <Pressable
              accessibilityRole="button"
              accessibilityLabel="Back to post"
              onPress={() => jump(0)}
              style={({ pressed }) => [s.arrow, pressed && s.pressed]}
            >
              <Ionicons name="arrow-up-circle-outline" color="#634094" size={23} />
            </Pressable>
          </View>
          {comments.map((line, i) => (
            <View key={i} style={s.reply}>
              <Avatar story={story} from={line.from} fallback={line.from} size={34} />
              <View style={s.info}>
                <Text style={s.author}>
                  <Highlight text={byline(story, line.from)} />
                  {line.time && <Text style={[s.time, s.faded]}> {line.time}</Text>}
                </Text>
                {line.image && (
                  <Photo
                    name={line.image}
                    title="attachment"
                    inspect={inspect}
                    frame={{
                      width: Math.max(1, viewport.width - 80),
                      height: Math.max(1, viewport.height - 44),
                    }}
                  />
                )}
                {!!line.text && (
                  <Text selectable style={s.comment}>
                    <Highlight text={line.text} />
                  </Text>
                )}
              </View>
            </View>
          ))}
        </View>
      )}
    </>
  )
}

export function Document(props: DocumentProps) {
  const { item, story, inspect, active } = props
  if (item.app === 'feed') return <Post {...props} />
  const memo = item.app === 'audio'
  return (
    <>
      {item.app === 'mail' && <MailHeader {...props} />}
      <View style={s.document}>
        <View style={s.heading}>
          <Text selectable style={s.title}>
            <Highlight text={item.title} />
          </Text>
          {memo && (
            <Text style={s.time}>
              {[byline(story, item.from), item.time].filter(Boolean).join('   ·   ')}
            </Text>
          )}
        </View>
        {item.image && <Photo name={item.image} title={item.title} inspect={inspect} />}
        {hasSound(item.id) && <SoundDetail key={item.id} id={item.id} active={active} />}
        {memo ? (
          <Transcript item={item} />
        ) : (
          item.body && (
            <Text selectable style={s.body}>
              <Highlight text={item.body} />
            </Text>
          )
        )}
      </View>
    </>
  )
}

const s = StyleSheet.create({
  header: {
    paddingVertical: 12,
    marginHorizontal: 18,
    borderBottomWidth: StyleSheet.hairlineWidth,
    borderColor: divider,
  },
  row: { flexDirection: 'row', alignItems: 'center', gap: 11 },
  from: { flex: 1, minHeight: 44 },
  info: { flex: 1, gap: 3 },
  name: { fontSize: 16, fontWeight: '600', color: paper, letterSpacing: -0.2 },
  metaRow: { flexDirection: 'row', gap: 6, alignItems: 'center' },
  time: { fontSize: 13.5, color: muted, fontWeight: '400', flexShrink: 1 },
  arrows: { flexDirection: 'row', backgroundColor: '#24272F', borderRadius: 23 },
  arrow: { height: 44, width: 44, alignItems: 'center', justifyContent: 'center' },
  pressed: { opacity: 0.56 },
  addresses: { gap: 8, marginTop: 15 },
  field: { fontSize: 15, width: 42, textAlign: 'right', color: muted },
  address: { fontSize: 15, color: paper, flex: 1 },
  document: { marginHorizontal: 20, paddingTop: 15, gap: 16 },
  heading: { gap: 4 },
  title: { fontSize: 24, fontWeight: '700', lineHeight: 29, color: paper, letterSpacing: -0.55 },
  body: { fontSize: 17, lineHeight: 24, color: '#F0F0F5', fontVariant: ['tabular-nums'] },
  transcript: { fontSize: 15, fontWeight: '600', color: apps.audio.accent },
  segment: { flexDirection: 'row', gap: 13 },
  cue: { fontSize: 13, lineHeight: 24, fontVariant: ['tabular-nums'], fontWeight: '600', color: '#F7A79B' },
  prose: { flex: 1 },
  ambient: { color: '#BFC1CD', fontStyle: 'italic' },
  postHeader: { borderBottomWidth: 0 },
  comments: {
    height: 44,
    minWidth: 50,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 5,
  },
  count: { fontSize: 15, color: '#634094', fontWeight: '600' },
  dark: { color: '#28212E' },
  faded: { color: '#66616B' },
  post: { marginHorizontal: 18, gap: 12, marginTop: 12 },
  postTitle: { fontSize: 21, lineHeight: 25 },
  conversation: {
    borderTopColor: '#DED8E0',
    borderTopWidth: StyleSheet.hairlineWidth,
    marginHorizontal: 18,
    marginTop: 20,
    gap: 12,
    paddingTop: 5,
  },
  reply: { gap: 10, flexDirection: 'row', alignItems: 'flex-start', paddingBottom: 6 },
  author: { color: '#28212E', fontSize: 14.5, fontWeight: '600' },
  comment: { color: '#312B38', fontSize: 16, lineHeight: 21 },
})
