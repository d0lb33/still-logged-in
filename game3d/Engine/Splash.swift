import Metal
import simd

/// A shoe comes down in water. The depth is the one the road is drawn with, so what you see is what splashes and what you hear.
final class Splash {
    /// 0 none, 1 drops, 2 drops and the sheet they come from.
    var level = 2
    /// The depth under a shoe, a picture or two after it landed: where, metres of water, how hard. Nothing is told on dry ground.
    var felt: ((_ at: V3, _ deep: Float, _ hard: Float) -> Void)?
    private struct Fall { var at = V4(0, 0, 0, -100), way = V4(0, 1, 0, 0), go = V4(0, 0, 0.14, 0.05) }
    private static let most = 16, none: Float = -99
    private var falls = [Fall](repeating: Fall(), count: Splash.most), fresh: UInt32 = 0, waiting: UInt32 = 0, next = 0
    private let deep: MTLBuffer, feel: MTLComputePipelineState, sheet: MTLRenderPipelineState, bead: MTLRenderPipelineState

    init(device: MTLDevice, library: MTLLibrary, hdr: MTLPixelFormat, samples: Int) throws {
        deep = device.makeBuffer(length: 4 * Self.most, options: .storageModeShared)!
        for i in 0..<Self.most { deep.contents().storeBytes(of: Self.none, toByteOffset: 4 * i, as: Float.self) }
        feel = try device.makeComputePipelineState(function: library.makeFunction(name: "splashFeel")!)
        func state(_ v: String, _ f: String) throws -> MTLRenderPipelineState {
            let d = MTLRenderPipelineDescriptor()
            d.label = v; d.vertexFunction = library.makeFunction(name: v); d.fragmentFunction = library.makeFunction(name: f)
            d.rasterSampleCount = samples; d.depthAttachmentPixelFormat = .depth32Float
            let c = d.colorAttachments[0]!
            c.pixelFormat = hdr; c.isBlendingEnabled = true
            (c.sourceRGBBlendFactor, c.destinationRGBBlendFactor) = (.one, .oneMinusSourceAlpha)
            return try device.makeRenderPipelineState(descriptor: d)
        }
        sheet = try state("crownVertex", "crownFragment"); bead = try state("crownBead", "sparkFragment")
    }
    /// A shoe lands: the middle of its sole, the way it points, how it moves, how hard 0…1.
    func land(_ p: V3, _ way: SIMD2<Float>, _ go: SIMD2<Float>, _ hard: Float, now: Float) {
        guard level > 0 else { return }
        let l = simd_length(way), w = l > 0.01 ? way / l : SIMD2(0, 1), i = next
        falls[i] = Fall(at: V4(p, now), way: V4(w.x, w.y, hard, .random(in: 0..<1)), go: V4(go.x, go.y, 0.13, 0.048))
        deep.contents().storeBytes(of: Self.none, toByteOffset: 4 * i, as: Float.self)
        fresh |= 1 << UInt32(i); waiting |= 1 << UInt32(i); next = (i + 1) % Self.most
    }
    /// In the rain's own compute pass, its pictures bound.
    func measure<U>(_ e: MTLComputeCommandEncoder, _ u: inout U) {
        for i in 0..<Self.most where waiting >> UInt32(i) & 1 == 1 {
            let d = deep.contents().load(fromByteOffset: 4 * i, as: Float.self)
            guard d > Self.none + 1 else { continue }
            waiting &= ~(1 << UInt32(i))
            if d > 0.12 { felt?(falls[i].at.xyz, 0.003 + 0.016 * min(d, 1.95), falls[i].way.z) }
        }
        guard fresh != 0 else { return }
        e.setComputePipelineState(feel)
        e.setBytes(&u, length: MemoryLayout<U>.stride, index: 0)
        e.setBytes(falls, length: MemoryLayout<Fall>.stride * Self.most, index: 1)
        e.setBuffer(deep, offset: 0, index: 2)
        e.setBytes(&fresh, length: 4, index: 3)
        e.dispatchThreads(MTLSize(width: Self.most, height: 1, depth: 1), threadsPerThreadgroup: MTLSize(width: Self.most, height: 1, depth: 1))
        fresh = 0
    }
    /// Among the rain's own drops, everything they need bound.
    func draw(_ e: MTLRenderCommandEncoder, mirror: MTLTexture, now: Float) {
        guard level > 0, falls.contains(where: { now - $0.at.w >= 0 && now - $0.at.w < 0.75 }) else { return }
        e.setVertexBytes(falls, length: MemoryLayout<Fall>.stride * Self.most, index: 2)
        e.setVertexBuffer(deep, offset: 0, index: 3)
        if level > 1 { e.setRenderPipelineState(sheet); e.setFragmentTexture(mirror, index: 10); e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 144 * 6 * 6, instanceCount: Self.most) }
        var each: UInt32 = 90
        e.setVertexBytes(&each, length: 4, index: 4)
        e.setRenderPipelineState(bead)
        e.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4, instanceCount: Self.most * Int(each))
    }
}
