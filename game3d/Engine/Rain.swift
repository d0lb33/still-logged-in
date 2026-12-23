import Foundation
import Metal
import simd

/// Mirrors the structs in Rain.metal.
private struct RainU {
    var eye = V4(), step = V4(), ahead = V4(), go = V4(), lid = V4(), height = V4(), pond = V4(), was = V4(), near = V4(), far = V4(), map = V4(), gust = V4()
    var count = SIMD4<UInt32>(), more = SIMD4<UInt32>()
    var burst0 = V4(), burst1 = V4()
    var wave = (V4(), V4(), V4(), V4(), V4(), V4()), wall = (V4(), V4(), V4(), V4(), V4(), V4()), brew = V4()
}
private struct Poke { var a: V4, b: V4 }
private struct Thrower { var at: V4, go: V4 }
private struct Cloud { var at: V4, go: V4, how: V4 }

/// The weather over the city: what the rain lands on, what it does there, and where the water goes.
///
/// Once a picture it looks straight down on the streets round the player (the lid), so it knows the highest thing at every place: road, kerb, car, awning, shoulder.
/// Drops live on the chip in one buffer. Each falls, meets the lid, breaks, and if there is water under it leaves a ring.
final class Rain {
    /// Fewer drops that jump, no gusts: for people whom moving pictures make ill.
    var calm = false { didSet { weather.calm = calm } }
    /// The state of the sky and the wind.
    let weather = Weather()
    /// Metres a second at a place, gusts included; and how much of a gust it is there, 0 to 1.
    func wind(at p: SIMD2<Float>) -> SIMD2<Float> { weather.wind(at: p) }
    func gust(at p: SIMD2<Float>) -> Float { weather.gust(at: p) }
    private let device: MTLDevice
    private var draws: [String: MTLRenderPipelineState] = [:], sums: [String: MTLComputePipelineState] = [:]
    private let write: MTLDepthStencilState
    private let hill: MTLTexture, edge: MTLTexture, roof: MTLTexture, under: MTLTexture, water: MTLTexture, noise: MTLTexture
    private let still: MTLTexture, lid: MTLTexture
    let near: MTLTexture, far: MTLTexture
    private let pond: MTLTexture
    private let drops: MTLBuffer, sparks: MTLBuffer, rings: MTLBuffer, tally: MTLBuffer, rims: MTLBuffer, rimTally: MTLBuffer, beads: MTLBuffer, blank: MTLBuffer
    private var sheets: [MTLBuffer]
    private var memory: [MTLBuffer] = [], turn = 0, used = 0
    private var u = RainU(), falls = 0
    private var clouds: (MTLBuffer, Int, Int)?

    private static let most = 16384, edges = 1536, thrown = 8192, lidCells = 1024, pondCells = 512, ringCells = 1024
    private static let lidSize: Float = 38, pondSize: Float = 24, nearSize: Float = 5.4, farSize: Float = 18

    private var last: Float = -1, picture: UInt32 = 0, lidAt = V3(repeating: 1e6), seen: Set<String> = [], lidAge: Float = 0
    /// How many posts, kiosks and lamps lie on the ground. When one falls the picture from above is taken anew at once, or its old edge would go on dripping in the air.
    var fallen = 0 { didSet { if fallen != oldValue { lidAge = 7 } } }
    private var carried = SIMD2<Float>(), pondAt = SIMD2<Float>(repeating: 1e6)
    private struct Track { var thing: String, at: V3, wheels: [V3] }
    private var tracks: [Track] = [], steps: [(at: V3, count: Int)] = [], heard: Float = -1, debt: Float = 0, slot = 0
    let splash: Splash
    private var throwers: [Thrower] = [], pokes: [Poke] = []
    private struct Mist { var at = V3(), go = V3(), born: Float = -100, strength: Float = 0 }
    private var mist = [Mist](repeating: Mist(), count: 480), nextMist = 0

    init(device: MTLDevice, queue: MTLCommandQueue, library: MTLLibrary, hdr: MTLPixelFormat, samples: Int, hill: MTLTexture, edge: MTLTexture, roof: MTLTexture, ground: Data, water: MTLTexture, map: V4) throws {
        (self.device, self.hill, self.edge, self.roof, self.water) = (device, hill, edge, roof, water)
        u.map = map
        func texture(_ f: MTLPixelFormat, _ w: Int, _ h: Int, _ use: MTLTextureUsage, mips: Bool = false, own: Bool = true) -> MTLTexture {
            let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: f, width: w, height: h, mipmapped: mips)
            d.usage = use
            if own { d.storageMode = .private }
            return device.makeTexture(descriptor: d)!
        }
        // what lies underfoot, a byte every quarter metre
        let (w, h) = ground.withUnsafeBytes { (Int($0.loadUnaligned(as: UInt32.self)), Int($0.loadUnaligned(fromByteOffset: 4, as: UInt32.self))) }
        guard ground.count == 8 + w * h * 3 else { throw PackFault.damaged("ground.bin") }
        var kinds = [UInt8](repeating: 0, count: w * h)
        ground.withUnsafeBytes { b in for i in 0..<w * h { kinds[i] = b[10 + i * 3] } }
        under = texture(.r8Uint, w, h, .shaderRead, own: false)
        under.replace(region: MTLRegionMake2D(0, 0, w, h), mipmapLevel: 0, withBytes: kinds, bytesPerRow: w)
        noise = texture(.rgba16Float, 256, 256, [.shaderRead, .shaderWrite], mips: true)
        still = texture(.depth32Float, Self.lidCells, Self.lidCells, [.renderTarget, .shaderRead])
        lid = texture(.depth32Float, Self.lidCells, Self.lidCells, [.renderTarget, .shaderRead])
        near = texture(.rg16Float, Self.ringCells, Self.ringCells, [.renderTarget, .shaderRead], mips: true)
        far = texture(.rg16Float, Self.ringCells, Self.ringCells, [.renderTarget, .shaderRead], mips: true)
        pond = texture(.rgba16Float, Self.pondCells, Self.pondCells, [.shaderRead, .shaderWrite])
        func buffer(_ n: Int, _ o: MTLResourceOptions = .storageModePrivate) -> MTLBuffer { device.makeBuffer(length: n, options: o)! }
        drops = buffer((Self.most + Self.edges) * 32)
        sparks = buffer(65536 * 4)
        rings = buffer(24576 * 4)
        tally = buffer(32)
        rims = buffer(Self.edges * 32)
        rimTally = buffer(16)
        beads = buffer(Self.thrown * 32)
        sheets = [buffer(Self.pondCells * Self.pondCells * 8), buffer(Self.pondCells * Self.pondCells * 8)]
        blank = buffer(32, .storageModeShared)
        blank.contents().copyMemory(from: [UInt32(4), 0, 0, 0, 4, 0, 0, 0], byteCount: 32)
        for _ in 0..<3 { memory.append(buffer(1 << 17, .storageModeShared)) }

