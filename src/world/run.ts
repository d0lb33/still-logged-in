import { World } from './format'
import { pictures, worlds, type Film } from './films'
import { bytes, picture } from './files'
import type { Quality, Stage as StageType, StageOptions } from './stage'

export type WorldProps = {
  film: Film
  paused?: boolean
  quality?: Quality
  // One shot, going round for ever, instead of the whole film.
  shot?: { name: string; from: number; to: number }
  onReady?: () => void
  // Seconds into the film.
  onTime?: (seconds: number) => void
  onEnd?: () => void
  onError?: (error: unknown) => void
}
type Surface = Pick<StageOptions, 'canvas' | 'context' | 'device' | 'present'>
export type Size = { width: number; height: number; ratio: number }

const opened = new Map<Film, Promise<World>>()
const open = (film: Film) => {
  let world = opened.get(film)
  if (!world) {
    world = bytes(worlds[film]).then((packed) => new World(packed))
    // A failed read should not stop the next try. Keep one world in memory at a time.
    world.catch(() => opened.delete(film))
    opened.clear()
    opened.set(film, world)
  }
  return world
}

// Owns the renderer and its clock. The views only hand it a canvas and a size.
export class Player {
  private stage?: StageType
  private frame = 0
  private last = 0
  private raf = 0
  private live = true
  private ended = false
  private slow = 0
  private size: Size = { width: 1, height: 1, ratio: 1 }
  constructor(
    private readonly surface: Surface,
    public props: WorldProps,
    size: Size,
  ) {
    this.size = size
  }
  async start() {
    try {
      const { film } = this.props
      // Browsers without WebGPU draw the same scenes the slow way, so ask less of them.
      const quality = this.surface.device || (globalThis.navigator as { gpu?: unknown })?.gpu ? (this.props.quality ?? 'medium') : 'low'
      // The engine is large, so nothing pays for it until a scene opens.
      const { Stage } = require('./stage') as typeof import('./stage')
      const world = await open(film)
      if (!this.live) return
      const stage = new Stage({ ...this.surface, world, quality, image: (name) => picture(pictures[name]) })
      this.stage = stage
      stage.resize(this.size.width, this.size.height, this.size.ratio)
      await stage.load(undefined, this.props.shot?.name)
      if (!this.live) return
      this.frame = (this.props.shot?.from ?? 0) * 24
      this.props.onReady?.()
      this.last = performance.now()
      this.raf = requestAnimationFrame(this.tick)
    } catch (error) {
      if (this.live) this.props.onError?.(error)
    }
  }
  private tick = (now: number) => {
    if (!this.live || !this.stage) return
    this.raf = requestAnimationFrame(this.tick)
    const step = Math.max(0, now - this.last)
    this.last = now
    if (this.props.paused || this.ended) return
    // A long pause is a hiccup, not something to skip over.
    this.frame += (Math.min(step, 100) / 1000) * 24
    try {
      const { shot } = this.props
      if (shot) {
        const span = (shot.to - shot.from) * 24
        const at = (this.frame - shot.from * 24) % (span * 2)
        this.stage.draw(shot.name, shot.from * 24 + (at > span ? span * 2 - at : at))
      } else {
        const total = this.stage.frames
        if (this.frame >= total) {
          this.ended = true
          this.stage.render(total - 1, 0)
          this.props.onEnd?.()
          return
        }
        this.stage.render(this.frame, Math.min(1, this.frame / 10, (total - this.frame) / 14))
        this.props.onTime?.(this.frame / 24)
      }
      // Trade sharpness for smoothness when a phone cannot keep up.
      this.slow = this.slow * 0.96 + step * 0.04
      if (this.slow > 26) {
        this.stage.lighten()
        this.slow = 17
      }
    } catch (error) {
      this.live = false
      this.props.onError?.(error)
    }
  }
  look(x: number, y: number) {
    this.stage?.look(x, y)
  }
  resize(size: Size) {
    this.size = size
    this.stage?.resize(size.width, size.height, size.ratio)
  }
  dispose() {
    this.live = false
    cancelAnimationFrame(this.raf)
    this.stage?.dispose()
  }
}
