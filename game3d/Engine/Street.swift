import Foundation
import Metal
import simd

/// The approved outside of the theatre: baked sheets, neon, bulbs, wet road, rain.
final class Street {
    struct Part { let name: String; let vertices: Int; let indices: Int; let count: Int; var lo = V3(repeating: -.infinity), hi = V3(repeating: .infinity), lite: [(at: Int, count: Int)] = [] }
    private(set) var parts: [Part] = []
    private(set) var mesh: MTLBuffer!
    private var sight: Sight?, shown: [UInt32]?, light: MTLBuffer?, eye = V3()
    private(set) var drawn = 0, calls = 0
    private var sheets: [String: [MTLTexture]] = [:]
    private var textures: [String: MTLTexture] = [:]
    private var bulbs: MTLBuffer!, bulbShape: MTLBuffer!, bulbIndex: MTLBuffer!, lamps: MTLBuffer!, ground: MTLBuffer!, panes: MTLBuffer!, edge: MTLBuffer!
    private var bulbCount = 0, bulbIndices = 0, groundCount = 0, paneCount = 0, lampCount = 0
    private var states: [String: MTLRenderPipelineState] = [:]
    private let ripplePipe: MTLRenderPipelineState
    private let ripple: MTLTexture
    private let device: MTLDevice
    let film: MTLTexture
    static let chunks = ["front", "facade", "street", "far"]
    /// In the city the road, the sky and the rain are the city's.
    var inCity = false
    static let footprint = (lo: V3(-9.2, 0.7, -2), hi: V3(9.3, 40, 12))

    init(shelf: Shelf, library: MTLLibrary, hdr: MTLPixelFormat, samples: Int, mesh other: URL? = nil) throws {
        device = shelf.device
        inCity = other != nil
        let url = shelf.folder.appendingPathComponent("rooms/street")
        film = try shelf.film(url.appendingPathComponent("film.lut"))
        let q = MTLRenderPipelineDescriptor()
        q.vertexFunction = library.makeFunction(name: "fullVertex")
        q.fragmentFunction = library.makeFunction(name: "rippleFragment")
        q.colorAttachments[0].pixelFormat = .rg16Float
        ripplePipe = try device.makeRenderPipelineState(descriptor: q)
        let r = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .rg16Float, width: 512, height: 512, mipmapped: true)
        r.usage = [.renderTarget, .shaderRead]
        r.storageMode = .private
        ripple = device.makeTexture(descriptor: r)!

        let data = try Data(contentsOf: other ?? url.appendingPathComponent("scene.mesh"), options: .mappedIfSafe)
        let head = Int(data.withUnsafeBytes { $0.loadUnaligned(as: UInt32.self) })
        let list = try JSONSerialization.jsonObject(with: data.subdata(in: 4..<4 + head)) as! [[String: Any]]
        var at = 0
        for p in list {
            let v = p["vertices"] as! Int, i = p["indices"] as! Int
            parts.append(Part(name: p["name"] as! String, vertices: at, indices: at + v * 20, count: i))
            at += v * 20 + i * 4
        }
        mesh = data.withUnsafeBytes { device.makeBuffer(bytes: $0.baseAddress! + 4 + head, length: at, options: .storageModeShared) }
        settle()
        if let other { cutUp(); sight = Sight(other.deletingLastPathComponent().appendingPathComponent("street.see"), count: parts.count, sum: parts.reduce(0) { $0 + $1.count } / 3) }
        for k in Self.chunks + ["ground"] { sheets[k] = try ["night", "neon", "house"].map { try shelf.texture("rooms/street/\(k)-\($0).ktx") } }
        for k in ["water", "tar-color", "tar-shape", "slab-color", "slab-shape", "sky"] { textures[k] = try shelf.texture("rooms/street/\(k).ktx") }
        let live = try JSONSerialization.jsonObject(with: Data(contentsOf: url.appendingPathComponent("live.json"))) as! [String: Any]
        func floats(_ v: Any) -> [Float] { (v as! [NSNumber]).map(\.floatValue) }
        let b = (live["bulbs"] as! [Any]).map(floats)
        bulbCount = b.count
        bulbs = buffer(b.flatMap { [$0[0], $0[1], $0[2], $0[5]] })
        let l = (live["lamps"] as! [Any]).map(floats)
        lampCount = l.count
        lamps = buffer(l.flatMap { $0 })
        makeBulb()
        makeGround()
        let glass = try other.map { try JSONSerialization.jsonObject(with: Data(contentsOf: $0.deletingLastPathComponent().appendingPathComponent("panes.json"))) } ?? live["panes"]!
        makeGlass((glass as! [Any]).map { ($0 as! [Any]).map(floats) })
        makeEdge()

