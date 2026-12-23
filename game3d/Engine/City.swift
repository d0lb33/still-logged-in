import Foundation
import Metal
import QuartzCore
import simd

/// What packs/city/city.json tells the renderer. The game reads the rest of it as CityPlan.
struct CityFile: Decodable {
    struct Block: Decodable { var name: String, box: [Float] }
    struct Post: Decodable { var at: V3, yaw: Float, kind: String }
    struct Signal: Decodable { var at: V3, face: SIMD2<Float>, road: String, node: Int, step: Float, r: Float }
    struct Loose: Decodable { var kind: String, at: V3, yaw: Float }
    var blocks: [Block], tiles: [String], posts: [Post], signals: [Signal], loose: [Loose], bounds: [Float]
}

/// Mirrors the structs in City.metal.
struct CityU {
    var air = V4(), wind = V4(0, 0, 0, 1), info = V4(), map = V4()
    var lamp: (V4, V4, V4, V4, V4, V4, V4, V4, V4, V4, V4, V4, V4, V4, V4, V4) = (.zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero)
}
struct ThingU { var paint = V4(), level = V4(), probe = V4(), lamp = SIMD4<UInt32>() }
struct WiperU { var a = V4(), b = V4(), swept = V4(0, 0, -100, 0) }
struct RoadMark { var m: float4x4, color: V4 }
struct Flare { var at: V4, color: V4 }

/// Something that moves about the city this frame.
struct Body {
    var thing: String
    var m: float4x4
    var pose: [String: float4x4] = [:]      // how its parts are turned, in its own space
    var paint: V3? = nil
    var lamps: Float = 0, brake: Float = 0, blink: Float = 0
    var inner: Float = 0                     // light of its own inside
    var rain: Float = 0                      // drops standing on it: only worth it for the player's car
    var wiper: WiperU? = nil
    var casts = true                         // stands in the headlamps' way
    var gone = V3()                          // how far a crash has moved its windscreen
    var own: Room? = nil                     // no thing of the city's list: something that came out of a block
    var bent: Bent? = nil, harm: Harm? = nil // after a crash: the mesh that folds, and what is left of the car
}

/// Somebody on the pavement.
/// yaw: anticlockwise, for a figure that is modelled looking along -Y.
struct Folk { var figure: Int, at: V3, yaw: Float, walked: Float, still: Float, time: Float }
private struct FolkU { var at: V4, frame: V4, lamp: SIMD4<UInt32> }
private struct Person { let buffer: MTLBuffer, points: Int, triangles: Int, stride: Float, look: Int, mesh: Int, lite: [(MTLBuffer, Int)] }

/// The open city: blocks that come and go as you near them, the far ones, the sea, the lamps and the weather, and whatever moves.
final class City {
    let file: CityFile
    let film: MTLTexture
    private var fan: MTLBuffer?                 // the sea's points when it runs high
    var bodies: [Body] = [], folk: [Folk] = []
    private var spills: [MTLTexture] = []
    var marks: [RoadMark] = [], flares: [Flare] = []
    var wind = V4(0, 0, 0, 1)                // how the lens moves; w = how much of the rain reaches it
    var inCar = false
    private(set) var jules: Jules?           // drawn in full: Jules.swift. Nil keeps the old figure
    private(set) var life: Life?; var beasts: [Beast] = []          // gulls and cats: Life.swift
    let windows = Windows()                                       // lamps and people in the houses: Windows.swift
    private(set) var cabin: Cabin?           // the inside of the player's car, and its mirrors
    var ground: Float = 0                    // height of the road under the lens
    /// 0 red, 1 amber, 2 green for one signal.
    var signal: ((CityFile.Signal, Float) -> Int)?
    /// The water on the car's windows and what the wipers do to it. Nil, and the glass dry, when the library has no Glass in it.
    let glass: Glass?
    /// Distance at which a block is drawn in full, and at which it is let go.
    var reach: Float = 75, keep: Float = 105

    /// A block has just come (again).
    var onBlock: ((String, Room) -> Void)?
    let dark: Dark
    /// Signals whose head hangs no more, and street lamps that are out: numbers in the city's own lists.
    var blindSignals: Set<Int> = []
    let shelf: Shelf; private let maker: ProbeMaker, device: MTLDevice
    private(set) var tiles: [String: Room] = [:]
    private var asked: Set<String> = []
    /// Who sits beside the driver, near enough to talk to; nil when the seat is empty. seat: the middle between the eyes, in the car.
    /// He stands in the street instead: which figure, and where its chest carries the head.
    var standing: (thing: String, chest: float4x4)?
    var stands: Bool { standing.map { s in cast.contains { $0.body.thing == s.thing } } ?? false }
    var beside: FaceModel?, seat = V3(-0.36, 0.19, 1.18)
    /// Arms and hands of whoever sits there. Made when his body is there and has moves.json beside it; nil, and he sits as he was made, otherwise. Limbs.swift
    private(set) var limbs: Limbs?
    /// 0: his hands stay in his lap. 1: every picture. 2: every second one, for a phone that is warm.
    var limbsEvery = 1
    private var limbTurn = 0, limbLess = false; private let bones: MTLLibrary
    private func moveLimbs(_ c: MTLCommandBuffer) {
        guard let him = things["sam_seat"] else { limbs = nil; limbLess = false; return }
        guard limbsEvery > 0 else { him.moved = nil; limbs = nil; limbLess = false; return }
        if limbs == nil, !limbLess { limbs = Limbs(folder: shelf.folder.appendingPathComponent("things/sam_seat"), room: him, library: bones); limbLess = limbs == nil }
        limbTurn += 1
        if let limbs, cast.contains(where: { $0.room === him }), limbTurn % limbsEvery == 0 || him.moved == nil { limbs.write(c) }
    }
    private var afoot = false, company = false, bowed = false
    private let loader = DispatchQueue(label: "city.blocks", qos: .userInitiated)
    private var arrived: [(String, Room?)] = []
    private let lock = NSLock()
    private struct Far { let mesh: MTLBuffer, vertices: Int, indices: Int, picture: MTLTexture, lo: V3, hi: V3 }
    private var far: [String: Far] = [:]
    private(set) var things: [String: Room] = [:]
    private var states: [String: MTLRenderPipelineState] = [:]
    /// The weather: Rain.swift.
    private(set) var rain: Rain!
    private(set) var touched: [V4] = []
    private var air: MTLTexture!, hill: MTLTexture!, edge: MTLTexture!, roof: MTLTexture!, over: [Float16] = [], rise: [Float16] = []
    private var wet: [String: MTLTexture] = [:]
    private var u = CityU()
    private var drops = 12000
    private var memory: [MTLBuffer] = [], turn = 0, used = 0
    private var order: [(String, Float)] = []
    private var posts: [V4] = []
    private var people: [Person] = [], crowd: [(Person, Int, Int, Int)] = []      // who, how many, where their places start, how light a version

