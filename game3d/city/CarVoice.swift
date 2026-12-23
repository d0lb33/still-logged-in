import AVFoundation
import CoreAudio
import simd

// The sound of driving. Both classes play through SoundStage's own engine (see SoundStage.adopt), so the limiter, the fades, the
// master switch, phone calls and unplugged headphones are all looked after there. The files are made by city/sound/make.py.
//
// Each is a single source node that reads its loops itself. Players with a varispeed each would drift against one another, and two
// recordings of the same engine at the same speed cancel when they are out of step. Here one crank turns, and every loop is read at
// that crank's angle. Nothing is ever scheduled either, so there is nothing to put back when the engine has been stopped.

/// The car Jules drives. Make one, keep it, and call update every frame.
final class CarVoice {
    /// 0...1. Rain on the roof, heard only inside. The radio and the heater are off until they are turned on.
    var rain: Float = 1, heater: Float = 0, radio: Float = 0
    /// Foot on the brake, 0...1: old pads sing a little just before the car stops.
    var brake: Float = 0
    /// Metres a second along a wall (Car.scrape).
    var scrape: Float = 0
    /// Somebody leaning on the horn. For a short one use hit("car_horn").
    var horn = false
    /// Where the car is from whoever is listening, when they are not in it: metres, and radians clockwise from straight ahead.
    var away: (distance: Float, bearing: Float) = (3, 0)
    /// Everything the car does, together. 0 while it is parked and forgotten.
    var level: Float = 1
    /// Whether the engine runs. start() and stop() change it with the proper noise; set it to change it silently.
    var running = false { didSet { if running != oldValue { fade = running ? 1 : 0; since = 99 } } }
    /// Engine and tyres worked out while they play, instead of today's files.
    var live = true
    /// The gear it is in, 0 for none, and how broken the engine is, 0...1.
    var gear = 0, harm: Float = 0
    /// It has stood for a long time.
    var cold = false
    /// For tests: how the next start goes.
    var next: Motor.Start?
    private var plan = Motor.Start(), tickets = 1
    /// True once the files have been read, about a tenth of a second after init.
    var ready: Bool { core.ready }

    /// folder: where the audio is, for tests. In the app it is found in the bundle.
    init(stage: SoundStage, folder: URL? = nil) {
        self.stage = stage
        book = stage.catalogue
        let core = core, book = book
        DispatchQueue.global(qos: .userInitiated).async {
            var reels: [String: [Reel]] = [:]
            for (name, s) in book where name.hasPrefix("car_") {
                reels[name] = s.files.compactMap { Reel(name: $0, loop: s.loop, gain: pow(10, s.gain / 20), folder: folder) }
            }
            core.fill(reels)
        }
        stage.adopt { engine, out in
            let node = AVAudioSourceNode(format: Reel.stereo) { quiet, _, frames, list in core.render(quiet, Int(frames), list) }
            engine.attach(node)
            engine.connect(node, to: out, format: Reel.stereo)
        }
    }
    deinit { core.send { $0.level = 0 } }

    /// Key in: the starter, then the engine. Returns the seconds until it has caught and may be driven off.
    @discardableResult func start() -> Double {
        guard !running else { return 0 }
        running = true
        fade = 0; since = 0
        if live { plan = .any(harm > 0.35 ? .sulky : cold ? .cold : .warm, ticket: plan.ticket + 1); if let next { plan = next; plan.ticket += tickets }; tickets += 1; return Double(plan.caught) + 0.15 }
        hit("car_start")
        return 1.25
    }
    func stop() {
        guard running else { return }
        running = false
        dying = 0; diedAt = lastRpm
        if !live { hit("car_stop") }
    }

    /// One sound of the car's own: "car_gear", "car_kerb", "car_thump", "car_splash", "car_crash_light", "car_crash_heavy", "car_glass",
    /// "car_horn", "car_handbrake", "car_indicator_tick", "car_wiper_out" and the rest. Indoors it is heard as you would from the seat.
    func hit(_ name: String, volume: Float = 1, rate: Float = 1) {
        guard let info = book[name], !info.loop else { return }
        var k = 0
        if info.files.count > 1 {
            k = .random(in: 0..<info.files.count - 1)
            if k >= last[name] ?? .max { k += 1 }
            last[name] = k
        }
        core.hit(name, take: k, gain: max(0, volume), rate: simd_clamp(rate, 0.5, 2), lid: Self.lid[name] ?? 0.4)
        if volume > 0.15 { caption(name) }
    }

    /// Silent within a moment, while the game is paused. The next update() brings it all back.
    func rest() { core.send { $0.level = 0 } }

