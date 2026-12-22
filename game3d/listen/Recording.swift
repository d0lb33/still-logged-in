import SwiftUI

private let cream = Color(red: 0.937, green: 0.882, blue: 0.776), amber = Color(red: 0.89, green: 0.659, blue: 0.341), dim = Color(red: 0.66, green: 0.64, blue: 0.68)

/// Maya's long recording and the ring, as both the sound test and the game show them.
struct Recording: Decodable {
    struct Line: Decodable { let at: Double, to: Double, who: String, text: String }
    let start: Double, length: Double, ring: Double, subtitles: [Line], wave: [Float]
    static let maya: Recording = {
        guard let u = Bundle.main.url(forResource: "recording", withExtension: "json", subdirectory: "sound"), let d = try? Data(contentsOf: u), let r = try? JSONDecoder().decode(Recording.self, from: d) else { fatalError("no recording") }
        return r
    }()
    func clock(_ t: Double) -> String { let s = Int(start + t); return String(format: "%d:%02d:%02d PM", (s / 3600 + 11) % 12 + 1, s / 60 % 60, s % 60) }
    func line(at t: Double) -> Line? { subtitles.last { $0.at <= t && t < $0.to } }
}

/// Where a ring comes from.
enum Side: Int, CaseIterable { case left = -1, ahead = 0, right = 1; var word: String { self == .left ? "Left" : self == .right ? "Right" : "Straight on" } }

/// The ring, for eyes: circles that come from the side it comes from.
struct Ripples: View {
    let count: Int, side: Side, still: Bool
    @State private var began = Date.distantPast
    var body: some View {
        TimelineView(.animation(paused: Date().timeIntervalSince(began) > 3)) { c in
            let u = c.date.timeIntervalSince(began) / 2.2
            Canvas { g, s in
                guard u >= 0, u < 1 else { return }
                let at = side == .ahead ? CGPoint(x: s.width / 2, y: 0) : CGPoint(x: side == .left ? 0 : s.width, y: s.height * 0.36)
                for k in 0..<3 {
                    let v = still ? 0.35 : u - Double(k) * 0.16
                    guard v > 0, !still || k == 0 else { continue }
                    let r = 20 + v * 230, a = (1 - (still ? u : v)) * 0.6
                    g.stroke(Path(ellipseIn: CGRect(x: at.x - r, y: at.y - r, width: r * 2, height: r * 2)), with: .color(amber.opacity(a)), lineWidth: still ? 14 : 2.5)
                }
            }
        }
        .ignoresSafeArea().allowsHitTesting(false).accessibilityHidden(true)
        .onChange(of: count) { began = Date(); UIAccessibility.post(notification: .announcement, argument: side == .ahead ? "Ringing, ahead of you" : side == .left ? "Ringing, to your left" : "Ringing, to your right") }
    }
}

/// The recording close up. It moves under a line that stays where it is.
struct ReelWave: View {
    static let scale = 7.0
    let maya: Recording, t: Double
    var body: some View {
        Canvas { g, s in
            let mid = s.width / 2, k = Self.scale / 2, first = Int((t - mid / Self.scale) * 2), last = Int((t + mid / Self.scale) * 2) + 1
            for i in max(0, first)...min(maya.wave.count - 1, max(0, last)) {
                let x = mid + (Double(i) - t * 2) * k, h = max(2, Double(maya.wave[i]) * s.height * 0.95)
                g.fill(Path(roundedRect: CGRect(x: x, y: (s.height - h) / 2, width: k - 1.2, height: h), cornerRadius: 1), with: .color(x < mid ? cream : dim.opacity(0.6)))
            }
            g.fill(Path(CGRect(x: mid - 1, y: 0, width: 2, height: s.height)), with: .color(amber))
        }
        .accessibilityHidden(true)
    }
}

/// All two hours of it. The loudest moment in each hair's breadth is what shows.
struct Whole: View {
    let maya: Recording, t: Double, move: (Double) -> Void, end: () -> Void
    @GestureState private var held = false
    var body: some View {
        GeometryReader { b in
            Canvas { g, s in
                let n = Int(s.width / 2), per = Double(maya.wave.count) / Double(n)
                for i in 0..<n {
                    let a = Int(Double(i) * per), v = maya.wave[a..<min(maya.wave.count, max(a + 1, Int(Double(i + 1) * per)))].max() ?? 0, h = max(1.5, Double(v) * s.height)
                    g.fill(Path(CGRect(x: Double(i) * 2, y: (s.height - h) / 2, width: 1.3, height: h)), with: .color(Double(a) / 2 < t ? cream : dim.opacity(0.7)))
                }
                g.fill(Path(CGRect(x: t / maya.length * s.width - 1, y: 0, width: 2, height: s.height)), with: .color(amber))
            }
            .contentShape(Rectangle())
            .gesture(DragGesture(minimumDistance: 0).onChanged { move($0.location.x / b.size.width * maya.length) }.onEnded { _ in end() })
        }
        .accessibilityElement().accessibilityLabel("The whole recording").accessibilityValue(maya.clock(t)).accessibilityHint("Swipe up or down for the next thing on it")
        .accessibilityAdjustableAction { d in NotificationCenter.default.post(name: .nextSound, object: d == .increment ? 1 : -1) }
    }
}
extension Notification.Name { static let nextSound = Notification.Name("next sound") }
