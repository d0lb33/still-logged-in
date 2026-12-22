// Drives CarVoice and PassingCars through the game's own SoundStage, with no sound card, and writes what would have been heard.
//   test.sh OUT_FOLDER
import AVFoundation
import simd

let out = URL(fileURLWithPath: CommandLine.arguments[1]), assets = out.appendingPathComponent("assets")
let block: AVAudioFrameCount = 735, dt = Float(735) / 44100
let format = AVAudioFormat(standardFormatWithSampleRate: 44100, channels: 2)!

/// A fresh stage and car, a script run before each sixtieth of a second, a WAV, and a table of what the script asked for.
func record(_ name: String, _ seconds: Float, _ script: (SoundStage, CarVoice, PassingCars, Float) -> [Float]) throws {
    let stage = SoundStage(folder: assets, offline: true)
    stage.building = false
    let car = CarVoice(stage: stage, folder: assets), others = PassingCars(stage: stage, folder: assets)
    while !car.ready { usleep(2000) }
    usleep(60_000)
    let file = try AVAudioFile(forWriting: out.appendingPathComponent(name + ".wav"), settings: [AVFormatIDKey: kAudioFormatLinearPCM, AVSampleRateKey: 44100, AVNumberOfChannelsKey: 2, AVLinearPCMBitDepthKey: 32, AVLinearPCMIsFloatKey: true])
    let b = AVAudioPCMBuffer(pcmFormat: format, frameCapacity: 4096)!
    var t: Float = 0, table = "", spent = 0.0
    while t < seconds {
        let row = script(stage, car, others, t)
        let from = CACurrentMediaTime()
        try stage.render(into: b, frames: block)
        spent += CACurrentMediaTime() - from
        try file.write(from: b)
        table += ([t] + row).map { String($0) }.joined(separator: " ") + "\n"
        t += dt
    }
    try table.write(to: out.appendingPathComponent(name + ".txt"), atomically: true, encoding: .utf8)
    print(name, String(format: "%.2f%% of one core", spent / Double(seconds) * 100))
}
var done = Set<String>()
func once(_ key: String, _ body: () -> Void) { if done.insert(key).inserted { body() } }

/// Enough of a car to drive the voice: three gears, a clutch that takes a moment, weight.
struct Toy {
    var rpm: Float = 820, v: Float = 0, gear = 0, clutch: Float = 0, load: Float = 0, shifted = false
    let ratio: [Float] = [0, 178, 102, 68, 50]        // rpm for each m/s
    mutating func step(_ gas: Float, _ brake: Float, _ shiftAt: Float) {
        shifted = false
        if gear == 0, gas > 0 { gear = 1; clutch = 0 }
        clutch = min(1, clutch + dt / (gear == 1 ? 0.9 : 0.28))
        let wheel = max(820, v * ratio[gear])
        rpm += ((gear == 0 ? 820 : wheel + (1 - clutch) * (gas > 0 ? 900 : 0)) - rpm) * (1 - exp(-dt / 0.07))
        load += ((clutch > 0.4 || gear == 1 ? gas : 0) - load) * min(1, dt * 14)
        let pull = load * [0, 6.0, 4.2, 2.9, 1.9][gear], drag = 0.012 * v * v * 0.06 + (gas < 0.05 && v > 0.3 ? 0.55 : 0.05)
        v = max(0, v + dt * (pull - drag - brake * 7))
        if gear > 0, gear < 4, rpm > shiftAt, clutch == 1, gas > 0.2 { gear += 1; clutch = 0; shifted = true }
        if gear > 1, rpm < 1150 { gear -= 1; clutch = 0.3 }
        if v < 0.4, gas == 0 { gear = 0 }
    }
}

