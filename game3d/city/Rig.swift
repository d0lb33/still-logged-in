import Foundation
import simd

/// Where the eye is when you drive: behind the car, at the wheel, or over the bonnet. Gives what `Shot` wants: eye, yaw, pitch, roll, fov.
final class Rig {
    typealias V2 = SIMD2<Float>
    typealias V3 = SIMD3<Float>
    enum View: Int, CaseIterable { case chase, cabin, bonnet }

    // what it gives
    private(set) var eye = V3(), yaw: Float = 0, pitch: Float = 0, roll: Float = 0, fov: Float = 50
    private(set) var cut = false                        // this picture does not follow from the last: drop any blur that mixes them

    // what it is told
    var view = View.chase { didSet { if view != oldValue { fresh = true } } }
    var tall = false                                    // the phone is held upright: `fov` is always across the shorter side, so it must be wider
    var steady = false                                  // Settings.steady: no shake, no leaning
    var seat = V3(0.36, 0.18, 1.18)                     // the driver's eyes in the model
    var hood = V3(0, -0.62, 1.16)

    // the arm of the chase camera
    var reach: Float = 6.2, height: Float = 1.85, aim: Float = 1.0

    private(set) var look = V2()
    private var looked: Float = 9          // the finger's part: yaw, pitch; seconds since it let go
    private var arm: Float = 0, armSpeed: Float = 0, back: Float = 0, backing: Float = 0, turned = false
    private var long: Float = 6.2, short: Float = 1, lift: Float = 0, sink = V2(), lead: Float = 0, wide: Float = 0
    private var head = V3(), headSpeed = V3(), glance: Float = 0, tilt = V2()
    private var time: Float = 0, jolt: Float = 0, joltAge: Float = 9
    private var fresh = true, round: Float = 0          // round: the side it must swing by

    /// Somewhere worth looking at, as radians right and up. The eye goes there by itself, and a finger always wins.
    var toward: V2?
    /// A finger drags the view: radians to the right, radians up.
    func drag(_ by: V2) {
        look.x = Self.wrap(look.x + by.x)
        look.y = simd_clamp(look.y + by.y, -0.6, 0.7)
        looked = 0
    }
    /// A blow, in m/s of change (Car.onImpact, onLanding).
    func kick(_ strength: Float) { jolt = min(1, max(jolt * exp(-joltAge * 7), strength / 6)); joltAge = 0 }
    /// Cut to where it belongs, without swinging there.
    func reset() { fresh = true }

    func step(_ dt: Float, _ car: Car, on ground: Ground) {
        guard dt > 0 else { return }
        let d = min(dt, 0.1)
        time += d; joltAge += d; looked += d
        // The view comes back by itself, sooner when moving.
        let wait: Float = abs(car.speed) > 2 ? 1.3 : 3.5
        if let t = toward { if looked > 1.2 { look += (t - look) * min(1, d * (steady ? 1.2 : 2.0)) } }
        else if looked > wait { look *= exp(-d * 3.2 * min(1, (looked - wait) * 2)) }
        switch view {
        case .chase: chase(d, car, ground)
        case .cabin: inside(d, car, seat, 1)
        case .bonnet: inside(d, car, hood, 0.35)
        }
        cut = fresh
        fresh = false
    }