        func state(_ name: String, _ v: String, _ f: String, samples: Int, add: Bool = false) throws {
            let d = MTLRenderPipelineDescriptor()
            d.label = name
            d.vertexFunction = library.makeFunction(name: v)
            d.fragmentFunction = library.makeFunction(name: f)
            d.rasterSampleCount = samples
            d.depthAttachmentPixelFormat = .depth32Float
            let c = d.colorAttachments[0]!
            c.pixelFormat = hdr
            if add { c.isBlendingEnabled = true; (c.sourceRGBBlendFactor, c.destinationRGBBlendFactor) = (.one, .one) }
            states[name] = try device.makeRenderPipelineState(descriptor: d)
        }
        for (tag, n) in [("", samples), ("-mirror", 2)] {
            for k in ["solid", "tube", "bulb", "sky"] { try state(k + tag, k + "Vertex", k + "Fragment", samples: n) }
        }
        try state("ground", "groundVertex", "groundFragment", samples: samples)
        try state("pane", "glassVertex", "paneFragment", samples: samples, add: true)
        try state("rain", "rainVertex", "rainFragment", samples: samples, add: true)
        try state("splash", "splashVertex", "rainFragment", samples: samples, add: true)
        try state("halo", "haloVertex", "haloFragment", samples: samples, add: true)
    }

    private func buffer<T>(_ a: [T]) -> MTLBuffer { a.withUnsafeBytes { device.makeBuffer(bytes: $0.baseAddress!, length: max(16, $0.count), options: .storageModeShared)! } }

    private func vertex(_ p: V3, _ n: V3) -> [UInt8] {
        var out = [UInt8]()
        withUnsafeBytes(of: (p.x, p.y, p.z)) { out += $0 }
        for c in [n.x, n.y, n.z, 0] { out.append(UInt8(bitPattern: Int8(max(-127, min(127, c * 127))))) }
        return out + [0, 0, 0, 0]
    }

    private func makeBulb() {
        let profile: [(Float, Float)] = [(0.0001, -0.118), (0.016, -0.115), (0.029, -0.103), (0.036, -0.085), (0.035, -0.066), (0.026, -0.045), (0.016, -0.028), (0.015, -0.01), (0.03, 0.0), (0.03, 0.02)]
        let sides = 10
        var v = [UInt8](), i = [UInt16]()
        for (j, p) in profile.enumerated() {
            let a = profile[max(0, j - 1)], b = profile[min(profile.count - 1, j + 1)]
            for s in 0..<sides {
                let t = Float(s) / Float(sides) * 2 * .pi
                v += vertex(V3(p.0 * cos(t), p.0 * sin(t), p.1), simd_normalize(V3((b.1 - a.1) * cos(t), (b.1 - a.1) * sin(t), a.0 - b.0)))
                if j + 1 < profile.count {
                    let q = [j * sides + s, j * sides + (s + 1) % sides, (j + 1) * sides + (s + 1) % sides, (j + 1) * sides + s].map(UInt16.init)
                    i += [q[0], q[1], q[2], q[0], q[2], q[3]]
                }
            }
        }
        bulbShape = buffer(v)
        bulbIndex = buffer(i)
        bulbIndices = i.count
    }

    private func makeGround() {
        var v = [Float]()
        func quad(_ x0: Float, _ y0: Float, _ x1: Float, _ y1: Float, _ z: Float) {
            let nx = max(1, Int((x1 - x0) / 6)), ny = max(1, Int((y1 - y0) / 6))
            for i in 0..<nx { for j in 0..<ny {
                let a = x0 + (x1 - x0) * Float(i) / Float(nx), b = x0 + (x1 - x0) * Float(i + 1) / Float(nx)
                let c = y0 + (y1 - y0) * Float(j) / Float(ny), d = y0 + (y1 - y0) * Float(j + 1) / Float(ny)
                v += [a, c, z, b, c, z, b, d, z, a, c, z, b, d, z, a, d, z]
            } }
        }
        quad(-60, -23.5, 60, -4.9, 0)
        quad(9.3, -4.9, 14, 40, 0)
        quad(14, -4.9, 60, 40, 0.16)
        // The pavement stops at the front doors and leaves the alley its own floor.
        quad(-60, -4.9, -13, 40, 0.16)
        quad(-13, -4.9, -8.5, -3, 0.16)
        quad(-8.5, -4.9, 9.3, 0.72, 0.16)
        ground = buffer(v)
        groundCount = v.count / 3
    }

    private func makeGlass(_ windows: [[[Float]]]) {
        var v = [UInt8](), n = 0
        for f in windows where f.count >= 3 {
            let p = f.map { V3($0[0], $0[1], $0[2]) }
            let c = simd_cross(p[1] - p[0], p[2] - p[0])
            guard simd_length(c) > 1e-6 else { continue }
            let up = simd_normalize(c)
            for k in 1..<(p.count - 1) { for q in [p[0], p[k], p[k + 1]] { v += vertex(q, up); n += 1 } }
        }
        panes = buffer(v)
        paneCount = n
    }

    private func makeEdge() {
        var p = [SIMD2<Float>]()
        let r: Float = 1.25, half: Float = 5.05, front: Float = -3.76
        for k in 0...15 { let a = Float(k) / 15 * .pi / 2; p.append(SIMD2(-half + r - r * cos(a), front + r - r * sin(a))) }
        for k in 0...32 { p.append(SIMD2(-half + r + (2 * half - 2 * r) * Float(k) / 32, front)) }
        for k in 0...15 { let a = Float(k) / 15 * .pi / 2; p.append(SIMD2(half - r + r * sin(a), front + r - r * cos(a))) }
        var e = [V4]()
        for k in 0..<64 { let a = p[k % (p.count - 1)], b = p[k % (p.count - 1) + 1]; e.append(V4(a.x, a.y, b.x, b.y)) }
        edge = buffer(e)
    }

    /// The front's stones stand on the pavement, and behind the doors their undersides would lie in the very plane of the lobby floor and flash through it.
    /// Nobody can see them, so they go a little way down into it.
    private func settle() {
        for p in parts where p.name == "facade" || p.name == "front" {
            let at = mesh.contents() + p.vertices
            for i in 0..<(p.indices - p.vertices) / 20 {
                let v = at + i * 20, z = v.load(fromByteOffset: 8, as: Float.self)
                if v.load(fromByteOffset: 14, as: Int8.self) < -120, abs(z - 0.16) < 0.002 { v.storeBytes(of: 0.14, toByteOffset: 8, as: Float.self) }
            }
        }
    }

    /// In the city it is one block among many, so what is out of the picture must not be drawn: big parts become pieces 12 m across.
    private func cutUp() {
        var flat: [UInt32] = []
        parts = parts.flatMap { p -> [Part] in
            let at = mesh.contents() + p.vertices, list = (mesh.contents() + p.indices).bindMemory(to: UInt32.self, capacity: p.count)
            func spot(_ i: UInt32) -> V3 { let q = at.advanced(by: Int(i) * 20).assumingMemoryBound(to: Float.self); return V3(q[0], q[1], q[2]) }
            var piles: [SIMD2<Int32>: [UInt32]] = [:]
            for t in stride(from: 0, to: p.count, by: 3) {
                let c = (spot(list[t]) + spot(list[t + 1]) + spot(list[t + 2])) / 36
                piles[SIMD2(Int32(c.x.rounded(.down)), Int32(c.y.rounded(.down))), default: []] += [list[t], list[t + 1], list[t + 2]]
            }
            var first = 0, out: [Part] = []
            for (_, pile) in piles.sorted(by: { ($0.key.x, $0.key.y) < ($1.key.x, $1.key.y) }) {
                var q = Part(name: p.name, vertices: p.vertices, indices: p.indices + first * 4, count: pile.count, lo: V3(repeating: .infinity), hi: V3(repeating: -.infinity))
                for (k, i) in pile.enumerated() { list[first + k] = i; let v = spot(i); q.lo = simd_min(q.lo, v); q.hi = simd_max(q.hi, v) }
                first += pile.count
                out.append(q)
            }
            let n = (p.indices - p.vertices) / 20, spots = (0..<n).map { spot(UInt32($0)) }
            let up = (0..<n).map { i in at.loadUnaligned(fromByteOffset: i * 20 + 12, as: SIMD4<Int8>.self) }.map { V3(Float($0.x), Float($0.y), Float($0.z)) }
            let lists = out.map { Array(UnsafeBufferPointer(start: (mesh.contents() + $0.indices).assumingMemoryBound(to: UInt32.self), count: $0.count)) }
            for cell in [Float(0.022), 0.06] { for (i, l) in Thin.out(spots, up, lists, cell: cell).enumerated() { out[i].lite.append((flat.count * 4, l.count)); flat += l } }
            return out
        }
        light = buffer(flat)
    }
    var blind = false
    func look(_ a: V3, _ b: V3) { eye = a; shown = blind ? nil : sight?.seen(a, b); drawn = 0; calls = 0 }

    /// For a lamp's look round: all of it, at its lighter version.
    func standing(_ e: MTLRenderCommandEncoder) {
        for p in parts where Self.chunks.contains(p.name) {
            let (list, at, count) = light == nil || p.lite.isEmpty ? (mesh!, p.indices, p.count) : (light!, p.lite[0].at, p.lite[0].count)
            guard count > 0 else { continue }
            e.setVertexBuffer(mesh, offset: p.vertices, index: 0)
            e.drawIndexedPrimitives(type: .triangle, indexCount: count, indexType: .uint32, indexBuffer: list, indexBufferOffset: at)
        }
    }
    // MARK: drawing

    func prepare(_ c: MTLCommandBuffer, _ frame: MTLBuffer) {
        if inCity { return }
        let d = MTLRenderPassDescriptor()
        d.colorAttachments[0].texture = ripple
        d.colorAttachments[0].loadAction = .dontCare
        d.colorAttachments[0].storeAction = .store
        let e = c.makeRenderCommandEncoder(descriptor: Meter.mark(d, "street rings"))!
        e.label = "Rings"
        e.setRenderPipelineState(ripplePipe)
        e.setFragmentBuffer(frame, offset: 0, index: 1)
        e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)
        e.endEncoding()
        let b = c.makeBlitCommandEncoder()!
        b.generateMipmaps(for: ripple)
        b.endEncoding()
    }

    func solids(_ e: MTLRenderCommandEncoder, _ view: float4x4, mirrored: Bool, mirror: MTLTexture?, shadow: MTLTexture, write: MTLDepthStencilState, read: MTLDepthStencilState) {
        let tag = mirrored ? "-mirror" : ""
        e.setDepthStencilState(write)
        e.setFragmentTexture(shadow, index: 11)
        func part(_ i: Int) {
            let p = parts[i]
            if let shown, shown[i >> 5] & (1 << UInt32(i & 31)) == 0 { return }
            if inCity, Renderer.outside(p.lo, p.hi, view) { return }
            let far = simd_length(simd_max(simd_max(p.lo - eye, eye - p.hi), .zero))
            if inCity, mirrored, far > 120 || simd_length(p.hi - p.lo) < far * 0.05 { return }
            let level = inCity && Self.chunks.contains(p.name) ? City.level(far, mirrored ? 0.36 : 1) : 0
            let (list, at, count) = level == 0 || light == nil ? (mesh!, p.indices, p.count) : (light!, p.lite[level - 1].at, p.lite[level - 1].count)
            guard count > 0 else { return }
            drawn += count / 3; calls += 1
            e.setVertexBuffer(mesh, offset: p.vertices, index: 0)
            e.drawIndexedPrimitives(type: .triangle, indexCount: count, indexType: .uint32, indexBuffer: list, indexBufferOffset: at)
        }
        e.setRenderPipelineState(states["tube" + tag]!)
        for (name, power) in [("name", Float(9)), ("trim", Float(6))] {
            var p = power
            e.setFragmentBytes(&p, length: 4, index: 3)
            parts.indices.filter { parts[$0].name == name }.forEach(part)
        }
        e.setRenderPipelineState(states["bulb" + tag]!)
        e.setVertexBuffer(bulbShape, offset: 0, index: 0)
        e.setVertexBuffer(bulbs, offset: 0, index: 4)
        e.drawIndexedPrimitives(type: .triangle, indexCount: bulbIndices, indexType: .uint16, indexBuffer: bulbIndex, indexBufferOffset: 0, instanceCount: bulbCount)
        e.setRenderPipelineState(states["solid" + tag]!)
        for k in Self.chunks {
            for (i, t) in sheets[k]!.enumerated() { e.setFragmentTexture(t, index: i) }
            parts.indices.filter { parts[$0].name == k }.forEach(part)
        }
        if inCity { return }
        if !mirrored, let mirror {
            e.setRenderPipelineState(states["ground"]!)
            for (i, t) in sheets["ground"]!.enumerated() { e.setFragmentTexture(t, index: i) }
            for (i, k) in ["water", "tar-color", "tar-shape", "slab-color", "slab-shape"].enumerated() { e.setFragmentTexture(textures[k], index: 3 + i) }
            e.setFragmentTexture(ripple, index: 8)
            e.setFragmentTexture(mirror, index: 9)
            e.setVertexBuffer(ground, offset: 0, index: 0)
            e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: groundCount)
        }
        e.setDepthStencilState(read)
        e.setRenderPipelineState(states["sky" + tag]!)
        e.setFragmentTexture(textures["sky"], index: 0)
        e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)
    }

    func air(_ e: MTLRenderCommandEncoder, rain: Float, drops: Int) {
        e.setRenderPipelineState(states["pane"]!)
        e.setFragmentTexture(textures["sky"], index: 0)
        e.setVertexBuffer(panes, offset: 0, index: 0)
        e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: paneCount)
        e.setVertexBuffer(lamps, offset: 0, index: 5)
        e.setRenderPipelineState(states["halo"]!)
        e.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4, instanceCount: lampCount)
        let n = Int(Float(drops) * rain)
        guard n > 0 else { return }
        e.setRenderPipelineState(states["rain"]!)
        e.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4, instanceCount: n)
        e.setRenderPipelineState(states["splash"]!)
        e.setVertexBuffer(edge, offset: 0, index: 4)
        e.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4, instanceCount: 1420)
    }
}
