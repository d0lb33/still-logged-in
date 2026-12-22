import Foundation
import Metal
import simd

// Works out what of each block can be seen from every spot in the city, and writes it beside the block.  see THEATREPACK CITYPACK METALLIB SEE.metal [only=x0,y0,x1,y1]
struct Block {
    let name: String, url: URL, mesh: MTLBuffer, vertices: Int, step: UInt32, count: Int, sum: Int
    let lo: SIMD3<Float>, hi: SIMD3<Float>, base: Int
    let list: MTLBuffer, total: Int, part: MTLBuffer       // everything, and which part each triangle is
    let wall: MTLBuffer, walls: Int                        // what hides other things: solid, never thinned out, never moving
    var box: SIMD4<Float>                                  // on the plan
    var sets: [[UInt32]: UInt32] = [:], bits: [UInt32] = [], place: [Int: UInt32] = [:]
}

@main struct See {
    static let cell: Float = 4, far: Float = 112, size = 1024, up: [Float] = [0.35, 1.6, 3.3]
    static func main() throws {
        let a = CommandLine.arguments, device = MTLCreateSystemDefaultDevice()!
        let folder = URL(fileURLWithPath: a[2])
        let renderer = try Renderer(device: device, library: device.makeLibrary(URL: URL(fileURLWithPath: a[3])), pack: URL(fileURLWithPath: a[1]), output: .bgra8Unorm)
        let plan = try JSONDecoder().decode(CityPlan.self, from: Data(contentsOf: folder.appendingPathComponent("city.json")))
        let ground = try CityGround(folder: folder, plan: plan)
        let roof = try Data(contentsOf: folder.appendingPathComponent("roof.bin")), rw = Int(roof.withUnsafeBytes { $0.load(as: UInt32.self) })
        func over(_ p: SIMD2<Float>) -> Float {
            let x = Int((p.x - plan.bounds[0]) * 2), y = Int((p.y - plan.bounds[1]) * 2), k = 8 + (y * rw + x) * 2
            guard x >= 0, y >= 0, x < rw, k + 2 <= roof.count else { return -100 }
            return roof.withUnsafeBytes { Float($0.loadUnaligned(fromByteOffset: k, as: Float16.self)) }
        }
        let city = try City(shelf: Shelf(device: device, queue: renderer.queue, folder: folder), maker: renderer.maker, library: renderer.library, hdr: renderer.hdr, samples: 4, street: URL(fileURLWithPath: a[1]).appendingPathComponent("rooms/street"))

        func buffer(_ a: [UInt32]) -> MTLBuffer { a.withUnsafeBytes { device.makeBuffer(bytes: $0.baseAddress!, length: max(16, $0.count), options: .storageModeShared)! } }
        var blocks: [Block] = [], base = 0
        for b in plan.blocks where city.file.tiles.contains(b.name) {
            guard let r = try? Room(b.name, sort: .tile, shelf: city.shelf, maker: renderer.maker) else { print("block", b.name, "would not open; left out"); continue }
            let n = r.file.parts.count, all = r.file.parts.reduce(0) { $0 + $1.count }
            let idx = (r.mesh.contents() + r.vertices * 28).bindMemory(to: UInt32.self, capacity: all)
            var list: [UInt32] = [], part: [UInt32] = [], wall: [UInt32] = [], lo = V3(repeating: .infinity), hi = -lo
            for p in r.pieces {
                let these = Array(UnsafeBufferPointer(start: idx + p.first, count: p.count))
                list += these; part += [UInt32](repeating: UInt32(p.id), count: p.count / 3)
                if [Room.Look.solid, .glow, .road, .rooms].contains(r.paints[p.paint].look), p.reach == 0, p.node == 0 { wall += these }
                lo = simd_min(lo, p.lo); hi = simd_max(hi, p.hi)
            }
            blocks.append(Block(name: b.name, url: folder.appendingPathComponent("tiles/\(b.name)/see.bin"), mesh: r.mesh, vertices: 0, step: 28, count: n, sum: all / 3, lo: lo, hi: hi, base: base, list: buffer(list), total: list.count, part: buffer(part), wall: buffer(wall), walls: wall.count, box: SIMD4(b.box[0], b.box[1], b.box[2], b.box[3])))
            base += n
        }
        let cut = folder.appendingPathComponent("street.mesh")
        let street = try Street(shelf: renderer.shelf, library: renderer.library, hdr: renderer.hdr, samples: 4, mesh: cut)
        // its parts each count their corners from their own beginning: one block per run of the same beginning would do, but one list with the offsets added is simpler
        do {
            var list: [UInt32] = [], part: [UInt32] = [], lo = V3(repeating: .infinity), hi = -lo
            for (i, p) in street.parts.enumerated() {
                precondition(p.vertices % 4 == 0)
                let q = (street.mesh.contents() + p.indices).bindMemory(to: UInt32.self, capacity: p.count)
                for k in 0..<p.count { list.append(q[k] * 5 + UInt32(p.vertices / 4)) }
                part += [UInt32](repeating: UInt32(i), count: p.count / 3)
                lo = simd_min(lo, p.lo); hi = simd_max(hi, p.hi)
            }
            blocks.append(Block(name: "street", url: folder.appendingPathComponent("street.see"), mesh: street.mesh, vertices: 0, step: 4, count: street.parts.count, sum: list.count / 3, lo: lo, hi: hi, base: base, list: buffer(list), total: list.count, part: buffer(part), wall: buffer(list), walls: list.count, box: SIMD4(lo.x, lo.y, hi.x, hi.y)))
            base += street.parts.count
        }
        print(blocks.count, "blocks,", base, "pieces")

        let lib = try device.makeLibrary(source: String(contentsOfFile: a[4], encoding: .utf8), options: nil)
        func pipe(_ f: String?) throws -> MTLRenderPipelineState {
            let d = MTLRenderPipelineDescriptor()
            d.vertexFunction = lib.makeFunction(name: "at"); d.fragmentFunction = f.flatMap { lib.makeFunction(name: $0) }
            d.depthAttachmentPixelFormat = .depth32Float
            return try device.makeRenderPipelineState(descriptor: d)
        }
        let solid = try pipe(nil), mark = try pipe("mark")
        func depth(_ write: Bool) -> MTLDepthStencilState { let d = MTLDepthStencilDescriptor(); d.depthCompareFunction = .lessEqual; d.isDepthWriteEnabled = write; return device.makeDepthStencilState(descriptor: d)! }
        let write = depth(true), test = depth(false)
        let td = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .depth32Float, width: size, height: size, mipmapped: false)
        td.usage = .renderTarget; td.storageMode = .private
        let z = device.makeTexture(descriptor: td)!
        let sides: [(V3, V3)] = [(V3(1, 0, 0), V3(0, 0, 1)), (V3(-1, 0, 0), V3(0, 0, 1)), (V3(0, 1, 0), V3(0, 0, 1)), (V3(0, -1, 0), V3(0, 0, 1)), (V3(0, 0, 1), V3(0, 1, 0)), (V3(0, 0, -1), V3(0, 1, 0))]
        func view(_ e: V3, _ k: Int) -> float4x4 {
            let f = sides[k].0, u = sides[k].1, r = simd_cross(f, u), n: Float = 0.06
            // depth runs from 0 at the near side to 1 far away
            return float4x4(rows: [V4(r, -simd_dot(r, e)), V4(u, -simd_dot(u, e)), V4(f, -simd_dot(f, e) - n), V4(f, -simd_dot(f, e))])
        }

