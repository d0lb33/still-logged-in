import Foundation
import simd

/// The open city: Jules on foot or at the wheel, everybody else going about their night. No screen in here, so it can be driven by a test.
final class Roam {
    typealias P2 = SIMD2<Float>
    enum Way: String, Codable { case walking, driving }
    /// What the hands do: at the wheel, or on foot.
    struct Hands { var steer: Float = 0, throttle: Float = 0, brake: Float = 0, handbrake: Float = 0, walk = P2(), look = P2(), holding = false }
    struct Options { var steady = false, look: Float = 1, bright: Float = 1 }
    private struct Saved: Codable { var car: [Float], yaw: Float, at: [Float], turn: Float, way: Way, view: Int, visited: [String], shoulder: Bool? }

    let plan: CityPlan, ground: CityGround, city: City, renderer: Renderer
    let car: Car, rig = Rig(), traffic: Traffic, crowd: Crowd
    private(set) var way = Way.driving
    var hands = Hands(), options = Options()
    var visited: Set<String> = []
    private(set) var clock: Float = 40
    var aspect: Float = 2
    var black: Float = 1
    private var blackGoal: Float = 0

    // on foot
    private(set) var at = P2(), yaw: Float = 0
    private var pitch: Float = 0, pace = P2(), high: Float = 0, stride: Float = 0, foot = false, bob: Float = 0
    static let eyeHeight: Float = 1.60
    /// On foot you see Jules from behind, or look out of their eyes.
    private(set) var shoulder = true
    private static let arm: Float = 2.7, me2 = 1                       // how far back the eye is; which figure stands in for Jules
    private var arm: Float = 2.7, front: Float = 0, walked: Float = 0, rest: Float = 1

    // a story in the car and on the pavement
    /// On foot only ever through Jules's own eyes; at the wheel too, unless the player asks to see the car from outside.
    /// The story begins with a whole car, and what it takes on the way never stops it: see stranded.
    /// The weather the player has chosen for free roam; nil: as it comes. In the story it is the story's: Slice/Sky.swift
    var sky: Weather.Kind? { didSet { if sky != oldValue { chosen = false } } }
    private var chosen = false, rolls = 0, hushed = false
    private var blown: Float = 0, came: Float = 0
    private func weather(_ dt: Float) {
        let w = city.rain.weather
        if w.quiet != hushed { hushed = w.quiet; if hushed { for i in 0..<3 { sound?.stop(id: "thunder\(i)", fade: 0.8) } } }      // what still rolls gives way to the voice
        if !own, !chosen { chosen = true; w.speech = false; if let sky { w.turn(to: sky) } else { w.wanders = true } }
        car.wet = own ? 1 : 0.1 + 0.9 * w.now.wet
        // a gust is heard before it is here: three seconds up the wind
        blown -= dt
        let e = ears?.at ?? lens.eye, far = (3.5 + w.now.wind * 1.4) * 3
        // the first gust of a front, out of the silence: heard three seconds before it is felt
        let age = w.age(P2(e.x, e.y)), first = Weather.brews && w.front.map { $0.air.wind > 5 } == true && came < -17 && age >= -17
        came = age
        if first {
            blown = 9
            sound?.play("wind_gust", at: e - V3(Weather.way.x, Weather.way.y, -0.3) * 9, volume: inCabin && ears == nil ? 0.5 : 1, rate: 0.86)
        }
        guard blown < 0, w.now.wind > 1.6, w.gust(at: P2(e.x, e.y) - Weather.way * far) > 0.55 else { return }
        blown = 7
        sound?.play("wind_gust", at: e - V3(Weather.way.x, Weather.way.y, -0.3) * 6, volume: min(1, w.now.wind / 8) * (inCabin && ears == nil ? 0.45 : 1), rate: .random(in: 0.92...1.06))
    }
    var own = false { didSet { if own != oldValue { chosen = false; if own { city.rain.weather.wanders = false } }; wreck?.spare = own; if own { if !oldValue { mend(); rig.view = .cabin }; shoulder = false } } }
    /// Parked, with the engine and the lamps off.
    private(set) var cold = false
    /// Somebody made for the part. The head turns by itself; jaw is how far the mouth is open.
    struct Cast: Equatable { var thing: String, at = V3(), facing: Float = 0, yaw: Float = 0, pitch: Float = 0, jaw: Float = 0, round: Float = 0 }
    var passenger: Cast? { didSet { if passenger == nil { city.beside = nil } else if city.beside == nil { seatSam(Self.sam) } } }
    /// Once his body is in the city it brings its own collar.
    private func seatSam(_ f: FaceModel?) { f?.shirt = !has(Self.seat); city.beside = f }
    /// Sam's own face, opened ahead of time and away from the picture. It is kept: it takes a while and the story comes back to it.
    private static var sam: FaceModel?, opening = false
    func openSam(_ folder: URL) {
        guard Self.sam == nil, !Self.opening, FileManager.default.fileExists(atPath: folder.appendingPathComponent("face.json").path) else { return }
        Self.opening = true
        let r = renderer, t = Date()
        Task { [weak self] in
            let late = UserDefaults.standard.double(forKey: "lateHead"); if late > 0 { try? await Task.sleep(for: .seconds(late)) }          // for the tests: real seconds
            let f = await Task.detached(priority: .userInitiated) { try? FaceModel(folder: folder, device: r.device, queue: r.queue, library: r.library) }.value
            print(String(format: "Sam's face %.2f s", Date().timeIntervalSince(t))); Self.sam = f; Self.opening = false; if let self { if self.bystander != nil { self.rise() }; if self.passenger != nil { self.seatSam(f) } }          // the face first: he may be about to speak
            let hands = folder.deletingLastPathComponent().deletingLastPathComponent().appendingPathComponent("city/things/hands_sam")
            let g = await Task.detached(priority: .utility) { try? HandModel(folder: hands, device: r.device, queue: r.queue, library: r.library) }.value
            g?.wet = 0.4; Self.grip = g; if let self, self.bystander != nil { self.rise() }
        }
    }
    /// He is there, and his face is still being read: nothing he says may begin before it is.
    var samComes: Bool { Self.opening && (passenger != nil || bystander != nil) }
    static func forgetSam() { sam = nil; grip = nil }
    var bystander: Cast? { didSet { rise() } }
    /// Where chest and skull of a standing figure carry his head, from build/people/sam_body_contract.json, and what his right hand does.
    static let stance: [String: (chest: float4x4, skull: float4x4, hand: String)] = [
        "sam_stand": (float4x4(V4(0.99848, -0.01743, -0.05234, 0.00000), V4(0.02370, 0.99228, 0.12170, 0.00000), V4(0.04981, -0.12276, 0.99119, 0.00000), V4(0.05218, -0.18152, 1.65746, 1.00000)),
            float4x4(V4(0.98907, -0.10396, 0.10453, 0.00000), V4(0.07183, 0.95901, 0.27413, 0.00000), V4(-0.12874, -0.26362, 0.95600, 0.00000), V4(0.01673, -0.21719, 1.61827, 1.00000)), "ear_talk"),
        "sam_look": (float4x4(V4(0.99848, -0.01743, -0.05234, 0.00000), V4(0.01836, 0.99968, 0.01743, 0.00000), V4(0.05202, -0.01836, 0.99848, 0.00000), V4(0.05439, -0.13009, 1.67762, 1.00000)),
            float4x4(V4(0.99756, -0.06976, 0.00000, 0.00000), V4(0.06890, 0.98528, -0.15643, 0.00000), V4(0.01091, 0.15605, 0.98769, 0.00000), V4(0.03675, -0.12808, 1.69494, 1.00000)), "phone_read"),
    ]
    private static var grip: HandModel?
    /// The figure in the street gets his own head and the hand with the phone, and gives them back.
    private func rise() {
        if let b = bystander, let q = Self.stance[b.thing.replacingOccurrences(of: "_light", with: "")] {
            city.standing = (b.thing, q.chest); city.beside = Self.sam; Self.sam?.bow(q.chest, q.skull); renderer.guest = Self.grip
            if let g = Self.grip, g.playing != q.hand { g.play(q.hand) }
        } else if city.standing != nil {
            city.standing = nil; renderer.guest = nil
            Self.sam?.straighten()
            if passenger == nil { city.beside = nil } else { seatSam(Self.sam) }
        }
    }
    /// 0...1: the lamp in the roof of the car; the driver's window wound down.
    var lamp: Float = 0, window: Float = 0, lampGoal: Float = 0, windowGoal: Float = 0
    var look2: P2 { rig.look }
    /// Behind the wheel, with the door shut. The eye may be somewhere else.
    var seated: Bool { way == .driving && blend >= 0.98 && !cold }
    /// The car is looked at from behind.
    var outside: Bool { way == .driving && rig.view == .chase }
    /// Which way the passenger's seat is from where the eye looks, radians to the right.
    var seatBearing: Float { let q = car.matrix * V4(-0.36, 0.15, 1.1, 1); return Self.wrap(atan2(q.x - lens.eye.x, q.y - lens.eye.y) - lens.yaw) }
    /// There is a reason to stand still: a crossing with lights, or somebody in front.
    var queuing: Bool {
        let p = P2(car.position.x, car.position.y), f = P2(sin(car.yaw), cos(car.yaw))
        func before(_ q: P2, _ long: Float, _ wide: Float) -> Bool { let d = q - p, a = simd_dot(d, f); return a > 1 && a < long && abs(d.x * f.y - d.y * f.x) < wide }
        return plan.nodes.contains { $0.signals && before($0.at, 30, 12) } || traffic.autos.contains { before($0.at, 12, 2.6) }
    }
    func height(at p: V3) -> Float { ground.height(P2(p.x, p.y)) }
    /// Beside the driver he is there in full, or a little lighter on a small phone.
    static let seat = Means.size == .small ? "sam_seat_light" : "sam_seat"
    /// Sam on his own feet. While he is on them he is not in the seat.
    lazy var companion: Companion = {
        let c = Companion(city: city)
        c.onSound = { [weak self] n, at in self?.heardSam(n, at) }
        return c
    }()
    private var met = false
    /// He is somewhere: from now on he is looked after once a picture.
    var sam: Companion { met = true; return companion }
    var samSits: Bool { passenger != nil && !(met && companion.state != .seated && companion.state != .away) }
    /// Where he is when he is not in the seat.
    var samAt: V3? { met && companion.bodied ? V3(companion.at.x, companion.at.y, ground.height(companion.at)) : nil }
    /// The car stands, whatever the feet do: somebody is getting in or out.
    var held = false
    /// The passenger's door, 0...1. Left open it stays open until the car pulls away under it.
    private(set) var farDoor: Float = 0
    private func heardSam(_ n: String, _ at: V3) {
        let d = simd_distance(at, lens.eye), near = 1 / (1 + max(0, d - 1.5) * 0.22)
        switch n {
        case "open": voice?.hit("car_door_open", volume: 0.85 * near)
        case "close": voice?.hit("car_door_close", volume: 0.9 * near); if way == .driving { onBump?(0.2) }
        default: if d < 16, live?.on != true || live?.friendSilent == true { let k = ground.surface(P2(at.x, at.y)); sound?.step(surface: [.setts, .slab].contains(k) ? "pavement" : k == .grass ? "carpet" : "asphalt", wet: k != .grass, volume: 0.6 * near) }
        }
    }
    private func tendSam(_ dt: Float) {
        guard met else { return }
        companion.step(dt, .init(car: car.matrix, jules: way == .driving ? P2(car.position.x, car.position.y) : at, eye: lens.eye, clock: clock, driving: way == .driving, clear: { [unowned self] in room($0) }, height: { [ground] in ground.height($0) }))
        if [.gettingIn, .gettingOut].contains(companion.state) || companion.doorOpen > farDoor { farDoor = companion.doorOpen }
        else if farDoor > 0, abs(car.speed) > 1.2 || way == .driving && !held && hands.throttle > 0.05 || companion.state == .seated {          // shut before the car moves off
            companion.shut()
            farDoor = max(0, farDoor - dt * 1.9); if farDoor == 0, companion.state != .seated { heardSam("close", car.position) }
        }
    }
    /// How much room there is for somebody on foot: walls, posts, and cars that stand or come.
    private func room(_ p: P2) -> (distance: Float, away: P2) {
        var c = ground.clear(p)
        for a in traffic.autos where simd_distance_squared(a.at, p) < 60 { let q = off(p, traffic.solid(a), 0.6), l = simd_distance(q, p); if l > 0.001, 0.6 - l < c.distance { c = (0.6 - l, (q - p) / l) } }
        return c
    }
    /// The standing figure becomes the one that walks, in this very picture: not one frame without a head, and never two of him.
    func rouse() {
        guard let b = bystander else { return }
        sam.wait(at: b.at, facing: b.facing); passenger = .init(thing: Self.seat); bystander = nil
        city.bodies.removeAll { $0.thing == b.thing }; if let f = companion.folk { city.folk.append(f) }
    }
    /// The same moment is drawn a second time (the pictures of the tests).
    func again() { if outside, blend >= 1 { city.jules?.drive(at: car.matrix, steering: car.steering, clock: clock, looks: julesLooks, inner: glowing) } }
    /// The light inside the car: dials, the lamp in the roof, and from outside a little more, so that one sees who sits there.
    private var glowing: Float { (inCabin ? 0.022 : door > 0.05 ? 0.05 * door : outside && passenger != nil ? 0.13 : 0.004) + lamp * 0.16 }
    /// Nobody is left to shut it.
    func farDoorShut() { companion.shut(); farDoor = 0 }
    /// There is room for his door, and for him beside it.
    var farDoorFree: Bool { [(Float(-1.25), Float(0.1)), (-1.25, 0.6), (-1.6, -0.3)].allSatisfy { q in let p = car.matrix * V4(q.0, q.1, 0, 1); return room(P2(p.x, p.y)).distance > 0.22 } && car.matrix.columns.2.z > 0.8 }
    /// He is somewhere where the player does not look, not even with the corner of the eye.
    var samUnseen: Bool { guard let p = samAt else { return true }; let d = P2(p.x - lens.eye.x, p.y - lens.eye.y); return simd_length(d) > 6 && abs(Self.wrap(atan2(d.x, d.y) - lens.yaw)) > 1.2 }
    /// Both of them can get in: it stands on its wheels, his door opens, and Jules can come close enough on some side.
    var boardable: Bool {
        guard car.matrix.columns.2.z > 0.8, farDoorFree else { return false }
        return [(Float(1.42), Float(0.2)), (1.42, 0.9), (1.42, -0.6), (0, -2.9), (0, 2.9)].contains { q in let p = car.matrix * V4(q.0, q.1, 0, 1); return ground.clear(P2(p.x, p.y)).distance > 0.34 }
    }
    /// To a free place at the kerb close by, on its wheels.
    func right() { let p = P2(car.position.x, car.position.y); park(near: p); if !boardable { mend(); for d in [P2(12, 0), P2(-12, 0), P2(0, 12), P2(0, -12), P2(25, 0), P2(-25, 0)] where !boardable { park(near: p + d) } } }
    func blend(over k: Float) -> Bool { blend > k }
    /// Somebody standing in the street: with every thread where there is room for it, else with smaller pictures of the same cloth.
    static func figure(_ n: String) -> String { Means.size == .large ? n : n + "_light" }
    static let cast = [seat, figure("sam_stand"), figure("sam_look")]

