import Combine
import Foundation
import Metal
import simd

struct Settings: Codable, Equatable {
    var look: Float = 1, bright: Float = 1, invert = false, captions = true, haptics = true, sound = true, steady = false, tapDoors = false, quality = 1   // quality: 0 cool, 1 balanced, 2 best
    static func load() -> Settings { (UserDefaults.standard.data(forKey: "settings").flatMap { try? JSONDecoder().decode(Settings.self, from: $0) }) ?? Settings() }
    func save() { UserDefaults.standard.set(try? JSONEncoder().encode(self), forKey: "settings") }
}

struct Thumbs { var walk = SIMD2<Float>(), look = SIMD2<Float>() }   // walk: right, forward, up to 1. look: radians since the last frame

/// What is written over the picture. Changes seldom; the picture itself never waits for it.
@MainActor final class Hud: ObservableObject {
    struct Dot: Equatable, Identifiable { var id: String, x: Float, y: Float, near: Bool, label: String }
    struct Card: Equatable { var title: String, sub: String }
    struct Paper: Equatable { var title: String, body: String }
    struct Lines: Equatable { var lines: [String], index: Int, choices: [String] }
    @Published var thought: String?
    @Published var caption: String?
    @Published var dots: [Dot] = []
    @Published var card: Card?
    @Published var paper: Paper?
    @Published var lines: Lines?
    @Published var phone = false
    @Published var torch = false
    @Published var hasTorch = false
    @Published var holding: String?
    @Published var loading = false
    @Published var fault: String?
    @Published var hint: String?
    @Published var calling = false
    @Published var finished = false
}

/// A story that runs these rooms by its own rules instead of the pack's. The rooms, doors, walking and light stay the game's.
@MainActor protocol Director: AnyObject {
    /// The same words the pack's events use: "enter lobby", "near landing", "stuck door.front".
    func told(_ what: String)
    func thinks(_ s: String)
    /// Is there anything to say about this thing?
    func offers(_ key: String) -> Bool
    /// A thing or a door was touched. True: that is all that happens.
    func touched(_ key: String) -> Bool
    /// Why a door will not open. nil: it will.
    func refuses(_ door: String) -> (say: String, sound: String?)?
    func light(_ room: String) -> [String: Float]?
    /// Hands are full: nobody walks or touches.
    var still: Bool { get }
}

@MainActor final class Game: ObservableObject {
    weak var director: Director?
    /// The phone is at Jules's ear, 0 to 1, and its light falls on the floor.
    var ear: Float = 0
    /// Something small that lights the room by itself when there is no torch.
    var glow: (at: V3, power: Float)?
    let pack: Pack, store: CaseStore, world = World(), renderer: Renderer, sound: SoundStage?
    let hud = Hud()
    @Published var settings: Settings { didSet { settings.save(); sound?.on = settings.sound } }

    // the person
    var at = V3(), yaw: Float = 0, pitch: Float = 0
    var room = ""
    private(set) var clock: Float = 0
    private var stride_: Float = 0, bob: Float = 0, lean = SIMD2<Float>(), pace: Float = 0, foot = false
    var torchScale: Float = 1, glowWay = V3(0.12, 0.1, 1)
    private var torchYaw: Float = 0, torchPitch: Float = 0, torchPower: Float = 0
    var zoom: Float = 1, zoomGoal: Float = 1
    private var turning: (yaw: Float, pitch: Float, left: Float)?

    // the building
    private(set) var loaded: [String: Room] = [:]
    private var loading: [String: Task<Void, Never>] = [:]
    private var streetReady = false
    private var broken = Set<String>()
    private var levels: [String: [Float]] = [:]
    private var lightSpeed: [String: Float] = [:], flicker: [String: Float] = [:]
    private var oldFilm: MTLTexture?, filmMix: Float = 1
    private var visible: [String] = [], within: [String] = []
    private(set) var seesStreet = false
    private(set) var hands: (room: String, node: String, turn: simd_quatf, amount: Float, putting: Bool, center: V3, size: Float)?
    private var shifts: [String: (from: V3, to: V3, t: Float, over: Float)] = [:]     // things nudged from their place
    var pictureMaker: ((String) -> MTLTexture?)?

    // the story's hand
    struct Script { var name: String, steps: [Step], next = 0, wait: Float = 0 }
    private var scripts: [Script] = []
    private var thoughts: [(String, Float)] = [], thoughtLeft: Float = 0
    private var nearby: Set<String> = []
    private(set) var dread: Float = 0, dreadGoal: Float = 0, dreadSpeed: Float = 0.2
    private var black: Float = 1, blackGoal: Float = 0, blackSpeed: Float = 0.8
    private var drained: Float = 0, drainedGoal: Float = 0
    private var going: (room: String, spot: String)?
    private var cardLeft: Float = 0, captionLeft: Float = 0
    private var raise: (record: String?, left: Float)?
    private var touches: [V4] = []
    private var bag = Set<AnyCancellable>()
    private var saveIn: Float = 2
    var onBump: ((Float) -> Void)?
    /// The title screen: the street, slowly breathing, with no story running.
    private(set) var attract = false
    /// Anything odd the script asked for; the automatic play-through fails on these.
    private(set) var complaints: [String] = []
    var log: ((String) -> Void)?

    static let eyeHeight: Float = 1.60

    init(folder: URL, store: CaseStore, renderer: Renderer, sound: SoundStage?) throws {
        pack = try Pack(url: folder)
        self.store = store
        self.renderer = renderer
        self.sound = sound
        settings = Settings.load()
        sound?.on = settings.sound
        sound?.onCaption = { [weak self] t in MainActor.assumeIsolated { self?.caption(t) } }
        store.events.sink { [weak self] e in self?.heard(e) }.store(in: &bag)
        let s = store.state
        let known = pack.rooms[s.place] != nil
        room = known ? s.place : pack.start.room
        hud.hasTorch = s.flags.contains("torch")
        going = (room, known && s.spot.count >= 5 ? "" : pack.start.spot)
        blackSpeed = 0.7
    }

    func complain(_ s: String) { complaints.append(s); log?("! " + s) }

    /// Show a place behind the title. The spot is written in the pack.
    func showTitle() {
        folded = false
        attract = true
        telling = false
        let t = pack.title3d ?? pack.start
        room = t.room
        going = (t.room, t.spot)
    }
    /// Behind line n of the introduction: a slow walk forward somewhere in the story.
    func showOpening(_ n: Int) {
        guard let o = pack.opening, o.indices.contains(n) else { return }
        folded = false
        attract = true
        telling = true
        going = (o[n].room, o[n].spot)
        blackSpeed = 1.4
    }
    /// Fetch those places while the first line is being read.
    func readyOpening() { folded = false; for o in pack.opening ?? [] { load(o.room) } }
    private var telling = false, dolly: Float = 0
    /// Into the story: a new one, or wherever it was left.
    func begin(at place: String? = nil, spot: String = "") {
        folded = false
        attract = false
        telling = false
        dolly = 0
        hud.hasTorch = store.state.flags.contains("torch")
        if let place { going = (place, spot); blackGoal = 1; blackSpeed = 3; return }
        if !store.state.started { store.send(.start) }
        let s = store.state, known = pack.rooms[s.place] != nil
        going = known ? (s.place, "") : (pack.start.room, pack.start.spot)
        blackGoal = 1
        blackSpeed = 1.2
    }

    /// Everything put down: the city is about to take the phone's memory. `showTitle` or `begin` picks it up again.
    func fold() {
        keep()
        folded = true
        for n in Array(world.places.keys) { drop(n) }
        for t in loading.values { t.cancel() }
        left = [:]
        streetReady = false
        if !outdoors { renderer.street = nil; renderer.rooms = [] }
        room = ""
        going = nil
        sound?.music(nil, fade: 1); sound?.dread(0); sound?.hush(0)
    }
    private var folded = false

    // MARK: the street outside

