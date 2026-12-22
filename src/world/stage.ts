import * as THREE from 'three/webgpu'
import * as TSL from 'three/tsl'
import { bloom } from 'three/addons/tsl/display/BloomNode.js'
import { lensBlur } from './lens'
import { ao } from 'three/addons/tsl/display/GTAONode.js'
import { RectAreaLightTexturesLib } from 'three/addons/lights/RectAreaLightTexturesLib.js'
import type { Shape, ShotSpec, Track, World } from './format'
import { evening, makeNoise, makeSurface, type Kit, type Live } from './surfaces'

/* eslint-disable @typescript-eslint/no-explicit-any */
type N = any
const {
  atan, attribute, clamp, dot, exp, float, Fn, fract, interleavedGradientNoise, length, lights, luminance, max, min, mix, mrt, normalView, normalWorldGeometry,
  output, pass, positionWorldDirection, pow, reflector, renderOutput, screenCoordinate, screenUV, sin, smoothstep, sqrt, tan,
  texture, uniform, vec2, vec3, vec4,
} = TSL as Record<string, N>

export type Quality = 'low' | 'medium' | 'high'
const tiers = {
  low: { pixels: 0.9e6, shadow: 1024, mirrors: 0.35, samples: 4, lens: false, contact: false },
  medium: { pixels: 1.7e6, shadow: 2048, mirrors: 0.5, samples: 4, lens: true, contact: false },
  high: { pixels: 3.2e6, shadow: 2048, mirrors: 0.75, samples: 4, lens: true, contact: true },
}

// The lamp that shapes each shot. It throws a soft shadow. The rest only add light.
const casters: Record<string, string[]> = {
  projector: ['Work lamp'],
  countdown: [],
  seats: ['Spot'],
  title: [],
  marquee: ['Sky', 'Sea light'],
  kitchen: ['Moon', 'Street light'],
  postmark: ['Sun'],
  string: ['Sun'],
  paloma: ['Sun'],
  key: ['Sun', 'Room'],
  'tide/title': ['Area'],
  mast: [],
  car_radio: [],
  tape: ['Area'],
  booth: ['Area'],
  'pineglass/title': [],
}

type Moving = { draw: THREE.Object3D; pose?: Track[]; show?: Track; instanced?: THREE.InstancedMesh }
type Lamp = { light: THREE.Light; pose: Track; energy: Track; scale: number; slot: number; target?: THREE.Object3D }
type Set3D = {
  name: string
  spec: ShotSpec
  scene: THREE.Scene
  camera: THREE.PerspectiveCamera
  moving: Moving[]
  lamps: Lamp[]
  live: { live: Live; power?: Track; burn?: Track }[]
  sky: N
  dims: { value: N; track: Track; scale: number }[]
  probe: THREE.CubeRenderTarget
  middle: THREE.Vector3
  probed: number
  pipeline: THREE.RenderPipeline
  lens: { focus: N; blur: N }
  air: { at: N[]; color: N[]; aim: N[] }
  exposure: number
  mirrors: N[]
  release: () => void
}

const q0 = new THREE.Quaternion()
const q1 = new THREE.Quaternion()
const p0 = new THREE.Vector3()
const s0 = new THREE.Vector3()
const m0 = new THREE.Matrix4()
function readPose(t: Track, frame: number, position: THREE.Vector3, turn: THREE.Quaternion) {
  position.set(t.at(frame, 0), t.at(frame, 1), t.at(frame, 2))
  turn.set(t.at(frame, 3), t.at(frame, 4), t.at(frame, 5), t.at(frame, 6)).normalize()
}

export type StageOptions = {
  canvas: HTMLCanvasElement
  context?: GPUCanvasContext
  device?: GPUDevice
  world: World
  image: (name: string) => Promise<THREE.Texture>
  quality: Quality
  // React Native swaps frames by hand.
  present?: () => void
}