    /// Call every frame.
    /// throttle, load: 0...1. speed: metres a second. slip: 1 is the most grip there is, above it the tyres slide (the largest of Car.wheels).
    /// inside: whether the listener sits in it. wet: 0 is a dry road, 1 a soaked one.
    func update(dt: Float, rpm: Float, throttle: Float, load: Float, speed: Float, slip: Float, surface: Surface, inside: Bool, wet: Float) {
        func up(_ a: Float, _ b: Float, _ x: Float) -> Float { simd_smoothstep(a, b, x) }
        let v = abs(speed), water = simd_clamp(wet, 0, 1)
        since += dt
        if running, fade < 1 {
            // The recording of the start has its own engine in it. Ours takes over as that one settles, or as soon as it is asked for something.
            if since > 2.3 || (since > 1.25 && throttle > 0.05) { fade = min(1, fade + dt / 0.35) }
        }
        var g = Goal()
        g.live = live; g.harm = simd_clamp(harm, 0, 1); g.mesh = gear > 0 && gear < 4 ? 1 : 0.35; g.speed = v; g.slip = slip; g.wet = water
        lastRpm = rpm
        g.level = level
        g.inside = inside ? 1 : 0
        g.rpm = simd_clamp(rpm, 300, 7000)
        g.pull = simd_clamp(0.25 * throttle + 0.8 * load, 0, 1)
        g[.engine] = fade
        if live {
            g[.engine] = running ? 1 : 0
            g.rough = [.setts: 0.3, .slab: 1.5, .boards: 1.3, .metal: 1.2, .grass: 0.8][surface] ?? 1
            g.start = plan
            if running, since < plan.caught { g.pull = 0; g.fire = 0 }
            if !running, dying < 1.1 {
                dying += dt
                g[.engine] = 1 - up(0.75, 1.1, dying); g.fire = 0; g.pull = 0
                g.rpm = max(20, min(diedAt, 1100) * (1 - up(0, 0.85, dying)))
            }
        }
        // Foot off with the engine spinning: fuel goes into a hot pipe for a second or two.
        if g.pull > 0.35 { hot = min(1, hot + dt * 1.2) } else { hot = max(0, hot - dt * 0.55) }
        g.burble = running && g.pull < 0.12 ? hot * up(2000, 3000, rpm) : 0

        var film = 0.5 + 0.5 * water, drum: Float = 0, pace: Float = 1
        switch surface {
        case .tar, .paint: break
        case .slab: drum = 0.18; pace = 0.55
        case .setts: drum = 1; film *= 0.7
        case .boards: drum = 0.55; pace = 0.62; film *= 0.45
        case .metal: drum = 0.6; pace = 1.35; film *= 0.7
        case .grass: drum = 0.22; pace = 0.45; film *= 0.6
        case .water: film = 1.35
        }
        let fast = up(6, 17, v)
        g[.slow] = film * up(0.3, 6, v) * (1 - 0.85 * fast)
        g[.fast] = film * fast * (0.55 + 0.45 * up(12, 34, v))
        g.rate[Track.slow.rawValue] = 0.72 + 0.045 * min(v, 12)
        g.rate[Track.fast.rawValue] = 0.78 + 0.0115 * min(v, 40)
        g[.setts] = drum * up(0.4, 5, v) * (0.75 + 0.25 * up(5, 16, v))
        g.rate[Track.setts.rawValue] = simd_clamp(v / 8.3 * pace, 0.4, 1.9)
        let loose = up(1.05, 2.8, slip)
        g[.skid] = loose * (surface == .grass ? 0.35 : surface == .water ? 0.5 : 1) * (0.35 + 0.65 * up(0.5, 7, v))
        g.rate[Track.skid.rawValue] = 0.88 + 0.012 * min(v, 25)
        if live { g[.slow] = 0; g[.fast] = 0; g[.skid] *= 0.35; g.burble = 0 }
        g[.squeal] = brake > 0.05 && loose < 0.3 ? up(0.35, 1.2, v) * (1 - up(2.5, 7, v)) * up(0.05, 0.4, brake) * (1 - 0.4 * water) : 0
        g.rate[Track.squeal.rawValue] = 0.94 + 0.015 * v
        g[.scrape] = up(0.15, 5, abs(scrape))
        g.rate[Track.scrape.rawValue] = 0.8 + 0.03 * min(abs(scrape), 14)
        g[.horn] = horn ? 1 : 0
        g[.roof] = inside ? simd_clamp(rain, 0, 1) : 0
        g[.heater] = inside ? simd_clamp(heater, 0, 1) : 0
        g[.radio] = inside ? simd_clamp(radio, 0, 1) : 0

        // From outside it is one thing in one place.
        let near: Float = 2.6, far = max(near, away.distance), p = sin(away.bearing) * 0.8
        g.left = near / far * cos((p + 1) * .pi / 4) * 1.5
        g.right = near / far * sin((p + 1) * .pi / 4) * 1.5
        g.air = 15000 / (1 + max(0, far - 6) / 14) * (cos(away.bearing) < 0 ? 0.7 : 1)
        let goal = g
        core.send { $0 = goal }
        if g[.skid] > 0.4 { caption("car_skid") }
        if g[.scrape] > 0.3 { caption("car_scrape") }
        if g[.radio] > 0.3, !told { told = true; caption("car_radio") } else if g[.radio] == 0 { told = false }
    }

    // How much of each the bodywork keeps out. What comes through the seat, or happens beside the hand, is not kept out at all.
    private static let lid: [String: Float] = [
        "car_start": 1, "car_stop": 0.9, "car_pop": 1, "car_horn": 0.75, "car_splash": 0.6, "car_crash_light": 0.3, "car_crash_heavy": 0.2, "car_glass": 0.1, "car_crunch": 0.25, "car_buckle": 0.2, "car_tear": 0.35, "car_lamp": 0.55, "car_screen": 0, "car_debris": 0.6, "car_settle": 0.3, "car_kerb": 0.25, "car_thump": 0.15,
        "car_gear": 0, "car_handbrake": 0, "car_indicator_tick": 0, "car_indicator_tock": 0, "car_wiper_out": 0.15, "car_wiper_back": 0.15, "car_door_open": 0, "car_door_close": 0.1]
    private let core = Core(), book: [String: SoundStage.Info]
    private weak var stage: SoundStage?
    private var last: [String: Int] = [:], spoken: [String: Double] = [:], told = false
    private var fade: Float = 0, since: Float = 99, hot: Float = 0, dying: Float = 9, diedAt: Float = 820, lastRpm: Float = 820

    private func caption(_ name: String) {
        let now = CACurrentMediaTime()
        guard let text = book[name]?.caption, now - (spoken[name] ?? -100) > 8, let tell = stage?.onCaption else { return }
        spoken[name] = now
        if Thread.isMainThread { tell(text) } else { DispatchQueue.main.async { tell(text) } }
    }

    /// Everything that goes round. The first is the engine, which is ten loops on one crank.
    fileprivate enum Track: Int, CaseIterable {
        case engine, slow, fast, setts, skid, squeal, scrape, horn, roof, heater, radio
        static let names = ["", "car_tyre_slow", "car_tyre_fast", "car_setts", "car_skid", "car_squeal", "car_scrape", "car_horn_hold", "car_roof_rain", "car_heater", "car_radio"]
        /// How much of it the cabin keeps out: some of the road comes up through the floor.
        static let lid: [Float] = [1, 0.95, 0.93, 0.7, 0.85, 1, 0.55, 0.75, 0, 0, 0]
    }

