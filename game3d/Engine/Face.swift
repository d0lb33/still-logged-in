import Foundation
import Metal
import simd

// A person near enough to talk to.
//
//   let sam = try FaceModel(folder: packs/people/sam, device: device, queue: queue, library: library)       // slow: call it away from the main thread
//   sam.place = where the middle between the eyes is, and which way the person faces (along -y)               // no scale
//   sam.weights[sam.shape("jawOpen")] = 0.3        // any time, any number of them; sam.shapes has the names; nothing is allocated
//   sam.look(yaw: 10, pitch: -4)                   // eyes, in degrees, and the lids follow; sam.gaze moves only the balls
//   sam.turn = simd_quatf(...)  sam.shift = ...    // the head on the neck
//   sam.take(lips.face(talk, now: t), channels: lips.channels, toward: eye, dt: dt)      // instead of the three above: one moment of Slice/lips.json, eyes meeting `eye`
//   sam.wet = 0.22                                 // 0 dry ... 0.4 streaming
//   sam.lamps = [FaceLamp(at:, color:, size:)]     // in the world. As many as you like: the strongest two throw shadows, the others are light from their side
//   sam.even = V3(...)                             // light from all round. sam.airMap and sam.probes add the city's own
//   sam.quality.scatter = 1 ...                    // all of it live
//
//   sam.prepare(commands, view: FaceView(viewProj:, eye:, pixel:), time: t)      // once a picture, before your render pass
//   sam.solids(encoder)                            // in a pass of rg11b10Float and depth32Float (nearer is greater), `samples` samples
//   ... your own glass behind the person ...
//   sam.clear(encoder)                             // tears, drops, lenses: last
//
// At most three pictures may be on their way at a time, as with Renderer.slots.
// To sit in a car: sam.sit(renderer, car, seat:) once, and sam.occluders to let its pillars throw their shadows.
// In the city: sam.ride(...) instead of prepare; it does all of that, and turns the street lamps into sam.lamps. Uses buffer 28 so that the city's own buffer 1 stays.

/// One lamp. color: what a white wall facing it at one metre sends back.
struct FaceLamp { var at: V3, color: V3, size: Float = 0.1, on = true, inside = false, beam = false
    /// Off, for the tests: another car's lamps as they were, white and with hard edges.
    static var soft = true
    /// Another car's headlamps on a face, or nil if they don't reach it. m: the car. A car close behind would bleach dark skin; no more than about `most` arrives, whatever the distance.
    static func beam(_ m: float4x4, _ on: Float, on here: V3, lift: Float = 1) -> FaceLamp? {
        let at = m.columns.3.xyz + m.columns.2.xyz * 0.68 - m.columns.1.xyz * 2.2, d = here - at, far = simd_length(d), k = simd_dot(d / max(far, 0.1), -m.columns.1.xyz)
        guard on > 0, far < 60, k > 0.5 else { return nil }
        var c = 60 * on * pow((k - 0.5) * 2, 6) * (1 - far / 60) * lift
        if soft { let e = c / (far * far + 1); if e > most { c *= most * (1 + 0.35 * log(e / most)) / e } }
        return FaceLamp(at: at, color: V3(1, 0.88, 0.70) * c, size: 0.5, beam: soft)
    }
    static let most: Float = 0.9
    /// From the city's list: w 1 a tall lamp, 0 an old lantern, below 0 lightning, -w its strength.
    static func color(_ p: V4) -> V3 { p.w < 0 ? V3(0.68, 0.79, 1.0) * (-p.w * 900) : p.w > 0.5 ? V3(1, 0.5, 0.17) * 47 : V3(1, 0.36, 0.085) * 24 }
}       // inside: shines within the car, and nothing much stands between it and the face
/// Broad light from one side. broad: 0 a small sky, 1 half of it.
struct FaceGlow { var way: V3, color: V3, broad: Float = 1, outside = false }
struct FaceView { var viewProj: float4x4, eye: V3, pixel: Float }                              // pixel: how wide one is at a metre
struct FaceQuality: Equatable {
    var scatter = 2                // 0 none, 1 by curvature, 2 spread on the skin's own picture
    var gather = 1024              // size of that picture
    var shadow = 1024, shadows = 2
    var hair: Float = 1            // share of the strands
    var hairShadow: Float = 0.25
    var thinnest: Float = 1.4      // no hair is drawn narrower than this many pixels; it is let fade instead
    var detail = 0                 // 1 halves every picture on the skin, 2 quarters them
    var drops = true, creases = true
    var edges = true               // soft edges where the seat or a window's frame shades another car's lamps
    /// Little memory and nothing else: what only costs time stays, until heat or late pictures ask for `light`.
    static let lean = FaceQuality(gather: 512, shadow: 768, detail: 1)
    /// For a hot phone, or one that is late.
    static let light = FaceQuality(scatter: 1, gather: 512, shadow: 768, shadows: 2, hair: 0.45, hairShadow: 0.1, thinnest: 1.0, detail: 1, drops: false, creases: true)
    /// Jules at the wheel, behind wet glass: 2 all that can be told from there, 1 less of it.
    static func wheel(_ level: Int) -> FaceQuality { FaceQuality(scatter: 1, gather: 512, shadow: 512, shadows: level > 1 ? 2 : 1, hair: level > 1 ? 0.45 : 0.28, hairShadow: level > 1 ? 0.10 : 0.05, thinnest: 1.4, detail: 0, drops: false, creases: true) }
}

private struct FaceFile: Decodable {
    struct Ball: Decodable { var at: V3, r: Float, count: Int, first: Int }
    struct Iris: Decodable { var R: Float, iris: Float, pupil: Float, span: Float }
    struct Hair: Decodable { var points: Int, strands: Int, full: Int, r: [Float], reach: Float? }       // reach: how far a point may lie from its root, in metres
    struct Group: Decodable { var kind: Int, first: Int, count: Int, points: Int, axis: V3, spread: Float, at: V3, r: Float }
    struct Run: Decodable { var at: Int, count: Int, stride: Int }
    var name: String, ranges: [String: [Int]], draws: [String: [Int]], shapes: [String], pivot: V3, balls: [Ball], iris: Iris, hair: [String: Hair], groups: [Group], stiff: [String: [Int]], points: Int, cage: Int, arrays: [String: Run], pictures: [String], dye: V4?, rest: [String: Float]?, bust: Int?       // dye: the hair's colour, and how rough it is; rest: shapes that are never quite at nought; bust: how much of the neck shows above the bust's own shirt
}

/// Mirrors `FaceU` in Face.metal.
private struct FaceU {
    var mvp = matrix_identity_float4x4, lampM = (matrix_identity_float4x4, matrix_identity_float4x4)
    var eye = V4(), lampAt = (V4(), V4(), V4(), V4()), lampColor = (V4(0, 0, 0, -1), V4(0, 0, 0, -1), V4(0, 0, 0, -1), V4(0, 0, 0, -1)), depth = (V4(), V4())
    var back = (V4(), V4(), V4()), out = (V4(), V4(), V4()), ball = (V4(), V4()), gaze = (V4(), V4(), V4(), V4(), V4(), V4())
    var iris = V4(), fold = V4(), info = V4(), lens = (V4(), V4()), lensUp = V4(), probe = V4(), inside = V4(), sheer = V4()
}
private struct FaceRig { var turn = V4(0, 0, 0, 1), pivot = V4(), shift = V4(), ball = (V4(), V4()), ahead = (V4(), V4()), grab = (FaceGrab(), FaceGrab()) }
/// A finger that holds the skin, in the head's own space at rest: where, w = how far round it the skin moves; which way out is; how far it is pulled.
struct FaceGrab { var at = V4(), out = V4(), pull = V4() }
private struct Lobe { var way = V4(), color = V4() }
private struct AirU { var lobe = (Lobe(), Lobe(), Lobe(), Lobe(), Lobe(), Lobe(), Lobe(), Lobe()), even = V4(), count = V4(), grid = V4(), at = V4() }
private struct HairU { var first: UInt32 = 0, points: UInt32 = 0, count: UInt32 = 0, k: UInt32 = 0, thick = V4(), what = V4(), dye = V4() }

/// A picture with all its sizes in one file; only the sizes that can be seen are kept.
final class FacePicture {
    let url: URL, device: MTLDevice, format: MTLPixelFormat, width: Int, height: Int
    private var at: [(Int, Int)] = []
    private(set) var texture: MTLTexture, top: Int
    private var wanted: Int, busy = false
    private let lock = NSLock()
    private var arrived: (MTLTexture, Int)?

