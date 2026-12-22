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
    case "city": (renderer.city, renderer.street) = try renderer.openCity(URL(fileURLWithPath: k[1])); shot.street = V4(1, 1, 1, 1); shot.mirror = 0; if let r = try? renderer.open("lobby") { renderer.rooms = [r] }
    case "nomirror": shot.mirror = nil
    case "body":     // a thing standing somewhere: name,x,y,z,yaw degrees[,lamps,brake,r,g,b]
        let p = k[1].split(separator: ",").map(String.init), q = p.dropFirst().map { Float($0)! }
        try renderer.city!.bring([p[0]])
        var m = float4x4(simd_quatf(angle: q[3] * .pi / 180, axis: V3(0, 0, 1)))
        m.columns.3 = V4(q[0], q[1], q[2], 1)
        renderer.city!.bodies.append(Body(thing: p[0], m: m, paint: q.count > 8 ? V3(q[6], q[7], q[8]) : nil, lamps: q.count > 4 ? q[4] : 0, brake: q.count > 5 ? q[5] : 0, rain: 1))
        renderer.city!.marks.append(RoadMark(m: m * float4x4(diagonal: V4(1.35, 2.9, 1, 1)), color: V4(0.75, 0, 0, 0)))
        if q.count > 4, q[4] > 0, shot.drive == nil {
            let r = m * V4(-1, 0, 0, 0), at = m * V4(0, -2.3, 0.62, 1), to = m * V4(0, -1, -0.035, 0)
            shot.torch = (at.xyz, simd_normalize(to.xyz), 620); shot.drive = r.xyz
            renderer.city!.bodies[renderer.city!.bodies.count - 1].casts = false
        }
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
    case "beam":     // the projector's, as pack.json has it, for the first room
        let j = try JSONSerialization.jsonObject(with: Data(contentsOf: URL(fileURLWithPath: a[1] + "/pack.json"))) as! [String: Any]
        let b = ((j["rooms"] as! [String: Any])[renderer.rooms[0].file.meta.name] as! [String: Any])["beam"] as! [String: Any]
        func p3(_ x: Any) -> V3 { let q = (x as! [Any]).map { ($0 as! NSNumber).floatValue }; return V3(q[0], q[1], q[2]) }
        let to = (b["to"] as! [Any]).map(p3)
        shot.beam = Beam(at: V4(p3(b["from"]!), 1), a: V4(to[0], 1), b: V4(to[1], 1), c: V4(to[2], 1), d: V4(to[3], 1), color: V4(p3(b["color"]!) * v[0], (b["start"] as? NSNumber)?.floatValue ?? 0))
        shot.dust = true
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
if let c = renderer.city { c.stream(shot.eye, wait: true); shot.film = c.film; shot.dust = false; print("blocks", c.tiles.keys.sorted()) }
else { shot.film = renderer.rooms.first?.film ?? renderer.street?.film }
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
print("triangles", renderer.drawn, "calls", renderer.calls, "gpu ms", times.map { String(format: "%.2f", $0) }.joined(separator: " "), "memory MB", device.currentAllocatedSize / 1_000_000)
var px = [UInt8](repeating: 0, count: w * h * 4)
target.getBytes(&px, bytesPerRow: w * 4, from: MTLRegionMake2D(0, 0, w, h), mipmapLevel: 0)
let ctx = CGContext(data: &px, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4, space: CGColorSpace(name: CGColorSpace.sRGB)!, bitmapInfo: CGBitmapInfo.byteOrder32Little.rawValue | CGImageAlphaInfo.noneSkipFirst.rawValue)!
let dest = CGImageDestinationCreateWithURL(URL(fileURLWithPath: a[3]) as CFURL, "public.png" as CFString, 1, nil)!
CGImageDestinationAddImage(dest, ctx.makeImage()!, nil)
CGImageDestinationFinalize(dest)
