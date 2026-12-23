import AVFoundation
import simd
#if os(iOS)
import UIKit
#endif

/// Everything you hear, in the place you hear it from.
///
/// Positions are ours: metres, Z up, yaw 0 facing +Y and turning toward +X. Every call returns at once
/// and may come from any thread; the work happens on one private queue and files are read on another.
final class SoundStage: @unchecked Sendable {
    struct Info: Decodable {
        let files: [String], kind: String, gain: Float, loop: Bool, stream: Bool, near: Float
        let caption: String?, seconds: Double?, start: Int64?, frames: Int64?
    }
    struct Cause: Decodable { let sound: String, at: [Float] }
    struct Place: Decodable { let bed: String, reverb: String, wet: Float, blend: Float, causes: [Cause] }
    private struct Book: Decodable { let sampleRate: Double, sounds: [String: Info], zones: [String: Place] }

    /// Captions for sounds that matter, on the main thread, when they are loud enough to hear.
    var onCaption: ((String) -> Void)? {
        get { gate.withLock { captioner } }
        set { gate.withLock { captioner = newValue } }
    }
    let catalogue: [String: Info]
    let zones: [String: Place]

    // MARK: Calls

    /// Master switch. Fades, then rests the audio hardware.
    var on: Bool {
        get { gate.withLock { wanted } }
        set { gate.withLock { wanted = newValue }; queue.async { self.settle() } }
    }

    /// Cross-fades to the sound of another place.
    func enter(zone name: String, fade: Float = 2.2) {
        gate.withLock { zoned = name }; entered?(name)
        queue.async {
            guard let place = self.zones[name == "upstairs" ? "stairs" : name] else { return self.complain("zone " + name) }
            self.place = place
            self.bedFade = max(0.05, fade)
            self.nextCause = max(self.nextCause, 12)
            self.caption(place.bed)
        }
    }

    /// For LiveSound: the places keep their beds, without the rain in them, wherever there is such a bed.
    var dry: Bool { get { gate.withLock { drier } } set { gate.withLock { drier = newValue } } }
    var entered: ((String) -> Void)?
    var zone: String { gate.withLock { zoned } }
    var isDry: Bool { let z = zone; return dry && (zones[z == "upstairs" ? "stairs" : z].map { catalogue[$0.bed + "_dry"] != nil } ?? false) }
    var heardFrom: (SIMD3<Float>, Float) { gate.withLock { ear } }
    /// Where a file of the catalogue is.
    func path(of file: String) -> URL? { find(file) }

    /// Call every frame. Only the newest value is used.
    func listener(position: SIMD3<Float>, yaw: Float) {
        gate.withLock { ear = (position, yaw) }
    }

    /// A single sound. Without a position it sits in the head, for things in Jules's own hands.
    func play(_ name: String, at position: SIMD3<Float>? = nil, volume: Float = 1, rate: Float = 1) {
        queue.async { self.begin(name, id: nil, at: position, volume: volume, rate: rate) }
    }

    /// A sound with a name, so it can be moved, muffled and stopped. Loops if the sound is a loop.
    /// Calling it again with the same id and sound only updates place and volume.
    func emit(id: String, sound: String, at position: SIMD3<Float>, volume: Float = 1) {
        queue.async {
            if let v = self.named(id) {
                if v.name == sound { v.position = position; v.volume = volume; return }
                self.release(v, 0.12)
            }
            self.begin(sound, id: id, at: position, volume: volume, rate: 1)
        }
    }
    func move(id: String, to position: SIMD3<Float>) { queue.async { self.named(id)?.position = position } }
    func stop(id: String, fade: Float = 0.25) {
        queue.async {
            self.expected.removeValue(forKey: id)
            if let v = self.named(id) { self.release(v, fade) }
            self.muffles[id] = nil
        }
    }

    /// One footstep under the listener. Left and right take turns.
    func step(surface: String, wet: Bool = false, volume: Float = 1) {
        queue.async {
            let name = "step_" + surface + (wet ? "_wet" : "")
            self.foot.toggle()
            let (p, yaw) = self.gate.withLock { self.ear }
            let side: Float = self.foot ? 0.14 : -0.14
            let at = p + SIMD3(cos(yaw) * side + sin(yaw) * 0.12, -sin(yaw) * side + cos(yaw) * 0.12, -1.45)
            self.begin(name, id: nil, at: at, volume: volume * .random(in: 0.82...1), rate: .random(in: 0.96...1.05))
        }
    }

