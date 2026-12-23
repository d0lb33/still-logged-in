import Foundation
import simd

fileprivate typealias P2 = SIMD2<Float>
fileprivate typealias P3 = SIMD3<Float>

@inline(__always) fileprivate func dirOf(_ a: Float) -> P2 { P2(cos(a), sin(a)) }
@inline(__always) fileprivate func leftOf(_ d: P2) -> P2 { P2(-d.y, d.x) }
@inline(__always) fileprivate func side(_ a: P2, _ b: P2) -> Float { a.x * b.y - a.y * b.x }

/// Small, quick, the same every time for the same seed.
struct Dice {
    private var s: UInt64
    init(_ seed: UInt64) { s = seed &* 0x9E3779B97F4A7C15 | 1 }
    mutating func roll() -> Float { s ^= s << 13; s ^= s >> 7; s ^= s << 17; return Float(s >> 40) / Float(1 << 24) }
    mutating func roll(_ a: Float, _ b: Float) -> Float { a + (b - a) * roll() }
    mutating func pick(_ n: Int) -> Int { min(n - 1, Int(roll() * Float(n))) }
}

/// Something with four corners that moves over the ground. The same facts as Car.Mover: yaw 0 looks along +Y, positive yaw and spin turn right, half is width, length, height.
struct Solid {
    var id = -1
    var at: SIMD3<Float>, yaw: Float, half: SIMD3<Float>
    var velocity = SIMD3<Float>(), spin: Float = 0, mass: Float = 1300

    struct Touch { var at: SIMD2<Float>, normal: SIMD2<Float>, depth: Float }       // normal: the way out for a
    /// Two boxes seen from above: where they touch, the shortest way out for the first one, and how deep they are in each other.
    static func touch(_ a: Solid, _ b: Solid) -> Touch? {
        touch(P2(a.at.x, a.at.y), P2(sin(a.yaw), cos(a.yaw)), P2(a.half.x, a.half.y), P2(b.at.x, b.at.y), P2(sin(b.yaw), cos(b.yaw)), P2(b.half.x, b.half.y))
    }
    /// u: which way it looks; h: half width, half length.
    static func touch(_ ca: SIMD2<Float>, _ ua: SIMD2<Float>, _ ha: SIMD2<Float>, _ cb: SIMD2<Float>, _ ub: SIMD2<Float>, _ hb: SIMD2<Float>) -> Touch? {
        let ra = P2(ua.y, -ua.x), rb = P2(ub.y, -ub.x), d = ca - cb
        var deep = Float.infinity, out = P2()
        for n in [ra, ua, rb, ub] {
            let c = simd_dot(d, n)
            let e = abs(simd_dot(ra, n)) * ha.x + abs(simd_dot(ua, n)) * ha.y + abs(simd_dot(rb, n)) * hb.x + abs(simd_dot(ub, n)) * hb.y - abs(c)
            if e <= 0 { return nil }
            if e < deep { deep = e; out = c < 0 ? -n : n }
        }
        var sum = P2(), many: Float = 0
        for i in 0..<4 {
            let s = P2(i & 1 == 0 ? 1 : -1, i & 2 == 0 ? 1 : -1)
            let p = ca + ra * s.x * ha.x + ua * s.y * ha.y, e = p - cb
            if abs(simd_dot(e, rb)) < hb.x + 0.02, abs(simd_dot(e, ub)) < hb.y + 0.02 { sum += p; many += 1 }
            let q = cb + rb * s.x * hb.x + ub * s.y * hb.y, g = q - ca
            if abs(simd_dot(g, ra)) < ha.x + 0.02, abs(simd_dot(g, ua)) < ha.y + 0.02 { sum += q; many += 1 }
        }
        return Touch(at: many > 0 ? sum / many : (ca + cb) / 2, normal: out, depth: deep)
    }
    @inline(__always) static func meet(_ ca: SIMD2<Float>, _ ua: SIMD2<Float>, _ ha: SIMD2<Float>, _ cb: SIMD2<Float>, _ ub: SIMD2<Float>, _ hb: SIMD2<Float>) -> Bool {
        let d = cb - ca, c = abs(simd_dot(ua, ub)), s = abs(ua.x * ub.y - ua.y * ub.x)
        if abs(simd_dot(d, ua)) >= ha.y + hb.y * c + hb.x * s { return false }
        if abs(ua.x * d.y - ua.y * d.x) >= ha.x + hb.x * c + hb.y * s { return false }
        if abs(simd_dot(d, ub)) >= hb.y + ha.y * c + ha.x * s { return false }
        return abs(ub.x * d.y - ub.y * d.x) < hb.x + ha.x * c + ha.y * s
    }
}

/// The traffic lights. Nothing is stored: the time says it all.
struct Signals {
    static let cycle: Float = 66, amber: Float = 3, gap: Float = 2
    private struct Plan { var roads: [String], start: [Float], green: [Float], walk: Float, long: Float, shift: Float }
    private var plans: [Plan?]

    init(_ plan: CityPlan) {
        let rank = ["harbour", "station", "park", "ferry", "exchange", "lantern", "mill", "bell"]
        plans = plan.nodes.map { n in
            guard n.signals else { return nil }
            let roads = n.roads.filter { (plan.roads[$0]?.lanes ?? 0) > 0 }.sorted { (rank.firstIndex(of: $0) ?? 99, $0) < (rank.firstIndex(of: $1) ?? 99, $1) }
            let wide = roads.map { plan.roads[$0]!.width }.max() ?? 10, walk = wide / 1.3 + 4.5
            let left = Self.cycle - walk - 1 - Float(roads.count) * (Self.amber + Self.gap)
            var start: [Float] = [], green: [Float] = [], t: Float = 0
            for i in roads.indices {
                let g = left * (i == 0 ? 0.58 : 0.42 / Float(max(1, roads.count - 1))) / (roads.count == 1 ? 0.58 : 1)
                start.append(t); green.append(g); t += g + Self.amber + Self.gap
            }
            return Plan(roads: roads, start: start, green: green, walk: t, long: walk, shift: (n.at.x + n.at.y) / 11)          // green runs ahead of the traffic
        }
        // Two crossings a few car lengths apart on one street are one set of lights: green together, or the piece between stays full of people waiting at the second.
        for i in plans.indices { for j in 0..<i where simd_distance(plan.nodes[i].at, plan.nodes[j].at) < 40 {
            if let a = plans[i], let b = plans[j], a.roads.first == b.roads.first { plans[i]!.shift = b.shift }
        } }
    }
    @inline(__always) private func clock(_ p: Plan, _ time: Float) -> Float { let t = (time - p.shift) / Self.cycle; return (t - t.rounded(.down)) * Self.cycle }

    /// 0 red, 1 amber, 2 green. A crossroads without lights always says 2.
    func light(node: Int, road: String, time: Float) -> Int {
        guard plans.indices.contains(node), let p = plans[node], let i = p.roads.firstIndex(of: road) else { return 2 }
        let t = clock(p, time) - p.start[i]
        return t < 0 || t >= p.green[i] + Self.amber ? 0 : t < p.green[i] ? 2 : 1
    }
    /// Seconds left for people to cross; 0 when they must wait. All four sides cross together while every car stands.
    func walk(node: Int, time: Float) -> Float {
        guard plans.indices.contains(node), let p = plans[node] else { return 0 }
        let t = clock(p, time) - p.walk
        return t > 0 && t < p.long ? p.long - t : 0
    }
}

/// Somebody on the pavement.
struct Walker {
    enum State: UInt8 { case walking, standing, kerb, bus }                   // kerb: waiting to cross; bus: waiting at the stop
    fileprivate(set) var id: Int, figure: Int
    fileprivate(set) var at = SIMD3<Float>(), heading: Float = 0              // heading: radians from +X, anticlockwise
    fileprivate(set) var walked: Float = 0, speed: Float = 0                  // metres, for the step of the feet; m/s
    fileprivate(set) var state = State.walking
    fileprivate(set) var startled = false
    fileprivate(set) var crossing = false                                     // in the road
    /// The same as Traffic.Auto.yaw and Car.yaw: 0 looks along +Y, positive turns right.
    var yaw: Float { .pi / 2 - heading }

    /// What whoever thinks for them (city/Crowd.swift) wants, said anew once a picture. The feet keep clear of walls, cars and each other by themselves, whatever it says.
    struct Order { var stand = false, face: Float?, pace: Float?, aside: Float = 0, mate = -1, beside: Float = 0, back = false, broad: Float = 0, shy: Float = 0 }     // aside: metres to the left of the way they go; mate: whose side they walk at; back: turn round here
    fileprivate(set) var order = Order()
    fileprivate(set) var goal: (link: Int, s: Float)?, there = false          // where they are going, and whether they have come there
    /// Which way they go along the pavement, and which side of them the houses are: 1 left, -1 right, 0 none.
    fileprivate(set) var along: Float = 0, wall: Float = 0
    fileprivate(set) var onPavement = true
    var place: (link: Int, s: Float) { (link, s) }

    fileprivate var link = 0, way: Float = 1, s: Float = 0, off: Float = 0, pace: Float = 1.4, side: Float = 0, rest: Float = 0, face: Float = 0, fright: Float = 0, waited: Float = 0, turned: Float = 0, going = false, next = -1, stop = -1, push = SIMD2<Float>(), skirt: Float = 0, skirting: Float = 0, passing: Float = 0
        fileprivate var passedOn = -1
        fileprivate(set) var tucked = false                                 // two abreast would come too near somebody: one behind the other
}

/// Cars and people in the streets round the player. No drawing, no sound: it says where everything is and what it is doing.
final class Traffic {
    var paceOf: ((Int) -> Float?)?
    enum Kind: String, CaseIterable { case sedan, hatch, estate, taxi, coupe, pickup, van, bus, lorry, police }
    struct Make {
        var length: Float, width: Float, height: Float, base: Float, front: Float, wheel: Float      // base: between the axles; front: the front axle ahead of the middle
        var mass: Float, weight: Float, pull: Float, paints: [(SIMD3<Float>, Float)]
        var nose: Float { length / 2 - front }                                                        // bumper ahead of the front axle
    }
    private static let plain: [(SIMD3<Float>, Float)] = [(rgb(0xB9BBB8), 3), (rgb(0x2B2D30), 3), (rgb(0xD9D5C8), 3), (rgb(0x5A1F1E), 2), (rgb(0x24364F), 2.4), (rgb(0x4B5A4A), 1.3), (rgb(0x8A7A5C), 1.6), (rgb(0x6E7F8D), 1.8), (rgb(0x9B2F24), 1), (rgb(0x3F2E27), 1.2), (rgb(0x74352B), 0.8), (rgb(0x9DB0B4), 0.8)]
    /// A colour as it looks, turned into light.
    private static func rgb(_ h: Int) -> SIMD3<Float> {
        func light(_ v: Int) -> Float { let c = Float(v & 255) / 255; return c < 0.04045 ? c / 12.92 : powf((c + 0.055) / 1.055, 2.4) }
        return SIMD3(light(h >> 16), light(h >> 8), light(h))
    }
    static let makes: [Kind: Make] = [
        .sedan: Make(length: 4.52, width: 1.76, height: 1.42, base: 2.64, front: 1.42, wheel: 0.30, mass: 1300, weight: 5, pull: 1.7, paints: plain),
        .hatch: Make(length: 3.69, width: 1.61, height: 1.38, base: 2.40, front: 1.22, wheel: 0.28, mass: 900, weight: 3.5, pull: 1.7, paints: plain),
        .estate: Make(length: 4.73, width: 1.78, height: 1.45, base: 2.76, front: 1.46, wheel: 0.30, mass: 1400, weight: 2.5, pull: 1.6, paints: plain),
        .taxi: Make(length: 4.91, width: 1.85, height: 1.50, base: 2.86, front: 1.50, wheel: 0.32, mass: 1600, weight: 2.6, pull: 1.8, paints: [(rgb(0xD9A21B), 1)]),
        .coupe: Make(length: 4.36, width: 1.77, height: 1.30, base: 2.50, front: 1.35, wheel: 0.31, mass: 1200, weight: 1.6, pull: 2.2, paints: plain),
        .pickup: Make(length: 5.05, width: 1.83, height: 1.65, base: 2.95, front: 1.62, wheel: 0.34, mass: 1600, weight: 1.6, pull: 1.5, paints: plain),
        .van: Make(length: 5.09, width: 1.96, height: 2.05, base: 2.90, front: 1.60, wheel: 0.33, mass: 1900, weight: 1.8, pull: 1.3, paints: [(rgb(0xD6D3C6), 4), (rgb(0x4C6A7D), 1.5), (rgb(0x7B5B3A), 1), (rgb(0x3D4F3B), 1), (rgb(0x8E2D22), 0.7)]),
        .bus: Make(length: 10.97, width: 2.50, height: 3.05, base: 5.60, front: 2.90, wheel: 0.48, mass: 10500, weight: 1.0, pull: 0.95, paints: [(rgb(0x2E5B4C), 1)]),
        .lorry: Make(length: 6.93, width: 2.35, height: 3.0, base: 3.90, front: 2.45, wheel: 0.42, mass: 6500, weight: 0.9, pull: 0.95, paints: [(rgb(0x8C8F86), 2), (rgb(0x31506B), 1.2), (rgb(0x7A3224), 1), (rgb(0xB59A55), 0.8)]),
        .police: Make(length: 4.52, width: 1.76, height: 1.42, base: 2.64, front: 1.42, wheel: 0.30, mass: 1450, weight: 0.45, pull: 2.2, paints: [(rgb(0xE6E6E0), 1)]),
    ]

    struct Lamps: OptionSet { let rawValue: UInt8; static let head = Lamps(rawValue: 1), brake = Lamps(rawValue: 2), left = Lamps(rawValue: 4), right = Lamps(rawValue: 8), reverse = Lamps(rawValue: 16), sign = Lamps(rawValue: 32) }

    enum State: UInt8 { case driving, sliding, hurt, shuffling, dead, folding }        // sliding: knocked; hurt: stopped with the hazards on; shuffling: turning itself round; dead: stays; folding: its metal has it

