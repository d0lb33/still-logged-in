import Foundation
import Metal
import MetalKit
import simd

typealias V3 = SIMD3<Float>
typealias V4 = SIMD4<Float>

extension V4 { var xyz: V3 { V3(x, y, z) } }

/// Pictures and tables shared by every room of a pack. Loading is safe from any thread.
final class Shelf {
    let device: MTLDevice, queue: MTLCommandQueue, folder: URL
    private let loader: MTKTextureLoader
    private let lock = NSLock()
    private struct Box { weak var t: MTLTexture? }
    private var held: [String: Box] = [:]
    let white: MTLTexture, even: MTLTexture, dark: MTLTexture

    init(device: MTLDevice, queue: MTLCommandQueue, folder: URL) {
        self.device = device
        self.queue = queue
        self.folder = folder
        loader = MTKTextureLoader(device: device)
        func plain(_ c: [UInt8]) -> MTLTexture {
            let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .rgba8Unorm, width: 1, height: 1, mipmapped: false)
            let t = device.makeTexture(descriptor: d)!
            t.replace(region: MTLRegionMake2D(0, 0, 1, 1), mipmapLevel: 0, withBytes: c, bytesPerRow: 4)
            return t
        }
        white = plain([255, 255, 255, 255])
        even = plain([128, 128, 255, 255])
        dark = plain([0, 0, 0, 255])
    }

    func texture(_ path: String) throws -> MTLTexture {
        lock.lock()
        let known = held[path]?.t
        lock.unlock()
        if let known { return known }
        let t = try loader.newTexture(URL: folder.appendingPathComponent(path), options: [.textureStorageMode: MTLStorageMode.private.rawValue, .textureUsage: MTLTextureUsage.shaderRead.rawValue])
        lock.lock()
        held[path] = Box(t: t)
        lock.unlock()
        return t
    }

    func film(_ url: URL) throws -> MTLTexture {
        let table = try Data(contentsOf: url)
        guard table.count == 48 * 48 * 48 * 8 else { throw PackFault.damaged(url.lastPathComponent) }
        let d = MTLTextureDescriptor()
        d.textureType = .type3D
        d.pixelFormat = .rgba16Unorm
        (d.width, d.height, d.depth) = (48, 48, 48)
        let t = device.makeTexture(descriptor: d)!
        table.withUnsafeBytes { t.replace(region: MTLRegionMake3D(0, 0, 0, 48, 48, 48), mipmapLevel: 0, slice: 0, withBytes: $0.baseAddress!, bytesPerRow: 48 * 8, bytesPerImage: 48 * 48 * 8) }
        return t
    }
}

enum PackFault: LocalizedError {
    case damaged(String)
    var errorDescription: String? { if case .damaged(let n) = self { return "\(n) is missing or damaged." }; return nil }
}

// MARK: what a room file says

struct RoomFile: Decodable {
    struct Door: Decodable {
        var name: String, hinge: V3, open: Float, width: [Float], use: String?, label: String, locked: String?, sound: String, stiff: Float, partner: String?, axis: V3?
        var slide: V3?
    }
    struct Use: Decodable { var id: String, center: V3, size: V3, label: String, reach: Float, record: String?, node: String?, lift: Bool }
    struct Spot: Decodable { var at: V3, look: V3 }
    struct Emitter: Decodable { var id: String, at: V3, sound: String, volume: Float }
    struct Probe: Decodable { var at: V3, lo: V3, hi: V3 }
    struct NodeInfo: Decodable { var pivot: V3; var axis: V3?, rpm: Float? }
    struct Meta: Decodable {
        var name: String, layers: [String], exposure: Float, air: V3, haze: Float
        var doors: [Door], uses: [Use], spots: [String: Spot], sounds: [Emitter], probes: [Probe], mirrors: [Float], nodes: [String: NodeInfo]
        var slides: [Door]?
    }
    struct Part: Decodable { var node: String, mat: String, first: Int, count: Int, lo: V3, hi: V3, reach: Float? }
    struct Walk: Decodable { var name: String, surface: String, wet: Bool, x: Float, y: Float, cell: Float, w: Int, h: Int, plane: V3, at: Int, reach: Float }
    enum Word: Decodable {
        case number(Float), text(String)
        init(from d: Decoder) throws {
            let c = try d.singleValueContainer()
            if let n = try? c.decode(Float.self) { self = .number(n) } else { self = .text(try c.decode(String.self)) }
        }
    }
    struct Material: Decodable {
        var kind: String, c: String?, s: String?
        var color: [Float]?, rough: [Float]?, metal: Float?, normal: Float?, coat: Float?, sheen: Float?, mirror: Float?, metalmap: Bool?
        var emit: [Word]?, layer: String?, dynamic: String?, dirt: Float?, rain: Bool?, style: String?, thins: Bool?
    }
    /// How much of a block a small phone reads: grass that is only there to be thick stands last in the file.
    struct Less: Decodable { var parts: Int, indices: Int, vertices: Int }
    var meta: Meta, mats: [String: Material], parts: [Part], nav: [Walk]?, less: Less?
}

