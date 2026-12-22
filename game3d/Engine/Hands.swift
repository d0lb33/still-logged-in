import Foundation
import Metal
import simd

// The hands on the screen: Jules's own, and Sam's.
//
//   let hands = try HandModel(folder: city/things/hands_jules, device: device, queue: queue, library: library)      // slow: call it away from the main thread
//   hands.place = the eye: x right, y ahead, z up                       // every picture. For Sam: his body (see `body`)
//   hands.play("phone_up", then: "phone_hold")                          // names in hands.clips
//   hands.thing = the lock, the door, the wheel...                      // the thing the movement is made for, in its own axes (see each clip's note in anim.py)
//   hands.touch = HandTouch(at: SIMD2(0.7, 0.4), down: 1)               // the thumb goes to any place on the glass (0..1 from the lower left)
//   hands.scrub("steer", 37 + 120)                                      // a movement that follows a number instead of the clock
//   hands.lamps, hands.even, hands.room, hands.airMap                   // light, as for FaceModel
//   hands.update(dt)
//   hands.act                                                           // what the movement does to the thing: degrees the key has turned, how far the door has gone
//   hands.held                                                          // where the phone or key is now, in the world; nil when it still lies where it lay
//   hands.prepare(commands, view:..., time:)                            // before the render pass
//   hands.solids(encoder, renderer, frame)                              // in the main pass, after the room
//
// At most three pictures may be on their way at a time, as with Renderer.slots.

struct HandTouch { var at = SIMD2<Float>(0.6, 0.45), down: Float = 0 }
struct HandQuality: Equatable { var fine = true, shadow = 1024, detail = 0; static let light = HandQuality(fine: false, shadow: 512, detail: 1) }

private struct HandFile: Decodable {
    struct Clip: Decodable { var name: String, first: Int, count: Int, hands: Int, side: String, loop: Bool, scrub: Bool, a: Int, b: Int, act: String, out: Float? }
    struct Run: Decodable { var at: Int, bytes: Int, count: Int }
    struct Hold: Decodable { var R: [V3], at: V3 }
    var points: Int, joints: [V3], axes: [[V3]], parent: [Int], rest: [[Float]], half: [Float], full: [Float], grips: [String], holds: [String: Hold], clips: [Clip], stuff: [String: [Int]], arrays: [String: Run], thumbX: [Float], thumbY: [Float], width: Int
}
private struct HandU {
    var bone: (float4x4, float4x4, float4x4, float4x4, float4x4, float4x4, float4x4, float4x4, float4x4, float4x4, float4x4, float4x4, float4x4, float4x4, float4x4, float4x4, float4x4, float4x4, float4x4)
    var half: (V4, V4, V4, V4, V4, V4, V4, V4, V4, V4, V4, V4, V4, V4, V4, V4, V4, V4, V4, V4, V4, V4, V4, V4, V4, V4, V4)
    var grip = SIMD4<UInt32>(repeating: 255), much = V4(), info = V4()
}
private struct HandLampU { var at = V4(), color = V4() }
private struct HandLight {
    var viewProj = matrix_identity_float4x4, shade = matrix_identity_float4x4, from = V4(), even = V4(), grid = V4(), info = V4(), glow = V4(), glowUp = V4(), glowOut = V4(), glowColor = V4(), skin = V4(1, 0, 0, 1 / 1024)
    var lamp = (HandLampU(), HandLampU(), HandLampU(), HandLampU(), HandLampU(), HandLampU())
}
private struct HandThing { var m = matrix_identity_float4x4, upper = matrix_identity_float4x4, metal = V4() }

/// One hand at one moment, before it is anywhere.
struct HandPose {
    var eye = V3(), eyeTurn = simd_quatf(ix: 0, iy: 0, iz: 0, r: 1), thing = V3(), thingTurn = simd_quatf(ix: 0, iy: 0, iz: 0, r: 1), on: Float = 0
    var joint = [Float](repeating: 0, count: 22)            // index, middle, ring, little: knuckle, middle, end, sideways; thumb: across, away, roll, knuckle, end; cup
    var grips: [(Int, Float)] = [], own: Float = 0, act: Float = 0
}

final class HandModel {
    static let digits = 5, first = [4, 7, 10, 13, 16]       // thumb, index, middle, ring, little: their first bones
    let folder: URL, device: MTLDevice
    private let file: HandFile, data: MTLBuffer, frames: [Float], thumb: [Float]
    private var u: [MTLBuffer] = [], live: [MTLBuffer] = [], turn = 0
    private let move: MTLComputePipelineState, face: MTLComputePipelineState
    private var draw: [String: MTLRenderPipelineState] = [:]
    private let write: MTLDepthStencilState, below: MTLDepthStencilState
    private var shade: MTLTexture!, pictures: [FacePicture] = []
    private let noAir: MTLTexture, dark: MTLTexture
    /// Where the shoulders are, when the head has turned on them (in the car, over a lock): the eye as it would be looking straight ahead. nil: they follow `place`.
    var body: float4x4?
    private(set) var clips: [String: (count: Int, hands: Int, loop: Bool, scrub: Bool, act: String, left: Bool)] = [:]

