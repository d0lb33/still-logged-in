import AVFoundation

/// Everything the test can make you hear: a place, the ring somewhere in it, the line in your ear, and Maya's recording.
@MainActor final class Ear {
    private let engine = AVAudioEngine()
    private let room = AVAudioPlayerNode(), ring = AVAudioPlayerNode(), line = AVAudioPlayerNode(), step = AVAudioPlayerNode(), tape = AVAudioPlayerNode(), voice = AVAudioPlayerNode()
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
        for n in [room, ring, line, step, tape, voice] { engine.attach(n) }
        engine.connect(room, to: engine.mainMixerNode, format: wide)
        for n in [ring, line, step, voice] { engine.connect(n, to: engine.mainMixerNode, format: common) }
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
    /// Somebody speaking. side: where they are, -1 left to 1 right; change it while they talk with `turn`.
    func speak(_ name: String, side: Float = 0, _ v: Float = 1) { hit(voice, name, v, side) }
    func turn(_ side: Float, _ v: Float) { voice.pan = max(-1, min(1, side)); voice.volume = v }
    func quieten() { voice.stop() }
    /// Everything stands still, and goes on from there.
    func hold(_ on: Bool) { for n in [voice, line, ring] { if on { n.pause() } else if engine.isRunning { n.play() } }; if on { pause() } }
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
