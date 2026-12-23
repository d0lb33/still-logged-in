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
    /// The player has turned the view, and nothing has brought it back since.
    private(set) var placed = false
    /// What the driver asks of the car, 0 to 1: enough of it, and the view comes back to the road.
    var busy: Float = 0
    private var urge: Float = 0
    private var looked: Float = 9          // the finger's part: yaw, pitch; seconds since it let go
    private var arm: Float = 0, armSpeed: Float = 0, back: Float = 0, backing: Float = 0, turned = false, stay = false
    private var clear: Float = 0, long: Float = 6.2, short: Float = 1, lift: Float = 0, sink = V2(), lead: Float = 0, wide: Float = 0
    private var head = V3(), headSpeed = V3(), glance: Float = 0, tilt = V2()
    private var time: Float = 0, jolt: Float = 0, joltAge: Float = 9
    private var swerve: Float = 0, swerveSpeed: Float = 0, aside: Float = 0, shortSpeed: Float = 0, fingers: Float = 0, looking: Float = 0, push = V2()      // round the car, away from a wall behind it: now, and where to
    private static let feelers: [Float] = [0.09, -0.09, 0.18, -0.18, 0.27, -0.27, 0.36, -0.36]
    private var fresh = true, round: Float = 0          // round: the side it must swing by

    /// Somewhere worth looking at, as radians right and up. The eye goes there by itself, and a finger always wins.
    var toward: V2?
    /// A finger lies on the free part of the screen, moving or not: the view stays where it was turned.
    var held = false
    /// A finger drags the view: radians to the right, radians up.
    func drag(_ by: V2) {
        look.x = Self.wrap(look.x + by.x)
        look.y = simd_clamp(look.y + by.y, -0.6, 0.7)
        looked = 0; placed = true; urge = 0
    }
    /// A blow, in m/s of change (Car.onImpact, onLanding).
    func kick(_ strength: Float) { jolt = min(1, max(jolt * exp(-joltAge * 7), strength / 6)); joltAge = 0 }
    /// Cut to where it belongs, without swinging there.
    func reset() { fresh = true; placed = false; urge = 0; look = V2() }

    func step(_ dt: Float, _ car: Car, on ground: Ground) {
        guard dt > 0 else { return }
        let d = min(dt, 0.1)
        time += d; joltAge += d; looked += d
        if held { looked = 0 }
        // As long as the car stands it stays where it was put, and on the move until there is steering to do or a foot goes down hard. Then slowly.
        if held || abs(car.speed) < 1.5 { urge = 0 } else if looked > 1.2 { urge = busy > 0.5 ? min(1, urge + d * 1.6) : urge > 0.99 ? 1 : max(0, urge - d * 0.5) }
        if let t = toward { if looked > 1.2 { look += (t - look) * min(1, d * (steady ? 1.2 : 2.0)) }; placed = false }
        else if !placed || urge > 0.99 { look *= exp(-d * 1.3); if simd_length(look) < 0.03 { placed = false } }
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
        if backing == 0 { stay = false }
        turned = backing > 0.8 && !stay
        // Behind the car, but leaning toward where it is really going when it slides.
        if turned != was, !fresh {
            // Swing round on the side with room. Between walls there is none: then it stays where it is.
            let from = V3(at.x, at.y, 0)
            func side(_ s: Float) -> Float { [Float(0.4), 0.8, 1.2, 1.6, 2.0, 2.4, 2.8].map { let a = arm + s * $0; return Self.free(from, V3(-sin(a), -cos(a), 0), long, ground) }.min()! }
            let l = side(-1), r = side(1)
            if max(l, r) < 3.2 { if turned { turned = false; stay = true } } else { round = abs(l - r) < 0.5 ? 0 : l > r ? -1 : 1 }
        }
        var goal = atan2(f.x, f.y) + (turned ? .pi : 0)
        if car.speed > 4 { goal += simd_clamp(car.slide, -0.9, 0.9) * 0.45 * Self.smooth(4, 10, car.speed) }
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

        // Where a wall leaves no room behind the car, the eye goes round to the nearest side that has some: never onto the roof.
        fingers = simd_clamp(Self.wrap(look.x - looking) / dt, -5, 5); looking = look.x
        let here = arm + look.x, hub = V3(at.x, at.y, sink.x + aim)
        let body = car.spec.body / 2, faces = atan2(f.x, f.y)
        /// From the middle of the car to its skin, that way.
        func skin(_ a: Float) -> Float { let s = abs(sin(a - faces)), c = abs(cos(a - faces)); return min(body.x / max(s, 0.01), body.y / max(c, 0.01)) }
        func open(_ a: Float) -> Float { Self.free(hub, V3(-sin(a), -cos(a), 0), long, ground) }
        /// How bad it is to stand there: no room behind the car's skin.
        func bad(_ a: Float) -> Float { max(0, 1 - (open(a) - skin(a) - 0.4) / 1.6) }
        if fresh { swerve = 0; swerveSpeed = 0; aside = 0 }
        let need = bad(here)
        if aside == 0 ? need > 0.35 : true {
            // Every 0.2 radians to both sides; what it already does counts for something, and so does what lies on the way there.
            var best: Float = aside == 0 ? need * 4 : need * 4 + 0.5, pick: Float = 0
            for s in [Float(1), -1] {
                for k in 1...14 {
                    let a = s * Float(k) * 0.2, cost = bad(here + a) * 4 + abs(a) * 0.5 + abs(a - swerve) * 0.35 - (abs(a - aside) < 0.1 && aside != 0 ? 0.8 : 0)
                    if cost < best { best = cost; pick = a }
                }
            }
            if aside != 0, need < 0.05 { pick = 0 }
            aside = pick
        }
        if fresh { swerve = aside }
        if aside != 0 || swerve != 0 {
            let k: Float = abs(aside) > abs(swerve) ? 6 : 2.6
            for _ in 0..<n { swerveSpeed = simd_clamp(swerveSpeed + ((aside - swerve) * k * k - swerveSpeed * 2 * k) * h, -3.2, 3.2); swerve += swerveSpeed * h }
            if aside == 0, abs(swerve) < 0.002, abs(swerveSpeed) < 0.01 { swerve = 0; swerveSpeed = 0 }
        }
        let way = Self.wrap(here + swerve), up = simd_clamp(-look.y, -0.22, 0.6)
        let out = V3(-sin(way), -cos(way), 0)
        let high = (height - 0.22 * wide + (tall ? 0.25 : 0) - aim) / reach + up * 0.9 - back * 0.9
        // Walls: draw the eye in when something solid stands between, or where it would be. A post passing by does not count.
        // It is drawn in before the corner comes: by feeling where car and eye will be in a moment, and to both sides,
        // where a wall counts more the nearer it is in angle.
        let straight = open(way), turning = armSpeed + swerveSpeed + (fresh ? 0 : fingers)
        var free = straight
        for t in [Float(0.08), 0.16, 0.24] {
            let a = way + turning * t, h = hub + V3(car.velocity.x, car.velocity.y, 0) * t
            free = min(free, Self.free(h, V3(-sin(a), -cos(a), 0), long, ground))
        }
        for (i, a) in Self.feelers.enumerated() { let spare = Float(i / 2 + 1) * 0.09 * 13; if spare < long { free = min(free, open(way + a) + spare) } }
        free = max(free, min(straight, skin(way) + 0.6))                       // what may come is no reason to come over the car
        let want = min(free, long) / max(long, 0.1)
        // In quickly and out slowly, and never from one picture to the next.
        for _ in 0..<n { let k: Float = want < short ? 15 : 2.4; shortSpeed += ((want - short) * k * k - shortSpeed * 2 * k) * h; short += shortSpeed * h }
        if fresh { short = want; shortSpeed = 0 }
        let d = long * min(short, 1)
        // No room at all, whichever way: then it rises beside the car, little by little.
        let tight = 1 - Self.smooth(0.05, 0.9, d - skin(way))
        var p = hub + out * d + V3(0, 0, high * d + tight * 0.6)
        // Beside a wall it slides along it, while it is still on its way in.
        var off = V2()
        for _ in 0..<3 { let c = ground.clear(V2(p.x, p.y) + off); if c.distance < 0.45, d > 1.2 { off += c.away * (0.45 - c.distance) } }
        if simd_length(off) > 0.7 { off = V2() }
        let shove = off - push, far = simd_length(shove)
        push = fresh ? off : far < 0.0001 ? off : push + shove * min(1, min(dt * 24, dt * 4.5 / far))
        p.x += push.x; p.y += push.y
        // Easing or not, a hand's breadth of air always stays.
        let air = ground.clear(V2(p.x, p.y)); if air.distance < 0.2 { let o = air.away * min(0.12 - air.distance > 0 ? 9 : (0.2 - air.distance) * dt * 30, 0.2 - air.distance); p.x += o.x; p.y += o.y; push += o }
        // Never over the car: with a wall this close it stands nearer to the wall instead, beside the skin.
        let over = Self.beyond(V2(p.x - at.x, p.y - at.y), V2(out.x, out.y), faces, V2(body.x, body.y) + 0.12)
        var room: Float = 0
        while room < over, ground.clear(V2(p.x + out.x * (room + 0.05), p.y + out.y * (room + 0.05))).distance > 0.12 { room += 0.05 }
        let least = min(over, room)
        clear = fresh ? least : clear + simd_clamp(least - clear, -dt * 3, dt * 12)
        p.x += out.x * clear; p.y += out.y * clear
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

    /// How much further along `way` a point must go to be out of the car's outline, seen from above.
    private static func beyond(_ p: V2, _ way: V2, _ faces: Float, _ half: V2) -> Float {
        let f = V2(sin(faces), cos(faces)), r = V2(f.y, -f.x), q = V2(simd_dot(p, r), simd_dot(p, f)), d = V2(simd_dot(way, r), simd_dot(way, f))
        guard abs(q.x) < half.x, abs(q.y) < half.y else { return 0 }
        return min(d.x == 0 ? 9 : ((d.x > 0 ? half.x : -half.x) - q.x) / d.x, d.y == 0 ? 9 : ((d.y > 0 ? half.y : -half.y) - q.y) / d.y)
    }

    /// How far the eye can go out along `way` before it is in, or behind, something wide. A post does not count, and the
    /// corner of a house counts little by little, the more of it is in the way: so this never leaps when the eye swings past.
    private static func free(_ from: V3, _ way: V3, _ long: Float, _ ground: Ground) -> Float {
        let skin: Float = 0.45
        var t: Float = 1.0, blocked: Float? = nil, far = long
        func end(_ b: Float, _ c: Float) {
            // thick, or thin but going on to both sides, as a garden wall does and a post does not
            let m = b + c / 2, across = V2(way.y, -way.x) * 0.8, q = V2(from.x + way.x * m, from.y + way.y * m)
            let wide = max(ground.clear(q + across).distance, ground.clear(q - across).distance)
            far = min(far, b + (long - b) * (1 - max(smooth(0.9, 1.9, c), 1 - smooth(0.2, 0.6, wide))))
        }
        while t < long + 0.01 {
            let c = ground.clear(V2(from.x + way.x * t, from.y + way.y * t)).distance
            if c < skin {
                if blocked == nil { blocked = t }
                if t - blocked! > 1.9 { break }
                t += 0.10
            } else {
                if let b = blocked { end(b, t - b) }
                blocked = nil
                t += max(c - skin, 0.10)
            }
        }
        if let b = blocked { far = min(far, b - 0.05) }
        return max(far, 0.9)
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