    init(shelf: Shelf, maker: ProbeMaker, library: MTLLibrary, hdr: MTLPixelFormat, samples: Int, street: URL) throws {
        (self.shelf, self.maker, device) = (shelf, maker, shelf.device)
        let folder = shelf.folder
        file = try JSONDecoder().decode(CityFile.self, from: Data(contentsOf: folder.appendingPathComponent("city.json")))
        film = try shelf.film(folder.appendingPathComponent("film.lut"))
        bones = library
        glass = Glass(device: device, library: library, hdr: hdr)
        dark = Dark(device)
        for _ in 0..<3 { memory.append(device.makeBuffer(length: 1 << 20, options: .storageModeShared)!) }
        // the wet street of the approved picture lends its stone, its puddles and its sky
        let old = Shelf(device: device, queue: shelf.queue, folder: street)
        for k in ["water", "tar-color", "tar-shape", "slab-color", "slab-shape", "sky"] { wet[k] = try old.texture("\(k).ktx") }

        func state(_ name: String, _ v: String, _ f: String, samples: Int, blend: String? = nil, cut: Bool = false) throws {
            let d = MTLRenderPipelineDescriptor()
            d.label = name
            d.vertexFunction = library.makeFunction(name: v)
            let k = MTLFunctionConstantValues()
            var bent = v == "bentVertex"
            k.setConstantValue(&bent, type: .bool, index: 5)
            var dead = name.contains("-dark")
            k.setConstantValue(&dead, type: .bool, index: 6)
            var whole = name.hasPrefix("whole-")
            k.setConstantValue(&whole, type: .bool, index: 7)
            d.fragmentFunction = f.hasPrefix("thing") || f == "roadFragment" ? try library.makeFunction(name: f, constantValues: k) : library.makeFunction(name: f)
            d.rasterSampleCount = samples
            d.depthAttachmentPixelFormat = .depth32Float
            let c = d.colorAttachments[0]!
            c.pixelFormat = hdr
            if let blend {
                c.isBlendingEnabled = true
                (c.sourceRGBBlendFactor, c.destinationRGBBlendFactor) = (.one, blend == "add" ? .one : .oneMinusSourceAlpha)
            }
            states[name] = try device.makeRenderPipelineState(descriptor: d)
        }
        for (tag, n) in [("", samples), ("-mirror", 2)] {
            try state("rooms" + tag, "roomVertex", "roomsFragment", samples: n)
            try state("far" + tag, "farVertex", "farFragment", samples: n)
            try state("thing" + tag, "roomVertex", "thingFragment", samples: n)
            try state("whole-thing" + tag, "roomVertex", "thingFragment", samples: n)
            try state("glow" + tag, "roomVertex", "thingGlowFragment", samples: n)
            try state("bent-thing" + tag, "bentVertex", "thingFragment", samples: n)
            try state("bent-glow" + tag, "bentVertex", "thingGlowFragment", samples: n)
            try state("sky" + tag, "citySkyVertex", "citySkyFragment", samples: n)
            try state("flare" + tag, "flareVertex", "flareFragment", samples: n, blend: "add")
        }
        for (tag, n) in [("", samples), ("-mirror", 2)] { try state("folk" + tag, "folkVertex", "folkFragment", samples: n) }
        do {
            let d = MTLRenderPipelineDescriptor()
            d.vertexFunction = library.makeFunction(name: "folkShadowVertex")
            d.depthAttachmentPixelFormat = .depth32Float
            states["folk-shadow"] = try device.makeRenderPipelineState(descriptor: d)
            for (n, v) in [("bent-shadow", "bentShadowVertex"), ("bent-lid", "bentLidVertex")] { d.vertexFunction = library.makeFunction(name: v); states[n] = try device.makeRenderPipelineState(descriptor: d) }
        }
        try readFolk(folder.appendingPathComponent("folk.bin"))
        jules = Jules(device: device, library: library, folder: folder.deletingLastPathComponent().appendingPathComponent("people/walkers"), queue: shelf.queue, hdr: hdr, samples: samples)
        life = Life(device: device, library: library, folder: folder.appendingPathComponent("life"), hdr: hdr, samples: samples)
        cabin = Cabin(device, shelf.queue, library, shelf: shelf, hdr: hdr, samples: samples)
        try state("road", "roomVertex", "roadFragment", samples: samples)
        try state("road-dark", "roomVertex", "roadFragment", samples: samples)
        do {
            let d = MTLRenderPipelineDescriptor()
            d.vertexFunction = library.makeFunction(name: "darkVertex")
            d.depthAttachmentPixelFormat = .depth16Unorm
            states["dark"] = try device.makeRenderPipelineState(descriptor: d)
        }
        try state("pane", "roomVertex", "thingGlassFragment", samples: samples, blend: "over")
        try state("bent-pane", "bentVertex", "thingGlassFragment", samples: samples, blend: "over")
        try state("shade", "markVertex", "shadeFragment", samples: samples, blend: "over")
        try state("spill", "markVertex", "spillFragment", samples: samples, blend: "over")
        spills = ["crumbs", "coolant", "paving"].compactMap { Bent.picture($0, device, folder) }
        try state("pool", "markVertex", "poolFragment", samples: samples, blend: "add")
        try state("sea", "seaVertex", "seaFragment", samples: samples)
        try state("swell", "swellVertex", "seaFragment", samples: samples)

        try readAir(Data(contentsOf: folder.appendingPathComponent("air.bin")))
        try readMaps(hill: Data(contentsOf: folder.appendingPathComponent("hill.bin")), ground: Data(contentsOf: folder.appendingPathComponent("ground.bin"), options: .mappedIfSafe), roof: Data(contentsOf: folder.appendingPathComponent("roof.bin")))
        rain = try Rain(device: device, queue: shelf.queue, library: library, hdr: hdr, samples: samples, hill: hill, edge: edge, roof: roof, ground: Data(contentsOf: folder.appendingPathComponent("ground.bin"), options: .mappedIfSafe), water: wet["water"]!, map: u.map)
        for n in file.tiles {
            let d = try Data(contentsOf: folder.appendingPathComponent("tiles/\(n)/far.mesh"))
            let (v, i) = d.withUnsafeBytes { (Int($0.loadUnaligned(as: UInt32.self)), Int($0.loadUnaligned(fromByteOffset: 4, as: UInt32.self))) }
            guard d.count == 8 + v * 16 + i * 4, v > 0 else { throw PackFault.damaged("far \(n)") }
            var lo = V3(repeating: 1e9), hi = V3(repeating: -1e9)
            d.withUnsafeBytes { b in for k in 0..<v { let p = V3((0..<3).map { b.loadUnaligned(fromByteOffset: 8 + k * 16 + $0 * 4, as: Float.self) }); lo = simd_min(lo, p); hi = simd_max(hi, p) } }
            let m = d.withUnsafeBytes { device.makeBuffer(bytes: $0.baseAddress! + 8, length: d.count - 8, options: .storageModeShared)! }
            far[n] = Far(mesh: m, vertices: v, indices: i, picture: try shelf.texture("tiles/\(n)/far.ktx"), lo: lo, hi: hi)
        }
        posts = file.posts.map { p in
            let a = p.yaw * .pi / 180
            return p.kind == "old" ? V4(p.at.x, p.at.y, p.at.z + 3.45, 0) : V4(p.at.x + sin(a) * 1.7, p.at.y - cos(a) * 1.7, p.at.z + 7.35, 1)
        }
        // the theatre's own lanterns
        lanterns = posts
        lanterns += [V4(6.1, -4.45, 3.61, 0), V4(14.7, 7.6, 3.61, 0), V4(14.7, 20, 3.61, 0), V4(8.8, 14.5, 3.61, 0)]
        posts = lanterns
    }