        let deep = MTLDepthStencilDescriptor()
        deep.depthCompareFunction = .greater
        deep.isDepthWriteEnabled = true
        write = device.makeDepthStencilState(descriptor: deep)!
        for n in ["rainNoise", "rainLand", "rainPond", "rainRims", "rainThrow"] { sums[n] = try device.makeComputePipelineState(function: library.makeFunction(name: n)!) }
        func state(_ n: String, _ v: String, _ f: String?, _ format: MTLPixelFormat, _ samples: Int, depth: Bool) throws {
            let d = MTLRenderPipelineDescriptor()
            d.label = n
            d.vertexFunction = library.makeFunction(name: v)
            d.fragmentFunction = f.flatMap { library.makeFunction(name: $0) }
            d.rasterSampleCount = samples
            if depth { d.depthAttachmentPixelFormat = .depth32Float }
            if f != nil {
                let c = d.colorAttachments[0]!
                c.pixelFormat = format
                c.isBlendingEnabled = true
                (c.sourceRGBBlendFactor, c.destinationRGBBlendFactor) = (.one, format == .rg16Float ? .one : .oneMinusSourceAlpha)         // a bead hides a little of what is behind it
            }
            draws[n] = try device.makeRenderPipelineState(descriptor: d)
        }
        splash = try Splash(device: device, library: library, hdr: hdr, samples: samples)
        try state("lid", "lidVertex", nil, .invalid, 1, depth: true)
        try state("folk", "folkLidVertex", nil, .invalid, 1, depth: true)
        try state("ring", "ringVertex", "ringFragment", .rg16Float, 1, depth: false)
        try state("spark", "sparkVertex", "sparkFragment", hdr, samples, depth: true)
        try state("drip", "dripVertex", "sparkFragment", hdr, samples, depth: true)
        try state("thrown", "thrownVertex", "sparkFragment", hdr, samples, depth: true)
        try state("fall", "fallVertex", "sparkFragment", hdr, samples, depth: true)
        try state("cloud", "cloudVertex", "cloudFragment", hdr, samples, depth: true)
        try state("surf", "surfVertex", "surfFragment", hdr, samples, depth: true)
        try state("droplet", "dropletVertex", "sparkFragment", hdr, samples, depth: true)
        try state("runoff", "runoffVertex", "sparkFragment", hdr, samples, depth: true)

