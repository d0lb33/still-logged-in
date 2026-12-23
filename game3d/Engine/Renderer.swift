import Foundation
import Metal
import MetalFX
import QuartzCore
import simd

/// Mirrors `Frame` in Common.h.
struct Frame {
    var viewProj = matrix_identity_float4x4, mirrorProj = matrix_identity_float4x4, torchProj = matrix_identity_float4x4
    var eye = V4(), right = V4(), ahead = V4(), fwd = V4(), up = V4(), size = V4()
    var look = V4(1, 0.085, 0.022, 0)
    var light = V4(1, 1, 1, 1)
    var torchAt = V4(), torchDir = V4(), bounce = V4(), mood = V4()
    var touches: (V4, V4, V4, V4, V4, V4, V4, V4) = (.zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero)
    var drive = V4()
    var boltProj = matrix_identity_float4x4, bolt = V4(), wet = V4(), gust = V4(), cells = V4(1, 1, 1, 0.01), sky = V4(1, 1, 0, 1), front = V4(), rains = V4(1, 1, 1, 1), more = V4(1, 1, 0, 7), haze = V4()          // the weather: Air.swift
    var air = MTLResourceID(), boltSeen = MTLResourceID()
}

struct Beam { var at = V4(), a = V4(), b = V4(), c = V4(), d = V4(), color = V4(0, 0, 0, -1) }

/// What one picture needs to know.
struct Shot {
    var eye = V3(0, 1.5, 1.72)
    var yaw: Float = 0             // 0 looks along +Y, positive turns right
    var pitch: Float = 0
    var roll: Float = 0
    var fov: Float = 62            // degrees across the shorter side of the screen
    var time: Float = 0
    var street: V4? = nil          // night, neon, house, name; nil when the outside cannot be seen
    var rain: Float = 1
    var torch: (at: V3, dir: V3, power: Float)? = nil
    var bounce: V4 = .zero
    var drive: V3? = nil           // the torch is a car's headlamps, and this way is right for it
    var beams = SIMD2<Float>(1, 1) // what is left of its left and its right lamp
    var beam: Beam? = nil
    var dread: Float = 0, black: Float = 0, drained: Float = 0
    var gain: Float = 1            // how wide the eye is open
    var film: MTLTexture? = nil, next: MTLTexture? = nil, mix: Float = 0      // the film response here, and the one we are easing toward
    var dust = true
    var mirror: Float? = nil       // height of the polished floor in view
    var touches: [V4] = []
    var peek: (V3, V3)? = nil      // indoors: two places just outside the doors, to ask what of the street is in sight
}

/// What goes over a threshold with somebody, from one set of rules to another. step: how far through the present step, 0 to 1.
struct Carry { var at = SIMD2<Float>(), yaw: Float = 0, pitch: Float = 0, pace = SIMD2<Float>(), step: Float = 0, foot = false, bob: Float = 0, eye = V3(), lookYaw: Float = 0, lookPitch: Float = 0, fov: Float = 60 }

/// How hard to work.
struct Effort: Equatable {
    var scale: Float = 1           // of the screen's own resolution
    var mirror: Float = 0.5        // of that, for the reflection
    var drops = 14000
    var fps = 60
    var wrecks = 4                 // how many cars besides the player's may be bent at one time, if the memory allows it: Means.wrecks
    var grass: Float = 1           // of the distance to which it is drawn
    var air = 3                    // how fine the grid of wet air is, 0 to 3: Air.swift. 0 is the plain haze
    var bolts = true               // lightning lights the city: Lightning.swift
    var life = 3                   // fur, gulls, cats, 0 to 3
    var splash = 2                 // water under a shoe, 0 to 2
    var windows = 2                // lamps and people in the houses, 0 to 2: Windows.swift
    var prints = 2                 // wet soles indoors, 0 to 2: Prints.swift
    // Not read by anybody yet: each comes to life with its owner's part.
    var people = 24                // how many may walk about; a slow setting, never 0 in play
    var thrift = 0                 // what the sound leaves out, 0 to 2
    var wheel = 2                  // Jules's finished head behind the glass: 2 finely, 1 with fewer hairs and one shadow. Jules.wheelLevel
}

