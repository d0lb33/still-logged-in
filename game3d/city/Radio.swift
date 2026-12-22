import AVFoundation
import CoreAudio
import QuartzCore
import simd

// The car radio, and the score in layers. Both play through SoundStage's own engine (see SoundStage.adopt), as CarVoice does,
// and both read long files a little ahead of the audio thread, on a queue of their own. The files come from tools/audio.

/// The car radio and the layered score, built once for each sound engine however often the city is visited.
enum Sets {
    private static var made: (of: SoundStage, radio: Radio, stems: Stems)?
    static func of(_ s: SoundStage) -> (radio: Radio, stems: Stems) {
        if let m = made, m.of === s { return (m.radio, m.stems) }
        let m = (of: s, radio: Radio(stage: s), stems: Stems(stage: s)); made = m
        return (m.radio, m.stems)
    }
}

/// Make one, keep it, and call update every frame. The programme goes on whether or not anybody is listening.
final class Radio {
    struct Line: Decodable, Equatable { let at, to: Double, who, text: String }
    struct Record: Decodable, Equatable { let at, to: Double, title: String }
    struct Station: Decodable { let id, name, dial, file: String, seconds: Double, lines: [Line], music: [Record] }

    private(set) var stations: [Station] = []
    /// Which station the needle is on.
    private(set) var tuned = 0
    var station: Station? { stations.indices.contains(tuned) ? stations[tuned] : nil }
    var on = false { didSet { if on != oldValue { turned() } } }
    /// The knob, 0...1.
    var volume: Float = 0.8
    /// Somebody is talking: 0...1. At 1 it is 9 dB down, as if Jules had a hand on the knob.
    var talk: Float = 0
    /// Told on the main thread whenever a new sentence begins or the last one is over.
    var onLine: ((Line?) -> Void)?
    private(set) var line: Line?
    /// What is spinning, while nobody is talking over it.
    var record: Record? { let t = position; return station?.music.last { $0.at <= t && t < $0.to } }

    /// folder: where the audio is, for tests. In the app it is found in the bundle.
    init(stage: SoundStage, folder: URL? = nil) {
        self.folder = folder
        struct Dial: Decodable { let stations: [Station] }
        if let u = Strip.url("radio/radio.json", folder), let d = try? Data(contentsOf: u), let dial = try? JSONDecoder().decode(Dial.self, from: d) { stations = dial.stations }
        let set = set
        stage.adopt { engine, out in
            let format = AVAudioFormat(standardFormatWithSampleRate: Strip.rate, channels: 2)!
            let node = AVAudioSourceNode(format: format) { quiet, _, frames, list in set.render(quiet, Int(frames), list) }
            engine.attach(node)
            engine.connect(node, to: out, format: format)
        }
    }
    deinit { set.strip.rest() }

    func toggle() { on.toggle() }
    /// The next station up the dial, through whatever is between them.
    func next() {
        guard !stations.isEmpty else { return }
        tuned = (tuned + 1) % stations.count
        turned()
    }
    /// Where the programme has got to, in seconds.
    var position: Double {
        guard let s = station, s.seconds > 0 else { return 0 }
        return (CACurrentMediaTime() - began).truncatingRemainder(dividingBy: s.seconds)
    }
    /// Puts the programme somewhere, for a scene that needs a particular moment of it.
    func begin(at seconds: Double) { began = CACurrentMediaTime() - seconds; if on { turned() } }

