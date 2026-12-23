import Foundation
import simd

/// The weather of the whole city. The one place where it is set; everybody else asks `now` (round the lens) or `at(place)`.
/// Somebody gives it an aim and a time, and it finds the way there: by itself, or as a front that comes in from the sea. Over that it breathes: the rain swells and falls back, the wind a little before it.
/// What lies on the ground follows from what falls: nobody sets it. One page about all of it: WEATHER.md
final class Weather {
    /// Still being tuned, and off: the wall of cloud before a front, the lull and the first gust, waves at the quay, windows that steam up, breath that follows the cold. `-brews YES` turns it on.
    static var brews = UserDefaults.standard.bool(forKey: "brews")
    typealias P2 = SIMD2<Float>
    /// The air, and what comes out of it.
    struct State: Equatable {
        var rain: Float = 1            // 0 none, 1 the rain of the story, 1.6 a downpour
        var drop: Float = 1            // how big the drops are: 0.5 drizzle, 1 rain, 1.8 a downpour
        var fog: Float = 0             // 0 the air of the story, 1 thick fog
        var mist: Float = 0.35         // lying low over the quay and the hill
        var wind: Float = 1.15         // mean, metres a second
        var veer: Float = 0            // how far the wind has turned from the east, radians
        var storm: Float = 0           // how near the lightning is
        var moon: Float = 0            // how much of it comes through
        var cloud: Float = 1           // 1 a closed sky
        var warm: Float = 7            // degrees
        var wet: Float = 1             // the ground: 0 a dry street, 1 the street of the story
        var pond: Float = 1            // 0 no puddles, 1 those of the story, 1.4 the gutters run over
        /// Where the ground ends up if this goes on.
        var soaked: (wet: Float, pond: Float) { rain > 0.02 ? (1, min(1.45, pow(rain, 0.7))) : (0.12, 0) }
        static func mix(_ a: State, _ b: State, _ k: Float) -> State {
            func m(_ w: WritableKeyPath<State, Float>) -> Float { a[keyPath: w] + (b[keyPath: w] - a[keyPath: w]) * k }
            return State(rain: m(\.rain), drop: m(\.drop), fog: m(\.fog), mist: m(\.mist), wind: m(\.wind), veer: m(\.veer), storm: m(\.storm), moon: m(\.moon), cloud: m(\.cloud), warm: m(\.warm), wet: m(\.wet), pond: m(\.pond))
        }
    }
    enum Kind: String, CaseIterable, Codable {
        case drizzle = "Drizzle", rain = "Rain", downpour = "Downpour", fog = "Fog", storm = "Storm", clearing = "Clearing"
        var state: State {
            switch self {
            case .drizzle: State(rain: 0.35, drop: 0.5, fog: 0.12, wind: 0.8, wet: 1, pond: 0.5)
            case .rain: State()
            case .downpour: State(rain: 1.75, drop: 1.8, fog: 0.42, wind: 2.6, pond: 1.45)
            case .fog: State(rain: 0, drop: 0.4, fog: 1, mist: 1, wind: 0.5, warm: 5, wet: 0.75, pond: 0.5)
            case .storm: State(rain: 1.3, drop: 1.4, fog: 0.16, mist: 0.1, wind: 9.5, veer: 0.25, storm: 1, warm: 9, pond: 1.2)
            case .clearing: State(rain: 0, fog: 0.05, mist: 0.7, wind: 2.2, veer: -0.4, moon: 1, cloud: 0.35, warm: 3, wet: 0.5, pond: 0.5)
            }
        }
        /// What may follow it when nobody interferes, and for how long it stays, minutes.
        var next: [Kind] {
            switch self {
            case .drizzle: [.rain, .fog, .clearing, .rain]
            case .rain: [.downpour, .drizzle, .storm, .drizzle]
            case .downpour: [.storm, .rain, .rain]
            case .fog: [.drizzle, .clearing]
            case .storm: [.rain, .downpour, .drizzle]
            case .clearing: [.fog, .drizzle, .clearing]
            }
        }
        var stays: ClosedRange<Float> { self == .storm || self == .downpour ? 3...6 : 5...11 }
    }

    // MARK: who sets it

    private var air = State()                        // where no front has been yet; its ground too
    private var from = State(), goal = State(), takes: Float = 1, gone: Float = 1
    /// How much it breathes: 0 not at all, 1 a good deal.
    private(set) var breath: Float = 0.6
    /// Other air that comes over the city along a line. age: seconds since its edge went over the middle of the city, below 0 before.
    struct Front { var way: P2, speed: Float, age: Float, air: State }
    private(set) var front: Front?
    /// By itself: what comes after this is up to the weather. For free roam.
    var wanders = false { didSet { if wanders != oldValue { stay = wanders ? .random(in: 60...150) : 0 } } }
    private(set) var kind = Kind.rain
    private var stay: Float = 0

