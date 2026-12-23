import Foundation
import simd

/// Jules at the wheel, for whoever looks from outside and is near enough to see a face (Jules.wheel draws the finished head there). The head goes where Acting.driver sends it; this is the rest: lips, eyes, lids, brows.
/// Jules drives: the eyes are on the road, in the mirrors now and then, on Sam as long as the head is turned to him.
final class AtWheel {
    typealias V3 = SIMD3<Float>
    private var clock = 0.0, dice: UInt64 = 0x9E3779B97F4A7C15 | 1, shut = -9.0, nextBlink = 1.5, aim = SIMD2<Float>(), from = SIMD2<Float>(), leap = -9.0, dart = SIMD2<Float>(), nextDart = 0.0, mirror = (from: 6.0, to: 6.7), feel: [String: Float] = [:]
    private func roll(_ a: Double, _ b: Double) -> Double { dice ^= dice << 13; dice ^= dice >> 7; dice ^= dice << 17; return a + (b - a) * Double(dice % 1_000_003) / 1_000_003 }

    /// a: this moment of lips.json, Jules's own line or listening. head: how far the head is turned just now, to: where it is going, both to the left and down, radians. score, u: the line being said, by either of them, and its second.
    func step(_ a: [Float], _ names: [String], _ face: FaceModel, head: SIMD2<Float>, to: SIMD2<Float>?, speaks: Bool, score: Score?, u: Double, bend: Float, dt: Float) {
        let dt = min(0.1, max(0.0001, dt)), d = 180 / Float.pi; clock += Double(dt)
        if clock > mirror.to { let t = clock + roll(5, 11); mirror = (t, t + roll(0.45, 0.8)) }
        let look = to.map { SIMD2($0.x * d - 9, 6) } ?? (clock > mirror.from ? SIMD2(-31, 13) : SIMD2(simd_clamp(bend * 40, -22, 22), 8))          // Sam sits a little beyond where the head stops; the mirror is up in the middle
        if simd_distance(look, aim) > 6 { if simd_distance(look, aim) > 22, roll(0, 1) < 0.6 { shut = clock }; from = gaze(head, d); leap = clock; dart = .zero; nextDart = clock + roll(0.5, 1.2) }
        else if clock > nextDart { let k: Float = to == nil ? 3 : 1.2; from = gaze(head, d); leap = clock; dart = SIMD2(Float(roll(-1, 1)), Float(roll(-0.5, 0.5))) * k; nextDart = clock + roll(0.4, 1.8) }
        aim = look
        let e = min(1, Float((clock - leap) / 0.045)), g = gaze(head, d), eyes = from + (g - from) * (e * e * (3 - 2 * e))
        var goal: [String: Float] = [:]
        if let score, let k = score.p.lastIndex(where: { u >= $0.a - (speaks ? 0.5 : -0.3) }) { for (n, x) in score.p[k].f { goal[n] = x * (speaks ? 1 : 0.5) }; if speaks, score.p[k].q { goal["ask"] = 0.7 } }
        for n in Acting.looks.keys { let now = feel[n] ?? 0, g = goal[n] ?? 0; feel[n] = now + (g - now) * (1 - exp(-dt / (g > now ? 0.22 : 1.5))) }
        var add: [String: Float] = [:], tilt = V3()
        for (n, w) in feel where w > 0.01 { guard let l = Acting.looks[n] else { continue }; let k = w * Acting.strength; for (m, v) in l.top { add[m, default: 0] += v * k }; if !speaks { for (m, v) in l.mouth { add[m, default: 0] += v * k } }; tilt += l.head * k * 0.6 }
        if clock > nextBlink { shut = clock; nextBlink = clock + min(8, 1.3 - 2.8 * log(max(0.05, roll(0, 1)))) }
        let b = Float(clock - shut), lid = b < 0.075 ? b / 0.075 : b < 0.11 ? 1 : b < 0.30 ? 1 - simd_smoothstep(0.11, 0.30, b) : 0
        var o = a
        for (i, n) in names.enumerated() where i < o.count {
            if n.hasPrefix("eyeLook") || n == "meet" { o[i] = 0; continue }
            switch n { case "headYaw": tilt.x += o[i]; case "headPitch": tilt.y += o[i]; case "headRoll": tilt.z += o[i]; default: break }
            if let v = add[n], !n.hasPrefix("head") { o[i] = min(0.95, o[i] + v * (1 - o[i] * 0.6)) }
            if n.hasPrefix("eyeBlink") { o[i] = max(o[i] * 0.35, lid) } else if n.hasPrefix("eyeSquint") { o[i] *= 0.5 } else if n.hasPrefix("eyeWide") { o[i] = min(0.6, o[i] + 0.12) * (1 - lid) }
        }
        face.act(o, channels: names, head: tilt, eyes: eyes, near: to == nil ? 20 : 0.8)
    }
    private func gaze(_ head: SIMD2<Float>, _ d: Float) -> SIMD2<Float> { let t = aim + dart; return SIMD2(simd_clamp(t.x - head.x * d, -34, 34), simd_clamp(t.y + head.y * d, -26, 22)) }
}
