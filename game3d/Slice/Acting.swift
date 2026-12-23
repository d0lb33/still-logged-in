import Foundation
import simd

// How Sam plays what he says and hears, besides the mouth: where he looks, what stays in his face, what his hands do. One of these for the car, one for the street.
// Slice/acting.json has a score for every line (tools/audio/acting.py makes it from the actors' directions; moments made by hand go in there). Everything here follows the line's own clock and lets go by itself:
// a line that is broken off leaves its feeling and its hands behind to sink slowly, one that is taken up again goes on from there, and behind the pause nothing moves, as nobody calls `step`.
struct Score: Decodable {
    struct Phrase: Decodable { let a: Double, b: Double, f: [String: Float], e: String, z: String, q: Bool, s: [Double] }
    /// The second of the stroke, L R or B, what, how far, how long it stays, beats after it.
    struct Move: Decodable {
        let at: Double, side: String, act: String, size: Float, hold: Double, beats: [Double]
        init(from d: Decoder) throws { var c = try d.unkeyedContainer(); at = try c.decode(Double.self); side = try c.decode(String.self); act = try c.decode(String.self); size = try c.decode(Float.self); hold = try c.decode(Double.self); beats = try c.decode([Double].self) }
    }
    let p: [Phrase], g: [Move]
    static let all: [String: Score] = Bundle.main.url(forResource: "acting", withExtension: "json").flatMap { try? Data(contentsOf: $0) }.flatMap { try? JSONDecoder().decode([String: Score].self, from: $0) } ?? [:]
}

final class Acting {
    /// What is going on round him, once a picture. Places are in the world.
    struct Scene {
        var dt: Float, now: Double
        var talk: Lips.Talk?, hearing: (id: String, began: Double)?          // his own line; the line Jules is saying
        var jules = SIMD3<Float>(), watched = false                          // Jules's eyes, and whether they rest on him
        var car: float4x4?, speed: Float = 0, slowing: Float = 0, bend: Float = 0            // m/s; m/s2, more than nothing when braking; radians a second, to the left
        var phone: SIMD3<Float>?, sight: SIMD3<Float>?                       // the phone while it is lit; what he talks about, if it is out there
        var listening = false, hurt: Float = 0                               // a recording is playing; how much of it is left in him
    }
    typealias V3 = SIMD3<Float>
    private var clock = 0.0, dice = SystemLike(7)
    // eyes and head, degrees, to his left and up, against the way he sits
    private(set) var head = V3(), eyes = SIMD2<Float>(), trunk = V3()
    private var headPace = V3(), trunkPace = V3(), gaze = SIMD2<Float>(), from = SIMD2<Float>(), leap = (at: -9.0, long: 0.03), aim = "road", since = 0.0, glance = false, goal = V3()
    private var dart = SIMD2<Float>(), nextDart = 0.0, shut = -9.0, nextBlink = 2.0, idle = (what: "road", until: 0.0), met = 0.0, noticed = -99.0, watchedFor: Float = 0, lit = false, litAt = -99.0, last = SIMD2<Float>()
    /// For the tests: hands kept in one position; and the way it was before there was any of this.
    var held: (String, String)?
    static let old = UserDefaults.standard.bool(forKey: "oldActing")
    // How much of it all. 1 is what the film of 23 December showed; the player's answer goes in here and nowhere else.
    /// Feelings in the face, the tilt that belongs to them, how far the hands come out of the lap and the beats in them. 0: only lips, eyes and lids.
    static var strength: Float = set("actingStrength", 1)
    /// How often they look over at each other when nobody has to, and how long such a look rests. While somebody speaks, the line says where to look.
    static var often = Double(set("actingOften", 1)), long = Double(set("actingLong", 1))
    private static func set(_ n: String, _ v: Float) -> Float { UserDefaults.standard.object(forKey: n) == nil ? v : UserDefaults.standard.float(forKey: n) }
    // face
    private var feel: [String: Float] = [:], nod = (at: -9.0, size: Float(0)), heardPhrase = -1, heard = ""
    // hands
    private struct Way { var from: Limb, to: Limb, at: Double, long: Double, arc: Float }
    private var ways: [Way] = [], smooth: [Limb] = [], plan = ["lap", "lap"], beat: [(at: Double, size: Float)] = [], done: Set<String> = [], releasing = [Double.infinity, .infinity], nextFidget = 9.0, braced = -9.0, hardFor: Float = 0, rub = -9.0, line = ""