    init(_ url: URL, device: MTLDevice, top: Int) throws {
        (self.url, self.device) = (url, device)
        let d = try Data(contentsOf: url, options: .alwaysMapped)
        guard d.count > 68, d[1] == 0x4B, d[2] == 0x54, d[3] == 0x58 else { throw PackFault.damaged(url.lastPathComponent) }
        let n = d.withUnsafeBytes { b in (0..<13).map { Int(b.loadUnaligned(fromByteOffset: 12 + $0 * 4, as: UInt32.self)) } }
        guard n[4] == 0x93B0 || n[4] == 0x93D0 else { throw PackFault.damaged(url.lastPathComponent) }
        format = n[4] == 0x93D0 ? .astc_4x4_srgb : .astc_4x4_ldr
        (width, height) = (n[6], n[7])
        var o = 64 + n[12]
        for _ in 0..<max(1, n[11]) {
            guard o + 4 <= d.count else { break }
            let size = d.withUnsafeBytes { Int($0.loadUnaligned(fromByteOffset: o, as: UInt32.self)) }
            at.append((o + 4, size)); o += 4 + ((size + 3) & ~3)
        }
        self.top = min(top, at.count - 1); wanted = self.top
        texture = Self.read(d, device, format, width, height, at, self.top)
    }
    private static func read(_ d: Data, _ device: MTLDevice, _ f: MTLPixelFormat, _ w: Int, _ h: Int, _ at: [(Int, Int)], _ top: Int) -> MTLTexture {
        let t = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: f, width: max(1, w >> top), height: max(1, h >> top), mipmapped: false)
        t.mipmapLevelCount = at.count - top; t.usage = .shaderRead; t.storageMode = .shared
        let o = device.makeTexture(descriptor: t)!
        d.withUnsafeBytes { b in
            for k in top..<at.count { let (x, y) = (max(1, w >> k), max(1, h >> k)); o.replace(region: MTLRegionMake2D(0, 0, x, y), mipmapLevel: k - top, withBytes: b.baseAddress! + at[k].0, bytesPerRow: (x + 3) / 4 * 16) }
        }
        return o
    }
    /// Asks for a size (0 is the largest) and takes one that has come. Never waits.
    func want(_ k: Int) {
        lock.lock()
        if let a = arrived { (texture, top) = a; arrived = nil }
        let idle = !busy
        lock.unlock()
        let k = min(max(0, k), at.count - 1)
        guard idle, k < top || k > top + 1 else { return }                                      // one size too many is kept, so that nothing flickers between two
        wanted = k; busy = true
        DispatchQueue.global(qos: .utility).async { [self] in
            let t = (try? Data(contentsOf: url, options: .alwaysMapped)).map { Self.read($0, device, format, width, height, at, k) }
            lock.lock(); if let t { arrived = (t, k) }; busy = false; lock.unlock()
        }
    }
    var bytes: Int { texture.allocatedSize }
}

/// How long each step takes on the chip. For looking into it only: FaceModel.clock = FaceClock(device).
final class FaceClock {
    let marks: MTLCounterSampleBuffer; private(set) var names: [String] = []
    init?(_ d: MTLDevice) {
        guard d.supportsCounterSampling(.atStageBoundary), let s = d.counterSets?.first(where: { $0.name == MTLCommonCounterSet.timestamp.rawValue }) else { return nil }
        let q = MTLCounterSampleBufferDescriptor(); q.counterSet = s; q.sampleCount = 128; q.storageMode = .shared
        guard let b = try? d.makeCounterSampleBuffer(descriptor: q) else { return nil }
        marks = b
    }
    func start() { names = [] }
    func render(_ d: MTLRenderPassDescriptor, _ n: String) {
        guard names.count < 32 else { return }
        let a = d.sampleBufferAttachments[0]!, i = names.count * 4; names.append(n); a.sampleBuffer = marks
        (a.startOfVertexSampleIndex, a.endOfVertexSampleIndex, a.startOfFragmentSampleIndex, a.endOfFragmentSampleIndex) = (i, i + 1, i + 2, i + 3)
    }
    func compute(_ d: MTLComputePassDescriptor, _ n: String) {
        guard names.count < 32 else { return }
        let a = d.sampleBufferAttachments[0]!, i = names.count * 4; names.append(n); a.sampleBuffer = marks
        (a.startOfEncoderSampleIndex, a.endOfEncoderSampleIndex) = (i, i + 1)
    }
    /// Milliseconds: points, dots.
    func read() -> [(String, Double, Double)] {
        guard !names.isEmpty, let d = try? marks.resolveCounterRange(0..<(names.count * 4)) else { return [] }
        let t = d.withUnsafeBytes { Array($0.bindMemory(to: MTLCounterResultTimestamp.self)).map(\.timestamp) }
        func ms(_ a: Int, _ b: Int) -> Double { t[a] == 0 || t[b] == .max || t[a] == .max || t[b] < t[a] ? 0 : Double(t[b] - t[a]) / 1e6 }
        return names.enumerated().map { ($1, ms($0 * 4, $0 * 4 + 1), $0 * 4 + 3 < t.count ? ms($0 * 4 + 2, $0 * 4 + 3) : 0) }
    }
}

final class FaceModel {
    /// Names of the shapes, in the order of `weights`.
    let shapes: [String]
    var weights: [Float]
    var place = matrix_identity_float4x4
    var turn = simd_quatf(ix: 0, iy: 0, iz: 0, r: 1), shift = V3()
    /// Degrees, to the person's left and up, on top of what the eyeLook shapes say.
    var gaze = SIMD2<Float>()
    var wet: Float = 0.22
    var lamps: [FaceLamp] = [], glows: [FaceGlow] = [], even = V3()
    /// The city's light grid: picture, corner and size of it, height of the ground, how strong.
    var airMap: (map: MTLTexture, grid: V4, ground: Float, power: Float)?
    /// What eyes and glasses mirror: two places where a reflection was taken, and how much of the second.
    var probes: (a: Room, i: Int, b: Room, j: Int, mix: Float)?
    /// Light on the lining of the car, when sitting in one.
    var cabinLight = V3(repeating: 0.02)
    /// Draws whatever else can stand between a lamp and the face. The matrix takes points of the person's space.
    var occluders: ((MTLRenderCommandEncoder, float4x4) -> Void)?
    var quality = FaceQuality()
    /// Two fingers at most; one with no reach holds nothing.
    var grabs = (FaceGrab(), FaceGrab())
    var glasses = true, shirt = true
    /// For clothes that lie closer to the nape than the skin under them goes: behind, the neck ends inside the collar; in front it goes down to the T-shirt's band, for an open one.
    var high = false { didSet { if high, clothed == nil { clothed = front() } } }
    private var clothed: (list: MTLBuffer, count: Int)?
    private func front() -> (MTLBuffer, Int)? {
        guard let r = file.draws["neck"], let ix = at["index"], let st = at["starts"], let sc = at["stencil"], let cg = at["cage"] else { return nil }
        let d = data.contents(), list = (d + ix).assumingMemoryBound(to: UInt32.self) + r[0], first = (d + st).assumingMemoryBound(to: UInt32.self), w = (d + sc).assumingMemoryBound(to: UInt16.self), cage = (d + cg).assumingMemoryBound(to: V4.self)
        // how high the T-shirt's band lies, 11 mm apart from the middle outwards (neck_ring in build/people/sam_body_contract.json): below it there is only cloth to be seen
        let ring: [Float] = [-0.2093, -0.2078, -0.2040, -0.1978, -0.1910, -0.1835, -0.1782, -0.1740, -0.1657]
        func band(_ x: Float) -> Float { let q = min(x / 0.011, 7.999), i = Int(q); return ring[i] + (ring[i + 1] - ring[i]) * (q - Float(i)) }
        func shows(_ v: UInt32) -> Bool { var p = V3(); for k in Int(first[Int(v)])..<Int(first[Int(v) + 1]) { let c = cage[Int(w[k * 4])]; p += Float(Float16(bitPattern: w[k * 4 + 1])) * V3(c.x, c.y, c.z) }; if p.y < 0.133, p.z < band(abs(p.x)) - 0.0070 - 0.11 * min(abs(p.x), 0.07) { return false }; return p.y < file.pivot.y + 0.025 || p.z > file.pivot.z - 0.034 }
        var keep = [UInt32](); for t in stride(from: 0, to: r[1], by: 3) where shows(list[t]) && shows(list[t + 1]) && shows(list[t + 2]) { keep += [list[t], list[t + 1], list[t + 2]] }
        return keep.isEmpty ? nil : data.device.makeBuffer(bytes: keep, length: keep.count * 4).map { ($0, keep.count) }
    }
    /// Dioptres of the glasses; nought for window glass.
    var strength: Float = -1.75
    private(set) var triangles = 0
    var clock: FaceClock?

