import Foundation
import simd

/// The cats of the street. One is a grey tabby that lets itself be stroked, the other ginger and shy. They keep dry, they watch, and no car ever gets one: that is made sure of here, not hoped for.
final class LifeCats {
    typealias P2 = SIMD2<Float>
    struct Den: Decodable { let at: [Float], along: Float, half: [Float] }
    enum State { case sits, crouches, stands, goes, bolts, stroked }
    struct Cat {
        var coat: Int, state = State.sits, at: P2, yaw: Float, v: Float = 0, phase: Float = 0, t: Float = 0, goal = P2(), den: P2, under = false, up: Float = 0
        var hold = CatHold.sit, turn: Float = 0, nod: Float = 0, look: P2? = nil, next: Float = 0, blink: Float = 0, lids: Float = 0, pupil: Float = 0.7, said: Float = -30, sky: Float = 1, wet: Float = 0, gone: Float = 0, side: Float = 1, fore: Float = .nan, hind: Float = 0, comes = false          // the ground under the front paws and under the back ones
        var tame: Bool { coat == 0 }
    }
    private(set) var cats: [Cat] = []
    private let dens: [Den]; private var wait: Float = 1
    /// Somebody purrs, here, this loud.
    private(set) var purr: (at: V3, volume: Float)?
    init(_ d: [Den]) { dens = d }

    func clear() { cats = []; wait = 0 }
    /// For the test drive: a cat set down somewhere.
    func put(_ k: Int, _ p: P2) { guard k < cats.count else { return }; cats[k].at = p; cats[k].goal = p; cats[k].under = false; cats[k].t = 0; cats[k].state = .sits }
    private func rough(_ a: P2, _ b: P2, _ w: LifeWorld) -> Bool { let n = max(2, Int(simd_distance(a, b) / 0.6)); for i in 1...n where w.clear(a + (b - a) * Float(i) / Float(n)).distance < 0.16 { return true }; return false }
    /// Somewhere dry: under a car that has stood for a while, or close to a wall with something over it.
    private func places(_ w: LifeWorld, _ from: P2, _ near: Float, _ far: Float, many: Int = 26) -> [(P2, Bool)] {
        var o: [(P2, Bool)] = dens.map { (P2($0.at[0], $0.at[1]), true) }.filter { let d = simd_distance($0.0, from); return d > near && d < far }
        for c in w.cars where c.mine && c.stood > 25 { let d = simd_distance(c.at, from); if d > near, d < far { o.append((c.at, true)) } }
        for i in 0..<many { let a = Float(i) * 2.39996, r = near + (far - near) * sqrt((Float(i) + 0.5) / Float(many)); var p = from + P2(cos(a), sin(a)) * r; var c = w.clear(p); if c.distance > 2.2 { continue }; p -= c.away * (c.distance - 0.42); c = w.clear(p); if c.distance > 0.3, c.distance < 0.6, w.dry(V3(p.x, p.y, w.height(p) + 0.5)), abs(w.height(p) - w.height(p + c.away * 0.6)) < 0.05, street(p, c.away, w) { o.append((p, false)) } }
        return o
    }
    /// Straight out from the wall lies the road, with nothing in between: else it is a room, a yard or a shaft.
    private func street(_ p: P2, _ out: P2, _ w: LifeWorld) -> Bool { for k in 1...18 { let q = p + out * Float(k) * 0.5; if w.clear(q).distance < 0.15 { return false }; if w.road(q) { return true } }; return false }
    private func danger(_ p: P2, _ w: LifeWorld) -> (P2, Float)? {                  // from which way, how soon
        var worst: (P2, Float)?
        for c in w.cars where c.speed > 0.6 {
            let q = p - c.at, side = P2(-c.ahead.y, c.ahead.x), x = simd_dot(q, side), y = simd_dot(q, c.ahead); guard abs(x) < c.half.x + 1.1, y > -c.half.y - 0.5 else { continue }
            let soon = max(0, y - c.half.y) / max(1, c.speed); if soon < 2.6, soon < worst?.1 ?? 9 { worst = (side * (x >= 0 ? 1 : -1), soon) }
        }
        return worst
    }

