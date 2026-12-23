import Foundation
import Metal
import MetalKit
import simd

/// One animal as it is held this frame. Whoever moves it (city/LifeGulls.swift, city/LifeCats.swift) fills it in; Life only draws.
struct Beast {
    var kind: String                         // "gull", "cat"
    var stand: float4x4                      // where it is: its own space, the ground at 0, looking along -Y
    var turns: [simd_quatf], places: [V3]    // every bone, in its own space
    var spread = false                       // a bird with its wings out
    var tint = V3(repeating: 1), young: Float = 0
    var pupil: Float = 0.6, lids: Float = 0, sky: Float = 1, wet: Float = 0, inner: Float = 0
    var coat = 0, ground: Float = 0
    var id = -1, seen = true                 // which one it is, and whether it is in the picture: Life changes its level only when nobody sees it, or slowly
    var sits: Float = 0, lies: Float = 0     // how far it is in the poses its skin was laid on again for
}

/// Joints of an animal: names, who hangs on whom, and where.
struct Joints {
    let names: [String], parent: [Int], at: [V3]; private let find: [String: Int]
    init(names: [String], parent: [Int], at: [V3]) { (self.names, self.parent, self.at) = (names, parent, at); find = Dictionary(uniqueKeysWithValues: names.enumerated().map { ($1, $0) }) }
    subscript(_ n: String) -> Int { find[n]! }
    /// turn: each bone's own, in the frame of the one it hangs on
    func pose(_ turn: [simd_quatf], root: V3 = .zero) -> ([simd_quatf], [V3]) {
        var q = turn, p = at
        for i in names.indices { let k = parent[i]; if k < 0 { p[i] = at[i] + root } else { q[i] = q[k] * turn[i]; p[i] = p[k] + q[k].act(at[i] - at[k]) } }
        return (q, p)
    }
}

final class Life {
    /// 3 everything, 2 fewer hairs, 1 no coat of hair and only near by, 0 nothing. Effort.life and Means.
    var level = 3
    /// For measuring only: a new level holds from the next picture on.
    var sudden = false
    private struct Grade { var now: Float, since: Float, last: Float, want: Float }
    private var grades: [Int: Grade] = [:]
    /// For the test drive: what every animal is drawn with now.
    var told: String { shown.isEmpty ? "nothing drawn" : "" + beasts.map { String(format: "%d%@:%.2f", $0.id, $0.seen ? "" : "(unseen)", grades[$0.id]?.now ?? -1) }.joined(separator: " ") }
    /// The level an animal is drawn with, 0...3 and between. Out of the picture or beyond 12 m it follows at once. In view it waits 5 s, then the coat thins out over 3 s; the animal itself never goes while somebody looks at it.
    private func grade(_ b: Beast, _ far: Float, _ t: Float) -> Float {
        let want = Float(level); guard b.id >= 0, !sudden else { return want }
        guard var g = grades[b.id], t >= g.last, t - g.last < 1 else { grades[b.id] = Grade(now: want, since: t, last: t, want: want); return want }
        let dt = t - g.last; g.last = t
        if g.want != want { g.want = want; g.since = t }
        if g.now == want { } else if !b.seen { g.now = want } else if far > 12 { g.now = max(want, min(1, g.now)) }
        else if t - g.since > 5 { let to = max(want, min(1, g.now)); g.now += simd_clamp(to - g.now, -dt * 0.6, dt * 0.6) }
        grades[b.id] = g; return g.now
    }
    private(set) var beasts: [Beast] = [], marks: [RoadMark] = []
    private struct File: Decodable { let bones: [String], parent: [Int], at: [[Float]], levels: [[String: [Int]]], points: Int, indices: Int, sheet: Float?, poses: [String]?, head: Float? }
    private final class Kind {
        let bones: Joints, file: File, data: MTLBuffer, points: Int, triangles: Int; var coats: [MTLTexture] = []; let skull: Set<Int>
        init(_ b: Joints, _ f: File, _ d: MTLBuffer, _ p: Int, _ t: Int) { (bones, file, data, points, triangles) = (b, f, d, p, t); skull = f.head == nil ? [] : Set(["head", "jaw", "ear.l", "ear.r", "eye.l", "eye.r"].map { b[$0] }) }
        /// Where the corrections of a pose begin; an animal without any never reads them.
        func fix(_ k: Int) -> Int { (file.poses?.count ?? 0) > k ? triangles + file.indices * 4 + k * file.points * 12 : 0 }
    }
    private struct Now { var at = V4(), lamp = (V4(), V4(), V4(), V4()), info = V4(), tint = V4(), eye = V4(), fur = V4(), pose = V4() }
    private struct Part { var mirror: UInt32, layers: UInt32, a: UInt32 = 0, b: UInt32 = 0 }
    private struct Shown { let kind: Kind, at: Int, bones: Int, far: Float, layers: Int, level: Int, spread: Bool, coat: Int, room: Room, locks: Bool }
    private var kinds: [String: Kind] = [:], states: [String: MTLRenderPipelineState] = [:], shown: [Shown] = [], memory: [MTLBuffer] = [], turn = 0
    private let device: MTLDevice, blank: MTLTexture, lock = NSLock()
    private static let room = 1 << 18
    /// Triangles drawn in the last picture, for measuring.
    private(set) var drawn = 0

