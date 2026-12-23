import Foundation
import Metal
import MetalKit
import simd

/// People drawn in full, from a file made by people/send.py: clothes stored picture by picture, head, hands and boots on bones, hair hair by hair.
/// One file for each person. The first is the one the player walks as; the others are strangers, read afterwards, and stand in for the plain walkers of the street.
final class Jules {
    /// The number a Folk carries to be drawn here and not with the crowd.
    static let figure = 9000
    /// And this one is Sam, on his own feet (city/Companion.swift). He is read when he is first wanted.
    static let friend = 8999
    /// The colour of one person's coat on another's: their coats may be of different cloth, painted in different colours.
    private static func lend(_ a: File, to b: File) -> [Float]? {
        guard let p = a.parts.first(where: { $0.name == "jacket" }), let q = b.parts.first(where: { $0.name == "jacket" }), let d = p.dye else { return nil }
        guard let x = p.base, let y = q.base, x.count == 3, y.count == 3, d.count == 3 else { return p.material == q.material ? d : nil }
        return (0..<3).map { d[$0] * x[$0] / y[$0] }
    }
    /// Which of the strangers a walker of the street is, by their number: nobody walks past in the same coat twice in a row. Nil until they have been read.
    func stranger(_ id: Int) -> Int? { fetch?(); fetch = nil; let n = ones.count - 1; return n > 0 ? Self.figure + 1 + id % n + 100 * (id / n % 4) : nil }
    /// The mouth of somebody in the street, for their breath: how high, how far before them, metres, and how fast they are going, m/s.
    func mouth(_ w: Folk) -> (up: Float, ahead: Float, speed: Float)? {
        let i = w.figure - Self.figure; guard w.figure == Self.friend ? pal != nil : i >= 0 && i % 100 < ones.count else { return nil }
        let f = (i < 0 ? pal! : ones[i % 100]).file, k = f.size ?? 1, e = f.eyes ?? [0, -0.07, 1.64]
        return (e[2] - 0.068 * k, 0.03 * k - e[1], w.still > 0 ? 0 : f.pace ?? 1.1)
    }
    /// How fast that stranger walks when nothing hurries them, m/s: as they were recorded or up to a quarter more, for the steps go with it. Nil until they have been read.
    func pace(_ id: Int) -> Float? { stranger(id).flatMap { ones[($0 - Self.figure) % 100].file.pace }.map { $0 * (1.05 + Float(id * 37 % 21) * 0.01) } }
    struct File: Decodable {
        struct Part: Decodable { let name: String, material: String, points: Int, look: Int, cloth: Int?, stiff: Int?, index: [[Int]], dye: [Float]?, base: [Float]?; var grip: Int? = nil
            /// Its corners at this step. Files from before 23 December have an eye at the finest step only: a hole in the face at all others.
            func seen(_ step: Int) -> [Int] { material == "eye" && step < 3 && index[step][1] == 0 ? index[0] : index[step] } }
        struct More: Decodable { let name: String, first: Int, count: Int, seconds: Float, loop: Float }          // what else they can do: a run, hands in the pockets
        struct Hair: Decodable { let kind: String; var first: Int, strands: Int; let points: Int, r: [Float], colour: [Float]?, grey: Float?, even: Float?; var all: Int? }          // all: how many there are when only some were taken along
        let name: String, loop: Float, walk: Int, stand: Int, standSeconds: Float
        var parts: [Part], hair: [Hair]; let rest: [[Float]], skull: [Float]; var track: Int, strands: Int
        let eyes: [Float]?, floor: [Float]?, size: Float?, pace: Float?
        var drips: [Int]; let figures: [String: [String]], pictures: [String: [String]], metres: [String: Float], kinds: [String: Int]?
        var more: [More]?; var limbs: Int?; let palms: [[Float]]?; var hood: Bool? = nil, shoes: String? = nil
    }
    /// Mirrors JulesU.
    private struct Walker {
        var at = V4.zero, frame = (SIMD4<UInt32>.zero, SIMD4<UInt32>.zero, SIMD4<UInt32>.zero), share = (V4.zero, V4.zero, V4.zero), lamp = (V4.zero, V4.zero, V4.zero, V4.zero), dark = matrix_identity_float4x4
        var info = V4.zero, skull = V4.zero, pixel = V4.zero, near = V4.zero, going = V4.zero, leg = (V4.zero, V4.zero, V4.zero, V4.zero)
        var spine = V4(0, 0, 0, 1), pivot = V4.zero, lean = V4.zero, limb = (Limb(), Limb(), Limb(), Limb()), hood = V4(0, 0, 0, 1), nape = V4.zero, roof = V4.zero, bulbs = V4.zero
    }
    private struct Limb { var a = V4.zero, b = V4.zero, to = V4.zero, mid = V4.zero, up = V4(0, 0, 0, 1), down = V4(0, 0, 0, 1) }
    private struct Piece { var points: UInt32, material: UInt32, mirror: UInt32, first: UInt32; var size = V4.zero, hair = V4.zero, dye = V4(1, 1, 1, 0) }
    private struct Now { let at: Int, one: One, star: Bool, coat: [Float]?, far: Float, dark: Float4x4Box, a: Room, b: Room }
    private final class Float4x4Box { let m: float4x4, on: Bool; init(_ m: float4x4, _ on: Bool) { (self.m, self.on) = (m, on) } }

    /// Somebody as they come out of their file.
    final class One {
        let file: File, data: MTLBuffer, pictures: [String: [MTLTexture]]
        /// The middle of an umbrella's roof, where the right hand rests, and how wide it is.
        let roof: V4?
        init(_ f: File, _ d: MTLBuffer, _ p: [String: [MTLTexture]]) {
            (file, data, pictures) = (f, d, p); guard let u = f.parts.first(where: { $0.name == "umbrella" }), let from = u.stiff else { roof = nil; return }
            var c = V3.zero, n: Float = 0; let w = V3(f.rest[4][0], f.rest[4][1], f.rest[4][2]), all = (0..<u.points).map { i in let q = d.contents().loadUnaligned(fromByteOffset: from + i * 20, as: SIMD3<Int16>.self); return V3(Float(q.x), Float(q.y), Float(q.z)) / 16000 }
            for q in all where simd_distance(q, w) > 0.62 { c += q; n += 1 }; roof = V4(c / max(n, 1), 0.545 * (f.size ?? 1))
        }
    }
    private(set) var ones: [One] = []
    /// Metres in one double step: what Folk.walked is counted against.
    var loop: Float { ones[0].file.loop }
    /// The lighter version everywhere, for older phones.
    var light = false
    /// Leaves everybody out, to measure what they cost.
    var off = false
    /// The dark under each boot, and the soft shadow the nearest lamps throw along the wet ground: for the city's own marks.
    private(set) var marks: [RoadMark] = []
    /// How somebody goes, from one picture to the next. The walk was recorded going straight on for ever; this is what lets them set off, turn and stop with their boots on the ground.
    private struct Gait {
        struct Foot { var held = true, heel = false, at = V3.zero, yaw: Float = 0, off = V3.zero, twist: Float = 0, from = V3.zero, bent: Float = 0, t: Float = 1, long: Float = 0.3, high: Float = 0; var spot = V3.zero, land: Float = 0, up: Float = 0; var fall: Float = 0, was: Float = 0, hit: Float = 0, sole: V3? = nil }
        let who: Int; var at: V3, time: Float, speed = V3.zero, phase: Float = 0, fast: Float = 0, still: Float = 1, run: Float = 0, pocket: Float = 0, stood: Float = 0, lean = SIMD2<Float>.zero, tip = SIMD2<Float>.zero, before = V3.zero, look = SIMD2<Float>.zero, turning = SIMD2<Float>.zero, sink: Float = 0, high: Float = 0, climb: Float = 0, long: Float = 1, steps = 0, other = V4.zero, sway = V4.zero, going = false, feet = (Foot(), Foot()), fresh = true
    }
    private var gaits: [Gait] = []
    /// The same as onFoot, finer, for the sound of steps. heel: it comes down; toe: the ball does (in a run, or on the spot, the first and only touch); lift: the sole peels off.
    enum Touch { case heel, toe, lift }
    /// force: 0 to 1, from how fast the boot comes down, how fast they go and how far they step down. slide: metres a second along the ground as it lands. place: in the world.
    var onStep: ((_ who: Int, _ left: Bool, _ part: Touch, _ force: Float, _ slide: Float, _ place: V3) -> Void)?
    static func force(fall: Float, speed: Float, down: Float) -> Float { min(1, max(0.06, 0.10 + 0.16 * min(fall, 2.0) + 0.12 * max(0, speed - 0.6) + 1.6 * max(0, down))) }
    /// A sole takes weight: whose (Folk.figure), which one, the ball and the heel on the ground in the world, which way the shoe points (Folk.yaw), how fast they go, m/s. Called while the picture is prepared, on its thread; for splashes, wet prints and the sound of steps.
    var onFoot: ((_ who: Int, _ left: Bool, _ ball: V3, _ heel: V3, _ yaw: Float, _ speed: Float) -> Void)?
    /// The same for somebody who is not drawn: the player, seen through their own eyes. Keep one, and say once a picture where they are; `ground` gives the height of the road.
    struct Unseen {
        private var phase: Float = 0.25, last: V3?, left = false, hit: Float = 0, rolled = true, peeled = true, trod = V3.zero, old = V3.zero
        /// Heel, ball and peeling off, at their moments in the step.
        var onStep: ((Int, Bool, Touch, Float, Float, V3) -> Void)?
        mutating func walk(_ at: V3, yaw: Float, dt: Float, loop: Float, usual: Float, who: Int = Jules.figure, ground: (SIMD2<Float>) -> Float, _ foot: (Int, Bool, V3, V3, Float, Float) -> Void) {
            defer { last = at }
            guard let last, dt > 0 else { return }
            let far = simd_length(SIMD2(at.x - last.x, at.y - last.y)), fast = far / dt; if far > 1 || fast > 9 { rolled = true; peeled = true; trod = .zero; old = .zero; return }          // put somewhere else: nothing of the last step is left
            if fast < 0.25 { if !rolled { rolled = true; onStep?(who, left, .toe, hit * 0.4, 0, trod) }; peeled = true; return }          // stopped: the sole comes down, the other boot stays
            phase += far / (loop * min(1.10, max(0.70, (fast / usual).squareRoot()))) * 2; let run = fast > 2.5
            if !rolled, phase > 0.17 { rolled = true; onStep?(who, left, .toe, hit * 0.55, 0, trod) }
            if !peeled, phase > 0.26 { peeled = true; onStep?(who, !left, .lift, min(1, 0.10 + 0.09 * fast), 0, old) }
            guard phase >= 1 else { return }
            phase -= phase.rounded(.down); left.toggle()
            let go = SIMD2(sin(yaw), -cos(yaw)), side = SIMD2(-go.y, go.x) * (left ? 0.09 : -0.09), b = SIMD2(at.x, at.y) + side + go * (0.22 + min(0.12, fast * 0.05)), h = b - go * 0.165
            old = trod; trod = V3(b.x, b.y, ground(b)); hit = Jules.force(fall: 0.35 + 0.28 * fast, speed: fast, down: old == .zero ? 0 : min(0.4, old.z - trod.z)); rolled = run; peeled = old == .zero
            onStep?(who, left, run ? .toe : .heel, hit, 0, run ? trod : V3(h.x, h.y, ground(h)))
            foot(who, left, V3(b.x, b.y, ground(b)), V3(h.x, h.y, ground(h)), yaw, fast)
        }
    }
    /// What somebody does with their body besides walking and standing, said once a picture by whoever moves them. World space; everything fades with its own weight.
    struct Pose {
        /// A hand on something: the middle of what it holds, which way the fingers and the back of the hand point, how far it is closed, how much it is there (0: hanging), and where the elbow would like to be.
        struct Hold { var at: V3, fingers: V3, back: V3, shut: Float = 0, w: Float = 1, elbow: V3? = nil }
        /// A boot that is put somewhere: the ankle.
        struct Step { var ankle: V3, yaw: Float, w: Float = 1, tilt: Float = 0 }
        var hands: (Hold?, Hold?) = (nil, nil), steps: (Step?, Step?) = (nil, nil), knees: V3?
        /// The upper body, from the hips: forward, to their left, and turned to their left. Radians.
        var bend = V3.zero
        /// Where they look: to their left and down. nil: about them, as people do.
        var look: SIMD2<Float>?
        /// Where the middle between the eyes is, and how much: the whole body goes there, as when somebody sits down. Hands and boots stay where they are put.
        var eyes: (at: V3, w: Float)?
        /// The legs stand, however the body is moved: no walking on the way into a car.
        var rooted = false
    }
    /// The player's own body without its head, for when the eye is where the head is.
    var headless = false
    private var pal: One?, asked = false, party: (index: Int, at: Int, stand: float4x4, far: Float)?
    /// The finished head is drawn on him by the city in this picture: his light one stays away.
    var bare = false
    /// Reads Sam, away from the picture.
    func call() { guard !asked else { return }; asked = true; let s = store; s.line.async { [weak self] in let o = s.whole("sam"); DispatchQueue.main.async { guard let self, let o else { return }; self.join(o, s.device, stranger: false); self.pal = o } } }
    var friendly: Bool { pal != nil }
    /// After `prepare`: where he stands and how chest and skull carry his head, for FaceModel.street and bow. Nil when he is not in the picture or farther than `reach`, or shows the back of his head.
    func friend(_ eye: V3, reach: Float) -> (stand: float4x4, chest: float4x4, skull: float4x4)? {
        guard let p = party, let e = pal?.file.eyes, p.far < reach else { return nil }
        var mid = matrix_identity_float4x4; mid.columns.3 = V4(e[0], e[1], e[2], 1)
        let skull = bone(0, p.at) * mid, m = p.stand * skull, front = -m.columns.1.xyz
        return simd_dot(front, simd_normalize(eye - m.columns.3.xyz)) > -0.72 ? (p.stand, bone(2, p.at) * mid, skull) : nil
    }
    /// By Folk.figure.
    var poses: [Int: Pose] = [:]
    /// How high the ground is, for boots on a kerb or a slope. Nil: flat.
    var ground: ((SIMD2<Float>) -> Float)?
    /// The finished head (Face.swift) from the folder beside the walkers, once it has been read; it takes the place of the light one on whoever is nearest, when they are nearer than `reach`.
    private(set) var face: FaceModel?
    var reach: Float = 3.4
    /// nil: the finished head only while its face can be seen; from behind the light one looks the same and costs a quarter. true: always, when near.
    var always: Bool?
    /// The city's even light has the street lamps in it already. The finished head shapes itself by the lamps, so it gets less of the even light, and lamps as strong as they are in there.
    var lamplight: Float = 0.55, even: Float = 0.8
    /// A lit ceiling people walk under: x from, x to, y from, y to; its light, and how high. The light in the air is too coarse to know it. city/Roam.swift says what it is and how bright just now.
    var ceiling: (roof: V4, bulbs: V4)?
    private func bulbs(_ p: V3) -> (V4, V4) { guard let c = ceiling, c.bulbs.y > 0.001 else { return (.zero, .zero) }; let d = simd_length(SIMD2<Float>(max(c.roof.x - p.x, 0, p.x - c.roof.y), max(c.roof.z - p.y, 0, p.y - c.roof.w))); return d > 12 ? (.zero, .zero) : (c.roof, V4(c.bulbs.xyz * (1 - simd_smoothstep(8, 12, d)), c.bulbs.w)) }
    /// 2 finely, 1 with fewer hairs and one shadow, for a phone that is late: App/Governor.swift. A head that is in the picture keeps what it has.
    var wheelLevel = 2
    /// Off: everybody keeps the light head, which costs next to nothing. A head already in the picture stays until it is out of it, so nobody sees it change. A small phone never loads the finished one (Means.size).
    var finished = true
    private var faced = false, pivot = V3(), coat: ((MTLRenderCommandEncoder, float4x4) -> Void)?
    // the finished head at the wheel, for whoever looks from outside: see `wheel`
    /// For the tests: how often a head of Jules's own went into the last picture, on foot or at the wheel, light or finished. Never more than one.
    private(set) var heads = 0
    private var wheeled = false, carried: (chest: float4x4, skull: float4x4)?
    /// How many triangles the last picture took.
    private(set) var drawn = 0
    private let memory: [MTLBuffer], shade: MTLTexture; private var strips: [Int: MTLBuffer] = [:]
    private let near: MTLDepthStencilState, samples: Int
    private var states: [String: MTLRenderPipelineState] = [:], turn = 0, now: [Now] = []
    private static let size = MemoryLayout<Walker>.stride + 27 * 16, room = (size + 255) / 256 * 256, most = 40
    private static let kinds = ["parka": 0, "jeans": 1, "skin": 2, "neck": 2, "hand": 2, "tint": 3, "eye": 4]

