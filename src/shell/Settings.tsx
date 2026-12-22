import { useRef, useState, type ReactNode } from 'react'
import { Platform, Pressable, StyleSheet, Text, View, type GestureResponderEvent } from 'react-native'
import Ionicons from '@expo/vector-icons/Ionicons'
import type { Settings as Values } from '../mobile/settings'
import { useCue } from '../sound'
import { Button, c, s, touch } from './common'

const drag = Platform.OS === 'web' ? ({ touchAction: 'none' } as object) : null

function Slider({
  label,
  value,
  change,
  disabled,
}: {
  label: string
  value: number
  change: (value: number) => void
  disabled?: boolean
}) {
  const width = useRef(1)
  const step = (by: number) => change(Math.round(Math.max(0, Math.min(1, value + by)) * 20) / 20)
  const move = (e: GestureResponderEvent) =>
    change(Math.round(Math.max(0, Math.min(1, (e.nativeEvent.locationX - 11) / (width.current - 22))) * 20) / 20)
  const percent = Math.round(value * 100)
  return (
    <View style={[style.row, disabled && { opacity: 0.4 }]}>
      <Text style={style.label}>{label}</Text>
      <View
        accessible
        focusable={!disabled}
        accessibilityRole="adjustable"
        accessibilityLabel={label + ' volume'}
        accessibilityState={{ disabled }}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={percent}
        accessibilityActions={[{ name: 'increment' }, { name: 'decrement' }]}
        onAccessibilityAction={(e) => step(e.nativeEvent.actionName === 'increment' ? 0.1 : -0.1)}
        {...(Platform.OS === 'web'
          ? ({
              onKeyDown: (e: { key: string; preventDefault: () => void }) => {
                const by = { ArrowRight: 0.05, ArrowUp: 0.05, ArrowLeft: -0.05, ArrowDown: -0.05 }[e.key]
                if (!by || disabled) return
                e.preventDefault()
                step(by)
              },
            } as object)
          : {})}
        onLayout={(e) => {
          width.current = e.nativeEvent.layout.width
        }}
        onStartShouldSetResponder={() => !disabled}
        onResponderTerminationRequest={() => false}
        onResponderGrant={move}
        onResponderMove={move}
        style={[style.track, drag]}
      >
        <View pointerEvents="none" style={style.rail}>
          <View style={[style.fill, { width: `${percent}%` }]} />
        </View>
        <View pointerEvents="none" style={style.lane}>
          <View style={[style.thumb, { left: `${percent}%` }]} />
        </View>
      </View>
      <Text style={style.value}>{percent}</Text>
    </View>
  )
}

function Switch({ label, note, on, change }: { label: string; note?: string; on: boolean; change: () => void }) {
  return (
    <Pressable
      accessibilityRole="switch"
      accessibilityLabel={label}
      accessibilityState={{ checked: on }}
      aria-checked={on}
      onPress={change}
      style={(p) => [style.row, note != null && { paddingVertical: 12 }, touch(p)]}
    >
      <View style={{ flex: 1, gap: 2 }}>
        <Text style={style.label}>{label}</Text>
        {note && <Text style={style.note}>{note}</Text>}
      </View>
      <View style={[style.switch, on && { backgroundColor: c.accent }]}>
        <View style={[style.knob, on && { alignSelf: 'flex-end', backgroundColor: c.ink }]} />
      </View>
    </Pressable>
  )
}

function Choice<T extends string>({
  label,
  note,
  value,
  options,
  change,
}: {
  label: string
  note?: string
  value: T
  options: [T, string][]
  change: (value: T) => void
}) {
  return (
    <View style={{ gap: 9, paddingVertical: 10 }}>
      <Text style={style.label}>{label}</Text>
      <View accessibilityRole="radiogroup" accessibilityLabel={label} style={style.choices}>
        {options.map(([id, name]) => (
          <Pressable
            key={id}
            accessibilityRole="radio"
            accessibilityLabel={label + ': ' + name}
            accessibilityState={{ checked: value === id }}
            aria-checked={value === id}
            onPress={() => change(id)}
            style={(p) => [style.choice, value === id && { backgroundColor: c.accent }, touch(p)]}
          >
            <Text style={[style.choiceText, value === id && { color: c.ink }]}>{name}</Text>
          </Pressable>
        ))}
      </View>
      {note && <Text style={style.note}>{note}</Text>}
    </View>
  )
}

function Group({ icon, title, children }: { icon: 'volume-high' | 'film' | 'hand-left'; title: string; children: ReactNode }) {
  return (
    <View style={style.group}>
      <View style={[s.row, { paddingBottom: 6 }]}>
        <Ionicons name={icon} size={17} color={c.accent} />
        <Text accessibilityRole="header" style={s.eyebrow}>
          {title}
        </Text>
      </View>
      {children}
    </View>
  )
}

