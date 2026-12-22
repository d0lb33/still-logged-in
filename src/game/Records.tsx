import { useRoom } from '../shell/useRoom'
import { useState, useId, type ReactNode } from 'react'
import { Image, Pressable, Text, View, StyleSheet, useWindowDimensions } from 'react-native'
import Ionicons from '@expo/vector-icons/Ionicons'
import { c, s, touch } from '../shell/common'
import { art } from '../art'
import { Enter } from '../motion'
import { useCue } from '../sound'
import { Strip } from './Strip'
import { Workbench, type Task } from './Workbench'

function useMatch(answer: string[], advance: () => void) {
  const [selected, set] = useState<string[]>([])
  const [hint, help] = useState(false)
  const [failed, fail] = useState(false)
  const cue = useCue()

  function toggle(id: string) {
    cue('tap')
    fail(false)
    set(selected.includes(id) ? selected.filter((x) => x !== id) : [...selected, id].slice(-answer.length))
  }

  function onAssist() {
    fail(false)
    if (hint) {
      cue('tap')
      set(answer)
    } else help(true)
  }

  function onCommit() {
    if (selected.length === answer.length && answer.every((id) => selected.includes(id))) advance()
    else {
      cue('miss')
      fail(true)
    }
  }

  return {
    selected,
    hint,
    failed,
    controls: { ready: selected.length === answer.length, onCommit, onAssist },
    option: (id: string) => ({ selected: selected.includes(id), toggle: () => toggle(id) }),
  }
}

function Pick({
  label,
  description,
  selected,
  toggle,
  children,
  tile = false,
}: {
  label: string
  description: string
  selected: boolean
  toggle: () => void
  children: ReactNode
  tile?: boolean
}) {
  const descriptionId = useId()
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={label}
      accessibilityHint={description}
      aria-describedby={descriptionId}
      accessibilityState={{ selected }}
      onPress={toggle}
      style={(p) => [styles.choice, tile && styles.tile, selected && styles.highlight, touch(p)]}
    >
      <Text nativeID={descriptionId} style={{ display: 'none' }}>
        {description}
      </Text>
      {children}
      <View style={tile ? styles.mark : null}>
        <Ionicons
          name={selected ? 'checkmark-circle' : 'ellipse-outline'}
          size={21}
          color={selected ? c.accent : c.quiet}
        />
      </View>
    </Pressable>
  )
}

type Stage = Task & { advance: () => void }

export function Access(props: Task) {
  const [traced, trace] = useState(false)
  const cue = useCue()
  return traced ? (
    <Keys {...props} />
  ) : (
    <Route
      {...props}
      advance={() => {
        cue('connect')
        trace(true)
      }}
    />
  )
}

function Route({ story, onPhone, advance }: Stage) {
  const check = useMatch(['9:09:41', '9:14:02'], advance)
  const report = story.items.find((item) => item.id === 'door')!.body!
  const log = Array.from(report.matchAll(/(\d:\d\d:\d\d)\s+(IN|OUT)\s+(\d+)\s+([^\n]+)/g))
  const wrong = check.selected.some((t) => t.startsWith('6'))
    ? 'The suite was cleared at seven. The earlier visits were over by then.'
    : 'Trace one card both ways. Maya’s own card never came back down.'
  return (
    <Workbench
      title="Stairwell · 1 / 2"
      question="Trace the visitor’s trip. Mark the two taps that put someone upstairs with Maya at 9:12:16."
      onPhone={onPhone}
      action="Check route"
      {...check.controls}
      assist={check.hint ? 'Trace for me' : 'Help me trace the pass'}
      hint={
        check.hint ? 'Find one pass that went in before the glass broke and came out afterward.' : undefined
      }
      error={check.failed ? wrong : undefined}
    >
      <View style={{ gap: 5 }}>
        {log.map(([, time, direction, card, name]) => {
          const label = (direction === 'IN' ? 'Entry ' : 'Exit ') + time
          return (
            <Pick
              key={time}
              label={label}
              description={'Pass ' + card + ' · ' + name}
              {...check.option(time)}
            >
              <Text style={styles.time}>{time}</Text>
              <Text style={[styles.tag, { color: direction === 'IN' ? '#D4C1FD' : '#FFA688' }]}>
                {direction}
              </Text>
              <Text style={[s.flex, styles.name]}>
                #{card} · {name.split(',')[0]}
              </Text>
            </Pick>
          )
        })}
      </View>
      <Text style={s.detail}>
        Lobby reader · One minute each way on the stairs. The suite was empty at 7 PM.
      </Text>
    </Workbench>
  )
}

