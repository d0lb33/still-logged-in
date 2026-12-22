import Foundation
import Metal
import MetalFX
import MetalKit
import simd

/// Mirrors `Frame` in Shaders.metal.
struct Frame {
    var viewProj = matrix_identity_float4x4
    var mirrorProj = matrix_identity_float4x4
    var eye = SIMD4<Float>()
    var right = SIMD4<Float>()
    var ahead = SIMD4<Float>()
    var light = SIMD4<Float>(1, 1, 1, 1)
    var size = SIMD4<Float>()
    var look = SIMD4<Float>(1, 0.085, 0.022, 0)
    var touches: (SIMD4<Float>, SIMD4<Float>, SIMD4<Float>, SIMD4<Float>, SIMD4<Float>, SIMD4<Float>, SIMD4<Float>, SIMD4<Float>) =
        (.zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero)
}

/// What one picture needs to know.
struct Shot {
    var eye = SIMD3<Float>(-6.4, -18.6, 1.3)
    var yaw: Float = 0.413
    var tilt: Float = 0.177        // tangent of the upward angle; a lens shift, so walls stay upright
    var zoom: Float = 1
    var time: Float = 0
    var light = SIMD4<Float>(1, 1, 1, 1)
    var rain: Float = 1
    var touches: [SIMD4<Float>] = []
}

/// How hard to work.
struct Effort: Equatable {
    var scale: Float = 1           // of the screen's own resolution
    var mirror: Float = 0.6        // of that, for the reflection
    var drops = 14000
    var fps = 60
}

final class Renderer {
    let device: MTLDevice
    let queue: MTLCommandQueue
    let output: MTLPixelFormat
    private let library: MTLLibrary
    private let hdr = MTLPixelFormat.rg11b10Float
    private let samples = 4

    private struct Part { let name: String; let vertices: Int; let indices: Int; let count: Int }
    private var parts: [Part] = []
    private var mesh: MTLBuffer!
    private var sheets: [String: [MTLTexture]] = [:]
    private var textures: [String: MTLTexture] = [:]
    private var film: MTLTexture!
    private var bulbs: MTLBuffer!, bulbShape: MTLBuffer!, bulbIndex: MTLBuffer!, lamps: MTLBuffer!, ground: MTLBuffer!, panes: MTLBuffer!, doors: MTLBuffer!, edge: MTLBuffer!
    private var bulbCount = 0, bulbIndices = 0, groundCount = 0, paneCount = 0, doorCount = 0, lampCount = 0
    private var states: [String: MTLRenderPipelineState] = [:]
    private var depthWrite: MTLDepthStencilState!, depthRead: MTLDepthStencilState!
    private var frames: [MTLBuffer] = []
    private var turn = 0
    let slots = DispatchSemaphore(value: 3)

    private var sized = (w: 0, h: 0, ow: 0, oh: 0, mirror: Float(0))
    private var color: MTLTexture!, colorMS: MTLTexture!, depthMS: MTLTexture!
    private var mirror: MTLTexture!, mirrorMS: MTLTexture!, mirrorDepth: MTLTexture!
    private var ripple: MTLTexture!, bloom: [MTLTexture] = [], graded: MTLTexture!, upscaled: MTLTexture!
    private var scaler: MTLFXSpatialScaler?
    private(set) var triangles = 0

    static let chunks = ["front", "facade", "lobby", "street", "far"]

    init(device: MTLDevice, library: MTLLibrary, assets: URL, output: MTLPixelFormat) throws {
        self.device = device
        self.library = library
        self.output = output
        queue = device.makeCommandQueue()!
        try load(assets)
        try build()
        for _ in 0..<3 { frames.append(device.makeBuffer(length: MemoryLayout<Frame>.stride, options: .storageModeShared)!) }
    }

    // MARK: assets