    /// 0 is an ordinary empty building. Toward 1 three layers come up in turn, the room itself draws back,
    /// and things in the zone that can make a noise do so now and then.
    func dread(_ level: Float) { queue.async { self.fear = simd_clamp(level, 0, 1) } }
    /// Lets the building make its own rare sounds while there is dread.
    var building: Bool {
        get { gate.withLock { restless } }
        set { gate.withLock { restless = newValue } }
    }

    func music(_ name: String?, fade: Float = 3) {
        queue.async {
            if let name, self.catalogue[name] == nil { return self.complain(name) }
            self.score = name
            self.scoreFade = max(0.05, fade)
            self.scoreDone = false
        }
    }

    /// Something in the way. 0 is clear, 1 is behind a closed door. Use the id "bed" for the room itself.
    func muffle(id: String, amount: Float) {
        queue.async { self.muffles[id] = simd_clamp(amount, 0, 1) }
    }

    /// How loud the bed of a place is: the beds were recorded in the rain, so they draw back when it stops. 1 is as made.
    func rain(_ level: Float) { queue.async { self.bedRain = simd_clamp(level, 0, 1) } }

    /// Pulls the whole world back while a recording is being listened to. 0 is off, 1 is silence.
    func hush(_ amount: Float) { queue.async { self.quiet = simd_clamp(amount, 0, 1) } }

    /// Reads sounds ahead of time, for example everything a scene is about to need.
    func prepare(_ names: [String]) {
        queue.async { for n in names { for f in self.catalogue[n]?.files ?? [] where self.catalogue[n]?.stream == false { self.fetch(f) { _ in } } } }
    }

    // MARK: Insides

    private let queue = DispatchQueue(label: "sound.stage", qos: .userInteractive)
    private let loader = DispatchQueue(label: "sound.files", qos: .userInitiated)
    private let gate = NSLock()
    private var captioner: ((String) -> Void)?
    private var ear: (SIMD3<Float>, Float) = (.zero, 0)
    private var wanted = true, restless = true, drier = false, zoned = ""

    private let folder: URL?
    private let offline: Bool
    private let mono: AVAudioFormat, stereo: AVAudioFormat
    private var engine = AVAudioEngine(), world = AVAudioEnvironmentNode()
    private var voices: [Voice] = []          // the last few sit in the head
    private var beds: [Stream] = [], layers: [Stream] = [], scores: [Stream] = []
    private var timer: DispatchSourceTimer?, clock = 0.0
    private var observers: [NSObjectProtocol] = []
    private var running = false, interrupted = false, away = false

    private var place: Place?, bedFade: Float = 2.2
    private var fear: Float = 0, fearNow: Float = 0, quiet: Float = 0, quietNow: Float = 0, master: Float = 0
    private var score: String?, scoreFade: Float = 3, scoreDone = false
    private var muffles: [String: Float] = [:], bedMuffle: Float = 0
    private var bedRain: Float = 1, bedRainNow: Float = 1
    private var expected: [String: Int] = [:], ticket = 0
    private var foot = false
    private var reverb = "", reverbLevel: Float = -40
    private var nextCause: Double = 20, lastCause = ""
    private var lastTake: [String: Int] = [:], spoken: [String: Double] = [:], now = 0.0
    private var buffers: [String: (buffer: AVAudioPCMBuffer, used: Double)] = [:], waiting: [String: [(AVAudioPCMBuffer?) -> Void]] = [:]
    private var queued: [(name: String, id: String?, at: SIMD3<Float>?, volume: Float, rate: Float, buffer: AVAudioPCMBuffer, since: Double)] = []
    private let headroom = 4                 // voices always kept free, so a new sound never waits
    private let shelf = 28 << 20             // bytes of decoded one-shots to keep

    /// One mono source in the room.
    private final class Voice {
        let player = AVAudioPlayerNode(), inHead: Bool
        init(inHead: Bool) { self.inHead = inHead }
        var name = "", id: String?, info: Info?, buffer: AVAudioPCMBuffer?
        var position: SIMD3<Float>?, volume: Float = 1, rate: Float = 1
        var left = 0.0, hold = 0.0, busy = false, leaving = false, stolen = false
        var fade: Float = 1, pace: Float = 0, block: Float = 0, heard: Float = 0
        var set = (x: Float.nan, y: Float.nan, z: Float.nan, v: Float.nan, b: Float.nan, o: Float.nan)
    }