    /// A street lamp goes out or comes on. gone: 0 burns, 1 is dark; its shine, its picture in the wet and what it gave to the air go at once.
    func lamp(_ i: Int, gone: Float, eye: V3) {
        guard file.posts.indices.contains(i) else { return }
        let (at, way, tall) = burner(i)
        dark.set(i, at: at, way: way, tall: tall, gone: gone, eye: eye)
        let was = unlit[i] ?? 0
        unlit[i] = gone > 0 ? gone : nil
        posts = lanterns.enumerated().filter { (unlit[$0.offset] ?? 0) < 0.5 }.map(\.element)
        if abs(was - gone) > 0.01 { airless(at) }
    }
    private var unlit: [Int: Float] = [:], lanterns: [V4] = []
    /// The light in the air as it was baked, for where lamps have gone out: always worked out anew from there, or a stutter would leave its mark.
    private var airWas: [[SIMD4<Float16>]] = []
    private func airless(_ at: V3) {
        let step: Float = 6, nx = air.width, ny = air.height, x0 = u.air.x + step / 2, y0 = u.air.y + step / 2
        if airWas.isEmpty { airWas = (0..<12).map { s in var all = [SIMD4<Float16>](repeating: .zero, count: nx * ny); air.getBytes(&all, bytesPerRow: nx * 8, bytesPerImage: 0, from: MTLRegionMake2D(0, 0, nx, ny), mipmapLevel: 0, slice: s); return all } }
        let i0 = max(0, Int(((at.x - x0) / step).rounded(.down)) - 3), j0 = max(0, Int(((at.y - y0) / step).rounded(.down)) - 3), i1 = min(nx, i0 + 8), j1 = min(ny, j0 + 8)
        guard i1 > i0, j1 > j0 else { return }
        let w = i1 - i0, h = j1 - j0, sides = [V3(1, 0, 0), V3(-1, 0, 0), V3(0, 1, 0), V3(0, -1, 0), V3(0, 0, 1), V3(0, 0, -1)], region = MTLRegionMake2D(i0, j0, w, h), lum = V3(0.3, 0.5, 0.2)
        let out = unlit.compactMap { i, k -> (V3, V3, Bool, Float, Float)? in let (at2, way, tall) = burner(i); return simd_distance_squared(at2, at) < 70 * 70 ? (at2, way, tall, k, height(SIMD2(at2.x, at2.y))) : nil }
        var row = [SIMD4<Float16>](repeating: .zero, count: w * h), rest = [V3](repeating: .zero, count: w * h), share = [Float](repeating: 0, count: w * h)
        for s in 0..<12 {
            var hue = V3(repeating: 1e-6)
            for j in 0..<h { for i in 0..<w {
                let q = airWas[s][(j0 + j) * nx + i0 + i], e = V3(Float(q.x), Float(q.y), Float(q.z)), l = out.reduce(V3()) { $0 + Dark.air($1.0, $1.1, tall: $1.2, V3(x0 + Float(i0 + i) * step, y0 + Float(j0 + j) * step, $1.4 + (s < 6 ? 0.7 : 2.6)), sides[s % 6]) * $1.3 }
                rest[j * w + i] = simd_max(e - l, e * 0.12); share[j * w + i] = simd_dot(l, lum) / max(simd_dot(e, lum), 1e-6)
                if share[j * w + i] < 0.15 { hue += e }
            } }
            // The small rest of two large numbers has no colour worth anything: it takes that of the street round about.
            hue /= simd_dot(hue, lum)
            for i in rest.indices { let n = rest[i] + (hue * simd_dot(rest[i], lum) - rest[i]) * min(1, share[i] * 1.6); row[i] = SIMD4(Float16(n.x), Float16(n.y), Float16(n.z), 1) }
            air.replace(region: region, mipmapLevel: 0, slice: s, withBytes: row, bytesPerRow: w * 8, bytesPerImage: 0)
        }
    }
    private func burner(_ i: Int) -> (V3, V3, Bool) {
        let p = file.posts[i], a = p.yaw * .pi / 180, f = V3(sin(a), -cos(a), 0), tall = p.kind != "old"
        return (p.at + (tall ? f * 1.7 + V3(0, 0, 7.35) : V3(0, 0, 3.45)), simd_normalize(V3(f.x * 0.9, f.y * 0.9, -7.35)), tall)
    }

    private func readFolk(_ url: URL) throws {
        guard let d = try? Data(contentsOf: url, options: .mappedIfSafe), d.count > 4 else { return }
        try d.withUnsafeBytes { b in
            let n = Int(b.loadUnaligned(as: UInt32.self)), up = { (x: Int) in (x + 255) & ~255 }
            var at = up(4 + n * 16)
            for i in 0..<n {
                let points = Int(b.loadUnaligned(fromByteOffset: 4 + i * 16, as: UInt32.self)), triangles = Int(b.loadUnaligned(fromByteOffset: 8 + i * 16, as: UInt32.self))
                let look = up(points * 8 * 48), mesh = look + up(points * 8), all = mesh + up(triangles * 6)
                guard at + all <= d.count, let m = device.makeBuffer(bytes: b.baseAddress! + at, length: all, options: .storageModeShared) else { throw PackFault.damaged("folk.bin") }
                let p = m.contents(), at3 = (0..<points).map { i in p.loadUnaligned(fromByteOffset: i * 8, as: SIMD4<Int16>.self) }.map { V3(Float($0.x), Float($0.y), Float($0.z)) * 0.0005 }
                let list = (0..<triangles * 3).map { UInt32(p.loadUnaligned(fromByteOffset: mesh + $0 * 2, as: UInt16.self)) }
                let lite = [Float(0.025), 0.06].map { cell -> (MTLBuffer, Int) in
                    let l = Thin.out(at3, at3.map { _ in V3(0, 0, 1) }, [list], cell: cell)[0].map { UInt16($0) }
                    return (l.withUnsafeBytes { device.makeBuffer(bytes: $0.baseAddress!, length: max(4, $0.count), options: .storageModeShared)! }, l.count / 3)
                }
                people.append(Person(buffer: m, points: points, triangles: triangles, stride: b.loadUnaligned(fromByteOffset: 12 + i * 16, as: Float.self), look: look, mesh: mesh, lite: lite))
                at += all
            }
        }
    }