    // from one to the other
    private struct Lens { var eye = V3(), yaw: Float = 0, pitch: Float = 0, roll: Float = 0, fov: Float = 60 }
    private let seating = Seating()                      // hands on the door, the body into the seat: Seating.swift
    private var from = Lens(), blend: Float = 1, door: Float = 0, key: Float = 9

    // what happened, for sound and thumbs
    var onBump: ((Float) -> Void)?
    var sound: SoundStage?
    /// What happened in a crash, for whoever wants to say something about it.
    var onCrash: ((Din.News) -> Void)?
    /// Our own car was hit, or hit something: m/s. For whoever sits in it.
    var onHit: ((Float) -> Void)?
    /// For films: heard from here, and not from the seat.
    var ears: (at: V3, yaw: Float)?
    private lazy var din = Din(sound, voice)
    /// How much of the street comes into the car: less behind shut windows.
    private var lid: Float { inCabin && ears == nil ? 0.6 + 0.4 * max(window, wreck.map { min(1, simd_reduce_max(V3($0.harm.cracks[1].w, $0.harm.cracks[2].w, $0.harm.cracks[3].w))) } ?? 0) : 1 }
    private func one(_ g: Pileup.Guest) -> Din.One { Din.One(id: g.auto.id, metal: g.metal, wreck: g.wreck, at: V3(g.auto.at.x, g.auto.at.y, g.auto.z + 0.6), ahead: V3(g.auto.ahead.x, g.auto.ahead.y, 0), velocity: V3(g.auto.going.x, g.auto.going.y, 0)) }
    private func one(_ w: Wreck) -> Din.One { Din.One(id: -1, metal: w.metal, wreck: w, at: car.position + V3(0, 0, 0.6), ahead: car.forward, velocity: car.velocity, own: true) }
    private var voice: CarVoice?, others: PassingCars?, bed = "", spoken: [String: V3] = [:], hornHeld = false
    var horn: Bool { get { hornHeld } set { if newValue, !hornHeld, way == .driving { crowd.stir(P2(car.position.x, car.position.y), .horn) }; hornHeld = newValue && way == .driving; voice?.horn = hornHeld } }

    /// How the wipers go. By themselves they follow the rain and the speed.
    enum Wipers { case off, auto, slow, normal, fast }
    var wipers = Wipers.auto
    private var blade: Float = 0, stroke: Float = 0, rested: Float = 9, brisk = Wipers.slow
    private var touches: [V4] = [], drip: Float = 0, sprayDebt = [Float](repeating: 0, count: 4)
    private let loose: Loose
    private var solids: [Solid] = [], movers: [Car.Mover] = []
    private var pivots: [String: [String: V3]] = [:], axes: [String: [String: V3]] = [:]
    private var last = V3(), moved = V3()
    /// The metal of the player's car, and what a crash left of it. The finer mesh is made once, by whoever has the time.
    private(set) var wreck: Wreck?
    private(set) var bent: Bent?, bay: Bent?
    static let parts = "haldenbay"                       // what a crash brings to light
    let smash = Smash()
    /// What stands on the pavements and gives way.
    private(set) var posts: Posts?
    private(set) var life: LifeStreet?           // gulls, cats: LifeStreet.swift
    private(set) var shards: Shards?
    /// Everybody else's metal.
    private(set) var pileup: Pileup?
    var plain = false, plainOthers = false              // for the measurements: drawn as if it were new, ours or everybody else's
    let halls: Halls
    /// Walls the city's own map does not know: how far the nearest is, and which way is clear of it.
    var walls: ((P2) -> (distance: Float, away: P2)?)?
    /// Somebody else has the player: the rooms behind an entrance.
    private(set) var lent = false
    private var sit = Sit()                             // how whoever is beside the driver breathes and sways
    static let kinds = Traffic.Kind.allCases.map(\.rawValue)
    static let me = "halden"

    init(renderer: Renderer, city: City, folder: URL, sound: SoundStage? = nil) throws {
        self.renderer = renderer
        self.city = city
        self.sound = sound
        plan = try JSONDecoder().decode(CityPlan.self, from: Data(contentsOf: folder.appendingPathComponent("city.json")))
        ground = try CityGround(folder: folder, plan: plan)
        car = Car(.halden)
        halls = Halls(renderer)
        let metal = Crush(.halden)
        car.metal = metal; car.smash = smash; smash.cars = [metal]
        let l = Self.lights[Self.me]!
        wreck = Wreck(metal, lamps: [l.head, l.front, l.tail, l.brake, l.rear])
        city.jules?.ground = { [ground] in ground.height($0) }
        traffic = Traffic(plan, on: ground); traffic.paceOf = { [weak city] in city?.jules?.pace($0) }
        crowd = Crowd(traffic) { [unowned city] in city.sheltered($0) }
        loose = Loose(city.file.loose)
        let there = [Self.me] + ([Self.parts, "debris", "stubs"] + Self.kinds + Loose.makes.keys.sorted() + Self.cast).filter { FileManager.default.fileExists(atPath: folder.appendingPathComponent("things/\($0)/room.json").path) }
        try city.bring(there)
        posts = Posts(city, folder: folder, ground: ground, smash: smash)
        life = LifeStreet(city, folder: folder)
        for n in there {
            for (k, i) in city.things[n]!.file.meta.nodes { pivots[n, default: [:]][k] = i.pivot; axes[n, default: [:]][k] = i.axis ?? V3(1, 0, 0) }
        }
        if let r = city.things[Self.me] { bent = Bent(r, .halden, library: renderer.library, folder: folder) }
        shards = Shards(city)
        pileup = Pileup(city, traffic, smash, me: metal, ground: ground, library: renderer.library, folder: folder) { k in let l = Self.lights[k] ?? Self.lights["sedan"]!; return [l.head, l.front, l.tail, l.brake, l.rear] }
        pileup?.onEvent = { [weak self] g, e in guard let self else { return }; self.din.broke(e, self.one(g), self.scatter(e, g.wreck, g.auto.body, g.metal.velocity)) }
        wreck?.onEvent = { [weak self] e in guard let self, let w = self.wreck else { return }; self.din.broke(e, self.one(w), self.scatter(e, w, self.car.matrix, self.car.velocity)) }
        if let r = city.things[Self.parts] { bay = Bent(r, .halden, library: renderer.library, folder: folder, parts: true, skin: bent) }
        city.signal = { [traffic] s, t in traffic.light(node: s.node, road: s.road, time: t) }
        crowd.weather = { [weak city] p in let w = city?.rain.weather.at(p); return .init(rain: w?.rain ?? 1, wind: w?.wind ?? 1, storm: w?.storm ?? 0) }
        renderer.lightning?.onFlash.append { [weak self] way, far in guard let self else { return }; self.crowd.stir(P2(self.lens.eye.x, self.lens.eye.y) + way * far, .flash) }
        renderer.lightning?.onThunder.append { [weak self] loud, far, way in guard let self else { return }; self.crowd.stir(P2(self.lens.eye.x, self.lens.eye.y) + way * far, .thunder, loud: loud) }
        renderer.lightning?.onThunder.append { [weak self] loud, far, way in            // it comes from there, and through a roof
            guard let self, let sound = self.sound else { return }
            if self.live?.on == true { self.live?.thunder(loud: loud, far: far, way: way); return }
            let e = self.ears?.at ?? self.lens.eye
            self.rolls = (self.rolls + 1) % 3
            sound.emit(id: "thunder\(self.rolls)", sound: far < 1100 ? "thunder_near" : far < 3000 ? "thunder_mid" : "thunder_far", at: e + V3(way.x, way.y, 0.25) * 30, volume: (0.35 + 0.65 * loud) * (self.inCabin && self.ears == nil ? 0.6 : 1))
        }
        renderer.lightning?.onComing.append { [weak self] _, far, _, _, _ in self?.live?.coming(far: far) }
        if let sound {
            let live = LiveSound.of(sound); self.live = live
            city.rain.splash.felt = { [weak live] at, deep, hard in live?.splash(at: at, deep: deep, hard: hard) }
            city.jules?.onStep = { [weak self] who, _, part, force, slide, at in             // everybody who is drawn; the player only when seen from outside
                guard let self, who != Jules.figure || self.shoulder else { return }
                let p = P2(at.x, at.y); live.touch(who, part, force, slide, at, LiveSound.floor(self.ground.surface(p), leaves: self.ground.leaves(p)), wet: self.dampness(at))
            }
        }
        if let sound {                                              // the engine and the tyres are built once, whatever number of times the city is visited
            if Self.voices?.of !== sound { Self.voices = (sound, CarVoice(stage: sound), PassingCars(stage: sound)) }
            voice = Self.voices!.car; others = Self.voices!.traffic; radio = Sets.of(sound).radio
            unhush()
        }
        car.onImpact = { [weak self] k, _ in self?.hit(k) }
        car.onKerb = { [weak self] k, _ in self?.voice?.hit("car_kerb", volume: min(1, k * 0.5)); self?.onBump?(min(0.6, k * 0.25)) }
        car.onLanding = { [weak self] k in self?.rig.kick(k); self?.voice?.hit("car_thump", volume: min(1, k * 0.35)); self?.onBump?(min(0.8, k * 0.3)) }
        loose.onKnock = { [weak self] m, p, k in
            guard let self, !m.sound.isEmpty else { return }
            self.sound?.play(m.sound, at: p, volume: min(1, 0.2 + k * 0.8), rate: m.rate * .random(in: 0.92...1.08))
        }
        din.onNews = { [weak self] n in if let self { self.life?.bang(self.car.position) }; if case .hit(_, let k) = n { self?.onHit?(k) }; self?.onCrash?(n) }
        posts?.onEvent = { [weak self] e in if case .down(let k, let p) = e { self?.onCrash?(.post(k, p)) } }
        posts?.onKnock = { [weak self] n, p, k, r in guard let self else { return }; self.sound?.play(n, at: p, volume: k * self.lid, rate: r) }
        car.onShift = { [weak self] _ in self?.voice?.hit("car_gear", volume: 0.5) }
    }