    let device: MTLDevice
    private let file: FaceFile, data: MTLBuffer, at: [String: Int], queue: MTLCommandQueue
    private let bend, fine, mouth, lid, airPipe, farPipe: MTLComputePipelineState
    private var draw: [String: MTLRenderPipelineState] = [:]
    private let cagePosed, posed, lids, sh: MTLBuffer
    private var ring: [MTLBuffer] = [], slot = 0, u = FaceU(), lit = 0
    private var skin: [String: FacePicture] = [:]
    private let write, read, near: MTLDepthStencilState
    private var dark: MTLTexture!, away: MTLTexture!, gathered: MTLTexture!, half: MTLTexture!, metric: MTLTexture!, made = FaceQuality(shadow: 0), measured = false
    private var cabin: MTLTexture, seated = false
    private let noProbe: MTLTexture, noAir: MTLTexture
    private var strips: [Int: (MTLBuffer, Int)] = [:]
    private var index: [String: Int] = [:]
    private var lensAt: [V4] = [], lensUp = V3(0, -1, 0)
    private let cut: Float = 0.8
    private var used: Float = 1
    private var headPlace = matrix_identity_float4x4, view = FaceView(viewProj: matrix_identity_float4x4, eye: V3(), pixel: 0.001), eyeIn = V3()
    private static let wAt = 1024, rigAt = 1536, airAt = 1792

    init(folder: URL, device: MTLDevice, queue: MTLCommandQueue, library: MTLLibrary, samples: Int = 4, hdr: MTLPixelFormat = .rg11b10Float) throws {
        (self.device, self.queue) = (device, queue)
        file = try JSONDecoder().decode(FaceFile.self, from: Data(contentsOf: folder.appendingPathComponent("face.json")))
        let raw = try Data(contentsOf: folder.appendingPathComponent("face.bin"), options: .alwaysMapped)
        for r in file.arrays.values where r.at + r.count * r.stride > raw.count { throw PackFault.damaged("face.bin") }
        data = raw.withUnsafeBytes { device.makeBuffer(bytes: $0.baseAddress!, length: raw.count, options: .storageModeShared)! }
        at = file.arrays.mapValues(\.at)
        shapes = file.shapes
        weights = [Float](repeating: 0, count: shapes.count)
        if let r = file.rest { resting = shapes.map { r[$0] ?? 0 } }
        for (i, n) in shapes.enumerated() { index[n] = i }
        func compute(_ n: String) throws -> MTLComputePipelineState {
            guard let f = library.makeFunction(name: n) else { throw PackFault.damaged(n) }
            return try device.makeComputePipelineState(function: f)
        }
        (bend, fine, mouth, lid, airPipe, farPipe) = (try compute("faceBend"), try compute("faceFine"), try compute("faceMouth"), try compute("faceLids"), try compute("faceAir"), try compute("faceAway"))
        func private_(_ n: Int) -> MTLBuffer { device.makeBuffer(length: n, options: .storageModePrivate)! }
        (cagePosed, posed, lids, sh) = (private_(file.cage * 16), private_(file.points * 48), private_(file.balls.reduce(0) { $0 + $1.count } * 8), private_(9 * 16))
        for _ in 0..<3 { ring.append(device.makeBuffer(length: 4096, options: .storageModeShared)!) }

        func depth(_ f: MTLCompareFunction, _ w: Bool) -> MTLDepthStencilState { let d = MTLDepthStencilDescriptor(); d.depthCompareFunction = f; d.isDepthWriteEnabled = w; return device.makeDepthStencilState(descriptor: d)! }
        (write, read, near) = (depth(.greater, true), depth(.greaterEqual, false), depth(.less, true))

        func plain(_ type: MTLTextureType) -> MTLTexture {
            let d = MTLTextureDescriptor(); d.textureType = type; d.pixelFormat = .rgba16Float; d.usage = .shaderRead; d.storageMode = .shared
            if type == .type2DArray { d.arrayLength = 12 }
            let t = device.makeTexture(descriptor: d)!, z = [UInt16](repeating: 0, count: 4)
            for s in 0..<(type == .type2DArray ? 12 : 6) { t.replace(region: MTLRegionMake2D(0, 0, 1, 1), mipmapLevel: 0, slice: s, withBytes: z, bytesPerRow: 8, bytesPerImage: 8) }
            return t
        }
        (noProbe, noAir, cabin) = (plain(.typeCubeArray), plain(.type2DArray), plain(.typeCube))

        for n in file.pictures { skin[n] = try FacePicture(folder.appendingPathComponent("\(n).ktx"), device: device, top: n.hasPrefix("skin") ? 3 : n == "eye" ? 0 : 2) }

        func pipe(_ name: String, _ v: String, _ f: String?, _ format: MTLPixelFormat, _ n: Int, depth: Bool, blend: Bool = false) throws {
            let d = MTLRenderPipelineDescriptor(); d.label = "face " + name
            d.vertexFunction = library.makeFunction(name: v)
            if let f { d.fragmentFunction = library.makeFunction(name: f) }
            d.rasterSampleCount = n
            if depth { d.depthAttachmentPixelFormat = .depth32Float }
            let c = d.colorAttachments[0]!; c.pixelFormat = format
            if blend { c.isBlendingEnabled = true; (c.sourceRGBBlendFactor, c.destinationRGBBlendFactor) = (.one, .oneMinusSourceAlpha) }
            draw[name] = try device.makeRenderPipelineState(descriptor: d)
        }
        try pipe("skin", "faceSkinVertex", "faceSkinFragment", hdr, samples, depth: true)
        try pipe("wet", "faceWetVertex", "faceWetFragment", hdr, samples, depth: true)
        try pipe("eye", "faceEyeVertex", "faceEyeFragment", hdr, samples, depth: true)
        try pipe("hair", "faceHairVertex", "faceHairFine", hdr, samples, depth: true)
        try pipe("stiff", "faceStiffVertex", "faceStiffFragment", hdr, samples, depth: true)
        try pipe("tear", "faceWetVertex", "faceTearFragment", hdr, samples, depth: true, blend: true)
        try pipe("bead", "faceBeadVertex", "faceBeadFragment", hdr, samples, depth: true)
        try pipe("run", "faceRunVertex", "faceTearFragment", hdr, samples, depth: true, blend: true)
        try pipe("lens", "faceStiffVertex", "faceLensFragment", hdr, samples, depth: true, blend: true)
        try pipe("dark", "faceDark", nil, .invalid, 1, depth: true)
        try pipe("dark-stiff", "faceDarkStiff", nil, .invalid, 1, depth: true)
        try pipe("dark-car", "faceDarkCar", nil, .invalid, 1, depth: true)
        try pipe("dark-hair", "faceHairDark", nil, .invalid, 1, depth: true)
        try pipe("gather", "faceSkinFlat", "faceSkinGather", .rgba16Float, 1, depth: false)
        try pipe("metric", "faceSkinFlat", "faceSkinMetric", .rgba16Float, 1, depth: false)
        try pipe("spread", "fullVertex", "faceSkinSpread", .rgba16Float, 1, depth: false)
        try pipe("cabin", "faceCabinVertex", "faceCabinFragment", .rgba16Float, 1, depth: true)

        for h in file.hair.values { for m in [h.points, (h.points - 2) / 2 + 2] where strips[m] == nil {
            var l: [UInt16] = []
            for s in 0..<16 { for j in 0..<(m - 1) { let a = UInt16((s * m + j) * 2); l += [a, a + 1, a + 2, a + 2, a + 1, a + 3] } }
            strips[m] = (device.makeBuffer(bytes: l, length: l.count * 2, options: .storageModeShared)!, l.count)
        } }
        // the middles of the two glasses
        if let r = file.stiff["lens"], let v = at["stiff"], let i = at["stiffindex"] {
            var lo = [V3(repeating: 9), V3(repeating: 9)], hi = [V3(repeating: -9), V3(repeating: -9)]
            for k in 0..<r[1] {
                let n = Int((data.contents() + i).load(fromByteOffset: (r[0] + k) * 4, as: UInt32.self)), q = (data.contents() + v + n * 20).assumingMemoryBound(to: Float.self), p = V3(q[0], q[1], q[2]), s = p.x > 0 ? 0 : 1
                lo[s] = simd_min(lo[s], p); hi[s] = simd_max(hi[s], p)
            }
            for s in 0..<2 { let d = hi[s] - lo[s]; lensAt.append(V4((lo[s] + hi[s]) / 2, max(d.x, d.z) / 2)) }
        }
    }

