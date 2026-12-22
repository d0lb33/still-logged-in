import * as THREE from 'three/webgpu'
import * as TSL from 'three/tsl'
import type { SurfaceSpec, Vec3 } from './format'

// Shaders for everything the Blender sets are made of. TSL compiles them to
// WGSL on phones and to WGSL or GLSL in a browser.
// The published types do not describe most node arithmetic.
/* eslint-disable @typescript-eslint/no-explicit-any */
type N = any
const {
  abs, atan, cameraPosition, clamp, cos, cross, dFdx, diffuseContribution, dFdy, dot, exp, float, floor, Fn, fract, length, max,
  min, mix, normalize, normalGeometry, normalView, normalWorld, positionGeometry, positionView, positionWorld, pow,
  reflect, screenUV, select, sign, sin, smoothstep, texture, uniform, uv, vec2, vec3,
  viewportSharedTexture,
} = TSL as Record<string, N>

export type Live = { power: N; burn: N }
export type Kit = {
  time: N
  noise: THREE.Texture
  image: (name: string) => THREE.Texture
  sky: (direction: N) => N
  mirror: (height: number) => N
  mirrors: boolean
}
// Surfaces whose light was recorded only need the lamps for their highlights.
class RecordedMaterial extends THREE.MeshPhysicalNodeMaterial {
  setupVariants(builder?: N) {
    ;(THREE.MeshPhysicalNodeMaterial.prototype as N).setupVariants.call(this, builder)
    diffuseContribution.assign(vec3(0))
  }
}
const rgb = (v: Vec3) => vec3(...v)

// Tiling value noise. Red is broad, green is fine.
export function makeNoise(size = 256) {
  const data = new Uint8Array(size * size * 4)
  const layer = (cells: number, octaves: number, seed: number) => {
    const out = new Float32Array(size * size)
    let amp = 1
    let total = 0
    for (let o = 0; o < octaves; o++, cells *= 2, amp *= 0.5) {
      const c = Math.min(cells, size)
      const grid = new Float32Array(c * c)
      let s = seed + o * 977
      for (let i = 0; i < grid.length; i++) {
        s = (Math.imul(s, 1664525) + 1013904223) >>> 0
        grid[i] = s / 4294967296
      }
      const ease = (x: number) => x * x * (3 - 2 * x)
      for (let y = 0; y < size; y++)
        for (let x = 0; x < size; x++) {
          const u = (x / size) * c
          const v = (y / size) * c
          const i = Math.floor(u)
          const j = Math.floor(v)
          const p = ease(u - i)
          const q = ease(v - j)
          const g = (a: number, b: number) => grid[((b + c) % c) * c + ((a + c) % c)]
          out[y * size + x] +=
            amp * ((g(i, j) * (1 - p) + g(i + 1, j) * p) * (1 - q) + (g(i, j + 1) * (1 - p) + g(i + 1, j + 1) * p) * q)
        }
      total += amp
    }
    return out.map((v) => v / total)
  }
  const channels = [layer(8, 5, 11), layer(8, 6, 71), layer(8, 3, 131), layer(8, 5, 211)]
  for (let i = 0; i < size * size; i++)
    for (let c = 0; c < 4; c++) data[i * 4 + c] = Math.max(0, Math.min(255, (channels[c][i] * 1.5 - 0.25) * 255))
  const t = new THREE.DataTexture(data, size, size, THREE.RGBAFormat)
  t.wrapS = t.wrapT = THREE.RepeatWrapping
  t.magFilter = THREE.LinearFilter
  t.minFilter = THREE.LinearMipmapLinearFilter
  t.generateMipmaps = true
  t.anisotropy = 4
  t.needsUpdate = true
  return t
}

// Look the noise up on the plane the surface mostly faces.
const facing = (p: N) => {
  const n = abs(normalGeometry)
  return select(n.y.greaterThan(max(n.x, n.z)), p.xz, select(n.x.greaterThan(n.z), p.yz, p.xy))
}
const grit = (kit: Kit, scale: number, channel: 'x' | 'y') =>
  texture(kit.noise, facing(positionGeometry).mul(scale / 8))[channel]

// Bend the normal by the slope of a height, using screen derivatives.
const bumped = (height: N, depth: N) => {
  const n = normalView
  const px = dFdx(positionView)
  const py = dFdy(positionView)
  const r1 = cross(py, n)
  const r2 = cross(n, px)
  const det = dot(px, r1)
  const grad = sign(det).mul(dFdx(height).mul(r1).add(dFdy(height).mul(r2))).mul(depth)
  return normalize(abs(det).mul(n).sub(grad))
}