    /// Call every frame.
    /// near: 0...1, how well the listener hears the dashboard. 1 in the seat, about 0.25 beside an open door, 0 further off.
    /// lid: 0...1, how much bodywork is between them. at: where the car is. covered: a bridge or a roof over it.
    func update(dt: Float, near: Float, lid: Float = 0, at: SIMD2<Float>, covered: Bool) {
        let mast = simd_distance(at, Self.mast), swamped = 1 - simd_smoothstep(14, 85, mast)
        let bridge: Float = at.x > -226 && at.x < -198 && at.y > -60 && at.y < 176 ? 0.75 : 0
        let hill: Float = at.y > 330 ? -0.2 : 0             // high ground, clear air
        let want = simd_clamp(max(swamped * 0.85, covered ? 0.55 : 0, bridge) + hill, 0, 1)
        poor += (want - poor) * min(1, dt / (want > poor ? 0.25 : 0.7))
        let heard = on && near > 0.01
        set.send { g in
            g.on = heard; g.volume = volume * near; g.lid = lid; g.poor = poor; g.talk = simd_clamp(talk, 0, 1)
        }
        checked -= dt
        if heard != reading { reading = heard; if heard { fetch(0.25) } else { set.strip.rest() } }
        guard on, let s = station else { return tell(nil) }
        // A phone call or a long pause leaves the reader behind the clock. It catches up through a burst of static.
        if heard, checked <= 0 {
            checked = 1
            if let p = set.strip.place {
                let off = abs(p - position)
                if min(off, s.seconds - off) > 1.5 { fetch(0.3) }
            }
        }
        let t = position
        tell(near > 0.2 && poor < 0.7 ? s.lines.first { $0.at <= t && t < $0.to } : nil)
    }

    private static let mast = SIMD2<Float>(13.4, 103.8)
    private let set = Set(), folder: URL?
    private var began = CACurrentMediaTime(), poor: Float = 0, reading = false, checked: Float = 0

    private func turned() {
        line = nil; onLine?(nil)
        if on, reading { fetch(0.55) }
    }
    private func fetch(_ burst: Float) {
        guard let s = station else { return }
        checked = 1.5
        set.send { $0.burst = burst; $0.bursts &+= 1 }
        set.strip.read(["radio/" + s.file], from: position, start: 0, frames: Int64(s.seconds * Strip.rate), folder: folder)
    }
    private func tell(_ l: Line?) { if l != line { line = l; onLine?(l) } }

    fileprivate struct Goal { var on = false, volume: Float = 0, lid: Float = 0, poor: Float = 0, talk: Float = 0, burst: Float = 0, bursts = 0 }