    private func readAir(_ d: Data) throws {
        let (nx, ny, ix, iy) = d.withUnsafeBytes { b in (Int(b.loadUnaligned(as: Int32.self)), Int(b.loadUnaligned(fromByteOffset: 4, as: Int32.self)), b.loadUnaligned(fromByteOffset: 8, as: Int32.self), b.loadUnaligned(fromByteOffset: 12, as: Int32.self)) }
        guard d.count == 16 + nx * ny * 12 * 6 else { throw PackFault.damaged("air.bin") }
        let t = MTLTextureDescriptor()
        t.textureType = .type2DArray
        t.pixelFormat = .rgba16Float
        (t.width, t.height, t.arrayLength) = (nx, ny, 12)
        air = device.makeTexture(descriptor: t)!
        d.withUnsafeBytes { b in
            var row = [UInt16](repeating: 0x3C00, count: nx * ny * 4)
            for s in 0..<12 {
                for k in 0..<nx * ny { for c in 0..<3 { row[k * 4 + c] = b.loadUnaligned(fromByteOffset: 16 + (k * 36 + s * 3 + c) * 2, as: UInt16.self) } }
                air.replace(region: MTLRegionMake2D(0, 0, nx, ny), mipmapLevel: 0, slice: s, withBytes: row, bytesPerRow: nx * 8, bytesPerImage: 0)
            }
        }
        let step: Float = 6
        u.air = V4((Float(ix) - 0.5) * step, (Float(iy) - 0.5) * step, 1 / (Float(nx) * step), 1 / (Float(ny) * step))
    }

    private func readMaps(hill h: Data, ground g: Data, roof o: Data) throws {
        func size(_ d: Data) -> (Int, Int) { d.withUnsafeBytes { (Int($0.loadUnaligned(as: UInt32.self)), Int($0.loadUnaligned(fromByteOffset: 4, as: UInt32.self))) } }
        let (w, hh) = size(h), (gw, gh) = size(g), (ow, oh) = size(o)
        guard h.count == 8 + w * hh * 2, g.count == 8 + gw * gh * 3, o.count == 8 + ow * oh * 2 else { throw PackFault.damaged("the city's ground") }
        hill = device.makeTexture(descriptor: .texture2DDescriptor(pixelFormat: .r16Float, width: w, height: hh, mipmapped: false))!
        h.withUnsafeBytes { hill.replace(region: MTLRegionMake2D(0, 0, w, hh), mipmapLevel: 0, withBytes: $0.baseAddress! + 8, bytesPerRow: w * 2) }
        roof = device.makeTexture(descriptor: .texture2DDescriptor(pixelFormat: .r16Float, width: ow, height: oh, mipmapped: false))!
        o.withUnsafeBytes { roof.replace(region: MTLRegionMake2D(0, 0, ow, oh), mipmapLevel: 0, withBytes: $0.baseAddress! + 8, bytesPerRow: ow * 2) }
        over = o.dropFirst(8).withUnsafeBytes { Array($0.bindMemory(to: Float16.self)) }
        rise = h.dropFirst(8).withUnsafeBytes { Array($0.bindMemory(to: Float16.self)) }
        edge = device.makeTexture(descriptor: .texture2DDescriptor(pixelFormat: .r8Unorm, width: gw / 2, height: gh / 2, mipmapped: false))!
        var e = [UInt8](repeating: 0, count: gw / 2 * (gh / 2))
        g.withUnsafeBytes { b in for y in 0..<gh / 2 { for x in 0..<gw / 2 { e[y * (gw / 2) + x] = b[8 + (y * 2 * gw + x * 2) * 3 + 1] } } }
        edge.replace(region: MTLRegionMake2D(0, 0, gw / 2, gh / 2), mipmapLevel: 0, withBytes: e, bytesPerRow: gw / 2)
        u.map = V4(file.bounds[0], file.bounds[1], 1 / (file.bounds[2] - file.bounds[0]), 1 / (file.bounds[3] - file.bounds[1]))
    }

    /// Prints how long each part of the city takes to open.
    static var timed = false

    /// Something overhead keeps the rain off here.
    func sheltered(_ p: V3) -> Bool {
        let x = Int((p.x - file.bounds[0]) * 2), y = Int((p.y - file.bounds[1]) * 2)
        return x >= 0 && y >= 0 && x < roof.width && y < roof.height && p.z < Float(over[y * roof.width + x])
    }

    /// How high the road is here. A pavement is a kerb higher.
    func height(_ p: SIMD2<Float>) -> Float {
        let x = min(hill.width - 1, max(0, Int((p.x - file.bounds[0]) * u.map.z * Float(hill.width)))), y = min(hill.height - 1, max(0, Int((p.y - file.bounds[1]) * u.map.w * Float(hill.height))))
        return Float(rise[y * hill.width + x])
    }

    // MARK: blocks that come and go

    private func away(_ n: String, _ p: V3) -> Float {
        guard let b = file.blocks.first(where: { $0.name == n })?.box else { return 1e9 }
        return simd_length(simd_max(simd_max(SIMD2(b[0], b[1]) - SIMD2(p.x, p.y), SIMD2(p.x, p.y) - SIMD2(b[2], b[3])), .zero))
    }
    /// Call every frame with where the player is and which way they are moving. wait: load what is needed before returning.
    func stream(_ p: V3, going v: V3 = .zero, wait: Bool = false) {
        lock.lock()
        let new = arrived; arrived = []
        lock.unlock()
        for (n, r) in new { asked.remove(n); if let r { onBlock?(n, r); tiles[n] = r; broken[n] = nil } else { broken[n] = CFAbsoluteTimeGetCurrent() + 8 } }
        order = file.tiles.map { ($0, min(away($0, p), away($0, p + v * 1.6) + 8)) }.sorted { $0.1 < $1.1 }
        for (n, d) in order where d > keep { tiles[n] = nil }
        for (n, d) in order where d < reach && tiles[n] == nil && !asked.contains(n) && broken[n, default: 0] < CFAbsoluteTimeGetCurrent() {
            asked.insert(n)
            let job = { [weak self, shelf, maker] in
                var r: Room?
                let began = CFAbsoluteTimeGetCurrent()
                let t = CACurrentMediaTime(); defer { Meter.event("block \(n)", since: t) }
                defer { if City.timed { print(String(format: "block %@ %.2f s", n, CFAbsoluteTimeGetCurrent() - began)) } }
                do { r = try Room(n, sort: .tile, shelf: shelf, maker: maker) } catch { print("block", n, error) }
                guard let self else { return }
                self.lock.lock(); self.arrived.append((n, r)); self.lock.unlock()
            }
            if wait { job() } else { loader.async(execute: job) }
        }
        if wait, !asked.isEmpty { stream(p, going: v) }
    }
    /// The phone is short of memory: only what is close stays.
    @discardableResult func lighten() -> Bool { let had = tiles.count; reach = 48; keep = 60; thin(to: reach); return tiles.count < had }      // never less than `ready` asks for, or it would come and go for ever
    /// Lets go of every block further off than this. They come back by themselves the next time `stream` asks.
    func thin(to m: Float) { for (n, d) in order where d > m { tiles[n] = nil } }
    /// How much of what is close is there. 1 when nothing is missing.
    var ready: Bool { order.allSatisfy { $0.1 > 45 || tiles[$0.0] != nil || broken[$0.0] != nil } }
    /// Blocks that would not open, and when to try again. The city goes on without them rather than staying dark.
    private var broken: [String: Double] = [:]
    /// Slow the first time.
    func bring(_ names: [String]) throws { for n in names where things[n] == nil { things[n] = try Room(n, sort: .thing, shelf: shelf, maker: maker) } }

    func spray(_ p: V3, _ v: V3, _ strength: Float, now: Float) { rain.spray(p, v, strength, now: now) }

    // MARK: drawing

