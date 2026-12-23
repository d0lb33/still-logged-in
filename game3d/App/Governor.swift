import Foundation

/// Keeps the frame rate steady and the phone comfortable. Heat always wins; after that it lowers the
/// picture only when frames are really in danger, because a lightly loaded chip slows its own clock
/// and then looks busier than it is.
final class Governor {
    enum Mode: String, CaseIterable { case auto = "Automatic", sharp = "Sharpest", cool = "Coolest" }

    static let tiers = [
        Effort(scale: 1.00, mirror: 0.50, drops: 12000, fps: 60),
        Effort(scale: 0.85, mirror: 0.50, drops: 11000, fps: 60),
        Effort(scale: 0.74, mirror: 0.45, drops: 11000, fps: 60, grass: 0.75),
        Effort(scale: 0.64, mirror: 0.42, drops: 9000, fps: 60, wrecks: 3, grass: 0.5),
        Effort(scale: 0.55, mirror: 0.40, drops: 7000, fps: 60, wrecks: 2, grass: 0.4),
        Effort(scale: 0.64, mirror: 0.40, drops: 7000, fps: 30, wrecks: 1, grass: 0.4),
    ]
    var mode = Mode.auto { didSet { calm = 0; hot = 0; patience = 8; if mode == .auto { tier = 1 }; settle() } }
    private(set) var tier = 1
    var effort: Effort { Self.tiers[tier] }
    private(set) var gpu = 0.0, rate = 0.0, hitches = 0
    var heat: ProcessInfo.ThermalState { ProcessInfo.processInfo.thermalState }

    private let lock = NSLock()
    private var spent = [Double](), ticks = [Double](), calm = 0, hot = 0, wait = 0
    private var patience = 8            // seconds of calm before trying a sharper picture; grows after a failed try
    private var missed = 0

    func finished(_ ms: Double) { lock.lock(); spent.append(ms); lock.unlock() }

    func tick(_ now: Double) {
        if let last = ticks.last, now - last > 1.6 / Double(effort.fps) { hitches += 1; missed += 1 }
        ticks.append(now)
    }

    /// The coolest it must be, whatever the speed says.
    private var floor: Int {
        var f = 0
        switch heat {
        case .nominal: f = 0
        case .fair: f = 1
        case .serious: f = 3
        case .critical: f = 5
        @unknown default: f = 3
        }
        return ProcessInfo.processInfo.isLowPowerModeEnabled ? max(f, 5) : f
    }

    private func settle() {
        switch mode {
        case .sharp: tier = heat == .critical ? 5 : heat == .serious ? 2 : 0
        case .cool: tier = 5
        case .auto: tier = max(tier, floor)
        }
    }

    /// Once a second.
    func review() {
        lock.lock()
        let s = spent.sorted()
        spent.removeAll(keepingCapacity: true)
        lock.unlock()
        if ticks.count > 1 { rate = Double(ticks.count - 1) / (ticks.last! - ticks[0]) }
        ticks = Array(ticks.suffix(1))
        let late = missed
        missed = 0
        guard !s.isEmpty else { return }
        gpu = s[Int(Double(s.count - 1) * 0.9)]
        let before = tier
        settle()
        guard mode == .auto, tier == before else { calm = 0; hot = 0; return }
        if wait > 0 { wait -= 1; return }
        let frame = 1000 / Double(effort.fps)
        hot = gpu > frame * 0.82 || (late > effort.fps / 12 && gpu > frame * 0.55) ? hot + 1 : 0
        if hot >= 2, tier < Self.tiers.count - 1 {
            tier += 1
            (hot, calm, wait) = (0, 0, 2)
            patience = min(120, patience * 2)
            return
        }
        guard tier > floor else { return }
        let next = Self.tiers[tier - 1]
        let guess = gpu * Double((next.scale * next.scale) / (effort.scale * effort.scale))
        calm = guess < 1000 / Double(next.fps) * 0.68 && late <= 1 ? calm + 1 : 0
        if calm >= patience { tier -= 1; (calm, wait) = (0, 3) }
    }

    func forget() { ticks = []; hitches = 0; missed = 0 }
}

extension ProcessInfo.ThermalState {
    var word: String {
        switch self {
        case .nominal: "Cool"
        case .fair: "Warm"
        case .serious: "Hot"
        case .critical: "Too hot"
        @unknown default: "Unknown"
        }
    }
}
