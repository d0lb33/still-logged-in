import AVFoundation

/// Thunder, a new one for each flash. The lightning is a crooked line some kilometres long; every few metres of it give one short shock, and each arrives when its own distance says.
/// What lies side on cracks, what points at the ear mutters, what is far has lost its high notes on the way, and the hills send it back.
final class ThunderVoice {
    /// What the ear gets, worked out before it is needed: the middle, and the difference between the ears.
    final class Clap { let mid: UnsafeMutablePointer<Float>, side: UnsafeMutablePointer<Float>, n: Int; let metres: Float
        init(_ n: Int, _ metres: Float) { self.n = n; self.metres = metres; mid = .allocate(capacity: n); side = .allocate(capacity: n); mid.initialize(repeating: 0, count: n); side.initialize(repeating: 0, count: n) }
        deinit { mid.deallocate(); side.deallocate() } }

    /// Takes a while: call it away from the audio thread, at the flash. A direct hit has 0.3 s, the rest have seconds.
    static func make(metres: Float, seed: UInt32, crack: URL? = nil) -> Clap {
        var d = Chance(seed &* 2_654_435_761 | 1)
        let sr: Float = 44100, far = max(60, metres), seconds: Float = min(16, 7 + far / 700), n = Int(seconds * sr)
        // Lanes by how far a piece is: each loses its own high notes. Three decibels gone at these.
        let reach: [Float] = [250, 600, 1200, 2400, 4800, 99999], cut: [Float] = [14000, 8000, 3600, 1700, 900, 520]
        var lane = [[Float]](repeating: [Float](repeating: 0, count: n), count: 12)           // left and right of each
        struct Bit { var r: Float, az: Float, loud: Float, wide: Float }
        var bits: [Bit] = []
        func walk(_ from: SIMD3<Float>, _ way: SIMD3<Float>, _ step: Float, _ count: Int, _ bend: Float, _ loud: Float, _ wide: Float) -> [SIMD3<Float>] {
            func unit(_ v: SIMD3<Float>) -> SIMD3<Float> { v / max(1e-6, (v * v).sum().squareRoot()) }
            var p = from, w = unit(way), out = [p]; let aim = w; var burst: Float = 1, left = 0
            for _ in 0..<count {
                // Whole stretches of it lie straight across and speak at once: those are the claps in a long roll.
                if left == 0 { left = 8 + Int(d.unit() * 34); burst = exp(1.15 * d.bell()) }; left -= 1
                w = unit(w * 0.72 + aim * 0.28 + SIMD3(d.bell(), d.bell(), d.bell()) * bend)
                let q = p + w * step, m = (p + q) * 0.5, r = max(20, (m * m).sum().squareRoot())
                let along = (w * m).sum() / r, across = max(0, 1 - along * along)
                bits.append(Bit(r: r, az: atan2(m.x, m.y), loud: loud * burst * (0.22 + across * across.squareRoot()) / r * d.from(0.4, 1.6) * (d.unit() < 0.25 ? -1 : 1), wide: wide * d.from(0.7, 1.4)))
                p = q; out.append(p)
            }
            return out
        }
        let main = walk([0, far, 0], [d.from(-0.35, 0.35), d.from(-0.35, 0.35), 1], 4, 420, 0.42, 1, far < 900 ? 0.0028 : 0.0052)
        for _ in 0..<6 { _ = walk(main[40 + Int(d.unit() * 340)], [d.both(), d.both(), -0.5], 4, 50 + Int(d.unit() * 130), 0.45, 0.42, 0.0022) }
        // Near the ground small ones reach up to meet it. Close by, that is the tearing before the blow.
        for _ in 0..<(far < 900 ? 34 : 8) { let wide = 30 + 0.12 * far; _ = walk([d.both() * wide, far - d.unit() * wide, d.unit() * 60], [d.both(), d.both(), 1], 2, 16, 0.6, far < 900 ? 2.6 : far < 2600 ? 0.8 : 0.3, d.from(0.00025, 0.0009)) }
        for _ in 0..<4 { _ = walk(main.last!, [d.both(), d.from(-0.5, 1.4), d.from(-0.05, 0.15)], 7, 220 + Int(d.unit() * 320), 0.40, 0.62, 0.0068) }
        let first = bits.map(\.r).min()!
        for (late, big) in [(Float(0), Float(1)), (d.from(0.05, 0.12), d.from(0.3, 0.7)), (d.from(0.17, 0.34), d.from(0.15, 0.5))] {
            for b in bits {
                let at = Int(((b.r - first) / 343 + late + 0.004) * sr); guard at < n - 900 else { continue }
                let k = reach.firstIndex { b.r < $0 }!, w = max(12, Int(b.wide * (1 + b.r / 9000) * sr)), a = b.loud * big * first, s = sin(b.az) * 0.8, l = a * (1 - s), r = a * (1 + s)
                // One shock: up at once, down through nothing, back at once.
                for i in 0..<w { let u = Float(i) / Float(w), e = min(1, min(u, 1 - u) * 14), y = (1 - 2 * u) * e; lane[k * 2][at + i] += l * y; lane[k * 2 + 1][at + i] += r * y }
            }
        }
        var ears = ([Float](repeating: 0, count: n), [Float](repeating: 0, count: n))
        for k in 0..<6 { for c in 0..<2 {
            var a: Float = 0, b: Float = 0; let q = 1 - exp(-2 * .pi * cut[k] / sr), q2 = 1 - exp(-2 * .pi * min(16000, cut[k] * 4) / sr)
            for i in 0..<n { a += (lane[k * 2 + c][i] - a) * q; b += (a - b) * q2; if c == 0 { ears.0[i] += b } else { ears.1[i] += b } }
        } }
        lane = []
        // Houses first, then the hill and the far side of the harbour.
        let dry = ears
        for k in 0..<18 {
            let late = k < 6 ? d.from(0.04, 0.35) : d.from(0.35, 3.6), at = Int(late * sr), g = (k < 6 ? 0.30 : 0.36) * exp(-late * 0.62) * d.from(0.5, 1.2) * (d.unit() < 0.4 ? -1 : 1), pan = d.both() * 0.7
            let q = 1 - exp(-2 * .pi * (2600 / (1 + 1.6 * late)) / sr); var a: Float = 0
            for i in at..<n { a += ((dry.0[i - at] + dry.1[i - at]) * 0.5 - a) * q; ears.0[i] += g * a * (1 - pan); ears.1[i] += g * a * (1 + pan) }
        }
        // An ear pulls the loudest and the rolling together. A little of the bottom is folded up, or a telephone would keep silent about it.
        var top: Float = 1e-9; for i in 0..<n { top = max(top, abs(ears.0[i]), abs(ears.1[i])) }
        let out = Clap(n, metres); var env: Float = 0, peak: Float = 1e-9
        var lows = (Two.low(150, 0.7), Two.low(150, 0.7)), folds = (Two.band(620, 0.5), Two.band(620, 0.5)), rumble = (Two.high(30), Two.high(30)), fold2 = (Two.high(260), Two.high(260))
        for i in 0..<n {
            var a = ears.0[i] / top, b = ears.1[i] / top; let m = max(abs(a), abs(b))
            env += (m - env) * (m > env ? 0.02 : 0.00012)
            let g = 1 / pow(env + 0.012, 0.40); a *= g; b *= g
            let x = lows.0.run(a), y = lows.1.run(b)
            a = rumble.0.run(a) + 1.35 * fold2.0.run(folds.0.run(tanh(6 * x))); b = rumble.1.run(b) + 1.35 * fold2.1.run(folds.1.run(tanh(6 * y)))
            let away = min(1, Float(n - i) / (sr * 3)); a *= away; b *= away
            out.mid[i] = (a + b) * 0.5; out.side[i] = (b - a) * 0.5; peak = max(peak, abs(a), abs(b))
        }
        let g = 0.85 / peak; for i in 0..<n { out.mid[i] *= g; out.side[i] *= g }
        if let crack { tear(crack, into: out, &d) }
        return out
    }

