import Foundation
import Metal
import simd

/// Mirrors the structs in Air.metal.
private struct AirLamp { var at = V4(), way = V4(), more = SIMD4<UInt32>() }
private struct AirBox { var x = V4(), y = V4(), z = V4(), half = V4() }
private struct AirBeam { var at = V4(), way = V4() }
private struct AirU {
    var was = matrix_identity_float4x4
    var grid = V4(), jitter = V4(), thick = V4(), how = V4(), ambient = V4(), room = V4(), roomLo = V4(), roomHi = V4(), map = V4(), air = V4()
    var cabin0 = V4(), cabin1 = V4(), cabin2 = V4(), cabinHalf = V4(), drift = V4(), sign = V4()
    var count = SIMD4<UInt32>()
}

/// Wet air with light in it: street lamps, headlamps, the marquee and the torch make cones and halos, with the shadows of what stands in them.
/// A coarse grid in front of the lens, filled once a picture before anything is drawn; fog() in the shaders reads it (Air.h).
final class Air {
    /// A street lamp the city can lend it. id stays the same for one lamp.
    struct Lamp { var id: Int, at: V3, way: V3, tall: Bool, on: Float }
    static let near: Float = 0.4, far: Float = 140
    /// What this phone carries, settled once: cells across, up, deep; lamps that throw shadows, and how fine those are. Effort.air only says how much of it is filled:
    /// 3 all, 2 three quarters each way, 1 half, and 0 is the plain haze, with the memory given back.
    static let large = Means.size == .large, small = Means.size == .small
    static let whole = large ? (128, 72, 64) : small ? (64, 36, 32) : (96, 54, 48), looks = large ? 12 : small ? 6 : 8, side = large ? 256 : small ? 64 : 128
    /// Keeps the memory at level 0: only for measuring on and off in one run.
    static var hold = false
    /// Leaves the store as it is: only for measuring what filling costs, and what reading.
    static var rests = false
    /// In a go of its own instead of the rain's: only for measuring.
    static var alone = false
    /// Each picture fills every second layer only.
    static var halves = false
    /// About what it takes, bytes. A small phone does not ask for its coarse one: the 350 MB that Means keeps back would always say no at the theatre door.
    private static var fits: Bool { small || Means.affords(needs) }
    static let needs = whole.0 * whole.1 * whole.2 * 24 + looks * 6 * side * side * 2
    private static func used(_ n: Int) -> (Int, Int, Int) { let q = whole, n = small ? n + 1 : n; return n >= 3 ? q : n == 2 ? (q.0 * 3 / 4, q.1 * 3 / 4, q.2 * 3 / 4) : (q.0 / 2, q.1 / 2, q.2 / 2) }

    private let device: MTLDevice, fill: MTLComputePipelineState, sum: MTLComputePipelineState, block: MTLRenderPipelineState, front: MTLRenderPipelineState
    private let noise: MTLTexture
    private var cells: [MTLTexture] = [], grid: MTLTexture?, cube: MTLTexture?, level = 0, making = false
    /// How much of the wet air shows against the plain haze: a warm phone lets it go, and gets it back, over a second or two and not at once.
    private var share: Float = 1
    private let noHill: MTLTexture, noAir: MTLTexture
    private var was: float4x4?, eye = V3(), time: Float = -1, picture: UInt32 = 0
    private struct Slot { var id: Int, at: V3, ready = false, shown: Float = 0, stale = false }
    private var slots: [Slot?] = Array(repeating: nil, count: looks)
    private var fallen: [V3] = [], blocks: Set<String> = []
    /// How strongly beams show. For trying things out.
    var strength: Float = 1.5