    private func load(_ url: URL) throws {
        let data = try Data(contentsOf: url.appendingPathComponent("scene.mesh"), options: .mappedIfSafe)
        let head = Int(data.withUnsafeBytes { $0.loadUnaligned(as: UInt32.self) })
        let list = try JSONSerialization.jsonObject(with: data.subdata(in: 4..<4 + head)) as! [[String: Any]]
        var at = 0
        for p in list {
            let v = p["vertices"] as! Int, i = p["indices"] as! Int
            parts.append(Part(name: p["name"] as! String, vertices: at, indices: at + v * 20, count: i))
            at += v * 20 + i * 4
        }
        mesh = data.withUnsafeBytes { device.makeBuffer(bytes: $0.baseAddress! + 4 + head, length: at, options: .storageModeShared) }
        triangles = parts.reduce(0) { $0 + $1.count / 3 }

        let loader = MTKTextureLoader(device: device)
        let options: [MTKTextureLoader.Option: Any] = [.textureStorageMode: MTLStorageMode.private.rawValue, .textureUsage: MTLTextureUsage.shaderRead.rawValue]
        func texture(_ name: String) throws -> MTLTexture { try loader.newTexture(URL: url.appendingPathComponent(name + ".ktx"), options: options) }
        for k in Self.chunks + ["ground"] { sheets[k] = try ["night", "neon", "house"].map { try texture("\(k)-\($0)") } }
        for k in ["water", "tar-color", "tar-shape", "slab-color", "slab-shape", "sky"] { textures[k] = try texture(k) }

        let table = try Data(contentsOf: url.appendingPathComponent("film.lut"))
        let d = MTLTextureDescriptor()
        d.textureType = .type3D
        d.pixelFormat = .rgba16Unorm
        (d.width, d.height, d.depth) = (48, 48, 48)
        film = device.makeTexture(descriptor: d)!
        table.withUnsafeBytes { film.replace(region: MTLRegionMake3D(0, 0, 0, 48, 48, 48), mipmapLevel: 0, slice: 0, withBytes: $0.baseAddress!, bytesPerRow: 48 * 8, bytesPerImage: 48 * 48 * 8) }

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
        makeGlass((live["panes"] as! [Any]).map { ($0 as! [Any]).map(floats) }, (live["glass"] as! [Any]).map(floats))
        makeEdge()
    }

    private func buffer<T>(_ a: [T]) -> MTLBuffer { a.withUnsafeBytes { device.makeBuffer(bytes: $0.baseAddress!, length: $0.count, options: .storageModeShared)! } }