    final class Auto {
        let id: Int, kind: Kind, make: Make, paint: SIMD3<Float>
        fileprivate(set) var state = State.driving
        fileprivate(set) var matrix = matrix_identity_float4x4                // model to world, flat on the road: the wheels go here
        fileprivate(set) var body = matrix_identity_float4x4                  // the same with the body leaning on its springs
        fileprivate(set) var at = SIMD2<Float>(), z: Float = 0                // the ground under the middle
        fileprivate(set) var heading: Float = 0                               // radians from +X, anticlockwise
        fileprivate(set) var speed: Float = 0, pull: Float = 0                // m/s, backward negative; m/s2
        fileprivate(set) var steer: Float = 0, wheel: Float = 0               // front wheels, radians, positive left; how far the wheels have rolled round, radians
        fileprivate(set) var lamps: Lamps = [.head]                           // as they shine now, blinking included
        fileprivate(set) var horn = false
        fileprivate(set) var way = 0, along: Float = 0                        // which way of Roads, and where the front axle is on it
        fileprivate(set) var knock: Float = 0                                 // m/s of the last blow, set for one step
        fileprivate(set) var cut = SIMD2<Float>()                             // how much shorter a crash made it, in front and behind
        fileprivate(set) var wrecked = false                                  // it does not go any more
        fileprivate var over = simd_quatf(ix: 0, iy: 0, iz: 0, r: 1), lies = false      // how a crash left it standing: that settles; or lying
        fileprivate(set) var held: Float = 0                                  // seconds it has stood still
        var yaw: Float { .pi / 2 - heading }
        var half: SIMD2<Float> { SIMD2(make.width / 2, make.length / 2) }
        var ahead: SIMD2<Float> { SIMD2(cos(heading), sin(heading)) }
        /// How it moves over the ground, and turns, anticlockwise.
        var going: SIMD2<Float> { state == .sliding || state == .folding ? velocity : ahead * speed }
        var turning: Float { state == .sliding || state == .folding ? spin : speed * sin(steer) / make.base }

        fileprivate struct Hold { var way: Int, start: Float }                // a turn that is ours; start: the odometer when the front axle came to it
        fileprivate struct Shift { var from: Float = 0, inn: Float = 0, to: Float = 0, out: Float = 1, size: Float = 0 }     // a swerve, in odometer metres; size to the left
        fileprivate struct Claim { var way: Int, a: Float, b: Float }         // a piece of somebody else's lane we are about to use
        fileprivate var path: [Int] = [], holds: [Hold] = [], claims: [Claim] = []
        fileprivate var s: Float = 0, odo: Float = 0, habit: Float = 0, hurry: Float = 1, room: Float = 2, time: Float = 1.3
        fileprivate var shift = Shift(), front = SIMD2<Float>()
        fileprivate var halted: Float = -1, asked: Float = 0                  // when it came to rest at a stop line; how long it has been wanting to go
        fileprivate(set) var blocker = Int.min                                // whose way it is in: another car's id, -2 the player's car, -4 the player on foot, -5 somebody crossing
        fileprivate var block: Float = 0, gap: Float = 100, honk: Float = 4, toot: Float = 0
        fileprivate var struck: Float = 0, angry = 0, shock: Float = 0        // the hardest blow lately, m/s; how often it still leans on the horn; seconds of braking because of what happened in front
        fileprivate var pinned: Float = 0, shut: Float = 0, dodge: Float = 0, blow: Float = 0, velocity = SIMD2<Float>(), spin: Float = 0, rest: Float = 0, tries = 0, gear: Float = 1, went: Float = 0
        fileprivate var lean = SIMD2<Float>(), leaning = SIMD2<Float>(), blink: Float = 0, settled = false
        fileprivate var stop = -1, served = -1, dwell: Float = 0
        fileprivate var dice: Dice
        /// A bus standing at its stop.
        var dwellNow: Bool { dwell > 0 }

        fileprivate init(id: Int, kind: Kind, paint: SIMD3<Float>, seed: UInt64) {
            self.id = id; self.kind = kind; make = Traffic.makes[kind]!; self.paint = paint; dice = Dice(seed)
            path.reserveCapacity(10); holds.reserveCapacity(4); claims.reserveCapacity(4)
            habit = dice.roll(-0.18, 0.18); hurry = dice.roll(0.84, 1.04); room = dice.roll(1.6, 2.7); time = dice.roll(1.0, 1.7); blink = dice.roll(); honk = dice.roll(3.5, 7)
            if make.length > 6 { habit *= 0.3; hurry *= 0.85; time += 0.4 }
            if kind == .taxi { hurry = 1.05; time = 0.95 }
        }
    }

    /// Where the bus stops: the kerb there, and the way people face.
    struct Stop { var name: String, at: SIMD2<Float>, facing: SIMD2<Float>, road: String; fileprivate var way = 0, s: Float = 0; fileprivate(set) var link = -1, linkS: Float = 0 }

    // what to change
    var most = 14, people = 16
    /// Somebody thinks for the walkers: they stand still and set off when they have a reason. Off: as they were, by the dice.
    var minded = false
    /// Where people come into being: the nearer of a few places, so that the streets round the player are not empty.
    var tries = 1
    var fov: Float = 1.8                                                        // the widest view, radians, side to side: 59 degrees up and down on a phone held sideways is 1.78

    // what there is
    private(set) var autos: [Auto] = []
    /// An empty street, for a test run.
    func clear(round p: SIMD2<Float>, within d: Float) { autos.removeAll { simd_distance($0.at, p) < d } }
    /// A car put somewhere, for a test run: standing with its hazards on, or on its way and out of hand.
    func put(_ kind: Kind, at p: SIMD2<Float>, heading: Float, speed: Float = 0) {
        let a = Auto(id: number + 1, kind: kind, paint: Self.makes[kind]!.paints[number % Self.makes[kind]!.paints.count].0, seed: UInt64(number + 77))
        number += 1                                                             // the last number given out, as in enter: no two cars may have the same one
        a.at = p; a.heading = heading; a.front = p + a.ahead * a.make.front; a.z = ground.height(p); a.state = speed == 0 ? .dead : .sliding; a.rest = 1e9; a.velocity = a.ahead * speed; a.speed = speed
        level(a, 0, true); a.body = a.matrix
        autos.append(a)
    }
    private(set) var walkers: [Walker] = []
    private(set) var stops: [Stop] = []
    let roads: Roads, paths: Pavements, signals: Signals
    private(set) var spared = 0                                                 // people taken out of the way at the last moment; should stay near 0

    private let ground: Ground
    private let solid: Area                                                     // what cannot be seen through
    private var posts: [(way: Int, s: Float)] = [], strolls: [(link: Int, s: Float, many: Float)] = [], strollSum: Float = 0
    private var dice: Dice
    private var number = 0
    private(set) var time: Float = 0
    private var busy: [Float] = []                                              // zebras with somebody on them or about to be: time it stays so
    private struct Box { var at: SIMD2<Float>, u: SIMD2<Float>, h: SIMD2<Float>, v: SIMD2<Float>, tag: Int }
    private static let playerCar = -2, playerSoon = -3, foot = -4, person = -5, thing = -6, nobody = Int.min
    private var boxes: [Box] = [], close: [Box] = []
    private var eye = SIMD3<Float>(), look = SIMD2<Float>(1, 0), wide: Float = 0
    private var car: Solid?, person: SIMD2<Float>?
    private var beat = 0

    init(_ plan: CityPlan, on ground: Ground, seed: UInt64 = 1984) {
        self.ground = ground
        roads = Roads(plan)
        paths = Pavements(roads, plan)
        signals = Signals(plan)
        dice = Dice(seed)
        let open: Set<String> = ["park", "hill", "beyond", "cliffs", "gasworks", "depot", "mole", "market", "quay", "ferry", "cannery_quay", "station"]
        solid = Area(plan.blocks.filter { !open.contains($0.name) }.flatMap(\.lot))
        busy = Array(repeating: 0, count: roads.zebras.count)
        for w in roads.ways where w.turn == .lane && w.traffic && w.length > 22 {
            var s: Float = 8
            while s < w.length - 8 { posts.append((w.id, s)); s += 12 }
        }
        let liked: [String: Float] = ["harbour": 1, "lantern": 1.3, "bell": 1.5, "station": 0.8, "park": 0.7, "exchange": 0.7, "mill": 0.5, "ferry": 0.4, "cannery": 0.15, "upper": 0.15]
        for l in paths.links where l.kind == .pavement && l.length > 4 {
            var s: Float = 2
            while s < l.length - 1 { let k = liked[l.road] ?? 0.3; strollSum += k; strolls.append((l.id, s, strollSum)); s += 8 }
        }
        func stop(_ name: String, _ road: String, _ way: Int, _ p: P2) {
            guard let w = roads.ways.filter({ $0.turn == .lane && $0.road == road && $0.way == way && ($0.beside < 0 || $0.index == 1) }).min(by: { roads.near($0.id, p).off < roads.near($1.id, p).off }) else { return }
            let s = roads.near(w.id, p).s, q = roads.place(w.id, s), out = -leftOf(dirOf(q.w)), kerb = P2(q.x, q.y) + out * (w.half - w.off)
            var x = Stop(name: name, at: kerb, facing: -out, road: road)
            x.way = w.id; x.s = s
            if let l = paths.links.filter({ $0.kind == .pavement && $0.road == road }).min(by: { a, b in nearest(a.id, kerb).d < nearest(b.id, kerb).d }) { x.link = l.id; x.linkS = nearest(l.id, kerb).s }
            stops.append(x)
        }
        stop("Theatre Row", "harbour", -1, P2(-36, -8))
        stop("Ferry pier", "harbour", -1, P2(-146, -8))
        stop("Bus station", "park", 1, P2(-72, 146))
        boxes.reserveCapacity(64); close.reserveCapacity(64); autos.reserveCapacity(32); walkers.reserveCapacity(48)
    }

    private func nearest(_ link: Int, _ p: P2) -> (s: Float, d: Float) {
        let l = paths.links[link]
        var best = Float.infinity, at = 0
        for k in 0..<l.count { let q = paths.spot[l.first + k], d = simd_distance_squared(p, P2(q.x, q.y)); if d < best { best = d; at = k } }
        return (Float(at) * l.step, best.squareRoot())
    }

    // MARK: asking

    /// 0 red, 1 amber, 2 green.
    func light(node: Int, road: String, time: Float) -> Int { signals.light(node: node, road: road, time: time) }

    /// Traffic cars near a place, as the player's car wants them. Fills a list that is kept from frame to frame.
    func solids(near p: SIMD2<Float>, within r: Float, into list: inout [Solid]) {
        list.removeAll(keepingCapacity: true)
        for a in autos where simd_distance_squared(a.at, p) < (r + a.make.length / 2) * (r + a.make.length / 2) { list.append(solid(a)) }
    }
    func solid(_ a: Auto) -> Solid {
        let v = a.going
        return Solid(id: a.id, at: P3(a.at + a.ahead * (a.cut.y - a.cut.x) / 2, a.z), yaw: a.yaw, half: P3(a.make.width / 2, (a.make.length - a.cut.x - a.cut.y) / 2, a.make.height / 2), velocity: P3(v, 0),
                     spin: -a.turning, mass: a.make.mass)
    }

    /// Give a car back after the player's car has run into it. blow: N s it took. Nothing happens without a blow.
    func pushed(_ s: Solid, blow: Float) {
        guard blow > 0, let a = autos.first(where: { $0.id == s.id }), a.state != .folding else { return }
        let hard = blow / a.make.mass
        a.heading = .pi / 2 - s.yaw; a.at = P2(s.at.x, s.at.y) - a.ahead * (a.cut.y - a.cut.x) / 2
        a.front = a.at + a.ahead * a.make.front
        a.settled = false
        if hard < 0.2, a.state != .sliding { a.speed = min(a.speed, max(0, simd_dot(P2(s.velocity.x, s.velocity.y), a.ahead))); return }     // a nudge
        a.blow = max(a.blow, hard)
        knock(a, P2(s.velocity.x, s.velocity.y), -s.spin)
    }

    /// Boxes only: the player's car against the traffic. Returns what each blow does to the player's car, and changes the traffic.
    func strike(_ me: Solid, _ found: (_ at: SIMD2<Float>, _ impulse: SIMD2<Float>, _ out: SIMD2<Float>) -> Void) {
        var me = me
        for a in autos where simd_distance_squared(a.at, P2(me.at.x, me.at.y)) < 200 {
            var b = solid(a)
            guard let t = Solid.touch(me, b) else { continue }
            let share = b.mass / (b.mass + me.mass), out = t.normal * t.depth
            b.at -= P3(out * (1 - share), 0)
            let j = Self.blow(&me, &b, t)
            found(t.at, j, out * share)
            pushed(b, blow: max(simd_length(j), 0.001))
        }
    }
    /// The push two boxes give each other where they touch.
    private static func blow(_ a: inout Solid, _ b: inout Solid, _ t: Solid.Touch) -> P2 {
        let n = t.normal, ra = t.at - P2(a.at.x, a.at.y), rb = t.at - P2(b.at.x, b.at.y)
        let ia = a.mass * (a.half.x * a.half.x + a.half.y * a.half.y) / 3, ib = b.mass * (b.half.x * b.half.x + b.half.y * b.half.y) / 3
        func gap() -> P2 { P2(a.velocity.x, a.velocity.y) + leftOf(ra) * -a.spin - P2(b.velocity.x, b.velocity.y) - leftOf(rb) * -b.spin }
        func ease(_ k: P2) -> Float { let x = side(ra, k), y = side(rb, k); return 1 / a.mass + 1 / b.mass + x * x / ia + y * y / ib }
        func give(_ k: P2) { a.velocity += P3(k / a.mass, 0); b.velocity -= P3(k / b.mass, 0); a.spin -= side(ra, k) / ia; b.spin += side(rb, k) / ib }
        let into = -simd_dot(gap(), n)
        guard into > 0 else { return P2() }
        let j = into * (1.05 + 0.2 * exp(-into / 3)) / ease(n)
        give(n * j)
        let u = leftOf(n), k = simd_clamp(-simd_dot(gap(), u) / ease(u), -0.3 * j, 0.3 * j)
        give(u * k)
        return n * j + u * k
    }

    private func knock(_ a: Auto, _ v: P2, _ spin: Float) {
        a.struck = max(a.struck, simd_length(v - a.going)); if a.struck > 1.5 { alarm(a) }
        a.state = .sliding; a.velocity = v; a.spin = simd_clamp(spin, -5, 5); a.settled = false
        a.shift = Auto.Shift(); a.claims.removeAll(keepingCapacity: true); a.tries = 0; a.dwell = 0
    }

