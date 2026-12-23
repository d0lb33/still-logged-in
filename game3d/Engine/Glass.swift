import Foundation
import Metal
import simd

/// What the glass has to say for itself: a blade starts, turns, or a big run of water lets go.
enum GlassEvent {
    case start(blade: Int)                              // leaves its rest or its far end
    case turn(blade: Int, water: Float)                 // stops at the end of a stroke; water: 0...1, how much it was pushing
    case run(at: V3, size: Float)                       // a heavy run sets off; at: in the car's own space, size 0...1
}

/// Water on one sheet of glass, in the sheet's own flat coordinates: millimetres, x along it, y up it, from its lower left corner.
/// Every drop you can point at is a drop here, with its own volume. The fine spray too small for that lives in a picture on the chip.
final class Pane {
    typealias P2 = SIMD2<Float>
    struct Drop { var at = P2(), go = P2(), r: Float = 1, seed: Float = 0, age: Float = 9, spill: Float = 0, long: Float = 0, dead = false, runs = false }
    /// kind 0: a fine drop is left; 1: something ran from `at` to `to` and took everything with it.
    struct Splat { var at = P2(), to = P2(), r: Float = 1, kind: Float = 0, seed: Float = 0, spare: Float = 0 }
    struct Bead { var at = P2(), go = P2(), r: Float = 1, seed: Float = 0, age: Float = 0, long: Float = 0 }
    static let bins = 40
    /// One wiper. The water it pushes is kept by the centimetre along its rubber, in cubic millimetres.
    struct Blade {
        var heel = P2(), tip = P2(), heel0 = P2(), tip0 = P2()     // now, and at the last picture
        var water = [Float](repeating: 0, count: Pane.bins)
        var side: Float = 1, swing: Float = 0, peak: Float = 0, moving = false
        var seen = false, last = [Float](repeating: 6, count: 32)  // seconds since each direction was last wiped
        var worn: [(at: Float, wide: Float)] = []
    }
    struct Wipe { var a0 = P2(), b0 = P2(), a1 = P2(), b1 = P2(), worn = V4(-99, 1, -99, 1), more = V4() }

    let o: V3, u: V3, v: V3, n: V3, size: P2                       // the lower left corner and the ways of the sheet, in the model
    let node: Int, lo: V3, hi: V3, wraps: Bool
    private(set) var drops: [Drop] = []
    var blades: [Blade] = []
    var splats: [Splat] = [], wipes: [Wipe] = []
    var limit = 6000
    var heard: ((GlassEvent) -> Void)?
    private var edge: [(Float, Float)] = []                        // how far the glass goes to either side, by height
    private var head: [Int32], next: [Int32] = [], cols: Int, rows: Int
    private var rng: Dice, debt = P2()
    private let grip: [Float]                                      // no glass is equally clean everywhere
    static let cell: Float = 12, solid: Float = 0.68               // a drop of radius r holds 0.68 r^3

    struct Dice { var state: UInt64
        mutating func unit() -> Float { state ^= state << 13; state ^= state >> 7; state ^= state << 17; return Float(state >> 40) / Float(1 << 24) } }

    init(o: V3, u: V3, v: V3, n: V3, size: P2, node: Int = 0, lo: V3 = .zero, hi: V3 = .zero, wraps: Bool = false, edge: [(Float, Float)] = [], seed: UInt64 = 1) {
        (self.o, self.u, self.v, self.n, self.size, self.node, self.lo, self.hi, self.wraps, self.edge) = (o, u, v, n, size, node, lo, hi, wraps, edge)
        cols = max(1, Int((size.x / Self.cell).rounded(.up))); rows = max(1, Int((size.y / Self.cell).rounded(.up)))
        head = [Int32](repeating: -1, count: cols * rows)
        var r = Dice(state: (seed &* 0x2545F4914F6CDD1D) | 1)
        grip = (0..<4096).map { _ in 0.65 + 1.35 * r.unit() * r.unit() }
        rng = r
    }
    private func unit() -> Float { rng.unit() }