// Plays the sets of one story. Everything is drawn live, so the frame can be any
// shape, any refresh rate, and the viewer can lean around inside it.
export class Stage {
  readonly renderer: THREE.WebGPURenderer
  private sets = new Map<string, Set3D>()
  private images = new Map<string, THREE.Texture>()
  private noise = makeNoise()
  private time = uniform(0)
  private grainTime = uniform(0)
  private fade = uniform(1)
  private crossing = uniform(0)
  private before: THREE.RenderTarget
  private past!: N
  private blank = new THREE.DataTexture(new Uint8Array([0, 0, 0, 255]), 1, 1)
  private held = ''
  private lean = new THREE.Vector2()
  private leanTo = new THREE.Vector2()
  private width = 1
  private ratio = 1
  private cap: number
  private height = 1
  private disposed = false
  shape: Shape = 'tall'

  constructor(private readonly options: StageOptions) {
    this.cap = tiers[options.quality].pixels
    this.renderer = new THREE.WebGPURenderer({
      canvas: options.canvas,
      ...(options.context ? { context: options.context as never } : {}),
      ...(options.device ? { device: options.device } : {}),
      antialias: false,
      powerPreference: 'high-performance',
    })
    this.renderer.toneMapping = THREE.AgXToneMapping
    this.renderer.shadowMap.enabled = true
    this.renderer.shadowMap.type = THREE.PCFShadowMap
    this.before = new THREE.RenderTarget(4, 4, { depthBuffer: false })
    this.before.texture.colorSpace = THREE.NoColorSpace
    this.blank.needsUpdate = true
    this.past = texture(this.before.texture, screenUV)
  }

  get cuts() {
    return this.options.world.head.cuts
  }
  get frames() {
    return this.options.world.head.frames
  }

  async load(onProgress?: (part: number) => void, only?: string) {
    const { world, image } = this.options
    await this.renderer.init()
    THREE.RectAreaLightNode.setLTC(RectAreaLightTexturesLib.init())
    await Promise.all(
      world.head.images.map(async (name) => {
        const t = await image(name)
        t.colorSpace = name === 'dial' ? THREE.NoColorSpace : THREE.SRGBColorSpace
        t.anisotropy = 8
        if (name === 'film') t.wrapS = t.wrapT = THREE.RepeatWrapping
        t.needsUpdate = true
        this.images.set(name, t)
      }),
    )
    onProgress?.(0.2)
    // Build and compile every shot before the lights go down, so no cut can stutter.
    for (const [i, cut] of this.cuts.entries()) {
      if (this.disposed) return
      if (only && cut.shot !== only) continue
      const set = this.build(cut.shot)
      this.pose(set, set.spec.frames * 0.4)
      this.capture(set)
      // Things that appear partway through would otherwise compile mid-shot.
      set.moving.forEach((m) => (m.draw.visible = true))
      set.pipeline.render()
      onProgress?.(0.2 + (0.8 * (i + 1)) / this.cuts.length)
      await new Promise((r) => setTimeout(r, 0))
    }
  }

  resize(width: number, height: number, ratio: number) {
    const cap = Math.sqrt(this.cap / Math.max(1, width * height))
    this.ratio = ratio
    this.width = width
    this.height = height
    this.renderer.setPixelRatio(Math.min(ratio, Math.max(0.6, cap)))
    this.renderer.setSize(width, height, false)
    this.before.setSize(Math.max(1, width * this.renderer.getPixelRatio()), Math.max(1, height * this.renderer.getPixelRatio()))
    const shape: Shape = width > height ? 'wide' : 'tall'
    if (shape !== this.shape) {
      this.shape = shape
      this.held = ''
      this.sets.forEach((s) => s.release())
      this.sets.clear()
    }
  }

  // Draw fewer pixels from now on.
  lighten() {
    if (this.cap < 0.35e6) return
    this.cap *= 0.75
    this.resize(this.width, this.height, this.ratio)
  }

  // -1 to 1 on each axis. The camera eases toward it.
  look(x: number, y: number) {
    this.leanTo.set(x, y)
  }