    private static var voices: (of: SoundStage, car: CarVoice, traffic: PassingCars)?
    /// Behind the car, from the bonnet, from the seat.
    func look() {
        if own { if way == .driving { rig.view = rig.view == .cabin ? .chase : rig.view == .chase ? .bonnet : .cabin; rig.reset() }; return }
        if way == .walking { shoulder.toggle(); arm = shoulder ? 0.4 : Self.arm; return }
        rig.view = Rig.View(rawValue: rig.view.rawValue + 1) ?? .chase; rig.reset()
    }
    /// The city is being put away.
    func close() { halls.close(); walls = nil; pileup?.close(); sound = nil }

    private func hit(_ k: Float) {
        guard k > 0.25 else { return }
        rig.kick(k)
        if k > 2 { crowd.stir(P2(car.position.x, car.position.y), .crash, loud: min(1, k / 9)) }
        // a hard one is the metal's own affair: see Din
        voice?.hit(k > 1.6 ? "car_crash_light" : "car_thump", volume: min(1, 0.25 + k * 0.12))
        onBump?(min(1, 0.2 + k * 0.12))
    }

    // MARK: arriving, leaving, saving

    /// The first evening starts at the lookout, with the whole city below.
    func begin(_ saved: Data? = nil) {
        if let saved, let s = try? JSONDecoder().decode(Saved.self, from: saved), s.car.count == 3, s.at.count == 2 {
            visited = Set(s.visited)
            rig.view = Rig.View(rawValue: s.view) ?? .chase
            car.put(V3(s.car[0], s.car[1], s.car[2]), yaw: s.yaw, on: ground)
            at = P2(s.at[0], s.at[1]); if let e = Entrance.all.first(where: { $0.covers(at) && $0.local(at).before < 0.6 }) { at = e.at - e.way * 3.3 }; yaw = s.turn; way = s.way; shoulder = s.shoulder ?? true
        } else {
            // On foot at the lookout, with all of the city below and the car behind.
            park(near: P2(-95.9, 389.3))
            at = P2(-86, 362.5); yaw = atan2(P2(0, 0).x - at.x, -at.y)
            way = .walking
        }
        arrive()
    }
    func keep() -> Data? {
        let p = car.position
        // Never left inside a building: the city starts again on the step outside.
        let e = Entrance.all.first { $0.covers(at) && $0.local(at).before < 0.6 }, at = e.map { $0.at - $0.way * 3.3 } ?? self.at
        return try? JSONEncoder().encode(Saved(car: [p.x, p.y, p.z], yaw: car.yaw, at: [at.x, at.y], turn: yaw, way: way, view: rig.view.rawValue, visited: visited.sorted(), shoulder: shoulder))
    }
    private func arrive() {
        car.occupied = way == .driving && !cold
        if way == .driving { voice?.running = !cold; rig.reset() } else { high = ground.height(at) }
        front = yaw; arm = Self.arm; glide = 1; lent = false
        blend = 1; door = 0; black = 1; blackGoal = 0; last = V3(repeating: .nan)
        aim(0.001)
        city.stream(lens.eye)
        traffic.settle(time: clock, eye: lens.eye, look: ahead(lens), car: mine, foot: way == .walking ? at : nil, anywhere: own || !crowd.on ? nil : 6)
        bed = ""
    }
    /// The car at the kerb beside a place, pointing the way the traffic goes.
    /// back: how often it has been helped at this place. Then it stands in the lane with nothing before it to drive against, and further on every time.
    func park(near p: P2, facing: Float? = nil, back: Int = 0) {
        var best = (d: Float.infinity, at: P2(), way: P2(), wide: Float(5))
        for e in plan.edges where e.lanes > 0 {
            for i in 1..<e.points.count {
                let a = P2(e.points[i - 1].x, e.points[i - 1].y), b = P2(e.points[i].x, e.points[i].y), l = simd_distance(a, b)
                guard l > 0.1 else { continue }
                let u = (b - a) / l, s = simd_clamp(simd_dot(p - a, u), 0, l), q = a + u * s, d = simd_distance(p, q)
                if d < best.d { best = (d, q, u, e.width) }
            }
        }
        var u = best.way, r = P2(u.y, -u.x)
        if let a = facing { if simd_dot(u, P2(sin(a), cos(a))) < 0 { u = -u; r = -r } } else if simd_dot(p - best.at, r) < 0 { u = -u; r = -r }       // the way it was going, when that is asked for
        // A parked car may already stand there.
        // Nor may a post, a wall or the bend of the kerb be anywhere along its length, not only at its middle.
        let steps: [Float] = [0, 3, -3, 6, -6, 9, -9, 12, -12, 15, -15, 18, -18, 24, -24, 30, -30]
        func room(_ k: Float) -> Float { let q = best.at + r * (best.wide / 2 - 1.35) + u * k; return [Float(-2.1), -1.4, -0.7, 0, 0.7, 1.4, 2.1].map { ground.clear(q + u * $0).distance }.min()! }
        var free = steps.first { room($0) > 1.0 } ?? steps.max { room($0) < room($1) }!, out = best.wide / 2 - 1.35
        if back > 0 {
            let lane = min(out, best.wide / 4), least = Float(back - 1) * 10, h = ground.height(best.at)
            func open(_ k: Float) -> Bool {
                Swift.stride(from: Float(-2.1), through: 9, by: 0.7).allSatisfy { let q = best.at + r * lane + u * (k + $0); return ground.clear(q).distance > 1.25 && abs(ground.height(q) - h) < 0.25 * abs(k + $0) + 0.3 && !fallen(near: q) }
            }
            if let k = Swift.stride(from: least, through: least + 60, by: 3).flatMap({ [$0, -$0] }).first(where: open) { free = k; out = lane }
        }
        for k in [free] {
            let q = best.at + r * out + u * k
            do {
                let y = atan2(u.x, u.y)
                car.put(V3(q.x, q.y, ground.height(q)), yaw: y, on: ground)
                return
            }
        }
    }
    /// Something knocked down or thrown there lies in the way.
    private func fallen(near q: P2) -> Bool { loose.things.contains { simd_distance(P2($0.solid.at.x, $0.solid.at.y), q) < 1.6 } || posts?.litter.contains { let v = q - $0.at; return abs(simd_dot(v, $0.along)) < $0.half.y + 1.3 && abs(simd_dot(v, P2(-$0.along.y, $0.along.x))) < $0.half.x + 1.3 } == true }
    /// A whole car again: metal, glass, lamps.
    func mend() {
        guard let wreck, !wreck.untouched || car.metal?.awake == true else { return }
        wreck.mend(); car.mend()
    }
    /// In the story nothing may end the drive. Wanting to go for nine seconds and getting nowhere, or for twenty and only to and fro, wedged or behind a wreck: the picture goes dark and the car stands at the kerb, the road clear.
    private var stuck = (at: P2(), t: Float(0)), penned = (at: P2(), t: Float(0))
    private(set) var rescues = 0
    /// The car has been put somewhere else: what to say about it.
    var onMoved: ((String) -> Void)?
    private var fetched: (at: P2, facing: Float)?, helps: (at: P2, n: Int) = (P2(), 0)
    private func stranded(_ dt: Float) {
        let p = P2(car.position.x, car.position.y), wants = max(hands.throttle, hands.brake) > 0.25 && hands.handbrake < 0.5
        // First it goes dark, then the car is moved, and somebody says so.
        if let f = fetched {
            if way != .driving { fetched = nil } else if black > 0.96 { fetched = nil; travel(to: f.at, facing: f.facing, back: helps.n); onMoved?("The car was stuck. It stands on the road again.") }
            return
        }
        guard own, way == .driving, blend >= 0.85, !cold, key > 1 else { return }                       // out to have a look and in again: the time so far still counts
        if simd_distance(p, stuck.at) > 3.5 { stuck = (p, 0) } else if wants, abs(car.speed) < 1.5 { stuck.t += dt }
        if simd_distance(p, penned.at) > 12 { penned = (p, 0) } else if wants { penned.t += dt }
        guard stuck.t > 9 || penned.t > 20 else { return }
        stuck = (p, 0); penned = stuck; rescues += 1; fetched = (p, car.yaw); helps = simd_distance(p, helps.at) < 40 ? (p, min(5, helps.n + 1)) : (p, 1)
    }
    /// Straight there, in the car. The screen goes dark while the city catches up.
    func travel(to p: P2, facing: Float? = nil, back: Int = 0) {
        black = 1
        if way == .walking { way = .driving }
        park(near: p, facing: facing, back: back)
        arrive()
    }
    /// On foot at a place, the car left where it is.
    func stand(_ p: P2, facing: Float) { way = .walking; at = p; yaw = facing; arrive() }
    /// In the car, wherever it is.
    func sit(cold off: Bool = false) { cold = off; way = .driving; arrive() }
    func start() {
        guard cold else { return }
        cold = false; key = 0
        guard way == .driving else { return }
        car.occupied = true; voice?.start()
    }
    func has(_ thing: String) -> Bool { city.things[thing] != nil }
    func fade(_ dark: Bool) { blackGoal = dark ? 1 : 0 }

    // MARK: getting in and out

    private var seatDoor: P2 { let q = car.matrix * V4(1.5, 0.1, 0, 1); return P2(q.x, q.y) }
    var nearCar: Bool { way == .walking && blend >= 1 && (simd_distance(at, seatDoor) < 1.9 || beside(at, 1.2)) }
    /// Standing at the Marlow's doors.
    var atTheMarlow: Bool { way == .walking && abs(at.x) < 3.4 && at.y > -3.4 && at.y < 2 }
    var canLeave: Bool { way == .driving && abs(car.speed) < 2.2 }
    private func beside(_ p: P2, _ r: Float) -> Bool { let q = local(p); return abs(q.x) < car.spec.body.x / 2 + r && abs(q.y) < car.spec.body.y / 2 + r }
    private func local(_ p: P2) -> P2 { let q = car.matrix.inverse * V4(p.x, p.y, car.position.z, 1); return P2(q.x, q.y) }

    func getIn() {
        guard nearCar else { return }
        from = lens; blend = 0; way = .driving; cold = false
        pace = .zero; hands = Hands()
        car.occupied = true
        rig.reset()
        key = 0
        seating.goIn(at: at, front: front)
    }
    func getOut() {
        guard canLeave, blend >= 1 else { return }
        from = lens; blend = 0
        car.controls = .init(steer: 0, throttle: 0, brake: 1, handbrake: 1)
        var out = seating.goOut(car.matrix) { ground.clear($0).distance }
        for x in [Float(1.42), -1.42] { for y in [Float(0.2), 0.9, -0.6] where out == nil { let q = car.matrix * V4(x, y, 0, 1), p = P2(q.x, q.y); if ground.clear(p).distance > 0.34 { out = p } } }
        if out == nil {                                                  // wedged on both sides: over the bonnet or the boot, wherever there is room to stand
            for y in [Float(-2.9), 2.9, -3.6, 3.6] { for x in [Float(0), 0.8, -0.8] where out == nil { let q = car.matrix * V4(x, y, 0, 1), p = P2(q.x, q.y); if ground.clear(p).distance > 0.34 { out = p } } }
        }
        at = out ?? seatDoor
        high = ground.height(at)
        yaw = car.yaw; pitch = shoulder ? -0.10 : -0.02; pace = .zero; front = yaw; rest = 1; arm = Self.arm
        way = .walking
        car.occupied = false
        horn = false
        voice?.stop()
    }

    // MARK: each frame

    private var lens = Lens()
    var eye: V3 { lens.eye }
    /// Where Jules looks from the wheel, seen from outside: Acting.swift.
    var julesLooks: P2?
    /// Sam's trunk in the seat: to his left, forward, sideways, radians. Acting.swift.
    var samTurned = V3()
    /// Where the player looks: 0 is along +Y, positive to the right.
    var gazing: Float { lens.yaw }
    private static func wrap(_ a: Float) -> Float { a - 2 * .pi * ((a + .pi) / (2 * .pi)).rounded(.down) }
    /// A touch on the picture, 0...1 from the top left: whoever stands there is spoken to. false: nobody is there.
    @discardableResult func speak(to p: SIMD2<Float>) -> Bool {
        guard way == .walking, blend >= 1 else { return false }
        let t = tan(lens.fov * .pi / 360), k = aspect < 1 ? P2(t, t / aspect) : P2(t * aspect, t), x = (p.x * 2 - 1) * k.x, y = (1 - p.y * 2) * k.y
        let c = cos(lens.pitch), u = sin(lens.pitch), f = V3(sin(lens.yaw) * c, cos(lens.yaw) * c, u), up = V3(-sin(lens.yaw) * u, -cos(lens.yaw) * u, c), r = V3(cos(lens.yaw), -sin(lens.yaw), 0)
        return crowd.whom(lens.eye, simd_normalize(f + r * x + up * y)).map { crowd.touch($0) } ?? false
    }
    private func ahead(_ l: Lens) -> V3 { V3(sin(l.yaw) * cos(l.pitch), cos(l.yaw) * cos(l.pitch), sin(l.pitch)) }
    private var mine: Solid { Solid(id: -1, at: car.position, yaw: car.yaw, half: car.spec.body / 2, velocity: car.velocity, spin: car.yawRate, mass: car.spec.mass) }