/// Mirrors `Mat`, `RoomU` and `Node` in Room.metal.
struct MatU { var color = V4(1, 1, 1, 0.5), rough = V4(0.5, 0.5, 0, 1), more = V4(), emit = V4(0, 0, 0, -1) }
struct RoomU {
    var level = V4(), air = V4(), info = V4()
    var at: (V4, V4, V4, V4, V4, V4) = (.zero, .zero, .zero, .zero, .zero, .zero)
    var lo: (V4, V4, V4, V4, V4, V4) = (.zero, .zero, .zero, .zero, .zero, .zero)
    var hi: (V4, V4, V4, V4, V4, V4) = (.zero, .zero, .zero, .zero, .zero, .zero)
    var spill = Spill()
}
/// The street shining in by the doors of a room. All nothing for the rest.
struct Spill {
    var door = V4(), roof = V4(), bulbs = V4(), ground = V4(), wet = V4()
    var from: (V4, V4, V4) = (.zero, .zero, .zero), to: (V4, V4, V4) = (.zero, .zero, .zero), band = V4(), gap = V4()
    var lamp: (V4, V4, V4, V4) = (.zero, .zero, .zero, .zero), sodium = V4()
}
struct NodeU { var m = matrix_identity_float4x4, held = V4() }

/// One room, ready to draw: geometry, baked light, reflections, moving parts, and the floor you may walk on.
final class Room {
    enum Look { case solid, cut, glow, glass, film, road, rooms }
    struct Paint { var look: Look, u: MatU, color: MTLTexture, shape: MTLTexture, dynamic: String?, thins = false, sways: Float = 0 }       // thins: grass, which ends sooner on a warm phone
    struct Piece { var node: Int, paint: Int, first: Int, count: Int, lo: V3, hi: V3, reach: Float = 0, id = 0 }

    let file: RoomFile
    let name: String
    private(set) var vertices: Int
    private(set) var mesh: MTLBuffer
    /// Of a car that has been in a crash: how far each point has gone. Bent.swift
    let gone: MTLBuffer?
    /// The same points somewhere else, in the same layout, for as long as somebody moves them: Limbs.swift. A buffer per picture on its way, never written while one is drawn from. The triangles stay in `mesh`.
    var moved: MTLBuffer? { didSet { if oldValue == nil, moved != nil { widen(0.75) } } }
    /// What moves can be outside of where it was made: everything that leaves out what is not in view asks `lo` and `hi`.
    private func widen(_ k: Float) {
        for i in pieces.indices { pieces[i].lo -= V3(repeating: k); pieces[i].hi += V3(repeating: k) }
        lite = lite.map { ($0.list, $0.pieces.map { p in var p = p; p.lo -= V3(repeating: k); p.hi += V3(repeating: k); return p }) }
    }
    var pieces: [Piece]
    var paints: [Paint]
    let light: [MTLTexture], way: [MTLTexture], vary: MTLTexture, probes: MTLTexture?, film: MTLTexture?
    let nav: Data
    let nodeNames: [String]
    let nodeIndex: [String: Int]
    /// Where each moving part is. 0 is everything that never moves.
    var nodes: [NodeU]
    var hidden: Set<Int> = []
    var only: Set<Int>?              // a room behind a shut door: draw nothing of it but the door
    var levels: [Float]
    /// What comes in by the doors, and how much of the still picture of it, baked into the first layer, is left.
    var spill = Spill(), still: Float = 1
    private(set) var constants = RoomU()
    /// A block knows what of it can be seen from where; the city sets `shown` for each picture.
    let sight: Sight?
    var shown: [UInt32]?
    /// A thing's lighter versions, for further and further away.
    private(set) var lite: [(list: MTLBuffer, pieces: [Piece])] = []

