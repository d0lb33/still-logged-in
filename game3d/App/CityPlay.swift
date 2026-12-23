import SwiftUI
import UIKit
import simd

/// The open city on the screen: `Roam` with thumbs, a map and a way back.
@MainActor final class CityPlay: ObservableObject {
    let roam: Roam, hud: CityHud, streets: CityStreets, renderer: Renderer
    @Published var map = false
    @Published var menu = false
    @Published private(set) var door = false                 // at the Marlow, and it opens
    @Published private(set) var onFoot = false
    @Published private(set) var found: CityPlace?            // just reached for the first time
    @Published private(set) var visited: Set<String>
    @Published private(set) var note: String?                // the car was moved: said while it is dark, and a little longer
    private var noteLeft: Float = 0
    @Published private(set) var said: Slice.Subtitle?        // what somebody in the street says
    private var foundLeft: Float = 0, saveIn: Float = 5, quiet = false, told: Bool?
    private let bump: (Float) -> Void
    var held = false                                         // the story's own pause menu is up
    var paused: Bool { map || menu || held }

    init(roam: Roam, renderer: Renderer, onBump: @escaping (Float) -> Void) {
        self.roam = roam
        self.renderer = renderer
        bump = onBump
        streets = CityStreets(roam.plan)
        hud = CityHud(streets: streets)
        roam.begin(Self.saved)
        visited = roam.visited
        roam.onBump = onBump
        roam.onMoved = { [weak self] in self?.note = $0; self?.noteLeft = 4 }
        hud.onMap = { [weak self] in self?.map = true }
        hud.onGetIn = { [weak self] in self?.roam.getIn() }
        hud.drive.onGetOut = { [weak self] in self?.roam.getOut() }
        hud.drive.onCamera = { [weak self] in self?.roam.look() }
        hud.drive.onHorn = { [weak self] on in self?.roam.horn = on }
        hud.guide.onArrive = { [weak self] p in self?.reach(p) }
    }

    private static let file = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0].appendingPathComponent("city.json")
    private static var saved: Data? { UserDefaults.standard.bool(forKey: "newCity") ? nil : try? Data(contentsOf: file) }
    func keep() {
        try? FileManager.default.createDirectory(at: Self.file.deletingLastPathComponent(), withIntermediateDirectories: true)
        try? roam.keep()?.write(to: Self.file, options: .atomic)
    }

    var position: SIMD2<Float> { roam.way == .driving ? SIMD2(roam.car.position.x, roam.car.position.y) : roam.at }
    var heading: Float { roam.way == .driving ? roam.car.yaw : roam.yaw }

    func update(_ dt: Float, _ thumbs: Thumbs, _ settings: Settings) {
        if paused != quiet { quiet = paused; roam.sound?.hush(quiet ? 0.75 : 0); if quiet { roam.horn = false; roam.quietCars(); keep() } }
        guard !paused else { return }
        roam.sky = Weather.Kind(rawValue: UserDefaults.standard.string(forKey: "weather") ?? "")
        roam.options = .init(steady: settings.steady, look: settings.look, bright: settings.bright)
        hud.drive.lookSpeed = settings.look
        hud.drive.invert = settings.invert
        hud.mode = roam.way == .driving ? .driving : .walking
        hud.nearCar = roam.nearCar; hud.reversing = roam.way == .driving && roam.car.reversing
        hud.car = roam.way == .walking ? SIMD2(roam.car.position.x, roam.car.position.y) : nil
        let w = hud.tick(dt, position: position, heading: heading, speed: roam.car.speed)
        roam.hands = .init(steer: w.steer, throttle: w.throttle, brake: w.brake, handbrake: w.handbrake, walk: thumbs.walk, look: roam.way == .driving ? w.look : thumbs.look, holding: w.holding)
        roam.update(dt)
        let words = roam.crowd.talk.now.map { Slice.Subtitle(who: $0.who, text: $0.text) }; if said != words { said = words }
        if onFoot != (roam.way == .walking) { onFoot = roam.way == .walking }
        if door != roam.atTheMarlow { door = roam.atTheMarlow }
        if noteLeft > 0 { noteLeft -= dt; if noteLeft <= 0 { note = nil } }
        if foundLeft > 0 { foundLeft -= dt; if foundLeft <= 0 { found = nil } }
        saveIn -= dt
        guard saveIn < 0 else { return }
        saveIn = 1
        if told != roam.own { told = roam.own; roam.life?.phone?.free = !roam.own && Slice.over }
        for p in CityPlace.all where !visited.contains(p.id) && simd_distance(p.at, position) < 13 { reach(p); break }
        if Int(roam.clock) % 10 == 0 { keep() }
    }
    private func reach(_ p: CityPlace) {
        guard visited.insert(p.id).inserted else { return }
        roam.visited = visited
        found = p
        foundLeft = 5
        keep()
    }
    func go(to p: CityPlace) {
        map = false
        roam.travel(to: p.at)
    }
    /// The car stuck somewhere no car should be, or wrecked: it stands at the kerb again, whole.
    func recover() { menu = false; roam.mend(); roam.travel(to: SIMD2(roam.car.position.x, roam.car.position.y)) }
}

