import Foundation
import simd

/// Cones, bins, crates, chairs: stands still for ever, until somebody drives through it. A box that falls, slides and rolls, light on the processor because only the few that move are worked out.
final class Loose {
    typealias P2 = SIMD2<Float>
    struct Make { var half: SIMD3<Float>, mass: Float, sound: String, rate: Float, slide: Float, bounce: Float }
    static let makes: [String: Make] = [
        "cone": Make(half: SIMD3(0.19, 0.19, 0.355), mass: 5, sound: "knock_cone", rate: 1, slide: 0.65, bounce: 0.35),
        "bin": Make(half: SIMD3(0.275, 0.275, 0.406), mass: 14, sound: "knock_bin", rate: 1, slide: 0.4, bounce: 0.3),
        "crate": Make(half: SIMD3(0.30, 0.212, 0.177), mass: 9, sound: "knock_crate", rate: 1, slide: 0.5, bounce: 0.2),
        "sign": Make(half: SIMD3(0.31, 0.237, 0.502), mass: 13, sound: "knock_sign", rate: 1, slide: 0.5, bounce: 0.15),
        "paperbox": Make(half: SIMD3(0.22, 0.228, 0.557), mass: 40, sound: "car_crash_light", rate: 1.2, slide: 0.4, bounce: 0.15),
        "chair": Make(half: SIMD3(0.21, 0.259, 0.431), mass: 6, sound: "knock_sign", rate: 1.25, slide: 0.45, bounce: 0.25),
        "barrel": Make(half: SIMD3(0.296, 0.293, 0.441), mass: 24, sound: "knock_bin", rate: 0.65, slide: 0.35, bounce: 0.3),
        "bag": Make(half: SIMD3(0.284, 0.29, 0.261), mass: 11, sound: "knock_bag", rate: 1, slide: 0.8, bounce: 0),
    ]
    struct Thing {
        let kind: String, make: Make
        var middle: SIMD3<Float>, turn: simd_quatf, velocity = SIMD3<Float>(), spin = SIMD3<Float>()
        var moving = false, calm: Float = 0, quiet: Float = 0
        /// The model stands on its own origin.
        var matrix: float4x4 {
            var m = float4x4(turn)
            m.columns.3 = SIMD4(middle - turn.act(SIMD3(0, 0, make.half.z)), 1)
            return m
        }
        /// As a car sees it: a box standing on the ground, big enough for the way it lies.
        var solid: Solid {
            let r = float3x3(turn), h = abs(r.columns.2.z) > 0.7 ? make.half : SIMD3(max(make.half.x, make.half.y), make.half.z, max(make.half.x, make.half.y))
            let u = abs(r.columns.2.z) > 0.7 ? r.columns.1 : r.columns.2
            return Solid(at: middle - SIMD3(0, 0, h.z), yaw: atan2(u.x, u.y), half: h, velocity: velocity, spin: -spin.z, mass: make.mass)
        }
    }
    private(set) var things: [Thing] = []
    private let homes: [Thing]
    private var bank: Float = 0
    /// Something hit something: what, where, how hard 0...1.
    var onKnock: ((Make, SIMD3<Float>, Float) -> Void)?

    init(_ plan: [CityFile.Loose]) {
        homes = plan.compactMap { l in
            guard let m = Loose.makes[l.kind] else { return nil }
            return Thing(kind: l.kind, make: m, middle: l.at + SIMD3(0, 0, m.half.z), turn: simd_quatf(angle: l.yaw, axis: SIMD3(0, 0, 1)))
        }
        things = homes
    }

    func near(_ p: P2, within d: Float) -> [Int] { things.indices.filter { simd_distance_squared(P2(things[$0].middle.x, things[$0].middle.y), p) < d * d } }

    /// A blow from a car. `now` is how the light box moves after it.
    func struck(_ i: Int, now v: SIMD3<Float>, blow: Float) {
        let m = things[i].make, go = P2(v.x, v.y), fast = simd_length(go)
        things[i].moving = true; things[i].calm = 0
        // Hit low, so it goes up and over.
        things[i].velocity = SIMD3(go.x, go.y, max(things[i].velocity.z, min(4.5, fast * .random(in: 0.12...0.30))))
        if fast > 0.3 {
            let axis = SIMD3(-go.y, go.x, 0) / fast
            things[i].spin = axis * min(16, fast * .random(in: 0.5...1.1) / max(0.3, m.half.z)) * (Bool.random() ? 1 : -0.6) + SIMD3(.random(in: -2...2), .random(in: -2...2), .random(in: -4...4)) * min(1, fast / 5)
        }
        knock(i, min(1, fast / 9))
    }
    /// A boot: nudged along the way somebody is walking.
    func kicked(_ i: Int, _ v: P2) {
        guard simd_length(v) > 0.4 else { return }
        things[i].moving = true; things[i].calm = 0
        let light = min(1, 9 / things[i].make.mass)
        let push = SIMD3(v.x, v.y, 0) * light
        if simd_dot(things[i].velocity, push) < simd_length_squared(push) { things[i].velocity += push * 0.6; things[i].spin += SIMD3(-v.y, v.x, 0) * light * 0.9 }
        knock(i, 0.12 * light)
    }
    private func knock(_ i: Int, _ k: Float) {
        guard things[i].quiet <= 0, k > 0.04 else { return }
        things[i].quiet = 0.16
        onKnock?(things[i].make, things[i].middle, k)
    }