    /// The set itself: a cheap four inch speaker in a tin dashboard, and an aerial that has been bent back straight.
    fileprivate final class Set: @unchecked Sendable {
        let strip = Strip(channels: 1)
        private let lock = UnsafeMutablePointer<os_unfair_lock>.allocate(capacity: 1)
        private var goal = Goal()
        private struct Now {
            var goal = Goal(), power: Float = 0, clear: Float = 1, aim: Float = 1, wait: Float = 0, burst: Float = 0, bursts = 0, whistle: Float = 0, tune: Float = 0, seed: UInt32 = 991
            var a = (Float(0), Float(0)), b = (Float(0), Float(0)), c = (Float(0), Float(0)), d = (Float(0), Float(0)), n: Float = 0, lid: Float = 0, dull: Float = 0, at = 0
        }
        private let now = UnsafeMutablePointer<Now>.allocate(capacity: 1), room = UnsafeMutablePointer<Float>.allocate(capacity: 1024), tape = UnsafeMutablePointer<Float>.allocate(capacity: 256)
        private let high = Pass.high(210, 0.8), body = Pass.peak(620, 0.8, 4), rasp = Pass.peak(2300, 1.4, 5), low = Pass.low(4300, 0.75)

        init() { lock.initialize(to: os_unfair_lock()); now.initialize(to: Now()); room.initialize(repeating: 0, count: 1024); tape.initialize(repeating: 0, count: 256) }
        deinit { lock.deallocate(); now.deallocate(); room.deallocate(); tape.deallocate() }
        func send(_ change: (inout Goal) -> Void) { os_unfair_lock_lock(lock); change(&goal); os_unfair_lock_unlock(lock) }

        func render(_ quiet: UnsafeMutablePointer<ObjCBool>, _ frames: Int, _ list: UnsafeMutablePointer<AudioBufferList>) -> OSStatus {
            if os_unfair_lock_trylock(lock) { now.pointee.goal = goal; os_unfair_lock_unlock(lock) }
            let out = UnsafeMutableAudioBufferListPointer(list)
            guard out.count > 1, let l = out[0].mData?.assumingMemoryBound(to: Float.self), let r = out[1].mData?.assumingMemoryBound(to: Float.self) else { return noErr }
            if !now.pointee.goal.on, now.pointee.power < 1e-4 {
                memset(l, 0, frames * 4); memset(r, 0, frames * 4); quiet.pointee = true
                return noErr
            }
            var i = 0
            while i < frames { let m = min(256, frames - i); step(m, l + i, r + i); i += m }
            return noErr
        }

        private func step(_ m: Int, _ l: UnsafeMutablePointer<Float>, _ r: UnsafeMutablePointer<Float>) {
            var s = now.pointee
            defer { now.pointee = s }
            let dt = Float(m) / Float(Strip.rate), got = strip.take(m, tape)
            @inline(__always) func dice() -> Float { s.seed = s.seed &* 1_664_525 &+ 1_013_904_223; return Float(s.seed >> 8) / 8_388_608 - 1 }
            if s.bursts != s.goal.bursts { s.bursts = s.goal.bursts; s.burst = s.goal.burst; s.tune = 1 }
            s.burst = max(0, s.burst - dt)
            s.tune *= exp(-dt / 0.16)
            // Reception comes and goes many times a second when it is poor.
            s.wait -= dt
            if s.wait < 0 { s.wait = 0.03 + 0.16 * abs(dice()); let k = s.goal.poor; s.aim = 1 - k * (0.35 + 0.65 * abs(dice())) }
            let lost = s.burst > 0 || got == 0, aim = lost ? 0.03 : s.aim
            let from = s.clear, over = 1 / Float(m)
            s.clear += (aim - s.clear) * (1 - exp(-dt / (lost ? 0.02 : 0.035)))
            let was = s.power, want: Float = s.goal.on ? s.goal.volume * pow(10, -9 / 20 * s.goal.talk) : 0
            s.power += (want - s.power) * (1 - exp(-dt / (s.goal.on ? 0.09 : 0.03)))
            s.lid += (s.goal.lid - s.lid) * (1 - exp(-dt / 0.15))
            let shut = 1 - exp(-2 * .pi * (9000 - 8300 * s.lid) / Float(Strip.rate)), beat = s.goal.poor * s.goal.poor * 0.05 + s.tune * 0.12
            let turn = 2 * Float.pi * (900 + 2600 * s.tune + 500 * s.aim) / Float(Strip.rate)
            for i in 0..<m {
                let k = Float(i) * over, clear = from + (s.clear - from) * k, noise = dice()
                s.n += (noise - s.n) * 0.45
                s.whistle += turn; if s.whistle > 2 * .pi { s.whistle -= 2 * .pi }
                var x = tape[i] * clear + s.n * (0.012 + 0.30 * (1 - clear)) + sin(s.whistle) * beat * (1 - clear)
                if s.goal.poor > 0.1, noise > 0.9995 { x += 0.7 * s.goal.poor }
                x = high.run(x, &s.a); x = body.run(x, &s.b); x = rasp.run(x, &s.c)
                x = x * 1.5 / (1 + abs(x) * 0.9)                                    // paper, at the end of its travel
                x = low.run(x, &s.d) * (was + (s.power - was) * k) * Self.level
                s.dull += (x - s.dull) * shut
                x = s.dull * (1 + 0.8 * s.lid)
                // The same few early echoes the voices have: glass, glass, roof, seat backs. A little apart left and right.
                room[s.at & 1023] = x
                func back(_ d: Int) -> Float { room[(s.at &- d) & 1023] }
                l[i] = x + 0.22 * back(93) - 0.15 * back(163) + 0.12 * back(260) - 0.08 * back(410) + 0.05 * back(640)
                r[i] = x + 0.20 * back(105) - 0.16 * back(149) + 0.12 * back(281) - 0.07 * back(437) + 0.05 * back(672)
                s.at &+= 1
            }
        }
        private static let level: Float = 0.42
    }
}

/// The score, or anything else, in stems that keep exact time with one another: calm, pressed and broken are three gains, not three players.
final class Stems {
    /// Somebody is talking: 0...1, 5 dB at the most. The score is written under the voices, so this is only a courtesy.
    var talk: Float = 0 { didSet { let t = talk; core.send { $0.talk = simd_clamp(t, 0, 1) } } }

