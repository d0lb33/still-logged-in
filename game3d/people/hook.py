"""The lines that put Jules into the city, applied to a COPY of the engine: people/hook.py FOLDER. The same lines go to whoever owns City.swift and Roam.swift."""
import sys
from pathlib import Path
D = Path(sys.argv[1])
def ed(f, *rs):
    p = D / f; s = p.read_text()
    for a, b in rs:
        assert s.count(a) == 1, (f, s.count(a), a[:90]); s = s.replace(a, b)
    p.write_text(s)
BREATH = """        for (n, w) in city.folk.enumerated() where simd_distance(w.at, eye) < 9 {
            // one breath in two or three shows; each is as long and as strong as it likes. It is let go bit by bit, hangs where it was let go, and thins out unevenly
            let who = w.figure * 71 + n * 13, every = 2.9 + 0.9 * hash(who), x = w.time / every + 0.18 * sin(w.time * 0.31 + Float(n)), k = Int(x.rounded(.down)), big = hash(who + k * 7)
            guard big > 0.42 else { continue }
            let m = city.jules?.mouth(w) ?? (1.50, 0.13, 1.1), way = V3(sin(w.yaw), -cos(w.yaw), 0), side = V3(way.y, -way.x, 0), t = (x - Float(k)) * every, long = 0.55 + 0.6 * hash(who + k * 11), life: Float = 0.75 + 0.35 * big
            for j in 0..<6 {
                let r = hash(who + k * 5 + j * 17), r2 = hash(who + k * 3 + j * 29), born = (Float(j) + 0.7 * r) / 6 * long, s = t - born
                guard s > 0, s < life else { continue }
                let q = s / life, out = (1 - exp(-3.4 * s)) * (0.13 + 0.11 * r), fall = 0.45 + 0.55 * sin(.pi * min(1, (born + 0.12) / long))
                let p = w.at + V3(0, 0, m.up) + way * (m.ahead + 0.015 + out - m.speed * s) + side * ((r2 - 0.5) * 0.16 * q) + V3(wind.x * s * 0.16, wind.y * s * 0.16, (0.09 * r - 0.03) * s)
                a.append(Cloud(at: V4(p, q), go: V4(0, 0, 0, 0.34 * big * fall * (0.55 + 0.45 * r2) * simd_smoothstep(0, 0.10, q) * pow(1 - q, 1.6)), how: V4(0.018 + (0.055 + 0.05 * r) * sqrt(q), p.z - 9, r + r2 * 3, 3)))
            }
        }
"""
if "jules?.prepare" not in (D / "Engine/City.swift").read_text():                 # already there since the lines went in
    ed("Engine/City.swift",
       ("    private(set) var cabin: Cabin?  ", "    private(set) var jules: Jules?           // drawn in full: Jules.swift. Nil keeps the old figure\n    private(set) var cabin: Cabin?  "),
       ("        cabin = Cabin(device, shelf.queue, library,", "        jules = Jules(device: device, library: library, folder: folder.deletingLastPathComponent().appendingPathComponent(\"people/walkers\"), queue: shelf.queue, hdr: hdr, samples: samples)\n        cabin = Cabin(device, shelf.queue, library,"),
       ("folk.filter { $0.figure % people.count == k &&", "folk.filter { $0.figure != Jules.figure && $0.figure % people.count == k &&"),
       ("        // lamps\n        var shown = flares\n", "        jules?.prepare(c, folk, lamps: posts, eye: eye, time: shot.time, rain: shot.rain, scale: Renderer.lens(shot, aspect: Float(r.color.width) / Float(r.color.height)).scale.y, tall: Float(r.color.height), spots: spots)\n        jules?.head(c, view: FaceView(viewProj: f.viewProj, eye: eye, pixel: 2 / (Renderer.lens(shot, aspect: Float(r.color.width) / Float(r.color.height)).scale.y * Float(r.color.height))), time: shot.time, rain: shot.rain, posts: posts, air: (air, u.air), ground: ground)\n\n        // lamps\n        var shown = flares\n"),
       ("        e.setRenderPipelineState(states[\"folk-shadow\"]!)\n        walkers(r, e, less: 1)\n", "        e.setRenderPipelineState(states[\"folk-shadow\"]!)\n        walkers(r, e, less: 1)\n        jules?.shadows(e, f.torchProj)\n"),
       ("        for t in near {\n            r.bind(t, e)\n            for (look, name) in", "        jules?.draw(e, mirrored: mirrored)\n        if !mirrored, jules?.solids(e) == true { common(e); e.setDepthStencilState(r.depthWrite) }\n        for t in near {\n            r.bind(t, e)\n            for (look, name) in"))
    ed("Engine/City.swift", ("        let shade = marks.filter { $0.color.w < 0.5 },", "        jules?.drips(e)\n        if jules?.clear(e) == true { common(e) }\n        let marks = marks + (jules?.marks ?? []), shade = marks.filter { $0.color.w < 0.5 },"))
    ed("City/Roam.swift", ("return seen ? Folk(figure: Self.me2,", "return seen ? Folk(figure: city.jules == nil ? Self.me2 : Jules.figure,"))
