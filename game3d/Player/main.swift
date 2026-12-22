import CoreGraphics
import Foundation
import ImageIO
import Metal
import simd

// Plays the game on this Mac with the real rooms, doors, script and case: tools/play.sh [part ...]
// Walks by turning its head and pushing the stick, touches by tapping the screen. Pictures go to build/play.

struct Lost: Error, CustomStringConvertible { let description: String }

@MainActor final class Player {
    let folder: URL, renderer: Renderer, target: MTLTexture, out: URL
    var game: Game, store: CaseStore, frames = 0, shots = 0, quiet = false, walked: Float = 0
    let save: URL?
    static let size = (w: 1280, h: 720)

    init(pack: URL, library: MTLLibrary, device: MTLDevice, out: URL, save: URL?) throws {
        folder = pack
        self.out = out
        self.save = save
        renderer = try Renderer(device: device, library: library, pack: pack, output: .bgra8Unorm)
        let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .bgra8Unorm, width: Self.size.w, height: Self.size.h, mipmapped: false)
        d.usage = [.renderTarget, .shaderRead]
        d.storageMode = .shared
        target = device.makeTexture(descriptor: d)!
        store = CaseStore(pack: try StoryPack(url: pack), file: save)
        game = try Game(folder: pack, store: store, renderer: renderer, sound: nil)
        dress()
    }
    private func dress() {
        game.aspect = Float(Self.size.w) / Float(Self.size.h)
        game.log = { [weak self] s in if self?.quiet == false { print("   ", s) } }
    }
    /// Put the game down and pick it up again.
    func relaunch() async throws {
        game.keep()
        let old = store.state, at = game.at, room = game.room
        store = CaseStore(pack: try StoryPack(url: folder), file: save)
        game = try Game(folder: folder, store: store, renderer: renderer, sound: nil)
        dress()
        game.begin()
        try await settle()
        guard store.state.solved == old.solved, store.state.found == old.found, store.state.flags.isSuperset(of: old.flags) else { throw Lost(description: "the save lost something") }
        if room == game.room, simd_distance(at, game.at) > 1.0 { throw Lost(description: "came back in a different place: \(at) and \(game.at)") }
    }

    func frame(_ t: Thumbs = Thumbs()) async {
        game.update(1 / 30, t)
        frames += 1
        // Rooms load on other threads and land on this one.
        if frames % 6 == 0 || game.hud.loading { await Task.yield(); if game.hud.loading { try? await Task.sleep(nanoseconds: 3_000_000) } }
    }
    func pass(_ seconds: Float) async { for _ in 0..<Int(seconds * 30) { await frame() } }
    /// Until nothing is loading, fading or being said by the script.
    var exploring = false
    var heaviest = 0
    func settle(_ limit: Float = 60) async throws {
        var n = 0
        let began = Date()
        while n < Int(limit * 30) || Date().timeIntervalSince(began) < 30 {
            await frame()
            n += 1
            if !game.busy, !game.hud.loading, game.surrounded {
                if exploring, game.hud.phone { game.lowerPhone(); continue }     // reading is done; walking on
                return
            }
        }
        throw Lost(description: "the script never finished (room \(game.room), fault \(game.hud.fault ?? "none"), busy \(game.busy), missing \(game.missing), waited \(Int(Date().timeIntervalSince(began))) s)")
    }

    // MARK: seeing

    func picture(_ name: String) async {
        for _ in 0..<2 { await frame() }
        renderer.slots.wait()
        let c = renderer.queue.makeCommandBuffer()!
        renderer.draw(game.shot(), effort: Effort(), to: target, commands: c)
        c.commit()
        c.waitUntilCompleted()
        if let e = c.error { print("GPU error:", e) }
        let w = Self.size.w, h = Self.size.h
        var px = [UInt8](repeating: 0, count: w * h * 4)
        target.getBytes(&px, bytesPerRow: w * 4, from: MTLRegionMake2D(0, 0, w, h), mipmapLevel: 0)
        let ctx = CGContext(data: &px, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4, space: CGColorSpace(name: CGColorSpace.sRGB)!, bitmapInfo: CGBitmapInfo.byteOrder32Little.rawValue | CGImageAlphaInfo.noneSkipFirst.rawValue)!
        shots += 1
        let f = out.appendingPathComponent(String(format: "%03d-", shots) + name.replacingOccurrences(of: "/", with: ".") + ".png")
        let d = CGImageDestinationCreateWithURL(f as CFURL, "public.png" as CFString, 1, nil)!
        CGImageDestinationAddImage(d, ctx.makeImage()!, nil)
        CGImageDestinationFinalize(d)
    }

    // MARK: walking

    private struct Cell: Hashable { var x: Int, y: Int, z: Int }
    private static let grid: Float = 0.14
    private func cell(_ p: V3) -> Cell { Cell(x: Int((p.x / Self.grid).rounded()), y: Int((p.y / Self.grid).rounded()), z: Int((p.z / 0.3).rounded())) }

    /// The way on foot to the first place that will do. Shut doors that would open are walked through; the walk itself opens them.
    func way(_ good: (V3, String) -> Bool, toward: V3? = nil) -> [V3]? {
        let world = game.world
        guard let here = world.floor(game.at) else { return nil }
        var heap: [(Float, Float, V3)] = [(0, 0, V3(game.at.x, game.at.y, here.z))], from: [Cell: (Cell, V3)] = [:], best: [Cell: Float] = [cell(heap[0].2): 0]
        let shut = world.leaves.values.filter { l in l.isDoor && world.felt(l.place) && game.refusal(l) != nil && l.amount < 0.5 }.map(\.line)
        func crosses(_ a: V3, _ b: V3) -> Bool {
            func side(_ p: V3, _ q: V3, _ r: V3) -> Float { (q.x - p.x) * (r.y - p.y) - (q.y - p.y) * (r.x - p.x) }
            return shut.contains { l in abs(l.a.z - a.z) < 1.5 && side(l.a, l.b, a) * side(l.a, l.b, b) < 0 && side(a, b, l.a) * side(a, b, l.b) < 0 }
        }
        // An open door stands in the room like a screen: go round it.
        let screens = world.leaves.values.filter { l in l.isDoor && world.felt(l.place) && l.amount >= 0.5 }.map(\.line)
        func gap(_ p: V3) -> Float {
            screens.filter { abs($0.a.z - p.z) < 1.5 }.map { l in
                let d = V3(l.b.x - l.a.x, l.b.y - l.a.y, 0), v = V3(p.x - l.a.x, p.y - l.a.y, 0)
                return simd_length(v - d * simd_clamp(simd_dot(v, d) / simd_length_squared(d), 0, 1))
            }.min() ?? 9
        }
        var done = Set<Cell>()
        while !heap.isEmpty {
            let (_, g, p) = pop(&heap), c = cell(p)
            if done.contains(c) { continue }
            done.insert(c)
            if let f = world.fits(p, slack: 0.0), good(p, f.place.name) {
                var out = [p], k = c
                while let (q, v) = from[k] { out.append(v); k = q }
                return out.reversed()
            }
            for dx in -1...1 { for dy in -1...1 where dx != 0 || dy != 0 {
                var q = V3(Float(Int((p.x / Self.grid).rounded()) + dx) * Self.grid, Float(Int((p.y / Self.grid).rounded()) + dy) * Self.grid, p.z)
                guard let f = world.floor(q), f.clear > World.radius + 0.015 else { continue }
                q.z = f.z
                let k = cell(q)
                if done.contains(k) || crosses(p, q) { continue }
                let g1 = gap(q)
                if g1 < World.radius + 0.07, g1 < gap(p) { continue }
                let cost = g + simd_length(q - p) * (1 + max(0, 0.45 - f.clear))
                if cost < best[k] ?? .infinity {
                    best[k] = cost
                    from[k] = (c, p)
                    push(&heap, (cost + (toward.map { simd_length(V3($0.x - q.x, $0.y - q.y, 0)) } ?? 0), cost, q))
                }
            } }
        }
        let xs = done.map(\.x), ys = done.map(\.y)
        print("    (looked at \(done.count) places from \(game.at), x \(Float(xs.min()!) * Self.grid) to \(Float(xs.max()!) * Self.grid), y \(Float(ys.min()!) * Self.grid) to \(Float(ys.max()!) * Self.grid))")
        return nil
    }
    private func push(_ h: inout [(Float, Float, V3)], _ e: (Float, Float, V3)) {
        h.append(e)
        var i = h.count - 1
        while i > 0, h[(i - 1) / 2].0 > h[i].0 { h.swapAt(i, (i - 1) / 2); i = (i - 1) / 2 }
    }
    private func pop(_ h: inout [(Float, Float, V3)]) -> (Float, Float, V3) {
        let r = h[0], l = h.removeLast()
        if !h.isEmpty {
            h[0] = l
            var i = 0
            while true {
                var m = i
                for j in [2 * i + 1, 2 * i + 2] where j < h.count && h[j].0 < h[m].0 { m = j }
                if m == i { break }
                h.swapAt(i, m)
                i = m
            }
        }
        return r
    }

    /// Turn like a thumb would.
    func aim(_ p: V3) async {
        for _ in 0..<60 {
            let d = simd_normalize(p - game.eye), y = Game.wrap(atan2(d.x, d.y) - game.yaw), t = max(-1.3, min(1.3, asin(d.z))) - game.pitch
            if abs(y) < 0.01, abs(t) < 0.01 { break }
            await frame(Thumbs(look: SIMD2(max(-0.16, min(0.16, y * 0.5)), max(-0.12, min(0.12, t * 0.5)))))
        }
    }
    func follow(_ first: [V3]) async throws {
        var path = first, again = 0
        var i = min(1, path.count - 1), stuck = 0, last = game.at
        let began = game.room
        while i < path.count {
            if game.hud.lines != nil || game.hud.phone { return }
            // Look a little way down the path, but not round corners.
            let q = path[i], d = V3(q.x - game.at.x, q.y - game.at.y, 0)
            if simd_length(d) < 0.16 { i += 1; continue }
            if let l = barrier(Array(path[i..<min(path.count, i + 7)])) { try await open(l) }
            let y = Game.wrap(atan2(d.x, d.y) - game.yaw)
            let a = Game.wrap(atan2(d.x, d.y) - game.yaw)
            await frame(Thumbs(walk: SIMD2(sin(a), cos(a)), look: SIMD2(max(-0.12, min(0.12, y * 0.25)), -game.pitch * 0.08)))
            let s = simd_length(V3(game.at.x - last.x, game.at.y - last.y, 0))
            walked += s
            last = game.at
            stuck = s < 0.004 ? stuck + 1 : 0
            if stuck > 45 {
                if let l = nearestDoor(1.3), l.amount < 0.6, game.refusal(l) == nil { try await open(l); stuck = 0; continue }
                if again < 3, let end = path.last, let round = way({ p, _ in simd_length(p - end) < 0.2 }, toward: end) { (path, i, stuck, again) = (round, min(1, round.count - 1), 0, again + 1); continue }
                throw Lost(description: "stuck in \(game.room) at \(game.at) on the way to \(q) (set out in \(began); clear \(game.world.floor(game.at)?.clear ?? -1))")
            }
        }
    }
    private func nearestDoor(_ r: Float) -> Leaf? {
        game.world.leaves.values.filter { $0.isDoor && game.world.felt($0.place) && abs($0.info.hinge.z - game.at.z) < 1.2 }
            .map { l in (l, simd_length(V3((l.line.a.x + l.line.b.x) / 2 - game.at.x, (l.line.a.y + l.line.b.y) / 2 - game.at.y, 0))) }
            .filter { $0.1 < r }.min { $0.1 < $1.1 }?.0
    }
    /// A shut door right ahead.
    private func barrier(_ ahead: [V3]) -> Leaf? {
        let p = game.at, line = [p] + ahead
        func side(_ a: V3, _ b: V3, _ c: V3) -> Float { (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x) }
        return game.world.leaves.values.first { l in
            guard l.isDoor, game.world.felt(l.place), abs(l.info.hinge.z - p.z) < 1.2, l.amount < 0.55, l.goal != 1 else { return false }
            let (a, b) = l.line
            return zip(line, line.dropFirst()).contains { p, e in side(a, b, p) * side(a, b, e) < 0 && side(p, e, a) * side(p, e, b) < 0 }
        }
    }
    func open(_ l: Leaf) async throws {
        for _ in 0..<4 where l.amount < 0.5 {
            if let no = game.refusal(l) { throw Lost(description: "\(l.place)/\(l.use) will not open: \(no.say)") }
            let (a, b) = l.line, p = a + (b - a) * 0.6 + V3(0, 0, 1.15)
            await aim(p)
            guard let s = game.screen(p) else { throw Lost(description: "cannot see the door \(l.info.name)") }
            let hit = game.tap(s)
            if hit?.hasPrefix(l.place + "/") != true { print("    (tapped \(hit ?? "nothing") instead of \(l.place)/\(l.info.name))"); game.use(l) }
            await pass(l.freed ? 1.8 : 0.7)
        }
        if l.amount < 0.5 { throw Lost(description: "\(l.place)/\(l.info.name) stays shut (at \(l.amount))") }
    }

    /// Go to a room, through whatever joins them.
    func enter(_ room: String) async throws {
        while game.room != room {
            try await settle()
            // Which rooms lead there?
            var from: [String: String] = [game.room: ""], queue = [game.room]
            // Some doors take you there instead of being walked through.
            var lifts: [String: String] = [:]
            for (k, rules) in game.pack.things {
                let r = String(k.split(separator: "/")[0])
                if let to = rules.first(where: { game.holds($0.when) })?.do.first(where: { $0.verb == .go })?.text, to != r { lifts["\(r)>\(to)"] = k }
            }
            while !queue.isEmpty, from[room] == nil {
                let r = queue.removeFirst()
                for j in game.pack.joins where j.a == r || j.b == r {
                    let o = j.a == r ? j.b : j.a
                    if from[o] != nil { continue }
                    if let d = j.door, let k = game.pack.locks[d], !game.holds(k.until) { continue }
                    from[o] = r
                    queue.append(o)
                }
                for k in lifts.keys where k.hasPrefix(r + ">") {
                    let o = String(k.dropFirst(r.count + 1))
                    if from[o] == nil { from[o] = r; queue.append(o) }
                }
            }
            guard from[room] != nil else { throw Lost(description: "no way from \(game.room) to \(room)") }
            var next = room
            while let p = from[next], p != game.room { next = p }
            if let k = lifts["\(game.room)>\(next)"] {
                let was = game.room
                try await touch(k, picture: false)
                await pass(4)
                if game.room == was { throw Lost(description: "\(k) should lead to \(next)") }
                continue
            }
            let here = game.world.places[game.room]
            guard let p = way({ q, n in n == next && here?.floor(q, step: 0.45) == nil }) ?? way({ _, n in n == next }) else { throw Lost(description: "no path on foot from \(game.room) to \(next)") }
            let was = game.room
            try await follow(p)
            var n = 0
            let end = p.last! + { simd_length($0) > 0.05 ? simd_normalize($0) * 0.8 : V3() }(p.last! - p[max(0, p.count - 4)])
            // The test walks many times faster than rooms arrive. A person would see the street and wait.
            if game.room == was, !game.surrounded { try await settle(); if way({ _, n in n == next }) != nil { continue } }
            while game.room == was, n < 60 { let d = end - game.at, a = Game.wrap(atan2(d.x, d.y) - game.yaw); await frame(Thumbs(walk: SIMD2(sin(a), cos(a)))); n += 1 }
            if game.room == was { throw Lost(description: "walked to \(next) but still in \(was) at \(game.at), path \(p.count) from \(p.first!) to \(p.last!), phone \(game.hud.phone), lines \(game.hud.lines != nil)") }
        }
        try await settle()
        weigh()
    }
    /// What the graphics chip is holding, so a phone's memory is never a surprise.
    func weigh() {
        let mb = renderer.device.currentAllocatedSize / 1_000_000
        if mb > heaviest { heaviest = mb; print("    \(mb) MB in \(game.room) with \(game.loaded.keys.sorted().joined(separator: ", "))") }
    }
    func stand(_ room: String, _ spot: String) async throws {
        try await enter(room)
        guard let s = game.world.places[room]?.meta.spots[spot] else { throw Lost(description: "no spot \(room)/\(spot)") }
        guard let p = way({ p, _ in simd_length(p - s.at) < 0.3 }, toward: s.at) else { throw Lost(description: "cannot walk to \(room)/\(spot)") }
        try await follow(p)
        await aim(s.look)
        try await settle()
    }
    /// Walk up to a thing and touch it with a finger on the glass.
    func touch(_ key: String, picture pic: Bool = true) async throws {
        let p = key.split(separator: "/", maxSplits: 1).map(String.init), room = p[0]
        if game.room != room { try await enter(room) }
        try await settle()
        guard let place = game.world.places[room], let u = place.meta.uses.first(where: { $0.id == p[1] }) else { throw Lost(description: "no such thing \(key)") }
        if wandering, let n = u.node, let q = game.loaded[room], let i = q.nodeIndex[n], q.hidden.contains(i) { return }      // picked up already
        var said = "nothing"
        for d in game.pack.behind[key] ?? [] {
            guard let l = game.world.leaves.values.filter({ $0.place == room && $0.use == d }).min(by: { $0.info.name < $1.info.name }), l.amount < 0.5 else { continue }
            if place.meta.uses.contains(where: { $0.id == d }) { try await touch("\(room)/\(d)", picture: false) } else {
                let c = l.isDoor || l.info.slide == nil ? (l.line.a + l.line.b) / 2 + V3(0, 0, l.info.hinge.z < 0.5 ? 0.9 : 0.3) : (l.box!.lo + l.box!.hi) / 2
                guard let path = way({ q, _ in simd_length(q + V3(0, 0, Game.eyeHeight) - c) < 1.5 }, toward: c) else { throw Lost(description: "cannot get to \(d)") }
                try await follow(path)
                await aim(c)
                if let s = game.screen(c) { let hit = game.tap(s); if l.goal != 1, l.amount < 0.1 { print("    (tapped \(hit ?? "nothing") instead of \(room)/\(d))"); game.use(l) } }
            }
            await pass(1.8)
            if l.amount < 0.5 { throw Lost(description: "\(d) will not move out of the way of \(key) (at \(l.amount), goal \(l.goal ?? -1), speed \(l.speed), standing at \(game.at))") }
        }
        for (far, square) in [(0.75, false), (0.95, false), (0.75, true), (0.55, false), (0.95, true), (1.15, false)] as [(Float, Bool)] {
            let r = u.reach * far
            guard let path = way({ q, _ in { let d = simd_length(q + V3(0, 0, Game.eyeHeight) - u.center), up = abs(q.z + Game.eyeHeight - u.center.z); return (d < r || (up < u.reach + 0.2 && d < up + 0.25)) && (!square || min(abs(q.x - u.center.x), abs(q.y - u.center.y)) < 0.2) }() }, toward: u.center) else { continue }
            try await follow(path)
            await aim(u.center)
            for off in [SIMD2<Float>(0, 0), SIMD2(0.012, 0), SIMD2(-0.012, 0), SIMD2(0, 0.02), SIMD2(0, -0.02)] {
                guard let s = game.screen(u.center) else { continue }
                if case .use(let r, let v)? = game.pick(s + off), r == room, v.id == u.id {
                    if pic { await picture(key) }
                    game.tap(s + off)
                    await pass(0.3)
                    return
                }
                if case .leaf(let l)? = game.pick(s + off) {
                    if l.place == room, l.use == u.id { if pic { await picture(key) }; game.tap(s + off); await pass(0.3); return }
                    said = "the door \(l.info.name)"
                    // Something is behind a cupboard door or a drawer: open that first, as anybody would.
                    if l.place == room, !game.pack.joins.contains(where: { $0.door == l.use }), l.amount < 0.5, game.refusal(l) == nil { game.tap(s + off); await pass(1.6); await aim(u.center) }
                } else if case .use(_, let v)? = game.pick(s + off) { said = v.id }
            }
        }
        throw Lost(description: "cannot touch \(key): a finger there lands on \(said) (standing at \(game.at), \(simd_length(game.eye - u.center)) away, on screen \(game.screen(u.center).map { "\($0)" } ?? "no"))")
    }
    /// Read what came up, put the phone away, put things down.
    func done() async throws {
        await pass(3.2)
        if game.hands != nil { game.tap(SIMD2(0.5, 0.5)); await pass(0.6) }
        if game.hud.paper != nil { game.tap(SIMD2(0.5, 0.5)); await pass(0.3) }
        try await settle()
        await pass(1.2)
        if game.hud.phone { game.lowerPhone(); await pass(0.4) }
        try await settle()
    }
    func find(_ record: String, at key: String) async throws {
        try await touch(key)
        try await done()
        guard store.isRead(record) else { throw Lost(description: "\(key) did not give \(record)") }
        print("  found \(record) at \(key)")
    }
    /// Poke at everything that can be got at, in every room that can be got into, whether or not it is time for it.
    var wandering = false
    private func wander() async throws {
        exploring = true
        defer { exploring = false }
        var places = [game.room] + game.pack.rooms.keys.sorted().filter { $0 != game.room }
        if store.solved == 0 { places = [game.room] }
        for r in places {
            do { try await enter(r) } catch { if !"\(error)".hasPrefix("no way") { game.complain("wandering, \(store.solved) solved: \(error)") }; continue }
            for u in game.world.places[r]?.meta.uses ?? [] where game.pack.things["\(r)/\(u.id)"] != nil || u.record != nil {
                // The way out of the kitchen and back is walked elsewhere, and things already picked up are gone.
                if ["kitchen/door.hall", "quay/home"].contains("\(r)/\(u.id)") { continue }
                do { try await touch("\(r)/\(u.id)", picture: false); try await done(); if game.room != r { try await enter(r) } }
                catch { print("  wandering: \(error)") }
            }
        }
        for rec in store.story.items where store.isRead(rec.id) && rec.unlock > store.solved { game.complain("\(rec.id) was read before its time (\(store.solved) solved)") }
        try await settle()
    }
    func deduce(_ ids: [String]) async throws {
        let n = store.solved
        if wandering { try await wander(); try await relaunch() }
        game.raisePhone()
        await pass(0.5)
        for id in ids where !store.isPinned(id) { guard store.isAvailable(id) else { throw Lost(description: "\(id) is not on the phone") }; store.send(.pin(id)) }
        for id in store.state.selected where !ids.contains(id) { store.send(.select(id)) }
        for id in ids where !store.state.selected.contains(id) { store.send(.select(id)) }
        store.send(.check)
        if store.state.reconstructing { store.send(.reconstructed) }
        store.send(.continue)
        guard store.solved == n + 1 else { throw Lost(description: "\(ids) did not prove question \(n + 1)") }
        await pass(0.5)
        if game.hud.phone { game.lowerPhone() }
        try await settle()
        print("  deduced \(n + 1): \(store.story.questions[n].title)  (\(Int(walked)) m walked)")
    }
    func wrongDoor(_ key: String) { // something that should refuse
        let p = key.split(separator: "/").map(String.init)
        if let l = game.world.leaves.values.first(where: { $0.place == p[0] && $0.use == p[1] }), game.refusal(l) == nil { game.complain("\(key) should be locked now") }
    }
}

