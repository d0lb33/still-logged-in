// Runs the game's own SoundStage without a sound card and writes what it would have played.
//   check.sh OUT_FOLDER
import AVFoundation
import simd

let out = URL(fileURLWithPath: CommandLine.arguments[1]), game = URL(fileURLWithPath: CommandLine.arguments[2])
let assets = out.appendingPathComponent("assets")
let format = AVAudioFormat(standardFormatWithSampleRate: 44100, channels: 2)!
let block: AVAudioFrameCount = 735   // one tick at 60 Hz

/// A test: a fresh stage, a script run at the start of each tick, and a WAV.
func record(_ name: String, _ seconds: Double, prepare: [String] = [], speaker: Bool = false, _ script: (SoundStage, Double) throws -> Void) throws {
    let stage = SoundStage(folder: assets, offline: true)
    stage.useSpeaker(speaker)
    stage.prepare(prepare)
    let file = try AVAudioFile(forWriting: out.appendingPathComponent(name + ".wav"), settings: [AVFormatIDKey: kAudioFormatLinearPCM, AVSampleRateKey: 44100, AVNumberOfChannelsKey: 2, AVLinearPCMBitDepthKey: 32, AVLinearPCMIsFloatKey: true])
    let b = AVAudioPCMBuffer(pcmFormat: format, frameCapacity: 4096)!
    var t = 0.0, most = 0
    stage.building = false
    while t < seconds {
        try script(stage, t)
        try stage.render(into: b, frames: block)
        try file.write(from: b)
        most = max(most, stage.busyVoices)
        t += Double(block) / 44100
    }
    print(name, "voices", most)
}
var done = Set<String>()
func once(_ key: String, _ body: () -> Void) { if done.insert(key).inserted { body() } }
func rose(_ t: Double, _ at: Double) -> Bool { abs(t - at) < 0.5 / 60 }

let zones = SoundStage(folder: assets, offline: true).zones.keys.sorted()
for z in zones { try record("zone_" + z, 9) { s, t in if t == 0 { s.enter(zone: z, fade: 0.5) } } }

for (label, speaker) in [("hrtf", false), ("speaker", true)] {
    // A projector to the east, west, north, south, first facing north, then facing east.
    try record("pan_" + label, 24, prepare: ["loop_projector"], speaker: speaker) { s, t in
        let spots: [SIMD3<Float>] = [[3, 0, 0], [-3, 0, 0], [0, 3, 0], [0, -3, 0]]
        let k = Int(t / 3)
        s.listener(position: [10, 20, 1.6], yaw: k < 4 ? 0 : .pi / 2)
        once("\(label)\(k)") { s.emit(id: "p", sound: "loop_projector", at: SIMD3(10, 20, 1.6) + spots[k % 4]) }
    }
}
// Near, further, far; then shut behind a door by degrees; then in the head; then the same thing slower.
try record("far", 24, prepare: ["loop_projector", "loop_tv"]) { s, t in
    let k = Int(t / 3)
    once("far\(k)") {
        switch k {
        case 0: s.emit(id: "p", sound: "loop_tv", at: [0, 2, 0])
        case 1: s.move(id: "p", to: [0, 4, 0])
        case 2: s.move(id: "p", to: [0, 16, 0])
        case 3: s.move(id: "p", to: [0, 2, 0]); s.muffle(id: "p", amount: 0.5)
        case 4: s.muffle(id: "p", amount: 1)
        case 5: s.stop(id: "p"); s.play("phone_buzz")
        case 6: s.play("phone_buzz", rate: 0.8)
        default: s.play("phone_buzz", at: [0, 1, 0])
        }
    }
}
// The seam: a whole theme and a bed, run past their ends.
try record("seam_music", 98) { s, t in if t == 0 { s.music("music_theme", fade: 0.05) } }
try record("seam_bed", 100) { s, t in if t == 0 { s.enter(zone: "house", fade: 0.05) } }
try record("seam_loop", 20, prepare: ["loop_projector", "loop_neon"]) { s, t in
    if t == 0 { s.emit(id: "n", sound: "loop_neon", at: [0, 1, 0], volume: 4) }
}
// Far more sounds than there are voices.
var flood = 0
try record("flood", 10, prepare: ["loop_neon", "dread_pipe", "seat_b14", "keys", "paper"]) { s, t in
    if t == 0 { s.emit(id: "n", sound: "loop_neon", at: [0, 1, 0], volume: 2) }
    if t > 1, t < 6 {
        let n = ["dread_pipe", "seat_creak", "dread_seat", "keys", "page_turn", "dread_door"][flood % 6]
        s.play(n, at: [.random(in: -9...9), .random(in: -9...9), 0], volume: 0.4)
        flood += 1
    }
}
// Smooth things only, so that any step in the wave is ours: rapid changes of place, a stop, the master switch.
try record("changes", 16) { s, t in
    if t == 0 { s.enter(zone: "passage", fade: 0.6) }
    if rose(t, 2) { s.enter(zone: "house", fade: 0.6) }
    if rose(t, 2.3) { s.enter(zone: "stairs", fade: 0.6) }
    if rose(t, 2.5) { s.enter(zone: "lobby", fade: 0.6) }
    if rose(t, 2.7) { s.enter(zone: "offices", fade: 0.6) }
    if rose(t, 5) { s.muffle(id: "bed", amount: 1) }
    if rose(t, 7) { s.muffle(id: "bed", amount: 0) }
    if rose(t, 9) { s.hush(1) }
    if rose(t, 10) { s.hush(0) }
    if rose(t, 11.5) { s.on = false }
    if rose(t, 12.5) { s.on = true }
    if rose(t, 14) { s.breakAndMend() }
}
try record("route", 6, prepare: ["loop_projector"]) { s, t in   // headphones out, then in again
    if t == 0 { s.emit(id: "p", sound: "loop_projector", at: [3, 0, 0]) }
    if rose(t, 2) { s.useSpeaker(true) }
    if rose(t, 4) { s.useSpeaker(false) }
}
try record("loud", 4, prepare: ["door_front_close", "lights_die", "horn_birthday", "door_fire_close"]) { s, t in
    if t == 0 { s.enter(zone: "street", fade: 0.1); s.music("music_ending", fade: 0.1) }
    if rose(t, 1) { for n in ["door_front_close", "lights_die", "horn_birthday", "door_fire_close"] { s.play(n); s.play(n, at: [0, 1, 0]) } }
}
try record("dread", 60) { s, t in
    if t == 0 { s.enter(zone: "house"); s.building = true }
    s.dread(Float(min(1, t / 30)))
}
try record("walk", 12, prepare: ["step_terrazzo", "step_carpet_wet"]) { s, t in
    if t == 0 { s.enter(zone: "lobby") }
    let n = Int(t / 0.6)
    s.listener(position: [0, Float(t), 1.62], yaw: 0)
    once("w\(n)") { s.step(surface: n < 10 ? "terrazzo" : "carpet", wet: n >= 10) }
}
// A loud sound, then a quiet one through the same voice. The quiet one must not begin loudly.
try record("attack", 6, prepare: ["phone_down", "torch_on", "door_fire_close"]) { s, t in
    if rose(t, 1) { for _ in 0..<24 { s.play("phone_down", at: [0, 1, 0]) } }
    if rose(t, 3) { s.play("phone_down", at: [0, 1, 0], volume: 0.1) }
    if rose(t, 5) { s.play("phone_down", at: [0, 1, 0], volume: 1) }
}
try record("single", 16) { s, t in   // pieces that end stay ended
    if t == 0 { s.music("music_deduction", fade: 0.05) }
}