    static let probeSize = 256, probeMips = 6
    static let styles = ["tar", "white", "yellow", "setts", "slab"]

    /// A room of a story; a block of the city; or a thing that moves about in it, which has shade baked in but no light of its own.
    enum Sort { case room, tile, thing }
    let sort: Sort

    init(_ name: String, sort: Sort = .room, shelf: Shelf, maker: ProbeMaker) throws {
        self.name = name
        self.sort = sort
        let place = (sort == .room ? "rooms/" : sort == .tile ? "tiles/" : "things/") + name
        let folder = shelf.folder.appendingPathComponent(place)
        file = try JSONDecoder().decode(RoomFile.self, from: Data(contentsOf: folder.appendingPathComponent("room.json")))
        let data = try Data(contentsOf: folder.appendingPathComponent("room.mesh"), options: .mappedIfSafe)
        guard data.count > 8 else { throw PackFault.damaged(name) }
        let (nv, ni) = data.withUnsafeBytes { (Int($0.loadUnaligned(as: UInt32.self)), Int($0.loadUnaligned(fromByteOffset: 4, as: UInt32.self))) }
        guard data.count == 8 + nv * 28 + ni * 4 else { throw PackFault.damaged(name) }
        let less = sort == .tile && Means.size == .small ? file.less : nil, points = less?.vertices ?? nv, corners = less?.indices ?? ni
        guard points <= nv, corners <= ni else { throw PackFault.damaged(name) }
        vertices = points
        gone = nil
        mesh = data.withUnsafeBytes {
            let b = shelf.device.makeBuffer(length: points * 28 + corners * 4, options: .storageModeShared)!
            b.contents().copyMemory(from: $0.baseAddress! + 8, byteCount: points * 28)
            (b.contents() + points * 28).copyMemory(from: $0.baseAddress! + 8 + nv * 28, byteCount: corners * 4)
            return b
        }
        nav = sort == .room ? try Data(contentsOf: folder.appendingPathComponent("nav.bin")) : Data()
        let floor = nav.count
        guard (file.nav ?? []).allSatisfy({ $0.at + $0.w * $0.h <= floor }) else { throw PackFault.damaged(name) }
        let m = file.meta
        guard sort == .thing || (1...3).contains(m.layers.count), (1...6).contains(m.probes.count) else { throw PackFault.damaged(name) }

        var names = [""]
        for k in m.nodes.keys.sorted() where !names.contains(k) { names.append(k) }
        for p in file.parts where !names.contains(p.node) { names.append(p.node) }
        nodeNames = names
        let index = Dictionary(uniqueKeysWithValues: names.enumerated().map { ($1, $0) })
        nodeIndex = index
        nodes = Array(repeating: NodeU(), count: names.count)
        levels = sort == .thing ? [1] : m.layers.map { _ in 1 }

        func layer(_ n: String?) -> Float { Float(n.flatMap { m.layers.firstIndex(of: $0) } ?? 0) }
        func rgb(_ a: [Float]?) -> V3 { a.map { V3($0[0], $0[1], $0[2]) } ?? V3(repeating: 1) }
        var made: [Paint] = [], at: [String: Int] = [:]
        for (n, q) in file.mats.sorted(by: { $0.key < $1.key }) {
            var u = MatU()
            u.color = V4(rgb(q.color), 0.5)
            let r = q.rough ?? [0.5, 0.5]
            u.rough = V4(r[0], r[1], q.metal ?? 0, q.normal ?? 1)
            var look = Look.solid
            switch q.kind {
            case "glow", "film":        // film: light thrown on a wall, there only while it runs
                look = q.kind == "film" ? .film : .glow
                u.more = V4(1, 0, 0, q.dynamic == nil ? 0 : 1)
                u.emit.w = layer(q.layer)
            case "road":
                look = .road
                u.more = V4(Float(Self.styles.firstIndex(of: q.style ?? "tar") ?? 0), 0, 0, 0)
            case "rooms": look = .rooms
            case "glass":
                look = .glass
                u.more = V4(q.dirt ?? 0, q.rain == true ? 1 : 0, 0, 0)
            default:
                look = q.kind == "cut" ? .cut : .solid
                u.more = V4(q.coat ?? 0, q.sheen ?? 0, q.mirror ?? 0, q.metalmap == true ? 1 : 0)
                if let e = q.emit, case .number(let power)? = e.first {
                    u.emit = V4(power, power, power, 0)
                    if e.count > 1, case .text(let l) = e[1] { u.emit.w = layer(l) }
                }
            }
            if n == "Body paint" { u.emit.w = -2 }
            at[n] = made.count
            made.append(Paint(look: look, u: u, color: try q.c.map(shelf.texture) ?? shelf.white, shape: try q.s.map(shelf.texture) ?? shelf.even, dynamic: q.dynamic, thins: q.thins == true, sways: sort != .tile ? 0 : n == "Hill turf" ? 1 : n == "Street leaves" || n == "Hill cards" ? 2 : n == "Street sheeting" || n == "Net" ? 3 : n == "Festoon bulb" ? 4 : 0))      // 1 grass, 2 leaves: roomVertex
        }
        paints = made
        pieces = file.parts.prefix(less?.parts ?? file.parts.count).enumerated().compactMap { i, p in at[p.mat].map { Piece(node: index[p.node]!, paint: $0, first: p.first, count: p.count, lo: p.lo, hi: p.hi, reach: p.reach ?? 0, id: i) } }
            .sorted { (made[$0.paint].look == .cut ? 1 : 0, $0.paint, $0.node) < (made[$1.paint].look == .cut ? 1 : 0, $1.paint, $1.node) }

        if sort == .room {
            light = try m.layers.map { try shelf.texture("\(place)/light-\($0).ktx") }
            way = try m.layers.map { try shelf.texture("\(place)/way-\($0).ktx") }
            film = try shelf.film(folder.appendingPathComponent("film.lut"))
            var pans: [MTLTexture] = []
            for i in m.probes.indices { for l in m.layers { pans.append(try shelf.texture("\(place)/probe-\(i)-\(l).ktx")) } }
            probes = maker.make(pans, size: Self.probeSize, mips: Self.probeMips)
        } else {
            light = [try shelf.texture("\(place)/light.ktx")]
            way = [try shelf.texture("\(place)/way.ktx")]
            film = nil
            probes = sort == .tile ? maker.make(try m.probes.indices.map { try shelf.texture("\(place)/probe-\($0).ktx") }, size: 128, mips: Self.probeMips) : nil
        }
        vary = try shelf.texture("\(place)/vary.ktx")
        sight = sort == .tile ? Sight(folder.appendingPathComponent("see.bin"), count: file.parts.count, sum: file.parts.reduce(0) { $0 + $1.count } / 3) : nil

        if sort == .thing { thinOut() }
        constants.air = V4(m.air, m.haze)
        constants.info = V4(Float(m.probes.count), Float(Self.probeMips - 1), Float(light.count), 0)
        func fill(_ t: inout (V4, V4, V4, V4, V4, V4), _ f: (RoomFile.Probe) -> V3) {
            withUnsafeMutableBytes(of: &t) { let b = $0.bindMemory(to: V4.self); for (i, p) in m.probes.enumerated() { b[i] = V4(f(p), 0) } }
        }
        fill(&constants.at) { $0.at }
        fill(&constants.lo) { $0.lo }
        fill(&constants.hi) { $0.hi }
    }