@MainActor func play() async -> Int32 {
    let root = URL(fileURLWithPath: CommandLine.arguments[1]), device = MTLCreateSystemDefaultDevice()!
    let parts = Array(CommandLine.arguments.dropFirst(2))
    func say(_ s: String) { print(s) }
    let out = root.appendingPathComponent("build/play")
    try? FileManager.default.removeItem(at: out)
    try! FileManager.default.createDirectory(at: out, withIntermediateDirectories: true)
    var bad = 0
    for run in parts.isEmpty ? ["story 0", "story 1"] : parts {
        say("== \(run)")
        let dir = out.appendingPathComponent(run.replacingOccurrences(of: " ", with: "-"))
        try! FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
        let save = dir.appendingPathComponent("save.json")
        var player: Player?
        do {
            let p = try Player(pack: root.appendingPathComponent("packs/marlow"), library: device.makeLibrary(URL: root.appendingPathComponent("build/mac.metallib")), device: device, out: dir, save: save)
            player = p
            let w = run.split(separator: " ").map(String.init)
            switch w[0] {
            case "walk": try await walk(p, w[1], Array(w.dropFirst(2)))
            case "story": try await story(p, ending: Int(w[1]) ?? 0)
            case "wander": p.wandering = true; try await story(p, ending: Int(w[1]) ?? 0)
            default: throw Lost(description: "unknown part \(run)")
            }
        } catch {
            say("FAILED: \(error)")
            bad += 1
            if let p = player { await p.picture("lost") }
        }
        if let g = player?.game {
            for c in Set(g.complaints).sorted() { say("complaint: \(c)"); bad += 1 }
            say("   \(player!.frames / 30) s played, \(Int(player!.walked)) m walked")
        }
    }
    say(bad == 0 ? "Played through with nothing wrong." : "\(bad) things wrong.")
    return bad == 0 ? 0 : 1
}