final class Renderer {
    let device: MTLDevice, queue: MTLCommandQueue, output: MTLPixelFormat
    let shelf: Shelf, maker: ProbeMaker
    let library: MTLLibrary
    let hdr = MTLPixelFormat.rg11b10Float, samples = 4
    private(set) var states: [String: MTLRenderPipelineState] = [:]
    private(set) var depthWrite: MTLDepthStencilState!, depthRead: MTLDepthStencilState!, depthNear: MTLDepthStencilState!
    private var frames: [MTLBuffer] = [], wets: [MTLBuffer] = [], turn = 0
    let air: Air?, lightning: Lightning?
    let slots = DispatchSemaphore(value: 3)

    /// Drawn in order; the first is where the player stands.
    var rooms: [Room] = []
    var street: Street?
    /// The open city, when that is where we are.
    var city: City?
    /// Pictures on screens: "tv", "phone", "screen"...
    var pictures: [String: MTLTexture] = [:]
    var glare: [String: Float] = [:]

    private var sized = (w: 0, h: 0, ow: 0, oh: 0, mirror: Float(0))
    private(set) var color: MTLTexture!                          // last frame's picture, before grading: drops on glass look through it
    private var colorMS: MTLTexture!, depthMS: MTLTexture!
    private(set) var mirror: MTLTexture!, mirrorMS: MTLTexture!, mirrorDepth: MTLTexture!
    private var bloom: [MTLTexture] = [], graded: MTLTexture!, upscaled: MTLTexture!
    let shadow: MTLTexture
    private var scaler: MTLFXSpatialScaler?
    fileprivate(set) var drawn = 0, calls = 0