  private build(name: string): Set3D {
    const known = this.sets.get(name)
    if (known) return known
    const { world, quality } = this.options
    const tier = tiers[quality]
    const film = world.head.film
    const spec = world.head.shapes[this.shape][name]
    const scene = new THREE.Scene()
    const camera = new THREE.PerspectiveCamera(40, 1, 0.02, 700)
    const geometries: THREE.BufferGeometry[] = []
    const materials: THREE.Material[] = []
    const skyTrack = world.tracks[spec.sky]
    const sky = uniform(new THREE.Vector3())
    const mirrors: N[] = []
    const probe = new THREE.CubeRenderTarget(quality === 'low' ? 64 : 128, { type: THREE.HalfFloatType, generateMipmaps: true })
    const dusk = evening({ noise: this.noise })
    const skyColor = (d: N) => (spec.evening ? dusk(d).mul(sky.x) : sky)
    const kit: Kit = {
      time: this.time,
      noise: this.noise,
      image: (id) => this.images.get(id)!,
      sky: skyColor,
      mirrors: true,
      mirror: (height) => (offset: N, level: N) => {
        const r = reflector({ resolutionScale: tier.mirrors, generateMipmaps: true, bounces: false })
        r.target.position.y = height
        r.target.rotateX(-Math.PI / 2)
        scene.add(r.target)
        r.uvNode = r.uvNode.add(offset)
        r.levelNode = level
        mirrors.push(r)
        return r.rgb
      },
    }
    scene.backgroundNode = skyColor(positionWorldDirection)

    const live: Set3D['live'] = []
    // Recorded light, one layer per lamp group, dimmed as the lamps dim.
    const dims = (spec.groups ?? []).map((g) => ({ value: uniform(1), track: world.tracks[g.dim], scale: g.scale }))
    const recorded = dims.length
      ? dims.map((d, i) => attribute(`glow${i}`, 'vec4').rgb).map((v, i) => v.mul(v).mul(dims[i].value)).reduce((a, b) => a.add(b)).toVarying()
      : undefined
    const surfaces = new Map<number, { material: THREE.Material; spec: (typeof world.head.materials)[number] }>()
    const surface = (number: number, baked: boolean) => {
      const id = baked ? number + 1e5 : number
      const made = surfaces.get(id)
      if (made) return made
      const m = world.head.materials[number]
      const { material, live: handles } = makeSurface(m, kit, baked ? recorded : undefined)
      materials.push(material)
      if (m.tracks)
        live.push({
          live: handles,
          power: m.tracks.power === undefined ? undefined : world.tracks[m.tracks.power],
          burn: m.tracks.burn === undefined ? undefined : world.tracks[m.tracks.burn],
        })
      const entry = { material, spec: m }
      surfaces.set(id, entry)
      return entry
    }
    const moving: Moving[] = []
    for (const d of spec.draws) {
      const g = world.geometry(d.g)
      const { material, spec: m } = surface(d.m, !!g.glow)
      const geometry = new THREE.BufferGeometry()
      geometry.setAttribute('position', new THREE.BufferAttribute(g.position, 3))
      geometry.setAttribute('normal', new THREE.BufferAttribute(g.normal, 3))
      geometry.setAttribute('uv', new THREE.BufferAttribute(g.uv ?? new Float32Array((g.position.length / 3) * 2), 2))
      if (g.glow) {
        const rows = new THREE.InterleavedBuffer(g.glow, g.groups * 4)
        for (let i = 0; i < g.groups; i++) geometry.setAttribute(`glow${i}`, new THREE.InterleavedBufferAttribute(rows, 4, i * 4, true))
      }
      geometry.setIndex(new THREE.BufferAttribute(g.index, 1))
      geometries.push(geometry)
      const poses = d.poses?.map((i) => world.tracks[i])
      const many = poses && poses.length > 1
      const mesh = many ? new THREE.InstancedMesh(geometry, material, poses.length) : new THREE.Mesh(geometry, material)
      const flags = d.flags ?? 0
      const solid = !m.unlit && !m.fx?.match(/beam|burn|water|sea/) && !(m.alpha! < 1) && m.glass !== 1
      mesh.castShadow = !(flags & 1) && solid
      mesh.receiveShadow = solid
      if (flags & 2) {
        // Off-camera foliage: seen only as the shadow it throws.
        const ghost = new THREE.MeshBasicNodeMaterial({ colorWrite: false, depthWrite: false })
        materials.push(ghost)
        mesh.material = ghost
      }
      if (many || poses) mesh.frustumCulled = false
      // Water and glass read what is already drawn, so they go last.
      mesh.renderOrder = m.fx === 'water' ? 5 : m.glass === 1 ? 4 : m.fx === 'beam' ? 8 : m.cut ? 2 : 0
      if (m.fx === 'water' || m.glass === 1) (mesh.material as THREE.Material).transparent = true
      scene.add(mesh)
      const show = d.show === undefined ? undefined : world.tracks[d.show]
      const entry: Moving = { draw: mesh, pose: poses, show, instanced: many ? (mesh as THREE.InstancedMesh) : undefined }
      if (poses) this.place(entry, 0)
      if (show || poses?.some((p) => p.moves)) moving.push(entry)
    }

    const lamps: Lamp[] = []
    const shining: THREE.Light[] = []
    const cast = casters[`${film}/${name}`] ?? casters[name] ?? []
    const seen = new Set<string>()
    spec.lights.forEach((l, slot) => {
      const pose = world.tracks[l.pose]
      const color = new THREE.Color().setRGB(...l.color)
      const wantsShadow = cast.includes(l.name) && !seen.has(l.name)
      if (wantsShadow) seen.add(l.name)
      let light: THREE.Light
      let scale = 1
      let target: THREE.Object3D | undefined
      const [w, h] = Array.isArray(l.size) ? l.size : [l.size, l.size]
      if (l.kind === 'area' && !wantsShadow) {
        light = new THREE.RectAreaLight(color, 1, w, h)
        scale = 1 / (Math.PI * w * h)
      } else if (l.kind === 'sun') {
        const sun = new THREE.DirectionalLight(color, 1)
        light = sun
        target = sun.target
        const reach = name === 'paloma' ? 15 : name === 'string' ? 9 : name === 'key' ? 7 : 5
        Object.assign(sun.shadow.camera, { left: -reach, right: reach, top: reach, bottom: -reach, near: 1, far: 90 })
        sun.shadow.radius = 9
      } else if (l.kind === 'point') {
        light = new THREE.PointLight(color, 1, 0, 2)
        scale = 1 / (4 * Math.PI)
      } else {
        const spot = new THREE.SpotLight(color, 1, 0, l.kind === 'spot' ? l.cone! / 2 : 1.05, l.kind === 'spot' ? l.blend : 1, 2)
        light = spot
        target = spot.target
        scale = l.kind === 'spot' ? 1 / (4 * Math.PI) : 1 / Math.PI
        spot.shadow.camera.near = 0.3
        spot.shadow.radius = l.kind === 'area' ? Math.min(9, 3 + w * 2.5) : 3
      }
      if (wantsShadow) {
        light.castShadow = true
        const shadow = (light as THREE.DirectionalLight).shadow
        shadow.mapSize.set(tier.shadow, tier.shadow)
        shadow.bias = -0.0006
        shadow.normalBias = 0.02
      }
      scene.add(light)
      if (!l.dull) shining.push(light)
      if (target) scene.add(target)
      lamps.push({ light, pose, energy: world.tracks[l.energy], scale, slot, target })
    })
    // Fill lamps never show up in shiny things. On recorded surfaces, whose
    // diffuse light is already known, they have nothing left to add.
    if (shining.length < lamps.length)
      surfaces.forEach((v, id) => {
        if (id >= 1e5) (v.material as N).lightsNode = lights(shining)
      })
    scene.environment = probe.texture

    const air = { at: [] as N[], color: [] as N[], aim: [] as N[] }
    const lens = { focus: uniform(5), blur: uniform(0) }
    const pipeline = new THREE.RenderPipeline(this.renderer)
    const set: Set3D = {
      name, spec, scene, camera, moving, lamps, live, sky, dims, probe, middle: new THREE.Vector3(), probed: 0, pipeline, lens, air, mirrors,
      exposure: 2 ** spec.exposure,
      release: () => {
        geometries.forEach((g) => g.dispose())
        materials.forEach((m) => m.dispose())
        lamps.forEach((l) => l.light.dispose())
        probe.dispose()
        pipeline.dispose()
      },
    }
    ;(set as N).skyTrack = skyTrack
    pipeline.outputColorTransform = false
    pipeline.outputNode = this.finish(set)
    this.sets.set(name, set)
    return set
  }