    /// One long stereo file, read from disk while it plays. Loops are queued twice ahead, sample against sample.
    private final class Stream {
        let player = AVAudioPlayerNode(), eq = AVAudioUnitEQ(numberOfBands: 1)
        var name = "", file: AVAudioFile?, start: Int64 = 0, frames: Int64 = 0, loop = true
        var level: Float = 0, goal: Float = 0, pace: Float = 0.5, gain: Float = 1, sent: Float = .nan, cut: Float = .nan
        var position = 0.0, turn = 0, busy = false, ended = false
    }

    /// folder: where sounds.json and the audio live, for tests. In the app they are found in the bundle,
    /// at its top level or in an `audio` folder.
    init(folder: URL? = nil, offline: Bool = false) {
        self.folder = folder
        self.offline = offline
        let url = folder?.appendingPathComponent("sounds.json") ?? Bundle.main.url(forResource: "sounds", withExtension: "json") ?? Bundle.main.url(forResource: "sounds", withExtension: "json", subdirectory: "audio")
        let book = url.flatMap { try? Data(contentsOf: $0) }.flatMap { try? JSONDecoder().decode(Book.self, from: $0) }
        catalogue = book?.sounds ?? [:]
        zones = book?.zones ?? [:]
        let rate = book?.sampleRate ?? 44100
        mono = AVAudioFormat(standardFormatWithSampleRate: rate, channels: 1)!
        stereo = AVAudioFormat(standardFormatWithSampleRate: rate, channels: 2)!
        if book == nil { complain("sounds.json") }
        queue.async {
            self.build()
            if !offline { self.listen() }
            self.settle()
            // Short sounds, and every footstep, are ready before they are needed.
            for (_, s) in self.catalogue where !s.stream && !s.loop && (s.seconds ?? 9) < 1.2 { for f in s.files { self.fetch(f) { _ in } } }
        }
    }
    deinit {
        observers.forEach(NotificationCenter.default.removeObserver)
        timer?.cancel()
        engine.stop()
    }

    private func complain(_ what: String) {
        #if DEBUG
        print("sound: nothing called", what)
        #endif
    }

    /// dB the loudest instant of the game stays under full scale, and how far while somebody speaks, stepping back included. Voices come from an engine of their own and are added after this one: they need the room.
    private static let roof: Float = 3, low: Float = 17
    private var roofNow = SoundStage.roof, limiter: AVAudioUnitEffect?
    private func build() {
        engine = AVAudioEngine()
        world = AVAudioEnvironmentNode()
        engine.attach(world)
        if offline { try? engine.enableManualRenderingMode(.offline, format: stereo, maximumFrameCount: 4096) }
        // Everything meets here, then a limiter, so a door slamming in a downpour never clips.
        let meet = AVAudioMixerNode()
        let limiter = AVAudioUnitEffect(audioComponentDescription: AudioComponentDescription(componentType: kAudioUnitType_Effect, componentSubType: kAudioUnitSubType_PeakLimiter, componentManufacturer: kAudioUnitManufacturer_Apple, componentFlags: 0, componentFlagsMask: 0))
        // Its roof is at 0 dB and cannot be moved, so everything goes in louder by that much and comes out quieter by as much again: only the peaks are any different.
        AudioUnitSetParameter(limiter.audioUnit, kLimiterParam_PreGain, kAudioUnitScope_Global, 0, roofNow, 0)
        self.limiter = limiter
        engine.attach(meet)
        engine.attach(limiter)
        engine.connect(meet, to: limiter, format: stereo)
        engine.connect(limiter, to: engine.mainMixerNode, format: stereo)
        engine.connect(world, to: meet, format: stereo)
        // Distance is worked out in mix(_:), because a door carries further than a page.
        world.distanceAttenuationParameters.distanceAttenuationModel = .inverse
        world.distanceAttenuationParameters.rolloffFactor = 0
        world.reverbParameters.enable = true
        world.reverbParameters.level = -40
        reverb = ""
        voices = (0..<30).map { k in
            // The two kinds stay apart: a player does not survive changing from one to the other.
            let v = Voice(inHead: k >= 24)
            engine.attach(v.player)
            engine.connect(v.player, to: world, fromBus: 0, toBus: world.nextAvailableInputBus, format: mono)
            return v
        }
        func streams(_ n: Int) -> [Stream] {
            (0..<n).map { _ in
                let s = Stream()
                s.eq.bands[0].filterType = .lowPass
                s.eq.bands[0].frequency = 20000
                s.eq.bands[0].bypass = true
                s.player.volume = 0
                engine.attach(s.player)
                engine.attach(s.eq)
                engine.connect(s.player, to: s.eq, format: stereo)
                engine.connect(s.eq, to: meet, format: stereo)
                return s
            }
        }
        beds = streams(4); layers = streams(3); scores = streams(3)
        for s in beds { s.eq.bands[0].bypass = false }   // switching it in later would click
        for (s, n) in zip(layers, ["dread_pressure", "dread_bowed", "dread_nerve"]) { s.name = n }
        engine.mainMixerNode.outputVolume = 0
        master = 0
        ears()
        // Guests: see adopt(_:)
        door = meet
        for g in guests { g(engine, meet) }
    }