    /// Nil when the file is not there or the library has no such drawing in it; the city then keeps its old figure.
    init?(device: MTLDevice, library: MTLLibrary, folder: URL, name: String = "jules", queue: MTLCommandQueue, hdr: MTLPixelFormat, samples: Int) {
        let store = Store(folder: folder, device: device, queue: queue); self.store = store
        guard let first = store.whole(name) else { return nil }
        self.samples = samples
        memory = (0..<3).compactMap { _ in device.makeBuffer(length: Self.room * Self.most, options: .storageModeShared) }
        let td = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .depth32Float, width: 1024, height: 1024, mipmapped: false); td.usage = [.renderTarget, .shaderRead]; td.storageMode = .private
        let s = MTLDepthStencilDescriptor(); s.depthCompareFunction = .less; s.isDepthWriteEnabled = true
        guard memory.count == 3, let t = device.makeTexture(descriptor: td), let n = device.makeDepthStencilState(descriptor: s) else { return nil }
        (shade, near) = (t, n)
        join(first, device)
        func state(_ n: String, _ v: String, _ p: String?, _ count: Int) -> Bool {
            let d = MTLRenderPipelineDescriptor(); d.label = n; d.depthAttachmentPixelFormat = .depth32Float; d.rasterSampleCount = count
            guard let a = library.makeFunction(name: v) else { return false }
            d.vertexFunction = a
            if let p { guard let b = library.makeFunction(name: p) else { return false }; d.fragmentFunction = b; d.colorAttachments[0].pixelFormat = hdr }
            states[n] = try? device.makeRenderPipelineState(descriptor: d)
            return states[n] != nil
        }
        for (tag, n) in [("", samples), ("-mirror", 2)] {
            guard state("cloth" + tag, "julesClothVertex", "julesFragment", n), state("stiff" + tag, "julesStiffVertex", "julesFragment", n), state("hair" + tag, "julesHairVertex", "julesHairFragment", n) else { return nil }
        }
        let d = MTLRenderPipelineDescriptor(); d.label = "drip"; d.depthAttachmentPixelFormat = .depth32Float; d.rasterSampleCount = samples; d.vertexFunction = library.makeFunction(name: "julesDripVertex"); d.fragmentFunction = library.makeFunction(name: "julesDripFragment"); d.colorAttachments[0].pixelFormat = hdr
        let c = d.colorAttachments[0]!; c.isBlendingEnabled = true; (c.sourceRGBBlendFactor, c.destinationRGBBlendFactor) = (.one, .oneMinusSourceAlpha); if d.vertexFunction != nil { states["drip"] = try? device.makeRenderPipelineState(descriptor: d) }
        guard state("cloth-dark", "julesClothDark", nil, 1), state("stiff-dark", "julesStiffDark", nil, 1), state("hair-dark", "julesHairDark", nil, 1) else { return nil }
        wear(folder.deletingLastPathComponent().appendingPathComponent(name), device, queue, library, hdr)
        // the strangers, once somebody asks for one, while the city goes on; the plain walkers are there until then. All of them light, 3 MB each: see the end of this file
        let rest = ((try? FileManager.default.contentsOfDirectory(atPath: folder.path)) ?? []).filter { $0.hasSuffix(".json") && $0 != "\(name).json" && $0 != "sam.json" }.map { String($0.dropLast(5)) }.sorted()
        fetch = { [weak self] in
            store.line.async {
                let all = rest.compactMap { n in autoreleasepool { store.light(n) } }, cars = all.compactMap { o in autoreleasepool { Rider(o, store, whole: false) } }
                DispatchQueue.main.async { guard let self else { return }; for o in all { self.join(o, device) }; self.riders = cars }
            }
        }
    }
    private let store: Store
    private var whole: [String: Near] = [:], busts: [String: Near] = [:], last = 0.0          // whoever is near just now, as their file has them; in cars only head and coat
    private var fetch: (() -> Void)?
    // people in cars: see the end of this file
    private var riders: [Rider] = [], sitting: [Int: Sitting] = [:], mine: Rider?, own: Sitting?, driven = false, within: Float = 0, seated: [(Now, Rider, Rider.Way, Int)] = [], eye = V3(repeating: 1e9), wasAt: Float = 0
    private lazy var seats: [MTLBuffer] = (0..<3).compactMap { _ in memory[0].device.makeBuffer(length: Self.room * Self.places * 2, options: .storageModeShared) }
    private func join(_ o: One, _ device: MTLDevice, stranger: Bool = true) {
        for k in Set(o.file.hair.map(\.points)) where strips[k] == nil {     // sixteen hairs at a time
            var i: [UInt16] = []
            for a in 0..<16 { for q in 0..<k - 1 { let b = UInt16(a * 2 * k + q * 2); i += [b, b + 1, b + 2, b + 2, b + 1, b + 3] } }
            strips[k] = device.makeBuffer(bytes: i, length: i.count * 2, options: .storageModeShared)
            // the same hairs with every second point left out, for all but the closest look
            guard k % 2 == 1 else { continue }; i = []
            for a in 0..<16 { for q in stride(from: 0, to: k - 1, by: 2) { let b = UInt16(a * 2 * k + q * 2), c = b + 4; i += [b, b + 1, c, c, b + 1, c + 1] } }
            strips[-k] = device.makeBuffer(bytes: i, length: i.count * 2, options: .storageModeShared)
        }
        if stranger { ones.append(o) }
    }
    private struct Neck: Decodable { let pivot: V3 }
    private func wear(_ folder: URL, _ device: MTLDevice, _ queue: MTLCommandQueue, _ library: MTLLibrary, _ hdr: MTLPixelFormat) {
        guard Means.size != .small, ones[0].file.eyes?.count == 3, abs((ones[0].file.size ?? 1) - 1) < 0.001, let j = try? Data(contentsOf: folder.appendingPathComponent("face.json")), let n = try? JSONDecoder().decode(Neck.self, from: j) else { return }
        let samples = samples
        DispatchQueue.global(qos: .utility).async { [weak self] in
            guard let f = try? FaceModel(folder: folder, device: device, queue: queue, library: library, samples: samples, hdr: hdr) else { return }
            DispatchQueue.main.async { self?.pivot = n.pivot; f.shirt = false; let coat: (MTLRenderCommandEncoder, float4x4) -> Void = { [weak self] e, m in self?.over(e, m) }; self?.coat = coat; f.occluders = coat; self?.face = f }
        }
    }

    private static func cubic(_ t: Float) -> V4 { let a = t * t, b = a * t; return V4(-0.5 * b + a - 0.5 * t, 1.5 * b - 2.5 * a + 1, -1.5 * b + 2 * a + 0.5 * t, 0.5 * b - 0.5 * a) }

    /// Once a frame, before anything is drawn. lamps: xyz, 1 = tall sodium, 0 = old lantern; the nearest are picked here. tall: the picture's height in dots; scale: the lens's own (Lens.scale.y). spots: where the loaded blocks took their reflections.
    func prepare(_ c: MTLCommandBuffer, _ folk: [Folk], lamps: [V4], eye: V3, time: Float, rain: Float, scale: Float, tall: Float, spots: [(Room, Int, V3)]) {
        turn = (turn + 1) % memory.count; now = []; party = nil; bare = false; drawn = 0; marks = []; heads = 0; self.eye = eye; if off { seated = []; return }
        forget(); sit(lamps, time: time, scale: scale, tall: tall, spots: spots)
        var next: [Gait] = []
        func order(_ w: Folk) -> Float { w.figure == Self.figure ? -1 : simd_distance_squared(w.at, eye) }          // the player's own first: the lamp's shadow and the finished head are theirs
        for w in folk.filter({ ($0.figure == Self.friend ? pal != nil : $0.figure >= Self.figure && ($0.figure - Self.figure) % 100 < ones.count) && simd_distance_squared($0.at, eye) < 125 * 125 }).sorted(by: { order($0) < order($1) }).prefix(Self.most) {
            let his = w.figure == Self.friend, who = his ? -1 : (w.figure - Self.figure) % 100, change = his ? 0 : (w.figure - Self.figure) / 100, far = max(0.4, simd_distance(w.at + V3(0, 0, 1.3), eye)), one_ = his ? pal! : who == 0 ? ones[0] : closer(ones[who], far)?.one ?? ones[who], file = one_.file, data = one_.data
            var u = Walker()
            u.at = V4(w.at, w.yaw)
            func four(_ x: Float, _ n: Int, _ from: Int) -> (SIMD4<UInt32>, V4) {
                let y = (x - x.rounded(.down)) * Float(n), i = Int(y), f = y - Float(i)
                return (SIMD4<UInt32>((0..<4).map { UInt32(from + (i + $0 - 1 + n) % n) }), Self.cubic(f))
            }
            // the one from the last picture who stood nearest
            var g = Gait(who: who, at: w.at, time: w.time); let last = gaits.indices.filter { gaits[$0].who == who }.min { simd_distance_squared(gaits[$0].at, w.at) < simd_distance_squared(gaits[$1].at, w.at) }
            if let i = last, simd_distance(gaits[i].at, w.at) < 1, abs(w.time - gaits[i].time) < 0.5 { g = gaits.remove(at: i) }
            let dt = max(0, w.time - g.time), step = V3(w.at.x - g.at.x, w.at.y - g.at.y, 0), far1 = simd_length(step), pace = dt > 0 ? far1 / dt : 0
            if dt > 0 {
                if pace > 0.25, !g.going {                                   // off they go: the boot farther behind is lifted first
                    let d = step / far1, l = simd_dot(g.feet.0.at, d), r = simd_dot(g.feet.1.at, d); g.phase = g.fresh ? w.walked / file.loop : l < r - 0.04 ? 0.70 : 0.20
                }
                g.going = pace > 0.25; g.speed += (step / dt - g.speed) * min(1, dt * 12)
                move(&g, w, file, pace, far1, dt)
            }
            let run = file.more?.first { $0.name == "run" }, rests = file.more?.first { $0.name == "pocket" }, act = poses[w.figure]
            let s = min(1, max(0, g.still)), k = s * s * (3 - 2 * s), r = run == nil ? 0 : g.run * (1 - k), o = rests == nil || g.run > 0 ? 0 : g.pocket * k
            let a = four(g.phase, file.walk, 0), b = four(w.time / file.standSeconds, file.stand, file.walk), c = r > 0 ? four(g.phase, run!.count, run!.first) : o > 0 ? four(w.time / rests!.seconds, rests!.count, rests!.first) : (.zero, .zero)
            (u.frame, u.share) = ((a.0, b.0, c.0), (a.1 * (1 - k - r), b.1 * (k - o), c.1 * (r + o)))
            let l = lamps.sorted { simd_distance_squared($0.xyz, w.at) < simd_distance_squared($1.xyz, w.at) }.prefix(4), dim = V4(0, 0, -1e4, 0)
            func lamp(_ i: Int) -> V4 { i < l.count ? l[l.startIndex + i] : dim }
            u.lamp = (lamp(0), lamp(1), lamp(2), lamp(3))
            let first = now.isEmpty, lit = first && !l.isEmpty && simd_distance(lamp(0).xyz, w.at) < 26
            if lit {                                                        // the nearest lamp's own view of them
                let p = w.at + V3(0, 0, 0.86), f = simd_normalize(p - lamp(0).xyz), d = simd_distance(p, lamp(0).xyz), r = simd_normalize(simd_cross(f, abs(f.z) > 0.95 ? V3(0, 1, 0) : V3(0, 0, 1))), v = simd_cross(r, f), n = max(0.2, d - 1.1), z = d + 1.1, g = max(0.5, d) / 1.06, a = z / (z - n)
                u.dark = float4x4(rows: [V4(r * g, -g * simd_dot(r, lamp(0).xyz)), V4(v * g, -g * simd_dot(v, lamp(0).xyz)), V4(f * a, -a * simd_dot(f, lamp(0).xyz) - a * n), V4(f, -simd_dot(f, lamp(0).xyz))])
            }
            u.info = V4(time, rain, k, lit ? 1 : 0); (u.roof, u.bulbs) = bulbs(w.at)
            u.skull = V4(file.skull[0], file.skull[1], file.skull[2], 1 / hairs(far).squareRoot())
            u.pixel = V4(2 / (scale * tall), Float(samples), 0, 0)
            // what the wet cloth reflects: the two nearest places where a reflection was taken, as for the cars
            var best: [(Room, Int, Float)] = []
            for s in spots { let k = simd_distance(s.2, w.at + V3(0, 0, 1)); if best.count < 3 || k < best[2].2 { best.append((s.0, s.1, k)); best.sort { $0.2 < $1.2 }; if best.count > 3 { best.removeLast() } } }
            guard let one = best.first else { continue }
            var two = one; u.near.x = Float(one.1)
            if best.count > 1 { two = best[1]; let edge = best.count > 2 ? best[2].2 : two.2 + 10, x = max(0.001, edge - one.2), y = max(0, edge - two.2); u.near.y = Float(two.1); u.near.z = y / (x + y) }
            u.going = V4(g.speed, 0)
            let at = now.count * Self.room, p = memory[turn].contents() + at
            let rows = (p + MemoryLayout<Walker>.stride).bindMemory(to: V4.self, capacity: 27), track = (data.contents() + file.track).bindMemory(to: V4.self, capacity: (file.walk + file.stand) * 18), all: [(Int, Float)] = (0..<12).compactMap { i in let g = (i < 4 ? u.share.0 : i < 8 ? u.share.1 : u.share.2)[i & 3]; return g == 0 ? nil : (Int((i < 4 ? u.frame.0 : i < 8 ? u.frame.1 : u.frame.2)[i & 3]), g) }
            for b in 0..<9 {
                var q = V4.zero, t = V4.zero, hold = V4.zero
                for (n, g) in all {
                    var x = track[(n * 9 + b) * 2]; if hold == .zero { hold = x } else if simd_dot(x, hold) < 0 { x = -x }
                    q += x * g; t += track[(n * 9 + b) * 2 + 1] * g
                }
                let m = float3x3(simd_quatf(vector: simd_normalize(q))), r = V3(file.rest[b][0], file.rest[b][1], file.rest[b][2]), o = t.xyz - m * r
                for i in 0..<3 { rows[b * 3 + i] = V4(m.columns.0[i], m.columns.1[i], m.columns.2[i], o[i]) }
            }
            plant(&g, file, w, k, dt, rows, &u); reach(&g, act, file, w, all, data, rows, &u)
            if let r = one_.roof { let p = V4(r.xyz, 1), h = V3(simd_dot(rows[12], p), simd_dot(rows[13], p), simd_dot(rows[14], p)), c = cos(w.yaw), s = sin(w.yaw); u.nape = V4(u.at.xyz + V3(c * h.x - s * h.y, s * h.x + c * h.y, h.z), -r.w) }
            g.at = w.at; g.time = w.time; g.fresh = false; next.append(g)
            p.copyMemory(from: &u, byteCount: MemoryLayout<Walker>.stride)
            now.append(Now(at: at, one: one_, star: who == 0, coat: change == 0 ? nil : Self.lend(ones[1 + (who - 1 + change * 3) % (ones.count - 1)].file, to: file), far: far, dark: Float4x4Box(u.dark, lit), a: one.0, b: two.0))
            if his { var m = float4x4(simd_quatf(angle: u.at.w, axis: V3(0, 0, 1))); m.columns.3 = V4(u.at.xyz, 1); party = (now.count - 1, at, m, far) }
            // the ground under them
            func over(_ b: Int, _ p: V3) -> V3 { let q = V4(p - V3(file.rest[b][0], file.rest[b][1], file.rest[b][2]) + V3(file.rest[b][0], file.rest[b][1], file.rest[b][2]), 1), h = V3(simd_dot(rows[b * 3], q), simd_dot(rows[b * 3 + 1], q), simd_dot(rows[b * 3 + 2], q)); let c = cos(w.yaw), s = sin(w.yaw); return V3(c * h.x - s * h.y, s * h.x + c * h.y, h.z) + w.at }
            func flat(_ m: V3, _ along: V3, _ wide: Float, _ long: Float, _ dark: Float) { let d = simd_normalize(V3(along.x, along.y, 0)), s = V3(-d.y, d.x, 0); marks.append(RoadMark(m: float4x4(V4(s * wide, 0), V4(d * long, 0), V4(0, 0, 1, 0), V4(m.x, m.y, w.at.z + 0.010, 1)), color: V4(dark, 0, 0, 0))) }
            for b in [5, 6] {
                let heel = V3(file.rest[b][0], file.rest[b][1] + 0.03, 0.0), toe = V3(file.rest[b + 2][0] * 1.06, file.rest[b + 2][1] - 0.07, 0.0), p = over(b, heel), q = over(b + 2, toe), high = max(0, min(p.z, q.z) - w.at.z)
                flat((p + q) / 2, q - p, 0.085 + high * 0.3, simd_distance(p, q) * 0.5 + 0.05, 0.85 / (1 + high * 22))
            }
            flat(w.at, V3(sin(w.yaw), -cos(w.yaw), 0), 0.42, 0.42, 0.40)
            for i in 0..<min(2, l.count) {
                let g = lamp(i), to = V3(w.at.x - g.x, w.at.y - g.y, 0), d = simd_length(to), h = max(1.9, g.z - w.at.z); guard d > 0.6, d < 15 else { continue }
                let long = min(3.2, 1.6 * d / (h - 1.6)), k = (i == 0 ? 0.50 : 0.32) * min(1, 9 / (d + 2)); flat(w.at + to / d * long * 0.5, to, 0.26 + 0.06 * long, long * 0.62, k)
            }
        }
        gaits = next
        guard let one = now.first, one.dark.on else { return }
        let d = MTLRenderPassDescriptor(); d.depthAttachment.texture = shade; d.depthAttachment.loadAction = .clear; d.depthAttachment.clearDepth = 1; d.depthAttachment.storeAction = .store
        guard let e = c.makeRenderCommandEncoder(descriptor: Meter.mark(d, "walker shade")) else { return }
        e.label = "jules shade"; e.setDepthStencilState(near); e.setDepthBias(1, slopeScale: 1.6, clamp: 0.01)
        dark(e, one.dark.m, only: 0); e.endEncoding()
    }
    private static func ease(_ a: Float, _ b: Float, _ x: Float) -> Float { simd_smoothstep(a, b, x) }
    /// From how fast somebody goes over the ground: whether they stand, walk or run, how long their steps are, how they lean, where they look.
    private func move(_ g: inout Gait, _ w: Folk, _ file: File, _ pace: Float, _ far: Float, _ dt: Float) {
        func to(_ x: inout Float, _ want: Float, _ rate: Float) { x += min(rate * dt, max(-rate * dt, want - x)) }
        let run = file.more?.first { $0.name == "run" }, own = file.more != nil, usual = file.pace ?? 1.3, act = poses[w.figure], first = g.fresh
        g.fast += (pace - g.fast) * min(1, dt * 10)
        let want = act?.rooted == true ? 1 : own ? 1 - Self.ease(0.12, 0.75, g.fast) : w.still; if first { g.still = want } else if own { to(&g.still, want, 4.5) } else { g.still = want }
        to(&g.run, run != nil && g.pocket <= 0 ? Self.ease(2.1, 2.9, g.fast) : 0, 3.2)
        // slower goes with shorter steps and faster with longer ones, as well as with fewer and more of them
        func round(_ loop: Float, _ v: Float) -> Float { own ? loop * min(1.10, max(0.70, (g.fast / v).squareRoot())) : loop }
        let a = round(file.loop, usual), b = run.map { round($0.loop, $0.loop / $0.seconds) } ?? a
        let goes = a + (b - a) * g.run, made = file.loop + ((run?.loop ?? file.loop) - file.loop) * g.run          // metres in a double step: now, and as it was recorded
        g.sway += (g.other * V4(0.012, 0.012, 0.022, 0.030) * (1 - g.still) - g.sway) * min(1, dt * 5); let odd = 1 + g.sway.w
        g.phase += far / (goes * odd); g.phase -= g.phase.rounded(.down); g.long = goes * odd / made
        g.stood = pace < 0.1 && act == nil ? g.stood + dt : 0; to(&g.pocket, g.stood > 5 ? 1 : 0, g.stood > 0 ? 0.9 : 3)
        // they lean into what is about to change: setting off, stopping, a bend
        let c = cos(w.yaw), s = sin(w.yaw), h = min(dt, 0.1) / 4, push = (g.speed - g.before) / max(dt, 0.001); g.before = g.speed
        let aim = own ? SIMD2(c * push.x + s * push.y, c * push.y - s * push.x) * 0.020 + SIMD2(0, -0.010 * g.fast * g.run) : .zero, most = simd_length(aim), goal = most > 0.10 ? aim * (0.10 / most) : aim
        for _ in 0..<4 { g.tip += ((goal - g.lean) * 90 - g.tip * 17) * h; g.lean += g.tip * h }
        // and look about: at rest farther and longer than on the move; in the rain with the head a little down
        var eyes = act?.look ?? .zero
        if act?.look == nil, own { let every: Float = g.still > 0.5 ? 3.4 : 4.7, x = w.time / every, n = Int(x), t = (x - Float(n)) * every, r = Self.chance(n * 131 + g.who), q = Self.chance(n * 17 + 5); eyes = r < 0.45 || t > (g.still > 0.5 ? 2.6 : 1.3) ? SIMD2(0, 0.03) : SIMD2((q * 2 - 1) * (g.still > 0.5 ? 0.75 : 0.38), 0.10 * r - 0.03) }
        for _ in 0..<4 { g.turning += ((eyes - g.look) * 36 - g.turning * 12) * h; g.look += g.turning * h }
    }
    /// Shortest turn from one way to another.
    private static func arc(_ a: V3, _ b: V3) -> simd_quatf { let x = simd_normalize(a), y = simd_normalize(b), d = simd_dot(x, y); return d < -0.9999 ? simd_quatf(angle: .pi, axis: simd_normalize(simd_cross(x, abs(x.z) < 0.9 ? V3(0, 0, 1) : V3(1, 0, 0)))) : simd_quatf(vector: simd_normalize(V4(simd_cross(x, y), 1 + d))) }
    /// Everything that is not in the pictures: the upper body bent, the head turned, a hand on something, a boot put somewhere. After the boots have found their places.
    private func reach(_ g: inout Gait, _ act: Pose?, _ file: File, _ w: Folk, _ all: [(Int, Float)], _ data: MTLBuffer, _ rows: UnsafeMutablePointer<V4>, _ u: inout Walker) {
        let c = cos(w.yaw), s = sin(w.yaw)
        func home(_ p: V3) -> V3 { V3(c * p.x + s * p.y, c * p.y - s * p.x, p.z) }
        func inside(_ p: V3) -> V3 { home(p - u.at.xyz) }
        func turn(_ b: Int, _ q: simd_quatf, _ o: V3) { let r = float3x3(q), m = r * float3x3(rows: [rows[b * 3].xyz, rows[b * 3 + 1].xyz, rows[b * 3 + 2].xyz]), t = r * (V3(rows[b * 3].w, rows[b * 3 + 1].w, rows[b * 3 + 2].w) - o) + o; for i in 0..<3 { rows[b * 3 + i] = V4(m.columns.0[i], m.columns.1[i], m.columns.2[i], t[i]) } }
        func at(_ b: Int) -> V3 { let q = V4(file.rest[b][0], file.rest[b][1], file.rest[b][2], 1); return V3(simd_dot(rows[b * 3], q), simd_dot(rows[b * 3 + 1], q), simd_dot(rows[b * 3 + 2], q)) }
        // empty hands: the fingers hang half open and close a little late behind the swing of the arm
        if file.palms != nil { let goes = (1 - g.still) * (1 - g.run), a = 2 * .pi * (g.phase - 0.09), slow = 0.03 * sin(w.time * 0.7 + Float(g.who)); u.lean.z = 0.10 + slow - 0.09 * cos(a) * goes + 0.35 * g.run; u.lean.w = 0.13 - slow + 0.09 * cos(a) * goes + 0.35 * g.run }
        if let from = file.limbs, let act = act ?? (simd_length_squared(g.sway.xyz) > 1e-7 ? Pose() : nil) {
            let bend = act.bend + g.sway.xyz * (act.rooted ? 0 : 1)
            let table = (data.contents() + from).bindMemory(to: V4.self, capacity: 12)
            var j = [V3](repeating: .zero, count: 12); for (n, k) in all { for i in 0..<12 { j[i] += table[n * 12 + i].xyz * k } }
            let pivot = (j[3] + j[9]) / 2 + V3(0, 0, 0.10), q = simd_quatf(angle: bend.z, axis: V3(0, 0, 1)) * simd_quatf(angle: bend.x, axis: V3(1, 0, 0)) * simd_quatf(angle: bend.y, axis: V3(0, 1, 0))
            if simd_length_squared(bend) > 1e-7 {
                u.spine = q.vector; u.pivot = V4(pivot, 1); for b in 0..<5 { turn(b, q, pivot) }
                for i in [0, 1, 2, 6, 7, 8] { j[i] = pivot + q.act(j[i] - pivot) }
            }
            if let e = act.eyes, let r = file.eyes { let q = V4(r[0], r[1], r[2], 1), x = simd_dot(rows[0], q), y = simd_dot(rows[1], q), z = simd_dot(rows[2], q); u.at += V4((e.at - V3(c * x - s * y, s * x + c * y, z) - u.at.xyz) * e.w, 0) }
            func limb(_ a: V3, _ b: V3, _ e: V3, to: V3, pole: V3, give: Float) -> Limb {
                let l1 = simd_distance(a, b), l2 = simd_distance(b, e); var from = a, way = to - a, d = simd_length(way); way /= max(d, 1e-4)
                let short = min(give, max(0, d - (l1 + l2) * 0.985)); from += way * short; d = min((l1 + l2) * 0.997, max(abs(l1 - l2) + 0.03, d - short))
                let x = (l1 * l1 - l2 * l2 + d * d) / (2 * d), high = max(0, l1 * l1 - x * x).squareRoot(); var side = pole - way * simd_dot(pole, way); side = simd_length_squared(side) > 1e-6 ? simd_normalize(side) : V3(0, 1, 0)
                let mid = from + way * x + side * high, up = Self.arc(b - a, mid - from), down = Self.arc(up.act(e - b), from + way * d - mid) * up
                return Limb(a: V4(a, 1), b: V4(b, 0), to: V4(from, 0), mid: V4(mid, 0), up: up.vector, down: down.vector)
            }
            for (i, h) in [act.hands.0, act.hands.1].enumerated() {
                guard let h, h.w > 0.001, let p = file.palms, p.count == 2 else { continue }
                let b = 3 + i, side: Float = i == 0 ? 1 : -1, wrist = at(b), k = file.size ?? 1
                func frame(_ f: V3, _ b: V3) -> float3x3 { let t = simd_normalize(f), n = simd_normalize(b - t * simd_dot(b, t)); return float3x3(simd_cross(n, t), n, t) }
                let rest = frame(V3(p[i][0], p[i][1], p[i][2]), V3(p[i][3], p[i][4], p[i][5])), goal = simd_quatf(frame(home(h.fingers), home(h.back)) * rest.transpose)
                let was = simd_quatf(float3x3(rows: [rows[b * 3].xyz, rows[b * 3 + 1].xyz, rows[b * 3 + 2].xyz])), now = simd_slerp(was, goal, h.w)
                let to = simd_mix(wrist, inside(h.at) - goal.act(V3(p[i][6], p[i][7], p[i][8]) * k), V3(repeating: h.w))
                let l = limb(j[i * 6], j[i * 6 + 1], j[i * 6 + 2], to: to, pole: h.elbow.map(home) ?? V3(0.40 * side, 0.45, -1), give: 0.07)
                turn(b, now * was.inverse, wrist); let end = V4(l.mid.xyz + simd_quatf(vector: l.down).act(j[i * 6 + 2] - j[i * 6 + 1]) - wrist, 0); for r in 0..<3 { rows[b * 3 + r].w += end[r] }
                if i == 0 { u.limb.0 = l; u.lean.z = h.shut * h.w } else { u.limb.1 = l; u.lean.w = h.shut * h.w }
            }
            for (i, f) in [act.steps.0, act.steps.1].enumerated() {
                guard let f, f.w > 0.001 else { continue }
                let b = 5 + i, a = i * 6 + 3, side: Float = i == 0 ? 1 : -1, was = at(b), to = simd_mix(was, inside(f.ankle), V3(repeating: f.w)), l = limb(j[a], j[a + 1], j[a + 2], to: to, pole: act.knees.map(home) ?? V3(0.12 * side, -1, 0.15), give: 0.02)
                if i == 0 { u.limb.2 = l; (u.leg.0, u.leg.1) = (.zero, .zero) } else { u.limb.3 = l; (u.leg.2, u.leg.3) = (.zero, .zero) }
                var t = f.yaw - w.yaw; t -= 2 * .pi * (t / (2 * .pi)).rounded(); let q = simd_quatf(angle: t * f.w, axis: V3(0, 0, 1)) * simd_quatf(angle: f.tilt * f.w, axis: V3(1, 0, 0)), end = l.mid.xyz + simd_quatf(vector: l.down).act(j[a + 2] - j[a + 1])
                for x in [b, b + 2] { turn(x, q, was); for r in 0..<3 { rows[x * 3 + r].w += end[r] - was[r] } }
            }
            if act.steps.0 != nil && act.steps.1 == nil { u.limb.3 = Limb(a: V4(j[9], 1), b: V4(j[10], 0), to: V4(j[9], 0), mid: V4(j[10], 0)) }; if act.steps.1 != nil && act.steps.0 == nil { u.limb.2 = Limb(a: V4(j[3], 1), b: V4(j[4], 0), to: V4(j[3], 0), mid: V4(j[4], 0)) }
        }
        if simd_length_squared(g.look) > 1e-7 {
            func q(_ k: Float) -> simd_quatf { simd_quatf(angle: g.look.x * k, axis: V3(0, 0, 1)) * simd_quatf(angle: g.look.y * k, axis: V3(1, 0, 0)) }
            // the neck twists along its own length, however far it leans, so its foot stays in the collar and the skull on top of it; the head does the rest up there
            let o = at(1), up = simd_normalize(at(0) - o), n = simd_quatf(angle: g.look.x * 0.45, axis: up) * simd_quatf(angle: g.look.y * 0.35, axis: V3(1, 0, 0))
            turn(1, n, o); turn(0, n, o); turn(0, q(1) * n.inverse, at(0))
            if file.hood == true { u.hood = q(0.92).vector; let c = at(0); u.nape = V4(c.x, c.y, at(1).z, 1) }          // a hood that is up goes with the head, a little less than all the way, round the head's own axis: whoever stoops has it well in front of the shoulders
        }
        (u.lean.x, u.lean.y) = (g.lean.x, g.lean.y)
        for b in 0..<9 { rows[b * 3] += rows[b * 3 + 2] * g.lean.x; rows[b * 3 + 1] += rows[b * 3 + 2] * g.lean.y }
    }
    /// A boot on the ground stays there while the body goes over it. It is lifted when the picture lifts it, or when it has been left too far behind or too far turned; one at a time.
    private func height(_ p: V3, _ w: Folk) -> Float { guard let ground else { return 0 }; let h = ground(SIMD2(p.x, p.y)) - w.at.z; return abs(h) < 0.32 ? h : 0 }          // a wall or a drop is not a step
    private func plant(_ g: inout Gait, _ file: File, _ w: Folk, _ still: Float, _ dt: Float, _ rows: UnsafeMutablePointer<V4>, _ u: inout Walker) {
        let c = cos(w.yaw), s = sin(w.yaw), fresh = g.fresh
        func out(_ p: V3) -> V3 { V3(c * p.x - s * p.y, s * p.x + c * p.y, p.z) }
        func home(_ p: V3) -> V3 { V3(c * p.x + s * p.y, c * p.y - s * p.x, p.z) }
        func bend(_ a: Float) -> Float { a - 2 * .pi * (a / (2 * .pi)).rounded() }
        func on(_ b: Int, _ p: V3) -> V3 { let q = V4(p, 1); return V3(simd_dot(rows[b * 3], q), simd_dot(rows[b * 3 + 1], q), simd_dot(rows[b * 3 + 2], q)) }
        func rest(_ b: Int) -> V3 { V3(file.rest[b][0], file.rest[b][1], file.rest[b][2]) }
        func move(_ f: inout Gait.Foot, _ b: Int, _ other: Bool) -> (V4, V4) {
            // what stays put is the heel until the sole is down, and then the ball of the foot: the ankle goes on forward as the heel comes up. Longer steps than the recorded ones reach out as much farther before and behind
            let ball = on(b, V3(rest(b + 2).x, rest(b + 2).y, 0)), n = V3(0, (g.long - 1) * (ball.y - rest(b + 2).y) * (1 - still), 0), heel = on(b, V3(rest(b).x, rest(b).y + 0.03, 0)), toe = on(b + 2, V3(rest(b + 2).x * 1.06, rest(b + 2).y - 0.07, 0)), low = min(heel.z, toe.z) - (file.floor?[b] ?? 0.026), stands = still > 0.6, first = !stands && heel.z < toe.z - 0.004, ankle = first ? heel : ball, a = w.at + out(ankle + n)
            if dt > 0 { f.fall += (max(0, (f.was - low) / dt) - f.fall) * min(1, dt * 40) }; f.was = low
            if first != f.heel, f.held, !first, !fresh, !stands { let p = w.at + out(ball + n); onStep?(w.figure, b == 5, .toe, f.hit * 0.55, 0, V3(p.x, p.y, w.at.z + height(p, w))) }
            if first != f.heel { f.heel = first; if f.held { f.at += out(first ? heel - ball : ball - heel) * V3(1, 1, 0) } }
            // a boot half over an edge rests on the higher side of it
            let p1 = w.at + out(ball + n), p2 = w.at + out(heel + n), hard = max(height(p1, w), height(p2, w)); if fresh { f.held = true; f.at = V3(a.x, a.y, w.at.z + hard); f.yaw = w.yaw; f.land = f.at.z; f.up = 0 }
            if f.held {
                f.off = V3(f.at.x - a.x, f.at.y - a.y, abs(f.at.z - w.at.z) < 0.34 ? f.at.z - w.at.z - g_sink : 0); f.twist = bend(f.yaw - w.yaw)
                let gone = simd_length(V3(f.off.x, f.off.y, 0)), lift = !stands && low > 0.012, left = gone > (stands ? 0.045 : 0.34) || abs(f.twist) > (stands ? 0.20 : 0.75)
                // at rest the other one waits its turn; on the move nobody waits
                if lift || left && (!stands || !other) { if !fresh { onStep?(w.figure, b == 5, .lift, min(1, 0.10 + 0.09 * g.fast), 0, f.at) }; f.held = false; f.t = 0; f.from = V3(f.off.x, f.off.y, w.at.z + g_sink + f.off.z); f.land = f.from.z; f.up = 0; f.bent = f.twist; f.long = lift ? 0.24 : stands ? 0.30 : 0.20; f.high = lift ? 0 : min(0.055, 0.02 + gone * 0.12 + abs(f.twist) * 0.04) }
            } else {
                f.t = min(1, f.t + dt / f.long); let k = f.t * f.t * (3 - 2 * f.t); f.off = f.from * (1 - k)
                // it aims for the ground a little ahead of it, and passes over an edge, not through it
                let go = V3(g.speed.x, g.speed.y, 0) * 0.10, fore = max(height(p1 + go, w), height(p2 + go, w)), over = max(hard, fore, height(p1 + go * 0.5, w)) + 0.012 - max(0, low)
                f.land += (w.at.z + (f.t > 0.75 ? hard : fore) - f.land) * min(1, dt * 20)
                let path = (f.from.z * (1 - k) + f.land * k) - w.at.z + f.high * max(0, sin(.pi * f.t)); f.up += (max(0, abs(f.land - f.from.z) > 0.03 || f.up > 0.001 ? over - path : 0) - f.up) * min(1, dt * 24); f.off.z = path + f.up - g_sink; f.twist = f.bent * (1 - k)
                if f.t >= 1, stands || low < 0.008 {
                    let slid: Float = f.sole.map { let p = w.at + out(ball + n) + f.off; return dt > 0 ? simd_length(SIMD2(p.x - $0.x, p.y - $0.y)) / dt : 0 } ?? 0; f.hit = Self.force(fall: f.fall, speed: g.fast, down: f.from.z - (w.at.z + hard)) * (stands ? 0.5 : 1)
                    onStep?(w.figure, b == 5, first ? .heel : .toe, f.hit, min(3, slid), V3(a.x, a.y, w.at.z + hard))
                    f.held = true; f.at = V3(a.x, a.y, w.at.z + hard); f.yaw = w.yaw; if let onFoot { let p = w.at + out(ball + n), q = w.at + out(heel + n); onFoot(w.figure, b == 5, V3(p.x, p.y, w.at.z + height(p, w)), V3(q.x, q.y, w.at.z + height(q, w)), w.yaw, g.fast) }
                    // no step is quite like the one before: how long it is, how far they lean and turn over it
                    g.steps += 1; let c = g.steps * 4 + g.who * 977; g.other = V4(Self.chance(c), Self.chance(c + 1), Self.chance(c + 2), Self.chance(c + 3)) * 2 - 1
                }
            }
            f.sole = w.at + out(ball + n) + f.off
            f.spot = f.held ? f.at : V3(a.x + f.off.x, a.y + f.off.y, f.land)
            let o = home(f.off) + n, knee = (0.38 * max(0, f.off.z)).squareRoot()
            if simd_length_squared(o) > 1e-8 || abs(f.twist) > 1e-4 {
                let q = float3x3(simd_quatf(angle: f.twist, axis: V3(0, 0, 1)))
                for x in [b, b + 2] {
                    let m = q * float3x3(rows: [rows[x * 3].xyz, rows[x * 3 + 1].xyz, rows[x * 3 + 2].xyz]), t = V3(rows[x * 3].w, rows[x * 3 + 1].w, rows[x * 3 + 2].w), to = q * (t - ankle) + ankle + o
                    for i in 0..<3 { rows[x * 3 + i] = V4(m.columns.0[i], m.columns.1[i], m.columns.2[i], to[i]) }
                }
            }
            return (V4(o, f.twist), V4(ankle.x, ankle.y, knee, 0))
        }
        // the hips are as high as the ground under the feet asks: over the standing boot at its height, and on to the other's as the weight goes over to it; never farther above a boot that carries than its heel can rise
        if fresh || abs(g.high - w.at.z) > 0.45 { g.high = w.at.z; g.climb = 0 } else if ground != nil {
            let a = g.feet.0, b = g.feet.1, ab = SIMD2(b.spot.x - a.spot.x, b.spot.y - a.spot.y), l = simd_length_squared(ab), on = l < 0.0004 ? 0.5 : min(1, max(0, simd_dot(SIMD2(w.at.x - a.spot.x, w.at.y - a.spot.y), ab) / l)), k = on * on * (3 - 2 * on)
            var want = a.spot.z * (1 - k) + b.spot.z * k; for f in [a, b] { want = min(want, f.spot.z + 0.065 + (f.held ? 0 : 0.10 * (1 - f.t))) }
            let h = min(dt, 0.1) / 3; for _ in 0..<3 { g.climb += ((want - g.high) * 320 - g.climb * 34) * h; g.high += g.climb * h }
        } else { g.high = w.at.z }
        g.sink = min(0.24, max(-0.24, g.high - w.at.z)); let g_sink = ground == nil ? 0 : g.sink; u.at.z += g_sink
        let l = move(&g.feet.0, 5, !g.feet.1.held), r = move(&g.feet.1, 6, !g.feet.0.held)
        u.leg = (l.0, l.1, r.0, r.1)
    }
    static var many: Float = 0.5, few: Float = 0.25
    /// Bone b of the nearest person, points at rest to where they are in their own frame.
    private func bone(_ b: Int, _ at: Int? = nil) -> float4x4 {
        let r = (memory[turn].contents() + (at ?? now[0].at) + MemoryLayout<Walker>.stride).bindMemory(to: V4.self, capacity: 27)
        return float4x4(rows: [r[b * 3], r[b * 3 + 1], r[b * 3 + 2], V4(0, 0, 0, 1)])
    }
    /// The same ceiling for a finished head, as one broad light.
    func sky(_ p: V3) -> [FaceGlow] {
        let (r, b) = bulbs(p); guard b.y > 0 else { return [] }
        var w = V3.zero, a: Float = 0; for k in 0..<8 { let d = V3(r.x + (r.y - r.x) * (Float(k % 4) + 0.5) / 4, r.z + (r.w - r.z) * (Float(k / 4) + 0.5) / 2, b.w) - p, q = simd_length_squared(d) + 0.3, l = d / q.squareRoot(), g = max(0, l.z) / q * (r.y - r.x) * (r.w - r.z) / 8; w += l * g; a += g }
        return a > 0 ? [FaceGlow(way: simd_normalize(w), color: b.xyz * simd_length(w), broad: 0.7, outside: true)] : []
    }
    /// Straight after prepare and before the picture's pass: the finished head on the nearest person's neck, in the light of the same lamps. air and ground: the city's own.
    func head(_ c: MTLCommandBuffer, view: FaceView, time: Float, rain: Float, posts: [V4], air: (map: MTLTexture, grid: V4), ground: Float) {
        let was = faced; faced = false; if let face, face.riding, !driven { face.leave(); face.straighten(); face.occluders = coat; face.quality = FaceQuality() }
        guard finished || was, !headless, !driven, let f = face, let w = now.first, w.star, w.far < reach + (was ? 0.15 : 0), let e = w.one.file.eyes else { return }
        let u = (memory[turn].contents() + w.at).load(as: Walker.self), eyes = V3(e[0], e[1], e[2]), chest = bone(2), rel = chest.inverse * bone(0)
        var stand = float4x4(simd_quatf(angle: u.at.w, axis: V3(0, 0, 1))), mid = matrix_identity_float4x4
        stand.columns.3 = V4(u.at.xyz, 1); mid.columns.3 = V4(eyes, 1)
        f.place = stand * chest * mid
        f.turn = simd_quatf(float3x3(rel.columns.0.xyz, rel.columns.1.xyz, rel.columns.2.xyz)); f.shift = (rel * V4(pivot + eyes, 1)).xyz - eyes - pivot
        let here = f.place.columns.3.xyz, front = -(f.place * V4(f.turn.act(V3(0, 1, 0)), 0)).xyz
        guard always ?? (simd_dot(front, simd_normalize(view.eye - here)) > (was ? -0.76 : -0.71)) else { return }          // 135 degrees from straight ahead: the hair hides the cheek
        f.lamps.removeAll(keepingCapacity: true)
        for p in posts where simd_distance_squared(p.xyz, here) < 45 * 45 {
            let k = 1 - simd_smoothstep(30, 45, simd_distance(p.xyz, here))
            f.lamps.append(FaceLamp(at: p.xyz, color: FaceLamp.color(p) * k * lamplight, size: p.w > 0.5 ? 0.3 : 0.2))
        }
        f.airMap = (air.map, air.grid, ground, even); f.glows = sky(here); f.probes = (w.a, Int(u.near.x), w.b, Int(u.near.y), u.near.z); f.wet = 0.12 + 0.24 * rain
        f.prepare(c, view: view, time: time); faced = true
    }
    /// The finished head, in the picture's own pass. True when it has drawn: the caller then binds its own things again.
    /// The head leaves its own things where the city keeps "this is the mirror" (vertex buffer 2); left there, whatever is drawn next goes missing.
    private func plainly(_ e: MTLRenderCommandEncoder) { var no: UInt32 = 0; e.setVertexBytes(&no, length: 4, index: 2) }
    func solids(_ e: MTLRenderCommandEncoder) -> Bool { guard faced && !now.isEmpty || wheeled, let face else { return false }; heads += 1; face.solids(e); plainly(e); return true }
    func clear(_ e: MTLRenderCommandEncoder) -> Bool { guard faced && !now.isEmpty || wheeled, let face else { return false }; face.clear(e); plainly(e); return true }
    /// The coat between a lamp and the face. m takes points of the face's own space.
    private func over(_ e: MTLRenderCommandEncoder, _ m: float4x4) {
        guard let f = face, let w = now.first else { return }
        var m = m * f.place.inverse
        e.setVertexBytes(&m, length: 64, index: 2); e.setVertexBuffer(memory[turn], offset: w.at, index: 4); parts(e, w, "-dark", level: 1, mirror: false, head: false)
    }

    /// How many of the hairs are worth drawing from here; those left out make the others wider.
    private func hairs(_ far: Float) -> Float { min(1, max(0.06, (light ? Self.few : Self.many) / far)) }

    /// Into the torch's shadow picture (City.shadows). The depth state is the caller's.
    func shadows(_ e: MTLRenderCommandEncoder, _ m: float4x4) { dark(e, m, only: nil) }
    private func dark(_ e: MTLRenderCommandEncoder, _ m: float4x4, only: Int?) {
        var m = m
        for (i, w) in now.enumerated() where only == nil && w.far < 25 || only == i {
            e.setVertexBytes(&m, length: 64, index: 2); e.setVertexBuffer(memory[turn], offset: w.at, index: 4)
            parts(e, w, "-dark", level: only == nil || light ? 1 : 0, mirror: false)
            hair(e, w, "-dark", share: 0.12, mirror: false)
        }
    }

    /// With the solid things, into the picture and into the wet ground's mirror. air: City's air light, at texture 14 already; buffers 1, 2 and 6 as for the crowd.
    func draw(_ e: MTLRenderCommandEncoder, mirrored: Bool) {
        if !mirrored { ride(e) }
        guard !now.isEmpty else { return }
        e.setVertexTexture(shade, index: 2); e.setFragmentTexture(shade, index: 2)
        for (i, w) in now.enumerated() where !mirrored || w.far < 40 {
            let own = !((faced || headless && w.star) && i == 0 && !mirrored) && !(bare && i == party?.index && !mirrored)          // else Face.swift draws the head
            e.setVertexBuffer(memory[turn], offset: w.at, index: 4); e.setFragmentBuffer(memory[turn], offset: w.at, index: 4)
            let tag = mirrored ? "-mirror" : "", level = w.far > 38 ? 3 : mirrored || light ? (w.far < 12 ? 1 : 2) : w.far < 7 ? 0 : w.far < 18 ? 1 : 2
            var a = w.a.uniforms, b = w.b.uniforms
            e.setFragmentBytes(&a, length: MemoryLayout<RoomU>.stride, index: 2); e.setFragmentBytes(&b, length: MemoryLayout<RoomU>.stride, index: 7); e.setFragmentTexture(w.a.probes, index: 9); e.setFragmentTexture(w.b.probes, index: 15)
            if own, w.star, !mirrored { heads += 1 }; parts(e, w, tag, level: level, mirror: mirrored, head: own); if own, !mirrored || w.far < 12 { hair(e, w, tag, share: hairs(w.far) * (mirrored ? 0.35 : 1), mirror: mirrored) }
        }
    }
    /// After everything solid, where the see-through things go; the caller sets a depth state that reads and does not write.
    func drips(_ e: MTLRenderCommandEncoder) {
        guard let s = states["drip"] else { return }
        for w in now where w.far < 9 {
            let file = w.one.file, data = w.one.data; guard let coat = file.parts.first(where: { $0.cloth != nil }), file.drips.count == 2 else { continue }
            var q = Piece(points: UInt32(coat.points), material: 0, mirror: 0, first: 0), a = w.a.uniforms, b = w.b.uniforms
            e.setRenderPipelineState(s); e.setVertexBuffer(data, offset: coat.cloth!, index: 0); e.setVertexBuffer(data, offset: file.drips[0], index: 3); e.setVertexBuffer(data, offset: coat.look, index: 7); e.setVertexBuffer(memory[turn], offset: w.at, index: 4); e.setVertexBytes(&q, length: MemoryLayout<Piece>.stride, index: 5); e.setFragmentBuffer(memory[turn], offset: w.at, index: 4)
            e.setFragmentBytes(&a, length: MemoryLayout<RoomU>.stride, index: 2); e.setFragmentBytes(&b, length: MemoryLayout<RoomU>.stride, index: 7); e.setFragmentTexture(w.a.probes, index: 9); e.setFragmentTexture(w.b.probes, index: 15)
            e.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4, instanceCount: file.drips[1] * 3)
        }
    }
    private func parts(_ e: MTLRenderCommandEncoder, _ w: Now, _ tag: String, level: Int, mirror: Bool, head: Bool = true) {
        let list = w.one.file.parts; pieces(e, head ? list : list.filter { !["skin", "neck", "eye"].contains($0.material) }, w.one.data, w, tag, level: level, mirror: mirror)
    }
    private func pieces(_ e: MTLRenderCommandEncoder, _ list: [File.Part], _ data: MTLBuffer, _ w: Now, _ tag: String, level: Int, mirror: Bool) {
        var last = ""; let file = w.one.file, pictures = w.one.pictures
        for p in list {
            let i = p.seen(min(level, p.index.count - 1)); guard i[1] > 0, let from = p.cloth ?? p.stiff else { continue }
            let kind = p.cloth == nil ? "stiff" : "cloth"; if kind != last { e.setRenderPipelineState(states[kind + tag]!); last = kind }
            var q = Piece(points: UInt32(p.points), material: UInt32(file.kinds?[p.material] ?? Self.kinds[p.material] ?? 3), mirror: mirror ? 1 : 0, first: 0); q.size.x = file.metres[p.material] ?? 1; q.size.y = p.material == "hand" ? 1 : 0; if p.grip != nil { let l = (memory[turn].contents() + w.at).load(as: Walker.self).lean; q.size.z = p.name.hasSuffix("L") ? l.z : l.w }; if let d = (p.name == "jacket" ? w.coat : nil) ?? p.dye { q.dye = V4(d[0], d[1], d[2], 0) }
            e.setVertexBuffer(data, offset: from, index: 0); if p.cloth == nil { e.setVertexBuffer(data, offset: p.grip ?? from, index: 8) }; e.setVertexBuffer(data, offset: p.look, index: 3); e.setVertexBytes(&q, length: MemoryLayout<Piece>.stride, index: 5)
            q.size.w = p.material == "blouson" ? 1 : 0
            if tag != "-dark" { e.setFragmentBytes(&q, length: MemoryLayout<Piece>.stride, index: 5); let t = pictures[p.material] ?? pictures.values.first!; e.setFragmentTexture(t[0], index: 0); e.setFragmentTexture(t[t.count > 1 ? 1 : 0], index: 1) }
            e.drawIndexedPrimitives(type: .triangle, indexCount: i[1], indexType: .uint32, indexBuffer: data, indexBufferOffset: i[0]); drawn += i[1] / 3
        }
    }
    private func hair(_ e: MTLRenderCommandEncoder, _ w: Now, _ tag: String, share: Float, mirror: Bool, brows: Bool = true, under: (MTLBuffer, Int, Int)? = nil) {
        let file = w.one.file, data = w.one.data
        e.setRenderPipelineState(states["hair" + tag]!); e.setVertexBuffer(data, offset: file.strands, index: 0); defer { if under != nil { e.setVertexBuffer(data, offset: file.strands, index: 0) } }
        for h in file.hair where h.kind == "hair" || brows && tag == "" && w.far < (h.kind == "brow" ? 14 : 5) {
            let fine = min(1, hairs(w.far) * 4); var n = max(1, min(h.strands, Int(Float(h.all ?? h.strands) * (h.kind == "hair" ? share : fine))) / 16)          // brows, lashes and beard thin out later than the hair,
            var q = Piece(points: UInt32(h.points), material: h.kind == "hair" ? 9 : 8, mirror: mirror ? 1 : 0, first: UInt32(h.first)); let thin = h.kind == "hair" ? 1 : (hairs(w.far) / fine).squareRoot() * (h.kind == "beard" ? 0.8 : 1)          // so each stands in for fewer
            q.hair = V4(h.r[0] * thin, h.r[1] * thin, h.grey ?? -1, h.even ?? 0); if let c = h.colour { q.dye = V4(c[0], c[1], c[2], 0) }
            e.setVertexBytes(&q, length: MemoryLayout<Piece>.stride, index: 5); if tag != "-dark" { e.setFragmentBytes(&q, length: MemoryLayout<Piece>.stride, index: 5) }
            if let (own, at, count) = under { if h.kind == "hair" { q.first = 0; n = min(n, count / 16); e.setVertexBuffer(own, offset: at, index: 0) } else { e.setVertexBuffer(data, offset: file.strands, index: 0) } }          // the same hairs as they lie under a hood in a car
            let half = tag != "" || w.far > 1.6 ? strips[-h.points] : nil, long = half == nil ? h.points - 1 : (h.points - 1) / 2
            e.drawIndexedPrimitives(type: .triangle, indexCount: 96 * long, indexType: .uint16, indexBuffer: half ?? strips[h.points]!, indexBufferOffset: 0, instanceCount: n); drawn += 32 * long * n
        }
    }
}

