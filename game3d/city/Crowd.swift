import Foundation
import simd

/// What the people in the street have in mind: why they are out so late, whom they look at, what they do when something happens.
/// It gives orders to Traffic's walkers, which keep clear of everything by themselves, and says for Engine/Jules where eyes and heads turn. No drawing in here, no sound: `say` asks for a line.
final class Crowd {
    typealias P2 = SIMD2<Float>

    /// How many people, for the phone at hand. people: alive within about 105 m; near: whole and close at once. Off (people 0) leaves the walkers as they were.
    struct Level { var people = 24 }
    var level = Level() { didSet { settle() } }
    /// What the weather does at a place: 0 none, 1 the story's rain, 1.75 a downpour. The storm's own code fills it in; until then it is today's rain everywhere.
    struct Weather { var rain: Float = 1, wind: Float = 1, storm: Float = 0 }
    var weather: (P2) -> Weather = { _ in Weather() }
    /// The story is being told: fewer people, and nobody starts anything.
    var story = false { didSet { settle() } }
    /// Places where people keep away and keep quiet: round Sam, and whoever is with him.
    var hush: [P2] = []
    static let quiet: Float = 13

    enum Why: String { case walk, bus, shelter, look, smoke }            // on the way; waiting for the bus; under a roof; at something that happened; standing about
    enum Temper { case open, shy, wary }
    /// By who they are, p01 to p10.
    static let tempers: [Temper] = [.open, .open, .wary, .shy, .open, .shy, .wary, .open, .open, .shy]
    static let umbrella: Set<Int> = [0, 8]                               // p01 and p09 carry one
    /// A hood that is up does not turn with the head: those under one turn from the waist.
    static let hooded: Set<Int> = [2, 5, 6, 9]
    enum News { case horn, crash, thunder, flash }

    private struct Life {
        let id: Int, who: Int, temper: Temper
        var why = Why.walk, until: Float = 0, dice: Dice
        var gaze: P2?, gazeUp: Float = 0, gazeTill: Float = 0, rested: Float = 0      // what they look at now; until when; not again before
        var idle = SIMD2<Float>(), idleTill: Float = 0
        var seen: Float = 0, nodded: Float = -99, nod: Float = -1, glances = 0, stared: Float = 0, aside: Float = 0
        var pending: (at: P2, when: Float, stop: Float, news: News)?, halt: Float = 0, haltFace: P2?
        var been = Set<Int>(), mate = -1, used: [Int: Int] = [:], alarm: Float = 0, hurried = false, met: Float = -99, away = false, pushed = false, recoil: Float = 0, known = false, scared = false, soaked = false, shocked: Float = 0
        var look = SIMD2<Float>(), twist: Float = 0
    }
    private var lives: [Int: Life] = [:]
    let traffic: Traffic
    let talk = CrowdTalk()
    var shares: [Int: Float] = [:]                                       // how far the umbrella is held between two
    private let roof: (SIMD3<Float>) -> Bool
    private var covers: [Int: [Float]] = [:]                             // by pavement: where a roof is over the side by the houses
    private var clock: Float = 0, beeped: [Int: Float] = [:], banged: Float = -9, dice = Dice(4711), shown = Set<Int>()
    private struct Wreck { let id: Int, at: P2, since: Float; var visitors = Set<Int>() }
    private var wrecks: [Wreck] = []

    /// roof: is there something over this point?
    init(_ traffic: Traffic, roof: @escaping (SIMD3<Float>) -> Bool) { self.traffic = traffic; self.roof = roof; settle() }
    private func settle() {
        let on = level.people > 0
        traffic.minded = on; traffic.people = !on ? 16 : story ? min(14, level.people) : level.people; traffic.tries = on ? 5 : 1
    }
    var on: Bool { level.people > 0 }

    // MARK: what happened