    /// What the feeling looks like at its full strength, round the eyes and brows (always) and at the mouth (only while he does not speak: the words have it then).
    static let looks: [String: (top: [(String, Float)], mouth: [(String, Float)], head: SIMD3<Float>)] = [
        "sad": ([("browInnerUp", 0.52), ("browDown_L", 0.16), ("browDown_R", 0.10), ("eyeBlink_L", 0.12), ("eyeBlink_R", 0.12), ("eyeSquint_L", 0.10), ("eyeSquint_R", 0.14)], [("mouthFrown_L", 0.20), ("mouthFrown_R", 0.14), ("mouthShrugLower", 0.12), ("mouthPress_L", 0.12), ("mouthPress_R", 0.10)], SIMD3(0, -3.5, -1.5)),
        "fear": ([("browInnerUp", 0.40), ("browOuterUp_L", 0.24), ("browOuterUp_R", 0.18), ("eyeWide_L", 0.36), ("eyeWide_R", 0.36)], [("mouthStretch_L", 0.14), ("mouthStretch_R", 0.10), ("jawOpen", 0.03)], SIMD3(0, 1.5, 0)),
        "hard": ([("browDown_L", 0.44), ("browDown_R", 0.36), ("eyeSquint_L", 0.26), ("eyeSquint_R", 0.22), ("noseSneer_L", 0.08)], [("mouthPress_L", 0.24), ("mouthPress_R", 0.20), ("mouthRollLower", 0.10), ("mouthFrown_R", 0.08)], SIMD3(0, -1.5, 0)),
        "warm": ([("cheekSquint_L", 0.24), ("cheekSquint_R", 0.10), ("eyeSquint_L", 0.17), ("eyeSquint_R", 0.12), ("browOuterUp_L", 0.14), ("browOuterUp_R", 0.05)], [("mouthSmile_L", 0.26), ("mouthSmile_R", 0.07), ("mouthDimple_L", 0.16)], SIMD3(0, 0.5, 2.5)),
        "still": ([("eyeSquint_L", 0.07), ("eyeSquint_R", 0.07)], [("mouthPress_L", 0.10), ("mouthPress_R", 0.10)], SIMD3()),
        "tired": ([("eyeBlink_L", 0.18), ("eyeBlink_R", 0.18), ("browInnerUp", 0.16)], [("mouthFrown_L", 0.08), ("mouthFrown_R", 0.08)], SIMD3(0, -2.5, 0)),
        "think": ([("browDown_L", 0.24), ("browDown_R", 0.12), ("eyeSquint_L", 0.18), ("eyeSquint_R", 0.12)], [("mouthPress_L", 0.08), ("mouthLeft", 0.10)], SIMD3(0, 1, -2.5)),
        "ask": ([("browInnerUp", 0.24), ("browOuterUp_L", 0.30), ("browOuterUp_R", 0.22), ("eyeWide_L", 0.08), ("eyeWide_R", 0.08)], [], SIMD3(0, 1.5, 3))]

    private static func ease(_ x: Double) -> Float { let x = Float(min(1, max(0, x))); return x * x * x * (x * (x * 6 - 15) + 10) }
    private func roll(_ a: Double, _ b: Double) -> Double { a + (b - a) * dice.next01() }

    // MARK: once a picture