    /// It banged: whoever comes along behind or towards it brakes, looks, and then goes on or round.
    private func alarm(_ a: Auto) {
        for o in autos where o !== a && o.state == .driving && o.shock <= 0 && o.speed > 1 {
            let d = a.at - o.at, far = simd_length(d)
            if far < 38, simd_dot(d, o.ahead) > far * 0.55 { o.shock = o.dice.roll(1.3, 2.4) }
        }
    }

    // MARK: folding

    /// Told by whoever has the metal of a car: is there any, for this one?
    var metal: ((Int) -> Bool)?
    /// What the traffic must not drive over, besides cars: a lamp post across the road.
    var litter: [(at: SIMD2<Float>, along: SIMD2<Float>, half: SIMD2<Float>)] = []
    /// The metal has the car: this is where it is now.
    func carry(_ a: Auto, _ m: float4x4, velocity v: SIMD3<Float>, spin: Float) {
        if a.state != .folding { knock(a, P2(v.x, v.y), spin); a.state = .folding; a.wrecked = a.wrecked || a.lies }
        let f = -P2(m.columns.1.x, m.columns.1.y), l = simd_length(f)
        a.at = P2(m.columns.3.x, m.columns.3.y); a.z = m.columns.3.z
        if l > 0.1 { a.heading = atan2(f.y, f.x) }
        a.front = a.at + a.ahead * a.make.front
        a.velocity = P2(v.x, v.y); a.spin = simd_clamp(spin, -5, 5); a.speed = simd_dot(a.velocity, a.ahead); a.pull = 0
        a.matrix = m; a.body = m; a.settled = false
    }
    /// It has come to rest inside: a stiff car again, shorter, and perhaps one that will not go. hard: m/s it was struck.
    func release(_ a: Auto, cut: SIMD2<Float>, wrecked: Bool, hard: Float) {
        a.cut = cut; a.wrecked = a.wrecked || wrecked; a.blow = max(a.blow, hard); a.struck = max(a.struck, hard); a.state = .sliding
        if a.body.columns.2.z < 0.75 { a.lies = true; a.wrecked = true; a.state = .dead; a.speed = 0; a.velocity = P2(); a.rest = .infinity; return }
        let was = a.body
        level(a, 0, true)
        a.over = simd_quatf(a.matrix.inverse * was)
    }

    // MARK: time

    /// Put cars and people about, as if they had always been there. For the start, and after a jump to another place.
    func settle(time t: Float, eye e: SIMD3<Float>, look l: SIMD3<Float>, car c: Solid?, foot: SIMD2<Float>?, anywhere: Float? = nil) {
        autos.removeAll(); walkers.removeAll(); trips = [:]
        time = t; car = c; person = foot; aim(e, l)
        for _ in 0..<600 where autos.count < most { enter(from: 25, unseenOnly: true) }
        for _ in 0..<600 where walkers.count < people { stroll(from: anywhere ?? 12, anywhere: anywhere != nil) }
        if minded { for _ in 0..<30 where unlike(all: true).isEmpty { break } }                    // the picture is still black: anybody may change
    }

    /// Move everything on. car: the player's, driven or parked. foot: the player, when walking.
    func step(_ dt: Float, time t: Float, eye e: SIMD3<Float>, look l: SIMD3<Float>, car c: Solid?, foot: SIMD2<Float>?) {
        guard dt > 0, dt.isFinite else { return }
        var left = min(dt, 0.1)
        time = t - left; car = c; person = foot; aim(e, l)
        for a in autos { a.knock = a.blow; a.blow = 0 }
        while left > 0.0001 {
            let h = min(left, 1 / 40)
            left -= h; time += h
            tick(h)
        }
    }

    private func aim(_ e: SIMD3<Float>, _ l: SIMD3<Float>) {
        eye = e
        let f = P2(l.x, l.y), n = simd_length(f)
        if n > 0.05 { look = f / n; wide = cos(min(.pi, fov / 2 + 0.22)) } else { wide = -1 }       // looking straight down shows all round
    }

    /// Whether a thing here could be seen now. Corners hide, darkness does not: lamps show a long way.
    private func seen(_ p: P2, near: Float = 30) -> Bool {
        let d = p - P2(eye.x, eye.y), l = simd_length(d)
        if l < near { return true }
        if l > 330 || simd_dot(d, look) < l * wide { return false }
        return eye.z > 12 || !solid.cuts(P2(eye.x, eye.y), p)
    }

    private func tick(_ dt: Float) {
        beat += 1
        gather()
        for a in autos {
            switch a.state {
            case .driving: drive(a, dt)
            case .sliding: slide(a, dt)
            case .hurt: rest(a, dt)
            case .shuffling: shuffle(a, dt)
            case .folding: break
            case .dead: a.speed = 0; a.rest -= dt; if a.rest < 0 { a.state = .hurt; a.tries = 6 }        // another go, now and then
            }
        }
        crash(dt)
        for a in autos { show(a, dt) }
        walk(dt)
        if autos.count < most { enter(from: 90, unseenOnly: true) }
        if walkers.count < people { stroll(from: 34) }
        if beat % 20 == 0 { leave() }
    }

    private func gather() {
        boxes.removeAll(keepingCapacity: true)
        for a in autos { boxes.append(Box(at: a.at, u: a.ahead, h: a.half, v: a.state == .sliding ? a.velocity : a.ahead * a.speed, tag: a.id)) }
        if let c = car {
            let u = P2(sin(c.yaw), cos(c.yaw)), v = P2(c.velocity.x, c.velocity.y), h = P2(c.half.x, c.half.y), at = P2(c.at.x, c.at.y)
            boxes.append(Box(at: at, u: u, h: h, v: v, tag: Self.playerCar))
            if simd_length_squared(v) > 4 { boxes.append(Box(at: at + v * 0.6, u: u, h: h, v: v, tag: Self.playerSoon)) }
        }
        for q in litter { boxes.append(Box(at: q.at, u: q.along, h: q.half, v: P2(), tag: Self.thing)) }
        if let p = person { boxes.append(Box(at: p, u: P2(1, 0), h: P2(0.55, 0.55), v: P2(), tag: Self.foot)) }
        for w in walkers where w.crossing { boxes.append(Box(at: P2(w.at.x, w.at.y), u: P2(1, 0), h: P2(0.4, 0.4), v: P2(), tag: Self.person)) }
        if let p = person {                                                      // the player at a zebra counts like anybody
            for (i, z) in roads.zebras.enumerated() where simd_distance_squared(z.at, p) < 170 {
                let d = p - z.at
                if abs(simd_dot(d, z.along)) < 1.8, abs(side(z.along, d)) < z.half + (z.rule == .signal ? 0 : 0.7) { busy[i] = max(busy[i], time + 0.3) }
            }
        }
    }

    // MARK: driving

    /// Where the front axle should be, some way ahead.
    @inline(__always) private func track(_ a: Auto, _ d: Float) -> (p: P2, h: Float) {
        var i = 0, s = a.s + d
        while i < a.path.count - 1, s > roads.ways[a.path[i]].length { s -= roads.ways[a.path[i]].length; i += 1 }
        let w = a.path[i], q = roads.place(w, s), k = roads.bend(w, s)
        let off = a.habit - simd_clamp(k * a.make.base * a.make.base / 4, -0.8, 0.8) + swerve(a, a.odo + d)      // long ones swing wide so the back wheels clear the kerb
        return (P2(q.x, q.y) + P2(-sin(q.w), cos(q.w)) * off, q.w)
    }
    @inline(__always) private func swerve(_ a: Auto, _ o: Float) -> Float {
        let h = a.shift
        if h.size == 0 || o < h.from || o > h.to + h.out { return 0 }
        if o < h.from + h.inn { return h.size * simd_smoothstep(0, 1, (o - h.from) / h.inn) }
        return o < h.to ? h.size : h.size * (1 - simd_smoothstep(0, 1, (o - h.to) / h.out))
    }

    /// The turn to take at the end of a lane.
    private func choose(_ a: Auto, after lane: Int, from before: Int) -> Int {
        let w = roads.ways[lane]
        if a.kind == .bus {
            let line: [String: (at: String, into: String, way: Int)] = ["harbour": ("ferry", "ferry", 1), "ferry": ("park", "park", 1), "park": ("exchange", "exchange", -1), "exchange": ("harbour", "harbour", -1)]
            if let r = line[w.road] {
                let turns = roads.nodes[w.node].roads.contains(r.at)
                if let t = w.next.first(where: { let v = roads.ways[$0]; return turns ? v.road == r.into && v.way == r.way : v.turn == .straight && v.road == w.road }) { return t }
            }
        }
        var sum: Float = 0, pick = -1, spare = -1
        let before = before >= 0 ? roads.ways[before] : nil, tight = w.length < a.make.length + 0.6
        for t in w.next {
            let v = roads.ways[t]
            guard v.traffic else { continue }
            spare = t
            if v.tight < a.make.base * 1.3 { continue }
            let on = roads.ways[v.next[0]]
            // A long one would stand across the crossing if it had to stop on a short piece: it only goes straight over those.
            if on.length < a.make.length + 0.6, v.turn != .straight { continue }
            if tight, let b = before, b.turn == .straight, v.turn != .straight { continue }
            if v.turn == .back, a.make.length > 6 { continue }
            let k: Float = v.turn == .straight ? 1.2 : v.turn == .right ? 0.7 : 0.6
            sum += k * (v.road == "hill" ? 0.5 : v.road == "cannery" ? 0.5 : 1)
            if a.dice.roll() * sum < k { pick = t }
        }
        return pick >= 0 ? pick : spare
    }
    private func plan(_ a: Auto) {
        while a.path.count < 6 {
            let l = a.path[a.path.count - 1]
            if roads.ways[l].turn != .lane { a.path.append(roads.ways[l].next[0]); continue }
            let t = choose(a, after: l, from: a.path.count > 1 ? a.path[a.path.count - 2] : -1)
            guard t >= 0 else { break }
            a.path.append(t)
        }
    }

    private func passed(_ o: Auto, _ h: Auto.Hold, _ b1: Float) -> Bool {
        h.start < .infinity && o.odo - h.start + o.make.nose - o.make.length > b1 + 0.8
    }

    /// Will a light further on still be green when it gets there, slowly or fast?
    private func lasts(_ a: Auto, _ k: Int) -> Bool {
        let w = roads.ways[a.path[k]]
        var far = -a.s
        for i in 0..<k { far += roads.ways[a.path[i]].length }
        for v in [Float(4), 7, 13] where signals.light(node: w.node, road: w.out, time: time + far / max(v, a.speed * 0.7)) != 2 { return false }
        return true
    }

    /// May it go through the crossroads now? k: which part of its path the turn is.
    private func free(_ a: Auto, _ k: Int, _ need: Float) -> Bool {
        let t = a.path[k], w = roads.ways[t], node = roads.nodes[w.node]
        switch node.rule {
        case .signal:
            let l = signals.light(node: w.node, road: w.out, time: time)
            if l == 0 || l == 1 && need < 3 { return false }
            if k > 1, !lasts(a, k) { return false }
        case .sign: if k > 1 || a.halted < 0 || time - a.halted < 0.7 { return false }
        case .free: break
        }
        // Whoever already has the crossing.
        for o in autos where o !== a { for h in o.holds where roads.ways[h.way].node == w.node {
            if a.asked > 40, o.held > 40, o.state != .driving || o.blocker != Self.nobody { continue }      // broken down or shut in there: round it, then
            for c in w.cross where c.other == h.way && !passed(o, h, c.b1) { return false }
        } }
        // Whoever should go first.
        if node.rule != .free { for o in autos where o !== a && o.state == .driving && o.path.count > 1 && o.holds.isEmpty {
            let u = o.path[1], v = roads.ways[u]
            guard roads.ways[o.path[0]].turn == .lane, v.node == w.node, let c = w.cross.first(where: { $0.other == u }) else { continue }
            if node.rule == .sign {
                if o.halted >= 0, o.halted < a.halted || o.halted == a.halted && o.id < a.id, o.asked < 12 { return false }
            } else {
                if signals.light(node: v.node, road: v.out, time: time) != 2 { continue }
                let far = roads.ways[o.path[0]].length - o.s - o.make.nose
                if a.asked > 25 { if o.asked > 25, o.id < a.id { return false }; continue }
                if o.asked > 25, far < 3 { return false }
                if w.turn == .left, v.turn != .left, far / max(o.speed, 4) < (c.a1 + a.make.length) / 6 + 1.2 { return false }
            }
        } }
        // Somewhere to go on the other side, clear of the zebra.
        guard k + 1 < a.path.count else { return true }
        let on = a.path[k + 1], v = roads.ways[on]
        var room = Float.infinity
        for o in autos where o !== a {
            if o.path.first == on {
                let r = o.s - o.make.front - o.make.length / 2 + (o.state == .driving ? o.speed * o.speed / 5 : 0)
                room = min(room, r)
            } else if o.holds.contains(where: { roads.ways[$0.way].next.first == on }) { room = min(room, v.length) - o.make.length - 2.5 }
        }
        if let c = car, a.shut < 12 || simd_length_squared(c.velocity) > 0.1 {          // left standing there while the light was green: go up to it, then round it
            let p = P2(c.at.x, c.at.y), q = roads.place(on, 0)
            if simd_distance_squared(p, P2(q.x, q.y)) < 400 {
                let (s, off) = roads.near(on, p)
                if off < 2.4, s > 0.1 { room = min(room, s - c.half.y + simd_length_squared(c.velocity) / 5) }
            }
        }
        if room < a.make.length + 1 { return false }
        if v.length < a.make.length + 0.05 { return k + 2 < a.path.count && (holds(a, a.path[k + 2]) || free(a, k + 2, 0)) }
        return true
    }
    private func holds(_ a: Auto, _ t: Int) -> Bool { a.holds.contains { $0.way == t } }
    private func take(_ a: Auto, _ k: Int) {
        if !holds(a, a.path[k]) { a.holds.append(Auto.Hold(way: a.path[k], start: .infinity)) }
        if k + 2 < a.path.count, roads.ways[a.path[k + 1]].length < a.make.length + 0.05 { take(a, k + 2) }
    }

