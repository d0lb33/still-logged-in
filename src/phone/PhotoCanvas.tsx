import Ionicons from '@expo/vector-icons/Ionicons'
import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import {
  Animated,
  Easing,
  Image,
  Platform,
  Pressable,
  StyleSheet,
  Text,
  View,
  type GestureResponderEvent,
} from 'react-native'
import { art } from '../art'
import type { Item } from '../model'
import { nativeDriver, useReducedMotion } from '../motion'
import { paper, useAspectRatio } from './device'
import { fit, pageStep, zoomAt, type Point, type Pose, type Size } from './photoMotion'

export type Album = { photos: Item[]; index: number; show: (item: Item) => void }
type Props = {
  image: string
  title: string
  album?: Album
  enlarge?: () => void
  dismiss?: () => void
  active?: boolean
  toolsHidden?: boolean
  toggleTools?: () => void
}

const gap = 12
// Only the photo owns touch gestures. Keep page zoom and scrolling everywhere else.
const surface =
  Platform.OS === 'web' ? { ...StyleSheet.absoluteFill, touchAction: 'none' } : StyleSheet.absoluteFill
type Touch = { locationX: number; locationY: number }
function contact(points: readonly Touch[], size: Size) {
  const [a, b = a] = points
  return {
    x: (a.locationX + b.locationX - size.width) / 2,
    y: (a.locationY + b.locationY - size.height) / 2,
    span: Math.hypot(a.locationX - b.locationX, a.locationY - b.locationY),
  }
}

type Drag = {
  start: ReturnType<typeof contact>
  pose: Pose
  time: number
  mode: 'idle' | 'pan' | 'page' | 'down' | 'pinch'
  multi: boolean
  dx: number
  dy: number
}

// Preload only the adjacent frames. Each keeps its own decoded aspect ratio
// when it moves to the middle, including on the web where assets are blobs.
function Slide({
  image,
  offset,
  pan,
  scale,
  ratio,
}: {
  image: string
  offset: number
  pan: Animated.ValueXY
  scale: Animated.Value
  ratio: { current: number }
}) {
  const { ratio: aspect, loaded } = useAspectRatio(image)
  useLayoutEffect(() => {
    if (offset === 0) ratio.current = aspect
  }, [aspect, offset, ratio])
  return (
    <View style={[StyleSheet.absoluteFill, { overflow: 'hidden', transform: [{ translateX: offset }] }]}>
      <Animated.View
        testID={offset === 0 ? 'photo-current' : undefined}
        style={[
          StyleSheet.absoluteFill,
          !offset && { transform: [...pan.getTranslateTransform(), { scale }] },
        ]}
      >
        <Image
          source={art[image]}
          style={{ width: '100%', height: '100%' }}
          resizeMode="contain"
          onLoad={loaded}
          fadeDuration={0}
        />
      </Animated.View>
    </View>
  )
}