    /// Moves the face, and the hands if there are any. `a`: this moment of lips.json.
    func step(_ a: [Float], _ names: [String], _ face: FaceModel, _ limbs: Limbs?, _ s: Scene) {
        let dt = min(0.1, max(0.0001, s.dt)); clock += Double(dt)
        hardFor = s.slowing > 7.2 ? hardFor + dt : 0
        let score = s.talk.flatMap { Score.all[$0.id] }, u = s.talk.map { s.now - $0.zero } ?? 0, live = s.talk.map { t in t.cut == nil && u < (Score.all[t.id]?.p.last?.b ?? 0) + 0.1 } ?? false
        look(face, s, live ? score : nil, u, dt); wheel(s, live)
        let shapes = expression(a, names, s, live ? score : nil, u, dt)
        // the nods of the voice come on top of where the head is turned
        var h = head + trunkOnHead
        for (i, n) in names.enumerated() { switch n { case "headYaw": h.x += shapes[i]; case "headPitch": h.y += shapes[i]; case "headRoll": h.z += shapes[i]; default: break } }
        let q = clock - nod.at; if q < 0.7 { h.y -= nod.size * sin(Float(q / 0.7) * .pi) * (q < 0.25 ? 1 : 0.8) }
        face.act(shapes, channels: names, head: h, eyes: gaze, near: aim == "jules" ? 0.75 : 20)
        eyes = gaze
        if let limbs { hands(limbs, s, live ? score : nil, u, dt) }
        if Self.watch { check(limbs, h, s, dt) }
    }
    /// For the tests, -watchActing YES: says when a hand or the head moves faster than anybody can, or is nowhere; and once in a while that all is well.
    private static let watch = UserDefaults.standard.bool(forKey: "watchActing")
    private var saw: (V3, V3, V3)?, armed = false, seen = 0, jumps = 0, fastest = SIMD3<Float>()
    private func check(_ limbs: Limbs?, _ h: V3, _ s: Scene, _ dt: Float) {
        let n = (limbs?.right.wrist ?? V3(), limbs?.left.wrist ?? V3(), h); seen += 1; let new = armed != (limbs != nil); armed = limbs != nil; defer { saw = n }
        guard let o = saw, !new else { return }; let v = SIMD3(simd_distance(n.0, o.0), simd_distance(n.1, o.1), simd_distance(n.2, o.2)) / dt; fastest = simd_max(fastest, v)
        if !(v.x < 5 && v.y < 5 && v.z < 420) { jumps += 1; if jumps < 30 { print("ACTING JUMP hands \(v.x) \(v.y) m/s, head \(v.z) degrees/s; \(plan), line \(s.talk?.id ?? "none") cut \(s.talk?.cut != nil), slowing \(s.slowing), dt \(dt)") } }
        if seen % 1800 == 0 { print("ACTING \(seen) pictures, \(jumps) jumps, fastest \(fastest)") }
    }
    private var trunkOnHead: V3 { V3(0, -trunk.y * 0.3, 0) }

    // MARK: Jules, for whoever looks from outside

    /// Where they look from the wheel: to their left and down, radians; nil is the road. Short looks while it rolls, longer ones when it stands, none in a bend or on the brake.
    private(set) var driver: SIMD2<Float>?
    private var peek = (from: 2.0, to: 2.0)
    private func wheel(_ s: Scene, _ speaks: Bool) {
        let still = s.speed < 0.5
        if clock > peek.to { let a = clock + (speaks || s.hearing != nil ? roll(still ? 0.5 : 1.3, still ? 1.2 : 2.8) : roll(5, 12)) / Self.often; peek = (a, a + (still ? roll(1.8, 3.6) * Self.long : min(1.1, roll(0.6, 0.95) * Self.long))) }
        if speaks, !spoken, peek.from > clock + 0.7 { peek = (clock + 0.35, clock + 0.35 + (still ? 2.4 : 0.85)) }; spoken = speaks
        driver = s.car != nil && clock > peek.from && clock < peek.to && abs(s.bend) < 0.22 && s.slowing < 3 ? SIMD2(-1.0, 0.03) : nil
    }
    private var spoken = false

    // MARK: eyes and head