    /// Something that came out of a block: it wears the block's paints, but the light baked into the block is not its own any more. Its lamps burn as long as the city says so.
    init(_ r: Room, bare white: MTLTexture, mesh: MTLBuffer, vertices: Int, pieces: [Piece]) {
        (file, name, sort, way, vary, probes, film, nav, sight) = (r.file, r.name, .thing, [], r.vary, nil, nil, Data(), nil)
        // Only the pictures it wears itself: with the rest it would keep a whole block in memory that has long been left behind. Without pieces they come later (Shards.swift), and it keeps all.
        let worn = Set(pieces.map(\.paint))
        paints = r.paints.enumerated().map { i, p in var p = p; if p.look == .glow { p.u.emit.w = 1 }; if !pieces.isEmpty, !worn.contains(i) { (p.color, p.shape) = (white, white) }; return p }
        light = [white]
        (nodeNames, nodeIndex) = (["", "stub", "fall"], ["": 0, "stub": 1, "fall": 2])
        (self.mesh, self.vertices, self.pieces) = (mesh, vertices, pieces)
        (nodes, levels, constants, gone) = (Array(repeating: NodeU(), count: 3), [1], r.constants, nil)
    }

    /// The same thing with another mesh: Bent.swift.
    init(_ r: Room, mesh: MTLBuffer, vertices: Int, pieces: [Piece], more names: [String] = [], gone: MTLBuffer? = nil) {
        self.gone = gone
        (file, name, sort, paints, light, way, vary, probes, film, nav, sight) = (r.file, r.name, r.sort, r.paints, r.light, r.way, r.vary, r.probes, r.film, r.nav, r.sight)
        nodeNames = r.nodeNames + names
        nodeIndex = Dictionary(uniqueKeysWithValues: nodeNames.enumerated().map { ($1, $0) })
        (self.mesh, self.vertices, self.pieces) = (mesh, vertices, pieces)
        (nodes, levels, constants) = (r.nodes + names.map { _ in NodeU() }, r.levels, r.constants)
        // Its points stand where they stood in the list, only elsewhere in space: the lighter versions still fit.
        if gone != nil { lite = r.lite.map { ($0.list, $0.pieces.map { p in var p = p; p.id = 0; p.lo -= V3(repeating: 0.6); p.hi += V3(repeating: 0.6); return p }) } }
    }

