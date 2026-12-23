import Foundation
import simd

/// The animals of the city, and later whatever else lives in it. Made by Roam, stepped once a frame before it dresses the city.
final class LifeStreet {
    typealias P2 = SIMD2<Float>
    unowned let city: City
    /// For pictures: animals held still. "cat:x,y,z,yaw,hold;gull:..."
    var posed: String?
    private struct Perch: Decodable { let block: String, at: [Float], yaw: Float, tris: [UInt32] }
    private let perches: [Perch]
    private(set) var gulls: LifeGulls, cats: LifeCats
    weak var sound: SoundStage?
    private var loud: V3?, seen: V3?, until: Float = 0, purring = false, now: LifeWorld?
    /// Something loud has just happened there: a horn, a crash.
    func bang(_ p: V3) { loud = p }

    init(_ city: City, folder: URL) {
        defer { phone = LifePhone(city, folder: folder) }
        self.city = city
        perches = (try? JSONDecoder().decode([Perch].self, from: Data(contentsOf: folder.appendingPathComponent("life/perches.json")))) ?? []
        // where a living one may stand: where the stiff ones did, and on the tall lamps near the water
        let lamps = city.file.posts.filter { $0.kind != "old" && $0.at.y < 45 }.map { q in LifeGulls.Perch(at: V3(q.at.x + sin(q.yaw * .pi / 180) * 1.62, q.at.y - cos(q.yaw * .pi / 180) * 1.62, q.at.z + 7.47), yaw: q.yaw * .pi / 180) }
        gulls = LifeGulls(perches.map { .init(at: V3($0.at[0], $0.at[1], $0.at[2]), yaw: ($0.yaw + 90) * .pi / 180) } + lamps)
        cats = LifeCats((try? JSONDecoder().decode([LifeCats.Den].self, from: Data(contentsOf: folder.appendingPathComponent("life/dens.json")))) ?? [])
        // The stiff gulls go out of their blocks, at every level: a bare post is better than a stuffed bird
        let was = city.onBlock
        city.onBlock = { [weak self] n, r in was?(n, r); self?.bare(n, r) }
        for (n, r) in city.tiles { bare(n, r) }
    }
    private func bare(_ n: String, _ r: Room) { guard city.life != nil else { return }; let t = perches.filter { $0.block == n }.flatMap(\.tris); if !t.isEmpty { r.erase(t) } }

    static func stand(_ at: V3, _ yaw: Float, _ size: Float = 1) -> float4x4 { var m = float4x4(simd_quatf(angle: yaw, axis: V3(0, 0, 1))) * float4x4(diagonal: V4(size, size, size, 1)); m.columns.3 = V4(at, 1); return m }

