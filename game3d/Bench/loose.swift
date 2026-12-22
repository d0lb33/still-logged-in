import Foundation
import simd
// Throws every loose thing about on a flat street with a kerb and a wall, and looks for anything that a box would not do.
final class Flat: Ground {
    func height(_ p: SIMD2<Float>) -> Float { p.x > 6 ? 0.16 : 0 }
    func normal(_ p: SIMD2<Float>) -> SIMD3<Float> { SIMD3(0, 0, 1) }
    func surface(_ p: SIMD2<Float>) -> Surface { .tar }
    func clear(_ p: SIMD2<Float>) -> (distance: Float, away: SIMD2<Float>) { (min(reach, max(0, 9 - p.x)), SIMD2(-1, 0)) }
    let reach: Float = 3
}
@main struct Bench { static func main() {
    let g = Flat()
    for kind in Loose.makes.keys.sorted() {
        var far: Float = 0, long: Float = 0, high: Float = 0, bad = 0, lying = 0, inWall = 0
        for n in 0..<300 {
            let l = Loose([CityFile.Loose(kind: kind, at: .zero, yaw: Float(n))]), a = Float(n) * 0.7, v = Float(1 + n % 20)
            l.struck(0, now: SIMD3(cos(a) * v, sin(a) * v, 0), blow: 100)
            var t: Float = 0
            while t < 20, l.things[0].moving { l.step(1 / 60, on: g, eye: .zero); t += 1 / 60; high = max(high, l.things[0].middle.z) }
            let q = l.things[0], d = simd_length(SIMD2(q.middle.x, q.middle.y))
            far = max(far, d); long = max(long, t)
            if t >= 20 || !d.isFinite || q.middle.z < 0.1 || q.middle.z > 1 { bad += 1; if bad < 4 { print(kind, t, q.middle, q.velocity, q.spin, float3x3(q.turn).columns.2) } }
            if abs(float3x3(q.turn).columns.2.z) < 0.5 { lying += 1 }
            if q.middle.x > 9 { inWall += 1 }
        }
        print(String(format: "%@ far %.1f m, rests after %.1f s at most, %.1f m high, %d lying, %d wrong, %d through the wall", kind.padding(toLength: 9, withPad: " ", startingAt: 0), far, long, high, lying, bad, inWall))
    }
} }
