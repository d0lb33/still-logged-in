import CoreGraphics
import Foundation
import ImageIO
import Metal
import simd

// One picture per line of views.txt from the native engine, and where its camera and car stood, for tests/parity.mm.
// parity-swift PACK CITY METALLIB VIEWS OUTFOLDER [only=a,b] [time=N]
@main struct Parity {
    static func main() throws {
        let a = CommandLine.arguments
        var only: Set<String> = [], repeats = 0
        for o in a.dropFirst(6) { if o.hasPrefix("only=") { only = Set(o.dropFirst(5).split(separator: ",").map(String.init)) }; if o.hasPrefix("time=") { repeats = Int(o.dropFirst(5))! } }
        let device = MTLCreateSystemDefaultDevice()!
        let renderer = try Renderer(device: device, library: device.makeLibrary(URL: URL(fileURLWithPath: a[3])), pack: URL(fileURLWithPath: a[1]), output: .bgra8Unorm)
        let folder = URL(fileURLWithPath: a[2])
        let (city, front) = try renderer.openCity(folder); renderer.street = front; renderer.city = city
        let roam = try Roam(renderer: renderer, city: city, folder: folder)
        roam.look()                                         // own eyes on foot; the car's view is set below
        if roam.shoulder { roam.look() }
        var state = ""
        var up: Room?                                       // the floors above, once somebody asks for them
        let indoors: Set<String> = ["front", "lobby", "stairs", "landing", "booth"]
        for line in try String(contentsOfFile: a[4], encoding: .utf8).split(separator: "\n") where !line.hasPrefix("#") {
            let f = line.split(separator: " ").map(String.init), n = f.map { Float($0) ?? 0 }
            guard f.count == 13, only.isEmpty || only.contains(f[0]) else { continue }
            let w = Int(f[10])!, h = Int(f[11])!, flags = f[12], mobile = flags.contains("mobile"), run = flags.contains("run"), rad = Float.pi / 180
            // tier=4: a warm phone, tier=0: a cool one that can do more, App/Governor.swift
            let effort = flags.contains("tier=4") ? Effort(scale: 0.55, mirror: 0.4, drops: 7000, fps: 60, wrecks: 2, grass: 0.4) : flags.contains("tier=2") ? Effort(scale: 0.74, mirror: 0.45, drops: 11000, fps: 60, grass: 0.75) : flags.contains("tier=3") ? Effort(scale: 0.64, mirror: 0.42, drops: 9000, fps: 60, wrecks: 3, grass: 0.5) : flags.contains("tier=0") ? Effort(drops: 12000) : mobile ? Effort(scale: 0.85, mirror: 0.5, drops: 11000, fps: 60) : Effort()
            roam.aspect = Float(w) / Float(h)
            roam.traffic.most = flags.contains("traffic") ? 14 : 0; roam.traffic.people = flags.contains("traffic") && f[1] != "chase" && f[1] != "cabin" ? 16 : 0
            let warm: Float = 4, dt: Float = 1 / 60
            roam.clock = n[9] - warm
            let hall = indoors.contains(f[1]), high = ["landing", "booth", "stairs"].contains(f[1])
            let p = hall ? SIMD2(0, -4) : SIMD2(n[2], n[3]), yaw = n[4] * rad, foot = f[1] == "foot" || hall
            if foot {
                let own = flags.contains("car=mine"), to = own ? p + SIMD2(sin(yaw), cos(yaw)) * n[6] : SIMD2(-300, 40)     // Jules's, side on, or out of the way
                roam.car.put(SIMD3(to.x, to.y, roam.ground.height(to)), yaw: own ? yaw - .pi / 2 : 0, on: roam.ground)
                roam.stand(p, facing: yaw)
            } else {
                roam.rig.view = f[1] == "cabin" ? .cabin : f[1] == "bonnet" ? .bonnet : .chase
                roam.car.put(SIMD3(p.x, p.y, roam.ground.height(p)), yaw: yaw, on: roam.ground)
                roam.sit()
            }
            let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .bgra8Unorm, width: w, height: h, mipmapped: false)
            d.usage = [.renderTarget, .shaderRead]; d.storageMode = .shared
            let target = device.makeTexture(descriptor: d)!
            // blocks and the hall behind the doors
            for _ in 0..<800 where !city.ready { roam.update(0.0001); usleep(4000); RunLoop.main.run(until: Date()) }
            if simd_length(p) < 90 { for _ in 0..<2000 where roam.halls.open.isEmpty { roam.update(0.0001); usleep(4000); RunLoop.main.run(until: Date()) } }
            var times = [Double](), shot = Shot()
            func draw() -> Double {
                if flags.contains("fardoor") { roam.farDoor = 1 }
                shot = roam.shot(); shot.black = 0
                if let o = flags.split(separator: ",").first(where: { $0.hasPrefix("car=") && $0 != "car=mine" }) {     // one of the town's cars, side on
                    let to = p + SIMD2(sin(yaw), cos(yaw)) * n[6]
                    var m = float4x4(simd_quatf(angle: -yaw - .pi / 2, axis: V3(0, 0, 1)))
                    m.columns.3 = V4(to.x, to.y, roam.ground.height(to), 1)
                    city.bodies.append(Body(thing: String(o.dropFirst(4)), m: m, lamps: 1, inner: o == "car=bus" ? 0.09 : 0.002, rain: 1))
                    // what Roam.under() puts on the road below every car
                    let kind = Traffic.Kind(rawValue: String(o.dropFirst(4)))
                    let half: SIMD2<Float> = kind.map { SIMD2(Traffic.makes[$0]!.width, Traffic.makes[$0]!.length) / 2 } ?? SIMD2(0.89, 2.36)
                    do {
                        func at(_ y: Float, _ z: Float, _ x: Float, _ l: Float) -> float4x4 { var k = m; k.columns.3 = m * V4(0, y, z, 1); return k * float4x4(diagonal: V4(x, l, 1, 1)) }
                        city.marks.append(RoadMark(m: at(0, 0.012, half.x * 1.5, half.y * 1.2), color: V4(0.8, 0, 0, 0)))
                        city.marks.append(RoadMark(m: at(-half.y - 8, 0.015, 4.2, -8), color: V4(V3(1.0, 0.86, 0.62) * 0.22, 1)))
                        city.marks.append(RoadMark(m: at(half.y + 0.9, 0.014, 1.5, 1.5), color: V4(V3(1.0, 0.05, 0.02) * 0.012, 2)))
                    }
                }
                if hall {                                       // as Game.shot and Game.see have it
                    let lobby = roam.halls.open["marlow"]!
                    if high, up == nil { up = try! renderer.open("upstairs") }
                    let here = high ? up! : lobby, door = flags.split(separator: ",").first { $0.hasPrefix("door=") }.map { Float($0.dropFirst(5))! } ?? (f[1] == "front" ? 0 : 1)
                    for (name, t) in [("front1.l", door), ("front1.r", door), ("stair", high ? 1 : 0)] {
                        let d = lobby.file.meta.doors.first { $0.name == name }!
                        var o = matrix_identity_float4x4, b = o
                        o.columns.3 = V4(d.hinge, 1); b.columns.3 = V4(-d.hinge, 1)
                        lobby.set(name, o * float4x4(simd_quatf(angle: t * d.open * rad, axis: V3(0, 0, 1))) * b)
                    }
                    if high, let d = up!.file.meta.doors.first(where: { $0.name == "booth" }) {
                        var o = matrix_identity_float4x4, b = o
                        o.columns.3 = V4(d.hinge, 1); b.columns.3 = V4(-d.hinge, 1)
                        up!.set("booth", o * float4x4(simd_quatf(angle: (f[1] == "booth" ? 1 : f[1] == "landing" ? 0.55 : 0) * d.open * rad, axis: V3(0, 0, 1))) * b)
                    }
                    let set: [String: Float] = ["night": 1, "booth": 1, "lit": flags.contains("lit") ? 1 : 0, "beam": flags.contains("beam") ? 1 : 0]
                    for r in [lobby, up].compactMap({ $0 }) { r.levels = r.file.meta.layers.map { set[$0] ?? 1 } }
                    renderer.rooms = f[1] == "stairs" ? [up!, lobby] : [here]
                    shot.eye = SIMD3(n[2], n[3], n[5]); shot.yaw = yaw; shot.pitch = n[7] * rad; shot.roll = 0; shot.fov = n[8]; shot.time = roam.clock
                    if f[1] == "front" { city.ground = 0.16 } else {
                        shot.peek = Entrance.all[0].peek; shot.street = high ? nil : roam.marquee; shot.mirror = high ? nil : 0.16
                        shot.film = here.film; shot.next = here.film; shot.mix = 0; shot.dust = true; shot.gain = (high ? 1 : flags.contains("lit") ? 1.6 : 1.7) * (Float(ProcessInfo.processInfo.environment["GAIN"] ?? "1")!)
                    }
                    shot.torch = nil; shot.bounce = .zero; shot.drive = nil; shot.beam = nil
                    if flags.contains("beam") {       // the projector, as pack.json has it
                        let k = Float(0.94 + 0.06 * sin(roam.clock * 31) * sin(roam.clock * 7.3)), up: [V4] = [V4(-0.239, 12.758, 8.692, 1), V4(0.239, 12.758, 8.692, 1), V4(-0.239, 12.758, 8.466, 1), V4(0.239, 12.758, 8.466, 1)]
                        shot.beam = Beam(at: V4(0, 11.655, 8.792, 1), a: up[0], b: up[1], c: up[2], d: up[3], color: V4(5 * k, 5.6 * k, 6.2 * k, 0))
                    }
                    if flags.contains("torch") {
                        let t = shot.pitch, d = V3(sin(yaw) * cos(t), cos(yaw) * cos(t), sin(t)), r = V3(cos(yaw), -sin(yaw), 0)
                        let from = shot.eye + r * 0.17 - V3(0, 0, 0.24) + d * 0.08, to = simd_normalize(d * 3.2 - r * 0.14 + V3(0, 0, 0.18))
                        shot.torch = (from, to, 10.5)
                        let far = Float(flags.split(separator: ",").first { $0.hasPrefix("far=") }!.dropFirst(4))!          // where the beam lands, by the floor plan
                        shot.bounce = V4(from + to * max(0.5, far - 0.4), 10.5 * 0.13 / (far * far + 1.6) * 1.8)
                    }
                } else if foot { shot.eye = SIMD3(p, roam.ground.height(p) + n[5]); shot.yaw = yaw + (flags.contains("car=") ? 0 : n[6]) * rad; shot.pitch = n[7] * rad; shot.roll = 0; shot.fov = n[8]; city.ground = roam.ground.height(p); city.wind = SIMD4(0, 0, 0, 1) }
                if hall { city.folk.removeAll() } else if foot { city.folk.removeAll { simd_distance(SIMD2($0.at.x, $0.at.y), p) < 1 } }       // the photographer is not in the picture
                renderer.slots.wait()
                let c = renderer.queue.makeCommandBuffer()!
                renderer.draw(shot, effort: effort, to: target, commands: c)
                c.commit(); c.waitUntilCompleted()
                if let e = c.error { print("GPU error", e) }
                return (c.gpuEndTime - c.gpuStartTime) * 1000
            }
            roam.clock = n[9] - warm
            city.rain.carried = .zero                       // the squalls start where ours do
            roam.blade = 0; roam.stroke = 0; roam.rested = 0; roam.brisk = .slow      // and so do the wipers
            var trail = ""                                  // the car as it went, for ours to be the same: tests/parity.mm
            for i in 0..<Int(warm * 60) {
                var hands = Roam.Hands()
                if run { hands.throttle = i > 75 ? 1 : 0 }
                if !foot, i > 60, n[6] != 0 { roam.rig.look = SIMD2(n[6] * rad, n[7] * rad) }
                roam.hands = hands
                roam.update(dt)
                _ = draw(); RunLoop.main.run(until: Date())
                if !foot {
                    let c = roam.car
                    let v: [Float] = [c.position.x, c.position.y, c.position.z, c.yaw, c.velocity.x, c.velocity.y, c.speed, c.rpm, Float(c.gear), c.load, c.steering, c.braking ? 1 : 0, asin(c.forward.z), -asin(c.right.z)]
                        + [shot.eye.x, shot.eye.y, shot.eye.z, shot.yaw, shot.pitch, shot.roll, shot.fov] + c.wheels.flatMap { [$0.ground.x, $0.ground.y, $0.ground.z, $0.spray, $0.steer, $0.turned, $0.travel] } + [c.ahead, c.aside]
                    trail += v.map { String($0) }.joined(separator: " ") + " \(roam.traffic.autos.count)"
                    for a in roam.traffic.autos {           // and who else is on the road
                        let q: [Float] = [a.at.x, a.at.y, a.z, a.yaw, asin(-a.body.columns.1.z), -asin(-a.body.columns.0.z), a.speed, a.steer, a.wheel, Float(a.lamps.rawValue), a.paint.x, a.paint.y, a.paint.z]
                        trail += " \(a.kind) \(a.id) " + q.map { String($0) }.joined(separator: " ")
                    }
                    trail += "\n"
                }
            }
            for _ in 0..<repeats { roam.update(dt); times.append(draw()); usleep(9000) }
            save(target, w, h, "\(a[5])/\(f[0]).png")
            if !foot { try trail.write(toFile: "\(a[5])/\(f[0]).trail", atomically: true, encoding: .utf8) }
            let c = roam.car
            func t(_ v: [Float]) -> String { v.map { String($0) }.joined(separator: " ") }
            state += "\(f[0]) \(t([shot.eye.x, shot.eye.y, shot.eye.z, shot.yaw, shot.pitch, shot.roll, shot.fov, shot.time])) \(t([c.position.x, c.position.y, c.position.z, c.yaw, c.speed]))\n"
            times.sort()
            print(f[0], times.isEmpty ? "" : String(format: "gpu quick %.2f ms, median %.2f, p90 %.2f", times[times.count / 10], times[times.count / 2], times[times.count * 9 / 10]), "tris \(renderer.drawn) calls \(renderer.calls)"); fflush(stdout)
        }
        let out = "\(a[5])/state\(only.isEmpty && repeats == 0 ? "" : "-part").txt"
        try state.write(toFile: out, atomically: true, encoding: .utf8)
    }
    static func save(_ t: MTLTexture, _ w: Int, _ h: Int, _ path: String) {
        var px = [UInt8](repeating: 0, count: w * h * 4)
        t.getBytes(&px, bytesPerRow: w * 4, from: MTLRegionMake2D(0, 0, w, h), mipmapLevel: 0)
        let c = CGContext(data: &px, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4, space: CGColorSpace(name: CGColorSpace.sRGB)!, bitmapInfo: CGBitmapInfo.byteOrder32Little.rawValue | CGImageAlphaInfo.noneSkipFirst.rawValue)!
        let d = CGImageDestinationCreateWithURL(URL(fileURLWithPath: path) as CFURL, "public.png" as CFString, 1, nil)!
        CGImageDestinationAddImage(d, c.makeImage()!, nil)
        CGImageDestinationFinalize(d)
    }
}