    private func drive(_ a: Auto, _ dt: Float) {
        let m = a.make, v = a.speed
        plan(a)
        var pull = Float(8)
        let w = roads.ways[a.path[0]]

        // The road itself: limits, bends, and what the next piece asks for.
        var top = roads.cap(a.path[0], a.s) * a.hurry * (m.length > 6 && w.turn != .lane ? 0.8 : 1)
        var rest = w.length - a.s
        for i in 1..<min(4, a.path.count) where rest < 45 {
            let c = roads.cap(a.path[i], 0) * a.hurry * (m.length > 6 ? 0.85 : 1)
            top = min(top, (c * c + 2 * 1.5 * max(0, rest)).squareRoot())
            rest += roads.ways[a.path[i]].length
        }
        if a.shift.size != 0, a.odo < a.shift.to + a.shift.out, a.stop < 0 { top = min(top, 5) }
        if v <= top { let r = v / max(top, 0.1); pull = m.pull * (1 - r * r * r * r) } else { pull = max(-3, (top - v) * 1.4) }
        func halt(_ d: Float) {                                                  // come to rest within d
            if d < 0.35, v < 0.5 { pull = min(pull, -v / dt); return }
            let need = v * v / (2 * max(d, 0.05))
            if need > 1.25 { pull = min(pull, -min(need * 1.03, 8.5)) } else if d < 6 { pull = min(pull, ((2 * 1.2 * d).squareRoot() - v) * 2) }
        }

        // Crossroads and zebras ahead.
        var d = -a.s, wants = false
        for i in 0..<a.path.count {
            let t = roads.ways[a.path[i]], line = d - m.nose                      // from the bumper to where this piece begins
            if line > 60 { break }
            if t.turn != .lane {
                if i > 0, d > 0, line > -1 {
                    let need = v * v / (2 * max(line, 0.05))
                    var mine = holds(a, t.id)
                    if mine, roads.nodes[t.node].rule == .signal, i == 1, need < 3, signals.light(node: t.node, road: t.out, time: time) != 2 || a.path.count > 3 && holds(a, a.path[3]) && roads.nodes[roads.ways[a.path[3]].node].rule == .signal && !lasts(a, 3) { a.holds.removeAll { $0.start == .infinity }; mine = false }
                    if roads.nodes[t.node].rule == .sign, i == 1, !mine, line < 1.3, v < 0.35 { if a.halted < 0 { a.halted = time } }
                    if !mine {
                        if i == 1, line < v * v / 3 + v * 0.6 + 7 {
                            wants = v < 0.5
                            if free(a, i, need) { take(a, i); mine = true }
                        }
                        if !mine { halt(line - 0.05); break }
                    }
                    // Only the first at the line may keep it for himself.
                    if i == 1, a.held > 2, autos.contains(where: { $0 !== a && $0.path.first == a.path[0] && $0.s > a.s && $0.speed < 0.3 }) { a.holds.removeAll { $0.start == .infinity }; halt(line - 0.05); break }
                    // People on the bars, seen from the stop line.
                    if t.over.contains(where: { busy[$0.zebra] > time && $0.a < 6 }), need < 6 { halt(line - 0.05); break }
                }
                for o in t.over where busy[o.zebra] > time {
                    let z = d + o.a - m.nose
                    if z > -0.3, v * v / (2 * max(z - 0.6, 0.05)) < 7 { halt(max(z - 0.6, 0)) }
                }
            }
            d += t.length
        }
        a.asked = wants ? a.asked + dt : v > 1 ? 0 : a.asked
        // Asking where a light says go, or where there is no light at all: what keeps it back is standing there.
        let ahead = a.path.count > 1 ? roads.ways[a.path[1]] : w, lit = roads.nodes[ahead.node].rule == .signal
        if wants, !lit || light(node: roads.ways[a.path[0]].node, road: w.road, time: time) == 2 { a.shut += dt } else if v > 1 { a.shut = 0 }
        if a.asked > 50 || a.shut > 9, wants, a.kind != .bus, beat % 80 == a.id % 80, !a.holds.contains(where: { $0.start == .infinity }) {      // tired of waiting: another way, if there is one
            let same = a.path[1]
            for _ in 0..<6 { a.path.removeLast(a.path.count - 1); plan(a); if a.path.count > 1, a.path[1] != same { break } }
        }

        // Somebody going round something in our lane.
        for o in autos where o !== a && !o.claims.isEmpty { for c in o.claims where c.way == a.path[0] && a.s + m.nose < c.a + 0.5 {
            let r = c.a - a.s - m.nose - 1
            if v * v / (2 * max(r, 0.05)) < 6 { halt(max(0, r)) }
        } }

        // The bus and its stops.
        if a.kind == .bus { pull = min(pull, serve(a, dt, halt: { d in let was = pull; halt(d); let p = pull; pull = was; return p })) }

        // Everything standing or moving where we are about to be.
        let reach = min(48, v * v / 3.2 + v * a.time + 9)
        close.removeAll(keepingCapacity: true)
        let mid = a.front + a.ahead * reach / 2
        for b in boxes where b.tag != a.id { let r = reach / 2 + b.h.y + 3; if simd_distance_squared(b.at, mid) < r * r { close.append(b) } }
        a.blocker = Self.nobody; a.gap = 100
        if !close.isEmpty {
            var x = m.nose + 0.3
            let stepLong: Float = 1.2, half = P2(m.width / 2 + 0.2, stepLong / 2 + 0.05)
            while x < reach, !close.isEmpty {
                let (p, h) = track(a, x), u = dirOf(h)
                var i = 0
                while i < close.count {
                    let b = close[i]
                    let far = b.h.y + 2.2
                    if simd_distance_squared(b.at, p) < far * far, Solid.meet(p, u, half, b.at, b.u, b.h) {
                        close.swapAt(i, close.count - 1); close.removeLast()
                        // Our own place now may already overlap the lane of one beside us; that is no reason to stop.
                        let e = abs(simd_dot(u, b.u)) * b.h.y + abs(side(u, b.u)) * b.h.x, near = x - m.nose + simd_dot(b.at - p, u) - e
                        let gap = max(0, near), fast = simd_dot(b.v, u)
                        var keep = a.room, T = a.time
                        if b.tag == Self.playerSoon { keep = 0.5; T = 0.3 }
                        if b.tag == Self.foot || b.tag == Self.person { keep = 1.6; T = 0.5 }
                        if fast < 0.3, gives(b.tag), w.turn != .lane || w.length - a.s - gap > 22, a.shift.size == 0 { keep = 5.6 }      // room to go round
                        let s1 = keep + max(0, v * T + v * (v - fast) / (2 * (m.pull * 2).squareRoot())), r = s1 / max(gap, 0.1)
                        let top4 = v / max(top, 0.1)
                        let q = max(-8.5, m.pull * (1 - top4 * top4 * top4 * top4 - r * r))
                        if q < pull { pull = q }
                        if gap < a.gap { a.gap = gap; a.blocker = b.tag }
                        if gap < 0.6, v < 1 { pull = min(pull, -v / dt) }
                        continue
                    }
                    i += 1
                }
                x += stepLong
            }
        }
        if a.shock > 0 { a.shock -= dt; if v > 2.5 { pull = min(pull, -4.5) } else { pull = min(pull, 0.3) } }
        let was = a.pull
        pull = pull < was ? max(pull, was - (pull < -4 ? 60 : 14) * dt) : min(pull, was + 7 * dt)
        a.pull = pull
        var fast = max(0, v + pull * dt)
        if fast < 0.02, pull < 0.05 { fast = 0 }

        // Held up.
        if v < 0.3, a.blocker != Self.nobody { a.block += dt } else if v > 1.5 { a.block = 0 }
        if v > 3 { a.tries = 0 }
        let facing = a.block > 9 && a.gap < 4 && a.stop < 0 && yields(a)
        if a.block > 4, a.gap < 9, a.stop < 0, Int(a.block * 40) % 20 == 0, facing || gives(a.blocker) {
            if a.shift.size == 0, !facing { goRound(a) }
            if a.block > 9, a.gap < 4 {                                          // nose to nose: back a little, then try again
                a.shift = Auto.Shift(); a.claims.removeAll(keepingCapacity: true)
                a.state = .shuffling; a.gear = -1; a.went = 0; a.rest = 3.6; a.tries = 3; a.block = 0
                return
            }
        }
        let ours = a.blocker == Self.playerCar || a.blocker == Self.foot
        a.honk -= dt
        if ours, v < 0.5, a.gap < 9, a.block > 3.5, a.honk < 0 { a.toot = a.dice.roll(0.25, 0.9); a.honk = a.dice.roll(5, 13) }
        if ours || a.blocker == Self.playerSoon, pull < -5.5, v > 4, a.honk < 0 { a.toot = 0.7; a.honk = 4 }

        // Steering: the front axle follows the lane, the rest of the car is drawn after it.
        let (p, h0) = track(a, 0), (p1, _) = track(a, 0.8), u = p1 - p, h = simd_length_squared(u) > 0.01 ? atan2(u.y, u.x) : h0
        let off = side(dirOf(h), a.front - p)
        var want = simd_clamp(turnOf(h - a.heading) - atan(1.5 * off / (fast + 1.4)), -0.66, 0.66)
        if a.dodge != 0, !roads.road.holds(a.front + a.ahead * (m.nose + 0.3) + leftOf(a.ahead) * (a.dodge > 0 ? 1 : -1) * (m.width / 2 + 0.3)) { a.dodge = 0 }      // not over the kerb
        if a.dodge != 0 { want = a.dodge > 0 ? 0.35 : -0.35; a.dodge = abs(a.dodge) <= dt ? 0 : a.dodge - (a.dodge > 0 ? dt : -dt) }
        let quick = (0.5 + min(fast, 4) * 0.5) * dt
        if fast > 0.05 || a.dodge != 0 { a.steer += simd_clamp(want - a.steer, -quick, quick) }
        let next = a.front + dirOf(a.heading + a.steer) * fast * dt, turned = a.heading + fast * sin(a.steer) / m.base * dt, mid2 = next - dirOf(turned) * m.front
        if fast > 0 {                                                            // last word: never into anybody
            let u2 = dirOf(turned)
            for b in boxes where b.tag != a.id && b.tag != Self.playerSoon && b.tag != Self.person && simd_distance_squared(b.at, mid2) < 160 {
                if let t = Solid.touch(mid2, u2, a.half + 0.06, b.at, b.u, b.h), t.depth > (Solid.touch(a.at, a.ahead, a.half + 0.06, b.at, b.u, b.h)?.depth ?? 0) + (t.depth > 0.04 ? 0.00001 : 0.0002) {      // sliding past or coming away is allowed, going in is not
                    if abs(simd_dot(t.normal, u2)) < 0.5 { a.dodge = side(u2, t.normal) > 0 ? 0.8 : -0.8 }      // beside it: steer away for a moment
                    fast = 0; a.pull = min(0, a.pull)
                    if a.blocker == Self.nobody { a.blocker = b.tag; a.gap = 0 }
                    a.pinned += dt
                    break
                }
            }
        }
        // Caught against somebody's side, where no gap says so: back out of it, and try again.
        if fast > 0.6 { a.pinned = 0 } else if a.pinned > 5 {
            a.pinned = 0; a.shift = Auto.Shift(); a.claims.removeAll(keepingCapacity: true)
            a.state = .shuffling; a.gear = -1; a.went = 0; a.rest = 3.6; a.tries = 3; a.block = 0; a.speed = 0
            return
        }
        if fast > 0 {
            a.front = next; a.heading = turnOf(turned); a.at = mid2
            let q = roads.place(a.path[0], a.s), f = dirOf(q.w), n = simd_dot(a.front - P2(q.x, q.y), f)
            let ds = simd_clamp(n, 0, fast * dt * 2)
            a.s += ds; a.odo += ds
            a.settled = false
        }
        a.speed = fast
        while a.s > roads.ways[a.path[0]].length, a.path.count > 1 {
            a.s -= roads.ways[a.path[0]].length
            a.path.removeFirst()
            let t = roads.ways[a.path[0]]
            if t.turn != .lane {
                if let i = a.holds.firstIndex(where: { $0.way == t.id }) { a.holds[i].start = a.odo - a.s } else { a.holds.append(Auto.Hold(way: t.id, start: a.odo - a.s)) }
                a.halted = -1; a.asked = 0
            }
        }
        if !a.holds.isEmpty { a.holds.removeAll { $0.start < .infinity && a.odo - $0.start + m.nose - m.length > roads.ways[$0.way].length + 0.3 } }
        if a.shift.size != 0, a.odo > a.shift.to + a.shift.out { a.shift = Auto.Shift(); a.claims.removeAll(keepingCapacity: true) }
        else if !a.claims.isEmpty, a.odo > a.shift.to + a.shift.out * 0.7 { a.claims.removeAll(keepingCapacity: true) }
        a.way = a.path[0]; a.along = a.s
    }

    /// Things worth driving round: the player's car left in the road, a wreck, a bus taking people on.
    private func gives(_ tag: Int) -> Bool {
        if tag == Self.playerCar { return car.map { simd_length_squared($0.velocity) < 0.1 } ?? false }
        guard tag >= 0, let o = autos.first(where: { $0.id == tag }) else { return false }
        return o.state == .hurt || o.state == .dead || o.dwell > 3
    }

    /// Two that wait for each other: the one out of its lane backs away, or else the younger.
    private func yields(_ a: Auto) -> Bool {
        guard a.blocker >= 0, let o = autos.first(where: { $0.id == a.blocker }), o.state == .driving, o.blocker == a.id, o.speed < 0.1 else { return false }
        return (a.shift.size != 0) == (o.shift.size != 0) ? a.id > o.id : a.shift.size != 0
    }

