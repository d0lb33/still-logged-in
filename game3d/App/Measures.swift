import MachO
import Metal
import SwiftUI
import UIKit

/// What the game took on this very phone, written into a file here: how long each part of a picture took, how sharp it was, memory, warmth, and every hitch with what was being read just then.
/// It never leaves the phone by itself: the player opens the page in the settings and shares the file by hand, or deletes it.
/// No name, no number that belongs to the phone or its owner, no date, nothing about what was said or chosen.
@MainActor final class Measures {
    nonisolated static let file = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0].appendingPathComponent("measurements.txt")
    /// On without being asked in the builds the player tries out for us. FALSE in anything that goes to other people.
    #if targetEnvironment(macCatalyst)
    nonisolated static let given = false                     // on the Mac only with "-measure YES": several games run there at once
    #else
    nonisolated static let given = true
    #endif
    static var wanted: Bool { let d = UserDefaults.standard; return d.object(forKey: "measure") == nil ? given : d.bool(forKey: "measure") }
    private static let line = DispatchQueue(label: "measurements", qos: .utility), every = 10.0, most: UInt64 = 2_000_000
    private struct Hitch { var ms: Double, step: Double, lay: Double, wait: Double, why: [String] }

    private let began = CACurrentMediaTime()
    private var passes: [String: Double] = [:], sampled = 0, chip = [Double]()
    private var step = [Double](), lay = [Double](), wait = 0.0, hitches = [Hitch](), late = 0, pictures = 0, last = 0.0, since = 0.0, count = 0, was = (step: 0.0, lay: 0.0, wait: 0.0), headed = false
    /// The last ten seconds in short, for the page.
    private(set) var now = ""

    /// A picture is about to be made. The passes of one in fifteen are timed, so that the timing costs nothing to speak of.
    func begin(_ t: Double, frame: Double) {
        if last > 0, t - last > frame * 1.6 {
            let gone = (t - last) * 1000; late += 1
            if gone < 5000 { hitches.append(Hitch(ms: gone, step: was.step, lay: was.lay, wait: was.wait, why: Meter.events(since: last - 0.02))) }
        }
        last = t; count += 1; was = (0, 0, 0)
        if since == 0 { since = t }
        Meter.on = count % 15 == 0
        if Meter.told == nil { Meter.told = { [weak self] p in self?.took(p) } }
    }
    private nonisolated func took(_ p: [Meter.Pass]) { DispatchQueue.main.async { MainActor.assumeIsolated { self.add(p) } } }
    private func add(_ p: [Meter.Pass]) { sampled += 1; for q in p { passes[q.name, default: 0] += q.points + q.dots } }
    func finished(_ ms: Double) { chip.append(ms) }
    func stepped(_ s: Double) { was.step = s * 1000; step.append(s * 1000) }
    func waited(_ s: Double) { was.wait = s * 1000; wait += s * 1000 }
    func laid(_ s: Double) { was.lay = s * 1000; lay.append(s * 1000); pictures += 1 }
    /// Menus, another app: the time between two pictures there is no hitch.
    func rest() { last = 0; since = 0; Meter.on = false; clear() }
    private func clear() { (chip, step, lay, wait, hitches, late, pictures, passes, sampled) = ([], [], [], 0, [], 0, 0, [:], 0) }

    /// Once a second.
    func review(_ t: Double, _ g: Governor, place: String, size: CGSize, device: MTLDevice) {
        guard since > 0, t - since >= Self.every, pictures > 0 else { return }
        func at(_ a: [Double], _ k: Double) -> Double { let s = a.sorted(); return s.isEmpty ? 0 : s[Int(Double(s.count - 1) * k)] }
        let e = g.effort, worst = hitches.max { $0.ms < $1.ms }
        var text = ""
        if !headed {
            headed = true
            let i = ProcessInfo.processInfo
            text += "\n== \(device.name), \((i.physicalMemory + 500_000_000) / 1_000_000_000) GB, system \(i.operatingSystemVersion.majorVersion).\(i.operatingSystemVersion.minorVersion), build \(Bundle.main.infoDictionary?["CFBundleVersion"] as? String ?? "?"), carries \(Means.size), granted \(granted) MB at the start, runs \(Self.runs)\n"
        }
        text += String(format: "%5.0f s  %@  %.0fx%.0f  %.0f of %d a second  tier %d (%d%%)  %@%@  chip %.1f, worst twentieth %.1f  step %.1f, worst %.1f  laying out %.1f, worst %.1f  waited %.1f  memory for %@: %d MB held, %d left of %d granted, %d graphics, %d the game's own, %d the driver and the rest, %d warnings  late %d\n",
                       t - began, place, size.width, size.height, Double(pictures) / (t - since), e.fps, g.tier, Int(e.scale * 100), g.heat.word, ProcessInfo.processInfo.isLowPowerModeEnabled ? ", saving power" : "", at(chip, 0.5), at(chip, 0.95), at(step, 0.5), step.max() ?? 0, at(lay, 0.5), lay.max() ?? 0, wait / Double(pictures),
                       "\(Means.size)", Means.held / 1_000_000, Means.free / 1_000_000, granted, device.currentAllocatedSize / 1_000_000, own, Means.held / 1_000_000 - device.currentAllocatedSize / 1_000_000 - own, warnings, late)
        if sampled > 0 { text += "         " + passes.sorted { $0.value > $1.value }.prefix(12).map { String(format: "%@ %.2f", $0.key, $0.value / Double(sampled)) }.joined(separator: ", ") + "\n" }
        for h in hitches.sorted(by: { $0.ms > $1.ms }).prefix(4) { text += String(format: "         hitch %.0f ms (step %.0f, laying out %.0f, waited %.0f)", h.ms, h.step, h.lay, h.wait) + (h.why.isEmpty ? "" : ": " + h.why.joined(separator: ", ")) + "\n" }
        now = String(format: "%.0f pictures a second, %.1f ms on the chip, sharpness %d%%, %@, longest hitch %.0f ms", Double(pictures) / (t - since), at(chip, 0.5), Int(e.scale * 100), g.heat.word, worst?.ms ?? 0)
        clear(); since = t
        Self.write(text)
    }
    private static func write(_ text: String) {
        let out = Data(text.utf8), file = file, most = most
        line.async {
            guard let h = try? FileHandle(forWritingTo: file) else { try? FileManager.default.createDirectory(at: file.deletingLastPathComponent(), withIntermediateDirectories: true); try? out.write(to: file); return }
            let end = (try? h.seekToEnd()) ?? 0; try? h.write(contentsOf: out); try? h.close()
            guard end > most, let all = try? Data(contentsOf: file), let i = all.dropFirst(all.count - Int(most) / 2).firstIndex(of: 10) else { return }
            try? Data(all[(i + 1)...]).write(to: file, options: .atomic)                    // the older half goes
        }
    }

    /// As an app of its own, inside another one, or as an extension, which is given far less memory. Asked of the process itself, because whoever carries the game may answer for the bundle. In words only: a path can hold a number that belongs to the phone.
    private static let runs: String = {
        let real = _dyld_get_image_name(0).map { URL(fileURLWithPath: String(cString: $0)).resolvingSymlinksInPath().path } ?? "", ours = Bundle.main.bundleURL.resolvingSymlinksInPath().path
        let part = real.contains(".appex/") || ours.hasSuffix(".appex") || Bundle.main.infoDictionary?["NSExtension"] != nil
        return (part ? "as an extension" : "as an app") + (real.hasPrefix(ours + "/") ? "" : ", carried by another app")
    }()
    static var board = UIPasteboard.general                  // a test has one of its own
    /// The newest part of the file as text, for the clipboard.
    nonisolated static func text() -> String? {
        guard let d = try? Data(contentsOf: file) else { return nil }
        return String(decoding: d.suffix(300_000), as: UTF8.self)
    }

    // MARK: the theatre doors, and the dark
    private var dark = -1.0, darkIn = "", darkThere = false, frontAt = -1.0, cityAt = -1.0, wasOut: Bool?, wasThere = false, wasFront = false
    /// Every picture. out: in the city; there: the city is open, seen or not; front: in a room with doors to the street.
    func watch(_ t: Double, out: Bool, there: Bool, dark black: Bool, front: Bool, room: String) {
        func say(_ s: String) { Self.write(String(format: "%5.0f s  ", t - began) + s + "\n") }
        let from = wasOut == false ? "the rooms" : "the city"
        if front, !wasFront { frontAt = t; cityAt = there ? t : -1; if wasOut == true { say("in through the theatre doors, the rooms \(black ? "not there yet" : "there")") } }
        if front, there, cityAt < 0 { cityAt = t; say(String(format: "the city stood behind the doors %.1f s after the front room was entered", t - frontAt)) }
        if wasOut == false, out || !there && black && wasFront && !front {
            say("out into the city, the city \(wasThere ? "there in time" : "NOT there in time")" + (wasFront ? String(format: ", %.1f s after the front room was entered", t - frontAt) : ""))
        }
        if black, dark < 0 { dark = t; darkIn = wasOut == nil ? "the start" : from; darkThere = there }
        if !black, dark >= 0 {
            if t - dark > 0.3 { say(String(format: "dark for %.1f s, from %@ to %@, the city %@", t - dark, darkIn, out ? "the city" : room, darkThere ? "there" : there ? "read meanwhile" : "away")) }
            dark = -1
        }
        wasOut = out; wasThere = there; wasFront = front
    }

    // MARK: if the system closes the game
    /// Where things stood a second ago. It says "in front" for as long as the game is on the screen; a start that still finds that word knows that nobody put the game away.
    private static let mark = file.deletingLastPathComponent().appendingPathComponent("measurements-last.txt")
    private let granted = (Means.held + Means.free) / 1_000_000          // what the system let the game have when it began
    private var own = 0                                                  // MB the game took for itself, as of a second ago
    private var warnings = 0, asked = false, front = false, lately = ""
    func warned() { warnings += 1; Self.write(String(format: "%5.0f s  the system says memory is short: %d MB held, %d free\n", CACurrentMediaTime() - began, Means.held / 1_000_000, Means.free / 1_000_000)) }
    /// Once a second.
    func stand(_ place: String, tier: Int, heat: String, graphics: Int) {
        if !asked { asked = true; ask() }
        lately = String(format: "%.0f s after the start, %@, tier %d, %@, memory for %@: %d MB held, %d left of %d granted, %d MB graphics, %d the game's own, %d the driver and the rest, %d warnings from the system", CACurrentMediaTime() - began, place, tier, heat, "\(Means.size)", Means.held / 1_000_000, Means.free / 1_000_000, granted, graphics, own, Means.held / 1_000_000 - graphics - own, warnings)
        Self.line.async { [weak self] in
            var m = malloc_statistics_t(); malloc_zone_statistics(nil, &m); let n = Int(m.size_allocated) / 1_000_000          // a millisecond, so not here
            DispatchQueue.main.async { MainActor.assumeIsolated { self?.own = n } }
        }
        front = true; keep("in front")
    }
    /// The game goes behind another app, or away.
    func aside() { if front { front = false; keep("put away") } }
    private func keep(_ how: String) { let d = Data("\(how)\n\(lately)\n".utf8), f = Self.mark; Self.line.async { try? d.write(to: f, options: .atomic) } }
    private func ask() {
        let f = Self.mark
        Self.line.async {
            try? FileManager.default.createDirectory(at: f.deletingLastPathComponent(), withIntermediateDirectories: true)          // a new phone has no such folder yet
            guard let l = (try? String(contentsOf: f, encoding: .utf8))?.split(separator: "\n"), l.count == 2, l[0] == "in front" else { return }
            Self.write("\n!! The last time the game was closed while it was on the screen: by the system for memory, or by a fault. It stood: \(l[1])\n")
        }
    }
    static func forget() { line.async { try? FileManager.default.removeItem(at: file); try? FileManager.default.removeItem(at: mark) } }
}

struct MeasuresPage: View {
    @ObservedObject var stage: Stage
    @AppStorage("measure") private var on = Measures.given
    @State private var there = FileManager.default.fileExists(atPath: Measures.file.path)
    @State private var copied = false
    var body: some View {
        Form {
            Section {
                Toggle("Keep measurements", isOn: $on)
                Toggle("Show them on the picture", isOn: $stage.showStats)
            } footer: { Text("Speed, sharpness, memory, warmth and where in the game that was, kept in a file on this phone. It has no names in it and goes nowhere unless you share it.") }
            if !stage.measures.now.isEmpty { Section("The last ten seconds") { Text(stage.measures.now).font(.callout) } }
            if there {
                Section {
                    ShareLink("Share the file", item: Measures.file)
                    Button(copied ? "Copied" : "Copy the text") {
                        Task { if let t = await Task.detached(operation: { Measures.text() }).value { Measures.board.string = t; copied = true } }
                    }
                    Button("Delete the file", role: .destructive) { Measures.forget(); there = false }
                }
            }
        }
        .navigationTitle("Measurements").navigationBarTitleDisplayMode(.inline)
    }
}