    func flat(_ p: V3) -> P2 { let d = p - o; return P2(simd_dot(d, u), simd_dot(d, v)) * 1000 }
    func place(_ p: P2) -> V3 { o + (u * p.x + v * p.y) * 0.001 }
    private func on(_ p: P2) -> Bool {
        if wraps { return true }
        guard p.y > 0, p.y < size.y, p.x > 0, p.x < size.x else { return false }
        guard !edge.isEmpty else { return true }
        let e = edge[min(edge.count - 1, Int(p.y / size.y * Float(edge.count)))]
        return p.x > e.0 && p.x < e.1
    }
    private func slot(_ p: P2) -> Int { min(rows - 1, max(0, Int(p.y / Self.cell))) * cols + min(cols - 1, max(0, Int(p.x / Self.cell))) }
    private static func smooth(_ a: Float, _ b: Float, _ x: Float) -> Float { let t = simd_clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t) }

    /// pull: what draws the water along the glass, m/s2: its weight and the car's own starting, stopping and turning. wind: air along the glass, m/s.
    /// hits: how hard it rains on this sheet, 1 = a downpour with the car standing still.
    func step(_ dt: Float, pull: P2, wind: P2, hits: Float) {
        grid()
        rain(dt, hits)
        run(dt, pull, wind, hits)
        drops.removeAll { $0.dead }
    }
    /// The blades go from where they were to where they are now, over the whole of this picture's time.
    func wipe(_ dt: Float, hits: Float) {
        guard dt > 0, !blades.isEmpty else { return }
        for k in blades.indices { wipe(k, dt, hits) }
        drops.removeAll { $0.dead }
    }

    private func grid() {
        for i in head.indices { head[i] = -1 }
        if next.count < drops.count + 512 { next = [Int32](repeating: -1, count: drops.count + 2048) }
        for i in drops.indices { let c = slot(drops[i].at); next[i] = head[c]; head[c] = Int32(i) }
    }

    // MARK: rain

    private func rain(_ dt: Float, _ hits: Float) {
        let area = size.x * size.y * 1e-6
        debt += P2(900, 270) * area * hits * dt
        debt = simd_min(debt, P2(1400, 400))
        while debt.x > 1 {
            debt.x -= 1
            let p = P2(unit() * size.x, unit() * size.y), a = unit()
            if on(p) { splats.append(Splat(at: p, to: p, r: 0.45 + 0.85 * a * a, kind: 0, seed: unit())) }
        }
        while debt.y > 1 {
            debt.y -= 1
            let p = P2(unit() * size.x, unit() * size.y)
            guard on(p) else { continue }
            land(p, min(5.2, 1.45 - 1.10 * log(max(1e-4, unit()))))
        }
    }
    private func land(_ p: P2, _ r: Float) {
        // what it hits, it joins
        var hit = -1, best: Float = 1e9
        around(p, r + 4) { j in let q = drops[j], d = simd_distance(q.at, p); if !q.dead, d < (q.r + r) * 0.8, d < best { best = d; hit = j } }
        if hit >= 0 { join(hit, p, r); return }
        guard drops.count < limit else { return }
        drops.append(Drop(at: p, r: r, seed: unit(), age: 0))
        let i = drops.count - 1, c = slot(p)
        if next.count <= i { next += [Int32](repeating: -1, count: 1024) }
        next[i] = head[c]; head[c] = Int32(i)
    }
    private func join(_ i: Int, _ p: P2, _ r: Float) {
        let a = drops[i].r, m = a * a * a, k = r * r * r, all = m + k
        drops[i].at = (drops[i].at * m + p * k) / all
        drops[i].go *= m / all
        drops[i].r = min(9, cbrt(all))
        drops[i].age = min(drops[i].age, 0.03)
    }
    @inline(__always) private func around(_ p: P2, _ far: Float, _ f: (Int) -> Void) {
        let x0 = max(0, Int((p.x - far) / Self.cell)), x1 = min(cols - 1, Int((p.x + far) / Self.cell)), y0 = max(0, Int((p.y - far) / Self.cell)), y1 = min(rows - 1, Int((p.y + far) / Self.cell))
        guard x0 <= x1, y0 <= y1 else { return }
        for y in y0...y1 { for x in x0...x1 { var j = head[y * cols + x]; while j >= 0 { f(Int(j)); j = next[Int(j)] } } }
    }

    // MARK: running

    private func run(_ dt: Float, _ pull: P2, _ wind: P2, _ hits: Float) {
        let gust = simd_length(wind), blow = gust > 0.1 ? wind * gust * 0.105 : P2(), part = blades.isEmpty ? 0 : gust * gust * 0.05, gain = 0.030 * hits * dt
        var extra: [Drop] = []
        for i in drops.indices where !drops[i].dead {
            var d = drops[i]
            d.age += dt
            d.r += gain * min(1, 2.4 / d.r)                         // fine rain falls on it as well
            // the wind parts round the middle of the screen
            let a = pull + (blow + P2(part * (d.at.x / size.x - 0.5), 0)) / d.r
            let force = simd_length(a), c = Int(d.at.x * 0.07) &* 31 &+ Int(d.at.y * 0.07) &* 197, hold = 78 * grip[c & 4095] / (d.r * d.r)
            if d.runs ? force < hold * 0.5 : force < hold {
                d.runs = false
                d.go = .zero
                d.long *= exp(-dt * 5)
                drops[i] = d
                continue
            }
            if !d.runs { d.runs = true; if d.r > 6 { heard?(.run(at: place(d.at), size: min(1, d.r / 9))) } }
            // down the pull, wandering where the glass is less clean
            let speed = min(1100, (force - hold * 0.5) * 5.2 * d.r), w = 0.55 * sin(d.at.y * 0.061 + d.seed * 40) + 0.40 * sin(d.at.y * 0.17 + d.at.x * 0.11 + d.seed * 90)
            let way = a / max(force, 1e-4), side = P2(-way.y, way.x)
            let want = simd_normalize(way + side * w * 0.8 * (1 - 0.6 * Self.smooth(150, 700, speed))) * speed
            d.go += (want - d.go) * min(1, dt * 9)
            let from = d.at
            d.at += d.go * dt
            let gone = simd_distance(from, d.at)
            d.long += (min(2.4, 0.5 + simd_length(d.go) * 0.006) - d.long) * min(1, dt * 8)
            if wraps {
                let w = P2(d.at.x - floor(d.at.x / size.x) * size.x, d.at.y - floor(d.at.y / size.y) * size.y)
                if w != d.at { d.at = w; drops[i] = d; continue }
            } else if !on(d.at) { d.dead = true; drops[i] = d; continue }
            splats.append(Splat(at: from, to: d.at, r: d.r * 0.92, kind: 1, seed: d.seed))
            // what it leaves behind: a broken thread of small beads
            d.spill += gone
            var m = d.r * d.r * d.r
            while d.spill > 0 {
                let k = unit(), s = 0.45 + 0.55 * unit()
                d.spill -= 2.2 + 7 * k * k
                let p = from + (d.at - from) * unit() - way * d.r * 0.9 + side * (unit() - 0.5) * d.r * 0.7
                if unit() < 0.16, d.r > 2.4 { let r = 0.9 + 0.8 * unit(); m -= r * r * r; extra.append(Drop(at: p, r: r, seed: unit(), age: 1)) }
                else { m -= s * s * s * 0.6; splats.append(Splat(at: p, to: p, r: s, kind: 0, seed: unit())) }
            }
            d.r = cbrt(max(0.7, m))
            // and what it meets, it eats
            let ahead = d.at + d.go * 0.004
            around(ahead, d.r + 6) { j in
                guard j != i, !drops[j].dead else { return }
                let q = drops[j]
                guard simd_distance(q.at, ahead) < (q.r + d.r) * 0.86 else { return }
                let a = d.r * d.r * d.r, b = q.r * q.r * q.r
                d.go = (d.go * a + q.go * b) / (a + b)
                d.at += (q.at - d.at) * (b / (a + b)) * 0.5
                d.r = min(9, cbrt(a + b))
                drops[j].dead = true
            }
            drops[i] = d
        }
        if drops.count < limit { drops += extra.filter { on($0.at) } }
    }

    // MARK: the wiper

    private func wipe(_ k: Int, _ dt: Float, _ hits: Float) {
        var b = blades[k]
        defer { b.heel0 = b.heel; b.tip0 = b.tip; b.seen = true; blades[k] = b }
        let line = b.tip - b.heel, long = simd_length(line)
        guard b.seen, long > 1 else { return }
        let along = line / long, was = simd_normalize(b.tip0 - b.heel0)
        let turn = atan2(was.x * along.y - was.y * along.x, simd_dot(was, along)), rate = turn / dt
        let across = P2(-along.y, along.x), n = Self.bins, each = long / Float(n)
        for i in b.last.indices { b.last[i] += dt }
        b.swing = rate
        if abs(rate) > 0.25 {
            let s: Float = rate > 0 ? 1 : -1
            if !b.moving || s != b.side {
                if b.moving { drain(&b, k) }
                if s != b.side { for j in b.water.indices { b.water[j] = 0 } }
                b.moving = true; b.side = s; b.peak = 0
                heard?(.start(blade: k))
            }
            b.peak = max(b.peak, abs(rate))
        } else if b.moving { drain(&b, k); b.moving = false }
        let front = across * b.side

        // the fine spray it takes with it, by how long that had to gather
        if abs(turn) > 1e-5 {
            let q = atan2(along.y, along.x) / .pi * 16 + 16, i = min(31, max(0, Int(q))), thick = 0.0060 + 0.0085 * hits * min(b.last[i], 5)
            b.last[i] = 0
            for j in 0..<n { let s = (Float(j) + 0.5) * each; b.water[j] += abs(turn) * s * each * thick }
            wipes.append(Wipe(a0: b.heel0 - was * 3, b0: b.tip0 + was * 1.5, a1: b.heel - along * 3, b1: b.tip + along * 1.5,
                              worn: b.worn.count > 1 ? V4(b.worn[0].at * long, b.worn[0].wide, b.worn[1].at * long, b.worn[1].wide) : V4(-99, 1, -99, 1), more: V4(long, Float(k), abs(rate), b.side)))
        }
        // every drop it has gone over, or is pushing into
        let mid = (b.heel + b.tip) * 0.5, reach = long * 0.5 + simd_distance(b.tip, b.tip0) + 34, across0 = P2(-was.y, was.x) * b.side
        for i in drops.indices {
            let p = drops[i].at
            if simd_distance_squared(p, mid) > reach * reach { continue }
            let q = p - b.heel, s = simd_dot(q, along), d1 = simd_dot(q, front)
            guard s > -3, s < long + 1.5 else { continue }
            let j = min(n - 1, max(0, Int(s / each))), wide = Self.width(b.water[j] / each), r = drops[i].r
            if b.moving {
                guard simd_dot(p - b.heel0, across0) > -2.5, d1 < wide * 0.7 + r * 0.5 else { continue }
                if d1 < 0, b.worn.contains(where: { abs(s - $0.at * long) < $0.wide }) { drops[i].r = min(r, 1.5); drops[i].runs = false; continue }
            } else {                                                  // at rest it is a dam
                guard drops[i].runs, d1 > -4, d1 < wide * 0.7 + r else { continue }
            }
            b.water[j] += Self.solid * r * r * r
            drops[i].dead = true
        }
        // the water moves out along the rubber, evens out, and leaves at the tip
        let out = min(0.5, abs(rate) * dt * 4.2)
        var tipped: Float = 0
        for j in stride(from: n - 1, through: 0, by: -1) { let m = b.water[j] * out * Float(j + 4) / Float(n); b.water[j] -= m; if j == n - 1 { tipped = m * 0.35; b.water[j] += m * 0.65 } else { b.water[j + 1] += m } }
        var even = b.water
        for j in 1..<n - 1 { even[j] += (b.water[j - 1] + b.water[j + 1] - 2 * b.water[j]) * 0.18 }
        even[0] += (b.water[1] - b.water[0]) * 0.18; even[n - 1] += (b.water[n - 2] - b.water[n - 1]) * 0.18
        b.water = even
        if b.moving {
            while tipped > 2, drops.count < limit {
                let r = min(cbrt(tipped / Self.solid), 1.6 + 2.6 * unit())
                tipped -= Self.solid * r * r * r
                let p = b.tip0 + (b.tip - b.tip0) * unit() + along * (2 + r + 5 * unit())
                if on(p) { drops.append(Drop(at: p, go: front * abs(rate) * long * 0.12 + along * 60, r: r, seed: unit(), age: 0.05, runs: true)) }
            }
            b.water[n - 1] += tipped
        } else {
            for j in 0..<n where b.water[j] > 7 * each { b.water[j] -= (b.water[j] - 7 * each) * min(1, dt * 3) }    // it runs out past the ends
        }
    }
    /// How far a heap of water of this section (mm2) reaches in front of the rubber.
    static func width(_ a: Float) -> Float { a <= 0 ? 0 : min(40, 4.4 * sqrt(a)) }

    /// The end of a stroke: the heap has nothing behind it any more, and runs.
    private func drain(_ b: inout Blade, _ k: Int) {
        let line = b.tip - b.heel, long = simd_length(line), along = line / long, front = P2(-along.y, along.x) * b.side, each = long / Float(Self.bins)
        let all = b.water.reduce(0, +)
        heard?(.turn(blade: k, water: min(1, all / 9000)))
        var held: Float = 0
        for j in b.water.indices {
            held += b.water[j]; b.water[j] = 0
            while held > 14 {
                let want = 2.2 + 4.6 * unit() * unit() + 1.2 * unit(), r = min(want, cbrt(held / Self.solid))
                if r < want, j < Self.bins - 1, unit() < 0.7 { break }
                held -= Self.solid * r * r * r
                let p = b.heel + along * (Float(j) + unit()) * each + front * (r * 0.6 + 2 + 7 * unit())
                if on(p), drops.count < limit { drops.append(Drop(at: p, go: front * (90 + 160 * unit()), r: r, seed: unit(), age: 0.05, runs: true)) }
            }
        }
        if all > 2500 { heard?(.run(at: place(b.heel + line * 0.6), size: min(1, all / 9000))) }
    }

    /// As it would be after standing in the rain for a while.
    func soak(_ seconds: Float, pull: P2, hits: Float) {
        for _ in 0..<Int(seconds * 15) { step(1 / 15, pull: pull, wind: .zero, hits: hits); splats.removeAll(keepingCapacity: true) }
    }
}