/// Start somewhere and touch everything there that will answer.
@MainActor func walk(_ p: Player, _ room: String, _ flags: [String]) async throws {
    p.exploring = true
    p.store.send(.start)
    for f in flags {
        if let n = Int(f) { for q in p.store.story.questions.prefix(n) { for id in q.solutions[0] { p.store.find(record: id); p.store.send(.pin(id)); p.store.send(.select(id)) }; p.store.send(.check); if p.store.state.reconstructing { p.store.send(.reconstructed) }; p.store.send(.continue) } }
        else { p.store.send(.flag(f)) }
    }
    p.store.send(.stand(place: room, spot: []))
    p.game = try Game(folder: p.folder, store: p.store, renderer: p.renderer, sound: nil)
    p.game.aspect = Float(Player.size.w) / Float(Player.size.h)
    p.game.log = { print("   ", $0) }
    p.game.begin()
    if p.game.room != room { p.run(.init(room: room)) }
    try await p.settle()
    guard let place = p.game.world.places[room] else { throw Lost(description: "\(room) did not load") }
    var wrong = [String]()
    for s in place.meta.spots.keys.sorted() {
        do { try await p.stand(room, s); await p.picture("spot." + s) } catch { wrong.append("\(error)"); print("  ! \(error)") }
    }
    for u in place.meta.uses where p.game.pack.things["\(room)/\(u.id)"] != nil || u.record != nil {
        do {
            try await p.touch("\(room)/\(u.id)")
            try await p.done()
            if p.game.room != room { try await p.enter(room) }
        } catch { wrong.append("\(error)"); print("  ! \(error)") }
    }
    if !wrong.isEmpty { throw Lost(description: "\(wrong.count) in \(room):\n  " + wrong.joined(separator: "\n  ")) }
}

