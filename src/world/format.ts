import { unzlibSync } from 'fflate'

// Reads the files written by films/export.py: a JSON header, then a pool of
// delta-coded buffers. Portrait and landscape layouts share whatever they can.
export type Vec3 = [number, number, number]
export type SurfaceSpec = {
  fx?: 'beam' | 'film' | 'burn' | 'road' | 'plank' | 'sea' | 'water' | 'caustics'
  color?: Vec3
  rough?: number
  metal?: number
  coat?: number
  sheen?: number
  glass?: number
  alpha?: number
  glow?: Vec3
  power?: number
  amount?: number
  speed?: number
  falloff?: number
  unlit?: boolean
  grain?: [number, number]
  mottled?: [number, number]
  map?: string
  light?: string
  cut?: string
  dial?: string
  tracks?: { power?: number; burn?: number }
}
type MeshSpec = {
  count: number
  tris: number
  p0: Vec3
  p1: Vec3
  uv0?: [number, number]
  uv1?: [number, number]
  p: number
  n: number
  uv?: number
  i: number
  glow?: number
  groups?: number
}
type TrackSpec = { n: number; base: number[]; live?: number[]; span?: number[]; at?: number }
export type DrawSpec = { m: number; g: number; poses?: number[]; show?: number; flags?: number }
export type LightSpec = {
  kind: 'area' | 'point' | 'spot' | 'sun'
  name: string
  color: Vec3
  pose: number
  energy: number
  size: number | [number, number]
  dull?: 1
  cone?: number
  blend?: number
}
export type ShotSpec = {
  frames: number
  exposure: number
  fstop: number
  camera: number
  sky: number
  draws: DrawSpec[]
  lights: LightSpec[]
  evening?: boolean
  groups?: { scale: number; dim: number }[]
  air?: { density: number; color: Vec3; at: Vec3; size: Vec3; anisotropy: number; patchy: number }
}
export type Shape = 'tall' | 'wide'
type Header = {
  film: string
  fps: number
  frames: number
  cuts: { shot: string; at: number; count: number; overlap: number }[]
  images: string[]
  materials: SurfaceSpec[]
  meshes: MeshSpec[]
  tracks: TrackSpec[]
  shapes: Record<Shape, Record<string, ShotSpec>>
}
export type Geometry = {
  position: Float32Array
  normal: Float32Array
  uv?: Float32Array
  index: Uint16Array | Uint32Array
  // Recorded light: four bytes per vertex for every lamp group, interleaved.
  glow?: Uint8Array
  groups: number
}

// A recorded curve. Channels that never change are stored as a single number.
export class Track {
  readonly moves: boolean
  private readonly rows: (Uint16Array | null)[]
  constructor(
    readonly spec: TrackSpec,
    pool: ArrayBuffer,
    start: number,
  ) {
    this.rows = spec.base.map(() => null)
    this.moves = !!spec.live
    spec.live?.forEach((channel, k) => {
      const row = new Uint16Array(pool, start + spec.at! + k * spec.n * 2, spec.n).slice()
      for (let i = 1; i < row.length; i++) row[i] += row[i - 1]
      this.rows[channel] = row
    })
  }
  private scale(channel: number) {
    return this.spec.span![this.spec.live!.indexOf(channel)] / 65535
  }
  at(frame: number, channel = 0) {
    const { base, n } = this.spec
    const row = this.rows[channel]
    if (!row) return base[channel]
    const f = Math.max(0, Math.min(n - 1, frame))
    const i = Math.min(n - 2, Math.floor(f))
    const k = f - i
    return base[channel] + (row[i] + (row[i + 1] - row[i]) * k) * this.scale(channel)
  }
  // For things that switch rather than move.
  step(frame: number, channel = 0) {
    return this.at(Math.floor(frame + 1e-4), channel)
  }
  peak(channel = 0) {
    let best = 0
    let top = -Infinity
    for (let i = 0; i < this.spec.n; i++) {
      const v = this.at(i, channel)
      if (v > top) {
        top = v
        best = i
      }
    }
    return { frame: best, value: top }
  }
}

export class World {
  readonly head: Header
  readonly tracks: Track[]
  private readonly pool: ArrayBuffer
  private readonly start: number
  private readonly shapes = new Map<number, Geometry>()
  constructor(packed: Uint8Array) {
    const raw = unzlibSync(packed)
    const view = new DataView(raw.buffer, raw.byteOffset, raw.byteLength)
    if (view.getUint32(0, true) !== 0x57494c53) throw Error('Not a world file')
    const size = view.getUint32(4, true)
    let text = ''
    for (let i = 8; i < 8 + size; i += 8192)
      text += String.fromCharCode(...raw.subarray(i, Math.min(i + 8192, 8 + size)))
    this.head = JSON.parse(text)
    // A fresh copy guarantees the alignment that typed arrays ask for.
    this.pool = raw.slice(8 + size).buffer as ArrayBuffer
    this.start = 0
    this.tracks = this.head.tracks.map((t) => new Track(t, this.pool, this.start))
  }
  geometry(id: number): Geometry {
    const known = this.shapes.get(id)
    if (known) return known
    const m = this.head.meshes[id]
    const { count } = m
    const spread = (at: number, size: number, base: number[], span: number[]) => {
      const out = new Float32Array(count * size)
      for (let c = 0; c < size; c++) {
        const row = new Uint16Array(this.pool, this.start + at + c * count * 2, count)
        const step = span[c] / 65535
        let v = 0
        for (let i = 0; i < count; i++) {
          v = (v + row[i]) & 65535
          out[i * size + c] = base[c] + v * step
        }
      }
      return out
    }
    const normal = new Float32Array(count * 3)
    const packed = new Int8Array(this.pool, this.start + m.n, count * 3)
    for (let c = 0; c < 3; c++)
      for (let i = 0; i < count; i++) normal[i * 3 + c] = packed[c * count + i] / 127
    const steps = new Int32Array(this.pool, this.start + m.i, m.tris * 3)
    const index = count > 65535 ? new Uint32Array(steps.length) : new Uint16Array(steps.length)
    let v = 0
    for (let i = 0; i < steps.length; i++) {
      v += steps[i]
      index[i] = v
    }
    const groups = m.groups ?? 0
    let glow: Uint8Array | undefined
    if (groups) {
      glow = new Uint8Array(count * groups * 4)
      for (let g = 0; g < groups; g++)
        for (let c = 0; c < 3; c++) {
          const row = new Uint8Array(this.pool, this.start + m.glow! + (g * 3 + c) * count, count)
          let v = 0
          for (let i = 0; i < count; i++) {
            v = (v + row[i]) & 255
            glow[(i * groups + g) * 4 + c] = v
          }
        }
    }
    const made: Geometry = {
      glow,
      groups,
      position: spread(m.p, 3, m.p0, m.p1),
      normal,
      uv: m.uv === undefined ? undefined : spread(m.uv, 2, m.uv0!, m.uv1!),
      index,
    }
    this.shapes.set(id, made)
    return made
  }
}