    init(stage: SoundStage, folder: URL? = nil) {
        book = stage.catalogue; self.folder = folder
        let core = core
        stage.adopt { engine, out in
            let format = AVAudioFormat(standardFormatWithSampleRate: Strip.rate, channels: 2)!
            let node = AVAudioSourceNode(format: format) { quiet, _, frames, list in core.render(quiet, Int(frames), list) }
            engine.attach(node)
            engine.connect(node, to: out, format: format)
        }
    }
    deinit { core.strip.rest() }

    /// Up to four loops of the same length, from their beginning. They are silent until mix says otherwise.
    func play(_ names: [String]) {
        let set = names.prefix(4).compactMap { book[$0] }
        guard let first = set.first, set.count == names.count, let frames = first.frames, set.allSatisfy({ $0.frames == frames }) else { return print("SOUND? stems", names) }
        self.names = names
        core.send { g in g.on = true; g.want = .zero; g.fade = 0.05; for i in 0..<4 { g.trim[i] = i < set.count ? pow(10, set[i].gain / 20) : 0 } }
        core.strip.read(set.map { $0.files[0] }, from: 0, start: first.start ?? 0, frames: frames, folder: folder)
    }
    /// How much of each, 0...1, and how long to take over it. Names left out go to nothing.
    func mix(_ levels: [String: Float], over seconds: Float = 6) {
        let v = names.map { levels[$0] ?? 0 }
        core.send { g in for i in 0..<v.count { g.want[i] = v[i] }; g.fade = max(0.05, seconds) }
    }
    func stop(_ fade: Float = 4) { core.send { $0.want = .zero; $0.fade = max(0.05, fade); $0.on = false } }

    private let core = Core(), book: [String: SoundStage.Info], folder: URL?
    private var names: [String] = []

    fileprivate struct Goal { var on = false, want = SIMD4<Float>(), trim = SIMD4<Float>(), fade: Float = 1, talk: Float = 0 }
    fileprivate final class Core: @unchecked Sendable {
        let strip = Strip(channels: 8)
        private let lock = UnsafeMutablePointer<os_unfair_lock>.allocate(capacity: 1), tape = UnsafeMutablePointer<Float>.allocate(capacity: 256 * 8)
        private var goal = Goal()
        private struct Now { var goal = Goal(), gain = SIMD4<Float>(), duck: Float = 1, idle = true }
        private let now = UnsafeMutablePointer<Now>.allocate(capacity: 1)
        init() { lock.initialize(to: os_unfair_lock()); now.initialize(to: Now()); tape.initialize(repeating: 0, count: 256 * 8) }
        deinit { lock.deallocate(); tape.deallocate(); now.deallocate() }
        func send(_ change: (inout Goal) -> Void) { os_unfair_lock_lock(lock); change(&goal); os_unfair_lock_unlock(lock) }

        func render(_ quiet: UnsafeMutablePointer<ObjCBool>, _ frames: Int, _ list: UnsafeMutablePointer<AudioBufferList>) -> OSStatus {
            if os_unfair_lock_trylock(lock) { now.pointee.goal = goal; os_unfair_lock_unlock(lock) }
            let out = UnsafeMutableAudioBufferListPointer(list)
            guard out.count > 1, let l = out[0].mData?.assumingMemoryBound(to: Float.self), let r = out[1].mData?.assumingMemoryBound(to: Float.self) else { return noErr }
            var s = now.pointee
            defer { now.pointee = s }
            if !s.goal.on, s.gain.max() < 1e-4 {
                if !s.idle { s.idle = true; strip.rest() }
                memset(l, 0, frames * 4); memset(r, 0, frames * 4); quiet.pointee = true
                return noErr
            }
            s.idle = false
            var i = 0
            while i < frames {
                let m = min(256, frames - i), got = strip.take(m, tape), dt = Float(m) / Float(Strip.rate)
                // A straight line, `fade` seconds from nothing to full. The time does not run while the first of it is still being read.
                let step = got == 0 ? 0 : dt / s.goal.fade, a = s.gain, b = a + simd_clamp(s.goal.want - a, SIMD4(repeating: -step), SIMD4(repeating: step))
                let duck = s.duck
                s.duck += (pow(10, -5 / 20 * s.goal.talk) - s.duck) * (1 - exp(-dt / 0.25))
                s.gain = b
                for k in 0..<m {
                    let u = Float(k) / Float(m), g = simd_mix(a, b, SIMD4(repeating: u)) * s.goal.trim * (duck + (s.duck - duck) * u), p = tape + k * 8
                    l[i + k] = p[0] * g[0] + p[2] * g[1] + p[4] * g[2] + p[6] * g[3]
                    r[i + k] = p[1] * g[0] + p[3] * g[1] + p[5] * g[2] + p[7] * g[3]
                }
                i += m
            }
            return noErr
        }
    }
}