    private func put<T>(_ a: [T]) -> (MTLBuffer, Int)? {
        let n = MemoryLayout<T>.stride * a.count, b = memory[turn]
        guard n > 0, used + n <= b.length else { return nil }
        let at = used
        a.withUnsafeBytes { (b.contents() + at).copyMemory(from: $0.baseAddress!, byteCount: n) }
        used = (used + n + 255) & ~255
        return (b, at)
    }
    private struct Ready { var room: Room, body: Body, pose: [float4x4], u: ThingU, a: Room, b: Room, far: Float
        /// A bent car has several times the triangles of a new one; the wet road never shows them, nor does anybody else's from ten metres on.
        func level(_ mirrored: Bool) -> Int { let l = City.level(body.bent != nil && body.wiper == nil ? far * 1.4 : far, mirrored ? 0.36 : 1); return mirrored && body.bent != nil ? max(1, l) : l }
    }
    private var cast: [Ready] = [], lit: (MTLBuffer, Int)?, lights = 0

    func prepare(_ r: Renderer, _ c: MTLCommandBuffer, _ frame: MTLBuffer, _ f: Frame, _ shot: Shot) {
        turn = (turn + 1) % 3
        used = 0
        let eye = shot.eye, mid = eye + V3(sin(shot.yaw), cos(shot.yaw), 0) * 9
        let close = posts.map { ($0, simd_distance_squared($0.xyz, mid)) }.filter { $0.1 < 90 * 90 }.sorted { $0.1 < $1.1 }.prefix(16).map(\.0)
        withUnsafeMutableBytes(of: &u.lamp) { let l = $0.bindMemory(to: V4.self); for i in 0..<16 { l[i] = i < close.count ? close[i] : V4(0, 0, -900, 0) } }
        u.wind = wind
        u.info = V4(Float(min(close.count, 8)), shot.time, inCar ? 1 : 0, ground)

        // what each thing reflects: the two nearest places where a reflection was taken
        let spots = tiles.values.flatMap { t in t.file.meta.probes.enumerated().map { (t, $0.offset, $0.element.at) } }
        cast = []
        for body in bodies {
            if let b = body.bent, let h = body.harm { b.shape(h, body.m, c) }
            guard let room = body.own ?? body.bent?.room ?? things[body.thing] else { continue }
            let p = body.m.columns.3.xyz
            var best: [(Room, Int, Float)] = []
            for s in spots {
                let k = simd_distance(s.2, p)
                if best.count < 3 || k < best[2].2 { best.append((s.0, s.1, k)); best.sort { $0.2 < $1.2 }; if best.count > 3 { best.removeLast() } }
            }
            guard let one = best.first else { continue }
            var q = ThingU(paint: body.paint.map { V4($0, 1) } ?? .zero, level: V4(body.lamps, body.brake, body.blink, body.thing == standing?.thing ? -1 : body.rain), probe: V4(Float(one.1), 0, 0, body.inner))
            var two = one
            if best.count > 1 {
                two = best[1]
                let edge = best.count > 2 ? best[2].2 : two.2 + 10, x = max(0.001, edge - one.2), y = max(0, edge - two.2)
                q.probe.y = Float(two.1); q.probe.z = y / (x + y)
            }
            let l = close.enumerated().map { ($0.offset, simd_distance_squared($0.element.xyz, p)) }.sorted { $0.1 < $1.1 }
            for i in 0..<4 { q.lamp[i] = UInt32(i < l.count ? l[i].0 : 15) }
            var pose = [float4x4](repeating: matrix_identity_float4x4, count: room.nodeNames.count)
            for (n, m) in body.pose { if let i = room.nodeIndex[n] { pose[i] = m } }
            cast.append(Ready(room: room, body: body, pose: pose, u: q, a: one.0, b: two.0, far: simd_distance(p, eye)))
        }

        dark.look(c, r.depthNear) { e, m, at in
            e.setRenderPipelineState(states["dark"]!)
            e.setVertexBytes([m], length: 64, index: 1)
            standing(r, e, m, from: at, fallen: false)
            e.setVertexBytes([at.z - 0.33], length: 4, index: 4)                 // the thin bars round the flame throw no shadow anybody could see
            for q in cast where q.body.own != nil { r.geometry(q.room, e, m, base: q.body.m) { $0.look == .solid } }         // as it stood, not as it lies
        }

        cabin?.prepare(bodies, lamps: Array(close.prefix(8)), time: shot.time, rain: shot.rain, glass: glass)

        // people, the same ones together
        crowd = []
        for (k, who) in people.enumerated() {
            for level in 0...2 {
            let list: [FolkU] = folk.filter { $0.figure < Jules.friend && $0.figure % people.count == k && Self.level(simd_distance($0.at, eye), 1) == level && simd_distance_squared($0.at, eye) < 85 * 85 }.map { w in
                let l = close.enumerated().map { ($0.offset, simd_distance_squared($0.element.xyz, w.at)) }.sorted { $0.1 < $1.1 }
                var near = SIMD4<UInt32>(repeating: 15)
                for i in 0..<min(4, l.count) { near[i] = UInt32(l[i].0) }
                let turn = (w.walked / who.stride).truncatingRemainder(dividingBy: 1)
                return FolkU(at: V4(w.at, w.yaw), frame: V4(turn * 24, (w.time * 6).truncatingRemainder(dividingBy: 24), w.still, Float(who.points)), lamp: near)
            }
            if let (_, at) = put(list) { crowd.append((who, list.count, at, level)) }
            }
        }

        jules?.prepare(c, folk, lamps: posts, eye: eye, time: shot.time, rain: shot.rain, scale: Renderer.lens(shot, aspect: Float(r.color.width) / Float(r.color.height)).scale.y, tall: Float(r.color.height), spots: spots)
let burning = posts + (r.lightning?.lamp(eye).map { [$0] } ?? [])
                jules?.head(c, view: FaceView(viewProj: f.viewProj, eye: eye, pixel: 2 / (Renderer.lens(shot, aspect: Float(r.color.width) / Float(r.color.height)).scale.y * Float(r.color.height))), time: shot.time, rain: shot.rain, posts: burning, air: (air, u.air), ground: ground)

        life?.prepare(beasts, lamps: posts, eye: eye, time: shot.time, pixel: 2 / (Renderer.lens(shot, aspect: Float(r.color.width) / Float(r.color.height)).scale.y * Float(r.color.height)), spots: spots)

        // lamps
        var shown = flares
        for l in posts where simd_distance_squared(l.xyz, eye) < 420 * 420 { shown.append(Flare(at: V4(l.xyz, 0.05), color: V4(l.w > 0.5 ? V3(1.0, 0.50, 0.17) * 1.3 : V3(1.0, 0.36, 0.085), l.w > 0.5 ? 1.7 : 1.15))) }
        let red = V3(1.0, 0.05, 0.02), amber = V3(1.0, 0.38, 0.03), green = V3(0.05, 0.9, 0.45)
        for (i, s) in file.signals.enumerated() where simd_distance_squared(s.at, eye) < 170 * 170 && !blindSignals.contains(i) {
            let k = signal?(s, shot.time) ?? 0
            let to = simd_normalize(SIMD2(eye.x - s.at.x, eye.y - s.at.y)), facing = simd_dot(to, simd_normalize(s.face))
            guard facing > 0.05 else { continue }
            shown.append(Flare(at: V4(s.at + V3(s.face.x, s.face.y, 0) * 0.05 + V3(0, 0, s.step * Float(k)), s.r * 0.8), color: V4([red, amber, green][k] * 0.55 * min(1, facing * 2.5), 0.75)))
        }
        lights = shown.count
        lit = put(shown)

        touched = shot.touches
        rain.prepare(c, frame, f, shot, city: self, blocks: Set(tiles.keys), moving: wind.xyz, inCar: inCar, amount: shot.rain * wind.w, drops: drops) { e, m, plain, folk, fixed in
            if fixed {
                for t in tiles.values {                        // all of it: what the rain meets first is often what nobody in the street can see
                    let was = t.shown
                    t.shown = nil
                    r.geometry(t, e, m, eye: eye, thin: 0.8) { ![.film, .rooms].contains($0.look) }
                    t.shown = was
                }
            } else {
                for q in cast where q.far < 34 { e.setRenderPipelineState(q.body.bent == nil ? plain : states["bent-lid"]!); r.geometry(q.room, e, m, level: max(1, Self.level(q.far, 0.7)), base: q.body.m, pose: q.pose) { $0.look != .film } }
                guard !crowd.isEmpty else { return }
                e.setRenderPipelineState(folk)
                walkers(r, e, less: 1)
            }
        }
        moveLimbs(c)
        // Sam on his own feet: his own head on the shoulders that Jules.swift draws. Never in the car at the same time
        afoot = folk.contains { $0.figure == Jules.friend }; company = false
        if afoot, let beside, let j = jules, let s = j.friend(eye, reach: 9) {
            let lens = Renderer.lens(shot, aspect: Float(r.color.width) / Float(r.color.height)), q = cast.first
            let spot = spots.min { simd_distance_squared($0.2, s.stand.columns.3.xyz) < simd_distance_squared($1.2, s.stand.columns.3.xyz) }
            if let p = q.map({ ($0.a, Int($0.u.probe.x), $0.b, Int($0.u.probe.y), $0.u.probe.z) }) ?? spot.map({ ($0.0, $0.1, $0.0, $0.1, Float(0)) }) {
                beside.carry(s.chest, s.skull); bowed = true; beside.high = true; beside.glows = j.sky((s.stand * s.chest).columns.3.xyz)
                beside.street(c, view: FaceView(viewProj: f.viewProj, eye: eye, pixel: 2 / (lens.scale.y * Float(r.color.height))), time: shot.time, at: s.stand, chest: s.chest, posts: burning, air: (air, u.air), ground: ground, probes: p, others: cast.map { ($0.body.m, $0.body.lamps) })
                j.bare = true; company = true
            }
        } else if bowed, !afoot { bowed = false; beside?.high = false; if standing == nil { beside?.straighten() } }
        if standing == nil, !afoot, let beside, let q = cast.first(where: { $0.body.wiper != nil }) {
            let lens = Renderer.lens(shot, aspect: Float(r.color.width) / Float(r.color.height))
            beside.glows = []; beside.chest = Sit.twist(cabin?.turned ?? V3()); beside.ride(r, c, view: FaceView(viewProj: f.viewProj, eye: eye, pixel: 2 / (lens.scale.y * Float(r.color.height))), time: shot.time, car: q.room, at: q.body.m, seat: seat, posts: burning, air: (air, u.air), ground: ground,
                        probes: (q.a, Int(q.u.probe.x), q.b, Int(q.u.probe.y), q.u.probe.z), inner: q.u.probe.w, others: cast.filter { $0.body.wiper == nil }.map { ($0.body.m, $0.body.lamps) })
        }
        if let j = jules, let q = cast.first(where: { $0.body.wiper != nil }) {          // Jules at the wheel, seen from outside
            let lens = Renderer.lens(shot, aspect: Float(r.color.width) / Float(r.color.height))
            j.wheel(r, c, view: FaceView(viewProj: f.viewProj, eye: eye, pixel: 2 / (lens.scale.y * Float(r.color.height))), time: shot.time, rain: shot.rain, car: q.room, at: q.body.m, posts: burning, air: (air, u.air), ground: ground,
                    probes: (q.a, Int(q.u.probe.x), q.b, Int(q.u.probe.y), q.u.probe.z), inner: q.u.probe.w, others: cast.filter { $0.body.wiper == nil }.map { ($0.body.m, $0.body.lamps) })
        }
        if let beside, let s = standing, let q = cast.first(where: { $0.body.thing == s.thing }) {
            let lens = Renderer.lens(shot, aspect: Float(r.color.width) / Float(r.color.height)), others = cast.filter { $0.body.thing != s.thing }.map { ($0.body.m, $0.body.lamps) }
            beside.glows = jules?.sky((q.body.m * s.chest).columns.3.xyz) ?? []
            beside.street(c, view: FaceView(viewProj: f.viewProj, eye: eye, pixel: 2 / (lens.scale.y * Float(r.color.height))), time: shot.time, at: q.body.m, chest: s.chest, posts: burning, air: (air, u.air), ground: ground,
                          probes: (q.a, Int(q.u.probe.x), q.b, Int(q.u.probe.y), q.u.probe.z), others: others)
            r.guest?.shaded = beside.calm * 0.8
            r.guest?.street(posts: burning, air: (air, u.air), ground: ground, others: others)
        }
        if let h = r.hands { let q = cast.first { $0.body.wiper != nil }; h.street(posts: burning, air: (air, u.air), ground: ground, car: inCar ? q.map { ($0.room, $0.body.m) } : nil, inner: q?.u.probe.w ?? 0, others: cast.filter { $0.body.wiper == nil }.map { ($0.body.m, $0.body.lamps) }) }
        let mine = cast.first { $0.body.wiper != nil }, dry = mine.map { sheltered($0.body.m.columns.3.xyz + V3(0, 0, 1.6)) } ?? false
        glass?.gone = mine?.body.gone ?? V3()
        glass?.step(c, time: shot.time, view: f.viewProj, eye: eye, me: mine.map { ($0.room, $0.body.m, $0.body.pose) }, rain: dry ? 0 : shot.rain, lights: shown, shown: r.color)
    }

