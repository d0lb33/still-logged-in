import simd

/// How the people in the street hold themselves, for Engine/Jules: what Crowd says they do, as heads, waists and hands.
extension Crowd {
    func show(_ jules: Jules) {
        for w in traffic.walkers {
            guard let n = now(w.id), let f = jules.stranger(w.id) else { continue }
            var p = Jules.Pose(bend: SIMD3(0, 0, n.twist), look: n.look)
            let k: Float = (shares[w.id] ?? 0) + ((n.shares ? 1 : 0) - (shares[w.id] ?? 0)) * 0.06; shares[w.id] = k
            if k > 0.02 { p.hands.1 = Self.between(w.at, .pi - w.yaw, k) }
            let up = fends(w.id); if up > 0.01 { let left = Self.umbrella.contains(w.id % 10), h = Self.fending(w.at, .pi - w.yaw, up, left: left); if left { p.hands.0 = h } else { p.hands.1 = h } }
            jules.poses[f] = p
        }
        if shares.count > 200 { shares = shares.filter { k, _ in traffic.walkers.contains { $0.id == k } } }
    }
    /// An open hand before the chest, palm to whoever walked into them; the free one of those with an umbrella.
    static func fending(_ at: SIMD3<Float>, _ yaw: Float, _ w: Float, left: Bool) -> Jules.Pose.Hold {
        let c = cos(yaw), s = sin(yaw), k: Float = left ? 1 : -1
        func out(_ p: SIMD3<Float>) -> SIMD3<Float> { SIMD3(c * p.x - s * p.y, s * p.x + c * p.y, p.z) }
        return .init(at: at + out(SIMD3(0.17 * k, -0.34, 1.20)), fingers: out(SIMD3(-0.15 * k, -0.25, 0.95)), back: out(SIMD3(0, 0.97, 0.25)), shut: 0.12, w: w, elbow: out(SIMD3(0.5 * k, 0.3, -1)))
    }
    /// The umbrella between the two of them and not before the other's face: the fist further out to the right, the pole upright. at, yaw: as Folk has them.
    static func between(_ at: SIMD3<Float>, _ yaw: Float, _ w: Float) -> Jules.Pose.Hold {
        let c = cos(yaw), s = sin(yaw)
        func out(_ p: SIMD3<Float>) -> SIMD3<Float> { SIMD3(c * p.x - s * p.y, s * p.x + c * p.y, p.z) }
        return .init(at: at + out(SIMD3(-0.29, -0.24, 1.30)), fingers: out(SIMD3(0.80, -0.55, 0.06)), back: out(SIMD3(-0.55, -0.80, 0)), w: w, elbow: out(SIMD3(-0.55, 0.45, -1)))
    }
}