    /// The open city stands round the building and draws the street. Then this knows only the pavement, to walk on.
    private var outdoors: Bool { renderer.city != nil }
    private lazy var street = pack.rooms.first { $0.value.baked == "street" }?.key ?? "street"
    var isStreet: Bool { room == street }
    var unfolded: Bool { !folded && room != "" }
    var travelling: Bool { going != nil || black > 0.5 }
    /// From the city: what its lamps and tubes are doing, a car's headlamps, and where to look for what can be seen of it.
    var marquee = V4(1, 1, 1, 1), lampLight: (torch: (at: V3, dir: V3, power: Float), across: V3)?, peek: (V3, V3)?
    private var arrival: Carry?, glide: Float = 1, heading = SIMD2<Float>()

    /// Somebody is coming along the street: have this room, its doors and the pavement ready, and let nobody notice.
    func standBy(_ hall: Room) {
        if folded || room == "" || going != nil || attract { folded = false; attract = false; telling = false; going = nil; (black, blackGoal, filmMix, eyeOpen) = (0, 0, 1, 1); room = street }
        world.near = [street, hall.name]
        load(street)
        if loaded[hall.name] == nil { arrive(hall.name, Place(room: hall), hall) }
        left[hall.name] = nil
    }
    func standsBy(_ n: String) -> Bool { unfolded && loaded[n] != nil && streetReady }
    /// While somebody else has the player: doors finish their swing and lamps their change.
    func tend(_ dt: Float, person: SIMD2<Float>) {
        clock += dt
        if !left.isEmpty { release(after: 12) }
        var p = V3(person, at.z)
        swing(dt, &p)
        light(dt)
    }
    func take(_ c: Carry) {
        at = V3(c.at, 0.16); (yaw, pitch) = (Self.wrap(c.yaw), c.pitch); (torchYaw, torchPitch) = (yaw, pitch)
        pace = min(1.75, simd_length(c.pace)); if pace > 0.05 { heading = simd_normalize(c.pace) }
        stride_ = c.step * 0.66; foot = c.foot; bob = min(1, c.bob); lean = .zero
        arrival = c; glide = 0
        renderer.prints?.soaked(renderer.city?.rain.weather.now.wet ?? 1)          // in out of the rain
        (black, blackGoal) = (0, 0)
        room = street
        if let f = world.floor(at) { at.z = f.z }
        nearby = []
        tidy(walked: true)
        see()
    }
    func hand() -> Carry {
        let s = shot()
        return Carry(at: SIMD2(at.x, at.y), yaw: yaw, pitch: pitch, pace: heading * pace, step: min(1, stride_ / 0.66), foot: foot, bob: bob, eye: s.eye, lookYaw: s.yaw, lookPitch: s.pitch, fov: s.fov)
    }
    /// The city has come up behind the rooms, or gone.
    func cityCame() { load(street); tidy(walked: true) }
    func cityWent() { drop(street); if !folded, room != "" { tidy(walked: true) } }
    /// 0 to 1: the widest leaf of these doors.
    func stands(open use: String, in r: String) -> Float { world.leaves.values.filter { $0.place == r && $0.use == use }.map(\.amount).max() ?? 0 }
    func shut(_ use: String, in r: String) { for l in world.leaves.values where l.place == r && l.use == use { pose(r, l.info.name, 0, held: false) } }
    /// Next door. With the city outside, the pavement leads to the doors on it and nowhere else.
    private func around(_ r: String) -> [String] {
        guard outdoors, r == street else { return pack.neighbours(r) }
        return pack.joins.filter { ($0.a == r || $0.b == r) && $0.door != nil }.map { $0.a == r ? $0.b : $0.a }
    }

    // MARK: conditions

    func holds(_ c: Check?) -> Bool { c?.words.allSatisfy(holds) ?? true }
    func holds(_ phrase: String) -> Bool {
        if phrase.hasPrefix("!") { return !holds(String(phrase.dropFirst())) }
        for (op, f) in [(">=", { $0 >= $1 }), ("<", { $0 < $1 }), ("=", { $0 == $1 })] as [(String, (Int, Int) -> Bool)] {
            if phrase.hasPrefix("solved"), let r = phrase.range(of: op), let n = Int(phrase[r.upperBound...]) { return f(store.solved, n) }
        }
        let w = phrase.split(separator: " ", maxSplits: 1).map(String.init), k = w.count > 1 ? w[1] : ""
        switch w[0] {
        case "flag": return store.state.flags.contains(k)
        case "read": return store.isRead(k)
        case "found": return store.state.found.contains(k)
        case "available": return store.isAvailable(k)
        case "room": return room == k
        case "ending": return store.state.ending != nil
        case "confession": return store.state.checkpoint?.scene == .confession
        case "ring": return store.state.checkpoint?.scene == .ring || store.state.checkpoint?.scene == .call
        case "accuse": return store.canAccuse
        case "nightshift": return store.nightShiftFound
        case "torchlit": return hud.torch
        case "power": return !store.state.flags.contains("power.off")
        default: complain("unknown condition \(phrase)"); return false
        }
    }
    func flag(_ n: String) { if !store.state.flags.contains(n) { store.send(.flag(n)) } }

    // MARK: events

    func tell(_ what: String) {
        if attract { return }
        log?("- " + what)
        if let director { return director.told(what) }
        for r in pack.events where r.on == what && holds(r.when) {
            if let o = r.once { if store.state.flags.contains(o) { continue }; flag(o) }
            run(what, r.do)
        }
    }
    func run(_ name: String, _ steps: [Step]) { scripts.append(Script(name: name, steps: steps)) }
    var missing: [String] { pack.neighbours(room).filter { !ready($0) }.map { "\($0)\(loading[$0] == nil ? " idle" : " loading")\(broken.contains($0) ? " broken" : "")" } }
    var surrounded: Bool { around(room).allSatisfy { ready($0) || broken.contains($0) } }     // everything through the doors is in
    var busy: Bool { !scripts.isEmpty || going != nil || black > 0.4 }

    private func heard(_ e: CaseEvent) {
        switch e {
        case .found(let id): tell("found \(id)")
        case .opened(let id, _): tell("opened \(id)")
        case .deduced(let q, _): tell("deduced \(q + 1)")
        case .connected(let q, _): tell("connected \(q + 1)")
        case .accused(let id, let right): tell(right ? "accused right" : "accused \(id)")
        case .theory(let id): tell("theory \(id)")
        case .arrived(let ids): if !ids.isEmpty { sound?.play("phone_buzz", volume: 0.5); onBump?(0.4) }
        case .listening(let on): sound?.hush(on ? 1 : 0)
        case .lower: lowerPhone()
        case .ended: break
        case .cue(let n): cue(n)
        case .restarted: restart()
        default: break
        }
    }
    private func cue(_ n: String) {
        let names = ["pin": "paper", "unpin": "paper", "solve": "music_deduction", "miss": "phone_down", "notify": "phone_buzz", "flip": "page_turn"]
        if let s = names[n] { sound?.play(s, volume: 0.5) } else if sound?.catalogue[n] != nil { sound?.play(n, volume: 0.6) }
        if n == "solve" { onBump?(0.9) } else if n == "miss" { onBump?(0.6) } else if n == "pin" || n == "unpin" { onBump?(0.2) }
    }

    // MARK: words

    func think(_ s: String, first: Bool = false) {
        if let director { log?("  “\(s)”"); return director.thinks(s) }
        guard hud.thought != s, !thoughts.contains(where: { $0.0 == s }) else { return }
        let t = 2.0 + Float(s.count) * 0.05
        if first { thoughts = [(s, t)]; thoughtLeft = 0 } else { thoughts.append((s, t)) }
        log?("  “\(s)”")
    }
    func caption(_ s: String) { if settings.captions { hud.caption = s; captionLeft = 2.6 } }

    // MARK: rooms coming and going

    private func ready(_ n: String) -> Bool { pack.rooms[n]?.baked == "street" ? streetReady : loaded[n] != nil }