    // MARK: Guests

    /// Lets something else, the car or the traffic, play through this engine. `build` attaches its own nodes and connects them
    /// to the node it is given, which leads to the limiter, the fades and the master switch. It runs on the sound queue: once now,
    /// and again whenever the engine has to be made anew, so it must make new nodes each time. Call it early, not in the middle of a scene.
    func adopt(_ build: @escaping (AVAudioEngine, AVAudioNode) -> Void) {
        queue.async {
            self.guests.append(build)
            if let door = self.door { build(self.engine, door) }
        }
    }
    private var guests: [(AVAudioEngine, AVAudioNode) -> Void] = [], door: AVAudioNode?

    /// Chooses how to place sounds for whatever is plugged in.
    private func ears() {
        var headphones = offline
        #if os(iOS)
        let worn: Set<AVAudioSession.Port> = [.headphones, .bluetoothA2DP, .bluetoothLE, .bluetoothHFP, .usbAudio]
        headphones = AVAudioSession.sharedInstance().currentRoute.outputs.contains { worn.contains($0.portType) }
        #endif
        place(on: headphones)
    }
    private func place(on headphones: Bool) {
        world.outputType = headphones ? .headphones : .builtInSpeakers
        for v in voices { v.player.renderingAlgorithm = v.inHead ? .stereoPassThrough : headphones ? .HRTFHQ : .equalPowerPanning }
        worn = headphones
    }
    private var worn = false

    // MARK: Staying alive

    private func listen() {
        let centre = NotificationCenter.default
        func on(_ name: Notification.Name, _ body: @escaping (Notification) -> Void) {
            observers.append(centre.addObserver(forName: name, object: nil, queue: nil) { [weak self] n in self?.queue.async { body(n) } })
        }
        on(.AVAudioEngineConfigurationChange) { [weak self] n in
            guard let self, n.object as? AVAudioEngine === self.engine else { return }
            self.running = false
            self.settle()
        }
        #if os(iOS)
        on(AVAudioSession.interruptionNotification) { [weak self] n in
            guard let self, let raw = n.userInfo?[AVAudioSessionInterruptionTypeKey] as? UInt else { return }
            self.interrupted = raw == AVAudioSession.InterruptionType.began.rawValue
            if self.interrupted { self.rest() } else { self.settle() }
        }
        on(AVAudioSession.routeChangeNotification) { [weak self] _ in
            guard let self else { return }
            self.ears()
            if !self.engine.isRunning { self.running = false; self.settle() }
        }
        on(AVAudioSession.mediaServicesWereResetNotification) { [weak self] _ in
            guard let self else { return }
            let kept = self.voices.filter { $0.busy && $0.id != nil && !$0.leaving && $0.info?.loop == true }
            self.engine.stop()
            self.running = false
            self.build()
            for v in kept { self.begin(v.name, id: v.id, at: v.position, volume: v.volume, rate: v.rate) }
            self.settle()
        }
        on(UIApplication.didEnterBackgroundNotification) { [weak self] _ in self?.away = true; self?.rest() }
        on(UIApplication.willEnterForegroundNotification) { [weak self] _ in self?.away = false; self?.settle() }
        // An interruption does not always say when it is over.
        on(UIApplication.didBecomeActiveNotification) { [weak self] _ in self?.away = false; self?.interrupted = false; self?.settle() }
        #endif
    }