const ramp = (x: N, stops: [number, Vec3][]) => {
  let c = rgb(stops[0][1])
  for (let i = 1; i < stops.length; i++)
    c = mix(c, rgb(stops[i][1]), clamp(x.sub(stops[i - 1][0]).div(stops[i][0] - stops[i - 1][0]), 0, 1))
  return c
}

// Sunset: orange at the waterline, rose, then violet overhead, with long bands of cloud.
export const evening = (kit: Pick<Kit, 'noise'>) => (d: N) => {
  const around = atan(d.x, d.z.negate())
  const cloud = texture(kit.noise, vec2(around.mul(0.55), d.y.mul(2.7))).x
  const h = d.y.mul(0.5).add(0.5).sub(cloud.mul(0.16)).add(0.08)
  return ramp(h, [
    [0, [0.16, 0.05, 0.07]],
    [0.49, [0.5, 0.17, 0.12]],
    [0.505, [1.0, 0.42, 0.12]],
    [0.56, [1.0, 0.3, 0.17]],
    [0.66, [0.5, 0.17, 0.24]],
    [0.8, [0.14, 0.1, 0.26]],
    [1, [0.05, 0.06, 0.2]],
  ])
}

// The net of light on a pool floor.
const caustic = Fn(([p, t]: N[]) => {
  const q = fract(p.div(6.28318)).mul(6.28318).sub(250)
  let i = vec2(q)
  let c = float(1)
  for (let n = 0; n < 4; n++) {
    const k = t.mul(1 - 3.5 / (n + 1))
    i = q.add(vec2(cos(k.sub(i.x)).add(sin(k.add(i.y))), sin(k.sub(i.y)).add(cos(k.add(i.x)))))
    c = c.add(float(1).div(length(vec2(q.x.div(sin(i.x.add(k)).div(0.005)), q.y.div(cos(i.y.add(k)).div(0.005))))))
  }
  c = float(1.17).sub(pow(c.div(4), 1.4))
  return clamp(pow(abs(c), 8), 0, 3)
})

// Slope of a wind-blown surface: many small waves crossing. Exact, so it never breaks up.
const waves = (kit: Kit, p: N, size: number, speed: number, height: number, count = 9) => {
  let slope: N = vec2(0)
  let warp: N = p
  let k = 6.28318 / size
  let steep = height
  for (let i = 0; i < count; i++) {
    const a = i * 2.399 + 0.6
    const d = [Math.cos(a), Math.sin(a)]
    const phase = dot(warp, vec2(...d)).mul(k).add(kit.time.mul(speed * Math.sqrt(k)))
    // Sharper crests than a sine, and each wave rides on the ones before it.
    const push = exp(sin(phase).sub(1)).mul(cos(phase)).mul(steep)
    slope = slope.add(vec2(...d).mul(push))
    warp = warp.add(vec2(...d).mul(push).mul(-0.35 / k))
    k *= 1.27
    steep *= 0.86
  }
  return slope
}
const fresnel = (cosine: N, base: number) => float(base).add(pow(clamp(float(1).sub(cosine), 0, 1), 5).mul(1 - base))
const toEye = () => normalize(cameraPosition.sub(positionWorld))

