import SwiftUI
import UIKit
import simd

// The map: the printed sheet, the streets as a guide knows them, the small round map in the corner and the big one you unfold.
// Headings are the game's yaw: 0 looks north (+Y), positive turns to the right.

// MARK: - The printed sheets

/// One of the two pictures city/mapart.py prints. `corners` are its edges in metres: west, south, east, north.
struct MapSheet {
    let name: String, corners: SIMD4<Float>
    static let full = MapSheet(name: "city_map", corners: SIMD4(-380, -150, 380, 462))
    static let clean = MapSheet(name: "city_map_clean", corners: SIMD4(-352, -80, 352, 440))
    static let sea = UIColor(red: 0.031, green: 0.055, blue: 0.094, alpha: 1)
    /// Look here before the app's own files. For tools that are not the app.
    static var folder: URL?

    var size: CGSize { CGSize(width: CGFloat(corners.z - corners.x), height: CGFloat(corners.w - corners.y)) }
    /// A place in the city, in metres right of and below the sheet's top left corner.
    func at(_ p: SIMD2<Float>) -> CGPoint { CGPoint(x: CGFloat(p.x - corners.x), y: CGFloat(corners.w - p.y)) }

    /// Decodes away from the main thread; nothing is decoded again when it is first drawn.
    func load(_ done: @escaping (CGImage?) -> Void) {
        let url = Self.folder?.appendingPathComponent(name + ".png") ?? Bundle.main.url(forResource: name, withExtension: "png") ?? PhoneFiles.url(name, "png")
        DispatchQueue.global(qos: .userInitiated).async {
            let source = url.flatMap { CGImageSourceCreateWithURL($0 as CFURL, nil) }
            let raw = source.flatMap { CGImageSourceCreateImageAtIndex($0, 0, nil) }
            var ready: CGImage?
            if let raw, let c = CGContext(data: nil, width: raw.width, height: raw.height, bitsPerComponent: 8, bytesPerRow: 0, space: CGColorSpace(name: CGColorSpace.sRGB)!,
                                          bitmapInfo: CGImageAlphaInfo.noneSkipFirst.rawValue | CGBitmapInfo.byteOrder32Little.rawValue) {
                c.draw(raw, in: CGRect(x: 0, y: 0, width: raw.width, height: raw.height))
                ready = c.makeImage()
            }
            DispatchQueue.main.async { done(ready) }
        }
    }
}

// MARK: - Places

/// Somewhere worth going. `at` is on the pavement outside, `facing` the way you look when you arrive.
struct CityPlace: Identifiable, Equatable {
    enum Kind: String, CaseIterable { case theatre, quay, ferry, tower, lookout, hotel, bus, lighthouse, cannery, hospital, gardens, clock, arcade, market, fair, water, fish }
    let id: String, name: String, line: String, at: SIMD2<Float>, kind: Kind
    var facing: Float = 0
    /// Shown on the small map too.
    var landmark = true

    static let all: [CityPlace] = [
        .init(id: "marlow", name: "The Marlow", line: "FINAL SHOW, it says out front.", at: SIMD2(0, -2.4), kind: .theatre),
        .init(id: "quay", name: "The quay", line: "Bollards, gulls, and water that is colder than it looks.", at: SIMD2(-2, -25.6), kind: .quay, facing: .pi),
        .init(id: "ferry", name: "Ferry pier", line: "The last boat has gone. The timetable disagrees.", at: SIMD2(-140, -25.6), kind: .ferry, facing: .pi),
        .init(id: "tv", name: "Harbor TV", line: "They know tomorrow’s weather. It’s rain.", at: SIMD2(13.4, 103.8), kind: .tower, facing: -0.84),
        .init(id: "lookout", name: "Signal Hill lookout", line: "The whole city, with the sound turned down.", at: SIMD2(-86, 371), kind: .lookout, facing: 3.05),
        .init(id: "hotel", name: "The Meridian Hotel", line: "Two hundred rooms and a lobby that looks through you.", at: SIMD2(107.7, 182.3), kind: .hotel, facing: 2.3),
        .init(id: "bus", name: "Bus station", line: "Every bus goes somewhere. None of them soon.", at: SIMD2(-69, 69.1), kind: .bus),
        .init(id: "flatiron", name: "The Flatiron", line: "The clock runs four minutes slow. So does the street.", at: SIMD2(26, 69.1), kind: .clock),
        .init(id: "market", name: "Bell Street market", line: "Shut, apart from the diner and the drips.", at: SIMD2(54.6, 26), kind: .market, facing: 1.57, landmark: false),
        .init(id: "arcade", name: "Lantern Arcade", line: "Dry from one end to the other.", at: SIMD2(94, 69.1), kind: .arcade, landmark: false),
        .init(id: "fish", name: "Fish quay", line: "Busy at four in the morning. Smells of it all day.", at: SIMD2(110, -25.6), kind: .fish, facing: .pi, landmark: false),
        .init(id: "lighthouse", name: "The lighthouse", line: "Walk out, touch the wall, walk back. Everyone does.", at: SIMD2(249, 20.8), kind: .lighthouse, facing: 2.26),
        .init(id: "fair", name: "Coast Row", line: "The funfair is closed for the season. It was last season too.", at: SIMD2(215.2, 20.5), kind: .fair, facing: -0.68, landmark: false),
        .init(id: "gardens", name: "The gardens", line: "A bandstand. No band since September.", at: SIMD2(-8, 158.3), kind: .gardens),
        .init(id: "hospital", name: "St Brannoc’s", line: "The doors open by themselves. It doesn’t help.", at: SIMD2(-143, 158.3), kind: .hospital),
        .init(id: "cannery", name: "The old cannery", line: "Nothing has been canned here for years. The smell stayed.", at: SIMD2(-282.9, 70), kind: .cannery, facing: 1.57),
        .init(id: "reservoir", name: "The reservoir", line: "The city drinks this. Best not to think about it.", at: SIMD2(-8, 243.1), kind: .water, landmark: false),
    ]
    static func named(_ id: String) -> CityPlace? { all.first { $0.id == id } }
}

// MARK: - How far, how long

enum CityWords {
    static func distance(_ metres: Float, miles: Bool) -> String {
        if miles {
            let feet = metres * 3.28084
            if feet < 1000 { return "\(max(1, Int((feet / 50).rounded())) * 50) ft" }
            return String(format: "%.1f mi", metres / 1609.34)
        }
        return metres < 950 ? "\(max(1, Int((metres / 10).rounded())) * 10) m" : String(format: "%.1f km", metres / 1000)
    }
    /// The same, for the ear.
    static func spoken(_ metres: Float, miles: Bool) -> String {
let s = distance(metres, miles: miles).split(separator: " ")
        return s[0] + ([" ft": " feet", " mi": " miles", " m": " metres", " km": " kilometres"][" " + s[1]] ?? "")
    }
    static func drive(_ seconds: Float) -> String {
        seconds < 50 ? "under a minute by car" : seconds < 90 ? "about a minute by car" : "about \(Int((seconds / 60).rounded())) minutes by car"
    }
    static func compass(_ heading: Float) -> String {
        let n = Int((heading / (.pi / 4)).rounded())
        return ["north", "north-east", "east", "south-east", "south", "south-west", "west", "north-west"][((n % 8) + 8) % 8]
    }
}

// MARK: - The streets

struct CityRoute: Equatable {
    /// A change of street, so many metres from the start. side: -1 left, 1 right, 0 straight on.
    struct Turn: Equatable { var at: Float, onto: String, side: Int }
    var points: [SIMD2<Float>], turns: [Turn], seconds: Float
    private(set) var along: [Float]
    var length: Float { along.last ?? 0 }

    init(points: [SIMD2<Float>], turns: [Turn], seconds: Float) {
        self.points = points; self.turns = turns; self.seconds = seconds
        var s: Float = 0
        along = points.indices.map { i in if i > 0 { s += simd_distance(points[i - 1], points[i]) }; return s }
    }
    /// How far along the route a place is, and how far off it.
    func place(_ p: SIMD2<Float>, after: Float = 0, within: Float = .infinity) -> (along: Float, off: Float) {
        var best = (along: Float(0), off: Float.infinity)
        for i in points.indices.dropFirst() where along[i] >= after - 30 && along[i - 1] <= after + within {
            let (q, t) = CityStreets.nearest(p, points[i - 1], points[i]), d = simd_distance(p, q)
            if d < best.off { best = (along[i - 1] + (along[i] - along[i - 1]) * t, d) }
        }
        return best
    }
}

/// The plan as somebody giving directions knows it: which street you are on and the quickest way from here to there.
final class CityStreets {
    private struct Edge { var road: String, a: Int, b: Int, speed: Float, points: [SIMD2<Float>], along: [Float]; var length: Float { along.last! } }
    private var edges: [Edge] = [], at: [SIMD2<Float>], stops: [Bool], out: [[Int]]
    private let roads: [(label: String, half: Float, line: [SIMD2<Float>])]
    private let label: [String: String]