    init?(device: MTLDevice, library: MTLLibrary, queue: MTLCommandQueue) {
        self.device = device
        guard let a = library.makeFunction(name: "airFill"), let b = library.makeFunction(name: "airSum"), let v = library.makeFunction(name: "darkVertex"), let w = library.makeFunction(name: "streetDepthVertex"),
              let p = try? device.makeComputePipelineState(function: a), let q = try? device.makeComputePipelineState(function: b) else { return nil }
        (fill, sum) = (p, q)
        let d = MTLRenderPipelineDescriptor()
        d.vertexFunction = v; d.depthAttachmentPixelFormat = .depth16Unorm
        guard let s = try? device.makeRenderPipelineState(descriptor: d) else { return nil }
        d.vertexFunction = w
        guard let s2 = try? device.makeRenderPipelineState(descriptor: d) else { return nil }
        (block, front) = (s, s2)
        // clouds in the air: soft lumps that repeat after 32 cells
        let n = 32, t = MTLTextureDescriptor()
        (t.textureType, t.pixelFormat, t.width, t.height, t.depth, t.usage) = (.type3D, .r8Unorm, n, n, n, .shaderRead)
        noise = device.makeTexture(descriptor: t)!
        var g = UInt64(88172645463325252)
        func dice() -> Float { g ^= g << 13; g ^= g >> 7; g ^= g << 17; return Float(g >> 40) / Float(1 << 24) }
        var all = [Float](repeating: 0, count: n * n * n)
        for (size, much) in [(4, Float(0.5)), (8, 0.3), (16, 0.2)] {
            let c = (0..<size * size * size).map { _ in dice() }, k = Float(size) / Float(n)
            for z in 0..<n { for y in 0..<n { for x in 0..<n {
                let p = V3(Float(x), Float(y), Float(z)) * k, i = p.rounded(.down); var t = p - i
                t = t * t * (3 - 2 * t)
                func at(_ a: Int, _ b: Int, _ d: Int) -> Float { c[((Int(i.z) + d) % size * size + (Int(i.y) + b) % size) * size + (Int(i.x) + a) % size] }
                func row(_ b: Int, _ d: Int) -> Float { at(0, b, d) + (at(1, b, d) - at(0, b, d)) * t.x }
                let lo = row(0, 0) + (row(1, 0) - row(0, 0)) * t.y, hi = row(0, 1) + (row(1, 1) - row(0, 1)) * t.y
                all[(z * n + y) * n + x] += (lo + (hi - lo) * t.z) * much
            } } }
        }
        noise.replace(region: MTLRegionMake3D(0, 0, 0, n, n, n), mipmapLevel: 0, slice: 0, withBytes: all.map { UInt8(max(0, min(255, $0 * 255))) }, bytesPerRow: n, bytesPerImage: n * n)
        noHill = device.makeTexture(descriptor: .texture2DDescriptor(pixelFormat: .r16Float, width: 1, height: 1, mipmapped: false))!
        noHill.replace(region: MTLRegionMake2D(0, 0, 1, 1), mipmapLevel: 0, withBytes: [UInt16(0)], bytesPerRow: 2)
        let m = MTLTextureDescriptor()
        (m.textureType, m.pixelFormat, m.width, m.height, m.arrayLength) = (.type2DArray, .rgba16Float, 1, 1, 12)
        noAir = device.makeTexture(descriptor: m)!
        for s in 0..<12 { noAir.replace(region: MTLRegionMake2D(0, 0, 1, 1), mipmapLevel: 0, slice: s, withBytes: [UInt64(0)], bytesPerRow: 8, bytesPerImage: 0) }
    }

    /// At the start, before anybody plays.
    func ready() { if grid == nil, Self.fits { take(Self.make(device)) } }
    /// What it holds on the chip, bytes.
    var bytes: Int { (cells + [grid, cube].compactMap { $0 }).reduce(0) { $0 + $1.allocatedSize } }
    var on: Bool { level > 0 && grid != nil }