    /// Something was heard: a horn, a crash, thunder. loud 0...1.
    func stir(_ at: P2, _ news: News, loud: Float = 1, from car: Int = -1) {
        guard on else { return }
        let reach: Float = news == .horn ? 26 : news == .crash ? 30 + 40 * loud : .infinity
        for (id, l) in lives {
            guard let w = traffic.walkers.first(where: { $0.id == id }) else { continue }
            var l = l; let p = P2(w.at.x, w.at.y), d = simd_distance(p, at)
            guard d < reach, l.pending == nil || news == .crash else { continue }
            if news == .horn { let n = l.used[car, default: 0]; l.used[car] = n + 1; lives[id] = l; if n > 1 || n == 1 && l.dice.roll() < 0.5 { continue } }          // the same horn again and again: they get used to it
            if news == .thunder || news == .flash, l.dice.roll() > 0.45 { continue }
            l.pending = (at, clock + 0.16 + (news == .horn || news == .crash ? min(d, 300) / 340 : 0) + l.dice.roll(0, 0.3), news == .crash && d < 26 ? l.dice.roll(1.6, 4.2) : news == .horn && d < 14 && l.dice.roll() < 0.45 ? l.dice.roll(1.1, 2.2) : 0, news); lives[id] = l
        }
    }

    // MARK: each picture

    struct Scene { var eye: SIMD3<Float>, look: P2, foot: P2?, pace: P2, car: P2, driving: Bool }
    func step(_ dt: Float, _ s: Scene) {
        guard on, dt > 0 else { return }
        clock += dt
        for a in traffic.autos {
            if a.horn, clock - (beeped[a.id] ?? -9) > 4 { beeped[a.id] = clock; stir(a.at, .horn, from: a.id) }
            if a.knock > 2.2, clock - banged > 0.8 { banged = clock; stir(a.at, .crash, loud: min(1, a.knock / 9)) }
            if a.wrecked, !wrecks.contains(where: { $0.id == a.id }) { wrecks.append(Wreck(id: a.id, at: a.at, since: clock)) }
        }
        if beeped.count > 60 { beeped = beeped.filter { clock - $0.value < 9 } }
        wrecks.removeAll { w in clock - w.since > 240 || !traffic.autos.contains { $0.id == w.id && simd_distance($0.at, w.at) < 8 } }
        let alive = Set(traffic.walkers.map(\.id)); if lives.count > alive.count { lives = lives.filter { alive.contains($0.key) } }
        for (i, w) in traffic.walkers.enumerated() {
            var l = lives[w.id] ?? born(w)
            traffic.order(i, think(&l, w, dt, s)); lives[w.id] = l
        }
        gather(s)
        voices(s); talk.forget(all: alive)
    }

    // MARK: talking

    /// Near Sam nobody is spoken to.
    /// Moving mouths. Off: without a voice they would look wrong, so it takes this and a recorded line. city/CrowdPoses.swift hands it on once Jules.Pose has a mouth: p.mouth = mouth(w.id)
    var lips = false
    func mouth(_ id: Int) -> Float { lips && talk.now?.voiced == true ? talk.open(id, clock) : 0 }
    private func hushed(_ p: P2) -> Bool { hush.contains { simd_distance($0, p) < Self.quiet } }
    /// Somebody was touched. true: they noticed.
    @discardableResult func touch(_ id: Int) -> Bool {
        guard on, var l = lives[id], let w = traffic.walkers.first(where: { $0.id == id }), !w.startled, !hushed(P2(w.at.x, w.at.y)) else { return false }
        let a = talk.touched(id, place: w.there && l.why == .bus || w.state == .bus ? .wait : w.there && l.why == .shelter ? .dry : .touch, clock)
        answer(&l, a); lives[id] = l; return a != .nothing
    }
    private func answer(_ l: inout Life, _ a: CrowdTalk.Answer) {
        guard a != .nothing else { return }
        l.known = true
        let long = a == .says ? max(0.9, (talk.now?.to ?? 0) - clock + 0.3) : a == .leaves ? 0.7 : 0.9                    // eyes on whom they talk to, to the end of the words
        if a == .says, let n = talk.now, n.walker == l.id, !CrowdTalk.going.contains(n.id), l.temper != .wary { l.halt = clock + long; l.haltFace = here }
        l.gaze = here; l.gazeUp = 0; l.gazeTill = clock + long; l.rested = l.gazeTill + 2.5; l.met = clock; l.pending = nil
        if a == .looks, l.nod == 0 || l.nod > 0.75 { l.nod = -0.2 }
        if a == .leaves { l.away = true; l.halt = 0; l.mate = -1; if l.why != .walk || traffic.walkers.first(where: { $0.id == l.id })?.there == true { trip(&l, near: here) } }
    }
    /// What nobody asked for: walked into, rained on, frightened.
    private func voices(_ s: Scene) {
        talk.step(clock)
        guard let me = s.foot ?? (s.driving ? s.car : nil) else { return }              // from the car only what a frightened one shouts
        if let n = talk.now, let w = traffic.walkers.first(where: { $0.id == n.walker }), hushed(P2(w.at.x, w.at.y)) { talk.stop() }
        for w in traffic.walkers {
            let v = P2(w.at.x, w.at.y) - me, d = simd_length(v); guard d < 9, var l = lives[w.id], !hushed(P2(w.at.x, w.at.y)) else { continue }
            let into = s.foot != nil && d < 0.60 && d > 0.01 && simd_dot(s.pace, v / d) > 0.5
            if into, !l.pushed { l.recoil = clock + 4; answer(&l, talk.bumped(w.id, clock)) }
            l.pushed = into || l.pushed && d < 0.8
            if w.startled, !l.scared { l.scared = true; onDone?("\(w.id) p\(l.who + 1) jumps back"); if talk.event(w.id, .car, clock) { l.met = clock } } else if !w.startled { l.scared = false }
            if l.hurried, !l.soaked { l.soaked = true; _ = talk.event(w.id, .rain, clock) } else if !l.hurried { l.soaked = false }
            if l.shocked > 0, clock > l.shocked { l.shocked = 0; _ = talk.event(w.id, .crash, clock) }
            lives[w.id] = l
        }
    }