    init(_ plan: CityPlan) {
        at = plan.nodes.map(\.at)
        stops = plan.nodes.map(\.signals)
        label = plan.roads.mapValues(\.label)
        roads = plan.roads.sorted { $0.key < $1.key }.map { ($0.value.label, $0.value.width / 2, $0.value.line) }
        out = []
        for e in plan.edges where e.lanes > 0 { add(e.road, e.a, e.b, e.speed, e.points.map { SIMD2($0.x, $0.y) }) }
        // Where a street runs on past its last crossroads and stops just short of another, a driver would simply keep going.
        for (name, r) in plan.roads where r.lanes > 0 {
            guard let end = r.line.last, let last = edges.filter({ $0.road == name }).max(by: { Self.along(r.line, at[$0.b]) < Self.along(r.line, at[$1.b]) })?.b else { continue }
            let s0 = Self.along(r.line, at[last]), s1 = Self.along(r.line, end)
            guard s1 - s0 > 20, let n = at.indices.filter({ $0 != last }).min(by: { simd_distance(at[$0], end) < simd_distance(at[$1], end) }), simd_distance(at[n], end) < 18 else { continue }
            var s: Float = 0, p = [at[last]]
            for i in r.line.indices { if i > 0 { s += simd_distance(r.line[i - 1], r.line[i]) }; if s > s0 + 1 { p.append(r.line[i]) } }
            add(name, last, n, r.speed, p + [at[n]])
        }
        out = at.indices.map { n in edges.indices.filter { edges[$0].a == n || edges[$0].b == n } }
    }
    private func add(_ road: String, _ a: Int, _ b: Int, _ speed: Float, _ p: [SIMD2<Float>]) {
        var s: Float = 0
        edges.append(Edge(road: road, a: a, b: b, speed: speed / 3.6 * 0.72, points: p, along: p.indices.map { i in if i > 0 { s += simd_distance(p[i - 1], p[i]) }; return s }))
    }

    static func nearest(_ p: SIMD2<Float>, _ a: SIMD2<Float>, _ b: SIMD2<Float>) -> (at: SIMD2<Float>, t: Float) {
        let d = b - a, l = simd_length_squared(d), t = l > 0 ? simd_clamp(simd_dot(p - a, d) / l, 0, 1) : 0
        return (a + d * t, t)
    }
    private static func along(_ line: [SIMD2<Float>], _ p: SIMD2<Float>) -> Float {
        var s: Float = 0, best = (Float.infinity, Float(0))
        for i in line.indices.dropFirst() {
            let (q, t) = nearest(p, line[i - 1], line[i]), l = simd_distance(line[i - 1], line[i]), d = simd_distance(p, q)
            if d < best.0 { best = (d, s + l * t) }
            s += l
        }
        return best.1
    }

    /// The street somebody at `p` would say they are on. nil in yards and gardens.
    func road(at p: SIMD2<Float>, keeping now: String? = nil) -> String? {
        var best: (String, Float)?
        for r in roads {
            var d = Float.infinity
            for i in r.line.indices.dropFirst() { d = min(d, simd_distance(p, Self.nearest(p, r.line[i - 1], r.line[i]).at)) }
            d -= r.half
            if r.label == now { d -= 4 }                    // no flicker in the middle of a crossroads
            if d < 5.5, d < best?.1 ?? .infinity { best = (r.label, d) }
        }
        return best?.0
    }

    private func snap(_ p: SIMD2<Float>) -> (edge: Int, along: Float, at: SIMD2<Float>) {
        var best = (edge: 0, along: Float(0), at: p), far = Float.infinity
        for (k, e) in edges.enumerated() {
            for i in e.points.indices.dropFirst() {
                let (q, t) = Self.nearest(p, e.points[i - 1], e.points[i]), d = simd_distance(p, q)
                if d < far { far = d; best = (k, e.along[i - 1] + (e.along[i] - e.along[i - 1]) * t, q) }
            }
        }
        return best
    }
    private func stretch(_ e: Edge, _ s0: Float, _ s1: Float) -> [SIMD2<Float>] {
        func at(_ s: Float) -> SIMD2<Float> {
            let i = max(1, e.along.firstIndex { $0 >= s } ?? e.along.count - 1), l = e.along[i] - e.along[i - 1]
            return e.points[i - 1] + (e.points[i] - e.points[i - 1]) * (l > 0 ? (s - e.along[i - 1]) / l : 0)
        }
        let lo = min(s0, s1), hi = max(s0, s1)
        let p = [at(lo)] + e.points.indices.filter { e.along[$0] > lo + 0.5 && e.along[$0] < hi - 0.5 }.map { e.points[$0] } + [at(hi)]
        return s0 <= s1 ? p : p.reversed()
    }

