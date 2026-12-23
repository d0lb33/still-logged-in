import Foundation
import simd

/// Jules getting into their own car and out of it, step by step (Boarding.swift): the last steps to the door, the hand on it, the body, and the eye that goes along.
/// Roam keeps `blend`, 0...1 from the one way of being to the other, and asks here what that looks like.
final class Seating {
    typealias P2 = SIMD2<Float>
    typealias V3 = SIMD3<Float>
    /// The hands do it. False: nothing is going on, or there was no room at the door and the eye only glides.
    private(set) var on = false
    /// The last steps to the door; `blend` waits meanwhile.
    private(set) var nearing = false
    private(set) var into = true
    /// Seconds for one way. It gets shorter with practice.
    var long: Float { max(0.80, 1.05 - 0.05 * Float(times)) }
    private var times = 0, free = false, waited: Float = 0, was: (at: P2, yaw: Float) = (.zero, 0)
    private let way = Boarding(left: true, seat: V3(0.36, 0.1435, 1.2285))                         // where Jules sits when the car is looked at from outside

    private func u(_ blend: Float) -> Float { into ? blend : 1 - blend }
    private static func wrap(_ a: Float) -> Float { a - 2 * .pi * (a / (2 * .pi)).rounded() }
    private static func ease(_ a: Float, _ b: Float, _ x: Float) -> Float { let t = min(1, max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t) }

    /// at, front: where Jules stands and which way they face, as Roam has it (0 is north, clockwise).
    func goIn(at: P2, front: Float) { (on, nearing, into, free, waited) = (true, true, true, false, 0); was = (at, .pi - front) }
    /// Out by their own door. Gives the place where they will stand, and which way they look then, or nil when that place is not free.
    func goOut(_ car: float4x4, clear: (P2) -> Float) -> P2? {
        let s = way.start(car), p = P2(s.at.x, s.at.y); (on, nearing, into, free) = (false, false, false, false)
        guard clear(p) > 0.30 else { return nil }; on = true; was = (p, s.yaw); return p
    }
    func end() { if on { times += 1 }; (on, nearing) = (false, false) }
    /// Somebody who has the door open already may walk off: it falls shut behind them.
    func letGo() { free = true }

    /// One picture nearer to the door. True: they are there.
    func near(_ dt: Float, _ car: float4x4, at: inout P2, front: inout Float, clear: (P2) -> (distance: Float, away: P2)) -> Bool {
        waited += dt
        let s = way.start(car), door = P2(s.at.x, s.at.y), i = car.inverse
        func local(_ p: P2) -> P2 { let q = i * V4(p.x, p.y, car.columns.3.z, 1); return P2(q.x, q.y) }
        func world(_ p: P2) -> P2 { let q = car * V4(p.x, p.y, 0, 1); return P2(q.x, q.y) }
        let goal = world(Boarding.route(local(at), local(door)) { clear(world($0)).distance > 0.3 }), d = goal - at, l = simd_length(d), left = simd_distance(at, door)
        let far = min(l, dt * (left > 1.2 ? 3.0 : 1.9)); if l > 1e-4 { at += d / l * far }
        let c = clear(at); if c.distance < 0.25 { at += c.away * (0.25 - c.distance) }
        let to = left > 0.7 ? atan2(d.x, d.y) : .pi - s.yaw, t = Self.wrap(to - front); front += max(-9 * dt, min(9 * dt, t * min(1, dt * 12)))
        guard left < 0.22 || waited > 2.6 else { return false }
        nearing = false; was = (at, .pi - front); if left > 0.6 { on = false }; return true
    }
    func door(_ blend: Float) -> Float { on && !nearing && blend < 1 ? way.door(u(blend)) : 0 }
    /// When the latch opens and when the door falls shut, for the sounds.
    var opens: Float { on ? (into ? 0.13 : 0.02) : 0 }
    var shuts: Float { on ? (into ? 0.98 : 0.87) : 0.80 }
    /// From here on the player may walk away.
    var loose: Float { on ? 0.64 : 0.6 }

    /// The lens behind them waits until the door is open, or the hand on it would never be seen; on the way out it is there before the body.
    func held(_ blend: Float) -> Float { !on ? blend : into ? max(0, (blend - 0.42) / 0.58) : min(1, blend / 0.62) }
    /// The body, for city.folk, and what it does, for Jules.poses.
    func body(_ blend: Float, _ car: float4x4, clock: Float, height: (P2) -> Float) -> (folk: Folk, pose: Jules.Pose, head: V3)? {
        guard on, !nearing, !free, blend < 1 else { return nil }
        let u = u(blend), s = way.start(car), g = height(P2(s.at.x, s.at.y)); var q = way.pose(u, car, ground: g, rest: (V3(0.525, -0.215, 0.945), V3(0.195, -0.215, 0.945)))
        // from where they really stood when it began
        if into { let k = 1 - Self.ease(0, 0.16, u); q.at.x += (was.at.x - s.at.x) * k; q.at.y += (was.at.y - s.at.y) * k; q.yaw += Self.wrap(was.yaw - s.yaw) * k }
        return (Folk(figure: Jules.figure, at: q.at, yaw: q.yaw, walked: 0, still: 1, time: clock), q.pose, way.eye(u, car, ground: g, tall: 1.60).at)
    }
    /// Their own eyes. from, to: the lens before and after.
    func eye(_ blend: Float, _ car: float4x4, height: (P2) -> Float, from: (at: V3, yaw: Float, pitch: Float), to: (at: V3, yaw: Float, pitch: Float)) -> (at: V3, yaw: Float, pitch: Float)? {
        guard on, !nearing else { return nil }
        let s = way.start(car), g = height(P2(s.at.x, s.at.y)), e = way.eye(u(blend), car, ground: g, tall: 1.60), a = Self.ease(0, 0.22, blend), b = Self.ease(into ? 0.80 : 0.62, 1, blend)
        func mix(_ x: Float, _ y: Float, _ k: Float) -> Float { x + Self.wrap(y - x) * k }
        // the eyes go to the hand and back, but not all the way: the whole picture would swing
        let base = mix(from.yaw, to.yaw, Self.ease(0.1, 0.9, blend)), low = from.pitch + (to.pitch - from.pitch) * blend, yaw = mix(base, atan2(e.toward.x, e.toward.y), 0.90), pitch = low + (asin(max(-1, min(1, e.toward.z))) - low) * 0.90
        var at = from.at + (e.at - from.at) * a; at += (to.at - at) * b
        return (at, mix(mix(from.yaw, yaw, a), to.yaw, b), (from.pitch + (pitch - from.pitch) * a) * (1 - b) + to.pitch * b)
    }
}