    private static func make(_ device: MTLDevice) -> [MTLTexture] {
        let d = MTLTextureDescriptor(), q = MTLTextureDescriptor()
        (d.textureType, d.pixelFormat, d.width, d.height, d.depth, d.usage, d.storageMode) = (.type3D, .rgba16Float, whole.0, whole.1, whole.2, [.shaderRead, .shaderWrite], .private)
        (q.textureType, q.pixelFormat, q.width, q.height, q.arrayLength, q.usage, q.storageMode) = (.typeCubeArray, .depth16Unorm, side, side, looks, [.renderTarget, .shaderRead], .private)
        return [d, d, d, q].compactMap { device.makeTexture(descriptor: $0) }
    }
    private func take(_ t: [MTLTexture]) { if t.count == 4 { cells = [t[0], t[1]]; grid = t[2]; cube = t[3] } }
    private func size(_ n: Int) {
        guard n != level || (n > 0) == (grid == nil) else { return }
        if n != level { was = nil }
        level = n
        if n == 0, Self.hold { return }
        if n == 0 { cells = []; grid = nil; cube = nil; slots = Array(repeating: nil, count: Self.looks); return }
        // Back from nothing while somebody plays: made beside the game, and the plain haze stays until it is there.
        guard grid == nil, !making, Self.fits else { return }
        making = true
        DispatchQueue.global(qos: .utility).async { [weak self, device] in
            let t = Self.make(device)
            DispatchQueue.main.async { guard let self else { return }; self.making = false; if self.level > 0 { self.take(t); self.was = nil } }
        }
    }

    /// Before the picture's numbers are copied: tells the shaders where to look.
    func tell(_ f: inout Frame, effort: Int, weather: Weather?, haze: V4) {
        let want = max(0, min(3, effort))
        if Self.hold { share = 1; size(want) } else {
            share = want > 0 ? (grid == nil ? 0 : min(1, share + 1 / 90)) : max(0, share - 1 / 90)
            size(want == 0 && share > 0 && level > 0 ? 1 : want)
        }
        let w = weather?.now ?? Weather.State()
        f.haze = V4(haze.x, haze.y, haze.z, haze.w * thicker(w))
        f.sky = V4(w.wet, w.rain, w.moon, w.cloud)
        if let weather {
            f.more = V4(w.pond, w.drop, w.veer, Weather.brews ? weather.sea : 0)
            if let q = weather.front { f.front = V4(q.way.x / q.speed, q.way.y / q.speed, q.age, Weather.brews ? 2 : 1); f.rains = V4(q.air.rain, w.rain, w.wet, w.wet) }
        }
        if let weather { f.gust = V4(weather.travelled.x, weather.travelled.y, w.wind, weather.gusty) }
        guard let grid, level > 0 else { return }
        let n = Self.used(level), q = Self.whole
        f.wet = V4(1 + 0.4 * (1 - share), Self.near, 1 / log(Self.far / Self.near), 1 / Float(n.2))
        f.cells = V4(Float(n.0) / Float(q.0), Float(n.1) / Float(q.1), Float(n.2) / Float(q.2), 1 / Float(n.0))
        f.air = grid.gpuResourceID
    }
    private func thicker(_ w: Weather.State) -> Float { 1 + 9 * w.fog * w.fog + 1.5 * w.fog }
    /// Every encoder whose shaders call fog() has to say that it reads the grid: it is reached through a buffer, and nobody else tells the chip.
    func use(_ e: MTLRenderCommandEncoder) { if let grid { e.useResource(grid, usage: .read, stages: [.vertex, .fragment]) } }

    /// Something that stood in the light has fallen, or stands again: the lamps round it look again.
    func changed(at p: V3) { for i in slots.indices { if let s = slots[i], simd_distance(s.at, p) < 27 { slots[i]!.stale = true } } }