# the breath of the people in the street: little, uneven, only while they breathe out, left behind in the air as they walk on
if "jules?.mouth" not in (D / "Engine/Rain.swift").read_text():
    t = (D / "Engine/Rain.swift").read_text(); i = t.index("        for w in city.folk where simd_distance(w.at, eye) < 10 {"); j = t.index("        for (i, e) in pipes.enumerated()", i)
    (D / "Engine/Rain.swift").write_text(t[:i] + BREATH + t[j:])
# people in the cars: one line in the traffic's loop
if "jules?.seat(" not in (D / "City/Roam.swift").read_text():
    ed("City/Roam.swift", ("            bodies.append(Body(thing: n, m: a.body, pose: pose, paint: a.paint,", "            if city.jules?.seat(a.id, in: n, at: a.body, clock: clock) == true { pose[\"driver\"] = float4x4() }          // somebody real instead of the dark shape\n            bodies.append(Body(thing: n, m: a.body, pose: pose, paint: a.paint,"))
if len(sys.argv) > 2 and sys.argv[2] == "game": raise SystemExit          # only what the game itself needs
# our own copy of the test drive only: cost=N draws the same picture N times each without Jules, in full and light, by turns, and gives the middle times
# what is hidden is worked out for the game's own eye: nothing may be left out for another one
ed("Harness/drive.swift", ('if o["folk"] != nil || o["cars"] != nil || o["eye"] != nil { roam.city.inCar = false }', 'if o["folk"] != nil || o["cars"] != nil || o["eye"] != nil { roam.city.inCar = false; roam.city.blind = true; front?.blind = true; roam.city.look(shot.eye, shot.eye) }'))
# dance=x,y,seconds;x,y,seconds: the thumb held that way for that long, for looking at how they set off, turn and stop
ed("Harness/drive.swift", ("            } else if roam.way == .walking, let to {", """            } else if roam.way == .walking, let s = o["dance"] {
                var at = t
                for q in s.split(separator: ";") { let v = q.split(separator: ",").map { Float($0)! }; if at < v[2] { h2.walk = SIMD2(v[0], v[1]); break }; at -= v[2] }
            } else if roam.way == .walking, let to {"""))
ed("Harness/drive.swift", ("                if o[\"tally\"] != nil {", """                if let m = o["hair"].flatMap({ Float($0) }) { Jules.many = m }
                if let m = o["reach"].flatMap({ Float($0) }) { city.jules?.reach = m }; if o["always"] != nil { city.jules?.always = true }; if let v = pair("glow") { city.jules?.lamplight = v.x; city.jules?.even = v.y }
                if let m = o["cost"].flatMap({ Int($0) }), t >= next, let j = city.jules {
                    var ms: [[Double]] = [[], [], [], [], []], tr = [0, 0, 0, 0, 0]
                    for i in 0..<m * 5 {
                        let k = i % 5; j.off = k == 0; j.light = k == 2; j.always = k == 3 ? nil : true; j.reach = k == 4 || k == 2 ? 0 : 3.4
                        renderer.slots.wait(); let c = renderer.queue.makeCommandBuffer()!
                        renderer.draw(shot, effort: Effort(), to: target, commands: c); c.commit(); c.waitUntilCompleted()
                        if i > 14 { ms[k].append((c.gpuEndTime - c.gpuStartTime) * 1000) }; tr[k] = j.drawn
                    }
                    j.off = false; j.light = false; j.always = nil; j.reach = 3.4; let s = ms.map { $0.sorted() }
                    print("    cost, ms, fastest / tenth / middle of", s[0].count, "pictures: " + zip(["without", "full", "light body and head", "as the game chooses", "full body, own light head"], s).map { String(format: "%@ %.2f / %.2f / %.2f", $0.0, $0.1[0], $0.1[$0.1.count / 10], $0.1[$0.1.count / 2]) }.joined(separator: ", "), "| triangles", tr)
                }
                if o["tally"] != nil {"""))
