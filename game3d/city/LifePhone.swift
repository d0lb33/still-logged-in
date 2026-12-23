import Foundation
import simd

/// The telephone kiosks. Come near and touch: the door opens, the handset comes off its hook on an armoured cord, there is a tone, one can dial. Now and then, when the story is over, one rings by itself.
/// It never says or does anything while a story runs. Which triangles of the blocks it stands in for: life/phones.py. The model: things/payphone.py, in the kiosk's own space (door toward -Y).
final class LifePhone {
    typealias P2 = SIMD2<Float>
    struct Spot: Decodable { let post: Int, block: String, at: [Float], yaw: Float, tris: [UInt32], panes: [UInt32]; var place: V3 { V3(at[0], at[1], at[2]) } }
    enum Line: Equatable { case none, tone, dialling, ringing(Float), busy, voice(String), dead }
    let spots: [Spot]
    private unowned let city: City
    weak var sound: SoundStage?
    /// Set by whoever knows that the story is over: only then does one ring by itself.
    var free = false
    /// Somebody's hand is on the door or on the handset.
    var busy: Bool { up != nil || asked != nil }
    /// A line has begun: its name, for the subtitles.
    var onLine: ((String) -> Void)?
    /// Which of the voices there are. Without any, nobody ever answers. They come from the voice studio.
    var voices: [(name: String, seconds: Float)] = []
    private(set) var up: Int?, line = Line.none, digits = "", rings: Int?                    // whose handset is off; what is on the line; which one rings by itself
    private var door: [Float], shut: [Float], lift: Float = 0, since: Float = 0, keys = [Float](repeating: 0, count: 12), hook: Float = 0, ringT: Float = 0, bells = 0, wait: Float = 0, loop = "", asked: Int?, flap: Float = 0, last: Float = 0
    private var fallen: Set<Int> = []                          // whose glass is gone from the block: the index of what falls knows only the iron
    /// How far Jules leans in out of the rain while the handset is off: added to the eye, first person only.
    private(set) var lean = V3(); private var inT: Float = 0, leaning = 0
    private var cord: [V3] = [], was: [V3] = [], held = matrix_identity_float4x4, near = -1
    private var rng = SystemRandomNumberGenerator()

    // in the kiosk's space
    static let rest = V3(-0.007, 0.231, 1.340), gland = V3(-0.066, 0.300, 1.125), end = V3(0, -0.012, -0.140), links = 26, long: Float = 0.76 / 26, shelf: Float = 0.9042, edge: Float = 0.133, hinge = V3(-0.390, -0.443, 0)
    static func key(_ i: Int) -> V3 { V3(0.084 + (Float(i % 3) - 1) * 0.0235, 0.258, 1.342 - Float(i / 3) * 0.0250) }

    init?(_ city: City, folder: URL) {
        try? city.bring(["payphone"]); guard city.things["payphone"] != nil, let j = try? Data(contentsOf: folder.appendingPathComponent("life/phones.json")), let s = try? JSONDecoder().decode([Spot].self, from: j), !s.isEmpty else { return nil }
        spots = s; self.city = city; door = s.map { _ in 0 }; shut = s.map { _ in 0 }
        let before = city.onBlock; city.onBlock = { [weak self] n, r in before?(n, r); guard let self else { return }; self.spots.filter { $0.block == n }.forEach { r.erase($0.tris); if self.fallen.contains($0.post) { r.erase($0.panes) } } }
        for p in s { city.tiles[p.block]?.erase(p.tris) }
        wait = .random(in: 240...540, using: &rng)
    }
    private func stand(_ k: Int) -> float4x4 { LifeStreet.stand(spots[k].place, spots[k].yaw * .pi / 180) }
    private func inside(_ k: Int, _ p: V3) -> V3 { let q = stand(k).inverse * SIMD4(p, 1); return V3(q.x, q.y, q.z) }
    private func out(_ k: Int, _ p: V3) -> V3 { let q = stand(k) * SIMD4(p, 1); return V3(q.x, q.y, q.z) }
    private func play(_ n: String, _ v: Float = 1, _ rate: Float = 1) { if let k = up ?? asked ?? rings { sound?.play(n, at: out(k, Self.rest), volume: v, rate: rate) } }