    func update(_ dt: Float) {
        let dt = min(dt, 0.1)
        guard dt > 0 else { return }
        clock += dt
        key += dt
        let before = blend
        if seating.nearing { if seating.near(dt, car.matrix, at: &at, front: &front, clear: { ground.clear($0) }) { from = lens }; high = ground.height(at); if !shoulder { yaw += Self.wrap(front - yaw) * min(1, dt * 7); pitch += (-0.42 - pitch) * min(1, dt * 5) } }
        else if blend < 1 { blend = min(1, blend + dt / (seating.on ? seating.long : 0.95)) }
        glide = min(1, glide + dt / 0.8)
        // the door goes with the hand; without one it swings while the eye moves between seat and street
        let swing = blend < 1 && !seating.on ? sin(min(1, blend * 1.15) * .pi) : 0
        door = seating.on ? seating.door(blend) : door + (max(0, swing) - door) * min(1, dt * 14)
        if before <= seating.opens, blend > seating.opens, blend > before { voice?.hit("car_door_open", volume: 0.8) }
        if before < seating.shuts, blend >= seating.shuts { voice?.hit("car_door_close", volume: 0.9); onBump?(0.25); if way == .driving { voice?.start() } }
        if before < 1, blend >= 1 { seating.end(); city.jules?.poses[Jules.figure] = nil; city.jules?.headless = false }

        drive(dt)
        if way == .walking { walk(dt) }
        tendSam(dt)
        aim(dt)
        if hands.look != .zero { hands.look = .zero }

        let e = lens.eye
        crowd.story = own; crowd.hush = bystander.map { [P2($0.at.x, $0.at.y)] } ?? samAt.map { [P2($0.x, $0.y)] } ?? []
        crowd.step(dt, .init(eye: e, look: P2(sin(lens.yaw), cos(lens.yaw)), foot: way == .walking ? at : nil, pace: pace, car: P2(car.position.x, car.position.y), driving: way == .driving))
        traffic.step(dt, time: clock, eye: e, look: ahead(lens), car: mine, foot: way == .walking ? at : nil)
        moved = last.x.isNaN || rig.cut || blend < 1 ? .zero : (e - last) / dt
        if simd_length(moved) > 90 { moved = .zero }
        last = e
        city.stream(e, going: way == .driving ? car.velocity : V3(pace, 0))
        look(into: e)
        let dark = blackGoal > 0 || fetched != nil || !city.ready
        black += ((dark ? 1 : 0) - black) * min(1, dt * (dark ? 9 : 2.4))
        dress(dt)
        hear(dt)
    }

    /// The rooms behind the glass doors are really there, when somebody is close enough to look in.
    private func look(into e: V3) { halls.tend(P2(e.x, e.y)); renderer.rooms = halls.seen(from: e); shine() }
    private func shine() { for e in Entrance.all { if let r = halls.open[e.id] { e.shine(into: r, sign: marquee) } } }

    // MARK: through a door, and back

    var settled: Bool { way == .walking && blend >= 1 && glide >= 1 && black < 0.5 }
    func hand() -> Carry {
        lent = true; hands = Hands(); horn = false
        return Carry(at: at, yaw: yaw, pitch: pitch, pace: pace, step: swing, foot: foot, bob: bob, eye: lens.eye, lookYaw: lens.yaw, lookPitch: lens.pitch, fov: lens.fov)
    }
    func take(_ c: Carry) {
        lent = false; way = .walking
        place(c)
        stride = c.step * 0.62; swing = c.step; foot = c.foot; bob = c.bob
        from = lens; glide = 0
        front = yaw; arm = shoulder ? 0.3 : Self.arm; rest = 0
        listened = 0; bed = ""; unhush()
    }
    private func place(_ c: Carry) {
        (at, yaw, pitch, pace) = (c.at, c.yaw, c.pitch, c.pace); high = ground.height(at)
        lens = Lens(eye: c.eye, yaw: c.lookYaw, pitch: c.lookPitch, roll: 0, fov: c.fov)
    }
    /// The street goes on while the player is in a room off it. seen: some of it is in the picture. open: how far the doors stand open, 0 to 1.
    func follow(_ dt: Float, _ c: Carry, seen: Bool, open: Float) {
        let dt = min(dt, 0.1)
        guard dt > 0 else { return }
        clock += dt; key += dt
        walked += simd_distance(at, c.at)
        place(c)
        if simd_length(pace) > 0.25 { front += Self.wrap(atan2(pace.x, pace.y) - front) * min(1, dt * 9) }
        black += ((city.ready ? 0 : 1) - black) * min(1, dt * 2.4)
        let through = seen ? 0.22 + 0.78 * open : 0
        voice?.level = through; others?.level = through
        guard seen else {
            // Deep inside, the far streets are let go. In the lobby again they come back, long before the doors.
            if !last.x.isNaN, Means.size < .large { city.thin(to: Means.size == .small ? 46 : 70) }
            last = V3(repeating: .nan); return
        }
        shine()
        drive(dt)
        tendSam(dt)
        let e = lens.eye
        traffic.step(dt, time: clock, eye: e, look: ahead(lens), car: mine, foot: at)
        moved = last.x.isNaN ? .zero : (e - last) / dt
        if simd_length(moved) > 20 { moved = .zero }
        last = e
        city.stream(e)
        dress(dt)
        if let sound {
            others?.update(dt: dt, ear: e, yaw: lens.yaw, cars: traffic.autos.map { .init(id: $0.id, position: V3($0.at.x, $0.at.y, $0.z + 0.5), speed: $0.speed, kind: $0.kind == .bus || $0.kind == .lorry ? .bus : .car) }, inside: false)
            for (id, _) in spoken where !id.hasPrefix("horn") { sound.muffle(id: id, amount: 0.75 * (1 - open)) }
        }
    }
    /// The car's lamps, for whoever draws the picture.
    var lampLight: (torch: (at: V3, dir: V3, power: Float), across: V3)? {
        guard lampsOn else { return nil }
        // Behind a folded nose the light starts where the lamps are now.
        var y: Float = -2.20
        if let w = wreck, !w.untouched { let l = w.harm.lamps; y = (l[0] > 0.02 ? w.lamp(0).y : l[1] > 0.02 ? w.lamp(1).y : -2.166) - 0.034 }
        let m = car.matrix, a = m * V4(0, y, 0.678, 1), d = m * V4(0, -1, -0.030, 0)
        return ((a.xyz, simd_normalize(d.xyz), 620), car.right)
    }
    /// Tubes, bulbs and name of the theatre's front, 0 to 1 each, after how dark the night is.
    var marquee = V4(1, 1, 1, 1)
    private var glide: Float = 1

    private func drive(_ dt: Float) {
        if way == .driving, blend >= 0.85, !cold {
            let ready = key > 1.0
            car.controls = .init(steer: hands.steer, throttle: ready ? hands.throttle : 0, brake: hands.brake, handbrake: hands.handbrake)
        } else if way == .driving { car.controls = .init(handbrake: 1) }
        if held { car.controls = .init(steer: car.controls.steer, throttle: 0, brake: 1, handbrake: 1) }
        let p = P2(car.position.x, car.position.y)
        pileup?.before(p, P2(car.velocity.x, car.velocity.y))
        traffic.litter = posts?.litter ?? []
        traffic.solids(near: p, within: 9 + abs(car.speed) * 0.4, into: &solids)
        movers.removeAll(keepingCapacity: true)
        for s in solids {
            var m = Car.Mover(at: s.at, yaw: s.yaw, half: s.half, velocity: s.velocity, spin: s.spin, mass: s.mass)
            if let g = pileup?[s.id] { m.soft = true; m.trimmed = g.hurt }
            movers.append(m)
        }
        let small = loose.near(p, within: 6 + abs(car.speed) * 0.2)
        for i in small { let s = loose.things[i].solid; movers.append(.init(at: s.at, yaw: s.yaw, half: s.half, velocity: s.velocity, spin: s.spin, mass: s.mass)) }
        car.step(dt, on: ground, movers: &movers)
        pileup?.after(dt)
        stranded(dt)
        for (k, i) in small.enumerated() where movers[solids.count + k].struck > 0 { loose.struck(i, now: movers[solids.count + k].velocity, blow: movers[solids.count + k].struck) }
        for a in traffic.autos where a.speed > 0.5 && simd_distance_squared(a.at, p) < 6400 {      // other people drive over things too
            for i in loose.near(a.at, within: 4) where !loose.things[i].moving {
                if Solid.touch(traffic.solid(a), loose.things[i].solid) != nil { loose.struck(i, now: V3(a.ahead.x, a.ahead.y, 0) * a.speed * 1.1, blow: 1) }
            }
        }
        loose.step(dt, on: ground, eye: p)
        posts?.step(dt, eye: lens.eye, push: posts?.downs.isEmpty == false ? pushers(p) : [])
        for (s, m) in zip(solids, movers) where m.struck > 0 {
            var q = s
            (q.at, q.yaw, q.velocity, q.spin) = (m.at, m.yaw, m.velocity, m.spin)
            traffic.pushed(q, blow: m.struck)
        }
        // water off the wheels
        for i in 0..<4 {
            let w = car.wheels[i]
            guard w.touching, w.spray > 0.04 else { continue }
            sprayDebt[i] += w.spray * dt * 46
            while sprayDebt[i] > 1 {
                sprayDebt[i] -= 1
                let wide = Float.random(in: 0.2...1.1) * (i % 2 == 0 ? -1 : 1), high = Float.random(in: 0.7...1.6) * (0.6 + w.spray)
                let go: V3 = car.right * wide - car.forward * (0.6 + abs(car.speed) * 0.10) + V3(0, 0, high)
                city.spray(w.ground + V3(0, 0, 0.05) - car.forward * 0.2, go, w.spray, now: clock)
            }
        }
        rings(dt)
    }

    /// What flies off the player's car.
    /// Returns where it broke.
    @discardableResult private func scatter(_ e: Wreck.Event, _ w: Wreck, _ m: float4x4, _ v: V3) -> V3? {
        guard let shards else { return nil }
        let s = w.metal.bones.shape
        func there(_ p: V3) -> V3 { (m * V4(p + w.metal.moved(p).xyz, 1)).xyz }
        switch e {
        case .headlight(let left, _):
            let p = there(w.places[0] * V3(left ? 1 : -1, 1, 1) + V3(0, -0.074, -0.018))
            shards.spill("deb.glass", 16, p, v); shards.spill("deb.black", 3, p, v); shards.spill("deb.filler", 2, p, v); shards.spill("deb.strip", 1, p, v, burst: 0.8)
            shards.crumbs(p + V3(v.x, v.y, 0) * 0.10, size: 0.55, much: 0.45)
            return p
        case .lampOut(let i):
            let p = there(w.places[i / 2] * V3(i % 2 == 0 ? 1 : -1, 1, 1)), red = i >= 4 && i < 8
            shards.spill(red ? "deb.red" : "deb.amber", red ? 6 : 7, p, v); shards.spill("deb.paint", 2, p, v)
            return p
        case .glass(let i) where i > 0:
            let p = there(i == 3 ? V3(0, w === wreck ? 1.55 : s.rows[s.cell.upperBound], 0.95) : V3((i == 1 ? 1 : -1) * (s.half[s.cell.lowerBound] + 0.08), w === wreck ? 0.2 : (s.rows[s.cell.lowerBound] + s.rows[s.cell.upperBound]) / 2, 0.7))
            shards.spill("deb.glass", 5, p, v, spread: 0.3)
            for _ in 0..<2 { shards.crumbs(p + V3(.random(in: -0.3...0.3), .random(in: -0.3...0.3), 0) + V3(v.x, v.y, 0) * 0.12, size: .random(in: 0.5...0.8), much: 1) }
            return p
        case .hard(let k):
            shards.spill("deb.paint", min(8, Int(k)), w.metal.struck > 1 ? w.metal.struckAt : there(V3(0, s.rows[0] + 0.05, 0.5)), v, spread: 0.4)
        default: return there(V3(0, s.rows[1], 1))
        }
        return nil
    }