        let c = queue.makeCommandBuffer()!, b = c.makeBlitCommandEncoder()!
        for x in [drops, rims, beads] + sheets { b.fill(buffer: x, range: 0..<x.length, value: 0) }
        b.copy(from: blank, sourceOffset: 0, to: rimTally, destinationOffset: 0, size: 16)
        b.endEncoding()
        let e = c.makeComputeCommandEncoder()!
        e.setComputePipelineState(sums["rainNoise"]!)
        e.setTexture(noise, index: 0)
        e.dispatchThreads(MTLSize(width: 256, height: 256, depth: 1), threadsPerThreadgroup: MTLSize(width: 8, height: 8, depth: 1))
        e.endEncoding()
        let m = c.makeBlitCommandEncoder()!
        m.generateMipmaps(for: noise)
        m.endEncoding()
        c.commit()
    }

    /// Water off a wheel, as mist: where, how fast, how much.
    func spray(_ p: V3, _ v: V3, _ strength: Float, now: Float) {
        mist[nextMist] = Mist(at: p, go: v, born: now, strength: strength)
        nextMist = (nextMist + 1) % mist.count
    }
    /// A wave breaks against the quay here: the top of the wall, the way out to the water, how hard 0…1. City/Surge.swift
    /// A wave breaks against a wall: the middle of it on the edge, the way out to the water, 0 to 1, half its length.
    func surge(_ p: V3, _ out: SIMD2<Float>, _ hard: Float, _ wide: Float, now: Float) { waves.removeAll { now - $0.born > 3.6 || now < $0.born }; if waves.count == 6 { waves.removeFirst() }; waves.append((p, out, hard, wide, now)) }
    private var waves: [(at: V3, out: SIMD2<Float>, hard: Float, wide: Float, born: Float)] = []
    private var each: Int { calm ? 300 : 3600 }                                   // drops in one wave
    /// Somebody breathes out: from the mouth, the way they face. For a face seen close; people in the street do it by themselves.
    func breathe(_ mouth: V3, _ way: V3, now: Float) { breaths.append((mouth, way, now)); if breaths.count > 8 { breaths.removeFirst() } }
    /// Tail pipes: the mouth, the way it points, how hard the engine works 0…1. Set every frame.
    var pipes: [(at: V3, way: V3, load: Float)] = []
    /// A broken radiator: where it blows out, how hard 0…1.
    var steam: [(at: V3, hard: Float)] = []
    /// Broken hydrants: a column of white water that breaks up at the top and comes down round it.
    var jets: [(at: V3, hard: Float, age: Float)] = []
    private var breaths: [(at: V3, way: V3, born: Float)] = []

    private func put<T>(_ a: [T]) -> (MTLBuffer, Int)? {
        let n = MemoryLayout<T>.stride * a.count, b = memory[turn]
        guard n > 0, used + n <= b.length else { return nil }
        let at = used
        a.withUnsafeBytes { (b.contents() + at).copyMemory(from: $0.baseAddress!, byteCount: n) }
        used = (used + n + 255) & ~255
        return (b, at)
    }

    // MARK: each picture

    /// Everything but the drawing. `above` draws the solid things into the lid: what never moves (true), what does (false).
    /// Somebody else's sums, done in the same go: a second go would make the chip run empty before and after it. Asked before the go begins; what it returns is called within.
    var also: (() -> ((MTLComputeCommandEncoder) -> Void)?)?
    func prepare(_ c: MTLCommandBuffer, _ frame: MTLBuffer, _ f: Frame, _ shot: Shot, city: City, blocks: Set<String>, moving go: V3, inCar: Bool, amount: Float, drops wanted: Int,
                 above: (MTLRenderCommandEncoder, inout float4x4, MTLRenderPipelineState, MTLRenderPipelineState, Bool) -> Void) {
        turn = (turn + 1) % 3; used = 0
        picture &+= 1
        let now = shot.time, gap = last < 0 ? 1 : now - last, dt = gap > 0 && gap < 0.1 ? gap : 1 / 60, eye = shot.eye
        let fresh = last < 0 || gap > 0.5 || gap < 0
        last = now
        let ahead = V3(sin(shot.yaw), cos(shot.yaw), 0)

        // the wind, as it is round the lens: Weather.swift
        let wind = weather.wind(at: SIMD2(eye.x, eye.y))
        carried += wind * dt

        track(city, eye, now, dt, fresh)

        u.eye = V4(eye, now)
        u.step = V4(gap == 0 ? 0 : gap > 0 && gap < 0.1 ? dt : 1, calm ? 1 : 0, inCar ? 1 : 0, amount)
        u.ahead = V4(ahead.x, ahead.y, sin(shot.pitch), wanted >= 10000 ? 1 : wanted >= 8000 ? 0.75 : 0.5)
        u.go = V4(go, Float(Self.lidCells))
        u.gust = V4(carried.x, carried.y, wind.x, wind.y)
        u.count = SIMD4(UInt32(min(Self.most, wanted)), picture, 0, UInt32(Self.edges))
        falls = wanted

        // the lid: what stands still is drawn again only when the player has gone a little way
        let want = eye + ahead * 9
        lidAge += dt
        let renew = simd_length(SIMD2(want.x - lidAt.x, want.y - lidAt.y)) > 4 || abs(eye.z - lidAt.z) > 1.5 || blocks != seen || lidAge > 6
        if renew { lidAt = V3(want.x, want.y, eye.z); seen = blocks; lidAge = 0 }
        let cell = Self.lidSize / Float(Self.lidCells), low = SIMD2(((lidAt.x - Self.lidSize / 2) / cell).rounded() * cell, ((lidAt.y - Self.lidSize / 2) / cell).rounded() * cell)
        let floor = lidAt.z - 12, tall: Float = 24
        u.lid = V4(low.x, low.y, 1 / Self.lidSize, cell)
        u.height = V4(floor, tall, 0, 0)
        var m = float4x4(rows: [V4(2 / Self.lidSize, 0, 0, -1 - low.x * 2 / Self.lidSize), V4(0, -2 / Self.lidSize, 0, 1 + low.y * 2 / Self.lidSize), V4(0, 0, 1 / tall, -floor / tall), V4(0, 0, 0, 1)])
        func look(_ t: MTLTexture, _ load: MTLLoadAction, _ fixed: Bool) {
            let d = MTLRenderPassDescriptor()
            d.depthAttachment.texture = t
            d.depthAttachment.loadAction = load
            d.depthAttachment.clearDepth = 0
            d.depthAttachment.storeAction = .store
            let e = c.makeRenderCommandEncoder(descriptor: Meter.mark(d, fixed ? "rain lid" : "rain lid moving"))!
            e.label = fixed ? "Lid" : "Lid, moving"
            e.setDepthStencilState(write)
            e.setDepthClipMode(.clamp)
            e.setRenderPipelineState(draws["lid"]!)
            e.setVertexBytes(&m, length: 64, index: 1)
            above(e, &m, draws["lid"]!, draws["folk"]!, fixed)
            e.endEncoding()
        }
        if renew { look(still, .clear, true) }
        let b = c.makeBlitCommandEncoder()!
        b.copy(from: still, to: lid)
        b.copy(from: blank, sourceOffset: 0, to: tally, destinationOffset: 0, size: 32)
        if renew { b.copy(from: blank, sourceOffset: 0, to: rimTally, destinationOffset: 0, size: 16) }
        b.endEncoding()
        look(lid, .load, false)

        // where the live water and the two pictures of rings lie
        let pc = Self.pondSize / Float(Self.pondCells), mid = SIMD2((eye.x / pc).rounded(), (eye.y / pc).rounded())
        u.pond = V4(mid.x, mid.y, pc, 1 / Self.pondSize)
        let open = jets.sorted { simd_distance_squared($0.at, eye) < simd_distance_squared($1.at, eye) }.map { V4($0.at.x, $0.at.y, $0.age, $0.hard) }
        u.burst0 = open.first ?? V4(); u.burst1 = open.count > 1 ? open[1] : V4()
        waves.removeAll { shot.time - $0.born > 3.6 || shot.time < $0.born - 1 }
        withUnsafeMutableBytes(of: &u.wave) { let s = $0.bindMemory(to: V4.self); for i in 0..<6 { s[i] = i < waves.count ? V4(waves[i].at.x, waves[i].at.y, waves[i].born, waves[i].hard) : .zero } }
        withUnsafeMutableBytes(of: &u.wall) { let s = $0.bindMemory(to: V4.self); for i in 0..<6 { s[i] = i < waves.count ? V4(waves[i].out.x, waves[i].out.y, waves[i].wide, waves[i].at.z) : V4(0, 1, 1, 0) } }
        u.brew = V4(Weather.brews ? 1 : 0, Float(waves.count), 0, 0)
        u.was = V4(pondAt.x, pondAt.y, abs(pondAt.x) > 1e5 || fresh ? -1 : 0, Float(Self.pondCells / 2))
        if abs(pondAt.x) > 1e5 { u.was.x = 0; u.was.y = 0 }
        pondAt = mid
        func window(_ size: Float, _ out: Float) -> V4 {
            let k = size / Float(Self.ringCells)
            return V4(((eye.x + ahead.x * out - size / 2) / k).rounded() * k, ((eye.y + ahead.y * out - size / 2) / k).rounded() * k, 1 / size, size)
        }
        let drop = max(0.6, eye.z - city.ground), aim = shot.pitch < -0.15 ? min(3.0, drop / tan(-shot.pitch)) : 3.0
        u.near = window(Self.nearSize, aim)
        u.far = window(Self.farSize, min(8.4, aim * 2.8))

        let hits = put(pokes), who = put(throwers)
        u.count.z = hits == nil ? 0 : UInt32(pokes.count)
        u.more = SIMD4(UInt32(slot), UInt32(throwers.count), UInt32(Self.thrown), UInt32(throwers.count))
        if who != nil { slot = (slot + throwers.count) % Self.thrown }
        gather(city, eye, ahead, now, wind)

        let guests = also?() ?? nil
        let e = c.makeComputeCommandEncoder(descriptor: Meter.compute("rain"))!
        e.label = "Rain"
        for (i, t) in [hill, edge, roof, renew ? still : lid, under, water, pond].enumerated() { e.setTexture(t, index: i) }
        let unit = MTLSize(width: 8, height: 8, depth: 1)
        if renew {
            e.setComputePipelineState(sums["rainRims"]!)
            e.setBytes(&u, length: MemoryLayout<RainU>.stride, index: 0)
            e.setBuffer(rims, offset: 0, index: 1)
            e.setBuffer(rimTally, offset: 0, index: 2)
            let n = Int(Self.lidSize / 0.085)
            e.dispatchThreads(MTLSize(width: n, height: n, depth: 1), threadsPerThreadgroup: unit)
            e.setTexture(lid, index: 3)
        }
        e.setComputePipelineState(sums["rainPond"]!)
        e.setBytes(&u, length: MemoryLayout<RainU>.stride, index: 0)
        e.setBuffer(sheets[0], offset: 0, index: 1)
        e.setBuffer(sheets[1], offset: 0, index: 2)
        e.setBuffer(hits?.0 ?? blank, offset: hits?.1 ?? 0, index: 3)
        e.dispatchThreads(MTLSize(width: Self.pondCells, height: Self.pondCells, depth: 1), threadsPerThreadgroup: unit)
        sheets.swapAt(0, 1)
        if let who {
            e.setComputePipelineState(sums["rainThrow"]!)
            e.setBuffer(beads, offset: 0, index: 1)
            e.setBuffer(who.0, offset: who.1, index: 2)
            e.dispatchThreads(MTLSize(width: throwers.count, height: 1, depth: 1), threadsPerThreadgroup: MTLSize(width: 32, height: 1, depth: 1))
        }
        splash.measure(e, &u)
        e.setComputePipelineState(sums["rainLand"]!)
        e.setBuffer(drops, offset: 0, index: 0)
        e.setBuffer(frame, offset: 0, index: 1)
        e.setBytes(&u, length: MemoryLayout<RainU>.stride, index: 2)
        for (i, x) in [tally, sparks, rings, rims, rimTally].enumerated() { e.setBuffer(x, offset: 0, index: 3 + i) }
        e.dispatchThreads(MTLSize(width: Int(u.count.x) + Self.edges, height: 1, depth: 1), threadsPerThreadgroup: MTLSize(width: 64, height: 1, depth: 1))
        guests?(e)
        e.endEncoding()

        for (t, w) in [(near, u.near), (far, u.far)] {
            let d = MTLRenderPassDescriptor()
            d.colorAttachments[0].texture = t
            d.colorAttachments[0].loadAction = .clear
            d.colorAttachments[0].clearColor = MTLClearColor(red: 0, green: 0, blue: 0, alpha: 0)
            d.colorAttachments[0].storeAction = .store
            let e = c.makeRenderCommandEncoder(descriptor: Meter.mark(d, "rain rings"))!
            e.label = "Rings"
            var w = w
            e.setRenderPipelineState(draws["ring"]!)
            e.setVertexBuffer(drops, offset: 0, index: 2)
            e.setVertexBuffer(rings, offset: 0, index: 3)
            e.setVertexBytes(&w, length: 16, index: 4)
            e.setVertexBytes(&u, length: MemoryLayout<RainU>.stride, index: 10)
            e.drawPrimitives(type: .triangleStrip, indirectBuffer: tally, indirectBufferOffset: 16)
            e.endEncoding()
        }
        let s = c.makeBlitCommandEncoder()!
        s.generateMipmaps(for: near)
        s.generateMipmaps(for: far)
        s.endEncoding()
    }

    /// What the road needs to show it.
    func bind(_ e: MTLRenderCommandEncoder) {
        e.setFragmentBytes(&u, length: MemoryLayout<RainU>.stride, index: 10)
        e.setFragmentTexture(far, index: 13)                 // the sea near the quay is rained on too
        for (i, t) in [pond, near, far, edge, noise, roof].enumerated() { e.setFragmentTexture(t, index: 20 + i) }
    }
    func draw(_ e: MTLRenderCommandEncoder, air: MTLTexture, mirror: MTLTexture) {
        e.setVertexTexture(mirror, index: 10)
        e.setVertexBytes(&u, length: MemoryLayout<RainU>.stride, index: 10)
        e.setFragmentBytes(&u, length: MemoryLayout<RainU>.stride, index: 10)
        e.setVertexTexture(hill, index: 0)
        e.setVertexTexture(edge, index: 1)
        e.setVertexTexture(roof, index: 2)
        e.setVertexTexture(lid, index: 3)
        e.setVertexTexture(air, index: 14)
        e.setVertexTexture(noise, index: 24)
        e.setFragmentTexture(noise, index: 24)
        if let (b, at, n) = clouds {
            e.setRenderPipelineState(draws["cloud"]!)
            e.setVertexBuffer(b, offset: at, index: 4)
            e.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4, instanceCount: n)
        }
        if !waves.isEmpty {
            e.setRenderPipelineState(draws["surf"]!)
            e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 128 * 20 * 6, instanceCount: waves.count)
            var n = UInt32(each)
            e.setRenderPipelineState(draws["droplet"]!)
            e.setVertexBytes(&n, length: 4, index: 2)
            e.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4, instanceCount: each * waves.count)
            e.setRenderPipelineState(draws["runoff"]!)
            e.setVertexBuffer(rims, offset: 0, index: 2)
            e.drawPrimitives(type: .triangleStrip, indirectBuffer: rimTally, indirectBufferOffset: 0)
        }
        e.setRenderPipelineState(draws["fall"]!)
        e.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4, instanceCount: falls)
        e.setRenderPipelineState(draws["drip"]!)
        e.setVertexBuffer(rims, offset: 0, index: 2)
        e.drawPrimitives(type: .triangleStrip, indirectBuffer: rimTally, indirectBufferOffset: 0)
        e.setRenderPipelineState(draws["thrown"]!)
        e.setVertexBuffer(beads, offset: 0, index: 2)
        e.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4, instanceCount: Self.thrown)
        e.setRenderPipelineState(draws["spark"]!)
        e.setVertexBuffer(drops, offset: 0, index: 2)
        e.setVertexBuffer(sparks, offset: 0, index: 3)
        e.drawPrimitives(type: .triangleStrip, indirectBuffer: tally, indirectBufferOffset: 0)
        splash.draw(e, mirror: mirror, now: u.eye.w)
        var no: UInt32 = 0
        e.setVertexBytes(&no, length: 4, index: 2)            // rooms read there whether they are drawn for the mirror
    }

    // MARK: who disturbs the water

    /// Finds every wheel and shoe near the player from what the city is about to draw, so nobody has to report them.
    private func track(_ city: City, _ eye: V3, _ now: Float, _ dt: Float, _ fresh: Bool) {
        throwers.removeAll(keepingCapacity: true); pokes.removeAll(keepingCapacity: true)
        var next: [Track] = []
        for b in city.bodies {
            let at = b.m.columns.3.xyz
            guard simd_distance(at, eye) < 34, let nodes = city.things[b.thing]?.file.meta.nodes else { continue }
            let wheels = nodes.filter { $0.key.hasPrefix("wheel.") }.sorted { $0.key < $1.key }
            guard !wheels.isEmpty else { continue }
            let centres = wheels.map { n, i -> V4 in let q = b.m * (b.pose[n] ?? matrix_identity_float4x4) * V4(i.pivot, 1); return V4(q.x, q.y, q.z - i.pivot.z, i.pivot.z) }
            next.append(Track(thing: b.thing, at: at, wheels: centres.map(\.xyz)))
            guard !fresh, let old = tracks.filter({ $0.thing == b.thing && $0.wheels.count == centres.count }).min(by: { simd_distance_squared($0.at, at) < simd_distance_squared($1.at, at) }), simd_distance(old.at, at) < max(0.6, 45 * dt) else { continue }
            for (w, o) in zip(centres, old.wheels) {
                let go = (w.xyz - o) / dt, fast = simd_length(SIMD2(go.x, go.y))
                guard fast > 0.15 else { continue }
                if simd_distance(w.xyz, eye) < 14, pokes.count < 40 { pokes.append(Poke(a: V4(o.x, o.y, 0.13, min(1, fast * 0.12)), b: V4(w.x, w.y, min(0.5, fast * 0.03), 2))) }
                guard fast > 1.5, simd_distance(w.xyz, eye) < 28 else { continue }
                debt += min(fast, 22) * (calm ? 6 : 44) * dt
                while debt > 1 { debt -= 1; if throwers.count < 384 { throwers.append(Thrower(at: w, go: V4(go.x, go.y, 0, 2))) } }
            }
        }
        tracks = next

        func foot(_ p: V3, _ go: SIMD2<Float>, _ hard: Float) {
            guard simd_distance(p, eye) < 14 else { return }
            if pokes.count < 48 { pokes.append(Poke(a: V4(p.x, p.y, 0.12, hard), b: V4(p.x, p.y, 0.25 * hard, 1))) }
            splash.land(p, go == .zero ? SIMD2(u.ahead.x, u.ahead.y) : go, go, hard, now: now)
            for _ in 0..<(calm ? 0 : 26) where throwers.count < 384 { throwers.append(Thrower(at: V4(p, 0), go: V4(go.x, go.y, 0, 1))) }
        }
        var walked: [(at: V3, count: Int)] = []
        for w in city.folk where simd_distance(w.at, eye) < 16 {
            let n = Int((w.walked / 0.68).rounded(.down))
            walked.append((w.at, n))
            let d = SIMD2(sin(w.yaw), -cos(w.yaw)), side = SIMD2(d.y, -d.x) * (n % 2 == 0 ? 0.11 : -0.11)
            if let o = steps.min(by: { simd_distance_squared($0.at, w.at) < simd_distance_squared($1.at, w.at) }), simd_distance(o.at, w.at) < 0.5, o.count != n, w.still < 0.5 {
                foot(V3(w.at.x + d.x * 0.22 + side.x, w.at.y + d.y * 0.22 + side.y, w.at.z), d * 1.4, 0.8)
            }
        }
        steps = walked
        heard = max(heard, now - 0.3)
        for t in city.touched where t.z > heard && t.w > 0.75 && !city.folk.contains(where: { simd_distance(SIMD2($0.at.x, $0.at.y), SIMD2(t.x, t.y)) < 0.9 }) { foot(V3(t.x, t.y, city.ground), .zero, 1) }        // the player's own shoes
        heard = city.touched.map(\.z).max().map { max($0, heard) } ?? heard
    }

    /// Mist, steam, breath and the haze that a downpour beats out of the ground.
    private func gather(_ city: City, _ eye: V3, _ ahead: V3, _ now: Float, _ wind: SIMD2<Float>) {
        var a: [Cloud] = []
        func hash(_ i: Int) -> Float { var n = UInt32(truncatingIfNeeded: i); n = (n << 13) ^ n; n = n &* (n &* n &* 15731 &+ 789221) &+ 1376312589; return Float(n & 0x7fffffff) / Float(0x7fffffff) }
        for (i, m) in mist.enumerated() {
            let t = now - m.born, life: Float = 1.25
            guard m.strength > 0, t >= 0, t < life else { continue }
            let k = t / life, slow = (1 - exp(-2.2 * t)) / 2.2
            let p = m.at + m.go * slow + V3(wind.x * t * 0.5, wind.y * t * 0.5, -0.35 * t * t)
            a.append(Cloud(at: V4(p, k), go: V4(0, 0, 0, m.strength * 0.36 * pow(1 - k, 1.6) * simd_smoothstep(0.01, 0.14, t)), how: V4(0.09 + 1.10 * k.squareRoot(), m.at.z - 0.05, hash(i * 7), 0)))
        }
        func near(_ list: [Int16], _ far: Float) -> [(SIMD2<Float>, Int)] {
            stride(from: 0, to: list.count, by: 2).compactMap { i in let p = SIMD2(Float(list[i]), Float(list[i + 1])) / 50; return simd_distance(p, SIMD2(eye.x, eye.y)) < far ? (p, i / 2) : nil }
        }
        // warm air out of the sewers
        for (p, i) in near(Self.covers, 42) + near(Self.drains, 26).filter({ $0.1 % 2 == 0 }).map({ ($0.0, $0.1 + 500) }) {
            let z = city.height(p), some = 0.55 + 0.45 * hash(i * 31), n = i < 500 ? 12 : 6, life: Float = 3.4
            for j in 0..<n {
                let x = now / life + (Float(j) + hash(i * 97 + j)) / Float(n), k = x - x.rounded(.down), s = hash(i * 131 + j * 17 + Int(x) * 7), t = k * life
                let q = V3(p.x + (s - 0.5) * 0.3 + wind.x * t * t * 0.10, p.y + (hash(i + j * 53 + Int(x)) - 0.5) * 0.3 + wind.y * t * t * 0.10, z + 0.02 + 0.62 * t - 0.05 * t * t)
                a.append(Cloud(at: V4(q, k), go: V4(0, 0, 0, 0.34 * some * (i < 500 ? 1 : 0.55) * simd_smoothstep(0, 0.10, k) * pow(1 - k, 1.5)), how: V4(0.16 + 0.85 * k, z, s, 1)))
            }
        }
        // where it comes down hardest the ground smokes
        let step: Float = 3.1, falls = min(1.6, weather.now.rain)                       // none when it is dry, more in a downpour
        if falls > 0.05 { for i in -7...7 { for j in -7...7 {
            let x = (eye.x + ahead.x * 9) / step, y = (eye.y + ahead.y * 9) / step, cx = Int(x.rounded(.down)) + i, cy = Int(y.rounded(.down)) + j, h = hash(cx &* 7349 &+ cy &* 9151), h2 = hash(cx &* 919 &+ cy &* 3571)
            let p = SIMD2((Float(cx) + h) * step, (Float(cy) + h2) * step), d = p - SIMD2(eye.x, eye.y), far = simd_length(d)
            guard far < 24, far > 1.6, simd_dot(d, SIMD2(ahead.x, ahead.y)) > -1, !city.sheltered(V3(p.x, p.y, city.height(p) + 0.3)) else { continue }
            let surge = 0.5 + 0.5 * sin(now * 0.55 + p.x * 0.21 + p.y * 0.13 + 2 * h)
            a.append(Cloud(at: V4(p.x, p.y, 0.10, 0), go: V4(0, 0, 0, (calm ? 0.05 : 0.10) * falls * (0.35 + 0.65 * surge) * simd_smoothstep(24, 15, far)), how: V4(0.52 + 0.2 * h2, 0, h * 5 + h2, 2)))
        } } }
        // breath
        let cold = Weather.brews ? simd_clamp(1 + 0.09 * (7 - weather.now.warm), 0.4, 1.5) : 1
        func puffs(_ at: V3, _ way: V3, _ t: Float, _ seed: Int) {
            guard t > 0, t < 1.7 else { return }
            for j in 0..<4 {
                let s = t - Float(j) * 0.13
                guard s > 0, s < 1.2 else { continue }
                let k = s / 1.2, out = (1 - exp(-3 * s)) * 0.20
                a.append(Cloud(at: V4(at + way * (0.05 + out) + V3(wind.x * s * 0.22, wind.y * s * 0.22, 0.05 * s), k), go: V4(0, 0, 0, 0.16 * (1 - k) * simd_smoothstep(0, 0.12, s)), how: V4(0.035 + 0.17 * k, at.z - 9, hash(seed + j * 13), 3)))
            }
        }
        // close to somebody it stays thin and a little below the mouth: the face comes first
        for (n, w) in city.folk.enumerated() where simd_distance(w.at, eye) < 9 {
            // one breath in two or three shows; each is as long and as strong as it likes. It is let go bit by bit, hangs where it was let go, and thins out unevenly
            let who = w.figure * 71 + n * 13, every = 2.9 + 0.9 * hash(who), x = w.time / every + 0.18 * sin(w.time * 0.31 + Float(n)), k = Int(x.rounded(.down)), big = hash(who + k * 7)
            guard big > 0.42 else { continue }
            let m = city.jules?.mouth(w) ?? (1.50, 0.13, 1.1), way = V3(sin(w.yaw), -cos(w.yaw), 0), side = V3(way.y, -way.x, 0), t = (x - Float(k)) * every, open = simd_smoothstep(0.6, 2.4, simd_distance(w.at + V3(0, 0, m.up), eye)), long = 0.55 + 0.6 * hash(who + k * 11), life: Float = 0.75 + 0.35 * big
            for j in 0..<6 {
                let r = hash(who + k * 5 + j * 17), r2 = hash(who + k * 3 + j * 29), born = (Float(j) + 0.7 * r) / 6 * long, s = t - born
                guard s > 0, s < life else { continue }
                let q = s / life, out = (1 - exp(-3.4 * s)) * (0.13 + 0.11 * r), fall = 0.45 + 0.55 * sin(.pi * min(1, (born + 0.12) / long))
                let ahead = m.ahead + 0.015 + out - m.speed * s, p = w.at + V3(0, 0, m.up - 0.045 * (1 - open)) + way * ahead + side * ((r2 - 0.5) * 0.16 * q) + V3(wind.x * s * 0.16, wind.y * s * 0.16, (0.09 * r - 0.03) * s)
                a.append(Cloud(at: V4(p, q), go: V4(0, 0, 0, 0.34 * (0.3 + 0.7 * open) * cold * big * fall * simd_smoothstep(m.ahead * 0.35, m.ahead + 0.03, ahead) * (0.55 + 0.45 * r2) * simd_smoothstep(0, 0.10, q) * pow(1 - q, 1.6)), how: V4(0.018 + (0.055 + 0.05 * r) * sqrt(q), p.z - 9, r + r2 * 3, 3)))
            }
        }
        for (i, e) in pipes.enumerated() where simd_distance(e.at, eye) < 24 {
            for j in 0..<12 {                                            // cold, wet air: it shows for a second and a half, and lies low
                let life: Float = 1.5, x = now / life + (Float(j) + 0.6 * hash(i * 61 + j)) / 12, k = x - x.rounded(.down), t = k * life, s = hash(i * 17 + j * 29 + Int(x) * 13)
                let out = (1 - exp(-2.6 * t)) * (0.30 + 0.45 * e.load), p = e.at + e.way * out + V3(wind.x * t * t * 0.16 + (s - 0.5) * 0.10 * t, wind.y * t * t * 0.16, 0.05 * t + 0.10 * t * t)
                a.append(Cloud(at: V4(p, k), go: V4(0, 0, 0, cold * (0.20 + 0.16 * e.load) * (0.65 + 0.35 * s) * simd_smoothstep(0, 0.08, k) * pow(1 - k, 1.4)), how: V4(0.035 + 0.34 * k, p.z - 9, s, 1)))
            }
        }
        for (i, e) in steam.enumerated() where simd_distance(e.at, eye) < 40 {
            for j in 0..<44 {                                            // hot: it climbs fast, then the wind has it
                let life: Float = 2.6, x = now / life + (Float(j) + 0.7 * hash(i * 53 + j)) / 44, k = x - x.rounded(.down), t = k * life, s = hash(i * 23 + j * 31 + Int(x) * 17), z = hash(i * 7 + j * 41 + Int(x) * 5)
                let p = e.at + V3((s - 0.5) * (0.55 + 0.30 * t) + wind.x * t * t * 0.13, (z - 0.5) * (0.30 + 0.30 * t) + wind.y * t * t * 0.13, 0.85 * (1 - exp(-1.3 * t)) + 0.16 * t)
                a.append(Cloud(at: V4(p, k), go: V4(0, 0, 0, 0.42 * e.hard * (0.5 + 0.5 * z) * simd_smoothstep(0, 0.10, k) * pow(1 - k, 1.5)), how: V4(0.07 + 0.50 * k, p.z - 9, s, 1)))
            }
        }
        for (i, e) in jets.enumerated() where simd_distance(e.at, eye) < 70 {
            for j in 0..<190 {
                let life: Float = 2.0, x = now / life + (Float(j) + 0.8 * hash(i * 59 + j)) / 190, k = x - x.rounded(.down), t = k * life, n = i * 29 + j * 37 + Int(x) * 19, s = hash(n), z = hash(n + 7), a2 = 6.283 * hash(n + 13)
                // It comes in gulps: some throw high and thick, some hardly come up. And the higher it is, the more the wind has of it.
                let born = now - t, gulp = 0.5 + 0.28 * sin(born * 7.3 + Float(i) * 2) + 0.22 * sin(born * 17.9 + 1.3 * sin(born * 3.1)), gust = 0.30 + 0.14 * sin(born * 1.1) + 0.12 * s
                let up = (6.6 + 1.7 * gulp + 1.3 * z * z) * e.hard.squareRoot(), wide = 0.12 + 1.05 * s * s, go = V3(cos(a2) * wide * t + wind.x * t * t * gust, sin(a2) * wide * t + wind.y * t * t * gust, up * t - 4.9 * t * t)
                guard go.z > -0.1 else { continue }
                let fall = simd_smoothstep(0.55, 1.10, t), v = V3(cos(a2) * wide + wind.x * t * 2 * gust, sin(a2) * wide + wind.y * t * 2 * gust, up - 9.8 * t)       // whole on its way up, rags on its way down
                a.append(Cloud(at: V4(e.at + go, fall), go: V4(v, e.hard * (0.50 - 0.16 * fall) * (0.15 + 0.85 * gulp) * (0.4 + 0.6 * z)), how: V4(0.055 + 0.07 * min(t, 1) + 0.12 * fall, e.at.z - (t < 0.2 ? 1 : 0.02), s, 4)))
                if j % 5 == 0 { a.append(Cloud(at: V4(e.at + go, k), go: V4(0, 0, 0, e.hard * 0.10 * simd_smoothstep(0.3, 0.8, t)), how: V4(0.25 + 0.3 * fall, e.at.z - 0.02, s, 0))) }
            }
            for j in 0..<22 {                                            // and what it beats out of the road
                let life: Float = 0.7, x = now / life + (Float(j) + hash(i * 43 + j)) / 22, k = x - x.rounded(.down), n = i * 11 + j * 47 + Int(x) * 23, s = hash(n), a2 = 6.283 * hash(n + 5), r = 0.3 + 1.5 * s.squareRoot()
                a.append(Cloud(at: V4(e.at + V3(cos(a2) * r, sin(a2) * r, 0.05 + 0.5 * k), k), go: V4(0, 0, 0, 0.16 * e.hard * (1 - k) * simd_smoothstep(0, 0.15, k)), how: V4(0.16 + 0.4 * k, e.at.z - 0.02, s, 0)))
            }
        }
        // what the wind takes off a broken wave: thin, and gone in two seconds
        for (i, e) in waves.enumerated() where e.hard > 0.25 && simd_distance(e.at, eye) < 60 {
            let age = now - e.born, side = SIMD2(e.out.y, -e.out.x), seed = Int(e.born * 60) &+ i * 97
            for j in 0..<(calm ? 6 : 34) {
                let s = hash(seed &+ j * 37), z = hash(seed &+ j * 37 + 7), t = age - 0.35 - 0.5 * hash(seed &+ j * 37 + 13), life: Float = 2.2
                guard t > 0, t < life else { continue }
                let k = t / life, up = e.hard * (0.2 + 2.6 * z * z) + 0.3 * t - 0.55 * t * t, along = (s - 0.5) * 1.6 * e.wide
                a.append(Cloud(at: V4(e.at.x + side.x * along + wind.x * t * 0.55, e.at.y + side.y * along + wind.y * t * 0.55, max(e.at.z + up, e.at.z - 0.6), k), go: V4(0, 0, 0, 0.040 * e.hard * simd_smoothstep(0, 0.35, t) * pow(1 - k, 1.4)), how: V4(0.7 + 1.9 * k, e.at.z - 0.9, s, 0)))
            }
        }
        for (i, b) in breaths.enumerated() { puffs(b.at, b.way, now - b.born, i * 19 + Int(b.born * 10)) }
        if a.count > 1000 { a.removeLast(a.count - 1000) }
        clouds = put(a).map { ($0.0, $0.1, a.count) }
    }

    /// Where the city has its drains and the covers over its warm places, x y in fiftieths of a metre. From blender/street.py's ironwork(), by the same dice.
    private static let drains: [Int16] = [
        -17196, -1163, -16146, -1163, -13796, -1163, -12821, -1163, -11871, -1163, -9725, -1163, -8125, -1163, -7100, -1163, -4975, -1163, -3250, -1163, -2700, -1163, -1525, -1163, -425, -1163,
        1075, -1163, 3600, -1163, 4825, -1163, 6000, -1158, 7748, -1093, 8957, -915, 10076, -566, 11147, 18, 12020, 760, 12620, 1492, 13529, 3612, 13671, 4600, 13647, 5925, 12759, 8470, 11994, 9454,
        11150, 10232, 10190, 10904, 9292, 11396, 7915, 12324, 8541, 13098, 9012, 14219, -14763, 6813, -14763, 5688, -14763, 4563, -14763, 3388, -14763, 2413, -14763, 1338, -14763, 263, -15575, -257,
        -16750, -257, -8645, 13934, -8869, 12859, -9088, 11120, -9088, 10145, -9088, 8995, -9513, 7813, -11488, 7813, -12538, 7813, -13588, 7813, 8928, 15683, 8318, 16638, 7501, 17202, 6468, 17561,
        5353, 17680, 4206, 17630, 3236, 17540, 2220, 17402, 1071, 17353, -69, 17513, -1088, 17857, -2120, 18469, -2944, 19029, -3903, 19370, -5140, 19359, -6016, 19012, -6922, 18239, -7598, 17198,
        -7959, 16030, -8322, 14938, 12550, 6776, 12753, 5771, 12773, 4745, 12009, 3363, 11034, 3363, 9834, 3363, 8684, 3363, 7288, 3798, 7288, 5023, 7288, 6073, 7681, 7187, 8831, 7187, 10006, 7187,
        11206, 7187, 7288, 229, 7288, 1454, 7687, 2837, 8862, 2837, 9862, 2837, 11037, 2837, 12140, 2444, 11559, 1598, 10650, 777, 9636, 235, 8701, -44, 8010, 10958, 8975, 10542, 10014, 9940, 10905,
        9253, 11660, 8451, 11218, 7813, 10168, 7813, 9068, 7813, 7893, 7813, 7288, 8340, 7288, 9340, 7288, 10440, 6170, 12063, 5195, 12063, 4195, 12063, 3045, 12063, 1845, 12063, 670, 12063, -455,
        12063, -1655, 12063, -2830, 12063, -3805, 12063, -4955, 12063, -6280, 12063, -7280, 12063, -8476, 12435, -8283, 13519, -7973, 14575, -7586, 15710, -7238, 16885, -6629, 17888, -5867, 18573,
        -4714, 18966, -3649, 18840, -2577, 18252, -1579, 17594, -492, 17157, 533, 16946, 1554, 16897, 2770, 17026, 3938, 17156, 4937, 17220, 6036, 17180, 7212, 16840, 8125, 16188, 8568, 15297, 8522,
        14131, 8015, 13127, 4117, 7187, 5217, 7187, 6712, 6800, 6712, 5800, 6712, 4600, 6318, 3363, 5343, 3363, 4243, 3363, 3268, 3363, 2638, 3940, 2638, 4940, 3072, 6692, 4918, -257, 3768, -257,
        2638, 120, 2638, 1095, 2638, 2195, 3103, 2837, 4303, 2837, 5403, 2837, 6712, 2465, 6712, 1340, 6712, 365, 5964, -252, 6180, 7813, 5180, 7813, 4516, 8308, 5266, 9147, 5916, 9874, 6711, 10091,
        6712, 8990, -4780, 11537, -3705, 11537, -2730, 11537, -1655, 11537, -605, 11537, 420, 11537, 1645, 11537, 2770, 11537, 3770, 11537, 4945, 11537, 6098, 11093, 5265, 10161, 4549, 9360, 3765,
        8484, 2616, 7813, 1616, 7813, 416, 7813, -734, 7813, -1934, 7813, -2884, 7813, -4009, 7813, -5362, 8217, -5362, 9267, -5362, 10467, -4791, 7187, -3841, 7187, -2816, 7187, -2134, 3363, -3209,
        3363, -4459, 3363, -5362, 3817, -5362, 5042, -5362, 6017, 1674, 6144, 941, 5324, 141, 4430, -1356, 3363, -1369, 7187, -344, 7187, 881, 7187, 1655, -257, 688, 125, 688, 1250, 688, 2375, 1308,
        2837, 2162, 2410, 2162, 1235, 2162, 160, 2162, 4572, 1739, 3363, 464, 3772, 1096, 4483, -11, -257, -1186, -257, -2136, -257, -2581, 370, -1765, 1283, -1098, 2028, 477, 2418, 477, 1193, 477,
        218, -5362, 350, -5362, 1400, -4967, 2837, -3742, 2837, -2592, 2837, -1674, 2400, -2423, 1561, -3140, 760, -4734, -257, -6395, -257, -7420, -257, -8512, 183, -8512, 1308, -8512, 2333, -7885,
        2837, -6785, 2837, -5838, 2427, -5838, 1352, -5838, 127, -6420, 7813, -7620, 7813, -8512, 8228, -8512, 9403, -8512, 10628, -8090, 11537, -6915, 11537, -5838, 11157, -5838, 9982, -5838, 8832,
        -5838, 6580, -5838, 5430, -5838, 4280, -6278, 3363, -7353, 3363, -8512, 3735, -8512, 4835, -8512, 5885, -8082, 7187, -6882, 7187, -9670, -257, -9625, 7187, -9088, 6367, -9088, 5317, -9088,
        4117, -9088, 2417, -9088, 1192, -9088, 192, -14237, 150, -14237, 1300, -14237, 2325, -14237, 3350, -14237, 4575, -14237, 5650, -13792, 7187, -12592, 7187, -11592, 7187, -11463, -257, -12463,
        -257, -13463, -257]
    private static let covers: [Int16] = [
        -16000, -873, -12870, -957, -9767, -876, 5922, -938, 7678, -859, 11193, 410, 12499, 1778, 8385, 13097, -8908, 9354, -8923, 11158, -8763, 12807, 8472, 16249, 5868, 17537, 1010, 17236, -4782,
        19300, -6525, 18443, 12922, 4005, 8610, 3196, 11901, 3248, 7103, 4886, 10251, 216, 11379, 1005, 12424, 2384, 12092, 8213, 9514, 10555, 9914, 7630, 7112, 9931, -2226, 11933, -233, 11939,
        1299, 11947, 8750, 14586, 5202, 17348, 3814, 17275, 2224, 17048, 917, 17009, -1767, 17847, -6470, 18214, -7689, 15711, 2282, 4848, 2996, -499, 3237, 2957, 2508, 1256, 4120, 7647, 3965, 7988,
        5961, 10250, 6845, 9987, -3555, 7628, 1332, 7615, -5469, 8367, -393, 11659, 1375, 11668, 4633, 11667, -2791, 7387, -5492, 6531, 648, 7346, 266, 4332, 1477, -467, 2280, 1824, -1472, -528,
        -3985, 2958, -2760, 2968, -1788, 1967, -8012, -485, -6672, -543, -6767, 3001, -5701, 1430, -7788, 7645, -5733, 9331, -6410, 11659, -8643, 4401, -8934, 4908, -8923, 6454, -11062, -533,
        -12306, 7371, -10800, 7355, -14388, 2988, -14404, 5805]
}
