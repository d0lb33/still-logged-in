import Foundation
import Metal
import simd

/// A way in from the street that is simply walked through. Another building is another entry in `all`.
struct Entrance {
    typealias P2 = SIMD2<Float>
    let id: String
    let room: String                         // what is behind the doors, drawn through their glass
    let door: String                         // what the doors are called in there
    let at: P2, way: P2                      // the middle of the doorway, and which way is in
    let half: Float                          // how far to either side of it the step before the doors goes
    var take: Float = 1.7, give: Float = 2.15   // metres before the doors where the room's rules take over, and where the street's do again
    var load: Float = 95, drop: Float = 130     // how near to fetch the room, how far to let it go
    let lo: P2, hi: P2                       // the building on the ground, front step included
    let height: Float
    let front: Front

    /// What shines in from outside, and the openings it comes by. The front stands across y.
    struct Front {
        let glass: [V4]                      // each pane when shut: x from, x to, z from, z to. Six in the doors, then three over them
        let leaves: (left: String, right: String), hinge: P2, rise: P2     // the two that open: their hinges' x, and how low and high the doorway is
        let roof: V4, high: Float            // the bulbs under the canopy: x from, x to, y from, y to, and their height
        let ground: V4                       // the pavement they light
        let lamps: [V3]
    }

    static let all = [Entrance(id: "marlow", room: "lobby", door: "door.front", at: P2(0, 0.75), way: P2(0, 1), half: 3.2, lo: P2(-9, -2.6), hi: P2(9, 24), height: 1.6,
        front: Front(glass: [-2.954, -2.0, -0.834, 0.128, 1.286, 2.248].map { V4($0, $0 + 0.706, 0.57, 2.305) } + [V4(-3.07, -1.06, 2.56, 3.02), V4(-0.95, 0.95, 2.56, 3.02), V4(1.06, 3.07, 2.56, 3.02)], leaves: ("front1.l", "front1.r"), hinge: P2(-0.962, 0.962), rise: P2(0.17, 2.45),
                     roof: V4(-4.375, 4.375, -3.35, -0.25), high: 3.7, ground: V4(-5, 5, -4.6, -0.4), lamps: [V3(6.1, -4.45, 3.61), V3(-10.6, -4.45, 3.61), V3(17.6, -4.45, 3.61)]))]

    /// side: along the front. before: metres still to go to the doors, less than nothing once through them.
    func local(_ p: P2) -> (side: Float, before: Float) { let d = p - at; return (d.x * way.y - d.y * way.x, -simd_dot(d, way)) }
    func distance(_ p: P2) -> Float { simd_distance(p, at) }
    func covers(_ p: P2) -> Bool { p.x > lo.x && p.y > lo.y && p.x < hi.x && p.y < hi.y }
    /// The light that comes in now. sign: night, tubes, bulbs and name out there, 0 to 1 each.
    func shine(into r: Room, sign: V4) {
        // How far each leaf has swung, from where its room has it.
        func turned(_ n: String) -> Float { r.nodeIndex[n].map { max(0, min(1, abs(r.nodes[$0].m.columns.0.x))) } ?? 1 }
        let f = front, l = turned(f.leaves.left), k = turned(f.leaves.right), wide = (f.hinge.y - f.hinge.x) / 2, mid = (f.hinge.x + f.hinge.y) / 2
        var panes = f.glass
        for i in panes.indices where panes[i].z < f.rise.y {                                 // a leaf that swings shows its glass narrower and narrower
            if panes[i].y <= mid, panes[i].x > f.hinge.x { panes[i].x = f.hinge.x + (panes[i].x - f.hinge.x) * l; panes[i].y = f.hinge.x + (panes[i].y - f.hinge.x) * l }
            else if panes[i].x >= mid, panes[i].y < f.hinge.y { panes[i].x = f.hinge.y + (panes[i].x - f.hinge.y) * k; panes[i].y = f.hinge.y + (panes[i].y - f.hinge.y) * k }
        }
        var s = Spill()
        s.door = V4(at.y, 0.74, Float(f.lamps.count), 0.026 * (1 + 0.6 * (2 - l - k)))
        s.gap = V4(f.hinge.x + wide * l, f.hinge.y - wide * k, f.rise.x, f.rise.y)
        s.band = V4(panes[0].z, panes[0].w, panes[6].z, panes[6].w)
        func three(_ i: Int, _ to: Int) -> V4 { V4(panes[i][to], panes[i + 1][to], panes[i + 2][to], 0) }
        s.from = (three(0, 0), three(3, 0), three(6, 0)); s.to = (three(0, 1), three(3, 1), three(6, 1))
        s.roof = f.roof; s.bulbs = V4(Self.bulb * sign.z, f.high)
        s.ground = f.ground; s.wet = V4(Self.bulb * 0.05 * sign.z + V3(0.20, 0.018, 0.010) * (sign.y + sign.w) * 0.5, 0.17)
        withUnsafeMutableBytes(of: &s.lamp) { b in for (i, p) in f.lamps.prefix(4).enumerated() { b.bindMemory(to: V4.self)[i] = V4(p, 34.0 * sign.x) } }
        s.sodium = V4(1.0, 0.62, 0.30, 0)
        r.spill = s; r.still = 0.4
    }
    /// The same ceiling for whoever walks under it; less of it, or they outshine the wet pavement they stand on.
    func ceiling(sign: V4) -> (roof: V4, bulbs: V4) { (front.roof, V4(Self.bulb * 0.4 * sign.z, front.high)) }
    private static let bulb = V3(1.0, 0.43, 0.115) * 8.5
    /// Two places just outside, for asking what of the street can be seen from in there.
    var peek: (V3, V3) { let s = P2(way.y, -way.x) * half * 0.7, p = at - way * 0.9; return (V3(p + s, height), V3(p - s, height)) }
}

