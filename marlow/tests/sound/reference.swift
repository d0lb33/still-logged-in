// The native engine's side of the comparison in tools/test_sound.sh: the scenes of tests/sound_test.cpp,
// through the real SoundStage, CarVoice, PassingCars, Radio and Stems, with no sound card.
//   reference OUT_FOLDER FRAMES_JSON      OUT_FOLDER/assets holds the game's audio and sounds.json
import AVFoundation
import simd

let out = URL(fileURLWithPath: CommandLine.arguments[1]), assets = out.appendingPathComponent("assets")
let block: AVAudioFrameCount = 735, dt = Float(735) / 44100
let format = AVAudioFormat(standardFormatWithSampleRate: 44100, channels: 2)!
struct Kit { let stage: SoundStage, car: CarVoice, others: PassingCars, radio: Radio, stems: Stems }
var done = Set<String>()
func once(_ key: String, _ body: () -> Void) { if done.insert(key).inserted { body() } }

func record(_ name: String, _ seconds: Float, _ script: (Kit, Float) -> Void) throws {
    let stage = SoundStage(folder: assets, offline: true)
    stage.building = false
    let k = Kit(stage: stage, car: CarVoice(stage: stage, folder: assets), others: PassingCars(stage: stage, folder: assets), radio: Radio(stage: stage, folder: assets), stems: Stems(stage: stage, folder: assets))
    while !k.car.ready { usleep(2000) }
    usleep(60_000)
    done = []
    let file = try AVAudioFile(forWriting: out.appendingPathComponent(name + ".wav"), settings: [AVFormatIDKey: kAudioFormatLinearPCM, AVSampleRateKey: 44100, AVNumberOfChannelsKey: 2, AVLinearPCMBitDepthKey: 32, AVLinearPCMIsFloatKey: true])
    let b = AVAudioPCMBuffer(pcmFormat: format, frameCapacity: 4096)!
    var t: Float = 0
    while t < seconds {
        script(k, t)
        try stage.render(into: b, frames: block)
        try file.write(from: b)
        t += dt
        if name == "radio" || name == "score" { usleep(8000) }      // the strips are read by a queue of their own
    }
    print("native", name)
}
struct Toy {
    var rpm: Float = 820, v: Float = 0, gear = 0, clutch: Float = 0, load: Float = 0, shifted = false
    let ratio: [Float] = [0, 178, 102, 68, 50], force: [Float] = [0, 6.0, 4.2, 2.9, 1.9]
    mutating func step(_ gas: Float, _ brake: Float, _ shiftAt: Float) {
        shifted = false
        if gear == 0, gas > 0 { gear = 1; clutch = 0 }
        clutch = min(1, clutch + dt / (gear == 1 ? 0.9 : 0.28))
        let wheel = max(820, v * ratio[gear])
        rpm += ((gear == 0 ? 820 : wheel + (1 - clutch) * (gas > 0 ? 900 : 0)) - rpm) * (1 - exp(-dt / 0.07))
        load += ((clutch > 0.4 || gear == 1 ? gas : 0) - load) * min(1, dt * 14)
        let drag = 0.012 * v * v * 0.06 + (gas < 0.05 && v > 0.3 ? 0.55 : 0.05)
        v = max(0, v + dt * (load * force[gear] - drag - brake * 7))
        if gear > 0, gear < 4, rpm > shiftAt, clutch == 1, gas > 0.2 { gear += 1; clutch = 0; shifted = true }
        if gear > 1, rpm < 1150 { gear -= 1; clutch = 0.3 }
        if v < 0.4, gas == 0 { gear = 0 }
    }
}
for (name, inside) in [("run_inside", true), ("run_outside", false)] {
    var toy = Toy()
    try record(name, 46) { k, t in
        once("bed") { k.stage.enter(zone: "oldtown", fade: 0.1); if inside { k.stage.muffle(id: "bed", amount: 0.55) } }
        once("key") { k.car.start() }
        var gas: Float = 0, brake: Float = 0, slip: Float = 0.2
        switch t {
        case ..<6: break
        case ..<19: gas = min(1, (t - 6) / 0.4)
        case ..<27: gas = 0.32
        case ..<33: gas = 0
        case ..<36: brake = 0.35
        case ..<38.2: brake = 1; slip = 2.8
        default: brake = 0.3
        }
        toy.step(gas, brake, t < 19 ? 4500 : 2600)
        if toy.shifted { k.car.hit("car_gear") }
        if toy.v < 0.2 { slip = 0 }
        k.car.brake = brake
        if t > 43 { once("off") { k.car.stop() } }
        k.car.update(dt: dt, rpm: toy.rpm, throttle: gas, load: toy.load, speed: toy.v, slip: slip, surface: .tar, inside: inside, wet: 1)
    }
}
for (name, on, inside) in [("sweep_on", Float(1), false), ("sweep_off", Float(0), false), ("sweep_cabin", Float(1), true)] {
    try record(name, 44) { k, t in
        k.car.running = true; k.car.rain = 0
        k.car.update(dt: dt, rpm: 820 * pow(5600 / 820, t < 22 ? t / 22 : 2 - t / 22), throttle: on, load: on, speed: 0, slip: 0, surface: .tar, inside: inside, wet: 1)
    }
}
try record("roads", 48) { k, t in
    let kinds: [(Surface, Float, Float)] = [(.tar, 5, 0.2), (.tar, 20, 0.2), (.setts, 9, 0.2), (.boards, 7, 0.2), (.grass, 5, 0.2), (.tar, 14, 3.5), (.slab, 12, 0.2), (.water, 8, 0.2)]
    let r = kinds[min(7, Int(t / 6))]
    k.car.rain = 0
    k.car.update(dt: dt, rpm: 820, throttle: 0, load: 0, speed: r.1, slip: r.2, surface: r.0, inside: false, wet: 1)
}
let hits = ["car_kerb", "car_thump", "car_splash", "car_crash_light", "car_crash_heavy", "car_glass", "car_horn", "car_door_open", "car_door_close", "car_handbrake", "car_indicator_tick", "car_indicator_tock", "car_gear", "car_crunch", "car_buckle", "car_tear", "car_lamp", "car_screen", "car_debris", "car_settle"]
try record("hits", Float(hits.count) * 2.5) { k, t in
    let n = Int(t / 2.5)
    if n < hits.count { once("h\(n)") { k.car.hit(hits[n]) } }
    k.car.rain = 0
    k.car.update(dt: dt, rpm: 820, throttle: 0, load: 0, speed: 0, slip: 0, surface: .tar, inside: true, wet: 1)
}
try record("passing", 30) { k, t in
    var cars: [PassingCars.Car] = []
    if t < 9 { cars.append(.init(id: 7, position: [-60 + 14 * t, 4, 0.6], speed: 14)) }
    if t > 9, t < 18 { cars.append(.init(id: 8, position: [60 - 14 * (t - 9), 6, 0.6], speed: 14)) }
    if t > 18, t < 23 { cars.append(.init(id: 9, position: [0, -7, 1], speed: 0, kind: .bus)) }
    if t > 23 { for i in 0..<6 { cars.append(.init(id: 20 + i, position: [Float(i * 11) - 70 + 13 * (t - 23), i % 2 == 0 ? 3 : -5, 0.6], speed: 13)) } }
    k.others.update(dt: dt, ear: [0, 0, 1.6], yaw: 0, cars: cars)
}
let zones = ["night_quay", "oldtown", "night_market", "industrial", "gardens", "night_hill", "lobby", "stairs"]
try record("districts", 64) { k, t in
    let n = min(7, Int(t / 8))
    once("z\(n)") { k.stage.enter(zone: zones[n], fade: 0.6) }
}
let loops = ["loop_downpipe", "loop_gutter", "loop_generator", "loop_lighthouse", "loop_diner", "loop_bar_door", "loop_neon", "loop_projector", "loop_rain_door"]
try record("things", 36) { k, t in
    let n = min(8, Int(t / 4))
    once("l\(n)") { if n > 0 { k.stage.stop(id: "l\(n - 1)", fade: 0.1) }; k.stage.emit(id: "l\(n)", sound: loops[n], at: [0, 3, 0]) }
}
let rooms = ["lobby", "stairs", "night_station", "industrial", "oldtown"]
try record("tails", 40) { k, t in
    let n = min(4, Int(t / 8)), j = Int(fmod(t, 8) / 2)
    once("z\(n)") { k.stage.enter(zone: rooms[n], fade: 0.1); k.stage.muffle(id: "bed", amount: 1) }
    if j > 0 { once("k\(n * 8 + j)") { k.stage.play("knock_bin", at: [0, Float(j) * 4, 0]) } }
}
try record("score", 40) { k, t in
    once("a") { k.stems.play(["score_drive_floor", "score_drive_calm", "score_drive_pressed", "score_drive_broken"]); k.stems.mix(["score_drive_floor": 1], over: 1) }
    if t > 10 { once("b") { k.stems.mix(["score_drive_floor": 1, "score_drive_calm": 1], over: 2) } }
    if t > 20 { once("c") { k.stems.mix(["score_drive_floor": 1, "score_drive_pressed": 1], over: 2) } }
    if t > 30 { once("d") { k.stems.mix(["score_drive_floor": 0.7, "score_drive_broken": 1], over: 2) } }
}
// What a crash brings: each by itself, in the street in front of us.
let strikes = ["post_hit", "post_fall", "post_iron", "car_crash_heavy", "car_crunch", "car_buckle", "car_tear", "car_lamp", "car_screen", "car_debris", "car_settle"]
try record("strikes", 35.5) { k, t in
    let n = Int(t / 2.5)
    if n < strikes.count { once("s\(n)") { k.stage.play(strikes[n], at: [0, 6, 0]) } }
    if t > 27.5 { once("jet") { k.stage.emit(id: "jet", sound: "loop_jet", at: [0, 6, 0]) } }
    if t > 31.5 { once("hiss") { k.stage.stop(id: "jet", fade: 0.1); k.stage.emit(id: "hiss", sound: "car_hiss", at: [0, 6, 0]) } }
}