    func shape(_ n: String) -> Int { index[n] ?? 0 }
    /// Where the eyes look, in degrees to the person's left and up; the lids go with them.
    func look(yaw: Float, pitch: Float) {
        func set(_ n: String, _ v: Float) { if let i = index[n] { weights[i] = max(0, v) } }
        set("eyeLookOut_L", yaw / 34); set("eyeLookIn_L", -yaw / 34); set("eyeLookIn_R", yaw / 34); set("eyeLookOut_R", -yaw / 34)
        for q in ["_L", "_R"] { set("eyeLookUp" + q, pitch / 27); set("eyeLookDown" + q, -pitch / 30) }
    }
    private var route: [Int] = [], routed = 0, met = SIMD2<Float>()
    /// One moment of a recorded face: shapes by name, then headYaw, headPitch, headRoll, meet, breath. toward: whom the eyes meet, in the world.
    func take(_ a: [Float], channels: [String], toward: V3?, dt: Float) {
        if routed != channels.count {
            let own = ["headYaw": -2, "headPitch": -3, "headRoll": -4, "meet": -5, "breath": -6]
            route = channels.map { index[$0] ?? own[$0] ?? -1 }; routed = channels.count
        }
        var h = V3(), meet: Float = 0, breath: Float = 0
        for i in 0..<min(a.count, route.count) {
            switch route[i] {
            case -1: break
            case -2: h.x = a[i]
            case -3: h.y = a[i]
            case -4: h.z = a[i]
            case -5: meet = a[i]
            case -6: breath = a[i]
            default: weights[route[i]] = a[i]
            }
        }
        // the head follows the eyes, a little later and a third of the way
        let e = 1 - exp(-dt / 0.09); met.x += (meet - met.x) * e; met.y += (met.x - met.y) * e
        let p = toward.map { (place.inverse * V4($0, 1)).xyz }, side: Float = p.map { simd_clamp($0.x / max(0.01, simd_length(SIMD2($0.x, $0.y))) / 0.4, -1, 1) } ?? 1, d = Float.pi / 180
        turn = neck.turn * simd_quatf(angle: (h.x + 13 * side * met.y) * d, axis: V3(0, 0, 1)) * simd_quatf(angle: -h.y * d, axis: V3(1, 0, 0)) * simd_quatf(angle: h.z * d, axis: V3(0, 1, 0))
        shift = neck.shift + V3(0, 0, 0.0012 * breath)
        guard let p, meet > 0 else { return }
        let to = turn.inverse.act(p - file.pivot - shift) + file.pivot
        for (i, b) in file.balls.prefix(2).enumerated() {
            let q = i == 0 ? eyesL : eyesR, s: Float = i == 0 ? 1 : -1, u = to - b.at
            let y = 34 * (weights[q.x] - weights[q.y]) * s + meet * simd_clamp(atan2(u.x, -u.y) / d, -38, 38), v = 27 * weights[q.z] - 30 * weights[q.w] + meet * atan2(u.z, simd_length(SIMD2(u.x, u.y))) / d
            weights[q.x] = max(0, y * s) / 34; weights[q.y] = max(0, -y * s) / 34; weights[q.z] = max(0, v) / 27; weights[q.w] = max(0, -v) / 30
        }
    }
    /// One moment of a face that Acting.swift plays: shapes by name as in `take`, but head and eyes are given, in degrees to the person's left and up. head: yaw, pitch, roll against the chest; eyes: against the head. near: how far off what they look at is.
    func act(_ a: [Float], channels: [String], head h: V3, eyes g: SIMD2<Float>, near: Float) {
        if routed != channels.count {
            let own = ["headYaw": -2, "headPitch": -3, "headRoll": -4, "meet": -5, "breath": -6]
            route = channels.map { index[$0] ?? own[$0] ?? -1 }; routed = channels.count
        }
        var breath: Float = 0; let d = Float.pi / 180
        for i in 0..<min(a.count, route.count) { if route[i] >= 0 { weights[route[i]] = a[i] } else if route[i] == -6 { breath = a[i] } }
        played = (simd_quatf(angle: h.x * d, axis: V3(0, 0, 1)) * simd_quatf(angle: -h.y * d, axis: V3(1, 0, 0)) * simd_quatf(angle: h.z * d, axis: V3(0, 1, 0)), 0.0012 * breath)
        turn = neck.turn * played.turn; shift = neck.shift + V3(0, 0, played.rise)
        for (i, b) in file.balls.prefix(2).enumerated() {
            let q = i == 0 ? eyesL : eyesR, s: Float = i == 0 ? 1 : -1, y = simd_clamp(g.x - atan2(b.at.x, max(0.25, near)) / d, -38, 38)
            weights[q.x] = max(0, y * s) / 34; weights[q.y] = max(0, -y * s) / 34; weights[q.z] = max(0, g.y) / 27; weights[q.w] = max(0, -g.y) / 30
        }
    }
    private lazy var eyesL = eyeShapes("_L")
    private lazy var eyesR = eyeShapes("_R")
    private func eyeShapes(_ q: String) -> SIMD4<Int> { SIMD4(shape("eyeLookOut" + q), shape("eyeLookIn" + q), shape("eyeLookUp" + q), shape("eyeLookDown" + q)) }
    private func w(_ n: String) -> Float { index[n].map { eased($0) } ?? 0 }
    /// How far a shape goes, counted from the face at rest: some people hold their lids lower than others.
    private func eased(_ i: Int) -> Float { resting.isEmpty ? weights[i] : resting[i] + weights[i] * (1 - resting[i]) }
    private var resting: [Float] = []
    private var ahead = (V4(0, -1, 0, 0), V4(0, -1, 0, 0))          // where each eye points, in the head
    private func w2(_ n: String) -> Float { (w(n + "_L") + w(n + "_R")) / 2 }

    /// From the head at rest to the world, as it was last drawn.
    var placed: float4x4 { headPlace }
    /// Where a look from `eye` along `way` first meets the skin of the head, in the head's own space at rest.
    func meets(_ eye: V3, _ way: V3) -> V3? {
        let inv = headPlace.inverse, o = (inv * V4(eye, 1)).xyz, d = simd_normalize((inv * V4(way, 0)).xyz)
        let p = (data.contents() + at["cage"]!).assumingMemoryBound(to: V4.self)
        var best: Float = .infinity
        for i in 0..<file.cage where p[i].w > 0.55 {
            let q = p[i].xyz - o, t = simd_dot(q, d)
            if t > 0.02, t < best, simd_length_squared(q - d * t) < 0.0055 * 0.0055 { best = t }
        }
        return best < .infinity ? o + d * best : nil
    }
    /// The middle of the nearer eye: skin near it has less to give.
    func eyeNear(_ p: V3) -> Float { file.balls.map { simd_distance($0.at, p) }.min() ?? 1 }

    /// What this takes just now, in bytes.
    var memory: Int { ([data, cagePosed, posed, lids, sh] + ring).reduce(0) { $0 + $1.allocatedSize } + [dark, away, gathered, half, metric, cabin].reduce(0) { $0 + ($1?.allocatedSize ?? 0) } + skin.values.reduce(0) { $0 + $1.bytes } }