    /// The hulls of the cars near something that lies about. The player's own ends where its nose ends now.
    private func pushers(_ p: P2) -> [Posts.Pusher] {
        func hull(_ m: float4x4, _ h: V3, _ v: V3, _ w: V3, nose: Float) -> [Posts.Pusher] {
            let i = m.inverse
            return [.init(m: m, inverse: i, lo: V3(-h.x, -h.y + nose, 0.20), hi: V3(h.x, h.y, 0.90), v: v, w: w), .init(m: m, inverse: i, lo: V3(-h.x * 0.80, -h.y * 0.22, 0.90), hi: V3(h.x * 0.80, h.y * 0.62, h.z * 2 - 0.02), v: v, w: w)]
        }
        let n = car.metal.map { c in [Float(-0.6), 0, 0.6].map { c.moved(V3($0, -2.25, 0.5)).y }.min()! } ?? 0
        var out = hull(car.matrix, car.spec.body / 2, car.velocity, V3(0, 0, -car.yawRate), nose: max(0, n))
        for a in traffic.autos where out.count < 14 && simd_distance_squared(a.at, p) < 900 { out += hull(a.body, V3(a.make.width, a.make.length, a.make.height) / 2, V3(a.ahead.x, a.ahead.y, 0) * a.speed, .zero, nose: 0) }
        return out
    }

    private func rings(_ dt: Float) {
        // puddles answer slow wheels; at speed there is only spray
        drip += abs(car.speed) * dt
        if drip > 0.8, abs(car.speed) < 7 {
            drip = 0
            let w = car.wheels[Int.random(in: 0..<4)].ground
            ring(P2(w.x, w.y), 0.7)
        }
    }
    private func ring(_ p: P2, _ k: Float) { touches.append(V4(p.x, p.y, clock, k)); if touches.count > 8 { touches.removeFirst() } }

    private func walk(_ dt: Float) {
        yaw += hands.look.x; pitch = simd_clamp(pitch + hands.look.y, shoulder ? -0.75 : -1.35, shoulder ? 0.85 : 1.35)
        let stick = simd_length(hands.walk) > 1 ? simd_normalize(hands.walk) : hands.walk, l = simd_length(stick)
        // Half way is a walk. All the way is a run.
        let speed: Float = l < 0.05 ? 0 : 1.75 * min(1, l / 0.7) + 2.3 * simd_smoothstep(0.86, 1.0, l)
        let f = P2(sin(yaw), cos(yaw)), r = P2(cos(yaw), -sin(yaw))
        let want = l < 0.05 ? P2() : (f * stick.y + r * stick.x) / l * speed * (stick.y < -0.2 && !shoulder ? 0.7 : 1) * (1 - 0.38 * ground.leaves(at))
        pace += (want - pace) * min(1, dt * (l < 0.05 ? 11 : 7))
        guard blend > seating.loose else { return }
        if blend < 1, l > 0.05 { seating.letGo() }
        var p = at
        var left = pace * dt
        let r0: Float = 0.30, was = at, go = simd_length(want), u = go > 0.1 ? want / go : f, aside = P2(u.y, -u.x)
        // Caught on an edge with room beside it, a door post or the end of a low wall: the body goes round it by itself.
        if go < 0.5 { caught = 0; by = 0 } else if caught > 0.05 {
            if by == 0 { by = beside(u, aside, r0 - 0.02); dodged = 0; if by == 0 { caught = 0 } }
            if by != 0 { left = (u * 0.35 + aside * by * 0.94) * min(go, 1.9) * dt; dodged += dt }
        }
        for _ in 0..<4 {
            let part = simd_length(left) > 0.12 ? left * (0.12 / simd_length(left)) : left
            left -= part
            p += part
            for _ in 0..<2 {
                let c = ground.clear(p)
                if c.distance < r0 { p += c.away * (r0 - c.distance) }
                if let w = walls?(p), w.distance < r0 { p += w.away * (r0 - w.distance) }
                p = off(p, mine, r0)
                for i in loose.near(p, within: 1.2) {
                    let q = off(p, loose.things[i].solid, r0)
                    if q != p { loose.kicked(i, pace); p = q }
                }
                for a in traffic.autos where simd_distance_squared(a.at, p) < 60 { p = off(p, traffic.solid(a), r0) }
                p = crowd.clear(p)
                if let b = bystander { let d = p - P2(b.at.x, b.at.y), l = simd_length(d); if l < 0.62, l > 0.01 { p += d / l * (0.62 - l) } }
                if let q = samAt { let d = p - P2(q.x, q.y), l = simd_length(d); if l < 0.5, l > 0.01 { p += d / l * (0.5 - l) } }
            }
            if simd_length_squared(left) < 1e-8 { break }
        }
        if ground.clear(p).distance < min(0.15, ground.clear(at).distance) { p = at }              // pushed from two sides: never into a wall
        let gone = simd_distance(p, at)
        if gone < 1.0 || gone < 3 && off(at, mine, 0.05) != at { at = p }      // from inside their own car they may come out further than a step
        if go >= 0.5 {
            if by == 0 { caught = simd_dot(at - was, u) < go * dt * 0.25 ? caught + dt : min(caught, 0) }
            else if room(at + u * 0.3, r0 - 0.02) || dodged > 0.9 { by = 0; caught = dodged > 0.9 ? -0.5 : 0 }
        }
        brush(gone, at, high + 0.8, P2(pace.x, pace.y) * 0.4, ground.leaves(at), 0.45)
        let h = ground.height(at)
        high += (h - high) * min(1, dt * 12)
        if abs(h - high) > 0.6 { high = h }
        stride += gone
        // The body turns to where it is going; the eye may look elsewhere.
        if simd_length(pace) > 0.25 { front += Self.wrap(atan2(pace.x, pace.y) - front) * min(1, dt * 9) }
        walked += gone
        rest = simd_clamp(rest + (gone / dt > 0.2 ? -dt : dt) * 4, 0, 1)
        let v = gone / dt, long: Float = 0.62 + 0.13 * max(0, v - 1.4)
        bob += ((v > 0.3 ? 1 : 0) - bob) * min(1, dt * 6)
        if stride > long {
            stride -= long
            foot.toggle()
            let k = ground.surface(at), name = [.setts, .slab].contains(k) ? "pavement" : k == .boards ? "boards" : k == .metal ? "metal" : k == .grass ? "carpet" : "asphalt"
            if live?.on != true { sound?.step(surface: name, wet: k != .grass, volume: v > 2.6 ? 1 : 0.75) }
            let side: Float = foot ? 0.12 : -0.12
            ring(at + r * side + f * 0.25, 0.8)
        }
        swing = stride / long
        if !shoulder { live?.afoot(V3(at.x, at.y, high), heading: simd_length(pace) > 0.1 ? pace : f, dt: dt, on: LiveSound.floor(ground.surface(at), leaves: ground.leaves(at)), wet: dampness(V3(at.x, at.y, high))) }
    }
    private var live: LiveSound?
    private func dampness(_ p: V3) -> Float { city.rain.weather.at(P2(p.x, p.y)).wet * (city.sheltered(p + V3(0, 0, 1.6)) ? 0.4 : 1) }
    private var swing: Float = 0
    private var caught: Float = 0, by: Float = 0, dodged: Float = 0, brushed: Float = 0
    /// Whether somebody this thick could stand there.
    private func room(_ p: P2, _ r: Float) -> Bool {
        ground.clear(p).distance >= r && (walls?(p)).map { $0.distance >= r } != false && off(p, mine, r) == p && !traffic.autos.contains { simd_distance_squared($0.at, p) < 60 && off(p, traffic.solid($0), r) != p }
    }
    /// The side on which there is a way on within one step: 1 right, -1 left, 0 none.
    private func beside(_ u: P2, _ aside: P2, _ r: Float) -> Float {
        let away = ground.clear(at).away, first: Float = simd_dot(away, aside) < 0 ? -1 : 1
        for k in [Float(0.12), 0.24, 0.36, 0.48, 0.60] { for s in [first, -first] where room(at + aside * s * k, r) && room(at + aside * s * k + u * 0.35, r) { return s } }
        return 0
    }
    /// Through a bush: it rustles, and a few leaves come off.
    private func brush(_ gone: Float, _ p: P2, _ z: Float, _ v: P2, _ k: Float, _ loud: Float) {
        guard k > 0.12 else { brushed = 9; return }
        brushed += gone
        guard brushed > 0.75 + loud else { return }
        brushed = 0
        let q = V3(p.x, p.y, z)
        sound?.play("leaves_brush", at: q, volume: loud * (0.4 + 0.6 * k), rate: .random(in: 0.92...1.08))
        shards?.spill("leaf", loud > 0.6 ? 7 : 2, q, V3(v.x, v.y, 0.6), spread: loud > 0.6 ? 0.7 : 0.3, burst: 1.1)
    }
    /// Out of a box, for somebody this thick.
    private func off(_ p: P2, _ s: Solid, _ r: Float) -> P2 {
        let u = P2(sin(s.yaw), cos(s.yaw)), v = P2(u.y, -u.x), d = p - P2(s.at.x, s.at.y), x = simd_dot(d, v), y = simd_dot(d, u), a = s.half.x + r - abs(x), b = s.half.y + r - abs(y)
        guard a > 0, b > 0 else { return p }
        return a < b ? p + v * (x < 0 ? -a : a) : p + u * (y < 0 ? -b : b)
    }

    private func along(_ far: Float) -> [Float] { (1...max(1, Int(far / 0.25))).map { Float($0) * 0.25 } }
    /// How far a lens can go this way before a wall. A post does not count.
    private func room(_ from: V3, _ way: V3, _ long: Float) -> Float {
        var t: Float = 0, hit: Float?
        while t < long {
            t = min(long, t + 0.1)
            if ground.clear(P2(from.x + way.x * t, from.y + way.y * t)).distance < 0.16 { if hit == nil { hit = t }; if t - hit! > 0.4 || t >= long { return max(0, hit! - 0.12) } } else { hit = nil }
        }
        return long
    }
    private func aim(_ dt: Float) {
        let tall = aspect < 1
        var l = Lens()
        if way == .driving, !seating.nearing {
            rig.tall = tall; rig.steady = options.steady; city.rain.calm = options.steady
            rig.held = hands.holding; rig.busy = abs(hands.steer) > 0.25 || hands.throttle > 0.85 || hands.brake > 0.9 && car.speed > 3 ? 1 : 0
            if hands.look != .zero { rig.drag(hands.look) }
            rig.step(dt, car, on: ground)
            l = Lens(eye: rig.eye, yaw: rig.yaw, pitch: rig.pitch, roll: rig.roll, fov: rig.fov)
        } else {
            let t = (swing + (foot ? 1 : 0)) * .pi, k = options.steady ? 0 : bob
            l.eye = V3(at.x + cos(yaw) * sin(t) * 0.018 * k, at.y - sin(yaw) * sin(t) * 0.018 * k, high + Self.eyeHeight - abs(cos(t)) * 0.03 * k)
            l.yaw = yaw; l.pitch = pitch; l.fov = tall ? 60 : 58
            l.roll = sin(t) * 0.0035 * k
            if shoulder {
                // Over the right shoulder, drawn in where a wall or a car stands behind.
                let up = V3(at.x, at.y, high + 1.46), to = ahead(l), side = V3(cos(yaw), -sin(yaw), 0)
                let over = min(0.42, room(up, side, 0.7) - 0.2), hub = up + side * max(0, over)
                var free = room(hub, -simd_normalize(V3(to.x, to.y, 0)), Self.arm + (tall ? 0.7 : 0))
                for s in [mine] + traffic.autos.filter({ simd_distance_squared($0.at, at) < 80 }).map({ traffic.solid($0) }) {
                    for q in along(free) where off(P2(hub.x - to.x * q, hub.y - to.y * q), s, 0.2) != P2(hub.x - to.x * q, hub.y - to.y * q) && hub.z - to.z * q < s.at.z + s.half.z + 0.4 { free = min(free, max(0.35, q - 0.15)); break }
                }
                arm += (free - arm) * min(1, dt * (free < arm ? 30 : 2.5))
                l.eye = hub - to * arm
                l.eye.z = max(l.eye.z, ground.height(P2(l.eye.x, l.eye.y)) + 0.3)
                l.roll = 0; l.fov = tall ? 62 : 55
            }
        }
        if blend < 1, !seating.nearing, !shoulder, way == .walking || rig.view == .cabin, let e = seating.eye(blend, car.matrix, height: { ground.height($0) }, from: (from.eye, from.yaw, from.pitch), to: (l.eye, l.yaw, l.pitch)) {
            let k = blend * blend * (3 - 2 * blend)
            l = Lens(eye: e.at, yaw: e.yaw, pitch: e.pitch, roll: from.roll + (l.roll - from.roll) * k, fov: from.fov + (l.fov - from.fov) * k)
        } else if blend < 1, !seating.nearing {
            let blend = seating.held(blend), k = blend * blend * (3 - 2 * blend)
            func turn(_ a: Float, _ b: Float) -> Float { a + (b - a - 2 * .pi * ((b - a) / (2 * .pi)).rounded()) * k }
            var e = from.eye + (l.eye - from.eye) * k
            if rig.view == .chase { e.z += sin(k * .pi) * 0.25 }
            l = Lens(eye: e, yaw: turn(from.yaw, l.yaw), pitch: from.pitch + (l.pitch - from.pitch) * k, roll: from.roll + (l.roll - from.roll) * k, fov: from.fov + (l.fov - from.fov) * k)
        }
        if glide < 1 {
            let k = glide * glide * (3 - 2 * glide)
            func turn(_ a: Float, _ b: Float) -> Float { a + Self.wrap(b - a) * k }
            l = Lens(eye: from.eye + (l.eye - from.eye) * k, yaw: turn(from.yaw, l.yaw), pitch: from.pitch + (l.pitch - from.pitch) * k, roll: l.roll * k, fov: from.fov + (l.fov - from.fov) * k)
        }
        if way == .walking, !shoulder, let d = life?.phone?.lean { l.eye += d }          // into the kiosk, out of the rain
        lens = l
        if let q = onSet { let e = q(car.matrix); let d = simd_normalize(e.1 - e.0); lens = Lens(eye: e.0, yaw: atan2(d.x, d.y), pitch: asin(d.z), roll: 0, fov: e.2) }
    }
    /// For the tests: a camera of their own. Eye, what it looks at, angle.
    var onSet: ((float4x4) -> (V3, V3, Float))?

