import Metal
import simd

/// Lamps that went out: Dark.h takes their light off what was baked. One look round from each lamp, taken when it dies, tells what it used to light.
final class Dark {
    private struct U {
        var at = [V4](repeating: .zero, count: 6), way = [V4](repeating: .zero, count: 6), n = SIMD4<Int32>()
        var bytes: [V4] { at + way + [unsafeBitCast(n, to: V4.self)] }
    }
    private struct Out { var lamp: Int, at: V3, way: V3, tall: Bool, gone: Float, fresh: Bool }
    private var out: [Out] = []
    private var cube: MTLTexture?
    private let device: MTLDevice
    static let most = 6, size = 256
    init(_ device: MTLDevice) { self.device = device }

    var any: Bool { out.contains { $0.gone > 0 } }
    /// Only blocks that such a lamp reaches pay for it.
    func reaches(_ lo: SIMD2<Float>, _ hi: SIMD2<Float>) -> Bool {
        out.contains { o in o.gone > 0 && simd_length(simd_max(simd_max(lo - SIMD2(o.at.x, o.at.y), SIMD2(o.at.x, o.at.y) - hi), .zero)) < 28 }
    }
    /// gone: 0 burns as ever, 1 is dark.
    func set(_ lamp: Int, at: V3, way: V3, tall: Bool, gone: Float, eye: V3) {
        if let i = out.firstIndex(where: { $0.lamp == lamp }) { out[i].gone = gone; return }
        let new = Out(lamp: lamp, at: at, way: way, tall: tall, gone: gone, fresh: true)
        if out.count < Self.most { out.append(new); return }
        // The one furthest off gets its light back; nobody is there to see it.
        let i = out.indices.max { simd_distance_squared(out[$0].at, eye) < simd_distance_squared(out[$1].at, eye) }!
        out[i] = new
    }
    func forget(_ lamp: Int) { out.removeAll { $0.lamp == lamp }; for i in out.indices { out[i].fresh = true } }

    /// Looks round from each new one. draw: everything that stood in its light.
    func look(_ c: MTLCommandBuffer, _ depth: MTLDepthStencilState, _ draw: (MTLRenderCommandEncoder, float4x4, V3) -> Void) {
        guard out.contains(where: { $0.fresh && $0.gone > 0 }) else { return }
        if cube == nil {
            let d = MTLTextureDescriptor()
            (d.textureType, d.pixelFormat, d.width, d.height, d.arrayLength, d.usage, d.storageMode) = (.typeCubeArray, .depth16Unorm, Self.size, Self.size, Self.most, [.renderTarget, .shaderRead], .private)
            cube = device.makeTexture(descriptor: d)
        }
        guard let cube else { return }
        // right, up, along: how a cube's sides lie
        let sides: [(V3, V3, V3)] = [(V3(0, 0, -1), V3(0, 1, 0), V3(1, 0, 0)), (V3(0, 0, 1), V3(0, 1, 0), V3(-1, 0, 0)), (V3(1, 0, 0), V3(0, 0, -1), V3(0, 1, 0)),
                                     (V3(1, 0, 0), V3(0, 0, 1), V3(0, -1, 0)), (V3(1, 0, 0), V3(0, 1, 0), V3(0, 0, 1)), (V3(-1, 0, 0), V3(0, 1, 0), V3(0, 0, -1))]
        for (i, o) in out.enumerated() where o.fresh && o.gone > 0 {
            out[i].fresh = false
            for (k, (x, y, z)) in sides.enumerated() {
                let d = MTLRenderPassDescriptor()
                (d.depthAttachment.texture, d.depthAttachment.slice, d.depthAttachment.loadAction, d.depthAttachment.clearDepth, d.depthAttachment.storeAction) = (cube, i * 6 + k, .clear, 1, .store)
                guard let e = c.makeRenderCommandEncoder(descriptor: Meter.mark(d, "dead lamp")) else { return }
                e.label = "Dead lamp"
                e.setDepthStencilState(depth)
                let a: Float = 26 / 25.93, b: Float = -26 * 0.07 / 25.93          // 7 cm to 26 m
                let view = float4x4(rows: [V4(x, -simd_dot(x, o.at)), V4(y, -simd_dot(y, o.at)), V4(z, -simd_dot(z, o.at)), V4(0, 0, 0, 1)])
                draw(e, float4x4(rows: [V4(1, 0, 0, 0), V4(0, 1, 0, 0), V4(0, 0, a, b), V4(0, 0, 1, 0)]) * view, o.at)
                e.endEncoding()
            }
        }
    }
    func bind(_ e: MTLRenderCommandEncoder) {
        var u = U()
        for (i, o) in out.enumerated() { u.at[i] = V4(o.at, o.gone); u.way[i] = V4(o.way, o.tall ? 1 : 0) }
        u.n.x = Int32(out.count)
        let b = u.bytes
        e.setFragmentBytes(b, length: b.count * 16, index: 13)
        e.setFragmentTexture(cube, index: 46)
    }
    /// The same lamp's share of the light in the air at a place, for one side of a grid cell.
    static func air(_ at: V3, _ way: V3, tall: Bool, _ p: V3, _ n: V3) -> V3 {
        let l = at - p, r2 = simd_length_squared(l), r = r2.squareRoot()
        guard r2 < 900 else { return .zero }
        var e = max(0, simd_dot(n, l) / max(r, 0.1)) / (r2 + 0.5)
        if tall { let k = simd_clamp((simd_dot(-l / r, way) - 0.2588) / (0.7412 * 0.8), 0, 1); e *= k * k * (3 - 2 * k) }
        return (tall ? V3(590, 285, 92) : V3(80, 25.5, 1.8)) * (e + 0.035 / (r2 + 9))
    }
}