    func step(_ dt: Float, _ w: LifeWorld, most: Int, quiet: Bool) {
        purr = nil; wait -= dt
        let many = cats.count; cats.removeAll { let d = simd_distance($0.at, P2(w.eye.x, w.eye.y)); return d > 75 || (d > 22 || $0.gone > 1) && !w.seen(V3($0.at.x, $0.at.y, 0.3)) && ($0.state == .bolts || many > most || d > 45) }
        if cats.count < most, wait < 0 {
            wait = 2.5; let from = P2(w.eye.x, w.eye.y), coat = cats.contains { $0.coat == 0 } ? 1 : 0
            let p = places(w, from, 9, 45, many: 160).filter { q in !cats.contains { simd_distance($0.at, q.0) < 9 } && (w.fresh || !w.seen(V3(q.0.x, q.0.y, 0.3)) || simd_distance(q.0, from) > 28) && danger(q.0, w) == nil }
            if let q = p.min(by: { simd_distance($0.0, from) * ($0.1 ? 0.6 : 1) < simd_distance($1.0, from) * ($1.1 ? 0.6 : 1) }) { let c = w.clear(q.0); cats.append(Cat(coat: coat, state: q.1 ? .crouches : .sits, at: q.0, yaw: q.1 ? lifeChance(Int(q.0.x * 10)) * 6 : atan2(c.away.x, -c.away.y), den: q.0, under: q.1)) }
        }
        for i in cats.indices { var c = cats[i]; one(&c, dt, w, quiet); cats[i] = c }
    }

    private func flee(_ c: inout Cat, _ w: LifeWorld, from: P2) {
        let away = simd_normalize(from + P2(1e-4, 0)); var best: (P2, Float)?
        for (p, _) in places(w, c.at, 5, 26) { let d = p - c.at, l = simd_length(d), s = simd_dot(d / l, away) * 8 - l * 0.12 + (w.foot.map { min(12, simd_distance($0, p)) } ?? 6) * 0.5; if simd_dot(d, away) > -0.2 * l, !rough(c.at, p, w), s > best?.1 ?? -99 { best = (p, s) } }
        for k in 0..<12 { let a = Float(k) * 0.5236, d = P2(cos(a), sin(a)), p = c.at + d * 14; let s = simd_dot(d, away) * 8 - 3; if !rough(c.at, p, w), s > best?.1 ?? -99 { best = (p, s) } }
        c.goal = best?.0 ?? c.at + away * 8; c.state = .bolts; c.comes = false; c.t = 0; c.look = nil
    }