    private func born(_ w: Walker) -> Life {
        var l = Life(id: w.id, who: (w.id % 10), temper: Self.tempers[w.id % 10], dice: Dice(UInt64(w.id) &* 7919 + 13))
        l.idle = SIMD2(0, 0.04)
        if w.state == .bus { l.why = .bus; return l }
        // One in six walks at the side of somebody with an umbrella who has nobody yet.
        if !story, !Self.umbrella.contains(l.who), let m = traffic.walkers.first(where: { o in Self.umbrella.contains(o.id % 10) && o.state == .walking && o.id != w.id && simd_distance(o.at, w.at) < 9 && !lives.values.contains { $0.mate == o.id } }) { l.mate = m.id; return l }
        if w.onPavement, !story, l.dice.roll() < 0.22, let c = cover(near: w, within: 14) { traffic.send(w.id, to: c.link, c.s); l.why = .shelter; l.until = clock + l.dice.roll(40, 140); return l }
        trip(&l, near: P2(w.at.x, w.at.y))
        return l
    }

    private var here = P2()
    /// Somewhere to go: across the streets where the player is, and on.
    private func trip(_ l: inout Life, near p: P2) {
        l.why = .walk; l.halt = 0; l.hurried = false
        for _ in 0..<6 {
            let g = p + P2(cos(l.dice.roll(0, 6.283)), sin(l.dice.roll(0, 6.283))) * l.dice.roll(60, 160)
            if let q = traffic.pavement(near: g), q.d < 30, simd_distance(g, p) > 20, traffic.send(l.id, to: q.link, simd_clamp(q.s, 3, max(3, traffic.paths.links[q.link].length - 3))) { return }
        }
    }

    /// Where one stands dry, by the houses.
    private func cover(near w: Walker, within r: Float) -> (link: Int, s: Float)? {
        let (link, s) = w.place, l = traffic.paths.links[link]; guard l.kind == .pavement, l.wall != 0 else { return nil }
        if covers[link] == nil {
            covers[link] = stride(from: Float(2.5), to: max(2.5, l.length - 2.5), by: 0.8).filter { s in
                let q = traffic.paths.place(link, s), n = P2(-sin(q.z), cos(q.z)) * l.wall
                return [Float(0.4), 0.9].allSatisfy { let p = P2(q.x, q.y) + n * $0; return roof(SIMD3(p.x, p.y, w.at.z + 1.9)) }
            }
        }
        let taken = traffic.walkers.filter { $0.place.link == link && $0.id != w.id && $0.there || $0.goal?.link == link }.map { $0.goal?.s ?? $0.place.s }
        return covers[link]!.filter { c in abs(c - s) < r && !taken.contains { abs($0 - c) < 1.3 } }.min { abs($0 - s) < abs($1 - s) }.map { (link, $0) }
    }

