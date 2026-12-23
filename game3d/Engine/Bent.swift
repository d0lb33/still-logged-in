import Foundation
import Metal
import MetalKit
import simd

/// What the crash did to a car, for the picture. Bones and Crush make it; the city draws it.
struct Harm {
    var version = 0
    var joints: [V4] = []                    // where each is now, w: how much worked
    var rub: [Float] = []
    /// What is left of each lamp, 0...1: head, front indicator, tail, brake, rear indicator, each left then right.
    var lamps = [Float](repeating: 1, count: 10)
    /// Where a pane was hit in the car's own space, and how badly: windscreen, left, right, back.
    var cracks = [V4](repeating: .zero, count: 4)
    var leaks = false                       // the radiator is open
}

/// A car's mesh that can fold: finer than the pack's, with a second copy that is written anew whenever the shape changes. Everybody who draws a Room can draw it.
final class Bent {
    let room: Room                           // the points stand as they stood, `gone` says how far each has moved
    private let cut: Cut, joints: [MTLBuffer]
    private let bones: Bones
    private let pane: MTLTexture?, crumbs: MTLTexture?, scuff: MTLTexture?, way: MTLTexture, hurt: MTLTexture
    private var u = HarmU(), shown = -1, turn = 0, seen = -1, nose: Float = 0, half = 0, rest = 0, moved2 = -1, running = false, corner = SIMD2<Float>()
    private var skip = false
    var held = false                         // for the measurements: writes nothing in between
    var busy = false                         // for the measurements: writes it for every picture
    private(set) var bends = 0               // how often it was written, for the measurements

    struct HarmU {
        var row = [V4](repeating: .zero, count: 16), tall = [V4](repeating: .zero, count: 16), wide = [V4](repeating: .zero, count: 16)
        var info = SIMD4<Int32>(), lamp = [V4](repeating: V4(repeating: 1), count: 3), crack = [V4](repeating: .zero, count: 4), lock = [V4](repeating: .zero, count: 2), hinge = [V4](repeating: .zero, count: 2), car = matrix_identity_float4x4
        var bytes: [V4] { row + tall + wide + [unsafeBitCast(info, to: V4.self)] + lamp + crack + [car.columns.0, car.columns.1, car.columns.2, car.columns.3] + lock + hinge + [box, look, arch, pane] }
        // the player's car; every other one brings its own
        var box = V4(4.84, 1.76, 0.15, 1.30), look = V4(0.90, 1, 1.75, 0.92), arch = V4(-1.43, 0.31, 0.87, 0), pane = V4(0.88, -0.15, 0.76, 0)
    }
    /// Broken glass, drawn for us. windscreen_crack: 1.6 by 0.8 m round the blow; red the cracks, green what was crushed to powder, blue which way each splinter leans.
    /// side_crumbs: over one whole door window; red the lines between the crumbs, green where there is still glass, blue their lean.
    private static var glass: [String: MTLTexture] = [:]
    static func picture(_ name: String, _ device: MTLDevice, _ folder: URL) -> MTLTexture? {
        if let t = glass[name] { return t }
        let t = try? MTKTextureLoader(device: device).newTexture(URL: folder.appendingPathComponent("pictures/\(name).ktx"), options: [.textureStorageMode: MTLStorageMode.private.rawValue, .textureUsage: MTLTextureUsage.shaderRead.rawValue])
        glass[name] = t
        return t
    }