// ---------------------------------------------------------------- people in cars
/// Somebody as they sit: coat and hands from people/sit.py; head, hat and hair are the walker's own.
private struct Rider {
    struct Way: Decodable { var parts: [Jules.File.Part]; let bones: [[[Float]]], joints: [[Float]], eyes: [Float], crown: Float; var strands: [Int]? }          // bones: head, neck, chest, from the walkers' file to the seat; joints: skull, neck, pelvis
    private struct File: Decodable { let ways: [String: Way] }
    let one: Jules.One, data: MTLBuffer, wheel: Way, lap: Way
    /// whole: as near as anybody comes to a car; else only what is seen from a few metres.
    init?(_ o: Jules.One, _ store: Store, whole: Bool) {
        let folder = store.folder.deletingLastPathComponent().appendingPathComponent("riders")
        guard let j = try? Data(contentsOf: folder.appendingPathComponent("\(o.file.name).json")), let f = try? JSONDecoder().decode(File.self, from: j), var w = f.ways["wheel"], var l = f.ways["lap"],
              let b = try? Data(contentsOf: folder.appendingPathComponent("\(o.file.name).bin"), options: .mappedIfSafe) else { return nil }
        let m: MTLBuffer? = b.withUnsafeBytes { d in
            if whole { return store.buffer(d) }
            var c = Cut(d); func less(_ w: inout Way) { w.parts = w.parts.compactMap { c.part($0, frames: 0, from: 1)?.0 }; w.strands = w.strands.map { let n = min($0[1], 640); return [c.add($0[0], n * 15 * 16), n] } }
            less(&w); less(&l); return c.out.withUnsafeBytes { store.buffer($0) }
        }
        guard let m else { return nil }; (one, data, wheel, lap) = (o, m, w, l)
    }
}
/// How the people in one car sit just now: they lean against every change of speed, look where the road goes, and after a hard knock hold on and then look about.
private struct Sitting {
    var kind = "", car = matrix_identity_float4x4, time: Float = 0, seen: Float = 0, at = V3.zero, speed = V3.zero, before = V3.zero, push = V3.zero, yaw: Float = 0, bend: Float = 0, lean = SIMD2<Float>.zero, going = SIMD2<Float>.zero, hit: Float = -100
    var look = (SIMD2<Float>.zero, SIMD2<Float>.zero), turning = (SIMD2<Float>.zero, SIMD2<Float>.zero)          // the driver's head and the passenger's: to the left, down; and how fast it turns
}
extension Jules {
    static let places = 20, sight: Float = 38          // no more people than that in cars, and none farther than that: beyond it the dark shape of the car itself will do
    /// From where the driver sits (the pivot of a car's part "driver") to the middle of the steering wheel, and how high the roof is over the seat, for each kind of car (things/*.py).
    private static let cabins: [String: (seat: V3, wheel: SIMD2<Float>, roof: Float, beside: Bool)] = [
        "sedan": (V3(0.36, 0.28, 0.50), SIMD2(-0.61, 0.37), 0.81, true), "police": (V3(0.36, 0.28, 0.50), SIMD2(-0.61, 0.37), 0.82, true), "hatch": (V3(0.33, 0.30, 0.49), SIMD2(-0.59, 0.365), 0.83, true),
        "estate": (V3(0.36, 0.24, 0.50), SIMD2(-0.61, 0.38), 0.86, true), "taxi": (V3(0.39, 0.20, 0.53), SIMD2(-0.63, 0.385), 0.875, false), "coupe": (V3(0.34, 0.60, 0.40), SIMD2(-0.61, 0.425), 0.795, true),
        "pickup": (V3(0.38, 0.16, 0.63), SIMD2(-0.49, 0.34), 0.89, true), "van": (V3(0.44, -0.36, 0.73), SIMD2(-0.69, 0.33), 1.20, true), "lorry": (V3(0.48, -2.14, 1.07), SIMD2(-0.55, 0.19), 1.10, true), "bus": (V3(0.62, -4.08, 1.20), SIMD2(-0.58, 0.17), 1.54, false),
        "halden": (V3(0.36, 0.348, 0.50), SIMD2(-0.61, 0.378), 0.86, false)]
    private static func chance(_ n: Int) -> Float { var x = UInt32(truncatingIfNeeded: n) &* 747796405 &+ 2891336453; x = ((x >> ((x >> 28) + 4)) ^ x) &* 277803737; return Float((x >> 22) ^ x) / Float(UInt32.max) }

