import SwiftUI
import simd

/// Decides who has the player: the street or the rooms behind an entrance. One of them at a time, and the change is a step before the doors,
/// so that a door is a door from either side: stuck, pushed or pulled by the same rules.
@MainActor final class Doorway {
    private unowned let stage: Stage
    private var guest: Slice?, pavement: Place?, here: Entrance?, raining = false, waited: Float = 0, look: Float = 0
    private(set) var swaps = 0
    init(_ s: Stage) { stage = s }

    /// The rooms that would take the player: the story's, or those of somebody only looking round.
    private var game: Game? { stage.slice?.game ?? guest?.game }
    /// The story keeps the doors shut until there is a reason to go in, and once it has driven off.
    private var allowed: Bool { stage.slice.map { $0.s.beat == .after || $0.s.beat != .drive && $0.s.beat != .lookout && $0.s.declined } ?? true }
    /// These doors can be walked through right now. If not, there is a button.
    func walkable(_ e: Entrance) -> Bool { allowed && game?.standsBy(e.room) == true && stage.city?.roam.halls.open[e.id] != nil }

    /// The city has just opened.
    func opened(_ c: CityPlay) {
        let folder = stage.folder.appendingPathComponent("rooms/street"), r = c.roam
        guard let e = Entrance.all.first else { return }
        if let p = pavement { r.walls = Self.walls(e, p); return }
        Task { [weak self] in
            guard let p = await Task.detached(priority: .userInitiated, operation: { try? Place(name: "street", folder: folder) }).value else { return }
            self?.pavement = p; r.walls = Self.walls(e, p)
        }
    }
    private static func walls(_ e: Entrance, _ p: Place) -> (SIMD2<Float>) -> (distance: Float, away: SIMD2<Float>)? {
        { q in
            guard e.covers(q) else { return nil }
            let before = e.local(q).before
            func clear(_ x: Float, _ y: Float) -> Float { p.floor(V3(q.x + x, q.y + y, 0.16))?.clear ?? 0 }
            let c = clear(0, 0)
            if before - 0.05 < c { return (before - 0.05, -e.way) }
            let g = SIMD2(clear(0.06, 0) - clear(-0.06, 0), clear(0, 0.06) - clear(0, -0.06)), l = simd_length(g)
            return (c, l > 1e-4 ? g / l : -e.way)
        }
    }

    /// Before each frame.
    func step(_ dt: Float) {
        if let c = stage.city, !c.roam.lent, stage.act == .city { outside(c.roam) }
        else if stage.act == .playing { if let c = stage.city { inside(c.roam) } else { fetch(dt) } }
        look += dt
        if look > 1 { look = 0; if Means.tight { lighten() } }
    }

    private func outside(_ r: Roam) {
        guard let e = Entrance.all.min(by: { $0.distance(r.at) < $1.distance(r.at) }) else { return }
        let p = r.way == .driving ? SIMD2(r.car.position.x, r.car.position.y) : r.at, d = e.distance(p)
        if d < 30, r.way == .walking, stage.slice == nil, guest == nil { guest = stage.guest() }
        guard let g = game else { return }
        if d < e.load, let hall = r.halls.open[e.id] {
            if !g.standsBy(e.room) { (stage.slice ?? guest)?.ready(); g.standBy(hall) }
        } else if d > e.drop + 5, g.unfolded { g.fold(); return }
        guard r.settled, walkable(e), stage.city?.paused == false else { return }
        let (side, before) = e.local(r.at)
        guard abs(side) < e.half, before < e.take, before > -1 else { return }
        if stage.slice == nil, let s = guest { stage.install(s); guest = nil }
        here = e; swaps += 1
        stage.city?.hud.mode = .hidden
        stage.slice?.atTheDoors()
        g.peek = e.peek
        g.take(r.hand())
        withAnimation(.easeInOut(duration: 0.4)) { stage.act = .playing }
    }

    private func inside(_ r: Roam) {
        guard let g = game else { return }
        if !r.lent { _ = r.hand(); here = nil }
        if here == nil { here = Entrance.all.first { g.pack.rooms[$0.room] != nil }; g.peek = here?.peek }      // put there some other way than by walking in
        g.marquee = r.marquee; g.lampLight = r.lampLight
        guard g.isStreet, let e = here, !g.travelling else { return }
        let (side, before) = e.local(SIMD2(g.at.x, g.at.y))
        guard before > e.give || abs(side) > e.half + 0.5 && before > 0.3 else { return }
        swaps += 1
        r.take(g.hand())
        hush()
        stage.thumbs.look = .zero
        withAnimation(.easeInOut(duration: 0.4)) { stage.act = .city }
    }

    /// The side that has not got the player goes on by itself.
    func follow(_ dt: Float) {
        guard let c = stage.city, let g = game else { return }
        if stage.act == .city { if g.unfolded { g.tend(dt, person: c.roam.at) }; return }
        guard stage.act == .playing, c.roam.lent else { return }
        let open = here.map { g.stands(open: $0.door, in: $0.room) } ?? 0
        c.roam.follow(dt, g.hand(), seen: g.seesStreet, open: g.isStreet ? 1 : open)
        if let e = here, let s = g.sound, g.room == e.room {
            if !raining { raining = true; if !LiveSound.of(s).on { s.emit(id: "door.rain", sound: "loop_rain_door", at: V3(e.at, 1.5), volume: 0.9) } }
            s.muffle(id: "door.rain", amount: 0.8 * (1 - open))
            let d = V3(e.at, 0) - g.at; LiveSound.of(s).door(open, way: atan2(d.x, d.y))
        } else { hush() }
    }
    private func hush() { if raining { raining = false; game?.sound?.stop(id: "door.rain", fade: 1.2) } }

    /// Somebody began in the rooms: the city is fetched behind them, so that it is there when they come to the doors.
    private func fetch(_ dt: Float) {
        guard stage.slice != nil, let g = game, !g.travelling, g.unfolded, !g.hud.loading, g.surrounded else { waited = 0; return }
        waited += dt
        // On a small phone only from the front room, where the doors are. Without the room for it, the old way out is still there.
        guard waited > (Means.size == .small ? 0.5 : 2.5) else { return }
        waited = 0
        if Means.size > .small || Entrance.all.contains(where: { $0.room == g.room }), Means.affords(Self.city) { stage.fetchBehind() }
    }
    /// What the city takes when it opens.
    static let city = 900_000_000
    /// The phone is short of memory. One thing goes at a time, the least needed first: far blocks, rooms left behind, and deep inside the whole city.
    /// Never the room at the doors.
    func lighten() {
        if stage.city?.roam.city.lighten() == true { return }
        if game?.lighten() == true { return }
        if stage.act == .playing, let g = game, !g.seesStreet, stage.city != nil { hush(); stage.putCityAway() }
    }
    /// Pull the doors to, out of sight.
    func shut() { for e in Entrance.all { game?.shut(e.door, in: e.room) } }
    func forget() { hush(); guest = nil; here = nil }
}