    /// The quickest way by car. A driver already facing one way is not sent back without a good reason.
    func route(from p: SIMD2<Float>, heading: Float? = nil, onward: Bool = false, to q: SIMD2<Float>) -> CityRoute? {
        guard !edges.isEmpty else { return nil }
        let a = snap(p), b = snap(q), ea = edges[a.edge]
        func backwards(_ forward: Bool) -> Float {
            guard let heading else { return 0 }
            let l = stretch(ea, max(0, a.along - 2), min(ea.length, a.along + 2)), d = (l.last! - l.first!) * (forward ? 1 : -1)
            return simd_dot(d, SIMD2(sin(heading), cos(heading))) < -0.3 ? (onward ? 1e5 : 16) : 0
        }
        // legs: which edge, from where to where. The search goes over stretches with a direction, so nobody is told to turn round at a crossroads.
        var best = (cost: Float.infinity, legs: [(Int, Float, Float)]())
        if a.edge == b.edge { best = (abs(b.along - a.along) / ea.speed + backwards(b.along >= a.along), [(a.edge, a.along, b.along)]) }
        var cost = [Float](repeating: .infinity, count: edges.count * 2), from = [Int](repeating: -1, count: edges.count * 2), open = Set(cost.indices)      // 2k: from a to b, 2k + 1: from b to a
        cost[a.edge * 2] = (ea.length - a.along) / ea.speed + backwards(true)
        cost[a.edge * 2 + 1] = a.along / ea.speed + backwards(false)
        while let s = open.min(by: { cost[$0] < cost[$1] }), cost[s] < .infinity {
            open.remove(s)
            let e = edges[s / 2], n = s % 2 == 0 ? e.b : e.a
            for k in out[n] where k != s / 2 {
                let f = edges[k], forward = f.a == n, here = cost[s] + (stops[n] ? 2.5 : 0) + (f.road == e.road ? 0 : 3), m = k * 2 + (forward ? 0 : 1)
                if k == b.edge {
                    let c = here + (forward ? b.along : f.length - b.along) / f.speed
                    if c < best.cost {
                        var legs = [(k, forward ? 0 : f.length, b.along)], q = s
                        while from[q] >= 0 { let l = edges[q / 2].length; legs.append((q / 2, q % 2 == 0 ? 0 : l, q % 2 == 0 ? l : 0)); q = from[q] }
                        legs.append((a.edge, a.along, q % 2 == 0 ? ea.length : 0))
                        best = (c, legs.reversed())
                    }
                }
                if open.contains(m), here + f.length / f.speed < cost[m] { cost[m] = here + f.length / f.speed; from[m] = s }
            }
        }
        guard best.cost < .infinity else { return nil }
        return lay(best.legs, best.cost, a.at, b.at)
    }
    private func lay(_ legs: [(Int, Float, Float)], _ seconds: Float, _ from: SIMD2<Float>, _ to: SIMD2<Float>) -> CityRoute {
        var points: [SIMD2<Float>] = [], turns: [CityRoute.Turn] = [], length: Float = 0, road = "", way = SIMD2<Float>()
        for (k, s0, s1) in legs where abs(s1 - s0) > 0.5 {
            let e = edges[k], q = stretch(e, s0, s1), first = simd_normalize(q[1] - q[0])
            let bend = atan2(way.x * first.y - way.y * first.x, simd_dot(way, first))         // positive to the left
            if !road.isEmpty, e.road != road || abs(bend) > 0.9 { turns.append(.init(at: length, onto: label[e.road] ?? "", side: bend > 0.45 ? -1 : bend < -0.45 ? 1 : 0)) }
            points += points.isEmpty ? q : Array(q.dropFirst())
            length += abs(s1 - s0); road = e.road; way = simd_normalize(q[q.count - 1] - q[q.count - 2])
        }
        if points.count < 2 { points = [from, to + SIMD2(0.01, 0)] }
        return CityRoute(points: points, turns: turns, seconds: seconds)
    }
    /// The long way that nobody would call a detour: on from where the car points, no crossing twice, hardly ever away from the goal and never round a block.
    /// Among those the longest, for they have things to say; a turning has to be worth 45 m. Not past the places to avoid. The quickest way when there is none.
    func scenic(from p: SIMD2<Float>, heading: Float, to q: SIMD2<Float>, avoiding: [SIMD2<Float>] = []) -> CityRoute? {
        guard !edges.isEmpty else { return nil }
        let a = snap(p), b = snap(q), ea = edges[a.edge], away = SIMD2(sin(heading), cos(heading))
        let shut = Set(edges.indices.filter { k in k != a.edge && k != b.edge && avoiding.contains { v in edges[k].points.indices.dropFirst().contains { simd_distance(v, Self.nearest(v, edges[k].points[$0 - 1], edges[k].points[$0]).at) < 30 } } })
        var best: (score: Float, route: CityRoute)?
        func finish(_ legs: [(Int, Float, Float)]) {
            let r = lay(legs, legs.reduce(0) { $0 + abs($1.2 - $1.1) / edges[$1.0].speed }, a.at, b.at), score = r.length - 45 * Float(r.turns.filter { $0.side != 0 }.count)
            guard score > best?.score ?? 0 else { return }
            var dots: [SIMD2<Float>] = [], s: Float = 0, least = Float.infinity, i = 1
            while s < r.length { while i < r.points.count - 1, r.along[i] < s { i += 1 }
                let l = max(0.01, r.along[i] - r.along[i - 1]), o = r.points[i - 1] + (r.points[i] - r.points[i - 1]) * simd_clamp((s - r.along[i - 1]) / l, 0, 1), h = simd_distance(o, b.at)
                least = min(least, h); if h > least + 80 { return }; dots.append(o); s += 20 }
            for m in dots.indices { for n in dots.indices where n >= m + 10 && simd_distance(dots[m], dots[n]) < 8 * Float(n - m) { return } }        // so far driven, and hardly got anywhere
            best = (score, r)
        }
        var legs: [(Int, Float, Float)] = [], seen: [Int] = [], tries = 0
        func go(_ n: Int, _ last: Int, _ near: Float) {
            let near = min(near, simd_distance(at[n], b.at)); tries += 1; guard tries < 20000, seen.count < 14 else { return }
            seen.append(n); defer { seen.removeLast() }
            for k in out[n] where k != last && !shut.contains(k) {
                let f = edges[k], on = f.a == n, m = on ? f.b : f.a
                if k == b.edge { legs.append((k, on ? 0 : f.length, b.along)); finish(legs); legs.removeLast(); continue }
                guard !seen.contains(m), simd_distance(at[m], b.at) < near + 80 else { continue }
                legs.append((k, on ? 0 : f.length, on ? f.length : 0)); go(m, k, near); legs.removeLast()
            }
        }
        for on in [true, false] {
            let l = stretch(ea, max(0, a.along - 2), min(ea.length, a.along + 2)), d = simd_normalize(l.last! - l.first!) * (on ? 1 : -1)
            guard simd_dot(d, away) > -0.2 else { continue }
            if a.edge == b.edge, on == (b.along >= a.along) { return route(from: p, heading: heading, to: q) }
            legs = [(a.edge, a.along, on ? ea.length : 0)]; go(on ? ea.b : ea.a, a.edge, simd_distance(a.at, b.at))
        }
        return best?.route ?? route(from: p, heading: heading, to: q)
    }
    /// A way that passes these places first, one after the other, without turning round at any of them.
    func route(from p: SIMD2<Float>, heading: Float? = nil, by via: [SIMD2<Float>], to q: SIMD2<Float>) -> CityRoute? {
        var all: CityRoute?, at = p, way = heading
        for g in via + [q] {
            guard let r = route(from: at, heading: way, to: g), let end = r.points.last else { return nil }
            if let a = all { all = CityRoute(points: a.points + r.points.dropFirst(), turns: a.turns + r.turns.map { .init(at: $0.at + a.length, onto: $0.onto, side: $0.side) }, seconds: a.seconds + r.seconds) } else { all = r }
            let d = end - r.points[r.points.count - 2]; at = end; if simd_length(d) > 0.05 { way = atan2(d.x, d.y) }
        }
        return all
    }
}

/// Knows where you want to go, the way there, and what to say about it. Cheap to call every frame; it thinks four times a second.
final class CityGuide {
    let streets: CityStreets
    private(set) var destination: CityPlace?
    private(set) var route: CityRoute?
    /// The street you are on, and one line about the next turn. Both may be empty. side: -1 left, 1 right, 2 straight on, 0 no turn.
    private(set) var road = "", hint = "", side = 0
    /// The way there is behind you.
    private(set) var about = false
    /// Metres of the route already behind you.
    private(set) var done: Float = 0
    /// Metres of it still to drive; nil without a destination.
    var left: Float? { route.map { max(0, $0.length - done) } }
    /// You got there. Called once, just before the destination is cleared.
    var onArrive: ((CityPlace) -> Void)?
    var miles = true
    /// On foot nobody is told to turn round, and the way is worked out without minding which way you look.
    var driving = false
    private var next = 0.0, told = -100.0, lost = 0, sent = 0.0
    /// The long way with the view, and what it must not pass. Left once, it goes on from there.
    private var scenic = false, avoiding: [SIMD2<Float>] = []
    /// The pin stays when it is reached: whoever set it takes it away.
    var stays = false
    /// The marked way has been left, and not for another one that goes there too.
    var wrong: Bool { strayed > 0 || lost > 0 || about }
    /// Places still to be passed on the way. Whoever leaves it once is led back to it; whoever leaves it again wants to go their own way, and gets the short one.
    private(set) var by: [SIMD2<Float>] = []
    private var strayed = 0

    init(_ s: CityStreets) { streets = s }

    func head(for place: CityPlace?, from p: SIMD2<Float>, heading: Float, by via: [SIMD2<Float>] = [], now: Double = CACurrentMediaTime()) {
        destination = place; by = via; strayed = 0; scenic = false; stays = false
        plan(p, heading, now)
    }
    /// The same, by the way that shows something of the city.
    func show(_ place: CityPlace, from p: SIMD2<Float>, heading: Float, avoiding: [SIMD2<Float>], now: Double = CACurrentMediaTime()) {
        destination = place; by = []; strayed = 0; scenic = true; stays = true; self.avoiding = avoiding
        plan(p, heading, now)
    }
    private func plan(_ p: SIMD2<Float>, _ heading: Float, _ now: Double) {
        let place = destination
        if let place, scenic { route = streets.scenic(from: p, heading: heading, to: place.at, avoiding: avoiding); done = 0; lost = 0; told = now; next = 0; about = false; return }
        route = place.flatMap { by.isEmpty ? streets.route(from: p, heading: driving ? heading : nil, to: $0.at) : streets.route(from: p, heading: driving ? heading : nil, by: by, to: $0.at) }
        done = 0; lost = 0; told = now; next = 0; about = false
        if place == nil { hint = ""; side = 0 }
    }
    func update(_ p: SIMD2<Float>, heading: Float, now: Double) {
        guard now >= next else { return }
        next = now + 0.25
        road = streets.road(at: p, keeping: road) ?? ""
        guard let d = destination, let r = route else { return }
        if !stays, simd_distance(p, d.at) < 17 { hint = ""; side = 0; destination = nil; route = nil; onArrive?(d); return }
        while let v = by.first, simd_distance(p, v) < 22 { by.removeFirst() }
        let here = r.place(p, after: done, within: by.isEmpty && strayed == 0 ? .infinity : 90)
        lost = here.off > 26 ? lost + 1 : 0
        if lost > 3 { strayed += 1; if strayed > 1 { by = [] }; plan(p, heading, now - 100); return }
        if here.off < 26 { done = here.along }
        let left = r.length - done
        let i = max(1, r.along.firstIndex { $0 > done + 1 } ?? r.points.count - 1), way = simd_normalize(r.points[i] - r.points[i - 1])
        // Only a road user needs telling, and only when they have plainly gone the wrong way.
        about = driving && left > 25 && simd_dot(way, SIMD2(sin(heading), cos(heading))) < (about ? -0.3 : -0.75)
        if about, now - sent > 4 {                                                    // is there not a good way on from here? Then that is the way
            sent = now
            if let on = scenic ? streets.scenic(from: p, heading: heading, to: d.at, avoiding: avoiding) : streets.route(from: p, heading: heading, onward: true, to: d.at), on.points.count > 1, on.length < left + 450 {
                let f = simd_normalize(on.points[1] - on.points[0]); if simd_dot(f, SIMD2(sin(heading), cos(heading))) > -0.2 { route = on; done = 0; about = false; hint = ""; side = 0; return }
            }
        }
        if about { hint = "Turn round when you can"; side = 0; return }
        if let t = r.turns.first(where: { $0.at > done + 2 }) {
            let gap = t.at - done
            // Said when it matters, and just after you asked. Otherwise the road is yours.
            if gap < 130 || now - told < 7 {
                hint = t.onto + (gap > 10 ? ", " + CityWords.distance(gap, miles: miles) : ", now")
                side = t.side == 0 ? 2 : t.side
            } else { hint = ""; side = 0 }
        } else if left < 130 || now - told < 7 {
            let end = r.points[r.points.count - 1] - r.points[r.points.count - 2], to = d.at - r.points[r.points.count - 1], c = end.x * to.y - end.y * to.x
            hint = d.name + (left < 60 ? (c > 0 ? ", on your left" : ", on your right") : ", " + CityWords.distance(left, miles: miles))
            side = 0
        } else { hint = ""; side = 0 }
    }
}

