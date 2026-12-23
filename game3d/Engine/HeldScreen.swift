import CoreGraphics
import Foundation
import Metal
import simd

// The phones of the story as things: a slab of glass and metal in somebody's hand or in the cradle on the dash, with a live picture on it.
//
//   renderer.phones = try HeldScreen(...)
//   phones.items = [.init(kind: .jules, m: hands.held!, close: true, screen: texture, bright: 0.5)]
//   phones.cradle = car matrix * HeldScreen.dash
//
// Axes: x right, y up the phone, z out of the glass, 0 in the middle. Metres.

final class HeldScreen {
    enum Kind: Int { case jules, maya }
    struct Item { var kind: Kind, m: float4x4, close = false, screen: MTLTexture?, bright: Float = 0.5, wet: Float = 0 }
    var items: [Item] = [], cradle: float4x4?
    /// Where the phone sits in the car: right of the dials, over the radio, turned to the driver.
    static let dash: float4x4 = {
        let q = simd_quatf(angle: .pi, axis: V3(0, 0, 1)) * simd_quatf(angle: 0.36, axis: V3(0, 0, 1)) * simd_quatf(angle: .pi / 2 - 0.26, axis: V3(1, 0, 0))
        var m = float4x4(q); m.columns.3 = V4(0.150, -0.420, 1.060, 1); return m
    }()
    static let half = SIMD2<Float>(0.03215, 0.0698), deep: Float = 0.00415

    private struct Vert { var p: SIMD3<Float>, n: SIMD3<Float>, uv: SIMD2<Float>, kind: Float, sky: Float }
    private struct ThingU { var m = matrix_identity_float4x4, info = V4(), wet = V4(), glow = V4() }
    private struct LightU { var eye = V4(), info = V4(), even = V4(), grid = V4(), at: (V4, V4, V4, V4) = (.zero, .zero, .zero, .zero), color: (V4, V4, V4, V4) = (.zero, .zero, .zero, .zero) }
    private let state: MTLRenderPipelineState, deepWrite: MTLDepthStencilState, crack: MTLTexture, dark: MTLTexture, noAir: MTLTexture
    private var meshes: [String: (v: MTLBuffer, i: MTLBuffer, n: Int)] = [:]
    private(set) var triangles = 0