    func load(_ n: String) {
        guard !ready(n), loading[n] == nil, !broken.contains(n), let info = pack.rooms[n] else { return }
        let r = renderer
        loading[n] = Task { [weak self] in
            do {
                if info.baked == "street" {
                    let folder = r.shelf.folder.appendingPathComponent("rooms/street")
                    if r.city != nil {
                        let p = try await Task.detached(priority: .userInitiated) { try Place(name: n, folder: folder) }.value
                        guard let self else { return }
                        guard !self.folded else { self.loading[n] = nil; return }
                        self.streetReady = true
                        self.arrive(n, p, nil)
                        self.loading[n] = nil
                        return
                    }
                    let (s, p) = try await Task.detached(priority: .userInitiated) { (try r.openStreet(), try Place(name: n, folder: folder)) }.value
                    guard let self else { return }
                    guard !self.folded else { self.loading[n] = nil; return }
                    if !self.outdoors { self.renderer.street = s }
                    self.streetReady = true
                    self.arrive(n, p, nil)
                } else {
                    let q = try await Task.detached(priority: .userInitiated) { try r.open(n) }.value
                    guard self?.folded != true else { self?.loading[n] = nil; return }
                    self?.arrive(n, Place(room: q), q)
                }
            } catch {
                self?.broken.insert(n)
                if self?.room == n { self?.hud.fault = error.localizedDescription }
                self?.complain("\(n) will not load: \((error as NSError).localizedDescription)")
            }
            self?.loading[n] = nil
        }
    }

    private func arrive(_ n: String, _ p: Place, _ r: Room?) {
        world.add(p)
        loaded[n] = r
        for d in p.meta.doors + (p.meta.slides ?? []) {
            guard let l = world.leaf(n, d.name) else { continue }
            if !l.isDoor { l.box = r?.bounds(of: d.name) }
            if store.state.flags.contains("freed.\(l.use)") { l.freed = true }
            r?.set(d.name, l.matrix)
        }
        levels[n] = r.map { targets(n, $0) } ?? streetTargets()
        r?.levels = levels[n]!
        for s in p.meta.sounds { if let k = noise(s.sound, ["loop_"]) { sound?.emit(id: "\(n).\(s.id)", sound: k, at: s.at, volume: s.volume) } }
        for r in pack.events where r.on == "load \(n)" && holds(r.when) { for s in r.do { apply(s, instant: true) } }
    }

    private func drop(_ n: String) {
        guard let p = world.places[n] else { return }
        for s in p.meta.sounds { sound?.stop(id: "\(n).\(s.id)") }
        world.remove(n)
        loaded[n] = nil
        if pack.rooms[n]?.baked == "street" { if !outdoors { renderer.street = nil }; streetReady = false }
    }

    /// When each room that is no longer needed was left. Somebody hovering in a doorway must not have the next place taken away and fetched again.
    private var left: [String: Float] = [:]
    private func release(after s: Float) {
        for (n, t) in left where clock - t >= s { left[n] = nil; drop(n) }
    }
    /// The phone is short of memory.
    @discardableResult func lighten() -> Bool { let any = !left.isEmpty; release(after: 0); return any }

    /// Keep this room and its neighbours; let the rest go, at once if we were taken somewhere else, after a while if we walked.
    private func tidy(walked: Bool) {
        world.near = Set([room] + around(room))
        let near = [room] + around(room) + (telling ? pack.opening!.map(\.room) : attract || outdoors && isStreet ? [] : pack.rooms[room]?.ahead ?? [])
        for n in near { left[n] = nil }
        for n in Array(world.places.keys) where !near.contains(n) && left[n] == nil { left[n] = clock }
        if !walked { release(after: 0) }
        for n in near { load(n) }
        hud.loading = !ready(room)
        if ready(room) { hud.fault = nil }
    }

    private func targets(_ n: String, _ r: Room) -> [Float] {
        var set: [String: Float] = [:]
        for l in pack.rooms[n]?.levels ?? [] where holds(l.when) { set = l.set }
        if let d = attract ? nil : director?.light(n) { set.merge(d) { $1 } }
        return r.file.meta.layers.map { set[$0] ?? 1 }
    }
    private func streetTargets() -> [Float] {
        var set: [String: Float] = [:]
        for (_, i) in pack.rooms where i.baked == "street" { for l in i.levels ?? [] where holds(l.when) { set = l.set } }
        return ["night", "neon", "house", "name"].map { set[$0] ?? 1 }
    }

    // MARK: sounds by the names rooms use

    private func noise(_ n: String, _ prefixes: [String] = [""], _ suffixes: [String] = [""]) -> String? {
        guard let c = sound?.catalogue else { return nil }
        let k = pack.hums?[n] ?? n.replacingOccurrences(of: ".", with: "_")
        for p in prefixes + [""] { for s in suffixes + [""] where c[p + k + s] != nil { return p + k + s } }
        return nil
    }
    func play(_ n: String, at p: V3? = nil, volume: Float = 1) {
        if sound != nil, noise(n) == nil { complain("no sound \(n)"); return }
        if let k = noise(n) { sound?.play(k, at: p, volume: volume) }
    }

    // MARK: one frame

    func update(_ dt0: Float, _ thumbs: Thumbs) {
        let dt = min(dt0, 0.05)
        clock += dt
        if telling, going == nil { dolly = min(1.6, dolly + dt * 0.075) }
        let still = attract || director?.still == true || hud.phone || hud.paper != nil || hud.calling || hud.finished
        if !left.isEmpty { release(after: 12) }
        travel(dt)
        look(still ? .zero : thumbs.look, dt)
        let free = !still && going == nil && hands == nil && hud.lines == nil
        step(free ? thumbs.walk : .zero, dt)
        if !attract, going == nil { doorHand.step(dt) } else { doorHand.drop() }
        swing(dt, &at)
        glide = min(1, glide + dt / 0.8)
        hold(dt)
        nudge(dt)
        proximity()
        direct(dt)
        words(dt)
        light(dt)
        see()
        if !still { point() } else if !hud.dots.isEmpty { hud.dots = [] }
        sound?.listener(position: at + V3(0, 0, Self.eyeHeight), yaw: yaw)
        if let sound { LiveSound.of(sound).inside(yaw: yaw) }
        saveIn -= dt
        if saveIn < 0, going == nil, !attract, ready(room) {
            saveIn = 2
            stand()
        }
    }
    private func swing(_ dt: Float, _ person: inout V3) {
        for l in world.swing(dt, person: &person) {
            loaded[l.place]?.set(l.info.name, l.matrix)
            if l.amount == 0 { let p = middle(l); if let k = noise(l.info.sound, ["door_", ""], ["_close"]) { sound?.play(k, at: p, volume: 0.8) }; l.goal = nil }
        }
    }
    private func stand() { store.send(.stand(place: room, spot: [at.x, at.y, at.z, yaw, pitch].map { ($0 * 1000).rounded() / 1000 })) }

    /// The game is about to be put away: write down exactly where we are.
    func keep() {
        if going == nil, !attract, ready(room) { stand() }
        store.flush()
    }

    private func travel(_ dt: Float) {
        if let g = going {
            // During the introduction the last place stays up until the next one is there. Nobody should read in the dark.
            if telling, !ready(g.room), !broken.contains(g.room) { load(g.room); return }
            blackGoal = 1
            guard black > 0.98 || clock < 0.2 else { return }
            if room != g.room || !ready(g.room) {
                room = g.room
                tidy(walked: false)
                guard ready(g.room) else { return }
            }
            let place = world.places[g.room]!
            let s = store.state
            if g.spot.isEmpty, s.place == g.room, s.spot.count >= 5, world.fits(V3(s.spot[0], s.spot[1], s.spot[2]), slack: 0.05) != nil {
                at = V3(s.spot[0], s.spot[1], s.spot[2])
                (yaw, pitch) = (s.spot[3], s.spot[4])
            } else if let p = place.meta.spots[g.spot] ?? place.meta.spots.sorted(by: { $0.key < $1.key }).first?.value {
                if place.meta.spots[g.spot] == nil, !g.spot.isEmpty { complain("no spot \(g.spot) in \(g.room)") }
                at = p.at
                let d = simd_normalize(p.look - (p.at + V3(0, 0, Self.eyeHeight)))
                (yaw, pitch) = (atan2(d.x, d.y), asin(d.z))
            }
            if let f = world.floor(at) { at.z = f.z }
            (torchYaw, torchPitch) = (yaw, pitch)
            going = nil
            blackGoal = 0
            filmMix = 1
            dolly = 0
            entered(from: nil)
        }
    }