export function PhotoCanvas({
  image,
  title,
  album,
  enlarge,
  dismiss,
  active = true,
  toolsHidden,
  toggleTools,
}: Props) {
  const reduced = useReducedMotion()
  const [size, setSize] = useState({ width: 0, height: 0 })
  const [zoom, setZoom] = useState(1)
  const ratio = useRef(1)
  const pose = useRef(fit)
  const drag = useRef<Drag | null>(null)
  const pending = useRef<{ point: Point; timer: ReturnType<typeof setTimeout> } | null>(null)
  const [scale] = useState(() => new Animated.Value(1))
  const [pan] = useState(() => new Animated.ValueXY())
  const [track] = useState(() => new Animated.ValueXY())
  const paging = useRef(false)
  const index = album?.index ?? 0
  const stride = size.width + gap

  function cancelTap() {
    if (pending.current) clearTimeout(pending.current.timer)
    pending.current = null
  }
  useLayoutEffect(() => {
    drag.current = null
    paging.current = false
    track.setValue(fit)
    apply(fit)
    setZoom(1)
    return () => {
      cancelTap()
      track.stopAnimation()
      pan.stopAnimation()
      scale.stopAnimation()
    }
  }, [image, index, active, scale, pan, track])
  // Preserve the zoom when the immersive viewer hides its bars.
  useLayoutEffect(() => {
    const current = pose.current
    if (current.scale > 1) apply(zoomAt(size, ratio.current, current, fit, fit, current.scale))
  }, [size])

  function timing(duration: number) {
    return { easing: Easing.bezier(0.2, 0.8, 0.23, 1), duration, useNativeDriver: nativeDriver }
  }
  function apply(next: Pose, animate = false) {
    pose.current = next
    if (animate && !reduced) {
      Animated.parallel([
        Animated.timing(pan, { ...timing(215), toValue: { x: next.x, y: next.y } }),
        Animated.timing(scale, { ...timing(215), toValue: next.scale }),
      ]).start()
    } else {
      pan.setValue(next)
      scale.setValue(next.scale)
    }
  }
  function toggle(point: Point = fit) {
    cancelTap()
    const next = pose.current.scale > 1 ? fit : zoomAt(size, ratio.current, fit, point, point, 2.5)
    apply(next, true)
    setZoom(next.scale)
  }
  function tap(point: Point) {
    const last = pending.current
    cancelTap()
    if (last && Math.hypot(last.point.x - point.x, last.point.y - point.y) < 42) {
      toggle(point)
      return
    }
    const timer = setTimeout(() => {
      pending.current = null
      if (toggleTools) toggleTools()
      else if (enlarge && pose.current.scale === 1) enlarge()
      else toggle(point)
    }, 265)
    pending.current = { point, timer }
  }
  function settle(step: number) {
    const next = step && album ? album.photos[index + step] : undefined
    const finish = () => {
      paging.current = false
      if (next) album?.show(next)
      else track.setValue(fit)
    }
    if (reduced) return finish()
    paging.current = !!next
    Animated.timing(track, {
      ...timing(next ? 195 : 155),
      toValue: { x: next ? -step * stride : 0, y: 0 },
    }).start(({ finished }) => {
      if (finished) finish()
    })
  }
  function begin(e: GestureResponderEvent) {
    const touches = e.nativeEvent.touches
    if (paging.current || !touches.length) return
    const multi = touches.length > 1 || !!drag.current?.multi
    if (multi) cancelTap()
    else if (pending.current) clearTimeout(pending.current.timer)
    // Rebase when a finger lands or lifts. A pinch may turn into a pan,
    // never a swipe or a tap on the rest of the same gesture.
    track.setValue(fit)
    drag.current = {
      start: contact(touches, size),
      pose: pose.current,
      time: Date.now(),
      mode: touches.length > 1 ? 'pinch' : 'idle',
      multi,
      dx: 0,
      dy: 0,
    }
  }
  function move(e: GestureResponderEvent) {
    const g = drag.current
    const touches = e.nativeEvent.touches
    if (!g || !touches.length) return
    const pinching = touches.length > 1
    if (pinching !== (g.mode === 'pinch')) return begin(e)
    const now = contact(touches, size)
    const { start } = g
    if (g.mode === 'pinch') {
      const next = zoomAt(
        size,
        ratio.current,
        g.pose,
        start,
        now,
        (g.pose.scale * now.span) / Math.max(1, start.span),
      )
      apply(next)
      setZoom(Math.round(next.scale * 10) / 10)
      return
    }
    g.dx = now.x - start.x
    g.dy = now.y - start.y
    if (g.mode === 'idle') {
      if (Math.hypot(g.dx, g.dy) < 6) return
      cancelTap()
      if (g.pose.scale > 1 || g.multi) g.mode = 'pan'
      else if (album && Math.abs(g.dx) > Math.abs(g.dy)) g.mode = 'page'
      else g.mode = 'down'
    }
    if (g.mode === 'pan') {
      apply(zoomAt(size, ratio.current, g.pose, start, now, g.pose.scale))
    } else if (g.mode === 'page') {
      const edge = !album?.photos[index + (g.dx < 0 ? 1 : -1)]
      const distance = Math.min(Math.abs(g.dx), stride)
      track.setValue({ x: Math.sign(g.dx) * (edge ? distance / (4 + distance / 40) : distance), y: 0 })
    } else if (dismiss) track.setValue({ x: 0, y: Math.max(0, g.dy) })
  }
  function release(cancelled: boolean) {
    const g = drag.current
    drag.current = null
    if (!g) return
    if (g.multi || g.mode === 'pan') {
      if (pose.current.scale < 1.04) apply(fit, true)
      setZoom(pose.current.scale)
    } else if (!cancelled && g.mode === 'idle') {
      tap(g.start)
    } else if (!cancelled && g.mode === 'down' && dismiss && g.dy > Math.min(120, size.height / 5)) {
      dismiss()
    } else {
      settle(cancelled || g.mode !== 'page' ? 0 : pageStep(g.dx, Date.now() - g.time, size.width))
    }
  }

  useEffect(() => {
    if (!active || Platform.OS !== 'web') return
    const key = (e: KeyboardEvent) => {
      if (e.ctrlKey || e.metaKey || e.altKey || e.defaultPrevented || paging.current || drag.current) return
      if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
        if (!album || pose.current.scale > 1) return
        cancelTap()
        settle(e.key === 'ArrowLeft' ? -1 : 1)
      } else if (['+', '=', '-', '0'].includes(e.key)) {
        cancelTap()
        const next =
          e.key === '0'
            ? fit
            : zoomAt(
                size,
                ratio.current,
                pose.current,
                fit,
                fit,
                pose.current.scale + (e.key === '-' ? -0.5 : 0.5),
              )
        apply(next, true)
        setZoom(next.scale)
      } else return
      e.preventDefault()
    }
    document.addEventListener('keydown', key)
    return () => document.removeEventListener('keydown', key)
  })
  const slides = album ? album.photos.slice(Math.max(0, index - 1), index + 2) : []
  return (
    <View style={s.frame}>
      <View
        testID="photo-canvas"
        style={surface}
        onLayout={({ nativeEvent: { layout } }) =>
          setSize((prev) =>
            prev.width === layout.width && prev.height === layout.height
              ? prev
              : { width: layout.width, height: layout.height },
          )
        }
        onStartShouldSetResponder={() => true}
        onResponderTerminationRequest={() => false}
        onResponderStart={begin}
        onResponderMove={move}
        onResponderEnd={(e) => {
          if (e.nativeEvent.touches.length) begin(e)
        }}
        onResponderRelease={() => release(false)}
        onResponderTerminate={() => {
          cancelTap()
          release(true)
        }}
        accessibilityRole="image"
        accessibilityLabel={title}
        accessibilityHint="Pinch or double-tap to zoom. Drag to inspect details."
      >
        <Animated.View
          pointerEvents="none"
          style={[StyleSheet.absoluteFill, { transform: track.getTranslateTransform() }]}
        >
          {slides.length ? (
            slides.map((pic, i) => (
              <Slide
                key={pic.id}
                image={pic.image!}
                offset={(i - Math.min(1, index)) * stride}
                {...{ pan, scale, ratio }}
              />
            ))
          ) : (
            <Slide image={image} offset={0} {...{ pan, scale, ratio }} />
          )}
        </Animated.View>
      </View>
      {!!enlarge && (
        <Pressable
          accessibilityRole="button"
          accessibilityLabel={'Enlarge ' + title}
          onPress={enlarge}
          style={({ pressed }) => [s.tool, { right: 10 }, pressed && s.pressed]}
        >
          <Ionicons name="expand-outline" size={20} color={paper} />
        </Pressable>
      )}
      {!toolsHidden && (
        <Pressable
          accessibilityRole="button"
          accessibilityLabel={zoom > 1 ? 'Tap to fit' : 'Zoom in'}
          onPress={() => toggle()}
          style={({ pressed }) => [s.tool, { left: 10 }, pressed && s.pressed]}
        >
          <Ionicons name={zoom > 1 ? 'remove' : 'search-outline'} size={19} color={paper} />
          <Text style={s.zoom}>{Number(zoom.toFixed(1))}×</Text>
        </Pressable>
      )}
    </View>
  )
}

const s = StyleSheet.create({
  frame: { flex: 1, overflow: 'hidden', backgroundColor: '#050507' },
  tool: {
    position: 'absolute',
    bottom: 9,
    height: 44,
    minWidth: 44,
    paddingHorizontal: 10,
    gap: 3,
    borderRadius: 22,
    alignItems: 'center',
    justifyContent: 'center',
    flexDirection: 'row',
    backgroundColor: '#08090CCC',
    borderWidth: StyleSheet.hairlineWidth,
    borderColor: '#ffffff35',
  },
  zoom: { color: paper, fontWeight: '600', fontSize: 14, fontVariant: ['tabular-nums'] },
  pressed: { opacity: 0.58 },
})