/// The run: start, idle, away, change at 4500, cruise, lift off, brake, slide, stop. Then the same from the pavement.
func run(_ name: String, inside: Bool, bed: Bool) throws {
    var toy = Toy()
    done = []
    try record(name, 46) { stage, car, _, t in
        once("bed") { if bed { stage.enter(zone: "oldtown", fade: 0.1); if inside { stage.muffle(id: "bed", amount: 0.55) } } }
        once("key") { car.start() }
        var gas: Float = 0, brake: Float = 0, slip: Float = 0.2
        switch t {
        case ..<6: break
        case ..<19: gas = min(1, (t - 6) / 0.4)
        case ..<27: gas = 0.32
        case ..<33: gas = 0
        case ..<36: gas = 0; brake = 0.35
        case ..<38.2: gas = 0; brake = 1; slip = 2.8
        default: brake = 0.3
        }
        toy.step(gas, brake, t < 19 ? 4500 : 2600)
        if toy.shifted { car.hit("car_gear") }
        if toy.v < 0.2 { slip = 0 }
        car.brake = brake
        if t > 43 { once("off") { car.stop() } }
        if inside {
            let k = Int(t / 0.8)
            if k % 2 == 0 { once("w\(k)") { car.hit(k % 4 == 0 ? "car_wiper_out" : "car_wiper_back") } }
        }
        car.update(dt: dt, rpm: toy.rpm, throttle: gas, load: toy.load, speed: toy.v, slip: slip, surface: .tar, inside: inside, wet: 1)
        return [toy.rpm, toy.load, toy.v, Float(toy.gear), slip]
    }
}
try run("run_inside", inside: true, bed: true)
try run("run_outside", inside: false, bed: true)
try run("run_alone", inside: true, bed: false)

