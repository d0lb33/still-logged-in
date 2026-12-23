import Foundation
import simd

func turnX(_ a: Float) -> simd_quatf { simd_quatf(angle: a, axis: V3(1, 0, 0)) }
func turnY(_ a: Float) -> simd_quatf { simd_quatf(angle: a, axis: V3(0, 1, 0)) }
func turnZ(_ a: Float) -> simd_quatf { simd_quatf(angle: a, axis: V3(0, 0, 1)) }
/// Repeatable chance: 0..<1.
func lifeChance(_ n: Int, _ k: Int = 0) -> Float { var x = UInt32(truncatingIfNeeded: n &* 7919 &+ k &* 104729) &* 747796405 &+ 2891336453; x = ((x >> ((x >> 28) + 4)) ^ x) &* 277803737; return Float((x >> 22) ^ x) / Float(UInt32.max) }
func nearAngle(_ a: Float) -> Float { a - 2 * .pi * (a / (2 * .pi)).rounded() }

/// How a cat holds itself, as plain numbers, so that one way can run over into another. Metres and radians; it looks along -Y, left is +X.
struct CatHold {
    var v: [Float]
    static var told = false
    enum K: Int { case lift, ahead, pitch, roll, arch, side, neck, head, turn, tip, tail, curl, sweep, wave, ears, breath, lf, lh = 20, rf = 24, rh = 28, count = 32 }          // each foot: x, y, z, how far it is bent
    subscript(_ k: K) -> Float { get { v[k.rawValue] } set { v[k.rawValue] = newValue } }
    mutating func foot(_ k: K, _ p: V3, _ bend: Float) { let i = k.rawValue; v[i] = p.x; v[i + 1] = p.y; v[i + 2] = p.z; v[i + 3] = bend }
    static let feet: [(K, Float, Bool)] = [(.lf, 1, true), (.rf, -1, true), (.lh, 1, false), (.rh, -1, false)]
    static func mix(_ a: CatHold, _ b: CatHold, _ t: Float) -> CatHold { CatHold(v: zip(a.v, b.v).map { $0 + ($1 - $0) * t }) }
    init(v: [Float]) { self.v = v }
    /// Standing, tail low.
    init() { v = Array(repeating: 0, count: K.count.rawValue); for (k, s, f) in Self.feet { foot(k, V3(s * (f ? 0.026 : 0.031), f ? -0.110 : 0.150, 0), 0) } }
    static let stand: CatHold = { var h = CatHold(); h[.lift] = 0.010; h[.neck] = -0.10; h[.head] = 0.10; h[.tail] = 0.10; h[.curl] = 0.02; return h }()
    static let sit: CatHold = {
        var h = CatHold(); h[.lift] = -0.156; h[.ahead] = -0.030; h[.pitch] = -1.18; h[.arch] = 0.125; h[.neck] = 0.98; h[.head] = 0.02; h[.tail] = 1.75; h[.curl] = 0; h[.sweep] = 0.56
        for (k, s, f) in feet { h.foot(k, f ? V3(s * 0.021, -0.088, 0) : V3(s * 0.047, -0.030, 0), f ? 0 : 1) }; return h
    }()
    /// Low, all four feet under it: under a car, watching.
    static let crouch: CatHold = {
        var h = CatHold(); h[.lift] = -0.108; h[.pitch] = -0.05; h[.arch] = 0.09; h[.neck] = -0.12; h[.head] = 0.10; h[.tail] = 0.28; h[.curl] = -0.05; h[.sweep] = 0.30
        for (k, s, f) in feet { h.foot(k, f ? V3(s * 0.030, -0.138, 0) : V3(s * 0.056, 0.060, 0), f ? 0.2 : 1) }; return h
    }()
    /// Leaning into a hand: the back rises, the tail stands up.
    static let lean: CatHold = { var h = stand; h[.arch] = 0.075; h[.lift] = 0.018; h[.neck] = 0.02; h[.head] = -0.22; h[.tail] = 1.85; h[.curl] = -0.03; h[.tip] = 0.25; return h }()