    /// At once: a new scene, a loaded game.
    func set(_ s: State) { front = nil; air = s; from = s; goal = s; gone = 1; takes = 1; breathe(); now = local(eye); roughen(0, settled: true) }
    func set(_ k: Kind) { kind = k; set(k.state) }
    /// An aim: to be there after so many seconds, from wherever it is now. The ground follows by itself.
    func aim(_ s: State, within t: Float, breath b: Float = 0.6) {
        fold()
        from = air; goal = s; takes = max(t, 1); gone = 0; breath = b
    }
    /// The same as a front from the sea: its edge reaches the lens after so many seconds.
    func approach(_ s: State, in t: Float, speed: Float = 9, breath b: Float = 0.6) {
        fold(); from = air; goal = air; gone = 1; breath = b
        front = Front(way: Self.way, speed: speed, age: -t + simd_dot(eye, Self.way) / speed, air: s)
    }
    /// The player's choice: quickly, but not at once.
    func turn(to k: Kind) { wanders = false; if k != kind || goal != k.state { kind = k; aim(k.state, within: 45) } }
    /// Whatever has come this far becomes the weather of the whole city.
    private func fold() { guard front != nil else { return }; air = still(eye); front = nil }

    // MARK: silence

    /// While somebody speaks, a recording plays, a telephone rings: no flash and no thunder. The story keeps this up to date.
    var speech = false
    /// Within a talk, while somebody waits in silence for the answer: lightning far out may show, without its thunder. The story keeps this up to date too.
    var waiting = false
    var distant: Bool { waiting && rest <= 0 }
    private var rest: Float = 0
    /// The same for a few seconds: something has just been found.
    func hush(_ seconds: Float) { rest = max(rest, seconds) }
    var quiet: Bool { speech || rest > 0 }

    // MARK: the sea

    /// How high it runs, metres: it takes a minute to get up and longer to lie down.
    private(set) var sea: Float = 0
    /// The height of the swell at a place. The same sum as swellAt in Air.h.
    func sea(at p: P2, _ t: Float) -> Float {
        var h: Float = 0
        for (i, w) in [(P2(-0.500, 0.866), Float(26), Float(1)), (P2(-0.820, 0.572), 17, 0.62), (P2(-0.150, 0.989), 11, 0.42), (P2(-0.951, 0.309), 6.5, 0.20)].enumerated() {
            let k = 6.2832 / w.1, x = simd_dot(p, w.0) * k - t * (9.8 * k).squareRoot()
            h += sea * w.2 * (0.62 + 0.38 * sin(simd_dot(p, P2(w.0.y, -w.0.x)) * k * 0.23 + t * 0.13 + Float(i) * 1.7)) * (cos(x) + 0.22 * cos(2 * x))
        }
        return h
    }
    fileprivate func roughen(_ dt: Float, settled: Bool = false) {
        let to = max(0, min(0.34, (now.wind - 1.8) * 0.040)) * (calm ? 0.4 : 1)
        sea = settled ? to : sea + (to - sea) * min(1, dt / (to > sea ? 22 : 50))
        if sea < 0.004, to == 0 { sea = 0 }
    }

    // MARK: what it is like

    /// Round the lens.
    private(set) var now = State()
    private var eye = P2()
    private var deep: Float = 0.6                                                // breath, eased: a scene changes it without a jump
    private var swell: Float = 0, blow: Float = 0
    /// Seconds since the front came over this place; below 0: not yet.
    func age(_ p: P2) -> Float { front.map { $0.age - simd_dot(p, $0.way) / $0.speed } ?? -1e6 }
    private func still(_ p: P2) -> State {
        guard let q = front else { return air }
        let t = age(p), k = simd_smoothstep(-12, 14, t)
        var s = State.mix(air, q.air, k)
        let to = q.air.soaked
        s.wet = t <= 0 ? air.wet : to.wet + (air.wet - to.wet) * exp(-t / Self.wets(q.air, up: to.wet > air.wet))
        s.pond = t <= 0 ? air.pond : to.pond + (air.pond - to.pond) * exp(-t / Self.fills(up: to.pond > air.pond))
        return s
    }
    private func local(_ p: P2) -> State {
        var s = still(p)
        s.rain *= 1 + 0.55 * swell; s.drop *= 1 + 0.2 * swell
        if Self.brews, let q = front, q.air.wind > air.wind + 2 {                                // before a strong front it holds its breath; then the first gust comes ahead of the rain
            let t = age(p), lull = simd_smoothstep(-52, -34, t) * (1 - simd_smoothstep(-15, -11, t))
            s.wind = s.wind * (1 - 0.92 * lull) + (calm ? 0 : q.air.wind * 1.1 * simd_smoothstep(-14, -10, t) * (1 - simd_smoothstep(-4, 14, t)))
        }
        if !calm { s.wind *= 1 + 0.6 * blow; s.veer += 0.22 * blow * min(1, breath * 2) }
        return s
    }
    /// Anywhere in the city, with its breath.
    func at(_ p: P2) -> State { local(p) }
    /// Seconds for the ground to get two thirds of the way.
    private static func wets(_ s: State, up: Bool) -> Float { up ? 26 / max(s.rain, 0.1) : 380 / (0.6 + 0.25 * s.wind) }
    private static func fills(up: Bool) -> Float { up ? 80 : 260 }
    private func breathe() {
        func n(_ t: Float) -> Float { (Self.noise(P2(t / 23, 3.3)) * 0.6 + Self.noise(P2(t / 61, 8.1)) * 0.4 - 0.5) * 2 }
        (swell, blow) = (deep * n(clock), deep * n(clock + 9))                       // the wind goes first, the rain comes after it
    }
    private var clock = Float.random(in: 0...900)

