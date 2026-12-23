import Foundation
import simd

/// What the animals can know of the street, once a frame.
struct LifeWorld {
    struct Car { var at: SIMD2<Float>, ahead: SIMD2<Float>, speed: Float, half: SIMD2<Float>, mine: Bool, stood: Float }
    var eye: V3, look: V3, foot: SIMD2<Float>?, pace: Float = 0             // the lens, which way it looks; Jules on foot, and how fast
    var cars: [Car], clock: Float, rain: Float
    var height: (SIMD2<Float>) -> Float, clear: (SIMD2<Float>) -> (distance: Float, away: SIMD2<Float>), dry: (V3) -> Bool, road: (SIMD2<Float>) -> Bool, wind: (SIMD2<Float>) -> SIMD2<Float>
    var play: (String, V3, Float, Float) -> Void                            // a sound, where, how loud, how fast
    var fresh = false                                                       // Jules has just been put down here: whoever lives here is here already
    var folk: [SIMD2<Float>] = []                                           // passers-by on their feet
    var bang: V3? = nil                                                     // something loud, just now
    func seen(_ p: V3) -> Bool { let d = p - eye, l = simd_length(d); return l < 2 || simd_dot(d / max(l, 0.01), look) > 0.55 }
}

/// Herring gulls: on posts, lamps and the quay, until somebody comes too near; then up, out over the water, round in the wind, and down again somewhere else.
final class LifeGulls {
    typealias P2 = SIMD2<Float>
    struct Perch { var at: V3, yaw: Float }
    enum State { case sits, crouches, flies, lands, settles }
    struct Gull {
        var id: Int, state = State.sits, perch: Int, at: V3, yaw: Float, v = V3(), bank: Float = 0, pitch: Float = 0, beat: Float = 0, hard: Float = 0, t: Float = 0, away: Float = 0, goal = V3(), round: Float = 0
        var turn: Float = 0, want: Float = 0, next: Float = 0, cry: Float = 0, long: Float = 0, hold = GullHold(), wings: Float = 0, step: Float = 0, dy: Float = 0, stay: Float = 60
        var size: Float { 0.94 + 0.12 * lifeChance(id, 1) }; var young: Float { lifeChance(id, 2) < 0.3 ? 0.75 + 0.25 * lifeChance(id, 3) : 0 }
        var tint: V3 { V3(repeating: 0.93 + 0.07 * lifeChance(id, 4)) }; var nerve: Float { 0.8 + 0.6 * lifeChance(id, 5) }
    }
    private(set) var gulls: [Gull] = []
    let perches: [Perch]; private var number = 0
    init(_ p: [Perch]) { perches = p }

    func clear() { gulls = [] }
    private func free(_ k: Int) -> Bool { !gulls.contains { $0.perch == k } }
    private func safe(_ p: V3, _ w: LifeWorld) -> Bool { (w.foot.map { simd_distance($0, P2(p.x, p.y)) > 9 } ?? true) && !w.cars.contains { $0.speed > 1 && simd_distance($0.at, P2(p.x, p.y)) < 12 + $0.speed && p.z < 3 } }

    func step(_ dt: Float, _ w: LifeWorld, most: Int) {
        let many = gulls.count; gulls.removeAll { let d = simd_distance($0.at, w.eye); return d > 170 || (d > 60 && !w.seen($0.at) && many > most) }
        if gulls.count > most, let k = gulls.indices.filter({ !w.seen(gulls[$0].at) || simd_distance(gulls[$0].at, w.eye) > 130 }).max(by: { simd_distance(gulls[$0].at, w.eye) < simd_distance(gulls[$1].at, w.eye) }) { gulls.remove(at: k) }
        if gulls.count < most {                                                 // one more, where nobody sees it come
            let k = perches.indices.filter { let d = simd_distance(perches[$0].at, w.eye); return d > (w.fresh ? 0 : 35) && d < 120 && (w.fresh || !w.seen(perches[$0].at) || d > 90) && free($0) }.min { lifeChance($0, number) + simd_distance(perches[$0].at, w.eye) / 60 < lifeChance($1, number) + simd_distance(perches[$1].at, w.eye) / 60 }
            if let k { number += 1; let p = perches[k]; gulls.append(Gull(id: number * 13 + k, perch: k, at: p.at, yaw: p.yaw, next: w.clock + 2)); if number % 3 == 1 { let i = gulls.count - 1; gulls[i].state = .flies; gulls[i].wings = 1; gulls[i].hold.fold = 0; gulls[i].t = 3; gulls[i].away = 15 + 30 * lifeChance(number); gulls[i].perch = -1 - gulls[i].id; gulls[i].at = V3(p.at.x, min(p.at.y - 14, -36), 11 + 6 * lifeChance(number, 1)); gulls[i].v = quatDir(p.yaw) * 9; gulls[i].goal = gulls[i].at } else { gulls[gulls.count - 1].stay = 20 + 90 * lifeChance(number, 2) } }
        }
        for i in gulls.indices { var g = gulls[i]; one(&g, dt, w); gulls[i] = g }
    }