    private func bell(_ k: Int) { sound?.emit(id: "payphone.bell", sound: "payphone_bell", at: out(k, Self.rest), volume: 1) }
    /// What hums on the line, close to the ear.
    private func hum(_ n: String) {
        guard n != loop else { return }; if !loop.isEmpty { sound?.stop(id: "payphone.line", fade: 0.02) }; loop = n
        if !n.isEmpty, let k = up { sound?.emit(id: "payphone.line", sound: n, at: out(k, Self.rest), volume: 1) }
    }

    /// A tap. True when a telephone took it.
    func touch(from: V3, way: V3, foot: P2?, quiet: Bool, broken: Set<Int>) -> Bool {
        guard !quiet, let k = spots.indices.min(by: { simd_distance(spots[$0].place, from) < simd_distance(spots[$1].place, from) }), !broken.contains(spots[k].post) else { return false }
        let e = inside(k, from), d = inside(k, from + way) - e; guard let foot else { return false }; let f = inside(k, V3(foot.x, foot.y, spots[k].place.z)); guard simd_length(P2(f.x, f.y)) < 1.4, f.y < -0.2 else { return false }
        func miss(_ p: V3) -> Float { let t = max(0, simd_dot(p - e, d)); return simd_distance(e + d * t, p) }
        if up == k {
            let i = (0..<12).min { miss(Self.key($0)) < miss(Self.key($1)) }!
            if miss(Self.key(i)) < 0.022 { press(i); return true }
            guard miss(V3(0.05, 0.30, 1.25)) < 0.45 || miss(Self.rest) < 0.3 else { return false }
            hang(); return true
        }
        guard up == nil, abs(f.x) < 0.9, miss(V3(0, 0.1, 1.25)) < 0.55 else { return false }
        if asked == nil { asked = k; since = 0; if door[k] < 0.2 { sound?.play("payphone_door", at: out(k, Self.hinge + V3(0, 0, 1.2)), volume: 0.8) } }; return true
    }
    private func take(_ k: Int) {
        asked = nil; up = k; since = 0; digits = ""; play("payphone_lift", 0.8)
        if rings == k { rings = nil; sound?.stop(id: "payphone.bell", fade: 0.02); answer(-1) } else { line = .tone; hum("loop_dialtone") }
    }
    func hang() { guard up != nil else { return }; hum(""); if case .voice = line { sound?.stop(id: "payphone.voice", fade: 0.05) }; line = .none; play("payphone_down", 0.9); last = 0; up = nil; since = 0 }
    private func press(_ i: Int) {
        keys[i] = 1; play("payphone_key_\(i)", 0.7); guard line == .tone || line == .dialling else { return }
        hum(""); line = .dialling; if i != 9 && i != 11 { digits += String(i == 10 ? 0 : i + 1) }; since = 0
        if digits.count == 7 { line = .ringing(0); bells = 0 }
    }
    /// n: which number was dialled; the same number is always the same people. -1: it was they who rang.
    private func answer(_ n: Int) {
        hum(""); let k = n < 0 ? Int.random(in: 0..<997, using: &rng) : n
        if voices.isEmpty { line = n < 0 ? .dead : .busy; hum(n < 0 ? "loop_line" : "loop_busy"); return }
        let v = voices[k % voices.count].name; line = .voice(v); since = 0; if let u = up { sound?.emit(id: "payphone.voice", sound: v, at: out(u, Self.rest), volume: 0.8) }; onLine?(v)
    }