    /// speed over the ground, phase of the step 0..<1. A walk, one foot after another; faster, a trot; then the gallop, with the back opening and closing.
    static func going(_ speed: Float, _ phase: Float) -> (CatHold, stride: Float) {
        let trot = simd_smoothstep(0.9, 1.5, speed), run = simd_smoothstep(2.4, 3.6, speed), stride = max(0.24, speed < 0.9 ? 0.20 + 0.17 * speed : speed < 2.4 ? 0.36 + 0.16 * (speed - 0.9) : 0.60 + 0.17 * (speed - 2.4)), duty = simd_mix(simd_mix(0.66, 0.50, trot), 0.27, run)
        var h = stand; let a = phase * 2 * .pi
        // when each foot comes down: left hind, left fore, right hind, right fore; trot: across; gallop: hind pair, then fore pair
        let when: [K: SIMD3<Float>] = [.lh: SIMD3(0, 0, 0), .lf: SIMD3(0.25, 0.5, 0.46), .rh: SIMD3(0.5, 0.5, 0.09), .rf: SIMD3(0.75, 1.0, 0.57)]
        for (k, s, fore) in feet {
            let w = when[k]!, at = simd_mix(simd_mix(w.x, w.y, trot), w.z, run); var p = phase - at; p -= p.rounded(.down); let half = stride * duty * 0.5, home: Float = fore ? -0.120 : 0.132
            var y: Float, z: Float = 0, bend: Float = 0
            if p < duty { y = home + half * (2 * p / duty - 1); bend = simd_smoothstep(0.72, 1, p / duty) * (fore ? 0.35 : 0.3) }
            else { let u = (p - duty) / (1 - duty), e = u * u * (3 - 2 * u), up = sin(.pi * min(1, u * 1.08)); y = home + half * (1 - 2 * e); z = up * simd_mix(0.026, 0.075, run) * (fore ? 1 : 0.85); bend = sin(.pi * min(1, u * 1.35)) * (fore ? 1.25 : 0.9) + 0.3 * (1 - u) }
            h.foot(k, V3(s * simd_mix(fore ? 0.017 : 0.021, 0.026, run), y, z), bend)
        }
        let slow = 1 - run
        h[.lift] = 0.002 - 0.018 * run + 0.0035 * sin(a * 2) * slow + 0.030 * run * sin(a - 0.6); h[.pitch] = 0.02 * sin(a * 2 + 1) * slow + run * 0.13 * sin(a + 2.2); h[.arch] = run * (0.02 - 0.20 * cos(a + 0.35)); h[.side] = 0.055 * sin(a) * slow; h[.roll] = 0.02 * sin(a) * slow
        h[.neck] = 0.24 - 0.12 * run - 0.03 * sin(a * 2) * slow; h[.head] = -0.18 - h[.pitch] * 0.9 - run * 0.12 * sin(a + 2.2); h[.tail] = 0.42 + 0.25 * run; h[.curl] = 0.05 - 0.05 * run; h[.wave] = 0.10; h[.ears] = 0.55 * run
        return (h, stride)
    }

    /// How far it is in the poses its skin was laid on again for: sitting, lying.
    var settled: (sits: Float, lies: Float) { let s = simd_clamp((-self[.pitch] - 0.08) / 1.10, 0, 1); return (s, (1 - s) * simd_smoothstep(0.02, 0.108, -self[.lift]) * simd_smoothstep(0.5, 1, v[K.lh.rawValue + 3])) }
    /// The eyes go to what it looks at, a little; the head does the rest. at: in its own space.
    static func gaze(_ q: inout [simd_quatf], _ p: [V3], _ b: Joints, at: V3) {
        for (n, s) in [("eye.l", Float(1)), ("eye.r", -1)] {
            let i = b[n], f = q[i].act(V3(s * 0.1395, -0.9902, 0)), t = simd_normalize(at - p[i]); guard simd_dot(f, t) > 0.3 else { continue }
            let r = simd_quatf(from: f, to: t), a = min(0.17, r.angle); if r.angle > 0.01 { q[i] = simd_quatf(angle: a, axis: r.axis) * q[i] }
        }
    }