/// The car's windows, and one endless sheet of wet glass for everybody else's.
final class Glass {
    static let most = 6
    /// Mirrors GlassSheet and GlassU in City.metal and Glass.metal.
    struct SheetU { var o = V4(), u = V4(), v = V4(), n = V4() }
    struct GlassU {
        var sheet: (SheetU, SheetU, SheetU, SheetU, SheetU, SheetU) = (.init(), .init(), .init(), .init(), .init(), .init())
        var blade: (V4, V4) = (.zero, .zero)                   // heel and tip in millimetres on sheet 0
        var moved = V4()                                       // how far each has turned since the last picture, radians
        var info = V4()                                        // sheets, whether there is a picture of the scene, mist, 1 = the lighter step
        var lamp: (V4, V4, V4, V4, V4, V4, V4, V4, V4, V4) = (.zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero)
        var glow: (V4, V4, V4, V4, V4, V4, V4, V4, V4, V4) = (.zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero)
    }
    private struct StepU { var size = V4(), info = V4() }      // millimetres, pixels; film lost, first time, seconds, drops

    private final class Wet {                                  // a pane and its pictures
        let pane: Pane, per: Float
        var fine: MTLTexture!, look: MTLTexture!, beads: [MTLBuffer] = [], fresh = true, lost: Float = 0, owed: Float = 0, seen = true
        init(_ p: Pane, _ d: MTLDevice, _ texels: Float) {
            (pane, per) = (p, texels)
            size(d, 1)
            for _ in 0..<3 { beads.append(d.makeBuffer(length: (p.limit + 200) * 32 + 4200 * 32 + 1024, options: .storageModeShared)!) }
        }
        func size(_ d: MTLDevice, _ k: Float) {
            let p = pane, per = per * k
            fresh = true
            let t = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .rgba8Snorm, width: Int(p.size.x * per) & ~7, height: Int(p.size.y * per) & ~7, mipmapped: false)
            t.usage = [.renderTarget, .shaderRead]; t.storageMode = .private
            fine = d.makeTexture(descriptor: t)!
            t.mipmapLevelCount = 6
            look = d.makeTexture(descriptor: t)!
        }
    }

    var heard: ((GlassEvent) -> Void)?
    /// How misted the inside is at its edges, 0...1. The heater keeps the middle clear.
    var mist: Float = 0.45
    /// Nothing is worked out or shown: dry glass.
    var resting = false
    /// Whether anybody else's wet windows are about.
    var others = true
    /// 0: the best there is. 1: for a warm or an older phone: coarser pictures, the side windows at half the rate, no smear behind the blade. The drops and the blades are the same.
    var ease = 0 { didSet { if ease != oldValue { for w in car + [any] { w.size(device, ease > 0 ? 0.7 : 1) } } } }
    private(set) var u = GlassU()
    let grime: MTLTexture
    private let device: MTLDevice, pattern: MTLTexture
    private var states: [String: MTLRenderPipelineState] = [:]
    private var car: [Wet] = [], any: Wet, blank: MTLTexture
    private var scene: MTLTexture?, known = 0
    private var count_ = 0, turn = 0, clock: Float = -1, stood = V3()
    private var rest: [(node: String, heel: V3, tip: V3)] = [], of = ""
    private var at = V3(), speed = V3(), push = V3(), still = true
    private(set) var spent: Double = 0                          // seconds of the processor, last picture
    var count: Int { car.first?.pane.drops.count ?? 0 }

    /// Nil when the library was built without Glass.metal.
    init?(device: MTLDevice, library: MTLLibrary, hdr: MTLPixelFormat) {
        guard library.makeFunction(name: "glassFineFragment") != nil else { return nil }
        self.device = device
        var made: [String: MTLRenderPipelineState] = [:]
        for (name, v, f, look, blend) in [("fine", "fullVertex", "glassFineFragment", false, false), ("splat", "glassSplatVertex", "glassSplatFragment", false, false), ("wipe", "glassWipeVertex", "glassWipeFragment", false, false),
                                          ("copy", "fullVertex", "glassCopyFragment", true, false), ("bead", "glassBeadVertex", "glassBeadFragment", true, true), ("heap", "glassHeapVertex", "glassHeapFragment", true, true)] {
            let d = MTLRenderPipelineDescriptor()
            d.label = "glass " + name
            d.vertexFunction = library.makeFunction(name: v); d.fragmentFunction = library.makeFunction(name: f)
            d.colorAttachments[0].pixelFormat = .rgba8Snorm; d.colorAttachments[1].pixelFormat = .rgba8Snorm
            d.colorAttachments[look ? 0 : 1].writeMask = []
            if blend { let c = d.colorAttachments[1]!; c.isBlendingEnabled = true; (c.sourceRGBBlendFactor, c.destinationRGBBlendFactor, c.sourceAlphaBlendFactor, c.destinationAlphaBlendFactor) = (.one, .oneMinusSourceAlpha, .one, .oneMinusSourceAlpha) }
            guard let s = try? device.makeRenderPipelineState(descriptor: d) else { return nil }
            made[name] = s
        }
        let q = MTLRenderPipelineDescriptor()
        q.vertexFunction = library.makeFunction(name: "fullVertex"); q.fragmentFunction = library.makeFunction(name: "glassSceneFragment")
        q.colorAttachments[0].pixelFormat = hdr
        guard let s = try? device.makeRenderPipelineState(descriptor: q) else { return nil }
        made["scene"] = s
        states = made

        pattern = Self.makePattern(device)
        grime = Self.makeGrime(device)
        let t = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .rgba8Snorm, width: 1, height: 1, mipmapped: false)
        blank = device.makeTexture(descriptor: t)!
        blank.replace(region: MTLRegionMake2D(0, 0, 1, 1), mipmapLevel: 0, withBytes: [UInt32(0)], bytesPerRow: 4)
        let p = Pane(o: .zero, u: V3(1, 0, 0), v: V3(0, 0, 1), n: V3(0, -1, 0), size: SIMD2(600, 600), wraps: true, seed: 77)
        p.limit = 1300
        any = Wet(p, device, 0.8534)
        p.soak(8, pull: SIMD2(0, -9.2), hits: 0.35)
    }

    // MARK: pictures made once

    /// How a film breaks up: thousands of beads a millimetre across, each with the thinness at which it forms.
    private static func makePattern(_ d: MTLDevice) -> MTLTexture {
        let n = 512
        var px = [Int8](repeating: 0, count: n * n * 4), r = Pane.Dice(state: 9001), taken = [Bool](repeating: false, count: n * n)
        for k in 0..<4200 {
            let big = k < 800, a = r.unit(), s: Float = big ? 1.5 + 1.1 * a : 0.7 + 0.75 * a * a, x = r.unit() * Float(n), y = r.unit() * Float(n), t = 0.06 + 0.72 * r.unit()
            let c = Int(ceil(s + 0.5))
            func each(_ f: (Int, Float, Float, Float) -> Void) {
                for j in -c...c { for i in -c...c {
                    let px = (Int(x) + i + n) % n, py = (Int(y) + j + n) % n
                    let dx = Float(Int(x) + i) + 0.5 - x, dy = Float(Int(y) + j) + 0.5 - y, l = (dx * dx + dy * dy).squareRoot() / s
                    if l < 1.25 { f(py * n + px, dx / s, dy / s, l) }
                } }
            }
            var free = true
            each { i, _, _, _ in if taken[i] { free = false } }
            guard free else { continue }
            each { i, dx, dy, l in
                taken[i] = true
                let cover = min(1, max(0, (1.25 - l) / 0.5))
                px[i * 4] = Int8(max(-1, min(1, dx * 0.75 * cover)) * 127); px[i * 4 + 1] = Int8(max(-1, min(1, dy * 0.75 * cover)) * 127); px[i * 4 + 2] = Int8(cover * (big ? 110 : 80)); px[i * 4 + 3] = Int8(t * 127)
            }
        }
        let t = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .rgba8Snorm, width: n, height: n, mipmapped: false)
        let o = d.makeTexture(descriptor: t)!
        o.replace(region: MTLRegionMake2D(0, 0, n, n), mipmapLevel: 0, withBytes: px, bytesPerRow: n * 4)
        return o
    }
    /// Twelve winters of hands and dust, on the inside. r: smears and dust, g: fingerprints.
    private static func makeGrime(_ d: MTLDevice) -> MTLTexture {
        let w = 1024, h = 512
        var px = [UInt8](repeating: 0, count: w * h * 2), r = Pane.Dice(state: 4242)
        for i in 0..<w * h { px[i * 2] = UInt8(26 + 26 * r.unit()) }
        for _ in 0..<26 {                                       // the arcs of a sleeve
            let cx = r.unit() * Float(w), cy = r.unit() * Float(h), far = 60 + 160 * r.unit(), way = r.unit() * 6.283, k = 0.25 + 0.75 * r.unit()
            for y in max(0, Int(cy - far - 26))..<min(h, Int(cy + far + 26)) { for x in max(0, Int(cx - far - 26))..<min(w, Int(cx + far + 26)) {
                let dx = Float(x) - cx, dy = Float(y) - cy, l = (dx * dx + dy * dy).squareRoot(), ring = abs(l - far)
                guard ring < 26 else { continue }
                let e = cos(atan2(dy, dx) - way)
                if e > 0.55 { let i = (y * w + x) * 2; px[i] = UInt8(min(255, Float(px[i]) + 105 * k * (1 - ring / 26) * (e - 0.55) * (0.6 + 0.4 * sin(l * 1.9)))) }
            } }
        }
        for _ in 0..<16 {                                       // whorls, a finger 15 mm wide
            let cx = r.unit() * Float(w), cy = r.unit() * Float(h), t = r.unit() * 3.14, k = 0.35 + 0.65 * r.unit(), ph = r.unit() * 6
            for j in -14...14 { for i in -10...10 {
                let a = Float(i), b = Float(j), x = Int(cx + a * cos(t) - b * sin(t)), y = Int(cy + a * sin(t) + b * cos(t))
                guard x >= 0, y >= 0, x < w, y < h else { continue }
                let e = a * a / 90 + b * b / 180
                if e < 1 { px[(y * w + x) * 2 + 1] = UInt8(255 * k * (1 - e) * (0.5 + 0.5 * sin((a * a + (b + 4) * (b + 4) * 0.6).squareRoot() * 2.3 + ph))) }
            } }
        }
        let t = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .rg8Unorm, width: w, height: h, mipmapped: false)
        let o = d.makeTexture(descriptor: t)!
        o.replace(region: MTLRegionMake2D(0, 0, w, h), mipmapLevel: 0, withBytes: px, bytesPerRow: w * 2)
        return o
    }

    // MARK: finding the glass and the blades in a model

    /// Each separate sheet of rained-on glass in the model, the windscreen (the one the wipers stand on) first.
    private func fit(_ room: Room) {
        of = room.name; car = []; rest = []
        let p = room.mesh.contents(), all = (p + room.vertices * 28).assumingMemoryBound(to: UInt32.self)
        func point(_ i: UInt32) -> V3 { let q = p.loadUnaligned(fromByteOffset: Int(i) * 28, as: MTLPackedFloat3.self); return V3(q.x, q.y, q.z) }
        struct Key: Hashable { var x, y, z: Int32 }
        var sheets: [(node: Int, t: [V3])] = []
        for q in room.pieces where room.paints[q.paint].look == .glass && room.paints[q.paint].u.more.y > 0 {
            var up: [Key: Key] = [:]
            func key(_ v: V3) -> Key { Key(x: Int32((v.x * 5000).rounded()), y: Int32((v.y * 5000).rounded()), z: Int32((v.z * 5000).rounded())) }
            func root(_ k: Key) -> Key { var a = k; while let b = up[a], b != a { a = b }; up[k] = a; return a }
            let tri = (0..<q.count / 3).map { k in (0..<3).map { point(all[q.first + k * 3 + $0]) } }
            for t in tri { let a = root(key(t[0])); up[a] = a; for v in t.dropFirst() { let b = root(key(v)); up[b] = a } }
            var parts: [Key: [V3]] = [:]
            for t in tri { parts[root(key(t[0])), default: []] += t }
            for t in parts.values { sheets.append((q.node, t)) }
        }
        let wipers = ["wiper.l", "wiper.r"].compactMap { n in room.file.meta.nodes[n].map { (n, $0.pivot) } }
        var made: [(pane: Pane, rank: Float)] = []
        for s in sheets {
            var n = V3(), c = V3(), area: Float = 0
            for k in stride(from: 0, to: s.t.count, by: 3) { let a = simd_cross(s.t[k + 1] - s.t[k], s.t[k + 2] - s.t[k]), l = simd_length(a); n += a; area += l; c += (s.t[k] + s.t[k + 1] + s.t[k + 2]) / 3 * l }
            guard area > 0.1 else { continue }
            c /= area
            n = simd_normalize(n)
            if simd_dot(n, c - V3(0, 0.3, 0.9)) < 0 { n = -n }
            let v = simd_normalize(V3(0, 0, 1) - n * n.z), u = simd_cross(v, n)
            var lo = SIMD2<Float>(repeating: 1e9), hi = -lo, a = V3(repeating: 1e9), b = -a
            for q in s.t { let e = SIMD2(simd_dot(q - c, u), simd_dot(q - c, v)); lo = simd_min(lo, e); hi = simd_max(hi, e); a = simd_min(a, q); b = simd_max(b, q) }
            let o = c + u * lo.x + v * lo.y, size = (hi - lo) * 1000
            // how wide it is at each height
            var edge = [(Float, Float)](repeating: (1e9, -1e9), count: 48)
            for k in stride(from: 0, to: s.t.count, by: 3) { for (i, j) in [(0, 1), (1, 2), (2, 0)] { for m in 0...12 {
                let q = s.t[k + i] + (s.t[k + j] - s.t[k + i]) * Float(m) / 12 - o, x = simd_dot(q, u) * 1000, y = min(47, max(0, Int(simd_dot(q, v) * 1000 / size.y * 48)))
                edge[y] = (min(edge[y].0, x), max(edge[y].1, x))
            } } }
            let pane = Pane(o: o, u: u, v: v, n: n, size: size, node: s.node, lo: a, hi: b, edge: edge, seed: UInt64(made.count + 3))
            let near = wipers.map { w in abs(simd_dot(w.1 - o, n)) + max(0, abs(simd_dot(w.1 - o, v)) - 0.10) }.min() ?? 9
            made.append((pane, near < 0.12 ? -100 - area : -area))
        }
        made.sort { $0.rank < $1.rank }
        for (i, m) in made.prefix(Self.most).enumerated() {
            m.pane.limit = i == 0 ? 6500 : 2200
            car.append(Wet(m.pane, device, i == 0 ? 1.0 : 0.9)); if ease > 0 { car[i].size(device, 0.7) }
        }
        guard let screen = car.first?.pane, made[0].rank < -99 else { return }
        var r = Pane.Dice(state: 5)
        for (n, pivot) in wipers {
            guard let node = room.nodeIndex[n] else { continue }
            var pts: [V3] = []
            for q in room.pieces where q.node == node && room.file.parts[q.id].mat.lowercased().contains("rubber") { for k in 0..<q.count { pts.append(point(all[q.first + k])) } }
            guard pts.count > 6 else { continue }
            pts.sort { simd_distance_squared($0, pivot) < simd_distance_squared($1, pivot) }
            let few = max(3, pts.count / 24), heel = pts.prefix(few).reduce(V3(), +) / Float(few), tip = pts.suffix(few).reduce(V3(), +) / Float(few)
            rest.append((n, heel, tip))
            var b = Pane.Blade()
            b.worn = [(0.30 + 0.2 * r.unit(), 1.6), (0.70 + 0.16 * r.unit(), 1.1)]
            screen.blades.append(b)
        }
        screen.heard = { [weak self] e in self?.heard?(e) }
    }

    // MARK: each picture

    /// How far a crash has moved the windscreen from where it was made.
    var gone = V3()
    /// me: the car whose windows are real. lights: what burns near by, as the city's flares. shown: the last finished picture.
    func step(_ c: MTLCommandBuffer, time: Float, view: float4x4, eye: V3, me: (room: Room, m: float4x4, pose: [String: float4x4])?, rain: Float, lights: [Flare], shown: MTLTexture?) {
        if resting { u.info = V4(-1, 0, 0, 0); return }
        let began = CFAbsoluteTimeGetCurrent()
        turn = (turn + 1) % 3
        let dt = clock < 0 ? 1 / 60 : simd_clamp(time - clock, 0, 0.5)
        clock = time
        if simd_distance(eye, stood) > 3 + 80 * dt { known = 0 }        // a cut: the last picture shows somewhere else
        stood = eye
        behind(c, shown)
        let near = me.map { simd_distance($0.m.columns.3.xyz, eye) < 22 } ?? false
        var draw: [Wet] = []
        if let me, near {
            if of != me.room.name || car.isEmpty { fit(me.room); still = true }
            let turned = me.m.inverse, p = me.m.columns.3.xyz
            func local(_ v: V3) -> V3 { (turned * V4(v, 0)).xyz }
            // what the car itself feels, from where it was
            if still || simd_distance(p, at) > 6 + 60 * dt { speed = .zero; push = .zero; still = false; at = p; soak(local(V3(0, 0, -9.81)), rain) }
            else if dt > 0 {
                let v = (p - at) / dt, a = (v - speed) / dt
                push += (simd_clamp(a, V3(repeating: -14), V3(repeating: 14)) - push) * min(1, dt * 7)
                speed = v; at = p
            }
            let pull = local(V3(0, 0, -9.81) - push), go = local(speed), fast = simd_length(go), fall = local(V3(-0.7, -0.15, -7)) - go
            for (i, w) in car.enumerated() {
                let q = w.pane
                // drops fall at 7 m/s, and the car drives into them
                let hits = max(0.04, -simd_dot(fall, q.n) / 5.2) * rain
                // air along the glass: it climbs the screen, slides back along the sides, and hangs still behind the car
                let air = -go, lee: Float = simd_dot(air, q.n) > 0.2 * fast ? 0.12 : i == 0 ? 1.30 : 0.75
                let wind = SIMD2(simd_dot(air, q.u), simd_dot(air, q.v)) * lee
                if i == 0 { for (k, r) in rest.enumerated() {
                    let m = me.pose[r.node] ?? matrix_identity_float4x4
                    q.blades[k].heel = q.flat((m * V4(r.heel, 1)).xyz - gone); q.blades[k].tip = q.flat((m * V4(r.tip, 1)).xyz - gone)
                } }
                // what nobody looks at goes on in larger strides
                w.owed += dt
                let due = i == 0 || w.seen ? w.owed : w.owed > 0.12 ? w.owed : 0
                if due > 0 {
                    w.owed = 0
                    let steps = min(14, max(1, Int((due * 28).rounded(.down))))
                    for _ in 0..<steps { q.step(due / Float(steps), pull: SIMD2(simd_dot(pull, q.u), simd_dot(pull, q.v)), wind: wind, hits: hits) }
                    q.wipe(due, hits: hits)
                }
                if q.splats.count > 4000 { q.splats.removeFirst(q.splats.count - 4000) }
                if !Renderer.outside(q.lo, q.hi, view * me.m * (me.pose[me.room.nodeNames[q.node]] ?? matrix_identity_float4x4)) { draw.append(w); w.seen = true } else { q.wipes.removeAll(); w.seen = false }
            }
        } else { still = true }
        any.owed += dt
        if any.owed > 1 / 32 { any.pane.step(min(any.owed, 1 / 15), pull: SIMD2(0, -9.2), wind: .zero, hits: 0.25 * rain); any.owed = 0 }
        count_ += 1
        draw.append(any)
        for (i, w) in draw.enumerated() where w === car.first || w.fresh || (count_ + i) % (ease > 0 ? 2 : 1) == 0 && (w !== any || others) { paint(c, w, w === car.first ? dt : dt * (ease > 0 ? 2 : 1)) }

        u.info = V4(near ? Float(car.count) : 0, scene != nil && known > 1 ? 1 : 0, mist, ease > 0 ? 1 : 0)
        withUnsafeMutableBytes(of: &u.sheet) { let s = $0.bindMemory(to: SheetU.self); for (i, w) in car.enumerated() { let p = w.pane; s[i] = SheetU(o: V4(p.o, Float(p.node)), u: V4(p.u, 1000 / p.size.x), v: V4(p.v, 1000 / p.size.y), n: V4(p.n, 0)) } }
        if let b = car.first?.pane.blades, b.count > 1 { u.blade = (V4(b[0].heel.x, b[0].heel.y, b[0].tip.x, b[0].tip.y), V4(b[1].heel.x, b[1].heel.y, b[1].tip.x, b[1].tip.y)); u.moved = V4(abs(b[0].swing) * dt, abs(b[1].swing) * dt, 0, 0) }
        // the brightest things about, for the points of light in each drop
        let best = Array(lights.map { l -> (Flare, Float) in (l, simd_reduce_max(l.color.xyz) * l.color.w * l.color.w / (4 + simd_distance_squared(l.at.xyz, eye))) }.sorted { $0.1 > $1.1 }.prefix(10))
        withUnsafeMutableBytes(of: &u.lamp) { let a = $0.bindMemory(to: V4.self); for i in 0..<10 { a[i] = i < best.count ? best[i].0.at : .zero } }
        withUnsafeMutableBytes(of: &u.glow) { let a = $0.bindMemory(to: V4.self); for i in 0..<10 { a[i] = i < best.count ? best[i].0.color : .zero } }
        spent = CFAbsoluteTimeGetCurrent() - began
    }
    private func soak(_ down: V3, _ rain: Float) {
        for w in car {
            let q = w.pane
            for i in q.blades.indices { q.blades[i].seen = false }
            if q.drops.isEmpty { q.soak(q.blades.isEmpty ? 12 : 7, pull: SIMD2(simd_dot(down, q.u), simd_dot(down, q.v)), hits: 0.8 * rain) }
        }
    }

    /// Half the size, and softer and softer: what a drop turns upside down.
    private func behind(_ c: MTLCommandBuffer, _ shown: MTLTexture?) {
        guard let shown else { scene = nil; known = 0; return }
        let w = max(32, shown.width / 2), h = max(32, shown.height / 2)
        if scene?.width != w || scene?.height != h {
            let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: shown.pixelFormat, width: w, height: h, mipmapped: true)
            d.usage = [.renderTarget, .shaderRead]; d.storageMode = .private
            scene = device.makeTexture(descriptor: d); known = 0
        }
        known += 1
        let d = MTLRenderPassDescriptor()
        d.colorAttachments[0].texture = scene; d.colorAttachments[0].loadAction = .dontCare; d.colorAttachments[0].storeAction = .store
        let e = c.makeRenderCommandEncoder(descriptor: Meter.mark(d, "glass scene"))!
        e.label = "Behind the glass"
        e.setRenderPipelineState(states["scene"]!)
        e.setFragmentTexture(shown, index: 0)
        e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)
        e.endEncoding()
        let b = c.makeBlitCommandEncoder()!
        b.generateMipmaps(for: scene!)
        b.endEncoding()
    }

    private func paint(_ c: MTLCommandBuffer, _ w: Wet, _ dt: Float) {
        let q = w.pane, buffer = w.beads[turn], p = buffer.contents()
        // the film thins in steps coarse enough for eight bits
        w.lost += dt * 1.5
        let thin = w.lost > 0.025
        var s = StepU(size: V4(q.size.x, q.size.y, Float(w.fine.width), Float(w.fine.height)), info: V4(thin ? w.lost : 0, w.fresh ? 1 : 0, clock.truncatingRemainder(dividingBy: 64), Float(q.drops.count)))
        if thin { w.lost = 0 }
        let n = min(q.drops.count, q.limit + 190), m = min(q.splats.count, 4000), from = ((q.limit + 200) * 32 + 255) & ~255
        let beads = p.bindMemory(to: Pane.Bead.self, capacity: n)
        for i in 0..<n { let d = q.drops[i]; beads[i] = Pane.Bead(at: d.at, go: d.go, r: d.r, seed: d.seed, age: d.age, long: d.long) }
        q.splats.withUnsafeBytes { if m > 0 { (p + from).copyMemory(from: $0.baseAddress!, byteCount: m * 32) } }

        let d = MTLRenderPassDescriptor()
        d.colorAttachments[0].texture = w.fine; d.colorAttachments[0].loadAction = w.fresh ? .clear : .load; d.colorAttachments[0].storeAction = .store
        d.colorAttachments[0].clearColor = MTLClearColor(red: 0, green: 0, blue: 0, alpha: 0)
        d.colorAttachments[1].texture = w.look; d.colorAttachments[1].loadAction = .dontCare; d.colorAttachments[1].storeAction = .store
        let e = c.makeRenderCommandEncoder(descriptor: Meter.mark(d, "glass water"))!
        e.label = "Water on glass"
        e.setVertexBytes(&s, length: MemoryLayout<StepU>.stride, index: 0)
        e.setFragmentBytes(&s, length: MemoryLayout<StepU>.stride, index: 0)
        if thin || w.fresh {
            e.setRenderPipelineState(states["fine"]!)
            e.setFragmentTexture(pattern, index: 0)
            e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)
        }
        if m > 0 {
            e.setRenderPipelineState(states["splat"]!)
            e.setVertexBuffer(buffer, offset: from, index: 1)
            e.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4, instanceCount: m)
        }
        if !q.wipes.isEmpty {
            e.setRenderPipelineState(states["wipe"]!)
            for var x in q.wipes {
                e.setVertexBytes(&x, length: MemoryLayout<Pane.Wipe>.stride, index: 1)
                e.setFragmentBytes(&x, length: MemoryLayout<Pane.Wipe>.stride, index: 1)
                e.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4)
            }
        }
        e.setRenderPipelineState(states["copy"]!)
        e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)
        if n > 0 {
            e.setRenderPipelineState(states["bead"]!)
            e.setVertexBuffer(buffer, offset: 0, index: 1)
            e.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4, instanceCount: n)
        }
        for b in q.blades where b.seen && b.water.contains(where: { $0 > 4 }) {
            let long = simd_distance(b.heel, b.tip), each = long / Float(Pane.bins)
            var line = [V4(b.heel.x, b.heel.y, b.tip.x, b.tip.y), V4(b.side, long, clock, abs(b.swing))], wide = b.water.map { Pane.width($0 / each) }
            e.setRenderPipelineState(states["heap"]!)
            e.setVertexBytes(&line, length: 32, index: 1)
            e.setFragmentBytes(&line, length: 32, index: 1)
            e.setFragmentBytes(&wide, length: wide.count * 4, index: 2)
            e.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4)
        }
        e.endEncoding()
        let b = c.makeBlitCommandEncoder()!
        b.generateMipmaps(for: w.look)
        b.endEncoding()
        w.fresh = false
        q.splats.removeAll(keepingCapacity: true); q.wipes.removeAll(keepingCapacity: true)
    }

    /// The same for a room's rained-on windows (glassWetFragment): the endless sheet, and the last picture to look at through the drops.
    func room(_ e: MTLRenderCommandEncoder) {
        var ok = V4(scene != nil && known > 1 ? 1 : 0, 0, 0, 0)
        e.setFragmentBytes(&ok, length: 16, index: 9)
        e.setFragmentTexture(sheet, index: 38)
        e.setFragmentTexture(scene ?? sheet, index: 39)
    }
    /// Textures 32...37 the car's sheets, 38 everybody's, 39 the scene, 40 grime.
    func bind(_ e: MTLRenderCommandEncoder) {
        for i in 0..<Self.most { e.setFragmentTexture(i < car.count ? car[i].look : blank, index: 32 + i) }
        e.setFragmentTexture(any.look, index: 38)
        e.setFragmentTexture(scene ?? blank, index: 39)
        e.setFragmentTexture(grime, index: 40)
    }
    /// Buffer 9, for one thing. mine: its windows are the ones with water of their own. Without any Glass the glass is dry.
    static func use(_ g: Glass?, _ e: MTLRenderCommandEncoder, mine: Bool) {
        var u = g?.u ?? GlassU()
        if g == nil { u.info.x = -1 } else if !mine, u.info.x > 0 { u.info.x = 0 }
        e.setFragmentBytes(&u, length: MemoryLayout<GlassU>.stride, index: 9)
    }
    /// The endless sheet, 600 mm each way, for a window in a room: see glassWetFragment.
    var sheet: MTLTexture { any.look }
    /// For the bench: one sheet's picture as bytes (slope x, slope y, film, cover; signed), its size.
    func picture(_ i: Int, _ queue: MTLCommandQueue) -> ([Int8], Int, Int) {
        let t: MTLTexture = i < car.count ? car[i].look : any.look, w = t.width, h = t.height, b = device.makeBuffer(length: w * h * 4, options: .storageModeShared)!
        let c = queue.makeCommandBuffer()!, e = c.makeBlitCommandEncoder()!
        e.copy(from: t, sourceSlice: 0, sourceLevel: 0, sourceOrigin: MTLOrigin(), sourceSize: MTLSize(width: w, height: h, depth: 1), to: b, destinationOffset: 0, destinationBytesPerRow: w * 4, destinationBytesPerImage: w * h * 4)
        e.endEncoding(); c.commit(); c.waitUntilCompleted()
        return (Array(UnsafeBufferPointer(start: b.contents().assumingMemoryBound(to: Int8.self), count: w * h * 4)), w, h)
    }
}