    private func goRound(_ a: Auto) {
        guard let b = boxes.first(where: { $0.tag == a.blocker }) else { return }
        let w = roads.ways[a.path[0]], hw = a.make.width / 2
        var lo = Float.infinity, hi = -Float.infinity, end: Float = 0
        for i in 0..<30 {
            let x = Float(i), (p, h) = track(a, x), u = dirOf(h)
            for c in 0..<4 {
                let q = b.at + b.u * (c & 1 == 0 ? b.h.y : -b.h.y) + leftOf(b.u) * (c & 2 == 0 ? b.h.x : -b.h.x), d = q - p, f = simd_dot(d, u)
                if abs(f) <= 0.7 { lo = min(lo, side(u, d)); hi = max(hi, side(u, d)); end = max(end, x + f) }
            }
        }
        guard hi > lo else { return }
        let stop = end + a.make.length / 2 + a.make.front + 0.8, out: Float = 9
        if w.turn == .lane, a.s + stop + 5 > w.length {                          // out past the stop line: only when the crossing is ours
            guard a.block > 12, a.path.count > 2 else { return }
            if a.halted < 0 { a.halted = time - 1 }
            guard holds(a, a.path[1]) || free(a, 1, 0) else { return }
            take(a, 1)
        }
        for size in [hi + hw + 0.5, lo - hw - 0.5] where abs(size) < 4.8 && abs(size) > 0.1 {
            let s = Auto.Shift(from: a.odo, inn: max(3.5, a.gap + a.make.nose + 0.8), to: a.odo + stop, out: out, size: size)
            a.shift = s
            var ok = true, x: Float = 0
            while x < stop + out, ok {
                let (p, h) = track(a, x), u = dirOf(h), l = leftOf(u)
                for k in [Float(1), -1] where !roads.road.holds(p + l * k * (hw + 0.35)) { ok = false }
                if ground.clear(p).distance < min(hw + 0.15, ground.reach) { ok = false }
                if ok { for c in boxes where c.tag != b.tag && c.tag != a.id && c.tag != Self.playerSoon && Solid.meet(p, u, P2(hw + 0.25, 0.7), c.at, c.u, c.h) { if x > a.make.nose { ok = false; break } } }
                x += 1
            }
            a.shift = Auto.Shift()
            guard ok else { continue }
            // Whose lane is it, and can they stop?
            var claims: [Auto.Claim] = []
            let far = track(a, stop + out * 0.6).p, here = track(a, a.make.nose).p
            for v in roads.ways where w.turn == .lane && v.edge == w.edge && v.turn == .lane && v.id != w.id {
                let (s1, _) = roads.near(v.id, far), (s0, _) = roads.near(v.id, here), low = min(s0, s1), high = max(s0, s1), q = roads.place(v.id, (low + high) / 2)
                let mine = track(a, stop / 2), lane = side(dirOf(mine.h), P2(q.x, q.y) - mine.p)
                if abs(lane - size) > hw + 1.4 { continue }
                for o in autos where o !== a {
                    var r: Float = .infinity
                    if o.path.first == v.id { r = low - o.s - o.make.nose; if o.s - o.make.front - o.make.length / 2 > high { r = .infinity } }
                    else if let k = o.path.firstIndex(of: v.id), k < 3, !o.holds.isEmpty { r = low + (roads.ways[o.path[0]].length - o.s) }
                    if r < o.speed * o.speed / 3.6 + 4 { ok = false }
                }
                claims.append(Auto.Claim(way: v.id, a: low - 1, b: high))
            }
            if w.turn != .lane { for o in autos where o !== a && o.speed > 1 && simd_distance(o.at, a.at) < 14 + o.speed * 2 { ok = false } }
            guard ok else { continue }
            a.shift = s; a.claims = claims; a.block = 0
            return
        }
    }

    private func serve(_ a: Auto, _ dt: Float, halt: (Float) -> Float) -> Float {
        if a.stop < 0 {
            for (i, x) in stops.enumerated() where i != a.served && x.way == a.path[0] && x.s > a.s + 8 && x.s < a.s + 34 && roads.ways[x.way].index == roads.ways[a.path[0]].index {
                a.stop = i; a.dwell = 0
                let d = x.s - a.s, w = roads.ways[x.way], most = w.half - w.off - a.make.width / 2 - 0.5, q = roads.place(x.way, x.s), l = leftOf(dirOf(q.w))
                var pull: Float = 0
                for k in [most, most * 0.5, 0.3] {                                // as near the kerb as parked cars allow
                    if (-2...1).allSatisfy({ j in ground.clear(P2(q.x, q.y) + dirOf(q.w) * Float(j) * 3.5 - l * k).distance > min(ground.reach, a.make.width / 2 + 0.1) }) { pull = k; break }
                }
                a.shift = Auto.Shift(from: a.odo + max(0, d - 17), inn: 13, to: .infinity, out: 13, size: -pull)
            }
            return 100
        }
        let d = stops[a.stop].s - a.s
        if a.speed < 0.1, d < 1.2 || a.dwell > 0 {
            a.dwell += dt
            if a.dwell > 13 + Float(a.id % 5), !boxes.contains(where: { b in                      // out again when the lane is free
                let r = b.at - a.at, f = simd_dot(r, a.ahead), l = side(a.ahead, r)
                return b.tag != a.id && l > 0.5 && l < 4.2 && f < 8 && f > -8 - max(0, simd_dot(b.v, a.ahead)) * 2 && simd_dot(b.v, a.ahead) > 0.5
            }) { a.served = a.stop; a.stop = -1; a.shift.to = a.odo; a.dwell = 0; return 100 }
            return -a.speed / dt
        }
        return halt(max(0, d))
    }

    // MARK: knocked about

    private func slide(_ a: Auto, _ dt: Float) {
        let u = a.ahead, l = leftOf(u)
        var f = simd_dot(a.velocity, u), c = simd_dot(a.velocity, l)
        let brake: Float = 4.2 * dt, scrub: Float = 6.2 * dt, twist: Float = 5.5 * dt      // wet tar
        f -= simd_clamp(f, -brake, brake); c -= simd_clamp(c, -scrub, scrub); a.spin -= simd_clamp(a.spin, -twist, twist)
        a.velocity = u * f + l * c
        a.at += a.velocity * dt
        a.heading = turnOf(a.heading + a.spin * dt)
        a.steer *= 1 - 2 * dt
        // Walls, posts, the edge of the quay.
        if simd_length_squared(a.velocity) > 0.01 || abs(a.spin) > 0.05 {
            let v = a.ahead, n = leftOf(v), h = a.half - 0.25, I = (a.half.x * a.half.x + a.half.y * a.half.y) / 3
            for k in 0..<6 {
                let r = v * (k < 2 ? h.y : k < 4 ? -h.y : 0) + n * (k & 1 == 0 ? h.x : -h.x), g = ground.clear(a.at + r)
                guard g.distance < 0.25, simd_length_squared(g.away) > 0.2 else { continue }
                a.at += g.away * min(0.25 - g.distance, (simd_length(a.velocity) + 2) * dt)
                let into = -simd_dot(a.velocity + leftOf(r) * a.spin, g.away)
                if into > 0 {
                    let x = side(r, g.away), j = into * 1.15 / (1 + x * x / I)
                    a.velocity += g.away * j; a.spin = simd_clamp(a.spin + x * j / I, -5, 5)
                }
            }
        }
        a.front = a.at + a.ahead * a.make.front
        a.speed = f; a.pull = 0; a.settled = false
        if simd_length_squared(a.velocity) < 0.01, abs(a.spin) < 0.04 { a.state = .hurt; a.speed = 0; a.velocity = P2(); a.spin = 0; a.rest = a.dice.roll(5, 10); if a.struck > 1 { a.angry = a.struck > 4 ? 3 : 2; a.honk = a.dice.roll(0.5, 1.3) }; a.struck = 0 }
    }

    /// How far two may be put apart at once: as deep as they can have come since the last picture, and a little. What is deeper was left by a crash, the metal of one in the other: that eases.
    private static func apart(_ deep: Float, _ a: Solid, _ b: Solid, _ dt: Float) -> Float { min(deep, (simd_length(P2(a.velocity.x - b.velocity.x, a.velocity.y - b.velocity.y)) + abs(a.spin - b.spin) * 2 + 1) * dt / 2) }

    /// Cars pushed into cars. Only blows can start this: driving never ends in a touch.
    private func crash(_ dt: Float) {
        guard autos.contains(where: { $0.state != .driving }) else { return }
        for i in autos.indices { for j in (i + 1)..<max(i + 1, autos.count) {            // things at rest that were pushed into each other ease apart
            let a = autos[i], b = autos[j]
            guard a.state != .driving || b.state != .driving, a.state != .sliding, b.state != .sliding, a.state != .folding, b.state != .folding, simd_distance_squared(a.at, b.at) < 150, let t = Solid.touch(solid(a), solid(b)), t.depth > 0.002 else { continue }
            let one = a.state != .driving && b.state != .driving ? Float(0.5) : 1, push = t.normal * t.depth * min(1, dt * 5) * one
            if a.state != .driving { a.at += push; a.front += push; a.settled = false }
            if b.state != .driving { b.at -= push; b.front -= push; b.settled = false }
        } }
        for _ in 0..<4 {
            for i in autos.indices { for j in (i + 1)..<max(i + 1, autos.count) {
                let a = autos[i], b = autos[j]
                guard a.state == .sliding || b.state == .sliding, a.state != .folding, b.state != .folding, simd_distance_squared(a.at, b.at) < 150 else { continue }
                var x = solid(a), y = solid(b)
                guard let t = Solid.touch(x, y) else { continue }
                if let metal, metal(a.id), metal(b.id), -simd_dot(P2(x.velocity.x - y.velocity.x, x.velocity.y - y.velocity.y), t.normal) > Smash.from { continue }      // that is for the metal
                let share = y.mass / (x.mass + y.mass), out = t.normal * Self.apart(t.depth * 1.02, x, y, dt)
                x.at += P3(out * share, 0); y.at -= P3(out * (1 - share), 0)
                let blow = simd_length(Self.blow(&x, &y, t))
                for (c, s) in [(a, x), (b, y)] {
                    c.at = P2(s.at.x, s.at.y) - c.ahead * (c.cut.y - c.cut.x) / 2; c.front = c.at + c.ahead * c.make.front; c.settled = false
                    if blow / c.make.mass > 0.15 || c.state == .sliding { knock(c, P2(s.velocity.x, s.velocity.y), -s.spin); c.knock = max(c.knock, blow / c.make.mass) }
                }
            } }
            if let c = car { for a in autos where a.state == .sliding && simd_distance_squared(a.at, P2(c.at.x, c.at.y)) < 150 {
                guard let t = Solid.touch(solid(a), c) else { continue }                            // the push between them is Car.hit's, fair to both; here we only get out of it: a push from here as well moved this one along for nothing
                a.at += t.normal * Self.apart(t.depth * 0.5, solid(a), c, dt); a.front = a.at + a.ahead * a.make.front
            } }
        }
    }

    private func rest(_ a: Auto, _ dt: Float) {
        a.speed = 0; a.pull = 0
        if a.wrecked { a.state = .dead; a.rest = .infinity; return }
        a.rest -= dt
        guard a.rest <= 0 else { return }
        a.rest = 1.5
        // Which lane now? The one it was on, or whatever is under it.
        var best: Float = 1e9, pick = -1, at: Float = 0, off: Float = 0
        for w in roads.ways where w.traffic && (w.turn == .lane || a.path.first == w.id) {
            let q = roads.spot[w.first + w.count / 2]
            if simd_distance(P2(q.x, q.y), a.front) > w.length / 2 + 10 { continue }
            let (s, d) = roads.near(w.id, a.front)
            if d > 8 || w.turn == .lane && s > w.length - 1 { continue }
            let q1 = roads.place(w.id, s), wrong = abs(turnOf(q1.w - a.heading)), c = d + wrong * 5 + (a.path.contains(w.id) ? 0 : 2)
            if c < best { best = c; pick = w.id; at = s; off = side(dirOf(q1.w), a.front - P2(q1.x, q1.y)) }
        }
        guard pick >= 0, a.tries < 14 else { a.state = .dead; a.rest = 25; return }
        let w = roads.ways[pick], q = roads.place(pick, at), wrong = turnOf(q.w - a.heading)
        a.tries += 1
        a.path.removeAll(keepingCapacity: true); a.path.append(pick); a.s = at; a.holds.removeAll(keepingCapacity: true)
        plan(a)
        if abs(wrong) > 0.75 { a.state = .shuffling; a.went = 0; a.rest = 24; a.gear = wrong * side(a.ahead, P2(q.x, q.y) - a.at) > 0 ? 1 : -1; return }
        if w.turn != .lane {
            for o in autos where o !== a { for h in o.holds { for c in w.cross where c.other == h.way && !passed(o, h, c.b1) { return } } }
            a.holds.append(Auto.Hold(way: pick, start: a.odo - at))
        }
        // Back to the lane in a long easy line, if that is free.
        a.shift = Auto.Shift(from: a.odo - 1, inn: 0, to: a.odo, out: max(7, abs(off) * 5), size: off - a.habit)
        var x: Float = a.make.nose + 0.4, ok = true
        while x < 9, ok {
            let (p, h) = track(a, x), u = dirOf(h)
            if ground.clear(p).distance < min(ground.reach, a.make.width / 2) { ok = false }
            for b in boxes where b.tag != a.id && b.tag != Self.playerSoon && Solid.meet(p, u, P2(a.make.width / 2 + 0.15, 0.6), b.at, b.u, b.h) { ok = false }
            x += 1
        }
        // Wait for a gap.
        for o in autos where o !== a && o.state == .driving && o.speed > 1 {
            let d = a.at - o.at, f = simd_dot(d, o.ahead)
            if f > 0, f < o.speed * o.speed / 4 + 10, abs(side(o.ahead, d)) < 5 { ok = false }
        }
        if ok { a.state = .driving; a.halted = -1; a.asked = 0; a.block = 0; a.pull = 0; a.served = a.stop; a.stop = -1 }
        else { a.shift = Auto.Shift(); a.holds.removeAll(keepingCapacity: true); if a.tries % 4 == 3 { a.state = .shuffling; a.went = 0; a.gear = -1; a.rest = 6 } }
    }

    /// Back and forth until it points along its lane again.
    private func shuffle(_ a: Auto, _ dt: Float) {
        let q = roads.place(a.path[0], roads.near(a.path[0], a.front).s), wrong = turnOf(q.w - a.heading), m = a.make
        a.rest -= dt
        if abs(wrong) < 0.4 && a.tries % 4 != 3 || a.rest < 0 { a.speed = 0; a.state = .hurt; a.rest = 0.6; a.tries += 1; return }
        let want: Float = (wrong > 0 ? 1 : -1) * a.gear * (abs(wrong) < 0.4 ? 0 : 0.6)
        a.steer += simd_clamp(want - a.steer, -1.1 * dt, 1.1 * dt)
        let v = a.speed + simd_clamp(a.gear * 1.3 - a.speed, -1.2 * dt, 1.2 * dt)
        let front = a.front + dirOf(a.heading + a.steer) * v * dt, turned = a.heading + v * sin(a.steer) / m.base * dt, mid = front - dirOf(turned) * m.front, u = dirOf(turned)
        let probe = mid + u * a.gear * 0.7
        var ok = a.went < 6
        for k in 0..<2 where ok { if ground.clear(probe + u * a.gear * (m.length / 2 - 0.4) + leftOf(u) * (k == 0 ? 1 : -1) * (m.width / 2 - 0.3)).distance < min(ground.reach, 0.35) { ok = false } }
        for b in boxes where ok && b.tag != a.id && b.tag != Self.playerSoon && simd_distance_squared(b.at, probe) < 160 {
            // Room all round, or, for one that already touches, at least no deeper in.
            if let t = Solid.touch(probe, u, a.half + 0.1, b.at, b.u, b.h), t.depth > (Solid.touch(a.at, a.ahead, a.half + 0.1, b.at, b.u, b.h)?.depth ?? 0) + 0.002 { ok = false }
        }
        for w in walkers where ok { for t in [Float(0), 0.45, 0.9] where Solid.meet(probe, u, a.half + 0.4, P2(w.at.x, w.at.y) + dirOf(w.heading) * w.speed * t, P2(1, 0), P2(0.3, 0.3)) { ok = false } }
        // The end that swings out: nobody may stand there either.
        for w in walkers where ok { if let t = Solid.touch(mid, u, a.half + 0.2, P2(w.at.x, w.at.y), P2(1, 0), P2(0.3, 0.3)), t.depth > (Solid.touch(a.at, a.ahead, a.half + 0.2, P2(w.at.x, w.at.y), P2(1, 0), P2(0.3, 0.3))?.depth ?? 0) { ok = false } }
        guard ok else { a.speed = 0; a.gear = -a.gear; a.went = 0; return }
        a.speed = v; a.went += abs(v) * dt; a.front = front; a.heading = turnOf(turned); a.at = mid; a.settled = false
    }

