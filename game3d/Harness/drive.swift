import CoreGraphics
import Foundation
import ImageIO
import Metal
import simd

// Drives itself through the city on this Mac.  roam PACK CITY METALLIB OUTFOLDER W H from=x,y to=x,y [view=chase|cabin|bonnet] [every=seconds] [top=km/h] [for=seconds] [walk=1] [draw=0]
@main struct Drive {
    static func main() throws {
        let a = CommandLine.arguments
        var o: [String: String] = [:]
        for p in a.dropFirst(7) { let k = p.split(separator: "=", maxSplits: 1).map(String.init); o[k[0]] = k[1] }
        func pair(_ k: String) -> SIMD2<Float>? { o[k].map { let v = $0.split(separator: ",").map { Float($0)! }; return SIMD2(v[0], v[1]) } }
        let device = MTLCreateSystemDefaultDevice()!
        let renderer = try Renderer(device: device, library: device.makeLibrary(URL: URL(fileURLWithPath: a[3])), pack: URL(fileURLWithPath: a[1]), output: .bgra8Unorm)
        let folder = URL(fileURLWithPath: a[2])
        let (city, front) = try renderer.openCity(folder); renderer.street = front
        renderer.city = city; City.whole = o["whole"] != nil
        let roam = try Roam(renderer: renderer, city: city, folder: folder)
        let w = Int(a[5])!, h = Int(a[6])!, every = Float(o["every"] ?? "3")!, top = Float(o["top"] ?? "50")! / 3.6, long = Float(o["for"] ?? "60")!, draw = o["draw"] != "0"
        roam.aspect = Float(w) / Float(h)
        roam.rig.view = o["view"] == "cabin" ? .cabin : o["view"] == "bonnet" ? .bonnet : .chase
        roam.begin()
        if let p = pair("from") { roam.travel(to: p) }
        if let p = pair("stand") { roam.stand(p, facing: Float(o["turn"] ?? "0")!) }
        let to = pair("to")
        var path = to.map { way(roam.plan, SIMD2(roam.car.position.x, roam.car.position.y), $0) } ?? []
        let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .bgra8Unorm, width: w, height: h, mipmapped: false)
        d.usage = [.renderTarget, .shaderRead]; d.storageMode = .shared
        let target = device.makeTexture(descriptor: d)!
        var t: Float = 0, next: Float = 0, n = 0, worst = 0.0, sum = 0.0, count = 0, cpu = 0.0, tris = 0, calls = 0, blows = 0, memory = 0, far: Float = 0, slow = 0.0
        let old = roam.car.onImpact
        roam.car.onImpact = { k, p in if k > 0.6 { blows += 1; print(String(format: "  blow %.1f m/s at %.0f %.0f", k, p.x, p.y)) }; old?(k, p) }
        try FileManager.default.createDirectory(atPath: a[4], withIntermediateDirectories: true)
        // wait for the blocks round the start
        for _ in 0..<400 where !city.ready || !draw { roam.update(1 / 60); usleep(4000); RunLoop.main.run(until: Date()); if !draw { break } }
        roam.black = 0
        var last = SIMD2(roam.car.position.x, roam.car.position.y)
        while t < long {
            let dt: Float = 1 / 60
            t += dt
            let p = SIMD2(roam.car.position.x, roam.car.position.y), v = roam.car.speed
            far += simd_distance(p, last); last = p
            var h2 = Roam.Hands()
            if roam.way == .driving, !path.isEmpty {
                while path.count > 1, simd_distance(path[0], p) < 6 + max(0, v) * 0.45 { path.removeFirst() }
                let f = SIMD2(sin(roam.car.yaw), cos(roam.car.yaw)), r = SIMD2(f.y, -f.x), g = path[0] - p
                let bend = atan2(simd_dot(g, r), simd_dot(g, f))
                h2.steer = simd_clamp(bend * 1.9, -1, 1)
                var goal = top * simd_clamp(1.15 - abs(bend) * 1.5, 0.28, 1)
                if path.count > 4 { let k = simd_normalize(path[min(path.count - 1, 4)] - p), b2 = acos(simd_clamp(simd_dot(k, f), -1, 1)); goal = min(goal, top * simd_clamp(1.2 - b2, 0.3, 1)) }
                // whoever is in front
                for a in roam.traffic.autos { let q = a.at - p, x = simd_dot(q, r), y = simd_dot(q, f); if y > 0, y < 7 + v * 1.3, abs(x) < 1.9 { goal = min(goal, max(0, y - 6.5) * 0.7) } }
                if path.count == 1, simd_distance(path[0], p) < 9 { goal = 0; if abs(v) < 0.5, o["walk"] != nil { roam.getOut() } }
                h2.throttle = simd_clamp((goal - v) * 0.5, 0, 1)
                h2.brake = simd_clamp((v - goal - 0.6) * 0.35, 0, 1)
            } else if roam.way == .walking, let to {
                let g = to - roam.at, b = atan2(g.x, g.y) - roam.yaw
                h2.look.x = simd_clamp(b - 2 * .pi * (b / (2 * .pi)).rounded(), -0.04, 0.04)
                h2.walk = simd_length(g) > 1.5 ? SIMD2(0, 0.7) : .zero
            }
            roam.hands = h2
            let c0 = CFAbsoluteTimeGetCurrent()
            roam.update(dt)
            let one = CFAbsoluteTimeGetCurrent() - c0
            cpu += one; slow = max(slow, one); count += 1
            guard draw else { continue }
            if t >= next || o["all"] != nil {
                renderer.slots.wait()
                let c = renderer.queue.makeCommandBuffer()!
                var shot = roam.shot()
                func portrait(_ p: SIMD3<Float>, _ along: Float, _ far: Float, _ high: Float, _ aim: Float) {
                    shot.eye = p + SIMD3(cos(along) * far, sin(along) * far, high); shot.yaw = atan2(p.x - shot.eye.x, p.y - shot.eye.y); shot.pitch = atan2(aim - high, far); shot.roll = 0; shot.fov = 45
                }
                // folk=1: a portrait of one passer-by after another; cars=1: of the vehicles
                if o["folk"] != nil { let q = roam.traffic.walkers.sorted { ($0.figure, $0.id) < ($1.figure, $1.id) }; if !q.isEmpty { let w = q[(n * 2) % q.count]; portrait(w.at, w.heading + 0.5, 2.9, 1.45, 0.95); print("  figure", w.figure, w.state, w.speed, "heading", w.heading) } }
                if o["cars"] != nil { let q = roam.traffic.autos.sorted { ($0.kind.rawValue, $0.id) < ($1.kind.rawValue, $1.id) }; if !q.isEmpty { let c = q[n % q.count]; portrait(SIMD3(c.at.x, c.at.y, c.z), atan2(c.ahead.y, c.ahead.x) + (n % 2 == 0 ? 0.6 : 2.5), 6.4, 1.5, 0.7); print("  ", c.kind) } }
                if let e = o["eye"]?.split(separator: ",").compactMap({ Float($0) }), e.count > 4 { shot.eye = SIMD3(e[0], e[1], e[2]); shot.yaw = e[3]; shot.pitch = e[4]; shot.roll = 0 }
                if o["folk"] != nil || o["cars"] != nil || o["eye"] != nil { roam.city.inCar = false }
                renderer.draw(shot, effort: Effort(), to: target, commands: c)
                c.commit(); c.waitUntilCompleted()
                if let e = c.error { print("GPU error:", e) }
                let ms = (c.gpuEndTime - c.gpuStartTime) * 1000
                worst = max(worst, ms); sum += ms
                tris = max(tris, renderer.drawn); calls = max(calls, renderer.calls); memory = max(memory, device.currentAllocatedSize / 1_000_000)
                // check=1: the same picture again with nothing left out; what differs is what the visibility map got wrong
                if o["check"] != nil, t >= next {
                    func shoot(_ blind: Bool) -> [UInt8] {
                        city.blind = blind; front?.blind = blind
                        renderer.slots.wait()
                        let c = renderer.queue.makeCommandBuffer()!
                        renderer.draw(shot, effort: Effort(), to: target, commands: c); c.commit(); c.waitUntilCompleted()
                        var px = [UInt8](repeating: 0, count: w * h * 4)
                        target.getBytes(&px, bytesPerRow: w * 4, from: MTLRegionMake2D(0, 0, w, h), mipmapLevel: 0)
                        return px
                    }
                    let whole = shoot(true), k = (renderer.drawn, renderer.calls), less = shoot(false)
                    var off = 0
                    for i in 0..<w * h where (0..<3).contains(where: { abs(Int(whole[i * 4 + $0]) - Int(less[i * 4 + $0])) > 10 }) { off += 1 }
                    print(String(format: "    check: %.3f %% differs; %dk/%d -> %dk/%d", Float(off) * 100 / Float(w * h), k.0 / 1000, k.1, renderer.drawn / 1000, renderer.calls))
                }
                if o["tally"] != nil { print("   ", renderer.tally.map { "\($0.0) \($0.1 / 1000)k/\($0.2)" }.joined(separator: "  "), " all \(renderer.drawn / 1000)k/\(renderer.calls)") }
                if t >= next {
                    save(target, w, h, "\(a[4])/\(String(format: "%03d", n)).png")
                    print(String(format: "%03d  %5.1f s  at %6.1f %6.1f  %3.0f km/h  %@  %d blocks  %d cars %d people  %.1f ms", n, t, p.x, p.y, v * 3.6, roam.here, city.tiles.count, roam.traffic.autos.count, roam.traffic.walkers.count, ms))
                    n += 1; next += every
                }
            } else { usleep(1200) }
            RunLoop.main.run(until: Date())
        }
        print(String(format: "went %.0f m, %d blows, %d rescues; update %.2f ms on average, %.1f at worst; picture %.1f ms on average, %.1f at worst; most %d triangles %d calls %d MB", far, blows, roam.car.rescues, cpu / Double(count) * 1000, slow * 1000, sum / Double(max(1, n)), worst, tris, calls, memory))
    }

    /// The shortest way by road, kept to the right.
    static func way(_ plan: CityPlan, _ p: SIMD2<Float>, _ q: SIMD2<Float>) -> [SIMD2<Float>] {
        func near(_ x: SIMD2<Float>) -> (e: Int, i: Int) {
            var b = (Float.infinity, 0, 0)
            for (k, e) in plan.edges.enumerated() where e.lanes > 0 { let s = steps(e); for i in s.indices { let d = simd_distance(s[i], x); if d < b.0 { b = (d, k, i) } } }
            return (b.1, b.2)
        }
        func steps(_ e: CityPlan.Edge) -> [SIMD2<Float>] {
            var o: [SIMD2<Float>] = []
            for i in 1..<e.points.count { let a = SIMD2(e.points[i - 1].x, e.points[i - 1].y), b = SIMD2(e.points[i].x, e.points[i].y), n = max(1, Int(simd_distance(a, b) / 5)); for k in 0..<n { o.append(a + (b - a) * Float(k) / Float(n)) } }
            return o + [SIMD2(e.points.last!.x, e.points.last!.y)]
        }
        func aside(_ s: [SIMD2<Float>], _ e: CityPlan.Edge) -> [SIMD2<Float>] {
            let off = e.lanes > 1 ? e.width * 0.36 : e.width * 0.25
            return s.indices.map { i in let u = simd_normalize(s[min(i + 1, s.count - 1)] - s[max(i - 1, 0)]); return s[i] + SIMD2(u.y, -u.x) * off }
        }
        let a = near(p), b = near(q)
        if a.e == b.e { let s = steps(plan.edges[a.e]); return aside(a.i <= b.i ? Array(s[a.i...b.i]) : Array(s[b.i...a.i].reversed()), plan.edges[a.e]) }
        var cost = [Float](repeating: .infinity, count: plan.nodes.count), from = [(Int, Int)?](repeating: nil, count: plan.nodes.count), open = Set<Int>()
        let ea = plan.edges[a.e]
        cost[ea.a] = Float(a.i) * 5; cost[ea.b] = Float(steps(ea).count - a.i) * 5; open = [ea.a, ea.b]
        while let n = open.min(by: { cost[$0] < cost[$1] }) {
            open.remove(n)
            for (k, e) in plan.edges.enumerated() where e.lanes > 0 && k != a.e && (e.a == n || e.b == n) {
                let m = e.a == n ? e.b : e.a, c = cost[n] + Float(steps(e).count) * 5
                if c < cost[m] { cost[m] = c; from[m] = (n, k); open.insert(m) }
            }
        }
        let eb = plan.edges[b.e], sb = steps(eb), viaA = cost[eb.a] + Float(b.i) * 5, viaB = cost[eb.b] + Float(sb.count - b.i) * 5
        var end = viaA < viaB ? eb.a : eb.b, legs: [[SIMD2<Float>]] = [aside(viaA < viaB ? Array(sb[0...b.i]) : Array(sb[b.i...].reversed()), eb)]
        while let (n, k) = from[end] { let e = plan.edges[k], s = steps(e); legs.append(aside(e.a == n ? s : s.reversed(), e)); end = n }
        let sa = steps(ea)
        legs.append(aside(end == ea.b ? Array(sa[a.i...]) : Array(sa[0...a.i].reversed()), ea))
        // round each corner off by leaving out the ends of the legs
        var o: [SIMD2<Float>] = []
        for (i, l) in legs.reversed().enumerated() { let cut = l.count > 6 ? 1 : 0; o += i == 0 ? l.dropLast(cut + 1) : l.dropFirst(cut + 1).dropLast(i == legs.count - 1 ? 0 : cut + 1) }
        return o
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