    private func entered(from old: String?) {
        tidy(walked: old != nil)
        sound?.enter(zone: outdoors && isStreet ? "oldtown" : pack.rooms[room]?.sound ?? room, fade: old == nil ? 0.6 : 2.2)
        nearby = []
        tell("enter \(room)")
    }

    private func look(_ d: SIMD2<Float>, _ dt: Float) {
        if var t = turning {
            if simd_length(d) > 0.004 { turning = nil } else {
                let k = min(1, dt * 3.2 / max(0.3, t.left))
                yaw += Self.wrap(t.yaw - yaw) * k * 1.4
                pitch += (t.pitch - pitch) * k * 1.4
                t.left -= dt
                turning = t.left < -0.6 ? nil : t
            }
        }
        lean = simd_mix(lean, d, SIMD2(repeating: min(1, dt * 22)))
        yaw = Self.wrap(yaw + lean.x / zoom)
        pitch = max(-1.35, min(1.35, pitch + lean.y / zoom))
        zoom += (zoomGoal - zoom) * min(1, dt * 9)
        let k = min(1, dt * 9)
        torchYaw += Self.wrap(yaw - torchYaw) * k
        torchPitch += (pitch - torchPitch) * k
        torchPower += ((hud.torch ? 1 : 0) - torchPower) * min(1, dt * 24)
    }
    static func wrap(_ a: Float) -> Float { atan2(sin(a), cos(a)) }

    func face(_ p: V3, over: Float = 1) {
        let d = simd_normalize(p - (at + V3(0, 0, Self.eyeHeight)))
        turning = (atan2(d.x, d.y), max(-1.2, min(1.2, asin(d.z))), over)
    }

    /// Held up at an open door: the way round it (World.round), for how long already, and how long until it is looked for again.
    private var aside: (points: [V3], through: V3)?, held: Float = 0, tired: Float = 0
    private func step(_ w: SIMD2<Float>, _ dt: Float) {
        let l = min(1, simd_length(w)), goal = l < 0.08 ? 0 : l * 1.75 * (1 - 0.25 * dread)
        pace += (goal - pace) * min(1, dt * 8)
        guard pace > 0.02, l > 0.02 || pace > 0.3 else { bob *= exp(-dt * 6); aside = nil; held = 0; if let sound { LiveSound.of(sound).halted(at, dt: dt) }; return }
        let d = l > 0.02 ? w / max(simd_length(w), 1e-4) : SIMD2(0, 0)
        let way = V3(cos(yaw), -sin(yaw), 0) * d.x + V3(sin(yaw), cos(yaw), 0) * d.y
        heading = SIMD2(way.x, way.y)
        var (p, floor) = world.walk(at, by: way * pace * dt)
        let asked = pace * dt; tired -= dt
        if var r = aside {                                             // on the way round a door that stands open, as long as they still want to go through
            while let f = r.points.first, simd_length(V3(f.x - at.x, f.y - at.y, 0)) < 0.09 { r.points.removeFirst() }
            if let f = r.points.first, simd_dot(way, r.through) > 0.2 {
                let to = V3(f.x - at.x, f.y - at.y, 0); (p, floor) = world.walk(at, by: simd_normalize(to) * min(asked, simd_length(to)))
                held = simd_length(V3(p.x - at.x, p.y - at.y, 0)) < asked * 0.3 ? held + dt : 0; aside = held > 0.25 ? nil : r; if aside == nil { held = 0; tired = 0.2 }
            } else { aside = nil; held = 0 }
        } else {
            held = simd_length(V3(p.x - at.x, p.y - at.y, 0) - way * asked) > asked * 0.4 ? held + dt : 0          // stopped, or put off to one side
            if held > 0.08, tired <= 0 { aside = world.round(at, way, wide: held > 0.25); tired = 0.1; if aside != nil { held = 0 } }
        }
        let gone = simd_length(V3(p.x - at.x, p.y - at.y, 0))
        at.x = p.x
        at.y = p.y
        at.z += (p.z - at.z) * min(1, dt * 14)
        stride_ += gone
        if let f = floor, let sound { LiveSound.of(sound).afoot(at, heading: heading, dt: dt, on: LiveSound.floor(f.surface), wet: f.wet ? 1 : 0) }
        bob += (min(1, gone / max(dt, 1e-3) / 1.4) - bob) * min(1, dt * 6)
        if stride_ > 0.66 {
            stride_ -= 0.66
            foot.toggle()
            if let f = floor { if let sound, !LiveSound.of(sound).on { sound.step(surface: f.surface, wet: f.wet) } }
            if let f = floor { renderer.prints?.land(V3(at.x, at.y, f.z), heading, left: foot, surface: f.surface, wet: f.wet, now: clock) }          // Prints.swift
            if bob > 0.4 { onBump?(0.12) }
        }
        // Both maps know the sill of a door on to the street. Standing on it is not going in and out.
        if let n = floor?.place.name, n != room, !(outdoors && (n == street ? at.y > 0.34 : isStreet && at.y < 0.6)) {
            let old = room
            oldFilm = film(old)
            filmMix = 0
            room = n
            entered(from: old)
        }
    }

    private func proximity() {
        guard let p = world.places[room], going == nil else { return }
        for (n, s) in p.meta.spots {
            let d = simd_length(V3(s.at.x - at.x, s.at.y - at.y, 0))
            if d < 1.2, abs(s.at.z - at.z) < 1, !nearby.contains(n) { nearby.insert(n); tell("near \(n)") }
            else if d > 2.2 { nearby.remove(n) }
        }
    }

    // MARK: running the script

    private func direct(_ dt: Float) {
        var i = 0
        while i < scripts.count {
            scripts[i].wait -= dt
            while scripts[i].wait <= 0, scripts[i].next < scripts[i].steps.count {
                let s = scripts[i].steps[scripts[i].next]
                if s.verb == .hush || s.verb == .black || s.verb == .face { scripts[i].wait = s.number("hold") ?? 0 }
                scripts[i].next += 1
                if s.verb == .wait { scripts[i].wait = s.number; break }
                apply(s, instant: false)
                if s.verb == .go { scripts[i].wait = 0.05; break }
            }
            if scripts[i].next >= scripts[i].steps.count, scripts[i].wait <= 0 { scripts.remove(at: i) } else { i += 1 }
            if going != nil { break }
        }
        dread += max(-dreadSpeed * dt, min(dreadSpeed * dt, dreadGoal - dread))
        black += max(-blackSpeed * dt, min(blackSpeed * dt, blackGoal - black))
        drained += max(-0.4 * dt, min(0.4 * dt, drainedGoal - drained))
        sound?.dread(dread)
        if var r = raise {
            r.left -= dt
            raise = r
            if r.left < 0 { raise = nil; raisePhone(r.record) }
        }
    }

    /// "room/name" or a name in this room.
    private func named(_ s: String) -> (room: String, name: String) {
        let p = s.split(separator: "/", maxSplits: 1).map(String.init)
        return p.count == 2 ? (p[0], p[1]) : (room, s)
    }
    private func position(_ s: Step) -> V3? {
        if let p = s.point("at") { return p }
        guard let n = s.text("at") else { return nil }
        let q = named(n)
        guard let m = world.places[q.room]?.meta else { return nil }
        if let u = m.uses.first(where: { $0.id == q.name }) { return u.center }
        if let u = m.spots[q.name] { return u.look }
        if let u = m.sounds.first(where: { $0.id == q.name }) { return u.at }
        if let l = world.leaf(q.room, q.name) { return middle(l) }
        complain("no place called \(n)")
        return nil
    }
    private func middle(_ l: Leaf) -> V3 {
        if let b = l.box { return (b.lo + b.hi) / 2 }
        let (a, b) = l.line
        return (a + b) / 2 + V3(0, 0, 1.1)
    }

