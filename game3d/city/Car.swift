import Foundation
import simd

/// A car you can drive. No drawing, no sound, no story: it takes a thumb and a floor and says where everything is.
///
/// Model space: metres, Z up, origin on the ground under the middle, nose toward -Y. Looking out over the bonnet, +X is the LEFT (forward x up = -X is right),
/// so the driver of a left-hand-drive car sits at +X. World: Z up, yaw 0 looks along +Y, positive yaw turns right. At yaw 0 the model is turned half round.
/// Inside, sideways is counted positive to the RIGHT, like steering and yaw.
final class Car {
    typealias V2 = SIMD2<Float>
    typealias V3 = SIMD3<Float>

    struct Spec {
        var mass: Float = 1340, hub: Float = 34                         // kg: everything; one wheel with its share of the axle
        var inertia = V3(2150, 520, 2250)                               // about model x (pitch), y (roll), z (yaw)
        var wheelbase: Float = 2.65, track: Float = 1.42, radius: Float = 0.31
        var axle: Float = -1.43                                         // where the front axle is along the model's y (as things/halden.py has it)
        var middle = V3(0, -0.13, 0.53)                                    // centre of mass
        var body = V3(1.72, 4.75, 1.44), belly: Float = 0.17            // the box, and how far its underside is off the road

        var spring = V2(25_000, 26_500)                                 // front, rear: N/m
        var bump = V2(1_750, 1_800), rebound = V2(2_900, 2_900)         // N s/m
        var bar = V2(14_000, 5_000)                                     // anti-roll, N/m of difference between the two sides
        var travel = V2(0.085, 0.095)                                   // up, down, before the rubber
        var centre: Float = 0.13                                        // height of the roll centre
        var dive: Float = 0.12                                          // how much the arms resist diving and squatting
        var tyreSpring: Float = 195_000, tyreDamper: Float = 450

        var torque: [V2] = [V2(0, 70), V2(800, 122), V2(1500, 158), V2(2500, 180), V2(3500, 187), V2(4500, 183), V2(5500, 174), V2(6000, 156), V2(6400, 60), V2(6600, 0)]   // rpm, N m, full throttle
        var idle: Float = 820, red: Float = 6200, flywheel: Float = 0.17
        var gears: [Float] = [3.65, 2.12, 1.42, 1.0, 0.82], back: Float = 3.45, final: Float = 3.55, passed: Float = 0.89
        var shift: Float = 0.24                                         // seconds without drive
        var lock: Float = 90                                            // N m the differential can hold between the wheels

        var brakes: Float = 4900, bias: Float = 0.67, handbrake: Float = 1700      // N m, all wheels; share at the front; each rear wheel
        var steer: Float = 0.64, column: Float = 15                     // most a front wheel turns, radians; turns of the steering wheel for one of the road wheel
        var wheelInertia: Float = 0.95

        var grip: Float = 1.0, sag: Float = 0.10                        // friction at the usual load in the dry, and how it falls as load rises
        var peak = V2(0.095, 0.125)                                     // slip where grip is best: along, across
        var rearPeak: Float = 0.86                                      // rear tyres answer sooner: that is what keeps the tail behind
        var slide: Float = 0.88                                         // of the best grip, once properly sliding
        var relax = V2(0.20, 0.34)                                      // metres rolled before the tyre answers
        var drag: Float = 0.90, roll: Float = 0.013                     // CdA; rolling resistance

        /// The player's car: a square 1984 four-door, engine in front, driven at the back.
        static let halden = Spec()
    }

    struct Controls: Equatable {
        var steer: Float = 0                // -1 left, 1 right
        var throttle: Float = 0, brake: Float = 0, handbrake: Float = 0
    }

    /// How much the car helps, 0 to 1 each.
    struct Help { var brakes: Float = 1, traction: Float = 0.75, steering: Float = 0.85, stability: Float = 0.6 }

    struct Wheel {
        fileprivate(set) var matrix = matrix_identity_float4x4           // model of the wheel, hub at its origin, to world
        fileprivate(set) var steer: Float = 0, turned: Float = 0, travel: Float = 0     // radians, radians, metres up from rest
        fileprivate(set) var speed: Float = 0                            // of the turning, radians a second
        fileprivate(set) var load: Float = 0                             // N on the road
        fileprivate(set) var touching = true, surface = Surface.tar
        fileprivate(set) var slip: Float = 0                             // 1 is the most grip there is; above it, sliding
        fileprivate(set) var along: Float = 0, across: Float = 0         // how fast the rubber slides on the road, m/s
        fileprivate(set) var spray: Float = 0                            // 0...1, water thrown up
        fileprivate(set) var ground = SIMD3<Float>()                     // where it touches
        fileprivate var lift: Float = 0, bend = SIMD2<Float>(), hold: Float = 1, was = SIMD3<Float>(), push = SIMD2<Float>(), shake: Float = 0
    }

    /// Another thing that can be run into: a traffic car, a bin. Give them to `step` and it changes how they move.
    struct Mover {
        var at: SIMD3<Float>, yaw: Float, half: SIMD3<Float>             // on the ground under its middle; half its width, length, height
        var velocity = SIMD3<Float>(), spin: Float = 0                   // m/s; radians a second, positive turns right
        var mass: Float = 1300
        var struck: Float = 0                                            // N s it took during this step
        var trimmed = false                                              // and has been in a crash already
        var soft = false                                                 // a car that folds: a hard blow is not for boxes
        init(at: SIMD3<Float>, yaw: Float, half: SIMD3<Float>, velocity: SIMD3<Float> = .zero, spin: Float = 0, mass: Float = 1300) {
            self.at = at; self.yaw = yaw; self.half = half; self.velocity = velocity; self.spin = spin; self.mass = mass
        }
    }

    let spec: Spec
    var controls = Controls()
    var help = Help()
    var wet: Float = 1                                                   // 0 a dry night
    /// Nobody inside: engine off, handbrake on, and it stays where it is.
    var occupied = true { didSet { if occupied != oldValue { wake() } } }
    /// The metal, and what it is breaking against. Without them the car is a stiff box, as it always was; with them it still is, until something hits it hard.
    var metal: Crush?, smash: Smash?

    // what happened, for sound, thumbs and camera
    var onImpact: ((_ strength: Float, _ at: SIMD3<Float>) -> Void)?     // strength: the change of speed in m/s
    var onKerb: ((_ strength: Float, _ wheel: Int) -> Void)?             // m/s the wheel was thrown up
    var onLanding: ((_ strength: Float) -> Void)?                        // m/s downward
    var onShift: ((_ gear: Int) -> Void)?

    // where it is
    private(set) var matrix = matrix_identity_float4x4                   // model to world
    private(set) var wheels = [Wheel](repeating: Wheel(), count: 4)      // fl fr rl rr; left is model +x
    private(set) var velocity = V3(), turning = V3()                     // m/s of the centre of mass; radians a second about the world's axes
    private(set) var speed: Float = 0                                    // m/s forward, negative backward
    private(set) var rpm: Float = 820, gear = 1, load: Float = 0         // gear -1 is reverse; load 0...1, how hard the engine pulls
    private(set) var ahead: Float = 0, aside: Float = 0                  // felt acceleration, m/s2: forward, to the right
    private(set) var steering: Float = 0                                 // the steering wheel, radians, positive to the right
    private(set) var braking = false, reversing = false                  // lamps
    private(set) var slide: Float = 0                                    // angle between where it points and where it goes, radians
    private(set) var scrape: Float = 0                                   // m/s along a wall, for the sound of it
    private(set) var rough: Float = 0                                    // 0...1 how much the road shakes it
    private(set) var asleep = false
    private(set) var rescues = 0                                         // times it had to be put back on the road; should stay 0
    var yaw: Float { let f = forward; return atan2(f.x, f.y) }
    var forward: V3 { -matrix.columns.1.place }
    var right: V3 { -matrix.columns.0.place }
    var up: V3 { matrix.columns.2.place }
    var position: V3 { matrix.columns.3.place }                            // on the ground under the middle
    var grounded: Int { wheels.reduce(0) { $0 + ($1.touching ? 1 : 0) } }
    var yawRate: Float { -turning.z }

