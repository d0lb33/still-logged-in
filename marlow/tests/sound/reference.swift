// The native engine's side of the comparison in tools/test_sound.sh: the scenes of tests/sound_test.cpp,
// through the real SoundStage, CarVoice, PassingCars, Radio and Stems, with no sound card.
//   reference OUT_FOLDER      OUT_FOLDER/assets holds the game's audio and sounds.json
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
let hits = ["car_kerb", "car_thump", "car_splash", "car_crash_light", "car_crash_heavy", "car_glass", "car_horn", "car_door_open", "car_door_close", "car_handbrake", "car_indicator_tick", "car_indicator_tock", "car_gear"]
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
var from = CACurrentMediaTime()
try record("radio", 12) { k, t in
    if t == 0 { from = CACurrentMediaTime(); k.radio.begin(at: 0); k.radio.on = true }
    if t > 6 { once("n") { k.radio.next() } }
    while CACurrentMediaTime() - from < Double(t) { usleep(500) }       // the programme goes by the clock
    k.radio.update(dt: dt, near: 1, at: [-40, -20], covered: false)
}