    /// All that stands round a lamp, for its look round. fallen: with the posts that lie about, as they lie.
    func standing(_ r: Renderer, _ e: MTLRenderCommandEncoder, _ m: float4x4, from at: V3, fallen: Bool = true) {
        e.setVertexBytes([Float(1e6)], length: 4, index: 4)
        for t in tiles.values {
            let was = t.shown
            t.shown = nil
            r.geometry(t, e, m, eye: at, thin: 0.8) { $0.look == .solid }
            t.shown = was
        }
        if fallen { for q in cast where q.body.own != nil { r.geometry(q.room, e, m, base: q.body.m, pose: q.pose) { $0.look == .solid } } }
    }
    /// The blocks as the lightning sees them, a few in each picture; then what moves. Lightning.swift
    func boltStill(_ r: Renderer, _ e: MTLRenderCommandEncoder, _ m: float4x4, part: Int, of n: Int) {
        for (i, t) in tiles.values.sorted(by: { $0.name < $1.name }).enumerated() where i % n == part {
            let was = t.shown
            t.shown = nil
            r.geometry(t, e, m, thin: 0.5) { $0.look == .solid || $0.look == .road }
            t.shown = was
        }
    }
    func boltMoving(_ r: Renderer, _ e: MTLRenderCommandEncoder, _ f: Frame) {
        for q in cast { e.setRenderPipelineState(q.body.bent == nil ? r.states["shadow"]! : states["bent-shadow"]!); q.body.bent?.bind(e); r.geometry(q.room, e, f.torchProj, level: max(1, Self.level(q.far, 0.7)), base: q.body.m, pose: q.pose) { $0.look == .solid } }
        e.setRenderPipelineState(states["folk-shadow"]!)
        walkers(r, e, less: 1)
        jules?.shadows(e, f.torchProj)
    }
    /// For Air.swift.
    var airLamps: [Air.Lamp] { lanterns.enumerated().map { i, l in let b = i < file.posts.count ? burner(i) : (l.xyz, V3(0, 0, -1), false); return Air.Lamp(id: i, at: b.0, way: b.1, tall: b.2, on: 1 - (unlit[i] ?? 0)) } }
    var airMaps: (V4, V4) { (u.map, u.air) }
    var airHill: MTLTexture { hill }
    var airLight: MTLTexture { air }