        // where a lens can be
        let x0 = plan.bounds[0], y0 = plan.bounds[1], w = Int(((plan.bounds[2] - x0) / cell).rounded(.up)), h = Int(((plan.bounds[3] - y0) / cell).rounded(.up))
        let only = a.dropFirst(5).first { $0.hasPrefix("only=") }?.dropFirst(5).split(separator: ",").compactMap { Float($0) }
        var stands: [Int: [V3]] = [:], total = 0
        for j in 0..<h { for i in 0..<w {
            let c = SIMD2(x0 + (Float(i) + 0.5) * cell, y0 + (Float(j) + 0.5) * cell)
            if let o = only, c.x < o[0] || c.y < o[1] || c.x > o[2] || c.y > o[3] { continue }
            var best: [(Float, SIMD2<Float>)] = []
            for q in [SIMD2<Float>(-1, -1), SIMD2(1, -1), SIMD2(-1, 1), SIMD2(1, 1)] {
                // the roomiest place in each quarter
                var top: (Float, SIMD2<Float>)?
                for d in [SIMD2<Float>(0, 0), SIMD2(-0.6, 0), SIMD2(0.6, 0), SIMD2(0, -0.6), SIMD2(0, 0.6)] {
                    let p = c + q + d, k = ground.clear(p).distance
                    if k > 0.2, k > (top?.0 ?? 0) + 0.05 { top = (k, p) }
                }
                if let top { best.append(top) } else if over(c + q) < -50, (0..<8).contains(where: { ground.clear(c + q + 3.5 * SIMD2(cos(Float($0) * .pi / 4), sin(Float($0) * .pi / 4))).distance > 0.2 }) { best.append((0, c + q)) }
            }
            guard !best.isEmpty else { continue }
            // two places for the eye, two for the low and the high look
            var s: [V3] = []
            for (n, b) in best.enumerated() { let g = ground.height(b.1), roof = over(b.1); for (m, u) in up.enumerated() where (n + m) % 2 == 0 || best.count < 3 { if roof < g || g + u < roof - 0.1 || u < 2 { s.append(V3(b.1, g + u)) } } }
            stands[j * w + i] = s; total += s.count
        } }
        print(stands.count, "spots,", total, "looks")

