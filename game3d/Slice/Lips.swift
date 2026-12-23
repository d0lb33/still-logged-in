import Foundation

/// How a face moves while it says a recorded line, made by tools/audio/lips.py. Times are seconds of the line's own sound:
/// a track begins `lead` before the sound does (the breath, the first shape) and ends a second after it.
struct Lips {
    private struct Track: Decodable { let n: Int, d: String }
    private struct File: Decodable { let fps: Double, lead: Double, unit: Float, channels: [String], top: [Float], idle: Track?, lines: [String: Track], guessed: [String]? }
    /// 56 shapes 0...1 named as in sam_kit, then headYaw, headPitch, headRoll (degrees: to his left, up, onto his left shoulder), meet (0...1, looking at Jules), breath (0...1).
    let channels: [String], fps: Double, lead: Double, guessed: [String]
    private let tracks: [String: [Float]], still: [Float]

    static let all = Bundle.main.url(forResource: "lips", withExtension: "json").flatMap { try? Lips(contentsOf: $0) }
    /// The shipped file, or a single line made by `lips.py one` (its line is called "line").
    init(contentsOf url: URL) throws {
        let f = try JSONDecoder().decode(File.self, from: Data(contentsOf: url)), wide = f.channels.count
        func open(_ t: Track) throws -> [Float] {
            guard let z = Data(base64Encoded: t.d) else { throw CocoaError(.fileReadCorruptFile) }
            let b = [UInt8](try (z as NSData).decompressed(using: .zlib) as Data); guard b.count == t.n * wide * 2 else { throw CocoaError(.fileReadCorruptFile) }
            var o = [Float](repeating: 0, count: t.n * wide)
            for c in 0..<wide { var v: Int32 = 0; let k = f.top[c] / f.unit; for i in 0..<t.n { let j = (c * t.n + i) * 2; v += Int32(Int16(bitPattern: UInt16(b[j]) | UInt16(b[j + 1]) << 8)); o[i * wide + c] = Float(v) * k } }
            return o
        }
        channels = f.channels; fps = f.fps; lead = f.lead; guessed = f.guessed ?? []; tracks = try f.lines.mapValues(open); still = try f.idle.map(open) ?? []
    }
    func index(_ name: String) -> Int? { channels.firstIndex(of: name) }
    /// When the face is done with a line, in the line's own seconds.
    func end(_ id: String) -> Double { tracks[id].map { Double($0.count / channels.count - 1) / fps - lead } ?? 0 }
    /// The face `t` seconds into the line. Good from -lead to end(id); outside that it holds.
    func pose(_ id: String, at t: Double) -> [Float] { tracks[id].map { read($0, (t + lead) * fps, loop: false) } ?? idle(at: t) }
    /// Listening. 24 seconds that end as they begin.
    func idle(at t: Double) -> [Float] { still.isEmpty ? [Float](repeating: 0, count: channels.count) : read(still, t * fps, loop: true) }
    /// A line being said: `zero` is when its sound starts, `cut` when it was broken off, on the same clock as `now`.
    struct Talk { var id: String, zero: Double, cut: Double?, from = 0.0 }
    /// The whole face at this moment: listening, gliding into the line and out of it again.
    func face(_ talk: Talk?, now: Double) -> [Float] {
        let calm = idle(at: now); guard let k = talk, tracks[k.id] != nil else { return calm }
        let u = now - k.zero, stop = k.cut.map { $0 - k.zero + 0.3 } ?? end(k.id), a = Float(max(0, min(1, (u - k.from + 0.35) / 0.3, (stop - u) / 0.4))), e = a * a * (3 - 2 * a)
        return e == 0 ? calm : zip(calm, pose(k.id, at: u)).map { $0 + ($1 - $0) * e }
    }

    private func read(_ a: [Float], _ at: Double, loop: Bool) -> [Float] {
        let w = channels.count, n = a.count / w, x = loop ? at - floor(at / Double(n)) * Double(n) : min(max(at, 0), Double(n - 1)), i = Int(x), f = Float(x - Double(i))
        func row(_ k: Int) -> Int { (loop ? (k + n) % n : min(max(k, 0), n - 1)) * w }
        let p = row(i - 1), q = row(i), r = row(i + 1), s = row(i + 2)
        return (0..<w).map { c in                                    // a smooth curve through the four nearest, never past the two it lies between
            let b = a[q + c], d = a[r + c], m = (d - a[p + c]) / 2, u = (a[s + c] - b) / 2, f2 = f * f, f3 = f2 * f
            return min(max(b * (2 * f3 - 3 * f2 + 1) + m * (f3 - 2 * f2 + f) + d * (3 * f2 - 2 * f3) + u * (f3 - f2), min(b, d)), max(b, d))
        }
    }
}