# the strangers in the place of the plain walkers: one line in each, for whoever owns these files
if "jules?.stranger" not in (D / "City/Roam.swift").read_text():
    ed("City/Roam.swift", ("traffic.walkers.map { w in Folk(figure: w.figure, at", "traffic.walkers.map { w in Folk(figure: city.jules?.stranger(w.id) ?? w.figure, at"))
    ed("City/Roam.swift", ("        traffic = Traffic(plan, on: ground)\n", "        traffic = Traffic(plan, on: ground); traffic.paceOf = { [weak city] in city?.jules?.pace($0) }\n"))
    ed("City/Traffic.swift", ("        var want = w.pace\n", "        if let p = paceOf?(w.id) { w.pace = p }          // some people are slower than others\n        var want = w.pace\n"), ("final class Traffic {\n", "final class Traffic {\n    var paceOf: ((Int) -> Float?)?\n"))
    ed("Engine/City.swift", ("$0.figure != Jules.figure && $0.figure %", "$0.figure < Jules.figure && $0.figure %"))
# who=NAME: every walker of the street is this one, in their own coat (who=-: the old plain walkers); round=degrees: portraits (folk=1) from that side of them, 0 = from the front; near=metres
ed("Engine/Jules.swift", ("func stranger(_ id: Int) -> Int? { fetch?(); fetch = nil; let n", "static var only: String?\n    func stranger(_ id: Int) -> Int? { fetch?(); fetch = nil; if Self.only == \"-\" { return nil }; if let o = Self.only, let i = ones.firstIndex(where: { $0.file.name == o }) { return Self.figure + i }; let n"))
ed("Harness/drive.swift", ("portrait(w.at, w.heading + 0.5, 2.9, 1.45, 0.95)", "portrait(w.at, w.heading + (o[\"round\"].flatMap { Float($0) } ?? 29) * .pi / 180, o[\"near\"].flatMap { Float($0) } ?? 2.9, o[\"high\"].flatMap { Float($0) } ?? 1.45, o[\"high\"].flatMap { Float($0) } ?? 0.95)"))
# sam=1: Sam in the seat beside the driver; nobody=1: no passers-by; old=1: as it was before the "mirror" slot was put back after a face
ed("Engine/City.swift", ("$0.figure < Jules.friend && $0.figure % people.count == k &&", "!City.nobody && $0.figure < Jules.friend && $0.figure % people.count == k &&"), ("    var inCar = false\n", "    var inCar = false\n    static var nobody = false, old = false\n"))
p = D / "Engine/City.swift"; t = p.read_text(); assert t.count("var no: UInt32 = 0; e.setV") == 2; p.write_text(t.replace("var no: UInt32 = 0; e.setV", "var no: UInt32 = 0; if !City.old { e.setV").replace("length: 4, index: 2) }         // the face", "length: 4, index: 2) } }         // the face"))
ed("Harness/drive.swift", ("        roam.black = 0\n", """        roam.black = 0; City.nobody = o["nobody"] != nil; City.old = o["old"] != nil; Jules.only = o["who"]
        if o["sam"] != nil { roam.passenger = Roam.Cast(thing: Roam.seat); city.beside = try FaceModel(folder: folder.deletingLastPathComponent().appendingPathComponent("people/sam"), device: device, queue: renderer.queue, library: renderer.library); city.beside?.shirt = false }
"""))
ed("Engine/Jules.swift", ("    var off = false\n", "    var off = false, bald = false, plain = false\n"), ("    private func hair(_ e: MTLRenderCommandEncoder, _ w: Now, _ tag: String, share: Float, mirror: Bool, brows: Bool = true, under: (MTLBuffer, Int, Int)? = nil) {\n", "    private func hair(_ e: MTLRenderCommandEncoder, _ w: Now, _ tag: String, share: Float, mirror: Bool, brows: Bool = true, under: (MTLBuffer, Int, Int)? = nil) {\n        if bald { return }\n"),
   ("let first = now.isEmpty, lit = first &&", "let first = now.isEmpty, lit = first && !plain &&"))