    private func resize() {
        if made.shadow != quality.shadow || made.gather != quality.gather || made.shadows != quality.shadows {
            let s = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .depth32Float, width: quality.shadow, height: quality.shadow, mipmapped: false)
            s.textureType = .type2DArray; s.arrayLength = max(1, min(2, quality.shadows)); s.usage = [.renderTarget, .shaderRead]; s.storageMode = .private
            dark = device.makeTexture(descriptor: s)!
            if away == nil { let f = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .r16Float, width: 64, height: 64, mipmapped: false); f.textureType = .type2DArray; f.arrayLength = 2; f.usage = [.shaderRead, .shaderWrite]; f.storageMode = .private; away = device.makeTexture(descriptor: f)! }
            let g = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .rgba16Float, width: quality.gather, height: quality.gather, mipmapped: false); g.usage = [.renderTarget, .shaderRead]; g.storageMode = .private
            (gathered, half, metric) = (device.makeTexture(descriptor: g)!, device.makeTexture(descriptor: g)!, device.makeTexture(descriptor: g)!)
            measured = false; made = quality
        }
    }

    // MARK: getting ready

    /// Where the head is, now: from its place at rest.
    private func pose() -> float4x4 {
        var a = matrix_identity_float4x4, b = a
        a.columns.3 = V4(file.pivot + shift, 1); b.columns.3 = V4(-file.pivot, 1)
        return a * float4x4(turn) * b
    }

    /// Whether the head was in the last picture, or close to its edge.
    var inView: Bool { let p = view.viewProj * place * V4(0, 0.08, 0, 1); return p.w > 0.05 && abs(p.x) < p.w * 1.6 && abs(p.y) < p.w * 1.6 }

    func prepare(_ c: MTLCommandBuffer, view v: FaceView, time: Float) {
        resize()
        slot = (slot + 1) % 3
        triangles = 0
        view = v
        let inv = place.inverse, r = float3x3(turn)
        headPlace = pose()
        eyeIn = (inv * V4(v.eye, 1)).xyz
        u.mvp = v.viewProj * place
        u.eye = V4(eyeIn, time)
        u.back = (V4(r.columns.0, 0), V4(r.columns.1, 0), V4(r.columns.2, 0))
        let t = place.transpose
        u.out = (t.columns.0, t.columns.1, t.columns.2)

        // the pictures on the skin, as large as can be seen
        let far = max(0.15, simd_length(eyeIn)), fineness = v.pixel * far / 0.00009                       // one dot of the largest is about 0.09 mm
        let k = max(0, Int((log2(max(fineness, 0.01)) - 0.6).rounded(.down))) + quality.detail
        for (n, p) in skin where n != "eye" { p.want(max(0, n.hasPrefix("skin") ? k : k - 1)) }

        // eyes
        for i in 0..<min(2, file.balls.count) {
            let q = i == 0 ? "_L" : "_R", s: Float = i == 0 ? 1 : -1
            let yaw = 34 * (w("eyeLookOut" + q) - w("eyeLookIn" + q)) * s + 2 * s + gaze.x, up = 27 * w("eyeLookUp" + q) - 30 * w("eyeLookDown" + q) + gaze.y
            let own = float3x3(simd_quatf(angle: yaw * .pi / 180, axis: V3(0, 0, 1)) * simd_quatf(angle: -up * .pi / 180, axis: V3(1, 0, 0))), m = r * own
            if i == 0 { ahead.0 = V4(-own.columns.1, 0) } else { ahead.1 = V4(-own.columns.1, 0) }
            let p = V4((headPlace * V4(file.balls[i].at, 1)).xyz, file.balls[i].r)
            if i == 0 { u.ball.0 = p; (u.gaze.0, u.gaze.1, u.gaze.2) = (V4(m.columns.0, 0), V4(m.columns.1, 0), V4(m.columns.2, 0)) }
            else { u.ball.1 = p; (u.gaze.3, u.gaze.4, u.gaze.5) = (V4(m.columns.0, 0), V4(m.columns.1, 0), V4(m.columns.2, 0)) }
        }
        u.iris = V4(file.iris.R, file.iris.iris, file.iris.pupil, file.iris.pupil * (0.95 + 0.75 * w2("PupilDilate")))
        // folds, as in people/crease.py
        func hold(_ x: Float) -> Float { simd_clamp(x, 0, 1) }
        if quality.creases {
            let smile = w2("mouthSmile"), squint = w2("cheekSquint"), inner = w2("browInnerUp")
            u.fold.x = hold(0.8 * inner + 0.5 * w2("browOuterUp"))
            u.fold.y = hold(w2("browDown") + 0.35 * inner)
            u.fold.z = hold(0.8 * squint + 0.6 * w2("eyeSquint") + 0.25 * w2("eyeBlink") + 0.5 * smile)
            u.fold.w = hold(smile + 0.4 * squint + 0.3 * w2("mouthFrown") + 0.3 * w2("mouthStretch"))
        } else { u.fold = .zero }
        // glasses
        if glasses, lensAt.count == 2 {
            u.lens = (V4((headPlace * V4(lensAt[0].xyz, 1)).xyz, lensAt[0].w), V4((headPlace * V4(lensAt[1].xyz, 1)).xyz, lensAt[1].w))
            u.lensUp = V4(r * lensUp, strength)
        } else { u.lensUp = .zero }

        // lamps: the strongest throw shadows, and fade into the rest as another takes their place
        let mid = (headPlace * V4(0, 0.03, -0.03, 1)).xyz
        var air = AirU(), lobes = 0
        func lobe(_ way: V3, _ color: V3, _ broad: Float, _ outside: Bool) {
            guard lobes < 8, simd_reduce_max(color) > 1e-6 else { return }
            withUnsafeMutableBytes(of: &air.lobe) { $0.bindMemory(to: Lobe.self)[lobes] = Lobe(way: V4(way, broad), color: V4(color, outside && seated ? 1 : 0)) }
            lobes += 1
        }
        var best = SIMD3<Int>(-1, -1, -1), power = V3()
        for (i, l) in lamps.enumerated() where l.on && !l.inside {
            let d = (inv * V4(l.at, 1)).xyz - mid, e = simd_dot(l.color, V3(0.3, 0.59, 0.11)) / max(0.01, simd_length_squared(d))
            if e > power.x { best = SIMD3(i, best.x, best.y); power = V3(e, power.x, power.y) }
            else if e > power.y { best = SIMD3(best.x, i, best.y); power = V3(power.x, e, power.y) }
            else if e > power.z { best.z = i; power.z = e }
        }
        let maps = min(2, max(0, quality.shadows)), next = maps >= 2 ? power.z : maps == 1 ? power.y : power.x
        lit = 0
        func set(_ k: Int, _ p: V3, _ size: Float, _ c: V3, _ map: Int) {
            withUnsafeMutableBytes(of: &u.lampAt) { $0.bindMemory(to: V4.self)[k] = V4(p, size) }
            withUnsafeMutableBytes(of: &u.lampColor) { $0.bindMemory(to: V4.self)[k] = V4(c, Float(map)) }
        }
        var left = V3(repeating: 1)
        for k in 0..<maps where best[k] >= 0 {
            let x = next > 0 ? hold((power[k] / next - 1) / (maps == 1 ? 0.15 : 0.6)) : 1, f = x * x * (3 - 2 * x), l = lamps[best[k]], p = (inv * V4(l.at, 1)).xyz
            left[k] = 1 - f
            var (m, d) = Self.beam(from: p, to: mid + V3(0, 0.01, -0.03)); d.w = l.beam ? quality.edges ? 1 : 2 : 0
            if lit == 0 { (u.lampM.0, u.depth.0) = (m, d) } else { (u.lampM.1, u.depth.1) = (m, d) }
            set(lit, p, l.size, l.color * f, lit); lit += 1
        }
        let shadowed = lit
        for l in lamps where l.on && l.inside && lit < 4 { set(lit, (inv * V4(l.at, 1)).xyz, l.size, l.color, -1); lit += 1 }
        for g in glows { lobe(simd_normalize((inv * V4(g.way, 0)).xyz), g.color, g.broad, g.outside) }          // first: there is room for eight, and a street has more lamps
        for (i, l) in lamps.enumerated() where l.on && !l.inside {
            let f: Float = i == best.x ? left.x : i == best.y ? left.y : 1, d = (inv * V4(l.at, 1)).xyz - mid, n = simd_length_squared(d)
            if f > 0 { lobe(d / sqrt(n), l.color * f / n, 0.1, true) }
        }
        air.even = V4(even, 0)
        air.count = V4(Float(lobes), 0, airMap == nil ? 0 : 1, airMap?.power ?? 0)
        if let a = airMap { air.grid = a.grid; air.at = V4((place * V4(mid, 1)).xyz, a.ground) }
        u.info = V4(wet, Float(quality.scatter), Float(lit), 0)
        u.probe = probes.map { V4(Float($0.i), Float($0.j), $0.mix, 1) } ?? .zero
        u.inside = V4(cabinLight, seated ? 1 : 0)
        used = fineness * 0.09 > 0.42 && quality.gather > 512 ? 0.5 : 1                                      // a dot of the screen is wider than two of the picture of light
        u.sheer = V4(cut, used, 0, FaceLamp.soft ? 1 : 0)

        let b = ring[slot], o = b.contents()
        o.copyMemory(from: &u, byteCount: MemoryLayout<FaceU>.stride)
        let to = (o + Self.wAt).assumingMemoryBound(to: Float.self); for i in 0..<min(weights.count, 128) { to[i] = eased(i) }
        var rig = FaceRig(turn: turn.vector, pivot: V4(file.pivot, 0), shift: V4(shift, 0))
        if file.balls.count > 1 { rig.ball = (V4(file.balls[0].at, file.balls[0].r - 0.00009), V4(file.balls[1].at, file.balls[1].r - 0.00009)); rig.ahead = ahead }
        rig.grab = grabs
        (o + Self.rigAt).copyMemory(from: &rig, byteCount: MemoryLayout<FaceRig>.stride)
        (o + Self.airAt).copyMemory(from: &air, byteCount: MemoryLayout<AirU>.stride)

        let steps = Meter.compute("face shapes"); clock?.compute(steps, "shapes")
        let e = c.makeComputeCommandEncoder(descriptor: steps)!
        e.label = "Face shapes"
        func go(_ p: MTLComputePipelineState, _ n: Int) { e.dispatchThreads(MTLSize(width: n, height: 1, depth: 1), threadsPerThreadgroup: MTLSize(width: min(p.maxTotalThreadsPerThreadgroup, 128), height: 1, depth: 1)) }
        func bind(_ n: String, _ i: Int) { e.setBuffer(data, offset: at[n]!, index: i) }
        e.setComputePipelineState(bend)
        bind("cage", 0); bind("shapes", 1); bind("shape", 2); e.setBuffer(b, offset: Self.wAt, index: 3); e.setBuffer(b, offset: Self.rigAt, index: 4); e.setBuffer(cagePosed, offset: 0, index: 5)
        go(bend, file.cage)
        e.setComputePipelineState(fine)
        bind("starts", 0); bind("stencil", 1); e.setBuffer(cagePosed, offset: 0, index: 2); e.setBuffer(posed, offset: 0, index: 3)
        go(fine, file.points)
        if let first = file.ranges["mouth"], let last = file.ranges["teeth"] {
            e.setComputePipelineState(mouth)
            var from = UInt32(first[0])
            e.setBuffer(posed, offset: 0, index: 0); e.setBytes(&from, length: 4, index: 1); bind("lips", 2)
            go(mouth, last[0] + last[1] - first[0])
        }
        e.setComputePipelineState(lid)
        var many = UInt32(file.balls[0].count)
        bind("ball", 0); e.setBuffer(b, offset: 0, index: 28); e.setBuffer(posed, offset: 0, index: 2); bind("lids", 3); e.setBytes(&many, length: 4, index: 4); e.setBuffer(lids, offset: 0, index: 5)
        go(lid, file.arrays["ball"]!.count)
        e.setComputePipelineState(airPipe)
        e.setBuffer(b, offset: Self.airAt, index: 0); e.setBuffer(b, offset: 0, index: 28); e.setBuffer(sh, offset: 0, index: 2); e.setTexture(airMap?.map ?? noAir, index: 0); e.setTexture(cabin, index: 1)
        go(airPipe, 1)
        e.endEncoding()

        for k in 0..<shadowed { shadow(c, k) }
        if (0..<shadowed).contains(where: { ($0 == 0 ? u.depth.0.w : u.depth.1.w) == 1 }) {
            let e = c.makeComputeCommandEncoder(descriptor: Meter.compute("face lamp edges"))!; e.label = "Face lamp edges"
            e.setComputePipelineState(farPipe); e.setBuffer(b, offset: 0, index: 28); e.setTexture(dark, index: 3); e.setTexture(away, index: 0)
            e.dispatchThreads(MTLSize(width: away.width, height: away.height, depth: shadowed), threadsPerThreadgroup: MTLSize(width: 8, height: 8, depth: 1)); e.endEncoding()
        }
        if quality.scatter == 2 { spread(c) }
    }

    /// A lamp's own view of the head, which it fills. z as in the usual way round.
    private static func beam(from p: V3, to q: V3) -> (float4x4, V4) {
        let d = simd_distance(p, q), f = (q - p) / d, s = simd_normalize(simd_cross(f, abs(f.z) > 0.95 ? V3(0, 1, 0) : V3(0, 0, 1))), up = simd_cross(s, f)
        let k = d / 0.215, n = max(0.03, d - 1.7), z = d + 0.35, a = z / (z - n)
        return (float4x4(rows: [V4(s * k, -k * simd_dot(s, p)), V4(up * k, -k * simd_dot(up, p)), V4(f * a, -a * simd_dot(f, p) - a * n), V4(f, -simd_dot(f, p))]), V4(n, z, k * 0.5, 0))
    }

    private func shadow(_ c: MTLCommandBuffer, _ k: Int) {
        let d = MTLRenderPassDescriptor()
        d.depthAttachment.texture = dark; d.depthAttachment.slice = k; d.depthAttachment.loadAction = .clear; d.depthAttachment.clearDepth = 1; d.depthAttachment.storeAction = .store
        clock?.render(d, "lamp \(k)")
        let e = c.makeRenderCommandEncoder(descriptor: clock == nil ? Meter.mark(d, "face lamp") : d)!
        e.label = "Face lamp \(k)"
        e.setDepthStencilState(near); e.setDepthClipMode(.clamp)
        var m = k == 0 ? u.lampM.0 : u.lampM.1, lamp = k == 0 ? u.lampAt.0 : u.lampAt.1
        e.setVertexBytes(&m, length: 64, index: 1)
        e.setRenderPipelineState(draw["dark"]!)
        e.setVertexBuffer(posed, offset: 0, index: 0)
        for n in ["skin", "neck", "mouth", "gum", "tongue", "teeth"] { list(e, n) }
        e.setRenderPipelineState(draw["dark-stiff"]!)
        e.setVertexBuffer(data, offset: at["stiff"]!, index: 0)
        stiff(e, glasses ? ["wire", "tip"] : [], ["tee"])
        // hair, fewer and wider
        e.setRenderPipelineState(draw["dark-hair"]!)
        e.setVertexBytes(&lamp, length: 16, index: 6)
        strands(e, eye: lamp.xyz, shadow: true)
        if let occluders { e.setRenderPipelineState(draw["dark-car"]!); e.setVertexBytes(&m, length: 64, index: 1); occluders(e, m) }
        e.endEncoding()
    }

    private func spread(_ c: MTLCommandBuffer) {
        func pass(_ t: MTLTexture, _ load: MTLLoadAction = .clear) -> MTLRenderCommandEncoder {
            let d = MTLRenderPassDescriptor(); d.colorAttachments[0].texture = t; d.colorAttachments[0].loadAction = load; d.colorAttachments[0].clearColor = MTLClearColor(red: 0, green: 0, blue: 0, alpha: 0); d.colorAttachments[0].storeAction = .store; clock?.render(d, t === gathered ? "light" : "spread")
            return c.makeRenderCommandEncoder(descriptor: clock == nil ? Meter.mark(d, "face light") : d)!
        }
        let side = Double(quality.gather) * Double(used), part = MTLViewport(originX: 0, originY: 0, width: side, height: side, znear: 0, zfar: 1)
        func flat(_ e: MTLRenderCommandEncoder, _ name: String) {
            e.setRenderPipelineState(draw[name]!)
            e.setVertexBuffer(posed, offset: 0, index: 0); e.setVertexBuffer(ring[slot], offset: 0, index: 28); e.setVertexBuffer(data, offset: at["fixed"]!, index: 2); e.setVertexBuffer(sh, offset: 0, index: 3)
            e.setFragmentBuffer(ring[slot], offset: 0, index: 28); e.setFragmentTexture(dark, index: 3); e.setFragmentTexture(away, index: 8)
            list(e, "skin"); list(e, "neck")
            e.endEncoding()
        }
        if !measured { let e = pass(metric); e.label = "Face measure"; flat(e, "metric"); measured = true }
        let e = pass(gathered); e.label = "Face light"; e.setViewport(part); flat(e, "gather")
        for (from, to, way) in [(gathered!, half!, V4(1, 0, 0, 0)), (half!, gathered!, V4(0, 1, 0, 0))] {
            let e = pass(to, .dontCare); e.label = "Face spread"
            var w = way; w.w = used
            e.setViewport(part)
            e.setRenderPipelineState(draw["spread"]!); e.setFragmentTexture(from, index: 0); e.setFragmentTexture(metric, index: 1); e.setFragmentBytes(&w, length: 16, index: 0)
            e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3); e.endEncoding()
        }
    }

    // MARK: drawing

    private func list(_ e: MTLRenderCommandEncoder, _ n: String) {
        guard let r = file.draws[n], r[1] > 0 else { return }
        if n == "neck", high, !shirt, let c = clothed { e.drawIndexedPrimitives(type: .triangle, indexCount: c.count, indexType: .uint32, indexBuffer: c.list, indexBufferOffset: 0); triangles += c.count / 3; return }
        let n = n == "neck" && (shirt || high) ? min(r[1], file.bust ?? r[1]) : r[1]
        e.drawIndexedPrimitives(type: .triangle, indexCount: n, indexType: .uint32, indexBuffer: data, indexBufferOffset: at["index"]! + r[0] * 4)
        triangles += n / 3
    }
    private func stiff(_ e: MTLRenderCommandEncoder, _ head: [String], _ body: [String]) {
        for (m, names) in [(headPlace, head), (matrix_identity_float4x4, shirt ? body : [])] {
            var m = m
            e.setVertexBytes(&m, length: 64, index: 2)
            for n in names { if let r = file.stiff[n] { e.drawIndexedPrimitives(type: .triangle, indexCount: r[1], indexType: .uint32, indexBuffer: data, indexBufferOffset: at["stiffindex"]! + r[0] * 4); triangles += r[1] / 3 } }
        }
    }
    private static let kinds = ["hair", "beard", "stub", "brow", "lash", "loose"]
    private func strands(_ e: MTLRenderCommandEncoder, eye: V3, shadow: Bool) {
        e.setVertexBuffer(data, offset: at["strand"]!, index: 3); e.setVertexBuffer(data, offset: at["root"]!, index: 4); e.setVertexBuffer(posed, offset: 0, index: 5)
        for g in file.groups {
            let kind = Self.kinds[g.kind]
            guard let h = file.hair[kind], !(shadow && (kind == "stub" || kind == "lash" || kind == "loose")) else { continue }
            let mid = (headPlace * V4(g.at, 1)).xyz, to = eye - mid, far = simd_length(to)
            if g.kind < 3 {                                                                             // all of it on the far side of the head
                let a = simd_dot((headPlace * V4(g.axis, 0)).xyz, to / far), s = simd_clamp(g.spread, -1, 1), lean = acos(simd_clamp(a, -1, 1)) - acos(s)
                if cos(max(0, lean)) < -0.45 { continue }
            }
            if !shadow, Renderer.outside(mid - V3(repeating: g.r), mid + V3(repeating: g.r), u.mvp) { continue }
            let step = g.kind < 2 && (shadow || view.pixel * far > 0.0007) ? 2 : 1, points = step == 1 ? h.points : (h.points - 2) / 2 + 2
            guard let (list, n) = strips[points] else { continue }
            let pixels = 2 * h.r[0] / max(1e-6, view.pixel * far)
            var share = shadow ? (g.kind == 0 ? quality.hairShadow * (used < 1 ? 0.6 : 1) : g.kind == 1 ? min(1, quality.hairShadow * 2) : 1) : g.kind < 3 ? min(1, max(0.12, pixels * 2.2)) * quality.hair : 1
            share = min(1, max(0.02, share))
            let count = max(1, Int(Float(g.count) * share))
            let missing = Float(h.full) / (Float(h.strands) * share)                                       // fewer than the head has: each a little wider
            var q = HairU(first: UInt32(g.first), points: UInt32(g.points), count: UInt32(count), k: UInt32(h.points), thick: V4(h.r[0], h.r[1], pow(missing, shadow ? (h.reach == nil ? 0.9 : 0.55) : 0.6) * (step == 2 ? 1.3 : 1) * (g.kind == 3 ? 1.35 : g.kind == 1 ? 1.15 : 1), quality.thinnest), what: V4(Float(g.kind), view.pixel, Float(step), h.reach ?? 0.03), dye: file.dye ?? V4(0.030, 0.012, 0.005, 0.38))
            e.setVertexBytes(&q, length: MemoryLayout<HairU>.stride, index: 2)
            if !shadow { e.setFragmentBytes(&q, length: MemoryLayout<HairU>.stride, index: 2) }
            e.drawIndexedPrimitives(type: .triangle, indexCount: n, indexType: .uint16, indexBuffer: list, indexBufferOffset: 0, instanceCount: (count + 15) / 16)
            triangles += count * (points - 1) * 2
        }
    }
    private func common(_ e: MTLRenderCommandEncoder) {
        let b = ring[slot]
        var a = probes?.a.uniforms ?? RoomU(), q = probes?.b.uniforms ?? RoomU()
        e.setVertexBuffer(b, offset: 0, index: 28); e.setFragmentBuffer(b, offset: 0, index: 28)       // 1 is the city's own, and stays
        e.setFragmentBytes(&a, length: MemoryLayout<RoomU>.stride, index: 2); e.setFragmentBytes(&q, length: MemoryLayout<RoomU>.stride, index: 7)
        e.setFragmentBuffer(sh, offset: 0, index: 3)
        e.setFragmentTexture(dark, index: 3); e.setFragmentTexture(away, index: 8); e.setFragmentTexture(cabin, index: 6)
        e.setFragmentTexture(probes?.a.probes ?? noProbe, index: 9); e.setFragmentTexture(probes?.b.probes ?? noProbe, index: 15)
    }

    func solids(_ e: MTLRenderCommandEncoder) {
        common(e)
        e.pushDebugGroup("Face"); defer { e.popDebugGroup() }
        e.setDepthStencilState(write)
        e.setRenderPipelineState(draw["skin"]!)
        e.setVertexBuffer(posed, offset: 0, index: 0); e.setVertexBuffer(data, offset: at["fixed"]!, index: 2); e.setVertexBuffer(sh, offset: 0, index: 3)
        e.setFragmentTexture(gathered, index: 2); e.setFragmentTexture(skin["crease0"]?.texture, index: 4); e.setFragmentTexture(skin["crease1"]?.texture, index: 5)
        for (k, n) in ["skin", "neck"].enumerated() {
            var neck = UInt32(k)
            e.setFragmentBytes(&neck, length: 4, index: 4)
            e.setFragmentTexture(skin[n + "-c"]?.texture, index: 0); e.setFragmentTexture(skin[n + "-s"]?.texture, index: 1)
            list(e, n)
        }
        e.setRenderPipelineState(draw["wet"]!)
        for (k, n) in ["mouth", "socket", "gum", "tongue", "teeth"].enumerated() { var kind = UInt32(k + 1); e.setVertexBytes(&kind, length: 4, index: 4); list(e, n) }

        e.setRenderPipelineState(draw["eye"]!)
        var many = UInt32(file.balls[0].count)
        e.setVertexBuffer(data, offset: at["ball"]!, index: 0); e.setVertexBuffer(lids, offset: 0, index: 2); e.setVertexBytes(&many, length: 4, index: 4)
        e.setFragmentTexture(skin["eye"]?.texture, index: 0)
        let n = file.arrays["ballindex"]!.count * 3
        e.drawIndexedPrimitives(type: .triangle, indexCount: n, indexType: .uint32, indexBuffer: data, indexBufferOffset: at["ballindex"]!); triangles += n / 3

        e.setRenderPipelineState(draw["stiff"]!)
        e.setVertexBuffer(data, offset: at["stiff"]!, index: 0)
        stiff(e, glasses ? ["wire", "tip", "pad"] : [], ["tee"])

        e.setRenderPipelineState(draw["hair"]!); e.setVertexTexture(dark, index: 3); e.setVertexTexture(away, index: 8)
        strands(e, eye: eyeIn, shadow: false)
    }

    func clear(_ e: MTLRenderCommandEncoder) {
        common(e)
        e.pushDebugGroup("Face, clear"); defer { e.popDebugGroup() }
        if quality.drops, wet > 0.02, quality.scatter == 2, file.arrays["drop"]!.count > 0 {
            e.setDepthStencilState(write); e.setRenderPipelineState(draw["bead"]!)
            e.setVertexBuffer(posed, offset: 0, index: 0); e.setVertexBuffer(data, offset: at["fixed"]!, index: 2); e.setVertexBuffer(data, offset: at["drop"]!, index: 4)
            e.setFragmentTexture(skin["skin-c"]?.texture, index: 0); e.setFragmentTexture(gathered, index: 2)
            let n = file.arrays["drop"]!.count
            e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 240, instanceCount: n); triangles += 80 * n
        }
        e.setDepthStencilState(read)
        if quality.drops, wet > 0.1, let n = file.arrays["runindex"]?.count, n > 0 {
            e.setRenderPipelineState(draw["run"]!); e.setVertexBuffer(posed, offset: 0, index: 0); e.setVertexBuffer(data, offset: at["run"]!, index: 4)
            e.drawIndexedPrimitives(type: .triangle, indexCount: n * 3, indexType: .uint32, indexBuffer: data, indexBufferOffset: at["runindex"]!); triangles += n
        }
        e.setRenderPipelineState(draw["tear"]!)
        e.setVertexBuffer(posed, offset: 0, index: 0); e.setVertexBuffer(data, offset: at["fixed"]!, index: 2)
        var kind: UInt32 = 0
        e.setVertexBytes(&kind, length: 4, index: 4)
        list(e, "tear")
        if glasses {
            e.setRenderPipelineState(draw["lens"]!)
            e.setVertexBuffer(data, offset: at["stiff"]!, index: 0)
            stiff(e, ["lens"], [])
        }
    }

    // MARK: in a car

    /// Looks round the car once from this seat, to know where there is glass and what colour the rest is.
    /// seat: from the person's space to the car's own.
    func sit(_ r: Renderer, _ car: Room, seat: float4x4, size n: Int = 128) {
        let d = MTLTextureDescriptor.textureCubeDescriptor(pixelFormat: .rgba16Float, size: n, mipmapped: true); d.usage = [.renderTarget, .shaderRead]; d.storageMode = .private
        let z = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .depth32Float, width: n, height: n, mipmapped: false); z.usage = .renderTarget; z.storageMode = .private
        let t = device.makeTexture(descriptor: d)!, deep = device.makeTexture(descriptor: z)!, c = queue.makeCommandBuffer()!, base = seat.inverse
        let ways: [(V3, V3)] = [(V3(1, 0, 0), V3(0, 1, 0)), (V3(-1, 0, 0), V3(0, 1, 0)), (V3(0, 1, 0), V3(0, 0, -1)), (V3(0, -1, 0), V3(0, 0, 1)), (V3(0, 0, 1), V3(0, 1, 0)), (V3(0, 0, -1), V3(0, 1, 0))]
        for (k, (f, up)) in ways.enumerated() {
            let s = simd_cross(up, f)                                                                    // a cube is seen from inside
            var m = float4x4(rows: [V4(s, 0), V4(up, 0), V4(0, 0, 0, 0.05), V4(f, 0)])
            let q = MTLRenderPassDescriptor()
            q.colorAttachments[0].texture = t; q.colorAttachments[0].slice = k; q.colorAttachments[0].loadAction = .clear; q.colorAttachments[0].clearColor = MTLClearColor(red: 0, green: 0, blue: 0, alpha: 1); q.colorAttachments[0].storeAction = .store
            q.depthAttachment.texture = deep; q.depthAttachment.loadAction = .clear; q.depthAttachment.clearDepth = 0; q.depthAttachment.storeAction = .dontCare
            let e = c.makeRenderCommandEncoder(descriptor: q)!
            r.bind(car, e)
            e.setRenderPipelineState(draw["cabin"]!); e.setDepthStencilState(write)
            e.setVertexBytes(&m, length: 64, index: 1)
            r.geometry(car, e, m, paint: true, level: 1, base: base) { $0.look == .solid || $0.look == .cut }
            e.endEncoding()
        }
        let b = c.makeBlitCommandEncoder()!; b.generateMipmaps(for: t); b.endEncoding()
        c.commit()
        cabin = t; seated = true
    }
    func stand() { seated = false }
    /// Out of the car again. The owner puts back its own `occluders`.
    var riding: Bool { rides != nil }
    func leave() { stand(); rides = nil; occluders = nil; chest = simd_quatf(ix: 0, iy: 0, iz: 0, r: 1) }
    /// At the wheel and not beside it: the dash and the lamps of the car are on the other side.
    var drives = false
    /// How much of the car's own light this face gets: pale skin needs less of it than Sam's to look lit the same.
    var tone: Float = 1

    /// Everything a person needs to know when riding through the city, once a picture, before the render pass. This is where street lamps become light on a face.
    /// car: the car in the world. seat: where the middle between the eyes is, in the car. posts: every street lamp, w > 0.5 for the tall ones. inner: light of the car's own inside.
    /// others: cars with their headlamps on, in the world, and how bright those are.
    var chest = simd_quatf(ix: 0, iy: 0, iz: 0, r: 1)          // how the chest under his neck has turned in the seat: Sit.twist
    func ride(_ r: Renderer, _ c: MTLCommandBuffer, view: FaceView, time: Float, car room: Room, at car: float4x4, seat: V3, posts: [V4], air: (map: MTLTexture, grid: V4), ground: Float, probes q: (a: Room, i: Int, b: Room, j: Int, mix: Float), inner: Float, others: [(float4x4, Float)] = []) {
        if let w = soaked { wet = w; soaked = nil }
        var s = matrix_identity_float4x4; s.columns.3 = V4(seat, 1)
        if rides != ObjectIdentifier(room) {
            rides = ObjectIdentifier(room); sit(r, room, seat: s)
            let back = s.inverse
            occluders = { [unowned room] e, m in r.geometry(room, e, m, level: 1, base: back) { $0.look == .solid } }
        }
        place = car * s * float4x4(chest)
        let here = place.columns.3.xyz
        lamps.removeAll(keepingCapacity: true)
        for p in posts where simd_distance_squared(p.xyz, here) < 45 * 45 {
            let f = 1 - simd_smoothstep(30, 45, simd_distance(p.xyz, here))                                // none of them comes or goes with a jump
            lamps.append(FaceLamp(at: p.xyz, color: FaceLamp.color(p) * f, size: p.w > 0.5 ? 0.3 : 0.2))
        }
        lamps.append(FaceLamp(at: (place * V4(drives ? -0.10 : 0.28, -0.70, -0.36, 1)).xyz, color: V3(0.55, 0.85, 0.75) * 0.056 * dash * tone, size: 0.14, inside: true))
        let roof = max(roof, (inner - 0.03) / 0.16)                                                         // the city says how bright it is inside; the bulb adds 0.16
        if roof > 0 { lamps.append(FaceLamp(at: (place * V4(drives ? -0.30 : 0.30, -0.10, 0.27, 1)).xyz, color: V3(1, 0.70, 0.40) * 0.10 * roof * tone, size: 0.06, inside: true)) }
        let seen = simd_smoothstep(0.06, 0.12, inner)                                                      // looked at from outside: a little light along the edge of his hair and ears
        if seen > 0 { lamps.append(FaceLamp(at: (place * V4(drives ? -0.10 : 0.10, 0.20, 0.30, 1)).xyz, color: V3(1, 0.80, 0.58) * 0.34 * seen * tone, size: 0.08, inside: true)) }
        cabinLight = (V3(1, 0.75, 0.45) * (inner * 0.5) + V3(repeating: 0.004) + V3(1, 0.80, 0.55) * (0.12 * roof)) * tone
        for i in lamps.indices where !lamps[i].inside { lamps[i].color *= lift }
        for (m, on) in others { if let l = FaceLamp.beam(m, on, on: here, lift: lift) { lamps.append(l) } }
        airMap = (air.map, air.grid, ground, lift); probes = q
        prepare(c, view: view, time: time)
    }
    /// How the neck is bent for as long as he stands like this; the talking and the nodding come on top. chest, skull: from this head's own space to where his chest and his skull carry it (build/people/NAME_body_contract.json).
    private var neck = (turn: simd_quatf(ix: 0, iy: 0, iz: 0, r: 1), shift: V3())
    func bow(_ chest: float4x4, _ skull: float4x4) {
        let m = chest.inverse * skull
        neck = (simd_quatf(float3x3(m.columns.0.xyz, m.columns.1.xyz, m.columns.2.xyz)), (m * V4(file.pivot, 1)).xyz - file.pivot); turn = neck.turn; shift = neck.shift
    }
    /// The same for somebody whose head Acting.swift moves as well: what it plays stays on top.
    private var played = (turn: simd_quatf(ix: 0, iy: 0, iz: 0, r: 1), rise: Float(0))
    /// Where the neck turns the head by itself, in degrees to the left and up.
    var bent: SIMD2<Float> { let f = neck.turn.act(V3(0, -1, 0)); return SIMD2(atan2(f.x, -f.y), atan2(f.z, simd_length(SIMD2(f.x, f.y)))) * 180 / .pi }
    func carry(_ chest: float4x4, _ skull: float4x4) { bow(chest, skull); turn = neck.turn * played.turn; shift.z += played.rise }
    func straighten() { bow(matrix_identity_float4x4, matrix_identity_float4x4) }
    /// How much lamplight a face in the street gets, and how wet he was before he went out into the rain.
    static var most: Float = 0.37
    private var soaked: Float?
    /// What was left of the lamps for him; his hands get no more.
    private(set) var calm: Float = 1
    /// The light for somebody who stands in the street. m: the figure in the world.
    func street(_ c: MTLCommandBuffer, view: FaceView, time: Float, at m: float4x4, chest: float4x4, posts: [V4], air: (map: MTLTexture, grid: V4), ground: Float, probes q: (a: Room, i: Int, b: Room, j: Int, mix: Float), others: [(float4x4, Float)] = []) {
        stand(); rides = nil; occluders = nil; shirt = false; place = m * chest
        let here = place.columns.3.xyz
        lamps.removeAll(keepingCapacity: true)
        for p in posts where simd_distance_squared(p.xyz, here) < 45 * 45 { lamps.append(FaceLamp(at: p.xyz, color: FaceLamp.color(p) * (1 - simd_smoothstep(30, 45, simd_distance(p.xyz, here))), size: p.w > 0.5 ? 0.3 : 0.2)) }
        for (o, on) in others { if let l = FaceLamp.beam(o, on, on: here) { lamps.append(l) } }
        // Close to a lamp there is so much of its light that dark skin goes pale and black hair ginger. A cameraman would close the lens a little: no more than this reaches him.
        let sum = lamps.reduce(Float(0)) { $0 + $1.color.x / (simd_distance_squared($1.at, here) + 1) }, calm = sum > Self.most ? Self.most * (1 + 0.35 * log(sum / Self.most)) / sum : 1
        self.calm = calm
        for i in lamps.indices { lamps[i].color *= calm }
        if soaked == nil { soaked = wet }; wet = 0.42
        cabinLight = V3(); airMap = (air.map, air.grid, ground, 0.55 + 0.45 * calm); probes = q
        prepare(c, view: view, time: time)
    }
    /// How bright the dashboard and the roof lamp are, for riding: 1 is as in the approved picture.
    var dash: Float = 2, roof: Float = 0
    /// How much more of the street's light reaches a face than reaches the lining of the car, as a cameraman would help it. 1 is what it measures.
    var lift: Float = 2.4
    private var rides: ObjectIdentifier?
}