const staff = [
  ['sam', 'Sam Bell', 'Sound'],
  ['denny', 'Denny', 'Usher'],
  ['ruth', 'Ruth Vale', 'Owner'],
  ['kit', 'Kit Reyes', 'House'],
  ['maya', 'Maya Vale', 'Projection'],
] as const

const tags = [
  { id: 'star', icon: 'star', answer: 'ruth' },
  { id: 'moon', icon: 'moon', answer: 'sam' },
  { id: 'sun', icon: 'sunny', answer: 'kit' },
] as const

// Rebuild the closing register from the issue list and two handovers.
// An assignment can be replaced without clearing the other tags.
function Keys({ story, onPhone, done }: Task) {
  const [active, focus] = useState(0)
  const [holders, assign] = useState<string[]>(['', '', ''])
  const [hint, help] = useState(false)
  const [error, reject] = useState('')
  const cue = useCue()
  const issue = story.items.find((item) => item.id === 'door')!.body!
  const handovers = story.items
    .find((item) => item.id === 'handover')!
    .lines!.filter((line) => /\b(moon|sun)\b/i.test(line.text))
  const current = tags[active]

  function give(id: string) {
    cue('pin')
    reject('')
    // Moving a name to a new key leaves its old hook available.
    const next = holders.map((v, i) => (i === active ? id : v === id ? '' : v))
    assign(next)
    const unfilled = next.indexOf('')
    if (unfilled >= 0) focus(unfilled)
  }
  function check() {
    const incorrect = tags.findIndex((tag, i) => tag.answer !== holders[i])
    if (incorrect === -1) return done()
    cue('miss')
    focus(incorrect)
    reject(
      [
        'Only two keys moved. Which one stayed with its original holder?',
        'Follow the moon to the sound desk. Who works there tonight?',
        'Maya handed off the sun at seven. Who runs the house?',
      ][incorrect],
    )
  }
  return (
    <Workbench
      title="Cash office · 2 / 2"
      question="Pass 24 was locked inside. These keys went out at 6 PM. Tap each tag, then who held it at 9:09."
      onPhone={onPhone}
      action="Confirm access"
      ready={holders.every(Boolean)}
      onCommit={check}
      assist={hint ? 'Place keys for me' : 'Help me place the keys'}
      onAssist={() => {
        reject('')
        if (hint) {
          cue('pin')
          assign(tags.map((tag) => tag.answer))
        } else help(true)
      }}
      hint={
        hint
          ? 'Match the handovers to staff jobs. Leave a key with its original holder if it never moved.'
          : undefined
      }
      error={error || undefined}
    >
      <View style={[s.row, { gap: 6 }]}>
        {tags.map((tag, i) => {
          const issued = issue
            .split('\n')
            .find((line) => line.startsWith(tag.id[0].toUpperCase() + tag.id.slice(1) + ' '))
            ?.split(/\s+/)[1]
          const holder = staff.find(([id]) => id === holders[i])?.[1].split(' ')[0]
          return (
            <Pressable
              key={tag.id}
              accessibilityRole="button"
              accessibilityLabel={'Select ' + tag.id + ' key'}
              accessibilityHint={
                'Issued to ' + issued + '. ' + (holder ? 'Assigned to ' + holder : 'Unassigned')
              }
              accessibilityState={{ selected: i === active }}
              onPress={() => {
                cue('tap')
                focus(i)
                reject('')
              }}
              style={(p) => [s.flex, styles.keyCard, i === active && styles.highlight, touch(p)]}
            >
              <View style={[s.row, { gap: 5, flexWrap: 'wrap', justifyContent: 'center' }]}>
                <Ionicons name={tag.icon} size={16} color="#F5C583" />
                <Text style={[styles.name, { textTransform: 'capitalize' }]}>{tag.id}</Text>
              </View>
              <Text style={[s.detail, { fontSize: 13, textAlign: 'center' }]}>{issued}</Text>
              <Ionicons name="arrow-down" color={c.quiet} size={13} />
              <Enter key={holder} y={3} duration={160}>
                <Text style={[styles.name, { color: holder ? c.accent : c.quiet }]}>{holder ?? '?'}</Text>
              </Enter>
            </Pressable>
          )
        })}
      </View>
      <View style={styles.quote}>
        {handovers.map((line) => (
          <Text key={line.text} style={s.detail}>
            <Text style={styles.name}>
              {story.people.find((p) => p.id === line.from)?.name.split(' ')[0]}{' '}
            </Text>
            {line.text}
          </Text>
        ))}
      </View>
      <View style={s.between}>
        <Text accessibilityLiveRegion="polite" style={s.eyebrow}>
          Who holds the {current.id}?
        </Text>
        <Text style={styles.time}>{holders.filter(Boolean).length} / 3</Text>
      </View>
      <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 7 }}>
        {staff.map(([id, name, role]) => {
          const assigned = tags[holders.indexOf(id)]
          return (
            <Pressable
              key={id}
              accessibilityRole="button"
              accessibilityLabel={'Give ' + current.id + ' to ' + name}
              accessibilityHint={role + (assigned ? ', holds the ' + assigned.id + ' key' : '')}
              accessibilityState={{ selected: assigned === current }}
              onPress={() => give(id)}
              style={(p) => [styles.staff, assigned === current && styles.highlight, touch(p)]}
            >
              <View style={[s.row, { gap: 3 }]}>
                {assigned && <Ionicons name={assigned.icon} color="#F5C583" size={13} />}
                <Text style={styles.name}>{name.split(' ')[0]}</Text>
              </View>
              <Text style={[s.detail, { fontSize: 13 }]}>{role}</Text>
            </Pressable>
          )
        })}
      </View>
    </Workbench>
  )
}

