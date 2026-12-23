import AVFoundation

/// Everything the test can make you hear: a place, the ring somewhere in it, the line in your ear, and Maya's recording.
@MainActor final class Ear {
    private let engine = AVAudioEngine()
    private let room = AVAudioPlayerNode(), ring = AVAudioPlayerNode(), line = AVAudioPlayerNode(), step = AVAudioPlayerNode(), tape = AVAudioPlayerNode()
    /// Somebody's voice, and the room around it. There are two of each, so that a line which is broken off can fade while the next one begins.
    private let voices = (0..<2).map { _ in (voice: AVAudioPlayerNode(), air: AVAudioPlayerNode()) }
    private var speaker = 0, said = 0, talks = Date.distantPast
    private let tapeFile: AVAudioFile
    private var kept: [String: AVAudioPCMBuffer] = [:], from: Double = 0, running = false, turn = 0
    private let common = AVAudioFormat(standardFormatWithSampleRate: 48000, channels: 1)!, wide = AVAudioFormat(standardFormatWithSampleRate: 48000, channels: 2)!
    /// A call came in, or the headphones were pulled out.
    var onStop: (() -> Void)?

    static func url(_ name: String) -> URL? {
        for (folder, kind) in [("audio/voice", "m4a"), ("sound", "caf"), ("sound", "m4a"), ("audio", "caf"), ("audio", "m4a")] { if let u = Bundle.main.url(forResource: name, withExtension: kind, subdirectory: folder) { return u } }
        return nil
    }
    /// In the game the sound of the rooms already holds the phone's audio, so nothing about it is changed.
    init(alone: Bool = true) throws {
        guard let u = Self.url("recording") else { throw CocoaError(.fileNoSuchFile) }
        tapeFile = try AVAudioFile(forReading: u)
        for n in [room, ring, line, step, tape] + voices.flatMap({ [$0.voice, $0.air] }) { engine.attach(n) }
        engine.connect(room, to: engine.mainMixerNode, format: wide)
        for n in [ring, line, step] + voices.map(\.voice) { engine.connect(n, to: engine.mainMixerNode, format: common) }
        for n in voices.map(\.air) { engine.connect(n, to: engine.mainMixerNode, format: wide) }
        engine.connect(tape, to: engine.mainMixerNode, format: tapeFile.processingFormat)
        #if !targetEnvironment(macCatalyst)
        if alone { try AVAudioSession.sharedInstance().setCategory(.playback, mode: .default); try AVAudioSession.sharedInstance().setActive(true) }
        #endif
        let c = NotificationCenter.default
        c.addObserver(forName: AVAudioSession.interruptionNotification, object: nil, queue: .main) { [weak self] _ in MainActor.assumeIsolated { self?.onStop?() } }
        c.addObserver(forName: AVAudioSession.routeChangeNotification, object: nil, queue: .main) { [weak self] n in
            let old = (n.userInfo?[AVAudioSessionRouteChangeReasonKey] as? UInt).flatMap(AVAudioSession.RouteChangeReason.init) == .oldDeviceUnavailable
            MainActor.assumeIsolated { if old { self?.onStop?() } }
        }
        try engine.start()
    }
    /// The sound switch in Settings.
    var quiet = false { didSet { engine.mainMixerNode.outputVolume = quiet ? 0 : 1 } }
    private func wake() { if !engine.isRunning { try? engine.start() } }

