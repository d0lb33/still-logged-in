import AVFoundation
import CoreAudio
import simd

/// Rain, thunder and steps worked out while they play: one guest of the SoundStage. The car does the same for itself, in CarVoice.
/// If it cannot run, or the player's setting says no, `on` is false and today's files play as before; every caller asks `on` first.
/// Main thread, except `render`, which belongs to the audio thread: nothing there allocates, waits or reads.
final class LiveSound: @unchecked Sendable {
    private static var made: (of: SoundStage, live: LiveSound)?
    static func of(_ s: SoundStage) -> LiveSound {
        if let m = made, m.of === s { return m.live }
        let l = LiveSound(s); made = (s, l); return l
    }
    /// "-liveSound NO" and today's files are back.
    static var wanted: Bool { UserDefaults.standard.object(forKey: "liveSound") == nil || UserDefaults.standard.bool(forKey: "liveSound") }

    var on: Bool { able && !core.broken }
    /// 0 all of it, 1 fewer drops near by and only the nearest strangers' steps, 2 fewer still and none. The Governor sets it.
    var thrift = 0 { didSet { if thrift != oldValue { core.few([900, 400, 150][min(2, max(0, thrift))]) } } }
    private let able: Bool, stage: SoundStage, core = Core()

    private init(_ s: SoundStage) {
        stage = s
        // Every place must have its bed without rain, or it would rain twice.
        able = Self.wanted && s.catalogue["bed_oldtown_dry"] != nil && s.catalogue["bed_street_dry"] != nil
        guard able else { return }
        s.dry = true
        let core = core, format = AVAudioFormat(standardFormatWithSampleRate: 44100, channels: 2)!
        func room(_ z: String) { core.steps.space.place = Space.places[Self.rooms[z] ?? "room"]! }
        s.entered = { room($0) }; if !s.zone.isEmpty { room(s.zone) }
        s.adopt { engine, out in
            core.begin()                                                    // a new engine, after a call or other headphones: from nothing, softly
            let node = AVAudioSourceNode(format: format) { quiet, _, frames, list in core.render(quiet, Int(frames), list) }
            engine.attach(node); engine.connect(node, to: out, format: format)
        }
    }
    private static let logs = UserDefaults.standard.bool(forKey: "soundLog")
    private var calls = 0, busy = 0.0, told = CACurrentMediaTime()
    /// "-soundLog YES": every five seconds what the sound thread and the calls from the pictures cost.
    private func timed(_ what: String, _ from: Double) {
        guard Self.logs else { return }
        let now = CACurrentMediaTime(); busy += now - from; calls += 1
        if now - told > 5 { let l = load(); print(String(format: "SOUND %@ %@ mean %.2f%% worst %.1f%% of a buffer, main %.4f ms a picture%@", what, stage.zone, l.mean * 100, l.worst * 100, busy / Double(calls) * 1000, on ? "" : " OFF")); told = now; calls = 0; busy = 0 }
    }
    private static let rooms: [String: String] = ["street": "street", "oldtown": "street", "market": "street", "industrial": "street", "harbour_front": "open", "gardens": "open", "hill": "open", "alley": "alley", "lobby": "hall", "house": "house", "stairs": "stairs", "upstairs": "stairs", "passage": "alley", "balcony": "open", "kitchen": "room", "offices": "room", "booth": "room",
        "night_market": "street", "night_fair": "open", "night_station": "hall", "night_hospital": "street", "night_quay": "open", "night_hill": "open", "night_gardens": "open"]

    // MARK: Rain

    /// How strongly it rains into a place, so that all of it together is as loud as the place was with its old bed.
    private static let much: [String: Float] = ["hill": 0.84, "night_hill": 0.84, "gardens": 0.92, "night_gardens": 0.92]

