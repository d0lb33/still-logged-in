import AVFoundation
import SwiftUI

/// Plays one evidence recording. If the record has no sound file it simply has a transcript.
/// The game owns the audio session; while this plays it sends `.listening(true)` so the score can step back.
@MainActor final class Clip: NSObject, ObservableObject, AVAudioPlayerDelegate {
    let id: String
    @Published private(set) var playing = false
    @Published private(set) var time = 0.0
    @Published var rate: Float = 1 { didSet { player?.rate = rate } }
    private(set) var length = 0.0
    private var player: AVAudioPlayer?
    private var timer: Timer?
    private weak var store: CaseStore?

    static func exists(_ id: String) -> Bool { url(id) != nil }
    private static func url(_ id: String) -> URL? {
        // Only the records that own a recording. A picture or a sound effect may share a record's name.
        ["mp3", "m4a", "wav"].lazy.compactMap { PhoneFiles.url(id, $0) }.first
    }

    init(_ id: String, store: CaseStore) {
        self.id = id
        self.store = store
        super.init()
        if let url = Self.url(id), let player = try? AVAudioPlayer(contentsOf: url) {
            player.enableRate = true
            player.delegate = self
            self.player = player
            length = player.duration
        } else if let bars = store.story.waves[id] { length = Double(bars.count) / 10 }
    }

    func toggle() { playing ? pause() : play() }

    func play() {
        guard let player, !playing else { return }
        if time > length - 0.05 { player.currentTime = 0 }
        player.play()
        playing = true
        store?.events.send(.listening(true))
        timer = Timer.scheduledTimer(withTimeInterval: 1 / 30, repeats: true) { [weak self] _ in
            MainActor.assumeIsolated { if let self, let p = self.player { self.time = p.currentTime } }
        }
    }

    func pause() {
        guard playing else { return }
        player?.pause()
        stopped()
    }

    func seek(_ to: Double) {
        time = min(max(0, to), length)
        player?.currentTime = time
    }

    private func stopped() {
        playing = false
        timer?.invalidate()
        timer = nil
        store?.events.send(.listening(false))
    }

    nonisolated func audioPlayerDidFinishPlaying(_ player: AVAudioPlayer, successfully flag: Bool) {
        Task { @MainActor in
            self.time = self.length
            self.stopped()
        }
    }

    // MARK: What is heard when

    /// The moment each described sound begins in the real clip, read off the recorded waveform. Words are the record's own.
    static let marks: [String: [(at: Double, words: String)]] = [
        "take": [(0.2, "A spoon skitters across tile."), (1.1, "A cat meows twice."), (3.1, "Maya snorts.")],
        "ovation": [(0.2, "A metallic clatter."), (1.2, "Two high little mews."), (3.0, "A snort.")],
        "rain": [(0.0, "Rain gets loud."), (1.0, "Shattering glass."), (1.9, "In the alley, a horn plays the first five notes of Happy Birthday.")],
        "van": [(0.0, "Rain."), (1.0, "Glass goes."), (1.9, "Five notes of Happy Birthday.")],
    ]
    /// The words being heard now.
    var lit: [String] {
        guard playing || (time > 0 && time < length) else { return [] }
        return (Self.marks[id] ?? []).last { $0.at <= time }.map { [$0.words] } ?? []
    }
}

/// The recording's real shape. Drag along it to move.
struct Wave: View {
    let bars: [Double]
    @ObservedObject var clip: Clip
    var tint = Story.App.audio.accent
    var rest = Color.white.opacity(0.34)
    var height: CGFloat = 96
    @State private var resume = false
    @State private var scrubbing = false

    var body: some View {
        GeometryReader { box in
            let done = clip.length > 0 ? clip.time / clip.length : 0
            Canvas { g, size in
                let step = size.width / CGFloat(bars.count), w = max(1.6, step * 0.52)
                for (i, v) in bars.enumerated() {
                    let h = max(w, size.height * 0.92 * v / 100), x = step * (CGFloat(i) + 0.5)
                    let bar = CGRect(x: x - w / 2, y: (size.height - h) / 2, width: w, height: h)
                    g.fill(Path(roundedRect: bar, cornerRadius: w / 2), with: .color(Double(i) / Double(bars.count) < done ? tint : rest))
                }
                let x = min(size.width - 1, max(1, size.width * done))
                g.fill(Path(CGRect(x: x - 0.75, y: 0, width: 1.5, height: size.height)), with: .color(tint))
                g.fill(Path(ellipseIn: CGRect(x: x - 4, y: -4, width: 8, height: 8)), with: .color(tint))
            }
            .contentShape(Rectangle())
            .gesture(DragGesture(minimumDistance: 4)
                .onChanged { v in
                    if !scrubbing { scrubbing = true; resume = clip.playing; clip.pause() }
                    clip.seek(v.location.x / box.size.width * clip.length)
                }
                .onEnded { _ in scrubbing = false; if resume { clip.play() } })
        }
        .frame(height: height)
        .accessibilityElement()
        .accessibilityLabel("Position in the recording")
        .accessibilityValue(Self.stamp(clip.time) + " of " + Self.stamp(clip.length))
        .accessibilityAdjustableAction { clip.seek(clip.time + ($0 == .increment ? 0.5 : -0.5)) }
    }

    static func stamp(_ t: Double) -> String { String(format: "0:%04.1f", max(0, t)) }
}

struct PlayButton: View {
    @ObservedObject var clip: Clip
    var size: CGFloat = 64
    var tint = Color.white
    var body: some View {
        Button { clip.toggle() } label: {
            Image(systemName: clip.playing ? "pause.fill" : "play.fill")
                .font(.system(size: size * 0.46))
                .foregroundStyle(tint)
                .offset(x: clip.playing ? 0 : size * 0.03)
                .frame(width: size, height: size)
                .contentShape(Circle())
        }
        .buttonStyle(Press(shrink: 0.9))
        .accessibilityLabel(clip.playing ? "Pause recording" : "Play recording")
    }
}

/// Slow it down to hear what is underneath.
struct SpeedButton: View {
    @ObservedObject var clip: Clip
    var tint = Ink.dim
    private static let rates: [Float] = [1, 0.75, 0.5]
    var body: some View {
        Button {
            let i = Self.rates.firstIndex(of: clip.rate) ?? 0
            clip.rate = Self.rates[(i + 1) % Self.rates.count]
        } label: {
            Text(verbatim: (clip.rate == 1 ? "1" : clip.rate == 0.75 ? "0.75" : "0.5") + "×")
                .font(.body.weight(.semibold).monospacedDigit()).foregroundStyle(tint)
                .frame(minWidth: 52, minHeight: 44).contentShape(Rectangle())
        }
        .buttonStyle(Press())
        .accessibilityLabel("Playback speed")
        .accessibilityValue(clip.rate == 1 ? "Normal" : clip.rate == 0.75 ? "Three quarters" : "Half")
    }
}