    private func way(_ n: String, _ face: FaceModel, _ s: Scene) -> SIMD2<Float> {
        func to(_ p: V3) -> SIMD2<Float> { let q = (face.place.inverse * SIMD4(p, 1)); return SIMD2(atan2(q.x, -q.y), atan2(q.z, simd_length(SIMD2(q.x, q.y)))) * 180 / .pi }
        switch n {
        case "jules": return to(s.jules)
        case "phone": return s.phone.map(to) ?? SIMD2(48, -14)
        case "place": if let p = s.sight { let q = to(p); if abs(q.x) < 100 { return SIMD2(simd_clamp(q.x, -41, 46), simd_clamp(q.y, -6, 12)) } }; return SIMD2(-38, 1)
        case "far": return SIMD2(-14, 2)
        case "window": return SIMD2(-41, -2)          // farther, and the neck cuts into the collar
        case "down": return s.car == nil ? SIMD2(-12, -34) : SIMD2(4, -38)
        case "think": return SIMD2(17, -11)
        default: return s.car == nil ? SIMD2(-30, -4) : SIMD2(simd_clamp(4 + s.bend * 32, -28, 28), -3)
        }
    }
    private func want(_ s: Scene, _ score: Score?, _ u: Double) -> (String, Bool) {
        if clock - braced < 0.9 || home && score == nil { return ("road", false) }
        if let p = s.phone, !lit { lit = true; litAt = clock; _ = p }; if s.phone == nil { lit = false }
        if let score {                                                      // he speaks: away while he finds it, there when it lands
            guard let k = score.p.lastIndex(where: { u >= $0.a - 0.42 }) else { return (score.p.first?.e ?? "road", false) }
            let p = score.p[k]; return (u > max(p.a + 0.35, p.b - 0.45) ? p.z : p.e, false)
        }
        if s.listening { return (clock.truncatingRemainder(dividingBy: 11) < 7.5 ? "down" : "think", false) }
        if clock - litAt < 1.1 { return ("phone", true) }
        if let h = s.hearing {                                              // Jules speaks: mostly at them, with a look away now and then
            if h.id != heard { heard = h.id; heardPhrase = -1; idle = ("jules", clock + roll(2.2, 4.2)) }
            if clock > idle.until { idle = idle.what == "jules" ? (["road", "think", "down"][Int(roll(0, 2.99))], clock + roll(0.7, 1.5)) : ("jules", clock + roll(2.2, 4.4)) }
            return (idle.what, false)
        }
        // nobody speaks. After his own last word he waits a moment to see how it was taken; a look that rests on him is answered, and let go again
        if let t = s.talk, s.now - t.zero > 0, clock - spoke < 1.4 { noticed = clock; nextNotice = roll(7, 13) / Self.often; idle = (roll(0, 1) < 0.7 ? "road" : "window", clock + roll(2.5, 5)); return (Score.all[t.id]?.p.last?.z ?? "jules", false) }
        if watchedFor > 0.7, clock - noticed > nextNotice, idle.what != "jules" { noticed = clock; nextNotice = roll(7, 13) / Self.often; idle = ("jules", clock + roll(1.1, 2.0) * Self.long) }
        if clock > idle.until {
            let still = s.car == nil || s.speed < 0.5
            switch idle.what {
            case "jules": idle = (roll(0, 1) < 0.6 ? "road" : "window", clock + roll(still ? 2 : 3.5, still ? 5 : 8) / Self.often)
            default: idle = roll(0, 1) < (still ? 0.6 : 0.34) ? ("jules", clock + roll(0.9, still ? 3.2 : 1.8) * Self.long) : (["road", "window", "road", "down", "think"][Int(roll(0, 4.99))], clock + roll(2, 6))
            }
        }
        return (idle.what, idle.what == "jules" && idle.until - clock < 2 && s.speed > 0.5)
    }
    private var spoke = -99.0, nextNotice = 4.0
    private func look(_ face: FaceModel, _ s: Scene, _ score: Score?, _ u: Double, _ dt: Float) {
        if score != nil { spoke = clock }
        watchedFor = s.watched ? watchedFor + dt : max(0, watchedFor - dt * 2)
        let (w, quick) = want(s, score, u); var t = way(w, face, s); if s.car == nil { t -= face.bent }          // on foot his body turns the head as well: only what is left of the way is played here
        if w != aim {                                                       // a new thing to look at: the eyes jump first, the head comes after
            let size = simd_distance(t, last); aim = w; since = clock; glance = quick; dart = .zero; nextDart = clock + roll(0.5, 1.3); jump(size)
            if size > 24 && roll(0, 1) < 0.75 || size > 10 && roll(0, 1) < 0.3 { shut = clock }
        } else if clock > nextDart {                                        // small jumps while the look stays on one thing: from eye to eye and to the mouth, or along the road
            let wide: Float = w == "jules" ? 1 : w == "down" ? 1.2 : w == "road" || w == "window" || w == "place" ? 4 : 2.4
            dart = w == "jules" ? [SIMD2(-1.3, 0.2), SIMD2(1.3, 0.2), SIMD2(0.1, -2.6), SIMD2(-1.2, 0.3)][Int(roll(0, 3.99))] : SIMD2(Float(roll(-1, 1)) * wide, Float(roll(-0.5, 0.5)) * wide)
            nextDart = clock + (w == "jules" ? roll(0.45, 1.5) : roll(0.35, 1.9)); jump(simd_length(dart))
        }
        last = t; t += dart
        // the head: nothing of a small turn, most of a large one; a glance leaves more of it to the eyes
        let far = abs(t.x), carry = max(0, far - 11) * (glance ? 0.62 : 0.80), least = far - 35, turn = min(s.car == nil ? 28 : 66, max(carry, least)) * (t.x < 0 ? -1 : 1), h = V3(turn, t.y * 0.55, turn * 0.035)
        if clock - since > 0.05 { goal = h }
        let k: Float = glance ? 8.5 : 5.6; for _ in 0..<3 { let e = dt / 3; headPace += ((goal - head) * k * k - headPace * 2 * k * 0.95) * e; head += headPace * e }
        // the shoulders last, and only a little of them; his back gives way to bends and brakes in Sit
        let lean3 = simd_smoothstep(1.5, 8, -s.slowing) - simd_smoothstep(2.5, 9, s.slowing), lean = home ? V3() : V3(head.x * 0.15, (aim == "jules" && score != nil ? 1.8 : 0) - 4.0 * lean3, simd_clamp(s.bend * 6, -3, 3)); for _ in 0..<3 { let e = dt / 3; trunkPace += ((lean - trunk) * 9 - trunkPace * 5.6) * e; trunk += trunkPace * e }
        // the eyes hold what they look at while the head still turns under them
        let g = SIMD2(simd_clamp(t.x - head.x, -36, 36), simd_clamp(t.y - head.y, -30, 24)), e = min(1, Float((clock - leap.at) / leap.long)); gaze = e >= 1 ? g : from + (g - from) * (e * e * (3 - 2 * e))
    }
    private func jump(_ size: Float) { from = gaze; leap = (clock - 0.004, 0.021 + 0.0022 * Double(min(40, size))) }