    /// Leaves out what cannot be seen from here, nor lit up by the torch.
    func look(_ a: V3, _ b: V3) { for t in tiles.values { t.shown = blind ? nil : t.sight?.seen(a, b) } }
    var wrecks = 4                           // how many of the other cars may be bent now: Effort and Means
    var blind = false                        // draw everything, to compare
    static var whole = false                 // and all of it at its heaviest

    func shadows(_ r: Renderer, _ e: MTLRenderCommandEncoder, _ f: Frame) {
        for t in tiles.values { r.geometry(t, e, f.torchProj, eye: f.torchAt.xyz, thin: 0.7) { $0.look == .solid } }      // grass, twigs and wire are cards with holes in them: here they would throw the shadow of the whole card
        for q in cast where q.body.casts { e.setRenderPipelineState(q.body.bent == nil ? r.states["shadow"]! : states["bent-shadow"]!); r.geometry(q.room, e, f.torchProj, level: max(1, Self.level(q.far, 0.7)), base: q.body.m, pose: q.pose) { $0.look == .solid } }
        e.setRenderPipelineState(states["folk-shadow"]!)
        walkers(r, e, less: 1)
        jules?.shadows(e, f.torchProj); life?.shadows(e, f.torchProj)
    }
    /// 0 is the whole mesh. near: how much sooner than in plain sight it may be lighter.
    static func level(_ d: Float, _ near: Float) -> Int { whole || d < 14 * near ? 0 : d < 36 * near ? 1 : 2 }
    private func walkers(_ r: Renderer, _ e: MTLRenderCommandEncoder, less: Int = 0) {
        for (who, n, at, near) in crowd {
            let level = min(2, near + less), (list, from, count) = level == 0 ? (who.buffer, who.mesh, who.triangles) : (who.lite[level - 1].0, 0, who.lite[level - 1].1)
            e.setVertexBuffer(who.buffer, offset: 0, index: 0)
            e.setVertexBuffer(who.buffer, offset: who.look, index: 3)
            e.setVertexBuffer(memory[turn], offset: at, index: 4)
            e.setFragmentBuffer(memory[turn], offset: at, index: 5)
            e.drawIndexedPrimitives(type: .triangle, indexCount: count * 3, indexType: .uint16, indexBuffer: list, indexBufferOffset: from, instanceCount: n)
            r.count(count * n)
        }
    }

    private func common(_ e: MTLRenderCommandEncoder) {
        e.setFragmentBytes(&u, length: MemoryLayout<CityU>.stride, index: 6)
        e.setVertexBytes(&u, length: MemoryLayout<CityU>.stride, index: 6)
        e.setVertexBytes(&u.map, length: 16, index: 7); e.setVertexTexture(hill, index: 5)                          // how high a leaf is over the ground: the wind has more of it up there
        e.setFragmentTexture(wet["water"], index: 12)
        e.setFragmentTexture(air, index: 14)
        rain.bind(e)
    }
    private func dress(_ q: Ready, _ r: Renderer, _ e: MTLRenderCommandEncoder) {
        r.bind(q.room, e)
        var a = q.a.uniforms, b = q.b.uniforms, u = q.u
        e.setFragmentBytes(&a, length: MemoryLayout<RoomU>.stride, index: 2)
        e.setFragmentBytes(&u, length: MemoryLayout<ThingU>.stride, index: 5)
        e.setFragmentBytes(&b, length: MemoryLayout<RoomU>.stride, index: 7)
        e.setFragmentTexture(q.a.probes, index: 9)
        e.setFragmentTexture(q.b.probes, index: 15)
    }