    /// Makes the lighter versions. Slow, so not while a picture is waiting.
    func thinOut() {
        let nv = vertices, p = mesh.contents()
        let at = (0..<nv).map { i in p.loadUnaligned(fromByteOffset: i * 28, as: MTLPackedFloat3.self) }.map { V3($0.x, $0.y, $0.z) }
        let up = (0..<nv).map { i in p.loadUnaligned(fromByteOffset: i * 28 + 12, as: SIMD4<Int8>.self) }.map { V3(Float($0.x), Float($0.y), Float($0.z)) }
        let all = (p + nv * 28).assumingMemoryBound(to: UInt32.self)
        let lists = pieces.map { Array(UnsafeBufferPointer(start: all + $0.first, count: $0.count)) }
        lite = [Float(0.022), 0.06].map { cell in
            var flat: [UInt32] = [], q: [Piece] = []
            for (was, l) in zip(pieces, Thin.out(at, up, lists, cell: cell)) where !l.isEmpty { var n = was; n.first = flat.count; n.count = l.count; q.append(n); flat += l }
            return (flat.withUnsafeBytes { mesh.device.makeBuffer(bytes: $0.baseAddress!, length: max(4, $0.count), options: .storageModeShared)! }, q)
        }
    }

    /// Its points and triangles with more behind them, in one place for this room and for the one that folds: the old ones first, so that its own pieces still fit.
    func share(_ m: MTLBuffer, _ count: Int) { mesh = m; vertices = count }

    var uniforms: RoomU {
        var u = constants
        for (i, l) in levels.enumerated() { u.level[i] = i == 0 ? l * still : l }
        u.spill = spill
        return u
    }

