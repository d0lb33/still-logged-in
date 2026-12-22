import { useLayoutEffect } from 'react'
import { Platform } from 'react-native'

// Mobile browsers can send the click for a long press to the newly mounted
// backdrop or one of its actions. Only accept clicks from a new pointer down
// or keyboard. The hold itself can last as long as the player wants.
export function useHoldReleaseGuard(enabled = true) {
  useLayoutEffect(() => {
    if (Platform.OS !== 'web' || !enabled) return
    const suppressRelease = (event: MouseEvent) => {
      if (!event.detail) return
      event.preventDefault()
      event.stopPropagation()
    }
    const allowTaps = () => window.removeEventListener('click', suppressRelease, true)
    window.addEventListener('click', suppressRelease, true)
    window.addEventListener('pointerdown', allowTaps, { capture: true, once: true })
    return () => {
      allowTaps()
      window.removeEventListener('pointerdown', allowTaps, true)
    }
  }, [enabled])
}