    private func buffer(_ name: String, _ f: AVAudioFormat) -> AVAudioPCMBuffer? {
        let key = name + "\(f.channelCount)"
        if let b = kept[key] { return b }
        guard let u = Self.url(name), let file = try? AVAudioFile(forReading: u), let raw = AVAudioPCMBuffer(pcmFormat: file.processingFormat, frameCapacity: AVAudioFrameCount(file.length)), (try? file.read(into: raw)) != nil,
              let c = AVAudioConverter(from: file.processingFormat, to: f), let out = AVAudioPCMBuffer(pcmFormat: f, frameCapacity: AVAudioFrameCount(Double(file.length) * f.sampleRate / file.processingFormat.sampleRate) + 4096) else { return nil }
        var fed = false
        c.convert(to: out, error: nil) { _, s in if fed { s.pointee = .endOfStream; return nil }; fed = true; s.pointee = .haveData; return raw }
        kept[key] = out
        return out
    }
    private func ramp(_ n: AVAudioPlayerNode, to v: Float, _ seconds: Double) async {
        let a = n.volume, k = max(1, Int(seconds * 50))
        for i in 1...k { n.volume = a + (v - a) * Float(i) / Float(k); try? await Task.sleep(for: .milliseconds(20)) }
    }
    private func loop(_ b: AVAudioPCMBuffer) { wake(); room.scheduleBuffer(b, at: nil, options: .loops); room.play() }
    /// The sound of a place, looping. nil is silence.
    func enter(_ name: String?, _ level: Float = 1) {
        turn += 1; let mine = turn
        Task {
            await ramp(room, to: 0, 0.5)
            guard mine == turn else { return }
            room.stop()
            guard let name, let b = buffer(name, wide) else { return }
            loop(b)
            await ramp(room, to: level, 0.9)
        }
    }
    func level(_ v: Float) { Task { await ramp(room, to: v, 0.6) } }
    private func hit(_ n: AVAudioPlayerNode, _ name: String, _ v: Float, _ pan: Float = 0) {
        guard let b = buffer(name, common) else { return }
        wake(); n.pan = pan; n.volume = v; n.scheduleBuffer(b, at: nil, options: .interrupts); n.play()
    }
    /// side: -1 left, 0 ahead, 1 right.
    func ring(_ name: String, side: Float, _ v: Float = 1) { hit(ring, name, v, side * 0.85) }
    func line(_ name: String, _ v: Float = 1) { hit(line, name, v) }
    func fx(_ name: String, _ v: Float = 1, side: Float = 0) { hit(step, name, v, side * 0.6) }
    /// Somebody speaking. side: where they are, -1 left to 1 right; change it while they talk with `turn`. The room answers from all round (NAME_air), and stays where it is when the head turns.
    func speak(_ name: String, side: Float = 0, _ v: Float = 1, from: Double = 0, over: Bool = false) {
        if Date() < talks, !over { quieten() }                                                        // otherwise the last one is done, and its room may ring out
        speaker = 1 - speaker; said += 1; wake()
        let (n, air) = voices[speaker]
        guard cue(n, name, common, from) else { return }
        let both = cue(air, name + "_air", wide, from)
        turn(side, v); talks = Date() + (Self.url(name).flatMap { try? AVAudioFile(forReading: $0) }.map { Double($0.length) / $0.processingFormat.sampleRate } ?? 0) - from - 0.03
        guard both else { n.play(); return }
        n.prepare(withFrameCount: 8192); air.prepare(withFrameCount: 8192)
        let t = AVAudioTime(hostTime: mach_absolute_time() + AVAudioTime.hostTime(forSeconds: 0.02))
        n.play(at: t); air.play(at: t)
    }
    /// Voices are read as they play: kept in memory, all of them would be three hundred megabytes.
    private func cue(_ n: AVAudioPlayerNode, _ name: String, _ f: AVAudioFormat, _ from: Double) -> Bool {
        n.stop()
        guard let u = Self.url(name) else { return false }
        if let file = try? AVAudioFile(forReading: u), file.processingFormat.sampleRate == f.sampleRate, file.processingFormat.channelCount == f.channelCount {
            let a = AVAudioFramePosition(from * f.sampleRate)
            if a > 0, a < file.length - 480 { n.scheduleSegment(file, startingFrame: a, frameCount: AVAudioFrameCount(file.length - a), at: nil) } else { n.scheduleFile(file, at: nil) }
            return true
        }
        guard let b = buffer(name, f) else { return false }
        n.scheduleBuffer(b, at: nil); return true
    }
    /// Far away, less of a voice is the voice itself and more of it the street.
    func turn(_ side: Float, _ v: Float) { let (n, air) = voices[speaker]; n.pan = max(-1, min(1, side)); n.volume = v; air.volume = pow(v, 0.6) }
    /// Broken off, but not chopped off: thirty milliseconds, so that nothing clicks.
    func quieten() {
        let (n, air) = voices[speaker], mine = said
        talks = .distantPast
        guard n.isPlaying else { n.stop(); air.stop(); return }
        let a = n.volume, b = air.volume
        Task {
            for i in 1...6 { guard said <= mine + 1 else { return }; let k = 1 - Float(i) / 6; n.volume = a * k; air.volume = b * k; try? await Task.sleep(for: .milliseconds(5)) }
            guard said <= mine + 1 else { return }
            n.stop(); air.stop()
        }
    }
    /// Everything stands still, and goes on from there.
    func hold(_ on: Bool) { if !on { wake() }; for n in [voices[speaker].voice, voices[speaker].air, line, ring] { if on { n.pause() } else if engine.isRunning { n.play() } }; if on { pause() } }
    func hangUp() { line.stop(); ring.stop() }

    // The recording.
    var length: Double { Double(tapeFile.length) / tapeFile.processingFormat.sampleRate }
    func play(from t: Double, _ v: Float = 1) {
        wake(); tape.stop()
        let r = tapeFile.processingFormat.sampleRate, a = AVAudioFramePosition(max(0, min(t, length - 0.05)) * r)
        from = Double(a) / r
        tape.volume = v
        tape.scheduleSegment(tapeFile, startingFrame: a, frameCount: AVAudioFrameCount(tapeFile.length - a), at: nil)
        tape.play(); running = true
    }
    func pause() { if running { from = now; tape.stop(); running = false } }
    var now: Double {
        guard running, let n = tape.lastRenderTime, let p = tape.playerTime(forNodeTime: n) else { return from }
        return min(length, from + max(0, Double(p.sampleTime) / p.sampleRate))
    }
}