    /// Leaves them out, to measure what they cost.
    static var empty = false
    /// How far Jules leans toward the wheel in the rain: enough that their face is clear of the door post and the headrest for whoever looks from outside.
    private static let peers: Float = 0.11
    /// Once a frame for every car of the street, before `prepare`. car: its cabin, from its own space to the world's; it may jump a few centimetres. True: people are drawn in it, hide its part "driver".
    func seat(_ id: Int, in kind: String, at car: float4x4, clock: Float) -> Bool {
        fetch?(); fetch = nil
        guard !off, let c = Self.cabins[kind], !riders.isEmpty else { return false }
        let p = (car * V4(c.seat + V3(0, 0, 0.6), 1)).xyz, far = simd_distance(p, eye), old = sitting[id]
        guard far < Self.sight + (old == nil ? 0 : 2) else { sitting[id] = nil; return false }
        guard old != nil || sitting.count < Self.places * 2 / 3 else { return false }
        var s = old ?? Sitting(); let dt = clock - s.time, yaw = atan2(car.columns.0.y, car.columns.0.x)
        if old == nil || dt > 0.5 || dt < 0 || simd_distance(p, s.at) > 3 { let h = s.hit; s = Sitting(); s.hit = clock - h < 20 ? h : -100; s.yaw = yaw } else if dt > 0 {
            let v = (p - s.at) / dt, k = 1 - exp(-dt / 0.09), was = s.speed; s.speed += (v - was) * k          // a single jump of the car counts for little
            s.before += (s.speed - s.before) * (1 - exp(-dt / 0.16)); s.push = (s.speed - was) / dt
            if simd_distance(s.speed, s.before) > 2.6, clock - s.hit > 1 { s.hit = clock }
            var turn = yaw - s.yaw; turn -= 2 * .pi * (turn / (2 * .pi)).rounded(); s.bend += (turn / dt - s.bend) * (1 - exp(-dt / 0.25)); s.yaw = yaw
            let ahead = -car.columns.1.xyz, left = car.columns.0.xyz, held: Float = clock - s.hit < 1.4 ? 1.7 : 1
            let g = SIMD2(simd_dot(s.push, ahead), simd_dot(s.push, left)), want = SIMD2(min(0.13 * held, max(-0.015, -0.016 * g.x)), min(0.10, max(-0.10, -0.013 * g.y)))
            for _ in 0..<4 { let h = min(dt, 0.1) / 4; s.going += ((want - s.lean) * 70 - s.going * 11) * h; s.lean += s.going * h }
            for i in 0..<2 {
                let want = glance(id, i == 0, s, clock), slow: Float = clock - s.hit < 12 ? 5 : 7; var l = i == 0 ? s.look.0 : s.look.1, t = i == 0 ? s.turning.0 : s.turning.1
                for _ in 0..<4 { let h = min(dt, 0.1) / 4; t += ((want - l) * slow * slow - t * 2 * slow) * h; l += t * h }
                if i == 0 { (s.look.0, s.turning.0) = (l, t) } else { (s.look.1, s.turning.1) = (l, t) }
            }
        }
        (s.kind, s.car, s.time, s.at, s.seen) = (kind, car, clock, p, clock); sitting[id] = s
        return true
    }
    /// Where somebody would like to look: how far to their left and how far down.
    private func glance(_ id: Int, _ drives: Bool, _ s: Sitting, _ clock: Float) -> SIMD2<Float> {
        let me = id * 2 + (drives ? 0 : 1), since = clock - s.hit
        if since < 1.5 { return SIMD2(0, 0.10) }                                // holding on
        if since < 11 {                                                         // and then: is everybody all right, what was that
            let k = Int((since - 1.5) / 1.5), r = Self.chance(me * 31 + k); let side: Float = (k + me) % 2 == 0 ? 1 : -1; return SIMD2(side * (0.35 + 0.65 * r), 0.12 * r - 0.05)
        }
        let stands = simd_length(s.speed) < 0.7, every: Float = stands ? 3.1 : 4.6, x = clock / every + Self.chance(me) * 9, k = Int(x), t = (x - Float(k)) * every, r = Self.chance(me * 131 + k), r2 = Self.chance(me * 17 + k * 7)
        let road = SIMD2(min(0.5, max(-0.5, s.bend * 0.85)), Float(0.02))
        if !drives { return r < 0.45 ? SIMD2(-0.55 - 0.5 * r2, 0.03) : r < 0.60 ? SIMD2(0.6, 0) : r < 0.75 ? SIMD2(0, 0.38) : road }          // out of the side window, at the driver, down at something in the lap
        if abs(s.bend) > 0.12 || t > (stands ? 2.4 : 0.95) { return road }
        return r < 0.30 ? SIMD2(-0.42, -0.06) : r < 0.52 ? SIMD2(0.62, 0.05) : r < 0.60 && stands ? SIMD2(-0.75, 0) : road                       // the mirror, the one on the door, the other side
    }

