import { listingFor, premiere } from '../story/catalog'
import { useRoom } from '../shell/useRoom'
import React, { useEffect, useRef, useState, type ComponentProps } from 'react'
import { Image, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native'
import Ionicons from '@expo/vector-icons/Ionicons'
import { LinearGradient } from 'expo-linear-gradient'
import { reconstructions } from './Reconstruction'
import { art } from '../art'
import type { Item, Question, Story } from '../model'
import { Enter } from '../motion'
import { useCue } from '../sound'
import { apps, AppMark } from '../phone/device'
import { Strip } from './Strip'
import { proves, required } from './engine'
import { correction, partitionPins } from './casework'
import type { useGame } from './useGame'

type Props = {
  story: Story
  game: ReturnType<typeof useGame>
  onInspect: (id: string) => void
  onPhone: () => void
  onAccuse: () => void
  alongsidePhone?: boolean
}
type Inspect = Props['onInspect']
type Icon = ComponentProps<typeof Ionicons>['name']

const c = {
  ink: '#18121C',
  paper: '#FFF4DE',
  acid: '#E0F35A',
  quiet: '#CBBEC2',
  line: '#FFF4DE2B',
  wrong: '#FFAF96',
  panel: '#281F2B',
}
const frames: Record<string, string> = {
  ovation: 'house',
  rain: 'booth',
  door: 'curtain',
  broadcast: 'locket',
  incident: 'marquee',
  print: 'birthday',
}
const pad = (n: number) => String(n).padStart(2, '0')
const name = (item: Item) => item.label || item.title
const pressed = ({ pressed }: { pressed: boolean }) => pressed && { opacity: 0.7 }
const get = (story: Story, id: string) => story.items.find((item) => item.id === id)!
const frame = (q: Question) => frames[q.solutions[0][0]] || 'marquee'

function Action({
  label,
  icon,
  onPress,
  disabled,
  secondary,
}: {
  label: string
  icon: Icon
  onPress: () => void
  disabled?: boolean
  secondary?: boolean
}) {
  const color = disabled ? c.quiet : secondary ? c.paper : c.ink
  return (
    <Pressable
      accessibilityLabel={label}
      accessibilityRole="button"
      disabled={disabled}
      accessibilityState={{ disabled: !!disabled }}
      onPress={onPress}
      style={(p) => [s.action, secondary ? s.secondary : s.grow, disabled && s.disabled, pressed(p)]}
    >
      <Ionicons name={icon} size={18} color={color} />
      <Text style={[s.actionText, { color }]}>{label}</Text>
    </Pressable>
  )
}

/** A shot of the day's setting. Keep the evidence out of the scene artwork. */
function Scene({
  story,
  q,
  index,
  total,
  history,
  finished,
  matched,
  review,
}: {
  story: Story
  q?: Question
  index: number
  total: number
  history: boolean
  finished: boolean
  matched: boolean
  review: () => void
}) {
  const listing = listingFor(story)
  const custom = listing !== premiere
  const backdrop = custom ? (listing.frames[index] ?? listing.artwork) : history ? 'marquee' : frame(q!)
  const title = finished
    ? 'Case closed'
    : history
      ? q
        ? 'Previous deductions'
        : custom
          ? 'Final question'
          : 'Who did it?'
      : q!.title
  return (
    <View style={s.scene}>
      <Enter style={StyleSheet.absoluteFill} y={0} scale={1.08} duration={1000}>
        <Image source={art[backdrop]} style={s.backdrop} />
      </Enter>
      <LinearGradient
        style={StyleSheet.absoluteFill}
        start={{ x: 0, y: 0.8 }}
        end={{ x: 1, y: 0.05 }}
        colors={['#18121CF7', '#18121CA0', '#18121C20']}
      />
      <LinearGradient
        style={StyleSheet.absoluteFill}
        colors={[c.ink, '#18121C00', c.ink]}
        locations={[0, 0.5, 1]}
      />
      <View style={s.between}>
        <View style={s.inline}>
          {matched && <Ionicons name="checkmark-circle" size={17} color={c.acid} />}
          <Text style={s.kicker}>
            {history ? 'CASE JOURNAL' : matched ? 'CONNECTED' : 'DEDUCTION'}{' '}
            {pad(history ? index : index + 1)} / {pad(total)}
          </Text>
        </View>
        {!history && index > 0 && !matched && (
          <Pressable
            accessibilityRole="button"
            accessibilityLabel="Review previous deductions"
            onPress={review}
            style={(p) => [s.tool, pressed(p)]}
          >
            <Ionicons name="book-outline" size={16} color={c.paper} />
            <Text style={s.toolText}>Review</Text>
          </Pressable>
        )}
      </View>
      <Enter duration={320} y={8}>
        <Text accessibilityRole="header" style={s.heading}>
          {title}
        </Text>
      </Enter>
    </View>
  )
}

/** Hints never expose a target until the player explicitly asks for the final one. */
function Hints({ story, game, onInspect }: Pick<Props, 'story' | 'game' | 'onInspect'>) {
  const { solved, hints, pins } = game.state
  const q = story.questions[solved]
  const cue = useCue()
  const [hidden, setHidden] = useState(false)
  useEffect(() => setHidden(false), [hints])
  if (!q.hints.length) return null
  const last = hints === q.hints.length
  const label =
    hints === 0 ? 'Show a hint' : hints + 1 === q.hints.length ? 'Reveal which clues to pin' : 'Next hint'
  const shown = !hidden && hints > 0
  return (
    <View style={s.hints}>
      {shown && (
        <Enter key={hints} y={4} duration={170} style={s.hintBlock}>
          <Text accessibilityLiveRegion="polite" style={s.hintCopy}>
            {q.hints[hints - 1]}
          </Text>
          {last &&
            [...new Set(q.solutions.flat())].map((id) => {
              const item = get(story, id)
              const pinned = pins.includes(id)
              return (
                <Pressable
                  key={id}
                  accessibilityRole="button"
                  accessibilityLabel={'View clue ' + name(item)}
                  onPress={() => onInspect(id)}
                  style={(p) => [s.inline, s.target, pressed(p)]}
                >
                  <AppMark app={item.app} size={24} />
                  <Text style={[s.toolText, s.grow]}>{name(item)}</Text>
                  {pinned && <Ionicons name="pin" color={c.acid} size={16} />}
                  <Ionicons name="arrow-forward" color={c.paper} size={18} />
                </Pressable>
              )
            })}
        </Enter>
      )}
      <View style={s.hintActions}>
        {!last && !hidden && (
          <Pressable
            accessibilityRole="button"
            accessibilityLabel={label}
            onPress={() => {
              cue('tap')
              game.dispatch({ type: 'hint' })
            }}
            style={(p) => [s.link, pressed(p)]}
          >
            <Ionicons name="bulb-outline" size={17} color={c.paper} />
            <Text style={s.toolText}>{label}</Text>
            <Text style={s.meta}>
              {hints + 1}/{q.hints.length}
            </Text>
          </Pressable>
        )}
        {hints > 0 && (
          <Pressable
            accessibilityRole="button"
            accessibilityLabel={shown ? 'Hide hint' : 'Show hint'}
            onPress={() => setHidden(!hidden)}
            style={(p) => [s.link, pressed(p)]}
          >
            <Text style={s.toolText}>{shown ? 'Hide' : 'Show hint'}</Text>
            <Ionicons name={shown ? 'chevron-up' : 'chevron-down'} color={c.quiet} size={15} />
          </Pressable>
        )}
      </View>
    </View>
  )
}

function Clip({
  item,
  inspect,
  select,
  checked,
  locked,
  weak,
}: {
  item: Item
  inspect: () => void
  select: () => void
  checked: boolean
  locked: boolean
  weak: boolean
}) {
  const image = item.image && art[item.image]
  const color = weak ? c.wrong : c.acid
  return (
    <Enter scale={0.98} duration={200} y={6}>
      <View style={[s.source, checked && s.picked, weak && s.replace]}>
        <LinearGradient
          colors={[checked ? color + '17' : apps[item.app].accent + '13', '#FFFFFF00']}
          start={{ x: 0, y: 0.5 }}
          end={{ x: 0.75, y: 0.5 }}
          style={StyleSheet.absoluteFill}
        />
        <Pressable
          accessibilityRole="checkbox"
          accessibilityLabel={name(item)}
          accessibilityState={{ checked, disabled: locked }}
          disabled={locked}
          onPress={select}
          style={(p) => [s.sourceMain, pressed(p)]}
        >
          {image ? <Image source={image} style={s.thumbnail} /> : <AppMark app={item.app} size={37} />}
          <View style={s.grow}>
            <Text style={s.meta}>
              {apps[item.app].name} · {item.time}
            </Text>
            <Text style={[s.sourceName, checked && { color }]}>{name(item)}</Text>
          </View>
          {checked ? (
            <Enter y={0} scale={0.35} duration={170}>
              <Ionicons name={weak ? 'close-circle' : 'checkmark-circle'} color={color} size={23} />
            </Enter>
          ) : (
            <Ionicons name="ellipse-outline" color={locked ? c.line : c.quiet} size={23} />
          )}
        </Pressable>
        <Pressable
          accessibilityRole="button"
          accessibilityLabel={'Open ' + name(item)}
          onPress={inspect}
          style={(p) => [s.inspect, pressed(p)]}
        >
          <Ionicons name="eye-outline" size={21} color={c.paper} />
        </Pressable>
      </View>
    </Enter>
  )
}

function Pins({ story, game, onInspect }: Pick<Props, 'story' | 'game' | 'onInspect'>) {
  const { pins, proofs, selected, failed, solved } = game.state
  const cue = useCue()
  const [filed, setFiled] = useState(false)
  const { height } = useRoom()
  const { active, used } = partitionPins(
    [...pins].reverse().map((id) => get(story, id)),
    proofs,
    selected,
  )
  const count = required(story.questions[solved])
  const keep = failed ? correction(story.questions[solved], selected).keep : selected
  function clip(item: Item) {
    const checked = selected.includes(item.id)
    return (
      <Clip
        key={item.id}
        item={item}
        checked={checked}
        weak={checked && !keep.includes(item.id)}
        locked={!failed && selected.length === count && !checked}
        select={() => {
          cue('tap')
          game.dispatch({ type: 'select', id: item.id })
        }}
        inspect={() => onInspect(item.id)}
      />
    )
  }
  return (
    <>
      {(active.length > 0 || height >= 690) && (
        <View style={s.between}>
          <Text style={s.section}>Pinned evidence</Text>
          {selected.length > 0 && (
            <Pressable
              accessibilityRole="button"
              style={(p) => [s.link, pressed(p)]}
              onPress={() => game.dispatch({ type: 'clear' })}
            >
              <Text style={s.toolText}>Clear selection</Text>
            </Pressable>
          )}
        </View>
      )}
      {active.length === 0 ? (
        <View style={s.empty}>
          {height >= 690 && (
            <View style={s.ticket}>
              <View style={s.teeth}>
                {Array.from({ length: 9 }, (_, i) => (
                  <View key={i} style={s.tooth} />
                ))}
              </View>
              <View style={[s.inline, { paddingVertical: 9 }]}>
                <Ionicons name="pin-outline" color={c.acid} size={23} />
                <Ionicons name="ellipsis-horizontal" color={c.quiet} size={17} />
                <Ionicons name="link-outline" color={c.acid} size={24} />
              </View>
              <View style={s.teeth}>
                {Array.from({ length: 9 }, (_, i) => (
                  <View key={i} style={s.tooth} />
                ))}
              </View>
            </View>
          )}
          <Text style={s.emptyTitle}>{solved ? 'A new lead' : 'Start with a pin'}</Text>
          <Text style={s.emptyCopy}>
            {solved
              ? 'Check the newly recovered records on the phone.'
              : 'Open a record on the phone and tap Pin.'}{' '}
            Choose {count === 2 ? 'two clues' : count + ' clues'} here to test a connection.
          </Text>
        </View>
      ) : (
        <>
          <Text style={s.tip}>
            {failed
              ? 'Tap another pin to replace the weak evidence.'
              : selected.length === count
                ? 'Ready to connect. Tap a checked clue to change it.'
                : active.length < count
                  ? 'Pin another record on the phone to compare them.'
                  : 'Select ' + count + ' clues. Tap the eye to read the original.'}
          </Text>
          {active.map(clip)}
        </>
      )}
      {!!used.length && (
        <>
          <Pressable
            accessibilityRole="button"
            accessibilityState={{ expanded: filed }}
            style={(p) => [s.used, pressed(p)]}
            onPress={() => setFiled(!filed)}
          >
            <Ionicons name="checkmark-done" size={17} color={c.quiet} />
            <Text style={[s.grow, s.toolText]}>Previously connected · {used.length}</Text>
            <Ionicons name={filed ? 'chevron-up' : 'chevron-down'} color={c.quiet} size={16} />
          </Pressable>
          {filed && used.map(clip)}
        </>
      )}
    </>
  )
}

/** The two matching details travel with the original sources, including in the journal. */
function Proof({
  story,
  index,
  ids,
  onInspect,
  archive = false,
}: Pick<Props, 'story' | 'onInspect'> & {
  index: number
  ids: string[]
  archive?: boolean
}) {
  const q = story.questions[index]
  const recovered = q.reconstruction === 'photo'
  return (
    <>
      {recovered && <Strip />}
      <Enter delay={archive ? 0 : recovered ? 260 : 70} duration={380} y={9}>
        <Text accessibilityLiveRegion="polite" style={archive ? s.prose : s.reveal}>
          {q.reveal}
        </Text>
      </Enter>
      <View style={s.proof}>
        {ids.map((id, i) => {
          const item = get(story, id)
          const quote = q.excerpts?.[id]
          return (
            <Enter key={id} delay={archive ? 0 : 180 + 130 * i} x={i % 2 ? -10 : 10} y={0}>
              <Pressable
                accessibilityRole="button"
                accessibilityLabel={'Open ' + name(item)}
                onPress={() => onInspect(id)}
                style={(p) => [s.proofRow, pressed(p)]}
              >
                <View style={s.track}>
                  {i !== 0 && <View style={[s.thread, { top: 0 }]} />}
                  <View style={s.node} />
                  {i !== ids.length - 1 && <View style={[s.thread, { bottom: 0 }]} />}
                </View>
                <View style={s.quote}>
                  <View style={s.inline}>
                    <AppMark app={item.app} size={19} />
                    <Text style={[s.meta, s.grow]}>
                      {name(item)} · {item.time}
                    </Text>
                    <Ionicons
                      name="arrow-up-outline"
                      style={{ transform: [{ rotate: '45deg' }] }}
                      color={c.quiet}
                      size={17}
                    />
                  </View>
                  {!!quote && <Text style={s.excerpt}>“{quote}”</Text>}
                </View>
              </Pressable>
            </Enter>
          )
        })}
      </View>
    </>
  )
}

function Journal({ story, game, onInspect }: Pick<Props, 'story' | 'game' | 'onInspect'>) {
  const { proofs, solved } = game.state
  const listing = listingFor(story)
  const [open, setOpen] = useState<number | null>(solved - 1)
  const cue = useCue()
  return (
    <>
      {story.questions.length === solved && (
        <Text style={[s.prose, { marginBottom: 12 }]}>
          {game.state.ending !== null
            ? 'Revisit your deductions or read the ending you chose.'
            : listingFor(story) === premiere
              ? 'Review the evidence before you name the killer.'
              : listing.finalQuestion}
        </Text>
      )}
      {proofs.map((ids, i) => {
        const q = story.questions[i]
        return (
          <View key={i} style={s.entry}>
            <Pressable
              accessibilityRole="button"
              accessibilityState={{ expanded: open === i }}
              onPress={() => {
                cue('tap')
                setOpen(open === i ? null : i)
              }}
              style={(p) => [s.entryHead, pressed(p)]}
            >
              <Text style={s.kicker}>{pad(i + 1)}</Text>
              <Image
                source={art[listing === premiere ? frame(q) : (listing.frames[i] ?? listing.artwork)]}
                style={s.still}
              />
              <Text style={[s.section, s.grow]}>{q.title}</Text>
              <Ionicons name={open === i ? 'chevron-up' : 'chevron-down'} color={c.quiet} size={19} />
            </Pressable>
            {open === i && <Proof story={story} index={i} ids={ids} onInspect={onInspect} archive />}
          </View>
        )
      })}
    </>
  )
}

function Dock({
  story,
  game,
  onPhone,
  onAccuse,
  alongsidePhone,
  review,
  back,
}: Omit<Props, 'onInspect'> & {
  review: boolean
  back: () => void
}) {
  const { state, dispatch } = game
  const { solved, selected, revealing, failed } = state
  const q = story.questions[solved]
  const active = q && !review && !revealing
  const help = active && failed ? correction(q, selected) : null
  const cue = useCue()
  const connect = () => {
    cue(proves(q, selected) ? (q.reconstruction ? 'switch' : 'solve') : 'miss')
    dispatch({ type: 'check' })
  }
  const count = q ? required(q) : 0
  return (
    <View style={s.footer}>
      {active && selected.length > 0 && (
        <View style={s.controls}>
          {Array.from({ length: count }, (_, i) => {
            const id = selected[i]
            const text = id ? name(get(story, id)) : 'Choose another'
            const weak = help && !help.keep.includes(id)
            const color = weak ? c.wrong : id ? c.acid : c.quiet
            return (
              <React.Fragment key={i}>
                {i > 0 && (
                  <View style={s.joint}>
                    <Ionicons
                      name={help ? 'unlink' : 'link'}
                      size={20}
                      color={help ? c.wrong : id ? c.acid : c.quiet}
                    />
                  </View>
                )}
                {id ? (
                  <Enter style={s.grow} key={id} scale={0.93} y={5} duration={180}>
                    <Pressable
                      accessibilityRole="button"
                      accessibilityLabel={'Deselect ' + text}
                      onPress={() => dispatch({ type: 'select', id })}
                      style={(p) => [s.chip, weak && s.weak, pressed(p)]}
                    >
                      <Text style={[s.chipName, { color }]} numberOfLines={2}>
                        {text}
                      </Text>
                      <Ionicons name="close" color={color} size={15} />
                    </Pressable>
                  </Enter>
                ) : (
                  <View style={[s.grow, s.slot]}>
                    <Text style={s.meta}>{text}</Text>
                  </View>
                )}
              </React.Fragment>
            )
          })}
        </View>
      )}
      {help && (
        <Enter y={0} x={7} duration={170}>
          <Text style={s.wrong} accessibilityLiveRegion="assertive">
            {help.reason}
          </Text>
        </Enter>
      )}
      <View style={[s.controls, { gap: 10 }]}>
        {!review && !alongsidePhone && (
          <Action secondary label="Phone" icon="phone-portrait-outline" onPress={onPhone} />
        )}
        {!q ? (
          <Action
            label={
              state.ending !== null
                ? 'View ending'
                : listingFor(story) === premiere
                  ? 'Name the killer'
                  : 'Final question'
            }
            icon={state.ending !== null ? 'book-outline' : 'arrow-forward'}
            onPress={onAccuse}
          />
        ) : review ? (
          <Action label="Back to deduction" icon="arrow-back" onPress={back} />
        ) : revealing ? (
          <Action label="Continue" icon="arrow-forward" onPress={() => dispatch({ type: 'continue' })} />
        ) : help ? (
          <Action
            label={help.keep.length ? 'Keep the lead' : 'Try another pair'}
            icon="refresh"
            onPress={() => dispatch({ type: 'retry' })}
          />
        ) : (
          <Action
            label={'Connect  ' + selected.length + '/' + count}
            icon="link"
            disabled={selected.length !== count}
            onPress={connect}
          />
        )}
      </View>
    </View>
  )
}

export function Board(props: Props) {
  const { story, game, onInspect } = props
  const { solved, hints, revealing } = game.state
  const [review, setReview] = useState(false)
  const q = story.questions[solved]
  const history = !q || review
  const Rebuild = game.state.reconstructing && q?.reconstruction ? reconstructions[q.reconstruction] : null
  const scroll = useRef<React.ComponentRef<typeof ScrollView>>(null)
  const cue = useCue()
  useEffect(() => {
    if (!hints) return
    setReview(false)
    scroll.current?.scrollTo({ y: 0, animated: false })
  }, [hints])
  if (Rebuild)
    return (
      <View style={s.page}>
        <Rebuild
          story={story}
          readIds={game.state.readIds}
          onPhone={props.alongsidePhone ? undefined : props.onPhone}
          done={() => {
            cue('solve')
            game.dispatch({ type: 'reconstructed' })
          }}
        />
      </View>
    )
  const recovered = story.items.filter((i) => i.unlock === solved + 1).length
  return (
    <View style={s.page}>
      <ScrollView
        key={history ? 'journal' : revealing ? 'reveal' : solved}
        ref={scroll}
        style={s.grow}
        contentContainerStyle={s.content}
      >
        <Scene
          story={story}
          q={q}
          index={solved}
          total={story.questions.length}
          finished={game.state.ending !== null}
          matched={!!revealing}
          history={history}
          review={() => {
            cue('switch')
            setReview(true)
          }}
        />
        <View style={s.body}>
          {history ? (
            <Journal story={story} game={game} onInspect={onInspect} />
          ) : revealing ? (
            <>
              <Proof story={story} index={solved} ids={revealing} onInspect={onInspect} />
              {recovered > 0 && (
                <View style={s.unlocked}>
                  <Ionicons name="cloud-download-outline" size={19} color={c.acid} />
                  <Text style={s.note}>
                    Continue to recover {recovered === 1 ? 'one more record' : recovered + ' more records'}.
                  </Text>
                </View>
              )}
            </>
          ) : (
            <>
              <Text style={s.prose}>{q.prompt}</Text>
              <Hints story={story} game={game} onInspect={onInspect} />
              <Pins story={story} game={game} onInspect={onInspect} />
            </>
          )}
        </View>
      </ScrollView>
      <Dock {...props} review={review} back={() => setReview(false)} />
    </View>
  )
}

const s = StyleSheet.create({
  page: { flex: 1, backgroundColor: c.ink },
  grow: { flex: 1, minWidth: 0 },
  content: { alignSelf: 'center', width: '100%', maxWidth: 690, paddingBottom: 26 },
  body: { paddingHorizontal: 19 },
  between: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    minHeight: 44,
    flexWrap: 'wrap',
    gap: 6,
  },
  inline: { flexDirection: 'row', alignItems: 'center', gap: 7 },
  scene: { paddingHorizontal: 19, paddingVertical: 10, overflow: 'hidden', gap: 7 },
  backdrop: { height: '100%', width: '100%' },
  kicker: { fontSize: 11, fontWeight: '700', letterSpacing: 1.5, color: c.acid },
  tool: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    minHeight: 38,
    paddingHorizontal: 11,
    borderRadius: 20,
    backgroundColor: '#17121CD9',
    borderWidth: 1,
    borderColor: c.line,
  },
  toolText: { fontSize: 14, lineHeight: 19, fontWeight: '500', color: c.paper, flexShrink: 1 },
  heading: { fontSize: 41, lineHeight: 46, fontFamily: 'InstrumentSerif', color: c.paper },
  section: { fontSize: 26, lineHeight: 32, fontFamily: 'InstrumentSerif', color: c.paper },
  prose: { fontSize: 16, lineHeight: 23, color: c.paper },
  reveal: { fontSize: 18, lineHeight: 27, color: c.paper },
  note: { fontSize: 14, lineHeight: 21, color: c.quiet, flexShrink: 1 },
  meta: { fontSize: 12, lineHeight: 16, color: c.quiet },
  hints: { borderBottomWidth: 1, borderColor: c.line, paddingBottom: 4, marginBottom: 7 },
  hintActions: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    flexWrap: 'wrap',
  },
  hintBlock: {
    paddingHorizontal: 13,
    paddingVertical: 10,
    backgroundColor: '#FFF4DE0B',
    gap: 5,
    marginTop: 10,
    borderRadius: 10,
  },
  hintCopy: { fontSize: 15, lineHeight: 22, color: c.paper },
  target: { borderTopWidth: 1, borderColor: c.line, minHeight: 46, paddingTop: 5 },
  link: { minHeight: 44, flexDirection: 'row', alignItems: 'center', gap: 5 },
  tip: { fontSize: 14, lineHeight: 20, color: c.quiet, marginBottom: 12 },
  empty: {
    backgroundColor: '#211923',
    borderRadius: 14,
    padding: 21,
    gap: 5,
    alignItems: 'center',
    marginTop: 6,
    borderWidth: 1,
    borderColor: c.line,
  },
  ticket: {
    borderRadius: 5,
    borderColor: c.line,
    borderWidth: 1,
    marginBottom: 8,
    paddingHorizontal: 7,
    paddingVertical: 5,
    backgroundColor: '#150F17',
    alignItems: 'center',
    transform: [{ rotate: '-4deg' }],
  },
  teeth: { flexDirection: 'row', gap: 5 },
  tooth: { width: 6, height: 4, borderRadius: 1, backgroundColor: '#FFF4DE42' },
  emptyTitle: { fontFamily: 'InstrumentItalic', fontSize: 29, lineHeight: 34, color: c.paper },
  emptyCopy: { fontSize: 15, lineHeight: 21, color: c.quiet, textAlign: 'center', maxWidth: 290 },
  source: {
    overflow: 'hidden',
    borderRadius: 13,
    borderWidth: 1,
    borderColor: c.line,
    backgroundColor: c.panel,
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 8,
  },
  picked: { backgroundColor: '#E0F35A12', borderColor: c.acid },
  replace: { backgroundColor: '#FFAF9610', borderColor: c.wrong },
  sourceMain: {
    flex: 1,
    minWidth: 0,
    paddingHorizontal: 11,
    paddingVertical: 13,
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
  },
  sourceName: { fontSize: 15, lineHeight: 20, fontWeight: '600', color: c.paper, marginTop: 3 },
  thumbnail: { width: 39, height: 47, borderRadius: 5 },
  inspect: {
    width: 45,
    height: 44,
    justifyContent: 'center',
    alignItems: 'center',
    borderLeftWidth: 1,
    borderColor: c.line,
  },
  used: {
    minHeight: 50,
    alignItems: 'center',
    flexDirection: 'row',
    gap: 7,
    marginTop: 10,
    borderTopWidth: 1,
    borderColor: c.line,
  },
  proof: { marginVertical: 13 },
  proofRow: { flexDirection: 'row', gap: 9 },
  track: { width: 14, alignItems: 'center', justifyContent: 'center' },
  thread: { position: 'absolute', height: '50%', width: 1, backgroundColor: c.acid },
  node: {
    width: 11,
    height: 11,
    borderRadius: 6,
    backgroundColor: c.ink,
    borderWidth: 2,
    borderColor: c.acid,
    zIndex: 1,
  },
  quote: {
    flex: 1,
    borderRadius: 10,
    backgroundColor: '#FFF4DE0A',
    paddingVertical: 11,
    paddingHorizontal: 13,
    marginVertical: 4,
    gap: 6,
  },
  excerpt: { fontFamily: 'InstrumentItalic', fontSize: 23, lineHeight: 27, color: c.paper },
  unlocked: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  entry: { borderTopWidth: 1, borderColor: c.line },
  entryHead: { flexDirection: 'row', gap: 11, minHeight: 68, alignItems: 'center', paddingVertical: 9 },
  still: { width: 47, height: 39, borderRadius: 6 },
  footer: { borderTopWidth: 1, borderColor: c.line, paddingHorizontal: 16, paddingVertical: 12, gap: 9 },
  controls: { flexDirection: 'row', width: '100%', maxWidth: 620, alignSelf: 'center' },
  chip: {
    flex: 1,
    flexDirection: 'row',
    minHeight: 44,
    alignItems: 'center',
    paddingHorizontal: 9,
    justifyContent: 'space-between',
    gap: 3,
    borderRadius: 9,
    backgroundColor: '#E0F35A15',
  },
  weak: { backgroundColor: '#FFAF961B' },
  slot: {
    minHeight: 44,
    alignItems: 'center',
    justifyContent: 'center',
    paddingHorizontal: 7,
    borderRadius: 9,
    borderWidth: 1,
    borderColor: c.line,
    borderStyle: 'dashed',
  },
  chipName: { fontSize: 13, lineHeight: 16, fontWeight: '500', flexShrink: 1 },
  joint: { alignItems: 'center', justifyContent: 'center', width: 33 },
  wrong: {
    fontSize: 14,
    lineHeight: 20,
    color: c.wrong,
    textAlign: 'center',
    maxWidth: 530,
    alignSelf: 'center',
  },
  action: {
    alignItems: 'center',
    justifyContent: 'center',
    flexDirection: 'row',
    gap: 7,
    paddingHorizontal: 12,
    paddingVertical: 12,
    minHeight: 49,
    backgroundColor: c.acid,
    borderRadius: 26,
  },
  actionText: { fontSize: 15, fontWeight: '600', flexShrink: 1, textAlign: 'center' },
  secondary: {
    width: 105,
    paddingHorizontal: 10,
    borderWidth: 1,
    backgroundColor: c.ink,
    borderColor: c.line,
  },
  disabled: { backgroundColor: '#433546' },
})