struct CityScreen: View {
    let stage: Stage, game: Game
    @ObservedObject var city: CityPlay
    var story = false                                        // the fifteen minutes are running: only one's own eyes, and doors when it says so
    @Environment(\.accessibilityReduceMotion) private var still
    var body: some View {
        ZStack {
            CityHudView(hud: city.hud).ignoresSafeArea()
            VStack {
                HStack {
                    Spacer()
                    Button { if let s = stage.slice { s.menu = true } else { city.menu = true } } label: {
                        Image(systemName: "pause").font(.system(size: 18, weight: .medium)).foregroundStyle(Ink.cream.opacity(0.92)).frame(width: 50, height: 50).background(.black.opacity(0.38), in: Circle())
                    }
                    .accessibilityLabel("Pause")
                }
                if !city.onFoot, !story, let radio = city.roam.radio { RadioButton(radio: radio, words: game.settings.captions).padding(.top, 8).transition(.opacity) }
                if city.onFoot, !story {
                    HStack {
                        Spacer()
                        Button { city.roam.look() } label: {
                            Image(systemName: "video").font(.system(size: 17, weight: .medium)).foregroundStyle(Ink.cream.opacity(0.92)).frame(width: 50, height: 50).background(.black.opacity(0.38), in: Circle())
                        }
                        .accessibilityLabel("Change the view").accessibilityHint("From behind, or through your own eyes")
                    }
                    .padding(.top, 8).transition(.opacity)
                }
                Spacer()
            }
            .padding(.horizontal, 18).padding(.vertical, 10)
            if let q = city.said, stage.slice == nil { GeometryReader { box in      // with the story about, SliceView.words shows it
                Said(q: q).multilineTextAlignment(.center).frame(maxWidth: 520).padding(.horizontal, 28)
                    .padding(.bottom, city.door ? 92 : box.size.width > box.size.height ? 26 : 168).frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .bottom)
            }.allowsHitTesting(false) }
            if let p = city.found, !story { GeometryReader { box in
                VStack(spacing: 4) {
                    Text(p.name).font(.serif(38, .largeTitle)).foregroundStyle(Ink.cream)
                    Text(p.line).font(.callout).foregroundStyle(Ink.cream.opacity(0.85))
                }
                .multilineTextAlignment(.center).shadow(color: .black, radius: 4).shadow(color: .black.opacity(0.8), radius: 14)
                .frame(maxWidth: 420).padding(.horizontal, 24).padding(.top, box.size.width > min(800, box.size.height * 1.7) ? 18 : 150)   // on a squarer screen it goes under the map, clear of the way ahead
                .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .top).allowsHitTesting(false)
            }.allowsHitTesting(false).transition(.opacity) }
            if let n = city.note { Text(n).font(.system(.callout, weight: .medium)).foregroundStyle(Ink.cream).multilineTextAlignment(.center).shadow(color: .black, radius: 3).shadow(color: .black.opacity(0.8), radius: 10).frame(maxWidth: 260).allowsHitTesting(false).transition(.opacity) }
            if city.door, !stage.doorway.walkable(Entrance.all[0]), stage.slice?.s.beat != .street, stage.slice?.s.beat != .drive, stage.slice?.s.beat != .lookout, stage.slice.map({ $0.s.declined || $0.s.beat == .after }) ?? true {
                Button { stage.enterMarlow() } label: {
                    Text("Go inside").font(.system(.title3, weight: .semibold)).foregroundStyle(Ink.black).padding(.horizontal, 30).frame(minHeight: 54).background(Ink.cream, in: Capsule())
                }
                .frame(maxHeight: .infinity, alignment: .bottom).padding(.bottom, story ? 72 : 24).transition(.opacity)
            }
        }
        .animation(.easeInOut(duration: still ? 0 : 0.5), value: city.found)
        .animation(.easeInOut(duration: still ? 0 : 0.4), value: city.note)
        .animation(.easeInOut(duration: 0.25), value: city.door)
        .fullScreenCover(isPresented: $city.map) {
            CityMap(streets: city.streets, position: city.position, heading: city.heading, visited: city.visited, destination: city.hud.guide.destination,
                    choose: { city.hud.guide.head(for: $0, from: city.position, heading: city.heading); city.map = false }, travel: { city.go(to: $0) }, close: { city.map = false })
                .preferredColorScheme(.dark)
        }
        .sheet(isPresented: $city.menu) { CityPause(stage: stage, game: game, city: city) }
    }
}