    /// quiet: a story is running. Then nothing rings, and a line that is open is put down.
    func step(_ dt: Float, eye: V3, look: V3, foot: P2?, quiet: Bool, falls: [Int: float4x4], bodies: inout [Body]) {
        since += dt; last += dt; for i in keys.indices { keys[i] = max(0, keys[i] - dt * 7) }
        let here = spots.indices.min { simd_distance(spots[$0].place, eye) < simd_distance(spots[$1].place, eye) }!, far = simd_distance(spots[here].place, eye), way = simd_normalize(look)
        if let k = up ?? asked { let gone = foot.map { simd_distance($0, P2(spots[k].place.x, spots[k].place.y)) > 1.5 } ?? true; if quiet || gone || falls[spots[k].post] != nil { asked = nil; hang() } }
        if let k = asked, door[k] > 0.75 { take(k) }
        // the line
        switch line {
        case .tone where since > 25: line = .busy; hum("loop_busy")
        case .dialling where since > 12: line = .busy; hum("loop_busy")
        case .ringing(let t):
            line = .ringing(t + dt); let n = digits.utf8.reduce(7) { ($0 &* 31 &+ Int($1)) % 9973 }
            if t > 1.2 { if n % 5 == 0 { line = .busy; hum("loop_busy") } else { if t - 1.2 >= Float(bells) * 6 { bells += 1; play("payphone_ringback", 0.8) }; if bells > 2 + n % 3, t - 1.2 > Float(bells - 1) * 6 + 2.4 { if n % 3 == 0 { line = .dead; hum("loop_line") } else { answer(n) } } } }
        case .voice(let v) where since > (voices.first { $0.name == v }?.seconds ?? 4) + 0.6: line = .busy; hum("loop_busy")
        default: break
        }
        // by itself: only when all is over, only when somebody walks near enough to hear it, eight times at most
        if let k = rings {
            ringT += dt; let d = simd_distance(spots[k].place, eye)
            if quiet || !free || d > 70 || falls[spots[k].post] != nil { sound?.stop(id: "payphone.bell", fade: 0.05); rings = nil } else if ringT >= 6 { ringT = 0; bells += 1; if bells >= 8 { rings = nil; wait = .random(in: 300...800, using: &rng) } else { bell(k) } }
        } else if free, !quiet, up == nil, foot != nil { wait -= dt; if wait < 0 { if far > 7, far < 45, falls[spots[here].post] == nil { rings = here; ringT = 0; bells = 0; wait = .random(in: 300...800, using: &rng); bell(here) } else { wait = 20 } } }

        if let k = up { leaning = k }; inT += simd_clamp((up != nil ? 1 : 0) - inT, -dt * 1.6, dt * 1.25); lean = .zero
        if inT > 0, let foot { let t = out(leaning, V3(0, -0.14, 0)), d = V3(t.x - foot.x, t.y - foot.y, 0), l = simd_length(d); lean = d * min(1, 0.62 / max(l, 0.01)) * simd_smoothstep(0, 1, inT) }
        for s in spots where falls[s.post] != nil && !fallen.contains(s.post) { fallen.insert(s.post); city.tiles[s.block]?.erase(s.panes); sound?.play("glass_crunch", at: s.place + V3(0, 0, 1), volume: 0.8) }
        for k in spots.indices {
            let want: Float = asked == k || up == k ? 1 : 0, old = door[k]; door[k] += (want - door[k]) * min(1, dt * (want > 0 ? 3.4 : 1.5)); if want == 0, old > 0.02, door[k] <= 0.02 { door[k] = 0; sound?.play("payphone_door_shut", at: out(k, V3(0, -0.43, 1)), volume: 0.7) }
            guard simd_distance_squared(spots[k].place, eye) < 80 * 80 else { continue }
            let m = falls[spots[k].post].map { LifeStreet.stand(spots[k].place, 0) * $0 * LifeStreet.stand(.zero, spots[k].yaw * .pi / 180) } ?? stand(k)
            var pose: [String: float4x4] = [:]; func about(_ p: V3, _ q: simd_quatf, _ move: V3 = .zero) -> float4x4 { var a = float4x4(q); let t = p + move - q.act(p); a.columns.3 = SIMD4(t, 1); return a }
            pose["door"] = about(Self.hinge, turnZ(-1.75 * simd_smoothstep(0, 1, door[k]) - 0.004 * sin(since * 7) * (falls[spots[k].post] == nil ? 0 : 1)))
            if k == here, far < 9 {
                // whose ear: the one that looks, or in the view over the shoulder the one of the figure that stands there
                let own = foot.map { simd_distance($0, P2(eye.x - lean.x, eye.y - lean.y)) < 0.7 } ?? true, there = V3(spots[k].place.x, spots[k].place.y, 0)
                let head = own ? eye : V3(foot!.x, foot!.y, spots[k].place.z + 1.60), face = own ? way : simd_normalize(V3(there.x - head.x, there.y - head.y, -0.1)); hang(k, dt, head, face, about, &pose)
            }
            bodies.append(Body(thing: "payphone", m: m, pose: pose, inner: falls[spots[k].post] == nil ? 1 : 0))
        }
    }