// A real crash, folded by the game's own metal: our car into the side of a parked one, heard through Din. What Din was
// given goes into a list, so that the other engine can be given the very same.
final class Yard: Ground {
    var reach: Float { 6 }
    func height(_ p: SIMD2<Float>) -> Float { 0 }
    func normal(_ p: SIMD2<Float>) -> V3 { [0, 0, 1] }
    func surface(_ p: SIMD2<Float>) -> Surface { .tar }
    func clear(_ p: SIMD2<Float>) -> (distance: Float, away: SIMD2<Float>) { (6, .zero) }
}
typealias V3 = SIMD3<Float>
final class Posts { enum Kind { case tall } }
struct Harm { var version = 0, joints: [SIMD4<Float>] = [], rub: [Float] = [], lamps = [Float](repeating: 1, count: 10), cracks = [SIMD4<Float>](repeating: .zero, count: 4), leaks = false }
let shapes = Bones.Shape.traffic(try Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[2])))
let lamps = [V3(0.505, -2.11, 0.605), V3(0.686, -2.08, 0.605), V3(0.655, 2.12, 0.705), V3(0.426, 2.15, 0.705), V3(0.531, 2.14, 0.747)]
for (name, speed, eye, inside, spoken) in [("crash_seat", Float(17), V3(0, 0, 1.2), true, false), ("crash_street", 17, V3(7, 0, 1.6), false, false), ("crash_spoken", 22, V3(0, 0, 1.2), true, true)] {
    let us = Crush(.halden), them = Crush(Bones(shapes["sedan"]!, rate: Bones.rate)), smash = Smash(), yard = Yard()
    let own = Wreck(us, lamps: lamps), other = Wreck(them, lamps: lamps, own: false)
    smash.cars = [us, them]
    // They stand across our way, 0.6 s off. Up is up and we drive toward -Y in the car's own space.
    them.stand(at: V3(0, -speed * 0.6 - 3.4, 0) + them.bones.shape.middle * V3(0, 0, 1), simd_quatf(angle: .pi / 2, axis: [0, 0, 1]), velocity: .zero, turning: .zero)
    us.stand(at: us.bones.shape.middle * V3(0, 0, 1), simd_quatf(angle: 0, axis: [0, 0, 1]), velocity: [0, -speed, 0], turning: .zero)
    var din: Din?, list = "", now = ""
    for (i, c) in [us, them].enumerated() { let s = c.bones.shape; list += "B \(i) \(c.bones.total) \(c.bones.long) \(s.rows.last! - s.rows[0]) \(s.half.max()!)\n" }
    func one(_ w: Wreck, _ i: Int) -> Din.One { let c = w.metal; return .init(id: i == 0 ? -1 : i, metal: c, wreck: w, at: c.place, ahead: c.pose.act([0, -1, 0]), velocity: c.velocity, own: i == 0) }
    for (i, w) in [own, other].enumerated() { w.onEvent = { e in
        let kind: Int, side: Int, both: Bool
        switch e {
        case .hard: return
        case .headlight(let left, let b): (kind, side, both) = (0, left ? 0 : 1, b)
        case .lampOut: (kind, side, both) = (1, 0, false)
        case .glass(let g): (kind, side, both) = (g == 0 ? 2 : 3, 0, false)
        }
        now += "X \(i) \(kind) \(side) \(both ? 1 : 0)\n"
        din?.broke(e, one(w, i), nil)
    } }
    try record(name, 7) { k, t in
        once("din") { k.stage.enter(zone: "oldtown", fade: 0.1); din = Din(k.stage, k.car); k.car.running = true; k.car.rain = 0; k.stage.listener(position: eye, yaw: 0) }
        if spoken, t > 0.55 { once("speaks") { k.stage.hush(0.57) } }
        for _ in 0..<4 {
            smash.tick(dt / 4, on: yard)
            for c in [us, them] {
                if c.awake { let l = simd_length(c.velocity); if l > 1e-3 { c.push(-c.velocity / l * min(l, 5 * dt / 4), .zero) } }
                else { let l = simd_length(c.velocity); c.stand(at: c.place + c.velocity * dt / 4, c.pose, velocity: us.version == 0 ? c.velocity : l > 0 ? c.velocity / l * max(0, l - 5 * dt / 4) : .zero, turning: .zero) }
            }
        }
        now = ""; own.update(dt); other.update(dt)
        list += "F\n"
        for (i, w) in [own, other].enumerated() { let o = one(w, i), m = w.metal
            list += "C \(i) \(o.at.x) \(o.at.y) \(o.at.z) \(o.ahead.x) \(o.ahead.y) \(o.velocity.x) \(o.velocity.y) \(o.velocity.z) \(m.awake ? 1 : 0) \(m.folded) \(m.torn) \(m.struck) \(m.struckAt.x) \(m.struckAt.y) \(m.struckAt.z) \(m.scraped) \(w.steam) \(w.harm.leaks ? 1 : 0)\n" }
        list += now
        din!.update(dt, [one(own, 0), one(other, 1)], water: [], eye: eye, inside: inside, lid: inside ? 0.6 : 1)
        k.car.scrape = din!.rub(-1)
        k.car.away = (3, 0)
        k.car.update(dt: dt, rpm: 820, throttle: 0, load: 0, speed: 0, slip: 0, surface: .tar, inside: inside, wet: 1)
    }
    try list.write(to: out.appendingPathComponent(name + ".txt"), atomically: true, encoding: .utf8)
}
var from = CACurrentMediaTime()
try record("radio", 12) { k, t in
    if t == 0 { from = CACurrentMediaTime(); k.radio.begin(at: 0); k.radio.on = true }
    if t > 6 { once("n") { k.radio.next() } }
    while CACurrentMediaTime() - from < Double(t) { usleep(500) }       // the programme goes by the clock
    k.radio.update(dt: dt, near: 1, at: [-40, -20], covered: false)
}