    /// Fills the grid. After the torch has looked, before anything that shows fog is drawn.
    func run(_ c: MTLCommandBuffer, _ r: Renderer, _ frame: MTLBuffer, _ f: Frame, _ shot: Shot, city: City?) {
        guard let go = plan(c, r, frame, f, shot, city: city) else { return }
        let e = c.makeComputeCommandEncoder(descriptor: Meter.compute("wet air"))!
        e.label = "Air"; go(e); e.endEncoding()
    }
    /// The same in two steps: the lamps look round now, and what comes back does the sums in anybody's encoder.
    func plan(_ c: MTLCommandBuffer, _ r: Renderer, _ frame: MTLBuffer, _ f: Frame, _ shot: Shot, city: City?) -> ((MTLComputeCommandEncoder) -> Void)? {
        guard !Self.rests, level > 0, let grid, let cube, cells.count == 2 else { return nil }
        picture &+= 1
        let gap = shot.time - time, eye = shot.eye, (w, h, deep) = Self.used(level)
        let fresh = was == nil || gap < 0 || gap > 0.5 || simd_distance(eye, self.eye) > 4
        time = shot.time; self.eye = eye
        var u = AirU()
        u.was = was ?? f.viewProj; was = f.viewProj
        u.grid = V4(Float(w), Float(h), Float(deep), fresh ? 0 : Self.halves ? 0.78 : 0.88)                    // twice as much of the new, where it comes half as often
        func halton(_ i: UInt32, _ b: UInt32) -> Float { var f: Float = 1, r: Float = 0, i = i; while i > 0 { f /= Float(b); r += f * Float(i % b); i /= b }; return r }
        let k = picture % 16 + 1
        u.jitter = V4(halton(k, 2), halton(k, 3), (Float(picture % 64) * 0.6180340).truncatingRemainder(dividingBy: 1), shot.time)

        let weather = city?.rain.weather, now = weather?.now ?? Weather.State(), more = thicker(now)
        let out = city?.tiles.values.first?.constants.air ?? V4(0.010, 0.017, 0.024, 0.0045)
        u.thick = V4(out.w * more, 38, 0, 1.1)
        u.how = V4(0.55 * strength / (1 + 1.6 * now.fog), 0.02 + 0.08 * now.fog, 0.35, 0.55)
        u.ambient = V4(out.x, out.y, out.z, 0)
        if let room = r.rooms.first {
            let a = room.uniforms.air, l = room.uniforms.level, k = l.x * 0.25 + l.y + l.z * 0.3
            u.room = V4(a.x * k, a.y * k, a.z * k, a.w)
            u.roomLo = V4(Street.footprint.lo, 1); u.roomHi = V4(Street.footprint.hi, 0)
        }
        u.roomHi.w = city == nil ? 0 : 1
        let drift = weather?.carried ?? .zero
        u.drift = V4(drift.x, drift.y, sin(shot.time * 0.05) * 2, 0)
        u.sign = V4(f.light.z, f.light.y, city?.ground ?? 0, Self.halves ? 1 : 0)

        var lamps: [AirLamp] = [], boxes: [AirBox] = [], beams: [AirBeam] = [], spots: [V3] = []
        if let city {
            (u.map, u.air) = city.airMaps
            func box(_ m: float4x4, _ mid: V3, _ half: V3) {
                guard boxes.count < 16 else { return }
                let i = m.inverse.transpose
                boxes.append(AirBox(x: i.columns.0 - V4(0, 0, 0, mid.x), y: i.columns.1 - V4(0, 0, 0, mid.y), z: i.columns.2 - V4(0, 0, 0, mid.z), half: V4(half, 0)))
                spots.append((m * V4(mid, 1)).xyz)
            }
            let cars = city.bodies.filter { $0.wiper != nil || $0.paint != nil }.map { ($0, simd_distance($0.m.columns.3.xyz, eye)) }.filter { $0.1 < 60 }.sorted { $0.1 < $1.1 }.map(\.0)
            for b in cars.prefix(6) {
                let big = b.thing == "bus" || b.thing == "lorry" || b.thing == "van"
                box(b.m, V3(0, 0, big ? 1.4 : 0.60), b.thing == "bus" ? V3(1.2, 5.3, 1.2) : big ? V3(0.95, b.thing == "lorry" ? 3.3 : 2.4, 1.1) : V3(0.84, 2.12, 0.34))
                if !big { box(b.m, V3(0, 0.35, 1.16), V3(0.64, 1.05, 0.23)) }
            }
            for p in city.folk.filter({ simd_distance($0.at, eye) < 30 }).sorted(by: { simd_distance_squared($0.at, eye) < simd_distance_squared($1.at, eye) }).prefix(6) {
                box(float4x4(V4(cos(p.yaw), sin(p.yaw), 0, 0), V4(-sin(p.yaw), cos(p.yaw), 0, 0), V4(0, 0, 1, 0), V4(p.at, 1)), V3(0, 0, 0.88), V3(0.21, 0.13, 0.86))
            }
            for b in cars where b.lamps > 0 && b.wiper == nil && beams.count < 6 {
                let m = b.m, y: Float = b.thing == "bus" ? -5.3 : b.thing == "lorry" ? -3.4 : -2.15
                beams.append(AirBeam(at: m * V4(0, y, 0.66, 1), way: V4(simd_normalize((m * V4(0, -1, -0.03, 0)).xyz), 0)))
                beams[beams.count - 1].at.w = 300 * b.lamps
            }
            if city.inCar, let me = city.bodies.first(where: { $0.wiper != nil }) {
                let i = me.m.inverse.transpose
                (u.cabin0, u.cabin1, u.cabin2) = (i.columns.0, i.columns.1 - V4(0, 0, 0, 0.25), i.columns.2 - V4(0, 0, 0, 0.85))
                u.cabinHalf = V4(0.80, 1.45, 0.58, 1)
            }
            lamps = look(c, r, city, f, spots, gap > 0 && gap < 0.1 ? gap : 1)
        }
        u.count = SIMD4(UInt32(lamps.count), UInt32(boxes.count), UInt32(beams.count), picture)

        // One buffer of numbers: the head, then the three lists at their full length.
        let head = MemoryLayout<AirU>.stride, bytes = head + 12 * 48 + 16 * 64 + 6 * 32
        var raw = [UInt8](repeating: 0, count: bytes)
        raw.withUnsafeMutableBytes { b in
            withUnsafeBytes(of: &u) { b.baseAddress!.copyMemory(from: $0.baseAddress!, byteCount: head) }
            lamps.withUnsafeBytes { if $0.count > 0 { (b.baseAddress! + head).copyMemory(from: $0.baseAddress!, byteCount: $0.count) } }
            boxes.withUnsafeBytes { if $0.count > 0 { (b.baseAddress! + head + 12 * 48).copyMemory(from: $0.baseAddress!, byteCount: $0.count) } }
            beams.withUnsafeBytes { if $0.count > 0 { (b.baseAddress! + head + 12 * 48 + 16 * 64).copyMemory(from: $0.baseAddress!, byteCount: $0.count) } }
        }
        let new = cells[1], old = cells[0]
        cells.swapAt(0, 1)
        return { [self] e in
            e.setBytes(raw, length: bytes, index: 0)
            e.setBuffer(frame, offset: 0, index: 1)
            e.setComputePipelineState(fill)
            e.setTextures([new, old, noise, r.shadow, cube, city?.airHill ?? noHill, city?.airLight ?? noAir], range: 0..<7)
            e.dispatchThreads(MTLSize(width: w, height: h, depth: deep), threadsPerThreadgroup: Self.halves ? MTLSize(width: 8, height: 8, depth: 1) : MTLSize(width: 4, height: 4, depth: 4))      // one layer each, so that a resting one costs nothing
            e.setComputePipelineState(sum)
            e.setTexture(new, index: 0); e.setTexture(grid, index: 1)
            e.dispatchThreads(MTLSize(width: w, height: h, depth: 1), threadsPerThreadgroup: MTLSize(width: 8, height: 8, depth: 1))
        }
    }