    /// quiet: a story is running; then nothing calls, mews or purrs over it, and the animals only live.
    func step(_ dt: Float, _ world: LifeWorld, quiet: Bool, falls: [Int: float4x4], bodies: inout [Body]) {
        broken = Set(falls.keys); hushed = quiet; phone?.sound = sound; phone?.step(dt, eye: world.eye, look: world.look, foot: world.foot, quiet: quiet, falls: falls, bodies: &bodies)
        if let window { city.windows.pose(window.0, tiles: city.tiles, x: window.1.x, deep: window.1.y, turn: window.1.z, arm: window.1.w, seed: windowSeed) } else { city.windows.step(dt, eye: world.eye, look: world.look, tiles: city.tiles, still: quiet) }
        guard let life = city.life else { return }
        contact = []; var w = world; w.bang = loud; loud = nil; if let ram { w.cars.append(ram) }
        if seen.map({ simd_distance($0, w.eye) > 30 }) ?? true { until = w.clock + 2; gulls.clear(); cats.clear() }; seen = w.eye; w.fresh = w.clock < until
        if quiet { w.play = { _, _, _, _ in } } else { w.play = { [weak self] n, p, v, r in self?.sound?.play(n, at: p, volume: v, rate: r) } }; now = w
        if let posed { show(posed, life, w.clock) } else {
            let level = life.level
            gulls.step(dt, w, most: [0, 3, 6, 10][level]); cats.step(dt, w, most: [0, 1, 2, 2][level], quiet: quiet)
            city.beasts = (life.bones("cat").map { cats.beasts($0, w) } ?? []) + (life.bones("gull").map { gulls.beasts($0, w) } ?? [])
            if let p = cats.purr, !quiet { if purring { sound?.move(id: "purr", to: p.at) } else { sound?.emit(id: "purr", sound: "loop_cat_street_purr", at: p.at, volume: 0.8); purring = true } } else if purring { sound?.stop(id: "purr", fade: 0.6); purring = false }
        }
        ground(life); if watch { check(w) }
    }
    /// The dark where feet and bellies touch the ground.
    private func ground(_ life: Life) {
        for b in city.beasts where b.stand.columns.3.z - b.ground < 0.05 {
            let cat = b.kind == "cat", low = cat ? max(0, 1 - (b.places[0].z - 0.09) / 0.14) : 0.3, x = b.stand.columns.0.xyz, y = b.stand.columns.1.xyz, at = V3(b.stand.columns.3.x, b.stand.columns.3.y, b.ground + 0.006)
            func spot(_ p: V3, _ w: Float, _ l: Float, _ dark: Float) { contact.append(RoadMark(m: float4x4(V4(x * w, 0), V4(y * l, 0), V4(0, 0, 1, 0), V4(at + x * p.x + y * p.y, 1)), color: V4(0, 0, 0, 0) + V4(V3(repeating: dark), 0))) }
            for k in 1...3 { let s = Float(k) / 3; spot(V3(0, cat ? 0.03 : 0.02, 0), (cat ? 0.15 : 0.11) * s, (cat ? 0.27 : 0.18) * s, 0.10 + 0.13 * low) }
            for n in cat ? ["toes.l", "toes.r", "pad.l", "pad.r"] : ["foot.l", "foot.r"] { guard let j = life.bones(b.kind) else { continue }; let p = b.places[j[n]]; if p.z < 0.03 { spot(p, 0.035, 0.045, 0.6) } }
        }
    }
    private(set) var contact: [RoadMark] = []
    var windowSeed: Float = 0.1
    var window: (V3, V4)?                    // for test pictures: somebody at that window, across, deep, turned, arm
    /// For the test drive only: does a moving car ever go over a cat?
    var watch = false, ram: LifeWorld.Car?; private(set) var struck = 0, nearest: Float = 99, runs = 0; private var ran: [Bool] = []
    private func check(_ w: LifeWorld) {
        let now = cats.cats.map { $0.state == .bolts }; if now.count == ran.count { runs += zip(now, ran).filter { $0 && !$1 }.count }; ran = now
        for c in cats.cats { for a in w.cars where abs(a.speed) > 0.5 {
            let q = c.at - a.at, x = abs(simd_dot(q, P2(-a.ahead.y, a.ahead.x))) - a.half.x, y = abs(simd_dot(q, a.ahead)) - a.half.y, d = max(x, y)
            nearest = min(nearest, d); if d < 0 { struck += 1 }
        } }
    }
    /// A tap in the street. True when an animal took it.
    private var broken: Set<Int> = [], hushed = false
    private(set) var phone: LifePhone?
    func touch(from: V3, way: V3) -> Bool { if phone?.touch(from: from, way: way, foot: now?.foot, quiet: hushed, broken: broken) == true { return true }; guard let w = now else { return false }; return cats.touch(from, way, w) != nil }
    var camera: V3?                          // for test pictures: the posed ones look there
    private func show(_ s: String, _ life: Life, _ t: Float) {
        city.beasts = s.split(separator: ";").compactMap { one in
            let a = one.split(separator: ":"), v = a.count > 1 ? a[1].split(separator: ",").map(String.init) : []; guard v.count > 4, let b = life.bones(String(a[0])) else { return nil }
            let n = v[0..<4].map { Float($0) ?? 0 }, m = Self.stand(V3(n[0], n[1], n[2]), n[3] * .pi / 180), how = v[4], k = v.count > 5 ? Float(v[5]) ?? 0 : 0
            if a[0] == "cat" {
                var h = how == "sit" ? CatHold.sit : how == "crouch" ? .crouch : how == "lean" ? .lean : how == "go" ? CatHold.going(k, t * k / CatHold.going(k, 0).stride).0 : .stand; if how != "go" { h[.turn] = k; if k == 0, let e = camera { let l = m.inverse * V4(e, 1); h[.turn] = simd_clamp(atan2(l.x, -l.y), -1.35, 1.35); let u = -simd_clamp(atan2(l.z - 0.33, simd_length(P2(l.x, l.y))), 0, 0.5); h[.head] += u * 0.7; h[.neck] += u * 0.3 } }
                var (q, p) = h.bones(b, time: t); if let e = camera ?? now?.eye { let l = m.inverse * V4(e, 1); CatHold.gaze(&q, p, b, at: V3(l.x, l.y, l.z)) }
                return Beast(kind: "cat", stand: m, turns: q, places: p, pupil: 0.45, lids: 0.08, wet: v.count > 7 ? Float(v[7]) ?? 0 : 0, coat: v.count > 6 ? Int(v[6]) ?? 0 : 0, ground: n[2], sits: h.settled.sits, lies: h.settled.lies)
            }
            var h = GullHold(); if how == "fly" { h.beat(t * 3, hard: k); h.legs = 1 } else if how == "glide" { h.glide(t, 0.4); h.legs = 1; h.fan = 0.5 } else { h.turn = k }
            let (q, p) = h.bones(b, time: t); return Beast(kind: "gull", stand: m, turns: q, places: p, spread: h.fold < 0.9, young: v.count > 6 ? Float(v[6]) ?? 0 : 0, ground: n[2])
        }
    }
}