    /// The player's own person at the wheel of their own car, for when it is looked at from outside. Once for every picture they are to be seen in, before `prepare`; not called, not there.
    /// car: from the car's own space to the world's. steering: radians, to the right. looks: to their left and down; nil lets them look where the road goes. inner: the light in the car, as for the car itself.
    func drive(at car: float4x4, steering: Float, clock: Float, looks: SIMD2<Float>? = nil, inner: Float = 0) {
        if mine == nil { mine = Rider(ones[0], store, whole: true); if mine == nil { return } }
        var s = own ?? Sitting(); let dt = clock - s.time, p = car.columns.3.xyz, yaw = atan2(car.columns.0.y, car.columns.0.x)
        if own == nil || dt > 0.5 || dt < 0 || simd_distance(p, s.at) > 5 { s = Sitting(); s.yaw = yaw } else if dt > 0 {
            let k = 1 - exp(-dt / 0.09), was = s.speed; s.speed += ((p - s.at) / dt - was) * k; s.push = (s.speed - was) / dt
            let g = SIMD2(simd_dot(s.push, -car.columns.1.xyz), simd_dot(s.push, car.columns.0.xyz)), want = SIMD2(min(0.12, max(-0.015, -0.014 * g.x)), min(0.09, max(-0.09, -0.012 * g.y)))
            var turn = yaw - s.yaw; turn -= 2 * .pi * (turn / (2 * .pi)).rounded(); s.bend += (turn / dt - s.bend) * (1 - exp(-dt / 0.25)); s.yaw = yaw
            let eyes = looks ?? SIMD2(min(0.5, max(-0.5, s.bend * 0.85)), 0.02)
            for _ in 0..<4 { let h = min(dt, 0.1) / 4; s.going += ((want - s.lean) * 70 - s.going * 11) * h; s.lean += s.going * h; s.turning.0 += ((eyes - s.look.0) * 36 - s.turning.0 * 12) * h; s.look.0 += s.turning.0 * h }
        }
        (s.kind, s.car, s.time, s.at, s.seen) = ("halden", car, clock, p, clock); own = s; driven = true; within = inner
    }
    /// How far the head is turned at the wheel just now: to the left and down, radians.
    var wheelLook: SIMD2<Float> { own?.look.0 ?? .zero }
    /// How many dots high the head at the wheel has to be in the picture to be the finished one: below that nobody can tell, and it costs as much as Sam's. From behind it stays the light one, as on foot. A large number: never.
    static var wheelDots: Float = 72
    /// Of the street's light and of the car's own: Sam's face has 2.4 and 1.
    static var wheelLight = SIMD2<Float>(1.0, 0.5)
    /// After `prepare`, once a picture: the finished head at the wheel, lit as Sam's is beside it. Its face is AtWheel.swift's.
    func wheel(_ r: Renderer, _ c: MTLCommandBuffer, view: FaceView, time: Float, rain: Float, car room: Room, at m: float4x4, posts: [V4], air: (map: MTLTexture, grid: V4), ground: Float, probes q: (a: Room, i: Int, b: Room, j: Int, mix: Float), inner: Float, others: [(float4x4, Float)]) {
        let was = wheeled; wheeled = false
        guard driven, finished || was, !Self.empty, let f = face, let h = carried else { return }
        let at = h.skull.columns.3.xyz, to = view.eye - at, far = simd_length(to), front = -simd_normalize(h.skull.columns.1.xyz)
        guard 0.24 / (far * view.pixel) > Self.wheelDots * (was ? 0.88 : 1), simd_dot(front, to / far) > (was ? -0.76 : -0.71) else { return }
        let seat = m.inverse * h.chest, fine = FaceQuality.wheel(wheelLevel); if !was, f.quality != fine { f.quality = fine }; f.drives = true; f.lift = Self.wheelLight.x; f.tone = Self.wheelLight.y; f.chest = simd_quatf(float3x3(simd_normalize(seat.columns.0.xyz), simd_normalize(seat.columns.1.xyz), simd_normalize(seat.columns.2.xyz)))
        f.glows = []; f.carry(h.chest, h.skull); f.wet = 0.12 + 0.24 * rain
        f.ride(r, c, view: view, time: time, car: room, at: m, seat: seat.columns.3.xyz, posts: posts, air: air, ground: ground, probes: q, inner: inner, others: others); wheeled = true
    }
    /// Nobody drives, or nobody is seen to. Until this is said the driver sits there, in however many pictures.
    func undrive() { driven = false }
    /// For the tests: is somebody drawn at the wheel in this picture?
    var atWheel: Bool { seated.contains { $0.0.star } }