    // MARK: the face

    private func expression(_ a: [Float], _ names: [String], _ s: Scene, _ score: Score?, _ u: Double, _ dt: Float) -> [Float] {
        var goal: [String: Float] = [:]
        if let score, let k = score.p.lastIndex(where: { u >= $0.a - 0.55 }) ?? score.p.indices.first { goal = score.p[k].f; if score.p[k].q, u > score.p[k].b - 0.9 { goal["ask"] = 0.8 } }
        else if let h = s.hearing, let q = Score.all[h.id] {               // what Jules says goes through him, later and smaller; a question lifts his brows, and at the end of a sentence he may nod
            let v = s.now - h.began - 0.3
            if let k = q.p.lastIndex(where: { v >= $0.a }) {
                for (n, x) in q.p[k].f { goal[n == "hard" ? "still" : n] = x * 0.55 }; if q.p[k].q, v > q.p[k].b - 0.4 { goal["ask"] = 0.55 }; goal["think", default: 0] += 0.25
                if v > q.p[k].b - 0.1, heardPhrase != k { heardPhrase = k; if roll(0, 1) < 0.55 { nod = (clock, Float(roll(2, 4.5))) }; if roll(0, 1) < 0.5 { shut = clock } }
            }
        } else { goal["tired"] = 0.35 }
        if clock - braced < 0.5 { goal["fear"] = 0.7 }
        for n in Self.looks.keys { let now = feel[n] ?? 0, g = goal[n] ?? 0; feel[n] = now + (g - now) * (1 - exp(-dt / (g > now ? 0.22 : 1.5))) }          // it comes before the words, and is a long time going
        var o = a, add: [String: Float] = [:]; let words = score == nil ? Float(1) : 0, less = (1 - 0.7 * s.hurt) * Self.strength
        for (n, w) in feel where w > 0.01 {
            guard let l = Self.looks[n] else { continue }
            let own: Float = 0.86 + 0.14 * sin(Float(clock) * 0.9 + Float(n.count))                                                     // no feeling stands still in a face
            for (k, v) in l.top { add[k, default: 0] += v * w * own * less }; for (k, v) in l.mouth { add[k, default: 0] += v * w * words * own * less }
            add["headYaw", default: 0] += l.head.x * w * Self.strength; add["headPitch", default: 0] += l.head.y * w * Self.strength; add["headRoll", default: 0] += l.head.z * w * Self.strength
        }
        if clock > nextBlink { shut = clock; nextBlink = clock + min(8, 1.2 - 2.6 * log(max(0.05, roll(0, 1)))) }
        let b = clock - shut, lid = b < 0.075 ? Float(b / 0.075) : b < 0.11 ? 1 : b < 0.30 ? 1 - Self.ease((b - 0.11) / 0.19) : 0
        if clock - braced < 0.6 { add["eyeWide_L", default: 0] += 0.3; add["eyeWide_R", default: 0] += 0.3 }
        for (i, n) in names.enumerated() where i < o.count {
            if n.hasPrefix("eyeLook") || n == "meet" { o[i] = 0; continue }
            if let v = add[n] { o[i] = n.hasPrefix("head") ? o[i] + v : min(0.95, o[i] + v * (1 - o[i] * 0.6)) }
            if n == "mouthSmile_R" || n == "cheekSquint_R" { o[i] *= 1 - 0.5 * (feel["warm"] ?? 0) }          // half a smile is one side of it
            if n.hasPrefix("eyeBlink") { o[i] = max(o[i], lid) } else if n.hasPrefix("eyeWide"), lid > 0 { o[i] *= 1 - lid }
        }
        return o
    }