    // MARK: what is drawn

    private static func turn(_ p: V3, _ a: V3, _ by: Float) -> float4x4 {
        var o = matrix_identity_float4x4, back = o
        o.columns.3 = V4(p, 1); back.columns.3 = V4(-p, 1)
        return o * float4x4(simd_quatf(angle: by.truncatingRemainder(dividingBy: 2 * .pi), axis: simd_normalize(a))) * back
    }
    private static func move(_ m: float4x4, _ v: V3) -> float4x4 { var t = matrix_identity_float4x4; t.columns.3 = V4(v, 1); return m * t }
    /// Where the lamps are on each model, on the car's left; the right side mirrors them.
    private struct Lights { let head, front, tail, brake, rear: V3 }
    private static let lights: [String: Lights] = {
        let sedan = Lights(head: V3(0.505, -2.11, 0.605), front: V3(0.686, -2.08, 0.605), tail: V3(0.655, 2.12, 0.705), brake: V3(0.426, 2.15, 0.705), rear: V3(0.531, 2.14, 0.747))
        return ["halden": Lights(head: V3(0.479, -2.166, 0.678), front: V3(0.738, -2.126, 0.678), tail: V3(0.62, 2.16, 0.748), brake: V3(0.738, 2.136, 0.748), rear: V3(0.738, 2.128, 0.829)), "sedan": sedan, "police": sedan,
            "hatch": Lights(head: V3(0.479, -1.72, 0.582), front: V3(0.635, -1.69, 0.588), tail: V3(0.590, 1.71, 0.658), brake: V3(0.590, 1.69, 0.801), rear: V3(0.590, 1.70, 0.737)),
            "estate": Lights(head: V3(0.485, -2.19, 0.623), front: V3(0.680, -2.16, 0.623), tail: V3(0.645, 2.22, 0.620), brake: V3(0.645, 2.22, 0.722), rear: V3(0.645, 2.22, 0.799)),
            "taxi": Lights(head: V3(0.56, -2.31, 0.682), front: V3(0.650, -2.31, 0.530), tail: V3(0.693, 2.30, 0.733), brake: V3(0.541, 2.32, 0.733), rear: V3(0.421, 2.32, 0.768)),
            "coupe": Lights(head: V3(0.40, -2.09, 0.569), front: V3(0.525, -2.05, 0.365), tail: V3(0.545, 2.10, 0.675), brake: V3(0.415, 2.12, 0.675), rear: V3(0.290, 2.13, 0.675)),
            "pickup": Lights(head: V3(0.586, -2.37, 0.695), front: V3(0.600, -2.38, 0.527), tail: V3(0.838, 2.40, 0.705), brake: V3(0.838, 2.40, 0.814), rear: V3(0.836, 2.40, 0.901)),
            "van": Lights(head: V3(0.585, -2.38, 0.700), front: V3(0.757, -2.34, 0.705), tail: V3(0.851, 2.46, 0.770), brake: V3(0.850, 2.46, 0.896), rear: V3(0.848, 2.46, 0.996)),
            "bus": Lights(head: V3(0.85, -5.36, 0.689), front: V3(0.780, -5.38, 0.882), tail: V3(1.026, 5.37, 0.775), brake: V3(1.026, 5.37, 0.955), rear: V3(1.026, 5.37, 1.120)),
            "lorry": Lights(head: V3(0.660, -3.46, 0.570), front: V3(0.829, -3.46, 0.570), tail: V3(0.942, 3.38, 0.515), brake: V3(0.808, 3.38, 0.515), rear: V3(0.665, 3.38, 0.515))]
    }()
    /// The clear lens at the back, on the left; the kinds that are not here have none.
    private static let clear: [String: V3] = ["halden": V3(0.695, 2.165, 0.670), "sedan": V3(0.531, 2.138, 0.662), "police": V3(0.531, 2.138, 0.662), "hatch": V3(0.478, 1.732, 0.657), "estate": V3(0.531, 2.240, 0.620), "taxi": V3(0.421, 2.328, 0.696)]
    private static let warm = V3(1.0, 0.86, 0.62), red = V3(1.0, 0.05, 0.02), amber = V3(1.0, 0.42, 0.03)
    /// The car, while the eye is in it.
    var cabin: float4x4? { inCabin ? car.matrix : nil }
    var byHand: Bool { seating.on && blend < 1 }      // Jules's own hands are still at the door
    private var inCabin: Bool { way == .driving && rig.view == .cabin && blend > 0.55 }
    /// Lamps burn while somebody is in it, and until Jules has walked away.
    private var lampsOn: Bool { !cold && (way == .driving || simd_distance(at, P2(car.position.x, car.position.y)) < 32) }

