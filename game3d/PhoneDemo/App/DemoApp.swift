import AVFoundation
import SwiftUI

/// The phone by itself, over a stand-in for the room. The game replaces all of this.
/// Launch with "-shots DIR" to write pictures of every screen at four sizes and quit, or "-play DIR" to press through the whole story.
@main struct DemoApp: App {
    var body: some Scene {
        WindowGroup {
            if let dir = UserDefaults.standard.string(forKey: "shots") { Color.black.onAppear { Shots.run(to: dir) } }
            else if let dir = UserDefaults.standard.string(forKey: "play") { Color.black.onAppear { Play.run(to: dir) } }
            else { Demo().preferredColorScheme(.dark).statusBarHidden() }
        }
    }
}

struct Demo: View {
    @StateObject private var store = CaseStore(pack: Demo.pack)
    static let pack = try! StoryPack(url: Bundle.main.resourceURL!.appending(path: "packs/marlow"))
    @State private var open: String?
    @State private var up = true
    @Environment(\.scenePhase) private var phase
    var body: some View {
        ZStack {
            Room()
            if up {
                PhoneScreen(store: store, open: $open) { withAnimation(.spring(duration: 0.4)) { up = false } }
                    .transition(.move(edge: .bottom))
            } else {
                VStack(spacing: 18) {
                    PhoneMini(store: store, height: 300)
                    Button("Pick up the phone") { withAnimation(.spring(duration: 0.4)) { up = true } }
                    // Stands in for walking up to things.
                    Button("Find something in the room") {
                        guard let id = store.missing.first, store.find(record: id) else { return }
                        open = id
                        withAnimation { up = true }
                    }
                    .disabled(store.missing.isEmpty)
                    Button("Start over", role: .destructive) { store.send(.reset); store.send(.start) }
                }
                .font(.body.weight(.semibold)).buttonStyle(.bordered)
            }
        }
        .onAppear { store.send(.start); try? AVAudioSession.sharedInstance().setCategory(.playback) }
        .onChange(of: phase) { if $1 != .active { store.flush() } }
        .onReceive(store.events) { print("event", $0) }
    }
}

struct Room: View {
    var body: some View {
        Fill(name: "home", side: 900).blur(radius: 26).overlay(Color.black.opacity(0.72)).ignoresSafeArea()
    }
}
