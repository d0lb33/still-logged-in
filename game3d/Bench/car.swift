import Foundation
import simd

// Drives the car over made-up ground, says how it went, and leaves paths to draw. Bench/car.sh runs it.

typealias F2 = SIMD2<Float>
typealias F3 = SIMD3<Float>

/// Flat, unless told otherwise. Walls are boxes: middle, half size, angle.
final class Stage: Ground {
    struct Wall { var at: F2, half: F2, c: Float = 1, s: Float = 0 }
    var walls: [Wall] = []
    var high: ((F2) -> Float)?
    var kind: ((F2) -> Surface)?
    var lean = F3(0, 0, 1)
    let reach: Float = 3
    var asked = 0
    func height(_ p: F2) -> Float { asked += 1; return high?(p) ?? 0 }
    func normal(_ p: F2) -> F3 { asked += 1; return lean }
    func surface(_ p: F2) -> Surface { asked += 1; return kind?(p) ?? .tar }
    func clear(_ p: F2) -> (distance: Float, away: F2) {
        asked += 1
        var best = reach, away = F2()
        for w in walls {
            let d = p - w.at, l = F2(d.x * w.c + d.y * w.s, -d.x * w.s + d.y * w.c), q = simd_abs(l) - w.half
            func world(_ v: F2) -> F2 { F2(v.x * w.c - v.y * w.s, v.x * w.s + v.y * w.c) }
            if q.x <= 0, q.y <= 0 { return (0, world(q.x > q.y ? F2(l.x < 0 ? -1 : 1, 0) : F2(0, l.y < 0 ? -1 : 1))) }
            let o = simd_max(q, F2()), r = simd_length(o)
            if r < best { best = r; away = world(F2(l.x < 0 ? -o.x : o.x, l.y < 0 ? -o.y : o.y) / r) }
        }
        return (best, away)
    }
    /// A long wall along the direction `yaw`, its face through `at`, solid to the right of that direction.
    func wall(_ at: F2, yaw: Float, long: Float = 200, thick: Float = 2) {
        let f = F2(sin(yaw), cos(yaw)), r = F2(f.y, -f.x)
        walls.append(Wall(at: at + r * thick / 2, half: F2(thick / 2, long), c: r.x, s: r.y))
    }
}

/// The real roads and the real hill, if the plan is there.
final class Town: Ground {
    let plan: CityPlan, wide: Int, tall: Int, grid: [Float]
    private var near: [[(a: F2, b: F2, half: Float)]] = [], columns = 0, rows = 0, low = F2()
    init?(_ folder: URL) {
        guard let d = try? Data(contentsOf: folder.appendingPathComponent("plan.json")), let p = try? JSONDecoder().decode(CityPlan.self, from: d),
              let n = try? Data(contentsOf: folder.appendingPathComponent("height.npy")), n.count > 128 else { return nil }
        plan = p
        let head = Int(n[8]) + Int(n[9]) << 8, text = String(decoding: n[10..<10 + head], as: UTF8.self)
        let shape = text.components(separatedBy: "(")[1].components(separatedBy: ")")[0].split(separator: ",").compactMap { Int($0.trimmingCharacters(in: .whitespaces)) }
        tall = shape[0]; wide = shape[1]
        let body = Data(n[(10 + head)...]), count = tall * wide
        if text.contains("f8") { grid = body.withUnsafeBytes { b in (0..<count).map { Float(b.loadUnaligned(fromByteOffset: $0 * 8, as: Double.self)) } } }
        else { grid = body.withUnsafeBytes { b in (0..<count).map { b.loadUnaligned(fromByteOffset: $0 * 4, as: Float.self) } } }
        low = F2(p.bounds[0], p.bounds[1])
        columns = Int((p.bounds[2] - p.bounds[0]) / 16) + 1; rows = Int((p.bounds[3] - p.bounds[1]) / 16) + 1
        near = .init(repeating: [], count: columns * rows)
        for e in p.edges {
            for i in 1..<e.points.count {
                let a = F2(e.points[i - 1].x, e.points[i - 1].y), b = F2(e.points[i].x, e.points[i].y), h = e.width / 2
                let lo = (simd_min(a, b) - h - low) / 16, hi = (simd_max(a, b) + h - low) / 16
                for y in max(0, Int(lo.y))...min(rows - 1, max(0, Int(hi.y))) { for x in max(0, Int(lo.x))...min(columns - 1, max(0, Int(hi.x))) { near[y * columns + x].append((a, b, h)) } }
            }
        }
    }
    func hill(_ p: F2) -> Float {
        let f = simd_clamp((p - low) / 0.5 - 0.5, F2(), F2(Float(wide) - 1.001, Float(tall) - 1.001)), i = Int(f.x), j = Int(f.y), a = f.x - Float(i), b = f.y - Float(j)
        return (grid[j * wide + i] * (1 - a) + grid[j * wide + i + 1] * a) * (1 - b) + (grid[(j + 1) * wide + i] * (1 - a) + grid[(j + 1) * wide + i + 1] * a) * b
    }
    func onRoad(_ p: F2) -> Bool {
        let x = Int((p.x - low.x) / 16), y = Int((p.y - low.y) / 16)
        guard x >= 0, y >= 0, x < columns, y < rows else { return false }
        for s in near[y * columns + x] {
            let d = s.b - s.a, t = simd_clamp(simd_dot(p - s.a, d) / simd_length_squared(d), 0, 1)
            if simd_distance_squared(p, s.a + d * t) < s.half * s.half { return true }
        }
        return false
    }
    let reach: Float = 3
    func height(_ p: F2) -> Float { hill(p) + (onRoad(p) ? 0 : plan.kerb) }
    func normal(_ p: F2) -> F3 { let e: Float = 0.8; return simd_normalize(F3((hill(p - F2(e, 0)) - hill(p + F2(e, 0))) / (2 * e), (hill(p - F2(0, e)) - hill(p + F2(0, e))) / (2 * e), 1)) }
    func surface(_ p: F2) -> Surface { onRoad(p) ? .tar : .slab }
    func clear(_ p: F2) -> (distance: Float, away: F2) { (reach, F2()) }
}