    func apply(_ s: Step, instant: Bool) {
        let over = instant ? 0 : s.number("over")
        switch s.verb {
        case .think: think(s.text, first: s.number("now") == 1)
        case .find: find(s.text, early: s.text("early"), quiet: s.number("quiet") == 1, delay: s.number("delay") ?? 0.9)
        case .open: if store.open(record: s.text), s.number("quiet") != 1 { raise = (s.text, s.number("delay") ?? 0.5) }
        case .sound: play(s.text, at: position(s), volume: s.number("volume") ?? 1)
        case .loop: if let k = noise(s.text, ["loop_"]) { sound?.emit(id: s.text("id") ?? s.text, sound: k, at: position(s) ?? at, volume: s.number("volume") ?? 1) } else if sound != nil { complain("no sound \(s.text)") }
        case .stop: sound?.stop(id: s.text)
        case .flag: flag(s.text); if s.text == "torch" { hud.hasTorch = true }
        case .unflag: store.send(.unflag(s.text))
        case .wait: break
        case .light: lightSpeed[s.text] = 1 / max(0.05, over ?? 1.5); if let f = s.number("flicker") { flicker[s.text] = f }
        case .dread: dreadGoal = s.number; dreadSpeed = instant ? 9 : abs(s.number - dread) / max(0.1, over ?? 3)
        case .turn:
            let q = named(s.text), to = s.number("to") ?? 1
            guard let l = world.leaf(q.room, q.name) else { if world.places[q.room] != nil { complain("no door \(s.text)") }; return }
            for k in s.number("single") == 1 ? [l] : world.pair(l) {
                if instant { k.amount = to; k.goal = nil; loaded[k.place]?.set(k.info.name, k.matrix) } else { k.goal = to; k.freed = true }
            }
        case .move:
            let q = named(s.text), by = s.point("by") ?? V3()
            guard let r = loaded[q.room], r.nodeIndex[q.name] != nil else { if loaded[q.room] != nil { complain("no part \(s.text)") }; return }
            let was = shifts["\(q.room)/\(q.name)"]?.to ?? V3()
            shifts["\(q.room)/\(q.name)"] = (instant ? by : was, by, instant ? 1 : 0, max(0.01, over ?? 0.5))
            if instant { var m = matrix_identity_float4x4; m.columns.3 = V4(by, 1); r.set(q.name, m) }
        case .hide, .show:
            let q = named(s.text)
            if let r = loaded[q.room] { if r.nodeIndex[q.name] == nil { complain("no part \(s.text)") }; r.show(q.name, s.verb == .show) }
        case .go: going = (s.text, s.text("spot") ?? ""); if let o = s.number("over") { blackSpeed = 1 / max(0.05, o) } else { blackSpeed = 1.6 }
        case .phone: raise = (nil, 0.1)
        case .lower: lowerPhone()
        case .torch: hud.torch = s.number > 0; if hud.torch { hud.hasTorch = true; flag("torch") }
        case .face: if let p = position(s) ?? world.places[room]?.meta.uses.first(where: { $0.id == s.text })?.center ?? world.places[room]?.meta.spots[s.text]?.look { face(p, over: over ?? 1) }
        case .card: hud.card = .init(title: s.text, sub: s.text("sub") ?? ""); cardLeft = 4.2
        case .music: sound?.music(s.text.isEmpty || s.text == "none" ? nil : s.text, fade: over ?? 3)
        case .hush: sound?.hush(s.number)
        case .paper: hud.paper = .init(title: s.text, body: s.text("body") ?? ""); sound?.play("paper")
        case .black: blackGoal = s.number; blackSpeed = 1 / max(0.05, over ?? 1); if instant { black = blackGoal }
        case .drained: drainedGoal = s.number
        case .scene: scene(s.text)
        case .lift: let q = named(s.text); lift(q.room, q.name)
        case .picture: renderer.glare[s.text] = s.number("level") ?? 1
        case .building: sound?.building = s.number > 0
        case .call: hud.calling = true
        case .rule: touch(thing: s.text)
        }
    }

    func find(_ id: String, early: String?, quiet: Bool = false, delay: Float = 0.9) {
        if store.find(record: id) {
            onBump?(0.5)
            if !quiet { raise = (id, delay) }
        } else { think(early ?? "I don’t know what I’m looking at yet.", first: true) }
    }

    // MARK: the phone

    func raisePhone(_ record: String? = nil) {
        guard !hud.phone, going == nil else { return }
        putDown()
        hud.phone = true
        wanted = record
        play("phone_up", volume: 0.7)
        tell("phone")
    }
    /// The record the phone should be showing when it comes up.
    @Published var wanted: String?
    func lowerPhone() {
        guard hud.phone else { return }
        hud.phone = false
        wanted = nil
        play("phone_down", volume: 0.7)
        tell("phone down")
    }
    func toggleTorch() {
        guard hud.hasTorch else { return }
        hud.torch.toggle()
        play(hud.torch ? "torch_on" : "torch_off", volume: 0.6)
        onBump?(0.3)
    }

    // MARK: touching

    private var lens: Renderer.Lens { Renderer.lens(shot(), aspect: aspect) }
    var aspect: Float = 0.46

    /// A direction from the eye through a point on screen (0...1 from the top left).
    func ray(_ p: SIMD2<Float>) -> V3 {
        let l = lens
        return simd_normalize(l.fwd + l.right * ((p.x * 2 - 1) / l.scale.x) + l.up * ((1 - p.y * 2) / l.scale.y))
    }
    func screen(_ p: V3) -> SIMD2<Float>? {
        let q = lens.viewProj * V4(p, 1)
        guard q.w > 0.1 else { return nil }
        return SIMD2(q.x / q.w * 0.5 + 0.5, 0.5 - q.y / q.w * 0.5)
    }
    var eye: V3 { shot().eye }

    private func usable(_ r: String, _ u: RoomFile.Use) -> Bool {
        if let n = u.node, let q = loaded[r], let i = q.nodeIndex[n], q.hidden.contains(i) { return false }
        // Once open, a cupboard gives way to what is in it. (Its doors still answer.)
        if pack.behind.contains(where: { $0.key.hasPrefix(r + "/") && $0.value.contains(u.id) }), world.leaves.values.contains(where: { $0.place == r && $0.use == u.id && $0.amount > 0.5 }) { return false }
        if let first = pack.behind["\(r)/\(u.id)"], !first.allSatisfy({ d in world.leaves.values.contains { $0.place == r && $0.use == d && $0.amount > 0.5 } }) { return false }
        // Things nobody has written a line for are not offered.
        if let director, !world.leaves.values.contains(where: { $0.place == r && $0.use == u.id }) { return director.offers("\(r)/\(u.id)") }
        return pack.things["\(r)/\(u.id)"] != nil || u.record != nil || u.lift || world.leaves.values.contains { $0.place == r && $0.use == u.id }
    }
    private func shift(_ r: String, _ n: String) -> float4x4? {
        guard let q = loaded[r], let i = q.nodeIndex[n] else { return nil }
        return q.nodes[i].held.x > 0.5 ? nil : q.nodes[i].m
    }

    func pick(_ p: SIMD2<Float>) -> World.Hit? {
        world.touch(eye, ray(p), in: within, doors: pack.joins.filter { $0.a == room || $0.b == room }.compactMap(\.door), extra: usable, moved: shift)?.hit
    }

    /// A tap. Returns what it landed on, for the harness.
    @discardableResult func tap(_ p: SIMD2<Float>) -> String? {
        if hud.phone || going != nil || director?.still == true { return nil }
        if hud.paper != nil { closePaper(); return "paper" }
        if hud.lines != nil { advance(); return "lines" }
        if hands != nil { putDown(); return "hands" }
        guard let h = pick(p) else {
            if pack.rooms[room]?.baked == "street" {
                let d = ray(p)
                if d.z < -0.02 { let t = -at.z - Self.eyeHeight, q = at + d * (t / d.z); touches.append(V4(q.x, q.y, clock, 1)); sound?.step(surface: "asphalt", wet: true) }
            }
            return nil
        }
        switch h {
        case .leaf(let l): use(l); return "\(l.place)/\(l.info.name)"
        case .use(let r, let u): touch(r, u); return "\(r)/\(u.id)"
        }
    }