    /// Close by, the sharp crack of a finished one on top: only what is above the rolling, and only its first moments.
    private static func tear(_ u: URL, into c: Clap, _ d: inout Chance) {
        guard let f = try? AVAudioFile(forReading: u), let b = AVAudioPCMBuffer(pcmFormat: f.processingFormat, frameCapacity: 66150), (try? f.read(into: b, frameCount: 66150)) != nil, let x = b.floatChannelData else { return }
        let n = min(Int(b.frameLength), c.n); guard n > 100 else { return }
        var hi = Two.high(600, 0.6), top: Float = 1e-6; for i in 0..<n { top = max(top, abs(x[0][i])) }
        let pan = d.both() * 0.25
        for i in 0..<n { let t = Float(i) / 44100, y = hi.run(x[0][i] / top) * 1.5 * exp(-max(0, t - 0.35) * 2.4), v = c.mid[i] * 0.72 + y; c.mid[i] = v / (1 + 0.35 * abs(v)); c.side[i] = c.side[i] * 0.72 + y * pan }
    }

    // MARK: Playing

    private struct Slot { var clap: Unmanaged<Clap>?, at = 0, gain: Float = 0, bearing: Float = 0, fade: Float = 1 }
    private let slots = UnsafeMutablePointer<Slot>.allocate(capacity: 3), lock = UnsafeMutablePointer<os_unfair_lock>.allocate(capacity: 1)
    private var waiting: (clap: Unmanaged<Clap>, gain: Float, bearing: Float)?, done: [Unmanaged<Clap>] = []
    private var yawNow: Float = 0, yawTo: Float = 0, hushed: Float = 0, hushTo: Float = 0, lid: Float = 1, lidTo: Float = 1, dull = (Float(0), Float(0))
    init() { slots.initialize(repeating: Slot(), count: 3); lock.initialize(to: os_unfair_lock()); done.reserveCapacity(8) }
    deinit { for i in 0..<3 { slots[i].clap?.release() }; waiting?.clap.release(); done.forEach { $0.release() }; slots.deallocate(); lock.deallocate() }

