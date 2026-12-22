import type { ReactNode } from 'react'
import { Pressable, ScrollView, StyleSheet, Text, View } from 'react-native'
import Ionicons from '@expo/vector-icons/Ionicons'
import { Enter } from '../motion'
import type { Story } from '../model'
import { Round, Button, c, s, touch } from '../shell/common'

export type Task = { done: () => void; onPhone?: () => void; story: Story; readIds?: string[] }

type Props = Pick<Task, 'onPhone'> & {
  title: string
  question: string
  children: ReactNode
  error?: string
  hint?: string
  assist?: string
  onAssist?: () => void
  action: string
  onCommit: () => void
  ready?: boolean
}

// Keep the controls in their own row, even when the evidence is taller than the phone.
export function Workbench({
  title,
  question,
  children,
  error,
  hint,
  assist,
  onAssist,
  onPhone,
  action,
  onCommit,
  ready = true,
}: Props) {
  return (
    <>
      <ScrollView style={s.flex} contentContainerStyle={styles.sheet}>
        <Enter style={{ gap: 14 }}>
          <View style={s.between}>
            <Text accessibilityRole="header" style={[s.eyebrow, { flexShrink: 1 }]}>
              {title}
            </Text>
            {assist && (
              <Pressable
                accessibilityLabel={assist}
                accessibilityRole="button"
                onPress={onAssist}
                style={(p) => [s.row, s.center, styles.assist, touch(p)]}
              >
                <Ionicons name={hint ? 'sparkles-outline' : 'bulb-outline'} size={17} color={c.accent} />
                <Text style={[s.detail, { color: c.paper, flexShrink: 1 }]}>{hint ? assist : 'Hint'}</Text>
              </Pressable>
            )}
          </View>
          <Text style={s.para}>{question}</Text>
          {children}
        </Enter>
      </ScrollView>
      <View style={styles.dock}>
        {(error || hint) && (
          <Text
            accessibilityLiveRegion="polite"
            style={[s.detail, { textAlign: 'center' }, error ? { color: '#FFAF96' } : null]}
          >
            {error || hint}
          </Text>
        )}
        <View style={s.row}>
          {onPhone && <Round label="Phone" icon="phone-portrait-outline" onPress={onPhone} />}
          <View style={s.flex}>
            {ready ? (
              <Button label={action} onPress={onCommit} />
            ) : (
              <View
                accessibilityRole="button"
                accessibilityLabel={action}
                accessibilityState={{ disabled: true }}
                style={[s.action, { backgroundColor: '#433546' }]}
              >
                <Text style={[s.actionText, { color: c.quiet }]}>{action}</Text>
              </View>
            )}
          </View>
        </View>
      </View>
    </>
  )
}

const styles = StyleSheet.create({
  assist: {
    paddingHorizontal: 9,
    gap: 5,
    borderColor: c.line,
    borderWidth: 1,
    borderRadius: 22,
    minHeight: 44,
    maxWidth: '58%',
  },
  sheet: {
    width: '100%',
    maxWidth: 600,
    alignSelf: 'center',
    paddingHorizontal: 18,
    paddingTop: 8,
    paddingBottom: 12,
  },
  dock: {
    borderTopWidth: 1,
    borderColor: c.line,
    paddingVertical: 10,
    paddingHorizontal: 16,
    width: '100%',
    maxWidth: 600,
    alignSelf: 'center',
    gap: 8,
  },
})