  // Everything that happens after the set is drawn: contact shade, lit fog, lens, glow, film.
  private finish(set: Set3D) {
    const tier = tiers[this.options.quality]
    const { spec, camera, lens } = set
    const scenePass = pass(set.scene, camera, { samples: tier.samples })
    if (tier.contact) scenePass.setMRT(mrt({ output, normal: normalView }))
    let color: N = scenePass.getTextureNode('output')
    const viewZ = scenePass.getViewZNode()
    const depth = scenePass.getTextureNode('depth')
    if (tier.contact) {
      const shade = ao(depth, scenePass.getTextureNode('normal'), camera)
      shade.resolutionScale = 0.5
      shade.radius.value = 0.6
      // Lamps and lit signs have no shaded side.
      const lit = smoothstep(0.5, 1.6, luminance(color.rgb))
      color = vec4(color.rgb.mul(mix(shade.getTextureNode().r, 1, lit)), 1)
    }
    if (spec.air) color = vec4(this.fog(set, color.rgb, viewZ), 1)
    color = vec4(min(color.rgb, 40), 1)
    if (tier.lens && spec.fstop) color = lensBlur(color, viewZ, lens.focus, lens.blur, tier === tiers.high ? 56 : 32)
    const halo = bloom(vec4(min(color.rgb, 8), 1), 0.035, 0.6, 1.6)
    color = color.rgb.add(halo.rgb)
    let print: N = renderOutput(vec4(color.mul(set.exposure), 1), THREE.AgXToneMapping, THREE.SRGBColorSpace).rgb
    // Medium-high contrast print, a dark corner or two and living grain.
    print = mix(print, print.mul(print).mul(float(3).sub(print.mul(2))), 0.62)
    print = max(mix(vec3(luminance(print)), print, 1.22), 0)
    const corner = length(screenUV.sub(0.5).mul(vec2(1.05, 1)))
    print = print.mul(smoothstep(1.02, 0.28, corner).mul(0.42).add(0.58))
    const speck = fract(sin(dot(screenCoordinate.xy.add(this.grainTime.mul(61.7)), vec2(12.9898, 78.233))).mul(43758.5453)).sub(0.5)
    print = print.add(speck.mul(0.035).mul(luminance(print).oneMinus().mul(0.7).add(0.3)))
    print = mix(print, this.past.rgb, this.crossing)
    return vec4(print.mul(this.fade), 1)
  }

