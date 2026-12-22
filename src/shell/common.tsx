import { Enter, nativeDriver, useReducedMotion } from '../motion'
import { useRef, type ComponentProps, type ReactNode } from 'react'
import { Animated, Image, Pressable, StyleSheet, Text, View } from 'react-native'
import Ionicons from '@expo/vector-icons/Ionicons'
import { LinearGradient } from 'expo-linear-gradient'
import { art } from '../art'

export const c = {
  ink: '#18121C',
  deep: '#0D0A10',
  paper: '#FFF4DE',
  accent: '#E0F35A',
  quiet: '#CBBEC2',
  line: '#FFF4DE33',
}
export const s = StyleSheet.create({
  flex: { flex: 1, minWidth: 0 },
  row: { flexDirection: 'row', alignItems: 'center', gap: 12 },
  between: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: 12 },
  action: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 12,
    paddingVertical: 15,
    paddingHorizontal: 26,
    backgroundColor: c.accent,
    borderRadius: 40,
    minHeight: 54,
  },
  actionText: { fontSize: 16, color: c.ink, fontWeight: '600', flexShrink: 1, textAlign: 'center' },
  outline: { backgroundColor: '#18121C88', borderWidth: 1, borderColor: c.line },
  round: {
    width: 44,
    height: 44,
    borderRadius: 22,
    backgroundColor: '#18121C99',
    borderWidth: 1,
    borderColor: c.line,
    alignItems: 'center',
    justifyContent: 'center',
  },
  eyebrow: {
    color: c.accent,
    fontSize: 11,
    fontWeight: '700',
    letterSpacing: 2.1,
    textTransform: 'uppercase',
  },
  title: { fontFamily: 'InstrumentSerif', fontSize: 48, lineHeight: 51, color: c.paper },
  para: { color: c.paper, fontSize: 17, lineHeight: 26 },
  detail: { color: c.quiet, fontSize: 14, lineHeight: 21 },
  center: { alignItems: 'center', justifyContent: 'center' },
  wrap: { width: '100%', maxWidth: 550, alignSelf: 'center', padding: 24, gap: 18 },
})
type Icon = ComponentProps<typeof Ionicons>['name']
export const touch = ({ pressed }: { pressed: boolean }) => ({ opacity: pressed ? 0.65 : 1 })
export function Round({ label, icon, onPress }: { label: string; icon: Icon; onPress: () => void }) {
  return (
    <Pressable
      accessibilityLabel={label}
      accessibilityRole="button"
      style={(p) => [s.round, touch(p)]}
      onPress={onPress}
    >
      <Ionicons name={icon} size={21} color={c.paper} />
    </Pressable>
  )
}
export function Button({
  label,
  icon,
  onPress,
  outline = false,
  accent = c.accent,
}: {
  label: string
  icon?: Icon
  onPress: () => void
  outline?: boolean
  accent?: string
}) {
  const scale = useRef(new Animated.Value(1)).current
  const still = useReducedMotion()
  function spring(toValue: number) {
    if (still) return
    Animated.spring(scale, {
      toValue,
      stiffness: 455,
      damping: 25,
      mass: 0.72,
      useNativeDriver: nativeDriver,
    }).start()
  }
  return (
    <Animated.View style={{ transform: [{ scale }] }}>
      <Pressable
        accessibilityLabel={label}
        accessibilityRole="button"
        onPressIn={() => spring(0.959)}
        onPressOut={() => spring(1)}
        onHoverIn={() => spring(1.022)}
        onHoverOut={() => spring(1)}
        onPress={onPress}
        style={(p) => [s.action, { backgroundColor: accent }, outline && s.outline, touch(p)]}
      >
        {icon && <Ionicons name={icon} size={18} color={outline ? c.paper : c.ink} />}
        <Text style={[s.actionText, outline && { color: c.paper }]}>{label}</Text>
      </Pressable>
    </Animated.View>
  )
}
export function Logo() {
  return (
    <View style={[s.row, { gap: 6 }]}>
      <Text
        accessibilityRole="header"
        style={{ fontSize: 30, letterSpacing: -0.5, fontFamily: 'InstrumentSerif', color: c.paper }}
      >
        Still <Text style={{ fontFamily: 'InstrumentItalic' }}>Logged</Text> In
      </Text>
      <View style={{ width: 7, height: 7, borderRadius: 4, backgroundColor: c.accent }} />
    </View>
  )
}
export function Ambient({ source = 'booth' }: { source?: string }) {
  return (
    <View style={StyleSheet.absoluteFill} pointerEvents="none">
      <Image source={art[source]} blurRadius={10} style={{ width: '100%', height: '100%', opacity: 0.46 }} />
      <LinearGradient style={StyleSheet.absoluteFill} colors={['#0D0A1088', '#18121C55', '#0D0A10EE']} />
    </View>
  )
}
export function Fade({ children }: { children: ReactNode }) {
  return (
    <Enter y={0} duration={270} style={s.flex}>
      {children}
    </Enter>
  )
}