export function Settings({
  settings,
  change,
  replay,
}: {
  settings: Values
  change: (next: Partial<Values>) => void
  replay?: () => void
}) {
  const cue = useCue()
  const [credits, show] = useState(false)
  const pick = (next: Partial<Values>) => {
    change(next)
    cue('tap')
  }
  const off = !settings.sound
  return (
    <>
      <Text style={s.title}>Settings</Text>
      <Group icon="volume-high" title="Sound">
        <Switch label="Sound" on={settings.sound} change={() => change({ sound: off })} />
        <Slider label="Overall" value={settings.master} disabled={off} change={(master) => change({ master })} />
        <Slider label="Music" value={settings.music} disabled={off} change={(music) => change({ music })} />
        <Slider label="Effects" value={settings.effects} disabled={off} change={(effects) => change({ effects })} />
        <Slider label="Ambience" value={settings.ambience} disabled={off} change={(ambience) => change({ ambience })} />
        <Text style={style.note}>Recordings you find on a phone always play when you tap them.</Text>
      </Group>
      <Group icon="film" title="Picture">
        <Choice
          label="Opening scenes"
          value={settings.openings}
          options={[
            ['always', 'Always'],
            ['once', 'First time'],
            ['never', 'Never'],
          ]}
          change={(openings) => pick({ openings })}
        />
        {replay && (
          <Button label="Watch this story’s opening" icon="play" outline onPress={replay} />
        )}
        <Choice
          label="Graphics"
          value={settings.quality}
          options={[
            ['low', 'Battery saver'],
            ['medium', 'Balanced'],
            ['high', 'Best'],
          ]}
          note="Applies to live 3D scenes. The picture softens by itself if a device cannot keep up."
          change={(quality) => pick({ quality })}
        />
        <Switch
          label="Captions"
          note="Describes what happens in opening scenes."
          on={settings.captions}
          change={() => pick({ captions: !settings.captions })}
        />
        <Switch
          label="Reduce motion"
          note="Skips opening scenes and calms transitions. Your device’s own setting is always respected."
          on={settings.still}
          change={() => pick({ still: !settings.still })}
        />
      </Group>
      {Platform.OS !== 'web' && (
        <Group icon="hand-left" title="Touch">
          <Choice
            label="Haptics"
            value={settings.haptics}
            options={[
              ['off', 'Off'],
              ['light', 'Light'],
              ['full', 'Full'],
            ]}
            change={(haptics) => pick({ haptics })}
          />
        </Group>
      )}
      <Pressable
        accessibilityRole="button"
        accessibilityState={{ expanded: credits }}
        onPress={() => show(!credits)}
        style={(p) => [style.row, touch(p)]}
      >
        <Text style={style.label}>Credits</Text>
        <Ionicons name={credits ? 'chevron-up' : 'chevron-down'} size={18} color={c.quiet} />
      </Pressable>
      {credits && (
        <Text style={s.detail}>
          Still Logged In. All characters and records are fictional. Scenes were modeled in Blender and are drawn live
          with three.js. Music and sound effects were synthesized for this game. Set in Instrument Serif by Rodrigo
          Fuenzalida and Jordan Egstad, with icons from Ionicons.
        </Text>
      )}
    </>
  )
}

const style = StyleSheet.create({
  group: { backgroundColor: '#FFF4DE0D', borderRadius: 20, padding: 18, borderWidth: 1, borderColor: '#FFF4DE18' },
  row: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: 14, minHeight: 50 },
  label: { color: c.paper, fontSize: 16, fontWeight: '500', minWidth: 78 },
  note: { color: c.quiet, fontSize: 13, lineHeight: 18 },
  track: { flex: 1, height: 44, justifyContent: 'center' },
  rail: { height: 4, marginHorizontal: 11, borderRadius: 2, backgroundColor: '#FFF4DE2E', overflow: 'hidden' },
  fill: { height: 4, backgroundColor: c.accent },
  lane: { position: 'absolute', left: 11, right: 11, top: 11, height: 22 },
  thumb: { position: 'absolute', width: 22, height: 22, marginLeft: -11, borderRadius: 11, backgroundColor: c.paper },
  value: { color: c.quiet, fontSize: 13, width: 28, textAlign: 'right', fontVariant: ['tabular-nums'] },
  switch: { width: 50, height: 30, borderRadius: 15, padding: 3, backgroundColor: '#FFF4DE2E' },
  knob: { width: 24, height: 24, borderRadius: 12, backgroundColor: c.paper },
  choices: { flexDirection: 'row', gap: 4, padding: 4, borderRadius: 16, backgroundColor: '#FFF4DE14' },
  choice: {
    flex: 1,
    minHeight: 44,
    borderRadius: 12,
    alignItems: 'center',
    justifyContent: 'center',
    paddingHorizontal: 4,
  },
  choiceText: { color: c.paper, fontSize: 14, fontWeight: '600', textAlign: 'center' },
})
