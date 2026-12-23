import simd

/// Waves against the quay wall. Looks for the edge of the water round the listener and lets a wave break there now and then: the harder it blows the more often and the higher.
/// Below 3 m/s nothing happens: the quiet harbour stays as it was.
final class Surge {
    private struct Edge { var at: V3, out: SIMD2<Float> }                    // on the edge, and the way to the water
    private var edges: [Edge] = [], sought = SIMD2<Float>(1e6, 1e6), next: Float = 2, great: Float = 4
    private var dice = SystemRandomNumberGenerator()
    var count: Int { edges.count }

    func update(_ dt: Float, eye: V3, now: Float, city: City, ground: Ground, sound: SoundStage?) {
        let p = SIMD2(eye.x, eye.y), wind = city.rain.weather.at(p).wind
        guard wind > 3, eye.z < 14 else { return }
        if simd_distance(p, sought) > 8 { sought = p; seek(p, ground) }
        next -= dt; great -= dt
        guard next < 0, !edges.isEmpty else { return }
        let hard = simd_smoothstep(3, 10, wind), weather = city.rain.weather, over = great < 0 && hard > 0.4
        // It breaks where a crest reaches the wall: looks at a few places near by and waits until one of them has the water high and still rising.
        let near = edges.filter { simd_distance($0.at, eye) < (over ? 20 : 30) }, from = near.isEmpty ? edges : near
        var best: (Edge, Float)?
        for _ in 0..<6 {
            let e = from.randomElement(using: &dice)!, q = SIMD2(e.at.x, e.at.y) + e.out * 1.5, h = weather.sea(at: q, now) / max(weather.sea, 0.01)
            if h > (over ? 1.0 : 0.55), weather.sea(at: q, now + 0.2) > weather.sea(at: q, now) - 0.02, h > best?.1 ?? 0 { best = (e, h) }
        }
        guard let (first, high) = best else { return }
        next = .random(in: 0.7...1.6, using: &dice) * (3.4 - 2.2 * hard)
        if over { great = .random(in: 6...11, using: &dice) }
        let big = (0.35 + 0.65 * hard) * (over ? .random(in: 0.85...1, using: &dice) : .random(in: 0.22...0.45, using: &dice)) * min(1.1, 0.75 + 0.2 * high)
        city.rain.surge(first.at, first.out, min(big, 1), 1.6 + 5.2 * big, now: now)
        let far = simd_distance(first.at, eye)
        if far < 45 { sound?.play("wave_slap", at: first.at, volume: min(1, 0.25 + big), rate: 1.12 - 0.25 * big) }
    }

    private func seek(_ p: SIMD2<Float>, _ ground: Ground) {
        edges = []
        // The map of the ground does not know the harbour: it calls it paving. The wall from the boats to the market stands here (city/blocks/quay.py); at the slip it is open.
        for (a, b) in [(Float(-60), Float(14)), (34, 61)] { for x in stride(from: a, through: b, by: 1.3) where simd_distance(SIMD2(x, -27.6), p) < 45 { edges.append(Edge(at: V3(x, -27.62, 0.16), out: SIMD2(0, -1))) } }
        func wet(_ q: SIMD2<Float>) -> Bool { ground.surface(q) == .water }
        for r in stride(from: Float(3), through: 40, by: 1.6) {
            let n = Int(r * 2.2)
            for i in 0..<n {
                let a = Float(i) / Float(n) * 2 * .pi, q = p + SIMD2(cos(a), sin(a)) * r
                guard !wet(q) else { continue }
                for k in 0..<8 {
                    let b = Float(k) * .pi / 4, o = SIMD2(cos(b), sin(b))
                    if wet(q + o * 1.0), !edges.contains(where: { simd_distance(SIMD2($0.at.x, $0.at.y), q) < 1.1 }) {
                        var t: Float = 0; while t < 1, !wet(q + o * t) { t += 0.1 }
                        let e = q + o * t; edges.append(Edge(at: V3(e.x, e.y, ground.height(q)), out: o)); break
                    }
                }
            }
        }
    }
}