    /// Keeps the streets round the player from being empty, without a crowd.
    private var checked: Float = 0
    private func gather(_ s: Scene) {
        here = s.foot ?? P2(s.eye.x, s.eye.y)
        guard clock - checked > 1.5 else { return }; checked = clock
        // Nobody the player has met turns into another.
        traffic.watch(s.eye, s.look)
        let new = traffic.unlike(keep: Set(lives.values.filter { l in l.known || l.mate >= 0 || lives.values.contains { $0.mate == l.id } }.map(\.id))); if !new.isEmpty { for n in new { lives[n] = nil }; return }
        // The player's own pavement: how many are on it or on their way along it.
        guard let mine = traffic.pavement(near: here), mine.d < 12 else { return }
        let d = traffic.walkers.map { ($0.id, simd_distance(P2($0.at.x, $0.at.y), here)) }
        let ours = traffic.walkers.filter { w in w.place.link == mine.link && abs(w.place.s - mine.s) < 45 && lives[w.id]?.why == .walk || w.goal?.link == mine.link && lives[w.id].map { clock - $0.met < 60 } == true }.count
        // Nobody is sent where somebody like them is already.
        let about = traffic.walkers.filter { w in simd_distance(P2(w.at.x, w.at.y), here) < 45 || lives[w.id].map { clock - $0.met < 60 } == true }.map(\.id)
        func fresh(_ id: Int) -> Bool { !about.contains { $0 != id && Traffic.alike($0, id) } }
        func near(_ q: P2) -> (Int, Life, Walker)? {                                      // whoever is on their way and closest to it, but not under the player's eyes
            traffic.walkers.filter { w in fresh(w.id) && lives[w.id].map { $0.why == .walk && $0.mate < 0 && $0.halt < clock } == true && !lives.values.contains { $0.mate == w.id } && simd_distance(P2(w.at.x, w.at.y), here) > 12 }.min { simd_distance(P2($0.at.x, $0.at.y), q) < simd_distance(P2($1.at.x, $1.at.y), q) }.map { ($0.id, lives[$0.id]!, $0) }
        }
        if !story, hush.isEmpty {                                                        // somebody waits at the stops, and somebody stands under a roof
            for (i, q) in traffic.stops.enumerated() where q.link >= 0 && simd_distance(q.at, here) < 95 {
                let there = traffic.walkers.filter { w in lives[w.id]?.why == .bus && simd_distance(P2(w.at.x, w.at.y), q.at) < 12 || w.goal.map { $0.link == q.link && abs($0.s - q.linkS) < 4 } == true }
                guard there.count < 2, var (id, l, _) = near(q.at) else { continue }
                if traffic.send(id, to: q.link, q.linkS + (there.count == 0 ? -0.8 : 1.1) + Float(i % 3) * 0.3) { l.why = .bus; l.until = 0; lives[id] = l; return }
            }
            if lives.values.filter({ $0.why == .shelter }).count < 4 { for w in traffic.walkers where simd_distance(P2(w.at.x, w.at.y), here) > 14 && simd_distance(P2(w.at.x, w.at.y), here) < 60 {
                guard var l = lives[w.id], l.why == .walk, l.mate < 0, w.onPavement, !Self.umbrella.contains(l.who), !lives.values.contains(where: { $0.mate == w.id }), let c = cover(near: w, within: 25) else { continue }
                traffic.send(w.id, to: c.link, c.s); l.why = .shelter; l.until = clock + l.dice.roll(60, 150); lives[w.id] = l; return
            } }
        }
        guard hush.isEmpty, ours < (story ? 1 : 4), let n = d.filter({ q in q.1 > 24 && q.1 < 110 && fresh(q.0) && lives[q.0].map { $0.why == .walk && $0.mate < 0 && clock - $0.met > 45 } == true }).min(by: { $0.1 < $1.1 }), var l = lives[n.0], let w = traffic.walkers.first(where: { $0.id == n.0 }) else { return }
        // to the far side of the player, along this pavement; then on to wherever they like
        let long = traffic.paths.links[mine.link].length, before = w.place.link == mine.link ? w.place.s < mine.s : simd_distance(P2(w.at.x, w.at.y), end(mine.link, 0)) < simd_distance(P2(w.at.x, w.at.y), end(mine.link, long)), s = before ? min(long - 2, mine.s + l.dice.roll(22, 50)) : max(2, mine.s - l.dice.roll(22, 50))
        l.met = clock; l.why = .walk; traffic.send(l.id, to: mine.link, s); lives[n.0] = l
    }
    private func end(_ link: Int, _ s: Float) -> P2 { let q = traffic.paths.place(link, s); return P2(q.x, q.y) }