    /// Joints for this hold.
    func bones(_ b: Joints, time: Float) -> ([simd_quatf], [V3]) {
        var t = [simd_quatf](repeating: simd_quatf(ix: 0, iy: 0, iz: 0, r: 1), count: b.names.count); let arch = self[.arch], side = self[.side], breath = sin(time * 1.9) * 0.006 + self[.breath]
        t[b["hips"]] = turnY(self[.roll]) * turnX(self[.pitch] - arch * 1.2); t[b["spine1"]] = turnZ(side) * turnX(arch); t[b["spine2"]] = turnZ(side) * turnX(arch + breath); t[b["chest"]] = turnZ(side) * turnX(arch * 0.6 - breath)
        t[b["neck"]] = turnZ(self[.turn] * 0.45) * turnX(self[.neck]); t[b["head"]] = turnZ(self[.turn] * 0.55) * turnX(self[.head]) * turnY(self[.tip])
        let e = self[.ears]; for (n, s) in [("ear.l", Float(1)), ("ear.r", -1)] { t[b[n]] = turnY(s * 0.75 * e) * turnZ(s * 0.7 * e) * turnX(-0.5 * e) }
        for i in 0..<8 { let u = Float(i) / 7; t[b["tail\(i)"]] = turnZ(self[.sweep] * (i == 0 ? 0.9 : 0.55) + self[.wave] * sin(time * 2.1 - u * 3.2) * (0.3 + u)) * turnX((i == 0 ? self[.tail] : 0) + self[.curl]) }
        var (q, p) = b.pose(t, root: V3(0, self[.ahead], self[.lift]))
        // Where a planted forefoot would hang in the air the front comes down to it: the back bends, the rump stays.
        for _ in 0..<14 {
            var short: Float = 0
            for (k, _, fore) in Self.feet where fore && v[k.rawValue + 2] < 0.004 && v[k.rawValue + 3] < 0.05 {
                let i = k.rawValue, n = i == K.lf.rawValue ? "l" : "r", A = p[b["arm." + n]], h = b.at[b["hand." + n]], toe = b.at[b["toes." + n]], wrist = V3(v[i], v[i + 1], toe.z) - (toe - h)
                short = max(short, simd_distance(A, wrist) - (simd_distance(b.at[b["arm." + n]], b.at[b["fore." + n]]) + simd_distance(b.at[b["fore." + n]], h)) * 0.985)
            }
            guard short > 0.0003 else { break }
            t[b["spine1"]] = turnX(min(0.05, short * 5)) * t[b["spine1"]]; t[b["neck"]] = t[b["neck"]] * turnX(-min(0.05, short * 5)); (q, p) = b.pose(t, root: V3(0, self[.ahead], self[.lift]))
        }
        // the tail lies on the ground, never in it: each link that would go under is lifted at its root, and the rest goes with it
        let low: [Float] = [0.016, 0.014, 0.013, 0.013, 0.012, 0.012, 0.011, 0.009]
        for i in 1..<8 {
            let a = b["tail\(i - 1)"], e = b["tail\(i)"], d = p[e] - p[a], l = simd_length(d); guard p[e].z < low[i] else { continue }
            let z = simd_clamp((low[i] - p[a].z) / l, -0.98, 0.98), f = V3(d.x, d.y, 0), n = simd_length(f) > 1e-4 ? simd_normalize(f) : V3(0, 1, 0), g = n * (1 - z * z).squareRoot() + V3(0, 0, z), r = simd_quatf(from: d / l, to: g)
            for k in (i - 1)..<8 { let m = b["tail\(k)"]; q[m] = r * q[m]; if k >= i { p[m] = p[a] + r.act(p[m] - p[a]) } }
        }
        if CatHold.told { CatHold.told = false; for n in ["arm.l", "hand.l", "toes.l", "hips", "head"] { print("   joint", n, p[b[n]]) } }
        // the legs reach for the ground
        func frame(_ along: V3, _ side: V3) -> simd_quatf { let z = simd_normalize(along), y = simd_normalize(simd_cross(z, side)), x = simd_cross(y, z); return simd_quatf(float3x3(x, y, z)) }
        func limb(_ a: Int, _ m: Int, _ e: Int, to: V3, ahead: Bool, side: V3) {
            let A = p[a], l1 = simd_distance(b.at[a], b.at[m]), l2 = simd_distance(b.at[m], b.at[e]); var d = to - A; let far = simd_length(d), r = simd_clamp(far, abs(l1 - l2) + 0.004, (l1 + l2) * 0.996); d /= max(far, 1e-4)
            let x = (l1 * l1 - l2 * l2 + r * r) / (2 * r), h = max(0, l1 * l1 - x * x).squareRoot(), out = simd_normalize(simd_cross(d, side)) * (ahead ? 1 : -1), M = A + d * x + out * h, T = A + d * r, X = V3(1, 0, 0)
            q[a] = frame(M - A, side) * frame(b.at[m] - b.at[a], X).inverse; p[m] = M; q[m] = frame(T - M, side) * frame(b.at[e] - b.at[m], X).inverse; p[e] = T
        }
        for (k, s, fore) in Self.feet {
            let i = k.rawValue, g = V3(v[i], v[i + 1], v[i + 2]), bend = v[i + 3], n = s > 0 ? "l" : "r", side = V3(1, 0, 0)
            if fore {
                let a = b["arm." + n], m = b["fore." + n], h = b["hand." + n], toe = b["toes." + n], flat = turnX(bend * 0.9), home = b.at[toe]; let paw = V3(g.x, g.y, 0) + V3(0, 0, home.z + g.z), wrist = paw - flat.act(home - b.at[h]) + V3(0, 0, 0)
                limb(a, m, h, to: wrist, ahead: false, side: side); q[h] = flat; p[toe] = p[h] + flat.act(home - b.at[h]); q[toe] = turnX(min(bend, 0.4) * 0.3)
            } else {
                let a = b["thigh." + n], m = b["shin." + n], h = b["foot." + n], toe = b["pad." + n], home = b.at[toe]; let sit = simd_smoothstep(0.9, 1.0, bend) * (g.z < 0.001 ? 1 : 0), tilt = sit > 0 ? turnX(-0.95 * sit) : turnX(bend * 0.55); let paw = V3(g.x, g.y, home.z + g.z), hock = paw - tilt.act(home - b.at[h])
                limb(a, m, h, to: hock, ahead: true, side: simd_normalize(V3(1, 0, -s * 0.45 * sit))); q[h] = tilt; p[toe] = p[h] + tilt.act(home - b.at[h]); q[toe] = turnX(sit > 0 ? 0 : min(bend, 0.5) * 0.3)
            }
        }
        return (q, p)
    }
}