    func touch(_ r: String, _ u: RoomFile.Use) {
        log?("touch \(r)/\(u.id)")
        onBump?(0.25)
        let key = "\(r)/\(u.id)"
        // The front of a cupboard and the cupboard are one thing to a finger.
        if let l = world.leaves.values.filter({ $0.place == r && $0.use == u.id }).min(by: { $0.info.name < $1.info.name }) { use(l); return }
        if touch(thing: key) || director != nil { return }
        if u.lift, let n = u.node { lift(r, n) }
        if let id = u.record { find(id, early: nil, delay: u.lift ? 1.6 : 0.9) }
    }
    @discardableResult func touch(thing key: String) -> Bool {
        if let director { return director.touched(key) }
        guard let rules = pack.things[key] else { return false }
        for r in rules where holds(r.when) {
            if let o = r.once { if store.state.flags.contains(o) { continue }; flag(o) }
            run(key, r.do)
            return true
        }
        return false
    }

    /// Why a door will not open, or nil if it will.
    func refusal(_ l: Leaf) -> (say: String, sound: String?)? {
        if let director { return director.refuses(l.use) ?? l.info.locked.map { ($0, nil) } }
        if let k = pack.locks[l.use] { return holds(k.until) ? nil : (k.say ?? "Locked.", k.sound) }
        return l.info.locked.map { ($0, nil) }
    }
    func use(_ l: Leaf) {
        let key = "\(l.place)/\(l.use)"
        if touch(thing: key) {                                       // the story has an answer for it, and the hand tries it all the same
            if l.amount == 0, refusal(l) != nil { _ = doorHand.take(l) { [weak self] in if let self, let k = self.noise(l.info.sound, ["door_", ""], ["_stuck"]) { self.sound?.play(k, at: self.middle(l), volume: 0.5) } } }
            return
        }
        if !doorHand.take(l, then: { [weak self] in self?.work(l) }) { work(l) }
    }
    /// Jules's hand on the doors (DoorHand.swift), and what it asks for: a step closer, and the eyes back up afterwards.
    private(set) lazy var doorHand = DoorHand(self)
    func nudge(to d: V3) { let p = world.walk(at, by: d).at; at.x = p.x; at.y = p.y; at.z = p.z }
    var turningDone: Bool { turning == nil || turning!.left < 0 }
    func level(_ p: Float) { turning = (yaw, p, 0.5) }
    /// The door is tried: it gives, it sticks, or it is locked.
    private func work(_ l: Leaf) {
        if let no = refusal(l) {
            think(no.say, first: true)
            if let k = no.sound { play(k, at: middle(l)) } else if let k = noise(l.info.sound, ["door_", ""], ["_stuck"]) ?? noise("door_chain_rattle") { sound?.play(k, at: middle(l)) }
            onBump?(0.6)
            return
        }
        if !l.freed {
            sticky[l.use, default: 0] += 1
            if l.info.stiff > 0.3, sticky[l.use]! < 2 {
                if let k = noise(l.info.sound, ["door_", ""], ["_stuck", "_stick"]) { sound?.play(k, at: middle(l)) }
                onBump?(0.7)
                tell("stuck \(l.use)")
                return
            }
            release(l)
        }
        // Somewhere still loading: give it a moment, and say nothing about it.
        let open = l.amount < 0.5
        for k in world.pair(l) { k.goal = open ? 1 : 0; k.freed = true; if open, k.speed < 0.4 { k.speed = 0.5 } }
        if open {
            if let k = noise(l.info.sound, ["door_", ""], ["_open"]) { sound?.play(k, at: middle(l)) }
            tell("open \(l.use)")
        }
        onBump?(0.4)
    }
    private var sticky: [String: Int] = [:]
    /// Hold a door at some angle by hand, without a sound. Let go of it and it is an ordinary door again.
    func pose(_ r: String, _ n: String, _ amount: Float, held: Bool = true) {
        guard let l = world.leaf(r, n) else { return }
        l.held = held; l.goal = nil; l.speed = 0; l.amount = amount
        loaded[r]?.set(n, l.matrix)
    }
    func reveal(_ r: String, _ node: String, _ on: Bool) { loaded[r]?.show(node, on) }
    func isIn(_ r: String) -> Bool { loaded[r] != nil && going == nil }
    func release(_ l: Leaf) {
        for k in world.pair(l) { k.freed = true }
        flag("freed.\(l.use)")
        tell("freed \(l.use)")
    }

    // Doors under a finger.
    private var dragging: (leaf: Leaf, lift: Float)?
    func grab(_ p: SIMD2<Float>) -> Bool {
        guard !hud.phone, director?.still != true, going == nil, hands == nil, hud.lines == nil, hud.paper == nil, !settings.tapDoors, case .leaf(let l)? = pick(p), refusal(l) == nil else { return false }
        if l.isDoor {   // only by the edge with the handle, so looking around near a door still works
            let (a, b) = l.line
            guard let q = screen(a + (b - a) * 0.88 + V3(0, 0, 1.1)), abs(q.x - p.x) < 0.16, abs(q.y - p.y) < 0.16 else { return false }
        }
        dragging = (l, 0); if !doorHand.busy { _ = doorHand.take(l, dragging: true, then: {}) }
        return true
    }
    func pull(_ d: SIMD2<Float>, _ dt: Float) {
        guard var g = dragging else { return }
        let l = g.leaf
        if !l.freed {
            g.lift -= d.y
            dragging = g
            if l.info.stiff > 0.3, sticky[l.use, default: 0] == 0, abs(g.lift) > 0.015 || abs(d.x) > 0.01 {      // it sticks once for everybody, by hand too
                sticky[l.use] = 1; dragging = nil
                if let k = noise(l.info.sound, ["door_", ""], ["_stuck", "_stick"]) { sound?.play(k, at: middle(l)) }
                onBump?(0.7); tell("stuck \(l.use)")
                return
            }
            if g.lift > 0.07 { release(l); if let k = noise(l.info.sound, ["door_", ""], ["_open"]) { sound?.play(k, at: middle(l)) }; onBump?(0.9) }
            return
        }
        func handle(_ a: Float) -> SIMD2<Float>? {
            let was = l.amount
            l.amount = a
            defer { l.amount = was }
            if let b = l.box { return screen((l.matrix * V4((b.lo + b.hi) / 2, 1)).xyz) }
            let (p, q) = l.line
            return screen(p + (q - p) * 0.9 + V3(0, 0, 1.1))
        }
        guard let a = handle(l.amount), let b = handle(min(1, l.amount + 0.04)) else { return }
        var j = (b - a) / 0.04
        if simd_length(j) < 0.12 { j = SIMD2(0, -0.35) }
        let k = simd_clamp(simd_dot(d, j) / simd_length_squared(j), -0.2, 0.2)
        if l.amount < 0.02, k > 0, let n = noise(l.info.sound, ["door_", ""], ["_open"]) { sound?.play(n, at: middle(l), volume: 0.8); tell("open \(l.use)") }
        for q in world.pair(l) { q.held = true; q.goal = nil; q.speed = simd_mix(q.speed, k / max(dt, 0.004), 0.35); q.amount = simd_clamp(q.amount + k, 0, 1); loaded[q.place]?.set(q.info.name, q.matrix) }
    }
    func letGo() {
        guard let g = dragging else { return }
        doorHand.held = false
        for q in world.pair(g.leaf) { q.held = false; if q.amount < 0.08 { q.goal = 0 } }
        dragging = nil
    }

    // MARK: in the hand