    private static let tick: Float = 1.0 / 240, g: Float = 9.81
    private struct Pose { var at = V3(), q = simd_quatf(angle: 0, axis: V3(0, 0, 1)) }
    private var pose = Pose(), last = Pose(), safe = Pose()
    private var lastWheels = [V3](repeating: V3(), count: 4)             // steer, turned, travel, one tick ago
    private var bank: Float = 0
    private var engine: Float = 86, shiftLeft: Float = 0, sinceShift: Float = 1, backing = false, backWait: Float = 0, anew = true
    private var thumb: Float = 0, road: Float = 0, aid: Float = 0, cut: Float = 1, pedal: Float = 0, mood: Float = 0, stop: Float = 0, hand: Float = 0, pulled: Float = 0, sinceHand: Float = 9
    private var still: Float = 0, tipped: Float = 0, air: Float = 0, fall: Float = 0, sinceSafe: Float = 0, sinceHit: Float = 9
    /// How much of the car is among leaves, 0 to 1.
    private(set) var brushed: Float = 0
    private var room: Float = 0                                          // how far it can move before walls need looking at again
    private var rest = V2(), rubber: Float = 0                           // spring force at rest, front and rear; how far a tyre is pressed at rest
    private var rings: [V2]                                              // the outline, as small discs
    private static let disc: Float = 0.24

    private static func outline(_ spec: Spec) -> [V2] {
        let r = disc, w = spec.body.x / 2 - r, l = spec.body.y / 2 - r
        var out: [V2] = []
        let a = Int((2 * w / 0.26).rounded(.up)), b = Int((2 * l / 0.32).rounded(.up))
        for i in 0...a { let x = -w + 2 * w * Float(i) / Float(a); out += [V2(x, -l), V2(x, l)] }
        for i in 1..<b { let y = -l + 2 * l * Float(i) / Float(b); out += [V2(-w, y), V2(w, y)] }
        return out
    }
    init(_ spec: Spec = .halden, at: V3 = V3(), yaw: Float = 0) {
        self.spec = spec
        rings = Self.outline(spec)
        let front = (spec.axle + spec.wheelbase - spec.middle.y) / spec.wheelbase, m = spec.mass - 4 * spec.hub
        rest = V2(front, 1 - front) * m * Self.g / 2
        rubber = spec.mass * Self.g / 4 / spec.tyreSpring
        put(at, yaw: yaw)
    }

    /// Stand it somewhere, at rest.
    func put(_ at: V3, yaw: Float, on ground: Ground? = nil) {
        var q = simd_quatf(angle: .pi - yaw, axis: V3(0, 0, 1)), p = at
        if let ground {
            // Lie on the slope: the plane through the four wheels.
            let s = spec, f = V2(sin(yaw), cos(yaw)), r = V2(f.y, -f.x), c = at.plan
            func h(_ a: Float, _ b: Float) -> Float { ground.height(c + f * a + r * b) }
            let a = -s.axle, b = s.wheelbase - a, t = s.track / 2
            let fr = h(a, t), fl = h(a, -t), rr = h(-b, t), rl = h(-b, -t)
            let up = simd_normalize(V3(f.x, f.y, 0) * -((fr + fl - rr - rl) / 2 / s.wheelbase) + V3(r.x, r.y, 0) * -((fr + rr - fl - rl) / 2 / s.track) + V3(0, 0, 1))
            q = simd_quatf(from: V3(0, 0, 1), to: up) * q
            p.z = (fr + fl) / 2 * b / s.wheelbase + (rr + rl) / 2 * a / s.wheelbase
        }
        if let metal, metal.awake { metal.settle(); folding = false; blow.told = true; fit() }      // else the next step would take it back to where it was hit
        q = simd_normalize(q)
        pose = Pose(at: p + q.act(spec.middle), q: q)
        last = pose
        safe = pose
        velocity = V3(); turning = V3()
        for i in 0..<4 { let s = wheels[i].surface; wheels[i] = Wheel(); wheels[i].surface = s; wheels[i].load = spec.mass * Self.g / 4; lastWheels[i] = V3() }
        gear = 1; backing = false; shiftLeft = 0; engine = occupied ? spec.idle * .pi / 30 : 0
        thumb = 0; road = 0; aid = 0; pedal = 0; mood = 0; stop = 0; hand = occupied ? 0 : 1; speed = 0; ahead = 0; aside = 0; slide = 0; room = 0
        wake()
        show(1)
    }
    /// Give it a speed: for a scripted start, or a test.
    func launch(_ v: V3, spin: Float = 0) {
        wake()
        velocity = v
        turning = V3(0, 0, -spin)
        let f = pose.q.act(V3(0, -1, 0)), s = simd_dot(v, f)
        for i in 0..<4 { wheels[i].speed = s / spec.radius }
        backing = s < -1
        gear = backing ? -1 : pick(s)
        engine = max(spec.idle * .pi / 30, abs(s) / spec.radius * ratio(gear))
    }
    /// Lay it over by so many radians, a little off the ground: for tests and for scenes.
    func tip(_ by: Float) {
        wake()
        pose.q = simd_normalize(pose.q * simd_quatf(angle: by, axis: V3(0, 1, 0)))
        pose.at.z += 0.75 * min(abs(sin(by)) + max(0, -cos(by)), 1)
        last = pose
    }
    func wake() { asleep = false; still = 0 }

    // MARK: time

    func step(_ dt: Float, on ground: Ground) { var none: [Mover] = []; step(dt, on: ground, movers: &none) }

    /// Move time on. Movers close by are carried along at their own speed meanwhile; read them back afterwards.
    func step(_ dt: Float, on ground: Ground, movers: inout [Mover]) {
        guard dt > 0, dt.isFinite else { return }
        bank += min(dt, 0.1)
        for i in movers.indices { movers[i].struck = 0 }
        room = 0                        // the world may have changed since the last picture
        let was = velocity
        var ticks = 0
        if asleep, wants || movers.contains(where: { simd_length_squared($0.velocity) > 0.01 && simd_distance($0.at.plan, pose.at.plan) < 4.5 + simd_length($0.half) + simd_length($0.velocity) * 0.1 }) { wake() }
        while bank >= Self.tick {
            bank -= Self.tick
            ticks += 1
            last = pose
            for i in 0..<4 { lastWheels[i] = V3(wheels[i].steer, wheels[i].turned, wheels[i].travel) }
            if !asleep { tick(Self.tick, ground) }
            for i in movers.indices {
                movers[i].at += movers[i].velocity * Self.tick
                movers[i].yaw += movers[i].spin * Self.tick
                if simd_distance_squared(movers[i].at.plan, pose.at.plan) < 36 + simd_length_squared(movers[i].half) * 4 { hit(&movers[i]) }
            }
            if asleep { idle() } else { settle(ground) }
            if let smash {
                metal?.stand(at: pose.at, pose.q, velocity: velocity, turning: turning)
                smash.tick(Self.tick, on: ground)
                if let metal, metal.awake || folding { back(metal) }
            }
        }
        let a = min(1, Float(ticks) * Self.tick * 14)
        if ticks > 0 {
            let felt = (velocity - was) / (Float(ticks) * Self.tick), f = forward, r = right
            ahead += (simd_clamp(simd_dot(felt, f), -30, 30) - ahead) * a
            aside += (simd_clamp(simd_dot(felt, r), -30, 30) - aside) * a
        }
        show(bank / Self.tick)
    }

