import Foundation

/// Keeps the frame rate steady and the phone comfortable. Heat always wins; after that it lowers the
/// picture only when frames are really in danger, because a lightly loaded chip slows its own clock
/// and then looks busier than it is.
final class Governor {
    enum Mode: String, CaseIterable { case auto = "Automatic", sharp = "Sharpest", cool = "Coolest" }

    static let tiers = [
        Effort(scale: 1.00, mirror: 0.50, drops: 12000, fps: 60),
        Effort(scale: 0.85, mirror: 0.50, drops: 11000, fps: 60, air: 2),
        Effort(scale: 0.74, mirror: 0.45, drops: 11000, fps: 60, grass: 0.75, air: 2, life: 2, prints: 1),
        Effort(scale: 0.64, mirror: 0.42, drops: 9000, fps: 60, wrecks: 3, grass: 0.5, air: 1, life: 1, splash: 1, windows: 1, prints: 1, people: 18, thrift: 1, wheel: 1),
        Effort(scale: 0.55, mirror: 0.40, drops: 7000, fps: 60, wrecks: 2, grass: 0.4, air: 1, life: 1, splash: 1, windows: 1, prints: 1, people: 12, thrift: 1, wheel: 1),
        Effort(scale: 0.64, mirror: 0.40, drops: 7000, fps: 30, wrecks: 1, grass: 0.4, air: 0, bolts: false, life: 0, splash: 0, windows: 0, prints: 0, people: 12, thrift: 2, wheel: 1),
    ]
    var mode = Mode.auto { didSet { calm = 0; hot = 0; patience = 8; if mode == .auto { tier = 1 }; settle() } }
    private(set) var tier = 1
    var effort: Effort { Self.tiers[tier] }
    private(set) var gpu = 0.0, rate = 0.0, hitches = 0
    private(set) var behind = 0          // seconds in a row in which the chip was late, in every mode: FaceCare.swift
    var heat: ProcessInfo.ThermalState { ProcessInfo.processInfo.thermalState }

    private let lock = NSLock()
    private var spent = [Double](), ticks = [Double](), calm = 0, hot = 0, wait = 0
    private var patience = 8            // seconds of calm before trying a sharper picture; grows after a failed try
    private var missed = 0
    private var warm = 0, cool = 0, warmed = false          // seconds in a row; a phone that has been warm for 20 stays a step down until it has been cool for 60, so that the picture does not flip

    func finished(_ ms: Double) { lock.lock(); spent.append(ms); lock.unlock() }

    func tick(_ now: Double) {
        if let last = ticks.last, now - last > 1.6 / Double(effort.fps) { hitches += 1; missed += 1 }
        ticks.append(now)
    }

    /// The coolest it must be, whatever the speed says.
    private var floor: Int {
        var f = 0
        switch heat {
        case .nominal: f = warmed ? 2 : 0
        case .fair: f = warmed ? 2 : 1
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
        switch heat {
        case .nominal: (warm, cool) = (0, cool + 1)
        case .fair: (warm, cool) = (warm + 1, 0)
        default: (warm, cool) = (20, 0)
        }
        if warm >= 20 { warmed = true } else if cool >= 60 { warmed = false }
        let frame = 1000 / Double(effort.fps), over = gpu > frame * 0.82 || (late > effort.fps / 12 && gpu > frame * 0.55)
        behind = over && (tier > 0 || mode != .auto) ? behind + 1 : 0          // at the sharpest level it is the picture that has to give, not a face
        let before = tier
        settle()
        guard mode == .auto, tier == before else { calm = 0; hot = 0; return }
        if wait > 0 { wait -= 1; return }
        hot = over ? hot + 1 : 0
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
