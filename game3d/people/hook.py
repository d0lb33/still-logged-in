"""The lines that put Jules into the city, applied to a COPY of the engine: people/hook.py FOLDER. The same lines go to whoever owns City.swift and Roam.swift."""
import sys
from pathlib import Path
D = Path(sys.argv[1])
def ed(f, *rs):
    p = D / f; s = p.read_text()
    for a, b in rs:
        assert s.count(a) == 1, (f, s.count(a), a[:90]); s = s.replace(a, b)
    p.write_text(s)
if "Jules.figure" not in (D / "Engine/City.swift").read_text():                 # already there since the lines went in
    ed("Engine/City.swift",
       ("    private(set) var cabin: Cabin?  ", "    private(set) var jules: Jules?           // drawn in full: Jules.swift. Nil keeps the old figure\n    private(set) var cabin: Cabin?  "),
       ("        cabin = Cabin(device, shelf.queue, library,", "        jules = Jules(device: device, library: library, folder: folder.deletingLastPathComponent().appendingPathComponent(\"people/walkers\"), queue: shelf.queue, hdr: hdr, samples: samples)\n        cabin = Cabin(device, shelf.queue, library,"),
       ("folk.filter { $0.figure % people.count == k &&", "folk.filter { $0.figure != Jules.figure && $0.figure % people.count == k &&"),
       ("        // lamps\n        var shown = flares\n", "        jules?.prepare(c, folk, lamps: posts, eye: eye, time: shot.time, rain: shot.rain, scale: Renderer.lens(shot, aspect: Float(r.color.width) / Float(r.color.height)).scale.y, tall: Float(r.color.height), spots: spots)\n        jules?.head(c, view: FaceView(viewProj: f.viewProj, eye: eye, pixel: 2 / (Renderer.lens(shot, aspect: Float(r.color.width) / Float(r.color.height)).scale.y * Float(r.color.height))), time: shot.time, rain: shot.rain, posts: posts, air: (air, u.air), ground: ground)\n\n        // lamps\n        var shown = flares\n"),
       ("        e.setRenderPipelineState(states[\"folk-shadow\"]!)\n        walkers(r, e, less: 1)\n", "        e.setRenderPipelineState(states[\"folk-shadow\"]!)\n        walkers(r, e, less: 1)\n        jules?.shadows(e, f.torchProj)\n"),
       ("        for t in near {\n            r.bind(t, e)\n            for (look, name) in", "        jules?.draw(e, mirrored: mirrored)\n        if !mirrored, jules?.solids(e) == true { common(e); e.setDepthStencilState(r.depthWrite) }\n        for t in near {\n            r.bind(t, e)\n            for (look, name) in"))
    ed("Engine/City.swift", ("        let shade = marks.filter { $0.color.w < 0.5 },", "        jules?.drips(e)\n        if jules?.clear(e) == true { common(e) }\n        let marks = marks + (jules?.marks ?? []), shade = marks.filter { $0.color.w < 0.5 },"))
    ed("City/Roam.swift", ("return seen ? Folk(figure: Self.me2,", "return seen ? Folk(figure: city.jules == nil ? Self.me2 : Jules.figure,"))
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
# sam=1: Sam in the seat beside the driver; nobody=1: no passers-by; old=1: as it was before the "mirror" slot was put back after a face
ed("Engine/City.swift", ("$0.figure != Jules.figure && $0.figure % people.count == k &&", "!City.nobody && $0.figure != Jules.figure && $0.figure % people.count == k &&"), ("    var inCar = false\n", "    var inCar = false\n    static var nobody = false, old = false\n"))
p = D / "Engine/City.swift"; t = p.read_text(); assert t.count("var no: UInt32 = 0; e.setV") == 2; p.write_text(t.replace("var no: UInt32 = 0; e.setV", "var no: UInt32 = 0; if !City.old { e.setV").replace("length: 4, index: 2) }         // the face", "length: 4, index: 2) } }         // the face"))
ed("Harness/drive.swift", ("        roam.black = 0\n", """        roam.black = 0; City.nobody = o["nobody"] != nil; City.old = o["old"] != nil
        if o["sam"] != nil { roam.passenger = Roam.Cast(thing: Roam.seat); city.beside = try FaceModel(folder: folder.deletingLastPathComponent().appendingPathComponent("people/sam"), device: device, queue: renderer.queue, library: renderer.library); city.beside?.shirt = false }
"""))
ed("Engine/Jules.swift", ("    var off = false\n", "    var off = false, bald = false, plain = false\n"), ("    private func hair(_ e: MTLRenderCommandEncoder, _ tag: String, share: Float, mirror: Bool) {\n", "    private func hair(_ e: MTLRenderCommandEncoder, _ tag: String, share: Float, mirror: Bool) {\n        if bald { return }\n"),
   ("let first = now.isEmpty, lit = first &&", "let first = now.isEmpty, lit = first && !plain &&"))