    private var wants: Bool { occupied && (controls.throttle > 0.02 || controls.brake > 0.1) }

    /// Between two ticks: where the picture is.
    private func show(_ a: Float) {
        let q = simd_slerp(last.q, pose.q, a), at = simd_mix(last.at, pose.at, V3(repeating: a))
        matrix = float4x4(q)
        matrix.columns.3 = SIMD4(at - q.act(spec.middle), 1)
        for i in 0..<4 {
            let b = lastWheels[i], w = wheels[i], s = b.x + (w.steer - b.x) * a, t = b.y + (w.turned - b.y) * a
            var m = float4x4(simd_quatf(angle: -s, axis: V3(0, 0, 1)) * simd_quatf(angle: t.truncatingRemainder(dividingBy: 2 * .pi), axis: V3(1, 0, 0)))
            m.columns.3 = SIMD4(hub(i) + V3(0, 0, b.z + (w.travel - b.z) * a), 1)
            wheels[i].matrix = matrix * m
        }
        rpm = engine * 30 / .pi
        steering = road * spec.column
    }
    /// The middle of a wheel in the model, at rest.
    func hub(_ i: Int) -> V3 { V3(i % 2 == 0 ? spec.track / 2 : -spec.track / 2, i < 2 ? spec.axle : spec.axle + spec.wheelbase, spec.radius) }

    /// Standing, engine running: only the steering and the needle move.
    private func idle() {
        let dt = Self.tick
        thumb += simd_clamp((occupied ? controls.steer : 0) - thumb, -dt * 4, dt * 4)
        road += (atan(tan(spec.steer) * thumb) - road) * min(1, dt * 12)
        for i in 0..<2 { wheels[i].steer = ackermann(i) }
        engine += ((occupied ? spec.idle * .pi / 30 : 0) - engine) * dt * 3
        braking = occupied && controls.brake > 0.04
        load *= 0.98; rough *= 0.98; scrape = 0
        ahead *= 0.97; aside *= 0.97
        for i in 0..<4 { wheels[i].spray = 0; wheels[i].slip = 0; wheels[i].along = 0; wheels[i].across = 0 }
    }

    // MARK: one tick

