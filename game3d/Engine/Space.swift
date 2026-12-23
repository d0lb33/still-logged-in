import Foundation

/// What a place does to a sound in it: the first few walls, then the rest of the room running together. One for everybody; eight lines, nothing loaded.
final class Space {
    struct Place { var size: Float, long: Float, dark: Float, first: Float, wet: Float }        // metres, seconds to fade by 60 dB, hertz above which it is swallowed, first walls 0...1, the tail 0...1
    static let places: [String: Place] = [
        "street": Place(size: 13, long: 0.9, dark: 2400, first: 0.20, wet: 0.045), "alley": Place(size: 4.5, long: 1.2, dark: 3000, first: 0.38, wet: 0.11), "open": Place(size: 25, long: 0.7, dark: 1600, first: 0.05, wet: 0.012),
        "hall": Place(size: 11, long: 1.7, dark: 3200, first: 0.24, wet: 0.17), "room": Place(size: 4, long: 0.38, dark: 3600, first: 0.30, wet: 0.10), "stairs": Place(size: 3.2, long: 1.35, dark: 4200, first: 0.42, wet: 0.20),
        "house": Place(size: 17, long: 1.25, dark: 1800, first: 0.16, wet: 0.15), "car": Place(size: 1.3, long: 0.09, dark: 2200, first: 0.30, wet: 0.05)]
    var place = places["street"]! { didSet { fresh = true } }
    private var fresh = true, now = places["street"]!, lines: [Late] = (0..<8).map { _ in Late(4096) }, early = Late(8192), lows = [Float](repeating: 0, count: 8), g = [Float](repeating: 0, count: 8), d = [Int](repeating: 500, count: 8), damp: Float = 0.3, taps: [(Int, Float, Float)] = Array(repeating: (100, 0, 0), count: 6), fade: Float = 1
    private let ratio: [Float] = [1, 1.127, 1.271, 1.433, 1.583, 1.747, 1.913, 2.111]
    deinit { lines.forEach { $0.free() }; early.free() }
    private func set() {
        now = place
        for k in 0..<8 { d[k] = min(4000, Int(now.size * 0.62 * ratio[k] / 343 * 44100) + 23 + k * 7); g[k] = pow(10, -3 * Float(d[k]) / 44100 / now.long) }
        damp = 1 - exp(-2 * .pi * now.dark / 44100)
        let far: [Float] = [0.42, 0.61, 0.88, 1.17, 1.55, 2.05], side: [Float] = [-0.8, 0.7, 0.2, -0.5, 0.9, -0.3]
        for k in 0..<6 { let e = now.first * (0.95 - 0.12 * Float(k)); taps[k] = (min(8000, Int(now.size * far[k] / 343 * 44100)), e * (1 - side[k]) * 0.5 * (k % 2 == 0 ? 1 : -1), e * (1 + side[k]) * 0.5) }
    }
    /// Adds the place to l and r; `x` is what sounds in it.
    func run(_ x: UnsafePointer<Float>, _ l: UnsafeMutablePointer<Float>, _ r: UnsafeMutablePointer<Float>, _ n: Int) {
        for i in 0..<n {
            if fresh { fade -= 1 / 900; if fade <= 0 { set(); fresh = false; fade = 0 } } else if fade < 1 { fade = min(1, fade + 1 / 900) }     // the tail goes down before the room changes
            early.put(x[i])
            var a: Float = 0, b: Float = 0
            for k in 0..<6 { let e = early.at(taps[k].0); a += e * taps[k].1; b += e * taps[k].2 }
            var sum: Float = 0
            for k in 0..<8 { lows[k] += (lines[k].at(d[k]) - lows[k]) * damp; sum += lows[k] }
            sum *= 0.25
            for k in 0..<8 { lines[k].put(x[i] * (k % 2 == 0 ? 0.35 : -0.35) + (lows[k] - sum) * g[k] + 1e-20) }
            l[i] += fade * (a + now.wet * 3 * (lows[0] - lows[2] + lows[4] - lows[6])); r[i] += fade * (b + now.wet * 3 * (lows[1] - lows[3] + lows[5] - lows[7]))
        }
    }
}