/// What a thumb is like: it sees late, moves at a finite speed, and is a little coarse.
struct Finger {
    var late: [Float] = [], at: Float = 0
    mutating func move(_ to: Float, _ dt: Float) -> Float {
        late.append(simd_clamp(to, -1, 1))
        let seen = late.count > Int(0.16 / dt) ? late.removeFirst() : 0
        at += simd_clamp(seen - at, -7 * dt, 7 * dt)
        return (at * 12).rounded() / 12
    }
}

struct Dice { var s: UInt64; mutating func next() -> Float { s ^= s << 13; s ^= s >> 7; s ^= s << 17; return Float(s % 1_000_003) / 1_000_003 } }

func angle(_ a: Float) -> Float { a - 2 * .pi * ((a + .pi) / (2 * .pi)).rounded(.down) }
func f(_ v: Float, _ n: Int = 2) -> String { String(format: "%.\(n)f", v) }

@main struct Bench {
    static var bad = 0, only: String?
    static let out = URL(fileURLWithPath: "build/bench/car")

    static func check(_ ok: Bool, _ what: String) { print((ok ? "   ok   " : "   BAD  ") + what); if !ok { bad += 1 } }
    static func test(_ name: String, _ body: () -> Void) {
        if let o = only, !name.contains(o) { return }
        print("\n" + name)
        body()
    }

    /// Drive for a while; the closure sets the controls and says when to stop. Writes the path when given a name.
    @discardableResult static func run(_ car: Car, _ g: Ground, _ seconds: Float, dt: Float = 1 / 60, save: String? = nil, rig: Rig? = nil, _ mind: (Car, Float) -> Bool) -> Float {
        var t: Float = 0, rows = ["t,x,y,z,yaw,speed,slide,roll,pitch,steer,road,rate,ahead,aside,rpm,gear,slipf,slipr,l0,l1,l2,l3,throttle,brake,ex,ey,ez,cyaw,cpitch,croll"]
        while t < seconds {
            if !mind(car, t) { break }
            car.step(dt, on: g)
            rig?.step(dt, car, on: g)
            t += dt
            if save != nil {
                let p = car.position, w = car.wheels, e = rig?.eye ?? F3()
                let roll = asin(simd_clamp(car.right.z, -1, 1)) * -57.3, pitch = asin(simd_clamp(car.forward.z, -1, 1)) * 57.3
                rows.append([t, p.x, p.y, p.z, car.yaw * 57.3, car.speed * 3.6, car.slide * 57.3, roll, pitch, car.controls.steer, w[0].steer * 57.3, car.yawRate * 57.3, car.ahead, car.aside, car.rpm, Float(car.gear),
                             max(w[0].slip, w[1].slip), max(w[2].slip, w[3].slip), w[0].load, w[1].load, w[2].load, w[3].load, car.controls.throttle, car.controls.brake,
                             e.x, e.y, e.z, (rig?.yaw ?? 0) * 57.3, (rig?.pitch ?? 0) * 57.3, (rig?.roll ?? 0) * 57.3].map { String($0) }.joined(separator: ","))
            }
        }
        if let save { try? rows.joined(separator: "\n").write(to: out.appendingPathComponent(save + ".csv"), atomically: true, encoding: .utf8) }
        return t
    }
    static func moving(_ kmh: Float, on g: Ground = Stage()) -> Car {
        let c = Car()
        c.launch(F3(0, kmh / 3.6, 0))
        run(c, g, 1.2) { c, _ in hold(c, kmh); return true }
        return c
    }
    static func hold(_ c: Car, _ kmh: Float) { c.controls.throttle = simd_clamp((kmh / 3.6 - c.speed) * 0.5 + 0.12, 0, 1) }