    fileprivate func sit(_ lamps: [V4], time: Float, scale: Float, tall: Float, spots: [(Room, Int, V3)]) {
        carried = nil; seated = []; sitting = sitting.filter { $0.value.seen > $0.value.time - 1 && $0.value.time >= wasAt - 0.001 }; // a second picture of the same moment has them too; never together with the body on foot, nor before their own eyes
        let here = driven && own.map { simd_distance(($0.car * V4(0.36, 0.14, 1.2, 1)).xyz, eye) > 0.55 } == true; guard seats.count == 3, !spots.isEmpty else { return }
        for (id, s) in (here ? [(-1, own!)] : []) + sitting.sorted(by: { simd_distance_squared($0.value.at, eye) < simd_distance_squared($1.value.at, eye) }).map({ ($0.key, $0.value) }) {
            guard let c = Self.cabins[s.kind] else { continue }
            var near = [V4](); for l in lamps where simd_distance_squared(l.xyz, s.at) < 900 { near.append(l) }; near.sort { simd_distance_squared($0.xyz, s.at) < simd_distance_squared($1.xyz, s.at) }
            let spot = spots.min { simd_distance_squared($0.2, s.at) < simd_distance_squared($1.2, s.at) }!, far = max(0.4, simd_distance(s.at, eye)), two = c.beside && Self.chance(id * 7 + 3) < 0.38, me = id < 0
            let first = me ? 0 : Int(Self.chance(id * 13 + 1) * Float(riders.count))
            for i in 0..<(two ? 2 : 1) where seated.count < Self.places {
                // whoever fits under the roof: the seat goes down as far as it can
                func down(_ r: Rider) -> Float { min(i == 0 ? c.wheel.y - 0.375 : 0, c.roof - 0.015 - (i == 0 ? r.wheel : r.lap).crown) }
                var n = me ? 0 : (first + i * 3) % riders.count; if !me { for _ in 0..<riders.count where down(riders[n]) < -0.125 && c.roof < 1 { n = (n + 1) % riders.count } }
                let r = me ? mine! : closer(riders[n].one, far, seated: true)?.rider ?? riders[n], way = i == 0 ? r.wheel : r.lap, file = r.one.file, look = i == 0 ? s.look.0 : s.look.1
                var u = Walker(); let car = s.car; u.at = V4(car.columns.3.xyz, atan2(car.columns.0.y, car.columns.0.x)); u.frame = (.zero, .zero, .zero); u.share = (V4(1, 0, 0, 0), .zero, .zero)
                func lamp(_ i: Int) -> V4 { i < near.count ? near[i] : V4(0, 0, -1e4, 0) }; u.lamp = (lamp(0), lamp(1), lamp(2), lamp(3))
                u.info = V4(time, -0.538, 1, 0); u.skull = V4(file.skull[0], file.skull[1], file.skull[2], 1 / thin(far).squareRoot()); u.pixel = V4(2 / (scale * tall), Float(samples), 1, i == 0 ? 1 : 0.4); u.near.x = Float(spot.1); u.near.w = me ? within : s.kind == "bus" ? 0.11 : 0          // a bus is lit inside
                // their seat in the car, in a space that only turns with the car's heading, as the drawing expects
                var place = matrix_identity_float4x4; place.columns.3 = V4(c.seat.x * (i == 0 ? 1 : -1), c.seat.y + (i == 0 ? c.wheel.x + 0.61 : 0), c.seat.z + down(r), 1)
                var ground = float4x4(simd_quatf(angle: u.at.w, axis: V3(0, 0, 1))); ground.columns.3 = V4(u.at.xyz, 1); let base = ground.inverse * car * place
                func about(_ p: [Float], _ q: simd_quatf) -> float4x4 { let o = V3(p[0], p[1], p[2]); var m = float4x4(q); m.columns.3 = V4(o - q.act(o), 1); return m }
                func turned(_ yaw: Float, _ down: Float, _ side: Float) -> simd_quatf { simd_quatf(angle: yaw, axis: V3(0, 0, 1)) * simd_quatf(angle: down, axis: V3(1, 0, 0)) * simd_quatf(angle: side, axis: V3(0, 1, 0)) }
                let breath = 0.004 * sin(time * 1.5 + Float(id)), chest = base * about(way.joints[2], turned(0, s.lean.x + breath + (me ? Self.peers : 0), s.lean.y)), neck = chest * about(way.joints[1], turned(look.x * 0.35, look.y * 0.4 - s.lean.x * 0.3, -s.lean.y * 0.3)), head = neck * about(way.joints[0], turned(look.x * 0.65, look.y * 0.6 - s.lean.x * 0.3, -s.lean.y * 0.3))
                func rows(_ m: [[Float]]) -> float4x4 { float4x4(rows: [V4(m[0]), V4(m[1]), V4(m[2]), V4(0, 0, 0, 1)]) }
                if me, let e = file.eyes { var mid = matrix_identity_float4x4; mid.columns.3 = V4(e[0], e[1], e[2], 1); carried = (ground * chest * rows(way.bones[2]) * mid, ground * head * rows(way.bones[0]) * mid) }
                let at = seated.count * 2 * Self.room
                for (k, set) in [[head * rows(way.bones[0]), neck * rows(way.bones[1]), chest * rows(way.bones[2])], [head, neck, chest, base]].enumerated() {
                    let p = seats[turn].contents() + at + k * Self.room; p.copyMemory(from: &u, byteCount: MemoryLayout<Walker>.stride); let o = (p + MemoryLayout<Walker>.stride).bindMemory(to: V4.self, capacity: 27)
                    for b in 0..<9 { let m = (b < set.count ? set[b] : base).transpose; (o[b * 3], o[b * 3 + 1], o[b * 3 + 2]) = (m.columns.0, m.columns.1, m.columns.2) }
                }
                let change = Int(Self.chance(id * 5 + i) * 4), coat = me || change == 0 ? nil : Self.lend(riders[(n + change * 3) % riders.count].one.file, to: riders[n].one.file)
                seated.append((Now(at: at, one: r.one, star: me, coat: coat, far: far, dark: Float4x4Box(matrix_identity_float4x4, false), a: spot.0, b: spot.0), r, way, at + Self.room))
            }
        }
        wasAt = sitting.values.map(\.time).max() ?? 0
    }
    /// How many of their hairs are worth drawing behind a wet window; the others are made up for by wider ones.
    private func thin(_ far: Float) -> Float { min(0.35, max(0.018, (light ? 0.12 : 0.24) / far)) }
    /// With the solid things and before the glass of the cars.
    private func ride(_ e: MTLRenderCommandEncoder) {
        guard !seated.isEmpty, !Self.empty else { return }
        e.setVertexTexture(shade, index: 2); e.setFragmentTexture(shade, index: 2)
        for (w, r, way, own) in seated {
            var a = w.a.uniforms; e.setFragmentBytes(&a, length: MemoryLayout<RoomU>.stride, index: 2); e.setFragmentBytes(&a, length: MemoryLayout<RoomU>.stride, index: 7); e.setFragmentTexture(w.a.probes, index: 9); e.setFragmentTexture(w.a.probes, index: 15)
            let level = w.far < 2.6 && !light ? 0 : w.far < 11 ? 1 : 2
            e.setVertexBuffer(seats[turn], offset: own, index: 4); e.setFragmentBuffer(seats[turn], offset: own, index: 4); pieces(e, way.parts, r.data, w, "", level: level, mirror: false)
            e.setVertexBuffer(seats[turn], offset: w.at, index: 4); e.setFragmentBuffer(seats[turn], offset: w.at, index: 4)
            let own = !(w.star && wheeled)          // else Face.swift draws the head
            pieces(e, w.one.file.parts.filter { own && ["skin", "neck", "eye"].contains($0.material) || $0.name == "hat" }, w.one.data, w, "", level: w.far < 3.4 && !light ? 0 : w.far < 11 ? 1 : 3, mirror: false)
            if own, w.star { heads += 1 }; if own { hair(e, w, "", share: thin(w.far), mirror: false, brows: w.far < 5, under: way.strands.map { (r.data, $0[0], $0[1]) }) }
        }
    }
}