    private func scared(_ g: Gull, _ w: LifeWorld) -> Bool {
        let p = P2(g.at.x, g.at.y)
        if let f = w.foot { let d = simd_distance(V3(f.x, f.y, w.height(f) + 1), g.at); if d < (1.6 + 1.1 * w.pace) * g.nerve { return true } }
        for c in w.cars where c.speed > 1.5 { let d = simd_distance(c.at, p); if d < (g.at.z > 3 ? 3.5 : 4.5 + c.speed * 0.45) * g.nerve { return true } }
        if g.at.z - w.height(p) < 1.5, w.folk.contains(where: { simd_distance($0, p) < 1.3 * g.nerve }) { return true }          // town gulls let people come close, not over them
        if let b = w.bang, simd_distance(b, g.at) < 60 { return true }
        return false
    }

    private func one(_ g: inout Gull, _ dt: Float, _ w: LifeWorld) {
        g.t += dt; g.cry = max(0, g.cry - dt); g.long = max(0, g.long - dt); let t = w.clock + Float(g.id) * 3.7, wind = w.wind(P2(g.at.x, g.at.y)), blow = simd_length(wind); func to(_ x: inout Float, _ y: Float, _ rate: Float) { x += (y - x) * min(1, dt * rate) }
        func quat(_ a: Float) -> V3 { quatDir(a) }
        switch g.state {
        case .sits, .settles:
            // a head that is never still: it jumps from one thing to the next, and the eye that looks at you is the one on the side
            if w.clock > g.next { let k = lifeChance(g.id, Int(w.clock * 10)); g.next = w.clock + 0.5 + 3.2 * lifeChance(g.id, Int(w.clock * 10) + 7); g.want = (k - 0.5) * 2.2
                if let f = w.foot, simd_distance(f, P2(g.at.x, g.at.y)) < 7 { let d = f - P2(g.at.x, g.at.y), a = nearAngle(atan2(d.x, -d.y) - g.yaw); g.want = simd_clamp(a - 1.0 * (a > 0 ? 1 : -1), -1.6, 1.6); g.next = w.clock + 0.5 }
                if k > 0.93, g.state == .sits, g.long == 0, simd_distance(g.at, w.eye) < 60 { g.long = 2.6; w.play("gull_long", g.at + V3(0, 0, 0.35), 0.8, 0.94 + 0.12 * lifeChance(g.id, 9)) }
            }
            to(&g.turn, g.want, 16); if g.state == .settles { to(&g.wings, 0, 9); if g.t > 0.8 { g.state = .sits; g.wings = 0 } }
            if g.state == .sits, blow > 3 { let a = atan2(-wind.x, wind.y), d = nearAngle(a - g.yaw); if abs(d) > 0.5 { g.yaw += d * min(1, dt * 0.7); g.step = min(1, g.step + dt * 4) } else { g.step = max(0, g.step - dt * 4) } } else { g.step = max(0, g.step - dt * 4) }          // it stands with its bill to the wind
            if g.state == .sits { g.stay -= dt; let bored = g.stay < 0, now = scared(g, w); if bored || now { g.state = .crouches; g.t = 0; if now, g.cry == 0 { g.cry = 1.2; w.play(lifeChance(g.id, Int(w.clock)) < 0.5 ? "gull_alarm_1" : "gull_alarm_2", g.at + V3(0, 0, 0.35), 0.9, 0.93 + 0.14 * lifeChance(g.id, 8)) } } }
        case .crouches:
            to(&g.wings, 1, 16)
            if g.t > 0.20 {
                g.state = .flies; g.t = 0; g.away = 22 + 40 * lifeChance(g.id, Int(w.clock)); g.beat = 0; g.perch = -1 - g.id; w.play("gull_wings", g.at, 0.8, 1)
                let from = w.foot ?? P2(w.eye.x, w.eye.y); var d = P2(g.at.x, g.at.y) - from; d = d / max(0.1, simd_length(d)) + P2(0, -0.9); let c = w.clear(P2(g.at.x, g.at.y)); if c.distance < 1.5 { d += c.away * 1.5 }
                g.yaw = atan2(d.x, -d.y); g.v = quat(g.yaw) * 2.6 + V3(0, 0, 2.9); g.goal = g.at + quat(g.yaw) * 30 + V3(0, 0, 12)
            }
        case .flies, .lands:
            var aim = g.goal - g.at, flat = simd_length(P2(aim.x, aim.y)); let climbs = g.state == .flies && g.t < 2.2
            if g.state == .flies {
                if flat < 9 || g.round == 0 && g.t > 5 { g.round += 1; let a = lifeChance(g.id, Int(g.round) + 40) * 6.283, r = 14 + 34 * lifeChance(g.id, Int(g.round) + 90), c = P2(simd_clamp(w.eye.x + 10 * sin(Float(g.id)), -230, 90), min(w.eye.y, 5) - 38); g.goal = V3(c.x + r * cos(a) * 1.4, min(-34, c.y + r * sin(a)), 9 + 13 * lifeChance(g.id, Int(g.round) + 140)); aim = g.goal - g.at; flat = simd_length(P2(aim.x, aim.y)) }
                if g.t > g.away { let list = perches.indices.filter { free($0) && safe(perches[$0].at, w) && simd_distance(perches[$0].at, g.at) < 130 }; if let k = list.min(by: { simd_distance(perches[$0].at, g.at) * (0.6 + lifeChance(g.id + $0, Int(g.away))) < simd_distance(perches[$1].at, g.at) * (0.6 + lifeChance(g.id + $1, Int(g.away))) }) { g.perch = k; g.state = .lands; g.goal = perches[k].at } else { g.away = g.t + 8 } }
                if g.cry == 0, lifeChance(g.id, Int(w.clock * 1.5) + 500) > 0.965 { g.cry = 1.1; w.play("gull_call_\(1 + (g.id + Int(w.clock)) % 3)", g.at, 0.9, 0.92 + 0.16 * lifeChance(g.id, 8)) }
            } else if !safe(g.goal, w), flat < 25 { g.perch = -1 - g.id; g.state = .flies; g.t = 3; g.away = 18; g.round += 1; g.goal = g.at + V3(0, -25, 9) }
            let near = g.state == .lands ? simd_smoothstep(16, 2.0, flat) : 0
            if g.state == .lands, near > 0 { aim.z += 0.9 * simd_smoothstep(1.0, 6, flat) }                      // it comes in a little above, and drops the last hand's breadth
            let speed = climbs ? min(8, 3.5 + g.t * 3) : simd_mix(10.5, max(1.1, min(5, flat * 0.9)), near), turnTo = nearAngle(atan2(aim.x, -aim.y) - g.yaw), most: Float = near > 0.4 ? 3.5 : 1.15, rate = simd_clamp(turnTo * 1.6, -most, most)
            to(&g.bank, near > 0.4 ? rate * 0.1 : atan(rate * speed / 9.8), 4); g.yaw += rate * dt
            let rise = climbs ? 2.8 : simd_clamp(aim.z * (near > 0 ? 1.4 : 0.35), near > 0 ? -2.5 : -2.2, 2.2), goes = quat(g.yaw) * speed
            g.v += (V3(goes.x, goes.y, rise) - g.v) * min(1, dt * (near > 0.5 ? 6 : 2.4)); g.at += (g.v + V3(wind.x, wind.y, 0) * 0.28 * (1 - near) + V3(0, 0, sin(t * 0.9) * 0.25 * (1 - near))) * dt
            if g.state == .flies, g.at.z - w.height(P2(g.at.x, g.at.y)) < 5 { let c = w.clear(P2(g.at.x + g.v.x * 0.35, g.at.y + g.v.y * 0.35)); if c.distance < 1.1 { let k = (1.1 - c.distance) * dt * 7; g.at.x += c.away.x * k; g.at.y += c.away.y * k; g.v.x += c.away.x * k * 4; g.v.y += c.away.y * k * 4 } }          // round the kiosk, not through it
            if g.state == .lands, flat < 1.6 { let d = V3(aim.x, aim.y, 0) / max(flat, 0.01); g.at += (d * max(0.9, flat * 1.4) - V3(g.v.x, g.v.y, 0)) * dt; g.v.x *= 0.8; g.v.y *= 0.8 }          // the last metre it does not circle: it reaches with its feet
            let need = climbs ? 1 : near > 0.25 ? 0.75 * simd_smoothstep(0.4, 3, flat) + 0.1 : simd_clamp(g.v.z * 0.45 + (sin(t * 0.35) > 0.55 ? 0.35 : 0), 0, 0.7); to(&g.hard, need, 5); to(&g.wings, 1, 14)
            g.beat += dt * (2.6 + 2.0 * g.hard); to(&g.pitch, near > 0 ? -0.75 * simd_smoothstep(7, 1.5, flat) : -simd_clamp(g.v.z * 0.10, -0.25, 0.4), 6); to(&g.turn, simd_clamp(turnTo * 0.4, -0.5, 0.5), 5)
            if g.state == .lands, flat < 0.22, abs(g.at.z - g.goal.z) < 0.30 { g.state = .settles; g.stay = 25 + 90 * lifeChance(g.id, Int(w.clock)); g.t = 0; g.v = .zero; g.want = 0; g.dy = 0 }
        }
        if g.state == .settles || g.state == .sits, g.perch >= 0 { let p = perches[g.perch].at; g.at += (p - g.at) * min(1, dt * 10); to(&g.pitch, 0, 8); to(&g.bank, 0, 8); to(&g.hard, 0, 8) }
        // how it holds itself
        var h = GullHold(), b = h; let down = g.state == .flies ? 0 : g.state == .lands ? simd_smoothstep(9, 3, simd_distance(g.at, g.goal)) : 1
        b.beat(g.beat, hard: g.hard); var l = GullHold(); l.glide(t, simd_clamp(blow / 12, 0.1, 1)); let k = simd_smoothstep(0.06, 0.24, g.hard)
        func mix(_ a: Float, _ c: Float) -> Float { a + (c - a) * k }
        h.lift = mix(l.lift, b.lift); h.twist = mix(l.twist, b.twist); h.droop = mix(l.droop, b.droop); h.sweep = mix(l.sweep, b.sweep); h.wrist = mix(l.wrist, b.wrist); h.fold = mix(l.fold, b.fold); let wide = simd_smoothstep(0, 1, g.wings)
        if g.state == .crouches { h.lift = 0.75 * wide; h.neck = 0.35; h.wrist = 0.3 } else if g.state == .settles { h.lift = 0.45 * wide }
        h.fold += (1 - h.fold) * (1 - wide); h.lift *= wide; h.droop *= wide; h.twist *= wide; h.wrist *= wide; h.uneven = -0.10 * g.bank
        h.legs = 1 - down; h.step = g.step; h.stride = t * 1.6; h.turn = g.turn; h.fan = g.state == .lands ? 1 : g.state == .flies ? 0.25 + abs(g.bank) * 0.6 : 0.2 * wide; h.tail = g.state == .lands ? 0.35 * down : 0.05 - g.pitch * 0.2
        h.neck += (1 - down) * 0.75 + 0.03 * sin(t * 1.7) * down; h.head = g.state == .flies || g.state == .lands ? -g.pitch * 0.8 : 0
        if g.long > 0 { let u = 2.6 - g.long, low = simd_smoothstep(0, 0.35, u) * (1 - simd_smoothstep(0.6, 0.9, u)), up = simd_smoothstep(0.7, 1.0, u) * (1 - simd_smoothstep(2.2, 2.6, u)); h.neck += 0.9 * low - 0.15 * up; h.head += 0.5 * low - 0.75 * up; h.open = u < 0.35 ? 0 : 0.55 + 0.45 * sin(u * 19); h.turn = 0 } else if g.cry > 0.75 { h.open = 0.9 * sin((1.2 - g.cry) / 0.45 * .pi); h.head -= 0.12 }
        g.hold = h
    }

    func beasts(_ b: Joints, _ w: LifeWorld) -> [Beast] {
        gulls.map { g in
            let (q, p) = g.hold.bones(b, time: w.clock + Float(g.id)); let R = turnZ(g.yaw) * turnX(g.pitch) * turnY(-g.bank), s = g.size, ground = w.height(P2(g.at.x, g.at.y)), c = V3(0, 0, 0.215 * s)
            var m = float4x4(R) * float4x4(diagonal: V4(s, s, s, 1)); m.columns.3 = V4(g.at + c - R.act(c), 1); return Beast(kind: "gull", stand: m, turns: q, places: p, spread: g.hold.fold < 0.90, tint: g.tint, young: g.young, sky: 1 - 0.72 * simd_smoothstep(-31, -46, g.at.y) * simd_smoothstep(2, 7, g.at.z) - (g.at.z > 6 && g.at.y > -31 ? 0.45 : 0), wet: 0.2 * w.rain, ground: g.at.z - ground < 0.1 ? ground : g.perch >= 0 ? g.at.z : ground, id: g.id, seen: w.seen(g.at))
        }
    }
}
private func quatDir(_ a: Float) -> V3 { V3(sin(a), -cos(a), 0) }