    /// Brings the engine to the state we want.
    private func settle() {
        let want = gate.withLock { wanted } && !interrupted && !away
        guard want, !running else { return }
        if !offline {
            #if os(iOS)
            let session = AVAudioSession.sharedInstance()
            try? session.setCategory(.ambient, options: .mixWithOthers)   // obeys the silent switch
            try? session.setActive(true)
            #endif
            let out = engine.outputNode.outputFormat(forBus: 0)
            guard out.sampleRate > 0, out.channelCount > 0 else { return retry() }
            engine.connect(engine.mainMixerNode, to: engine.outputNode, format: out)
        }
        engine.mainMixerNode.outputVolume = 0
        master = 0
        engine.prepare()
        do { try engine.start() } catch { return retry() }
        running = true
        ears()
        // The engine forgets what was queued when it stops. Loops carry on from where they were.
        for v in voices where v.busy {
            v.player.stop()
            if v.info?.loop == true, !v.leaving { v.hold = 0; start(v) } else { free(v) }
        }
        for s in beds + layers + scores where s.busy { s.player.stop(); roll(s) }
        clock = CACurrentMediaTime()
        if !offline, timer == nil {
            let t = DispatchSource.makeTimerSource(queue: queue)
            t.schedule(deadline: .now(), repeating: .milliseconds(16), leeway: .milliseconds(3))
            t.setEventHandler { [weak self] in
                guard let self else { return }
                let t = CACurrentMediaTime()
                self.tick(min(0.1, t - self.clock))
                self.clock = t
            }
            t.resume()
            timer = t
        }
    }
    private var retries = 0
    private func retry() {
        guard retries < 6 else { retries = 0; return }
        retries += 1
        queue.asyncAfter(deadline: .now() + 0.4 * Double(retries)) { [weak self] in self?.settle() }
    }
    private func rest() {
        timer?.cancel()
        timer = nil
        if running { engine.pause() }
        running = false
    }

    // MARK: Files

    private func find(_ file: String) -> URL? {
        if let folder {
            for u in [folder.appendingPathComponent(file), folder.appendingPathComponent("audio/" + file)] where FileManager.default.fileExists(atPath: u.path) { return u }
            return nil
        }
        return Bundle.main.url(forResource: file, withExtension: nil, subdirectory: "audio") ?? Bundle.main.url(forResource: file, withExtension: nil)
    }

    private func fetch(_ file: String, then: @escaping (AVAudioPCMBuffer?) -> Void) {
        if let have = buffers[file] { buffers[file]!.used = now; return then(have.buffer) }
        if waiting[file] != nil { waiting[file]!.append(then); return }
        waiting[file] = [then]
        loader.async {
            var made: AVAudioPCMBuffer?
            if let u = self.find(file), let f = try? AVAudioFile(forReading: u), f.processingFormat == self.mono,
               let b = AVAudioPCMBuffer(pcmFormat: f.processingFormat, frameCapacity: AVAudioFrameCount(f.length)), (try? f.read(into: b)) != nil { made = b }
            self.queue.async {
                if let made { self.buffers[file] = (made, self.now); self.tidy() } else { self.complain(file) }
                for w in self.waiting.removeValue(forKey: file) ?? [] { w(made) }
            }
        }
    }
    private func tidy() {
        var size = buffers.values.reduce(0) { $0 + Int($1.buffer.frameLength) * 4 }
        guard size > shelf else { return }
        for (k, v) in buffers.sorted(by: { $0.value.used < $1.value.used }) where size > shelf {
            size -= Int(v.buffer.frameLength) * 4
            buffers[k] = nil
        }
    }

    // MARK: Single sounds

    private func named(_ id: String) -> Voice? { voices.first { $0.id == id && $0.busy && !$0.leaving } }

    private func begin(_ name: String, id: String?, at p: SIMD3<Float>?, volume: Float, rate: Float) {
        guard let info = catalogue[name], !info.stream else { return complain(name) }
        guard running || (id != nil && info.loop) else { return }
        var k = 0
        if info.files.count > 1 {   // never the same one twice running
            k = .random(in: 0..<info.files.count - 1)
            if k >= lastTake[name] ?? .max { k += 1 }
            lastTake[name] = k
        }
        ticket += 1
        let mine = ticket
        if let id { expected[id] = mine }
        fetch(info.files[k]) { buffer in
            // It may have been stopped, or replaced, while the file was being read.
            if let id { guard self.expected[id] == mine else { return }; self.expected[id] = nil }
            guard let buffer else { return }
            self.give(name, info, id, p, volume, rate, buffer)
        }
    }