export function Photo(props: Task) {
  const [matched, match] = useState(false)
  const cue = useCue()
  return matched ? (
    <Flashes {...props} />
  ) : (
    <Faces
      {...props}
      advance={() => {
        cue('connect')
        match(true)
      }}
    />
  )
}

const faces = [
  ['sam', 'Sam Bell', 'Round glasses and a beard'],
  ['ruth', 'Ruth Vale', 'Silver streaks, gold hoops and a blue shirt'],
  ['kit', 'Kit Reyes', 'Short hair, red eyeliner and hoops'],
]

function Faces({ onPhone, advance }: Stage) {
  const check = useMatch(['sam', 'kit'], advance)
  const { height } = useRoom()
  const maxWidth = Math.min(470, Math.max(325, height - 430))
  return (
    <Workbench
      title="Lobby portraits · 4419 · 1 / 2"
      question="Who’s in every frame? Tap the print to enlarge it. Choose two faces."
      onPhone={onPhone}
      action="Compare faces"
      {...check.controls}
      assist={check.hint ? 'Match faces for me' : 'Help me compare'}
      hint={
        check.hint
          ? 'Look past the props. Match the red eyeliner and hoop earrings on the left, the wire frames on the right.'
          : undefined
      }
      error={
        check.failed
          ? 'One face doesn’t fit. Compare the eyeliner and glasses in the first flash.'
          : undefined
      }
    >
      <View style={{ width: '100%', maxWidth, alignSelf: 'center' }}>
        <Strip confirmed={false} />
      </View>
      <View
        style={[
          s.row,
          { gap: 7, width: '100%', maxWidth: Math.min(420, maxWidth + 20), alignSelf: 'center' },
        ]}
      >
        {faces.map(([id, name, description]) => (
          <Pick tile key={id} label={'Identify ' + name} description={description} {...check.option(id)}>
            <View style={{ width: '100%', aspectRatio: 1.16 }}>
              <Image accessible={false} source={art[id]} style={{ width: '100%', height: '100%' }} />
            </View>
            <Text style={[styles.name, { textAlign: 'center', padding: 6 }]}>{name}</Text>
          </Pick>
        ))}
      </View>
    </Workbench>
  )
}

const poses = ['Facing the camera', 'Looking at each other', 'Kissing', 'Still kissing']