// MARK: - Small signs

/// The little pictures on the maps, drawn on a 24-point square. A minus in front rubs out.
enum CityGlyph {
    private static let art: [CityPlace.Kind: String] = [
        .theatre: "R 10.6 2 2.8 5; P 7 6.4 17 6.4 21 11 3 11; R 2 11.6 20 4.6; -R 5 13 14 1.8; R 4 17 3.6 5; R 10.2 17 3.6 5; R 16.4 17 3.6 5",
        .quay: "O 12 4.6 2.7; -O 12 4.6 1.2; R 11 7 2 13; R 7.4 9 9.2 1.9; A 2.1 12 12.6 8 12 168; P 1.9 16.4 6.6 13.4 6.9 18; P 22.1 16.4 17.4 13.4 17.1 18",
        .ferry: "P 1.5 14.6 22.5 14.6 19.4 20.4 4.8 20.4; R 4.4 10.6 14 3.2; R 7.6 7.4 7.4 2.6; P 9.4 2.4 12.6 2.4 13 6.8 9 6.8",
        .tower: "S 1.7 7 22 12 7 17 22; S 1.3 8.6 16.6 15.4 16.6; S 1.3 10 12.4 14.4 16.6; S 1.3 10 12.4 14 12.4; O 12 5.4 2; A 1.5 12 5.4 5 -48 48; A 1.5 12 5.4 5 132 228; A 1.5 12 5.4 8.2 -44 44; A 1.5 12 5.4 8.2 136 224",
        .lookout: "P 2.6 9.6 15.6 4.2 17.8 9.6 4.6 14.2; P 16.9 3 19.6 1.9 22.4 8.6 19.7 9.8; S 1.8 11 12.4 6.6 22; S 1.8 11 12.4 15.4 22; S 1.8 11 12 11 21",
        .hotel: "S 2.2 2.6 5 2.6 20; P 4.6 12.4 21.6 12.4 21.6 17 2.6 17 2.6 12.4; S 2.2 21.4 13 21.4 20; O 7.4 9.2 2.3; B 10.6 7.2 11 4.8 1.6",
        .bus: "B 2.6 4.4 18.8 14 2.8; -R 5 7 6.2 5; -R 12.8 7 6.2 5; O 7.4 19 2.5; O 16.6 19 2.5; -O 7.4 19 0.9; -O 16.6 19 0.9",
        .lighthouse: "P 9.4 9.4 14.6 9.4 16.8 22 7.2 22; -P 8.5 13 15.5 13 16 16 8 16; R 9.6 5 4.8 3.6; P 8.6 4.4 12 1.4 15.4 4.4; P 16 5.6 22.6 3 22.6 5.8 16 7.2; P 8 5.6 1.4 3 1.4 5.8 8 7.2",
        .cannery: "P 2 21 2 11.4 7.6 15 7.6 11.4 13.4 15 13.4 21; P 14.8 21 15.8 3 19.2 3 20.4 21; -R 15 6 5 1.4",
        .hospital: "B 9.2 3 5.6 18 1; B 3 9.2 18 5.6 1",
        .gardens: "P 2.6 10 12 3 21.4 10; S 1.8 5.4 10 5.4 18.6; S 1.8 12 10 12 18.6; S 1.8 18.6 10 18.6 18.6; R 3 18 18 3",
        .clock: "O 12 12 9.6; -O 12 12 7.4; S 2 12 6.8 12 12.4 15.8 14.6",
        .arcade: "R 11 1.6 2 3; P 7.4 7.4 12 3.6 16.6 7.4; P 7.4 8.6 16.6 8.6 15.2 18.4 8.8 18.4; -P 9.8 10.4 14.2 10.4 13.5 16.6 10.5 16.6; O 12 13.8 1.5; R 8 19.4 8 2.2",
        .market: "P 4.4 3.6 19.6 3.6 22.4 9.6 1.6 9.6; O 4.2 9.8 2.6; O 9.4 9.8 2.6; O 14.6 9.8 2.6; O 19.8 9.8 2.6; R 3.6 13.6 16.8 7.8; -R 6 15 5.4 6.4; -R 13.2 15 4.8 3.6",
        .fair: "O 12 10.4 8.8; -O 12 10.4 7; S 1.2 12 2 12 18.8; S 1.2 3.6 10.4 20.4 10.4; S 1.2 6 4.4 18 16.4; S 1.2 18 4.4 6 16.4; S 1.9 12 10.4 7 22.4; S 1.9 12 10.4 17 22.4",
        .water: "W 1.9 7.4; W 1.9 12.4; W 1.9 17.4",
        .fish: "E 1.6 6 16.4 12; P 15 12 22.6 6.4 20.6 12 22.6 17.6; -O 6 10.8 1.2; -A 1.1 5 12 6 -44 44",
    ]
    private static let cache = NSCache<NSString, UIImage>()

    /// The bare sign.
    static func image(_ kind: CityPlace.Kind, _ side: CGFloat, _ colour: UIColor) -> UIImage {
        let key = "\(kind.rawValue) \(side) \(colour)" as NSString
        if let hit = cache.object(forKey: key) { return hit }
        let i = UIGraphicsImageRenderer(size: CGSize(width: side, height: side), format: crisp).image { draw(kind, in: CGRect(x: 0, y: 0, width: side, height: side), colour, $0.cgContext) }
        cache.setObject(i, forKey: key)
        return i
    }
    /// The sign on a dark disc, as the small map shows it.
    static func medal(_ kind: CityPlace.Kind, _ side: CGFloat) -> UIImage {
        UIGraphicsImageRenderer(size: CGSize(width: side, height: side), format: crisp).image { r in
            let c = r.cgContext, box = CGRect(x: 0, y: 0, width: side, height: side).insetBy(dx: 0.5, dy: 0.5)
            c.setFillColor(UIColor(red: 0.04, green: 0.055, blue: 0.09, alpha: 0.92).cgColor); c.fillEllipse(in: box)
            c.setStrokeColor(CityInk.cream.withAlphaComponent(0.55).cgColor); c.setLineWidth(0.7); c.strokeEllipse(in: box)
            let k = side * 0.62
            c.draw(image(kind, k, CityInk.cream).cgImage!, in: CGRect(x: (side - k) / 2, y: (side - k) / 2, width: k, height: k), flipped: side)
        }
    }
    static let crisp: UIGraphicsImageRendererFormat = { let f = UIGraphicsImageRendererFormat(); f.scale = 3; f.opaque = false; return f }()

    private static func draw(_ kind: CityPlace.Kind, in box: CGRect, _ colour: UIColor, _ c: CGContext) {
        c.saveGState()
        c.translateBy(x: box.minX, y: box.minY); c.scaleBy(x: box.width / 24, y: box.height / 24)
        c.setFillColor(colour.cgColor); c.setStrokeColor(colour.cgColor); c.setLineCap(.round); c.setLineJoin(.round)
        for part in (art[kind] ?? "").components(separatedBy: "; ") {
            let rub = part.hasPrefix("-"), words = (rub ? String(part.dropFirst()) : part).split(separator: " "), n = words.dropFirst().compactMap { Double($0) }.map { CGFloat($0) }
            c.setBlendMode(rub ? .clear : .normal)
            func path(_ v: ArraySlice<CGFloat>) { let v = Array(v); c.move(to: CGPoint(x: v[0], y: v[1])); for i in stride(from: 2, to: v.count, by: 2) { c.addLine(to: CGPoint(x: v[i], y: v[i + 1])) } }
            switch words[0] {
            case "R": c.fill(CGRect(x: n[0], y: n[1], width: n[2], height: n[3]))
            case "B": c.addPath(CGPath(roundedRect: CGRect(x: n[0], y: n[1], width: n[2], height: n[3]), cornerWidth: n[4], cornerHeight: n[4], transform: nil)); c.fillPath()
            case "O": c.fillEllipse(in: CGRect(x: n[0] - n[2], y: n[1] - n[2], width: 2 * n[2], height: 2 * n[2]))
            case "E": c.fillEllipse(in: CGRect(x: n[0], y: n[1], width: n[2], height: n[3]))
            case "P": path(n[...]); c.closePath(); c.fillPath()
            case "S": c.setLineWidth(n[0]); path(n[1...]); c.strokePath()
            case "A": c.setLineWidth(n[0]); c.addArc(center: CGPoint(x: n[1], y: n[2]), radius: n[3], startAngle: n[4] * .pi / 180, endAngle: n[5] * .pi / 180, clockwise: false); c.strokePath()
            case "W": c.setLineWidth(n[0]); path((0...40).flatMap { i -> [CGFloat] in let x = 2.5 + CGFloat(i) * 0.475; return [x, n[1] + 1.5 * sin(x * 1.0)] }[...]); c.strokePath()
            default: break
            }
        }
        c.restoreGState()
    }
}
private extension CGContext {
    /// A picture the right way up in a context whose y runs down.
    func draw(_ i: CGImage, in r: CGRect, flipped height: CGFloat) { saveGState(); translateBy(x: 0, y: height); scaleBy(x: 1, y: -1); draw(i, in: CGRect(x: r.minX, y: height - r.maxY, width: r.width, height: r.height)); restoreGState() }
}