    /// Where the handset is, and the cord between it and the box.
    private func hang(_ k: Int, _ dt: Float, _ eye: V3, _ way: V3, _ about: (V3, simd_quatf, V3) -> float4x4, _ pose: inout [String: float4x4]) {
        let off: Float = up == k ? 1 : 0; lift += (off - lift) * min(1, dt * (off > 0 ? 3.2 : 5)); if abs(off - lift) < 0.002 { lift = off }
        hook += ((off > 0 ? 1 : 0) - hook) * min(1, dt * 14)
        // off the cradle first, then to the left ear; no farther than the cord lets it
        let e = inside(k, eye), w = inside(k, eye + way) - e, side = simd_normalize(simd_cross(w, V3(0, 0, 1))), a = simd_smoothstep(0, 0.35, lift), b = simd_smoothstep(0.25, 1, lift)
        var ear = e - side * 0.115 + w * 0.045 - V3(0, 0, 0.055); let reach = ear + V3(0, 0, -0.1) - Self.gland, r = simd_length(reach); if r > 0.72 { ear -= reach * ((r - 0.72) / r) }
        let z = simd_normalize(V3(0, 0, 1) - w * 0.42 - side * 0.05), y0 = side - z * simd_dot(side, z), y = simd_normalize(y0), at = simd_quatf(float3x3(simd_cross(y, z), y, z))
        let q = simd_slerp(simd_quatf(ix: 0, iy: 0, iz: 0, r: 1), at, b), p = simd_mix(Self.rest + V3(0, -0.055, 0.012) * a, ear, V3(repeating: b))
        pose["handset"] = about(Self.rest, q, p - Self.rest); pose["hook"] = about(V3(-0.007, 0.267, 1.405), turnX(-0.32 * hook), .zero)
        for i in 0..<12 where keys[i] > 0.01 { pose["k\(i)"] = about(.zero, turnX(0), V3(0, 0.0032 * min(1, keys[i] * 1.6), 0)) }
        // the cord: heavy, stiff, lying on the shelf where it can
        let n = Self.links, tail = p + q.act(Self.end); if near != k || cord.isEmpty { near = k; cord = (0...n).map { i in let u = Float(i) / Float(n); return simd_mix(Self.gland, tail, V3(repeating: u)) + V3(-0.05, -0.06, -0.24) * sin(.pi * u) }; was = cord; for _ in 0..<150 { rope(1 / 60, tail) } }
        for _ in 0..<2 { rope(min(dt, 1 / 30) / 2, tail) }
        for i in 0..<n { let d = simd_normalize(cord[i + 1] - cord[i]), c = homes[i], q = simd_quatf(from: c.1, to: d); pose["c\(i)"] = about(c.0, q, cord[i] - c.0) }
    }
    /// Where the links lie in the model, and which way each looks.
    private lazy var homes: [(V3, V3)] = {
        let nodes = city.things["payphone"]!.file.meta.nodes, a = (0..<Self.links).map { nodes["c\($0)"]!.pivot }
        return a.indices.map { i in (a[i], simd_normalize((i + 1 < a.count ? a[i + 1] : Self.rest + Self.end) - a[i])) }
    }()
    private func rope(_ dt: Float, _ tail: V3) {
        let n = Self.links, l = Self.long
        for i in 1..<n { let v = (cord[i] - was[i]) * 0.985; was[i] = cord[i]; cord[i] += v + V3(0, 0, -9.8 * dt * dt) }
        for _ in 0..<14 {
            cord[0] = Self.gland; cord[n] = tail
            for i in 0..<n { let d = cord[i + 1] - cord[i], r = max(simd_length(d), 1e-5), c = d * ((r - l) / r * 0.5); cord[i] += c; cord[i + 1] -= c }
            for (s, least) in [(2, Float(1.93)), (4, 3.55)] { for i in 0...(n - s) { let d = cord[i + s] - cord[i], r = max(simd_length(d), 1e-5); if r < least * l { let c = d * ((r - least * l) / r * 0.25); cord[i] += c; cord[i + s] -= c } } }
            for i in 1..<n where cord[i].y > Self.edge && cord[i].z < Self.shelf && cord[i].z > Self.shelf - 0.08 { cord[i].z = Self.shelf; was[i].x += (cord[i].x - was[i].x) * 0.3; was[i].y += (cord[i].y - was[i].y) * 0.3 }
            for i in 1..<n where cord[i].y > 0.38 { cord[i].y = 0.38 }
        }
        cord[0] = Self.gland; cord[n] = tail
    }
}
