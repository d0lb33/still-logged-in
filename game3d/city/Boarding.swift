import Foundation
import simd

/// Getting into a seat of the Halden and out of it again, for whoever does it: where the body is, what the hands and the boots do, how far the door stands open.
/// One movement from 0 (on the pavement, before the shut door) to 1 (in the seat, the door shut); played backwards it is the way out. Nothing in here knows about time or the player.
/// The car's own space: its nose is at -y, the driver at +x. Everything below is written for the driver's side; q = -1 mirrors it for the passenger.
struct Boarding {
    typealias V2 = SIMD2<Float>
    typealias V3 = SIMD3<Float>
    /// true: the driver's side.
    let left: Bool
    /// The middle between the eyes once seated, in the car, and where the hands come to rest: the lap or the wheel.
    let seat: V3
    private var q: Float { left ? 1 : -1 }
    init(left: Bool, seat: V3) { (self.left, self.seat) = (left, seat) }

    static let swing: Float = 1.08                                      // radians, the door wide open (Roam.dress)
    private static let hinge = V3(0.836, -0.588, 0)
    /// Something fixed to the door, given with the door shut, when it stands open by d (0...1).
    static func onDoor(_ p: V3, _ d: Float) -> V3 { let a = d * swing, r = p - hinge, c = cos(a), s = sin(a); return hinge + V3(r.x * c + r.y * s, r.y * c - r.x * s, r.z) }
    static let outside = V3(0.892, 0.150, 0.792), edge = V3(0.800, 0.180, 0.900), inside = V3(0.748, 0.000, 0.700)          // the pull; the sill of its window; the armrest

    /// Where to stand before it begins, and which way to face (Folk.yaw).
    func start(_ car: float4x4) -> (at: V3, yaw: Float) { let k = body(0); return ((car * V4(k.at.x * q, k.at.y, 0, 1)).xyz, turn(car) - q * k.face) }
    private func turn(_ car: float4x4) -> Float { atan2(car.columns.0.y, car.columns.0.x) }

    /// The next corner on the way round the car to its door, all in the car's own space. free: whether somebody can stand there.
    static func route(_ a: V2, _ b: V2, free: (V2) -> Bool) -> V2 {
        let x: Float = 1.42, y: Float = 2.75
        func crosses(_ a: V2, _ b: V2) -> Bool { for i in 0...24 { let p = a + (b - a) * (Float(i) / 24); if abs(p.x) < 1.15, abs(p.y) < 2.50 { return true } }; return false }
        guard crosses(a, b) else { return b }
        var best = b, least = Float.infinity
        for s in [Float(1), -1] {                                                       // by the tail or by the nose
            let one = V2(a.x < 0 ? -x : x, y * s), two = V2(b.x < 0 ? -x : x, y * s), direct = !crosses(a, two) || simd_distance(a, one) < 0.35, next = direct ? two : one
            let long = simd_distance(a, next) + simd_distance(next, two) + simd_distance(two, b) + (free(next) ? 0 : 20) + (free(two) ? 0 : 20)
            if long < least { least = long; best = next }
        }
        return best
    }

    // MARK: the movement