/// `Ink`, for layers.
enum CityInk {
    static let cream = UIColor(red: 0.937, green: 0.882, blue: 0.776, alpha: 1), amber = UIColor(red: 0.890, green: 0.659, blue: 0.341, alpha: 1)
    static let soft = UIColor(red: 0.725, green: 0.671, blue: 0.651, alpha: 1), rust = UIColor(red: 0.878, green: 0.541, blue: 0.408, alpha: 1), night = UIColor(red: 0.027, green: 0.024, blue: 0.035, alpha: 1)

    /// You: a blunt arrow pointing up.
    static func arrow(_ side: CGFloat) -> UIImage {
        UIGraphicsImageRenderer(size: CGSize(width: side, height: side), format: CityGlyph.crisp).image { r in
            let c = r.cgContext, u = side / 24
            c.setShadow(offset: .zero, blur: 3 * u, color: UIColor.black.withAlphaComponent(0.8).cgColor)
            c.move(to: CGPoint(x: 12 * u, y: 2.4 * u)); c.addLine(to: CGPoint(x: 20 * u, y: 20.6 * u)); c.addQuadCurve(to: CGPoint(x: 4 * u, y: 20.6 * u), control: CGPoint(x: 12 * u, y: 13.6 * u)); c.closePath()
            let p = c.path!
            c.setLineJoin(.round); c.setLineWidth(3.4 * u); c.setStrokeColor(night.cgColor); c.strokePath()
            c.setShadow(offset: .zero, blur: 0, color: nil)
            c.addPath(p); c.setFillColor(UIColor(red: 1, green: 0.965, blue: 0.89, alpha: 1).cgColor); c.fillPath()
        }
    }
    /// Where you are going. Its point is at the bottom middle.
    static func pin(_ height: CGFloat) -> UIImage {
        let w = height * 0.76
        return UIGraphicsImageRenderer(size: CGSize(width: w, height: height), format: CityGlyph.crisp).image { r in
            let c = r.cgContext, R = w / 2 - 1.2, m = CGPoint(x: w / 2, y: R + 1.2)
            c.addArc(center: m, radius: R, startAngle: .pi * 0.84, endAngle: .pi * 0.16, clockwise: false)
            c.addQuadCurve(to: CGPoint(x: w / 2, y: height - 1.4), control: CGPoint(x: w / 2 + R * 0.42, y: height * 0.76))
            c.addQuadCurve(to: CGPoint(x: m.x + R * cos(.pi * 0.84), y: m.y + R * sin(.pi * 0.84)), control: CGPoint(x: w / 2 - R * 0.42, y: height * 0.76)); c.closePath()
            c.setLineJoin(.round); c.setLineWidth(1.8); c.setFillColor(amber.cgColor); c.setStrokeColor(night.cgColor); c.drawPath(using: .fillStroke)
            c.setFillColor(night.cgColor); c.fillEllipse(in: CGRect(x: m.x - R * 0.36, y: m.y - R * 0.36, width: R * 0.72, height: R * 0.72))
        }
    }
}

// MARK: - The small map

/// The round map in the corner. Layers only: one picture that slides, turns and grows under a round window. Call `update` once a frame.
final class MiniMap: UIView {
    static let side: CGFloat = 112
    var northUp = false { didSet { if northUp != oldValue { fresh = true } } }
    var onTap: (() -> Void)?
    /// The street you are on, for VoiceOver.
    var road = ""
    /// Where your car stands while you are out of it.
    var car: SIMD2<Float>? { didSet { if car != oldValue { fresh = true } } }

    private let dial = CALayer(), world = CALayer(), sheet = CALayer(), casing = CAShapeLayer(), line = CAShapeLayer(), rim = CAShapeLayer(), shade = CALayer()
    private let me = CALayer(), pin = CALayer(), far = CALayer(), north = CALayer(), auto = CALayer()
    private var marks: [(place: CityPlace, layer: CALayer)] = []
    private var span: Float = 90, wrote: CGFloat = 0, now = 0.0, fresh = true
    private var last = (p: SIMD2<Float>(repeating: .infinity), h: Float.infinity, span: Float(0)), drawn: [SIMD2<Float>] = [], cut: Float = -1, target: String?, heading: Float = 0