    func lift(_ r: String, _ n: String) {
        guard hands == nil, let q = loaded[r], let b = q.bounds(of: n) else { complain("cannot lift \(r)/\(n)"); return }
        hands = (r, n, simd_quatf(angle: 0, axis: V3(0, 0, 1)), 0, false, (b.lo + b.hi) / 2, simd_length(b.hi - b.lo))
        hud.holding = pack.labels?["\(r)/\(n)"] ?? world.places[r]?.meta.uses.first { $0.node == n }?.label ?? ""
        play("paper", volume: 0.4)
    }
    func spin(_ d: SIMD2<Float>) {
        guard var h = hands else { return }
        let l = lens
        h.turn = simd_normalize(simd_quatf(angle: d.x * 4, axis: l.up) * simd_quatf(angle: d.y * 4, axis: l.right) * h.turn)
        hands = h
    }
    func putDown() { if hands != nil { hands!.putting = true; hud.holding = nil } }
    private func hold(_ dt: Float) {
        guard var h = hands else { return }
        h.amount += (h.putting ? -1 : 1) * dt * 3
        if h.putting, h.amount <= 0 {
            loaded[h.room]?.set(h.node, matrix_identity_float4x4)
            hands = nil
            tell("put \(h.node)")
            return
        }
        h.amount = min(1, h.amount)
        let k = h.amount * h.amount * (3 - 2 * h.amount), s = shot(), l = Renderer.lens(s, aspect: aspect)
        let to = s.eye + l.fwd * max(0.34, h.size * 1.5) - l.up * 0.02
        let q = simd_slerp(simd_quatf(angle: 0, axis: V3(0, 0, 1)), h.turn, k)
        var m = float4x4(q)
        m.columns.3 = V4(simd_mix(h.center, to, V3(repeating: k)) - q.act(h.center), 1)
        loaded[h.room]?.set(h.node, m, held: true)
        hands = h
    }
    private func nudge(_ dt: Float) {
        for (k, v) in shifts where v.t < 1 {
            var v = v
            v.t = min(1, v.t + dt / v.over)
            let q = named(k), a = v.t * v.t * (3 - 2 * v.t)
            var p = simd_mix(v.from, v.to, V3(repeating: a))
            if v.to.z < v.from.z - 0.2 { p.z = v.from.z + (v.to.z - v.from.z) * v.t * v.t }   // falls, rather than glides
            var m = matrix_identity_float4x4
            m.columns.3 = V4(p, 1)
            loaded[q.room]?.set(q.name, m)
            shifts[k] = v
        }
    }

    // MARK: words on screen

    private func words(_ dt: Float) {
        thoughtLeft -= dt
        if thoughtLeft < 0 {
            if thoughts.isEmpty { if hud.thought != nil { hud.thought = nil } }
            else { let t = thoughts.removeFirst(); hud.thought = t.0; thoughtLeft = t.1 }
        }
        cardLeft -= dt
        if cardLeft < 0, hud.card != nil { hud.card = nil }
        captionLeft -= dt
        if captionLeft < 0, hud.caption != nil { hud.caption = nil }
    }
    func closePaper() { hud.paper = nil; sound?.play("paper", volume: 0.6); tell("paper down") }

    /// The dot on a thing within reach.
    private func point() {
        guard hands == nil, hud.lines == nil, going == nil, hud.card == nil else { if !hud.dots.isEmpty { hud.dots = [] }; return }
        var out: [Hud.Dot] = []
        let e = eye
        func offer(_ id: String, _ c: V3, _ reach: Float, _ label: String) {
            let d = simd_length(c - e)
            guard d < reach + 0.9, let s = screen(c), s.x > 0.06, s.x < 0.94, s.y > 0.08, s.y < 0.92 else { return }
            out.append(.init(id: id, x: (s.x * 500).rounded() / 500, y: (s.y * 500).rounded() / 500, near: d < reach + 0.35 && abs(s.x - 0.5) < 0.24 && abs(s.y - 0.5) < 0.22, label: label))
        }
        for r in within {
            for u in world.places[r]?.meta.uses ?? [] where usable(r, u) {
                var c = u.center
                if let n = u.node, let m = shift(r, n) { c = (m * V4(c, 1)).xyz }
                offer("\(r)/\(u.id)", c, u.reach, pack.labels?["\(r)/\(u.id)"] ?? u.label)
            }
        }
        // One label at a time: whatever is closest to the middle.
        if let best = out.filter(\.near).min(by: { hypot($0.x - 0.5, $0.y - 0.5) < hypot($1.x - 0.5, $1.y - 0.5) }) {
            for i in out.indices { out[i].near = out[i].id == best.id }
        }
        if out != hud.dots { hud.dots = out }
    }

    // MARK: light and what can be seen

    private func light(_ dt: Float) {
        for (n, r) in loaded {
            let goal = targets(n, r), v = (lightSpeed[n] ?? 0.8) * dt
            var l = levels[n] ?? goal
            for i in l.indices where i < goal.count { l[i] += max(-v, min(v, goal[i] - l[i])) }
            levels[n] = l
            if let f = flicker[n], f > 0 {   // tubes and old bulbs losing their nerve
                flicker[n] = f - dt
                let k = sin(clock * 31) * sin(clock * 17.3 + 1) * sin(clock * 5.1)
                for i in l.indices where i > 0 { l[i] *= k > 0.12 ? 0.15 : 1 }
            }
            r.levels = l
        }
        // Machinery turns for as long as the lamp behind it burns.
        if let r = loaded[room], !settings.steady, let b = pack.rooms[room]?.beam, let k = r.file.meta.layers.firstIndex(of: b.layer), r.levels[k] > 0.05 {
            for (n, i) in r.file.meta.nodes { if let a = i.axis, let rpm = i.rpm {
                // Faster than a film camera can follow, so it is shown the way one would catch it.
                let turn = abs(rpm) > 600 ? Float(Int(clock * 24)) * 0.7 : clock * rpm / 60 * 2 * .pi
                var o = matrix_identity_float4x4, back = o
                o.columns.3 = V4(i.pivot, 1); back.columns.3 = V4(-i.pivot, 1)
                r.set(n, o * float4x4(simd_quatf(angle: turn.truncatingRemainder(dividingBy: 2 * .pi), axis: simd_normalize(a))) * back)
            } }
        }
        if streetReady {
            let n = pack.rooms.first { $0.value.baked == "street" }!.key, goal = streetTargets(), v = (lightSpeed[n] ?? 0.8) * dt
            var l = levels[n] ?? goal
            for i in l.indices { l[i] += max(-v, min(v, goal[i] - l[i])) }
            levels[n] = l
        }
        filmMix = min(1, filmMix + dt / 1.1)
        // Eyes take a second or two to get used to a room.
        var open: Float = 1
        for l in pack.rooms[room]?.levels ?? [] where holds(l.when) { open = l.set["eye"] ?? open }
        eyeOpen += (open - eyeOpen) * min(1, dt * 0.9)
    }
    private var eyeOpen: Float = 1
    private func film(_ n: String) -> MTLTexture? { pack.rooms[n]?.baked == "street" ? renderer.city?.film ?? renderer.street?.film : loaded[n]?.film }

    private func close(_ j: Pack.Join) -> Bool {
        guard let r = j.near, let d = j.door else { return true }
        return world.leaves.values.contains { ($0.place == j.a || $0.place == j.b) && $0.use == d && simd_length(middle($0) - at) < r }
    }
    private func see() {
        var out = [room], reach = [room], i = 0      // seen, and with nothing shut in the way
        while i < out.count {
            for j in pack.joins {
                let other: String
                if j.a == out[i] { other = j.b } else if j.b == out[i] { other = j.a } else { continue }
                guard !reach.contains(other), ready(other) else { continue }
                var open = j.door == nil
                if let d = j.door { open = [j.a, j.b].contains { r in world.leaves.values.contains { $0.place == r && ($0.info.name == d || $0.use == d) && $0.amount > 0.015 } } }
                if open, reach.contains(out[i]) { reach.append(other) }
                if !out.contains(other), open || (j.glass == true && (i == 0 || pack.rooms[out[i]]?.baked == "street") && close(j)) { out.append(other) }
            }
            i += 1
        }
        visible = out
        within = reach
        // A floor up nobody sees it through the doors below, whatever stands open. The windows there have a view of their own, and the two would lie in one another.
        seesStreet = streetReady && at.z < 4 && out.contains { pack.rooms[$0]?.baked == "street" }
        for n in out { loaded[n]?.only = nil }
        // A shut door has two sides, whichever room it was made with.
        var doors: [String: Set<Int>] = [:]
        for j in pack.joins {
            guard let d = j.door, let a = [j.a, j.b].first(where: out.contains), case let b = a == j.a ? j.b : j.a, !out.contains(b), let r = loaded[b] else { continue }
            doors[b, default: []].formUnion(r.file.meta.doors.filter { $0.name == d || $0.use == d }.compactMap { r.nodeIndex[$0.name] })
        }
        for (n, only) in doors { loaded[n]!.only = only }
        // A door that swings into this room is lit by this room, not only by the one it was made with.
        if let here = loaded[room] {
            let m = here.file.meta, on = zip(m.layers, here.levels).dropFirst().map(\.1).max() ?? 0
            let c = m.air / max(0.001, simd_reduce_max(m.air)) * (0.02 + 0.06 * min(1, on)) / m.exposure
            for l in world.leaves.values where l.isDoor { loaded[l.place]?.spill(l.info.name, l.place == room ? V3() : c * min(1, l.amount * 2)) }
        }
        renderer.rooms = (out + doors.keys.sorted().filter { !doors[$0]!.isEmpty }).compactMap { loaded[$0] }
    }