    // where, and in what light
    /// The eye: x right, y ahead, z up, in the world.
    var place = matrix_identity_float4x4
    /// What the movement is made for, in the world, without scale.
    var thing = matrix_identity_float4x4
    /// For a thing that moves with the hand on it (a door, a lever's own door): where it is once the movement has done this much.
    var moves: ((Float) -> float4x4)?
    /// Bench only: rough things to hold, by name.
    var bench: [(String, float4x4)] = []
    /// Held close: in front of every wall. Hands on a wheel or a door lie among other things and must not be. nil: chosen by the movement.
    var close: Bool?
    var lamps: [FaceLamp] = [], even = V3(), wet: Float = 0
    /// Reflections and light from all round: a room, which of its reflections, how strong.
    var room: (room: Room, probe: Int, power: Float)?
    var airMap: (map: MTLTexture, grid: V4, ground: Float, power: Float)?
    /// The phone's glass: what it throws on the hand, and what is on it.
    var glow = V3(), screen: (MTLTexture, Float)?, metal = V3(0.09, 0.095, 0.105)
    /// Draws the phone or key itself; switch off to put another in its place at `held`.
    var goods = true, sleeve = true, relief: Float = 1
    var quality = HandQuality() { didSet { if oldValue.shadow != quality.shadow { makeShade() }; if oldValue.detail != quality.detail { for p in pictures { p.want(quality.detail) } } } }
    /// What else stands between the lamp and the hands (a wheel, a door): draw it with this matrix from the world.
    var occluders: ((MTLRenderCommandEncoder, float4x4) -> Void)?
    /// Where the arms start and how long they are, seen from the eye: for the elbow.
    var shoulder = V3(0.19, -0.05, -0.27), arm = SIMD2<Float>(0.29, 0.255), mostWrist: Float = 62

    // what they are doing
    private struct Run { var clip: HandFile.Clip, time: Float, speed: Float, next: String? }
    private var run: Run?, from: [HandPose] = [], ease: Float = 1, easeTime: Float = 0.18
    private(set) var poses: [HandPose] = []                  // right, left
    var touch: HandTouch? { didSet { if touch != nil, oldValue == nil { thumbAt = thumbHome } } }
    private var thumbAt = SIMD3<Float>(0.6, 0.45, 0), thumbHome = SIMD3<Float>(0.61, 0.45, 0), thumbHold: Float = 0
    private(set) var held: float4x4?, act: Float = 0, playing: String?, done = true
    private var ready: [(HandU, right: Bool)] = [], arms: [(float4x4, float4x4)] = [], shown: String?, origin = V3()

