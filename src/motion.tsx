import { createContext, useContext, useEffect, useRef, useState, type ReactNode } from 'react'
import { AccessibilityInfo, Animated, Easing, Platform, type ViewStyle, type StyleProp } from 'react-native'
export const nativeDriver = Platform.OS !== 'web'
const Motion = createContext(false)
export const useReducedMotion = () => useContext(Motion)
export function MotionRoot({ children, still = false }: { children: ReactNode; still?: boolean }) {
  const [reduce, set] = useState(() =>
    Platform.OS === 'web' ? window.matchMedia('(prefers-reduced-motion: reduce)').matches : true,
  )
  useEffect(() => {
    if (Platform.OS === 'web') {
      const m = window.matchMedia('(prefers-reduced-motion: reduce)')
      const update = () => set(m.matches)
      m.addEventListener('change', update)
      return () => m.removeEventListener('change', update)
    }
    let live = true
    const sub = AccessibilityInfo.addEventListener('reduceMotionChanged', set)
    AccessibilityInfo.isReduceMotionEnabled()
      .then((v) => {
        if (live) set(v)
      })
      .catch(() => {})
    return () => {
      live = false
      sub.remove()
    }
  }, [])
  return <Motion.Provider value={still || reduce}>{children}</Motion.Provider>
}
export function Enter({
  children,
  delay = 0,
  duration = 320,
  x = 0,
  y = 12,
  scale = 1,
  style,
}: {
  children: ReactNode
  delay?: number
  duration?: number
  x?: number
  y?: number
  scale?: number
  style?: StyleProp<ViewStyle>
}) {
  const reduce = useReducedMotion()
  const t = useRef(new Animated.Value(reduce ? 1 : 0)).current
  useEffect(() => {
    if (reduce) {
      t.setValue(1)
      return
    }
    const a = Animated.timing(t, {
      delay,
      duration,
      toValue: 1,
      easing: Easing.bezier(0.18, 0.8, 0.27, 1),
      useNativeDriver: nativeDriver,
      isInteraction: false,
    })
    a.start()
    return () => a.stop()
  }, [reduce, t, delay, duration])
  const from = (a: number, b = 0) => t.interpolate({ inputRange: [0, 1], outputRange: [a, b] })
  return (
    <Animated.View
      style={[
        style,
        {
          opacity: t,
          transform: [{ translateX: from(x) }, { translateY: from(y) }, { scale: from(scale, 1) }],
        },
      ]}
    >
      {children}
    </Animated.View>
  )
}