    init(device: MTLDevice, library: MTLLibrary, pack: URL, output: MTLPixelFormat) throws {
        self.device = device
        self.library = library
        self.output = output
        queue = device.makeCommandQueue()!
        shelf = Shelf(device: device, queue: queue, folder: pack)
        maker = try ProbeMaker(device: device, queue: queue, library: library)
        let s = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .depth32Float, width: 1024, height: 1024, mipmapped: false)
        s.usage = [.renderTarget, .shaderRead]
        s.storageMode = .private
        shadow = device.makeTexture(descriptor: s)!
        air = Air(device: device, library: library, queue: queue)
        air?.ready()
        lightning = Lightning(device: device, library: library)
        try build()
        for _ in 0..<3 { frames.append(device.makeBuffer(length: MemoryLayout<Frame>.stride, options: .storageModeShared)!); wets.append(device.makeBuffer(length: MemoryLayout<Frame>.stride, options: .storageModeShared)!) }
    }

    /// Slow; call from a background thread.
    func open(_ name: String) throws -> Room { let t = CACurrentMediaTime(); defer { Meter.event("room \(name)", since: t) }; return try Room(name, shelf: shelf, maker: maker) }
    func openStreet() throws -> Street { try Street(shelf: shelf, library: library, hdr: hdr, samples: samples) }
    /// The open city, from its own pack. It borrows the theatre's street from this one.
    /// Nothing changes until its two parts are set as `city` and `street`, so it can be fetched while something else is on the screen.
    func openCity(_ pack: URL) throws -> (City, Street?) {
        let c = try City(shelf: Shelf(device: device, queue: queue, folder: pack), maker: maker, library: library, hdr: hdr, samples: samples, street: shelf.folder.appendingPathComponent("rooms/street"))
        let cut = pack.appendingPathComponent("street.mesh")
        if FileManager.default.fileExists(atPath: cut.path) { return (c, try Street(shelf: shelf, library: library, hdr: hdr, samples: samples, mesh: cut)) }
        return (c, nil)
    }

    // MARK: pipelines

    private func build() throws {
        func state(_ name: String, _ v: String, _ f: String?, _ format: MTLPixelFormat, samples: Int = 1, depth: Bool = false, blend: String? = nil, cut: Bool? = nil, far: Bool = false, dark: Bool = false) throws {
            let d = MTLRenderPipelineDescriptor()
            d.label = name
            d.vertexFunction = library.makeFunction(name: v)
            if let f {
                if let cut {
                    let k = MTLFunctionConstantValues()
                    var a = cut, b = far, z = dark
                    k.setConstantValue(&z, type: .bool, index: 6)
                    k.setConstantValue(&a, type: .bool, index: 0)
                    k.setConstantValue(&b, type: .bool, index: 1)
                    d.fragmentFunction = try library.makeFunction(name: f, constantValues: k)
                } else { d.fragmentFunction = library.makeFunction(name: f) }
            }
            d.rasterSampleCount = samples
            let c = d.colorAttachments[0]!
            c.pixelFormat = format
            if depth { d.depthAttachmentPixelFormat = .depth32Float }
            if let blend {
                c.isBlendingEnabled = true
                (c.sourceRGBBlendFactor, c.destinationRGBBlendFactor) = (.one, blend == "add" ? .one : blend == "over" ? .oneMinusSourceAlpha : .blendColor)
            }
            states[name] = try device.makeRenderPipelineState(descriptor: d)
        }
        for (tag, n, far) in [("", samples, false), ("-mirror", 2, true)] {
            try state("solid" + tag, "roomVertex", "roomFragment", hdr, samples: n, depth: true, cut: false, far: far)
            try state("cut" + tag, "roomVertex", "roomFragment", hdr, samples: n, depth: true, cut: true, far: far)
            try state("glow" + tag, "roomVertex", "glowFragment", hdr, samples: n, depth: true)
            try state("solid-dark" + tag, "roomVertex", "roomFragment", hdr, samples: n, depth: true, cut: false, far: far, dark: true)          // near a street lamp that is out: Dark.swift
            try state("cut-dark" + tag, "roomVertex", "roomFragment", hdr, samples: n, depth: true, cut: true, far: far, dark: true)
        }
        try state("glass", "roomVertex", "glassFragment", hdr, samples: samples, depth: true, blend: "over")
        try state("thrown", "roomVertex", "glowFragment", hdr, samples: samples, depth: true, blend: "add")
        try state("beam", "beamVertex", "beamFragment", hdr, samples: samples, depth: true, blend: "add")
        try state("mote", "moteVertex", "moteFragment", hdr, samples: samples, depth: true, blend: "add")
        try state("shadow", "shadowVertex", nil, .invalid, depth: true)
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
        d.depthCompareFunction = .less
        d.isDepthWriteEnabled = true
        depthNear = device.makeDepthStencilState(descriptor: d)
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

    // MARK: the lens

    struct Lens { var viewProj: float4x4, right: V3, up: V3, fwd: V3, ahead: V3, scale: SIMD2<Float> }

    static func lens(_ s: Shot, aspect: Float) -> Lens {
        let t = tan(s.fov * .pi / 360), k = aspect < 1 ? SIMD2(1 / t, aspect / t) : SIMD2(1 / (t * aspect), 1 / t)
        let sy = sin(s.yaw), cy = cos(s.yaw), sp = sin(s.pitch), cp = cos(s.pitch)
        let f = V3(sy * cp, cy * cp, sp), r0 = V3(cy, -sy, 0), u0 = simd_cross(r0, f)
        let r = r0 * cos(s.roll) + u0 * sin(s.roll), u = u0 * cos(s.roll) - r0 * sin(s.roll)
        let m = float4x4(rows: [V4(r * k.x, -k.x * simd_dot(r, s.eye)), V4(u * k.y, -k.y * simd_dot(u, s.eye)), V4(0, 0, 0, 0.05), V4(f, -simd_dot(f, s.eye))])
        return Lens(viewProj: m, right: r, up: u, fwd: f, ahead: V3(sy, cy, 0), scale: k)
    }

    static func torchMatrix(_ at: V3, _ dir: V3, far: Bool = false) -> float4x4 {
        let f = simd_normalize(dir), r = simd_normalize(simd_cross(f, abs(f.z) > 0.95 ? V3(0, 1, 0) : V3(0, 0, 1))), u = simd_cross(r, f)
        let k: Float = 1 / tan((far ? 44 : 36) * .pi / 180), n: Float = far ? 0.3 : 0.12, z: Float = far ? 90 : 30, a = z / (z - n)
        return float4x4(rows: [V4(r * k, -k * simd_dot(r, at)), V4(u * k, -k * simd_dot(u, at)), V4(f * a, -a * simd_dot(f, at) - a * n), V4(f, -simd_dot(f, at))])
    }

    /// True when a box cannot be in the picture.
    static func outside(_ lo: V3, _ hi: V3, _ m: float4x4) -> Bool {
        var l = 0, r = 0, b = 0, t = 0, n = 0
        for i in 0..<8 {
            let q = m * V4(i & 1 == 0 ? lo.x : hi.x, i & 2 == 0 ? lo.y : hi.y, i & 4 == 0 ? lo.z : hi.z, 1)
            if q.x < -q.w { l += 1 }
            if q.x > q.w { r += 1 }
            if q.y < -q.w { b += 1 }
            if q.y > q.w { t += 1 }
            if q.w < 0 { n += 1 }
        }
        return l == 8 || r == 8 || b == 8 || t == 8 || n == 8
    }

    // MARK: a picture

    /// Draws into `target`. The caller has already waited on `slots`; it is signalled when the chip is done.
    /// The hands of somebody else, seen from outside, or nil. (Jules's own are a different thing.)
    var guest: HandModel? { didSet { guest?.shadeOf = self } }
    /// The phones of the story, and the cradle in the car.
    var phones: HeldScreen?
    /// While something is held close to the eye, the rest is a little out of focus: its corners in the picture, and how much.
    struct Soft { var a = V4(), b = V4(), much = V4() }
    var soft = Soft()
    /// The rooms have the player, though the street may stand behind the doors.
    var indoors = false
    private(set) lazy var prints = try? Prints(device: device, library: library, hdr: hdr, samples: samples)          // wet soles: Prints.swift
    /// Jules's own hands, or nil.
    var hands: HandModel? { didSet { hands?.shadeOf = self } }
    func draw(_ shot: Shot, effort: Effort, to target: MTLTexture, commands c: MTLCommandBuffer, last: ((MTLCommandBuffer) -> Void)? = nil) {
        var shot = shot
        if let w = city?.rain.weather { shot.rain *= w.now.rain }
        resize(target.width, target.height, effort)
        city?.wrecks = min(effort.wrecks, Means.wrecks)
        grass = effort.grass
        turn = (turn + 1) % 3
        (drawn, calls) = (0, 0)
        tally = []
        Meter.begin(device, c)
        outer = (0, 0)
        let lens = Self.lens(shot, aspect: Float(target.width) / Float(target.height))
        let city = shot.street == nil ? nil : self.city              // indoors, with none of it in the picture
        var f = Frame()
        f.viewProj = lens.viewProj
        let plane = shot.mirror ?? -100
        f.mirrorProj = lens.viewProj * float4x4(rows: [V4(1, 0, 0, 0), V4(0, 1, 0, 0), V4(0, 0, -1, 2 * plane), V4(0, 0, 0, 1)])
        f.eye = V4(shot.eye, shot.time)
        f.right = V4(lens.right, lens.scale.x)
        f.ahead = V4(lens.ahead, lens.scale.y)
        f.fwd = V4(lens.fwd, plane)
        f.up = V4(lens.up, 0)
        f.light = shot.street ?? .zero
        f.size = V4(Float(sized.w), Float(sized.h), 1 / Float(sized.w), 1 / Float(sized.h))
        f.look.x = shot.rain
        f.look.w = shot.mix
        f.mood = V4(shot.dread, shot.black, shot.drained, shot.gain)
        if let t = shot.torch, t.power > 0 {
            f.torchProj = Self.torchMatrix(t.at, t.dir, far: shot.drive != nil)
            f.torchAt = V4(t.at, t.power)
            f.torchDir = V4(simd_normalize(t.dir), cos(33 * .pi / 180))
            if let r = shot.drive { f.drive = V4(1 + shot.beams.y, r.x, r.y, r.z); f.torchDir.w = shot.beams.x }
            f.bounce = shot.bounce
        }
        withUnsafeMutableBytes(of: &f.touches) { raw in
            let t = raw.bindMemory(to: V4.self)
            for (i, v) in shot.touches.suffix(8).enumerated() { t[i] = v }
        }
        city?.rain.weather.step(shot.time, eye: SIMD2(f.eye.x, f.eye.y))
        if let w = city?.rain.weather { lightning?.wanted = effort.bolts; lightning?.forbidden = w.quiet; lightning?.distant = w.distant; lightning?.step(shot.time, eye: f.eye.xyz, weather: w, frame: &f) }
        air?.tell(&f, effort: effort.air, weather: city?.rain.weather, haze: city?.tiles.values.first?.constants.air ?? rooms.first?.uniforms.air ?? V4())
        let uniforms = frames[turn], wet = wets[turn]
        uniforms.contents().copyMemory(from: &f, byteCount: MemoryLayout<Frame>.stride)
        if air?.on == true { var g = f; g.wet.x += 1; wet.contents().copyMemory(from: &g, byteCount: MemoryLayout<Frame>.stride) } else { wet.contents().copyMemory(from: &f, byteCount: MemoryLayout<Frame>.stride) }

        func pass(_ t: MTLTexture, load: MTLLoadAction = .dontCare) -> MTLRenderPassDescriptor {
            let d = MTLRenderPassDescriptor()
            d.colorAttachments[0].texture = t
            d.colorAttachments[0].loadAction = load
            d.colorAttachments[0].storeAction = .store
            return d
        }
        func full(_ name: String, _ d: MTLRenderPassDescriptor, _ body: (MTLRenderCommandEncoder) -> Void) {
            let e = c.makeRenderCommandEncoder(descriptor: Meter.mark(d, name == "down" || name == "up" ? "bloom" : name))!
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
            d.colorAttachments[0].loadAction = .clear
            d.colorAttachments[0].clearColor = MTLClearColor(red: f.wet.x > 0 ? Double(f.haze.x) : 0, green: f.wet.x > 0 ? Double(f.haze.y) : 0, blue: f.wet.x > 0 ? Double(f.haze.z) : 0, alpha: 1)
            d.colorAttachments[0].storeAction = .multisampleResolve
            d.depthAttachment.texture = depth
            d.depthAttachment.loadAction = .clear
            d.depthAttachment.clearDepth = 0
            d.depthAttachment.storeAction = .dontCare
            return d
        }

        prints?.level = effort.prints
        if let city { city.life?.level = effort.life; city.rain.splash.level = effort.splash; city.windows.level = effort.windows }          // each lets go of what is in view slowly, or not at all
        if let city { let p = shot.peek; city.look(p?.0 ?? f.eye.xyz, p?.1 ?? (f.torchAt.w > 0 ? f.torchAt.xyz : f.eye.xyz)); street?.look(f.eye.xyz, f.eye.xyz) }

        let glimpsed = city != nil && shot.peek == nil               // the rooms are only seen through the doors, from the street
        let s = MTLRenderPassDescriptor()
        s.depthAttachment.texture = shadow
        s.depthAttachment.loadAction = .clear
        s.depthAttachment.clearDepth = 1
        s.depthAttachment.storeAction = .store
        let q = c.makeRenderCommandEncoder(descriptor: Meter.mark(s, "torch"))!
        q.label = "Torch"
        if f.torchAt.w > 0 {
            q.setRenderPipelineState(states["shadow"]!)
            q.setDepthStencilState(depthNear)
            q.setDepthBias(1.5, slopeScale: 2, clamp: 0.01)
            q.setVertexBuffer(uniforms, offset: 0, index: 1)
            for r in rooms { geometry(r, q, f.torchProj, skipHeld: true, level: glimpsed ? 1 : 0) { [.solid, .cut].contains($0.look) } }
            city?.shadows(self, q, f)
        }
        q.endEncoding()
        tally("torch")

        let outside = shot.street == nil ? nil : street
        outside?.prepare(c, uniforms)
        var aired = false
        if !Air.alone { city?.rain.also = { [unowned self] in aired = true; return air?.plan(c, self, uniforms, f, shot, city: city) } }
        city?.prepare(self, c, uniforms, f, shot)
        city?.rain.also = nil
        if let h = hands { if indoors, let r = rooms.first { h.inside(r) }; h.prepare(c, viewProj: f.viewProj) }
        if let h = guest, city?.stands == true { h.prepare(c, viewProj: f.viewProj) }
        lightning?.run(c, self, f, city: city)
        if !aired { air?.run(c, self, uniforms, f, shot, city: city) }                 // no rain here to share the go with
        if shot.mirror != nil {
            let m = c.makeRenderCommandEncoder(descriptor: Meter.mark(scenePass(mirrorMS, mirrorDepth, mirror), "mirror"))!
            m.label = "Mirror"
            air?.use(m); lightning?.use(m)
            opaque(m, wet, f, mirrored: true, outside: outside, glimpsed: glimpsed)
            city?.solids(self, m, f, mirrored: true)
            m.endEncoding()
            tally("mirror")
            let blit = c.makeBlitCommandEncoder()!
            blit.generateMipmaps(for: mirror)
            blit.endEncoding()
        }

        if let city { city.cabin?.behind(city, self, c, f, shot, effort); tally("car mirror") }

        let e = c.makeRenderCommandEncoder(descriptor: Meter.mark(scenePass(colorMS, depthMS, color), "picture"))!
        e.label = "Room"
        air?.use(e); lightning?.use(e)
        opaque(e, uniforms, f, mirrored: false, outside: outside, glimpsed: glimpsed)
        tally("street")
        city?.solids(self, e, f, mirrored: false)
        hands?.solids(e, self, frame: uniforms)
        phones?.solids(e, self, f, frame: uniforms)
        var clean: UInt32 = 0; e.setVertexBytes(&clean, length: 4, index: 2)            // hands and phones leave their own there; what follows asks it whether this is the mirror
        if let h = guest, city?.stands == true { h.solids(e, self, frame: uniforms); var no: UInt32 = 0; e.setVertexBytes(&no, length: 4, index: 2) }
        tally("city")
        e.setDepthStencilState(depthRead)
        e.setVertexBuffer(uniforms, offset: 0, index: 1)
        e.setFragmentBuffer(uniforms, offset: 0, index: 1)
        prints?.watch(shot.touches, shot.time); prints?.draw(e, rooms: rooms, mirror: mirror, plane: shot.mirror, now: shot.time) { bind($0, e) }
        outside?.air(e, rain: city == nil ? shot.rain : 0, drops: effort.drops)
        var flag: UInt32 = 0
        e.setVertexBytes(&flag, length: 4, index: 2)
        city?.air(self, e, f, shot, effort)
        e.setRenderPipelineState(states["glass"]!)
        for r in rooms.reversed() {
            bind(r, e)
            geometry(r, e, f.viewProj, paint: true) { $0.look == .glass }
        }
        e.setRenderPipelineState(states["thrown"]!)
        for r in rooms {
            bind(r, e)
            geometry(r, e, f.viewProj, paint: true) { $0.look == .film && $0.dynamic.map { pictures[$0] != nil } == true && r.levels[Int($0.u.emit.w)] > 0.001 }
        }
        var beam = shot.beam ?? Beam()
        if beam.color.w >= 0 {
            e.setRenderPipelineState(states["beam"]!)
            e.setVertexBytes(&beam, length: MemoryLayout<Beam>.stride, index: 2)
            e.setFragmentBytes(&beam, length: MemoryLayout<Beam>.stride, index: 2)
            e.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4, instanceCount: 40)
        }
        if shot.dust, let r = rooms.first {
            var u = r.uniforms
            e.setRenderPipelineState(states["mote"]!)
            e.setVertexBytes(&u, length: MemoryLayout<RoomU>.stride, index: 2)
            e.setVertexBytes(&beam, length: MemoryLayout<Beam>.stride, index: 3)
            e.setVertexTexture(shadow, index: 11)
            e.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4, instanceCount: 900)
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
            e.setFragmentTexture(shot.film, index: 2)
            e.setFragmentTexture(shot.next ?? shot.film, index: 3)
            e.setFragmentBytes(&soft, length: MemoryLayout<Soft>.stride, index: 5)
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

    private func opaque(_ e: MTLRenderCommandEncoder, _ uniforms: MTLBuffer, _ f: Frame, mirrored: Bool, outside: Street?, glimpsed: Bool) {
        var flag = UInt32(mirrored ? 1 : 0)
        e.setVertexBuffer(uniforms, offset: 0, index: 1)
        e.setFragmentBuffer(uniforms, offset: 0, index: 1)
        e.setVertexBytes(&flag, length: 4, index: 2)
        var none = V4(); e.setVertexBytes(&none, length: 16, index: 7); e.setVertexTexture(shelf.dark, index: 5)       // no ground for the wind to know: the city lends its own
        let tag = mirrored ? "-mirror" : "", m = mirrored ? f.mirrorProj : f.viewProj
        e.setDepthStencilState(depthWrite)
        // From the street the hall is only a glimpse through the doors. Inside it is always whole, or it would change as somebody walks.
        let level = !glimpsed ? 0 : City.level(simd_distance(f.eye.xyz, V3(0, 1, 1.6)), mirrored ? 0.36 : 0.8)
        for r in rooms {
            bind(r, e)
            for (look, name) in [(Room.Look.solid, "solid"), (.cut, "cut"), (.glow, "glow")] {
                e.setRenderPipelineState(states[name + tag]!)
                geometry(r, e, m, paint: true, level: level) { $0.look == look }
            }
        }
        outside?.solids(e, m, mirrored: mirrored, mirror: mirror, shadow: shadow, write: depthWrite, read: depthRead)
    }

    func bind(_ r: Room, _ e: MTLRenderCommandEncoder) {
        var u = r.uniforms
        e.setFragmentBytes(&u, length: MemoryLayout<RoomU>.stride, index: 2)
        for i in 0..<3 {
            e.setFragmentTexture(i < r.light.count ? r.light[i] : shelf.dark, index: i)
            e.setFragmentTexture(i < r.way.count ? r.way[i] : shelf.even, index: 3 + i)
        }
        e.setFragmentTexture(r.vary, index: 6)
        e.setFragmentTexture(r.probes, index: 9)            // a thing has none: the city lends it the nearest
        e.setFragmentTexture(mirror, index: 10)
        e.setFragmentTexture(shadow, index: 11)
    }

    func count(_ n: Int) { drawn += n; calls += 1 }
    /// What each part of the picture took, for the measurements.
    private(set) var tally: [(String, Int, Int)] = []
    private var outer = (0, 0)
    private func tally(_ name: String) {
        if name == "mirror" || name == "street", let street, city != nil { drawn += street.drawn - outer.0; calls += street.calls - outer.1; outer = (street.drawn, street.calls) }
        let was = tally.reduce((0, 0)) { ($0.0 + $1.1, $0.1 + $1.2) }; tally.append((name, drawn - was.0, calls - was.1)) }
    private var grass: Float = 1
    /// eye: skip fine work that is too far from it to be seen. thin: how much sooner than usual.
    func geometry(_ r: Room, _ e: MTLRenderCommandEncoder, _ m: float4x4, paint: Bool = false, skipHeld: Bool = false, eye: V3? = nil, thin: Float = 1, level: Int = 0, base: float4x4? = nil, pose: [float4x4]? = nil, dressed: ((Room.Paint) -> Void)? = nil, _ want: (Room.Paint) -> Bool) {
        e.setVertexBuffer(r.moved ?? r.mesh, offset: 0, index: 0)
        if let g = r.gone { e.setVertexBuffer(g, offset: 0, index: 8) }
        let lite = level > 0 && r.lite.count >= level ? r.lite[level - 1] : nil, list = lite?.list ?? r.mesh, from = lite == nil ? r.vertices * 28 : 0
        var last = (-1, -1), run = (first: 0, count: 0)
        // Neighbours in the file that wear the same thing go in one draw.
        func flush() {
            guard run.count > 0 else { return }
            e.drawIndexedPrimitives(type: .triangle, indexCount: run.count, indexType: .uint32, indexBuffer: list, indexBufferOffset: from + run.first * 4)
            drawn += run.count / 3
            calls += 1
            run.count = 0
        }
        defer { flush() }
        for p in lite?.pieces ?? r.pieces where want(r.paints[p.paint]) && !r.hidden.contains(p.node) && r.only?.contains(p.node) != false {
            if let s = r.shown, s[p.id >> 5] & (1 << UInt32(p.id & 31)) == 0 { continue }
            if p.reach > 0, let eye {
                let far = simd_max(simd_max(p.lo - eye, eye - p.hi), V3(repeating: 0)), k = p.reach * thin * (r.paints[p.paint].thins ? grass : 1)
                if simd_length_squared(far) > k * k { continue }
            }
            var n = r.nodes[p.node]
            if let base { n = NodeU(m: base * (pose?[p.node] ?? n.m)) }
            if skipHeld && n.held.x > 0.5 { continue }
            if Self.outside(p.lo, p.hi, p.node == 0 && base == nil ? m : m * n.m) { continue }
            if last.0 == p.node, !paint || last.1 == p.paint, run.count > 0, run.first + run.count == p.first { run.count += p.count; continue }
            flush()
            if last.0 != p.node {
                var u = n
                e.setVertexBytes(&u, length: MemoryLayout<NodeU>.stride, index: 3)
                if paint { e.setFragmentBytes(&u, length: MemoryLayout<NodeU>.stride, index: 3) }
                last.0 = p.node
            }
            if paint, last.1 != p.paint {
                let q = r.paints[p.paint]
                var u = q.u
                if let d = q.dynamic {
                    let shown = pictures[d]
                    u.more.w = shown == nil ? 0 : 1
                    u.more.x = glare[d] ?? 1
                    e.setFragmentTexture(shown ?? shelf.dark, index: 7)
                } else { e.setFragmentTexture(q.color, index: 7) }
                e.setFragmentBytes(&u, length: MemoryLayout<MatU>.stride, index: 4)
                if last.1 < 0 || r.paints[last.1].sways != q.sways { var k = q.sways; e.setVertexBytes(&k, length: 4, index: 5) }
                e.setFragmentTexture(q.shape, index: 8)
                dressed?(q)
                last.1 = p.paint
            }
            run = (p.first, p.count)
        }
    }
}