    /// The nearest street lamps, each with its own look at what stands round it. One look a picture; until a lamp has had its look it gives no beam.
    private func look(_ c: MTLCommandBuffer, _ r: Renderer, _ city: City, _ f: Frame, _ spots: [V3], _ dt: Float) -> [AirLamp] {
        let eye = f.eye.xyz, mid = eye + f.ahead.xyz * 16, all = city.airLamps
        let want = all.map { ($0, simd_distance_squared($0.at, mid)) }.filter { $0.1 < 75 * 75 }.sorted { $0.1 < $1.1 }.prefix(Self.looks).map(\.0)
        // a block has come or gone: what it holds stands in the light, or no longer does
        let here = Set(city.tiles.keys)
        for n in here.symmetricDifference(blocks) { if let b = city.file.blocks.first(where: { $0.name == n })?.box { for i in slots.indices { if let s = slots[i], simd_length(simd_max(simd_max(SIMD2(b[0], b[1]) - SIMD2(s.at.x, s.at.y), SIMD2(s.at.x, s.at.y) - SIMD2(b[2], b[3])), .zero)) < 26 { slots[i]!.stale = true } } } }
        blocks = here
        // posts that lie or lean now, and did not a picture ago
        let down = city.bodies.filter { $0.own != nil }.map { $0.m.columns.3.xyz }
        for p in down where !fallen.contains(where: { simd_distance_squared($0, p) < 0.25 }) { changed(at: p) }
        for p in fallen where !down.contains(where: { simd_distance_squared($0, p) < 0.25 }) { changed(at: p) }
        fallen = down

        for i in slots.indices { if let s = slots[i], !want.contains(where: { $0.id == s.id }) { slots[i] = nil } }
        for l in want where !slots.contains(where: { $0?.id == l.id }) { if let i = slots.firstIndex(where: { $0 == nil }) { slots[i] = Slot(id: l.id, at: l.at) } }
        let first = slots.allSatisfy { $0?.ready != true }              // nothing yet: take them all at once
        var left = first ? Self.looks : 1
        for l in want {
            guard left > 0, let i = slots.firstIndex(where: { $0?.id == l.id }), !slots[i]!.ready || slots[i]!.stale else { continue }
            left -= 1
            take(c, r, city, l, i)
            slots[i]!.ready = true; slots[i]!.stale = false
            if first { slots[i]!.shown = 1 }
        }
        return want.compactMap { l in
            guard let i = slots.firstIndex(where: { $0?.id == l.id }), slots[i]!.ready else { return nil }
            slots[i]!.shown = min(1, slots[i]!.shown + dt * 1.5)
            var mask: UInt32 = 0
            for (k, p) in spots.enumerated() where simd_distance(p, l.at) < 18 { mask |= 1 << UInt32(k) }
            return AirLamp(at: V4(l.at, l.on * slots[i]!.shown), way: V4(l.way, l.tall ? 1 : 0), more: SIMD4(UInt32(i), mask, 0, 0))
        }
    }
    /// The theatre's own front, for the lightning's look.
    func front(_ e: MTLRenderCommandEncoder, _ r: Renderer, _ m: float4x4) {
        guard let s = r.street else { return }
        e.setRenderPipelineState(front)
        e.setVertexBytes([m], length: 64, index: 1)
        s.standing(e)
    }
    private func take(_ c: MTLCommandBuffer, _ r: Renderer, _ city: City, _ l: Lamp, _ slot: Int) {
        guard let cube else { return }
        let sides: [(V3, V3, V3)] = [(V3(0, 0, -1), V3(0, 1, 0), V3(1, 0, 0)), (V3(0, 0, 1), V3(0, 1, 0), V3(-1, 0, 0)), (V3(1, 0, 0), V3(0, 0, -1), V3(0, 1, 0)),
                                     (V3(1, 0, 0), V3(0, 0, 1), V3(0, -1, 0)), (V3(1, 0, 0), V3(0, 1, 0), V3(0, 0, 1)), (V3(-1, 0, 0), V3(0, 1, 0), V3(0, 0, -1))]
        for (k, (x, y, z)) in sides.enumerated() {
            let d = MTLRenderPassDescriptor()
            (d.depthAttachment.texture, d.depthAttachment.slice, d.depthAttachment.loadAction, d.depthAttachment.clearDepth, d.depthAttachment.storeAction) = (cube, slot * 6 + k, .clear, 1, .store)
            guard let e = c.makeRenderCommandEncoder(descriptor: Meter.mark(d, "air lamp")) else { return }
            e.label = "Lamp looks round"
            e.setDepthStencilState(r.depthNear)
            let a: Float = 26 / 25.93, b: Float = -26 * 0.07 / 25.93
            let view = float4x4(rows: [V4(x, -simd_dot(x, l.at)), V4(y, -simd_dot(y, l.at)), V4(z, -simd_dot(z, l.at)), V4(0, 0, 0, 1)])
            var m = float4x4(rows: [V4(1, 0, 0, 0), V4(0, 1, 0, 0), V4(0, 0, a, b), V4(0, 0, 1, 0)]) * view
            e.setRenderPipelineState(block)
            e.setVertexBytes(&m, length: 64, index: 1)
            city.standing(r, e, m, from: l.at)
            if let s = r.street, simd_length(SIMD2(l.at.x, l.at.y)) < 45 {
                e.setRenderPipelineState(front)
                e.setVertexBytes(&m, length: 64, index: 1)
                s.standing(e)
            }
            e.endEncoding()
        }
    }
}
