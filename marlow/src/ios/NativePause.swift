import SwiftUI
import UIKit

enum ControlPreferences {
    static var captions: Bool = true
    static var miles: Bool = true
    static var tapsOnly = false
    static var vibration = true
    static var sprint = false
    static var look: Float = 1
    static var invert = false
    static func refresh() {
        let d = UserDefaults.standard
        captions = d.object(forKey: "marlow.captions") as? Bool ?? true
        miles = d.object(forKey: "city.miles") as? Bool ?? true
        tapsOnly = d.bool(forKey: "marlow.tapDoors")
        vibration = d.object(forKey: "marlow.haptics") as? Bool ?? true
        sprint = d.bool(forKey: "marlow.sprint")
        look = min(2, max(0.4, d.object(forKey: "marlow.look") as? Float ?? 1))
        invert = d.bool(forKey: "marlow.invert")
    }
}

// Native NavigationStack and detents from SlicePause and CityPause. Only
// settings backed by runtime controls appear in this target.
struct NativePause: View {
    let story: Bool, objective: String, tilt: Bool
    let finish: (MarlowStoryAction, MarlowAction?) -> Void
    let share: () -> Void
    @AppStorage("marlow.look") private var look = 1.0
    @AppStorage("marlow.invert") private var invert = false
    @AppStorage("marlow.tapDoors") private var tapDoors = false
    @AppStorage("marlow.sprint") private var sprint = false
    @AppStorage("marlow.captions") private var captions = true
    @AppStorage("marlow.haptics") private var haptics = true
    @AppStorage("marlow.ultra") private var ultra = true
    @AppStorage("stats") private var stats = false
    @AppStorage(CityChoices.steeringKey) private var steering = CityChoices.Steering.slide
    @AppStorage(CityChoices.feelKey) private var feel = 1.0
    @AppStorage("city.miles") private var miles = true

    var body: some View {
        NavigationStack {
            List {
                if story {
                    Section("Now") { Text(objective) }
                } else {
                    Section { Button("Map") { finish(MarlowResume, MarlowMap) } }
                }
                Section {
                    NavigationLink("Settings") { settings }
                    Button("Back to the title") { finish(MarlowTitle,nil) }
                } footer: {
                    if story { Text("Your place is saved as you go.") }
                }
            }
            .navigationTitle("Paused").navigationBarTitleDisplayMode(.inline)
            .toolbar { ToolbarItem(placement: .confirmationAction) { Button("Done") { finish(MarlowResume,nil) } } }
        }
        .tint(Color(uiColor: CityInk.amber))
        .preferredColorScheme(.dark)
    }

    private var settings: some View {
        Form {
            Section("Looking and walking") {
                VStack(alignment: .leading) { Text("Look speed"); Slider(value: $look, in: 0.4...2) { Text("Look speed") } }
                Toggle("Turn up and down the other way", isOn: $invert)
                Toggle("Open doors with a tap only", isOn: $tapDoors)
                Toggle("Sprint button in stories", isOn: $sprint)
            }
            Section {
                Picker("Steering", selection: $steering) {
                    ForEach(CityChoices.Steering.allCases, id: \.self) { mode in
                        Text(mode.name).disabled(mode == .tilt && !tilt)
                    }
                }
                VStack(alignment: .leading) { Text("Steering speed"); Slider(value: $feel, in: 0.5...1.8) { Text("Steering speed") } }
                Picker("Distances", selection: $miles) { Text("Miles").tag(true); Text("Kilometres").tag(false) }
            } header: { Text("Driving") } footer: {
                if steering == .tilt { Text("Hold the phone the way you like as you get in. That is straight ahead.") }
            }
            Section("Sound and touch") {
                Toggle("Captions for sounds", isOn: $captions)
                Toggle("Vibration", isOn: $haptics)
            }
            Section {
                Picker("Picture", selection: $ultra) { Text("Ultra").tag(true); Text("Balanced").tag(false) }
                Toggle("Show measurements", isOn: $stats)
                Button("Share Metal log", action: share)
            } footer: { Text("The picture adjusts automatically when the phone warms up.") }
            Section {
                Button(story ? "Reload checkpoint" : "Return to the quay", role: .destructive) { finish(MarlowResume,MarlowReset) }
            } footer: { Text("Built with Fish Audio") }
        }
        .navigationTitle("Settings").navigationBarTitleDisplayMode(.inline)
    }
}