    func step(_ dt: Float, on ground: Ground, eye: P2) {
        bank = min(bank + dt, 0.1)
        let h: Float = 1 / 120
        while bank >= h { bank -= h; for i in things.indices where things[i].moving { tick(i, h, ground) } }
        // Out of sight for good, things are put back where they stood: the city tidies up after you.
        for i in things.indices where !things[i].moving && things[i].calm > 0 {
            let a = P2(things[i].middle.x, things[i].middle.y), b = P2(homes[i].middle.x, homes[i].middle.y)
            if simd_distance(a, eye) > 140, simd_distance(b, eye) > 140 { things[i] = homes[i] }
        }
    }

    private func tick(_ i: Int, _ h: Float, _ ground: Ground) {
        var t = things[i]
        let m = t.make, e = m.half
        t.quiet -= h
        t.velocity.z -= 9.81 * h
        t.velocity *= 1 - 0.05 * h; t.spin *= 1 - 0.5 * h
        t.middle += t.velocity * h
        let w = simd_length(t.spin)
        if w > 1e-4 { t.turn = simd_normalize(simd_quatf(angle: w * h, axis: t.spin / w) * t.turn) }
        // Turning is as heavy as a ball of about its size: near enough for something this light.
        let inertia = m.mass * simd_length_squared(e) * 0.36
        var deep: Float = 0, loud: Float = 0, touching = 0
        for k in 0..<8 {
            let c = t.turn.act(SIMD3(k & 1 == 0 ? -e.x : e.x, k & 2 == 0 ? -e.y : e.y, k & 4 == 0 ? -e.z : e.z)), p = t.middle + c
            let floor = ground.height(P2(p.x, p.y)), under = floor - p.z
            guard under > 0, under < 0.6 else { continue }
            touching += 1
            deep = max(deep, under)
            let n = ground.normal(P2(p.x, p.y)), v = t.velocity + simd_cross(t.spin, c), into = simd_dot(v, n)
            guard into < 0 else { continue }
            loud = max(loud, -into)
            let rn = simd_cross(c, n), j = -(1 + (into < -0.7 ? m.bounce : 0)) * into / (1 / m.mass + simd_dot(rn, rn) / inertia) * 0.5
            t.velocity += n * j / m.mass; t.spin += rn * j / inertia
            let along = v - n * into, s = simd_length(along)
            if s > 1e-3 {
                let d = along / s, rd = simd_cross(c, d), f = min(m.slide * j, s / (1 / m.mass + simd_dot(rd, rd) / inertia) * 0.5)
                t.velocity -= d * f / m.mass; t.spin -= rd * f / inertia
            }
        }
        t.middle.z += deep * 0.4
        // Walls, posts and parked cars.
        let q = P2(t.middle.x, t.middle.y), c = ground.clear(q), r = min(e.x, e.y)
        if c.distance < r {
            t.middle.x += c.away.x * (r - c.distance) * 0.5; t.middle.y += c.away.y * (r - c.distance) * 0.5
            let into = t.velocity.x * c.away.x + t.velocity.y * c.away.y
            if into < 0 { let b = 1 + m.bounce; t.velocity.x -= c.away.x * into * b; t.velocity.y -= c.away.y * into * b; t.spin *= 0.8; loud = max(loud, -into) }
        }
        if touching > 0 { t.spin *= 1 - 1.6 * h }
        // On a kerb's edge it would rock for ever; half a second of hardly moving is enough.
        let going = simd_length(t.velocity) + simd_length(t.spin) * 0.3
        t.calm = going < 0.35 ? t.calm + h : going > 0.8 ? 0.0001 : t.calm
        if t.calm > 0.5 || t.middle.z < -20 { t.moving = false; t.velocity = .zero; t.spin = .zero }
        things[i] = t
        if loud > 0.9 { knock(i, min(1, loud / 7) * 0.7) }
    }
}