    /// Packs a vertex the way scene.mesh does: position, normal, sheet position.
    private func vertex(_ p: SIMD3<Float>, _ n: SIMD3<Float>) -> [UInt8] {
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
                let n = simd_normalize(SIMD3((b.1 - a.1) * cos(t), (b.1 - a.1) * sin(t), a.0 - b.0))
                v += vertex(SIMD3(p.0 * cos(t), p.0 * sin(t), p.1), n)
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
            // Small squares keep the numbers steady near the lens.
            let nx = max(1, Int((x1 - x0) / 6)), ny = max(1, Int((y1 - y0) / 6))
            for i in 0..<nx { for j in 0..<ny {
                let a = x0 + (x1 - x0) * Float(i) / Float(nx), b = x0 + (x1 - x0) * Float(i + 1) / Float(nx)
                let c = y0 + (y1 - y0) * Float(j) / Float(ny), d = y0 + (y1 - y0) * Float(j + 1) / Float(ny)
                v += [a, c, z, b, c, z, b, d, z, a, c, z, b, d, z, a, d, z]
            } }
        }
        quad(-60, -40, 60, -4.9, 0)
        quad(9.3, -4.9, 14, 40, 0)
        quad(-60, -4.9, 9.3, 40, 0.16)
        quad(14, -4.9, 60, 40, 0.16)
        ground = buffer(v)
        groundCount = v.count / 3
    }

    private func makeGlass(_ windows: [[[Float]]], _ door: [[Float]]) {
        var v = [UInt8](), n = 0
        for f in windows where f.count >= 3 {
            let p = f.map { SIMD3($0[0], $0[1], $0[2]) }
            let c = simd_cross(p[1] - p[0], p[2] - p[0])
            guard simd_length(c) > 1e-6 else { continue }
            let up = simd_normalize(c)
            for k in 1..<(p.count - 1) { for q in [p[0], p[k], p[k + 1]] { v += vertex(q, up); n += 1 } }
        }
        panes = buffer(v)
        paneCount = n
        v = []
        n = 0
        for d in door {
            let q = [SIMD3(d[0], d[4], d[2]), SIMD3(d[1], d[4], d[2]), SIMD3(d[1], d[4], d[3]), SIMD3(d[0], d[4], d[3])]
            for k in [0, 1, 2, 0, 2, 3] { v += vertex(q[k], SIMD3(0, -1, 0)); n += 1 }
        }
        doors = buffer(v)
        doorCount = n
    }

    /// The canopy's lip, as 64 short runs for the water to fall from.
    private func makeEdge() {
        var p = [SIMD2<Float>]()
        let r: Float = 1.25, half: Float = 5.05, front: Float = -3.76
        for k in 0...15 { let a = Float(k) / 15 * .pi / 2; p.append(SIMD2(-half + r - r * cos(a), front + r - r * sin(a))) }
        for k in 0...32 { p.append(SIMD2(-half + r + (2 * half - 2 * r) * Float(k) / 32, front)) }
        for k in 0...15 { let a = Float(k) / 15 * .pi / 2; p.append(SIMD2(half - r + r * sin(a), front + r - r * cos(a))) }
        var e = [SIMD4<Float>]()
        for k in 0..<64 { let a = p[k % (p.count - 1)], b = p[k % (p.count - 1) + 1]; e.append(SIMD4(a.x, a.y, b.x, b.y)) }
        edge = buffer(e)
    }

    // MARK: pipelines

    private func build() throws {
        func state(_ name: String, _ v: String, _ f: String, _ format: MTLPixelFormat, samples: Int = 1, depth: Bool = false, blend: String? = nil) throws {
            let d = MTLRenderPipelineDescriptor()
            d.label = name
            d.vertexFunction = library.makeFunction(name: v)
            d.fragmentFunction = library.makeFunction(name: f)
            d.rasterSampleCount = samples
            let c = d.colorAttachments[0]!
            c.pixelFormat = format
            if depth { d.depthAttachmentPixelFormat = .depth32Float }
            if let blend {
                c.isBlendingEnabled = true
                (c.sourceRGBBlendFactor, c.destinationRGBBlendFactor) = (.one, blend == "add" ? .one : .blendColor)
            }
            states[name] = try device.makeRenderPipelineState(descriptor: d)
        }
        for (tag, n) in [("", samples), ("-mirror", 2)] {
            try state("solid" + tag, "solidVertex", "solidFragment", hdr, samples: n, depth: true)
            try state("tube" + tag, "tubeVertex", "tubeFragment", hdr, samples: n, depth: true)
            try state("bulb" + tag, "bulbVertex", "bulbFragment", hdr, samples: n, depth: true)
            try state("sky" + tag, "skyVertex", "skyFragment", hdr, samples: n, depth: true)
        }
        try state("ground", "groundVertex", "groundFragment", hdr, samples: samples, depth: true)
        try state("pane", "glassVertex", "paneFragment", hdr, samples: samples, depth: true, blend: "add")
        try state("door", "glassVertex", "doorFragment", hdr, samples: samples, depth: true, blend: "add")
        try state("rain", "rainVertex", "rainFragment", hdr, samples: samples, depth: true, blend: "add")
        try state("splash", "splashVertex", "rainFragment", hdr, samples: samples, depth: true, blend: "add")
        try state("halo", "haloVertex", "haloFragment", hdr, samples: samples, depth: true, blend: "add")
        try state("ripple", "fullVertex", "rippleFragment", .rg16Float)
        try state("down", "fullVertex", "downFragment", hdr)
        try state("up", "fullVertex", "upFragment", hdr, blend: "scale")
        try state("film", "fullVertex", "filmFragment", output)
        let d = MTLDepthStencilDescriptor()
        d.depthCompareFunction = .greater
        d.isDepthWriteEnabled = true
        depthWrite = device.makeDepthStencilState(descriptor: d)
        d.depthCompareFunction = .greaterEqual
        d.isDepthWriteEnabled = false
        depthRead = device.makeDepthStencilState(descriptor: d)
    }

    // MARK: targets

    private func resize(_ ow: Int, _ oh: Int, _ e: Effort) {
        let w = max(64, Int(Float(ow) * e.scale) & ~1), h = max(64, Int(Float(oh) * e.scale) & ~1)
        if sized == (w, h, ow, oh, e.mirror) { return }
        sized = (w, h, ow, oh, e.mirror)
        func make(_ w: Int, _ h: Int, _ f: MTLPixelFormat, samples: Int = 1, mips: Bool = false, tile: Bool = false) -> MTLTexture {
            let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: f, width: max(1, w), height: max(1, h), mipmapped: mips)
            if samples > 1 { d.textureType = .type2DMultisample; d.sampleCount = samples }
            d.usage = tile ? .renderTarget : [.renderTarget, .shaderRead]
            d.storageMode = tile ? .memoryless : .private   // tile-only targets never touch main memory: less power, less heat
            return device.makeTexture(descriptor: d)!
        }
        color = make(w, h, hdr)
        colorMS = make(w, h, hdr, samples: samples, tile: true)
        depthMS = make(w, h, .depth32Float, samples: samples, tile: true)
        let mw = Int(Float(w) * e.mirror), mh = Int(Float(h) * e.mirror)
        mirror = make(mw, mh, hdr, mips: true)
        mirrorMS = make(mw, mh, hdr, samples: 2, tile: true)
        mirrorDepth = make(mw, mh, .depth32Float, samples: 2, tile: true)
        if ripple == nil { ripple = make(512, 512, .rg16Float, mips: true) }
        bloom = (1...6).map { make(w >> $0, h >> $0, hdr) }
        scaler = nil
        if e.scale < 0.99, MTLFXSpatialScalerDescriptor.supportsDevice(device) {
            graded = make(w, h, output)
            let d = MTLFXSpatialScalerDescriptor()
            (d.inputWidth, d.inputHeight, d.outputWidth, d.outputHeight) = (w, h, ow, oh)
            (d.colorTextureFormat, d.outputTextureFormat) = (output, output)
            d.colorProcessingMode = .perceptual
            scaler = d.makeSpatialScaler(device: device)
            let u = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: output, width: ow, height: oh, mipmapped: false)
            u.usage = [.renderTarget, .shaderRead, .shaderWrite]
            u.storageMode = .private
            upscaled = device.makeTexture(descriptor: u)
        }
    }

    // MARK: a picture

    static func lens(_ s: Shot, aspect: Float) -> SIMD2<Float> {
        // As wide as the still in portrait; as tall as is comfortable in landscape.
        let across = max(0.43 / s.zoom, 0.50 * aspect / s.zoom * (aspect > 1 ? 0.82 : 0))
        return SIMD2(1 / across, aspect / across)
    }

    static func matrix(_ s: Shot, aspect: Float, mirrored: Bool) -> float4x4 {
        let f = lens(s, aspect: aspect), sy = sin(s.yaw), cy = cos(s.yaw)
        let r = SIMD3(cy, -sy, 0), a = SIMD3(sy, cy, 0), m: Float = mirrored ? -1 : 1
        let rows = [
            SIMD4(r * f.x, -f.x * simd_dot(r, s.eye)),
            SIMD4(SIMD3(0, 0, m) * f.y - a * f.y * s.tilt, f.y * (-s.eye.z + s.tilt * simd_dot(a, s.eye))),
            SIMD4<Float>(0, 0, 0, 0.12),
            SIMD4(a, -simd_dot(a, s.eye)),
        ]
        return float4x4(rows: rows)
    }

    /// Draws into `target`. The caller has already waited on `slots`; it is signalled when the chip is done.
    func draw(_ shot: Shot, effort: Effort, to target: MTLTexture, commands c: MTLCommandBuffer, last: ((MTLCommandBuffer) -> Void)? = nil) {
        resize(target.width, target.height, effort)
        turn = (turn + 1) % 3
        let aspect = Float(target.width) / Float(target.height), lens = Self.lens(shot, aspect: aspect)
        var f = Frame()
        f.viewProj = Self.matrix(shot, aspect: aspect, mirrored: false)
        f.mirrorProj = Self.matrix(shot, aspect: aspect, mirrored: true)
        f.eye = SIMD4(shot.eye, shot.time)
        f.right = SIMD4(cos(shot.yaw), -sin(shot.yaw), 0, lens.x)
        f.ahead = SIMD4(sin(shot.yaw), cos(shot.yaw), 0, lens.y)
        f.light = shot.light
        f.size = SIMD4(Float(sized.w), Float(sized.h), 1 / Float(sized.w), 1 / Float(sized.h))
        f.look.x = shot.rain
        f.look.w = shot.tilt
        withUnsafeMutableBytes(of: &f.touches) { raw in
            let t = raw.bindMemory(to: SIMD4<Float>.self)
            for (i, v) in shot.touches.suffix(8).enumerated() { t[i] = v }
        }
        let uniforms = frames[turn]
        uniforms.contents().copyMemory(from: &f, byteCount: MemoryLayout<Frame>.stride)

        func pass(_ t: MTLTexture, load: MTLLoadAction = .dontCare) -> MTLRenderPassDescriptor {
            let d = MTLRenderPassDescriptor()
            d.colorAttachments[0].texture = t
            d.colorAttachments[0].loadAction = load
            d.colorAttachments[0].storeAction = .store
            return d
        }
        func full(_ name: String, _ d: MTLRenderPassDescriptor, _ body: (MTLRenderCommandEncoder) -> Void) {
            let e = c.makeRenderCommandEncoder(descriptor: d)!
            e.label = name
            e.setRenderPipelineState(states[name]!)
            e.setFragmentBuffer(uniforms, offset: 0, index: 1)
            body(e)
            e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)
            e.endEncoding()
        }
        func scenePass(_ ms: MTLTexture, _ depth: MTLTexture, _ resolved: MTLTexture) -> MTLRenderPassDescriptor {
            let d = MTLRenderPassDescriptor()
            d.colorAttachments[0].texture = ms
            d.colorAttachments[0].resolveTexture = resolved
            d.colorAttachments[0].loadAction = .dontCare
            d.colorAttachments[0].storeAction = .multisampleResolve
            d.depthAttachment.texture = depth
            d.depthAttachment.loadAction = .clear
            d.depthAttachment.clearDepth = 0
            d.depthAttachment.storeAction = .dontCare
            return d
        }

        full("ripple", pass(ripple)) { _ in }
        let mirrorPass = c.makeRenderCommandEncoder(descriptor: scenePass(mirrorMS, mirrorDepth, mirror))!
        mirrorPass.label = "Mirror"
        solids(mirrorPass, uniforms, mirrored: true)
        mirrorPass.endEncoding()
        let blit = c.makeBlitCommandEncoder()!
        blit.generateMipmaps(for: ripple)
        blit.generateMipmaps(for: mirror)
        blit.endEncoding()

        let e = c.makeRenderCommandEncoder(descriptor: scenePass(colorMS, depthMS, color))!
        e.label = "Street"
        solids(e, uniforms, mirrored: false)
        e.setDepthStencilState(depthRead)
        e.setRenderPipelineState(states["pane"]!)
        e.setVertexBuffer(uniforms, offset: 0, index: 1)
        e.setFragmentBuffer(uniforms, offset: 0, index: 1)
        e.setFragmentTexture(textures["sky"], index: 0)
        e.setVertexBuffer(panes, offset: 0, index: 0)
        e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: paneCount)
        e.setRenderPipelineState(states["door"]!)
        e.setVertexBuffer(doors, offset: 0, index: 0)
        e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: doorCount)
        e.setVertexBuffer(lamps, offset: 0, index: 5)
        e.setRenderPipelineState(states["halo"]!)
        e.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4, instanceCount: lampCount)
        let drops = Int(Float(effort.drops) * shot.rain)
        if drops > 0 {
            e.setRenderPipelineState(states["rain"]!)
            e.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4, instanceCount: drops)
            e.setRenderPipelineState(states["splash"]!)
            e.setVertexBuffer(edge, offset: 0, index: 4)
            e.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4, instanceCount: 1420)
        }
        e.endEncoding()

        // Glow: halve six times, then climb back, weighting each size like a real lens.
        let weights: [Float] = [0.36, 0.14, 0.18, 0.10, 0.12, 0.10]
        for (i, t) in bloom.enumerated() {
            full("down", pass(t)) { e in
                var first = UInt32(i == 0 ? 1 : 0)
                e.setFragmentBytes(&first, length: 4, index: 0)
                e.setFragmentTexture(i == 0 ? color : bloom[i - 1], index: 0)
            }
        }
        for i in stride(from: 4, through: 0, by: -1) {
            full("up", pass(bloom[i], load: .load)) { e in
                var w = i == 4 ? weights[5] : 1
                e.setFragmentBytes(&w, length: 4, index: 0)
                e.setFragmentTexture(bloom[i + 1], index: 0)
                e.setBlendColor(red: weights[i], green: weights[i], blue: weights[i], alpha: 1)
            }
        }
        full("film", pass(scaler == nil ? target : graded)) { e in
            e.setFragmentTexture(color, index: 0)
            e.setFragmentTexture(bloom[0], index: 1)
            e.setFragmentTexture(film, index: 2)
        }
        if let scaler {
            scaler.colorTexture = graded
            scaler.outputTexture = upscaled
            scaler.encode(commandBuffer: c)
            let b = c.makeBlitCommandEncoder()!
            b.copy(from: upscaled, to: target)
            b.endEncoding()
        }
        c.addCompletedHandler { [slots] b in
            slots.signal()
            last?(b)
        }
    }

    private func solids(_ e: MTLRenderCommandEncoder, _ uniforms: MTLBuffer, mirrored: Bool) {
        let tag = mirrored ? "-mirror" : ""
        var flag = UInt32(mirrored ? 1 : 0)
        e.setDepthStencilState(depthWrite)
        e.setVertexBuffer(uniforms, offset: 0, index: 1)
        e.setFragmentBuffer(uniforms, offset: 0, index: 1)
        e.setVertexBytes(&flag, length: 4, index: 2)
        func part(_ p: Part) {
            e.setVertexBuffer(mesh, offset: p.vertices, index: 0)
            e.drawIndexedPrimitives(type: .triangle, indexCount: p.count, indexType: .uint32, indexBuffer: mesh, indexBufferOffset: p.indices)
        }
        e.setRenderPipelineState(states["tube" + tag]!)
        for (name, power) in [("name", Float(9)), ("trim", Float(6))] {
            var p = power
            e.setFragmentBytes(&p, length: 4, index: 3)
            parts.filter { $0.name == name }.forEach(part)
        }
        e.setRenderPipelineState(states["bulb" + tag]!)
        e.setVertexBuffer(bulbShape, offset: 0, index: 0)
        e.setVertexBuffer(bulbs, offset: 0, index: 4)
        e.drawIndexedPrimitives(type: .triangle, indexCount: bulbIndices, indexType: .uint16, indexBuffer: bulbIndex, indexBufferOffset: 0, instanceCount: bulbCount)
        e.setRenderPipelineState(states["solid" + tag]!)
        for k in Self.chunks {
            for (i, t) in sheets[k]!.enumerated() { e.setFragmentTexture(t, index: i) }
            parts.filter { $0.name == k }.forEach(part)
        }
        if !mirrored {
            e.setRenderPipelineState(states["ground"]!)
            for (i, t) in sheets["ground"]!.enumerated() { e.setFragmentTexture(t, index: i) }
            for (i, k) in ["water", "tar-color", "tar-shape", "slab-color", "slab-shape"].enumerated() { e.setFragmentTexture(textures[k], index: 3 + i) }
            e.setFragmentTexture(ripple, index: 8)
            e.setFragmentTexture(mirror, index: 9)
            e.setVertexBuffer(ground, offset: 0, index: 0)
            e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: groundCount)
        }
        e.setDepthStencilState(depthRead)
        e.setRenderPipelineState(states["sky" + tag]!)
        e.setFragmentTexture(textures["sky"], index: 0)
        e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)
    }
}
