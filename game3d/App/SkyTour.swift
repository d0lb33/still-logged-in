import SwiftUI
import MediaAccessibility
import Metal
import simd

/// For "-storyTour FOLDER -sky YES": moves the sky along with a story that plays itself, and writes down each flash and each thunder with what was going on just then.
/// It asks the story itself, not the weather: a fault in the rule would show.
@MainActor final class SkyTour {
    private let s: Slice, r: Renderer
    private weak var city: City?
    private var frame = Frame(), clock = 0.0, busy = -99.0, found = 0, foundAt = -99.0, voiced = -99.0, offered = 1e9, last = Slice.Beat.car, noted = -99.0
    private var held: [String: Double] = [:], open = 0.0
    private(set) var flashes = 0, thunders = 0, wrong = 0
    init(_ s: Slice, _ r: Renderer) {
        self.s = s; self.r = r; found = s.s.heard.count + s.s.done.count
        r.lightning?.onFlash.append { [weak self] _, far in self?.note("flash", far) }
        r.lightning?.onThunder.append { [weak self] _, far, _ in self?.note("thunder", far) }
    }
    private var doing: String {
        var a: [String] = []
        if let q = s.speech { a.append("says \(q.id)") }
        if s.exchanging { a.append("in a talk") }
        if s.playing { a.append("recording plays") }
        if s.incoming { a.append("phone rings") }
        if s.line != .idle { a.append("on the phone") }
        if s.small != nil { a.append("remark") }
        if clock - foundAt < 8 { a.append(String(format: "found something %.1f s ago", clock - foundAt)) }
        return a.joined(separator: ", ")
    }
    private func note(_ what: String, _ far: Float) {
        if what == "flash" { flashes += 1 } else { thunders += 1 }
        var d = doing
        // allowed by main: far and silent, he waits, 3 s after the last word, the answers there for a second at least
        let waits = what == "flash" && d == "in a talk" && far > 3000 && clock - voiced > 3 && s.choices && clock - offered > 1
        if waits { d = "" }
        if !d.isEmpty { wrong += 1 }
        print(String(format: "SKY %7.1f  %@  %@ %.0f m  %@", clock, s.s.beat.rawValue, what, far, waits ? String(format: "he waits for an answer, last voice %.1f s ago, answers there for %.1f s", clock - voiced, clock - offered) : d.isEmpty ? String(format: "nobody speaks, last voice %.1f s ago", clock - busy) : "WRONG: " + d))
    }
    func step(_ clock: Double) {
        self.clock = clock
        let n = s.s.heard.count + s.s.done.count; if n != found { found = n; foundAt = clock }
        if s.speech != nil || s.exchanging || s.playing || s.incoming || s.line != .idle || s.small != nil { busy = clock }
        if s.speech != nil || s.playing || s.incoming || s.line != .idle || s.small != nil { voiced = clock }
        if !s.choices { offered = 1e9 } else if offered > clock { offered = clock }
        guard let c = r.city else { return }
        let eye = s.roam?.eye ?? V3(0, 1, 1.7), w = c.rain.weather, t = Float(clock) + 1000
        if clock - noted > 30 || s.s.beat != last { noted = clock; last = s.s.beat; print(String(format: "SKY %7.1f  %@  rain %.2f, wind %.1f, storm %.2f, puddles %.2f", clock, s.s.beat.rawValue, w.now.rain, w.now.wind, w.now.storm, w.now.pond) + String(format: ", may flash %.0f s, held back by ", open) + held.sorted { $0.value > $1.value }.map { String(format: "%@ %.0f s", $0.key, $0.value) }.joined(separator: ", ")); held = [:]; open = 0 }
        if !w.quiet { open += 1 / 30 } else { let d = [s.speech != nil ? "a voice" : "", s.exchanging ? "a talk" : "", s.playing ? "a recording" : "", s.incoming || s.line != .idle ? "the phone" : "", s.small != nil ? "a remark" : ""].filter { !$0.isEmpty }; held[d.isEmpty ? "the pause after" : d.joined(separator: "+"), default: 0] += 1 / 30 }
        w.step(t, eye: SIMD2(eye.x, eye.y))
        r.lightning?.forbidden = w.quiet; r.lightning?.distant = w.distant
        frame.eye = V4(eye, t); frame.bolt = V4()
        r.lightning?.step(t, eye: eye, weather: w, frame: &frame)
        if w.now.storm > 0.02, let b = r.queue.makeCommandBuffer() { r.lightning?.run(b, r, frame, city: c); b.commit(); b.waitUntilCompleted() }
    }
}
