import AVFoundation
import CoreAudio

/// Rain, the hum of the neon, wet footsteps and the switch.
final class Sound {
    private let engine = AVAudioEngine(), bed = AVAudioPlayerNode(), taps = AVAudioPlayerNode()
    private var hum: AVAudioSourceNode!
    private var rain: AVAudioPCMBuffer?, click: AVAudioPCMBuffer?, steps: [AVAudioPCMBuffer] = []
    private let format = AVAudioFormat(standardFormatWithSampleRate: 44100, channels: 1)!
    private final class Level { var goal: Float = 0, now: Float = 0, phase = 0.0 }
    private let level = Level()
    private var ready = false, wanted = false
    private var next = 0
    var on = true { didSet { engine.mainMixerNode.outputVolume = on ? 1 : 0 } }

    init() {
        rain = Self.read("rain", "mp3")
        click = Self.read("switch", "wav")
        steps = (0..<4).map { step(seed: UInt64($0 * 977 + 31)) }
        let level = level
        hum = AVAudioSourceNode(format: format) { _, _, count, list in
            let out = UnsafeMutableAudioBufferListPointer(list)[0].mData!.assumingMemoryBound(to: Float.self)
            for i in 0..<Int(count) {
                level.now += (level.goal - level.now) * 0.002
                level.phase += 120 / 44100
                if level.phase >= 1 { level.phase -= 1 }
                let a = Float(level.phase) * 2 * .pi
                out[i] = level.now * (sin(a) * 0.5 + sin(a * 2) * 0.32 + sin(a * 3) * 0.12 + sin(a * 5) * 0.09 + sin(a * 8) * 0.05)
            }
            return noErr
        }
        engine.attach(bed); engine.attach(taps); engine.attach(hum)
        if let rain { engine.connect(bed, to: engine.mainMixerNode, format: rain.format) }
        engine.connect(taps, to: engine.mainMixerNode, format: format)
        engine.connect(hum, to: engine.mainMixerNode, format: format)
        ready = true
        NotificationCenter.default.addObserver(forName: .AVAudioEngineConfigurationChange, object: engine, queue: .main) { [weak self] _ in self?.restart() }
        NotificationCenter.default.addObserver(forName: AVAudioSession.interruptionNotification, object: nil, queue: .main) { [weak self] n in
            if n.userInfo?[AVAudioSessionInterruptionTypeKey] as? UInt == AVAudioSession.InterruptionType.ended.rawValue { self?.restart() }
        }
    }

    private func restart() { if wanted { start() } }

    func start() {
        wanted = true
        try? AVAudioSession.sharedInstance().setCategory(.ambient, options: .mixWithOthers)   // obeys the silent switch
        try? AVAudioSession.sharedInstance().setActive(true)
        guard ready, (try? engine.start()) != nil else { return }
        bed.stop()
        if let rain { bed.scheduleBuffer(rain, at: nil, options: .loops); bed.play() }
        taps.play()
    }
    func stop() { wanted = false; bed.stop(); taps.stop(); engine.pause() }

    func mix(neon: Float, rain: Float, near: Float) {
        level.goal = 0.035 * neon * near
        bed.volume = 0.8 * rain
    }
    func footstep() { play(steps[next % steps.count], 0.35); next += 1 }
    func flick() { if let click { play(click, 0.7) } }
    private func play(_ b: AVAudioPCMBuffer, _ v: Float) {
        guard engine.isRunning, b.format == format else { return }
        taps.volume = v
        taps.scheduleBuffer(b, at: nil, options: .interrupts)
        taps.play()
    }

    /// Reads a file as one mono channel at 44.1 kHz.
    private static func read(_ name: String, _ kind: String) -> AVAudioPCMBuffer? {
        guard let u = Bundle.main.url(forResource: name, withExtension: kind), let f = try? AVAudioFile(forReading: u),
              let b = AVAudioPCMBuffer(pcmFormat: f.processingFormat, frameCapacity: AVAudioFrameCount(f.length)), (try? f.read(into: b)) != nil else { return nil }
        let mono = AVAudioFormat(standardFormatWithSampleRate: 44100, channels: 1)!
        if kind == "mp3" || b.format == mono { return b }
        guard let c = AVAudioConverter(from: b.format, to: mono),
              let o = AVAudioPCMBuffer(pcmFormat: mono, frameCapacity: AVAudioFrameCount(Double(b.frameLength) * 44100 / b.format.sampleRate) + 64) else { return nil }
        var fed = false
        var problem: NSError?
        c.convert(to: o, error: &problem) { _, state in
            if fed { state.pointee = .endOfStream; return nil }
            fed = true
            state.pointee = .haveData
            return b
        }
        return problem == nil ? o : nil
    }

    /// A shoe on wet asphalt: a soft thud and a short splash.
    private func step(seed: UInt64) -> AVAudioPCMBuffer {
        let n = 9000, b = AVAudioPCMBuffer(pcmFormat: format, frameCapacity: AVAudioFrameCount(n))!
        b.frameLength = AVAudioFrameCount(n)
        var x = seed &* 6364136223846793005 &+ 1442695040888963407, low: Float = 0, mid: Float = 0
        for i in 0..<n {
            x ^= x << 13; x ^= x >> 7; x ^= x << 17
            let w = Float(x % 65536) / 32768 - 1, t = Float(i) / 44100
            low += (w - low) * 0.03
            mid += (w - mid) * 0.35
            let splash = (mid - low) * (1 - exp(-t * 180)) * exp(-t * (26 + Float(seed % 9)))
            b.floatChannelData![0][i] = low * 3.2 * exp(-t * 55) + splash * 0.55
        }
        return b
    }
}