    func solids(_ r: Renderer, _ e: MTLRenderCommandEncoder, _ f: Frame, mirrored: Bool) {
        let tag = mirrored ? "-mirror" : "", m = mirrored ? f.mirrorProj : f.viewProj, eye = f.eye.xyz
        common(e)
        e.setDepthStencilState(r.depthWrite)
        for q in cast {
            dress(q, r, e)
            let rest = mirrored ? nil : cabin?.draw(r, e, room: q.room, body: q.body, pose: q.pose, m: m)
            let bent = q.body.bent == nil ? "" : "bent-"
            q.body.bent?.bind(e)
            let holes = states[bent + "thing" + tag]!, whole = bent.isEmpty ? states["whole-thing" + tag]! : holes; var cut = false          // solid parts come first, then what has holes in it
            e.setRenderPipelineState(whole)
            r.geometry(q.room, e, m, paint: true, level: q.level(mirrored), base: q.body.m, pose: q.pose, dressed: { p in if (p.look == .cut) != cut { cut.toggle(); e.setRenderPipelineState(cut ? holes : whole) } }) { rest?($0) ?? ($0.look == .solid || $0.look == .cut) }
            e.setRenderPipelineState(states[bent + "glow" + tag]!)
            r.geometry(q.room, e, m, paint: true, level: q.level(mirrored), base: q.body.m, pose: q.pose) { $0.look == .glow }
        }
        if !mirrored, let beside, afoot ? company : standing != nil ? stands : cast.contains(where: { $0.body.wiper != nil }) { beside.solids(e); common(e); var no: UInt32 = 0; e.setVertexBytes(&no, length: 4, index: 2) }         // the face leaves its own things where the city keeps "this is the mirror"
        let near = order.compactMap { n, _ in tiles[n] }
        if !crowd.isEmpty, var a = near.first?.uniforms {
            var flag: UInt32 = mirrored ? 1 : 0
            e.setVertexBytes(&flag, length: 4, index: 2)
            e.setFragmentBytes(&a, length: MemoryLayout<RoomU>.stride, index: 2)
            e.setRenderPipelineState(states["folk" + tag]!)
            walkers(r, e, less: mirrored ? 1 : 0)
        }
        jules?.draw(e, mirrored: mirrored); life?.draw(e, mirrored: mirrored, shadow: r.shadow, air: air)
        if !mirrored, jules?.solids(e) == true { common(e); e.setDepthStencilState(r.depthWrite) }
        for t in near {
            r.bind(t, e)
            let out = dark.any && file.blocks.first { $0.name == t.name }.map { dark.reaches(SIMD2($0.box[0], $0.box[1]), SIMD2($0.box[2], $0.box[3])) } == true, dead = out ? "-dark" : ""
            if out { dark.bind(e) }
            for (look, name) in [(Room.Look.solid, "solid"), (.cut, "cut"), (.glow, "glow"), (.rooms, "rooms")] {
                if look == .rooms { var w = windows.standers; e.setFragmentBytes(&w, length: MemoryLayout.size(ofValue: w), index: 5) }
                e.setRenderPipelineState(look == .rooms ? states["rooms" + tag]! : r.states[name + (look == .solid || look == .cut ? dead : "") + tag]!)
                r.geometry(t, e, m, paint: true, eye: eye, thin: mirrored ? 0.4 : 1) { $0.look == look }
            }
            if mirrored { continue }
            e.setRenderPipelineState(states["road" + dead]!)
            for (i, s) in Room.styles.enumerated() {
                let k = s == "slab" ? "slab" : "tar"
                r.geometry(t, e, m, paint: true, eye: eye, dressed: { p in
                    e.setFragmentTexture(s == "setts" ? p.color : self.wet["\(k)-color"], index: 7)
                    e.setFragmentTexture(s == "setts" ? p.shape : self.wet["\(k)-shape"], index: 8)
                }) { $0.look == .road && Int($0.u.more.x) == i }
            }
        }
        // far blocks
        if var u = near.first?.uniforms {
            e.setRenderPipelineState(states["far" + tag]!)
            e.setFragmentBytes(&u, length: MemoryLayout<RoomU>.stride, index: 2)
            for (n, _) in order where tiles[n] == nil {
                guard let q = far[n], !Renderer.outside(q.lo, q.hi, m) else { continue }
                if mirrored, simd_length(simd_max(simd_max(q.lo - eye, eye - q.hi), .zero)) > 200 { continue }          // nobody finds a street that far off in a puddle
                e.setVertexBuffer(q.mesh, offset: 0, index: 0)
                e.setFragmentTexture(q.picture, index: 0)
                e.drawIndexedPrimitives(type: .triangle, indexCount: q.indices, indexType: .uint32, indexBuffer: q.mesh, indexBufferOffset: q.vertices * 16)
                r.count(q.indices / 3)
            }
            if !mirrored {
                let z: Float = -1.7, w: Float = 1500
                var s = [V4(-w, -w, z, 1), V4(w, -w, z, 1), V4(-w, 460, z, 1), V4(w, 460, z, 1)]
                e.setRenderPipelineState(states[f.more.w > 0 ? "swell" : "sea"]!)
                e.setVertexBytes(&s, length: 64, index: 4)
                e.setFragmentTexture(wet["sky"], index: 0)
                e.setFragmentTexture(r.mirror, index: 10)
                if f.more.w > 0 {
                    if fan == nil {                                  // 100 rows of 97 points
                        var n: [UInt16] = []
                        for a in 0..<99 { for b in 0..<96 { let k = UInt16(a * 97 + b); n += [k, k + 97, k + 1, k + 1, k + 97, k + 98] } }
                        fan = r.device.makeBuffer(bytes: n, length: n.count * 2, options: .storageModeShared)
                    }
                    let steep = f.fwd.z < -0.45
                    s = [V4(eye.x, eye.y, atan2(f.fwd.x, f.fwd.y), steep ? .pi : 1.25), V4(z, 99, 0.6, 1.083), .zero, .zero]
                    e.setVertexBytes(&s, length: 64, index: 4)
                    if let fan { e.drawIndexedPrimitives(type: .triangle, indexCount: fan.length / 2, indexType: .uint16, indexBuffer: fan, indexBufferOffset: 0) }
                } else { e.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4) }
            }
        }
        e.setDepthStencilState(r.depthRead)
        e.setRenderPipelineState(states["sky" + tag]!)
        e.setFragmentTexture(wet["sky"], index: 0)
        e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)
        r.lightning?.draw(e, mirrored: mirrored)
        if mirrored { halos(e, tag) }
    }

    private func halos(_ e: MTLRenderCommandEncoder, _ tag: String) {
        guard let (b, at) = lit, lights > 0 else { return }
        e.setRenderPipelineState(states["flare" + tag]!)
        e.setVertexBuffer(b, offset: at, index: 4)
        e.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4, instanceCount: lights)
    }

    func air(_ r: Renderer, _ e: MTLRenderCommandEncoder, _ f: Frame, _ shot: Shot, _ effort: Effort) {
        common(e)
        drops = effort.drops
        jules?.drips(e)
        if jules?.clear(e) == true { common(e) }
        let marks = marks + (jules?.marks ?? []), shade = marks.filter { $0.color.w < 0.5 }, pools = marks.filter { $0.color.w > 0.5 && $0.color.w < 9 }, spilt = marks.filter { $0.color.w > 9 }
        if !spilt.isEmpty, spills.count == 3 { for (i, t) in spills.enumerated() { e.setFragmentTexture(t, index: 47 + i) } }
        for (name, list) in [("pool", pools), ("shade", shade), ("spill", spills.count == 3 ? spilt : [])] {
            guard let (b, at) = put(list) else { continue }
            e.setRenderPipelineState(states[name]!)
            e.setVertexBuffer(b, offset: at, index: 4)
            e.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4, instanceCount: list.count)
        }
        halos(e, "")
        var flag: UInt32 = 0
        e.setVertexBytes(&flag, length: 4, index: 2)
        e.setRenderPipelineState(r.states["glass"]!)
        for t in order.reversed().compactMap({ tiles[$0.0] }) {
            r.bind(t, e)
            r.geometry(t, e, f.viewProj, paint: true, eye: f.eye.xyz) { $0.look == .glass }
        }
        let rain = { [self] in
            guard shot.rain > 0, wind.w > 0 else { return }
            self.rain.draw(e, air: air, mirror: r.mirror)
        }
        if inCar { rain() }                                    // seen through the glass
        glass?.ease = effort.drops > 9000 ? 0 : 1              // a warm phone gets the lighter step, from the next picture on
        glass?.bind(e)
        e.setVertexBytes(&flag, length: 4, index: 2)           // the rain keeps its drops there; the panes read "is this the mirror's picture"
        for q in cast.sorted(by: { simd_distance_squared($0.body.m.columns.3.xyz, shot.eye) > simd_distance_squared($1.body.m.columns.3.xyz, shot.eye) }) {
            dress(q, r, e)
            Glass.use(glass, e, mine: q.body.wiper != nil)
            q.body.bent?.bind(e)
            e.setRenderPipelineState(states[q.body.bent == nil ? "pane" : "bent-pane"]!)
            r.geometry(q.room, e, f.viewProj, paint: true, level: q.level(false), base: q.body.m, pose: q.pose) { $0.look == .glass }
        }
        if let beside, afoot ? company : standing != nil ? stands : cast.contains(where: { $0.body.wiper != nil }) { beside.clear(e); common(e); var no: UInt32 = 0; e.setVertexBytes(&no, length: 4, index: 2) }         // the face leaves its own things where the city keeps "this is the mirror"
        if !inCar { rain() }
    }
}