    private func think(_ l: inout Life, _ w: Walker, _ dt: Float, _ s: Scene) -> Walker.Order {
        var o = Walker.Order(); o.broad = Self.umbrella.contains(l.who) ? 0.45 : 0                   // room for the umbrella
        let p = P2(w.at.x, w.at.y), me = s.foot, d = me.map { simd_distance($0, p) } ?? 99
        let sky = weather(p)
        l.aside += (0 - l.aside) * min(1, dt * 0.8)
        // Near Sam nobody stops, stares or stays.
        let still = hush.min { simd_distance($0, p) < simd_distance($1, p) }.map { ($0, simd_distance($0, p)) }
        if let (q, r) = still, r < Self.quiet + 4 {
            l.pending = nil; l.halt = 0; l.gaze = nil; l.look += (SIMD2(0, 0.06) - l.look) * min(1, dt * 4)
            if l.why != .walk || w.there { trip(&l, near: p + (p - q)) }
            let ahead = P2(cos(w.along), sin(w.along))
            if r > Self.quiet - 3, w.onPavement, simd_dot(ahead, q - p) > 0, clock - l.rested > 6 { o.back = true; l.rested = clock; l.why = .walk }          // another way round
            return o
        }
        if l.mate >= 0 {
            if let m = traffic.walkers.first(where: { $0.id == l.mate }), simd_distance(m.at, w.at) < 14 { o.mate = l.mate; o.beside = -0.58 } else { l.mate = -1; trip(&l, near: p) }
        }
        // Why they are where they are.
        if o.mate < 0 {
            if sky.rain > 1.2 || sky.storm > 0.6, !Self.umbrella.contains(l.who), l.why == .walk, w.onPavement, !w.crossing, let c = cover(near: w, within: 40) { traffic.send(w.id, to: c.link, c.s); l.why = .shelter; l.hurried = true; l.until = clock + 25 }
            switch l.why {
            case .walk: if w.there || w.goal == nil && w.onPavement { trip(&l, near: p) }
            case .shelter:
                if w.there { l.hurried = false; if l.until < clock, sky.rain < 1.15, sky.storm < 0.4 { trip(&l, near: p) }; o.face = w.along + (w.wall >= 0 ? -1 : 1) * 1.25; if l.until < clock { l.until = clock + l.dice.roll(4, 12) } }
                else if w.goal == nil { l.why = .walk }
            case .bus:
                if w.there { if l.until == 0 { l.until = clock + l.dice.roll(70, 200) }; if let q = traffic.stops.min(by: { simd_distance($0.at, p) < simd_distance($1.at, p) }) { o.face = atan2(q.facing.y, q.facing.x) + Float(w.id % 9 - 4) * 0.12 }; if l.until < clock { trip(&l, near: p) } }
                else if w.goal == nil, w.state != .bus { trip(&l, near: p) }
            case .look, .smoke: if l.until < clock { trip(&l, near: p) }
            }
        }
        if l.hurried { o.pace = 1.9 } else if l.away { o.pace = 1.75; if d > 14 { l.away = false } } else if talk.now?.walker == w.id, w.goal != nil { o.pace = 0.95 }          // slower while they answer, quicker once they have had enough

        // Something was heard: the head first, and then perhaps the feet.
        if let e = l.pending, clock >= e.when {
            onDone?("\(w.id) p\(l.who + 1) hears \(e.news)")
            if e.news == .crash, e.stop > 0 { l.shocked = clock + l.dice.roll(0.7, 1.3) }
            l.pending = nil; l.gaze = e.at; l.gazeUp = e.news == .flash || e.news == .thunder ? 0.45 : 0; l.gazeTill = clock + (e.news == .crash ? l.dice.roll(2.2, 4.5) : l.dice.roll(1.1, 2.0)); l.alarm = l.gazeTill; l.rested = max(l.rested, l.gazeTill + 0.5); if e.stop > 0 { l.halt = clock + e.stop; l.haltFace = e.at }
        }
        // A wreck by the way: they stop for a while, not all of them, and go on.
        for k in wrecks.indices where l.why == .walk && l.mate < 0 && !story {
            let r = simd_distance(wrecks[k].at, p); guard r > 4.5, r < 13, !l.been.contains(wrecks[k].id), w.onPavement, !w.crossing else { continue }
            l.been.insert(wrecks[k].id); let now = traffic.walkers.filter { o in o.id != w.id && lives[o.id].map { $0.halt > clock + 1 } == true && simd_distance(P2(o.at.x, o.at.y), wrecks[k].at) < 16 }.count
            if now < 4, l.dice.roll() < 0.7 { l.halt = clock + l.dice.roll(6, 18); l.haltFace = wrecks[k].at; l.gaze = wrecks[k].at; l.gazeUp = 0; l.gazeTill = l.halt - 0.8 }
        }
        if l.halt > clock { o.stand = true; if let q = l.haltFace { o.face = atan2(q.y - p.y, q.x - p.x) } }

        // Somebody comes near.
        let busy = l.gazeTill > clock && l.gaze != nil
        if let me, d < 10, !w.startled {
            let v = simd_length(s.pace), to = turnOf(atan2(me.y - p.y, me.x - p.x) - w.heading), before = abs(to) < 1.75, heard = d < 3.2 && v > 0.5
            if before || heard { l.seen += dt } else { l.seen = 0 }
            let stares = d < 3.6 && v < 0.3 && simd_dot(simd_normalize(p - me), s.look) > 0.93; l.stared = stares ? l.stared + dt : max(0, l.stared - dt * 2)
            if !busy, l.seen > 0.35, clock > l.rested {
                let far: Float = l.temper == .shy ? 5 : l.temper == .open ? 7.5 : 9
                if d < far || v > 2.6 || l.stared > 1.2 {
                    l.gaze = me; l.gazeUp = 0; l.glances += 1; l.known = true; onDone?("\(w.id) p\(l.who + 1) looks at \(d) m, \(l.why.rawValue)"); let long = l.stared > 1.2 ? l.dice.roll(1.6, 2.8) : l.temper == .shy ? l.dice.roll(0.5, 0.9) : l.temper == .open ? l.dice.roll(1.0, 1.7) : l.dice.roll(1.3, 2.3)
                    l.gazeTill = clock + long; l.rested = clock + long + (l.stared > 1.2 ? 0.8 : l.dice.roll(1.4, 3.6) * (1 + 1.2 * Float(max(0, l.glances - 2)))); l.met = clock
                    if d < 4.6, l.temper != .wary, clock - l.nodded > 25, l.dice.roll() < (l.temper == .open ? 0.85 : 0.35) { l.nodded = clock; l.nod = -0.35; onDone?("\(w.id) p\(l.who + 1) nods at \(d) m") }
                }
            }
            if l.gazeTill > clock, let g = l.gaze, simd_distance(g, me) < 2.5 { l.gaze = me }                       // eyes stay on whoever moves
            if w.speed < 0.3, w.there || w.state == .bus, d < 2.6, l.gazeTill > clock, abs(to) > 0.9 { o.face = atan2(me.y - p.y, me.x - p.x) }            // whoever stands turns a little to see who it is
        } else { l.seen = 0; l.stared = 0 }
        if s.driving, d > 90, !busy, simd_distance(s.car, p) < 12, clock > l.rested, l.dice.roll() < dt * 0.6 { l.gaze = s.car; l.gazeTill = clock + l.dice.roll(0.6, 1.4); l.rested = clock + 6 }      // a car that goes by
        if w.startled { l.gaze = s.driving ? s.car : l.gaze; l.gazeTill = clock + 1.5; l.halt = max(l.halt, clock + 1.2); l.haltFace = l.gaze; l.pending = nil }
        o.aside = l.aside; o.shy = l.recoil > clock ? 1.15 : 0

        // The head: at what they look at, else about them as people do.
        if clock > l.idleTill {
            let r = l.dice.roll(), standing = w.speed < 0.3
            l.idle = standing ? (r < 0.35 ? SIMD2(0, 0.10) : SIMD2(l.dice.roll(-0.9, 0.9), l.dice.roll(-0.06, 0.10))) : r < 0.62 ? SIMD2(0, sky.rain > 0.5 && !Self.umbrella.contains(l.who) ? 0.13 : 0.03) : SIMD2(l.dice.roll(-0.45, 0.45), 0.03)
            l.idleTill = clock + (standing ? l.dice.roll(1.8, 5) : l.dice.roll(1.2, 3.4))
            if l.why == .bus, standing, r > 0.55 { l.idle = SIMD2(turnOf(w.along - w.heading), 0); if abs(l.idle.x) > 1.2 { l.idle.x = simd_sign(l.idle.x) * 1.1 } }          // is it coming?
        }
        var goal = l.idle
        if l.gazeTill > clock, let g = l.gaze {
            let v = g - p, r = max(0.6, simd_length(v)), x = turnOf(atan2(v.y, v.x) - w.heading)
            let over = l.alarm > clock                                    // a start: over the shoulder too
            if abs(x) < (over ? 3.0 : 1.9) { goal = SIMD2(simd_clamp(x, over ? -1.55 : -1.2, over ? 1.55 : 1.2), l.gazeUp > 0 ? -l.gazeUp : simd_clamp(atan2(simd_distance(g, me ?? P2(1e6, 0)) < 0.5 ? w.at.z + 1.55 - s.eye.z : 0.7, r), -0.25, 0.4)) }
        }
        if l.recoil > clock, l.temper == .shy { let t = 4 - (l.recoil - clock); if t < 0.9 { goal = SIMD2(goal.x * 0.4, 0.42) } }          // the shy look down at themselves first
        if l.nod < 0 { l.nod += dt; if l.nod >= 0 { l.nod = 0.001 } } else if l.nod > 0 { l.nod += dt; if l.nod > 0.75 { l.nod = 0 } else { goal.y += 0.30 * sin(l.nod / 0.75 * .pi) } }
        let head: Float = Self.hooded.contains(l.who) ? 0.10 : 0.85, over = goal.x - simd_clamp(goal.x, -head, head), waist = simd_clamp(over + (Self.hooded.contains(l.who) ? 0 : goal.x * 0.12), -0.75, 0.75)
        l.twist += (waist - l.twist) * min(1, dt * 3.2)
        l.look = SIMD2(simd_clamp(goal.x - l.twist, -head, head), goal.y)
        return o
    }