    // MARK: looks

    private func show(_ a: Auto, _ dt: Float) {
        let m = a.make
        a.wheel += a.speed / m.wheel * dt
        if abs(a.wheel) > 628 { a.wheel -= 200 * .pi * (a.wheel > 0 ? 1 : -1) }
        a.held = abs(a.speed) < 0.1 ? a.held + dt : 0
        if a.toot > 0 { a.toot -= dt }
        // Hit, and now it stands: first the fright, then the horn, twice or three times.
        if a.angry > 0, a.state == .hurt || a.state == .dead || a.state == .shuffling, !a.lies { a.honk -= dt; if a.honk < 0 { a.toot = a.dice.roll(0.5, 1.1); a.honk = a.dice.roll(3.1, 4.6); a.angry -= 1 } }
        else if a.state == .driving { a.angry = 0 }
        a.horn = a.toot > 0
        a.blink += dt * 1.45; if a.blink > 1 { a.blink -= 1 }
        var l: Lamps = [.head]
        if m.length > 6 && a.kind == .bus || a.kind == .taxi { l.insert(.sign) }
        let on = a.blink < 0.55
        switch a.state {
        case .driving:
            if a.pull < -0.7 && a.speed > 0.2 || a.speed < 0.1 { l.insert(.brake) }
            if on {
                let w = roads.ways[a.path[0]], t = w.turn != .lane ? w.turn : w.length - a.s < 38 && a.path.count > 1 ? roads.ways[a.path[1]].turn : .straight
                if t == .left || t == .back { l.insert(.left) } else if t == .right { l.insert(.right) }
                else if a.stop >= 0 { l.insert(.right) }
                else if a.shift.size != 0, abs(a.shift.size) > 0.4 { l.insert((a.odo < a.shift.to) == (a.shift.size > 0) ? .left : .right) }
            }
        case .shuffling:
            if a.gear < 0 { l.insert(.reverse) }
            if on { l.insert(.left); l.insert(.right) }
        default:
            l.insert(.brake)
            if on, a.state != .sliding { l.insert(.left); l.insert(.right) }
        }
        a.lamps = l
        if a.lies { a.body.columns.3.x = a.at.x; a.body.columns.3.y = a.at.y }
        if a.state == .folding || a.lies { return }
        // The body on its springs: nose down on the brakes, out in the bends.
        let push = a.state == .driving ? a.pull : a.state == .sliding ? -3 * simd_clamp(a.speed, -1, 1) : 0, out = a.speed * a.speed * sin(a.steer) / m.base
        let to = P2(simd_clamp(push * 0.0065, -0.05, 0.03), simd_clamp(out * 0.011, -0.07, 0.07)) * (m.length > 6 ? 0.7 : 1), k: Float = m.length > 6 ? 45 : 80
        a.leaning += ((to - a.lean) * k - a.leaning * k.squareRoot() * 0.7) * dt
        a.lean += a.leaning * dt
        let still = a.settled && simd_length_squared(a.leaning) < 1e-7
        if still { return }
        if !a.settled { level(a, dt, false) }
        // Pitch about x and roll about y, near the ground.
        let x = simd_quatf(angle: -a.lean.x, axis: P3(1, 0, 0)), y = simd_quatf(angle: -a.lean.y, axis: P3(0, 1, 0))
        var t = float4x4(x * y)
        let c = P3(0, 0, 0.3), r = (x * y).act(c)
        t.columns.3 = SIMD4(c - r, 1)
        a.body = a.matrix * t
        if abs(a.over.real) < 0.99999 { a.body = a.body * float4x4(a.over); a.over = simd_slerp(a.over, simd_quatf(ix: 0, iy: 0, iz: 0, r: 1), min(1, dt * 7)); a.settled = false }
    }
    /// Its wheels on the ground, the way it points.
    private func level(_ a: Auto, _ dt: Float, _ now: Bool) {
        let m = a.make, u = a.ahead, n = leftOf(u)
        let hf = ground.height(a.at + u * m.front), hb = ground.height(a.at + u * (m.front - m.base)), hl = ground.height(a.at + n * (m.width / 2 - 0.15)), hr = ground.height(a.at - n * (m.width / 2 - 0.15))
        let rise = (hf - hb) / m.base, tilt = simd_clamp((hl - hr) / (m.width - 0.3), -0.2, 0.2)
        var z = hb + rise * (m.base - m.front)
        if a.state != .driving { z = max(z, (hl + hr) / 2) }
        if !now { a.z = a.z == 0 && a.odo == 0 ? z : a.z + (z - a.z) * min(1, dt * 18) }                                 // a kerb is climbed, not jumped
        let f = simd_normalize(P3(u, rise)), s = simd_normalize(P3(n, tilt)), up = simd_normalize(simd_cross(f, s)), across = simd_cross(up, f)
        a.matrix = float4x4(SIMD4(across, 0), SIMD4(-f, 0), SIMD4(up, 0), SIMD4(P3(a.at, a.z), 1))                       // nose toward -Y, so +X is the car's left
        a.settled = a.speed == 0 && a.state != .sliding && abs(z - a.z) < 0.001
    }

    // MARK: coming and going

    private func hidden(_ p: P2, _ u: P2) -> Bool { !seen(p) && !seen(p + u * 5) && !seen(p - u * 5) }

    private func enter(from least: Float, unseenOnly: Bool) {
        var pick: (way: Int, s: Float)?, best: Float = -1
        let here = P2(eye.x, eye.y)
        for _ in 0..<4 {
            let c = posts[dice.pick(posts.count)], q = roads.place(c.way, c.s), p = P2(q.x, q.y), d = simd_distance(p, here)
            guard d > least, d < 160, hidden(p, dirOf(q.w)) else { continue }
            guard !autos.contains(where: { simd_distance_squared($0.at, p) < 24 * 24 }) else { continue }
            if let c = car, simd_distance_squared(P2(c.at.x, c.at.y), p) < 40 * 40, least > 50 { continue }
            var k = dice.roll() + simd_dot(p - here, look) / d * 0.35 - simd_dot(dirOf(q.w), p - here) / d * 0.45                // rather ahead, rather coming our way
            if roads.ways[c.way].road == "cannery" || roads.ways[c.way].road == "hill" { k -= 0.4 }
            if k > best { best = k; pick = c }
        }
        guard let c = pick else { return }
        var kind = Kind.sedan, sum: Float = 0
        let line = roads.ways[c.way], bus = ["harbour": -1, "ferry": 1, "park": 1, "exchange": -1][line.road] == line.way && (line.beside < 0 || line.index == 1)
        for k in Kind.allCases {
            var w = Self.makes[k]!.weight
            if k == .bus { w = bus && !autos.contains { $0.kind == .bus } && c.s > 14 ? 14 : 0 }
            if k == .police, autos.contains(where: { $0.kind == .police }) { w = 0 }
            if k == .lorry, line.length < 40 || c.s < 10 || autos.contains(where: { $0.kind == .lorry }) { w = 0 }
            sum += w
            if dice.roll() * sum < w { kind = k }
        }
        if kind == .bus, line.road == "park" || line.road == "ferry" || line.road == "exchange" {                       // only on the part of its line it really drives
            let x = roads.place(c.way, c.s)
            if line.road == "park", x.x < -170 || x.x > 130 { kind = .sedan }
            if line.road == "ferry", x.y > 145 { kind = .sedan }
            if line.road == "exchange", x.y > 145 { kind = .sedan }
        }
        if kind == .bus, line.road == "harbour" { let x = roads.place(c.way, c.s); if x.x < -170 || x.y > 5 || x.x > 135 { kind = .sedan } }
        number += 1
        let m = Self.makes[kind]!, all = m.paints.reduce(0) { $0 + $1.1 }
        var r = dice.roll() * all, paint = m.paints[0].0
        for (p, w) in m.paints { r -= w; if r <= 0 { paint = p; break } }
        let a = Auto(id: number, kind: kind, paint: paint, seed: UInt64(number) &* 7919 &+ 13)
        a.path = [c.way]; a.s = c.s
        plan(a)
        let (p, h) = track(a, 0)
        a.front = p; a.heading = turnOf(h); a.at = p - dirOf(h) * m.front; a.way = c.way; a.along = c.s
        let left = max(0, line.length - c.s - m.nose - 1)
        a.speed = min(roads.cap(c.way, c.s) * a.hurry, (2 * 1.3 * left).squareRoot())
        for o in autos where o.path.first == c.way && o.s > c.s { a.speed = min(a.speed, (o.speed * o.speed + 2 * 1.5 * max(0, o.s - c.s - 12)).squareRoot()) }
        autos.append(a)
        show(a, 0.001)
    }

    /// Seconds a car may stand before it is taken away, out of sight only; and how many have been.
    var patience: Float = 60
    private(set) var cleared = 0

    private func leave() {
        let here = P2(eye.x, eye.y)
        autos.removeAll { a in
            let d = simd_distance(a.at, here)
            let near: Float = a.held > patience * 1.5 ? 25 : 60                                   // one that stands for good may go from closer by, but never while anybody looks
            let least = min(near, 30), end = a.ahead * a.make.length / 2
            if d < near || seen(a.at, near: least) || seen(a.at + end, near: least) || seen(a.at - end, near: least) { return false }
            if d > 190 { return true }
            guard a.held > patience || a.state == .dead && patience < .infinity else { return false }
            cleared += 1
            return true
        }
        walkers.removeAll { w in simd_distance(P2(w.at.x, w.at.y), here) > 120 && !seen(P2(w.at.x, w.at.y)) && !seen(P2(w.at.x + 1.5, w.at.y)) && !seen(P2(w.at.x - 1.5, w.at.y)) }
    }

    // MARK: people

    private var trips: [Int: [Float]] = [:]                                     // by walker: metres from each corner to where they are going
    /// The nearest place on a pavement.
    func pavement(near p: SIMD2<Float>) -> (link: Int, s: Float, d: Float)? {
        var best: (link: Int, s: Float, d: Float)?
        for l in paths.links where l.kind == .pavement && l.length > 2 {
            let q = paths.spot[l.first + l.count / 2]; guard simd_distance(P2(q.x, q.y), p) < l.length / 2 + 12 + (best?.d ?? 60) else { continue }
            let n = nearest(l.id, p); if n.d < best?.d ?? .infinity { best = (l.id, n.s, n.d) }
        }
        return best
    }
    /// Somebody gets somewhere to go, by the shortest way over the crossings. False: there is no way.
    @discardableResult func send(_ id: Int, to link: Int, _ s: Float) -> Bool {
        guard let i = walkers.firstIndex(where: { $0.id == id }) else { return false }
        var far = [Float](repeating: .infinity, count: paths.corners.count), open: [(Float, Int)] = []
        let l = paths.links[link]
        far[l.a] = s; far[l.b] = min(far[l.b], l.length - s); open = [(far[l.a], l.a), (far[l.b], l.b)]
        while let k = open.indices.min(by: { open[$0].0 < open[$1].0 }) {
            let (d, c) = open.remove(at: k); guard d <= far[c] else { continue }
            for n in paths.corners[c].links { let m = paths.links[n], o = m.a == c ? m.b : m.a, e = d + m.length + (m.kind == .zebra ? 14 : 0); if e < far[o] - 0.01 { far[o] = e; open.append((e, o)) } }
        }
        let here = paths.links[walkers[i].link]
        guard walkers[i].link == link || min(far[here.a], far[here.b]) < .infinity else { return false }
        trips[id] = far; walkers[i].goal = (link, s); walkers[i].there = false; walkers[i].rest = 0; walkers[i].stop = -1
        if here.kind == .pavement {
            let w = walkers[i], a = w.s + far[here.a], b = here.length - w.s + far[here.b]
            walkers[i].way = w.link == link ? (s >= w.s ? 1 : -1) : b < a ? 1 : -1
        }
        walkers[i].next = onward(walkers[i])
        return true
    }
    func room(_ w: Walker) -> Float { ground.clear(P2(w.at.x, w.at.y)).distance }
    /// For tests and films: somebody is on this pavement now, on their way in that direction.
    func stage(_ i: Int, link: Int, s: Float, way: Float) {
        let q = paths.place(link, s); var w = walkers[i]
        (w.link, w.s, w.way, w.side, w.goal, w.there, w.going, w.crossing, w.state) = (link, s, way, 0, nil, false, false, false, .walking)
        w.at = SIMD3(q.x, q.y, ground.height(P2(q.x, q.y))); w.heading = q.z + (way > 0 ? 0 : .pi); w.next = onward(w); walkers[i] = w
    }
    func stay(_ id: Int) { if let i = walkers.firstIndex(where: { $0.id == id }) { walkers[i].goal = nil; walkers[i].there = true; trips[id] = nil } }
    func order(_ i: Int, _ o: Walker.Order) { walkers[i].order = o }