  // Lit air. Each lamp is followed along the line of sight, sampling most where
  // it is brightest, so a cone looks like a cone and a beacon hangs in its own glow.
  private fog(set: Set3D, color: N, viewZ: N) {
    const air = set.spec.air!
    const eye = uniform(set.camera.position)
    const ray = this.rayNode(set.camera)
    const toward = ray.div(length(ray))
    // The fog fills a box. Find where this line of sight enters and leaves it.
    const middle = vec3(...air.at)
    const half = vec3(...air.size).mul(0.5)
    const safe = toward.add(vec3(1e-5))
    const one = middle.sub(half).sub(eye).div(safe)
    const two = middle.add(half).sub(eye).div(safe)
    const low = min(one, two)
    const high = max(one, two)
    const enter = max(max(low.x, low.y), max(low.z, 0))
    const leave = max(min(min(high.x, high.y), min(high.z, viewZ.negate().mul(length(ray)))), enter)
    const away = leave.sub(enter)
    const g = air.anisotropy
    const density = air.density
    const steps = this.options.quality === 'low' ? 3 : 6
    const start = fract(interleavedGradientNoise(screenCoordinate.xy).add(this.grainTime.mul(0.618)))
    let haze: N = vec3(0)
    for (const lamp of set.lamps) {
      const l = set.spec.lights[lamp.slot]
      if (l.kind === 'sun') continue
      const at = uniform(new THREE.Vector3())
      const strength = uniform(new THREE.Vector3())
      const aim = uniform(new THREE.Vector3())
      set.air.at.push(at)
      set.air.color.push(strength)
      set.air.aim.push(aim)
      const wide = Array.isArray(l.size) ? Math.min(...l.size) / 2 : l.size
      const from = eye.sub(at)
      const b = dot(toward, from)
      const h = sqrt(max(dot(from, from).sub(b.mul(b)), 0).add(Math.max(0.01, wide * wide)))
      const a0 = atan(enter.add(b), h)
      const a1 = atan(leave.add(b), h)
      let sum: N = float(0)
      for (let i = 0; i < steps; i++) {
        const t = h.mul(tan(mix(a0, a1, start.add(i).div(steps)))).sub(b)
        const to = eye.add(toward.mul(t)).sub(at)
        const far = length(to)
        const cosine = dot(to, aim).div(max(far, 0.001))
        const shape =
          l.kind === 'area' ? max(cosine, 0).mul(4)
          : l.kind === 'spot' ? smoothstep(Math.cos(l.cone! / 2), Math.cos((l.cone! / 2) * (1 - (l.blend ?? 0) * 0.9)) + 1e-3, cosine)
          : float(1)
        // Fog throws most light onward, so a lamp facing the eye blooms.
        const onward = dot(to, toward).div(max(far, 0.001)).negate()
        const phase = pow(float(1 + g * g).sub(onward.mul(2 * g)), -1.5).mul(1 - g * g)
        sum = sum.add(shape.mul(phase).mul(exp(t.sub(enter).add(far).mul(-density))))
      }
      haze = haze.add(strength.mul(sum.div(steps)).mul(a1.sub(a0)).div(h))
    }
    const mid = eye.add(toward.mul(min(away.mul(0.6), 60)))
    const cloud = (scale: number, speed: number) => texture(this.noise, mid.xy.mul(scale).add(vec2(this.time.mul(speed), 0))).x
    const drifting = air.patchy ? mix(0.35, 1.45, smoothstep(0.25, 0.8, cloud(0.006, 0.003).mul(0.7).add(cloud(0.021, -0.005).mul(0.3)))) : cloud(0.05, 0.01).mul(0.5).add(0.75)
    const clear = exp(away.mul(-density))
    return color.mul(clear).add(haze.mul(density).mul(drifting).mul(vec3(...air.color))).add(set.sky.mul(clear.oneMinus()).mul(air.patchy ? drifting : 1))
  }

