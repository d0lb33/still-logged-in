export type Size = { width: number; height: number }
export type Point = { x: number; y: number }
export type Pose = Point & { scale: number }
export const fit: Pose = { scale: 1, x: 0, y: 0 }
export const maxZoom = 5

// All coordinates are relative to the center of the untransformed viewport.
// Keep the same point of the image beneath the moving midpoint of the fingers.
export function zoomAt(
  viewport: Size,
  ratio: number,
  start: Pose,
  from: Point,
  to: Point,
  requested: number,
): Pose {
  const scale = Math.max(1, Math.min(maxZoom, requested))
  if (scale === 1) return fit
  const width = Math.min(viewport.width, viewport.height * ratio) * scale
  const constrain = (offset: number, overflow: number) => {
    if (overflow <= 0) return 0
    const max = overflow / 2
    return Math.min(max, Math.max(-max, offset))
  }
  return {
    scale,
    x: constrain(to.x - ((from.x - start.x) * scale) / start.scale, width - viewport.width),
    y: constrain(to.y - ((from.y - start.y) * scale) / start.scale, width / ratio - viewport.height),
  }
}

export function pageStep(dx: number, duration: number, width: number) {
  const distance = Math.abs(dx)
  const flick = distance > 22 && distance / Math.max(1, duration) > 0.55
  if (flick || distance > Math.min(100, width * 0.23)) return dx < 0 ? 1 : -1
  return 0
}