    init(device: MTLDevice, library: MTLLibrary, color: MTLPixelFormat, samples: Int) throws {
        let d = MTLRenderPipelineDescriptor()
        d.label = "phones"; d.vertexFunction = library.makeFunction(name: "heldVertex"); d.fragmentFunction = library.makeFunction(name: "heldFragment")
        d.colorAttachments[0].pixelFormat = color; d.depthAttachmentPixelFormat = .depth32Float; d.rasterSampleCount = samples
        state = try device.makeRenderPipelineState(descriptor: d)
        let s = MTLDepthStencilDescriptor(); s.isDepthWriteEnabled = true; s.depthCompareFunction = .greater; deepWrite = device.makeDepthStencilState(descriptor: s)!
        dark = device.makeTexture(descriptor: MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .rgba8Unorm, width: 1, height: 1, mipmapped: false))!
        dark.replace(region: MTLRegionMake2D(0, 0, 1, 1), mipmapLevel: 0, withBytes: [UInt8](arrayLiteral: 1, 1, 2, 255), bytesPerRow: 4)
        let t = MTLTextureDescriptor(); t.textureType = .type2DArray; t.pixelFormat = .rg11b10Float; (t.width, t.height, t.arrayLength) = (1, 1, 12); noAir = device.makeTexture(descriptor: t)!
        crack = Self.broken(device)
        for (n, m) in [("jules", Self.phone(cased: false)), ("maya", Self.phone(cased: true)), ("cradle", Self.holder())] {
            meshes[n] = (device.makeBuffer(bytes: m.v, length: m.v.count * MemoryLayout<Vert>.stride, options: .storageModeShared)!, device.makeBuffer(bytes: m.i, length: m.i.count * 4, options: .storageModeShared)!, m.i.count)
        }
    }

    // MARK: how they are made

    private struct Mesh {
        var v: [Vert] = [], i: [UInt32] = []
        /// A rounded plate's edge carried along a profile (how far in, how high). Corners sharper than 35 degrees stay sharp.
        mutating func loft(_ hx: Float, _ hy: Float, _ R: Float, _ profile: [SIMD2<Float>], _ kind: Float, at c: V3 = V3(), cap: Bool = false, capKind: Float? = nil, uv: Bool = false, sky: [Float]? = nil, turn: float3x3 = matrix_identity_float3x3) {
            let n = 9; var o: [(SIMD2<Float>, SIMD2<Float>)] = []                          // direction of a corner's middle, and its way out
            for q in 0..<4 { let sx: Float = q == 0 || q == 3 ? 1 : -1, sy: Float = q < 2 ? 1 : -1; for k in 0..<n { let a = Float(q) * .pi / 2 + Float(k) / Float(n - 1) * .pi / 2; o.append((SIMD2(sx, sy), SIMD2(cos(a), sin(a)))) } }
            func ring(_ p: SIMD2<Float>) -> [V3] { let r = max(0.0002, R - p.x * 0.75), x = hx - p.x - r, y = hy - p.x - r; return o.map { V3($0.0.x * x + $0.1.x * r, $0.0.y * y + $0.1.y * r, p.y) } }
            var way: [SIMD2<Float>] = []; for k in 1..<profile.count { let d = profile[k] - profile[k - 1]; way.append(simd_normalize(SIMD2(d.y, d.x) + SIMD2(1e-9, 0))) }   // out, up
            for k in 1..<profile.count {
                let a = way[k - 1], b = k > 1 && simd_dot(way[k - 2], a) > 0.82 ? simd_normalize(way[k - 2] + a) : a, e = k < way.count && simd_dot(way[k], a) > 0.82 ? simd_normalize(way[k] + a) : a, base = UInt32(v.count)
                for (pr, w, s) in [(profile[k - 1], b, sky?[k - 1] ?? 1), (profile[k], e, sky?[k] ?? 1)] { for (j, p) in ring(pr).enumerated() { v.append(.init(p: turn * p + c, n: turn * V3(o[j].1 * w.x, w.y), uv: SIMD2(p.x, p.y) * 1000, kind: kind, sky: s)) } }
                let m = UInt32(o.count); for j in 0..<m { let q = (j + 1) % m; i += [base + j, base + q, base + m + q, base + j, base + m + q, base + m + j] }
            }
            if cap {
                let r = ring(profile.last!), base = UInt32(v.count), up = turn * V3(0, 0, 1), m = UInt32(r.count)
                for p in r { v.append(.init(p: turn * p + c, n: up, uv: uv ? SIMD2(p.x / (2 * hx) + 0.5, 0.5 - p.y / (2 * hy)) : SIMD2(p.x, p.y) * 1000, kind: capKind ?? kind, sky: 1)) }
                v.append(.init(p: turn * V3(0, 0, profile.last!.y) + c, n: up, uv: uv ? SIMD2(0.5, 0.5) : .zero, kind: capKind ?? kind, sky: 1))
                for j in 0..<m { i += [base + j, base + (j + 1) % m, base + m] }
            }
        }
        /// A box with its edges broken.
        mutating func block(_ half: V3, _ c: V3, _ kind: Float, _ round: Float = 0.0012, turn: float3x3 = matrix_identity_float3x3, sky: Float = 1) {
            let b = min(0.0006, half.z * 0.5), s = [Float](repeating: sky, count: 6)
            loft(half.x, half.y, round, [SIMD2(half.x * 0.6, -half.z), SIMD2(b, -half.z), SIMD2(0, -half.z + b), SIMD2(0, half.z - b), SIMD2(b, half.z)], kind, at: c, cap: true, sky: s, turn: turn)
        }
        /// A round bar from a to b with rounded ends.
        mutating func bar(_ a: V3, _ b: V3, _ r: Float, _ kind: Float, sky: Float = 1) {
            let z = simd_normalize(b - a), x = simd_normalize(simd_cross(abs(z.z) > 0.9 ? V3(1, 0, 0) : V3(0, 0, 1), z)), y = simd_cross(z, x), l = simd_length(b - a), R = float3x3(x, y, z)
            var pr: [SIMD2<Float>] = []; for k in 0...5 { let t = Float(k) / 5 * .pi / 2; pr.append(SIMD2(r * (1 - sin(t)), -r * cos(t) * 0.5)) }; for k in 0...5 { let t = Float(k) / 5 * .pi / 2; pr.append(SIMD2(r * (1 - cos(t)), l + r * sin(t) * 0.5)) }
            loft(r, r, r, pr, kind, at: a, sky: [Float](repeating: sky, count: pr.count), turn: R)
        }
    }
    // kinds: 0 metal frame, 1 black glass, 2 the picture, 3 soft case, 4 hard plastic, 5 rubber, 6 a small lens, 7 steel
    private static func phone(cased: Bool) -> Mesh {
        var m = Mesh(); let hx: Float = 0.03575, hy: Float = 0.0734, hz: Float = 0.00395, R: Float = 0.0098
        var side: [SIMD2<Float>] = []; for k in 0...6 { let t = Float(k) / 6 * .pi / 2; side.append(SIMD2(0.0023 * (1 - sin(t)), -hz + 0.0023 * (1 - cos(t)))) }
        for k in 0...6 { let t = Float(k) / 6 * .pi / 2; side.append(SIMD2(0.0023 * (1 - cos(t)), hz - 0.0023 + 0.0023 * sin(t))) }
        m.loft(hx, hy, R, [SIMD2(0.03, -hz)] + side, cased ? 3 : 0)
        // the glass stands a hair proud, with a seam round it
        m.loft(hx, hy, R, [SIMD2(0.0023, hz), SIMD2(0.00236, hz - 0.00016), SIMD2(0.00252, hz - 0.00016), SIMD2(0.00256, hz + 0.00002), SIMD2(0.0030, hz + 0.00012), SIMD2(0.0036, hz + 0.00016)], 1, sky: [0.8, 0.2, 0.2, 1, 1, 1])
        m.loft(hx - 0.0036, hy - 0.0036, 0.0066, [SIMD2(0, hz + 0.00016), SIMD2(0.0000001, hz + 0.000161)], 1, cap: true, capKind: 2, uv: true)
        m.loft(0.0016, 0.0016, 0.0016, [SIMD2(0, hz + 0.00018), SIMD2(0.00001, hz + 0.0002)], 6, at: V3(0, 0.0625, 0), cap: true)
        for (x, y, l) in [(hx, Float(0.018), Float(0.0095)), (-hx, 0.030, 0.0052), (-hx, 0.016, 0.0052)] { m.block(V3(0.0013, l, 0.0005), V3(x * 1.004, y, 0), cased ? 3 : 0, 0.0013, turn: float3x3(V3(0, 0, -1), V3(0, 1, 0), V3(1, 0, 0) * (x > 0 ? 1 : 1))) }
        guard cased else { return m }
        // a soft case, thumbed for a couple of years: a lip that stands over the glass
        var c: [SIMD2<Float>] = [SIMD2(0.03, -hz - 0.0016)]
        for k in 0...6 { let t = Float(k) / 6 * .pi / 2; c.append(SIMD2(0.0030 * (1 - sin(t)), -hz - 0.0016 + 0.0030 * (1 - cos(t)))) }
        for k in 0...5 { let t = Float(k) / 5 * .pi / 2; c.append(SIMD2(0.0011 * (1 - cos(t)), hz + 0.0001 + 0.0011 * sin(t))) }
        c += [SIMD2(0.0021, hz + 0.0012), SIMD2(0.0027, hz + 0.0009), SIMD2(0.0030, hz + 0.0001)]
        m.loft(hx + 0.0017, hy + 0.0017, R + 0.0016, c, 3, sky: [Float](repeating: 1, count: c.count - 1) + [0.45])
        for (x, y, l) in [(hx + 0.0017, Float(0.018), Float(0.0098)), (-hx - 0.0017, 0.030, 0.0056), (-hx - 0.0017, 0.016, 0.0056)] { m.block(V3(0.0017, l, 0.0006), V3(x, y, 0), 3, 0.0017, turn: float3x3(V3(0, 0, -1), V3(0, 1, 0), V3(1, 0, 0))) }
        return m
    }
    /// A cheap clamp somebody bought at a petrol station: a sticky foot on the dash, a ball joint, a back and two sprung jaws.
    private static func holder() -> Mesh {
        var m = Mesh()
        m.loft(0.026, 0.040, 0.007, [SIMD2(0.02, -0.0150), SIMD2(0.0012, -0.0150), SIMD2(0, -0.0138), SIMD2(0, -0.0092), SIMD2(0.0012, -0.0080)], 4, cap: true, sky: [0.5, 0.5, 0.6, 0.7, 0.3])
        m.loft(0.020, 0.033, 0.004, [SIMD2(0, -0.0080), SIMD2(0, -0.0066), SIMD2(0.0006, -0.0061)], 5, cap: true, sky: [0.3, 0.3, 0.3])
        for s: Float in [1, -1] {                                                            // the jaws, and the rubber in them
            m.block(V3(0.0060, 0.0150, 0.0016), V3(s * 0.0330, 0.004, -0.0125), 4, sky: 0.6)
            m.block(V3(0.0086, 0.0150, 0.0016), V3(s * 0.0400, 0.004, -0.0032), 4, 0.003, turn: float3x3(V3(0, 0, -1), V3(0, 1, 0), V3(1, 0, 0)))
            m.block(V3(0.0066, 0.0136, 0.0007), V3(s * 0.0380, 0.004, -0.0024), 5, 0.002, turn: float3x3(V3(0, 0, -1), V3(0, 1, 0), V3(1, 0, 0)), sky: 0.5)
            m.block(V3(0.0021, 0.0146, 0.0010), V3(s * 0.0384, 0.004, 0.0062), 4, 0.001)
        }
        for s: Float in [1, -1] { m.block(V3(0.0050, 0.0012, 0.0080), V3(s * 0.014, -0.0762, -0.0050), 4); m.block(V3(0.0050, 0.0036, 0.0010), V3(s * 0.014, -0.0738, 0.0056), 4); m.block(V3(0.0046, 0.0165, 0.0011), V3(s * 0.014, -0.0560, -0.0126), 4, sky: 0.5) }
        m.bar(V3(0, -0.012, -0.0170), V3(0, -0.012, -0.0230), 0.0105, 7, sky: 0.6)                 // the ring of the ball joint
        m.bar(V3(0, -0.012, -0.0230), V3(0, -0.058, -0.0420), 0.0050, 4, sky: 0.6)
        m.bar(V3(0, -0.058, -0.0420), V3(0, -0.082, -0.0440), 0.0072, 4, sky: 0.6)
        m.loft(0.024, 0.024, 0.024, [SIMD2(0, 0), SIMD2(0, 0.003), SIMD2(0.002, 0.005), SIMD2(0.012, 0.0085)], 4, at: V3(0, -0.092, -0.045), cap: true, sky: [0.3, 0.5, 0.7, 0.8], turn: float3x3(V3(1, 0, 0), V3(0, 0.26, -0.966), V3(0, 0.966, 0.26)))
        return m
    }
    /// How Jules's glass broke: one blow near the upper right corner. Red: the cracks. Green, blue: which way each splinter leans.
    private static func broken(_ device: MTLDevice) -> MTLTexture {
        let w = 640, h = 1390, space = CGColorSpaceCreateDeviceRGB()
        var px = [UInt8](repeating: 0, count: w * h * 4), seed: UInt64 = 91
        func rnd() -> CGFloat { seed = seed &* 6364136223846793005 &+ 1442695040888963407; return CGFloat(seed >> 40) / CGFloat(1 << 24) }
        px.withUnsafeMutableBytes { raw in
            let c = CGContext(data: raw.baseAddress, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4, space: space, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
            c.setFillColor(red: 0, green: 0.5, blue: 0.5, alpha: 1); c.fill(CGRect(x: 0, y: 0, width: w, height: h))
            let hit = CGPoint(x: 548, y: 1236), n = 13                                        // from the lower left
            var rays: [[CGPoint]] = []
            for k in 0..<n {
                var a = CGFloat(k) / CGFloat(n) * 2 * .pi + (rnd() - 0.5) * 0.3, p = hit, line = [hit]; let long = k % 3 == 1 ? 1250 : 170 + 330 * rnd()
                var gone: CGFloat = 0; while gone < long { let s = 24 + 30 * rnd(); a += (rnd() - 0.5) * 0.26; p.x += cos(a) * s; p.y += sin(a) * s; gone += s; line.append(p) }
                rays.append(line)
            }
            // splinters between two rays catch the light differently
            c.setBlendMode(.normal)
            for k in 0..<n { let a = rays[k], b = rays[(k + 1) % n], m = min(6, a.count, b.count); for j in 0..<m - 1 { c.setFillColor(red: 0, green: 0.5 + (rnd() - 0.5) * 0.7, blue: 0.5 + (rnd() - 0.5) * 0.7, alpha: 1); c.beginPath(); c.addLines(between: [a[j], a[j + 1], b[j + 1], b[j]]); c.closePath(); c.fillPath() } }
            c.setBlendMode(.plusLighter); c.setLineJoin(.round); c.setLineCap(.round)
            func draw(_ l: [CGPoint], _ w0: CGFloat, _ v: CGFloat) { for j in 1..<l.count { let f = 1 - CGFloat(j) / CGFloat(l.count); c.setLineWidth(0.8 + w0 * f); c.setStrokeColor(red: v * (0.45 + 0.55 * f), green: 0, blue: 0, alpha: 1); c.beginPath(); c.move(to: l[j - 1]); c.addLine(to: l[j]); c.strokePath() } }
            for r in rays { draw(r, 2.0, 0.9); if rnd() > 0.45, r.count > 5 { var b = [r[4]], a = atan2(r[5].y - r[4].y, r[5].x - r[4].x) + (rnd() > 0.5 ? 0.6 : -0.6); for _ in 0..<7 { a += (rnd() - 0.5) * 0.3; b.append(CGPoint(x: b.last!.x + cos(a) * 30, y: b.last!.y + sin(a) * 30)) }; draw(b, 0.8, 0.6) } }
            for j in [1, 2, 4] { for k in 0..<n where rnd() > 0.22 { let a = rays[k], b = rays[(k + 1) % n]; if a.count > j, b.count > j { draw([a[j], b[j]], 0.9, 0.7) } } }
            for _ in 0..<46 { let a = rnd() * 2 * .pi, r = 26 * rnd() * rnd(); c.setFillColor(red: 0.9, green: 0, blue: 0, alpha: 1); c.fillEllipse(in: CGRect(x: hit.x + cos(a) * r, y: hit.y + sin(a) * r, width: 1.5 + 3 * rnd(), height: 1.5 + 2 * rnd())) }
        }
        let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .rgba8Unorm, width: w, height: h, mipmapped: true), t = device.makeTexture(descriptor: d)!
        t.replace(region: MTLRegionMake2D(0, 0, w, h), mipmapLevel: 0, withBytes: px, bytesPerRow: w * 4)
        // smaller ones by hand: a queue is not at hand here, and it is done once
        var a = px, x = w, y = h, l = 1
        while l < t.mipmapLevelCount { let nx = max(1, x / 2), ny = max(1, y / 2); var b = [UInt8](repeating: 0, count: nx * ny * 4); for j in 0..<ny { for i in 0..<nx { for k in 0..<4 { let i2 = min(x - 1, i * 2 + 1), j2 = min(y - 1, j * 2 + 1); b[(j * nx + i) * 4 + k] = UInt8((Int(a[(j * 2 * x + i * 2) * 4 + k]) + Int(a[(j * 2 * x + i2) * 4 + k]) + Int(a[(j2 * x + i * 2) * 4 + k]) + Int(a[(j2 * x + i2) * 4 + k])) / 4) } } }
            t.replace(region: MTLRegionMake2D(0, 0, nx, ny), mipmapLevel: l, withBytes: b, bytesPerRow: nx * 4); (a, x, y) = (b, nx, ny); l += 1 }
        return t
    }

    // MARK: a picture

    /// In the main pass, after the hands: they know what light there is.
    func solids(_ e: MTLRenderCommandEncoder, _ r: Renderer, _ f: Frame, frame: MTLBuffer) {
        triangles = 0
        guard !items.isEmpty || cradle != nil else { return }
        let h = r.hands, here = items.first?.m.columns.3.xyz ?? cradle!.columns.3.xyz
        var l = LightU(); l.eye = f.eye
        let near = (h?.lamps ?? []).filter(\.on).map { ($0, simd_reduce_max($0.color) / max(0.01, simd_distance_squared($0.at, here))) }.sorted { $0.1 > $1.1 }.prefix(4)
        withUnsafeMutableBytes(of: &l.at) { o in let p = o.bindMemory(to: V4.self); for (i, q) in near.enumerated() { p[i] = V4(q.0.at, q.0.size) } }
        withUnsafeMutableBytes(of: &l.color) { o in let p = o.bindMemory(to: V4.self); for (i, q) in near.enumerated() { p[i] = V4(q.0.color, 0) } }
        l.even = V4(h?.even ?? V3(repeating: 0.003), Float(h?.room?.probe ?? 0)); l.info = V4(Float(near.count), h?.airMap?.power ?? 0, h?.airMap?.ground ?? 0, h?.room?.power ?? 0); l.grid = h?.airMap?.grid ?? .zero
        if let q = h?.room?.room { r.bind(q, e) }
        e.setRenderPipelineState(state); e.setDepthStencilState(deepWrite)
        e.setVertexBuffer(frame, offset: 0, index: 1); e.setFragmentBuffer(frame, offset: 0, index: 1)
        e.setFragmentBytes(&l, length: MemoryLayout<LightU>.stride, index: 3)
        e.setFragmentTexture(crack, index: 1); e.setFragmentTexture(h?.airMap?.map ?? noAir, index: 4)
        func one(_ n: String, _ m: float4x4, _ close: Bool, _ i: Item?) {
            let q = meshes[n]!; var u = ThingU(m: m, info: V4(close ? 1 : 0, Float(i?.kind.rawValue ?? 2), i?.screen == nil ? 0 : i!.bright, 0), wet: V4(i?.wet ?? 0, f.eye.w, 0, 0))
            e.setVertexBuffer(q.v, offset: 0, index: 0); e.setVertexBytes(&u, length: MemoryLayout<ThingU>.stride, index: 2); e.setFragmentBytes(&u, length: MemoryLayout<ThingU>.stride, index: 4)
            e.setFragmentTexture(i?.screen ?? dark, index: 0)
            e.drawIndexedPrimitives(type: .triangle, indexCount: q.n, indexType: .uint32, indexBuffer: q.i, indexBufferOffset: 0); triangles += q.n / 3
        }
        if let cradle { one("cradle", cradle, false, nil) }
        for i in items { one(i.kind == .jules ? "jules" : "maya", i.m, i.close, i) }
        r.count(triangles)
    }
}
