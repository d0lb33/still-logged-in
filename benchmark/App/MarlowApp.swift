import SwiftUI
import UIKit

@main
struct MarlowApp: App {
    @StateObject private var stage = Stage()
    @Environment(\.scenePhase) private var phase
    var body: some Scene {
        WindowGroup {
            Front(stage: stage)
                .onChange(of: phase, initial: true) { _, p in stage.run(p == .active) }
        }
    }
}

final class StreetView: UIView {
    let stage: Stage
    init(_ s: Stage) {
        stage = s
        super.init(frame: .zero)
        backgroundColor = .black
        layer.addSublayer(s.layer)
        isMultipleTouchEnabled = true
        let pan = UIPanGestureRecognizer(target: self, action: #selector(panned))
        pan.maximumNumberOfTouches = 1
        addGestureRecognizer(pan)
        addGestureRecognizer(UIPinchGestureRecognizer(target: self, action: #selector(pinched)))
        addGestureRecognizer(UITapGestureRecognizer(target: self, action: #selector(tapped)))
        isAccessibilityElement = true
        accessibilityLabel = "The Marlow theatre at night, in the rain. The marquee reads Final Show."
        accessibilityCustomActions = [
            UIAccessibilityCustomAction(name: "Switch the neon sign") { [weak s] _ in s?.switchNeon(); return true },
            UIAccessibilityCustomAction(name: "Switch the canopy lights") { [weak s] _ in s?.switchHouse(); return true },
        ]
    }
    required init?(coder: NSCoder) { fatalError() }
    override func layoutSubviews() {
        super.layoutSubviews()
        let k = window?.screen.nativeScale ?? traitCollection.displayScale
        CATransaction.begin()
        CATransaction.setDisableActions(true)
        stage.layer.frame = bounds
        stage.layer.contentsScale = k
        stage.layer.drawableSize = CGSize(width: (bounds.width * k).rounded(), height: (bounds.height * k).rounded())
        CATransaction.commit()
        stage.size = bounds.size
        if bounds.height > 0 { stage.walker.frame(aspect: Float(bounds.width / bounds.height)) }
    }
    override func didMoveToWindow() { super.didMoveToWindow(); setNeedsLayout() }
    @objc private func panned(_ g: UIPanGestureRecognizer) {
        stage.drag(g.translation(in: self))
        g.setTranslation(.zero, in: self)
        if g.state == .ended || g.state == .cancelled { stage.let_go(g.velocity(in: self)) }
    }
    @objc private func pinched(_ g: UIPinchGestureRecognizer) { stage.pinch(g.scale); g.scale = 1 }
    @objc private func tapped(_ g: UITapGestureRecognizer) { stage.tap(g.location(in: self)) }
}

struct Street: UIViewRepresentable {
    let stage: Stage
    func makeUIView(context: Context) -> StreetView { StreetView(stage) }
    func updateUIView(_ v: StreetView, context: Context) {}
}

struct Front: View {
    @ObservedObject var stage: Stage
    @State private var panel = false

    var body: some View {
        ZStack {
            Street(stage: stage).ignoresSafeArea()
            Color.black.ignoresSafeArea().opacity(stage.ready ? 0 : 1).allowsHitTesting(false)
            if let f = stage.failure { Text(f).foregroundStyle(.white).multilineTextAlignment(.center).padding(40) }
            VStack(spacing: 12) {
                if stage.showStats || stage.testing {
                    Text(stage.stats).font(.caption.monospacedDigit()).foregroundStyle(.white.opacity(0.75))
                        .frame(maxWidth: .infinity, alignment: .leading)
                }
                Spacer()
                if stage.testing {
                    HStack(spacing: 16) {
                        Text("Heat test  \(stage.left / 60):\(String(format: "%02d", stage.left % 60))").monospacedDigit()
                        Button("Stop") { stage.endTest(finished: false) }.fontWeight(.semibold)
                    }
                    .foregroundStyle(.white).padding(.horizontal, 18).frame(minHeight: 44).background(.black.opacity(0.55), in: Capsule())
                } else if stage.ready {
                    if !stage.touched {
                        Text("Drag to look around. Tap the road to walk.\nTap the sign or the bulbs to switch them.")
                            .font(.subheadline).multilineTextAlignment(.center).foregroundStyle(.white.opacity(0.85))
                            .shadow(color: .black, radius: 6).allowsHitTesting(false).transition(.opacity)
                    }
                    HStack {
                        if stage.away { round("arrow.uturn.backward", "Back to the start") { stage.home() } }
                        Spacer()
                        round("slider.horizontal.3", "Settings") { panel = true }
                    }
                }
            }
            .padding(.horizontal, 20).padding(.vertical, 8)
        }
        .statusBarHidden()
        .persistentSystemOverlays(.hidden)
        .preferredColorScheme(.dark)
        .sheet(isPresented: $panel) { Panel(stage: stage) }
        .sheet(item: Binding(get: { stage.report.map(Report.init) }, set: { if $0 == nil { stage.report = nil } })) { ReportView(text: $0.text) }
    }

    private func round(_ icon: String, _ name: String, _ go: @escaping () -> Void) -> some View {
        Button(action: go) {
            Image(systemName: icon).font(.system(size: 17, weight: .medium)).foregroundStyle(.white.opacity(0.9))
                .frame(width: 46, height: 46).background(.black.opacity(0.4), in: Circle())
        }
        .accessibilityLabel(name)
    }
}

struct Panel: View {
    @ObservedObject var stage: Stage
    @Environment(\.dismiss) private var dismiss
    var body: some View {
        NavigationStack {
            Form {
                Section {
                    Picker("Quality", selection: $stage.quality) { ForEach(Governor.Mode.allCases, id: \.self) { Text($0.rawValue) } }
                } footer: {
                    Text("Automatic lowers the picture a little when the phone warms up. Sharpest keeps full resolution until the phone is hot. Coolest runs at 30 frames a second.")
                }
                Section {
                    VStack(alignment: .leading) {
                        Text("Rain")
                        Slider(value: $stage.rain, in: 0...1) { Text("Rain") }
                    }
                    Toggle("Sound", isOn: $stage.soundOn)
                    Toggle("Show measurements", isOn: $stage.showStats)
                }
                Section {
                    Button("Start the 10-minute heat test") { dismiss(); stage.startTest() }
                    if !stage.lastReport.isEmpty { Button("Show the last result") { dismiss(); let r = stage.lastReport; DispatchQueue.main.asyncAfter(deadline: .now() + 0.6) { stage.report = r } } }
                } footer: {
                    Text("Unplug the phone and take it out of its case. The camera walks a fixed route, then you get a result to share.")
                }
            }
            .navigationTitle("Settings").navigationBarTitleDisplayMode(.inline)
            .toolbar { ToolbarItem(placement: .confirmationAction) { Button("Done") { dismiss() } } }
        }
        .presentationDetents([.medium, .large])
    }
}

struct Report: Identifiable { let text: String; var id: String { text } }
struct ReportView: View {
    let text: String
    @Environment(\.dismiss) private var dismiss
    var body: some View {
        NavigationStack {
            ScrollView { Text(text).font(.footnote.monospaced()).textSelection(.enabled).frame(maxWidth: .infinity, alignment: .leading).padding() }
                .navigationTitle("Heat test").navigationBarTitleDisplayMode(.inline)
                .toolbar {
                    ToolbarItem(placement: .cancellationAction) { ShareLink(item: text) }
                    ToolbarItem(placement: .confirmationAction) { Button("Done") { dismiss() } }
                }
        }
    }
}