    private static func ease(_ a: Float, _ b: Float, _ x: Float) -> Float { let t = min(1, max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t) }
    /// Through some points, without a halt at any of them.
    private static func path(_ k: [(u: Float, p: V3)], _ u: Float) -> V3 {
        if u <= k[0].u { return k[0].p }; if u >= k[k.count - 1].u { return k[k.count - 1].p }
        let i = k.lastIndex { $0.u <= u }!, a = k[i], b = k[i + 1], h = b.u - a.u, t = (u - a.u) / h
        func slope(_ i: Int) -> V3 { i == 0 || i == k.count - 1 ? .zero : (k[i + 1].p - k[i - 1].p) / (k[i + 1].u - k[i - 1].u) }
        let m = slope(i) * h, n = slope(i + 1) * h, t2 = t * t, t3 = t2 * t
        return a.p * (2 * t3 - 3 * t2 + 1) + m * (t3 - 2 * t2 + t) + b.p * (3 * t2 - 2 * t3) + n * (t3 - t2)
    }
    /// How far the door is open.
    func door(_ u: Float) -> Float { Self.ease(0.13, 0.36, u) * (1 - Self.ease(0.80, 0.985, u)) }
    /// The middle of the hips over the ground, and how far they are turned toward the car (pi/2: facing it; 0: facing as the car does).
    private func body(_ u: Float) -> (at: V2, face: Float) {
        let k = Self.path([(0, V3(1.30, 0.50, 1.05)), (0.13, V3(1.28, 0.48, 1.05)), (0.36, V3(1.34, 0.46, 0.80)), (0.54, V3(1.02, 0.30, 0.10)), (0.72, V3(0.52, 0.27, 0)), (0.90, V3(seat.x, 0.24, 0))], u)
        return (V2(k.x, k.y), k.z)
    }
    /// ground: how high it is there. rest: where the hands end, in the car, on the driver's side: outer, inner.
    func pose(_ u: Float, _ car: float4x4, ground: Float, rest: (V3, V3)) -> (at: V3, yaw: Float, pose: Jules.Pose) {
        let k = body(u), low = car.columns.3.z, yaw = turn(car) - q * k.face, d = door(u)
        func out(_ p: V3) -> V3 { (car * V4(p.x * q, p.y, p.z, 1)).xyz }
        func way(_ p: V3) -> V3 { (car * V4(p.x * q, p.y, p.z, 0)).xyz }
        var p = Jules.Pose(); p.rooted = true
        // the head goes down under the edge of the roof first, then in
        let sits = Self.ease(0.50, 0.64, u), eyes = Self.path([(0.50, V3(1.03, 0.14, 1.62)), (0.64, V3(0.80, 0.02, 1.20)), (0.76, V3(0.50, 0.08, 1.12)), (0.92, seat)], u)
        if sits > 0 { p.eyes = (out(eyes), sits) }
        p.bend = V3(0.16 * Self.ease(0.02, 0.13, u) * (1 - Self.ease(0.2, 0.36, u)) + 0.62 * Self.ease(0.48, 0.64, u) * (1 - Self.ease(0.70, 0.90, u)) - 0.11 * Self.ease(0.76, 0.92, u), 0, 0)
        p.bend.y = q * 0.20 * Self.ease(0.76, 0.84, u) * (1 - Self.ease(0.90, 0.99, u))                       // out after the door
        // the boots: the one next to the car first
        func boot(_ a: Float, _ b: Float, _ from: V3, _ to: V3) -> Jules.Pose.Step? {
            guard u > a else { return nil }
            let t = Self.ease(a, b, u); var g = from + (to - from) * t; g.z += 0.24 * sin(.pi * t)
            let w = Self.ease(a, a + 0.03, u); return .init(ankle: out(g), yaw: turn(car), w: w, tilt: 0)
        }
        let kerb = ground - low, inner = boot(0.50, 0.66, V3(0.92, 0.26, kerb + 0.10), V3(seat.x - 0.085, -0.49, 0.335)), outer = boot(0.66, 0.82, V3(1.08, 0.24, kerb + 0.10), V3(seat.x + 0.105, -0.50, 0.335))
        p.steps = left ? (outer, inner) : (inner, outer)
        if u > 0.5 { p.knees = way(V3(0.05, -0.5, 1)) }
        // the hand away from the car has the door, outside and then inside
        typealias Hold = Jules.Pose.Hold
        let a = d * Self.swing, along = V3(sin(a), cos(a), 0), off = V3(cos(a), -sin(a), 0)                    // of the door: from the hinge to the lock, and away from the car
        let grip = Self.ease(0.0, 0.11, u), over = Self.ease(0.36, 0.46, u), pull = Self.ease(0.50, 0.74, u) * (1 - Self.ease(0.965, 1, u)), lap = Self.ease(0.93, 1, u)
        var far: Hold?, near: Hold?
        // it never lets go: from the handle to the edge of the door, and down to the armrest as the body sits
        if u > 0, u <= 0.50 { let g = simd_mix(Self.onDoor(Self.outside, d), Self.onDoor(Self.edge, d), V3(repeating: over)); far = Hold(at: out(g), fingers: way(-off * 0.75 + along * 0.55 + V3(0, 0, 0.1)), back: way(off * 0.2 + V3(0, 0, -0.35 + 1.1 * over) - along * 0.8 * (1 - over)), shut: Self.ease(0.09, 0.13, u) * (1 - 0.4 * over), w: grip, elbow: way(V3(0.5, 0.3, -1))) }
        else if u > 0.50 { let g = out(Self.onDoor(simd_mix(Self.edge, Self.inside, V3(repeating: Self.ease(0.54, 0.78, u))), d)), r = out(rest.0); far = Hold(at: g + (r - g) * lap, fingers: way(simd_mix(off * 0.8 - along * 0.5, V3(-0.35, -0.85, -0.2), V3(repeating: lap))), back: way(simd_mix(V3(0, 0, 1) + along * 0.3, V3(0.3, -0.2, 0.9), V3(repeating: lap))), shut: 0.6 * (1 - lap) + 0.15 * lap, w: 1, elbow: way(V3(0.7, 0.4, -0.8))) }
        if u > 0.56 { near = Hold(at: out(rest.1), fingers: way(V3(0.25, -0.9, -0.2)), back: way(V3(-0.3, -0.2, 0.9)), shut: 0.15, w: Self.ease(0.62, 0.80, u), elbow: way(V3(-0.6, 0.5, -0.8))) }
        p.hands = left ? (far, near) : (near, far)
        // eyes on the handle, then where they are going, then back over the shoulder for the door
        let there = Self.ease(0.0, 0.08, u) * (1 - Self.ease(0.3, 0.42, u)), back = Self.ease(0.74, 0.82, u) * (1 - Self.ease(0.90, 0.99, u))
        p.look = SIMD2(q * (0.55 * back + 0.25 * there), 0.42 * there + 0.30 * Self.ease(0.44, 0.52, u) * (1 - Self.ease(0.66, 0.76, u)) + 0.22 * back)
        return (V3((car * V4(k.at.x * q, k.at.y, 0, 1)).xy, ground), yaw, p)
    }
    /// The eye of whoever does it, for a lens that goes along: the middle between the eyes, and where they look, in the world.
    func eye(_ u: Float, _ car: float4x4, ground: Float, tall: Float) -> (at: V3, toward: V3) {
        let k = body(u), face = turn(car) - q * k.face, stands = (car * V4(k.at.x * q, k.at.y, 0, 1)).xy + SIMD2(sin(face), -cos(face)) * (0.13 + 0.10 * Self.ease(0.02, 0.13, u) * (1 - Self.ease(0.2, 0.36, u)))
        let sits = Self.ease(0.50, 0.64, u), e = Self.path([(0.50, V3(1.03, 0.14, 1.62)), (0.64, V3(0.80, 0.02, 1.20)), (0.76, V3(0.50, 0.08, 1.12)), (0.92, seat)], u), low = (car * V4(e.x * q, e.y, e.z, 1)).xyz, high = V3(stands.x, stands.y, ground + tall)
        let at = high + (low - high) * sits, d = door(u), hand = Self.onDoor(Self.outside, d), pull = Self.onDoor(Self.inside, d)
        let t = Self.path([(0, hand), (0.30, hand), (0.52, V3(0.36, -0.45, 0.80)), (0.70, V3(0.36, -1.2, 0.95)), (0.84, V3(pull.x, pull.y - 0.5, pull.z + 0.1)), (1, V3(seat.x, seat.y - 6, seat.z - 0.3))], u)
        return (at, simd_normalize((car * V4(t.x * q, t.y, t.z, 1)).xyz - at))
    }
}
private extension V4 { var xy: SIMD2<Float> { SIMD2(x, y) } }
private extension SIMD3 where Scalar == Float { init(_ p: SIMD2<Float>, _ z: Float) { self.init(p.x, p.y, z) } }
