import CoreGraphics
import Foundation
import ImageIO
import Metal
import simd

// Draws the game's picture on this Mac.  harness PACK METALLIB OUT.png W H [key=value ...]
let a = CommandLine.arguments
let device = MTLCreateSystemDefaultDevice()!
let renderer = try Renderer(device: device, library: device.makeLibrary(URL: URL(fileURLWithPath: a[2])), pack: URL(fileURLWithPath: a[1]), output: .bgra8Unorm)
let w = Int(a[4])!, h = Int(a[5])!
var shot = Shot(), effort = Effort(), frames = 4, torch: Float = 0
shot.time = 3
for pair in a.dropFirst(6) {
    let k = pair.split(separator: "=", maxSplits: 1).map(String.init), v = k[1].split(separator: ",").map { Float($0) ?? 0 }
    switch k[0] {
    case "rooms": renderer.rooms = try k[1].split(separator: ",").map { try renderer.open(String($0)) }; shot.mirror = renderer.rooms.first?.file.meta.mirrors.first
    case "street": renderer.street = try renderer.openStreet(); shot.street = V4(v[0], v[1], v[2], v[3])
    case "levels": for r in renderer.rooms { for i in r.levels.indices { r.levels[i] = v[min(i, v.count - 1)] } }
    case "eye": shot.eye = V3(v[0], v[1], v[2])
    case "look": let d = simd_normalize(V3(v[0], v[1], v[2]) - shot.eye); shot.yaw = atan2(d.x, d.y); shot.pitch = asin(d.z)
    case "fov": shot.fov = v[0]
    case "mirror": shot.mirror = v[0]
    case "torch": torch = v[0]
    case "gain": shot.gain = v[0]
    case "dread": shot.dread = v[0]
    case "time": shot.time = v[0]
    case "scale": effort.scale = v[0]
    case "door":
        let p = k[1].split(separator: ",").map(String.init)
        for r in renderer.rooms { if let d = r.file.meta.doors.first(where: { $0.name == p[0] }) {
            let t = Float(p[1])! * d.open * .pi / 180, q = float4x4(simd_quatf(angle: t, axis: d.axis ?? V3(0, 0, 1)))
            var o = matrix_identity_float4x4, b = o
            o.columns.3 = V4(d.hinge, 1); b.columns.3 = V4(-d.hinge, 1)
            r.set(d.name, o * q * b)
        } }
    default: fatalError("unknown \(k[0])")
    }
}
if torch > 0 {
    let l = Renderer.lens(shot, aspect: Float(w) / Float(h))
    shot.torch = (shot.eye + l.right * 0.16 - l.up * 0.22 + l.fwd * 0.1, simd_normalize(l.fwd * 3 - l.right * 0.12 + l.up * 0.12), torch)
    shot.bounce = V4(shot.eye + l.fwd * 3.2, torch * 0.05)
}
shot.film = renderer.rooms.first?.film ?? renderer.street?.film
let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .bgra8Unorm, width: w, height: h, mipmapped: false)
d.usage = [.renderTarget, .shaderRead]
d.storageMode = .shared
let target = device.makeTexture(descriptor: d)!
var times = [Double]()
for _ in 0..<frames {
    renderer.slots.wait()
    let c = renderer.queue.makeCommandBuffer()!
    renderer.draw(shot, effort: effort, to: target, commands: c)
    c.commit()
    c.waitUntilCompleted()
    if let e = c.error { print("GPU error:", e) }
    times.append((c.gpuEndTime - c.gpuStartTime) * 1000)
}
print("triangles", renderer.drawn, "gpu ms", times.map { String(format: "%.2f", $0) }.joined(separator: " "), "memory MB", device.currentAllocatedSize / 1_000_000)
var px = [UInt8](repeating: 0, count: w * h * 4)
target.getBytes(&px, bytesPerRow: w * 4, from: MTLRegionMake2D(0, 0, w, h), mipmapLevel: 0)
let ctx = CGContext(data: &px, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4, space: CGColorSpace(name: CGColorSpace.sRGB)!, bitmapInfo: CGBitmapInfo.byteOrder32Little.rawValue | CGImageAlphaInfo.noneSkipFirst.rawValue)!
let dest = CGImageDestinationCreateWithURL(URL(fileURLWithPath: a[3]) as CFURL, "public.png" as CFString, 1, nil)!
CGImageDestinationAddImage(dest, ctx.makeImage()!, nil)
CGImageDestinationFinalize(dest)