    // MARK: the hands

    private func go(_ side: Int, _ limbs: Limbs, _ to: String, _ size: Float, _ long: Double? = nil) {
        let s = Limb.Side(rawValue: side)!, base = limbs.act("lap", s), up = limbs.act(to, s), goal = to == "lap" ? base : Limb.mix(Self.half(base, up), up, size), now = smooth[side], d = simd_distance(now.wrist, goal.wrist)
        let low = min(now.wrist.z, goal.wrist.z) < 0.76, t = long ?? Double(0.40 + 0.95 * d)
        ways[side] = Way(from: now, to: goal, at: clock, long: t, arc: low ? 0.035 * simd_smoothstep(0.02, 0.12, d) : 0.008); plan[side] = to
    }
    /// A small gesture is not one that stops half way: the hand opens as it should, only nearer to the lap.
    private static func half(_ a: Limb, _ b: Limb) -> Limb { var o = b; o.wrist = a.wrist + (b.wrist - a.wrist) * 0.12 + V3(0, 0, 0.05); return o }

    private func hands(_ limbs: Limbs, _ s: Scene, _ score: Score?, _ u: Double, _ dt: Float) {
        if smooth.isEmpty { smooth = [limbs.act("lap", .right), limbs.act("lap", .left)]; ways = smooth.map { Way(from: $0, to: $0, at: -9, long: 1, arc: 0) } }
        if let held { limbs.right = limbs.act(held.0, .right); limbs.left = limbs.act(held.1, .left); return }
        func both(_ r: String, _ l: String, _ size: Float, _ long: Double? = nil) { if plan[0] != r { go(0, limbs, r, size, long) }; if plan[1] != l { go(1, limbs, l, size, long) } }
        if hardFor > 0.1, s.speed > 2 {                                     // hard braking, not a corner: the hands are at the dash before he has thought about it
            if clock - braced > 1 { go(0, limbs, "dash", 0.9, 0.27); go(1, limbs, "dash", 0.92, 0.25) }
            braced = clock; releasing = [clock + 1.1, clock + 0.8]
        } else if clock - braced > 0.8 {
            if let score, let id = s.talk?.id {
                if id != line { line = id; done = [] }
                for (k, g) in score.g.enumerated() where !done.contains("\(id)\(k)") {
                    let sides = g.side == "L" ? [1] : g.side == "R" ? [0] : [0, 1], lead = 0.62                     // up before the word it belongs to
                    guard Self.strength > 0.05, u > g.at - lead else { continue }
                    done.insert("\(id)\(k)"); guard u < g.at + 0.5 else { continue }                                  // taken up again behind it: gone
                    for i in sides { go(i, limbs, g.act, min(1.1, g.size * (i == 0 ? 0.88 : 1) * Self.strength), max(0.38, g.at - u + 0.06) + (i == 0 ? 0.07 : 0)); releasing[i] = clock + g.at - u + g.hold }
                    if sides == [0], plan[1] == "lap" { go(1, limbs, "knee", 1, 0.7); releasing[1] = releasing[0] + 0.3 }          // it lay on the other one
                    beat = [(clock + g.at - u, Self.strength)] + g.beats.map { (clock + $0 - u, 0.7 * Self.strength) }
                }
            }
            for i in 0..<2 where clock > releasing[i] {
                releasing[i] = .infinity
                if plan[i] != "lap" { go(i, limbs, i == 1 && plan[0] != "lap" && plan[0] != "knee" ? "knee" : "lap", 1, 0.75 + roll(0, 0.35)) }
            }
            if score == nil, !home, clock > nextFidget {                           // habits of somebody who sits
                nextFidget = clock + roll(9, 20); let x = roll(0, 1)
                if plan == ["lap", "lap"] { if x < 0.45 { rub = clock } else if x < 0.8 { go(1, limbs, "knee", 1, 1.1); releasing[1] = clock + roll(5, 12) } else if s.hurt < 0.2 { go(1, limbs, "face", 1, 0.9); releasing[1] = clock + roll(1.4, 2.4); nextFidget += 14 } }
            }
        }
        beat.removeAll { clock > $0.at + 0.6 }
        for i in 0..<2 {
            let w = ways[i], x = (clock - w.at) / w.long, k = Self.ease(x), late = Self.ease((clock - w.at - 0.05) / (w.long * 1.12)), first = Self.ease((clock - w.at + 0.02) / (w.long * 0.86))
            var l = Limb.mix(w.from, w.to, k); l.wrist.z += w.arc * 4 * k * (1 - k)
            l.hand = simd_slerp(w.from.hand, w.to.hand, late); l.lift = w.from.lift + (w.to.lift - w.from.lift) * first; l.fwd = w.from.fwd + (w.to.fwd - w.from.fwd) * first                   // the shoulder begins, the hand ends
            l.fingers = w.from.fingers.indices.map { j in let d = 0.02 + 0.012 * Double(j % 3) + 0.010 * Double(max(0, j - 5) / 3); return simd_slerp(w.from.fingers[j], w.to.fingers[j], Self.ease((clock - w.at - d) / (w.long * 1.15))) }
            let free = simd_smoothstep(0.03, 0.12, simd_distance(l.wrist, limbs.act("lap", i == 0 ? .right : .left).wrist)) * (plan[i] == "knee" || plan[i] == "dash" ? 0 : 1), t = Float(clock) + Float(i) * 9
            if free > 0 {
                for b in beat { let v = clock - b.at; if v > -0.20, v < 0.45 { let y = v < 0 ? Self.ease((v + 0.20) / 0.20) : 1 - Self.ease(v / 0.45), up = v < -0.02 ? sin(Float((v + 0.20) / 0.18) * .pi) * 0.4 : 0; l.wrist += V3(0, -0.006, -0.024) * b.size * free * (y - up); l.hand = simd_quatf(angle: 0.16 * b.size * free * (y - up), axis: V3(1, 0, 0)) * l.hand } }
                l.wrist += V3(sin(t * 0.83), sin(t * 0.61 + 1), sin(t * 0.97 + 2)) * 0.0028 * free          // nobody holds a hand in the air quite still
                for j in l.fingers.indices where j > 4 { l.fingers[j] = l.fingers[j] * simd_quatf(angle: 0.03 * sin(t * 0.7 + Float(j / 3) * 1.3) * free, axis: V3(1, 0, 0)) }
            }
            if i == 1, clock - rub < 2.6, plan == ["lap", "lap"] { let y = Float(clock - rub), e = min(1, min(y / 0.4, (2.6 - y) / 0.5)); for j in 2...4 { l.fingers[j] = l.fingers[j] * simd_quatf(angle: (0.05 + 0.06 * sin(y * 5.2)) * e, axis: simd_normalize(V3(0.3, 1, 0.2))) } }          // the thumb goes over the other hand
            let f = 1 - exp(-dt / 0.028); smooth[i] = Limb.mix(smooth[i], l, f)                             // takes the corner off where one movement breaks into another
        }
        limbs.right = smooth[0]; limbs.left = smooth[1]
    }
    /// Back in the lap, as he sat down and as he will get out.
    var settled: Bool { plan == ["lap", "lap"] && ways.allSatisfy { clock > $0.at + $0.long * 1.3 } && simd_length(trunk) < 0.8 }
    /// He is about to get out: he sits straight and begins nothing more.
    var home = false
    func rest(_ limbs: Limbs) { guard !smooth.isEmpty else { return }; for i in 0..<2 where plan[i] != "lap" { go(i, limbs, "lap", 1, 0.55) }; releasing = [.infinity, .infinity]; beat = []; nextFidget = clock + 8 }
    private struct SystemLike { var x: UInt64; init(_ s: UInt64) { x = s &* 0x9E3779B97F4A7C15 | 1 }; mutating func next01() -> Double { x ^= x << 13; x ^= x >> 7; x ^= x << 17; return Double(x % 1_000_003) / 1_000_003 } }
}
