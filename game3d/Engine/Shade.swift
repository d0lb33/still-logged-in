import Metal
import simd

/// What a light from very far away sees of the city: the one piece of shadow code for the moon, the lightning and, when there is a day, the sun.
/// `still` holds what never moves and is drawn over several pictures, so that none of them is late; `seen` is that with the cars and people of this moment on top.
final class Shade {
    let side: Int, reach: Float, deep: Float
    private(set) var still: MTLTexture?, seen: MTLTexture?
    private(set) var proj = matrix_identity_float4x4, light = V3(0, 0, 1), mid = V3(), done = 0
    /// How to look into `seen`: it stays as it was until the next picture is whole.
    private(set) var shown: float4x4?
    private let device: MTLDevice
    private var making = false, numbers: [MTLBuffer] = [], turn = 0
    static let parts = 5

    /// reach: metres to each side of the eye.
    init(device: MTLDevice, side: Int, reach: Float, deep: Float = 140) {
        (self.device, self.side, self.reach, self.deep) = (device, side, reach, deep)
        for _ in 0..<3 { numbers.append(device.makeBuffer(length: MemoryLayout<Frame>.stride, options: .storageModeShared)!) }
    }
    var bytes: Int { [still, seen].compactMap { $0?.allocatedSize }.reduce(0, +) }
    var there: Bool { still != nil }
    var whole: Bool { done >= Self.parts }

    /// Made beside the game, and given back.
    /// Room for both pictures, or they are here already.
    var fits: Bool { there || Means.affords(side * side * 4) }
    func ready() {
        guard still == nil, !making, fits else { return }
        making = true
        DispatchQueue.global(qos: .utility).async { [weak self, device, side] in
            let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .depth16Unorm, width: side, height: side, mipmapped: false)
            (d.usage, d.storageMode) = ([.renderTarget, .shaderRead], .private)
            let a = device.makeTexture(descriptor: d), b = device.makeTexture(descriptor: d)
            DispatchQueue.main.async { guard let self else { return }; self.making = false; (self.still, self.seen) = (a, b) }
        }
    }
    /// The last picture belongs to another light.
    func forget() { shown = nil }
    func give() { still = nil; seen = nil; done = 0; shown = nil }

    /// From a light that far away: a square round the eye, moved only by whole dots, so that the edges of shadows stand still. Starts the picture anew.
    func aim(_ light: V3, _ eye: V3) {
        let z = -light, x = simd_normalize(simd_cross(V3(0, 0, 1), light)), y = simd_cross(z, x), dot = 2 * reach / Float(side)
        self.light = light; mid = V3(eye.x, eye.y, 6); done = 0
        let a = (simd_dot(x, mid) / dot).rounded() * dot, b = (simd_dot(y, mid) / dot).rounded() * dot, c = simd_dot(z, mid)
        proj = float4x4(rows: [V4(x / reach, -a / reach), V4(y / reach, -b / reach), V4(z / (2 * deep), 0.5 - c / (2 * deep)), V4(0, 0, 0, 1)])
    }

    /// Once a picture: the next part of what stands, and when that is whole, what moves.
    func draw(_ c: MTLCommandBuffer, _ r: Renderer, _ f: Frame, _ city: City) {
        guard let still, let seen else { return }
        turn = (turn + 1) % 3
        var g = f
        g.torchProj = proj; g.torchAt = V4(mid + light * 60, 0)
        numbers[turn].contents().copyMemory(from: &g, byteCount: MemoryLayout<Frame>.stride)
        func pass(_ t: MTLTexture, clear: Bool, _ name: String, _ body: (MTLRenderCommandEncoder) -> Void) {
            let d = MTLRenderPassDescriptor()
            (d.depthAttachment.texture, d.depthAttachment.loadAction, d.depthAttachment.clearDepth, d.depthAttachment.storeAction) = (t, clear ? .clear : .load, 1, .store)
            guard let e = c.makeRenderCommandEncoder(descriptor: Meter.mark(d, "bolt shade")) else { return }
            e.label = name
            e.setRenderPipelineState(r.states["shadow"]!); e.setDepthStencilState(r.depthNear); e.setDepthBias(1.5, slopeScale: 2.5, clamp: 0.01)
            e.setDepthClipMode(.clamp)
            e.setVertexBuffer(numbers[turn], offset: 0, index: 1)
            body(e)
            e.endEncoding()
        }
        if !whole {
            pass(still, clear: done == 0, "Shade, what stands") { e in city.boltStill(r, e, proj, part: done, of: Self.parts); if done == 0 { r.air?.front(e, r, proj) } }
            done += 1
        }
        if whole, let b = c.makeBlitCommandEncoder() {
            b.copy(from: still, to: seen); b.endEncoding(); shown = proj
            pass(seen, clear: false, "Shade, what moves") { e in city.boltMoving(r, e, g) }
        }
    }
}
