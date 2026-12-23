import Foundation
import simd
// The same half hour of driving with the car as it was and as it is: every bit of where it is must be the same. Bench/same.sh runs it.
final class Field: Ground {
    let reach: Float = 5
    func height(_ p: SIMD2<Float>) -> Float { 0.4 * sin(p.x * 0.05) * cos(p.y * 0.04) + (p.x.truncatingRemainder(dividingBy: 23) > 20 ? 0.12 : 0) }
    func normal(_ p: SIMD2<Float>) -> SIMD3<Float> { let e: Float = 0.05; return simd_normalize(SIMD3((height(p - SIMD2(e, 0)) - height(p + SIMD2(e, 0))) / (2 * e), (height(p - SIMD2(0, e)) - height(p + SIMD2(0, e))) / (2 * e), 1)) }
    func surface(_ p: SIMD2<Float>) -> Surface { .tar }
    func clear(_ p: SIMD2<Float>) -> (distance: Float, away: SIMD2<Float>) { let d = 400 - p.x; return d >= 5 ? (5, .zero) : (max(0, d), SIMD2(-1, 0)) }
}
@main enum Same {
    static func main() {
        let g = Field(), car = Car(at: .zero, yaw: 0.3)
        #if NOW
        car.metal = Crush(.halden); let s = Smash(); s.cars = [car.metal!]; s.posts = [.init(at: SIMD2(9000, 0), r: 0.1, low: 0, high: 4, hold: 1, way: 1)]; car.smash = s
        #endif
        var h: UInt64 = 14695981039346656037, seed: UInt64 = 3, bumps = 0, top: Float = 0, far: Float = 0
        func f() -> Float { seed = seed &* 6364136223846793005 &+ 1442695040888963407; return Float(seed >> 40) / Float(1 << 24) }
        func add(_ x: Float) { h = (h ^ UInt64(x.bitPattern)) &* 1099511628211 }
        car.onImpact = { k, _ in bumps += 1; add(k) }
        for n in 0..<108_000 {
            let slow = n / 1500 % 3 == 0                                       // one part in three beside the wall, bumping into it at walking pace
            if n % 1500 == 0 { car.put(SIMD3(slow ? 396.5 : 0, f() * 100, 0), yaw: slow ? 1.2 + f() * 0.7 : f() * 6) }
            if n % 40 == 0 { car.controls.throttle = max(0, f() * 1.6 - 0.3); car.controls.brake = f() > 0.8 ? f() : 0; car.controls.steer = f() * 2 - 1; car.controls.handbrake = f() > 0.95 ? 1 : 0 }
            if slow { car.controls.throttle = min(car.controls.throttle, 0.3); if car.speed > 1.2 { car.controls.throttle = 0; car.controls.brake = 0.3 } }
            car.step(1 / 60, on: g)
            for v in [car.position, car.velocity, car.turning] { add(v.x); add(v.y); add(v.z) }
            add(car.rpm); add(car.steering); top = max(top, car.speed); far = max(far, simd_length(car.position))
            #if NOW
            if car.metal!.version > 0 { print("bent at frame \(n)"); car.metal!.mend(); break }
            #endif
        }
        print(String(h, radix: 16), "bumps", bumps, "top", top, "m/s, furthest", far)
    }
}