    /// What the car should sound like now. The audio thread moves toward it.
    fileprivate struct Goal {
        var level: Float = 0, inside: Float = 0, rpm: Float = 820, pull: Float = 0, burble: Float = 0
        var left: Float = 0, right: Float = 0, air: Float = 15000
        var live = false, fire: Float = 1, start = Motor.Start(), harm: Float = 0, mesh: Float = 0, speed: Float = 0, slip: Float = 0, wet: Float = 1, rough: Float = 1
        var gain = Eleven(), rate = Eleven(1)
        subscript(_ t: Track) -> Float { get { gain[t.rawValue] } set { gain[t.rawValue] = newValue } }
    }
    /// Eleven numbers with no memory of their own to ask for.
    fileprivate struct Eleven {
        private var a = SIMD16<Float>()
        init(_ x: Float = 0) { a = SIMD16(repeating: x) }
        subscript(_ i: Int) -> Float { get { a[i] } set { a[i] = newValue } }
    }

    // MARK: The audio thread

    /// Owned by the source node. Only `render` touches `now`; the rest goes across under a lock that render never waits for.
    fileprivate final class Core: @unchecked Sendable {
        private struct Shot { var p: UnsafePointer<Int16>?, n = 0, at = 0.0, step = 1.0, gain: Float = 0, lid: Float = 0 }
        private struct Loop { var p: UnsafePointer<Int16>?, n = 0.0, gain: Float = 0, turns = 1.0 }
        private struct Now {
            var goal = Goal(), gain = Eleven(), rate = Eleven(1)
            var rpm: Float = 820, lag: Float = 820, pull: Float = 0, inside: Float = 0, level: Float = 0, left: Float = 0, right: Float = 0, air: Float = 1
            var crank = 0.0, seed: UInt32 = 77, wait: Float = 0
            var deaf: Float = 0                                       // one-pole for distance
            var z = (Float(0), Float(0), Float(0), Float(0), Float(0), Float(0)), echo = 0
        }
        private static let speeds: [Float] = [820, 1500, 2500, 3500, 4800], turns: [Double] = [28, 50, 84, 116, 160]
        private static let block = 32, slots = 10, line = 1024

        private let lock: UnsafeMutablePointer<os_unfair_lock>
        private var goal = Goal(), reels: [String: [Reel]] = [:], filled = false, fresh = false
        private let now = UnsafeMutablePointer<Now>.allocate(capacity: 1)
        private let engine = UnsafeMutablePointer<Loop>.allocate(capacity: 10)       // off and on for each speed
        private let share = UnsafeMutablePointer<Float>.allocate(capacity: 10)
        private let track = UnsafeMutablePointer<Loop>.allocate(capacity: 11), head = UnsafeMutablePointer<Double>.allocate(capacity: 11)
        private let shots = UnsafeMutablePointer<Shot>.allocate(capacity: slots), pops = UnsafeMutablePointer<Loop>.allocate(capacity: 4)
        private let outdoors = UnsafeMutablePointer<Float>.allocate(capacity: block), close = UnsafeMutablePointer<Float>.allocate(capacity: block)
        private let angle = UnsafeMutablePointer<Double>.allocate(capacity: block), echo = UnsafeMutablePointer<Float>.allocate(capacity: line)
        private var live = false
        private let motor = Motor(), road = Road()
        private let pipe = UnsafeMutablePointer<Float>.allocate(capacity: block), bonnet = UnsafeMutablePointer<Float>.allocate(capacity: block), tyre = UnsafeMutablePointer<Float>.allocate(capacity: block), seat = UnsafeMutablePointer<Float>.allocate(capacity: block), own = UnsafeMutablePointer<Float>.allocate(capacity: block)
        private var nearness: Float = 1
        private var motorPull: Float { motor.pull }
        private var asleep = true, whine = (Float(0), Float(0), Float(0)), wallB = Two.low(1150, 0.6), floor = Two.low(210, 0.8), hum = Two.band(138, 1.2)
        // The cabin: a lid on the high notes and two resonances, the boom of the floor and the hum of the doors.
        private let shut = Biquad.low(1250, 0.62), boom = Biquad.peak(92, 1.1, 3.0), doors = Biquad.peak(265, 0.9, 3.5)

        init() {
            lock = .allocate(capacity: 1); lock.initialize(to: os_unfair_lock())
            now.initialize(to: Now())
            engine.initialize(repeating: Loop(), count: 10); share.initialize(repeating: 0, count: 10)
            track.initialize(repeating: Loop(), count: 11); head.initialize(repeating: 0, count: 11)
            shots.initialize(repeating: Shot(), count: Self.slots); pops.initialize(repeating: Loop(), count: 4)
            outdoors.initialize(repeating: 0, count: Self.block); close.initialize(repeating: 0, count: Self.block)
            angle.initialize(repeating: 0, count: Self.block); echo.initialize(repeating: 0, count: Self.line)
        }
        deinit {
            now.deinitialize(count: 1); shots.deinitialize(count: Self.slots)
            lock.deallocate(); now.deallocate(); engine.deallocate(); share.deallocate(); track.deallocate(); head.deallocate()
            pipe.deallocate(); bonnet.deallocate(); tyre.deallocate(); seat.deallocate(); own.deallocate(); shots.deallocate(); pops.deallocate(); outdoors.deallocate(); close.deallocate(); angle.deallocate(); echo.deallocate()
        }

        var ready: Bool { os_unfair_lock_lock(lock); defer { os_unfair_lock_unlock(lock) }; return filled }
        /// The tables are made here, on the loading thread; the audio thread only copies them.
        func fill(_ r: [String: [Reel]]) {
            func loop(_ x: Reel?, _ turns: Double = 1) -> Loop { x.map { Loop(p: UnsafePointer($0.p), n: Double($0.n), gain: $0.gain, turns: turns) } ?? Loop() }
            var made: [Loop] = []
            for (name, turns) in zip(["idle", "1500", "2500", "3500", "4800"], Self.turns) { for way in ["off", "on"] { made.append(loop(r["car_\(name)_\(way)"]?.first, turns)) } }
            for name in Track.names { made.append(loop(r[name]?.first)) }
            for i in 0..<4 { let set = r["car_pop"] ?? []; made.append(loop(set.isEmpty ? nil : set[i % set.count])) }
            os_unfair_lock_lock(lock)
            reels = r; tables = made; filled = true; fresh = true
            os_unfair_lock_unlock(lock)
        }
        private var tables: [Loop] = []
        func send(_ change: (inout Goal) -> Void) { os_unfair_lock_lock(lock); change(&goal); os_unfair_lock_unlock(lock) }

        // Orders wait here as pointers already looked up, so the audio thread never touches a dictionary or a string.
        private struct Pending { var p: UnsafePointer<Int16>, n: Int, step: Double, gain: Float, lid: Float }
        private var pending: [Pending] = { var a = [Pending](); a.reserveCapacity(32); return a }()
        func hit(_ name: String, take: Int, gain: Float, rate: Float, lid: Float) {
            os_unfair_lock_lock(lock); defer { os_unfair_lock_unlock(lock) }
            guard let set = reels[name], !set.isEmpty, pending.count < 16 else { return }
            let r = set[take % set.count]
            pending.append(Pending(p: UnsafePointer(r.p), n: r.n, step: Double(rate), gain: gain * r.gain, lid: lid))
        }

        private func collect() {
            guard os_unfair_lock_trylock(lock) else { return }        // busy: last frame's wishes will do for another few milliseconds
            now.pointee.goal = goal
            if fresh {
                fresh = false; live = true
                for i in 0..<10 { engine[i] = tables[i] }
                for i in 0..<11 { track[i] = tables[10 + i] }
                for i in 0..<4 { pops[i] = tables[21 + i] }
            }
            for o in pending { put(Shot(p: o.p, n: o.n, at: 0, step: o.step, gain: o.gain, lid: o.lid)) }
            pending.removeAll(keepingCapacity: true)
            os_unfair_lock_unlock(lock)
        }
        /// Into a free place, or over whichever is nearest its end.
        private func put(_ s: Shot) {
            var best = 0, left = Double.infinity
            for i in 0..<Self.slots {
                guard shots[i].p != nil else { shots[i] = s; return }
                let l = Double(shots[i].n) - shots[i].at
                if l < left { left = l; best = i }
            }
            shots[best] = s
        }

        func render(_ quiet: UnsafeMutablePointer<ObjCBool>, _ frames: Int, _ list: UnsafeMutablePointer<AudioBufferList>) -> OSStatus {
            collect()
            let out = UnsafeMutableAudioBufferListPointer(list)
            guard out.count > 1, let l = out[0].mData?.assumingMemoryBound(to: Float.self), let r = out[1].mData?.assumingMemoryBound(to: Float.self) else { return noErr }
            if !live || (now.pointee.level < 1e-4 && now.pointee.goal.level <= 0) {
                memset(l, 0, frames * 4); memset(r, 0, frames * 4)
                quiet.pointee = true
                return noErr
            }
            var i = 0
            while i < frames { let m = min(Self.block, frames - i); step(m, l + i, r + i); i += m }
            return noErr
        }

        /// The engine and the tyres, worked out. Outside, the pipe is behind and the bonnet in front; inside, the wall and the floor hold back all but the bottom.
        private var level = (Centre(), Centre())
        private var startGain: Float = 0.32, tyreGain: Float = 1
        /// Measured against the recorded car at every speed and foot, so that it is as loud as that was.
        private static func asBefore(_ pull: Float, _ rpm: Float) -> Float {
            func line(_ a: Float, _ b: Float, _ u: Float, _ v: Float) -> Float { u + (v - u) * simd_clamp((pull - a) / (b - a), 0, 1) }
            let foot = pull < 0.105 ? line(0, 0.105, -0.2, -1.7) : pull < 0.315 ? line(0.105, 0.315, -1.7, -3.2) : pull < 0.63 ? line(0.315, 0.63, -3.2, -1.6) : line(0.63, 1, -1.6, 1.6)
            return pow(10, (foot - 3.0 * simd_smoothstep(2300, 3000, rpm)) / 20)
        }
        private func engineLive(_ m: Int, _ all: Float) {
            let g = now.pointee.goal
            motor.aim = .init(rpm: g.rpm, pull: g.pull, fire: g.fire, start: g.start, harm: g.harm)
            let gone = min(1, g.speed / 6)                                      // on the move no louder than the car always was
            tyreGain += ((1 - 0.24 * gone) - tyreGain) * 0.02
            if all < 1e-4, g.gain[0] == 0 { asleep = true; startGain = 0.32 } else {
                if asleep { motor.jump(); asleep = false }
                motor.run(pipe, bonnet, m)
                let turn = g.rpm / 60 * 21 / 44100, axle = g.speed * 21.4 / 44100, loud = 0.0024 * g.mesh * min(1, g.speed / 6) * (0.4 + 0.6 * g.pull)
                // As an ear does it, not a meter: standing still it is nearer than the numbers say, flat out it is further.
                let hush = 3.3 - 2.45 * max(motorPull, 0.0) - 1.4 * min(1, max(0, g.rpm - 900) / 2600) * (1 - motorPull)
                nearness += (hush * (1 - 0.24 * gone) * Self.asBefore(motorPull, g.rpm) * (1 - 0.32 * g.harm) - nearness) * 0.004
                startGain += ((motor.gettingGoing ? 0.32 : 1) - startGain) * 0.004
                let nearness = nearness * startGain
                for k in 0..<m {
                    // An exhaust only ever pushes: what is constant in it is no sound, takes room from the rest and pops when it stops.
                    let p = level.0.run(pipe[k] * all * nearness), b = level.1.run(bonnet[k] * all * nearness)
                    own[k] = 0.92 * p + 0.75 * b
                    whine.0 += turn; if whine.0 > 1 { whine.0 -= 1 }; whine.1 += axle; if whine.1 > 1 { whine.1 -= 1 }
                    whine.2 += (loud - whine.2) * 0.001
                    let thrum = floor.run(p + 0.7 * b)
                    seat[k] = 1.15 * wallB.run(b + 0.9 * p) + 0.08 * thrum + 0.05 * hum.run(p) + 0.12 * b + whine.2 * (sin(whine.0 * 2 * .pi) + 0.7 * sin(whine.1 * 2 * .pi))
                }
            }
            road.aim = .init(speed: g.speed, wet: g.wet, slip: g.slip, rough: g.rough)
            road.run(tyre, m)
            for k in 0..<m { outdoors[k] += tyre[k] * 0.55 * tyreGain; close[k] += tyre[k] * 0.020 * tyreGain }
        }

        private func step(_ m: Int, _ l: UnsafeMutablePointer<Float>, _ r: UnsafeMutablePointer<Float>) {
            let sr = Float(Reel.rate), per = 1 / Float(m), s = now, dt = Float(m) / sr
            @inline(__always) func ease(_ x: inout Float, _ goal: Float, _ tau: Float) -> (Float, Float) { let a = x; x += (goal - x) * (1 - exp(-dt / tau)); return (a, (x - a) * per) }
            for k in 0..<m { outdoors[k] = 0; close[k] = 0; seat[k] = 0; own[k] = 0 }

            // One crank. Two gentle lags, so sixty steps a second from the game become a glide.
            _ = ease(&s.pointee.lag, s.pointee.goal.rpm, 0.016)
            let (rpm, turn) = ease(&s.pointee.rpm, s.pointee.lag, 0.016)
            _ = ease(&s.pointee.pull, s.pointee.goal.pull, 0.045)
            var c = s.pointee.crank
            for k in 0..<m { c += Double(rpm + turn * Float(k)) / 120 / Reel.rate; angle[k] = c }
            s.pointee.crank = c > 5_000_000 ? 0 : c

            _ = ease(&s.pointee.gain[0], s.pointee.goal.gain[0], 0.03)
            let revs = s.pointee.rpm, on = s.pointee.pull, all = s.pointee.gain[0]
            if s.pointee.goal.live { engineLive(m, all) } else {
            var i = 0
            while i < 3, revs > Self.speeds[i + 1] { i += 1 }
            let x = simd_clamp(log(revs / Self.speeds[i]) / log(Self.speeds[i + 1] / Self.speeds[i]), 0, 1)
            // Two loops agree about some of the pulses and none of the noise, so an even split would sag in the middle and an equal-power one swell.
            func pair(_ x: Float, _ alike: Float) -> (Float, Float) { let a = 1 - x, b = x, n = 1 / (a * a + b * b + 2 * alike * a * b).squareRoot(); return (a * n, b * n) }
            let (low, high) = pair(x, 0.08), (off, pull) = pair(on, 0.3)
            for j in 0..<10 {
                let e = engine[j], bySpeed = j / 2 == i ? low : j / 2 == i + 1 ? high : 0
                let want = all * bySpeed * (j & 1 == 1 ? pull : off) * e.gain
                var g = share[j]
                let d = (want - g) * per
                share[j] = want
                guard let p = e.p, g > 1e-5 || want > 1e-5 else { continue }
                let f = e.n / e.turns, whole = e.turns
                for k in 0..<m {
                    let a = angle[k], y = (a - (a / whole).rounded(.down) * whole) * f
                    outdoors[k] += Reel.read(p, min(y, e.n - 0.001)) * g
                    g += d
                }
            }

            }

            // The road, the weather and the dashboard.
            for t in 1..<11 {
                let e = track[t]
                let want = s.pointee.goal.gain[t] * e.gain
                var g = s.pointee.gain[t]
                s.pointee.gain[t] += (want - g) * (1 - exp(-dt / (t == 7 ? 0.012 : 0.05)))
                let d = (s.pointee.gain[t] - g) * per
                s.pointee.rate[t] += (s.pointee.goal.rate[t] - s.pointee.rate[t]) * (1 - exp(-dt / 0.06))
                guard let p = e.p, g > 1e-5 || want > 1e-5 else { continue }
                let lid = Track.lid[t], pace = Double(s.pointee.rate[t])
                var y = head[t]
                for k in 0..<m {
                    let v = Reel.read(p, y) * g
                    outdoors[k] += v * lid; close[k] += v * (1 - lid)
                    g += d; y += pace
                    if y >= e.n { y -= e.n }
                }
                head[t] = y
            }

            // Unburnt fuel.
            if s.pointee.goal.burble > 0.02 {
                s.pointee.wait -= dt * (0.6 + 9 * s.pointee.goal.burble)
                if s.pointee.wait <= 0 {
                    let a = dice(), b = dice(), e = pops[Int(dice() * 3.99)]
                    s.pointee.wait = -log(max(0.02, a)) * 1.3 + 0.12
                    if e.p != nil { put(Shot(p: e.p, n: Int(e.n), at: 0, step: Double(0.8 + 0.45 * dice()), gain: e.gain * (0.12 + 0.88 * b * b) * s.pointee.goal.burble * all, lid: 1)) }
                }
            }
            for q in 0..<Self.slots {
                guard let p = shots[q].p else { continue }
                let e = shots[q]
                var y = e.at
                let end = Double(e.n)
                for k in 0..<m where y < end {
                    let v = Reel.read(p, y) * e.gain
                    outdoors[k] += v * e.lid; close[k] += v * (1 - e.lid)
                    y += e.step
                }
                shots[q].at = y
                if y >= end { shots[q].p = nil }
            }

            // Where we hear it from.
            let (inA, inD) = ease(&s.pointee.inside, s.pointee.goal.inside, 0.09), (lv, lvD) = ease(&s.pointee.level, s.pointee.goal.level, 0.08)
            let (lA, lD) = ease(&s.pointee.left, s.pointee.goal.left, 0.05), (rA, rD) = ease(&s.pointee.right, s.pointee.goal.right, 0.05)
            _ = ease(&s.pointee.air, 1 - exp(-2 * .pi * s.pointee.goal.air / sr), 0.05)
            let air = s.pointee.air
            var z = s.pointee.z, deaf = s.pointee.deaf, w = s.pointee.echo
            for k in 0..<m {
                let f = Float(k), o = outdoors[k], c = close[k], inside = inA + inD * f, lv = lv + lvD * f
                deaf += (o + own[k] + c - deaf) * air
                var y = shut.run(o, &z.0, &z.1) + 0.05 * o + seat[k]
                y = boom.run(y, &z.2, &z.3)
                y = doors.run(y, &z.4, &z.5) * 0.82 + c
                // Two short echoes off the glass, different for each ear, are what makes it a room.
                echo[w] = y
                let a = echo[(w - 233) & (Self.line - 1)], b = echo[(w - 347) & (Self.line - 1)]
                w = (w + 1) & (Self.line - 1)
                let out = (1 - inside) * deaf
                l[k] = lean(lv * (inside * (y + 0.32 * a - 0.10 * b) + out * (lA + lD * f)), 0.38)
                r[k] = lean(lv * (inside * (y + 0.32 * b - 0.10 * a) + out * (rA + rD * f)), 0.38)
            }
            s.pointee.z = z; s.pointee.deaf = deaf; s.pointee.echo = w
        }
        private func dice() -> Float {
            var x = now.pointee.seed
            x ^= x << 13; x ^= x >> 17; x ^= x << 5
            now.pointee.seed = x
            return Float(x >> 8) / 16_777_216
        }
    }
}

