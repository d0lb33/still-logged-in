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

    init(file: URL, device: MTLDevice, library: MTLLibrary, color: MTLPixelFormat, samples: Int) throws {
        let d = MTLRenderPipelineDescriptor()
        d.label = "phones"; d.vertexFunction = library.makeFunction(name: "heldVertex"); d.fragmentFunction = library.makeFunction(name: "heldFragment")
        d.colorAttachments[0].pixelFormat = color; d.depthAttachmentPixelFormat = .depth32Float; d.rasterSampleCount = samples
        state = try device.makeRenderPipelineState(descriptor: d)
        let s = MTLDepthStencilDescriptor(); s.isDepthWriteEnabled = true; s.depthCompareFunction = .greater; deepWrite = device.makeDepthStencilState(descriptor: s)!
        dark = device.makeTexture(descriptor: MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .rgba8Unorm, width: 1, height: 1, mipmapped: false))!
        dark.replace(region: MTLRegionMake2D(0, 0, 1, 1), mipmapLevel: 0, withBytes: [UInt8](arrayLiteral: 1, 1, 2, 255), bytesPerRow: 4)
        let t = MTLTextureDescriptor(); t.textureType = .type2DArray; t.pixelFormat = .rg11b10Float; (t.width, t.height, t.arrayLength) = (1, 1, 12); noAir = device.makeTexture(descriptor: t)!
        crack = Self.broken(device)
try read(file, device)
    }

    // MARK: how they are made

    /// phones/make.py models them in Blender: Jules's phone, Maya's in its case, and the holder.
    private func read(_ file: URL, _ device: MTLDevice) throws {
        let raw = try Data(contentsOf: file); var at = 0
        func number() throws -> Int { guard at + 4 <= raw.count else { throw PackFault.damaged(file.lastPathComponent) }; defer { at += 4 }; return Int(raw.withUnsafeBytes { $0.loadUnaligned(fromByteOffset: at, as: UInt32.self) }) }
        for _ in 0..<(try number()) {
            guard at + 8 <= raw.count else { throw PackFault.damaged(file.lastPathComponent) }
            let name = String(decoding: raw[at..<at + 8].prefix { $0 != 0 }, as: UTF8.self); at += 8
            let v = try number(), i = try number(), vb = v * MemoryLayout<Vert>.stride
            guard at + vb + i * 4 <= raw.count, let a = raw.withUnsafeBytes({ device.makeBuffer(bytes: $0.baseAddress! + at, length: vb, options: .storageModeShared) }), let b = raw.withUnsafeBytes({ device.makeBuffer(bytes: $0.baseAddress! + at + vb, length: i * 4, options: .storageModeShared) }) else { throw PackFault.damaged(file.lastPathComponent) }
            meshes[name] = (a, b, i); at += vb + i * 4
        }
        guard ["jules", "maya", "cradle"].allSatisfy({ meshes[$0] != nil }) else { throw PackFault.damaged(file.lastPathComponent) }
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