    /// Moving pictures make somebody ill: the wind blows evenly.
    var calm = false

    // MARK: wind

    static let way = P2(-0.9517, -0.3070)
    private(set) var travelled = P2()                // of the gusts
    private(set) var carried = P2()                  // of a leaf in the mean wind
    private(set) var gusty: Float = 0.8
    /// Metres a second at a place, gusts included. The same sum as windAt() in Air.h.
    func wind(at p: P2) -> P2 {
        let c = cos(now.veer), n = sin(now.veer), w = P2(Self.way.x * c - Self.way.y * n, Self.way.x * n + Self.way.y * c)
        return w * now.wind * (1 + gusty * (gust(at: p) * 1.6 - 0.45))
    }
    /// 0 a lull, 1 the middle of a gust. They travel with the wind.
    func gust(at p: P2) -> Float {
        let q = p - travelled, a = P2(simd_dot(q, Self.way) / 34, simd_dot(q, P2(-Self.way.y, Self.way.x)) / 75)
        return simd_smoothstep(0.42, 0.80, Self.noise(a) * 0.72 + Self.noise(a * 2.7 + 9) * 0.28)
    }
    private static func hash(_ k: UInt32) -> Float {
        let n = (k << 13) ^ k
        return Float((n &* (n &* n &* 15731 &+ 789221) &+ 1376312589) & 0x7fffffff) / Float(0x7fffffff)
    }
    private static func noise(_ p: P2) -> Float {
        let i = p.rounded(.down); var t = p - i
        t = t * t * (3 - 2 * t)
        let n = UInt32(truncatingIfNeeded: Int(i.x) + 32768) &* 7349 &+ UInt32(truncatingIfNeeded: Int(i.y) + 32768) &* 9151
        let a = hash(n), b = hash(n &+ 7349), c = hash(n &+ 9151), d = hash(n &+ 7349 &+ 9151)
        return (a + (b - a) * t.x) * (1 - t.y) + (c + (d - c) * t.x) * t.y
    }

    // MARK: each picture

    private var last: Float?
    /// time: the city's own clock.
    func step(_ time: Float, eye at: P2) {
        let gap = time - (last ?? time); last = time
        guard gap > 0 else { return }
        let dt = min(gap, 0.1)
        eye = at; clock += dt; rest = max(0, rest - dt)
        if gone < 1 {
            gone = min(1, gone + dt / takes)
            let ground = (air.wet, air.pond)
            air = .mix(from, goal, simd_smoothstep(0, 1, gone)); (air.wet, air.pond) = ground
        }
        let to = air.soaked
        air.wet += (to.wet - air.wet) * dt / Self.wets(air, up: to.wet > air.wet)
        air.pond += (to.pond - air.pond) * dt / Self.fills(up: to.pond > air.pond)
        if front != nil { front!.age += dt; if age(P2(-1500, -500)) > 240 { fold(); from = air; goal = air; gone = 1 } }          // over all of it, and well past
        else if wanders {
            stay -= dt
            if stay < 0 { let k = kind.next.randomElement()!; kind = k; stay = .random(in: k.stays) * 60; approach(k.state, in: .random(in: 70...130)) }
        }
        deep += (breath - deep) * dt / 10
        breathe()
        now = local(eye)
        roughen(dt)
        gusty = calm ? 0 : 0.8
        travelled += Self.way * (3.5 + now.wind * 1.4) * dt
        carried += Self.way * now.wind * dt
        // Far from where it started the numbers would lose their small steps. The gusts jump then, once in half an hour or so.
        if simd_length(travelled) > 16000 { travelled = .zero }
    }
}