  // World-space ray through each pixel, one unit deep.
  private rayNode(camera: THREE.PerspectiveCamera) {
    const inverse = uniform(camera.projectionMatrixInverse)
    const world = uniform(camera.matrixWorld)
    const ndc = vec4(screenUV.x.mul(2).sub(1), screenUV.y.oneMinus().mul(2).sub(1), 0.5, 1)
    const view = inverse.mul(ndc)
    const v = view.xyz.div(view.w)
    return world.mul(vec4(v.div(v.z.negate()), 0)).xyz
  }

  private place(m: Moving, frame: number) {
    if (!m.pose) return
    m.pose.forEach((t, i) => {
      if (frame && !t.moves) return
      readPose(t, frame, p0, q0)
      s0.set(t.at(frame, 7), t.at(frame, 8), t.at(frame, 9))
      m0.compose(p0, q0, s0)
      if (m.instanced) m.instanced.setMatrixAt(i, m0)
      else {
        m.draw.position.copy(p0)
        m.draw.quaternion.copy(q0)
        m.draw.scale.copy(s0)
      }
    })
    if (m.instanced) m.instanced.instanceMatrix.needsUpdate = true
  }

  private pose(set: Set3D, frame: number) {
    const { world } = this.options
    const { spec, camera } = set
    for (const m of set.moving) {
      if (m.show) m.draw.visible = m.show.step(frame) > 0.5
      if (m.draw.visible) this.place(m, frame || 1e-3)
    }
    for (const l of set.live) {
      if (l.power) l.live.power.value = l.power.at(frame)
      if (l.burn) l.live.burn.value = l.burn.at(frame)
    }
    const sky = (set as N).skyTrack as Track
    const strength = sky.at(frame, 3)
    if (spec.evening) set.sky.value.set(strength, strength, strength)
    else set.sky.value.set(sky.at(frame, 0) * strength, sky.at(frame, 1) * strength, sky.at(frame, 2) * strength)
    for (const d of set.dims) d.value.value = d.track.at(frame) * d.scale
    let slot = 0
    set.scene.environmentIntensity = 0.55
    for (const l of set.lamps) {
      readPose(l.pose, frame, l.light.position, q0)
      l.light.quaternion.copy(q0)
      if (l.target) {
        if (l.light instanceof THREE.DirectionalLight) {
          // Keep the sun's shadow window around what the camera is looking at.
          p0.set(0, 0, -1).applyQuaternion(q0)
          const reach = (l.light.shadow.camera as THREE.OrthographicCamera).right
          l.target.position.set(0, spec.evening && reach > 10 ? 2 : 0.5, spec.evening && reach > 10 ? -7 : 0)
          l.light.position.copy(l.target.position).addScaledVector(p0, -40)
        } else l.target.position.set(0, 0, -5).applyQuaternion(q0).add(l.light.position)
      }
      const energy = l.energy.at(frame)
      l.light.intensity = energy * l.scale
      if (spec.air && !(l.light instanceof THREE.DirectionalLight)) {
        set.air.at[slot].value.copy(l.light.position)
        const glow = energy / (4 * Math.PI) / (4 * Math.PI)
        set.air.aim[slot].value.set(0, 0, -1).applyQuaternion(q0)
        set.air.color[slot].value.set(l.light.color.r * glow, l.light.color.g * glow, l.light.color.b * glow)
        slot++
      }
    }
    // The reflections were photographed at one moment. Dim them with the lamps.
    if (set.probed) set.scene.environmentIntensity *= Math.min(1.6, this.brightness(set) / set.probed)
    // Camera. The authored frame always fits inside the screen, whatever its shape.
    const cam = world.tracks[spec.camera]
    readPose(cam, frame, camera.position, camera.quaternion)
    const lens = cam.at(frame, 7)
    const half = 18 / lens
    const aspect = this.width / this.height
    camera.aspect = aspect
    const tall = this.shape === 'tall'
    const framed = tall ? 9 / 16 : 16 / 9
    // Slack beyond the authored edges is kept small so the edges of the set stay hidden.
    const vertical = tall
      ? half * Math.min(1.16, Math.max(1, framed / aspect))
      : (half / aspect) * Math.max(1, Math.min(1.16, aspect / framed))
    camera.fov = THREE.MathUtils.radToDeg(2 * Math.atan(vertical))
    this.lean.lerp(this.leanTo, 0.06)
    const focus = cam.at(frame, 8)
    const sway = Math.min(focus || 8, 12) * 0.035
    p0.set(this.lean.x * sway, -this.lean.y * sway, 0).applyQuaternion(camera.quaternion)
    camera.position.add(p0)
    q1.setFromEuler(new THREE.Euler(this.lean.y * 0.03, this.lean.x * 0.03, 0))
    camera.quaternion.multiply(q1)
    camera.updateProjectionMatrix()
    camera.updateMatrixWorld()
    if (spec.fstop && focus) {
      // Radius of the blur for something infinitely far away, as a share of the picture's height.
      const blur = lens / 1000 / spec.fstop / focus / (4 * vertical)
      set.lens.focus.value = focus
      set.lens.blur.value = blur
    }
  }