    init?(device: MTLDevice, library: MTLLibrary, folder: URL, hdr: MTLPixelFormat, samples: Int) {
        self.device = device
        guard FileManager.default.fileExists(atPath: folder.appendingPathComponent("cat.beast").path) else { return nil }
        let t = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .rgba8Unorm, width: 1, height: 1, mipmapped: false); guard let b = device.makeTexture(descriptor: t) else { return nil }; blank = b; var grey: UInt32 = 0xFF808080; b.replace(region: MTLRegionMake2D(0, 0, 1, 1), mipmapLevel: 0, withBytes: &grey, bytesPerRow: 4)
        for _ in 0..<3 { guard let m = device.makeBuffer(length: Self.room, options: .storageModeShared) else { return nil }; memory.append(m) }
        for (tag, n) in [("", samples), ("-mirror", 2)] {
            for (name, v, f) in [("skin", "lifeVertex", "lifeFragment"), ("fur", "lifeFurVertex", "lifeFurFragment")] {
                let d = MTLRenderPipelineDescriptor(); d.label = "life " + name + tag; d.vertexFunction = library.makeFunction(name: v); d.fragmentFunction = library.makeFunction(name: f); d.rasterSampleCount = n; d.colorAttachments[0].pixelFormat = hdr; d.depthAttachmentPixelFormat = .depth32Float
                guard d.vertexFunction != nil, d.fragmentFunction != nil, let s = try? device.makeRenderPipelineState(descriptor: d) else { return nil }; states[name + tag] = s
            }
        }
        let d = MTLRenderPipelineDescriptor(); d.vertexFunction = library.makeFunction(name: "lifeDark"); d.depthAttachmentPixelFormat = .depth32Float; states["dark"] = try? device.makeRenderPipelineState(descriptor: d)
        DispatchQueue.global(qos: .utility).async { [weak self] in                  // read off the main thread; until they are there nothing is drawn
            let load = MTKTextureLoader(device: device)
            for name in ["gull", "cat"] {
                guard let k = Self.read(folder.appendingPathComponent(name + ".beast"), device) else { continue }
                if name == "cat" { k.coats = ["tabby", "ginger"].compactMap { try? load.newTexture(URL: folder.appendingPathComponent("coat-\($0).png"), options: [.SRGB: false, .generateMipmaps: true, .origin: MTKTextureLoader.Origin.flippedVertically, .textureStorageMode: MTLStorageMode.private.rawValue]) }; if k.coats.count < 2 { continue } }
                guard let self else { return }; self.lock.lock(); self.kinds[name] = k; self.lock.unlock()
            }
        }
    }
    private static func read(_ url: URL, _ device: MTLDevice) -> Kind? {
        guard let d = try? Data(contentsOf: url), d.count > 8, d.prefix(4) == Data("BEST".utf8) else { return nil }
        let n = d.withUnsafeBytes { Int($0.loadUnaligned(fromByteOffset: 4, as: UInt32.self)) }; guard d.count >= 8 + n, let f = try? JSONDecoder().decode(File.self, from: d[8..<8 + n]), d.count == 8 + n + f.points * 32 + f.indices * 4 + (f.poses?.count ?? 0) * f.points * 12 else { return nil }
        guard let b = d.withUnsafeBytes({ device.makeBuffer(bytes: $0.baseAddress! + 8 + n, length: d.count - 8 - n, options: .storageModeShared) }) else { return nil }
        return Kind(Joints(names: f.bones, parent: f.parent, at: f.at.map { V3($0[0], $0[1], $0[2]) }), f, b, 0, f.points * 32)
    }
    private func kind(_ n: String) -> Kind? { lock.lock(); defer { lock.unlock() }; return kinds[n] }
    func bones(_ n: String) -> Joints? { kind(n)?.bones }
    var bytes: Int { lock.lock(); defer { lock.unlock() }; return memory.reduce(0) { $0 + $1.allocatedSize } + kinds.values.reduce(0) { $0 + $1.data.allocatedSize + $1.coats.reduce(0) { $0 + $1.allocatedSize } } }

    /// pixel: one pixel at a metre. spots: where reflections were taken.
    func prepare(_ all: [Beast], lamps: [V4], eye: V3, time: Float, pixel: Float, spots: [(Room, Int, V3)]) {
        turn = (turn + 1) % memory.count; shown = []; marks = []; drawn = 0; beasts = []; guard level > 0 || !sudden else { return }; if grades.count > 60 { grades = grades.filter { time - $0.value.last < 5 } }
        var used = 0; let base = memory[turn].contents()
        for b in all {
            let at = b.stand.columns.3.xyz, far = max(0.25, simd_distance(at + V3(0, 0, 0.2), eye)), cat = b.kind == "cat"
            guard far < (cat ? 60 : 220), case let g = grade(b, far, time), g > 0.01, far < (g > 1 || cat ? 220 : b.seen ? 130 : 90), let k = kind(b.kind), b.turns.count == k.bones.names.count, let spot = spots.min(by: { simd_distance_squared($0.2, at) < simd_distance_squared($1.2, at) }) else { continue }
            let own = (MemoryLayout<Now>.stride + 255) & ~255, need = own + b.turns.count * 48; guard used + need <= Self.room else { break }
            var u = Now(), near = lamps.map { (simd_distance_squared($0.xyz, at), $0) }.filter { $0.0 < 900 }.sorted { $0.0 < $1.0 }.prefix(4).map { $0.1 }; while near.count < 4 { near.append(V4(0, 0, -1e4, 0)) }
            u.at = V4(at, b.ground); u.lamp = (near[0], near[1], near[2], near[3]); u.info = V4(time, b.wet, b.sky, Float(spot.1)); u.tint = V4(b.tint, b.young); u.eye = V4(b.pupil, b.lids, simd_clamp(3 - g, 0, 1), b.inner)
            let rich: Float = far < 1.3 ? 12 : far < 2.4 ? 9 : far < 4 ? 6 : far < 7 ? 3 : 0, poor: Float = far < 2 ? 6 : far < 5 ? 3 : 0, layers = !cat || g <= 1.02 ? 0 : Int(simd_mix(poor, rich, simd_clamp(g - 2, 0, 1)).rounded(.up)); beasts.append(b); u.fur = V4(k.file.sheet ?? 0, Float(layers), pixel, simd_clamp(g - 1, 0, 1)); u.pose = V4(b.sits, b.lies, 0, 0)
            (base + used).copyMemory(from: &u, byteCount: MemoryLayout<Now>.stride)
            let rows = (base + used + own).bindMemory(to: V4.self, capacity: b.turns.count * 3), S = float3x3(b.stand.columns.0.xyz, b.stand.columns.1.xyz, b.stand.columns.2.xyz)
            let large = k.file.head ?? 1, neck = k.skull.isEmpty ? V3() : b.places[k.bones["head"]]          // the head, larger about its own joint: life/cat.py HEAD
            for i in b.turns.indices { let skull = k.skull.contains(i), m = S * float3x3(b.turns[i]) * (skull ? large : 1), t = S * (skull ? neck + (b.places[i] - neck) * large : b.places[i]) + at - m * k.bones.at[i]; for j in 0..<3 { rows[i * 3 + j] = V4(m.columns.0[j], m.columns.1[j], m.columns.2[j], t[j]) } }
            shown.append(Shown(kind: k, at: used, bones: used + own, far: far, layers: layers, level: cat ? (far < 4 ? 0 : far < 12 ? 1 : 2) : far < 7 ? 0 : 1, spread: b.spread, coat: b.coat, room: spot.0, locks: g > 2.02)); used = (used + need + 255) & ~255
        }
    }
    /// A dark spot on the ground under a foot or a belly. dark: 0...1
    func shade(_ m: RoadMark) { marks.append(m) }

    private func pieces(_ s: Shown, _ level: Int) -> [[Int]] {
        let l = s.kind.file.levels[min(level, s.kind.file.levels.count - 1)]; return [l["always"], l[s.spread ? "spread" : "shut"], l["skin"], l["eyes"], s.far < 3 ? l["whiskers"] : nil, s.locks && s.layers > 3 ? l["locks"] : nil].compactMap { $0 }
    }
    func shadows(_ e: MTLRenderCommandEncoder, _ m: float4x4) {
        guard !shown.isEmpty, let s = states["dark"] else { return }; e.setRenderPipelineState(s); var m = m; e.setVertexBytes(&m, length: 64, index: 2)
        for s in shown where s.far < 30 { e.setVertexBuffer(s.kind.data, offset: 0, index: 0); e.setVertexBuffer(memory[turn], offset: s.bones, index: 3); e.setVertexBuffer(memory[turn], offset: s.at, index: 4); e.setVertexBuffer(s.kind.data, offset: s.kind.fix(0), index: 20); e.setVertexBuffer(s.kind.data, offset: s.kind.fix(1), index: 21); for p in pieces(s, max(1, s.level)) { e.drawIndexedPrimitives(type: .triangle, indexCount: p[1], indexType: .uint32, indexBuffer: s.kind.data, indexBufferOffset: s.kind.triangles + p[0] * 4) } }
    }
    /// shadow, air: the torch's shadow and the light of the streets; the hair is lit point by point.
    func draw(_ e: MTLRenderCommandEncoder, mirrored: Bool, shadow: MTLTexture?, air: MTLTexture?) {
        let tag = mirrored ? "-mirror" : ""; guard !shown.isEmpty, let skin = states["skin" + tag], let fur = states["fur" + tag] else { return }
        e.setVertexTexture(shadow, index: 11); e.setVertexTexture(air, index: 14)
        for s in shown where !mirrored || s.far < 25 {
            var r = s.room.uniforms, q = Part(mirror: mirrored ? 1 : 0, layers: mirrored ? 0 : UInt32(s.layers)); let data = s.kind.data
            e.setVertexBuffer(data, offset: 0, index: 0); e.setVertexBuffer(memory[turn], offset: s.bones, index: 3); e.setVertexBuffer(memory[turn], offset: s.at, index: 4); e.setVertexBuffer(data, offset: s.kind.fix(0), index: 20); e.setVertexBuffer(data, offset: s.kind.fix(1), index: 21); e.setFragmentBuffer(memory[turn], offset: s.at, index: 4)
            e.setVertexBytes(&q, length: 16, index: 5); e.setFragmentBytes(&q, length: 16, index: 5); e.setFragmentBytes(&r, length: MemoryLayout<RoomU>.stride, index: 2); e.setFragmentTexture(s.room.probes, index: 9); e.setFragmentTexture(s.coat < s.kind.coats.count ? s.kind.coats[s.coat] : blank, index: 0)
            let level = mirrored ? max(1, s.level) : s.level
            if !mirrored, s.layers > 0, let p = s.kind.file.levels[min(level, 2)]["skin"] { e.setRenderPipelineState(fur); e.drawIndexedPrimitives(type: .triangle, indexCount: p[1], indexType: .uint32, indexBuffer: data, indexBufferOffset: s.kind.triangles + p[0] * 4, instanceCount: s.layers); drawn += p[1] / 3 * s.layers }
            e.setRenderPipelineState(skin)
            for p in pieces(s, level) { e.drawIndexedPrimitives(type: .triangle, indexCount: p[1], indexType: .uint32, indexBuffer: data, indexBufferOffset: s.kind.triangles + p[0] * 4); drawn += p[1] / 3 }
        }
    }
}