    static func main() {
        only = CommandLine.arguments.dropFirst().first
        let flat = Stage()

        test("pull") {
            let c = Car()
            var marks: [Float: Float] = [:], top: Float = 0
            run(c, flat, 70, save: "pull") { c, t in
                c.controls.throttle = 1
                for m in [Float(50), 100, 150] where marks[m] == nil && c.speed * 3.6 >= m { marks[m] = t }
                top = max(top, c.speed * 3.6)
                return true
            }
            print("        0-50 \(f(marks[50] ?? 99)) s   0-100 \(f(marks[100] ?? 99)) s   0-150 \(f(marks[150] ?? 99)) s   top \(f(top, 0)) km/h in gear \(c.gear) at \(f(c.rpm, 0)) rpm, off line \(f(c.position.x)) m")
            check(abs((marks[50] ?? 99) - 3.6) < 0.4, "0-50 about 3.6 s"); check(abs((marks[100] ?? 99) - 11) < 1, "0-100 about 11 s"); check(abs(top - 180) < 8, "top speed about 180")
        }
        test("stop") {
            for (v, lo, hi) in [(Float(50), Float(9), Float(15)), (100, 42, 56)] {
                let c = moving(v), at = c.position.y, from = c.speed
                let t = run(c, flat, 12, save: "stop\(Int(v))") { c, _ in c.controls = .init(brake: 1); return c.speed > 0.1 }
                let d = c.position.y - at
                check(d > lo && d < hi && abs(c.position.x) < 0.3 && c.speed > -0.2, "\(f(from * 3.6, 0))-0 in \(f(d, 1)) m, \(f(t)) s, \(f(from * from / 2 / d / 9.81)) g, off line \(f(c.position.x)) m")
            }
            let c = moving(100); c.help.brakes = 0
            let y = c.position.y
            run(c, flat, 12) { c, _ in c.controls = .init(brake: 1); return c.speed > 0.1 }
            print("        100-0 with locked wheels \(f(c.position.y - y, 1)) m")
        }
        test("pad") {
            // A 60 m circle, faster and faster: how hard can it lean, and which end goes first.
            let c = moving(40), R: Float = 60
            var best: Float = 0, sum: Float = 0, n: Float = 0, spun = false, wide: Float = 0
            let mid = F2(R, c.position.y)
            run(c, flat, 40, save: "pad") { c, t in
                let p = F2(c.position.x, c.position.y) - mid, r = simd_length(p), tangent = atan2(p.y, -p.x)
                c.controls.steer = simd_clamp((r - R) * 0.12 + angle(tangent - c.yaw) * 1.4 + 0.45, -1, 1)
                let want: Float = 40 + t * 1.6
                hold(c, want)
                if r < R + 1.5 { best = max(best, c.speed * c.speed / r / 9.81) }
                if abs(c.slide) > 0.5 { spun = true }
                if t > 34 { sum += c.speed * c.speed / r / 9.81; n += 1; wide = r }
                return true
            }
            print("        on the 60 m circle \(f(best)) g; asked for more it runs wide to \(f(wide, 0)) m at \(f(sum / n)) g")
            check(abs(best - 0.75) < 0.06, "about 0.75 g"); check(!spun, "does not spin")
        }
        test("turn-in") {
            for v in [Float(30), 50, 70, 90, 120] {
                for amount in [Float(0.35), 1] {
                    let c = moving(v)
                    var peak: Float = 0, slide: Float = 0, roll: Float = 0, rise: Float = 9, rates: [Float] = []
                    run(c, flat, 4, save: "turn\(Int(v))_\(Int(amount * 100))") { c, t in
                        c.controls.steer = amount; hold(c, v)
                        peak = max(peak, c.yawRate); slide = max(slide, abs(c.slide)); roll = max(roll, abs(asin(c.right.z))); rates.append(c.yawRate)
                        return true
                    }
                    let end = rates.suffix(30).reduce(0, +) / 30
                    if let i = rates.firstIndex(where: { $0 > end * 0.9 }) { rise = Float(i) / 60 }
                    print("        \(f(v, 0)) km/h, \(f(amount)): yaw \(f(end * 57.3, 0)) deg/s after \(f(rise)) s, overshoot \(f((peak / end - 1) * 100, 0))%, lean \(f(roll * 57.3, 1)), slide \(f(slide * 57.3, 1)) deg, \(f(c.aside / 9.81)) g, bend \(f(c.speed / end, 0)) m, now \(f(c.speed * 3.6, 0)) km/h")
                    check(slide < 0.30 && rise < (v < 40 ? 0.8 : 0.6), "keeps its tail behind it")
                }
            }
            // Lifting off, and braking, in the middle of a hard bend.
            for (n, foot) in [("lift", Car.Controls(steer: 1)), ("brake", Car.Controls(steer: 1, brake: 1)), ("floor it", Car.Controls(steer: 1, throttle: 1))] {
                for v in [Float(45), 80] {
                    let c = moving(v)
                    var slide: Float = 0
                    run(c, flat, 5, save: "mid_\(n)_\(Int(v))") { c, t in
                        if t < 1.5 { c.controls.steer = 1; hold(c, v) } else { c.controls = foot; if c.speed > 2 { slide = max(slide, abs(c.slide)) } }
                        return t < 1.5 || c.speed > 0.5
                    }
                    check(slide < 0.6, "\(n) in a bend at \(f(v, 0)): slides \(f(slide * 57.3, 0)) deg at most")
                }
            }
        }
        test("flick") {
            // Full left, full right, let go: the classic way to lose it.
            for v in [Float(50), 70, 90, 120] {
                let c = moving(v)
                var slide: Float = 0
                run(c, flat, 6, save: "flick\(Int(v))") { c, t in
                    c.controls.steer = t < 0.7 ? -1 : t < 1.6 ? 1 : 0; c.controls.throttle = 0.3
                    slide = max(slide, abs(c.slide))
                    return true
                }
                check(slide < 0.45 && abs(c.slide) < 0.03 && abs(c.yawRate) < 0.05, "\(f(v, 0)) km/h: slides \(f(slide * 57.3, 0)) deg, then runs straight")
            }
        }
        test("handbrake") {
            for v in [Float(45), 50, 60] {
                let c = moving(v), y0 = c.yaw
                var turned: Float = 0, was = y0, took: Float = 0
                run(c, flat, 6, save: "hand\(Int(v))") { c, t in
                    turned += angle(c.yaw - was); was = c.yaw
                    if turned < 2.75, took == 0 { c.controls = .init(steer: 1, handbrake: 1) } else { if took == 0 { took = t }; c.controls = .init(throttle: 0.6) }
                    return true
                }
                check(turned > 2.75 && turned < 3.7 && took > 0, "\(f(v, 0)) km/h: turned \(f(turned * 57.3, 0)) deg in \(f(took, 1)) s, now \(f(c.speed * 3.6, 0)) km/h the other way")
            }
            let c = moving(50)
            var most: Float = 0
            run(c, flat, 4, save: "hand_tap") { c, t in c.controls = .init(steer: t < 0.9 ? 1 : 0, throttle: t > 0.45 ? 0.35 : 0, handbrake: t < 0.45 ? 1 : 0); most = max(most, abs(c.slide)); return true }
            check(most > 0.18 && most < 1.0 && abs(c.slide) < 0.1, "a tap at 50 swings the tail \(f(most * 57.3, 0)) deg and it comes back")
        }
        test("catch") {
            // Thrown sideways; a slow thumb steers for the road ahead.
            for v in [Float(45), 60, 80] {
                for (deg, helped) in [(Float(20), true), (35, true), (35, false)] {
                    let c = Car(), a = deg / 57.3
                    if !helped { c.help = .init(brakes: 1, traction: 0, steering: 0, stability: 0) }
                    c.put(F3(), yaw: a)
                    c.launch(F3(0, v / 3.6, 0), spin: 0.9)
                    var thumb = Finger(), worst: Float = 0, off: Float = 0
                    run(c, flat, 6, save: "catch\(Int(v))_\(Int(deg))_\(helped ? 1 : 0)") { c, _ in
                        let path = angle(-c.yaw) - c.position.x * 0.03
                        c.controls.steer = thumb.move(path * 2.0 - c.yawRate * 0.25, 1 / 60); c.controls.throttle = 0.25
                        worst = max(worst, abs(angle(c.yaw))); off = max(off, abs(c.position.x))
                        return true
                    }
                    let ok = worst < 1.5 && abs(angle(c.yaw)) < 0.12, text = "\(f(v, 0)) km/h, \(f(deg, 0)) deg out\(helped ? "" : ", no help"): worst \(f(worst * 57.3, 0)) deg, wandered \(f(off, 1)) m, ends \(f(angle(c.yaw) * 57.3, 0)) deg off"
                    if helped { check(ok, text) } else { print("        " + text) }
                }
            }
            // Holding a slide on the throttle, with the thumb doing nothing cleverer than "too far out, steer the other way".
            for traction in [Float(0.75), 0.3] {
                let c = moving(45)
                c.help.traction = traction
                var held: Float = 0, thumb = Finger(), worst: Float = 0
                run(c, flat, 9, save: "drift\(Int(traction * 100))") { c, t in
                    if t < 0.5 { c.controls = .init(steer: 1, handbrake: t > 0.15 ? 1 : 0); return true }
                    c.controls = .init(steer: thumb.move(0.1 + (c.slide + 0.45) * 2.0 - (c.yawRate - 0.7) * 0.4, 1 / 60), throttle: 1)
                    if c.slide < -0.2, c.speed > 4 { held += 1 / 60 }; if c.speed > 3 { worst = max(worst, abs(c.slide)) }
                    return true
                }
                print("        tail out for \(f(held, 1)) s of 8.5 on the throttle, \(f(worst * 57.3, 0)) deg at most (traction help \(f(traction)))")
            }
        }
        test("slalom") {
            for (v, gap) in [(Float(40), Float(18)), (45, 18), (55, 22), (80, 32)] {
                let c = moving(v), y0 = c.position.y, x0 = c.position.x
                var hits = 0, n = 0, slide: Float = 0, thumb = Finger(), least: Float = 9
                run(c, flat, 12, save: "slalom\(Int(v))") { c, _ in
                    // Knows the way, corrects what it sees.
                    let y = c.position.y - y0, w = Float.pi / gap, start = gap / 2
                    func way(_ y: Float) -> (x: Float, turn: Float, bend: Float) { y < start ? (0, 0, 0) : (1.5 * sin((y - start) * w), atan(1.5 * w * cos((y - start) * w)), -1.5 * w * w * sin((y - start) * w)) }
                    let soon = way(y + c.speed * 0.3), here = way(y + c.speed * 0.2)
                    let most = min(tan(c.spec.steer) / c.spec.wheelbase, 8.6 / (c.speed * c.speed))
                    let miss = here.x - (c.position.x - x0) - c.speed * 0.2 * sin(c.yaw), off = here.turn - c.yaw
                    c.controls.steer = thumb.move((soon.bend + miss * 5 / (c.speed * c.speed) + off * 5 / c.speed) / most, 1 / 60)
                    hold(c, v)
                    slide = max(slide, abs(c.slide))
                    let k = Int((y / gap).rounded(.down))
                    if k > n { n = k; let d = (c.position.x - x0) * (k % 2 == 1 ? 1 : -1); least = min(least, d); if d < 0.90 { hits += 1 } }
                    return n < 7
                }
                check(hits == 0 && slide < 0.4, "\(f(gap, 0)) m apart at \(f(v, 0)): \(n) cones, \(hits) hit, closest pass \(f(least)) m, slides \(f(slide * 57.3, 0)) deg")
            }
        }
        test("kerb") {
            for v in [Float(8), 20, 50, 90] {
                for way in [Float(0), 0.6, 1.2] {
                    let g = Stage(), n = F2(sin(way), cos(way))
                    let c = Car()
                    c.launch(F3(0, v / 3.6, 0))
                    g.high = { p in simd_dot(p, n) > 12 ? 0.16 : 0 }
                    g.kind = { p in simd_dot(p, n) > 12 ? .slab : .tar }
                    var lean: Float = 0, top: Float = 0, thumps = 0, strong: Float = 0, off: Float = 0
                    c.onKerb = { s, _ in thumps += 1; strong = max(strong, s) }
                    let before = v
                    run(c, g, min(40 / (v / 3.6) + 2, 20), save: "kerb\(Int(v))_\(Int(way * 10))") { c, _ in
                        hold(c, v)
                        lean = max(lean, acos(simd_clamp(c.up.z, -1, 1))); top = max(top, c.position.z); off = max(off, abs(angle(c.yaw)))
                        return true
                    }
                    let up = simd_dot(F2(c.position.x, c.position.y), n) > 14
                    check(up && lean < 0.5 && top < 0.62 && c.rescues == 0 && c.speed.isFinite, "\(f(v, 0)) km/h, \(f(way * 57.3, 0)) deg off square: up it, leans \(f(lean * 57.3, 1)), body rises \(f(top)) m, \(thumps) thumps to \(f(strong, 1)) m/s, turned \(f(off * 57.3, 0)) deg, \(f(before, 0)) to \(f(c.speed * 3.6, 0)) km/h")
                }
            }
            // Sliding sideways into one, and dropping off one.
            let g = Stage(); g.high = { $0.x > 6 ? 0.16 : 0 }
            for v in [Float(4), 8, 12] {
                let c = Car(); c.launch(F3(v, 4, 0))
                var lean: Float = 0
                run(c, g, 4, save: "side\(Int(v))") { c, _ in lean = max(lean, acos(simd_clamp(c.up.z, -1, 1))); return true }
                check(lean < 0.8 && c.up.z > 0.97, "sideways into it at \(f(v, 0)) m/s: leans \(f(lean * 57.3, 0)) deg, stays on its wheels")
            }
            let d = Stage(); d.high = { $0.y < 10 ? 0.16 : 0 }
            let c = Car(at: F3(0, 0, 0.16)); c.launch(F3(0, 12, 0))
            var lean: Float = 0
            run(c, d, 3, save: "drop") { c, _ in lean = max(lean, acos(simd_clamp(c.up.z, -1, 1))); return true }
            check(lean < 0.12, "off a kerb at 43 km/h: nods \(f(lean * 57.3, 1)) deg")
            // A ramp: in the air, and down.
            let j = Stage(); j.high = { $0.y > 10 && $0.y < 18 ? ($0.y - 10) * 0.12 : 0 }
            j.lean = F3(0, 0, 1)
            let k = Car(); k.launch(F3(0, 20, 0))
            var land: Float = 0; lean = 0
            k.onLanding = { land = max(land, $0) }
            run(k, j, 4, save: "ramp") { c, _ in lean = max(lean, acos(simd_clamp(c.up.z, -1, 1))); return true }
            check(land > 0.5 && lean < 0.5 && k.up.z > 0.98 && k.rescues == 0, "off a 1 m ramp at 72: lands at \(f(land, 1)) m/s, leans \(f(lean * 57.3, 0)) deg, drives on")
        }
        test("wall") {
            for v in [Float(20), 60, 162] {
                for deg in [Float(8), 20, 45, 70, 90] {
                    let g = Stage(), c = Car(), a = deg / 57.3
                    // A thin wall along +Y with its face at x = 0; the car comes at it from the left.
                    g.wall(F2(0, 0), yaw: 0, long: 400, thick: 0.25)
                    c.put(F3(-14 * sin(a) - 2.6, 0, 0), yaw: a); c.launch(F3(sin(a), cos(a), 0) * v / 3.6)
                    var through: Float = -9, blows: [Float] = [], tall: Float = 0, stuck: Float = 0, spun: Float = 0
                    c.onImpact = { s, _ in blows.append(s) }
                    run(c, g, 7, save: "wall\(Int(v))_\(Int(deg))") { c, t in
                        // On the gas all the way; then steer away from it and leave.
                        c.controls = t < 3 ? .init(throttle: 0.5) : deg > 60 ? .init(steer: t < 5 ? -1 : 1, throttle: t < 5 ? 0 : 0.6, brake: t < 5 ? 0.8 : 0) : .init(steer: -0.6, throttle: 0.6)
                        for x in [Float(0.86), -0.86] { for y in [Float(2.37), -2.37] { let p = c.matrix * SIMD4(x, y, 0.5, 1); through = max(through, p.x) } }
                        tall = max(tall, c.position.z); spun = max(spun, abs(c.yawRate))
                        if t > 5.5 { stuck = max(stuck, simd_length(c.velocity)) }
                        return true
                    }
                    let gone = -c.position.x
                    check(through < 0.12 && tall < 0.35 && stuck > 1.5 && gone > 1.2 && c.rescues == 0 && c.up.z > 0.95, "\(f(v, 0)) km/h at \(f(deg, 0)) deg: \(blows.count) blows, worst \(f(blows.max() ?? 0, 1)) m/s, into it \(f(max(through, 0) * 100, 0)) cm, spins \(f(spun * 57.3, 0)) deg/s, hops \(f(tall, 2)) m, drives off at \(f(stuck * 3.6, 0)) km/h, \(f(gone, 1)) m clear")
                }
            }
            // A narrow alley, a post, and a corner to be wedged in.
            let g = Stage(), c = Car(); g.wall(F2(1.6, 0), yaw: 0); g.wall(F2(-1.6, 0), yaw: .pi)
            c.put(F3(0, -150, 0), yaw: 0.02); c.launch(F3(0, 14, 0))
            var dice = Dice(s: 77), most: Float = 0
            run(c, g, 16, save: "alley") { c, _ in c.controls = .init(steer: dice.next() * 1.2 - 0.6, throttle: 0.4); most = max(most, abs(c.position.x)); return c.position.y < 150 }
            check(most < 0.9 && c.position.y > 20 && c.rescues == 0, "a wild drive down an alley 3.2 m wide: \(f(c.position.y + 150, 0)) m on, never more than \(f(most)) m from the middle")
            let p = Stage(); p.walls = [.init(at: F2(0.15, 12), half: F2(0.08, 0.08))]
            let d = Car(); d.launch(F3(0, 16, 0))
            var inside = false
            run(d, p, 3, save: "post") { c, _ in let l = c.matrix.inverse * SIMD4(0.15, 12, 0.5, 1); if abs(l.x) < 0.7, abs(l.y) < 2.15 { inside = true }; c.controls.throttle = 0.5; return true }
            check(!inside && d.up.z > 0.95, "a post at 58 km/h stops it, \(f(d.position.y, 1)) m")
            let w = Stage(); w.wall(F2(0, 10), yaw: -.pi / 2); w.wall(F2(4, 0), yaw: 0)
            let e = Car(); e.put(F3(), yaw: 0.35); e.launch(F3(4, 11, 0))
            run(e, w, 12, save: "corner") { c, t in c.controls = t < 3 ? .init(steer: 1, throttle: 1) : t < 7 ? .init(brake: 1) : .init(steer: -1, throttle: 0.6); return true }
            check(simd_distance(F2(e.position.x, e.position.y), F2(4, 10)) > 5 && e.rescues == 0, "driven hard into a corner, then backed out of it")
            let s = Stage(); s.wall(F2(0, 4), yaw: -.pi / 2)
            let q = Car()
            var move: Float = 0, at = F3()
            run(q, s, 8) { c, t in c.controls.throttle = 1; if t > 4 { if t < 4.02 { at = c.position }; move = max(move, simd_distance(at, c.position)) }; return true }
            check(move < 0.02, "pushing on a wall with the throttle down it does not shake (\(f(move * 1000, 1)) mm)")
        }
        test("others") {
            let c = moving(50)
            var m = [Car.Mover(at: c.position + F3(0.4, 14, 0), yaw: 0, half: F3(0.9, 2.3, 0.75), velocity: F3(0, 4, 0)), Car.Mover(at: c.position + F3(-0.3, 9, 0), yaw: 0, half: F3(0.3, 0.3, 0.5), mass: 14)]
            var strong = F2()
            run(c, flat, 3) { c, _ in
                c.controls.throttle = 0.2; c.step(1 / 60, on: flat, movers: &m); strong = simd_max(strong, F2(m[0].struck, m[1].struck))
                for i in 0..<2 { m[i].velocity *= 0.97; m[i].spin *= 0.97; m[i].at.z = 0; m[i].velocity.z = 0 }
                return true
            }
            print("        car ahead takes \(f(strong.x / 1340, 1)) m/s, the bin \(f(strong.y, 0)) N s; the bin is \(f(m[1].at.y - c.position.y, 0)) m ahead, the car \(f(m[0].at.y - c.position.y, 1)) m")
            check(strong.x > 1500 && strong.y > 50 && m[0].at.y - c.position.y > 3.5, "both are hit and nothing is inside anything")
            let d = Car(); d.occupied = false
            run(d, flat, 2) { _, _ in true }
            var n = [Car.Mover(at: F3(9, 0.8, 0), yaw: -.pi / 2, half: F3(0.9, 2.3, 0.75), velocity: F3(-9, 0, 0))]
            check(d.asleep, "sleeps when left")
            for _ in 0..<300 { d.step(1 / 60, on: flat, movers: &n); if n[0].struck > 0 || n[0].velocity.x > -8.9 { n[0].velocity *= 0.95; n[0].spin *= 0.9 } }
            check(d.position.x < -0.5 && d.asleep && d.up.z > 0.99, "is woken by a car running into it, moves \(f(-d.position.x, 1)) m, sleeps again")
        }
        test("hill") {
            let g = Stage(); let k: Float = 0.15
            g.high = { $0.y * k }; g.lean = simd_normalize(F3(0, -k, 1))
            let c = Car(); c.put(F3(), yaw: 0, on: g)
            run(c, g, 5) { _, _ in true }
            check(abs(c.position.y) < 0.05, "waits on 15% with no foot on anything: moved \(f(c.position.y * 100, 1)) cm")
            var back: Float = 0, t50: Float = 0
            run(c, g, 14, save: "hill") { c, t in c.controls.throttle = 0.9; back = min(back, c.position.y); if c.speed > 50 / 3.6, t50 == 0 { t50 = t }; return true }
            check(back > -0.1 && t50 > 0 && t50 < 9, "pulls away up it: back \(f(-back * 100, 1)) cm, 50 km/h after \(f(t50, 1)) s, \(f(c.speed * 3.6, 0)) km/h after 14")
            for (n, yaw) in [("up", Float(0)), ("down", .pi), ("across", .pi / 2)] {
                let p = Car(); p.put(F3(3, 0, 0), yaw: yaw, on: g); p.occupied = false
                run(p, g, 60) { _, _ in true }
                check(simd_length(p.position - F3(3, 0, 0)) < 0.05 && p.asleep, "parked facing \(n) for a minute: moved \(f(simd_length(p.position - F3(3, 0, 0)) * 1000, 1)) mm")
            }
            let r = Car(); r.put(F3(), yaw: .pi, on: g)
            run(r, g, 5) { c, _ in c.controls.brake = 1; return true }
            check(r.speed < -2 && r.position.y > 3, "reverses up it: \(f(-r.speed * 3.6, 0)) km/h")
        }
        test("stand") {
            for (n, s) in [("tar", Surface.tar), ("setts", .setts), ("grass", .grass)] {
                let g = Stage(); g.kind = { _ in s }
                let c = Car(); var far: Float = 0, shake: Float = 0, z: Float = 0
                run(c, g, 60) { c, t in
                    if t > 1 { far = max(far, simd_length(F2(c.position.x, c.position.y))); if t < 1.02 { z = c.position.z }; shake = max(shake, abs(c.position.z - z)) }
                    c.controls.steer = sin(t * 2); return true
                }
                check(far < 0.02 && shake < 0.002 && c.asleep, "a minute on \(n), turning the wheel: \(f(far * 1000, 1)) mm, \(f(shake * 1000, 2)) mm up and down")
            }
            let c = Car()
            run(c, flat, 4, save: "reverse") { c, t in c.controls = t < 2 ? .init(brake: 1) : t < 2.01 ? .init() : .init(throttle: 1); return true }
            check(c.speed > 1 && c.gear == 1, "brake at a stand reverses, throttle stops it and goes: now \(f(c.speed * 3.6, 0)) km/h forward")
            let l = Car()
            run(l, flat, 20) { _, _ in true }
            run(l, flat, 2) { c, _ in c.controls.brake = 1; return true }
            check(l.speed < -1, "after a long wait the brake still reverses")
            let o = Car(); let q = Stage()
            o.launch(F3(1, 0, 0)); o.tip(1.7)
            run(o, q, 8, save: "tipped") { _, _ in true }
            check(o.up.z > 0.98, "laid on its side it stands up again")
            let u = Car(); u.tip(3.0)
            run(u, q, 9) { _, _ in true }
            check(u.up.z > 0.98, "and from its roof")
        }
        test("clock") {
            // The same drive at different picture rates.
            func trip(_ dts: () -> Float) -> F3 {
                let c = Car(); var t: Float = 0
                while t < 9.999 {
                    let d = min(dts(), 10 - t)
                    // Hands are the same function of time.
                    c.controls = .init(steer: t > 3 && t < 6 ? 0.5 : 0, throttle: t < 7 ? 0.8 : 0, brake: t > 8 ? 0.7 : 0)
                    c.step(d, on: flat); t += d
                }
                return c.position
            }
            var dice = Dice(s: 5)
            let a = trip { 1 / 60 }, b = trip { 1 / 30 }, h = trip { 1 / 120 }, j = trip { 0.004 + dice.next() * 0.045 }
            check(simd_distance(a, b) < 2.5 && simd_distance(a, h) < 1.5 && simd_distance(a, j) < 2.5, "60, 30, 120 and ragged frames end within \(f(simd_distance(a, b))) \(f(simd_distance(a, h))) \(f(simd_distance(a, j))) m of each other after \(f(simd_length(a), 0)) m")
            // Smoothness: with a ragged clock, does the picture move evenly?
            let c = moving(60); var was = c.position.y, worst: Float = 0
            run(c, flat, 0.01) { _, _ in true }
            c.controls = .init(throttle: 0.2); was = c.position.y
            for _ in 0..<300 { let d = 0.012 + dice.next() * 0.01; c.step(d, on: flat); worst = max(worst, abs((c.position.y - was) / d - c.speed)); was = c.position.y }
            check(worst < 0.15, "a ragged clock shows a steady car (\(f(worst)) m/s off at worst)")
        }
        test("wild") {
            // Ten minutes of a child with the phone: a walled yard with kerbs, setts, a slope and posts.
            for (seed, dt) in [(UInt64(11), Float(1) / 60), (12, 1 / 30), (13, 0)] {
                let g = Stage(), c = Car()
                g.high = { p in (abs(p.x) > 30 ? 0.16 : 0) + max(0, p.y - 40) * 0.12 + (Int(floor(p.y / 25)) % 3 == 0 && abs(p.x) < 8 ? 0.16 : 0) }
                g.kind = { p in p.x > 30 ? .grass : p.x < -30 ? .slab : p.y < 0 ? .setts : .tar }
                for (at, yaw) in [(F2(90, 0), Float(0)), (F2(-90, 0), .pi), (F2(0, 90), -.pi / 2), (F2(0, -90), .pi / 2)] { g.wall(at, yaw: yaw, long: 100, thick: 0.4) }
                for i in 0..<14 { let a = Float(i) * 2.4; g.walls.append(.init(at: F2(cos(a), sin(a)) * (12 + Float(i) * 5), half: i % 3 == 0 ? F2(4, 1) : F2(0.1, 0.1), c: cos(a), s: sin(a))) }
                c.put(F3(2, -6, 0), yaw: 0.3, on: g)
                var dice = Dice(s: seed), t: Float = 0, next: Float = 0, out: Float = 0, top: Float = 0, high: Float = 0, blows = 0, lean: Float = 0, tippedFor: Float = 0, longest: Float = 0, stuck: Float = 0, worstStuck: Float = 0
                c.onImpact = { _, _ in blows += 1 }
                let rig = Rig(); var wrong = 0; var rows = ["t,x,y,yaw,speed,throttle,brake,steer,gear"]
                while t < 600 {
                    let d = dt > 0 ? dt : 0.003 + dice.next() * dice.next() * 0.09
                    if t > next {
                        next = t + 0.2 + dice.next() * 1.8
                        c.controls = .init(steer: pow(dice.next() * 2.4 - 1.2, 3), throttle: dice.next() < 0.85 ? 0.3 + dice.next() : 0, brake: dice.next() < 0.12 ? dice.next() : 0, handbrake: dice.next() < 0.12 ? 1 : 0)
                        if abs(c.speed) < 0.5, dice.next() < 0.8 { c.controls = .init(steer: dice.next() * 2 - 1, brake: 1); next = t + 2.5 }
                    }
                    c.step(d, on: g); rig.view = Rig.View(rawValue: Int(t / 40) % 3)!; rig.step(d, c, on: g)
                    t += d
                    let p = c.position
                    rows.append([t, p.x, p.y, c.yaw, c.speed, c.controls.throttle, c.controls.brake, c.controls.steer, Float(c.gear)].map { String($0) }.joined(separator: ","))
                    if !p.x.isFinite || !rig.eye.x.isFinite || !rig.yaw.isFinite || !rig.fov.isFinite { wrong += 1 }
                    out = max(out, max(abs(p.x), abs(p.y))); top = max(top, abs(c.speed)); high = max(high, p.z - g.height(F2(p.x, p.y))); lean = max(lean, acos(simd_clamp(c.up.z, -1, 1)))
                    tippedFor = c.up.z < 0.7 ? tippedFor + d : 0; longest = max(longest, tippedFor)
                    stuck = simd_length(c.velocity) < 0.3 ? stuck + d : 0; worstStuck = max(worstStuck, stuck)
                }
                try? rows.joined(separator: "\n").write(to: Self.out.appendingPathComponent("wild\(seed).csv"), atomically: true, encoding: .utf8)
                check(wrong == 0 && out < 90 && c.rescues == 0 && high < 3 && longest < 4, "ten minutes at \(dt > 0 ? f(1 / dt, 0) + " fps" : "ragged frames"): \(blows) blows, top \(f(top * 3.6, 0)) km/h, highest \(f(high)) m, most lean \(f(lean * 57.3, 0)) deg, longest on its side \(f(longest, 1)) s, longest still \(f(worstStuck, 1)) s, rescues \(c.rescues)")
            }
        }
        test("eyes") {
            // Each camera through the things that upset cameras. It must move smoothly, stay out of walls and above the ground, and keep the car in the picture.
            let yard = Stage(); yard.wall(F2(1.9, 0), yaw: 0, long: 30, thick: 0.4); yard.wall(F2(-1.9, 0), yaw: .pi, long: 30, thick: 0.4); yard.wall(F2(0, 60), yaw: -.pi / 2, long: 60, thick: 1)
            yard.walls.append(.init(at: F2(4.5, 38), half: F2(0.08, 0.08)))
            let trips: [(String, Ground, F3, Float, (Float) -> Car.Controls)] = [
                ("bend", flat, F3(), 60, { t in .init(steer: t > 1 && t < 3 ? 1 : t > 3 && t < 4 ? -0.6 : 0, throttle: 0.4) }),
                ("turn", flat, F3(), 50, { t in t < 1 ? .init(throttle: 0.2) : t < 2.7 ? .init(steer: 1, handbrake: 1) : .init(throttle: 0.6) }),
                ("back", flat, F3(), 5, { t in t < 5 ? .init(steer: 0.3, brake: 1) : .init(throttle: 0.7) }),
                ("alley", yard, F3(0, -40, 0), 45, { t in t < 4.6 ? .init(throttle: 0.3) : t < 6 ? .init(steer: 1, brake: 0.3) : .init(brake: 1) })]
            for (name, g, at, v, plan) in trips {
                for view in Rig.View.allCases {
                    let c = Car(at: at), rig = Rig(); rig.view = view
                    c.launch(F3(0, v / 3.6, 0))
                    rig.step(1 / 60, c, on: g)
                    var eye = rig.eye, yaw = rig.yaw, speed = F3(), first = true, jerk: Float = 0, swing: Float = 0, inWall: Float = 9, low: Float = 9, off: Float = 0, far = F2(99, 0), cuts = 0
                    run(c, g, 9, save: "eye_\(name)_\(view)", rig: rig) { c, t in
                        c.controls = plan(t)
                        if t > 0, rig.cut { cuts += 1; first = true; eye = rig.eye; yaw = rig.yaw } else if t > 0 {
                            // Against the car, for that is what the player watches.
                            let v = (rig.eye - eye) * 60 - c.velocity, turn = angle(rig.yaw - yaw) * 60
                            if !first, t > 0.06 { jerk = max(jerk, simd_length(v - speed)) }
                            first = false; speed = v; eye = rig.eye; yaw = rig.yaw; swing = max(swing, abs(turn))
                            inWall = min(inWall, g.clear(F2(eye.x, eye.y)).distance); low = min(low, eye.z - g.height(F2(eye.x, eye.y)))
                            let to = c.position - eye, d = simd_length(F2(to.x, to.y)); far = F2(min(far.x, d), max(far.y, d))
                            off = max(off, abs(angle(atan2(to.x, to.y) - rig.yaw)))
                        }
                        return true
                    }
                    let chase = view == .chase
                    check(low > 0.6 && (!chase || (inWall > 0.1 && off < 0.42)) && swing < 5.5, "\(name), \(view): turns at most \(f(swing * 57.3, 0)) deg/s, speed jumps \(f(jerk, 2)) m/s a picture\(chase ? ", \(f(far.x, 1))-\(f(far.y, 1)) m from the car, car \(f(off * 57.3, 0)) deg off the middle, \(f(inWall)) m from a wall, \(cuts) cuts" : "")")
                }
            }
            let c = moving(50), rig = Rig()
            run(c, flat, 1, rig: rig) { c, _ in hold(c, 50); return true }
            rig.drag(F2(1.2, 0.1)); rig.step(1 / 60, c, on: flat)
            let out = abs(angle(rig.yaw - c.yaw))
            run(c, flat, 4, rig: rig) { c, _ in hold(c, 50); return true }
            let kept = abs(angle(rig.yaw - c.yaw))                                   // straight on the eye stays where it was put; it comes back when there is steering to do
            run(c, flat, 6, rig: rig) { c, _ in rig.busy = 1; hold(c, 50); return true }
            check(out > 1 && abs(kept - out) < 0.05 && abs(angle(rig.yaw - c.yaw)) < 0.03, "a finger looks \(f(out * 57.3, 0)) deg round; four seconds later still \(f(kept * 57.3, 0)), and ahead again when there is steering to do")
        }
        test("cost") {
            let g = Stage(), c = Car()
            g.kind = { $0.y > 100 ? .setts : .tar }
            c.controls = .init(steer: 0.2, throttle: 0.6)
            for _ in 0..<600 { c.step(1 / 60, on: g) }
            g.asked = 0
            let n = 20000, t0 = DispatchTime.now().uptimeNanoseconds
            for i in 0..<n { c.controls.steer = sin(Float(i) * 0.01); c.step(1 / 60, on: g) }
            let us = Float(DispatchTime.now().uptimeNanoseconds - t0) / Float(n) / 1000
            print("        \(f(us, 1)) us for a picture (4 ticks), \(g.asked / n) questions to the ground each")
            check(us < 100, "cheap enough")
        }
        town()
        print(bad == 0 ? "\nall good" : "\n\(bad) bad")
        exit(bad == 0 ? 0 : 1)
    }