extension Player {
    struct Jump { let room: String }
    func run(_ j: Jump) { game.run("jump", [try! JSONDecoder().decode(Step.self, from: Data(#"{"go":"\#(j.room)"}"#.utf8))]) }
}

/// The whole story, as somebody would play it, with some wrong turns, put down and picked up after every step.
@MainActor func story(_ p: Player, ending: Int) async throws {
    p.game.begin()
    try await p.settle()
    await p.pass(6)
    await p.picture("wake")
    // One: the kitchen.
    try await p.touch("kitchen/door.hall")
    guard p.game.room == "kitchen" else { throw Lost(description: "left without the phone") }
    try await p.done()
    try await p.touch("kitchen/phone")
    try await p.done()
    try await p.find("take", at: "kitchen/spoon")
    try await p.touch("kitchen/cat")
    try await p.done()
    try await p.relaunch()
    try await p.deduce(["ovation", "take"])
    try await p.relaunch()
    try await p.touch("kitchen/key.front")
    try await p.done()
    try await p.touch("kitchen/door.hall")
    try await p.settle()
    // Two: the street and the alley.
    await p.picture("street")
    try await p.stand("street", "canopy")
    await p.picture("canopy")
    p.wrongDoor("lobby/door.front")
    try await p.stand("alley", "mouth")
    await p.picture("alley")
    try await p.find("van", at: "alley/van")
    try await p.stand("alley", "fall")
    await p.picture("fall")
    try await p.relaunch()
    try await p.deduce(["rain", "van"])
    // Three: inside.
    try await p.enter("lobby")
    await p.picture("lobby")
    p.wrongDoor("lobby/door.stair")
    try await p.find("door", at: "lobby/reader")
    if ending == 0 { try await p.find("handover", at: "offices/pass24") } else { try await p.find("handover", at: "house/keytray") }
    try await p.relaunch()
    try await p.deduce(["door", "handover"])
    // Four: upstairs, and the lights.
    try await p.stand("upstairs", "landing")
    await p.pass(8)
    guard p.store.state.flags.contains("power.off") else { throw Lost(description: "the lights never died") }
    await p.picture("landing")
    try await p.stand("upstairs", "booth")
    await p.picture("booth")
    try await p.find("five", at: "upstairs/recorder")
    try await p.touch("upstairs/door.balcony")
    try await p.done()
    try await p.stand("upstairs", "balcony")
    await p.picture("balcony")
    try await p.relaunch()
    try await p.find("broadcast", at: "lobby/tv")
    try await p.deduce(["broadcast", "five"])
    try await p.touch("house/b14")
    try await p.done()
    // Five: the side exit, and the office.
    try await p.find("incident", at: "passage/bars")
    if ending == 0 { try await p.find("rota", at: "offices/payroll"); try await p.deduce(["incident", "rota"]) }
    else { try await p.find("ruthTape", at: "offices/tape"); try await p.deduce(["incident", "ruthTape"]) }
    try await p.relaunch()
    // Six: the photo booth.
    try await p.find("jam", at: "lobby/booth.button")
    try await p.touch("lobby/booth.button")
    try await p.done()
    try await p.find("print", at: "lobby/booth.chute")
    try await p.deduce(["print", "jam"])
    if ending == 1 {   // the night shift, which is optional
        try await p.find("tincan", at: "kitchen/tin.night")
        p.store.open(record: "stars")
        p.store.open(record: "nightshift")
        guard p.store.nightShiftFound else { throw Lost(description: "the night shift is not complete") }
    }
    // Seven: a name.
    guard p.store.canAccuse else { throw Lost(description: "cannot name anybody") }
    _ = p.store.accuse(p.store.story.culprit)
    p.store.send(.checkpoint(.init(scene: .accuse, suspect: p.store.story.suspects[0], adjustment: p.store.story.receipt.drift, frame: 0)))
    _ = p.store.accuse(p.store.story.suspects.first { $0 != p.store.story.culprit }!)
    guard p.store.accuse(p.store.story.culprit) == .right else { throw Lost(description: "the right name was refused") }
    try await p.settle()
    try await p.relaunch()
    try await p.enter("house")
    await p.picture("house")
    do { try await p.stand("house", "finale") } catch { if p.game.hud.lines == nil { throw error } }
    for i in 0..<1800 {
        await p.frame()
        if p.game.hud.lines != nil, p.game.hud.lines!.choices.isEmpty { if i % 40 == 0 { await p.picture("confession") }; await p.pass(1); p.game.tap(SIMD2(0.5, 0.8)) }
        if p.game.hud.calling { break }
    }
    guard p.game.hud.calling else { throw Lost(description: "Dad never called") }
    try await p.relaunch()
    for _ in 0..<200 where p.game.hud.lines?.choices.isEmpty != false {
        await p.pass(1)
        if p.game.hud.calling { p.game.hud.calling = false; p.game.tell("answered") } else if p.game.hud.lines != nil { p.game.tap(SIMD2(0.5, 0.8)) }
    }
    guard p.game.hud.lines?.choices.count == 2 else { throw Lost(description: "no choice was offered") }
    await p.picture("choice")
    p.game.choose(ending)
    for _ in 0..<100 where !p.game.hud.finished { await p.pass(1); if p.game.hud.lines != nil { p.game.tap(SIMD2(0.5, 0.8)) } }
    guard p.game.hud.finished, p.store.state.ending == ending else { throw Lost(description: "the story did not end") }
    print("  ending \(ending): \(p.store.story.endings[ending].title)")
}

setvbuf(stdout, nil, _IOLBF, 0)
Task { @MainActor in exit(await play()) }
RunLoop.main.run()