    private func dress(_ dt: Float) {
        var bodies: [Body] = [], marks: [RoadMark] = [], flares: [Flare] = []
        wreck?.update(dt); pileup?.update(dt)
        if way == .driving, abs(car.speed) > 1 { let e: Float = car.speed > 0 ? 1.7 : -1.7; brush(abs(car.speed) * dt, P2(car.position.x, car.position.y) + P2(sin(car.yaw), cos(car.yaw)) * e, car.position.z + 0.1, P2(car.velocity.x, car.velocity.y) * 0.45, car.brushed, 0.95) }
        shards?.step(dt, on: ground)
        if let w = wreck, w.steam > 0 { let p = V3(0.1, -1.85, 0) + w.metal.moved(V3(0, -1.72, 0.80)).xyz * V3(1, 1, 0), q = car.matrix * V4(p, 1); shards?.leak(q.xyz, abs(car.speed), w.steam, dt) }
        let hurt = !plain && wreck.map { !$0.untouched } ?? false
        let eye = lens.eye
        func lamps(_ m: float4x4, _ l: Lights, head: Float, stop: Float, left: Bool = false, right: Bool = false, back: V3? = nil, wreck: Wreck? = nil) {
            let f = -m.columns.1.xyz, to = simd_normalize(eye - m.columns.3.xyz), c = simd_dot(f, to)
            // Close by you see the bulb behind its glass; only from further off is a lamp one blinding spot.
            let far = simd_smoothstep(4, 18, simd_distance(eye, m.columns.3.xyz)), hot = 0.014 + 0.041 * far
            func add(_ p: V3, _ size: Float, _ color: V3, _ halo: Float) { flares.append(Flare(at: V4((m * V4(p, 1)).xyz, size), color: V4(color, halo))) }
            for s in [Float(-1), 1] {
                let k = V3(s, 1, 1), i = s > 0 ? 0 : 1, live = wreck?.harm.lamps
                if let b = back, c < 0 {               // it reverses; the lens shares its housing with the tail lamp
                    let shine = -c * (live?[4 + i] ?? 1)
                    add((wreck?.put(b * k) ?? b * k) + V3(0, 0.05, 0), 0.034, Self.warm * 0.34 * shine, 0.5)
                }
                if let w = wreck, let q = live {           // each where it is now, as bright as it still is
                    if head > 0, c > 0 { add(w.lamp(i) + V3(0, -0.05, 0), hot, Self.warm * head * q[i] * pow(c, 3) * 1.6, 0.35 + 1.0 * pow(c, 8)) }
                    if head > 0, c < 0 { add(w.lamp(4 + i) + V3(0, 0.05, 0), 0.045, Self.red * 0.085 * -c * q[4 + i], 0.40) }
                    if stop > 0, c < 0 { add(w.lamp(6 + i) + V3(0, 0.05, 0), 0.055, Self.red * 0.55 * -c * q[6 + i], 0.5) }
                    if s > 0 ? left : right { add(w.lamp(c > 0 ? 2 + i : 8 + i) + V3(0, c > 0 ? -0.05 : 0.05, 0), 0.04, Self.amber * 0.3 * q[c > 0 ? 2 + i : 8 + i], 0.35) }
                    continue
                }
                if head > 0, c > 0 { add(l.head * k + V3(0, -0.05, 0), hot, Self.warm * head * pow(c, 3) * 1.6, 0.35 + 1.0 * pow(c, 8)) }
                if head > 0, c < 0 { add(l.tail * k + V3(0, 0.05, 0), 0.045, Self.red * 0.085 * -c, 0.40) }
                if stop > 0, c < 0 { add(l.brake * k + V3(0, 0.05, 0), 0.055, Self.red * 0.55 * -c, 0.5) }
                if s > 0 ? left : right { add((c > 0 ? l.front : l.rear) * k + V3(0, c > 0 ? -0.05 : 0.05, 0), 0.04, Self.amber * 0.3, 0.35) }
            }
        }
        func under(_ m: float4x4, _ half: V3, head: Float, stop: Float, back: Float = 0) {
            marks.append(RoadMark(m: Self.move(m, V3(0, 0, 0.012)) * float4x4(diagonal: V4(half.x * 1.5, half.y * 1.2, 1, 1)), color: V4(0.8, 0, 0, 0)))
            if head > 0 { marks.append(RoadMark(m: Self.move(m, V3(0, -half.y - 8, 0.015)) * float4x4(diagonal: V4(4.2, -8, 1, 1)), color: V4(Self.warm * 0.22 * head, 1))) }
            marks.append(RoadMark(m: Self.move(m, V3(0, half.y + 0.9, 0.014)) * float4x4(diagonal: V4(1.5, 1.5, 1, 1)), color: V4(Self.red * (0.012 + 0.10 * stop), 2)))
            if back > 0 { marks.append(RoadMark(m: Self.move(m, V3(0, half.y + 1.5, 0.016)) * float4x4(diagonal: V4(1.9, 2.0, 1, 1)), color: V4(Self.warm * 0.075 * back, 2))) }
        }

        // the player's car
        do {
            var pose: [String: float4x4] = [:]
            let inverse = car.matrix.inverse
            for (i, n) in ["wheel.fl", "wheel.fr", "wheel.rl", "wheel.rr"].enumerated() where pivots[Self.me]?[n] != nil { pose[n] = Self.move(inverse * car.wheels[i].matrix, -pivots[Self.me]![n]!) }
            func bend(_ n: String, _ a: Float) { if let p = pivots[Self.me]?[n] { pose[n] = Self.turn(p, axes[Self.me]![n]!, a) } }
            bend("door.fl", -door * 1.08); bend("door.fr", farDoor * 1.08)
            bend("steering", -car.steering)
            wipe(dt)
            bend("wiper.l", blade * Self.sweep); bend("wiper.r", blade * Self.sweep)
            bend("needle.speed", min(1, abs(car.speed) * 2.237 / 120) * Self.dial); bend("needle.rev", min(1, (car.occupied ? car.rpm : 0) / 7000) * Self.dial)
            let on: Float = lampsOn ? 1 : 0, stop: Float = car.braking && !cold ? 1 : 0
            city.rain.pipes = car.occupied && abs(car.speed) < 9 ? [((car.matrix * V4(-0.43, 2.37, 0.246, 1)).xyz, car.matrix.columns.1.xyz, car.load)] : []
            city.rain.steam = wreck.map { w in w.steam > 0 ? [((car.matrix * V4((V3(0, -1.72, 0.80) + w.metal.moved(V3(0, -1.72, 0.80)).xyz), 1)).xyz, w.steam)] : [] } ?? []
            if let c = city.cabin, let room = city.things[Self.me] {
                var s = Inside(dome: max(lamp, min(1, max(door, farDoor) * 3)), dials: on * (car.occupied ? 1 : 0), windows: P2(window, 0), doors: P2(door * 1.08, farDoor * 1.08))
                s.gear = car.occupied ? car.gear : 0; s.handbrake = car.occupied ? hands.handbrake : 1; s.wiping = stroke < 1 ? 1 : 0
                c.seated = ["sam_seat", "sam_seat_light"]
                sit.step(dt, ahead: car.ahead, aside: car.aside); c.sits = sit.now; c.turned = samTurned; city.seat = Sit.turned(Sit.eyes, sit.now, samTurned)
                if samSits { s.head = V3(-0.36, 0.15, 1.2); s.map = false }
                for a in traffic.autos where a.lamps.contains(.head) && simd_distance(P2(a.at.x, a.at.y), P2(car.position.x, car.position.y)) < 28 && s.beams.count < 4 {
                    let from = (a.body * V4(0, -2.2, 0.65, 1)).xyz, to = simd_normalize(car.position + V3(0, 0, 1.1) - from), straight = simd_dot(to, -a.body.columns.1.xyz)
                    if straight > 0.3 { s.beams.append(V4(from, 70 * straight * straight * straight)) }
                }
                c.now = s
                pose.merge(c.pose(dt, s, car.matrix, room)) { $1 }
            }
            if hurt, let w = wreck {
                // What is bolted to the bent body goes where it goes.
                for (n, p) in pivots[Self.me]! where n != "inside" && n != "outside" && !(n.hasPrefix("window") || n.hasPrefix("door") && max(door, farDoor) < 0.02) {
                    let m = w.metal.moved(n.hasPrefix("wheel") ? p * V3(0.8, 1, 1.2) : p), e = w.metal.moved(p + V3(0, 0.25, 0)), i = w.metal.moved(p * V3(0.55, 1, 1))
                    let near = inCabin ? simd_smoothstep(0.55, 1.45, simd_distance(p, rig.seat)) : 1        // as roomy() in Cabin.metal: the roof by the driver's head stays, so its visor and the pine tree stay on it
                    var t = Self.move(matrix_identity_float4x4, n.hasPrefix("wiper") ? w.metal.moved(V3(0.25, -0.55, 1.05)).xyz : m.xyz * near)
                    if n.hasPrefix("wheel.f") {        // pushed back by the corner in front of it, against the sill
                        let c = w.metal.moved(V3(p.x > 0 ? 0.78 : -0.78, -1.86, 0.45)), back = simd_clamp(-1.86 + c.y + 0.03 - (p.y - 0.31 + m.y), 0, 0.17)
                        t = Self.move(matrix_identity_float4x4, V3(m.x, m.y + back, m.z * 0.3)) * Self.turn(p, V3(0, 0, 1), simd_clamp((m.x - e.x) * 1.1 + (i.y - m.y) * 0.9 + (p.x > 0 ? 1 : -1) * back * 1.3, -0.5, 0.5))
                    } else if n.hasPrefix("wheel") { t = Self.move(matrix_identity_float4x4, V3(m.x, m.y, m.z * 0.3)) * Self.turn(p, V3(0, 0, 1), simd_clamp((m.x - e.x) * 1.1 + (i.y - m.y) * 0.9, -0.5, 0.5)) }
                    pose[n] = t * (pose[n] ?? matrix_identity_float4x4)
                }
            }
            let glow = glowing
            if outside, blend >= 1 || !seating.on && blend > 0.4 { city.jules?.drive(at: car.matrix, steering: car.steering, clock: clock, looks: julesLooks, inner: glowing) } else { city.jules?.undrive() }      // Jules at the wheel, for whoever looks from outside
            if samSits, let p = passenger, has(p.thing) { bodies.append(person(p, car.matrix, glow)) }          // whoever sits there sits there, wherever Jules is and the eye looks from
            bodies.append(Body(thing: Self.me, m: car.matrix, pose: pose, lamps: on, brake: stop, inner: glow, rain: 1, wiper: WiperU(), casts: false, gone: hurt ? wreck!.metal.moved(V3(0.25, -0.55, 1.05)).xyz : V3(), bent: hurt ? bent : nil, harm: hurt ? wreck?.harm : nil))
            if hurt, let bay, let w = wreck {
                let harm = w.harm
                var pose: [String: float4x4] = [:]
                for (n, p) in pivots[Self.parts] ?? [:] where n.hasPrefix("block") { pose[n] = Self.move(matrix_identity_float4x4, w.metal.moved(p).xyz) }
                bodies.append(Body(thing: Self.parts, m: car.matrix, pose: pose, lamps: 0, brake: 0, inner: 0, rain: 1, casts: false, bent: bay, harm: harm)) }
            let h = car.spec.body / 2
            var m = car.matrix; m.columns.3.z = max(m.columns.3.z, ground.height(P2(m.columns.3.x, m.columns.3.y)))
            let back: Float = car.reversing && !cold ? 1 : 0
            under(m, h, head: 0, stop: stop * on, back: back)
            if !inCabin { lamps(car.matrix, Self.lights[Self.me]!, head: on, stop: stop, back: back > 0 ? Self.clear[Self.me] : nil, wreck: hurt ? wreck : nil) }
        }
        if let b = bystander, city.things[b.thing] != nil {
            var m = float4x4(simd_quatf(angle: b.facing, axis: V3(0, 0, 1)))
            m.columns.3 = V4(b.at, 1)
            bodies.append(person(b, m, 0.004))
            renderer.guest?.other(m, dt)
            marks.append(RoadMark(m: Self.move(m, V3(0, 0, 0.012)) * float4x4(diagonal: V4(0.42, 0.42, 1, 1)), color: V4(0.6, 0, 0, 0)))
        }
        // everybody else
        for a in traffic.autos {
            let n = city.things[a.kind.rawValue] == nil ? "sedan" : a.kind.rawValue
            guard let p = pivots[n] else { continue }
            var pose: [String: float4x4] = [:]
            let inverse = a.body.inverse * a.matrix
            for k in ["wheel.fl", "wheel.fr", "wheel.rl", "wheel.rr"] {
                guard let c = p[k] else { continue }
                var m = Self.turn(c, V3(1, 0, 0), a.wheel)
                if k.hasPrefix("wheel.f") { m = Self.turn(c, V3(0, 0, 1), a.steer) * m }
                pose[k] = inverse * m
            }
            if let c = p["steering"], let x = axes[n]?["steering"] { pose["steering"] = inverse * Self.turn(c, x, -a.steer * 3) }      // hands stay on it, so less than a real one turns
            let on: Float = a.lamps.contains(.head) ? 1 : 0, stop: Float = a.lamps.contains(.brake) ? 1 : 0
            let blink: Float = (a.lamps.contains(.left) ? 1 : 0) + (a.lamps.contains(.right) ? 2 : 0)
            if city.jules?.seat(a.id, in: n, at: a.body, clock: clock) == true { pose["driver"] = float4x4() }      // somebody real sits there: the dark shape goes
            let g = plainOthers ? nil : pileup?[a.id].flatMap { $0.hurt && $0.bent != nil ? $0 : nil }
            if let g { for (k, c) in p where k.hasPrefix("wheel") {                                                     // its wheels stand where their hubs were pushed to
                let m = g.metal.moved(c * V3(0.8, 1, 1.2)), e = g.metal.moved(c + V3(0, 0.25, 0)), i = g.metal.moved(c * V3(0.55, 1, 1))
                pose[k] = Self.move(matrix_identity_float4x4, V3(m.x, m.y, m.z * 0.3)) * Self.turn(c, V3(0, 0, 1), simd_clamp((m.x - e.x) * 1.1 + (i.y - m.y) * 0.9, -0.4, 0.4)) * (pose[k] ?? matrix_identity_float4x4)
            } }
            bodies.append(Body(thing: n, m: a.body, pose: pose, paint: a.paint, lamps: on, brake: stop, blink: blink, inner: a.kind == .bus ? 0.09 : 0.002, rain: simd_distance(V3(a.at.x, a.at.y, a.z), eye) < 9 ? 1 : 0, bent: g?.bent, harm: g?.wreck.harm))
            let h = V3(a.make.width, a.make.length, a.make.height) / 2
            let back = a.lamps.contains(.reverse) ? Self.clear[n] : nil
            under(a.matrix, h, head: on, stop: stop, back: back == nil ? 0 : 1)
            lamps(a.body, Self.lights[n] ?? Self.lights["sedan"]!, head: on, stop: stop, left: a.lamps.contains(.left), right: a.lamps.contains(.right), back: back, wreck: g?.wreck)
        }
        for b in plan.beacons ?? [] {
            let to = eye - b.at, far = simd_length(to), t = (clock / b.every + b.phase).truncatingRemainder(dividingBy: 1)
            if b.kind == "turn" {
                // Two beams, back to back. It is only blinding when one of them comes round to you.
                let a = t * 2 * .pi, d = V3(sin(a), cos(a), -0.012), hit = abs(simd_dot(d, to / far))
                flares.append(Flare(at: V4(b.at, b.size), color: V4(b.color * (0.5 + 26 * pow(hit, 90)), 3 + 22 * pow(hit, 90))))
                for s in [Float(1), -1] {
                    let long: Float = 170, d = V3(d.x * s, d.y * s, d.z), side = simd_cross(d, to), l = simd_length(side)
                    guard l > 1 else { continue }
                    // Seen end on it would be a wall of light, so it thins out as it turns to you.
                    let thin = simd_smoothstep(0.02, 0.30, l / far)
                    marks.append(RoadMark(m: float4x4(V4(side / l * 11, 0), V4(d * long / 2, 0), V4(simd_cross(side / l, d), 0), V4(b.at + d * long / 2, 1)), color: V4(b.color * 0.028 * thin, 3)))
                }
            } else {
                let on = simd_smoothstep(0.0, 0.12, t) * (1 - simd_smoothstep(0.42, 0.62, t))
                if on > 0.01 { flares.append(Flare(at: V4(b.at, b.size), color: V4(b.color * on, 1.6))) }
            }
        }
        // what can be knocked over
        for i in loose.near(P2(eye.x, eye.y), within: 75) {
            let t = loose.things[i]
            guard city.things[t.kind] != nil else { continue }
            bodies.append(Body(thing: t.kind, m: t.matrix, pose: [:], rain: 0))
            if !t.moving || t.velocity.z < 0.4 {
                let s = t.solid
                marks.append(RoadMark(m: Self.move(matrix_identity_float4x4, V3(t.middle.x, t.middle.y, ground.height(P2(t.middle.x, t.middle.y)) + 0.012)) * float4x4(simd_quatf(angle: -s.yaw, axis: V3(0, 0, 1))) * float4x4(diagonal: V4(s.half.x * 1.7, s.half.y * 1.7, 1, 1)), color: V4(0.55, 0, 0, 0)))
            }
        }
        // spray behind the traffic
        for a in traffic.autos where a.speed > 4 && simd_distance(V3(a.at.x, a.at.y, a.z), eye) < 45 && Float.random(in: 0...1) < dt * 14 {
            let m = a.matrix, s: Float = Bool.random() ? 1 : -1, p = m * V4(s * (a.make.width / 2 - 0.2), a.make.length / 2 - 0.7, 0.08, 1)
            city.spray(p.xyz, V3(-a.ahead.x, -a.ahead.y, 0) * (0.5 + a.speed * 0.08) + V3(0, 0, .random(in: 0.7...1.3)), min(0.7, a.speed / 16), now: clock)
        }
        posts?.show(lens.eye, bodies: &bodies, marks: &marks, flares: &flares)
        city.rain.jets = posts?.water ?? []
        city.rain.fallen = posts?.downs.count ?? 0
        shards?.show(lens.eye, bodies: &bodies, marks: &marks, ground: ground)
        life?.step(dt, living(dt), quiet: own, falls: posts?.downs.mapValues(\.matrix) ?? [:], bodies: &bodies); marks += life?.contact ?? []
        city.bodies = bodies
        city.marks = marks
        city.flares = flares
        city.inCar = inCabin
        city.ground = ground.height(P2(eye.x, eye.y))
        city.wind = V4(moved, 1)
        for w in traffic.walkers { still[w.id] = min(1, max(0, (still[w.id] ?? (w.speed > 0.15 ? 0 : 1)) + (w.speed > 0.15 ? -dt : dt) * 3.5)) }
        if still.count > 200 { still = still.filter { k, _ in traffic.walkers.contains { $0.id == k } } }
        if let j = city.jules { crowd.show(j); j.ceiling = Entrance.all.min { a, b in let e = P2(lens.eye.x, lens.eye.y); return a.distance(e) < b.distance(e) }?.ceiling(sign: marquee) }
        city.folk = traffic.walkers.map { w in Folk(figure: city.jules?.stranger(w.id) ?? w.figure, at: w.at, yaw: .pi - w.yaw, walked: w.walked, still: still[w.id] ?? 0, time: clock + Float(w.id % 97) * 1.7) } + (me.map { [$0] } ?? [])
            + (met ? companion.folk.map { [$0] } ?? [] : [])
            + (bystander.flatMap { b in city.things[b.thing] == nil ? [Folk(figure: Self.stranger, at: b.at, yaw: b.facing, walked: 0, still: 1, time: clock)] : nil } ?? [])
    }
    /// What the animals can see and hear of the street.
    private func living(_ dt: Float) -> LifeWorld {
        parked = way == .driving || abs(car.speed) > 0.2 ? 0 : parked + dt
        let me = LifeWorld.Car(at: P2(car.position.x, car.position.y), ahead: P2(sin(car.yaw), cos(car.yaw)) * (car.speed < 0 ? -1 : 1), speed: abs(car.speed), half: P2(0.92, 2.35), mine: true, stood: parked)
        var cars = [me]; let e = P2(lens.eye.x, lens.eye.y)
        for a in traffic.autos where simd_distance_squared(a.at, e) < 6400 { let v = a.going, s = simd_length(v); cars.append(.init(at: a.at, ahead: s > 0.3 ? v / s : a.ahead, speed: s, half: a.half, mine: false, stood: 0)) }
        let sky = city.rain.weather, ground = self.ground, city = self.city
        let folk = traffic.walkers.lazy.map { P2($0.at.x, $0.at.y) }.filter { simd_distance_squared($0, e) < 1600 }
        return LifeWorld(eye: lens.eye, look: ahead(lens), foot: way == .walking && blend >= 1 ? at : nil, pace: simd_length(pace), cars: cars, clock: clock, rain: min(1, sky.at(e).rain), height: { ground.height($0) }, clear: { ground.clear($0) }, dry: { city.sheltered($0) }, road: { ground.surface($0) == .tar }, wind: { let v = sky.wind(at: $0); return v * min(1, 7 / max(0.1, simd_length(v))) }, play: { _, _, _, _ in }, folk: Array(folk))
    }
    private var parked: Float = 0
    private func person(_ p: Cast, _ m: float4x4, _ glow: Float) -> Body {
        var pose: [String: float4x4] = [:]
        if let h = pivots[p.thing]?["head"] {
            let turn = Self.turn(h, V3(0, 0, 1), p.yaw) * Self.turn(h, V3(1, 0, 0), p.pitch)
            pose["head"] = turn
            if let j = pivots[p.thing]?["jaw"] { pose["jaw"] = turn * Self.turn(j, axes[p.thing]?["jaw"] ?? V3(1, 0, 0), p.jaw) }
        }
        return Body(thing: p.thing, m: m, pose: pose, inner: glow, casts: false)
    }
    /// Jules, whenever they are out of the car and the eye is far enough back to see them.
    private var me: Folk? {
        if let b = seating.body(blend, car.matrix, clock: clock, height: { ground.height($0) }) {          // at the door of the car, with their hands
            city.jules?.poses[Jules.figure] = b.pose; city.jules?.headless = simd_distance(lens.eye, b.head) < 0.45; return b.folk
        }
        city.jules?.poses[Jules.figure] = nil; city.jules?.headless = false
        let seen = (way == .walking || seating.nearing) && shoulder && simd_distance(P2(lens.eye.x, lens.eye.y), at) > 0.62 && (seating.nearing || seating.on || blend > 0.35)
        return seen ? Folk(figure: city.jules == nil ? Self.me2 : Jules.figure, at: V3(at.x, at.y, high), yaw: .pi - front, walked: walked, still: rest, time: clock) : nil
    }
    private var still: [Int: Float] = [:]
    static let stranger = (UserDefaults.standard.object(forKey: "stranger") as? Int) ?? 412      // stands in for somebody who has no model yet
    static let sweep: Float = -.pi / 2, dial: Float = -.pi * 1.5
    private var pace2: Float { brisk == .slow ? 0.72 : brisk == .normal ? 0.58 : 0.40 }       // seconds for one stroke
    private func wipe(_ dt: Float) {
        let v = abs(car.speed), on = way == .driving && key > 1.6 && !cold && wipers != .off
        if stroke == 0 {                                                      // at rest: how hard to go next
            rested += dt
            let up: Float = brisk == .slow ? 0 : 1.5
            brisk = wipers != .auto && wipers != .off ? wipers : city.sheltered(car.position + V3(0, 0, 1.6)) || v < 3 - up ? .slow : v < 19 - up || (brisk != .fast && v < 20) ? .normal : .fast
            let falls = city.rain.weather.now.rain
            if wipers == .auto, falls > 1.45, brisk == .normal { brisk = .fast }
            if wipers == .auto, falls < 0.04 { blade = 0; return }                  // nothing to wipe
            guard on, rested * min(1, 0.35 + 0.65 * falls) > (brisk == .slow ? 1.7 : brisk == .normal ? 0.12 : 0) else { blade = 0; return }
            rested = 0
            if inCabin { voice?.hit("car_wipe_out", volume: 0.35, rate: 0.58 / pace2) }
        }
        // once started a stroke is always finished
        let was = stroke
        stroke += dt / pace2
        if was < 1, stroke >= 1, inCabin { voice?.hit("car_wipe_back", volume: 0.32, rate: 0.58 / pace2) }
        if stroke >= 2 { stroke = 0 }
        blade = 0.5 - 0.5 * cos(stroke * .pi)
    }