struct CityPause: View {
    let stage: Stage, game: Game
    @ObservedObject var city: CityPlay
    @Environment(\.dismiss) private var dismiss
    @State private var settings = false
    @AppStorage("weather") private var sky = ""
    var body: some View {
        NavigationStack {
            List {
                Section {
                    Picker("Weather", selection: $sky) { Text("As it comes").tag(""); ForEach(Weather.Kind.allCases, id: \.rawValue) { Text($0.rawValue).tag($0.rawValue) } }
                        .onChange(of: sky) { _, k in city.roam.sky = Weather.Kind(rawValue: k) }
                } footer: { Text("It changes slowly, as weather does. Dry streets hold the tires better.") }
                Section {
                    Button("Map") { city.menu = false; DispatchQueue.main.asyncAfter(deadline: .now() + 0.6) { city.map = true } }
                    if city.roam.way == .driving { Button("Put the car back on the road") { city.recover() } }
                } footer: { Text("\(city.visited.count) of \(CityPlace.all.count) places found. You can go straight back to any of them from the map.") }
                Section {
                    Button("Settings") { settings = true }
                    Button("Back to the title") { dismiss(); stage.leaveCity() }
                } footer: { Text("Your place in the city is saved as you go.") }
            }
            .navigationTitle(city.hud.guide.road.isEmpty ? "Paused" : city.hud.guide.road).navigationBarTitleDisplayMode(.inline)
            .toolbar { ToolbarItem(placement: .confirmationAction) { Button("Done") { dismiss() } } }
            .navigationDestination(isPresented: $settings) { SettingsForm(stage: stage, game: game) }
        }
        .tint(Ink.amber).presentationDetents([.medium, .large])
    }
}

/// While the city is being fetched.
struct CityWait: View {
    var body: some View {
        VStack(spacing: 18) {
            Text("Out into the rain").font(.serif(40, .largeTitle)).foregroundStyle(Ink.cream)
            ProgressView().tint(Ink.cream)
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity).background(Color.black.ignoresSafeArea())
    }
}
