import CoreGraphics
import Foundation
import ImageIO
import Metal
import simd

// Draws the phone's picture on this Mac. harness ASSETS METALLIB OUT.png [w h] [key=value ...]
let a = CommandLine.arguments
let device = MTLCreateSystemDefaultDevice()!
let library = try device.makeLibrary(URL: URL(fileURLWithPath: a[2]))
let renderer = try Renderer(device: device, library: library, assets: URL(fileURLWithPath: a[1]), output: .bgra8Unorm)
let w = a.count > 4 ? Int(a[4])! : 1206, h = a.count > 5 ? Int(a[5])! : 2622
var shot = Shot(), effort = Effort(), frames = 6
shot.time = 3
for pair in a.dropFirst(6) {
    let k = pair.split(separator: "="), v = k[1].split(separator: ",").map { Float($0)! }
    switch k[0] {
    case "eye": shot.eye = SIMD3(v[0], v[1], v[2])
    case "yaw": shot.yaw = v[0]
    case "tilt": shot.tilt = v[0]
    case "zoom": shot.zoom = v[0]
    case "time": shot.time = v[0]
    case "light": shot.light = SIMD4(v[0], v[1], v[2], v[3])
    case "rain": shot.rain = v[0]
    case "scale": effort.scale = v[0]
    case "drops": effort.drops = Int(v[0])
    case "touch": shot.touches.append(SIMD4(v[0], v[1], shot.time - v[2], 1))
    case "frames": frames = Int(v[0])
    default: fatalError("unknown \(k[0])")
    }
}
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
print("triangles", renderer.triangles, "gpu ms", times.map { String(format: "%.2f", $0) }.joined(separator: " "), "memory MB", device.currentAllocatedSize / 1_000_000)
var px = [UInt8](repeating: 0, count: w * h * 4)
target.getBytes(&px, bytesPerRow: w * 4, from: MTLRegionMake2D(0, 0, w, h), mipmapLevel: 0)
let space = CGColorSpace(name: CGColorSpace.sRGB)!
let ctx = CGContext(data: &px, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4, space: space, bitmapInfo: CGBitmapInfo.byteOrder32Little.rawValue | CGImageAlphaInfo.noneSkipFirst.rawValue)!
let dest = CGImageDestinationCreateWithURL(URL(fileURLWithPath: a[3]) as CFURL, "public.png" as CFString, 1, nil)!
CGImageDestinationAddImage(dest, ctx.makeImage()!, nil)
CGImageDestinationFinalize(dest)
