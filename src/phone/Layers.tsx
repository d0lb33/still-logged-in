import { useLayoutEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import { Animated, Easing, Platform, PanResponder, StyleSheet, View } from 'react-native'
import { nativeDriver, useReducedMotion } from '../motion'

// Keep the outgoing scene during its transition. A rapid second tap cancels
// the in-flight transition instead of waiting for its completion callback.
export function useLayer<T>(screen: T | undefined, duration: number) {
  const reduced = useReducedMotion()
  const [last, setLast] = useState(screen)
  const progress = useRef(new Animated.Value(0)).current
  const open = !!screen
  useLayoutEffect(() => {
    if (screen) setLast(screen)
  }, [screen])
  useLayoutEffect(() => {
    const toValue = open ? 1 : 0
    if (reduced) {
      progress.setValue(toValue)
      if (!open) setLast(undefined)
      return
    }
    const anim = Animated.timing(progress, {
      toValue,
      duration: open ? duration : 170,
      easing: Easing.bezier(0.2, 0.76, 0.23, 1),
      useNativeDriver: nativeDriver,
    })
    anim.start(({ finished }) => {
      if (finished && !open) setLast(undefined)
    })
    return () => anim.stop()
  }, [open, reduced, progress, duration])
  return { scene: screen ?? last, progress }
}

// RN Web leaves hidden layer buttons in the tab order. Exclude the whole
// subtree while it sits under the active screen, without losing scroll state.
const onLayer = (node: unknown) => {
  if (Platform.OS === 'web' && node instanceof HTMLElement) node.inert = false
}
const offLayer = (node: unknown) => {
  if (Platform.OS === 'web' && node instanceof HTMLElement) node.inert = true
}
export function layerProps(visible: boolean) {
  return {
    ref: visible ? onLayer : offLayer,
    pointerEvents: visible ? ('auto' as const) : ('none' as const),
    accessibilityElementsHidden: !visible,
    importantForAccessibility: visible ? ('auto' as const) : ('no-hide-descendants' as const),
    'aria-hidden': !visible,
  }
}

export function Sheet({
  children,
  width,
  progress,
  back,
  shown,
  backgroundColor,
  edgeSwipe = true,
}: {
  children: ReactNode
  width: number
  progress: Animated.Value
  back: () => void
  shown: boolean
  backgroundColor: string
  edgeSwipe?: boolean
}) {
  return (
    <Animated.View
      {...layerProps(shown)}
      style={[
        StyleSheet.absoluteFill,
        {
          backgroundColor,
          opacity: progress.interpolate({ inputRange: [0, 0.5, 1], outputRange: [0, 1, 1] }),
          transform: [{ translateX: progress.interpolate({ inputRange: [0, 1], outputRange: [width, 0] }) }],
        },
      ]}
    >
      {children}
      {edgeSwipe && shown && <Edge progress={progress} width={width} back={back} />}
    </Animated.View>
  )
}

function settle(progress: Animated.Value, reduced: boolean) {
  if (reduced) progress.setValue(1)
  else
    Animated.timing(progress, {
      toValue: 1,
      duration: 190,
      easing: Easing.out(Easing.cubic),
      useNativeDriver: nativeDriver,
    }).start()
}

export function Edge({
  width,
  progress,
  back,
}: {
  width: number
  progress: Animated.Value
  back: () => void
}) {
  const reduced = useReducedMotion()
  const latest = useRef(back)
  latest.current = back
  const swipe = useMemo(
    () =>
      PanResponder.create({
        onStartShouldSetPanResponder: () => true,
        onPanResponderMove: (_, { dx, dy }) => {
          if (!reduced && dx > Math.abs(dy)) progress.setValue(Math.max(0, 1 - dx / width))
        },
        onPanResponderRelease: (_, { dx, dy, vx }) => {
          if (dx > Math.abs(dy) && (dx > width * 0.28 || (dx > 24 && vx > 0.65))) latest.current()
          else settle(progress, reduced)
        },
        onPanResponderTerminate: () => settle(progress, reduced),
      }),
    [progress, width, reduced],
  )
  return <View {...swipe.panHandlers} style={g.edge} />
}

type BarProps = {
  height: number
  progress: Animated.Value
  home: () => void
  previous?: (direction: number) => void
  light: boolean
}
export function HomeBar(props: BarProps) {
  const { height, progress, light, home, previous } = props
  const reduced = useReducedMotion()
  const latest = useRef(props)
  latest.current = props
  const swipe = useMemo(() => {
    let vertical: boolean | undefined
    return PanResponder.create({
      onStartShouldSetPanResponder: () => true,
      onPanResponderGrant: () => {
        vertical = undefined
      },
      onPanResponderMove: (_, { dx, dy }) => {
        if (vertical === undefined && Math.max(Math.abs(dx), Math.abs(dy)) > 8)
          vertical = Math.abs(dy) > Math.abs(dx)
        if (vertical && !reduced) progress.setValue(Math.max(0.15, Math.min(1, 1 + dy / (height * 0.56))))
      },
      onPanResponderRelease: (_, { dx, dy, vy, vx }) => {
        if (vertical && (dy < -64 || (dy < -20 && vy < -0.52))) latest.current.home()
        else if (!vertical && (Math.abs(dx) > 55 || (Math.abs(dx) > 26 && Math.abs(vx) > 0.55)))
          latest.current.previous?.(Math.sign(dx))
        else if (Math.abs(dx) < 8 && Math.abs(dy) < 8) latest.current.home()
        else settle(progress, reduced)
      },
      onPanResponderTerminate: () => settle(progress, reduced),
    })
  }, [progress, height, reduced])
  return (
    <View
      {...swipe.panHandlers}
      accessible
      accessibilityRole="button"
      accessibilityLabel="Go to home screen"
      accessibilityHint={
        previous ? 'Swipe up to go home or sideways for the last app' : 'Swipe up to go home'
      }
      onAccessibilityTap={home}
      accessibilityActions={[{ name: 'activate' }]}
      onAccessibilityAction={(e) => {
        if (e.nativeEvent.actionName === 'activate') home()
      }}
      style={g.bar}
    >
      <View style={[g.handle, { backgroundColor: light ? '#17171b' : '#fafafa' }]} />
    </View>
  )
}
const g = StyleSheet.create({
  edge: {
    position: 'absolute',
    left: 0,
    top: 52,
    bottom: 0,
    width: 16,
    ...(Platform.OS === 'web' ? { touchAction: 'none' } : {}),
  },
  bar: {
    alignItems: 'center',
    justifyContent: 'center',
    height: 26,
    ...(Platform.OS === 'web' ? { touchAction: 'none' } : {}),
  },
  handle: { height: 5, width: 112, borderRadius: 3, opacity: 0.9 },
})
