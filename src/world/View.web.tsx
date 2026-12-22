import { useEffect, useRef } from 'react'
import { StyleSheet, View } from 'react-native'
import { Player, type WorldProps } from './run'

export function WorldView(props: WorldProps) {
  const host = useRef<any>(null)
  const player = useRef<Player>(undefined)
  if (player.current) player.current.props = props
  useEffect(() => {
    const box = host.current as HTMLElement
    const canvas = document.createElement('canvas')
    canvas.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;display:block'
    canvas.setAttribute('aria-hidden', 'true')
    box.appendChild(canvas)
    const size = () => ({
      width: Math.max(1, box.clientWidth),
      height: Math.max(1, box.clientHeight),
      ratio: window.devicePixelRatio,
    })
    const p = new Player({ canvas }, props, size())
    player.current = p
    void p.start()
    const watch = new ResizeObserver(() => p.resize(size()))
    watch.observe(box)
    const lean = (e: PointerEvent) =>
      p.look((e.clientX / window.innerWidth) * 2 - 1, (e.clientY / window.innerHeight) * 2 - 1)
    window.addEventListener('pointermove', lean)
    return () => {
      window.removeEventListener('pointermove', lean)
      watch.disconnect()
      p.dispose()
      canvas.remove()
    }
  }, [props.film, props.quality, props.shot?.name])
  return <View ref={host} style={StyleSheet.absoluteFill} />
}