    private func give(_ name: String, _ info: Info, _ id: String?, _ p: SIMD3<Float>?, _ volume: Float, _ rate: Float, _ buffer: AVAudioPCMBuffer) {
        guard let v = voices.first(where: { !$0.busy && $0.inHead == (p == nil) }) else {
            if queued.count < 6, info.kind != "step" { queued.append((name, id, p, volume, rate, buffer, now)) }
            return
        }
        v.name = name; v.info = info; v.id = id; v.buffer = buffer
        v.position = p; v.volume = volume; v.rate = simd_clamp(rate, 0.5, 2)
        v.busy = true; v.leaving = false; v.stolen = false
        v.fade = info.loop ? 0 : 1
        v.pace = info.loop ? 1 / 0.08 : 0
        v.block = id.flatMap { muffles[$0] } ?? 0
        v.set = (.nan, .nan, .nan, .nan, .nan, .nan)
        mix(v)
        // A player glides from its last volume to the next one over a whole buffer, which would bend the
        // attack. So the volume is set now and the sound starts two ticks later.
        v.hold = 0.022
        v.left = 1
        if v.heard > 0.004 { caption(name) }
        // Keep a few voices spare by letting go of whatever is hardest to hear.
        if voices.lazy.filter({ $0.inHead == v.inHead && (!$0.busy || $0.stolen) }).count < (v.inHead ? 2 : headroom),
           let faint = voices.filter({ $0.inHead == v.inHead && $0.busy && !$0.leaving && $0 !== v && $0.info?.loop == false }).min(by: { $0.heard < $1.heard }) {
            release(faint, 0.09)
            faint.stolen = true
        }
    }

    private func start(_ v: Voice) {
        guard let b = v.buffer, let info = v.info else { return }
        v.player.rate = v.rate
        v.left = Double(b.frameLength) / b.format.sampleRate / Double(v.rate) + 0.15
        v.player.scheduleBuffer(b, at: nil, options: info.loop ? .loops : [], completionHandler: nil)
        v.player.play()
    }
    private func release(_ v: Voice, _ fade: Float) {
        guard v.busy, !v.leaving else { return }
        v.leaving = true
        v.pace = -1 / max(0.05, fade)
    }
    private func free(_ v: Voice) {
        v.player.stop()
        v.busy = false; v.leaving = false; v.stolen = false
        v.id = nil; v.buffer = nil; v.info = nil; v.position = nil
    }

    /// Our space to the engine's: x stays, up becomes y, forward becomes -z.
    private func theirs(_ p: SIMD3<Float>) -> AVAudio3DPoint { AVAudio3DPoint(x: p.x, y: p.z, z: -p.y) }

    private func mix(_ v: Voice) {
        guard let info = v.info else { return }
        let (me, yaw) = gate.withLock { ear }
        let far = v.position.map { simd_distance($0, me) } ?? 0
        let near = max(0.5, info.near)
        let fall = near / max(near, far)
        v.heard = min(1, pow(10, info.gain / 20) * v.volume * fall) * v.fade
        if v.set.v != v.heard { v.player.volume = v.heard; v.set.v = v.heard }
        if var p = v.position {
            // Two small speakers a hand apart: panning is hard over by 45 degrees, so nothing is allowed past about 30.
            if !worn { p += SIMD3(sin(yaw), cos(yaw), 0) * (1.9 * far) }
            if v.set.x != p.x || v.set.y != p.y || v.set.z != p.z { v.player.position = theirs(p); v.set.x = p.x; v.set.y = p.y; v.set.z = p.z }
            // The further off, the more of the room and the less of the thing.
            let wet = min(0.75, (place?.blend ?? 0) * (1 + 1.6 * (1 - fall)))
            if abs((v.set.b.isNaN ? -1 : v.set.b) - wet) > 0.004 { v.player.reverbBlend = wet; v.set.b = wet }
            let shut = -80 * v.block - 7 * max(0, min(1, (far - 8) / 40))
            if abs((v.set.o.isNaN ? 1 : v.set.o) - shut) > 0.1 { v.player.occlusion = shut; v.set.o = shut }
        } else if v.set.b != 0 {
            v.player.reverbBlend = 0
            v.player.occlusion = 0
            v.set.b = 0
        }
    }

    // MARK: Long sounds

    private func open(_ s: Stream, _ name: String, from offset: Double) {
        guard let info = catalogue[name], let file = info.files.first else { return complain(name) }
        s.name = name
        s.busy = true; s.ended = false; s.file = nil
        s.level = 0
        s.turn += 1
        let turn = s.turn
        s.loop = info.loop
        s.gain = pow(10, info.gain / 20)
        loader.async {
            let f = self.find(file).flatMap { try? AVAudioFile(forReading: $0) }
            self.queue.async {
                guard s.turn == turn else { return }
                guard let f, f.processingFormat == self.stereo else { s.busy = false; return self.complain(file) }
                s.file = f
                s.start = info.start ?? 0
                s.frames = min(info.frames ?? f.length, f.length - s.start)
                s.position = (offset * Double(s.frames)).rounded(.down)
                if self.running { self.roll(s) }
            }
        }
    }