# crowd=N: N strangers walking on the spot in rows just ahead of Jules, for what a full pavement costs
ed("Engine/City.swift", ("static var nobody = false, old = false", "static var nobody = false, old = false, crowd = 0"))
ed("Harness/drive.swift", ("Jules.only = o[\"who\"]\n", "Jules.only = o[\"who\"]; City.crowd = Int(o[\"crowd\"] ?? \"0\")!\n"))
ed("City/Roam.swift", ("        city.folk = traffic.walkers.map", """        defer { if let m = me, City.crowd > 0 { for i in 0..<City.crowd {
            let f = SIMD2(sin(m.yaw), -cos(m.yaw)), s = SIMD2(-f.y, f.x), d = f * (1.2 + Float(i / 4) * 1.4) + s * ((Float(i % 4) - 1.5) * 1.0 + Float(i / 4 % 2) * 0.4); var w = m
            w.figure = city.jules?.stranger(i) ?? m.figure; w.at.x += d.x; w.at.y += d.y; w.yaw += i % 3 == 0 ? .pi : 0; w.walked = clock * 1.3 + Float(i) * 0.37; w.still = 0; w.time = clock + Float(i); city.folk.append(w) } } }
        city.folk = traffic.walkers.map"""))
# follow=N: with folk=1, the N-th walker in every picture instead of one after another, for a strip of their steps
ed("Harness/drive.swift", ("let w = q[(n * 2) % q.count]", "let w = q[(o[\"follow\"].flatMap { Int($0) } ?? n * 2) % q.count]"))
# cars=1: make=KIND only that kind; round=degrees from its front (90 = its left side, where the driver sits), near=, high=, aim=, along= (looking at a place so far ahead of its middle) metres, wide=degrees of the picture
ed("Harness/drive.swift", ("let q = roam.traffic.autos.sorted { ($0.kind.rawValue, $0.id) < ($1.kind.rawValue, $1.id) }; if !q.isEmpty { let c = q[n % q.count]; portrait(SIMD3(c.at.x, c.at.y, c.z), atan2(c.ahead.y, c.ahead.x) + (n % 2 == 0 ? 0.6 : 2.5), 6.4, 1.5, 0.7); print(\"  \", c.kind) }",
   "let q = roam.traffic.autos.filter { o[\"make\"] == nil || $0.kind.rawValue == o[\"make\"] }.sorted { ($0.kind.rawValue, $0.id) < ($1.kind.rawValue, $1.id) }; func v(_ k: String, _ d: Float) -> Float { o[k].flatMap { Float($0) } ?? d }; if !q.isEmpty { let c = q[(o[\"follow\"].flatMap { Int($0) } ?? n) % q.count]; portrait(SIMD3(c.at.x + c.ahead.x * v(\"along\", 0), c.at.y + c.ahead.y * v(\"along\", 0), c.z), atan2(c.ahead.y, c.ahead.x) + (o[\"round\"] != nil ? v(\"round\", 0) * .pi / 180 : n % 2 == 0 ? 0.6 : 2.5), v(\"near\", 6.4), v(\"high\", 1.5), v(\"aim\", 0.7)); shot.fov = v(\"wide\", 45); print(\"  \", c.kind, c.id, c.speed) }"))
# jam=N: N cars with people in them, two abreast, coming toward whoever stands there (stand=x,y turn=degrees); ride=N: draws the same picture N times each with and without the people in the cars
ed("Engine/City.swift", ("old = false, crowd = 0", "old = false, crowd = 0, jam = 0, brake: Float = 0, began: Float = -1, first = float4x4(), bare = false"))
ed("Harness/drive.swift", ("City.crowd = Int(o[\"crowd\"] ?? \"0\")!", "City.crowd = Int(o[\"crowd\"] ?? \"0\")!; City.jam = Int(o[\"jam\"] ?? \"0\")!; City.brake = Float(o[\"brake\"] ?? \"0\")!; City.bare = o[\"bare\"] != nil"))
ed("City/Roam.swift", ("        for b in plan.beacons ?? [] {\n            let to = eye - b.at", """        if City.began < 0 { City.began = clock }
        for i in 0..<City.jam {
            // brake=s: they come at 8 m/s round a bend and are stopped dead at that second
            let n = ["sedan", "taxi", "hatch", "van", "coupe", "estate", "pickup", "police", "sedan", "bus"][i % 10], t = City.brake > 0 ? min(clock - City.began, City.brake) - City.brake : 0, away = City.brake > 0 ? 3.2 - 8 * t : 0, a = City.brake > 0 ? 0.35 * sin(t * 0.9) : 0
            var m = float4x4(simd_quatf(angle: a - lens.yaw, axis: V3(0, 0, 1))); let f = V3(sin(lens.yaw), cos(lens.yaw), 0), s = V3(f.y, -f.x, 0); let g = P2(eye.x, eye.y) + P2(f.x, f.y) * ((City.brake > 0 ? 0 : 3.4) + Float(i / 2) * 5.6 + away) + P2(s.x, s.y) * (City.brake > 0 ? 6 : i % 2 == 0 ? 1.3 : -1.3)
            m.columns.3 = V4(g.x, g.y, ground.height(g), 1); var pose: [String: float4x4] = [:]
            if city.jules?.seat(100000 + i, in: n, at: m, clock: clock) == true { pose["driver"] = float4x4() }
            if i == 0 { City.first = m }
            if !City.bare { bodies.append(Body(thing: n, m: m, pose: pose, paint: V3(0.2 + 0.1 * Float(i % 4), 0.25, 0.3), lamps: 0, inner: n == "bus" ? 0.09 : 0.002, rain: 1)) }
        }
        for b in plan.beacons ?? [] {\n            let to = eye - b.at"""))