    private static func smooth(_ a: Float, _ b: Float, _ x: Float) -> Float { let t = simd_clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t) }
    private func smooth(_ a: Float, _ b: Float, _ x: Float) -> Float { Self.smooth(a, b, x) }

    /// How well rubber holds, as a share of dry tar.
    static func grip(_ s: Surface, wet: Float) -> Float {
        let (dry, rain): (Float, Float)
        switch s {
        case .tar: (dry, rain) = (1.0, 0.86)
        case .paint: (dry, rain) = (0.9, 0.66)
        case .setts: (dry, rain) = (0.88, 0.70)
        case .slab: (dry, rain) = (0.95, 0.76)
        case .grass: (dry, rain) = (0.6, 0.44)
        case .boards: (dry, rain) = (0.8, 0.58)
        case .metal: (dry, rain) = (0.75, 0.52)
        case .water: (dry, rain) = (0.4, 0.4)
        }
        return dry + (rain - dry) * wet
    }
    /// Height of the bumps in a surface, metres, and its drag.
    private static func texture(_ s: Surface) -> (bump: Float, drag: Float) {
        switch s {
        case .setts: return (0.0034, 1.3)
        case .slab: return (0.0010, 1)
        case .boards: return (0.0022, 1.2)
        case .grass: return (0.0060, 6)
        case .water: return (0.0010, 9)
        default: return (0.0004, 1)
        }
    }
    private static func noise(_ p: V2) -> Float {
        func r(_ x: Int, _ y: Int) -> Float { var h = UInt32(truncatingIfNeeded: x &* 374761393 &+ y &* 668265263); h = (h ^ (h >> 13)) &* 1274126177; return Float((h ^ (h >> 16)) & 0xffff) / 32768 - 1 }
        let i = Int(p.x.rounded(.down)), j = Int(p.y.rounded(.down)), f = V2(p.x - Float(i), p.y - Float(j)), u = f * f * (3 - 2 * f)
        return simd_mix(simd_mix(r(i, j), r(i + 1, j), u.x), simd_mix(r(i, j + 1), r(i + 1, j + 1), u.x), u.y)
    }

    private func turn(_ torque: V3, _ q: simd_quatf) -> V3 { q.act(q.inverse.act(torque) / spec.inertia) }

    private func tick(_ dt: Float, _ ground: Ground) {
        let s = spec, q = pose.q, F = q.act(V3(0, -1, 0)), R = q.act(V3(-1, 0, 0)), U = q.act(V3(0, 0, 1))
        speed = simd_dot(velocity, F)
        let side = simd_dot(velocity, R), pace = simd_length(velocity)
        slide = pace > 1.5 ? atan2(side, abs(speed)) : 0
        drive(dt, side)

        // Suspension, and how each tyre meets the road.
        let sprung = s.mass - 4 * s.hub
        var lift: Float = 0, push = V3(), twist = V3(), shaking: Float = 0, contacts = 0
        var squeeze = SIMD4<Float>()
        for i in 0..<4 { squeeze[i] = wheels[i].travel }
        let bar = V2(squeeze.x - squeeze.y, squeeze.z - squeeze.w) * s.bar
        var press = SIMD4<Float>()
        var normals = (V3(), V3(), V3(), V3()), heads = (V3(), V3(), V3(), V3())
        func set(_ t: inout (V3, V3, V3, V3), _ i: Int, _ v: V3) { switch i { case 0: t.0 = v; case 1: t.1 = v; case 2: t.2 = v; default: t.3 = v } }
        func get(_ t: (V3, V3, V3, V3), _ i: Int) -> V3 { switch i { case 0: return t.0; case 1: return t.1; case 2: return t.2; default: return t.3 } }
        for i in 0..<4 {
            var w = wheels[i]
            let end = i / 2, left: Float = i % 2 == 0 ? 1 : -1
            let arm = q.act(hub(i) + V3(0, 0, w.travel) - s.middle), at = pose.at + arm
            let mount = simd_dot(velocity + simd_cross(turning, arm), U)
            let c = cos(w.steer), n = sin(w.steer), head = F * c + R * n
            let flat = simd_normalize(V2(head.x, head.y)), beside = V2(flat.y, -flat.x)
            let p = V2(at.x, at.y), h0 = ground.height(p)
            w.surface = ground.surface(p)
            var normal = ground.normal(p)
            if !(normal.z > 0.9) { normal = V3(0, 0, 1) }
            let tex = Self.texture(w.surface)
            let bump = tex.bump * (Self.noise(p * 7.3) * 0.65 + Self.noise(p * 2.9 + V2(9, 4)) * 0.9)
            shaking += tex.bump * min(pace, 20) * 12
            let R0 = s.radius + rubber

            // Pressed on the flat, and against any step in front, behind or beside.
            var force = V3()
            let far = s.radius * 0.93, slope = -simd_dot(normal.plan, flat) / normal.z * far
            let fore = ground.height(p + flat * far), aft = ground.height(p - flat * far)
            let stepped = fore - h0 - slope > 0.05 || aft - h0 + slope > 0.05 || h0 - fore + slope > 0.05 || h0 - aft - slope > 0.05
            let under = stepped ? h0 : h0 * 0.5 + (fore + aft) * 0.25                  // rubber lies over small ripples
            let deep = R0 - (at.z - under - bump) * normal.z
            if deep > 0 { force += normal * simd_clamp(s.tyreSpring * deep - s.tyreDamper * w.lift, 0, 26_000) }
            for (d, h1) in stepped ? [(far, fore), (-far, aft)] : [] {
                guard h1 - h0 - slope * d / far > 0.05 else { continue }                // a step, not just a hill
                var lo: Float = 0, hi = d, top = h1
                for _ in 0..<5 { let m = (lo + hi) / 2, h = ground.height(p + flat * m); if h - h0 - slope * m / far > 0.03 { hi = m; top = h } else { lo = m } }
                let up = max(at.z - top, 0.02), len = (hi * hi + up * up).squareRoot(), in_ = R0 - len
                if in_ > 0 {
                    let away = V3(-flat.x * hi, -flat.y * hi, up) / len
                    force += away * min(s.tyreSpring * in_, 24_000)
                    if pace > 1.5, w.shake <= 0 { w.shake = 0.35; onKerb?(min(abs(speed), pace) * abs(hi) / len * 0.6, i) }
                }
            }
            for d in [Float(0.10), -0.10] {
                let h1 = ground.height(p + beside * d)
                guard h1 - h0 > 0.05, h1 < at.z else { continue }
                var lo: Float = 0, hi = d
                for _ in 0..<4 { let m = (lo + hi) / 2; if ground.height(p + beside * m) - h0 > 0.03 { hi = m } else { lo = m } }
                let across = simd_dot(velocity + simd_cross(turning, arm), V3(beside.x, beside.y, 0)) * (d > 0 ? 1 : -1)
                let f = simd_clamp(90_000 * (0.10 - abs(hi)) + 1500 * max(across, 0), 0, 9_000)
                force -= V3(beside.x, beside.y, 0) * (d > 0 ? f : -f)
            }
            w.shake -= dt

            // The spring, the damper, the bar, and rubber at both ends.
            let give = w.lift - mount
            var spring = rest[end] + s.spring[end] * w.travel + (give > 0 ? s.bump[end] : s.rebound[end]) * give + left * bar[end]
            if w.travel > s.travel.x { let e = w.travel - s.travel.x; spring += 130_000 * e + 1_800_000 * e * e + 2500 * give }
            if w.travel < -s.travel.y { let e = -s.travel.y - w.travel; spring -= 90_000 * e - 1500 * give }
            spring = simd_clamp(spring, -9_000, 42_000)
            // Links: the road's sideways push leans on the arm as well as the spring.
            let link = simd_clamp(-w.push.y * (-left) * s.centre / (s.track / 2) + (end == 0 ? -w.push.x : w.push.x) * s.dive, -3000, 3000)
            let straight = simd_dot(force, U)
            w.lift += ((straight - spring - link) / s.hub - Self.g * U.z) * dt
            w.travel += (w.lift - mount) * dt
            w.travel = simd_clamp(w.travel, -s.travel.y - 0.05, s.travel.x + 0.07)
            lift += spring + link
            twist += simd_cross(arm, U * (spring + link))
            let rest = force - U * straight
            push += rest
            twist += simd_cross(arm, rest)

            w.load = max(0, straight)
            w.touching = w.load > 40
            if w.touching { contacts += 1 }
            press[i] = w.load
            w.ground = V3(at.x, at.y, h0)
            let along = head - normal * simd_dot(head, normal)
            set(&normals, i, normal); set(&heads, i, simd_normalize(along))
            wheels[i] = w
        }

        // Engine, gearbox, wheels, tyres: twice as fine, for they are light and stiff.
        let h = dt / 2
        var grips = SIMD4<Float>(), across = SIMD4<Float>(), forth = SIMD4<Float>()
        for i in 0..<4 {
            let w = wheels[i], t = get(heads, i), n = get(normals, i), arm = w.ground - pose.at
            let v = velocity + simd_cross(turning, arm)
            forth[i] = simd_dot(v, t); across[i] = simd_dot(v, simd_cross(t, n))
            let usual = s.mass * Self.g / 4
            grips[i] = s.grip * Self.grip(w.surface, wet: wet) * simd_clamp(1 + s.sag * (1 - press[i] / usual), 0.72, 1.12) * press[i]
        }
        for _ in 0..<2 { spin(h, forth, across, grips, press) }
        for i in 0..<4 {
            let w = wheels[i], t = get(heads, i), n = get(normals, i), f = t * w.push.x + simd_cross(t, n) * w.push.y
            push += f
            twist += simd_cross(w.ground - pose.at, f)
        }

        // Air, and the steadying hand.
        push -= velocity * pace * 0.5 * 1.22 * s.drag
        // Bushes brush past: they take some of the speed and stop nobody.
        if pace > 0.2 {
            let k = (ground.leaves(pose.at.plan + F.plan * 1.7) + ground.leaves(pose.at.plan) + ground.leaves(pose.at.plan - F.plan * 1.7)) / 3
            if k > 0.01 { let d = velocity / pace; push -= V3(d.x, d.y, 0) * s.mass * k * min(1, pace * 0.5) * (0.9 + 0.13 * pace) }
            brushed = k
        } else { brushed = 0 }
        let rough_ = simd_clamp(shaking / 4, 0, 1)
        rough += (rough_ - rough) * min(1, dt * 6)
        steadyHand(dt, contacts, U, F, &twist)
        let g = V3(0, 0, -Self.g), hard = simd_dot(push, U)
        velocity += (g + U * ((lift + hard) / sprung) + (push - U * hard) / s.mass) * dt
        turning += turn(twist, q) * dt
        if contacts == 0 { turning *= exp(-dt * 0.8) }

        // In the air, and down again.
        if contacts == 0 { air += dt; fall = -velocity.z } else {
            if air > 0.12 { onLanding?(max(fall, 0)) }
            air = 0
        }
        sinceHit += dt
    }

    /// Torque through the driveline, tyres that bend before they slide.
    private func spin(_ dt: Float, _ forth: SIMD4<Float>, _ across: SIMD4<Float>, _ grips: SIMD4<Float>, _ press: SIMD4<Float>) {
        let s = spec, r = s.radius, I = s.wheelInertia
        // The engine: pulls, drags, and keeps itself turning.
        let on = occupied, revs = engine * 30 / .pi
        var gas = on ? pedal * cut : 0
        if revs > s.red { gas = 0 }
        if shiftLeft > 0 { gas *= 0.1 }
        let full = curve(revs), drag = 9 + 0.050 * engine
        var made = full * gas - drag * (1 - gas)
        if on { made += simd_clamp((s.idle * .pi / 30 - engine) * 4, 0, 90) } else if engine < 1 { made = 0 }
        load += (gas * min(1, full / 150) - load) * min(1, dt * 14)
        // The clutch bites as the engine comes up, lets go for a change of gear, a handbrake, or a stop.
        let G = ratio(gear)
        var bite = 340 * smooth(s.idle * 1.04, 2300, revs) * (1 - smooth(0.2, 0.5, hand))
        if shiftLeft > 0 { bite = 0 } else { bite *= smooth(0, 0.16, sinceShift) * 0.9 + 0.1 }
        let axle = (wheels[2].speed + wheels[3].speed) / 2, pull = -(wheels[2].push.x + wheels[3].push.x) * r
        let gap = (engine + dt * made / s.flywheel) - (axle + dt * pull / (2 * I)) * G
        let through = simd_clamp(gap / (dt * (1 / s.flywheel + G * G / (2 * I)) + 1 / 45), -bite, bite)
        engine = max(0, engine + (made - through) / s.flywheel * dt)
        if shiftLeft > 0 { engine += (max(abs(axle * G), s.idle * .pi / 30) - engine) * min(1, dt * 16) }
        let out = through * G * (through * G * axle > 0 ? s.passed : 1)
        let hold = s.lock + abs(out) * 0.12
        let diff = simd_clamp((wheels[2].speed - wheels[3].speed) / (dt * 2 / I + 1 / 60), -hold, hold)

        for i in 0..<4 {
            var w = wheels[i]
            var turn = i < 2 ? 0 : out / 2 + (i == 2 ? -diff : diff)
            turn -= w.push.x * r
            // Brakes hold; they never push.
            var pads = s.brakes / 2 * (i < 2 ? s.bias : 1 - s.bias) * stop * w.hold
            if i > 1 { pads += s.handbrake * hand }
            pads += s.roll * Self.texture(w.surface).drag * press[i] * r
            var speed = w.speed + turn / I * dt
            let most = pads / I * dt
            speed = abs(speed) <= most ? 0 : speed - (speed > 0 ? most : -most)
            w.speed = simd_clamp(speed, -260, 260)

            // The tyre: bends with the slip, lets go of the bend as it rolls. At a stand the bend is what holds the car on a hill.
            let peak = V2(s.peak.x, s.peak.y * (i < 2 ? 1 : s.rearPeak)), roll = abs(w.speed) * r
            let slip = V2(w.speed * r - forth[i], -across[i]), sliding = simd_length(slip)
            w.bend = (w.bend + slip * dt) / (V2(1, 1) + dt * roll / s.relax)
            let most_ = s.relax * peak
            var b = w.bend / most_
            let size = simd_length(b)
            if size > 1 { b /= size; w.bend /= size }
            let over = simd_length(slip / peak) / max(roll, 1)
            w.slip = press[i] > 40 ? over : 0
            let k = min(size, 1), f = sin(1.4 * atan(2.08 * k)) * (1 - (1 - s.slide) * smooth(1.2, 4.5, over))
            var way = k > 1e-5 ? b / k : V2()
            let gone = smooth(1.5, 5, over)
            if gone > 0, sliding > 0.01 { way = simd_mix(way, slip / sliding, V2(repeating: gone)); let l = simd_length(way); if l > 1e-4 { way /= l } }
            var push = way * f * grips[i]
            let slow = 1 - smooth(0.3, 2.5, sqrt(forth[i] * forth[i] + across[i] * across[i]))
            if slow > 0 { push += slip * V2(w.speed == 0 ? 4200 : 900, 4200) * slow }
            let l = simd_length(push)
            if l > grips[i] { push *= grips[i] / l }
            w.push = push
            w.along = slip.x; w.across = -slip.y

            // Pads that let go before the wheel stops turning.
            let lead = forth[i] >= 0 ? -slip.x : slip.x, going = abs(forth[i])
            let grab = simd_clamp((lead / max(going, 1) / s.peak.x - 0.85) / 0.7, 0, 1) * smooth(1.5, 4, going) * help.brakes
            w.hold += simd_clamp((1 - grab) - w.hold, -dt * 40, dt * 12)
            w.turned += w.speed * dt
            if abs(w.turned) > 600 { let t = Float.pi * 2 * (w.turned / (.pi * 2)).rounded(.towardZero); w.turned -= t; lastWheels[i].y -= t }
            let film: Float = w.surface == .grass || w.surface == .boards ? 0.3 : 1
            w.spray = press[i] > 40 ? wet * film * simd_clamp(smooth(3, 26, going) + smooth(1, 9, abs(slip.x)) * 0.7 + smooth(2, 9, abs(across[i])) * 0.4, 0, 1) : 0
            wheels[i] = w
        }
        // Too much foot on a wet road: ease the engine, not all the way.
        let meant = smooth(0.10, 0.25, abs(slide)) * smooth(0.5, 0.8, pedal)      // a slide with the foot down is no accident
        let wild = max(slipOf(2, forth[2]), slipOf(3, forth[3])), goal = 1 - help.traction * (1 - 0.65 * meant) * simd_clamp((wild - 1.0) / 1.6, 0, 1) * (hand > 0.2 ? 0.3 : 1)
        cut += simd_clamp(goal - cut, -dt * 14, dt * 3.5)
    }
    private func slipOf(_ i: Int, _ v: Float) -> Float { let w = wheels[i]; return w.load > 40 ? abs(w.speed * spec.radius - v) / max(abs(v), 2.2) / spec.peak.x : 1.5 }
    private func ratio(_ g: Int) -> Float { g < 0 ? -spec.back * spec.final : spec.gears[max(g, 1) - 1] * spec.final }
    private func curve(_ rpm: Float) -> Float {
        let t = spec.torque
        guard let i = t.firstIndex(where: { $0.x > rpm }) else { return 0 }
        guard i > 0 else { return t[0].y }
        let a = t[i - 1], b = t[i]
        return a.y + (b.y - a.y) * (rpm - a.x) / (b.x - a.x)
    }
    /// The gear for a steady speed.
    private func pick(_ v: Float) -> Int {
        for g in 1..<spec.gears.count where v / spec.radius * ratio(g) * 30 / .pi < 3300 { return g }
        return spec.gears.count
    }

    // MARK: the driver's hands and feet

    /// From thumbs to pedals, gears and road wheels.
    private func drive(_ dt: Float, _ side: Float) {
        let s = spec, c = occupied ? controls : Controls(handbrake: 1), v = abs(speed)
        func num(_ x: Float, _ lo: Float) -> Float { x.isFinite ? simd_clamp(x, lo, 1) : 0 }
        let gas = num(c.throttle, 0), stopping = num(c.brake, 0)

        // Brake at a stand becomes reverse; throttle in reverse brakes, then goes.
        if backing { if (gas > 0.1 && speed > -0.6) || speed > 1.5 { backing = false; backWait = 0; gear = 1; sinceShift = 0; onShift?(1) } }
        else if anew, stopping > 0.1, gas < 0.1, v < 0.4, c.handbrake < 0.5 { backWait += dt; if backWait > 0.22 { backing = true; gear = -1; sinceShift = 0; onShift?(-1) } }
        else { backWait = 0 }
        // Whoever brakes to a stand goes on standing. Reverse is asked for by a foot that has been off the pedal while the car stood.
        if v > 0.5 || c.handbrake > 0.5 { anew = false } else if stopping < 0.05, v < 0.4 { anew = true }
        if backing, c.handbrake > 0.5, v < 0.4 { backing = false; backWait = 0; gear = 1; sinceShift = 0; onShift?(1) }
        var foot = backing ? stopping : gas, brake = backing ? gas : stopping
        if backing { foot *= 0.75 * (1 - smooth(7, 9.5, -speed)) }
        // On the engine's side a foot moves quickly but not at once; so do the brakes.
        pedal += simd_clamp(foot - pedal, -dt * 9, dt * 5.5)
        if v < 0.45, foot < 0.03 { brake = max(brake, 0.4) }      // it waits for you, on any hill
        mood += (pedal - mood) * min(1, dt * (pedal > 0.9 ? 8 : 2.2))       // the gearbox listens to what you mean, not to every twitch
        stop += simd_clamp(brake - stop, -dt * 12, dt * 8)
        hand += simd_clamp(num(c.handbrake, 0) - hand, -dt * 9, dt * 12)
        sinceHand = hand > 0.2 ? 0 : sinceHand + dt
        pulled = hand > 0.2 ? pulled + dt : 0
        braking = occupied && (backing ? gas : stopping) > 0.04
        reversing = backing && occupied

        // Gears.
        sinceShift += dt
        if shiftLeft > 0 { shiftLeft -= dt; if shiftLeft <= 0 { sinceShift = 0 } }
        else if !backing, sinceShift > 0.45, hand < 0.2 {
            let revs = speed / s.radius * ratio(gear) * 30 / .pi, turns = engine * 30 / .pi
            let mean = pedal > 0.9 ? pedal : mood, up = 2350 + (s.red - 400 - 2350) * pow(mean, 1.3), down = 1250 + 2350 * mean * mean
            let leaning = abs(aside) > 4.5 || abs(slide) > 0.2
            if gear < s.gears.count, revs > up, !leaning || turns > s.red - 250 { change(gear + 1) }
            else if sinceShift > (pedal > 0.9 ? 0.45 : 1.4) {
                // Straight to the right one, but never into first in the middle of a bend.
                var g = gear, r = revs
                while g > 1, r < (leaning && g < 3 ? 1150 : down) {
                    let next = r * ratio(g - 1) / ratio(g)
                    if next > up * 0.86 { break }
                    g -= 1; r = next
                }
                if g != gear { change(g) }
            }
        }

        // Steering. The thumb asks for a bend; how sharp depends on what the tyres could hold at this speed.
        let ask = num(c.steer, -1), quick: Float = ask * thumb < 0 || abs(ask) < abs(thumb) ? 7.0 - 2.0 * smooth(10, 30, v) : 5.0 - 2.2 * smooth(8, 30, v)
        thumb += simd_clamp(ask - thumb, -dt * quick, dt * quick)
        let hold = s.grip * Self.grip(wheels[0].surface, wet: wet) * Self.g
        let sharp = min(tan(s.steer) / s.wheelbase, hold * 1.02 / max(v * v, 1)), extra = 0.055 * smooth(4, 14, v)
        var goal = atan(s.wheelbase * sharp * thumb) + extra * thumb
        // Help: front wheels turn toward where the car is really going when the tail steps out.
        var help_: Float = 0
        if speed > 3 {
            let tail = side + (s.axle + s.wheelbase - s.middle.y) * turning.z, drift = atan2(tail, speed), free: Float = 0.10
            let extra = abs(drift) > free ? drift - (drift > 0 ? free : -free) : 0
            let want = thumb * speed * sharp, over = yawRate - want
            let spun = max(abs(yawRate) - abs(want), 0) > 0 || yawRate * want < 0 ? over : 0
            help_ = (extra * 0.95 - spun * 0.085) * help.steering * smooth(4, 9, speed) * (hand > 0.2 ? 0.25 : 1)
        }
        // A blow that folds the car takes the wheel out of Jules's hands for a moment: nobody catches a slide in the middle of a crash, and their arms would fly across the picture.
        if folding || metal?.awake == true { shaken = 1.3 } else if shaken > 0 { shaken = max(0, shaken - dt) }
        if shaken > 0 { help_ *= max(0, 1 - shaken) }
        aid += (help_ - aid) * min(1, dt * 22)
        goal = simd_clamp(goal + aid, -s.steer, s.steer)
        if hand > 0.2 { goal = simd_mix(goal, atan(tan(s.steer * 0.8) * thumb), 0.6) }
        road += simd_clamp((goal - road) * min(1, dt * 30), -dt * 5.5, dt * 5.5)
        for i in 0..<2 { wheels[i].steer = ackermann(i) }
    }
    private func ackermann(_ i: Int) -> Float {
        let t = tan(road)
        guard abs(t) > 1e-4 else { return road }
        let turn = spec.wheelbase / t, out = turn + (i == 0 ? 1 : -1) * spec.track / 2 * 0.7     // the left wheel is outside in a right turn
        return atan(spec.wheelbase / out)
    }
    private func change(_ g: Int) {
        gear = g
        shiftLeft = spec.shift
        sinceShift = 0
        onShift?(g)
    }

    /// Small forces no real car has: enough to forgive a thumb, too little to notice.
    private func steadyHand(_ dt: Float, _ contacts: Int, _ U: V3, _ F: V3, _ twist: inout V3) {
        let I = spec.inertia.z
        if contacts > 2, speed > 5, occupied {
            let hold = spec.grip * Self.grip(wheels[2].surface, wet: wet) * Self.g * 1.12
            let most = hold / speed, over = abs(yawRate) > most ? yawRate - (yawRate > 0 ? most : -most) : 0
            let free = 0.14 + 0.26 * smooth(0.4, 0.8, pedal), off = abs(slide) > free ? slide - (slide > 0 ? free : -free) : 0      // a slide on the throttle is meant
            // Tail out to the left while turning right: slide is to the left, turning is to the right. Push the nose back toward the way it goes.
            let ease = smooth(0, 0.35, sinceHand) * help.stability * smooth(4, 9, speed)
            // And the nose should not swing faster than the path bends: that is what makes a quick car feel nervous.
            let swing = (yawRate - aside / speed) * 3.0 * smooth(12, 30, speed)
            twist.z += simd_clamp(over * 4.0 - off * 4.0 + swing, -4.5, 4.5) * I * ease
        }
        // The handbrake turns the car, as everyone expects it to.
        if hand > 0.3, contacts > 2, abs(thumb) > 0.2, simd_length(velocity) > 2.5, yawRate * (thumb > 0 ? 1 : -1) < 2.2 { twist.z -= thumb * smooth(0.35, 0.8, pulled) * 1.6 * I }
        // Leaning too far, or lying on its side: come back.
        let lean = simd_cross(U, V3(0, 0, 1)), far = 1 - U.z
        if far > 0.06 {
            twist += lean * smooth(0.06, 0.4, far) * spec.inertia.y * 7 - (turning - V3(0, 0, turning.z)) * spec.inertia.y * 0.8
        }
        if U.z < 0.6, contacts < 3, simd_length(velocity) < 4 { tipped += dt } else if U.z > 0.85 { tipped = 0 }
        if tipped > 0.6 {
            var way = lean
            if simd_length(way) < 0.15 { way = F }
            twist += simd_normalize(way) * spec.inertia.y * 34 - turning * spec.inertia.y * 5
        }
    }

    // MARK: running into things

    /// Move, then get out of whatever was run into.
    private func settle(_ ground: Ground) {
        let dt = Self.tick, s = spec
        if let metal, metal.awake {                      // the metal has the car: tell it what wheels, weight and wind did, and it moves by itself
            floor(ground)
            metal.push(velocity - metal.velocity, turning - metal.turning)
            still = 0
            return
        }
        if tipped > 0.6, velocity.z < 1.2, pose.at.z < ground.height(pose.at.plan) + 1.0 { velocity.z += 14 * dt }
        pose.at += velocity * dt
        let w = turning * dt, a = simd_length(w)
        if a > 1e-9 { pose.q = simd_normalize(simd_quatf(angle: a, axis: w / a) * pose.q) }
        walls(ground)
        floor(ground)

        // Never anything stupid: if the numbers go wrong, go back to where they were right.
        let fine = pose.at.x.isFinite && pose.at.y.isFinite && pose.at.z.isFinite && pose.q.vector.x.isFinite && simd_length(velocity) < 120 && simd_length(turning) < 40
        if !fine || pose.at.z < ground.height(pose.at.plan) - 2 {
            rescues += 1
            pose = safe
            velocity = V3(); turning = V3()
            for i in 0..<4 { let f = wheels[i].surface; wheels[i] = Wheel(); wheels[i].surface = f }
            engine = s.idle * .pi / 30
            return
        }
        sinceSafe += dt
        if sinceSafe > 0.5, grounded == 4 { sinceSafe = 0; safe = pose }

        // Parked is parked.
        let quiet = simd_length_squared(velocity) < 0.0025 && simd_length_squared(turning) < 0.0016 && !(occupied && controls.throttle > 0.02) && !(backing && controls.brake > 0.1) && grounded > 2 && tipped == 0
        still = quiet ? still + dt : 0
        if still > 0.7 { asleep = true; velocity = V3(); turning = V3(); for i in 0..<4 { wheels[i].speed = 0; wheels[i].lift = 0 } }
    }

    private struct Touch { var at: V3, n: V3, mass: Float, goal: Float, sum: Float = 0, rub: Float = 0 }

    private func inverseMass(_ r: V3, _ n: V3) -> Float { 1 / spec.mass + simd_dot(simd_cross(turn(simd_cross(r, n), pose.q), r), n) }

    private func walls(_ ground: Ground) {
        room -= (simd_length(velocity) + abs(turning.z) * 2.6) * Self.tick
        scrape *= 0.985
        guard room <= 0 else { return }
        let q = pose.q, r = Self.disc, long = spec.body.y / 2 - spec.body.x / 2
        func spot(_ p: V2) -> V2 { let v = pose.at + q.act(V3(p.x, p.y, 0.48) - spec.middle); return V2(v.x, v.y) }
        // Three looks along the spine say which parts of the outline can be near anything.
        let spine = [V2(0, -long), V2(0, 0), V2(0, long)]
        var near = V3()
        for i in 0..<3 { near[i] = ground.clear(spot(spine[i])).distance }
        var free = Float.infinity, hits: [(p: V2, away: V2, deep: Float)] = []
        for p in rings {
            var least: Float = 0
            for i in 0..<3 { least = max(least, near[i] - simd_distance(p, spine[i])) }
            if least > r + 0.02 { free = min(free, least - r); continue }
            let c = ground.clear(spot(p))
            free = min(free, c.distance - r)
            if c.distance < r, simd_length_squared(c.away) > 0.25 { hits.append((p, simd_normalize(c.away), r - c.distance)) }
        }
        room = max(0, free - 0.02)
        guard !hits.isEmpty else { loose = nil; return }
        if let metal, smash != nil {
            let hard = hits.reduce(Float(0)) { max($0, -simd_dot(velocity + simd_cross(turning, V3(spot($1.p).x, spot($1.p).y, pose.at.z) - pose.at), V3($1.away.x, $1.away.y, 0))) }
            if hard > Smash.from { fold(metal, hard); return }
        }

        if working(ground, hits.map(\.away)) { return }

        // Out of the wall, deepest first.
        var moved = V2()
        for _ in 0..<4 {
            var worst: Float = 0.002, way = V2()
            for h in hits { let d = h.deep - simd_dot(moved, h.away); if d > worst { worst = d; way = h.away * (d - 0.001) } }
            if way == V2() { break }
            moved += way
        }
        // A car with metal never meets a wall fast without folding, so whatever is deeper than a tick can bring it was left behind by a crash: it eases out, and up the slope if there is one.
        let l = simd_length(moved), most: Float = smash == nil ? 0.3 : 0.012, foot = pose.at.plan
        if l > most { moved *= most / l }
        pose.at += V3(moved.x, moved.y, 0)
        if l > most { pose.at.z += simd_clamp(ground.height(pose.at.plan) - ground.height(foot), 0, most) }

        // Then the blow. Metal folds: the harder the hit, the less comes back.
        var touches: [Touch] = []
        for h in hits {
            let n = V3(h.away.x, h.away.y, 0), c = spot(h.p) - h.away * r, at = V3(c.x, c.y, pose.at.z - 0.04), arm = at - pose.at
            let into = -simd_dot(velocity + simd_cross(turning, arm), n)
            touches.append(Touch(at: at, n: n, mass: 1 / inverseMass(arm, n), goal: into > 0.6 ? into * (0.05 + 0.20 * exp(-into / 3)) : 0))
        }
        let before = velocity
        for _ in 0..<6 {
            for i in touches.indices {
                let t = touches[i], arm = t.at - pose.at
                var v = velocity + simd_cross(turning, arm)
                let j = max(0, t.sum + (t.goal - simd_dot(v, t.n)) * t.mass) - t.sum
                touches[i].sum += j
                shove(t.n * j, arm)
                v = velocity + simd_cross(turning, arm)
                let side = V3(-t.n.y, t.n.x, 0), most = 0.24 * touches[i].sum
                let k = simd_clamp(t.rub - simd_dot(v, side) / inverseMass(arm, side), -most, most) - t.rub
                touches[i].rub += k
                shove(side * k, arm)
            }
        }
        turning.z = simd_clamp(turning.z, -3.6, 3.6)
        let hardest = touches.max { $0.sum < $1.sum }!, blow = simd_length(velocity - before)
        let along = V3(-hardest.n.y, hardest.n.x, 0)
        if hardest.sum > 0 { scrape = max(scrape, abs(simd_dot(velocity + simd_cross(turning, hardest.at - pose.at), along))) }
        if blow > 0.35, sinceHit > 0.09 { sinceHit = 0; onImpact?(blow, hardest.at) }
    }
    /// A crash can leave something thin between two points of the bent outline (a railing, the corner of a house). They then push against each other for good, and no pedal gets the car away.
    /// Whoever tries anyway works it loose: over to the nearest place where it is free, never to the other side of what it hit.
    private var tried: Float = 0, loose: (by: V2, turn: Float, left: Float)?
    private func working(_ ground: Ground, _ away: [V2]) -> Bool {
        guard let metal, metal.version > 0, smash != nil, occupied, controls.throttle > 0.2 || controls.brake > 0.2 else { tried = 0; loose = nil; return false }
        if let l = loose {
            let k = min(l.left, Self.tick * 0.9), share = k / max(simd_length(l.by), 0.05), foot = pose.at.plan
            pose.at += V3(l.by.x * share, l.by.y * share, 0)
            pose.at.z += ground.height(pose.at.plan) - ground.height(foot)
            pose.q = simd_normalize(simd_quatf(angle: l.turn * share, axis: V3(0, 0, 1)) * pose.q)
            velocity *= 0.95; turning *= 0.95
            loose = l.left > k ? (l.by, l.turn, l.left - k) : nil
            return true
        }
        let pinched = away.contains { a in away.contains { simd_dot(simd_normalize(a), simd_normalize($0)) < -0.1 } }
        tried = pinched && simd_length(velocity) < 0.25 ? tried + Self.tick : 0
        guard tried > 0.6 else { return false }
        tried = 0
        let r = Self.disc + 0.01, here = pose.at.plan
        for far in stride(from: Float(0.05), through: 3, by: 0.1) { for w in [Float(0), 0.08, -0.08, 0.2, -0.2, 0.4, -0.4] { for i in 0..<16 {
            let a = Float(i) * .pi / 8, by = V2(cos(a), sin(a)) * far, q = simd_quatf(angle: w, axis: V3(0, 0, 1)) * pose.q
            func free(_ p: V2, _ least: Float) -> Bool { ground.clear(p).distance >= least }
            guard free(here + by, 0.5), stride(from: Float(0.25), to: far, by: 0.25).allSatisfy({ free(here + by * ($0 / far), 0.3) }), rings.allSatisfy({ let v = q.act(V3($0.x, $0.y, 0.48) - spec.middle); return free(here + by + V2(v.x, v.y), r) }) else { continue }
            loose = (by, w, far)
            return true
        } } }
        return false
    }
    /// Hard enough to bend it: from where it was a tick ago the metal takes over.
    private var folding = false, shaken: Float = 0
    private var blow = (from: V3(), told: false, t: Float(0))
    func fold(_ metal: Crush, _ hard: Float) {
        guard !metal.awake else { return }
        wake(); folding = true; room = 0
        blow = (velocity, true, 0)
        sinceHit = 0; onImpact?(hard, pose.at)
        pose = last
        metal.wake(at: pose.at, pose.q, velocity: velocity, turning: turning, hard: hard)
    }
    /// The outline of the bent car, or of the new one.
    func fit() {
        rings = Self.outline(spec).map { $0 + (metal?.pushed($0) ?? V2()) }
        trim = metal?.shorter ?? V2()
    }
    /// A whole car again.
    func mend() { metal?.mend(); folding = false; blow.told = true; fit(); wake() }
    /// How much shorter it has become, in front and behind.
    private var trim = V2()
    /// What the metal says the car is doing now.
    private func back(_ metal: Crush) {
        if metal.awake, !folding { blow = (velocity, false, 0); wake() }
        blow.t += Self.tick
        if !blow.told, blow.t > 0.03 || !metal.awake { blow.told = true; let k = simd_length(metal.velocity - blow.from); if k > 0.35 { sinceHit = 0; onImpact?(k * 1.6, metal.struckAt) } }
        folding = metal.awake
        pose = Pose(at: metal.place, q: metal.pose)
        velocity = metal.velocity; turning = metal.turning
        room = 0
        if !metal.awake { fit() }
    }
    private func shove(_ j: V3, _ arm: V3) {
        velocity += j / spec.mass
        turning += turn(simd_cross(arm, j), pose.q)
    }

    /// The body itself on the ground: a kerb under the sill, a bad landing, lying on the roof.
    private func floor(_ ground: Ground) {
        let U = pose.q.act(V3(0, 0, 1)), base = max(max(wheels[0].ground.z, wheels[1].ground.z), max(wheels[2].ground.z, wheels[3].ground.z)), h = spec.body / 2
        let corners = U.z > 0.8 ? 4 : 8
        for i in 0..<corners {
            let x: Float = i & 1 == 0 ? h.x - 0.08 : 0.08 - h.x, y: Float = i & 2 == 0 ? h.y - 0.1 : 0.1 - h.y
            let arm = pose.q.act(V3(i < 4 ? x : x * 0.72, i < 4 ? y : y * 0.45, i < 4 ? spec.belly + 0.05 : spec.body.z) - spec.middle), at = pose.at + arm
            guard at.z < base + 0.4 else { continue }
            let deep = ground.height(at.plan) - at.z
            guard deep > 0 else { continue }
            let n = V3(0, 0, 1), v = velocity + simd_cross(turning, arm), down = -v.z
            let j = max(0, (down + min(deep * 8, 0.8)) / inverseMass(arm, n))
            shove(n * j, arm)
            let flat = V3(v.x, v.y, 0), l = simd_length(flat)
            if l > 0.01 { shove(flat / -l * min(j * 0.4, l / inverseMass(arm, flat / l)), arm) }
            if down > 1.2, sinceHit > 0.15 { sinceHit = 0; onImpact?(down * 0.5, at) }
        }
    }

    /// Against another box. Both are moved apart and share the blow; returns its strength in N s, 0 if they do not touch.
    @discardableResult func hit(_ o: inout Mover) -> Float {
        let foot = pose.at - pose.q.act(spec.middle)
        guard o.at.z < foot.z + spec.body.z, o.at.z + o.half.z * 2 > foot.z + 0.1 else { return 0 }
        let f = pose.q.act(V3(0, -1, 0)), a1 = simd_normalize(V2(f.x, f.y)), a0 = V2(a1.y, -a1.x), b1 = V2(sin(o.yaw), cos(o.yaw)), b0 = V2(b1.y, -b1.x)
        if o.soft, let metal, metal.awake { return 0 }
        let ha = V2(spec.body.x, spec.body.y - trim.x - trim.y) / 2, hb = V2(o.half.x, o.half.y), ca = trim == V2() ? foot.plan : foot.plan + a1 * (trim.y - trim.x) / 2, cb = o.at.plan, d = ca - cb
        let v = velocity - o.velocity
        // The way out that is shortest, counting that a fast one has gone deeper than it looks.
        var best = Float.infinity, out = V2(), deep: Float = 0
        for n in [a0, a1, b0, b1] {
            let ra = abs(simd_dot(a0, n)) * ha.x + abs(simd_dot(a1, n)) * ha.y, rb = abs(simd_dot(b0, n)) * hb.x + abs(simd_dot(b1, n)) * hb.y
            let c = simd_dot(d, n), in_ = ra + rb - abs(c)
            if in_ <= 0 { return 0 }
            let way = c < 0 ? -n : n, score = in_ + max(0, simd_dot(V2(v.x, v.y), way)) * 0.02
            if score < best { best = score; out = way; deep = in_ }
        }
        if o.soft, smash != nil, -simd_dot(V2(v.x, v.y), out) > Smash.from { return 0 }
        // Where: the corners of each that are inside the other, or the middle of them.
        var sum = V2(), n: Float = 0
        for i in 0..<4 {
            let s = V2(i & 1 == 0 ? 1 : -1, i & 2 == 0 ? 1 : -1)
            let p = ca + a0 * s.x * ha.x + a1 * s.y * ha.y, e = p - cb
            if abs(simd_dot(e, b0)) < hb.x + 0.02, abs(simd_dot(e, b1)) < hb.y + 0.02 { sum += p; n += 1 }
            let r = cb + b0 * s.x * hb.x + b1 * s.y * hb.y, g = r - ca
            if abs(simd_dot(g, a0)) < ha.x + 0.02, abs(simd_dot(g, a1)) < ha.y + 0.02 { sum += r; n += 1 }
        }
        let p = n > 0 ? sum / n : (ca + cb) / 2
        wake()
        let share = o.mass / (o.mass + spec.mass), most = min(deep, o.soft && (trim != V2() || o.trimmed) ? 0.004 : 0.25)
        pose.at += V3(out.x, out.y, 0) * most * share
        o.at -= V3(out.x, out.y, 0) * most * (1 - share)

        let N = V3(out.x, out.y, 0), at = V3(p.x, p.y, pose.at.z - 0.04), arm = at - pose.at, far = at - V3(cb.x, cb.y, at.z)
        let I = o.mass * (hb.x * hb.x + hb.y * hb.y) / 3
        func other(_ n: V3) -> Float { let c = simd_cross(far, n).z; return 1 / o.mass + c * c / I }
        func gap() -> V3 { velocity + simd_cross(turning, arm) - o.velocity - simd_cross(V3(0, 0, -o.spin), far) }
        let into = -simd_dot(gap(), N)
        guard into > 0 else { return 0 }
        let j = into * (1.05 + 0.2 * exp(-into / 3)) / (inverseMass(arm, N) + other(N))
        func give(_ k: V3) { shove(k, arm); o.velocity -= k / o.mass; o.spin += simd_cross(far, k).z / I }
        give(N * j)
        let T = V3(-N.y, N.x, 0), k = simd_clamp(-simd_dot(gap(), T) / (inverseMass(arm, T) + other(T)), -0.3 * j, 0.3 * j)
        give(T * k)
        if o.mass < 120 { o.velocity.z += min(into, 14) * 0.16 }         // light things hop
        turning.z = simd_clamp(turning.z, -3.6, 3.6)
        o.spin = simd_clamp(o.spin, -14, 14)
        o.struck += j
        if j / spec.mass > 0.08, sinceHit > 0.09 { sinceHit = 0; onImpact?(j / spec.mass, at) }
        return j
    }
}

private extension SIMD3 where Scalar == Float { var plan: SIMD2<Float> { SIMD2(x, y) } }
private extension SIMD4 where Scalar == Float { var place: SIMD3<Float> { SIMD3(x, y, z) } }
