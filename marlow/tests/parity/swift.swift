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
        for line in try String(contentsOfFile: a[4], encoding: .utf8).split(separator: "\n") where !line.hasPrefix("#") {
            let f = line.split(separator: " ").map(String.init), n = f.map { Float($0) ?? 0 }
            guard f.count == 13, only.isEmpty || only.contains(f[0]) else { continue }
            let w = Int(f[10])!, h = Int(f[11])!, flags = f[12], mobile = flags.contains("mobile"), run = flags.contains("run"), rad = Float.pi / 180
            let effort = mobile ? Effort(scale: 0.85, mirror: 0.5, drops: 11000, fps: 60) : Effort()
            roam.aspect = Float(w) / Float(h)
            roam.traffic.most = flags.contains("traffic") ? 14 : 0; roam.traffic.people = flags.contains("traffic") ? 16 : 0
            let warm: Float = 4, dt: Float = 1 / 60
            roam.clock = n[9] - warm
            let p = SIMD2(n[2], n[3]), yaw = n[4] * rad, foot = f[1] == "foot"
            if foot {
                roam.car.put(SIMD3(-300, 40, roam.ground.height(SIMD2(-300, 40))), yaw: 0, on: roam.ground)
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
                shot = roam.shot(); shot.black = 0
                if foot { shot.eye = SIMD3(p, roam.ground.height(p) + n[5]); shot.yaw = yaw + n[6] * rad; shot.pitch = n[7] * rad; shot.roll = 0; shot.fov = n[8]; city.ground = roam.ground.height(p); city.wind = SIMD4(0, 0, 0, 1) }
                if foot { city.folk.removeAll { simd_distance(SIMD2($0.at.x, $0.at.y), p) < 1 } }       // the photographer is not in the picture
                renderer.slots.wait()
                let c = renderer.queue.makeCommandBuffer()!
                renderer.draw(shot, effort: effort, to: target, commands: c)
                c.commit(); c.waitUntilCompleted()
                if let e = c.error { print("GPU error", e) }
                return (c.gpuEndTime - c.gpuStartTime) * 1000
            }
            roam.clock = n[9] - warm
            for i in 0..<Int(warm * 60) {
                var hands = Roam.Hands()
                if run { hands.throttle = i > 75 ? 1 : 0 }
                if !foot, i > 60, n[6] != 0 { roam.rig.look = SIMD2(n[6] * rad, n[7] * rad) }
                roam.hands = hands
                roam.update(dt)
                _ = draw(); RunLoop.main.run(until: Date())
            }
            for _ in 0..<repeats { roam.update(dt); times.append(draw()); usleep(9000) }
            save(target, w, h, "\(a[5])/\(f[0]).png")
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