ed("Harness/drive.swift", ("                if o[\"tally\"] != nil {", """                if let m = o["ride"].flatMap({ Int($0) }), t >= next, let j = city.jules {
                    var ms: [[Double]] = [[], []], tr = [0, 0]
                    for i in 0..<m * 2 { Jules.empty = i % 2 == 0; renderer.slots.wait(); let c = renderer.queue.makeCommandBuffer()!; renderer.draw(shot, effort: Effort(), to: target, commands: c); c.commit(); c.waitUntilCompleted(); if i > 9 { ms[i % 2].append((c.gpuEndTime - c.gpuStartTime) * 1000) }; tr[i % 2] = j.drawn }
                    let s = ms.map { $0.sorted() }; Jules.empty = false; print("    empty cars, then with people, ms, fastest / tenth / middle: " + s.map { String(format: "%.2f / %.2f / %.2f", $0[0], $0[$0.count / 10], $0[$0.count / 2]) }.joined(separator: ", "), "| triangles of people", tr)
                }
                if o["tally"] != nil {"""))
# bare=1: those people without their cars
# with jam= and lookin=1 the picture is taken beside the first of those cars and goes along with it: round=, near=, high=, aim=, along=, wide= as for cars=1
ed("Harness/drive.swift", ("                if o[\"folk\"] != nil {", "                if o[\"lookin\"] != nil { func v(_ k: String, _ d: Float) -> Float { o[k].flatMap { Float($0) } ?? d }; let m = City.first, f = -m.columns.1, q = m.columns.3; portrait(SIMD3(q.x + f.x * v(\"along\", 0), q.y + f.y * v(\"along\", 0), q.z), atan2(f.y, f.x) + v(\"round\", 0) * .pi / 180, v(\"near\", 4), v(\"high\", 1.3), v(\"aim\", 1.05)); shot.fov = v(\"wide\", 40); roam.city.inCar = false; roam.city.blind = true; front?.blind = true; roam.city.look(shot.eye, shot.eye) }\n                if o[\"folk\"] != nil {"))
# who=NAME also takes the wheel of every car, with somebody beside them
ed("Engine/Jules.swift", ("let first = me ? 0 : Int(Self.chance(id * 13 + 1) * Float(riders.count))", "let first = me ? 0 : riders.firstIndex { $0.one.file.name == Self.only } ?? Int(Self.chance(id * 13 + 1) * Float(riders.count))"), ("c.beside && Self.chance(id * 7 + 3) < 0.38", "c.beside && (Self.only != nil || Self.chance(id * 7 + 3) < 0.38)"))
# "-pretend 3000" after the options: as on a phone that gives the game so many MB (Means.swift). report=1: what is read, when, and how large it is
ed("Harness/drive.swift", ("map(String.init); o[k[0]] = k[1] }", "map(String.init); if k.count > 1 { o[k[0]] = k[1] } }; Jules.tells = o[\"report\"] != nil; print(\"this phone:\", Means.words)"))
ed("Engine/Jules.swift", ("    static var many: Float = 0.5", "    static var tells = false\n    static var many: Float = 0.5"),
   ("        store.line.async { autoreleasepool {\n", "        store.line.async { autoreleasepool {\n            let t0 = CACurrentMediaTime(), m0 = store.device.currentAllocatedSize; defer { if Self.tells { print(\"  near\", name, seated ? \"in a car\" : \"on foot\", String(format: \"%.0f ms, %.1f MB\", (CACurrentMediaTime() - t0) * 1000, Double(store.device.currentAllocatedSize - m0) / 1e6)) } }\n"))