    /// Out in the city, once a picture. lie: what the rain falls on round the ear, from Patter. low: something thin hangs over the head; roofed: anything does.
    func outside(at e: V3, yaw: Float, weather w: Weather, lie: (stone: Float, water: Float, leaves: Float, tin: Float), low: Bool, roofed: Bool, inside: Bool, window: Float, speed: Float) {
        guard on else { return }
        let began = Self.logs ? CACurrentMediaTime() : 0
        let p = SIMD2(e.x, e.y), s = w.at(p), pond = simd_clamp(s.pond, 0, 1.6)
        var a = RainVoice.Aim()
        a.level = inside ? 1.24 : Self.much[stage.zone] ?? 1.24; a.rain = s.rain; a.drop = s.drop; a.gust = w.gust(at: p) * min(1, s.wind / 8)
        let wet = 0.12 * pond; a.film = lie.stone * (1 - wet); a.puddle = lie.stone * wet; a.water = lie.water; a.leaves = lie.leaves; a.tin = lie.tin
        a.awning = low && !inside ? 1 : 0; a.cover = roofed && !inside ? 0.85 : 0; a.car = inside ? 1 : 0; a.shut = inside ? 0.9 * (1 - window) : 0; a.open = yaw - 1.4
        a.run = 0.18 * pond; a.speed = inside ? speed : 0; a.yaw = yaw
        core.send(a, yaw: yaw, quiet: w.quiet, shut: inside ? 0.75 * (1 - 0.8 * window) : 0)
        timed(inside ? "car" : "city", began)
    }
    /// In the rooms, once a picture. Places under the sky have a bed without rain; everywhere else it comes in by the door, if one stands open.
    func inside(yaw: Float) {
        guard on else { return }
        let began = Self.logs ? CACurrentMediaTime() : 0
        var a = RainVoice.Aim(); a.yaw = yaw
        let sky = stage.isDry
        if sky { a.level = Self.much[stage.zone] ?? 1.24; if stage.zone == "alley" { a.awning = 0.4 } } else { a.level = near * (0.3 + 1.0 * gap); a.shut = 0.35 + 0.5 * (1 - gap); a.open = gapWay; a.narrow = 1; a.cover = 1 }
        core.send(a, yaw: yaw, quiet: false, shut: sky ? 0 : 0.85 - 0.3 * gap)
        near = max(0, near - 0.05)                                          // the doors are only heard while somebody says how they stand
        timed("room", began)
    }
    /// The street door, once a picture while somebody is near it: how far it stands open and where it is from the ear, clockwise from +Y.
    func door(_ open: Float, way: Float) { gap = open; gapWay = way; near = 1 }
    private var gap: Float = 0, near: Float = 0, gapWay: Float = 0
    /// Nobody is anywhere: the title, a menu.
    func away() { guard on else { return }; var a = RainVoice.Aim(); a.level = 0; core.send(a, yaw: 0, quiet: true, shut: 0) }

    // MARK: Thunder

    private let forge = DispatchQueue(label: "sound.thunder", qos: .utility)
    private var ready: [(far: Float, clap: ThunderVoice.Clap)] = [], forging = false
    /// It has flashed: the sound is on its way. Never two in the making.
    func coming(far: Float) {
        guard on, !forging else { return }
        forging = true; let seed = UInt32.random(in: 1...UInt32.max), crack = far < 1100 ? (stage.catalogue["thunder_near"]?.files.randomElement()).flatMap { stage.path(of: $0) } : nil
        forge.async { [weak self] in
            let c = ThunderVoice.make(metres: far, seed: seed, crack: crack)
            DispatchQueue.main.async {
                guard let self else { return }
                self.forging = false; self.ready.append((far, c)); if self.ready.count > 2 { self.ready.removeFirst() }
                if let l = self.late { self.late = nil; self.thunder(loud: l.loud, far: l.far, way: l.way) }
            }
        }
    }
    private var late: (loud: Float, far: Float, way: SIMD2<Float>)?
    /// It is here.
    func thunder(loud: Float, far: Float, way: SIMD2<Float>) {
        guard on else { return }
        guard let i = ready.firstIndex(where: { abs($0.far - far) < 0.25 * far }) else { late = (loud, far, way); coming(far: far); return }       // one nobody saw flash: a tenth of a second late
        let c = ready.remove(at: i).clap
        core.thunder.play(c, gain: Self.boom * (0.35 + 0.65 * loud) * (far < 1100 ? 1.45 : far < 3000 ? 1 : 0.55), bearing: atan2(way.x, way.y))
    }
    static var boom: Float = 0.68

    // MARK: Steps