    private static func wrap(_ a: Float) -> Float { a - 2 * .pi * ((a + .pi) / (2 * .pi)).rounded(.down) }
    private static func smooth(_ a: Float, _ b: Float, _ x: Float) -> Float { let t = simd_clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t) }
    private func noise(_ rate: Float, _ seed: Float) -> Float { sin(time * rate + seed) * 0.6 + sin(time * rate * 1.73 + seed * 2.1) * 0.4 }

    private func shake(_ car: Car) -> V3 {
        guard !steady else { return V3() }
        let v = abs(car.speed), road = car.rough * min(v / 14, 1) * 0.0030 + Self.smooth(22, 48, v) * 0.0012, hit = jolt * exp(-joltAge * 7) * 0.030
        let a = road + hit
        return V3(noise(41, 0), noise(47, 2), noise(37, 4) * 0.7) * a
    }

    // MARK: behind

    private func chase(_ dt: Float, _ car: Car, _ ground: Ground) {
        let v = abs(car.speed), f = car.forward, at = car.position
        // Reversing on purpose (not rolling out of a handbrake turn): after a moment the arm swings round to look back, and comes round again when the car goes forward.
        backing = !car.reversing || car.speed > 0.3 ? 0 : car.speed < -1.2 ? backing + dt : backing
        let was = turned
        turned = backing > 0.8
        // Behind the car, but leaning toward where it is really going when it slides.
        var goal = atan2(f.x, f.y) + (turned ? .pi : 0)
        if car.speed > 4 { goal += simd_clamp(car.slide, -0.9, 0.9) * 0.45 * Self.smooth(4, 10, car.speed) }
        if turned != was, !fresh {
            // Swing round on the side with room. Between walls there is none: then cut.
            let from = V3(at.x, at.y, 0)
            func side(_ s: Float) -> Float { [Float(0.4), 0.8, 1.2, 1.6, 2.0, 2.4, 2.8].map { let a = arm + s * $0; return Self.free(from, V3(-sin(a), -cos(a), 0), long, ground) }.min()! }
            let l = side(-1), r = side(1)
            if max(l, r) < long - 0.3 { fresh = true } else { round = abs(l - r) < 0.5 ? 0 : l > r ? -1 : 1 }
        }
        if fresh { arm = goal; armSpeed = 0; lift = 0; lead = 0; short = 1; long = reach; sink = V2(at.z, 0) }
        // A spring that is never late by more than a glance: stiffer with speed, softer when it has a long way to go.
        let k: Float = turned || abs(Self.wrap(goal - arm)) > 1.6 ? 2.1 : 4.2 + 2.6 * Self.smooth(2, 16, v)
        var gone = Self.wrap(goal - arm)
        if abs(gone) < 1.2 { round = 0 }
        if round * gone < 0 { gone += round * 2 * .pi }
        let n = max(1, Int((dt * 120).rounded(.up))), h = dt / Float(n)
        var left = gone
        for _ in 0..<n {
            armSpeed += (left * k * k - (armSpeed - car.yawRate * 0.35) * 2 * k) * h
            armSpeed = simd_clamp(armSpeed, -4.5, 4.5)
            arm += armSpeed * h
            left -= armSpeed * h
        }
        arm = Self.wrap(arm)
        // Into the bend: the eye looks past the car to where it will be.
        let ease = min(1, dt * 3.5)
        lead += (simd_clamp(car.yawRate * 0.20, -0.16, 0.16) * Self.smooth(3, 12, v) * (turned ? 0 : 1) - lead) * ease
        let fast = Self.smooth(6, 42, v)
        wide += (fast - wide) * min(1, dt * 2.2)
        // Longer when it pulls away, shorter when it brakes: the weight of the car seen from outside.
        let pull = simd_clamp(car.ahead, -8, 5) * 0.055
        long += (reach + (tall ? 1.3 : 0) + 0.55 * wide + pull - long) * min(1, dt * 3)

        // The car's bouncing stays with the car: the eye follows its height softly.
        for _ in 0..<n { sink.y += ((at.z - sink.x) * 64 - sink.y * 16) * h; sink.x += sink.y * h }
        if abs(at.z - sink.x) > 1.5 { sink.x = at.z - (at.z > sink.x ? 1.5 : -1.5) }

        // On a hill the arm lies along the hill.
        let slope = simd_clamp(f.z * (turned ? -1 : 1), -0.35, 0.35)
        back += (slope - back) * min(1, dt * 3)

        let way = arm + look.x, up = simd_clamp(-look.y, -0.22, 0.6)
        let out = V3(-sin(way), -cos(way), 0), hub = V3(at.x, at.y, sink.x + aim)
        let high = (height - 0.22 * wide + (tall ? 0.25 : 0) - aim) / reach + up * 0.9 - back * 0.9
        // Walls: draw the eye in when something solid stands between, or where it would be. A post passing by does not count.
        let soon = way + armSpeed * 0.12
        let free = min(Self.free(hub, out, long, ground), abs(armSpeed) > 0.5 ? Self.free(hub, V3(-sin(soon), -cos(soon), 0), long, ground) : long)
        let want = free / max(long, 0.1)
        short += (want - short) * min(1, dt * (want < short ? 45 : 1.6))
        if fresh { short = want }
        let d = long * min(short, 1), close = 1 - Self.smooth(1.6, 3.4, d)
        var p = hub + out * d + V3(0, 0, high * d + close * 0.75)
        // Never under the road, nor through the brow of a hill.
        let floor = ground.height(V2(p.x, p.y)) + 0.45
        lift += (max(0, floor - p.z) - lift) * min(1, dt * (floor - p.z > lift ? 18 : 3))
        p.z = max(p.z + lift, floor - 0.15)

        let s = shake(car)
        eye = p + V3(s.x * cos(way), -s.x * sin(way), s.y) * 1.5
        let to = hub + V3(0, 0, 0.10) - p, flat = simd_length(V2(to.x, to.y))
        yaw = Self.wrap(atan2(to.x, to.y) + lead + s.z * 0.4)
        pitch = atan2(to.z, max(flat, 0.4)) + 0.02 + s.y * 0.5
        let lean = steady ? 0 : simd_clamp(car.aside * 0.0022, -0.018, 0.018)
        roll += (-lean - roll) * min(1, dt * 4)
        fov = (tall ? 60 : 47) + 9 * wide
    }

    /// How far the eye can go out along `way` before it is in, or behind, something wide.
    private static func free(_ from: V3, _ way: V3, _ long: Float, _ ground: Ground) -> Float {
        let skin: Float = 0.28
        var t: Float = 1.0, blocked: Float? = nil
        while t < long + 0.01 {
            let c = ground.clear(V2(from.x + way.x * t, from.y + way.y * t)).distance
            if c < skin {
                if blocked == nil { blocked = t }
                if t - blocked! > 0.80 || t + 0.12 > long { return max(blocked! - 0.10, 0.9) }
                t += 0.12
            } else {
                blocked = nil
                t += max(c - skin, 0.12)
            }
        }
        return blocked.map { max($0 - 0.05, 0.9) } ?? long
    }

    // MARK: inside

    private func inside(_ dt: Float, _ car: Car, _ place: V3, _ loose: Float) {
        if fresh { head = V3(); headSpeed = V3(); glance = 0; tilt = V2(asin(simd_clamp(car.forward.z, -1, 1)), 0) }
        let f = car.forward, r = car.right, u = car.up, soft: Float = steady ? 0.3 : loose
        // The head is a weight on a neck: thrown forward by the brakes, outward by a bend, down by a kerb.
        let jump = simd_clamp((simd_dot(car.velocity, u) - lastRise) / max(dt, 0.004), -25, 25)
        lastRise = simd_dot(car.velocity, u)
        let push = V3(-simd_clamp(car.aside, -9, 9) * 0.0085, -simd_clamp(car.ahead, -9, 9) * 0.0095, -jump * 0.0016) * soft
        let n = max(1, Int((dt * 120).rounded(.up))), h = dt / Float(n)
        for _ in 0..<n { headSpeed += ((push - head) * 85 - headSpeed * 13) * h; head += headSpeed * h }
        head = simd_clamp(head, V3(-0.10, -0.12, -0.05), V3(0.10, 0.10, 0.05))
        // Eyes go into the bend before the car does.
        let want = simd_clamp(car.steering / car.spec.column * 0.22 + car.yawRate * 0.13, -0.24, 0.24) * loose * Self.smooth(1, 6, abs(car.speed))
        glance += (want - glance) * min(1, dt * 4.5)
        // A person keeps the horizon more level than the car does.
        let nose = asin(simd_clamp(f.z, -1, 1)), flatRight = simd_normalize(V3(f.y, -f.x, 0.00001)), flatUp = simd_cross(flatRight, f)
        let lean = atan2(simd_dot(r, flatUp), simd_dot(r, flatRight))
        let follow = min(1, dt * 14)
        tilt.x += (nose - tilt.x) * follow
        tilt.y += (lean * (steady ? 0.2 : 0.55 + 0.45 * (1 - loose)) - tilt.y) * follow

        let s = shake(car), b = belt(dt, car) * loose
        let m = car.matrix, side = place + V3(-look.x * 0.05 * loose, 0, 0)
        let base = m * SIMD4(side, 1)
        eye = V3(base.x, base.y, base.z) + r * (head.x + b.x + s.x * 0.5) + f * (head.y + b.y) + u * (head.z + b.z - max(b.y, 0) * 0.35 + s.y * 0.6)
        yaw = Self.wrap(atan2(f.x, f.y) + glance + simd_clamp(look.x, -2.5, 2.5))
        // Looking to the side, the car's nose going down is a lean, not a nod.
        let c = cos(look.x), z = sin(look.x)
        pitch = tilt.x * c - tilt.y * z + simd_clamp(look.y, -0.6, 0.6) + (loose == 1 ? -0.045 : -0.03) - head.y * 0.12 * loose - b.y * 0.85 + s.y * 0.35
        roll = tilt.y * c + tilt.x * z + head.x * 0.10 + b.x * 0.5 + s.z * 0.4
        let fast = Self.smooth(8, 42, abs(car.speed))
        wide += (fast - wide) * min(1, dt * 2.2)
        fov = (tall ? 66 : 54) + 5 * wide
    }
    private var lastRise: Float = 0
    /// In a crash the belt holds the body and the head flies on. Only from a blow no brake can give; otherwise all of it is zero.
    private var thrown = V3(), thrownSpeed = V3(), before: V3?
    private func belt(_ dt: Float, _ car: Car) -> V3 {
        let d = car.velocity - (before ?? car.velocity)
        before = car.velocity
        if simd_length(d) > max(0.35, 32 * dt) { thrownSpeed -= V3(simd_dot(d, car.right), simd_dot(d, car.forward), simd_dot(d, car.up)) * V3(0.30, 0.36, 0.15) }
        guard thrown != V3() || thrownSpeed != V3() else { return V3() }
        let n = max(1, Int((dt * 240).rounded(.up))), h = dt / Float(n)
        for _ in 0..<n { thrownSpeed += (thrown * -150 - thrownSpeed * 13) * h; thrown += thrownSpeed * h }
        thrown = simd_clamp(thrown, V3(-0.14, -0.12, -0.05), V3(0.14, 0.21, 0.05))
        if simd_length(thrown) < 0.0004, simd_length(thrownSpeed) < 0.004 { thrown = V3(); thrownSpeed = V3() }
        return thrown
    }
}