export function makeSurface(spec: SurfaceSpec, kit: Kit, recorded?: N): { material: THREE.NodeMaterial; live: Live } {
  const live: Live = { power: uniform(spec.power ?? 0), burn: uniform(0) }
  const color = rgb(spec.color ?? [0.5, 0.5, 0.5])
  const lamp = [...(spec.glow ?? [0, 0, 0])] as Vec3
  // A pure red clips to orange in the print. Real neon carries a little blue.
  if (lamp[0] > 0.9 && lamp[1] < 0.09) lamp[2] = Math.max(lamp[2], 0.055)
  const glow = rgb(lamp)

  if (spec.fx === 'beam') {
    const m = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide })
    m.blending = THREE.AdditiveBlending
    const edge = pow(abs(dot(normalize(normalWorld), toEye())), 1.54)
    const fall = pow(clamp(float(1).sub(uv().y), 0, 1), spec.falloff ?? 1)
    // Smoke drifting through the light keeps the shaft from looking like a solid.
    const smoke = texture(kit.noise, positionWorld.xy.mul(0.055).add(vec2(kit.time.mul(0.012), kit.time.mul(-0.02)))).x
    m.colorNode = glow.mul(edge).mul(fall).mul(live.power).mul(smoke.mul(0.9).add(0.55))
    return { material: m, live }
  }
  if (spec.fx === 'burn') {
    const m = new THREE.MeshBasicNodeMaterial()
    const n = texture(kit.noise, uv().mul(vec2(0.8, 0.45))).y
    const front = n.mul(0.34).add(length(uv().sub(vec2(0.56, 0.42)))).sub(live.burn).add(0.6)
    m.colorNode = ramp(front, [
      [0.42, [0.004, 0.002, 0.001]],
      [0.47, [1.6, 0.9, 0.25]],
      [0.5, [0.5, 0.09, 0.01]],
      [0.54, [0.12, 0.03, 0.01]],
      [0.6, [1, 0.9, 0.72]],
    ]).mul(live.power)
    return { material: m, live }
  }
  if (spec.unlit) {
    const m = new THREE.MeshBasicNodeMaterial()
    m.colorNode = glow.mul(live.power)
    return { material: m, live }
  }
  if (spec.fx === 'water') {
    const m = new THREE.MeshBasicNodeMaterial()
    const p = positionWorld.xz
    const slope = waves(kit, p, 1.25, 0.75, 0.095)
    const n = normalize(vec3(slope.x, 1, slope.y))
    const eye = toEye()
    const under = viewportSharedTexture(screenUV.add(slope.mul(vec2(0.075, -0.075)))).rgb.mul(vec3(0.78, 0.97, 1))
    const bounce = reflect(eye.negate(), n)
    const above = kit.mirrors ? kit.mirror(-0.12)(slope.mul(0.3), float(0.8)) : kit.sky(vec3(bounce.x, abs(bounce.y), bounce.z))
    m.colorNode = mix(under, above, fresnel(max(dot(n, eye), 0), 0.02))
    return { material: m, live }
  }
  if (spec.fx === 'sea') {
    const m = new THREE.MeshBasicNodeMaterial()
    const far = length(positionWorld.sub(cameraPosition))
    const slope = waves(kit, positionWorld.xz.mul(vec2(0.5, 1)), 5, 1.1, 0.1).mul(clamp(float(26).div(far), 0.16, 1)).mul(vec2(0.14, 1))
    const n = normalize(vec3(slope.x, 1, slope.y))
    const eye = toEye()
    const bounce = reflect(eye.negate(), n)
    const d = normalize(vec3(bounce.x, abs(bounce.y).add(0.02), bounce.z))
    const sun = normalize(vec3(215, 14, -420))
    const glint = pow(max(dot(d, sun), 0), 420).mul(13).add(pow(max(dot(d, sun), 0), 60).mul(0.28))
    m.colorNode = mix(vec3(0.012, 0.03, 0.045), kit.sky(d).add(vec3(1, 0.36, 0.1).mul(glint)), fresnel(max(dot(n, eye), 0), 0.03).mul(0.9))
    return { material: m, live }
  }
  if (spec.glass === 1) {
    // A bead of water turns the view behind it upside down.
    const m = new THREE.MeshBasicNodeMaterial()
    const n = normalView
    const bent = viewportSharedTexture(screenUV.add(n.xy.mul(vec2(-0.09, 0.09)))).rgb
    const rim = pow(float(1).sub(abs(n.z)), 3)
    const spark = pow(max(dot(normalize(n), normalize(vec3(-0.5, 0.7, 0.5))), 0), 60)
    m.colorNode = bent.mul(float(1).sub(rim.mul(0.55))).add(bent.mul(spark.mul(1.6))).add(vec3(0.5, 0.7, 1).mul(spark.mul(0.12)))
    return { material: m, live }
  }

  const rich = !!(spec.coat || spec.sheen || spec.light)
  const m = recorded ? new RecordedMaterial() : rich ? new THREE.MeshPhysicalNodeMaterial() : new THREE.MeshStandardNodeMaterial()
  let base: N = color
  let rough: N = float(spec.rough ?? 0.5)
  let normal: N
  let shine: N = glow.mul(live.power)
  m.metalness = spec.metal ?? 0
  if (spec.coat) (m as THREE.MeshPhysicalNodeMaterial).clearcoat = spec.coat
  if (spec.coat) (m as THREE.MeshPhysicalNodeMaterial).clearcoatRoughness = 0.08
  if (spec.sheen) {
    ;(m as THREE.MeshPhysicalNodeMaterial).sheen = spec.sheen
    ;(m as THREE.MeshPhysicalNodeMaterial).sheenRoughness = 0.5
    ;(m as THREE.MeshPhysicalNodeMaterial).sheenColor = new THREE.Color(1, 1, 1)
  }
  if (spec.mottled) {
    const [amount, scale] = spec.mottled
    const broad = grit(kit, scale, 'x')
    base = base.mul(mix(0.9, 1.07, broad))
    rough = clamp(rough.add(smoothstep(0.25, 0.75, broad).mul(2).sub(1).mul(amount * 0.6)), 0.03, 1)
  }
  if (spec.grain) normal = bumped(grit(kit, spec.grain[1], 'y'), spec.grain[0] * (spec.sheen ? 0.0012 : 0.0045))
  if (spec.map) {
    const t = texture(kit.image(spec.map), spec.fx === 'film' ? uv().add(vec2(0, kit.time.mul(-(spec.speed ?? 0)))) : uv())
    base = t.rgb
    if (spec.fx === 'film') shine = t.rgb.mul(vec3(1, 0.7, 0.4)).mul(0.05)
    if (spec.cut) {
      m.opacityNode = t.a
      m.transparent = true
      m.depthWrite = spec.fx === 'film'
      m.alphaTest = 0.02
    }
  }
  if (spec.light) {
    shine = texture(kit.image(spec.light), uv()).rgb.mul(live.power)
    if (!spec.map) base = vec3(0)
    if (!spec.map && (spec.rough ?? 0.5) > 0.3 && !spec.coat) (m as THREE.MeshPhysicalNodeMaterial).specularIntensity = 0
  }
  if (spec.dial) {
    base = vec3(0.02, 0.012, 0.008)
    const lit = texture(kit.image(spec.dial), uv()).r
    // Two small bulbs behind the scale. The ends of the glass fall away.
    const bulbs = exp(pow(uv().x.sub(0.3), 2).mul(-9)).add(exp(pow(uv().x.sub(0.72), 2).mul(-9))).mul(0.6).add(0.25)
    shine = mix(vec3(0.09, 0.028, 0.006), vec3(1, 0.5, 0.14), lit).mul(live.power).mul(bulbs)
  }
  if (spec.alpha !== undefined && spec.alpha < 1) {
    m.transparent = true
    m.depthWrite = false
    m.opacity = spec.alpha
  }
  if (spec.fx === 'plank') {
    const p = positionWorld.xz
    const grain = texture(kit.noise, p.mul(vec2(0.045, 0.62))).y.mul(0.65).add(texture(kit.noise, p.mul(vec2(0.012, 0.21))).x.mul(0.35))
    const boards = smoothstep(0, 0.02, abs(fract(p.y.div(1.9)).sub(0.5)).mul(-1).add(0.5))
    base = ramp(grain, [
      [0.3, [0.13, 0.045, 0.02]],
      [0.7, [0.5, 0.23, 0.1]],
    ]).mul(boards.mul(0.75).add(0.25))
    rough = mix(0.5, 0.36, grain)
    normal = bumped(grain.mul(0.4).add(boards.mul(0.6)), 0.02)
  }
  if (spec.fx === 'caustics') {
    const p = select(abs(normalGeometry.y).greaterThan(0.5), positionWorld.xz, positionWorld.xy)
    const cell = p.mul(6)
    const gap = min(abs(fract(cell.x).sub(0.5)), abs(fract(cell.y).sub(0.5))).mul(-1).add(0.5)
    const edge = smoothstep(0.46, 0.49, max(abs(fract(cell.x).sub(0.5)), abs(fract(cell.y).sub(0.5))))
    const each = fract(sin(dot(floor(cell), vec2(12.98, 78.23))).mul(43758.5))
    base = mix(mix(vec3(0.03, 0.4, 0.42), vec3(0.02, 0.31, 0.36), each), vec3(0.35, 0.65, 0.62), edge.mul(gap.add(0.6)))
    const net = caustic(p.mul(1.55), kit.time.mul(0.55)).add(caustic(p.mul(1.1).add(9), kit.time.mul(0.4)).mul(0.3))
    shine = vec3(0.3, 1, 0.88).mul(net.mul(1.35).add(0.03)).mul(spec.amount ?? 1)
  }
  if (spec.fx === 'road') {
    // Puddles are flat mirrors. Between them the wet grain smears the reflection.
    const p = positionWorld.xz
    const broad = texture(kit.noise, p.mul(0.42 / 8)).x
    const dry = smoothstep(0.44, 0.58, broad)
    const fine = texture(kit.noise, p.mul(34 / 8))
    const slope = fine.xy.sub(0.5).mul(mix(0.004, 0.03, dry))
    const rings = waves(kit, p, 0.34, 0.5, 0.0022, 6)
    const eye = toEye()
    rough = mix(0.05, 0.42, dry)
    normal = bumped(fine.y, mix(0.0004, 0.005, dry))
    base = color.mul(mix(0.5, 1.4, fine.y))
    if (kit.mirrors) {
      const seen = kit.mirror(0)(slope.add(rings), mix(0.3, 3.6, dry))
      shine = seen.mul(fresnel(max(eye.y, 0), 0.035)).mul(mix(1.25, 0.6, dry))
    }
  }
  m.colorNode = base
  m.roughnessNode = rough
  if (normal) m.normalNode = normal
  m.emissiveNode = recorded ? shine.add(vec3(base).mul((1 - (spec.metal ?? 0)) * (spec.fx === 'caustics' ? 0.5 : 1)).mul(recorded)) : shine
  return { material: m as THREE.NodeMaterial, live }
}