/// Up to four other cars, heard where they are: nearer is louder, a passing one drops in pitch, and the far ear hears it later and duller.
final class PassingCars {
    enum Kind { case car, bus }
    struct Car {
        var id: Int, position: SIMD3<Float>, speed: Float, kind: Kind = .car       // metres, Z up; metres a second
    }
    /// Everything together, 0...1.
    var level: Float = 1

    init(stage: SoundStage, folder: URL? = nil) {
        let core = core, book = stage.catalogue
        DispatchQueue.global(qos: .userInitiated).async {
            func reel(_ n: String) -> Reel? { book[n].flatMap { s in Reel(name: s.files[0], loop: true, gain: pow(10, s.gain / 20), folder: folder) } }
            core.fill([reel("traffic_pass"), reel("car_idle_off"), reel("traffic_bus")])
        }
        stage.adopt { engine, out in
            let node = AVAudioSourceNode(format: Reel.stereo) { quiet, _, frames, list in core.render(quiet, Int(frames), list) }
            engine.attach(node)
            engine.connect(node, to: out, format: Reel.stereo)
        }
    }

    /// As CarVoice.rest.
    func rest() { for i in 0..<4 { core.change(i) { $0.moving = 0; $0.standing = 0 } } }

    /// Call every frame with every car near enough to matter, in any order. ear and yaw as for SoundStage.listener.
    /// inside: the listener sits in a car. wet: 0 dry road, 1 soaked.
    func update(dt: Float, ear: SIMD3<Float>, yaw: Float, cars: [Car], inside: Bool = false, wet: Float = 1) {
        let dt = max(dt, 1e-3)
        func loud(_ c: Car) -> Float { (0.25 + min(1, abs(c.speed) / 12) + (c.kind == .bus ? 0.4 : 0)) / max(3, simd_distance(c.position, ear)) }
        let wanted = cars.filter { simd_distance($0.position, ear) < Self.reach }.sorted { loud($0) > loud($1) }
        // A place is kept until somebody else is clearly louder, and only given away in silence.
        for i in 0..<4 where places[i].id != nil {
            guard let c = wanted.first(where: { $0.id == places[i].id }) else { places[i].leaving = true; continue }
            let rank = wanted.firstIndex { $0.id == c.id }!
            places[i].leaving = rank > 3 && loud(c) < 0.7 * loud(wanted[3])
        }
        for c in wanted.prefix(4) where !places.contains(where: { $0.id == c.id }) {
            guard let i = places.firstIndex(where: { $0.id == nil }) else { break }
            places[i] = Place(id: c.id, bus: c.kind == .bus, far: simd_distance(c.position, ear))
        }
        for i in 0..<4 {
            guard let id = places[i].id else { continue }
            places[i].fade = simd_clamp(places[i].fade + (places[i].leaving ? -dt : dt) / 0.35, 0, 1)
            if places[i].leaving, places[i].fade == 0 { places[i] = Place(); core.set(i, Core.Aim()); continue }
            guard let c = wanted.first(where: { $0.id == id }) else { core.change(i) { $0.moving = 0; $0.standing = 0 }; continue }
            let to = c.position - ear, far = simd_length(to), v = abs(c.speed)
            // How fast it comes nearer, whoever is moving. A jump in place is not a movement.
            let away = (far - places[i].far) / dt
            places[i].far = far
            if abs(away) < 90 { places[i].closing += (away - places[i].closing) * (1 - exp(-dt / 0.07)) }
            let bend = simd_clamp(343 / (343 + places[i].closing), 0.8, 1.25)
            let side = far > 0.3 ? sin(atan2(to.x, to.y) - yaw) : 0, behind = far > 0.3 && cos(atan2(to.x, to.y) - yaw) < 0
            let near: Float = c.kind == .bus ? 4 : 3
            let fall = near / max(near, far) * (1 - simd_smoothstep(Self.reach * 0.6, Self.reach, far)) * places[i].fade * level * (inside ? 0.5 : 1)      // a shut door is worth six decibels
            let own = Float((UInt32(truncatingIfNeeded: id) &* 2654435761) >> 16) / 65536          // no two engines are quite alike
            var a = Core.Aim()
            a.bus = places[i].bus
            a.moving = fall * simd_smoothstep(0.4, 13, v) * (0.6 + 0.4 * wet)
            a.standing = fall * (c.kind == .bus ? 0.8 : 0.55 * (1 - 0.7 * simd_smoothstep(2, 10, v)))
            a.pace = bend * (0.80 + 0.018 * min(v, 25)) * (0.94 + 0.12 * own)
            a.idle = bend * (0.92 + 0.16 * own) * (1 + (c.kind == .bus ? 0.06 : 0.09) * min(v, 12))
            a.side = side
            a.air = (inside ? 900 : 14000 / (1 + max(0, far - 5) / 16)) * (behind ? 0.65 : 1)
            core.set(i, a)
        }
    }