    /// So much less or more than it comes, so that no floor is louder than its files were. Decibels, from bench/level.swift.
    static var trim: [StepVoice.Floor: Float] = [.asphalt: -0.8, .setts: -1.6, .stone: -0.4, .concrete: -1, .terrazzo: -0.9, .tile: -2.7, .boards: -6.6, .carpet: -7.4, .metal: -6.6, .grass: -3.1, .puddle: -10.3, .gravel: -9, .mud: -9, .sand: -6]
    /// The player on foot, seen through their own eyes, once a picture: where they stand, which way they go, seconds, and the floor.
    func afoot(_ at: V3, heading: SIMD2<Float>, dt: Float, on floor: StepVoice.Floor, wet: Float) {
        guard on else { return }
        tread = (floor, wet)
        if unseen.onStep == nil { unseen.onStep = { [weak self] _, _, part, force, slide, place in guard let self else { return }; self.touch(Jules.figure, part, force, slide, place, self.tread.0, wet: self.tread.1, mine: true) } }
        bound = atan2(heading.x, -heading.y)
        unseen.walk(at, yaw: bound, dt: dt, loop: 1.56, usual: 1.23, ground: { _ in at.z }) { _, _, _, _, _, _ in }
    }
    /// The same while they stand in a room: the foot that was in the air comes down.
    func halted(_ at: V3, dt: Float) {
        guard on, unseen.onStep != nil else { return }
        unseen.walk(at, yaw: bound, dt: dt, loop: 1.56, usual: 1.23, ground: { _ in at.z }) { _, _, _, _, _, _ in }
    }
    private var bound: Float = 0
    private var unseen = Jules.Unseen(), tread = (StepVoice.Floor.asphalt, Float(1)), heels: [Int: Double] = [:], met = 0.0
    /// Sam's last real contact is a while ago: while they are not drawn none comes, and the old call has to do.
    var friendSilent: Bool { CACurrentMediaTime() - met > 0.9 }
    /// One touch of a boot, from Jules.onStep.
    func touch(_ who: Int, _ part: Jules.Touch, _ force: Float, _ slide: Float, _ place: V3, _ floor: StepVoice.Floor, wet: Float, mine: Bool = false) {
        guard on else { return }
        let (ear, yaw) = stage.heardFrom, d = place - ear, me = who == Jules.figure, friend = who == Jules.friend, now = CACurrentMediaTime()
        if force <= 0 { return }                                            // somebody is only being put on their feet
        if friend { met = now }
        let off = simd_length(SIMD2(d.x, d.y))
        if !me, !friend, off > [11, 6, 0][min(2, max(0, thrift))] || abs(d.z) > 4 { return }
        var c = StepVoice.Contact(); c.floor = floor; c.wet = wet; c.slide = slide
        c.parts = part == .heel ? .heel : part == .toe ? .ball : .lift
        if part == .heel { if heels.count > 60 { heels = [:] }; heels[who] = now }
        let ran = part == .toe && now - (heels[who] ?? 0) > 0.5
        c.speed = ran ? 3.4 : 1.4
        c.force = min(1, force * 1.5 / (part == .toe && !ran ? 0.55 : 1))
        c.shoe = me ? .jules : friend ? .sam : .stranger(who)
        if mine { c.side = part == .lift ? 0 : simd_clamp(d.x * cos(yaw) - d.y * sin(yaw), -0.14, 0.14); c.ahead = 0.2 }       // one's own feet are where one is
        else { c.side = d.x * cos(yaw) - d.y * sin(yaw); c.ahead = d.x * sin(yaw) + d.y * cos(yaw); c.away = 1 }
        c.level = pow(10, (Self.trim[floor] ?? -6) / 20) * (me || friend ? 1 : 0.5)
        core.steps.step(c)
    }
    /// Standing water under a sole: metres deep, 0...1 how hard. It comes a picture or two after the boot, which has already sounded.
    func splash(at place: V3, deep: Float, hard: Float) {
        guard on, deep > 0.002 else { return }
        let (ear, yaw) = stage.heardFrom, d = place - ear, off = simd_length(SIMD2(d.x, d.y))
        if off > 11 || abs(d.z) > 4 { return }
        var c = StepVoice.Contact(); c.floor = .puddle; c.parts = .water; c.wet = simd_clamp(deep / 0.034, 0.1, 1); c.force = simd_clamp(hard, 0.1, 1)
        if off < 0.6 { c.ahead = 0.2 } else { c.side = d.x * cos(yaw) - d.y * sin(yaw); c.ahead = d.x * sin(yaw) + d.y * cos(yaw); c.away = 1 }
        c.level = off < 0.6 ? 2 : 1.2
        core.steps.step(c)
    }
    /// What today's files call a floor.
    static func floor(_ s: String) -> StepVoice.Floor { s == "pavement" ? .stone : StepVoice.Floor(rawValue: s) ?? .asphalt }
    static func floor(_ s: Surface, leaves: Float = 0) -> StepVoice.Floor {
        if leaves > 0.4 { return .grass }
        switch s { case .tar, .paint: return .asphalt; case .setts: return .setts; case .slab: return .stone; case .grass: return .grass; case .boards: return .boards; case .metal: return .metal; case .water: return .puddle }
    }