    private func roll(_ s: Stream) {
        guard let f = s.file, s.frames > 0 else { return }
        s.turn += 1
        s.player.volume = 0
        s.sent = 0
        let at = min(s.frames - 1, max(0, Int64(s.position)))
        queueUp(s, f, from: s.start + at, count: s.frames - at)
        if s.loop { queueUp(s, f, from: s.start, count: s.frames) }
        s.player.play()
    }
    private func queueUp(_ s: Stream, _ f: AVAudioFile, from: Int64, count: Int64) {
        let turn = s.turn
        s.player.scheduleSegment(f, startingFrame: from, frameCount: AVAudioFrameCount(count), at: nil, completionCallbackType: .dataConsumed) { [weak self, weak s] _ in
            self?.queue.async {
                guard let self, let s, s.turn == turn, s.busy, let f = s.file else { return }
                if s.loop { self.queueUp(s, f, from: s.start, count: s.frames) }
            }
        }
    }
    private func shut(_ s: Stream) {
        s.turn += 1
        s.player.stop()
        s.player.volume = 0
        s.busy = false; s.file = nil; s.level = 0; s.position = 0
    }

    /// One wanted stream comes up, every other goes down. Nothing is cut: if all are busy the new one waits.
    private func blend(_ pool: [Stream], _ want: String?, _ fade: Float, _ scale: Float, _ dt: Double, from: () -> Double) {
        if let want, !pool.contains(where: { $0.busy && $0.name == want }), let s = pool.first(where: { !$0.busy }) { open(s, want, from: from()) }
        for s in pool where s.busy {
            s.goal = s.name == want ? 1 : 0
            s.pace = 1 / fade
            advance(s, scale, dt)
        }
    }
    private func advance(_ s: Stream, _ scale: Float, _ dt: Double) {
        guard s.file != nil else { if s.goal == 0 { shut(s) }; return }
        let most = s.pace * Float(dt)
        s.level += max(-most, min(most, s.goal - s.level))
        s.position += dt * stereo.sampleRate
        if s.loop { s.position = s.position.truncatingRemainder(dividingBy: Double(s.frames)) } else if s.position > Double(s.frames) + 4000 { s.ended = true }
        // Equal power, so two rooms never dip in the middle.
        let v = min(1, sin(s.level * .pi / 2) * s.gain * scale)
        if v != s.sent { s.player.volume = v; s.sent = v }
        if s.ended || (s.level <= 0 && s.goal == 0) { shut(s) }
    }

    // MARK: Time

