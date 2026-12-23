import CoreGraphics
import Foundation
import ImageIO
import Metal
import simd

// The native game does what tests/bodies.mm wrote down: Sam and Jules in the same
// places with the same poses, seen from the same place. Pictures, and every joint.
// people-swift PACK CITY METALLIB BODIES OUTFOLDER [only=a,b] [time=N]
@main struct People {
    static func main() throws {
        let a = CommandLine.arguments
        var only: Set<String> = [], repeats = 0
        for o in a.dropFirst(6) { if o.hasPrefix("only=") { only = Set(o.dropFirst(5).split(separator: ",").map(String.init)) }; if o.hasPrefix("time=") { repeats = Int(o.dropFirst(5))! } }
        let device = MTLCreateSystemDefaultDevice()!
        let renderer = try Renderer(device: device, library: device.makeLibrary(URL: URL(fileURLWithPath: a[3])), pack: URL(fileURLWithPath: a[1]), output: .bgra8Unorm)
        let folder = URL(fileURLWithPath: a[2])
        let (city, front) = try renderer.openCity(folder); renderer.street = front; renderer.city = city
        let roam = try Roam(renderer: renderer, city: city, folder: folder)
        roam.look(); if roam.shoulder { roam.look() }
        roam.traffic.most = 0; roam.traffic.people = 0
        let w = 1200, h = 700; roam.aspect = Float(w) / Float(h)
        let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .bgra8Unorm, width: w, height: h, mipmapped: false)
        d.usage = [.renderTarget, .shaderRead]; d.storageMode = .shared
        let target = device.makeTexture(descriptor: d)!
        roam.stand(SIMD2<Float>(-16, -9), facing: 0); roam.passenger = .init(thing: Roam.seat)
        roam.openSam(folder.deletingLastPathComponent().appendingPathComponent("people/sam"))
        city.jules!.call(); _ = city.jules!.stranger(0)
        for _ in 0..<6000 where !city.ready || !city.jules!.friendly || city.beside == nil || city.jules!.face == nil || city.jules!.stranger(0) == nil { roam.update(0.0001); usleep(4000); RunLoop.main.run(until: Date()) }
        let sam = city.beside!
        // The hands and the phone, with the same page on it as in tests/bodies.mm.
        let hands = try HandModel(folder: folder.appendingPathComponent("things/hands_jules"), device: device, queue: renderer.queue, library: renderer.library)
        hands.goods = false; hands.wet = 0.4; hands.shadeOf = renderer
        let phones = try HeldScreen(file: URL(fileURLWithPath: a[1]).appendingPathComponent("phone/held.bin"), device: device, library: renderer.library, color: renderer.hdr, samples: renderer.samples)
        let chart = Self.chart(device, renderer.queue)
        // He listens, and looks at whoever looks at him, as in the game.
        let lips = try Lips(contentsOf: folder.deletingLastPathComponent().deletingLastPathComponent().appendingPathComponent("Slice/lips.json"))
        var acted: Float = -10
        guard city.jules!.friendly else { fatalError("Sam's body") }
        for _ in 0..<150 { roam.update(0.0001); usleep(4000); RunLoop.main.run(until: Date()) }          // the strangers, whole
        var name = "", frame = 0, numbers = "", times = [Double]()
        struct Frame { var n = [Float](), h = [Float](), folk = [Folk](), poses = [Int: Jules.Pose]() }
        var now: Frame?, started = false
        func draw(_ q: Frame) -> Double {
            let n = q.n, matrix = Self.car(V3(n[1], n[2], n[3]), n[4], n[5], n[6]), rides = n[10] > 0.5, wheel = n[11] > 0.5, driving = rides || wheel
            roam.clock = n[0]
            if driving { roam.rig.view = .chase; roam.sit() } else { roam.stand(SIMD2<Float>(n[12], n[13]), facing: n[15]) }
            roam.passenger = rides ? .init(thing: Roam.seat) : nil
            if !rides { city.beside = sam }                 // he walks: Roam lends him all the same
            roam.door = n[8]; roam.farDoor = n[9]; roam.clock = n[0]; roam.dress(0)
            var shot = roam.shot(); shot.black = 0; shot.time = n[0]
            shot.eye = V3(n[12], n[13], n[14]); shot.yaw = n[15]; shot.pitch = n[16]; shot.roll = 0; shot.fov = n[17]
            let inside = driving && simd_distance((matrix.inverse * V4(shot.eye, 1)).xyz, V3(0, 0, 0.9)) < 0.9     // the eye is in the car: Roam.glowing
            let glow: Float = inside ? 0.022 : max(n[8], n[9]) > 0.05 ? 0.05 * max(n[8], n[9]) : driving && rides ? 0.13 : 0.004
            for i in city.bodies.indices where city.bodies[i].thing == Roam.me || city.bodies[i].thing == Roam.seat { city.bodies[i].m = matrix; city.bodies[i].inner = glow }
            if wheel { city.jules!.drive(at: matrix, steering: 0, clock: n[0], inner: glow) }
            renderer.hands = nil; renderer.phones = nil; renderer.soft.much = V4(); let within = inside && !q.h.isEmpty
            if !q.h.isEmpty {
                let g = q.h, holds = g[0] > 0.5; var near = shot; near.yaw += g[1]; near.pitch += g[2]
                func eye(_ s: Shot) -> float4x4 { var m = float4x4(simd_quatf(angle: -s.yaw, axis: V3(0, 0, 1)) * simd_quatf(angle: s.pitch, axis: V3(1, 0, 0))); m.columns.3 = V4(s.eye, 1); return m }
                near.eye += eye(near).columns.1.xyz * g[4]
                if holds, hands.playing != "phone_hold" { hands.play("phone_hold", then: "phone_hold", ease: 0.001) } else if !holds, hands.playing == "phone_hold" { hands.stop() }
                hands.closer = g[5]; hands.fore = holds && within; hands.shaded = g[12]; hands.touch = holds ? HandTouch(at: SIMD2(1.12, 0.62), down: 0) : nil
                hands.tick(near, 1 / 30, car: within ? matrix : nil, steering: n[7])
                func seenBy(_ m: float4x4) -> float4x4 { let l = hands.lens, k = float3x3(l.columns.0.xyz, l.columns.1.xyz, l.columns.2.xyz); var o = float4x4(V4(k * m.columns.0.xyz, 0), V4(k * m.columns.1.xyz, 0), V4(k * m.columns.2.xyz, 0), V4()); o.columns.3 = V4(near.eye + k * (m.columns.3.xyz - near.eye), 1); return o }
                phones.items = holds ? hands.held.map { [.init(kind: .jules, m: seenBy($0), close: true, screen: chart, bright: g[6], wet: g[7])] } ?? [] : []
                phones.cradle = nil; hands.glow = holds ? V3(g[8], g[9], g[10]) * 2 * g[6] * 0.7 : V3()
                if holds { renderer.soft.a = V4(g[13], g[14], g[15], g[16]); renderer.soft.b = V4(g[17], g[18], g[19], g[20]) }; renderer.soft.much = V4(g[11], roam.aspect, 0, 0)
                renderer.hands = hands; renderer.phones = phones
            }
            city.folk = q.folk; city.jules!.poses = q.poses; city.jules!.headless = false; city.inCar = within
            sam.take(lips.face(nil, now: Double(n[0])), channels: lips.channels, toward: shot.eye, dt: min(max(n[0] - acted, 0), 0.1)); acted = n[0]
            city.ground = roam.ground.height(SIMD2<Float>(n[12], n[13])); city.wind = SIMD4(0, 0, 0, 1)
            renderer.slots.wait()
            let c = renderer.queue.makeCommandBuffer()!
            renderer.draw(shot, effort: Effort(), to: target, commands: c)
            c.commit(); c.waitUntilCompleted()
            return (c.gpuEndTime - c.gpuStartTime) * 1000
        }
        func finish(_ last: Bool) {
            guard let q = now, only.isEmpty || only.contains(name) else { return }
            times.append(draw(q))
            if name.hasPrefix("coats") { if frame == 0 { for _ in 0..<60 { _ = draw(q); usleep(30000); RunLoop.main.run(until: Date()) } }; usleep(20000); RunLoop.main.run(until: Date()) }          // strangers near by are read whole
            if frame % 15 == 14 || last { numbers += "frame \(frame)\n" + city.jules!.told() + sam.told() + (renderer.hands.map { h in "hand even \(h.even) air \(h.airMap?.power ?? 0)\n" + h.lamps.map { "hand lamp \($0.at.x) \($0.at.y) \($0.at.z) \($0.size)  \($0.color.x) \($0.color.y) \($0.color.z)\n" }.joined() } ?? "") }
            frame += 1
        }
        for line in try String(contentsOfFile: a[4], encoding: .utf8).split(separator: "\n") {
            let f = line.split(separator: " ")
            func v(_ i: Int) -> V3 { V3(Float(f[i])!, Float(f[i + 1])!, Float(f[i + 2])!) }
            switch f[0] {
            case "S":
                name = String(f[1]); frame = 0; now = nil; times = []; numbers += "scene \(name)\n"
                started = false
            case "F": finish(false); now = Frame(n: f.dropFirst().map { Float($0)! })
                if !started { started = true; roam.car.put(V3(now!.n[1], now!.n[2], now!.n[3]), yaw: now!.n[4], on: roam.ground) }
            case "B":
                let who = f[1] == "0" ? Jules.figure : Jules.friend
                now!.folk.append(Folk(figure: who, at: v(2), yaw: Float(f[5])!, walked: Float(f[6])!, still: Float(f[7])!, time: Float(f[8])!))
                if f[9] == "1" {
                    var i = 11; func num() -> Float { defer { i += 1 }; return Float(f[i])! }; func vec() -> V3 { defer { i += 3 }; return v(i) }
                    var p = Jules.Pose()
                    func hold() -> Jules.Pose.Hold? { guard num() > 0 else { return nil }; let at = vec(), fingers = vec(), back = vec(), shut = num(), w = num(); return .init(at: at, fingers: fingers, back: back, shut: shut, w: w, elbow: num() > 0 ? vec() : nil) }
                    func step() -> Jules.Pose.Step? { guard num() > 0 else { return nil }; let at = vec(), yaw = num(), w = num(); return .init(ankle: at, yaw: yaw, w: w, tilt: num()) }
                    p.hands.0 = hold(); p.hands.1 = hold(); p.steps.0 = step(); p.steps.1 = step()
                    if num() > 0 { p.knees = vec() }; p.bend = vec()
                    if num() > 0 { let x = num(); p.look = SIMD2(x, num()) }
                    if num() > 0 { let at = vec(); p.eyes = (at, num()) }
                    p.rooted = num() > 0
                    now!.poses[who] = p
                }
            case "H": now!.h = f.dropFirst().map { Float($0)! }
            case "P": now!.folk.append(Folk(figure: city.jules!.stranger(Int(f[1])!)!, at: v(2), yaw: Float(f[5])!, walked: Float(f[6])!, still: Float(f[7])!, time: Float(f[8])!))
            case "E":
                finish(true)
                guard only.isEmpty || only.contains(name) else { continue }
                var t = [Double](), v = [Double](); let q = now!; var none = q; none.folk = []; none.poses = [:]; none.n[10] = 0; none.n[11] = 0
                for _ in 0..<repeats { var x = 0.0; for _ in 0..<4 { x = draw(q) }; t.append(x); for _ in 0..<4 { x = draw(none) }; v.append(x) }; t.sort(); v.sort(); if repeats > 0 { _ = draw(q) }
                Self.save(target, w, h, "\(a[5])/\(name).png")
                print(name, t.isEmpty ? "" : String(format: "gpu quick %.2f ms, median %.2f; without people %.2f, %.2f", t[t.count / 10], t[t.count / 2], v[v.count / 10], v[v.count / 2]), "tris \(city.jules!.drawn), on the card \(device.currentAllocatedSize / 1_000_000) MB"); fflush(stdout)
            default: break
            }
        }
        try numbers.write(toFile: "\(a[5])/numbers-swift.txt", atomically: true, encoding: .utf8)
    }
    static func car(_ at: V3, _ yaw: Float, _ pitch: Float, _ roll: Float) -> float4x4 {
        func t(_ a: Float, _ x: V3) -> float4x4 { float4x4(simd_quatf(angle: a, axis: x)) }
        var m = t(.pi - yaw, V3(0, 0, 1)) * t(-pitch, V3(1, 0, 0)) * t(-roll, V3(0, 1, 0)); m.columns.3 = V4(at, 1); return m
    }
    static func chart(_ device: MTLDevice, _ queue: MTLCommandQueue) -> MTLTexture {
        let w = 768, h = 1664, d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .bgra8Unorm_srgb, width: w, height: h, mipmapped: true); d.usage = [.shaderRead, .renderTarget]; d.mipmapLevelCount = 4
        func dot(_ x: Int, _ y: Int, _ k: Int) -> Int { y > 1100 ? ((x / 4 + y / 4) % 2 != 0 ? 230 : 30) : y > 700 ? (k == x / 256 ? 200 : 40) : (x / 96 + y / 100 * 8) * 255 / 63 }
        var px = [UInt8](repeating: 255, count: w * h * 4); for y in 0..<h { for x in 0..<w { for k in 0..<3 { px[(y * w + x) * 4 + 2 - k] = UInt8(dot(x, y, k)) } } }
        let t = device.makeTexture(descriptor: d)!; t.replace(region: MTLRegionMake2D(0, 0, w, h), mipmapLevel: 0, withBytes: px, bytesPerRow: w * 4)
        let c = queue.makeCommandBuffer()!, b = c.makeBlitCommandEncoder()!; b.generateMipmaps(for: t); b.endEncoding(); c.commit(); c.waitUntilCompleted(); return t
    }
    static func save(_ t: MTLTexture, _ w: Int, _ h: Int, _ path: String) {
        var px = [UInt8](repeating: 0, count: w * h * 4)
        t.getBytes(&px, bytesPerRow: w * 4, from: MTLRegionMake2D(0, 0, w, h), mipmapLevel: 0)
        let c = CGContext(data: &px, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4, space: CGColorSpace(name: CGColorSpace.sRGB)!, bitmapInfo: CGBitmapInfo.byteOrder32Little.rawValue | CGImageAlphaInfo.noneSkipFirst.rawValue)!
        let d = CGImageDestinationCreateWithURL(URL(fileURLWithPath: path) as CFURL, "public.png" as CFString, 1, nil)!
        CGImageDestinationAddImage(d, c.makeImage()!, nil); CGImageDestinationFinalize(d)
    }
}
extension Jules {
    /// What the card is told of Jules and Sam, in the order of tests/bodies.mm.
    func told() -> String {
        var s = ""
        func t(_ v: V4) -> String { String(format: " %.6f %.6f %.6f %.6f", v.x, v.y, v.z, v.w) }
        for (i, w) in now.enumerated() where i < memory.count * 1000 {
            let u = (memory[turn].contents() + w.at).load(as: Walker.self), rows = (memory[turn].contents() + w.at + MemoryLayout<Walker>.stride).assumingMemoryBound(to: V4.self)
            s += "who \(w.star ? 0 : i == party?.index ? 1 : 100 + Int(((u.at.x + 14) / 0.62 + 4.5).rounded()))\nat\(t(u.at))\nlean\(t(u.lean))\n"
            for k in 0..<27 { s += "row\(t(rows[k]))\n" }
            for l in [u.limb.0, u.limb.1, u.limb.2, u.limb.3] {
                func v(_ p: V4) -> String { String(format: " %.6f %.6f %.6f", p.x, p.y, p.z) }
                s += "limb \(l.a.w > 0 ? 1 : 0)" + (l.a.w > 0 ? v(l.a) + v(l.b) + v(l.to) + v(l.mid) + t(l.up) + t(l.down) : String(repeating: " 0", count: 20)) + "\n"
            }
        }
        return s
    }
}
extension FaceModel {
    /// The light his face is given: from all round in the world's axes, and the lamps.
    func told() -> String {
        let b = ring[slot].contents().load(as: FaceU.self), k = sh.contents().assumingMemoryBound(to: V4.self)
        var s = String(format: "face calm %.4f\n", calm)
        for i in 0..<9 { s += String(format: "sky %.5f %.5f %.5f\n", k[i].x, k[i].y, k[i].z) }
        withUnsafeBytes(of: b.lampAt) { a in withUnsafeBytes(of: b.lampColor) { c in
            for i in 0..<Int(b.info.z) { let p = a.bindMemory(to: V4.self)[i], q = c.bindMemory(to: V4.self)[i], w = place * V4(p.x, p.y, p.z, 1); s += String(format: "lamp %.3f %.3f %.3f %.3f  %.4f %.4f %.4f %.1f\n", w.x, w.y, w.z, p.w, q.x, q.y, q.z, q.w) } } }
        return s
    }
}
