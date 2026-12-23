import Foundation

// Small parts for sound that is worked out while it plays. Nothing here allocates once it is made, so the audio thread may use all of it.

/// Random numbers for the audio thread.
struct Chance {
    var s: UInt32
    init(_ seed: UInt32) { s = seed == 0 ? 0x9E3779B9 : seed }
    @inline(__always) mutating func bits() -> UInt32 { s ^= s << 13; s ^= s >> 17; s ^= s << 5; return s }
    /// 0..<1
    @inline(__always) mutating func unit() -> Float { Float(bits() >> 8) * (1 / 16_777_216) }
    /// -1..<1, flat
    @inline(__always) mutating func both() -> Float { Float(Int32(bitPattern: bits())) * (1 / 2_147_483_648) }
    @inline(__always) mutating func from(_ a: Float, _ b: Float) -> Float { a + (b - a) * unit() }
    /// Bell shaped, one wide.
    mutating func bell() -> Float { sqrt(-2 * log(max(1e-7, unit()))) * cos(2 * .pi * unit()) }
    /// Seconds to the next of many things that happen `rate` times a second on the average.
    mutating func wait(_ rate: Float) -> Float { -log(max(1e-7, unit())) / max(1e-6, rate) }
}

/// Two poles and two zeros. a0 is 1.
struct Two {
    var b0: Float = 1, b1: Float = 0, b2: Float = 0, a1: Float = 0, a2: Float = 0, z1: Float = 0, z2: Float = 0
    static let sr: Float = 44100
    @inline(__always) mutating func run(_ x: Float) -> Float {
        let y = b0 * x + z1
        z1 = b1 * x - a1 * y + z2
        z2 = b2 * x - a2 * y
        return y
    }
    private init(_ b: (Float, Float, Float), _ a: (Float, Float, Float)) { b0 = b.0 / a.0; b1 = b.1 / a.0; b2 = b.2 / a.0; a1 = a.1 / a.0; a2 = a.2 / a.0 }
    init() {}
    mutating func take(_ o: Two) { b0 = o.b0; b1 = o.b1; b2 = o.b2; a1 = o.a1; a2 = o.a2 }
    private static func w(_ f: Float, _ q: Float) -> (Float, Float) { let w = 2 * .pi * min(f, sr * 0.47) / sr; return (cos(w), sin(w) / (2 * q)) }
    static func low(_ f: Float, _ q: Float = 0.707) -> Two { let (c, k) = w(f, q); return Two(((1 - c) / 2, 1 - c, (1 - c) / 2), (1 + k, -2 * c, 1 - k)) }
    static func high(_ f: Float, _ q: Float = 0.707) -> Two { let (c, k) = w(f, q); return Two(((1 + c) / 2, -1 - c, (1 + c) / 2), (1 + k, -2 * c, 1 - k)) }
    /// Loudest at f, where it is 1.
    static func band(_ f: Float, _ q: Float) -> Two { let (c, k) = w(f, q); return Two((k, 0, -k), (1 + k, -2 * c, 1 - k)) }
    static func peak(_ f: Float, _ q: Float, _ db: Float) -> Two { let (c, k) = w(f, q), g = pow(10, db / 40); return Two((1 + k * g, -2 * c, 1 - k * g), (1 + k / g, -2 * c, 1 - k / g)) }
    static func shelf(_ f: Float, _ db: Float) -> Two {     // above f
        let (c, _) = w(f, 0.707), a = pow(10, db / 40), s = sin(2 * .pi * f / sr) / 2 * sqrt(2), r = 2 * sqrt(a) * s
        return Two((a * ((a + 1) + (a - 1) * c + r), -2 * a * ((a - 1) + (a + 1) * c), a * ((a + 1) + (a - 1) * c - r)), ((a + 1) - (a - 1) * c + r, 2 * ((a - 1) - (a + 1) * c), (a + 1) - (a - 1) * c - r))
    }
}

/// A thing that rings: some notes that die away, struck by whatever is put in.
struct Ringing {
    private let n: Int, p: UnsafeMutablePointer<Float>       // a1, a2, gain, y1, y2 for each note
    /// notes: hertz, seconds until it is 60 dB down, strength.
    init(_ notes: [(Float, Float, Float)]) {
        n = notes.count
        p = .allocate(capacity: n * 5)
        for (i, m) in notes.enumerated() {
            let r = exp(-6.91 / (m.1 * Two.sr)), w = 2 * Float.pi * m.0 / Two.sr
            p[i * 5] = 2 * r * cos(w); p[i * 5 + 1] = -r * r; p[i * 5 + 2] = m.2 * sin(w); p[i * 5 + 3] = 0; p[i * 5 + 4] = 0
        }
    }
    func free() { p.deallocate() }
    @inline(__always) func run(_ x: Float) -> Float {
        var out: Float = 0, q = p
        for _ in 0..<n {
            let y = q[0] * q[3] + q[1] * q[4] + q[2] * x
            q[4] = q[3]; q[3] = y; out += y; q += 5
        }
        return out + 1e-20
    }
}

/// A length of pipe or air: what goes in comes out later.
struct Late {
    let p: UnsafeMutablePointer<Float>, mask: Int
    var w = 0
    init(_ most: Int) { var n = 16; while n < most + 4 { n *= 2 }; p = .allocate(capacity: n); p.initialize(repeating: 0, count: n); mask = n - 1 }
    func free() { p.deallocate() }
    @inline(__always) func at(_ d: Int) -> Float { p[(w - d) & mask] }
    @inline(__always) func at(_ d: Float) -> Float { let i = Int(d), f = d - Float(i); return at(i) * (1 - f) + at(i + 1) * f }
    @inline(__always) mutating func put(_ x: Float) { p[w & mask] = x; w &+= 1 }
}

/// A slow wandering between -1 and 1, never the same twice.
struct Drift {
    private var a: Float = 0, b: Float = 0, t: Float = 1, seconds: Float
    init(_ seconds: Float) { self.seconds = seconds }
    mutating func go(_ dt: Float, _ dice: inout Chance) -> Float {
        t += dt / seconds
        if t >= 1 { t = min(t - 1, 0.99); a = b; b = dice.both() }
        return a + (b - a) * t * t * (3 - 2 * t)
    }
}

/// Takes out what does not move: everything below about 15 Hz.
struct Centre {
    private var x: Float = 0, y: Float = 0
    @inline(__always) mutating func run(_ v: Float) -> Float { y = v - x + 0.99786 * y; x = v; if abs(y) < 1e-20 { y = 0 }; return y }
}
