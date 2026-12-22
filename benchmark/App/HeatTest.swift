import UIKit

/// Ten minutes on a fixed route, written down once a second.
struct HeatTest {
    struct Sample { let t: Double, fps: Double, gpu: Double, tier: Int, heat: ProcessInfo.ThermalState, hitches: Int, battery: Float }
    /// Ten minutes, unless the app was launched with "-heatSeconds 20" to check the report.
    static let length = UserDefaults.standard.double(forKey: "heatSeconds") > 0 ? UserDefaults.standard.double(forKey: "heatSeconds") : 600
    let mode: Governor.Mode, began = Date(), pixels: CGSize, brightness: CGFloat
    var samples: [Sample] = [], plugged = false

    static var model: String {
        var u = utsname()
        uname(&u)
        return withUnsafeBytes(of: &u.machine) { String(decoding: $0.prefix { $0 != 0 }, as: UTF8.self) }
    }

    func report(finished: Bool) -> String {
        guard let first = samples.first, let last = samples.last else { return "No measurements were taken." }
        let fps = samples.map(\.fps), sorted = fps.sorted()
        func n(_ v: Double, _ d: Int = 1) -> String { String(format: "%.\(d)f", v) }
        var out = ["THE MARLOW: HEAT TEST" + (finished ? "" : " (stopped early)")]
        out.append("\(Self.model), iOS \(UIDevice.current.systemVersion), \(began.formatted(date: .abbreviated, time: .shortened))")
        out.append("Quality: \(mode.rawValue). Screen \(Int(pixels.width))x\(Int(pixels.height)), brightness \(Int(brightness * 100))%")
        out.append("")
        out.append("Ran for \(n(last.t / 60)) minutes")
        out.append("Average \(n(fps.reduce(0, +) / Double(fps.count))) frames a second; slowest 1% of seconds \(n(sorted[sorted.count / 100]))")
        out.append("Late frames: \(last.hitches)")
        for h in [ProcessInfo.ThermalState.nominal, .fair, .serious, .critical] {
            let c = samples.filter { $0.heat == h }.count
            if c > 0 { out.append("\(h.word): \(n(Double(c) / Double(samples.count) * 100, 0))% of the time, first at \(n(samples.first { $0.heat == h }!.t / 60)) min") }
        }
        let used = first.battery - last.battery
        if plugged { out.append("Plugged in during the test, which adds heat of its own") }
        out.append(first.battery < 0 ? "Battery: not available" : "Battery used: \(n(Double(used) * 100, 0))%")
        out += ["", "seconds,fps,gpu_ms,resolution_percent,heat,late_frames"]
        for s in samples where Int(s.t) % 5 == 0 {
            out.append("\(Int(s.t)),\(n(s.fps)),\(n(s.gpu, 2)),\(Int(Governor.tiers[s.tier].scale * 100)),\(s.heat.word),\(s.hitches)")
        }
        return out.joined(separator: "\n")
    }
}