// ---------------------------------------------------------------- what is in memory
// Ten strangers whole are 230 MB, and hardly ever is one of them near. So all of them are kept light: the points, hairs and picture sizes that are seen from `close` on, taken out of the same
// files, so that from there they are dot for dot the same. Whoever comes nearer is read whole before it shows, and let go again when they have gone.
extension Jules {
    /// Metres. Below 7 the finest cloth is drawn; the rest is time to read it, 0.02 to 0.1 s.
    private static let close: Float = 12
    /// How many may be whole at once, on foot and in cars. Those over the number are the farther ones.
    private static let most_ = Means.size == .large ? (10, 8) : Means.size == .middle ? (5, 4) : (3, 2)
    /// Whoever this is as their file has them, if they are near and it has been read. Asks for it if not.
    private func closer(_ o: One, _ far: Float, seated: Bool = false) -> Near? {
        let name = o.file.name, now = CACurrentMediaTime(), reach = seated ? Self.close / 2 : Self.close
        if let n = seated ? busts[name] : whole[name] { if far < reach * 1.3 { n.seen = now }; return n }
        guard far < reach, (seated ? busts.count : whole.count) < (seated ? Self.most_.1 : Self.most_.0), Means.affords(seated ? 8_000_000 : 30_000_000) else { return nil }
        let n = Near(now), store = store; if seated { busts[name] = n } else { whole[name] = n }
        store.line.async { autoreleasepool {
            let t = CACurrentMediaTime(); defer { Meter.event("person \(seated ? "in a car" : "near")", since: t) }
            let one = seated ? store.bust(name) : store.whole(name), rider = seated ? one.flatMap { Rider($0, store, whole: true) } : nil
            DispatchQueue.main.async { n.rider = rider; n.one = one }
        } }
        return n
    }
    private func forget() {
        let now = CACurrentMediaTime(), before = last; last = now; guard !whole.isEmpty || !busts.isEmpty else { return }
        let tight = Means.tight; func stays(_ n: Near, _ full: Bool) -> Bool { n.seen >= before || now - n.seen < (tight || full ? 0.2 : 3) }          // whoever the last picture asked for stays, however long it took
        let a = whole.count >= Self.most_.0, b = busts.count >= Self.most_.1
        if !whole.isEmpty { whole = whole.filter { stays($0.value, a) } }; if !busts.isEmpty { busts = busts.filter { stays($0.value, b) } }
    }
}
private final class Near { var one: Jules.One?, rider: Rider?, seen: Double; init(_ t: Double) { seen = t } }