    private static let reach: Float = 95
    private struct Place { var id: Int?, bus = false, far: Float = 0, closing: Float = 0, fade: Float = 0, leaving = false }
    private var places = [Place](repeating: Place(), count: 4)
    private let core = Core()
    deinit { for i in 0..<4 { core.set(i, Core.Aim()) } }

    fileprivate final class Core: @unchecked Sendable {
        struct Aim { var moving: Float = 0, standing: Float = 0, pace: Float = 1, idle: Float = 1, side: Float = 0, air: Float = 8000, bus = false }
        private struct Slot { var aim = Aim(), a: Float = 0, b: Float = 0, pace: Float = 1, idle: Float = 1, side: Float = 0, air: Float = 0.5, one: Float = 0, two: Float = 0, shade: Float = 0, x = 0.0, y = 0.0, w = 0 }
        private static let line = 64
        private let lock: UnsafeMutablePointer<os_unfair_lock>
        private let aims = UnsafeMutablePointer<Aim>.allocate(capacity: 4), slots = UnsafeMutablePointer<Slot>.allocate(capacity: 4), lines = UnsafeMutablePointer<Float>.allocate(capacity: 4 * line)
        private var reels: [Reel?] = [], live = false
        private var road: UnsafePointer<Int16>?, roadN = 0.0, roadG: Float = 0, still: (UnsafePointer<Int16>?, UnsafePointer<Int16>?), stillN = (0.0, 0.0), stillG: (Float, Float) = (0, 0)

        init() {
            lock = .allocate(capacity: 1); lock.initialize(to: os_unfair_lock())
            aims.initialize(repeating: Aim(), count: 4); slots.initialize(repeating: Slot(), count: 4); lines.initialize(repeating: 0, count: 4 * Self.line)
            for i in 0..<4 { slots[i].x = Double(i) * 61_000; slots[i].y = Double(i) * 37_000 }
        }
        deinit { lock.deallocate(); aims.deallocate(); slots.deallocate(); lines.deallocate() }
        func set(_ i: Int, _ a: Aim) { os_unfair_lock_lock(lock); aims[i] = a; os_unfair_lock_unlock(lock) }
        func change(_ i: Int, _ body: (inout Aim) -> Void) { os_unfair_lock_lock(lock); body(&aims[i]); os_unfair_lock_unlock(lock) }
        func fill(_ r: [Reel?]) {
            guard let a = r[0], let b = r[1], let c = r[2] else { return }
            os_unfair_lock_lock(lock)
            reels = r
            road = UnsafePointer(a.p); roadN = Double(a.n); roadG = a.gain
            still = (UnsafePointer(b.p), UnsafePointer(c.p)); stillN = (Double(b.n), Double(c.n)); stillG = (b.gain, c.gain)
            live = true
            os_unfair_lock_unlock(lock)
        }

        func render(_ quiet: UnsafeMutablePointer<ObjCBool>, _ frames: Int, _ list: UnsafeMutablePointer<AudioBufferList>) -> OSStatus {
            let out = UnsafeMutableAudioBufferListPointer(list)
            guard out.count > 1, let l = out[0].mData?.assumingMemoryBound(to: Float.self), let r = out[1].mData?.assumingMemoryBound(to: Float.self) else { return noErr }
            memset(l, 0, frames * 4); memset(r, 0, frames * 4)
            if os_unfair_lock_trylock(lock) { if live { for i in 0..<4 { slots[i].aim = aims[i] } }; os_unfair_lock_unlock(lock) }
            var any = false
            if let road, let car = still.0, let bus = still.1 {
                for i in 0..<4 where slots[i].aim.moving + slots[i].aim.standing > 1e-5 || slots[i].a + slots[i].b > 1e-5 {
                    any = true
                    let b = slots[i].aim.bus
                    var k = 0
                    while k < frames { let m = min(32, frames - k); voice(i, m, road, b ? bus : car, b ? stillN.1 : stillN.0, b ? stillG.1 : stillG.0, l + k, r + k); k += m }
                }
            }
            if !any { quiet.pointee = true } else { for k in 0..<frames { l[k] = lean(l[k], 0.25); r[k] = lean(r[k], 0.25) } }
            return noErr
        }

        private func voice(_ i: Int, _ m: Int, _ road: UnsafePointer<Int16>, _ motor: UnsafePointer<Int16>, _ motorN: Double, _ motorG: Float, _ l: UnsafeMutablePointer<Float>, _ r: UnsafeMutablePointer<Float>) {
            var s = slots[i]
            let line = lines + i * Self.line, mask = Self.line - 1, sr = Float(Reel.rate), dt = Float(m) / sr, per = 1 / Float(m)
            @inline(__always) func ease(_ x: inout Float, _ goal: Float, _ tau: Float) -> (Float, Float) { let a = x; x += (goal - x) * (1 - exp(-dt / tau)); return (a, (x - a) * per) }
            if s.a + s.b < 1e-5 { s.pace = s.aim.pace; s.idle = s.aim.idle; s.side = s.aim.side }     // starting from nothing: no swoop
            var (a, aD) = ease(&s.a, s.aim.moving * roadG, 0.04), (b, bD) = ease(&s.b, s.aim.standing * motorG, 0.04)
            let (p, pD) = ease(&s.pace, s.aim.pace, 0.04), (q, qD) = ease(&s.idle, s.aim.idle, 0.04), (side, sD) = ease(&s.side, s.aim.side, 0.04)
            _ = ease(&s.air, 1 - exp(-2 * .pi * s.aim.air / sr), 0.05)
            for k in 0..<m {
                let f = Float(k)
                let dry = Reel.read(road, s.x) * a + Reel.read(motor, s.y) * b
                a += aD; b += bD
                s.x += Double(p + pD * f); if s.x >= roadN { s.x -= roadN }
                s.y += Double(q + qD * f); if s.y >= motorN { s.y -= motorN }
                s.one += (dry - s.one) * s.air; s.two += (s.one - s.two) * min(1, s.air * 1.6)      // air, and heads turned away
                line[s.w] = s.two
                let e = side + sD * f, late = abs(e) * 26                                            // 0.6 ms round the head
                let j = Int(late), h = late - Float(j)
                let old = line[(s.w - j) & mask] * (1 - h) + line[(s.w - j - 1) & mask] * h
                s.w = (s.w + 1) & mask
                s.shade += (old - s.shade) * (1 - 0.62 * abs(e))                                     // and round it, duller
                let x = e * 0.6, gl = cos((x + 1) * .pi / 4) * 1.2, gr = sin((x + 1) * .pi / 4) * 1.2
                l[k] += (e > 0 ? s.shade : s.two) * gl
                r[k] += (e > 0 ? s.two : s.shade) * gr
            }
            slots[i] = s
        }
    }
}