    func shot() -> Shot {
        var s = Shot()
        (s.eye, s.yaw, s.pitch, s.roll, s.fov) = (lens.eye, lens.yaw, lens.pitch, lens.roll, lens.fov)
        s.time = clock
        s.street = simd_length(P2(lens.eye.x, lens.eye.y)) < 420 ? marquee : V4(1, 0, 0, 0)
        s.mirror = lens.eye.z < 5.5 && lens.eye.y < 252 ? 0 : nil           // the hill has no level water worth drawing the city twice for
        s.dust = false
        s.film = city.film
        s.gain = options.bright
        s.black = black
        s.touches = touches
        if let l = lampLight { s.torch = l.torch; s.drive = l.across }
        if let w = wreck, !w.untouched { s.beams = SIMD2(w.harm.lamps[0], w.harm.lamps[1]) }
        return s
    }

    // MARK: what is heard

    private static let beds: [String: String] = ["quay": "night_quay", "ferry": "night_quay", "cannery_quay": "night_quay", "mole": "night_quay", "market": "night_market", "bellrow": "night_market", "arcade": "night_market",
        "marlow": "oldtown", "terrace": "oldtown", "flatiron": "oldtown", "gusset": "oldtown", "tv": "oldtown", "coastrow": "night_fair", "seaview": "night_fair", "station": "night_station", "hospital": "night_hospital", "park": "night_gardens", "hotel": "gardens", "crescent": "gardens",
        "cannery": "industrial", "depot": "industrial", "gasworks": "industrial", "print": "industrial", "millrow": "industrial", "westbank": "industrial", "hill": "night_hill", "beyond": "night_hill", "cliffs": "night_hill"]
    private var listened: Float = 0
    private var steamed: Float = 0.45
    private let patter = Patter(), surge = Surge()
    private static let wets: Set<String> = ["loop_gutter", "loop_downpipe"]
    var here: String { block(at: way == .driving ? P2(car.position.x, car.position.y) : at) }
    private func block(at p: P2) -> String {
        plan.blocks.min { a, b in gap(a.box, p) < gap(b.box, p) }?.name ?? "marlow"
    }
    private func gap(_ b: [Float], _ p: P2) -> Float { simd_length(simd_max(simd_max(P2(b[0], b[1]) - p, p - P2(b[2], b[3])), .zero)) + ((b[2] - b[0]) * (b[3] - b[1])).squareRoot() * 0.001 }

    /// Off while the story is running: nobody in that car wants music.
    private(set) var radio: Radio?
    private func hear(_ dt: Float) {
        weather(dt)
        if Weather.brews { surge.update(dt, eye: ears?.at ?? lens.eye, now: clock, city: city, ground: ground, sound: sound) }
        din.update(dt, (wreck.map { [one($0)] } ?? []) + (pileup?.guests.values.map { one($0) } ?? []), water: posts?.water ?? [], eye: ears?.at ?? lens.eye, inside: inCabin && ears == nil, lid: lid)
        guard let sound else { return }
        life?.sound = sound; if hornHeld { life?.bang(car.position) }
        radio?.update(dt: dt, near: inCabin && !own && !cold ? 1 : way == .driving && !own && !cold ? 0.3 : 0, lid: inCabin ? 0 : 0.8, at: P2(car.position.x, car.position.y), covered: city.sheltered(car.position + V3(0, 0, 1.6)))
        let e = ears?.at ?? lens.eye, look = ears?.yaw ?? lens.yaw, inside = inCabin && ears == nil
        sound.listener(position: e, yaw: look)
        let slip = car.wheels.map(\.slip).max() ?? 0
        voice?.scrape = max(abs(car.scrape), din.rub(-1))
        voice?.brake = car.controls.brake
        voice?.away = way == .driving && ears == nil ? (rig.view == .chase ? 4 : 0.5, 0) : (simd_distance(e, car.position), atan2(car.position.x - e.x, car.position.y - e.y) - look)
        voice?.update(dt: dt, rpm: car.rpm, throttle: car.controls.throttle, load: car.load, speed: car.speed, slip: slip, surface: car.wheels[0].surface, inside: inside, wet: city.rain.weather.now.wet)
        others?.update(dt: dt, ear: e, yaw: look, cars: traffic.autos.filter { !$0.wrecked }.map { .init(id: $0.id, position: V3($0.at.x, $0.at.y, $0.z + 0.5), speed: $0.speed, kind: $0.kind == .bus || $0.kind == .lorry ? .bus : .car) }, inside: inside)
        for a in traffic.autos where a.horn && spoken["horn \(a.id)"] == nil {
            spoken["horn \(a.id)"] = V3(clock, 0, 0)
            life?.bang(V3(a.at.x, a.at.y, a.z)); sound.play(a.make.length > 6 ? "horn_truck" : "horn_small", at: V3(a.at.x, a.at.y, a.z + 0.8), volume: 0.8)
        }
        spoken = spoken.filter { !$0.key.hasPrefix("horn") || clock - $0.value.x < 3 }
        patter.mute = live?.on == true; voice?.live = patter.mute; voice?.gear = car.gear; voice?.cold = cold
        voice?.harm = wreck.map { min(1, $0.metal.folded / 120_000 + ($0.harm.leaks ? 0.3 : 0)) } ?? 0         // J that went into its metal: after 45 000, a stop from 20 mph, it starts badly
        patter.update(dt, sound, ear: e, weather: city.rain.weather, ground: ground, city: city, inside: inside, window: window)
        voice?.rain = patter.mute ? 0 : min(1, city.rain.weather.at(P2(e.x, e.y)).rain)
        live?.outside(at: e, yaw: look, weather: city.rain.weather, lie: patter.lie, low: patter.low, roofed: city.sheltered(e), inside: inside, window: window, speed: abs(car.speed))
        listened -= dt
        guard listened < 0 else { return }
        listened = 0.5
        let out = city.rain.weather.now                                                             // the windows steam up in the cold and the wet, more with two who breathe
        steamed += (simd_clamp(0.45 + 0.03 * (7 - out.warm) + 0.18 * (out.rain - 1) + (passenger != nil ? 0.15 : 0) - 0.4 * window, 0.12, 0.72) - steamed) * 0.012
        if Weather.brews { city.glass?.mist = steamed }
        let sky = city.rain.weather.at(P2(e.x, e.y)), flow = simd_clamp(sky.pond, 0, 1.6)             // gutters and pipes run with the water that stands
        sound.rain(min(1, 0.22 + 0.78 * sky.rain))
        let b = Self.beds[here] ?? "oldtown"
        if b != bed { bed = b; sound.enter(zone: b, fade: 3) }
        sound.muffle(id: "bed", amount: inside ? 0.55 - 0.4 * window : city.sheltered(e) ? 0.35 : 0)
        // Things that hum, drip and mutter, as the blocks say.
        for t in city.tiles.values { for q in t.file.meta.sounds {
            let id = "\(t.name)/\(q.id)", d = simd_distance(q.at, e)
            if d < 45, spoken[id] == nil || Self.wets.contains(q.sound) { spoken[id] = q.at; sound.emit(id: id, sound: q.sound, at: q.at, volume: q.volume * (Self.wets.contains(q.sound) ? flow : 1)) }
            else if d > 60, spoken[id] != nil { spoken[id] = nil; sound.stop(id: id, fade: 1) }
        } }
    }
    /// Out of the city: everything it was playing goes quiet.
    func hush() {
        for k in spoken.keys where !k.hasPrefix("horn") { sound?.stop(id: k) }
        spoken = [:]
        patter.close(sound); sound?.rain(1); live?.away()
        din.close()
        voice?.running = false
        voice?.level = 0; others?.level = 0
        radio?.update(dt: 0, near: 0, at: .zero, covered: false)
        horn = false
        sound?.muffle(id: "bed", amount: 0)
    }
    /// The game is paused: nothing of any car hangs in the air. The next update brings it back.
    func quietCars() { voice?.rest(); others?.rest(); din.rest() }
    func unhush() { voice?.level = 1; others?.level = 1 }
}