    /// The sound arrives. gain 0...1, bearing in the world, radians clockwise from +Y. Not from the audio thread.
    func play(_ c: Clap, gain: Float, bearing: Float) {
        let p = Unmanaged.passRetained(c); os_unfair_lock_lock(lock); let old = waiting; waiting = (p, gain, bearing); let used = done; done.removeAll(keepingCapacity: true); os_unfair_lock_unlock(lock)
        old?.clap.release(); used.forEach { $0.release() }
    }
    /// yaw of the listener; quiet: somebody speaks, so what still rolls is gone in 0.8 s; shut: 0 outside, 1 behind closed doors.
    func update(yaw: Float, quiet: Bool, shut: Float) { os_unfair_lock_lock(lock); yawTo = yaw; hushTo = quiet ? 1 : 0; lidTo = 1 - 0.93 * shut; os_unfair_lock_unlock(lock) }

    func run(_ l: UnsafeMutablePointer<Float>, _ r: UnsafeMutablePointer<Float>, _ m: Int) {
        if os_unfair_lock_trylock(lock) {
            if let w = waiting, let i = (0..<3).first(where: { slots[$0].clap == nil }) { slots[i] = Slot(clap: w.clap, at: 0, gain: w.gain, bearing: w.bearing); waiting = nil }
            yawNow = yawTo; hushed = hushTo; for i in 0..<3 where slots[i].fade <= 0 { if let c = slots[i].clap, done.count < 8 { done.append(c); slots[i].clap = nil } }
            os_unfair_lock_unlock(lock)
        }
        for i in 0..<m { l[i] = 0; r[i] = 0 }
        lid += (lidTo - lid) * 0.05; let q = lid * lid * 0.9 + 0.03
        for k in 0..<3 {
            guard let c = slots[k].clap?.takeUnretainedValue(), slots[k].fade > 0 else { continue }
            let turn = slots[k].bearing - yawNow, p = sin(turn) * 0.45, w = cos(turn), g = slots[k].gain, drop: Float = hushed > 0 ? 1 / (0.8 * 44100) : 0
            var at = slots[k].at, f = slots[k].fade
            for i in 0..<m where at < c.n { let a = c.mid[at] * g * f, s = c.side[at] * g * f * w; l[i] += a * (1 - p) - s; r[i] += a * (1 + p) + s; at += 1; f = max(0, f - drop) }
            slots[k].at = at; slots[k].fade = at >= c.n ? 0 : f
        }
        let keep = 0.35 + 0.65 * lid
        for i in 0..<m { dull.0 += (l[i] - dull.0) * q; dull.1 += (r[i] - dull.1) * q; l[i] = dull.0 * keep; r[i] = dull.1 * keep }
    }
}