    /// A lap of the real streets: along Harbour Street, and over the hill.
    static func town() {
        guard only == nil || "town".contains(only!), let g = Town(URL(fileURLWithPath: "city")) else { return }
        for (road, limit) in [("harbour", Float(60)), ("harbour", 85), ("hill", 45), ("hill", 65)] {
            test("town \(road) \(Int(limit))") {
                // Keep to the right-hand lane, look ahead, slow down for bends: what a decent player does.
                let line = g.plan.roads[road]!.line, side: Float = road == "hill" ? 2.3 : 2.8
                var way: [F2] = []
                for i in 1..<line.count { let a = line[i - 1], b = line[i], n = max(1, Int(simd_distance(a, b) / 2)); for k in 0..<n { way.append(a + (b - a) * Float(k) / Float(n)) } }
                let mid = way
                for i in way.indices { let d = simd_normalize(mid[min(i + 2, mid.count - 1)] - mid[max(i - 2, 0)]); way[i] += F2(d.y, -d.x) * side }
                let from = 6, c = Car(), first = way[from + 1] - way[from]
                c.put(F3(way[from].x, way[from].y, g.height(way[from])), yaw: atan2(first.x, first.y), on: g)
                var at = from, thumb = Finger(), off: Float = 0, top: Float = 0, low: Float = 999, slide: Float = 0, lean: Float = 0, kerbs = 0
                let rig = Rig()
                c.onKerb = { _, _ in kerbs += 1 }
                let took = run(c, g, 240, save: "town_\(road)\(Int(limit))", rig: rig) { c, t in
                    let p = F2(c.position.x, c.position.y)
                    while at < way.count - 2, simd_distance_squared(way[at + 1], p) < simd_distance_squared(way[at], p) { at += 1 }
                    let ahead = min(at + max(3, Int(abs(c.speed) * 0.75 / 2)), way.count - 1), to = way[ahead] - p
                    // How sharp the road is in the next few seconds.
                    var want = limit / 3.6
                    var i = at + 2
                    while i < min(at + 40, way.count - 5) {
                        let a = way[i - 2], b = way[i + 1], d = way[i + 4], bend = abs(angle(atan2((d - b).x, (d - b).y) - atan2((b - a).x, (b - a).y))) / max(simd_distance(a, d) / 2, 1)
                        let v = sqrt(4.6 / max(bend, 0.0004)), far = Float(i - at) * 2
                        want = min(want, sqrt(v * v + 2 * 3.2 * far)); i += 2
                    }
                    let e = angle(atan2(to.x, to.y) - c.yaw), l = simd_length(to)
                    let bend = 2 * sin(e) / max(l, 3), most = min(tan(c.spec.steer) / c.spec.wheelbase, 8.6 / max(c.speed * c.speed, 1))
                    c.controls.steer = thumb.move(bend / most * 0.95, 1 / 60)
                    let gap = want - c.speed
                    c.controls.throttle = simd_clamp(gap * 0.4 + 0.15, 0, 1); c.controls.brake = simd_clamp(-gap * 0.3 - 0.1, 0, 1)
                    let near = way[max(at - 2, 0)...min(at + 2, way.count - 1)].map { simd_distance($0, p) }.min()!
                    off = max(off, near); top = max(top, c.speed); if t > 8 { low = min(low, c.speed) }; slide = max(slide, abs(c.slide)); lean = max(lean, abs(asin(c.right.z)))
                    return at < way.count - 14
                }
                check(at >= way.count - 14 && off < 2.2 && slide < 0.35, "\(f(Float(way.count) * 2 / 1000)) km in \(f(took, 0)) s, average \(f(Float(way.count) * 2 / took * 3.6, 0)), top \(f(top * 3.6, 0)), slowest \(f(low * 3.6, 0)) km/h, \(f(off)) m off the lane at worst, slides \(f(slide * 57.3, 0)) deg, leans \(f(lean * 57.3, 1)), \(kerbs) kerb thumps")
            }
        }
    }
}