    private func one(_ c: inout Cat, _ dt: Float, _ w: LifeWorld, _ quiet: Bool) {
        c.t += dt; let me = V3(c.at.x, c.at.y, w.height(c.at) + 0.2); func to(_ x: inout Float, _ y: Float, _ r: Float) { x += (y - x) * min(1, dt * r) }
        let foot = w.foot.map { ($0, simd_distance($0, c.at)) }
        // On a kerb the front stands lower than the back, or higher: each pair of paws on its own ground, and up or down in a moment, not at once.
        defer { let f = P2(sin(c.yaw), -cos(c.yaw)) * 0.13, a = w.height(c.at + f), b = w.height(c.at - f); if c.fore.isNaN { c.fore = a; c.hind = b } else { to(&c.fore, a, 9 + c.v * 5); to(&c.hind, b, 9 + c.v * 5) } }
        // cars first: it hears them long before they are there
        if let d = danger(c.at, w), c.state != .bolts || c.t > 0.3 && d.1 < 1.0 { flee(&c, w, from: d.0) }
        if c.under, let m = w.cars.first(where: { $0.mine && simd_distance($0.at, c.at) < 2.5 }), m.stood < 1 || foot.map({ $0.1 < 2.6 }) == true && !c.tame { flee(&c, w, from: P2(-m.ahead.y, m.ahead.x) * (simd_dot(c.at - m.at, P2(-m.ahead.y, m.ahead.x)) > 0 ? 1 : -1)) }          // the door, the engine
        if let b = w.bang, simd_distance(b, me) < 45, c.state != .bolts { flee(&c, w, from: c.at - P2(b.x, b.y)) }
        for k in w.cars where abs(k.speed) > 0.3 {                              // and if one is upon it all the same, it is already gone from there
            let q = c.at - k.at, s = P2(-k.ahead.y, k.ahead.x), x = simd_dot(q, s), y = simd_dot(q, k.ahead), wide = k.half.x + 0.45, long = k.half.y + 0.45 + k.speed * 0.12
            if abs(x) < wide, abs(y) < long { c.at += s * (x >= 0 ? 1 : -1) * min(wide - abs(x), dt * 13); if c.state != .bolts { flee(&c, w, from: s * (x >= 0 ? 1 : -1)) } }
        }
        if !c.under, c.state != .bolts, let f = w.folk.first(where: { simd_distance($0, c.at) < (c.tame ? 0.7 : 1.6) }) { flee(&c, w, from: c.at - f) }          // nobody walks over a cat
        // Jules
        if let (f, d) = foot, c.state != .bolts, c.state != .stroked {
            if d < 9 { c.look = f }
            let bold: Float = c.tame ? 0.45 + 0.65 * max(0, w.pace - 1.5) : 2.4 + 0.9 * w.pace
            if d < bold { flee(&c, w, from: c.at - f) }
            else if c.tame, d < 2.6, w.pace < 1.6, c.state == .sits || c.state == .crouches { c.state = .stands; c.t = 0; if w.clock - c.said > 14, !quiet { c.said = w.clock; w.play("cat_street_mew", me, 0.55, 1) } }
            else if c.state == .stands, d > 4.5, c.t > 3 { c.state = c.under ? .crouches : .sits; c.t = 0 }
        }
        if c.state == .stroked { if c.t > 7 || foot.map({ $0.1 > 2.2 }) ?? true { c.state = .stands; c.t = 0 } else { purr = (me, simd_smoothstep(0, 1, c.t) * 0.7) } }
        if c.state == .sits || c.state == .crouches, foot?.1 ?? 99 > 12, c.t > 40 + 40 * lifeChance(c.coat, Int(w.clock / 60)) {          // it goes for a walk, from one dry place to the next
            if let p = places(w, c.at, 4, 18).filter({ !rough(c.at, $0.0, w) && danger($0.0, w) == nil }).randomElement() { c.goal = p.0; c.den = p.0; c.under = p.1; c.state = .goes }; c.t = 0
        }
        // no cat sits in the rain: from wherever it ended up it goes to the nearest dry place, and not slowly
        let rained = w.rain > 0.15 && !c.under && !w.dry(me)
        if rained, c.t > 0.8, c.state == .sits || c.state == .crouches || c.state == .stands {
            if let p = places(w, c.at, 0.6, 30, many: 90).filter({ !rough(c.at, $0.0, w) && danger($0.0, w) == nil }).min(by: { simd_distance($0.0, c.at) < simd_distance($1.0, c.at) }) { c.goal = p.0; c.den = p.0; c.under = p.1; c.state = .goes }; c.t = 0
        }
        var hold: CatHold, rate: Float = 5
        switch c.state {
        case .sits: hold = .sit; c.v = 0
        case .crouches: hold = .crouch; c.v = 0
        case .stands: hold = .stand; c.v = 0; if c.tame, let d = foot?.1, d < 2.6 { hold[.tail] = 1.9; hold[.curl] = -0.02 + 0.03 * sin(w.clock * 1.1) }          // tail up: hello
        case .stroked: hold = .lean; c.v = 0; let a = sin(c.t * 2.2); hold[.tip] = 0.30 * a * c.side; hold[.turn] = 0.35 * a * c.side; hold[.arch] = 0.055 + 0.03 * a; hold[.side] = 0.10 * a; rate = 4
        case .goes, .bolts:
            let run = c.state == .bolts; var d = c.goal - c.at; let l = simd_length(d); d /= max(l, 0.01); let k = w.clear(c.at + P2(sin(c.yaw), -cos(c.yaw)) * 0.35); if k.distance < 0.35 { d += k.away * (0.35 - k.distance) * 5 }
            let a = nearAngle(atan2(d.x, -d.y) - c.yaw), top: Float = run ? 7.2 : c.comes ? 1.0 : rained ? 0.9 + 1.5 * min(1, w.rain) : 0.75; c.yaw += simd_clamp(a * 9, run ? -11 : -3.5, run ? 11 : 3.5) * dt
            c.v += simd_clamp(min(top, run ? 2 + l * 2.2 : 0.25 + l) * max(0.25, cos(a)) - c.v, -dt * 16, dt * (run ? 15 : 1.5)); c.at += P2(sin(c.yaw), -cos(c.yaw)) * c.v * dt
            let after = w.clear(c.at); if after.distance < 0.14 { c.at += after.away * (0.14 - after.distance) }
            let g = CatHold.going(c.v, c.phase); c.phase += dt * c.v / g.stride; c.phase -= c.phase.rounded(.down); hold = CatHold.going(c.v, c.phase).0; hold[.side] += simd_clamp(a, -1, 1) * 0.10; rate = 22; c.gone = run ? c.gone + dt : 0; c.look = nil
            if c.comes, !run, foot?.1 ?? 9 < 1.0 { c.state = .stroked; c.side = lifeChance(Int(w.clock * 3)) < 0.5 ? 1 : -1; c.comes = false; c.t = 0; c.v = 0 }
            else if l < 0.25 || run && c.t > 5 { c.comes = false; c.state = run || c.under ? .crouches : .sits; c.under = w.cars.contains { $0.speed < 0.1 && simd_distance($0.at, c.at) < 1.5 } || dens.contains { simd_distance(P2($0.at[0], $0.at[1]), c.at) < 1.5 }; c.t = 0; c.v = 0 }
        }
        // where it looks; now and then a slow blink
        if c.look == nil || foot?.1 ?? 99 > 9, w.clock > c.next { c.next = w.clock + 1.5 + 4 * lifeChance(c.coat, Int(w.clock * 5)); c.look = w.cars.filter { simd_distance($0.at, c.at) < 25 && $0.speed > 1 }.first?.at ?? c.at + P2(sin(c.yaw + (lifeChance(c.coat, Int(w.clock * 5) + 1) - 0.5) * 2.2), -cos(c.yaw + (lifeChance(c.coat, Int(w.clock * 5) + 1) - 0.5) * 2.2)) * 5 }
        if c.state != .stroked, c.state != .bolts, c.state != .goes, let l = c.look { let d = l - c.at, a = simd_clamp(nearAngle(atan2(d.x, -d.y) - c.yaw), -1.35, 1.35), far = simd_length(d); to(&c.turn, a, 7); to(&c.nod, foot.map { $0.0 == l } == true ? -simd_clamp(atan2(1.25, far), 0, 0.50) : 0, 5); hold[.turn] += c.turn; hold[.head] += c.nod * 0.7; hold[.neck] += c.nod * 0.3 } else { to(&c.turn, 0, 6); to(&c.nod, 0, 6) }
        c.blink -= dt; if c.blink < -(3 + 5 * lifeChance(c.coat, Int(w.clock / 5))) { c.blink = c.tame && foot?.1 ?? 9 < 4 ? 1.1 : 0.16 }
        to(&c.lids, c.state == .stroked ? (sin(c.t * 1.5) > -0.2 ? 1 : 0.62) : c.blink > 0 ? 1 : 0.08, c.blink > 0.2 ? 6 : 26); to(&c.pupil, c.state == .bolts ? 1 : 0.40, 5)
        c.hold = CatHold.mix(c.hold, hold, min(1, dt * rate)); to(&c.sky, c.under && c.v < 0.1 ? 0.10 : 1, 6); to(&c.wet, w.dry(me) || c.under ? 0.05 : 0.9, 0.25)
    }