        let results = (0..<3).map { _ in device.makeBuffer(length: base, options: .storageModeShared)! }
        var raw: [[Int: [UInt32]]] = Array(repeating: [:], count: blocks.count)       // block -> spot -> bits
        let start = CFAbsoluteTimeGetCurrent()
        var waiting: [(MTLCommandBuffer, Int, Int, [Int])] = []
        func collect() {
            let (c, k, r, near) = waiting.removeFirst()
            c.waitUntilCompleted()
            if let e = c.error { print("GPU error", e); exit(1) }
            let s = results[r].contents().bindMemory(to: UInt8.self, capacity: base)
            for b in near {
                var o = [UInt32](repeating: 0, count: (blocks[b].count + 31) / 32)
                for i in 0..<blocks[b].count where s[blocks[b].base + i] != 0 { o[i >> 5] |= 1 << UInt32(i & 31) }
                raw[b][k] = o
            }
        }
        for (n, k) in stands.keys.sorted().enumerated() {
            let c = SIMD2(x0 + (Float(k % w) + 0.5) * cell, y0 + (Float(k / w) + 0.5) * cell)
            let near = blocks.indices.filter { let b = blocks[$0].box; return simd_length(simd_max(simd_max(SIMD2(b.x, b.y) - c, c - SIMD2(b.z, b.w)), .zero)) < far }
            if waiting.count == 3 { collect() }
            let r = n % 3
            memset(results[r].contents(), 0, base)
            let cb = renderer.queue.makeCommandBuffer()!
            for eye in stands[k]! { for s in 0..<6 {
                var m = view(eye, s)
                let d = MTLRenderPassDescriptor()
                d.depthAttachment.texture = z; d.depthAttachment.loadAction = .clear; d.depthAttachment.clearDepth = 1; d.depthAttachment.storeAction = .dontCare
                let e = cb.makeRenderCommandEncoder(descriptor: d)!
                e.setVertexBytes(&m, length: 64, index: 1)
                let these = near.filter { !Renderer.outside(blocks[$0].lo, blocks[$0].hi, m) }
                e.setRenderPipelineState(solid); e.setDepthStencilState(write)
                for b in these { var step = blocks[b].step; e.setVertexBuffer(blocks[b].mesh, offset: 0, index: 0); e.setVertexBytes(&step, length: 4, index: 2); if blocks[b].walls > 0 { e.drawIndexedPrimitives(type: .triangle, indexCount: blocks[b].walls, indexType: .uint32, indexBuffer: blocks[b].wall, indexBufferOffset: 0) } }
                e.setRenderPipelineState(mark); e.setDepthStencilState(test); e.setDepthBias(-4, slopeScale: -1.5, clamp: 0)
                for b in these { var step = blocks[b].step; e.setVertexBuffer(blocks[b].mesh, offset: 0, index: 0); e.setVertexBytes(&step, length: 4, index: 2); e.setFragmentBuffer(blocks[b].part, offset: 0, index: 0); e.setFragmentBuffer(results[r], offset: blocks[b].base, index: 1); e.drawIndexedPrimitives(type: .triangle, indexCount: blocks[b].total, indexType: .uint32, indexBuffer: blocks[b].list, indexBufferOffset: 0) }
                e.endEncoding()
            } }
            cb.commit()
            waiting.append((cb, k, r, near))
            if n % 1000 == 999 { print(n + 1, String(format: "%.0f s", CFAbsoluteTimeGetCurrent() - start)) }
        }
        while !waiting.isEmpty { collect() }

        // each spot also sees what its neighbours see, for the lens is hardly ever exactly where we looked from
        for b in blocks.indices {
            var share = 0.0
            for (k, own) in raw[b] {
                var o = own
                for dy in -1...1 { for dx in -1...1 where dx != 0 || dy != 0 { let i = k % w + dx; if i >= 0, i < w, let q = raw[b][k + dy * w + dx] { for t in o.indices { o[t] |= q[t] } } } }
                share += Double(o.reduce(0) { $0 + $1.nonzeroBitCount }) / Double(blocks[b].count)
                if let was = blocks[b].sets[o] { blocks[b].place[k] = was } else { let i = UInt32(blocks[b].sets.count); blocks[b].sets[o] = i; blocks[b].bits += o; blocks[b].place[k] = i }
            }
            var out = Data()
            func put(_ v: UInt32) { withUnsafeBytes(of: v) { out.append(contentsOf: $0) } }
            for v in [UInt32(blocks[b].count), UInt32(blocks[b].sum), UInt32(w), UInt32(h), x0.bitPattern, y0.bitPattern, cell.bitPattern] { put(v) }
            for k in 0..<w * h { put(blocks[b].place[k] ?? .max) }
            blocks[b].bits.withUnsafeBytes { out.append(contentsOf: $0) }
            try out.write(to: blocks[b].url, options: .atomic)
            print(String(format: "%@: %d pieces, seen on average %.0f %%, %.1f MB", blocks[b].name, blocks[b].count, share * 100 / Double(max(1, raw[b].count)), Double(out.count) / 1e6))
        }
    }
}