  private brightness(set: Set3D) {
    let total = 1e-4
    for (const l of set.lamps)
      total += l.light instanceof THREE.DirectionalLight
        ? l.light.intensity
        : l.light.intensity * (l.light instanceof THREE.RectAreaLight ? l.light.width * l.light.height : 1) / Math.max(1, l.light.position.distanceToSquared(set.middle))
    return total + set.sky.value.length()
  }

  // Photograph the room from its middle. Metal and glass reflect this picture.
  private capture(set: Set3D) {
    const cube = new THREE.CubeCamera(0.05, 400, set.probe)
    const cam = set.camera
    const cards: THREE.Mesh[] = []
    p0.set(0, 0, -1).applyQuaternion(cam.quaternion)
    const focus = Math.min(this.options.world.tracks[set.spec.camera].at(0, 8) || 6, 14)
    cube.position.copy(cam.position).addScaledVector(p0, focus * 0.55)
    if (set.name === 'marquee' || set.name === 'paloma') cube.position.y = Math.max(cube.position.y, 1.4)
    set.middle.copy(cube.position)
    const environment = set.scene.environment
    set.scene.environment = null
    const hidden = set.moving.filter((m) => m.draw.visible)
    set.lamps.forEach((l) => {
      if (l.light instanceof THREE.SpotLight || l.light instanceof THREE.RectAreaLight) {
        const spec = set.spec.lights[l.slot]
        if (spec.kind !== 'area' || spec.dull) return
        const [w, h] = Array.isArray(spec.size) ? spec.size : [spec.size, spec.size]
        const material = new THREE.MeshBasicNodeMaterial({ side: THREE.BackSide })
        const power = l.light.intensity / l.scale / (Math.PI * w * h)
        material.colorNode = vec3(...spec.color).mul(power)
        const card = new THREE.Mesh(new THREE.PlaneGeometry(w, h), material)
        card.position.copy(l.light.position)
        card.quaternion.copy(l.light.quaternion)
        cards.push(card)
        set.scene.add(card)
      }
    })
    const tone = this.renderer.toneMapping
    this.renderer.toneMapping = THREE.NoToneMapping
    cube.update(this.renderer as never, set.scene)
    this.renderer.toneMapping = tone
    cards.forEach((c) => {
      set.scene.remove(c)
      c.geometry.dispose()
      ;(c.material as THREE.Material).dispose()
    })
    hidden.forEach((m) => (m.draw.visible = true))
    set.scene.environment = environment
    set.probed = this.brightness(set)
  }

