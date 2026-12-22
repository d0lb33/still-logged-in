import 'fast-text-encoding'
import { Canvas, type CanvasRef } from 'react-native-webgpu'
import { useEffect, useRef } from 'react'
import { PixelRatio, StyleSheet, View } from 'react-native'
import { Player, type WorldProps } from './run'

export function WorldView(props: WorldProps) {
  const canvas = useRef<CanvasRef>(null)
  const player = useRef<Player>(undefined)
  const size = useRef({ width: 1, height: 1, ratio: PixelRatio.get() })
  const begin = useRef<(() => void) | undefined>(undefined)
  if (player.current) player.current.props = props
  useEffect(() => {
    let live = true
    const start = async () => {
      begin.current = undefined
      try {
        const adapter = await navigator.gpu.requestAdapter({ powerPreference: 'high-performance' })
        if (!adapter) throw Error('No graphics adapter')
        const device = await adapter.requestDevice({
          requiredFeatures: [...adapter.features].filter((f) => f !== 'timestamp-query') as GPUFeatureName[],
        })
        const context = canvas.current?.getContext('webgpu')
        if (!live || !context) return
        const p = new Player(
          {
            canvas: context.canvas as unknown as HTMLCanvasElement,
            context: context as unknown as GPUCanvasContext,
            device: device as unknown as GPUDevice,
            present: () => context.present(),
          },
          props,
          size.current,
        )
        player.current = p
        await p.start()
      } catch (error) {
        if (live) props.onError?.(error)
      }
    }
    // The surface has no size until its first layout.
    if (size.current.width > 1) void start()
    else begin.current = () => void start()
    return () => {
      live = false
      player.current?.dispose()
      player.current = undefined
    }
  }, [props.film, props.quality, props.shot?.name])
  return (
    <View
      style={StyleSheet.absoluteFill}
      onLayout={({ nativeEvent: { layout } }) => {
        size.current = { width: Math.max(1, layout.width), height: Math.max(1, layout.height), ratio: PixelRatio.get() }
        player.current?.resize(size.current)
        begin.current?.()
      }}
      onTouchMove={({ nativeEvent: t }) =>
        player.current?.look((t.pageX / size.current.width) * 2 - 1, (t.pageY / size.current.height) * 2 - 1)
      }
      onTouchEnd={() => player.current?.look(0, 0)}
    >
      <Canvas ref={canvas} style={StyleSheet.absoluteFill} />
    </View>
  )
}
