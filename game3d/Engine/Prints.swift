import Metal
import simd

/// Wet soles indoors: every step leaves less than the one before, and what lies there dries. Only the player's; they are of now, they tell nothing about anybody.
final class Prints {
    /// 0 none, 1 the last eight, 2 all.
    var level = 2
    private struct Print { var at: V4, way: V4, how: V4, more = V4(1, 0, 0, 0) }          // more: how much of it is still shown, going
    private static let most = 32
    private var prints: [Print] = []
    /// How much water is on the soles: 1 out in the rain.
    private(set) var soak: Float = 0
    private var heard: Float = -1, drawn: Float = 0
    private let state: MTLRenderPipelineState

    init(device: MTLDevice, library: MTLLibrary, hdr: MTLPixelFormat, samples: Int) throws {
        let d = MTLRenderPipelineDescriptor(); d.label = "print"; d.vertexFunction = library.makeFunction(name: "printVertex"); d.fragmentFunction = library.makeFunction(name: "printFragment"); d.rasterSampleCount = samples; d.depthAttachmentPixelFormat = .depth32Float
        let c = d.colorAttachments[0]!; c.pixelFormat = hdr; c.isBlendingEnabled = true; c.sourceRGBBlendFactor = .one; c.destinationRGBBlendFactor = .oneMinusSourceAlpha
        state = try device.makeRenderPipelineState(descriptor: d)
    }
    /// Rings on the water of the street: whoever makes them has wet shoes. From any set of rules.
    func watch(_ touches: [V4], _ now: Float) { if now < heard { heard = -1 }; for t in touches where t.w > 0.7 && t.z > heard && now - t.z < 2 { heard = t.z; soak = 1 } }
    /// The player's shoe comes down: where they stand, the way they go, on what.
    func land(_ at: V3, _ way: SIMD2<Float>, left: Bool, surface: String, wet: Bool, now: Float) {
        if wet { soak = 1; return }
        guard level > 0, soak > 0.05, simd_length(way) > 0.1 else { return }
        let w = simd_normalize(way), side = SIMD2(w.y, -w.x), s: Float = left ? -1 : 1, soft: Float = surface == "carpet" ? 1 : surface == "boards" ? 0.35 : 0, turn = 0.10 * s + .random(in: -0.05...0.05)
        let out: Float = s * (0.085 + .random(in: -0.012...0.012)), on: Float = .random(in: 0.02...0.09), c = cos(turn), q = sin(turn)
        let p: SIMD2<Float> = SIMD2(at.x, at.y) + side * out + w * on, f: SIMD2<Float> = w * c + side * q
        let life: Float = surface == "carpet" ? 260 : surface == "boards" ? 190 : 150
        prints.append(Print(at: V4(p.x, p.y, at.z + 0.001, now), way: V4(f.x, f.y, s, .random(in: 0..<1)), how: V4(soak, soft, life * (0.45 + 0.55 * soak), 0)))
        if prints.count > Self.most + 8 { prints.removeFirst(prints.count - Self.most - 8) }
        soak *= surface == "carpet" ? 0.72 : 0.86
    }
    /// Somebody comes in from the street.
    func soaked(_ much: Float = 1) { soak = max(soak, min(1, much)) }
    var count: Int { prints.count }
    func clear() { prints.removeAll(); soak = 0 }
    /// After the solid things, depth read only.
    func draw(_ e: MTLRenderCommandEncoder, rooms: [Room], mirror: MTLTexture, plane: Float?, now: Float, bind: (Room) -> Void) {
        prints.removeAll { now - $0.at.w > $0.how.z || now < $0.at.w - 1 || $0.more.x <= 0 }
        // none goes at once: the oldest ones over the number of this level dry within four seconds
        let keep = level > 1 ? Self.most : level > 0 ? 8 : 0, dt = simd_clamp(now - drawn, 0, 0.1); drawn = now
        for i in prints.indices { if i < prints.count - keep { prints[i].more.y = 1 }; if prints[i].more.y > 0 { prints[i].more.x -= dt / 4 } }
        guard !prints.isEmpty else { return }
        // each with the nearest reflection of the rooms that are open
        let spots = rooms.flatMap { r in r.file.meta.probes.enumerated().map { (r, $0.offset, $0.element.at) } }; guard !spots.isEmpty else { return }
        var lists: [ObjectIdentifier: (Room, [Print])] = [:]
        for var p in prints { let s = spots.min { simd_distance_squared($0.2, p.at.xyz) < simd_distance_squared($1.2, p.at.xyz) }!; p.how.w = Float(s.1); lists[ObjectIdentifier(s.0), default: (s.0, [])].1.append(p) }
        for (r, l) in lists.values {
            bind(r); e.setRenderPipelineState(state); e.setVertexBytes(l, length: MemoryLayout<Print>.stride * l.count, index: 4); e.setFragmentBytes(l, length: MemoryLayout<Print>.stride * l.count, index: 4)
            var h = plane ?? -99; e.setFragmentBytes(&h, length: 4, index: 5); e.setFragmentTexture(mirror, index: 10); e.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4, instanceCount: l.count)
        }
    }
}