    init(folder: URL, device: MTLDevice, queue: MTLCommandQueue, library: MTLLibrary, color: MTLPixelFormat = .rg11b10Float, samples: Int = 4) throws {
        (self.folder, self.device) = (folder, device)
        let file = try JSONDecoder().decode(HandFile.self, from: Data(contentsOf: folder.appendingPathComponent("hands.json")))
        self.file = file
        let raw = try Data(contentsOf: folder.appendingPathComponent("hands.bin"), options: .mappedIfSafe)
        guard file.arrays.values.allSatisfy({ $0.at + $0.bytes <= raw.count }), file.joints.count == 19 else { throw PackFault.damaged(folder.lastPathComponent) }
        data = raw.withUnsafeBytes { device.makeBuffer(bytes: $0.baseAddress!, length: raw.count, options: .storageModeShared)! }
        func floats(_ n: String) -> [Float] { let r = file.arrays[n]!; return raw.withUnsafeBytes { Array($0.baseAddress!.advanced(by: r.at).assumingMemoryBound(to: Float.self).withMemoryRebound(to: Float.self, capacity: r.bytes / 4) { UnsafeBufferPointer(start: $0, count: r.bytes / 4) }) } }
        frames = floats("frames"); thumb = floats("thumb")
        move = try device.makeComputePipelineState(function: library.makeFunction(name: "handMove")!)
        face = try device.makeComputePipelineState(function: library.makeFunction(name: "handFace")!)
        for (n, v, f) in [("hand", "handVertex", "handFragment"), ("stuff", "stuffVertex", "stuffFragment"), ("handShade", "handShadeVertex", ""), ("stuffShade", "stuffShadeVertex", "")] {
            let d = MTLRenderPipelineDescriptor()
            d.label = n; d.vertexFunction = library.makeFunction(name: v); d.depthAttachmentPixelFormat = .depth32Float
            if !f.isEmpty { d.fragmentFunction = library.makeFunction(name: f); d.colorAttachments[0].pixelFormat = color; d.rasterSampleCount = samples }
            draw[n] = try device.makeRenderPipelineState(descriptor: d)
        }
        let s = MTLDepthStencilDescriptor(); s.isDepthWriteEnabled = true; s.depthCompareFunction = .greater; write = device.makeDepthStencilState(descriptor: s)!; s.depthCompareFunction = .less; below = device.makeDepthStencilState(descriptor: s)!
        let t = MTLTextureDescriptor(); t.textureType = .type2DArray; t.pixelFormat = .rg11b10Float; (t.width, t.height, t.arrayLength) = (1, 1, 12); noAir = device.makeTexture(descriptor: t)!
        dark = device.makeTexture(descriptor: MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .rgba8Unorm, width: 1, height: 1, mipmapped: false))!
        for _ in 0..<3 { u.append(device.makeBuffer(length: MemoryLayout<HandU>.stride * 2, options: .storageModeShared)!); live.append(device.makeBuffer(length: file.points * 64, options: .storageModePrivate)!) }
        pictures = try ["color", "shape", "more"].map { try FacePicture(folder.appendingPathComponent($0 + ".ktx"), device: device, top: 0) }
        for c in file.clips { clips[c.name] = (c.count, c.hands, c.loop, c.scrub, c.act, c.side == "left") }
        makeShade()
    }
    private func makeShade() {
        let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .depth32Float, width: quality.shadow, height: quality.shadow, mipmapped: false); d.usage = [.renderTarget, .shaderRead]; d.storageMode = .private; shade = device.makeTexture(descriptor: d)!
    }
    var bytes: Int { data.length + u.reduce(0) { $0 + $1.length } + live.reduce(0) { $0 + $1.length } + shade.allocatedSize + pictures.reduce(0) { $0 + $1.texture.allocatedSize } }
    var triangles: Int { file.arrays[quality.fine ? "list" : "list4"]!.count / 3 }

    // MARK: movements

    /// Starts a movement; `then` follows by itself. It flows out of whatever the hands were doing.
    func play(_ name: String, then: String? = nil, speed: Float = 1, ease t: Float = 0.18) {
        guard let c = file.clips.first(where: { $0.name == name }) else { return }
        from = poses; ease = from.isEmpty ? 1 : 0; easeTime = max(0.001, t); run = Run(clip: c, time: 0, speed: speed, next: then); playing = name; done = false
    }
    func scrub(_ name: String, _ frame: Float) {
        guard let c = file.clips.first(where: { $0.name == name }) else { return }
        if playing != name { from = poses; ease = from.isEmpty ? 1 : 0; easeTime = 0.25 }
        run = Run(clip: c, time: simd_clamp(frame, 0, Float(c.count - 1)) / 60, speed: 0, next: nil); playing = name; done = false
    }
    /// Nothing in the picture any more.
    func stop() { run = nil; playing = nil; poses = []; held = nil; done = true; act = 0 }
    /// Seconds a movement takes.
    func length(_ name: String) -> Float { file.clips.first { $0.name == name }.map { Float($0.count) / 60 } ?? 0 }
    var debug: String { "\(ready.count) hands, on \(poses.map(\.on)), at \(arms.map { $0.0.columns.3 }), origin \(origin), grips \(poses.map(\.grips))" }
    /// Straight to a moment of the current movement (for tests).
    func seek(_ t: Float) { run?.time = t; ease = 1 }

    private func read(_ c: HandFile.Clip, _ t: Float) -> [HandPose] {
        let x = max(0, t * 60), n = c.count, w = file.width
        let i = c.loop ? Int(x) % n : min(Int(x), n - 1), j = c.loop ? (i + 1) % n : min(i + 1, n - 1), k = x - floor(x)
        return (0..<c.hands).map { h in
            let a = (c.first + h * n + i) * w, b = (c.first + h * n + j) * w
            func v(_ o: Int) -> Float { frames[a + o] + (frames[b + o] - frames[a + o]) * k }
            func q(_ o: Int) -> simd_quatf { let p = V4(frames[a + o], frames[a + o + 1], frames[a + o + 2], frames[a + o + 3]), r = V4(frames[b + o], frames[b + o + 1], frames[b + o + 2], frames[b + o + 3]); if simd_length_squared(p) < 0.1 { return simd_quatf(ix: 0, iy: 0, iz: 0, r: 1) }; return simd_quatf(vector: simd_normalize(simd_mix(p, simd_dot(p, r) < 0 ? -r : r, V4(repeating: k)))) }
            var p = HandPose()
            p.eye = V3(v(0), v(1), v(2)); p.eyeTurn = q(3); p.thing = V3(v(7), v(8), v(9)); p.thingTurn = q(10); p.on = v(14)
            for m in 0..<22 { p.joint[m] = v(15 + m) }
            if c.a >= 0, v(37) > 0.001 { p.grips.append((c.a, v(37))) }
            if c.b >= 0, v(38) > 0.001 { p.grips.append((c.b, v(38))) }
            p.own = v(39); p.act = v(40); return p
        }
    }
    private static func mix(_ a: HandPose, _ b: HandPose, _ k: Float) -> HandPose {
        var o = b
        o.eye = simd_mix(a.eye, b.eye, V3(repeating: k)); o.eyeTurn = simd_slerp(a.eyeTurn, b.eyeTurn, k); o.on = a.on + (b.on - a.on) * k
        if a.on > 0.01 { o.thing = simd_mix(a.thing, b.thing, V3(repeating: k)); o.thingTurn = simd_slerp(a.thingTurn, b.thingTurn, k) }
        for i in 0..<22 { o.joint[i] = a.joint[i] + (b.joint[i] - a.joint[i]) * k }
        o.grips = b.grips.map { g in (g.0, g.1 * k + (a.grips.first { $0.0 == g.0 }?.1 ?? 0) * (1 - k)) } + a.grips.filter { g in !b.grips.contains { $0.0 == g.0 } }.map { ($0.0, $0.1 * (1 - k)) }
        return o
    }

    /// The thumb's five joints for a place on the glass (0..1) and a height over it (0 touching .. 1 nine millimetres).
    private func thumb(_ at: SIMD2<Float>, _ high: Float) -> [Float] {
        let nx = Int(file.thumbX[2]), ny = Int(file.thumbY[2]), mm = (at - 0.5) * SIMD2(64.3, 139.6)
        let x = simd_clamp((mm.x - file.thumbX[0]) / (file.thumbX[1] - file.thumbX[0]) * Float(nx - 1), 0, Float(nx) - 1.001), y = simd_clamp((mm.y - file.thumbY[0]) / (file.thumbY[1] - file.thumbY[0]) * Float(ny - 1), 0, Float(ny) - 1.001)
        let i = Int(x), j = Int(y), fx = x - Float(i), fy = y - Float(j)
        return (0..<5).map { c in
            func g(_ h: Int, _ a: Int, _ b: Int) -> Float { thumb[(((h * ny) + b) * nx + a) * 5 + c] }
            func f(_ h: Int) -> Float { (g(h, i, j) * (1 - fx) + g(h, i + 1, j) * fx) * (1 - fy) + (g(h, i, j + 1) * (1 - fx) + g(h, i + 1, j + 1) * fx) * fy }
            return f(1) + (f(0) - f(1)) * high
        }
    }

    func update(_ dt: Float) {
        guard var r = run else { return }
        r.time += dt * r.speed
        let end = Float(r.clip.count - 1) / 60
        if !r.clip.loop, r.speed > 0, r.time >= end {
            if let n = r.next, let c = file.clips.first(where: { $0.name == n }) { r = Run(clip: c, time: r.time - end, speed: r.speed, next: nil); from = poses; ease = 0; easeTime = 0.12; playing = n } else { r.time = end; done = true }
        }
        run = r
        var p = read(r.clip, r.time)
        if ease < 1, !from.isEmpty { ease = min(1, ease + dt / easeTime); let k = ease * ease * (3 - 2 * ease); for i in p.indices where i < from.count { p[i] = Self.mix(from[i], p[i], k) } }
        // the thumb goes its own way over the glass, quick at first and soft at the end
        let holds = p.first.map { $0.own > 0.99 && $0.grips.contains { file.grips[$0.0] == "phone" } } ?? false
        thumbHold += ((touch != nil && holds ? 1 : 0) - thumbHold) * min(1, dt * 14)
        if thumbHold > 0.002, !p.isEmpty {
            if let t = touch { let k = 1 - exp(-dt * 19), g = SIMD3(t.at.x, t.at.y, t.down); let d = g - thumbAt; thumbAt += SIMD3(d.x * k, d.y * k, d.z * (1 - exp(-dt * 34))) }
            let bend = thumb(SIMD2(thumbAt.x, thumbAt.y), 1 - thumbAt.z); for c in 0..<5 { p[0].joint[16 + c] += (bend[c] - p[0].joint[16 + c]) * thumbHold }
            if let g = file.grips.firstIndex(of: "press") { p[0].grips.removeAll { $0.0 == g }; let k = simd_smoothstep(0.75, 1, thumbAt.z) * thumbHold; if k > 0.01 { p[0].grips.append((g, k)) } }
            p[0].eye.y += 0.0011 * simd_smoothstep(0.8, 1, thumbAt.z) * thumbHold                 // the phone gives a little under it
        }
        poses = p
        act = p.first?.act ?? 0
        if let moves { thing = moves(act) }
        settle(r.clip)
    }

    // MARK: bones

    private static func about(_ a: V3, _ d: Float) -> float3x3 { float3x3(simd_quatf(angle: d * .pi / 180, axis: simd_normalize(a))) }
    private static func mirror(_ q: simd_quatf) -> simd_quatf { simd_quatf(ix: q.imag.x, iy: -q.imag.y, iz: -q.imag.z, r: q.real) }

    private func settle(_ clip: HandFile.Clip) {
        origin = place.columns.3.xyz; ready = []; arms = []; held = nil; shown = nil
        let turnP = simd_quatf(float3x3(place.columns.0.xyz, place.columns.1.xyz, place.columns.2.xyz)), turnT = simd_quatf(float3x3(thing.columns.0.xyz, thing.columns.1.xyz, thing.columns.2.xyz))
        for (i, p) in poses.enumerated() {
            let left = i == 1 || (poses.count == 1 && clip.side == "left"), flip: Float = left ? -1 : 1, X = V3(1, 0, 0), Y = V3(0, 1, 0)
            let qe = turnP * (left ? Self.mirror(p.eyeTurn) : p.eyeTurn), qt = turnT * (left ? Self.mirror(p.thingTurn) : p.thingTurn)
            let pe = turnP.act(p.eye * V3(flip, 1, 1)), pt = thing.columns.3.xyz - origin + turnT.act(p.thing * V3(flip, 1, 1))
            let H = simd_float3x3(simd_slerp(qe, qt, p.on)), at = simd_mix(pe, pt, V3(repeating: p.on))      // the hand, seen from the eye but along the world's axes
            // every joint's own turn
            var T = [float3x3](repeating: matrix_identity_float3x3, count: 19), ang = [Float](repeating: 0, count: 27), j = p.joint
            func ax(_ b: Int, _ k: Int) -> V3 { file.axes[b][k] }
            for d in 1..<5 {
                let b = Self.first[d], o = (d - 1) * 4, r = file.rest[d]
                func f(_ a: Float, _ c: Float) -> float3x3 { Self.about(X, a) * Self.about(Y, c) }
                T[b] = f(j[o], j[o + 3]) * f(r[0], r[3]).transpose; T[b + 1] = Self.about(ax(b + 1, 0), j[o + 1] - r[1]); T[b + 2] = Self.about(ax(b + 2, 0), j[o + 2] - r[2])
                ang[b] = j[o]; ang[b + 1] = j[o + 1]; ang[b + 2] = j[o + 2]
            }
            let r = file.rest[0]
            T[4] = Self.about(ax(4, 0), j[16]) * Self.about(ax(4, 1), j[17]) * Self.about(ax(4, 2), j[18]); T[5] = Self.about(ax(5, 0), j[19] - r[3]); T[6] = Self.about(ax(6, 0), j[20] - r[4]); ang[5] = j[19]; ang[6] = j[20]
            for k in 0..<3 { ang[21 + k * 2] = max(0, j[16 + k]); ang[22 + k * 2] = max(0, -j[16 + k]) }
            T[3] = Self.about(X, j[21]); T[2] = Self.about(X, j[21] * 0.45); j = []
            // the arm: shoulder, elbow, wrist
            let from = body ?? place, right = simd_normalize(V3(from.columns.0.x, from.columns.0.y, 0) + V3(1e-5, 0, 0)), ahead = simd_cross(V3(0, 0, 1), right)
            let s = from.columns.3.xyz - origin + right * shoulder.x * flip + ahead * shoulder.y + V3(0, 0, 1) * shoulder.z; var w = at - s; let far = max(0.05, simd_length(w)), reach = min(far, (arm.x + arm.y) * 0.995); w /= far
            let x = (arm.x * arm.x - arm.y * arm.y + reach * reach) / (2 * reach), y = sqrt(max(0, arm.x * arm.x - x * x)); var pole = V3(0, 0, -1) + right * flip * (clip.out ?? 0.42) - ahead * 0.85; pole = simd_normalize(pole - w * simd_dot(pole, w))
            let elbow = at - w * (reach - x) + pole * y
            // in the hand's own space (the left one's is mirrored)
            let S = float3x3(diagonal: V3(flip, 1, 1)), a = ax(0, 2), b = S * (H.transpose * simd_normalize(at - elbow)); let c = simd_cross(a, b), n = simd_length(c), deg = min(atan2(n, simd_dot(a, b)) * 180 / .pi, mostWrist)
            let R0 = n > 1e-5 ? Self.about(c, deg) : matrix_identity_float3x3; T[1] = R0.transpose
            let flex = atan2(T[1].columns.1.z, T[1].columns.2.z) * 180 / .pi; ang[19] = max(0, flex); ang[20] = max(0, -flex)
            // bones, from the arm outwards
            var M = [float3x3](repeating: matrix_identity_float3x3, count: 19), t = [V3](repeating: .zero, count: 19)
            for q in 0..<19 { let up = file.parent[q], m = up < 0 ? R0 : M[up], v = up < 0 ? file.joints[1] - R0 * file.joints[1] : t[up]; M[q] = up < 0 ? m : m * T[q]; t[q] = up < 0 ? v : m * file.joints[q] + v - M[q] * file.joints[q] }
            var one = HandU(bone: (matrix_identity_float4x4, matrix_identity_float4x4, matrix_identity_float4x4, matrix_identity_float4x4, matrix_identity_float4x4, matrix_identity_float4x4, matrix_identity_float4x4, matrix_identity_float4x4, matrix_identity_float4x4, matrix_identity_float4x4, matrix_identity_float4x4, matrix_identity_float4x4, matrix_identity_float4x4, matrix_identity_float4x4, matrix_identity_float4x4, matrix_identity_float4x4, matrix_identity_float4x4, matrix_identity_float4x4, matrix_identity_float4x4), half: (.zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero, .zero))
            let K = H * S
            withUnsafeMutableBytes(of: &one.bone) { let o = $0.bindMemory(to: float4x4.self); for q in 0..<19 { let m = K * M[q], v = at + K * t[q] * 0.001; o[q] = float4x4(V4(m.columns.0, 0), V4(m.columns.1, 0), V4(m.columns.2, 0), V4(v, 1)) } }
            withUnsafeMutableBytes(of: &one.half) { let o = $0.bindMemory(to: V4.self); for q in 0..<27 where file.full[q] > 0 { let h = file.half[q], e = file.full[q], a = ang[q], hi = simd_clamp((a - h) / (e - h), 0, 1.15); o[q] = V4(a <= h ? max(0, a / h) : 1 - hi, hi, q < 19 ? simd_clamp(a / 75, 0, 1) : 0, 0) } }
            for (k, g) in p.grips.sorted(by: { $0.1 > $1.1 }).prefix(4).enumerated() { one.grip[k] = UInt32(g.0); one.much[k] = g.1 }
            one.info = V4(Float(file.points), flip, 0, 0); ready.append((one, !left))
            let fore = withUnsafeBytes(of: &one.bone) { $0.load(as: float4x4.self) }
            // the upper arm: from where the elbow really came to lie, up to the shoulder
            let down = simd_normalize((fore * V4(a, 0)).xyz), joint = at - down * arm.y, lift = simd_normalize(joint - s), bendE = simd_dot(down, lift) > -0.999 ? simd_quatf(from: down, to: lift) : simd_quatf(ix: 0, iy: 0, iz: 0, r: 1)
            var upper = float4x4(bendE); upper.columns.3 = V4(joint - bendE.act(joint), 1); arms.append((fore, upper * fore))
            // the thing goes with the hand
            if i == 0, let g = p.grips.max(by: { $0.1 < $1.1 }).map({ file.grips[$0.0] == "press" ? "phone" : file.grips[$0.0] }) ?? (clip.a >= 0 ? file.grips[clip.a] : nil), ["phone", "ear", "pick", "key"].contains(g) {
                shown = g == "key" ? "key" : "phone"
                if p.own > 0.001 {
                    // between two grips it slides from the one to the other
                    var q0 = simd_quatf(ix: 0, iy: 0, iz: 0, r: 0), v0 = V3(), sum: Float = 0
                    for (k, m) in p.grips where file.grips[k] != "press" { guard let h = file.holds[file.grips[k]] else { continue }; let q = simd_quatf(float3x3(h.R[0], h.R[1], h.R[2])); q0.vector += (simd_dot(q0.vector, q.vector) < 0 ? -q.vector : q.vector) * m; v0 += h.at * m; sum += m }
                    if sum < 0.02, let h = file.holds[g] { q0 = simd_quatf(float3x3(h.R[0], h.R[1], h.R[2])); v0 = h.at; sum = 1 }
                    let R = H * float3x3(simd_normalize(q0)), v = at + H * (v0 / sum) * 0.001; held = float4x4(V4(R.columns.0, 0), V4(R.columns.1, 0), V4(R.columns.2, 0), V4(v + origin, 1))
                    if p.own < 0.999 { let l = lying, k = p.own * p.own * (3 - 2 * p.own), q = simd_slerp(simd_quatf(float3x3(l.columns.0.xyz, l.columns.1.xyz, l.columns.2.xyz)), simd_quatf(R), k); held = float4x4(q); held!.columns.3 = V4(simd_mix(l.columns.3.xyz, v + origin, V3(repeating: k)), 1) }
                }
            }
        }
    }

    /// The phone as it lies on a desk, `thing` being the place under its middle: turned twelve degrees to the left.
    var lying: float4x4 { thing * float4x4(V4(cos(0.2094), sin(0.2094), 0, 0), V4(-sin(0.2094), cos(0.2094), 0, 0), V4(0, 0, 1, 0), V4(0, 0, 0.004, 1)) }
    /// The four corners of the phone's picture in the world: upper left, upper right, lower right, lower left, as its reader sees them. nil when no phone is in the hand.
    /// For drawing the game's own live phone in the right place; or give that picture as `screen` and it is drawn here, under the thumb, with the glass over it.
    var glass: [V3]? {
        guard shown == "phone", let h = held else { return nil }
        return [V3(-0.03215, 0.0698, 0.004), V3(0.03215, 0.0698, 0.004), V3(0.03215, -0.0698, 0.004), V3(-0.03215, -0.0698, 0.004)].map { (h * V4($0, 1)).xyz }
    }

    // MARK: a picture

    private var light = HandLight()

    /// Moves the skin and draws the lamp's shadow. Before the render pass, once a picture.
    func prepare(_ c: MTLCommandBuffer, viewProj: float4x4) {
        guard !ready.isEmpty else { return }
        turn = (turn + 1) % 3
        for p in pictures { p.want(quality.detail) }
        let b = u[turn], v = live[turn]
        for (i, r) in ready.enumerated() { (b.contents() + i * MemoryLayout<HandU>.stride).storeBytes(of: r.0, as: HandU.self) }
        let e = c.makeComputeCommandEncoder()!; e.label = "Hands"
        for (k, s) in [move, face].enumerated() {
            if k == 1 { e.memoryBarrier(scope: .buffers) }
            e.setComputePipelineState(s); e.setBuffer(data, offset: file.arrays["base"]!.at, index: 0); e.setBuffer(data, offset: file.arrays["fix"]!.at, index: 1); e.setBuffer(data, offset: file.arrays["left"]!.at, index: 2)
            for i in ready.indices { e.setBuffer(b, offset: i * MemoryLayout<HandU>.stride, index: 3); e.setBuffer(v, offset: i * file.points * 32, index: 4); e.dispatchThreads(MTLSize(width: file.points, height: 1, depth: 1), threadsPerThreadgroup: MTLSize(width: min(256, s.maxTotalThreadsPerThreadgroup), height: 1, depth: 1)) }
        }
        e.endEncoding()

        // light. The strongest lamp throws the shadow
        var l = HandLight(); let mid = ready.indices.reduce(V3()) { $0 + hand($1) } / Float(ready.count)
        l.viewProj = viewProj * float4x4(V4(1, 0, 0, 0), V4(0, 1, 0, 0), V4(0, 0, 1, 0), V4(origin, 1)); l.from = V4(origin, (close ?? isClose) ? 1 : 0)
        let near = lamps.filter(\.on).map { ($0, simd_reduce_max($0.color) / max(0.01, simd_distance_squared($0.at - origin, mid))) }.sorted { $0.1 > $1.1 }.prefix(6)
        withUnsafeMutableBytes(of: &l.lamp) { let o = $0.bindMemory(to: HandLampU.self); for (i, q) in near.enumerated() { o[i] = HandLampU(at: V4(q.0.at - origin, q.0.size), color: V4(q.0.color, i == 0 ? 1 : 0)) } }
        l.even = V4(even, Float(room?.probe ?? 0)); l.glowOut.w = room?.power ?? 0; l.info = V4(Float(near.count), airMap?.power ?? 0, airMap?.ground ?? 0, wet); l.grid = airMap?.grid ?? .zero; l.skin = V4(relief, 0, 0, 1 / Float(quality.shadow))
        if shown == "phone", let h = held { l.glow = V4(h.columns.3.xyz - origin + h.columns.2.xyz * 0.00403, 0.0698); l.glowUp = V4(h.columns.1.xyz, 0.03215); l.glowOut = V4(h.columns.2.xyz, l.glowOut.w); l.glowColor = V4(glow, screen?.1 ?? 0) }
        let radius: Float = ready.count > 1 ? 0.42 : 0.24
        if let q = near.first?.0 {
            let d = q.at - origin - mid, far = simd_length(d), z = d / far, x = simd_normalize(simd_cross(abs(z.z) > 0.95 ? V3(0, 1, 0) : V3(0, 0, 1), z)), y = simd_cross(z, x), k = max(1, (far * far - radius * radius).squareRoot() / radius) * 0.98, n = max(0.02, far - radius * 2.2), f = far + radius
            // seen from the lamp; depth in metres, so that softness can be told from it
            if far > radius * 1.6 { l.shade = float4x4(rows: [V4(x / radius, -simd_dot(x, mid) / radius), V4(y / radius, -simd_dot(y, mid) / radius), V4(-z / (f - n), (simd_dot(z, mid) + (far - n)) / (f - n)), V4(0, 0, 0, 1)]); _ = k } else { l.shade = float4x4(rows: [V4(x / radius, -simd_dot(x, mid) / radius), V4(y / radius, -simd_dot(y, mid) / radius), V4(-z / (3 * radius), simd_dot(z, mid) / (3 * radius) + 0.5), V4(0, 0, 0, 1)]) }
        }
        light = l
        let s = MTLRenderPassDescriptor(); s.depthAttachment.texture = shade; s.depthAttachment.loadAction = .clear; s.depthAttachment.clearDepth = 1; s.depthAttachment.storeAction = .store
        let q = c.makeRenderCommandEncoder(descriptor: s)!; q.label = "Hands' shadow"
        if !near.isEmpty {
            q.setDepthStencilState(below); q.setDepthBias(0.5, slopeScale: 1.5, clamp: 0.01)
            q.setRenderPipelineState(draw["handShade"]!); skins(q, coarse: !quality.fine)
            q.setRenderPipelineState(draw["stuffShade"]!); stuffs(q, nil)
            occluders?(q, l.shade * float4x4(V4(1, 0, 0, 0), V4(0, 1, 0, 0), V4(0, 0, 1, 0), V4(-origin, 1)))
        }
        q.endEncoding()
    }
    private func hand(_ i: Int) -> V3 { withUnsafeBytes(of: ready[i].0.bone) { ($0.load(fromByteOffset: 64, as: float4x4.self) * V4(0, 0, 0.08, 1)).xyz } }
    /// A movement made on a thing lies among the things; one in front of the eyes does not.
    var isClose: Bool { (poses.map(\.on).max() ?? 0) < 0.02 }

    private func skins(_ e: MTLRenderCommandEncoder, coarse: Bool) {
        let r = file.arrays[coarse || !quality.fine ? "list4" : "list"]!
        e.setVertexBuffer(data, offset: file.arrays["drawn"]!.at, index: 0); e.setVertexBytes(&light, length: MemoryLayout<HandLight>.stride, index: 2); e.setVertexBuffer(data, offset: file.arrays["base"]!.at, index: 3)
        for i in ready.indices { e.setVertexBuffer(live[turn], offset: i * file.points * 32, index: 1); e.drawIndexedPrimitives(type: .triangle, indexCount: r.count, indexType: .uint32, indexBuffer: data, indexBufferOffset: r.at) }
    }
    private(set) var drawn = 0
    private func stuffs(_ e: MTLRenderCommandEncoder, _ then: ((String) -> Void)?) {
        e.setVertexBuffer(data, offset: file.arrays["stuff"]!.at, index: 0); e.setVertexBytes(&light, length: MemoryLayout<HandLight>.stride, index: 2)
        func one(_ n: String, _ m: float4x4, _ upper: float4x4? = nil) {
            guard let r = file.stuff[n] else { return }
            var t = HandThing(m: m, upper: upper ?? m, metal: V4(metal, 0)); e.setVertexBytes(&t, length: MemoryLayout<HandThing>.stride, index: 1); if then != nil { e.setFragmentBytes(&t, length: MemoryLayout<HandThing>.stride, index: 4); drawn += r[1] / 3 }
            e.drawIndexedPrimitives(type: .triangle, indexCount: r[1], indexType: .uint32, indexBuffer: data, indexBufferOffset: file.arrays["stufflist"]!.at + r[0] * 4)
        }
        if then != nil { for (n, m) in bench { var k = m; k.columns.3 -= V4(origin, 0); one("bench_" + n, k) } }
        if sleeve { for (m, u) in arms { one("sleeve", m, u) } }
        if goods, let n = shown { var m = held ?? lying; m.columns.3 -= V4(origin, 0); if held != nil || n == "phone" { one(n, m) } }
    }

    /// Draws them. Give the room (or block) first: its reflections, air and fog are used.
    func solids(_ e: MTLRenderCommandEncoder, _ r: Renderer, frame: MTLBuffer? = nil) {
        guard !ready.isEmpty else { return }
        drawn = triangles * ready.count
        if let q = room?.room { r.bind(q, e) }
        if let frame { e.setFragmentBuffer(frame, offset: 0, index: 1) }
        e.setDepthStencilState(write)
        e.setFragmentBytes(&light, length: MemoryLayout<HandLight>.stride, index: 3)
        for (i, p) in pictures.enumerated() { e.setFragmentTexture(p.texture, index: i) }
        e.setFragmentTexture(shade, index: 3); e.setFragmentTexture(airMap?.map ?? noAir, index: 4)
        e.setRenderPipelineState(draw["hand"]!); skins(e, coarse: false)
        e.setFragmentTexture(screen?.0 ?? dark, index: 0)
        e.setRenderPipelineState(draw["stuff"]!); stuffs(e) { _ in }
        r.count(drawn)
    }
}