    /// What somebody's head and waist do now, and whether another walks under their umbrella.
    func now(_ id: Int) -> (look: SIMD2<Float>, twist: Float, shares: Bool)? { on ? lives[id].map { l in (l.look, l.twist, lives.values.contains { $0.mate == id }) } : nil }

    /// Walked into: 0...1 how much a hand is up (else they glance down at themselves), for CrowdPoses.
    func fends(_ id: Int) -> Float {
        guard on, let l = lives[id], l.recoil > clock, l.temper != .shy else { return 0 }
        let t = 4 - (l.recoil - clock); return simd_clamp(min(t / 0.3, (2.0 - t) / 0.6), 0, 1)
    }

    /// For the player's own feet: nobody is walked through. The place, moved clear of people.
    func clear(_ p: P2) -> P2 {
        guard on else { return p }; var p = p
        for w in traffic.walkers { let d = p - P2(w.at.x, w.at.y), l = simd_length(d); if l < 0.52, l > 0.01 { p += d / l * (0.52 - l) } }
        return p
    }

    /// For films: these go on along the pavement they are on.
    func stage(_ id: Int) { guard var l = lives[id] else { return }; l.why = .walk; l.mate = -1; l.halt = 0; l.pending = nil; l.gazeTill = 0; l.rested = 0; l.glances = 0; l.met = clock; lives[id] = l }
    /// For tests: what somebody just did.
    var onDone: ((String) -> Void)?
    /// For tests: who is doing what.
    var words: [String] { traffic.walkers.map { w in let l = lives[w.id]; return "\(w.id) p\(w.id % 10 + 1) \(l?.why.rawValue ?? "?")\(l.map { $0.mate >= 0 ? " with \($0.mate)" : "" } ?? "") \(w.state) \(w.there ? "there" : "") at \(Int(w.at.x)),\(Int(w.at.y)) v \(w.speed) link \(w.place.link) s \(w.place.s)/\(traffic.paths.links[w.place.link].length) \(traffic.paths.links[w.place.link].kind) goal \(w.goal.map { "\($0.link) \($0.s)" } ?? "-") startled \(w.startled) along \(w.along) head \(w.heading) xy \(w.at.x) \(w.at.y) clear \(traffic.room(w)) stand \(w.order.stand)" } }
}
