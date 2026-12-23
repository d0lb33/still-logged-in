import CoreGraphics
import Foundation
import ImageIO
import Metal
import simd

// The native half of tests/city/ride.mm: the same moments of a drive, played, not posed.   PACK CITY METALLIB OUT
@main struct Ride {
    static func main() throws {
        let a = CommandLine.arguments, device = MTLCreateSystemDefaultDevice()!
        let renderer = try Renderer(device: device, library: device.makeLibrary(URL: URL(fileURLWithPath: a[3])), pack: URL(fileURLWithPath: a[1]), output: .bgra8Unorm)
        let folder = URL(fileURLWithPath: a[2]), (city, front) = try renderer.openCity(folder)
        renderer.street = front; renderer.city = city
        let r = try Roam(renderer: renderer, city: city, folder: folder), w = 1280, h = 592
        r.aspect = Float(w) / Float(h); r.traffic.most = 0; r.traffic.people = 0
        let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .bgra8Unorm, width: w, height: h, mipmapped: false)
        d.usage = [.renderTarget, .shaderRead]; d.storageMode = .shared
        let target = device.makeTexture(descriptor: d)!
        var hands = Roam.Hands()
        func draw() {
            var s = r.shot(); s.black = 0
            renderer.slots.wait()
            let c = renderer.queue.makeCommandBuffer()!
            renderer.draw(s, effort: Effort(), to: target, commands: c); c.commit(); c.waitUntilCompleted()
        }
        func go(_ n: Int) { for _ in 0..<n { r.hands = hands; r.update(1 / 60); draw(); RunLoop.main.run(until: Date()) } }
        func ready() { for _ in 0..<900 where !city.ready { r.update(0.0001); usleep(4000); RunLoop.main.run(until: Date()) } }
        func save(_ name: String) {
            var px = [UInt8](repeating: 0, count: w * h * 4)
            target.getBytes(&px, bytesPerRow: w * 4, from: MTLRegionMake2D(0, 0, w, h), mipmapLevel: 0)
            let c = CGContext(data: &px, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4, space: CGColorSpace(name: CGColorSpace.sRGB)!, bitmapInfo: CGBitmapInfo.byteOrder32Little.rawValue | CGImageAlphaInfo.noneSkipFirst.rawValue)!
            let d = CGImageDestinationCreateWithURL(URL(fileURLWithPath: "\(a[4])/\(name).png") as CFURL, "public.png" as CFString, 1, nil)!
            CGImageDestinationAddImage(d, c.makeImage()!, nil); CGImageDestinationFinalize(d)
            let s = r.shot(), p = r.car.position
            print(name, String(format: "car %.3f %.3f %.3f %.3f eye %.3f %.3f %.3f %.3f %.3f %.1f", p.x, p.y, p.z, r.car.yaw, s.eye.x, s.eye.y, s.eye.z, s.yaw, s.pitch, s.fov))
        }
        func put(_ p: SIMD2<Float>, _ yaw: Float, _ v: Float) {
            r.travel(to: p); r.car.put(SIMD3(p.x, p.y, r.ground.height(p)), yaw: yaw, on: r.ground); ready(); go(1); r.rig.reset(); go(59)      // Car.put leaves `reversing` on until the next step, and the eye would start in front of the car; ours clears it
            if v > 0 { r.car.launch(SIMD3(sin(yaw), cos(yaw), 0) * v) }
        }
        // Through a bush.
        r.rig.view = .chase
        put(SIMD2(-43.5, 223.5), .pi / 2, 9); go(80); save("leaves")
        // Backwards up to a house: the eye goes round, not onto the roof.
        put(SIMD2(-270, 76), .pi, 0); hands.brake = 1; go(100); hands = Roam.Hands(); go(20); save("wall")
        // Out of the car, with the hands on the door, and then over the shoulder.
        put(SIMD2(-9.96, -22.1), .pi / 2, 0); r.getOut(); go(25); save("door"); go(60); save("beside")
        r.getIn(); go(45); save("seat")
    }
}
