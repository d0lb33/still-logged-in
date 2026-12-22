import { useEffect, useMemo, useRef } from 'react'
import { Animated, Easing, PanResponder, Platform, type ViewStyle } from 'react-native'
import { nativeDriver, useReducedMotion } from '../motion'

// Limit dragging to a sheet's header. A vertical drag in the body still
// belongs to its list, even with that list scrolled all the way to the top.
export const grabber: ViewStyle = {
  position: 'absolute',
  left: '50%',
  top: 5,
  marginLeft: -18,
  width: 36,
  height: 4,
  borderRadius: 2,
  backgroundColor: '#797481',
}
export const grabArea = Platform.OS === 'web' ? { touchAction: 'none', flexShrink: 0 } : undefined

export function useSheetDrag(onDismiss: () => void, enabled = true) {
  const reduced = useReducedMotion()
  const offset = useRef(new Animated.Value(0)).current
  const close = useRef(onDismiss)
  close.current = onDismiss
  useEffect(() => {
    offset.setValue(0)
    return () => offset.stopAnimation()
  }, [enabled, offset])
  const handlers = useMemo(() => {
    const reset = () =>
      Animated.spring(offset, {
        toValue: 0,
        overshootClamping: true,
        speed: 25,
        useNativeDriver: nativeDriver,
      }).start()
    return PanResponder.create({
      onMoveShouldSetPanResponderCapture: (_, { dy, dx, numberActiveTouches }) =>
        enabled && numberActiveTouches === 1 && dy > 9 && dy > 1.4 * Math.abs(dx),
      onPanResponderMove: (_, { dy }) => {
        if (!reduced) offset.setValue(Math.max(0, dy))
      },
      onPanResponderRelease: (_, { vy, dy }) => {
        if (dy < 84 && (dy < 26 || vy < 0.65)) return reset()
        if (reduced) return close.current()
        Animated.timing(offset, {
          toValue: Math.max(dy + 128, 230),
          duration: 125,
          easing: Easing.in(Easing.quad),
          useNativeDriver: nativeDriver,
        }).start(({ finished }) => {
          if (finished) close.current()
        })
      },
      onPanResponderTerminate: reset,
    }).panHandlers
  }, [enabled, reduced, offset])
  return {
    handlers,
    style: enabled
      ? {
          transform: [{ translateY: offset }],
          opacity: offset.interpolate({
            inputRange: [0, 100, 222],
            outputRange: [1, 0.88, 0],
            extrapolate: 'clamp',
          }),
        }
      : undefined,
  }
}