// MARK: Reading ahead

/// Three seconds of up to eight channels between a file and the audio thread. The reader sleeps while nobody listens.
private final class Strip: @unchecked Sendable {
    static let rate = 44100.0, size = 1 << 17
    private let channels: Int, ring: UnsafeMutablePointer<Float>, lock: UnsafeMutablePointer<os_unfair_lock>
    private let queue = DispatchQueue(label: "sound.strip", qos: .userInitiated)
    // Counted from the beginning of time, never wrapped. `written` and `skip` belong to the reader, `taken` to the audio thread; all cross under the lock.
    private var written = 0, skip = 0, taken = 0
    private struct Mine { var written = 0, skip = 0, taken = 0 }
    private let mine = UnsafeMutablePointer<Mine>.allocate(capacity: 1)
    private var files: [AVAudioFile] = [], timer: DispatchSourceTimer?, from = 0.0, start: Int64 = 0, frames: Int64 = 0
    private var buffers: [AVAudioPCMBuffer] = []

    init(channels: Int) {
        self.channels = channels
        ring = .allocate(capacity: channels * Self.size); ring.initialize(repeating: 0, count: channels * Self.size)
        lock = .allocate(capacity: 1); lock.initialize(to: os_unfair_lock())
        mine.initialize(to: Mine())
    }
    deinit { timer?.cancel(); ring.deallocate(); lock.deallocate(); mine.deallocate() }

    static func url(_ name: String, _ folder: URL?) -> URL? {
        if let folder { return [folder.appendingPathComponent(name), folder.appendingPathComponent("audio/" + name)].first { FileManager.default.fileExists(atPath: $0.path) } }
        return Bundle.main.url(forResource: name, withExtension: nil, subdirectory: "audio") ?? Bundle.main.url(forResource: name, withExtension: nil)
    }

    /// Everything read before is forgotten; what is heard next is `from` seconds into the piece, which goes round for ever.
    func read(_ names: [String], from: Double, start: Int64, frames: Int64, folder: URL?) {
        queue.async { [self] in
            let open = names.compactMap { Self.url($0, folder).flatMap { try? AVAudioFile(forReading: $0) } }
            guard open.count == names.count, open.allSatisfy({ $0.processingFormat.sampleRate == Self.rate && $0.length > 0 }) else { print("SOUND? cannot read", names); return }
            files = open
            buffers = open.compactMap { AVAudioPCMBuffer(pcmFormat: $0.processingFormat, frameCapacity: 8192) }
            self.start = start; self.frames = min(frames, open.map { $0.length - start }.min()!)
            let at = Int64(from * Self.rate) % max(1, self.frames)
            for f in files { f.framePosition = start + at }
            os_unfair_lock_lock(lock); skip = written; self.from = Double(at) / Self.rate; os_unfair_lock_unlock(lock)
            fill()
            guard timer == nil else { return }
            let t = DispatchSource.makeTimerSource(queue: queue)
            t.schedule(deadline: .now() + 0.1, repeating: 0.25, leeway: .milliseconds(60))
            t.setEventHandler { [weak self] in self?.fill() }
            t.resume(); timer = t
        }
    }
    func rest() { queue.async { [weak self] in self?.timer?.cancel(); self?.timer = nil } }
    /// Seconds into the piece at the ear, once it has begun.
    var place: Double? {
        os_unfair_lock_lock(lock); defer { os_unfair_lock_unlock(lock) }
        return frames > 0 && taken >= skip && written > skip ? (from + Double(taken - skip) / Self.rate).truncatingRemainder(dividingBy: Double(frames) / Self.rate) : nil
    }