    func shot() -> Shot {
        var s = Shot()
        let sway = settings.steady ? 0 : bob, t = stride_ / 0.66 * .pi + (foot ? .pi : 0)
        let breath = settings.steady ? 0 : sin(clock * (1.25 + dread * 1.2)) * (0.0035 + 0.006 * dread)
        let side = sin(t) * 0.018 * sway, up = -abs(cos(t)) * 0.03 * sway
        s.eye = at + V3(cos(yaw) * side, -sin(yaw) * side, Self.eyeHeight + up + breath) + V3(sin(yaw), cos(yaw), 0) * dolly
        // On a wide screen the title stands on the left, so the camera turns a little away from its subject.
        s.yaw = yaw + (attract ? sin(clock * 0.09) * 0.05 : 0) - (attract && !telling && aspect > 1.2 ? 0.46 : 0)
        s.pitch = pitch + breath * 0.5
        s.roll = settings.steady ? 0 : sin(t) * 0.0035 * sway + sin(clock * 0.31) * 0.012 * dread
        s.fov = (aspect < 1 ? 58 : 60) / zoom
        if glide < 1, let c = arrival {
            let k = glide * glide * (3 - 2 * glide)
            s.eye = c.eye + (s.eye - c.eye) * k
            s.yaw = c.lookYaw + Self.wrap(s.yaw - c.lookYaw) * k; s.pitch = c.lookPitch + (s.pitch - c.lookPitch) * k; s.fov = c.fov + (s.fov - c.fov) * k
        }
        s.time = clock
        s.peek = outdoors && !isStreet ? peek : nil
        s.street = seesStreet && outdoors ? marquee : seesStreet ? (levels[pack.rooms.first { $0.value.baked == "street" }!.key]).map { V4($0[0], $0[1], $0[2], $0[3]) } : nil
        s.mirror = pack.rooms[room]?.baked == "street" ? 0 : world.places[room]?.meta.mirrors.min { abs($0 - at.z) < abs($1 - at.z) }
        if let m = s.mirror, m > s.eye.z - 0.2 { s.mirror = nil }
        s.dust = pack.rooms[room]?.baked != "street"
        s.dread = dread
        s.gain = eyeOpen * settings.bright
        s.black = black
        s.drained = drained
        s.touches = touches
        s.film = filmMix < 1 ? oldFilm ?? film(room) : film(room)
        s.next = film(room)
        s.mix = filmMix < 1 ? filmMix : 0
        if let b = pack.rooms[room]?.beam, b.to.count == 4, let r = loaded[room], let k = r.file.meta.layers.firstIndex(of: b.layer), r.levels[k] > 0.01 {
            let c = b.color * r.levels[k] * (settings.steady ? 1 : 0.94 + 0.06 * sin(clock * 31) * sin(clock * 7.3))
            s.beam = Beam(at: V4(b.from, 1), a: V4(b.to[0], 1), b: V4(b.to[1], 1), c: V4(b.to[2], 1), d: V4(b.to[3], 1), color: V4(c, b.start ?? 0))
        }
        if torchPower > 0.01 {
            let tilt = torchPitch + (-1.25 - torchPitch) * ear
            let f = V3(sin(torchYaw) * cos(tilt), cos(torchYaw) * cos(tilt), sin(tilt)), r = V3(cos(torchYaw), -sin(torchYaw), 0)
            let from = s.eye + r * 0.17 - V3(0, 0, 0.24) + f * 0.08
            let to = simd_normalize(f * 3.2 - r * 0.14 + V3(0, 0, 0.18) + (r * sin(clock * 1.7) + V3(0, 0, cos(clock * 1.3))) * (0.012 + 0.03 * bob) * (settings.steady ? 0 : 1))
            let power = 10.5 * torchScale * torchPower * (1 - 0.72 * ear)
            s.torch = (from, to, power)
            // Where the beam lands, roughly, so the room catches some of it back.
            var d: Float = 0.6
            while d < 7 {
                let p = from + to * d
                if p.z < at.z + 0.03 || p.z > at.z + 3.6 { break }
                if let q = world.floor(V3(p.x, p.y, at.z)) { if q.clear < 0.06, p.z < at.z + 1.8 { break } } else { break }
                d += 0.25
            }
            s.bounce = V4(from + to * max(0.5, d - 0.4), power * 0.13 / (d * d + 1.6) * 1.8)
        } else if let g = glow, g.power > 0.001 {
            s.torch = (g.at + V3(0, 0, 0.03), simd_normalize(glowWay), g.power * 5)
            s.bounce = V4(g.at + V3(0, 0, 0.22), g.power)
        } else if outdoors, seesStreet, let l = lampLight { s.torch = l.torch; s.drive = l.across }
        return s
    }

    // MARK: the end of the story

    private var speaking = "", chosen = 0
    func scene(_ n: String) {
        speaking = n
        switch n {
        case "confession": hud.lines = .init(lines: store.story.solution, index: min(store.state.checkpoint?.frame ?? 0, store.story.solution.count - 1), choices: [])
        case "ring": hud.lines = .init(lines: store.story.incoming, index: 0, choices: [])
        case "call": hud.lines = .init(lines: [store.story.dilemma], index: 0, choices: store.story.endings.map(\.choice))
        default: complain("unknown scene \(n)")
        }
        log?("scene \(n)")
    }
    private func mark(_ s: Casebook.Checkpoint.Scene, _ frame: Int = 0) {
        guard let c = store.state.checkpoint else { return }
        store.send(.checkpoint(.init(scene: s, suspect: c.suspect, adjustment: c.adjustment, frame: frame)))
    }
    func advance() {
        guard var l = hud.lines, l.choices.isEmpty else { return }
        if l.index + 1 < l.lines.count {
            l.index += 1
            hud.lines = l
            if speaking == "confession" { mark(.confession, l.index); tell("confession \(l.index)") }
            if speaking == "ending" { tell("ending \(chosen) \(l.index)") }
            return
        }
        hud.lines = nil
        let was = speaking
        speaking = ""
        if was == "confession" { mark(.ring) }
        if was == "ring" { mark(.call) }
        if was == "ending" { hud.finished = true }
        tell("\(was) over")
    }
    func choose(_ i: Int) {
        guard hud.lines?.choices.isEmpty == false, store.story.endings.indices.contains(i) else { return }
        let night = store.nightShiftFound
        let e = store.story.endings[i]
        store.send(.finish(i))
        chosen = i
        speaking = "ending"
        hud.card = .init(title: e.title, sub: "")
        cardLeft = 4.2
        hud.lines = .init(lines: e.paragraphs + (night ? store.story.nightShift.codas[i] : []), index: 0, choices: [])
        tell("ending \(i)")
    }

    private func restart() {
        scripts = []; thoughts = []; raise = nil; hands = nil; shifts = [:]; sticky = [:]
        hud.thought = nil; hud.lines = nil; hud.paper = nil; hud.phone = false; hud.finished = false; hud.torch = false; hud.hasTorch = false; hud.calling = false
        dreadGoal = 0; drainedGoal = 0
        for n in Array(world.places.keys) { drop(n) }
        for l in world.leaves.values { l.amount = 0; l.goal = nil; l.speed = 0; l.freed = l.info.stiff == 0 }
        room = pack.start.room
        going = (pack.start.room, pack.start.spot)
    }
}