function Flashes({ story, readIds, onPhone, done }: Task) {
  const report = story.items.find((item) => item.id === 'jam')!.body!
  const times = Array.from(report.matchAll(/(\d:\d\d:\d\d) PM/g), (m) => m[1])
  const message = readIds?.includes('strip')
    ? story.items
        .find((item) => item.id === 'strip')
        ?.lines?.find((line) => line.text.includes('two flashes'))?.text
    : undefined
  const check = useMatch(['3', '4'], done)
  return (
    <Workbench
      title="Repair report · 4419 · 2 / 2"
      question={
        message
          ? 'Which two pictures would Kit have wanted to keep private?'
          : 'Which two pictures give away the secret between them?'
      }
      onPhone={onPhone}
      action="Save frames"
      {...check.controls}
      assist={check.hint ? 'Select frames for me' : 'Help me read the strip'}
      hint={
        check.hint ? 'They start out posing as work friends. Watch what happens when they turn.' : undefined
      }
      error={
        check.failed
          ? 'They could explain that as a joke at work. Which two frames show them kissing?'
          : undefined
      }
    >
      {message && (
        <Text style={[s.detail, styles.quote]}>
          <Text style={styles.name}>Kit </Text>
          {message}
        </Text>
      )}
      {[0, 2].map((start) => (
        <View key={start} style={[s.row, { maxWidth: 428, width: '100%', alignSelf: 'center' }]}>
          {times.slice(start, start + 2).map((time, column) => {
            const number = start + column + 1
            return (
              <Pick
                tile
                key={time}
                label={'Frame ' + number}
                description={time + ' PM · ' + poses[number - 1]}
                {...check.option(String(number))}
              >
                <View style={{ width: '100%', aspectRatio: 1.5, overflow: 'hidden' }}>
                  <Image
                    accessible={false}
                    source={art.strip}
                    style={{
                      position: 'absolute',
                      width: '200%',
                      height: '200%',
                      left: column === 0 ? '0%' : '-100%',
                      top: start === 0 ? '0%' : '-100%',
                    }}
                  />
                </View>
                <Text style={[styles.time, { textAlign: 'center', padding: 8 }]}>
                  {number} · {time}
                </Text>
              </Pick>
            )
          })}
        </View>
      ))}
      <Text style={[s.detail, { textAlign: 'center' }]}>Lobby booth · Camera time</Text>
    </Workbench>
  )
}

const styles = StyleSheet.create({
  keyCard: {
    alignItems: 'center',
    gap: 3,
    paddingVertical: 10,
    paddingHorizontal: 3,
    borderWidth: 1,
    borderRadius: 13,
    borderColor: c.line,
    backgroundColor: '#281F2B',
  },
  staff: {
    minWidth: '30%',
    flexGrow: 1,
    minHeight: 52,
    paddingVertical: 6,
    paddingHorizontal: 5,
    alignItems: 'center',
    borderRadius: 10,
    borderWidth: 1,
    backgroundColor: '#281F2B',
    borderColor: c.line,
  },
  choice: {
    paddingHorizontal: 11,
    paddingVertical: 10,
    gap: 9,
    minHeight: 46,
    borderColor: c.line,
    backgroundColor: '#281F2B',
    borderWidth: 1,
    borderRadius: 10,
    flexDirection: 'row',
    alignItems: 'center',
  },
  tile: {
    flex: 1,
    minWidth: 0,
    flexDirection: 'column',
    alignSelf: 'stretch',
    paddingVertical: 0,
    paddingHorizontal: 0,
    gap: 0,
    overflow: 'hidden',
  },
  mark: {
    position: 'absolute',
    top: 5,
    right: 5,
    backgroundColor: '#16111BE0',
    padding: 2,
    borderRadius: 18,
  },
  highlight: { borderColor: c.accent, backgroundColor: '#E0F35A17' },
  time: { fontVariant: ['tabular-nums'], color: c.paper, fontSize: 15, fontWeight: '600' },
  tag: { fontSize: 12, fontWeight: '700', width: 31 },
  name: { fontSize: 14, color: c.paper, fontWeight: '600' },
  quote: { gap: 6, borderLeftWidth: 2, borderLeftColor: '#CCA66F', paddingLeft: 12 },
})