    /// Would somebody take these two for the same person, or for twins? The same face; the same kind of hat with a coat of the same cut or colour; the same coat altogether.
    static func alike(_ a: Int, _ b: Int) -> Bool {
        let hats = [0, 1, 2, 3, 1, 4, 5, 3, 6, 7], cuts = [0, 1, 2, 0, 1, 2, 3, 1, 0, 3], p = a % 10, q = b % 10          // caps p02 p05, wool hats p04 p08; coats wool, blouson, parka, hoodie
        func colour(_ n: Int) -> Int { (n % 10 + n / 10 % 4 * 3) % 10 }                                                       // whose colour it is: Engine/Jules lends it
        let cut = cuts[p] == cuts[q], same = colour(a) == colour(b)
        return p == q || hats[p] == hats[q] && (cut || same) || cut && same
    }
    /// How much somebody of this number, standing here, would look like others about: the nearer the double, the worse, and the same face worst.
    private func double(_ n: Int, at p: P2, but id: Int, _ other: Int = -1) -> Float {
        walkers.reduce(0) { let d = simd_distance(P2($1.at.x, $1.at.y), p); return $1.id == id || $1.id == other || d > 70 || !Self.alike($1.id, n) ? $0 : $0 + (75 - d) * ($1.id % 10 == n % 10 ? 3 : 1) }
    }
    /// They wander, so doubles meet. Whoever cannot be seen becomes somebody else before that: a look nobody has, or the look of another who cannot be seen, who takes theirs. Gives the numbers that are new to their owners.
    /// Where the player looks from now: for whoever asks before the next step.
    func watch(_ e: SIMD3<Float>, _ l: SIMD2<Float>) { eye = e; let n = simd_length(l); if n > 0.05 { look = l / n } else { wide = -1 } }
    @discardableResult func unlike(keep: Set<Int> = [], all: Bool = false) -> [Int] {
        let free = walkers.indices.filter { i in
            let w = walkers[i], p = P2(w.at.x, w.at.y)
            return !keep.contains(w.id) && w.order.mate < 0 && !w.startled && (all || simd_distance(p, P2(eye.x, eye.y)) > 80 || !seen(p) && !seen(p + P2(1, 1)) && !seen(p - P2(1, 1)))          // eighty metres off nobody can tell
        }
        func rename(_ i: Int, _ n: Int) { trips[walkers[i].id] = nil; walkers[i].id = n; walkers[i].goal = nil; walkers[i].there = false; walkers[i].order = Walker.Order() }
        for i in free {
            let w = walkers[i], p = P2(w.at.x, w.at.y), now = double(w.id, at: p, but: w.id); guard now > 0 else { continue }
            var best = now * 0.7, pick = -1, with = -1
            for n in number + 1...number + 40 where !walkers.contains(where: { $0.id % 40 == n % 40 }) { let k = double(n, at: p, but: w.id); if k < best { best = k; pick = n; if k == 0 { break } } }
            if best > 0 { for j in free where j != i {
                let v = walkers[j], q = P2(v.at.x, v.at.y), k = double(v.id, at: p, but: w.id, v.id) + double(w.id, at: q, but: v.id, w.id) - double(v.id, at: q, but: v.id)
                if k < best { best = k; with = j }
            } }
            if with >= 0 { let a = w.id, b = walkers[with].id; rename(i, b); rename(with, a); trips[a] = nil; trips[b] = nil; return [a, b] }
            if pick >= 0 { number = pick; rename(i, pick); return [pick] }
        }
        return []
    }

    private func stroll(from least: Float, anywhere: Bool = false) {
        let here = P2(eye.x, eye.y)
        var link = 0, s: Float = 0, stop = -1, close = Float.infinity
        for _ in 0..<max(1, tries) {
            let r = dice.roll() * strollSum
            var lo = 0, hi = strolls.count - 1
            while lo < hi { let m = (lo + hi) / 2; if strolls[m].many < r { lo = m + 1 } else { hi = m } }
            let q = paths.place(strolls[lo].link, strolls[lo].s), d = simd_distance(P2(q.x, q.y), here), k = d < least ? 1e6 - d : d
            if k < close { close = k; link = strolls[lo].link; s = strolls[lo].s }
        }
        for (i, x) in stops.enumerated() where x.link >= 0 && simd_distance(x.at, here) < 110 && walkers.reduce(0, { $0 + ($1.stop == i ? 1 : 0) }) < 2 && dice.roll() < (minded ? 0.25 : 0.05) { link = x.link; s = x.linkS + dice.roll(-2.5, 2.5); stop = i }
        let q = paths.place(link, s), p = P2(q.x, q.y), d = simd_distance(p, here)
        guard d > least, d < 105, anywhere || !seen(p) && !seen(p + P2(1.5, 1.5)) && !seen(p + P2(-1.5, 1.5)) && !seen(p + P2(1.5, -1.5)) && !seen(p - P2(1.5, 1.5)) else { return }
        guard !walkers.contains(where: { simd_distance_squared(P2($0.at.x, $0.at.y), p) < 25 && stop < 0 || simd_distance_squared(P2($0.at.x, $0.at.y), p) < 0.9 }) else { return }
        number += 1
        if minded {                                                              // ten faces in four coats, dealt by the number: nobody twice, and nobody's double close by
            var k = 0
            while k < 40, walkers.contains(where: { $0.id % 40 == number % 40 || k < 30 && simd_distance_squared(P2($0.at.x, $0.at.y), p) < 2500 && (k < 20 ? Self.alike($0.id, number) : $0.id % 10 == number % 10) }) { number += 1; k += 1 }
            if k == 40 { return }
        }
        var w = Walker(id: number, figure: dice.pick(1000))
        w.link = link; w.s = s; w.way = dice.roll() < 0.5 ? 1 : -1; w.pace = dice.roll(1.15, 1.65); w.side = dice.roll(-0.5, 0.5); w.stop = stop
        w.heading = q.z + (w.way > 0 ? 0 : .pi)
        w.off = w.side
        w.at = P3(p + leftOf(dirOf(q.z)) * w.off, 0)
        guard !boxes.contains(where: { $0.tag != Self.playerSoon && Solid.meet($0.at, $0.u, $0.h + 0.3, P2(w.at.x, w.at.y), P2(1, 0), P2(0.3, 0.3)) }) else { return }      // not into a car that a crash left on the pavement
        w.at.z = ground.height(P2(w.at.x, w.at.y))
        if stop >= 0 { w.state = .bus; w.rest = dice.roll(50, 160); w.side = -paths.links[link].wall * dice.roll(0.1, 0.6); w.face = atan2(stops[stop].facing.y, stops[stop].facing.x) + dice.roll(-0.6, 0.6) }
        w.next = onward(w)
        walkers.append(w)
    }

    /// Where to at the next corner: mostly on, sometimes over the road. Never straight back, unless there is nothing else.
    private func onward(_ w: Walker) -> Int {
        let l = paths.links[w.link], c = w.way > 0 ? l.b : l.a
        var sum: Float = 0, pick = -1
        if let g = w.goal, let far = trips[w.id] {                               // they know the way
            var best = Float.infinity
            for n in paths.corners[c].links where n != w.link {
                let k = paths.links[n]; if k.kind == .zebra, l.kind == .zebra { continue }
                let e = n == g.link ? (k.a == c ? g.s : k.length - g.s) : k.length + far[k.a == c ? k.b : k.a] + (k.kind == .zebra ? 14 : 0)
                if e < best { best = e; pick = n }
            }
            return pick
        }
        for n in paths.corners[c].links where n != w.link {
            let k = paths.links[n]
            if k.kind == .zebra, l.kind == .zebra { continue }
            let q: Float = k.kind == .zebra ? 0.55 : 1
            sum += q
            if dice.roll() * sum < q { pick = n }
        }
        return pick
    }

    /// May somebody step off the kerb here?
    private func safe(_ w: Walker, _ l: Pavements.Link) -> Bool {
        let half = l.length / 2, mid = paths.place(l.id, half), at = P2(mid.x, mid.y), over = dirOf(mid.z)
        if let c = car {                                                         // the player keeps to no rules
            let v = P2(c.velocity.x, c.velocity.y), d = at - P2(c.at.x, c.at.y), fast = simd_length(v)
            if fast > 1 {
                let u = v / fast, f = simd_dot(d, u)
                if f > -4, f < fast * 5 + 8, abs(side(u, d)) < half + 2 { return false }
            }
            if Solid.meet(at, over, P2(1.7, half - 0.8), P2(c.at.x, c.at.y), P2(sin(c.yaw), cos(c.yaw)), P2(c.half.x, c.half.y)) { return false }
        }
        guard l.kind == .zebra else { return true }
        let z = roads.zebras[l.zebra]
        for b in boxes where b.tag >= 0 && Solid.meet(at, over, P2(1.6, z.half), b.at, b.u, b.h) { return false }
        if z.rule == .signal { return signals.walk(node: z.node, time: time) > (z.half * 2 + 1.5) / w.pace + 0.5 }
        for a in autos where a.state == .driving {                               // everyone who is coming must be able to stop
            var d = -a.s
            for t in a.path.prefix(4) {
                let y = roads.ways[t]
                if y.turn != .lane { for o in y.over where o.zebra == l.zebra {
                    let r = d + o.a - a.make.nose
                    if d + o.b - a.make.nose + a.make.length > 0, r < 60, a.speed > 0.3 || r < 0.4, a.speed * a.speed / (2 * max(r - 1, 0.05)) > 2.2 { return false }
                } }
                d += y.length
            }
        }
        for a in autos where a.state == .sliding && simd_distance_squared(a.at, at) < 400 { return false }
        return true
    }

    private func walk(_ dt: Float) {
        var i = 0
        if !trips.isEmpty, beat % 400 == 0 { let alive = Set(walkers.map(\.id)); trips = trips.filter { alive.contains($0.key) } }
        while i < walkers.count {
            var w = walkers[i]
            if feet(&w, i, dt) { walkers[i] = w; i += 1 } else { spared += 1; walkers.remove(at: i) }
        }
    }