    /// The player's finger on one of them, close by. True when it lets itself be stroked.
    func touch(_ from: V3, _ way: V3, _ w: LifeWorld) -> Bool? {
        for i in cats.indices { let p = V3(cats[i].at.x, cats[i].at.y, w.height(cats[i].at) + 0.17), k = max(0, simd_dot(p - from, way)); guard simd_distance(from + way * k, p) < 0.30, simd_distance(from, p) < 3.4, cats[i].state != .bolts, cats[i].state != .stroked else { continue }
            let near = w.foot.map { simd_distance($0, cats[i].at) } ?? 9
            if cats[i].tame, near > 1.25 { let f = w.foot ?? cats[i].at; cats[i].goal = f + simd_normalize(cats[i].at - f + P2(1e-4, 0)) * 0.72; cats[i].under = false; cats[i].comes = true; cats[i].state = .goes; cats[i].t = 0; return true }          // too far for a hand: it comes over
            if near > 2.2 { return false }
            if cats[i].tame { cats[i].state = .stroked; cats[i].t = 0; cats[i].side = lifeChance(Int(w.clock * 3)) < 0.5 ? 1 : -1; return true }; var c = cats[i]; flee(&c, w, from: c.at - P2(from.x, from.y)); cats[i] = c; return false }
        return nil
    }
    func beasts(_ b: Joints, _ w: LifeWorld) -> [Beast] {
        cats.map { c in let level = c.fore.isNaN ? w.height(c.at) : (c.fore + c.hind) / 2, g = level, way = c.hold.settled; var (q, p) = c.hold.bones(b, time: w.clock + Float(c.coat) * 5)
            let size: Float = c.coat == 0 ? 1 : 1.06, lean = float4x4(simd_quatf(angle: c.fore.isNaN ? 0 : atan2(c.hind - c.fore, 0.26), axis: V3(1, 0, 0))), stand = LifeStreet.stand(V3(c.at.x, c.at.y, g), c.yaw, size) * lean
            if let l = c.look { let m = (LifeStreet.stand(V3(c.at.x, c.at.y, g), c.yaw) * lean).inverse * V4(l.x, l.y, w.foot == l ? w.eye.z : g + 0.4, 1); CatHold.gaze(&q, p, b, at: V3(m.x, m.y, m.z)) }
            return Beast(kind: "cat", stand: stand, turns: q, places: p, pupil: c.pupil, lids: c.lids, sky: c.sky, wet: c.wet * w.rain, coat: c.coat, ground: min(c.fore.isNaN ? g : c.fore, g), id: 1000 + c.coat, seen: w.seen(V3(c.at.x, c.at.y, g + 0.15)), sits: way.sits, lies: way.lies) }
    }
}
