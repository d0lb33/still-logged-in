import * as THREE from 'three/webgpu'
import * as TSL from 'three/tsl'

/* eslint-disable @typescript-eslint/no-explicit-any */
type N = any
const { abs, clamp, float, Fn, floor, Loop, max, min, mix, rtt, screenCoordinate, smoothstep, cos, sin, sqrt, step, uv, vec2, vec4 } =
  TSL as Record<string, N>

// A real lens: how far a point spreads depends on its distance from focus. Each
// pixel gathers the neighbours whose own blur reaches it, so bright lamps open
// into discs and sharp edges stay clean against a soft background.
export function lensBlur(color: N, viewZ: N, focus: N, strength: N, taps: number) {
  const reach = 0.02 // the widest blur, as a share of the picture's height
  const away = viewZ.negate()
  // Signed: negative in front of focus. In shares of height.
  const spread = clamp(away.sub(focus).div(max(away, 0.05)).mul(strength), -reach, reach)
  const small = rtt(vec4(min(color.rgb, 9), spread.div(reach)), null, null, {
    type: THREE.HalfFloatType,
    resolutionScale: 0.5,
    depthBuffer: false,
  })
  const gather = Fn(() => {
    const at = uv()
    const here = small.sample(at)
    const size = vec2(small.size(0))
    const shape = vec2(size.y.div(size.x), 1)
    // Sixteen neighbours each take a different sixteenth of the disc. Averaging
    // any four by four of them, below, gives the whole disc with no pattern left.
    const cell = floor(screenCoordinate.xy).mod(4)
    const tile = cell.x.add(cell.y.mul(4))
    const turn = tile.mul(6.28318 / 16)
    const inset = tile.mul(7).mod(16).add(0.5).div(16)
    const sum = vec4(here.rgb, 1).toVar()
    const near = float(0).toVar()
    Loop(taps, ({ i }: N) => {
      const k = sqrt(float(i).add(inset).div(taps))
      const a = float(i).mul(2.39996323).add(turn)
      const tap = small.sample(at.add(vec2(cos(a), sin(a)).mul(k).mul(reach).mul(shape)))
      const own = abs(tap.a)
      // Something behind focus cannot spread over something sharper in front of it.
      const wide = tap.a.greaterThan(here.a.add(0.04)).select(min(own, abs(here.a)), own)
      const hit = smoothstep(k.sub(0.09), k.add(0.02), wide).div(max(wide.mul(wide), 0.012))
      sum.addAssign(vec4(tap.rgb.mul(hit), hit))
      near.addAssign(step(tap.a, -0.02).mul(smoothstep(k.sub(0.09), k.add(0.02), own)))
    })
    return vec4(sum.rgb.div(sum.a), clamp(near.div(taps).mul(3), 0, 1))
  })
  const soft = rtt(gather(), null, null, { type: THREE.HalfFloatType, resolutionScale: 0.5, depthBuffer: false })
  const texel = vec2(1).div(vec2(soft.size(0)))
  // Between four pixels, so four smooth reads cover exactly sixteen of them.
  const middle = uv().add(texel.mul(0.5))
  const whole = rtt(
    soft
      .sample(middle.add(texel.mul(vec2(-1, -1))))
      .add(soft.sample(middle.add(texel.mul(vec2(1, -1)))))
      .add(soft.sample(middle.add(texel.mul(vec2(-1, 1)))))
      .add(soft.sample(middle.add(texel.mul(vec2(1, 1)))))
      .div(4),
    null,
    null,
    { type: THREE.HalfFloatType, resolutionScale: 0.5, depthBuffer: false },
  )
  const s = whole.sample(uv().sub(texel.mul(0.5))).toVar()
  const amount = max(smoothstep(0.03, 0.16, abs(spread).div(reach)), s.a)
  return vec4(mix(color.rgb, s.rgb, amount), 1)
}