/// How a gull holds itself.
struct GullHold {
    var fold: Float = 1, lift: Float = 0, twist: Float = 0, droop: Float = 0, sweep: Float = 0, wrist: Float = 0      // the wings: see wing() in life/gull.py
    var uneven: Float = 0                                    // left higher than right: steering
    var legs: Float = 0, step: Float = 0, stride: Float = 0  // legs 0 under it ... 1 laid back in flight; a walking step
    var neck: Float = 0, head: Float = 0, turn: Float = 0, open: Float = 0, fan: Float = 0, tail: Float = 0, body: Float = 0
    static let P = 10, S = 12

    func bones(_ b: Joints, time: Float) -> ([simd_quatf], [V3]) {
        var t = [simd_quatf](repeating: simd_quatf(ix: 0, iy: 0, iz: 0, r: 1), count: b.names.count)
        t[b["body"]] = turnX(body); t[b["neck1"]] = turnZ(turn * 0.25) * turnX(neck); t[b["neck2"]] = turnZ(turn * 0.35) * turnX(-neck * 0.55); t[b["head"]] = turnZ(turn * 0.4) * turnX(head - body - neck * 0.45); t[b["jaw"]] = turnX(open * 0.55); t[b["tail"]] = turnX(tail)
        for i in 0..<7 { t[b["t\(i)"]] = turnZ(-Float(i - 3) * (0.13 * fan - 0.085 * (1 - min(1, fan)))) }
        for (n, s) in [("l", Float(1)), ("r", -1)] {
            let swing = step == 0 ? 0 : sin(stride * 2 * .pi + (s > 0 ? 0 : .pi)) * step, up = step == 0 ? 0 : max(0, cos(stride * 2 * .pi + (s > 0 ? 0 : .pi))) * step
            t[b["thigh." + n]] = turnX(-1.55 * legs + swing * 0.45 - up * 0.25 - body * (1 - legs)); t[b["shank." + n]] = turnX(0.45 * legs + up * 0.9); t[b["foot." + n]] = turnX(-0.9 * legs - swing * 0.45 - up * 0.4)
            let z = { (a: Float) in turnZ(s * a) }, f = fold, l = lift + s * uneven, inn = 1.18 * f + sweep - 2.25 * f - 0.3 * wrist + 2.02 * f + 0.9 * wrist
            t[b["hum." + n]] = turnY(-s * l) * turnX(twist) * z(1.18 * f + sweep); t[b["ulna." + n]] = turnY(s * droop * 0.35) * z(-2.25 * f - 0.3 * wrist); t[b["hand." + n]] = turnY(s * droop) * z(2.02 * f + 0.9 * wrist)
            for i in 0..<Self.P { let k = Float(i) / Float(Self.P - 1), a = (84 - 66 * pow(k, 0.85)) * Float.pi / 180; t[b["p\(i).\(n)"]] = z(f * (1.693 - a - inn) + 0.10 * (1 - f) * wrist * Float(i) / Float(Self.P)) }
            for i in 0..<Self.S { let k = Float(i) / Float(Self.S - 1), a = (86 + 10 * k) * Float.pi / 180, own = 1.18 * f + sweep + (0.04 + 0.94 * k <= 0.62 ? -2.25 * f - 0.3 * wrist : 0); t[b["s\(i).\(n)"]] = z(f * (1.693 - a) - own * min(1, f + 0.55 * wrist)) }
        }
        return b.pose(t)
    }
    /// One beat, phase 0..<1; hard 0 a lazy one ... 1 getting off the ground.
    mutating func beat(_ phase: Float, hard: Float) {
        let a = phase * 2 * .pi, s = cos(a), up = max(0, sin(a + .pi)); let big = 0.42 + 0.38 * hard
        lift = 0.14 + big * s; droop = 0.10 + 0.32 * -sin(a + 0.5) * (0.6 + 0.4 * hard) * -1 + 0.22 * up; twist = 0.10 * sin(a) + 0.05; wrist = 0.12 + (0.55 + 0.35 * hard) * up; fold = 0.03 + (0.10 + 0.10 * hard) * up; sweep = 0.05 * -s
    }
    mutating func glide(_ time: Float, _ rough: Float) { lift = 0.13 + 0.03 * sin(time * 1.3) + rough * 0.05 * sin(time * 5.1); droop = 0.16 + rough * 0.05 * sin(time * 6.3 + 1); twist = 0.03; wrist = 0.16 + rough * 0.10 * sin(time * 2.7); fold = 0.03; sweep = 0.02 }
}