  // Draw the film at a frame number. Fractions are welcome.
  render(frame: number, fade = 1) {
    if (this.disposed) return
    const { cuts } = this
    let index = 0
    cuts.forEach((c, i) => {
      if (frame >= c.at) index = i
    })
    const cut = cuts[index]
    const local = frame - cut.at
    const inside = cut.overlap && local < cut.overlap && index > 0
    this.fade.value = fade
    this.grainTime.value = Math.floor(frame * 1.0) % 97
    if (inside && this.held !== cut.shot) {
      // Hold the last picture of the shot before and dissolve out of it.
      this.crossing.value = 0
      const last = cuts[index - 1]
      const set = this.build(last.shot)
      this.time.value = (frame - 1 - last.at) / 24
      this.pose(set, last.count - cut.overlap)
      // A picture cannot be read while it is being painted.
      this.past.value = this.blank
      this.renderer.setRenderTarget(this.before)
      set.pipeline.render()
      this.renderer.setRenderTarget(null)
      this.past.value = this.before.texture
      this.held = cut.shot
    }
    if (!inside) this.held = ''
    this.crossing.value = inside ? 1 - (local + 0.5) / cut.overlap : 0
    this.draw(cut.shot, local)
  }

  // One shot on its own, for covers and for looking around.
  draw(shot: string, frame: number) {
    const set = this.build(shot)
    this.time.value = frame / 24
    this.pose(set, frame)
    if (!set.probed) this.capture(set)
    set.pipeline.render()
    this.options.present?.()
  }

  dispose() {
    this.disposed = true
    this.sets.forEach((s) => s.release())
    this.sets.clear()
    this.images.forEach((t) => t.dispose())
    this.noise.dispose()
    this.before.dispose()
    this.blank.dispose()
    this.renderer.dispose()
  }
}
void Fn, normalWorldGeometry, pow, clamp