/// One short file, kept as 16-bit samples: half the memory, and the reading is no slower.
private final class Reel {
    static let rate = 44100.0, stereo = AVAudioFormat(standardFormatWithSampleRate: rate, channels: 2)!
    let p: UnsafeMutablePointer<Int16>, n: Int, gain: Float
    private let base: UnsafeMutablePointer<Int16>

    init?(name: String, loop: Bool, gain: Float, folder: URL?) {
        var url: URL?
        if let folder {
            url = [folder.appendingPathComponent(name), folder.appendingPathComponent("audio/" + name)].first { FileManager.default.fileExists(atPath: $0.path) }
        } else {
            url = Bundle.main.url(forResource: name, withExtension: nil, subdirectory: "audio") ?? Bundle.main.url(forResource: name, withExtension: nil)
        }
        guard let url, let f = try? AVAudioFile(forReading: url), f.length > 4, f.processingFormat.sampleRate == Self.rate,
              let b = AVAudioPCMBuffer(pcmFormat: f.processingFormat, frameCapacity: AVAudioFrameCount(f.length)), (try? f.read(into: b)) != nil, let x = b.floatChannelData?[0] else { return nil }
        n = Int(b.frameLength)
        self.gain = gain
        base = .allocate(capacity: n + 8)
        base.initialize(repeating: 0, count: n + 8)
        p = base + 4
        for i in 0..<n { p[i] = Int16(max(-1, min(1, x[i])) * 32767) }
        if loop { for i in 1...4 { p[-i] = p[n - i]; p[n + i - 1] = p[i - 1] } }     // reading past either end finds the other
    }
    deinit { base.deallocate() }