/// Reads people out of their files. Everything after the first person happens on `line`, one thing at a time.
private final class Store {
    let folder: URL, device: MTLDevice, queue: MTLCommandQueue, line = DispatchQueue(label: "people", qos: .userInitiated)
    private struct Held { weak var t: MTLTexture? }
    private var large: [String: Held] = [:], small: [String: MTLTexture] = [:]
    init(folder: URL, device: MTLDevice, queue: MTLCommandQueue) { (self.folder, self.device, self.queue) = (folder, device, queue) }

    func buffer(_ d: UnsafeRawBufferPointer) -> MTLBuffer? { d.baseAddress.flatMap { device.makeBuffer(bytes: $0, length: d.count, options: .storageModeShared) } }
    private func open(_ name: String) -> (Jules.File, Data)? {
        guard let j = try? Data(contentsOf: folder.appendingPathComponent("\(name).json")), let f = try? JSONDecoder().decode(Jules.File.self, from: j), let b = try? Data(contentsOf: folder.appendingPathComponent("\(name).bin"), options: .mappedIfSafe) else { return nil }
        return (f, b)
    }
    /// All there is.
    func whole(_ name: String) -> Jules.One? {
        guard let (f, b) = open(name), let m = b.withUnsafeBytes({ buffer($0) }), let p = pictures(f, light: false) else { return nil }
        return .init(f, m, p)
    }
    /// What is seen from Jules.close on.
    func light(_ name: String) -> Jules.One? { cut(name, from: 1, hairs: 0.12) { _ in true } }
    /// Head and hat, in full: coat and hands of somebody in a car are in the rider's own file and wear the pictures from here.
    func bust(_ name: String) -> Jules.One? { cut(name, from: 0, hairs: 0.36) { ["skin", "neck", "eye"].contains($0.material) || $0.name == "hat" } }
    private func cut(_ name: String, from: Int, hairs: Float, _ keep: (Jules.File.Part) -> Bool) -> Jules.One? {
        guard var (f, b) = open(name), let p = pictures(f, light: from > 0) else { return nil }
        let m: MTLBuffer? = b.withUnsafeBytes { d in
            var c = Cut(d), parts: [Jules.File.Part] = [], drips: [Int] = []
            let coat = f.parts.first { $0.cloth != nil }?.name, wet = f.drips.count == 2 ? (0..<f.drips[1]).map { d.loadUnaligned(fromByteOffset: f.drips[0] + $0 * 4, as: UInt32.self) } : []
            for q in f.parts where keep(q) {
                let mine = q.name == coat ? wet : []; guard let (n, at) = c.part(q, frames: f.walk + f.stand, from: from, also: mine) else { continue }
                parts.append(n); if !mine.isEmpty { drips = [c.add(mine.map { UInt32(at[Int($0)]) }), mine.count] }
            }
            f.track = c.add(f.track, (f.walk + f.stand) * 18 * 16); f.limbs = f.limbs.map { c.add($0, (f.walk + f.stand) * 12 * 16) }; f.more = nil
            // the hairs that show most come first in the file
            let at = c.add(0, 0); var first = 0
            f.hair = f.hair.map { h in
                var g = h; g.strands = min(h.strands, (Int(Float(h.strands) * (h.kind == "hair" ? hairs : from > 0 ? 0.5 : 1)) + 15) / 16 * 16); g.all = h.strands; g.first = first
                c.append(f.strands + h.first * 16, g.strands * h.points * 16); first += g.strands * h.points; return g
            }
            (f.parts, f.drips, f.strands) = (parts, drips, at)
            return c.out.withUnsafeBytes { buffer($0) }
        }
        return m.map { .init(f, $0, p) }
    }
    /// Cloth, hands and eyes belong to everybody and are read once. Large ones are gone when the last who wears them near by is.
    private func pictures(_ f: Jules.File, light: Bool) -> [String: [MTLTexture]]? {
        var out: [String: [MTLTexture]] = [:]
        for (k, l) in f.pictures {
            let fine = (f.metres[k] ?? 0.3) < 0.5          // hands and faces: a picture is a hand's breadth across, of cloth a metre and more
            var t: [MTLTexture] = []; for n in l { guard let x = light ? little(n, k == "eye" ? 128 : fine ? 256 : 512) : full(n, fine ? 1024 : 2048) else { return nil }; t.append(x) }
            out[k] = t
        }
        return out
    }
    private func read(_ n: String) -> MTLTexture? { try? MTKTextureLoader(device: device).newTexture(URL: folder.appendingPathComponent(n), options: [.textureStorageMode: MTLStorageMode.private.rawValue, .textureUsage: MTLTextureUsage.shaderRead.rawValue]) }
    /// side: what a phone without much memory gets. It is a dot of the screen from 1.3 m on, for the hands from 0.4 m.
    private func full(_ n: String, _ side: Int) -> MTLTexture? {
        if let t = large[n]?.t { return t }
        guard let t = read(n) else { return nil }
        let o = Means.size == .large ? t : smaller(t, side); large[n] = Held(t: o); return o
    }
    private func little(_ n: String, _ side: Int) -> MTLTexture? { if let t = small[n] { return t }; small[n] = (large[n]?.t ?? read(n)).map { smaller($0, side) }; return small[n] }
    /// The same picture without its largest sizes.
    private func smaller(_ t: MTLTexture, _ side: Int) -> MTLTexture {
        var k = 0; while max(t.width, t.height) >> k > side, k < t.mipmapLevelCount - 1 { k += 1 }
        let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: t.pixelFormat, width: max(1, t.width >> k), height: max(1, t.height >> k), mipmapped: true); d.mipmapLevelCount = t.mipmapLevelCount - k; d.storageMode = .private; d.usage = .shaderRead
        guard k > 0, let o = device.makeTexture(descriptor: d), let c = queue.makeCommandBuffer(), let e = c.makeBlitCommandEncoder() else { return t }
        e.copy(from: t, sourceSlice: 0, sourceLevel: k, to: o, destinationSlice: 0, destinationLevel: 0, sliceCount: 1, levelCount: d.mipmapLevelCount); e.endEncoding(); c.commit(); c.waitUntilCompleted()
        return c.status == .completed ? o : t
    }
}
/// A smaller file out of a file: some versions of some parts, with only the points those versions use, in their old order.
private struct Cut {
    private let d: UnsafeRawBufferPointer; private(set) var out: [UInt8] = []
    init(_ d: UnsafeRawBufferPointer) { self.d = d }
    private mutating func even() -> Int { let n = (out.count + 255) & ~255; out.append(contentsOf: repeatElement(0, count: n - out.count)); return n }
    mutating func append(_ from: Int, _ n: Int) { out.append(contentsOf: d[from..<from + n]) }
    mutating func add(_ from: Int, _ n: Int) -> Int { let at = even(); append(from, n); return at }
    mutating func add(_ l: [UInt32]) -> Int { let at = even(); l.withUnsafeBytes { out.append(contentsOf: $0) }; return at }
    /// The part, and where each old point is now. Versions finer than `from` become that one. Nil if nothing of it is drawn.
    mutating func part(_ p: Jules.File.Part, frames: Int, from: Int, also: [UInt32] = []) -> (Jules.File.Part, [Int32])? {
        let from = min(from, p.index.count - 1), lists = (from..<p.index.count).map { p.seen($0) }.map { i in (0..<i[1]).map { d.loadUnaligned(fromByteOffset: i[0] + $0 * 4, as: UInt32.self) } }
        guard lists.contains(where: { !$0.isEmpty }) else { return nil }
        var at = [Int32](repeating: -1, count: p.points), kept: [Int] = []
        for l in lists { for i in l { at[Int(i)] = 0 } }; for i in also { at[Int(i)] = 0 }
        for i in 0..<p.points where at[i] == 0 { at[i] = Int32(kept.count); kept.append(i) }
        func take(_ from: Int, _ size: Int, _ rounds: Int, _ o: inout [UInt8]) -> Int {
            let start = (o.count + 255) & ~255; o.append(contentsOf: repeatElement(0, count: start + rounds * kept.count * size - o.count))
            o.withUnsafeMutableBytes { b in var to = start; for r in 0..<rounds { for i in kept { (b.baseAddress! + to).copyMemory(from: d.baseAddress! + from + (r * p.points + i) * size, byteCount: size); to += size } } }
            return start
        }
        let look = take(p.look, 12, 1, &out), cloth = p.cloth.map { take($0, 10, frames, &out) }, stiff = p.stiff.map { take($0, 20, 1, &out) }          // JulesLook, JulesPoint, JulesStiff
        let index = lists.map { l in [add(l.map { UInt32(at[Int($0)]) }), l.count] }
        return (.init(name: p.name, material: p.material, points: kept.count, look: look, cloth: cloth, stiff: stiff, index: Array(repeating: index[0], count: from) + index, dye: p.dye, base: p.base), at)
    }
}