/// The rooms behind the entrances. They come and go by themselves as somebody walks or drives by, never on the main thread.
final class Halls {
    private(set) var open: [String: Room] = [:]
    private var asked = Set<String>(), closed = false
    private let shelf = DispatchQueue(label: "city.hall", qos: .userInitiated), renderer: Renderer
    /// A room takes this many times its size on disk once it is open. Measured with -beat rooms.
    static let grows = 4.5
    private var sizes: [String: Int] = [:]
    private func cost(_ room: String) -> Int {
        if let n = sizes[room] { return n }
        let at = renderer.shelf.folder.appendingPathComponent("rooms/\(room)")
        let n = ((try? FileManager.default.contentsOfDirectory(at: at, includingPropertiesForKeys: [.fileSizeKey])) ?? []).reduce(0) { $0 + ((try? $1.resourceValues(forKeys: [.fileSizeKey]).fileSize) ?? 0) }
        sizes[room] = Int(Double(n) * Self.grows)
        return sizes[room]!
    }

    init(_ r: Renderer) { renderer = r }

    func tend(_ p: SIMD2<Float>) {
        let near = Entrance.all.map { ($0, $0.distance(p)) }.sorted { $0.1 < $1.1 }
        for (e, d) in near where d > e.drop { open[e.id] = nil }
        for (e, d) in near where d < e.load && open[e.id] == nil && !asked.contains(e.id) {
            // Too full: the furthest one that is open goes first. With none to spare, this one waits.
            if !Means.affords(cost(e.room)) {
                guard let far = near.last(where: { open[$0.0.id] != nil && $0.1 > d + 10 }) else { continue }
                open[far.0.id] = nil
            }
            asked.insert(e.id)
            shelf.async { [weak self, renderer] in
                let r = try? renderer.open(e.room); r?.thinOut()
                DispatchQueue.main.async { guard let self else { return }; self.asked.remove(e.id); if !self.closed, let r, self.open[e.id] == nil { self.open[e.id] = r } }
            }
            break                                                    // one at a time
        }
    }
    /// The story had it open already: there is only ever one of each room.
    func lend(_ r: Room, for e: Entrance) { open[e.id] = r }
    /// What can be looked into from here.
    func seen(from p: V3) -> [Room] {
        Entrance.all.compactMap { e in
            let q = SIMD2(p.x, p.y)
            return e.local(q).before > -2.5 && e.distance(q) < e.load ? open[e.id] : nil
        }
    }
    func close() { closed = true; open = [:] }
}
