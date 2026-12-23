import Foundation
import Metal
import QuartzCore

/// How long each pass of a picture takes on the chip. It costs nothing while it is off.
/// A pass gets its place with one word where it is made: c.makeRenderCommandEncoder(descriptor: Meter.mark(d, "name")).
enum Meter {
    /// One picture's marks. Four to a pass: points from, points to, dots from, dots to.
    private final class Sheet { let marks: MTLCounterSampleBuffer; var names: [String] = [], busy = false; init(_ m: MTLCounterSampleBuffer) { marks = m } }
    struct Pass { var name: String, points: Double, dots: Double }
    private static let most = 96, lock = NSLock()
    private static var sheets: [Sheet] = [], now: Sheet?, tried = false
    static var on = false
    /// Every finished picture's passes, on some thread of Metal's.
    static var told: (([Pass]) -> Void)?

    // MARK: what was going on
    private static var events: [(at: Double, what: String)] = []
    /// Something slow has just been done, on whatever thread: a block read, a page drawn. began: when it started, by CACurrentMediaTime's clock.
    static func event(_ what: @autoclosure () -> String, since began: Double) {
        let t = CACurrentMediaTime(), ms = (t - began) * 1000
        guard ms > 2 else { return }
        lock.lock(); events.append((t, what() + String(format: " %.0f ms", ms))); if events.count > 60 { events.removeFirst(30) }; lock.unlock()
    }
    /// What ended since then, the latest few.
    static func events(since t: Double) -> [String] { lock.lock(); defer { lock.unlock() }; return events.filter { $0.at >= t }.suffix(5).map(\.what) }

    // MARK: what holds the memory
    private struct Held { weak var r: MTLResource?; var what: String }
    private static var held: [Held] = []
    /// Tells the ledger what something is. Only while measuring.
    @discardableResult static func note<T: MTLResource>(_ r: T, _ what: @autoclosure () -> String) -> T {
        guard ledger else { return r }
        lock.lock(); held.append(Held(r: r, what: what())); lock.unlock(); return r
    }
    static var ledger = UserDefaults.standard.bool(forKey: "ledger")
    /// Megabytes by kind, the largest first.
    static func holds() -> [(String, Double)] {
        lock.lock(); defer { lock.unlock() }
        var sum: [String: Double] = [:], seen = Set<ObjectIdentifier>()
        for h in held { if let r = h.r, seen.insert(ObjectIdentifier(r)).inserted { sum[h.what, default: 0] += Double(r.allocatedSize) / 1e6 } }
        return sum.sorted { $0.value > $1.value }
    }

    /// Before the first pass of a picture.
    static func begin(_ d: MTLDevice, _ c: MTLCommandBuffer) {
        now = nil
        guard on else { return }
        if !tried {
            tried = true
            if d.supportsCounterSampling(.atStageBoundary), let s = d.counterSets?.first(where: { $0.name == MTLCommonCounterSet.timestamp.rawValue }) {
                let q = MTLCounterSampleBufferDescriptor(); q.counterSet = s; q.sampleCount = most * 4; q.storageMode = .shared
                sheets = (0..<4).compactMap { _ in (try? d.makeCounterSampleBuffer(descriptor: q)).map(Sheet.init) }
            }
        }
        lock.lock(); let s = sheets.first { !$0.busy }; s?.busy = true; lock.unlock()
        guard let s else { return }
        s.names = []; now = s
        c.addCompletedHandler { _ in let p = read(s); lock.lock(); s.busy = false; lock.unlock(); told?(p) }
    }
    static func mark(_ d: MTLRenderPassDescriptor, _ n: String) -> MTLRenderPassDescriptor {
        guard let s = now, s.names.count < most, let a = d.sampleBufferAttachments[0] else { return d }
        let i = s.names.count * 4; s.names.append(n); a.sampleBuffer = s.marks
        (a.startOfVertexSampleIndex, a.endOfVertexSampleIndex, a.startOfFragmentSampleIndex, a.endOfFragmentSampleIndex) = (i, i + 1, i + 2, i + 3)
        return d
    }
    static func compute(_ n: String) -> MTLComputePassDescriptor {
        let d = MTLComputePassDescriptor()
        guard let s = now, s.names.count < most, let a = d.sampleBufferAttachments[0] else { return d }
        let i = s.names.count * 4; s.names.append(n + "*"); a.sampleBuffer = s.marks
        (a.startOfEncoderSampleIndex, a.endOfEncoderSampleIndex) = (i, i + 1)
        return d
    }
    private static func read(_ s: Sheet) -> [Pass] {
        guard !s.names.isEmpty, let d = try? s.marks.resolveCounterRange(0..<(s.names.count * 4)) else { return [] }
        let t = d.withUnsafeBytes { Array($0.bindMemory(to: MTLCounterResultTimestamp.self)).map(\.timestamp) }
        func ms(_ a: Int, _ b: Int) -> Double { b >= t.count || t[a] == 0 || t[b] == 0 || t[a] == .max || t[b] == .max || t[b] < t[a] ? 0 : Double(t[b] - t[a]) / 1e6 }
        return s.names.enumerated().map { k, n in Pass(name: n, points: ms(k * 4, k * 4 + 1), dots: n.hasSuffix("*") ? 0 : ms(k * 4 + 2, k * 4 + 3)) }
    }
}