// The engine by itself, slowly up and down, foot down and foot off: nothing but crossfades to hear.
for (name, on, inside) in [("sweep_on", Float(1), false), ("sweep_off", Float(0), false), ("sweep_cabin", Float(1), true)] {
    try record(name, 44) { _, car, _, t in
        car.running = true; car.rain = 0
        let rpm = 820 * pow(5600 / 820, t < 22 ? t / 22 : 2 - t / 22)
        car.update(dt: dt, rpm: rpm, throttle: on, load: on, speed: 0, slip: 0, surface: .tar, inside: inside, wet: 1)
        return [rpm]
    }
}
// Foot on and off, over and over, at one speed.
try record("pedal", 24) { _, car, _, t in
    car.running = true
    let on: Float = Int(t / 2) % 2 == 0 ? 0 : 1, rpm: Float = t < 12 ? 2000 : 3000
    car.update(dt: dt, rpm: rpm, throttle: on, load: on, speed: 0, slip: 0, surface: .tar, inside: false, wet: 1)
    return [rpm, on]
}
// A minute at one speed: every loop goes round many times.
try record("steady", 40) { _, car, _, t in
    car.running = true
    let rpm: Float = [820, 1500, 2500, 3500, 4800][min(4, Int(t / 8))]
    car.update(dt: dt, rpm: rpm, throttle: 1, load: 1, speed: 0, slip: 0, surface: .tar, inside: false, wet: 1)
    return [rpm]
}
// Roads, one after another, engine off.
try record("roads", 48) { _, car, _, t in
    let kinds: [(Surface, Float, Float)] = [(.tar, 5, 0.2), (.tar, 20, 0.2), (.setts, 9, 0.2), (.boards, 7, 0.2), (.grass, 5, 0.2), (.tar, 14, 3.5), (.slab, 12, 0.2), (.water, 8, 0.2)]
    let k = kinds[min(7, Int(t / 6))]
    car.rain = 0
    car.update(dt: dt, rpm: 820, throttle: 0, load: 0, speed: k.1, slip: k.2, surface: k.0, inside: false, wet: 1)
    return [Float(min(7, Int(t / 6)))]
}
// Everything there is to hit, one each second and a half, from the seat.
let hits = ["car_kerb", "car_thump", "car_splash", "car_crash_light", "car_crash_heavy", "car_glass", "car_horn", "car_door_open", "car_door_close", "car_handbrake", "car_indicator_tick", "car_indicator_tock", "car_gear"]
done = []
try record("hits", Float(hits.count) * 2.5) { _, car, _, t in
    let k = Int(t / 2.5)
    if k < hits.count { once("h\(k)") { car.hit(hits[k]) } }
    car.rain = 0
    car.update(dt: dt, rpm: 820, throttle: 0, load: 0, speed: 0, slip: 0, surface: .tar, inside: true, wet: 1)
    return []
}
// The worst moment: flat out, sliding along a wall, and everything breaks at once.
done = []
try record("worst", 8) { stage, car, others, t in
    once("in") { car.running = true; stage.enter(zone: "market", fade: 0.05) }
    car.scrape = 12; car.horn = t > 2; car.radio = 1; car.heater = 1
    if t > 3 { once("bang") { for n in ["car_crash_heavy", "car_crash_light", "car_glass", "car_kerb", "car_thump", "car_splash"] { car.hit(n) } } }
    car.update(dt: dt, rpm: 5800, throttle: 1, load: 1, speed: 25, slip: 4, surface: .setts, inside: true, wet: 1)
    others.update(dt: dt, ear: [0, 0, 1.6], yaw: 0, cars: (0..<4).map { .init(id: $0, position: [3, Float($0), 0], speed: 15) }, inside: true)
    return []
}
// Two go past the pavement, left to right and then right to left; a bus stands behind; then six cars for four places.
try record("passing", 30) { stage, _, others, t in
    var cars: [PassingCars.Car] = []
    if t < 9 { cars.append(.init(id: 7, position: [-60 + 14 * t, 4, 0.6], speed: 14)) }
    if t > 9, t < 18 { cars.append(.init(id: 8, position: [60 - 14 * (t - 9), 6, 0.6], speed: 14)) }
    if t > 18, t < 23 { cars.append(.init(id: 9, position: [0, -7, 1], speed: 0, kind: .bus)) }
    if t > 23 { for i in 0..<6 { cars.append(.init(id: 20 + i, position: [Float(i * 11) - 70 + 13 * (t - 23), i % 2 == 0 ? 3 : -5, 0.6], speed: 13)) } }
    others.update(dt: dt, ear: [0, 0, 1.6], yaw: 0, cars: cars)
    return [Float(cars.count)]
}
// Losing the engine in the middle, as a call or a headset does, and in and out of the car.
done = []
try record("broken", 14) { stage, car, _, t in
    car.running = true
    car.radio = 0.0
    if t > 4 { once("b") { stage.breakAndMend() } }
    if t > 6 { once("o") { stage.on = false } }
    if t > 8 { once("p") { stage.on = true } }
    car.update(dt: dt, rpm: 2200, throttle: 0.5, load: 0.5, speed: 12, slip: 0.2, surface: .tar, inside: t < 11, wet: 1)
    return []
}
// The six districts and everything with a place, through the stage's own players.
let zones = ["harbour_front", "oldtown", "market", "industrial", "gardens", "hill"]
done = []
try record("districts", 48) { stage, _, _, t in
    let k = min(5, Int(t / 8))
    once("z\(k)") { stage.enter(zone: zones[k], fade: 0.6) }
    return [Float(k)]
}
let loops = ["loop_downpipe", "loop_gutter", "loop_generator", "loop_transmitter", "loop_lighthouse", "loop_diner", "loop_bar_door", "loop_ferry", "siren_far"]
done = []
try record("things", Float(loops.count) * 4) { stage, _, _, t in
    let k = min(loops.count - 1, Int(t / 4))
    once("l\(k)") { if k > 0 { stage.stop(id: "l\(k - 1)", fade: 0.1) }; stage.emit(id: "l\(k)", sound: loops[k], at: [0, 3, 0]) }
    return []
}
let knocks = ["knock_cone", "knock_bin", "knock_crate", "knock_sign", "knock_bag", "horn_small", "horn_truck", "car_horn", "car_crash_heavy"]
done = []
try record("knocks", Float(knocks.count) * 2.5) { stage, _, _, t in
    once("k\(Int(t / 2.5))") { stage.play(knocks[min(knocks.count - 1, Int(t / 2.5))], at: [0, 3, 0]) }
    return []
}