    /// Moves everything on by dt seconds. The timer calls this; a test can call it between renders.
    private func tick(_ dt: Double) {
        guard running else { return }
        now += dt
        let step = Float(dt)
        func ease(_ x: inout Float, _ goal: Float, _ perSecond: Float) { x += max(-perSecond * step, min(perSecond * step, goal - x)) }

        let live = gate.withLock { wanted }
        ease(&quietNow, quiet, quiet > quietNow ? 2.5 : 0.5)                  // quick to step back for a voice, slow to come forward again
        ease(&master, live ? 1 : 0, 5)
        // A line begins at once and the game takes a fifth of a second to step back: until then the roof is what is low, afterwards a bang is as strong as ever beside it.
        let roof = quiet > 0 ? max(Self.roof, Self.low + 40 * log10(max(0.01, 1 - quietNow))) : Self.roof
        if roofNow != roof, let limiter { ease(&roofNow, roof, roof > roofNow ? 250 : 120); AudioUnitSetParameter(limiter.audioUnit, kLimiterParam_PreGain, kAudioUnitScope_Global, 0, roofNow, 0) }
        let out = master * master * (1 - quietNow) * (1 - quietNow) * pow(10, -roofNow / 20)
        if engine.mainMixerNode.outputVolume != out { engine.mainMixerNode.outputVolume = out }
        if !live, master == 0, !offline { return rest() }

        let (p, yaw) = gate.withLock { ear }
        world.listenerPosition = theirs(p)
        world.listenerVectorOrientation = AVAudio3DVectorOrientation(forward: AVAudio3DVector(x: sin(yaw), y: 0, z: -cos(yaw)), up: AVAudio3DVector(x: 0, y: 1, z: 0))

        // The room. As dread rises the ordinary sound of the place draws back.
        ease(&fearNow, fear, 0.25)
        ease(&bedRainNow, bedRain, 0.12)
        let bare = place.flatMap { p in dry && catalogue[p.bed + "_dry"] != nil ? p.bed + "_dry" : nil }          // a bed without rain does not draw back when the rain stops
        blend(beds, bare ?? place?.bed, bedFade, (1 - 0.35 * fearNow) * (bare == nil ? bedRainNow : 1), dt) { .random(in: 0..<1) }
        ease(&bedMuffle, muffles["bed"] ?? 0, 3)
        let cut = 20000 * pow(260 / 20000, bedMuffle)
        for s in beds where s.busy && s.cut != cut {
            s.eq.bands[0].frequency = cut
            s.eq.globalGain = -7 * bedMuffle
            s.cut = cut
        }
        for (s, (lo, hi)) in zip(layers, [(0.02, 0.5), (0.35, 0.8), (0.65, 1.0)] as [(Float, Float)]) {
            s.goal = simd_smoothstep(lo, hi, fearNow)
            s.pace = 0.3
            if s.goal > 0, !s.busy { open(s, s.name, from: .random(in: 0..<1)) }
            if s.busy { advance(s, 1, dt) }
        }

        // The score. A piece that ends is not started again until it is asked for.
        if let score, scores.contains(where: { $0.busy && $0.name == score && $0.file != nil && !$0.loop && $0.position > Double($0.frames) }) { scoreDone = true }
        blend(scores, scoreDone ? nil : score, scoreFade, 1, dt) { 0 }

        // The shape of the space. The tail goes down before the room changes, so the change is not heard.
        if let place {
            if place.reverb != reverb {
                ease(&reverbLevel, -40, 120)
                if reverbLevel <= -40 { reverb = place.reverb; world.reverbParameters.loadFactoryReverbPreset(Self.rooms[reverb] ?? .mediumRoom) }
            } else { ease(&reverbLevel, place.wet, 60) }
            if world.reverbParameters.level != reverbLevel { world.reverbParameters.level = reverbLevel }
        }

        for v in voices where v.busy {
            v.fade = simd_clamp(v.fade + v.pace * step, 0, 1)
            ease(&v.block, v.id.flatMap { muffles[$0] } ?? 0, 3)
            if v.hold > 0 {
                v.hold -= dt
                if v.leaving { free(v); continue }
                if v.hold <= 0 { start(v) }
                mix(v)
                continue
            }
            if v.info?.loop == false { v.left -= dt }
            if (v.leaving && v.fade == 0) || v.left <= 0 { free(v) } else { mix(v) }
        }
        while let first = queued.first, voices.contains(where: { !$0.busy && $0.inHead == (first.at == nil) }) {
            let q = queued.removeFirst()
            if now - q.since < 0.4 || catalogue[q.name]?.loop == true { give(q.name, catalogue[q.name]!, q.id, q.at, q.volume, q.rate, q.buffer) }
        }

        // The building. Rare, never twice the same, and always from a thing you could go and look at.
        if fearNow > 0.12, gate.withLock({ restless }), let causes = place?.causes, !causes.isEmpty {
            nextCause -= dt
            if nextCause <= 0 {
                let c = causes.count > 1 ? causes.filter { $0.sound != lastCause }.randomElement()! : causes[0]
                lastCause = c.sound
                if c.at.count == 3 { begin(c.sound, id: nil, at: SIMD3(c.at[0], c.at[1], c.at[2]), volume: 1, rate: .random(in: 0.95...1.04)) }
                nextCause = Double((80 - 45 * fearNow) * .random(in: 0.7...1.5))
            }
        }
    }

    private static let rooms: [String: AVAudioUnitReverbPreset] = [
        "smallRoom": .smallRoom, "mediumRoom": .mediumRoom, "largeRoom": .largeRoom, "mediumHall": .mediumHall, "largeHall": .largeHall,
        "mediumChamber": .mediumChamber, "largeChamber": .largeChamber, "plate": .plate, "cathedral": .cathedral]

    private func caption(_ name: String) {
        guard let text = catalogue[name]?.caption, now - (spoken[name] ?? -100) > 8, let tell = onCaption else { return }
        spoken[name] = now
        DispatchQueue.main.async { tell(text) }
    }

    // MARK: Tests

    /// Offline only: moves time on by the buffer's length, then renders into it.
    func render(into buffer: AVAudioPCMBuffer, frames: AVAudioFrameCount) throws {
        loader.sync {}
        try queue.sync {
            tick(Double(frames) / stereo.sampleRate)
            _ = try engine.renderOffline(frames, to: buffer)
        }
        queue.sync {}
    }
    var busyVoices: Int { queue.sync { voices.lazy.filter(\.busy).count } }
    func useSpeaker(_ yes: Bool) { queue.sync { place(on: !yes) } }
    /// Offline only: what a call, a route change or an unplugged headset does to the engine.
    func breakAndMend() { queue.sync { engine.stop(); running = false; settle() } }
}