    static let leaf = Means.size == .large ? (768, 256) : (640, 208), small = (384, 128)
    private let size: (Int, Int)
    /// A mesh cut finer. Slow to make, so by somebody who has the time; every car of a kind shares one.
    final class Cut {
        /// Points and triangles, the ones of the pack first; which way each point gives.
        fileprivate let all: MTLBuffer, soft: MTLBuffer, count: Int, pieces: [Room.Piece], older: Int
        private let list: Int                                                // bytes of the pack's own triangles
        fileprivate var runs: [(Int, Int)] = []
        private(set) var shared = false
        let own: Bool
        /// What it costs besides the car as it was. Until a car needs it, the old points are there twice.
        var bytes: Int { all.length + soft.length - (shared ? older * 28 + list : 0) }
        init?(_ from: Room, _ s: Bones.Shape, parts: Bool = false, own: Bool = true) {
            self.own = own; older = from.vertices; list = from.mesh.length - from.vertices * 28
            var flags: [UInt8] = []
            let (data, n, q) = Bent.finer(from, &flags, parts, own, own ? (Bent.nose, Bent.tail) : (s.rows[s.cell.lowerBound] - 0.02, s.rows[s.cell.upperBound] + 0.02), s), device = from.mesh.device
            guard let a = data.withUnsafeBytes({ device.makeBuffer(bytes: $0.baseAddress!, length: data.count, options: .storageModeShared) }),
                  let b = flags.withUnsafeBytes({ device.makeBuffer(bytes: $0.baseAddress!, length: flags.count, options: .storageModeShared) }) else { return nil }
            (all, soft, count, pieces) = (a, b, n, q)
            if ProcessInfo.processInfo.environment["BENT"] != nil { print("CUT", from.name, "points", older, "->", n, "KB: points", n * 28 / 1000, "triangles", (data.count - n * 28) / 1000, "of them old", list / 1000) }
            // Only what can bend is written, in as few runs as it lies in.
            var i = 0
            while i < count {
                guard flags[i] != 0 else { i += 1; continue }
                var end = i + 1, gap = 0, j = end
                while j < count, gap < 2000 { if flags[j] != 0 { end = j + 1; gap = 0 } else { gap += 1 }; j += 1 }
                runs.append((i, end - i)); i = end
            }
        }
        /// The first car that folds: from here on the new ones are drawn from the same points.
        fileprivate func share(_ from: Room) { if !shared { shared = true; from.share(all, count) } }
        /// Nobody needs it any more.
        func leave(_ from: Room) {
            guard shared, let m = from.mesh.device.makeBuffer(length: older * 28 + list, options: .storageModeShared) else { return }
            m.contents().copyMemory(from: all.contents(), byteCount: older * 28)
            (m.contents() + older * 28).copyMemory(from: all.contents() + count * 28, byteCount: list)
            from.share(m, older); shared = false
        }
    }
    private static var bend: [ObjectIdentifier: MTLComputePipelineState] = [:], lay: [ObjectIdentifier: MTLComputePipelineState] = [:]
    /// What scraped paint looks like close up, in one picture that repeats: grain, hair scratches that run along it, and clouds of where it was touched.
    private static var scuffed: MTLTexture?
    private static func scuffs(_ device: MTLDevice) -> MTLTexture? {
        if let t = scuffed { return t }
        let n = 512
        var seed: UInt64 = 5
        func r() -> Float { seed = seed &* 6364136223846793005 &+ 1442695040888963407; return Float(seed >> 40) / Float(1 << 24) }
        func cloud(_ w: Int, _ h: Int) -> [Float] {                       // noise on a grid of w by h, smooth between, and it repeats
            let g = (0..<w * h).map { _ in r() }
            return (0..<n * n).map { i in
                let x = Float(i % n) / Float(n) * Float(w), y = Float(i / n) / Float(n) * Float(h), a = Int(x), b = Int(y), u = x - Float(a), v = y - Float(b), s = u * u * (3 - 2 * u), t = v * v * (3 - 2 * v)
                func at(_ p: Int, _ q: Int) -> Float { g[(q % h) * w + p % w] }
                return (at(a, b) * (1 - s) + at(a + 1, b) * s) * (1 - t) + (at(a, b + 1) * (1 - s) + at(a + 1, b + 1) * s) * t
            }
        }
        let a = cloud(180, 60), b = cloud(60, 20), c = cloud(9, 26), d = cloud(5, 13), e = cloud(23, 70)
        var hair = [Float](repeating: 0, count: n * n)
        for _ in 0..<900 {
            var x = r() * Float(n), y = r() * Float(n), long = 20 + 260 * r() * r(), slope = (r() - 0.5) * 0.06
            let bright = 0.35 + 0.65 * r(), all = long
            while long > 0 {
                let i = (Int(y) + n) % n * n + (Int(x) + n) % n, k = bright * min(1, min(long, all - long) / 14 + 0.15)
                hair[i] = max(hair[i], k); x += 1; y += slope; long -= 1
                if x >= Float(n) { x -= Float(n) }; if y >= Float(n) { y -= Float(n) }; if y < 0 { y += Float(n) }
                if r() < 0.01 { slope += (r() - 0.5) * 0.04 }
            }
        }
        var now = [UInt8](repeating: 255, count: n * n * 4)
        for i in 0..<n * n { now[i * 4] = UInt8(255 * (a[i] * 0.6 + b[i] * 0.4)); now[i * 4 + 1] = UInt8(255 * min(1, hair[i])); now[i * 4 + 2] = UInt8(255 * (c[i] * 0.3 + d[i] * 0.4 + e[i] * 0.3)) }
        let q = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .rgba8Unorm, width: n, height: n, mipmapped: true)
        q.usage = .shaderRead; q.storageMode = .shared
        guard let t = device.makeTexture(descriptor: q) else { return nil }
        var W = n
        for level in 0..<q.mipmapLevelCount {
            t.replace(region: MTLRegionMake2D(0, 0, W, W), mipmapLevel: level, withBytes: now, bytesPerRow: W * 4)
            guard W > 1 else { break }
            let H = W / 2
            var next = [UInt8](repeating: 255, count: H * H * 4)
            for y in 0..<H { for x in 0..<H { for k in 0..<3 { let i = (y * 2 * W + x * 2) * 4 + k; next[(y * H + x) * 4 + k] = UInt8((Int(now[i]) + Int(now[i + 4]) + Int(now[i + W * 4]) + Int(now[i + W * 4 + 4])) / 4) } } }
            now = next; W = H
        }
        scuffed = t
        return t
    }

    /// Slow: a few tenths of a second. Not while a picture is waiting.
    /// parts: what a crash brings to light (haldenbay): modelled whole, already fine enough, shown piece by piece.
    init?(_ from: Room, _ bones: Bones, library: MTLLibrary, folder: URL, parts: Bool = false, skin: Bent? = nil, cut made: Cut? = nil) {
        let device = from.mesh.device, id = ObjectIdentifier(library)
        if Self.bend[id] == nil, let f = library.makeFunction(name: "bendMesh") { Self.bend[id] = try? device.makeComputePipelineState(function: f) }
        if Self.lay[id] == nil, let f = library.makeFunction(name: "bendSkin") { Self.lay[id] = try? device.makeComputePipelineState(function: f) }
        guard let state = Self.bend[id], let lays = Self.lay[id] else { return nil }
        func sheets(_ f: MTLPixelFormat) -> MTLTexture? {
            let d = MTLTextureDescriptor()
            d.textureType = .type2DArray; d.pixelFormat = f; (d.width, d.height, d.arrayLength) = (made == nil ? Self.leaf.0 : Self.small.0, made == nil ? Self.leaf.1 : Self.small.1, 6)
            d.usage = [.shaderRead, .shaderWrite]; d.storageMode = .private
            return device.makeTexture(descriptor: d)
        }
        guard let way = skin?.way ?? sheets(made == nil ? .rg16Snorm : .rg8Snorm), let hurt = skin?.hurt ?? sheets(.rgba8Unorm) else { return nil }
        lent = skin != nil; size = made == nil ? Self.leaf : Self.small; own = made == nil
        self.way = way; self.hurt = hurt; self.lays = lays; scuff = Self.scuffs(device)
        self.state = state; self.bones = bones
        self.parts = parts
        guard let cut = made ?? Cut(from, bones.shape, parts: parts), let gone = device.makeBuffer(length: cut.count * 6, options: .storageModeShared) else { return nil }
        self.cut = cut; runs = cut.runs; ends = made == nil ? (Self.nose, Self.tail) : (bones.shape.rows[bones.shape.cell.lowerBound] - 0.02, bones.shape.rows[bones.shape.cell.upperBound] + 0.02)
        cut.share(from)
        pane = Self.picture("windscreen_crack", device, folder); crumbs = Self.picture("side_crumbs", device, folder)
        joints = (0..<3).compactMap { _ in device.makeBuffer(length: bones.at.count * 32, options: .storageModeShared) }
        guard joints.count == 3 else { return nil }
        room = Room(from, mesh: cut.all, vertices: cut.count, pieces: cut.pieces, more: parts || made != nil ? [] : Self.swaps.map { "old." + $0 }, gone: gone)
        let s = bones.shape, roofs = s.roof.keys.sorted()
        for j in s.rows.indices {
            u.row[j] = V4(s.rows[j], s.half[j] * 0.95, s.half[j], s.half[j])
            u.tall[j] = V4(s.low[j], s.mid[j], s.top[j], s.roof[j]?.y ?? s.top[j] + 0.001)
            u.wide[j].x = s.roof[j]?.z ?? s.half[j]
        }
        if made != nil {                                                     // where its skin lies, for the sheets
            let long = s.rows.last! - s.rows[0] + 0.12, wide = s.half.max()! * 2 + 0.06, high = max(s.top.max()!, s.roof.values.map(\.y).max() ?? 0) + 0.05, low: Float = 0.12, waist = s.top[s.cell.lowerBound]
            u.box = V4(long, wide, low, high - low)
            u.look = V4(high - low, 0, long / 2 - 0.45, high > 1.8 ? high : 0.92)
            u.arch = V4(s.hubs[0].y, s.hubs[0].z, s.half.max()!, s.rows[s.cell.lowerBound] - 0.15)
            let first = roofs.first.map { s.rows[$0] } ?? 0
            u.pane = V4(waist - 0.08, first + 0.05, s.half.max()! - 0.08, 0)
        }
        u.info = SIMD4(Int32(s.rows.count), Int32(s.columns), Int32(roofs.first ?? 99), Int32(roofs.last ?? -1))
    }
    private let own: Bool, ends: (Float, Float)
    private let state: MTLComputePipelineState, lays: MTLComputePipelineState

    /// Splits the long triangles of the skin, so that there is something to fold. Two that share an edge split it at the same place.
    /// What leaves the car when the broken one takes its place, and where it is: found by the middle of its triangles.
    static let swaps = ["lamp.l", "lamp.r", "blink.l", "blink.r", "radiator", "tail.l", "tail.r", "liner.l", "liner.r"]
    private static let tails: Set<String> = ["Lens red", "Lens clear", "Lens amber", "Tail lamp", "Tail lamp 0.42", "Tail lamp 0.16", "Brake lamp", "Brake lamp 0.42", "Brake lamp 0.16", "Indicator", "Indicator 0.42", "Indicator 0.16"]
    private static func swap(_ p: V3, _ mat: String) -> Int? {
        let x = abs(p.x), side = p.x > 0 ? 0 : 1
        if mat == "Underbody", x > 0.53, x < 0.82, p.y > -1.82, p.y < -1.43, p.z > 0.23, p.z < 0.70 { return 7 + side }
        if p.y > 2.02, p.y < 2.24, x > 0.612, x < 0.86, p.z > 0.632, p.z < 0.872, tails.contains(mat) || mat == "Black trim" || mat == "Underbody" { return 5 + side }
        if mat == "Underbody" { return x < 0.41 && p.y > -2.14 && p.y < -2.12 && p.z > 0.39 && p.z < 0.80 ? 4 : nil }
        guard p.y > -2.26, p.y < -1.95 else { return nil }
        if x > 0.346, x < 0.6145, p.z > 0.584, p.z < 0.772, ["Lamp glass", "Headlamp lens", "Headlamp", "Dull chrome", "Black trim"].contains(mat) { return side }
        if x >= 0.6145, x < 0.84, p.z > 0.578, p.z < 0.778, mat == "Black trim" || mat == "Lens amber" || mat.hasPrefix("Indicator") { return 2 + side }
        return nil
    }
    fileprivate static let nose: Float = -0.74, tail: Float = 1.18                 // what lies before and behind bends by itself; the middle is the part that holds
    private static let bumper: Set<String> = ["Rubber", "Dull chrome", "Black trim", "Halden pictures"]
    private let parts: Bool, lent: Bool
    private let runs: [(Int, Int)]
    fileprivate static func finer(_ r: Room, _ soft: inout [UInt8], _ parts: Bool, _ own: Bool, _ ends: (Float, Float), _ shape: Bones.Shape) -> (Data, Int, [Room.Piece]) {
        let p = r.mesh.contents()
        var v = Data(bytes: p, count: r.vertices * 28), n = r.vertices
        let old = (p + r.vertices * 28).assumingMemoryBound(to: UInt32.self)
        var at = (0..<n).map { i in p.loadUnaligned(fromByteOffset: i * 28, as: MTLPackedFloat3.self) }.map { V3($0.x, $0.y, $0.z) }
        soft = [UInt8](repeating: 0, count: n)
        let mats = r.file.mats.keys.sorted()                                 // paints stand in this order
        var lid = own ? plate(r, at, old) : [Bool](repeating: false, count: n)                                          // the bonnet: a sheet of its own
        // The old triangles come first and stay in their pieces, only in another order; what is finer comes after them.
        var list = Array(UnsafeBufferPointer(start: old, count: (r.mesh.length - r.vertices * 28) / 4)), pieces: [Room.Piece] = []
        let big = own ? 1 : max(1, (shape.rows.last! - shape.rows[0]) / 4.6)      // a bus has larger folds
        for q in r.pieces {
            let node = r.nodeNames[q.node], skin = node == "" || node == "outside" || node.hasPrefix("door"), gives = skin || node == "inside" || node.hasPrefix("window") || parts && !node.hasPrefix("block")
            var t = Array(UnsafeBufferPointer(start: old + q.first, count: q.count))
            let painted = r.paints[q.paint].u.emit.w < -1.5
            let plain = t                                                    // as it was: that is enough where nothing is bent
            func part(_ a: UInt32, _ b: UInt32, _ c: UInt32) -> UInt8 { let y = SIMD3(at[Int(a)].y, at[Int(b)].y, at[Int(c)].y); return y.min() < ends.0 ? 0 : y.max() > ends.1 ? 2 : 1 }
            var zone = stride(from: 0, to: t.count, by: 3).map { part(t[$0], t[$0 + 1], t[$0 + 2]) }       // which part of the car: what is cut out of a triangle stays in its part
            let flat = ["Halden pictures", "Black trim"].contains(mats[q.paint]) && node == "outside"      // a number plate and what it is screwed to have to bend alike
            if skin {
                for _ in 0..<8 {
                    var mid: [UInt64: UInt32] = [:], next: [UInt32] = [], parts: [UInt8] = []
                    next.reserveCapacity(t.count * 2)
                    func half(_ a: UInt32, _ b: UInt32) -> UInt32? {
                        let A = at[Int(a)], B = at[Int(b)], y = (A.y + B.y) / 2, most: Float = !own ? (y < ends.0 || y > ends.1 ? 0.052 : 0.12) * big : lid[Int(a)] && lid[Int(b)] ? 0.026 : flat ? 0.045 : painted ? (y < -0.75 ? 0.036 : y > 1.55 ? 0.050 : 0.080) : y < -0.75 ? 0.070 : 0.110
                        guard simd_distance_squared(A, B) > most * most else { return nil }
                        let key = UInt64(min(a, b)) << 32 | UInt64(max(a, b))
                        if let m = mid[key] { return m }
                        let m = UInt32(n), i = Int(min(a, b)) * 28, j = Int(max(a, b)) * 28
                        var x = [UInt8](v[i..<i + 28])
                        v.withUnsafeBytes { raw in
                            func f(_ o: Int) -> Float { (raw.loadUnaligned(fromByteOffset: i + o, as: Float.self) + raw.loadUnaligned(fromByteOffset: j + o, as: Float.self)) / 2 }
                            func put<T>(_ y: T, _ o: Int) { withUnsafeBytes(of: y) { for (k, b) in $0.enumerated() { x[o + k] = b } } }
                            for o in [0, 4, 8, 16, 20] { put(f(o), o) }
                            for o in [24, 26] { put(UInt16((UInt32(raw.loadUnaligned(fromByteOffset: i + o, as: UInt16.self)) + UInt32(raw.loadUnaligned(fromByteOffset: j + o, as: UInt16.self))) / 2), o) }
                            func way(_ k: Int) -> V3 { V3(Float(raw.load(fromByteOffset: k + 12, as: Int8.self)), Float(raw.load(fromByteOffset: k + 13, as: Int8.self)), Float(raw.load(fromByteOffset: k + 14, as: Int8.self))) }
                            let w = simd_normalize(way(i) + way(j) + V3(0, 0, 1e-4)) * 127
                            for k in 0..<3 { x[12 + k] = UInt8(bitPattern: Int8(simd_clamp(w[k].rounded(), -127, 127))) }
                        }
                        v.append(contentsOf: x); at.append((A + B) / 2); soft.append(0); lid.append(lid[Int(a)] && lid[Int(b)]); n += 1
                        mid[key] = m
                        return m
                    }
                    var cut = false
                    for k in stride(from: 0, to: t.count, by: 3) {
                        let a = t[k], b = t[k + 1], c = t[k + 2], ab = half(a, b), bc = half(b, c), ca = half(c, a)
                        switch (ab, bc, ca) {
                        case (nil, nil, nil): next += [a, b, c]; parts.append(zone[k / 3]); continue
                        case let (x?, y?, z?): next += [a, x, z, x, b, y, z, y, c, x, y, z]
                        case let (x?, nil, nil): next += [a, x, c, x, b, c]
                        case let (nil, y?, nil): next += [a, b, y, a, y, c]
                        case let (nil, nil, z?): next += [a, b, z, z, b, c]
                        case let (x?, y?, nil): next += [x, b, y, a, x, y, a, y, c]
                        case let (nil, y?, z?): next += [z, y, c, a, b, y, a, y, z]
                        case let (x?, nil, z?): next += [a, x, z, x, b, c, x, c, z]
                        }
                        while parts.count < next.count / 3 { parts.append(zone[k / 3]) }
                        cut = true
                    }
                    t = next; zone = parts
                    if !cut { break }
                }
            }
            if skin {                                                        // and its other side, which nobody saw until now
                var twin: [UInt32: UInt32] = [:]
                func under(_ i: UInt32) -> UInt32 {
                    if let j = twin[i] { return j }
                    let k = Int(i) * 28
                    var x = [UInt8](v[k..<k + 28])
                    let w = simd_normalize(V3(Float(Int8(bitPattern: x[12])), Float(Int8(bitPattern: x[13])), Float(Int8(bitPattern: x[14])))), p = at[Int(i)] - w * 0.007
                    for a in 0..<3 { withUnsafeBytes(of: p[a]) { for (b, q) in $0.enumerated() { x[a * 4 + b] = q } }; x[12 + a] = UInt8(bitPattern: Int8((-w[a] * 127).rounded())) }
                    v.append(contentsOf: x); at.append(p); soft.append(0); lid.append(true)
                    twin[i] = UInt32(n); n += 1
                    return UInt32(n - 1)
                }
                for k in stride(from: 0, to: t.count, by: 3) where lid[Int(t[k])] && lid[Int(t[k + 1])] && lid[Int(t[k + 2])] {
                    let up = simd_cross(at[Int(t[k + 1])] - at[Int(t[k])], at[Int(t[k + 2])] - at[Int(t[k])])
                    if up.z > 0.6 * simd_length(up) { t += [under(t[k]), under(t[k + 2]), under(t[k + 1])]; zone.append(zone[k / 3]) }
                }
            }
            if gives, !own {
                let inside = mats[q.paint] == "Cabin"                          // seats stand where they stand; what lines the doors goes in with them
                let front = shape.roof.keys.min().map { shape.rows[$0] - 0.15 } ?? -9      // the dashboard's ends and what is under the glass
                func lines(_ p: V3) -> Bool {                                    // close under the skin: sides, pillars, roof
                    let r = shape.rows; var j = 0
                    while j < r.count - 2, p.y > r[j + 1] { j += 1 }
                    let t = simd_clamp((p.y - r[j]) / (r[j + 1] - r[j]), 0, 1); func at(_ a: Float, _ b: Float) -> Float { a + (b - a) * t }
                    let top = at(shape.top[j], shape.top[j + 1]), roof = at(shape.roof[j]?.y ?? shape.top[j], shape.roof[j + 1]?.y ?? shape.top[j + 1]), wide = at(shape.half[j], shape.half[j + 1]), over = at(shape.roof[j]?.z ?? shape.half[j], shape.roof[j + 1]?.z ?? shape.half[j + 1])
                    let k = simd_clamp((p.z - top) / max(roof - top, 0.05), 0, 1)
                    return p.y > r[r.count - 2] - 0.30 || abs(p.x) > wide + (over - wide) * k - 0.17 || p.z > max(roof, top) - 0.12 && p.z > top + 0.1 || p.y < front && (abs(p.x) > 0.48 || p.y < r[shape.cell.lowerBound] + 0.22)
                }
                for i in t { let p = at[Int(i)], end = p.y < shape.rows[0] + 0.12 || p.y > shape.rows.last! - 0.12; soft[Int(i)] = inside ? lines(p) ? 4 : p.y > shape.rows[shape.rows.count - 2] - 1.15 ? 8 : 0 : painted ? 1 : mats[q.paint] == "Black trim" && p.z > 0.62 && (p.y < shape.rows[1] + 0.15 || p.y > shape.rows[shape.rows.count - 2] - 0.15) ? 7 : end && mats[q.paint] != "Black trim" ? 6 : 1 }
            } else if gives { for i in t { soft[Int(i)] = lid[Int(i)] || parts && node == "bonnet" ? 2 : node == "inside" ? 3 : parts && node.hasPrefix("bay") || mats[q.paint] == "Underbody" ? 4 : node == "outside" && bumper.contains(mats[q.paint]) && at[Int(i)].z < 0.578 && abs(at[Int(i)].y) > 1.8 ? 5 : 1 } }
            var o = q
            if gives { o.lo -= V3(repeating: 0.6); o.hi += V3(repeating: 0.6) }
            var place = q.first
            func add(_ l: [UInt32], _ node: Int, _ id: Int, _ new: Bool) {
                guard !l.isEmpty else { return }
                var p = o; p.node = node; p.count = l.count; p.id = id
                if new { p.first = list.count; list += l } else { p.first = place; list.replaceSubrange(place..<place + l.count, with: l); place += l.count }
                pieces.append(p)
            }
            // Each part twice: 1...3 as it was, 4...6 finer. What is in no part has number 0 and is always there.
            func sort(_ t: [UInt32], _ zone: [UInt8]?, _ base: Int) {
                let mat = mats[q.paint], some = !parts && node == "outside"
                var go = [[UInt32]](repeating: [], count: (some ? swaps.count + 1 : 1) * 3)
                for k in stride(from: 0, to: t.count, by: 3) {
                    let s = some ? swap((at[Int(t[k])] + at[Int(t[k + 1])] + at[Int(t[k + 2])]) / 3, mat).map { $0 + 1 } ?? 0 : 0
                    go[s * 3 + Int(zone?[k / 3] ?? 0)] += t[k..<k + 3]
                }
                for (i, l) in go.enumerated() { add(l, i < 3 ? q.node : r.nodeNames.count + i / 3 - 1, zone == nil ? 0 : base + i % 3, base == 4) }
            }
            if skin { sort(plain, stride(from: 0, to: plain.count, by: 3).map { part(plain[$0], plain[$0 + 1], plain[$0 + 2]) }, 1); sort(t, zone, 4) } else { sort(t, nil, 0) }
        }
        let count = n
        if ProcessInfo.processInfo.environment["BENT"] != nil { for i in 0...6 { print("PART", i, pieces.filter { $0.id == i }.reduce(0) { $0 + $1.count / 3 }) } }
        list.withUnsafeBytes { v.append(contentsOf: $0) }
        return (v, count, pieces)
    }

    /// Which points belong to the bonnet: the painted piece that lies by itself over the engine.
    private static func plate(_ r: Room, _ at: [V3], _ list: UnsafePointer<UInt32>) -> [Bool] {
        var root = [Int32](0..<Int32(at.count)), seen: [SIMD3<Int32>: Int32] = [:]
        func top(_ i: Int) -> Int { var i = i; while Int(root[i]) != i { root[i] = root[Int(root[i])]; i = Int(root[i]) }; return i }
        var mine = Set<Int>()
        for q in r.pieces where r.paints[q.paint].u.emit.w < -1.5 && ["", "outside"].contains(r.nodeNames[q.node]) {
            for k in stride(from: q.first, to: q.first + q.count, by: 3) {
                for j in 0..<3 {
                    let i = Int(list[k + j]); mine.insert(i)
                    let p = at[i] * 4000, key = SIMD3(Int32(p.x.rounded()), Int32(p.y.rounded()), Int32(p.z.rounded()))
                    if let o = seen[key] { root[top(i)] = Int32(top(Int(o))) } else { seen[key] = Int32(i) }
                    root[top(i)] = Int32(top(Int(list[k])))
                }
            }
        }
        var lo: [Int: V3] = [:], hi: [Int: V3] = [:]
        for i in mine { let t = top(i); lo[t] = simd_min(lo[t] ?? at[i], at[i]); hi[t] = simd_max(hi[t] ?? at[i], at[i]) }
        let lids = Set(lo.keys.filter { lo[$0]!.z > 0.77 && hi[$0]!.y < -0.6 && lo[$0]!.y > -2.2 && hi[$0]!.x - lo[$0]!.x > 1 })
        return at.indices.map { mine.contains($0) && lids.contains(top($0)) }
    }
    /// Before the picture: writes the folded copy if the shape is a new one.
    func shape(_ h: Harm, _ m: float4x4, _ c: MTLCommandBuffer) {
        u.car = m
        for i in 0..<3 { u.lamp[i] = V4(h.lamps[min(9, i * 4)], h.lamps[min(9, i * 4 + 1)], i < 2 ? h.lamps[i * 4 + 2] : 1, i < 2 ? h.lamps[i * 4 + 3] : 1) }
        u.crack = h.cracks
        if parts { u.lamp[2].w = 0 }
        for (i, n) in Self.swaps.enumerated() where i != 4 && i < 7 { let dead = i < 4 ? h.lamps[i] <= 0.001 : min(h.lamps[i - 1], h.lamps[i + 3]) <= 0.001; room.show((parts ? "" : "old.") + n, parts == dead) }
        if !parts { show(h) }
        // What lies under the bonnet is there once the nose has given way, and most of it only once the bonnet gapes.
        if h.joints.count == bones.at.count {
            if seen != h.version {
                seen = h.version; nose = 0; corner = .zero
                for i in bones.at.indices where bones.at[i].y < -1.9 { nose = max(nose, simd_distance(h.joints[i].xyz, bones.at[i])); if abs(bones.at[i].x) > 0.5 { let s = bones.at[i].x > 0 ? 0 : 1; corner[s] = max(corner[s], simd_distance(h.joints[i].xyz, bones.at[i])) } }
            }
            let open = nose > 0.03, wide = nose > 0.09
            if !own { } else if parts {
                for n in room.nodeNames where n.hasPrefix("bay") { room.show(n, n == "bay.leads" ? wide : n == "bay.whole" ? open && !h.leaks : n == "bay.burst" ? open && h.leaks : open) }
                for n in room.nodeNames where n.hasPrefix("block") || n == "bonnet" { room.show(n, wide) }
            } else { room.show("old.radiator", !open); room.show("old.liner.l", corner.x < 0.06); room.show("old.liner.r", corner.y < 0.06) }
        }
        if held { return }
        // Everybody else's metal is written for every second picture: at sixty of them nobody sees it, and in a pile-up it halves the work.
        skip = !own && running && !skip && !busy
        if skip { return }
        guard shown != h.version || busy || rest > 0, h.joints.count == bones.at.count else { running = false; return }
        shown = h.version; bends += 1
        turn = (turn + 1) % 3
        // Where the bonnet's lock and its hinges went: a stiff sheet takes the middle of what its edge does, and its slant.
        do {
            let s = bones.shape, nx = bones.columns
            func edge(_ y: Float) -> [V4] {
                let j = s.rows.indices.min { abs(s.rows[$0] - y) < abs(s.rows[$1] - y) }!, at = (0..<nx).map { (j * 3 + 2) * nx + $0 }
                let gone = at.map { h.joints[$0].xyz - bones.at[$0] }, x = at.map { bones.at[$0].x }
                return [V4(gone.reduce(V3(), +) / Float(nx), 0), V4(zip(gone, x).reduce(V3()) { $0 + $1.0 * $1.1 } / x.reduce(0) { $0 + $1 * $1 }, 0)]
            }
            u.lock = edge(-2.1); u.hinge = edge(-0.72)
            u.lock[0].w = 0.37
        }
        let q = joints[turn].contents().bindMemory(to: V4.self, capacity: bones.at.count * 2), rows = bones.shape.rows.count, nx = bones.columns
        let roofs = bones.shape.roof.keys.sorted()
        func J(_ i: Int, _ j: Int, _ k: Int) -> Int { k < 3 ? (j * 3 + k) * nx + i : rows * 3 * nx + (j - roofs[0]) * nx + i }
        // How much shorter the metal round a joint has become, along the car and across it.
        func short(_ a: Int, _ b: Int) -> Float { let l = simd_distance(bones.at[a], bones.at[b]); return simd_clamp(1 - simd_distance(h.joints[a].xyz, h.joints[b].xyz) / l, 0, 0.92) }
        for i in bones.at.indices { q[i * 2] = V4(h.joints[i].xyz - bones.at[i], h.joints[i].w); q[i * 2 + 1] = V4(0, 0, i < h.rub.count ? h.rub[i] : 0, 0) }
        if !own { together(q, rows, nx); u.hinge[1] = V4(q[J(nx - 1, 0, 1) * 2].y, q[J(0, 0, 1) * 2].y, 0, u.hinge[1].w) }       // how far each front corner was pushed back: the wing behind it gets a crease
        for k in 0..<4 {
            let list = k < 3 ? Array(0..<rows) : roofs
            for j in list { for i in 0..<nx {
                var a: Float = 0, n: Float = 0, b: Float = 0, m: Float = 0
                if list.contains(j - 1) { a += short(J(i, j, k), J(i, j - 1, k)); n += 1 }
                if list.contains(j + 1) { a += short(J(i, j, k), J(i, j + 1, k)); n += 1 }
                if i > 0 { b += short(J(i, j, k), J(i - 1, j, k)); m += 1 }
                if i + 1 < nx { b += short(J(i, j, k), J(i + 1, j, k)); m += 1 }
                q[J(i, j, k) * 2 + 1].x = a / max(n, 1); q[J(i, j, k) * 2 + 1].y = b / max(m, 1)
            } }
        }
        // Which joints have moved since: only what hangs on them is written again.
        let all = bones.at.count
        if sent.count != all * 2 { sent = [V4](repeating: V4(), count: all * 2); late = late.map { _ in [Bool](repeating: true, count: all) } }
        var stir = [Bool](repeating: false, count: all), front = false
        for i in 0..<all {
            let a = simd_abs(q[i * 2] - sent[i * 2]), b = simd_abs(q[i * 2 + 1] - sent[i * 2 + 1])
            guard max(a.x, a.y, a.z) > 0.0003 || max(a.w, b.x, b.y, b.z) > 0.002 || busy && simd_length_squared(q[i * 2].xyz) > 0.000009 else { continue }
            stir[i] = true; sent[i * 2] = q[i * 2]; sent[i * 2 + 1] = q[i * 2 + 1]
            if bones.at[i].y < ends.0 + 0.1 { front = true }
        }
        var wide = stir                                                      // and their neighbours, for the slopes
        for k in 0..<4 { let list = k < 3 ? Array(0..<rows) : roofs; for j in list { for i in 0..<nx where stir[J(i, j, k)] {
            for b in max(0, j - 1)...min(rows - 1, j + 1) { for a in max(0, i - 1)...min(nx - 1, i + 1) { if k < 3 { wide[J(a, b, k)] = true; if k == 2, roofs.contains(b) { wide[J(a, b, 3)] = true } } else if roofs.contains(b) { wide[J(a, b, 3)] = true; wide[J(a, b, 2)] = true } } }
        } } }
        for l in 0..<6 { for i in 0..<all where wide[i] { late[l][i] = true } }
        let first = running ? half : 0
        for i in 0..<all { q[i * 2 + 1].w = (wide[i] ? 1 : 0) + ((running ? late[first][i] : late.contains { $0[i] }) ? 2 : 0) }
        u.lock[1].w = front ? 1 : 0; if front { for l in 0..<6 { pressed[l] = true } }
        u.hinge[0].w = (running ? pressed[first] : true) ? 1 : 0
        guard let e = c.makeComputeCommandEncoder(descriptor: Meter.compute("bent")) else { return }
        e.label = "Bend"
        e.setComputePipelineState(state)
        e.setBuffer(cut.all, offset: 0, index: 0); e.setBuffer(room.gone, offset: 0, index: 1); e.setBuffer(cut.soft, offset: 0, index: 2)
        let b = u.bytes
        e.setBytes(b, length: b.count * 16, index: 3)
        e.setBuffer(joints[turn], offset: 0, index: 4)
        for (from, n) in runs where wide.contains(true) {
            var first = UInt32(from)
            e.setBytes(&first, length: 4, index: 5)
            e.dispatchThreads(MTLSize(width: n, height: 1, depth: 1), threadsPerThreadgroup: MTLSize(width: state.threadExecutionWidth, height: 1, depth: 1))
        }
        if lent { e.endEncoding(); return }
        e.setComputePipelineState(lays)
        e.setTexture(way, index: 0); e.setTexture(hurt, index: 1)
        // All six with the first picture of a crash; then one of them each time, and what is left over follows with the next.
        let n = running ? 1 : 6
        for l in first..<first + n { late[l] = [Bool](repeating: false, count: all); pressed[l] = false }
        rest = !running ? 0 : moved2 == h.version ? rest - 1 : 5; half = (first + n) % 6; moved2 = h.version; running = true
        for k in first..<first + n {
            var leaf = Int32(k)
            e.setBytes(&leaf, length: 4, index: 5)
            e.dispatchThreads(MTLSize(width: size.0, height: size.1, depth: 1), threadsPerThreadgroup: MTLSize(width: lays.threadExecutionWidth, height: max(1, lays.maxTotalThreadsPerThreadgroup / lays.threadExecutionWidth), depth: 1))
        }
        e.endEncoding()
    }
    /// How the thin things at nose and tail follow, for the picture only: the apron hangs on the bumper and goes in with it, and no row is pressed through the one behind it.
    private func together(_ q: UnsafeMutablePointer<V4>, _ rows: Int, _ nx: Int) {
        for (row, step) in [(0, 1), (rows - 1, -1)] { let out: Float = step > 0 ? 1 : -1                  // out: the way in, along y
            for i in 0..<nx {
                for j in [row, row + step] {
                    let low = (j * 3) * nx + i, mid = (j * 3 + 1) * nx + i, a = q[low * 2].y * out, b = q[mid * 2].y * out
                    if b > a { q[low * 2].y = (a + (b - a) * 0.9) * out }
                }
                for k in 0..<3 { var j = row
                    for _ in 0..<2 {                                         // what stands in the way goes along
                        let a = (j * 3 + k) * nx + i, b = ((j + step) * 3 + k) * nx + i, gap = (bones.at[b].y - bones.at[a].y) * out, now = gap + (q[b * 2].y - q[a * 2].y) * out
                        if now < gap * 0.35 { q[b * 2].y += (gap * 0.35 - now) * out }
                        j += step
                    }
                }
            }
        }
    }
    /// Finer only where it is bent.
    private func show(_ h: Harm) {
        guard h.joints.count == bones.at.count, told != h.version || room.shown == nil else { return }
        if h.version < told { worked = [false, false, false] }               // mended in between
        told = h.version
        for (i, q) in bones.at.enumerated() {
            let z = q.y < ends.0 - 0.01 ? 0 : q.y > ends.1 + 0.01 ? 2 : 1
            if !worked[z], simd_distance_squared(h.joints[i].xyz, q) > 0.000016 || h.joints[i].w > 0.01 || i < h.rub.count && h.rub[i] > 0.05 { worked[z] = true }
        }
        var bits: UInt32 = 1
        for z in 0..<3 { bits |= worked[z] ? 16 << UInt32(z) : 2 << UInt32(z) }
        room.shown = [bits]
    }
    private var worked = [false, false, false], pressed = [Bool](repeating: true, count: 6), told = 0
    private var sent: [V4] = [], late = [[Bool]](repeating: [], count: 6)       // what the points were last written from; which joints have moved since each sheet was
    /// What the shaders of a bent car ask for besides the rest.
    func bind(_ e: MTLRenderCommandEncoder) {
        let b = u.bytes
        e.setVertexBuffer(cut.soft, offset: 0, index: 9)
        e.setFragmentBytes(b, length: b.count * 16, index: 12)
        e.setFragmentTexture(pane, index: 41); e.setFragmentTexture(scuff, index: 42); e.setFragmentTexture(way, index: 43); e.setFragmentTexture(hurt, index: 44); e.setFragmentTexture(crumbs, index: 45)
    }
    /// What it costs in memory besides the car as it was; the player's with everything that all of them share, any other without its cut.
    var bytes: Int { (lent ? 0 : way.allocatedSize + hurt.allocatedSize) + room.gone!.length + joints.reduce(0) { $0 + $1.length } + (own ? cut.bytes + (lent ? 0 : [scuff, pane, crumbs].reduce(0) { $0 + ($1?.allocatedSize ?? 0) }) : 0) }
}