    private func feet(_ w: inout Walker, _ me: Int, _ dt: Float) -> Bool {
        var l = paths.links[w.link], p = P2(w.at.x, w.at.y)
        let kerb: Float = l.kind == .mouth ? 0.35 : 1.15
        if let p = paceOf?(w.id) { w.pace = p }          // some people are slower than others
        var want = w.order.pace ?? w.pace, leader: Walker?
        if w.order.mate >= 0, let m = walkers.first(where: { $0.id == w.order.mate }) {          // at somebody's side: the same way, at the same time
            leader = m
            if w.link == m.link { w.way = m.way; w.next = m.next; if l.kind != .pavement { w.going = m.going || w.going }; want = simd_clamp(m.speed + ((m.s - w.s) * w.way - (m.tucked ? 0.85 : 0)) * 1.6, 0, 1.9) } else { w.next = m.link; want = w.pace * 1.15 }
            if m.speed < 0.15, simd_distance(P2(m.at.x, m.at.y), p) < 0.75 { want = 0; w.face = m.heading }
        }
        if w.order.back, l.kind == .pavement { w.way = -w.way; w.goal = nil; w.there = false; w.next = onward(w) }
        if let g = w.goal, g.link == w.link, l.kind == .pavement, !w.there {
            if (g.s - w.s) * w.way < -0.3 { w.way = -w.way; w.next = onward(w) }
            if abs(g.s - w.s) < 0.25 { w.there = true; w.goal = nil }
        }
        if minded {                                                              // somebody else decides
            if l.kind == .pavement, w.order.stand && !w.crossing || w.there {
                want = 0; w.state = .standing; if let f = w.order.face { w.face = f }
            } else if w.state == .bus {
                w.rest -= dt; want = 0; if let f = w.order.face { w.face = f }; if w.rest <= 0 { w.state = .walking; w.stop = -1; want = w.pace }
            }
        } else if w.rest > 0 {
            w.rest -= dt; want = 0
            if w.rest <= 0, w.state != .kerb { w.state = .walking; w.stop = -1; w.side = dice.roll(-0.5, 0.5) }
        } else if l.kind == .pavement, dice.roll() < dt * 0.006 { w.rest = dice.roll(6, 25); w.state = .standing; w.face = w.heading + dice.roll(-1.2, 1.2) }

        if l.kind != .pavement {
            let done = w.way > 0 ? w.s : l.length - w.s
            if !w.going, l.kind == .zebra, done > kerb + 0.3, done < l.length - kerb, roads.road.holds(p) {        // pushed or frightened into the road: on over, or back if that is nearer
                w.going = true
                if done < 2.6 { w.way = -w.way; w.next = onward(w) }
            }
            if !w.going, done > kerb - 0.35 || l.kind == .mouth {
                want = 0; w.state = .kerb; w.waited += dt
                w.face = paths.place(w.link, w.s).z + (w.way > 0 ? 0 : .pi)
                if w.waited > 0.6 + Float(w.id % 7) * 0.12, w.fright <= 0, safe(w, l) { w.going = true; w.state = .walking; w.waited = 0 }
                else if w.waited > 75 { w.way = -w.way; w.going = false; w.state = .walking; w.waited = 0; w.next = onward(w) }       // thinks better of it
            }
            w.crossing = w.going && (l.kind == .mouth ? roads.road.holds(p) : done > kerb && done < l.length - kerb)
            if w.going, done < l.length - kerb + 0.2 {
                if l.zebra >= 0 { busy[l.zebra] = time + 0.25 }
                want = w.pace * 1.12
            }
        } else { w.crossing = roads.road.holds(p); w.going = false }      // jumped off the kerb: back at once
        if want > 0 { w.state = .walking }

        // Along the way, back to our own side of it, and clear of others.
        let q = paths.place(w.link, w.s), f = dirOf(q.z) * w.way, n = leftOf(dirOf(q.z))
        var v = f * want
        let lat = side(dirOf(q.z), p - P2(q.x, q.y)), lane0 = leader.map { $0.off + (l.kind == .pavement && $0.tucked ? 0 : w.order.beside) * $0.way } ?? w.side + w.order.aside * w.way
        // The player on the same pavement: past them with room between, on the side that has more of it, chosen early and kept to.
        var lane = lane0, wide: Float = 0
        if w.passedOn != w.link { w.passedOn = w.link; w.passing = 0 }           // left and right are the path's own: chosen anew on each
        if minded, let o = person {
            let d = o - p, a = simd_dot(d, f), y = side(dirOf(q.z), o - P2(q.x, q.y))
            if want > 0, a > -0.9, a < 8, abs(y) < 3 {
                let path = l.kind == .pavement, up: Float = !path || l.wall > 0 ? 1.6 : 1.25, down: Float = path && l.wall > 0 ? -1.25 : -1.6, pair = walkers.contains { $0.order.mate == w.id }
                if w.passing == 0 { w.passing = abs(lat - y) > 0.45 && (lat > y ? up - y : y - down) > 1.0 ? (lat > y ? 1 : -1) : up - y >= y - down ? 1 : -1 }
                // whoever walks at our right may be the one who comes nearest
                let inner: Float = pair && -w.way * w.passing < 0 ? 0.58 : 0, room = w.passing > 0 ? up - y : y - down
                w.tucked = pair && room < 1.15 + 0.58
                let give = min(room, 1.3 + (w.tucked ? 0 : inner))
                if w.passing > 0 ? lane < y + give : lane > y - give { lane = y + w.passing * give; wide = 0.6 }
            } else { w.passing = 0; w.tucked = false }
        }
        let goal = l.kind != .pavement ? simd_clamp(lane, wide > 0 ? -1.5 : -0.8, wide > 0 ? 1.5 : 0.8) : leader == nil && wide == 0 && (w.s < 5 || w.s > l.length - 5) ? lane * 0.2 : lane       // close round the corners
        let tight = l.kind == .pavement ? ground.clear(p) : (2, P2())
        if !(minded && want == 0 && tight.0 < 0.45) { v += n * (l.kind == .pavement && w.crossing ? simd_clamp((goal - lat) * 3, -1.9, 1.9) : simd_clamp((goal - lat) * (wide > 0 ? 2 : 1.2), -0.6 - wide * 0.4, 0.6 + wide * 0.4)) }
        for (j, o) in walkers.enumerated() where j != me && o.id != w.order.mate && o.order.mate != w.id {
            let d = p - P2(o.at.x, o.at.y), r = simd_length_squared(d)
            let broad = max(o.order.broad, w.order.broad), reach = 1.48 + broad
            if r < reach * reach, r > 1e-6 {
                let x = r.squareRoot(), k = (reach - x) / reach, u = d / x
                if want > 0, simd_dot(u, f) < -0.6 { v += n * (side(f, u) * w.way >= 0 ? 1 : -1) * k * 1.4; if o.speed > 0.4, simd_dot(dirOf(o.heading), f) > 0 { v -= f * k * 0.8 } }       // step round, or slow down behind
                v += u * max(0, 0.75 + broad * 0.6 - x) * (broad > 0 ? 4 : 2.5)
            }
        }
        var room = P2()                                                          // away from the player, whatever else is in the way
        if let o = person {
            let d = p - o, x = simd_length(d), r: Float = minded ? (want > 0 ? 1.3 : max(0.72, w.order.shy)) : 1.3          // shy: walked into, they step back that far
            if x < r, x > 1e-3 {
                room = d / x * (r - x) * (minded ? (want > 0 ? 7 : 4.5) : 3)
                if minded, want > 0, simd_dot(d, f) < -0.2 { room -= f * want * min(0.75, (r - x) * 2.5) }
                v += room
            }
        }
        if l.kind == .pavement { let room: Float = minded && want == 0 ? 0.25 : 0.42; if tight.0 < room { v += tight.1 * (room - tight.0) * 6 } }
        if minded, l.kind == .pavement, want > 0 {                               // a post or a bin in the way: round it, on the side with more room, and not back and forth
            w.skirt -= dt
            if w.skirt <= 0, ground.clear(p + f * 0.75).distance < 0.36 || tight.0 < 0.40 && simd_dot(tight.1, f) < -0.3 {
                func gap(_ k: Float) -> Float { if let o = person, simd_distance(p + n * w.way * k + f * 0.5, o) < 0.95 { return -1 }; let a = lat * w.way + k; return a * l.wall * w.way > 1.15 || a * l.wall * w.way < -1.3 ? -1 : min(ground.clear(p + n * w.way * k + f * 0.5).distance, ground.clear(p + n * w.way * k * 0.6 + f * 0.2).distance) }
                let a = max(gap(0.45), gap(0.75)), b = max(gap(-0.45), gap(-0.75)); w.skirting = a >= b ? 1 : -1; w.skirt = 0.7
            }
            if w.skirt > 0 { v = f * want * 0.45 + n * w.way * w.skirting * 0.95 + (tight.0 < 0.30 ? tight.1 * (0.30 - tight.0) * 6 : P2()) + room }
        }

        // A car left across the pavement: turn round, there is another way.
        w.turned -= dt
        if l.kind == .pavement, want > 0, w.turned <= 0 {
            var shut = car.map { simd_length_squared($0.velocity) < 1 && Solid.meet(p + f * 1.5, f, P2(0.35, 1.2), P2($0.at.x, $0.at.y), P2(sin($0.yaw), cos($0.yaw)), P2($0.half.x, $0.half.y)) } ?? false
            for a in autos where a.state != .driving && !shut && simd_distance_squared(a.at, p) < 60 { shut = Solid.meet(p + f * 1.5, f, P2(0.35, 1.2), a.at, a.ahead, a.half) }
            if shut { w.way = -w.way; w.next = onward(w); w.turned = 5 }
        }

        // A car on the very spot we would step back to: go on along the pavement, away from it.
        if l.kind == .pavement, let c = car, simd_length_squared(c.velocity) < 1, simd_distance_squared(P2(c.at.x, c.at.y), P2(q.x, q.y)) < 30 {
            let cu = P2(sin(c.yaw), cos(c.yaw)), h = P2(c.half.x, c.half.y) + 0.4, g = dirOf(q.z)
            if Solid.meet(P2(q.x, q.y), g, P2(0.1, 0.1), P2(c.at.x, c.at.y), cu, h) {
                let k: Float = simd_dot(p - P2(c.at.x, c.at.y), g) > 0 ? 1 : -1
                w.s = simd_clamp(w.s + k * 1.6 * dt, 0.06, l.length - 0.06)
                if w.way != k { w.way = k; w.next = onward(w); w.turned = 5 }
            }
        }

        // Something coming at us.
        w.fright -= dt
        func threat(_ at: P2, _ u: P2, _ h: P2, _ vel: P2) {
            let fast = simd_length(vel), d = p - at
            guard fast > 1.5, simd_length_squared(d) < 2500 else { return }
            let k = vel / fast, a = simd_dot(d, k), c = side(k, d), e = abs(side(k, u)) * h.y + abs(simd_dot(k, u)) * h.x
            guard a > -h.y, a < fast * 1.7 + h.y + 1, abs(c) < e + 1.0 else { return }
            // Out sideways, on the nearer side if there is ground to stand on.
            var out = leftOf(k) * (c >= 0 ? 1 : -1)
            let need = e + 1.05 - abs(c)
            if ground.clear(p + out * min(need, 1)).distance < 0.3 {
                let other = -out, long = e + 1.05 + abs(c)
                if ground.clear(p + other * min(long, 2)).distance > 0.3, a > fast * long / 5 { out = other }
            }
            let soon = max(0.12, (a - h.y) / fast)
            w.push = out * simd_clamp(need / soon * 1.3, 1.6, 6)
            w.fright = 2.6; w.face = atan2(-k.y, -k.x)
        }
        if let c = car { threat(P2(c.at.x, c.at.y), P2(sin(c.yaw), cos(c.yaw)), P2(c.half.x, c.half.y), P2(c.velocity.x, c.velocity.y)) }
        for a in autos where a.state == .sliding { threat(a.at, a.ahead, a.half, a.velocity) }
        w.startled = w.fright > 0
        if w.startled {
            v = w.push
            w.push *= max(0, 1 - dt * 4)
            if w.fright < 2, !w.crossing || !w.going { v *= 0.2 } else if w.crossing { v = w.fright < 2.2 ? f * w.pace * 1.5 : w.push + f * 0.4 }       // off the road before anything else
        }
        if minded, !w.startled { let q = simd_length(v), most = max(2.6, want * 1.3); if q > most { v *= most / q } }      // what pushes adds up: never more than a quick step
        // Feet stay on the pavement unless they are crossing or running for it.
        var step = v * dt
        if !w.startled {
            if l.kind == .pavement ? !w.crossing : !w.going, roads.road.holds(p + step) {
                let on = P2(q.x, q.y) + f * 0.3, back = (minded && roads.road.holds(on) ? P2(q.x, q.y) - f * 0.6 : on) - p, far = simd_length(back)
                step = far > 0.01 ? back / far * min(far, 1.2 * dt) : P2()
            }
            if l.kind == .pavement {
                let corner = w.s < 3 || w.s > l.length - 3, toWall: Float = corner ? 0.6 + wide : 1.0 + wide, toKerb: Float = corner ? 0.5 : 1.25, now = side(dirOf(q.z), p + step - P2(q.x, q.y))
                let good = l.wall > 0 ? simd_clamp(now, -toKerb, toWall) : simd_clamp(now, -toWall, toKerb)
                step += n * simd_clamp(good - now, -2 * dt, 2 * dt)
            }
        }
        if minded, !w.startled, l.kind != .pavement {                            // on the stripes, whoever pushes or walks beside; from further off, back to them
            let now = side(dirOf(q.z), p + step - P2(q.x, q.y)), most = max(1.35, abs(lat) - 1.8 * dt); step += n * (simd_clamp(now, -most, most) - now)
        }
        // The player's car creeping up on them: out of its way in good time, a quick step and not a jolt at the last moment.
        if minded, let c = car, simd_distance_squared(P2(c.at.x, c.at.y), p) < 30 {
            let long = simd_length(step), u = P2(sin(c.yaw), cos(c.yaw)), d = p + step - P2(c.at.x, c.at.y), a = simd_dot(d, u), b = side(u, d), x = c.half.y + 0.85 - abs(a), y = c.half.x + 0.85 - abs(b)
            if x > 0, y > 0 { let out = y < x + 0.6 ? leftOf(u) * (b >= 0 ? 1 : -1) : u * (a >= 0 ? 1 : -1), far = min(x, y); if ground.clear(p + step + out * 0.2).distance > 0.25 { step += out * min(far, min(3.4, 1.2 + far * 6 + simd_length(P2(c.velocity.x, c.velocity.y)) * 0.5) * dt); let q = simd_length(step), most = min(6.6 * dt, max(5.5 * dt, long)); if q > most { step *= most / q } } }
        }
        // Cars, moving or not, are solid, and that is the last word: nobody is ever touched.
        func solid(_ at: P2, _ u: P2, _ h: P2) -> Bool {
            let d = p + step - at, a = simd_dot(d, u), b = side(u, d), x = h.y + 0.33 - abs(a), y = h.x + 0.33 - abs(b)
            guard x > 0, y > 0 else { return true }
            var out = y < x + 0.6 ? leftOf(u) * (b >= 0 ? y : -y) : u * (a >= 0 ? x : -x)
            if ground.clear(p + step + out).distance < 0.12 { out = leftOf(u) * (b >= 0 ? -(2 * h.x + 0.66 - y) : 2 * h.x + 0.66 - y); if simd_length(out) > 0.6 { return false } }
            let long = simd_length(out), most = min(x, y) > (minded ? 0.13 : 0.08) ? long : 6 * dt               // beside it, ease away; close to it, out at once
            step += long > most ? out * (most / long) : out
            return true
        }
        if let c = car, simd_distance_squared(P2(c.at.x, c.at.y), p) < 30, !solid(P2(c.at.x, c.at.y), P2(sin(c.yaw), cos(c.yaw)), P2(c.half.x, c.half.y)) { return false }
        for a in autos where simd_distance_squared(a.at, p) < 60 && !solid(a.at, a.ahead, a.half) { return false }
        // Between two cars, out of one can be into the other: then to the nearest place that is clear of both.
        func pinched(_ q: P2) -> Bool {
            if let c = car, Solid.meet(P2(c.at.x, c.at.y), P2(sin(c.yaw), cos(c.yaw)), P2(c.half.x, c.half.y), q, P2(1, 0), P2(0.24, 0.24)) { return true }
            return autos.contains { simd_distance_squared($0.at, q) < 60 && Solid.meet($0.at, $0.ahead, $0.half, q, P2(1, 0), P2(0.24, 0.24)) }
        }
        if pinched(p + step) {
            var found = false
            for r in 1...14 where !found { for k in 0..<16 {
                let q = p + step + dirOf(Float(k) * .pi / 8) * Float(r) * 0.2
                if ground.clear(q).distance > 0.2, !pinched(q) { step = q - p; found = true; break }
            } }
            if !found { return false }
        }
        p += step
        let q2 = paths.place(w.link, w.s), g = dirOf(q2.z), d2 = p - P2(q2.x, q2.y), side2 = side(g, d2)
        w.off = side2
        w.s += simd_dot(d2, g)
        let moved = simd_length(P2(p.x - w.at.x, p.y - w.at.y)), quick = moved / dt
        w.speed += (quick - w.speed) * min(1, dt * 12)
        w.walked += moved
        w.at = P3(p, w.at.z)
        let floor = ground.height(p)
        w.at.z += (floor - w.at.z) * min(1, dt * 14)
        // Turn to where we go; standing, to what we look at.
        let to = w.startled && w.speed < 1.2 || quick < 0.25 || minded && w.order.stand && !w.startled && quick < 1.6 ? w.face : quick > 0.25 ? atan2(step.y, step.x) : w.heading
        let spin: Float = !minded || w.startled ? 5 : quick > 0.25 ? 3 : 1.7
        if quick > 0.25 || w.state != .walking || w.startled { w.heading = turnOf(w.heading + simd_clamp(turnOf(to - w.heading), -spin * dt, spin * dt)) }
        w.along = turnOf(paths.place(w.link, w.s).z + (w.way > 0 ? 0 : .pi)); w.wall = l.wall * w.way; w.onPavement = l.kind == .pavement

        // The end of this piece.
        if w.way > 0 ? w.s >= l.length - 0.05 : w.s <= 0.05 {
            let c = w.way > 0 ? l.b : l.a
            if w.next < 0 {                                                       // the pavement ends: look at the water for a while, then go back
                w.way = -w.way; w.state = .standing; w.face = w.heading; if minded { w.goal = nil; w.there = true } else { w.rest = dice.roll(8, 24) }
                w.next = onward(w)
            } else {
                let was = P2(paths.corners[c].at.x, paths.corners[c].at.y)
                let mouth = l.kind == .mouth && w.going
                w.link = w.next; l = paths.links[w.link]
                w.way = l.a == c ? 1 : -1
                w.s = w.way > 0 ? 0.06 : l.length - 0.06
                w.s += simd_dot(p - was, dirOf(paths.place(w.link, w.s).z))
                w.s = simd_clamp(w.s, 0.06, l.length - 0.06)
                w.going = mouth && l.kind == .mouth; w.waited = 0
                if l.wall != 0, w.side * l.wall > 0.45 { w.side *= 0.5 }
                w.next = onward(w)
            }
        }
        return true
    }
}