    init(places: [CityPlace] = CityPlace.all) {
        super.init(frame: CGRect(x: 0, y: 0, width: Self.side, height: Self.side))
        let k = traitCollection.displayScale, R = Self.side / 2
        shade.frame = bounds; shade.shadowPath = CGPath(ellipseIn: bounds, transform: nil); shade.shadowColor = UIColor.black.cgColor; shade.shadowOpacity = 0.55; shade.shadowRadius = 9; shade.shadowOffset = CGSize(width: 0, height: 2)
        layer.addSublayer(shade)
        dial.frame = bounds; dial.cornerRadius = R; dial.masksToBounds = true; dial.backgroundColor = MapSheet.sea.cgColor
        layer.addSublayer(dial)
        world.anchorPoint = .zero; world.bounds = CGRect(origin: .zero, size: MapSheet.clean.size); world.position = .zero
        sheet.frame = world.bounds; sheet.minificationFilter = .trilinear; sheet.magnificationFilter = .linear
        world.addSublayer(sheet)
        for (l, c) in [(casing, MapSheet.sea.withAlphaComponent(0.9)), (line, CityInk.amber)] {
            l.frame = world.bounds; l.fillColor = nil; l.strokeColor = c.cgColor; l.lineJoin = .round; l.lineCap = .round
            world.addSublayer(l)
        }
        dial.addSublayer(world)
        for p in places where p.landmark {
            let l = CALayer(), i = CityGlyph.medal(p.kind, 17)
            l.contents = i.cgImage; l.contentsScale = 3; l.bounds.size = i.size; l.opacity = 0
            dial.addSublayer(l); marks.append((p, l))
        }
        func put(_ l: CALayer, _ i: UIImage, _ on: CALayer) { l.contents = i.cgImage; l.contentsScale = 3; l.bounds.size = i.size; on.addSublayer(l) }
        put(me, CityInk.arrow(20), dial)
        rim.path = CGPath(ellipseIn: bounds.insetBy(dx: 0.5, dy: 0.5), transform: nil); rim.fillColor = nil; rim.strokeColor = CityInk.cream.withAlphaComponent(0.42).cgColor; rim.lineWidth = 1
        rim.contentsScale = k
        registerForTraitChanges([UITraitDisplayScale.self]) { (self: MiniMap, _) in self.rim.contentsScale = self.traitCollection.displayScale }
        layer.addSublayer(rim)
        put(north, Self.letter(), layer)
        put(auto, Self.wheels(), layer); auto.isHidden = true
        put(pin, CityInk.pin(23), layer); pin.anchorPoint = CGPoint(x: 0.5, y: 0.96)
        put(far, Self.pip(), layer)
        pin.isHidden = true; far.isHidden = true
        MapSheet.clean.load { [weak self] i in
            guard let self else { return }
            CATransaction.begin(); CATransaction.setDisableActions(true); self.sheet.contents = i; CATransaction.commit()
        }
        addGestureRecognizer(UITapGestureRecognizer(target: self, action: #selector(tapped)))
        isAccessibilityElement = true; accessibilityLabel = "Map"; accessibilityTraits = .button; accessibilityHint = "Opens the full map"
    }
    required init?(coder: NSCoder) { fatalError() }
    override var intrinsicContentSize: CGSize { CGSize(width: Self.side, height: Self.side) }
    @objc private func tapped() { onTap?() }
    override func accessibilityActivate() -> Bool { onTap?(); return onTap != nil }
    override var accessibilityValue: String? {
        get { "Facing \(CityWords.compass(heading))" + (road.isEmpty ? "" : ", \(road)") + (target.flatMap { CityPlace.named($0) }.map { ", going to \($0.name)" } ?? "") + (car.map { c in
            let d = c - last.p, m = simd_length(d)
            return m < 4 ? ", your car is here" : ", your car is \(CityWords.spoken(m, miles: CityChoices.now.miles)) \(CityWords.compass(atan2(d.x, d.y)))"
        } ?? "") }
        set { }
    }

    /// Where you are, which way you face (yaw), how fast (m/s), the way there and where it ends. `done`: metres of the route already driven.
    func update(position p: SIMD2<Float>, heading h: Float, speed: Float, route: CityRoute?, done: Float = 0, destination: CityPlace?) {
        heading = h
        let t = CACurrentMediaTime(), dt = now == 0 || fresh ? 1 : Float(min(0.1, t - now))
        now = t
        // Further ahead the faster you go. A standing car sees 90 metres, a fast one 190.
        let want: Float = 90 + 100 * simd_smoothstep(3, 20, abs(speed))
        span += (want - span) * (fresh ? 1 : 1 - exp(-dt * 1.4))
        let route = destination == nil ? nil : route
        let moved = simd_distance(p, last.p) > 0.03 || abs(h - last.h) > 0.002 || abs(span - last.span) > 0.05
        guard moved || fresh || target != destination?.id || (route?.points ?? []) != drawn || abs(done - cut) > 1.5 else { return }
        last = (p, h, span)
        CATransaction.begin(); CATransaction.setDisableActions(true)
        defer { CATransaction.commit(); fresh = false }

        let R = Self.side / 2, k = Self.side / CGFloat(span), turn = northUp ? 0 : CGFloat(-h)
        // Turning with you, you stand below the middle: what matters is in front.
        let mid = CGPoint(x: R, y: R + (northUp ? 0 : R * CGFloat(0.16 + 0.2 * simd_smoothstep(3, 18, abs(speed)))))
        let q = MapSheet.clean.at(p)
        world.setAffineTransform(CGAffineTransform(translationX: mid.x, y: mid.y).rotated(by: turn).scaledBy(x: k, y: k).translatedBy(x: -q.x, y: -q.y))
        me.position = mid
        me.setAffineTransform(CGAffineTransform(rotationAngle: northUp ? CGFloat(h) : 0))
        let (s, c) = (sin(turn), cos(turn))
        func place(_ a: SIMD2<Float>) -> CGPoint { let x = CGFloat(a.x - p.x) * k, y = CGFloat(p.y - a.y) * k; return CGPoint(x: mid.x + x * c - y * s, y: mid.y + x * s + y * c) }
        func reach(_ a: CGPoint) -> CGFloat { hypot(a.x - R, a.y - R) }

        if (route?.points ?? []) != drawn {
            drawn = route?.points ?? []; cut = -1
            let path = CGMutablePath()
            if drawn.count > 1 { path.addLines(between: drawn.map(MapSheet.clean.at)) }
            line.path = path; casing.path = path
        }
        if let route, abs(done - cut) > 1.5 || cut < 0 { cut = done; let f = CGFloat(done / max(1, route.length)); line.strokeStart = f; casing.strokeStart = f }
        if abs(k - wrote) > k * 0.02 { wrote = k; line.lineWidth = 4 / k; casing.lineWidth = 7 / k }

        let nose = CGPoint(x: mid.x, y: mid.y)
        for (m, l) in marks {
            let a = place(m.at), d = reach(a)
            l.position = a
            l.opacity = m.id == destination?.id || d > R + 9 ? 0 : Float(min(1, max(0, (hypot(a.x - nose.x, a.y - nose.y) - 13) / 8)))
        }
        target = destination?.id
        defer { if !far.isHidden { for (_, l) in marks where hypot(l.position.x - far.position.x, l.position.y - far.position.y) < 17 { l.opacity = 0 } } }
        if let destination {
            let a = place(destination.at), d = reach(a), out = d > R - 9
            pin.isHidden = out; far.isHidden = !out
            if out {
                // At the rim, on the line from you to it.
                far.position = CGPoint(x: R + (a.x - R) / d * (R - 1), y: R + (a.y - R) / d * (R - 1))
                far.setAffineTransform(CGAffineTransform(rotationAngle: atan2(a.y - R, a.x - R) + .pi / 2))
            } else { pin.position = a }
        } else { pin.isHidden = true; far.isHidden = true }
        auto.isHidden = car == nil
        if let car {
            // At the rim when it is farther off than the map shows, so there is always a way back to it.
            let a = place(car), d = reach(a)
            auto.position = d > R - 4 ? CGPoint(x: R + (a.x - R) / d * (R - 4), y: R + (a.y - R) / d * (R - 4)) : a
            auto.opacity = Float(min(1, max(0, (hypot(a.x - nose.x, a.y - nose.y) - 7) / 6)))
            for (_, l) in marks where hypot(l.position.x - auto.position.x, l.position.y - auto.position.y) < 17 { l.opacity = 0 }
        }
        north.position = CGPoint(x: R + sin(turn) * (R - 1), y: R - cos(turn) * (R - 1))
        north.opacity = !far.isHidden && hypot(far.position.x - north.position.x, far.position.y - north.position.y) < 17 || !auto.isHidden && hypot(auto.position.x - north.position.x, auto.position.y - north.position.y) < 17 ? 0 : 1
    }

    /// Your own car: cream with a dark car in it, the other way round from the places.
    private static func wheels() -> UIImage {
        UIGraphicsImageRenderer(size: CGSize(width: 20, height: 20), format: CityGlyph.crisp).image { r in
            let c = r.cgContext
            c.setFillColor(CityInk.night.cgColor); c.fillEllipse(in: CGRect(x: 0, y: 0, width: 20, height: 20))
            c.setFillColor(CityInk.cream.cgColor); c.fillEllipse(in: CGRect(x: 1.5, y: 1.5, width: 17, height: 17))
            guard let i = UIImage(systemName: "car.side.fill", withConfiguration: UIImage.SymbolConfiguration(pointSize: 9, weight: .bold))?.withTintColor(CityInk.night, renderingMode: .alwaysOriginal) else { return }
            i.draw(at: CGPoint(x: (20 - i.size.width) / 2, y: (20 - i.size.height) / 2))
        }
    }

    private static func letter() -> UIImage {
        UIGraphicsImageRenderer(size: CGSize(width: 15, height: 15), format: CityGlyph.crisp).image { r in
            r.cgContext.setFillColor(UIColor(red: 0.04, green: 0.055, blue: 0.09, alpha: 0.95).cgColor); r.cgContext.fillEllipse(in: CGRect(x: 0, y: 0, width: 15, height: 15))
            let s = NSAttributedString(string: "N", attributes: [.font: UIFont.systemFont(ofSize: 9.5, weight: .bold), .foregroundColor: CityInk.cream]), z = s.size()
            s.draw(at: CGPoint(x: (15 - z.width) / 2, y: (15 - z.height) / 2))
        }
    }
    /// The pin seen from too far away: a bead with a point that looks outward.
    private static func pip() -> UIImage {
        UIGraphicsImageRenderer(size: CGSize(width: 18, height: 24), format: CityGlyph.crisp).image { r in
            let c = r.cgContext
            c.move(to: CGPoint(x: 9, y: 0.8)); c.addLine(to: CGPoint(x: 13.8, y: 8)); c.addArc(center: CGPoint(x: 9, y: 12), radius: 6.2, startAngle: -0.69, endAngle: .pi + 0.69, clockwise: false); c.closePath()
            c.setLineJoin(.round); c.setLineWidth(1.6); c.setFillColor(CityInk.amber.cgColor); c.setStrokeColor(CityInk.night.cgColor); c.drawPath(using: .fillStroke)
        }
    }
}

// MARK: - The big map

/// The whole sheet, unfolded. Show it over the picture; the game may go on or wait behind it.
struct CityMap: View {
    let streets: CityStreets
    var places = CityPlace.all
    let position: SIMD2<Float>, heading: Float
    /// Places that have been reached before: these can be gone to at once.
    var visited: Set<String> = []
    var destination: CityPlace?
    /// Pass the place to be guided to, or nil to stop.
    let choose: (CityPlace?) -> Void
    let travel: (CityPlace) -> Void
    let close: () -> Void
    /// Opens with this place's card up.
    var looking: CityPlace?

    @AppStorage(CityChoices.milesKey) private var miles = true
    @State private var shown: CityPlace?
    @State private var way: CityRoute?
    @State private var began = false
    @Environment(\.accessibilityReduceMotion) private var still
    @Environment(\.dynamicTypeSize) private var type

    var body: some View {
        GeometryReader { box in
            let wide = box.size.width > box.size.height
            let edge = wide ? max(4, 20 - box.safeAreaInsets.trailing) : 20
            let layout = wide ? AnyLayout(HStackLayout(spacing: 0)) : AnyLayout(VStackLayout(spacing: 0))
            layout {
                MapTable(places: places, visited: visited, position: position, heading: heading, shown: shown, route: way, still: still) { p in show(p) }
                    .ignoresSafeArea(edges: wide ? [.top, .bottom, .leading] : [.top, .horizontal])
                    .overlay(alignment: wide ? .topLeading : .topTrailing) { shut.padding(.horizontal, 18).padding(.top, 10) }
                panel(edge)
                    .frame(width: wide ? min(max(300, box.size.width * 0.38), 380) : nil, height: wide ? nil : box.size.height * (type.isAccessibilitySize ? 0.58 : shown == nil ? 0.46 : 0.36))
                    .frame(maxWidth: wide ? nil : .infinity)
                    .background(Ink.black.ignoresSafeArea())
                    .overlay(alignment: wide ? .leading : .top) { Rectangle().fill(Ink.line).frame(width: wide ? 1 : nil, height: wide ? nil : 1).ignoresSafeArea() }
            }
        }
        .background(Color(uiColor: MapSheet.sea).ignoresSafeArea())
        .onAppear { guard !began else { return }; began = true; if let p = looking ?? destination { shown = p; way = route(p) } }
        .accessibilityAction(.escape, close)
    }

    private func route(_ p: CityPlace) -> CityRoute? { streets.route(from: position, heading: heading, to: p.at) }
    private func show(_ p: CityPlace?) {
        withAnimation(still ? nil : .easeInOut(duration: 0.28)) { shown = p; way = (p ?? destination).flatMap(route) }
        if let p { UIAccessibility.post(notification: .announcement, argument: p.name) }
    }

    private var shut: some View {
        Button(action: close) {
            Image(systemName: "xmark").font(.system(size: 18, weight: .medium)).foregroundStyle(Ink.cream.opacity(0.92)).frame(width: 50, height: 50).background(.black.opacity(0.5), in: Circle())
        }
        .accessibilityLabel("Fold the map away")
    }

    @ViewBuilder private func panel(_ edge: CGFloat) -> some View {
        if let p = shown { card(p, edge).transition(.opacity) } else { list(edge).transition(.opacity) }
    }

    private func list(_ edge: CGFloat) -> some View {
        ScrollView {
            LazyVStack(spacing: 0) {
                ForEach(places) { p in
                    Button { show(p) } label: { row(p, edge) }.buttonStyle(Press())
                    if p != places.last { Rectangle().fill(Ink.line.opacity(0.7)).frame(height: 1).padding(.leading, type.isAccessibilitySize ? 20 : 68) }
                }
            }
            .padding(.vertical, 6)
        }
        .accessibilityLabel("Places")
    }
    private func row(_ p: CityPlace, _ edge: CGFloat) -> some View {
        HStack(spacing: 14) {
            if !type.isAccessibilitySize {
                Image(uiImage: CityGlyph.image(p.kind, 24, p == destination ? CityInk.amber : CityInk.cream)).frame(width: 34).opacity(visited.contains(p.id) || p == destination ? 1 : 0.62)
            }
            VStack(alignment: .leading, spacing: 1) {
                Text(p.name).font(.serif(22, .title3)).foregroundStyle(p == destination ? Ink.amber : Ink.cream)
                Text(p.line).font(.footnote).foregroundStyle(Ink.soft).multilineTextAlignment(.leading).fixedSize(horizontal: false, vertical: true)
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            Text(far(p)).font(.footnote.monospacedDigit()).foregroundStyle(Ink.soft).fixedSize()
        }
        .padding(.leading, 20).padding(.trailing, edge).padding(.vertical, 9).frame(minHeight: 58).contentShape(Rectangle())
        .accessibilityElement(children: .ignore)
        .accessibilityLabel("\(p.name). \(p.line)")
        .accessibilityValue(CityWords.spoken(simd_distance(position, p.at), miles: miles) + " away" + (p == destination ? ", you are going there" : "") + (visited.contains(p.id) ? ", been there" : ""))
        .accessibilityAddTraits(.isButton)
    }
    private func far(_ p: CityPlace) -> String { let d = simd_distance(position, p.at); return d < 22 ? "here" : CityWords.distance(d, miles: miles) }

    private func card(_ p: CityPlace, _ edge: CGFloat) -> some View {
        let here = simd_distance(position, p.at) < 22
        return ScrollView {
            VStack(alignment: .leading, spacing: 0) {
                Button { show(nil) } label: {
                    HStack(spacing: 5) { Image(systemName: "chevron.left").font(.system(size: 15, weight: .semibold)); Text("Places").font(.body) }
                        .foregroundStyle(Ink.amber).frame(minWidth: 44, minHeight: 44, alignment: .leading).contentShape(Rectangle())
                }
                .buttonStyle(Press())
                HStack(alignment: .firstTextBaseline, spacing: 12) {
                    Text(p.name).font(.serif(33, .title)).foregroundStyle(Ink.cream).fixedSize(horizontal: false, vertical: true)
                    Spacer(minLength: 0)
                    if !type.isAccessibilitySize { Image(uiImage: CityGlyph.image(p.kind, 28, CityInk.cream)).alignmentGuide(.firstTextBaseline) { $0[.bottom] - 3 }.opacity(0.85).accessibilityHidden(true) }
                }
                .accessibilityAddTraits(.isHeader)
                Text(p.line).font(.body).foregroundStyle(Ink.cream.opacity(0.85)).fixedSize(horizontal: false, vertical: true).padding(.top, 2)
                Text(here ? "You are here." : way.map { "\(CityWords.distance($0.length, miles: miles)), \(CityWords.drive($0.seconds))" } ?? "No road goes there.")
                    .font(.subheadline.monospacedDigit()).foregroundStyle(Ink.soft).padding(.top, 8).fixedSize(horizontal: false, vertical: true)
                if !here {
                    // Side by side where both fit on one line, one under the other where they don't.
                    ViewThatFits(in: .horizontal) {
                        HStack(spacing: 10) { buttons(p, fixed: true) }
                        VStack(spacing: 10) { buttons(p, fixed: false) }
                    }
                    .padding(.top, 16)
                }
            }
            .padding(.leading, 20).padding(.trailing, edge).padding(.top, 2).padding(.bottom, 14).frame(maxWidth: 560, alignment: .leading).frame(maxWidth: .infinity)
        }
        .scrollBounceBehavior(.basedOnSize)
    }
    @ViewBuilder private func buttons(_ p: CityPlace, fixed: Bool) -> some View {
        if p == destination { big("Stop guiding me", false, fixed) { choose(nil); show(nil) } }
        else { big("Show me the way", true, fixed) { choose(p); close() } }
        if visited.contains(p.id) { big("Go there now", false, fixed) { travel(p) } }
    }
    private func big(_ words: String, _ bright: Bool, _ fixed: Bool, _ go: @escaping () -> Void) -> some View {
        Button(action: go) {
            Text(words).font(.system(.body, weight: .semibold)).multilineTextAlignment(.center).fixedSize(horizontal: fixed, vertical: true).padding(.horizontal, 10).padding(.vertical, 6)
                .frame(maxWidth: .infinity, minHeight: 52).foregroundStyle(bright ? Ink.black : Ink.cream)
                .background(bright ? Ink.cream : Ink.raised, in: RoundedRectangle(cornerRadius: 14))
        }
        .buttonStyle(Press())
    }
}

/// The sheet on its table: drag it, pinch it, tap a place.
private struct MapTable: UIViewRepresentable {
    let places: [CityPlace], visited: Set<String>, position: SIMD2<Float>, heading: Float, shown: CityPlace?, route: CityRoute?, still: Bool, tap: (CityPlace?) -> Void
    func makeUIView(context: Context) -> Table { Table(places, visited) }
    func updateUIView(_ v: Table, context: Context) {
        v.tap = tap; v.still = still
        v.me = (position, heading)
        v.set(shown, route)
    }

    final class Table: UIScrollView, UIScrollViewDelegate {
        var tap: ((CityPlace?) -> Void)?, still = false
        var me = (at: SIMD2<Float>(), heading: Float(0)) { didSet { arrow.transform = CGAffineTransform(rotationAngle: CGFloat(me.heading)); arrange() } }
        private let paper = UIImageView(), casing = CAShapeLayer(), line = CAShapeLayer(), steps = CAShapeLayer(), arrow = UIImageView(image: CityInk.arrow(30)), halo = UIView(), pin = UIImageView(image: CityInk.pin(38))
        private var dots: [(place: CityPlace, view: Dot)] = [], shown: CityPlace?, route: CityRoute?, looked = CGSize.zero
        private let U: CGFloat = 2                                          // points a metre at zoom 1

        init(_ places: [CityPlace], _ visited: Set<String>) {
            super.init(frame: .zero)
            backgroundColor = MapSheet.sea; delegate = self
            showsHorizontalScrollIndicator = false; showsVerticalScrollIndicator = false; contentInsetAdjustmentBehavior = .never; decelerationRate = .init(rawValue: 0.994)
            paper.frame = CGRect(x: 0, y: 0, width: MapSheet.full.size.width * U, height: MapSheet.full.size.height * U)
            paper.layer.minificationFilter = .trilinear
            paper.isAccessibilityElement = true; paper.accessibilityLabel = "Map of the city"; paper.accessibilityTraits = .image
            addSubview(paper); contentSize = paper.bounds.size
            for (l, c, w) in [(casing, CityInk.night.withAlphaComponent(0.85), 9.0), (line, CityInk.amber, 5.0)] {
                l.fillColor = nil; l.strokeColor = c.cgColor; l.lineWidth = w; l.lineJoin = .round; l.lineCap = .round; paper.layer.addSublayer(l)
            }
            steps.fillColor = nil; steps.strokeColor = CityInk.amber.cgColor; steps.lineCap = .round; paper.layer.addSublayer(steps)
            for p in places {
                let d = Dot(p, visited.contains(p.id)); d.addAction(UIAction { [weak self] _ in self?.tap?(p) }, for: .touchUpInside)
                addSubview(d); dots.append((p, d))
            }
            halo.frame.size = CGSize(width: 46, height: 46); halo.layer.cornerRadius = 23; halo.backgroundColor = CityInk.cream.withAlphaComponent(0.16); halo.isUserInteractionEnabled = false
            addSubview(halo); addSubview(arrow); addSubview(pin)
            arrow.isAccessibilityElement = true; arrow.accessibilityLabel = "You are here"
            pin.layer.anchorPoint = CGPoint(x: 0.5, y: 0.96); pin.isHidden = true; pin.isUserInteractionEnabled = false
            MapSheet.full.load { [weak self] i in self?.paper.image = i.map { UIImage(cgImage: $0) } }
            let twice = UITapGestureRecognizer(target: self, action: #selector(closer)); twice.numberOfTapsRequired = 2; addGestureRecognizer(twice)
        }
        required init?(coder: NSCoder) { fatalError() }

        func set(_ p: CityPlace?, _ r: CityRoute?) {
            guard p != shown || r != route else { return }
            let first = shown == nil && route == nil
            shown = p; route = r
            let path = CGMutablePath()
            if let r, r.points.count > 1 { path.addLines(between: r.points.map { a in let q = MapSheet.full.at(a); return CGPoint(x: q.x * U, y: q.y * U) }) }
            line.path = path; casing.path = path
            let foot = CGMutablePath()
            if let p, let r { for (a, b) in [(me.at, r.points.first!), (r.points.last!, p.at)] where simd_distance(a, b) > 5 { foot.addLines(between: [a, b].map { let q = MapSheet.full.at($0); return CGPoint(x: q.x * U, y: q.y * U) }) } }
            steps.path = foot
            if !still, r != nil, window != nil { let a = CABasicAnimation(keyPath: "strokeEnd"); a.fromValue = 0; a.duration = 0.55; a.timingFunction = .init(name: .easeOut); line.add(a, forKey: "go"); casing.add(a, forKey: "go") }
            arrange()
            // The room for the map changes with the card, so look after it has settled.
            if p != nil { DispatchQueue.main.async { self.setNeedsLayout(); self.layoutIfNeeded(); self.frame(first ? false : !self.still) } }
        }
        override func layoutSubviews() {
            super.layoutSubviews()
            guard bounds.width > 1, looked != bounds.size else { return }
            let first = looked == .zero, mid = CGPoint(x: (contentOffset.x + looked.width / 2) / zoomScale, y: (contentOffset.y + looked.height / 2) / zoomScale)
            looked = bounds.size
            minimumZoomScale = min(bounds.width / paper.bounds.width, bounds.height / paper.bounds.height); maximumZoomScale = 2
            if first { zoomScale = max(minimumZoomScale, 0.82); let q = MapSheet.full.at(me.at); centre(CGPoint(x: q.x * U, y: q.y * U), false); if shown != nil { frame(false) } }
            else if shown != nil { frame(false) } else { centre(mid, false) }
            arrange()
        }
        private func centre(_ p: CGPoint, _ slow: Bool) {
            let w = contentSize.width, h = contentSize.height
            setContentOffset(CGPoint(x: min(max(0, p.x * zoomScale - bounds.width / 2), max(0, w - bounds.width)), y: min(max(0, p.y * zoomScale - bounds.height / 2), max(0, h - bounds.height))), animated: slow)
        }
        /// You, the place and the whole way between, with some air.
        private func frame(_ slow: Bool) {
            guard let shown, bounds.width > 1 else { return }
            var r = CGRect.null
            for a in [me.at, shown.at] + (route?.points ?? []) { let q = MapSheet.full.at(a); r = r.union(CGRect(x: q.x * U, y: q.y * U, width: 0.1, height: 0.1)) }
            let z = min(1.15, max(minimumZoomScale, min((bounds.width - 110) / max(r.width, 1), (bounds.height - 150) / max(r.height, 1))))
            let go = { self.zoomScale = z; self.centre(CGPoint(x: r.midX, y: r.midY - 14 / z), false); self.arrange() }
            if slow { UIView.animate(withDuration: 0.45, delay: 0, options: [.curveEaseInOut, .allowUserInteraction], animations: go) } else { go() }
        }
        private func arrange() {
            let z = zoomScale
            // Smaller than the table: lie in the middle of it.
            let gap = CGPoint(x: max(0, (bounds.width - contentSize.width) / 2), y: max(0, (bounds.height - contentSize.height) / 2))
            contentInset = UIEdgeInsets(top: gap.y, left: gap.x, bottom: gap.y, right: gap.x)
            func at(_ p: SIMD2<Float>) -> CGPoint { let q = MapSheet.full.at(p); return CGPoint(x: q.x * U * z, y: q.y * U * z) }
            for (p, v) in dots { v.center = at(p.at); v.isHidden = p == shown; v.scale = min(1, max(0.62, 0.45 + 0.7 * z)) }
            arrow.center = at(me.at); halo.center = arrow.center
            pin.isHidden = shown == nil
            if let shown { pin.layer.position = at(shown.at) }
            CATransaction.begin(); CATransaction.setDisableActions(true); line.lineWidth = 4.5 / z; casing.lineWidth = 8 / z; steps.lineWidth = 3.4 / z; steps.lineDashPattern = [0.01, NSNumber(value: 6.5 / Double(z))]; CATransaction.commit()
        }
        func viewForZooming(in s: UIScrollView) -> UIView? { paper }
        func scrollViewDidZoom(_ s: UIScrollView) { arrange() }
        @objc private func closer(_ g: UITapGestureRecognizer) {
            let p = g.location(in: paper), z = zoomScale > 1.1 ? 0.6 : 1.4
            zoom(to: CGRect(x: p.x - bounds.width / z / 2, y: p.y - bounds.height / z / 2, width: bounds.width / z, height: bounds.height / z), animated: !still)
        }
    }

    /// A door you can go to. Solid when you have been there.
    private final class Dot: UIButton {
        init(_ p: CityPlace, _ been: Bool) {
            super.init(frame: CGRect(x: 0, y: 0, width: 44, height: 44))
            let l = CAShapeLayer(); l.path = CGPath(ellipseIn: CGRect(x: 15.5, y: 15.5, width: 13, height: 13), transform: nil)
            l.fillColor = (been ? CityInk.cream : CityInk.night).cgColor; l.strokeColor = (been ? CityInk.night : CityInk.cream).cgColor; l.lineWidth = 2.4
            l.shadowPath = l.path; l.shadowOpacity = 0.8; l.shadowRadius = 2; l.shadowOffset = .zero
            layer.addSublayer(l)
            accessibilityLabel = "\(p.name). \(p.line)"; accessibilityValue = been ? "Been there" : nil
        }
        required init?(coder: NSCoder) { fatalError() }
        /// The dot may shrink; the place to tap does not.
        var scale: CGFloat = 1 { didSet { if abs(scale - oldValue) > 0.01 { CATransaction.begin(); CATransaction.setDisableActions(true); layer.sublayers?.first?.setAffineTransform(CGAffineTransform(translationX: 22, y: 22).scaledBy(x: scale, y: scale).translatedBy(x: -22, y: -22)); CATransaction.commit() } } }
        override var isHighlighted: Bool { didSet { alpha = isHighlighted ? 0.5 : 1 } }
    }
}