    /// Between the samples, by a curve through four of them.
    @inline(__always) static func read(_ p: UnsafePointer<Int16>, _ x: Double) -> Float {
        let i = Int(x), t = Float(x - Double(i))
        let a = Float(p[i - 1]), b = Float(p[i]), c = Float(p[i + 1]), d = Float(p[i + 2])
        let u = 0.5 * (c - a), v = a - 2.5 * b + 2 * c - 0.5 * d, w = 0.5 * (d - a) + 1.5 * (b - c)
        return (((w * t + v) * t + u) * t + b) * (1 / 32767)
    }
}

/// Nothing may take the whole ceiling, however much breaks at once. Up to `knee` it is untouched; above, it leans, and never passes 1.6 times that.
@inline(__always) private func lean(_ x: Float, _ knee: Float) -> Float {
    let a = abs(x)
    return a <= knee ? x : (knee + 0.6 * knee * tanh((a - knee) / (0.6 * knee))) * (x < 0 ? -1 : 1)
}

private struct Biquad {
    let b0, b1, b2, a1, a2: Float
    private init(_ b: (Float, Float, Float), _ a: (Float, Float, Float)) { b0 = b.0 / a.0; b1 = b.1 / a.0; b2 = b.2 / a.0; a1 = a.1 / a.0; a2 = a.2 / a.0 }
    static func low(_ f: Float, _ q: Float) -> Biquad {
        let w = 2 * .pi * f / Float(Reel.rate), c = cos(w), k = sin(w) / (2 * q)
        return Biquad(((1 - c) / 2, 1 - c, (1 - c) / 2), (1 + k, -2 * c, 1 - k))
    }
    static func peak(_ f: Float, _ q: Float, _ db: Float) -> Biquad {
        let w = 2 * .pi * f / Float(Reel.rate), c = cos(w), k = sin(w) / (2 * q), g = pow(10, db / 40)
        return Biquad((1 + k * g, -2 * c, 1 - k * g), (1 + k / g, -2 * c, 1 - k / g))
    }
    @inline(__always) func run(_ x: Float, _ z1: inout Float, _ z2: inout Float) -> Float {
        let y = b0 * x + z1
        z1 = b1 * x - a1 * y + z2
        z2 = b2 * x - a2 * y
        return y
    }
}