    /// Turn a door round its hinge, slide a drawer, or put a thing in the hand.
    /// Light a part gets from somewhere its own room knows nothing about: a door standing open into the next one.
    func spill(_ node: String, _ c: V3) {
        guard let i = nodeIndex[node] else { return }
        nodes[i].held = V4(nodes[i].held.x, c.x, c.y, c.z)
    }
    func set(_ node: String, _ m: float4x4, held: Bool = false) {
        guard let i = nodeIndex[node] else { return }
        nodes[i] = NodeU(m: m, held: V4(held ? 1 : 0, nodes[i].held.y, nodes[i].held.z, nodes[i].held.w))
    }
    func show(_ node: String, _ on: Bool) {
        guard let i = nodeIndex[node] else { return }
        if on { hidden.remove(i) } else { hidden.insert(i) }
    }
    func bounds(of node: String) -> (lo: V3, hi: V3)? {
        guard let i = nodeIndex[node] else { return nil }
        let p = pieces.filter { $0.node == i }
        guard let f = p.first else { return nil }
        return p.dropFirst().reduce((f.lo, f.hi)) { (simd_min($0.0, $1.lo), simd_max($0.1, $1.hi)) }
    }
}

/// Turns round-the-room pictures into cubes that go from sharp to soft.
final class ProbeMaker {
    private let device: MTLDevice, queue: MTLCommandQueue, unroll: MTLComputePipelineState, soften: MTLComputePipelineState

    init(device: MTLDevice, queue: MTLCommandQueue, library: MTLLibrary) throws {
        self.device = device
        self.queue = queue
        unroll = try device.makeComputePipelineState(function: library.makeFunction(name: "unroll")!)
        soften = try device.makeComputePipelineState(function: library.makeFunction(name: "soften")!)
    }

    func make(_ pans: [MTLTexture], size: Int, mips: Int) -> MTLTexture {
        let d = MTLTextureDescriptor()
        d.textureType = .typeCubeArray
        d.pixelFormat = .rg11b10Float
        (d.width, d.height, d.arrayLength, d.mipmapLevelCount) = (size, size, pans.count, mips)
        d.usage = [.shaderRead, .shaderWrite, .pixelFormatView]
        d.storageMode = .private
        let out = device.makeTexture(descriptor: d)!
        let t = MTLTextureDescriptor.textureCubeDescriptor(pixelFormat: .rg11b10Float, size: size, mipmapped: true)
        t.usage = [.shaderRead, .shaderWrite, .renderTarget, .pixelFormatView]
        t.storageMode = .private
        let cube = device.makeTexture(descriptor: t)!
        let faces = cube.makeTextureView(pixelFormat: .rg11b10Float, textureType: .type2DArray, levels: 0..<1, slices: 0..<6)!
        let levels = (0..<mips).map { out.makeTextureView(pixelFormat: .rg11b10Float, textureType: .type2DArray, levels: $0..<$0 + 1, slices: 0..<pans.count * 6)! }
        struct Soft { var base: UInt32, mip: UInt32, mips: UInt32, size: Float }
        for (k, pan) in pans.enumerated() {
            let c = queue.makeCommandBuffer()!
            var e = c.makeComputeCommandEncoder()!
            e.setComputePipelineState(unroll)
            e.setTexture(pan, index: 0)
            e.setTexture(faces, index: 1)
            e.dispatchThreads(MTLSize(width: size, height: size, depth: 6), threadsPerThreadgroup: MTLSize(width: 8, height: 8, depth: 1))
            e.endEncoding()
            let b = c.makeBlitCommandEncoder()!
            b.generateMipmaps(for: cube)
            b.endEncoding()
            e = c.makeComputeCommandEncoder()!
            e.setComputePipelineState(soften)
            e.setTexture(cube, index: 0)
            for m in 0..<mips {
                var s = Soft(base: UInt32(k * 6), mip: UInt32(m), mips: UInt32(mips), size: Float(size))
                e.setBytes(&s, length: MemoryLayout<Soft>.stride, index: 0)
                e.setTexture(levels[m], index: 1)
                e.dispatchThreads(MTLSize(width: size >> m, height: size >> m, depth: 6), threadsPerThreadgroup: MTLSize(width: 8, height: 8, depth: 1))
            }
            e.endEncoding()
            c.commit()
            if k == pans.count - 1 { c.waitUntilCompleted() }
        }
        return out
    }
}