    /// How much of its time the sound thread needs for this, on average and at worst since the last call; 1 is all there is.
    func load() -> (mean: Float, worst: Float) { core.load() }

    // MARK: The audio thread

    final class Core: @unchecked Sendable {
        let rain = RainVoice(), steps = StepVoice(), thunder = ThunderVoice()
        /// Set by the audio thread, for good: it made nonsense, or needs far more time than it may.
        var broken: Bool { flag.pointee }
        private let flag = UnsafeMutablePointer<Bool>.allocate(capacity: 1), lock = UnsafeMutablePointer<os_unfair_lock>.allocate(capacity: 1), most = 512
        private let a = UnsafeMutablePointer<Float>.allocate(capacity: 512), b = UnsafeMutablePointer<Float>.allocate(capacity: 512)
        private var aim = RainVoice.Aim(), fresh = true, soft = false, rise: Float = 0, still = 0, since = 0, drops: Float = 900
        private var spent = 0.0, played = 0.0, top = 0.0, slow = 0, unit = 0.0
        private var told = (spent: 0.0, played: 0.0, top: 0.0), wipe = false
        init() {
            flag.initialize(to: false); lock.initialize(to: os_unfair_lock()); aim.level = 0
            var t = mach_timebase_info(); mach_timebase_info(&t); unit = Double(t.numer) / Double(t.denom) * 1e-9
        }
        deinit { flag.deallocate(); lock.deallocate(); a.deallocate(); b.deallocate() }
        func begin() { os_unfair_lock_lock(lock); soft = true; os_unfair_lock_unlock(lock) }
        func few(_ n: Float) { os_unfair_lock_lock(lock); drops = n; os_unfair_lock_unlock(lock) }
        func send(_ x: RainVoice.Aim, yaw: Float, quiet: Bool, shut: Float) {
            os_unfair_lock_lock(lock); aim = x; fresh = true; os_unfair_lock_unlock(lock)
            thunder.update(yaw: yaw, quiet: quiet, shut: shut)
        }
        func load() -> (mean: Float, worst: Float) {
            os_unfair_lock_lock(lock); let t = told; wipe = true; os_unfair_lock_unlock(lock)
            return (t.played > 0 ? Float(t.spent / t.played) : 0, Float(t.top))
        }
        func render(_ quiet: UnsafeMutablePointer<ObjCBool>, _ frames: Int, _ list: UnsafeMutablePointer<AudioBufferList>) -> OSStatus {
            let o = UnsafeMutableAudioBufferListPointer(list), l = o[0].mData!.assumingMemoryBound(to: Float.self), r = o[1].mData!.assumingMemoryBound(to: Float.self), from = mach_absolute_time()
            if flag.pointee { for i in 0..<frames { l[i] = 0; r[i] = 0 }; quiet.pointee = true; return noErr }
            if os_unfair_lock_trylock(lock) {
                if fresh { rain.aim = aim; fresh = false; since = 0 }
                rain.most = drops
                if soft { soft = false; rise = 0 }
                if wipe { wipe = false; spent = 0; played = 0; top = 0 }
                told = (spent, played, top)
                os_unfair_lock_unlock(lock)
            }
            since += frames; if since > 44100 * 20 { rain.aim.level = 0 }            // nobody has said anything about the rain for a long while: the game is elsewhere
            still = rain.aim.level > 0.001 ? 0 : still + frames
            var i0 = 0, sum: Float = 0
            while i0 < frames {
                let m = min(most, frames - i0), x = l + i0, y = r + i0
                if still < 44100 { rain.run(x, y, m) } else { for i in 0..<m { x[i] = 0; y[i] = 0 } }
                steps.run(a, b, m); for i in 0..<m { x[i] += a[i]; y[i] += b[i] }
                thunder.run(a, b, m); for i in 0..<m { x[i] += a[i]; y[i] += b[i] }
                if rise < 1 { for i in 0..<m { rise = min(1, rise + 1 / 6600); x[i] *= rise * rise; y[i] *= rise * rise } }
                for i in 0..<m { sum += x[i] + y[i] }
                i0 += m
            }
            if !sum.isFinite { flag.pointee = true; for i in 0..<frames { l[i] = 0; r[i] = 0 } }
            let used = Double(mach_absolute_time() - from) * unit, long = Double(frames) / 44100, share = used / long
            spent += used; played += long; top = max(top, share)
            slow = share > 0.5 ? slow + 4 : max(0, slow - 1); if slow > 400 { flag.pointee = true }          // a hundred buffers in a row at half of all there is
            return noErr
        }
    }
}