    private func fill() {
        while !files.isEmpty {
            os_unfair_lock_lock(lock); let free = Self.size - (written - taken); os_unfair_lock_unlock(lock)
            guard free >= 8192 else { return }
            let at = files[0].framePosition, n = Int(min(8192, start + frames - at))
            guard n > 0 else { for f in files { f.framePosition = start }; continue }
            for c in 0..<channels where c >= files.count * max(1, channels == 1 ? 1 : 2) { for i in 0..<n { ring[((written + i) & (Self.size - 1)) * channels + c] = 0 } }
            var least = n
            for (k, f) in files.enumerated() {
                let b = buffers[k]
                b.frameLength = 0
                guard (try? f.read(into: b, frameCount: AVAudioFrameCount(n))) != nil, let x = b.floatChannelData, b.frameLength > 0 else { files = []; print("SOUND? strip stopped"); return }
                least = min(least, Int(b.frameLength))
                let wide = min(channels, 2), of = Int(f.processingFormat.channelCount)
                for c in 0..<wide { let p = x[min(c, of - 1)]; for i in 0..<Int(b.frameLength) { ring[((written + i) & (Self.size - 1)) * channels + k * 2 + c] = p[i] } }
            }
            for f in files { f.framePosition = at + Int64(least) }
            os_unfair_lock_lock(lock); written += least; os_unfair_lock_unlock(lock)
        }
    }

    /// The audio thread. Returns how many frames were there; the rest is silence.
    func take(_ m: Int, _ out: UnsafeMutablePointer<Float>) -> Int {
        var q = mine.pointee
        let held = os_unfair_lock_trylock(lock)
        if held { q.written = written; q.skip = skip; os_unfair_lock_unlock(lock) }
        q.taken = max(q.taken, q.skip)
        let n = min(m, q.written - q.taken)
        for i in 0..<n { let p = ring + ((q.taken + i) & (Self.size - 1)) * channels; for c in 0..<channels { out[i * channels + c] = p[c] } }
        if n < m { for i in n * channels..<m * channels { out[i] = 0 } }
        q.taken += n
        if os_unfair_lock_trylock(lock) { taken = q.taken; os_unfair_lock_unlock(lock) }
        mine.pointee = q
        return n
    }
}

private struct Pass {
    let b0, b1, b2, a1, a2: Float
    private init(_ b: (Float, Float, Float), _ a: (Float, Float, Float)) { b0 = b.0 / a.0; b1 = b.1 / a.0; b2 = b.2 / a.0; a1 = a.1 / a.0; a2 = a.2 / a.0 }
    private static func corner(_ f: Float, _ q: Float) -> (Float, Float) { let w = 2 * .pi * f / Float(Strip.rate); return (cos(w), sin(w) / (2 * q)) }
    static func low(_ f: Float, _ q: Float) -> Pass { let (c, k) = corner(f, q); return Pass(((1 - c) / 2, 1 - c, (1 - c) / 2), (1 + k, -2 * c, 1 - k)) }
    static func high(_ f: Float, _ q: Float) -> Pass { let (c, k) = corner(f, q); return Pass(((1 + c) / 2, -1 - c, (1 + c) / 2), (1 + k, -2 * c, 1 - k)) }
    static func peak(_ f: Float, _ q: Float, _ db: Float) -> Pass { let (c, k) = corner(f, q), g = pow(10, db / 40); return Pass((1 + k * g, -2 * c, 1 - k * g), (1 + k / g, -2 * c, 1 - k / g)) }
    @inline(__always) func run(_ x: Float, _ z: inout (Float, Float)) -> Float {
        let y = b0 * x + z.0
        z.0 = b1 * x - a1 * y + z.1
        z.1 = b2 * x - a2 * y
        return y
    }
}
