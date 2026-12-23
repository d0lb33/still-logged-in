import Foundation

// Shared by UIKit and the C++ settings page via AppleControls.mm. Keep each
// setting in its native defaults type, including the original steering strings.
@objc(MRPreferences) final class ControlPreferences: NSObject {
    static var captions = true, miles = true, tapsOnly = false, vibration = true
    static var sprint = false, invert = false
    static var look: Float = 1

    private static func name(_ key: MarlowOption) -> String? {
        switch key {
        case PrefLook: return "marlow.look"
        case PrefInvert: return "marlow.invert"
        case PrefSteady: return "marlow.steady"
        case PrefTapDoors: return "marlow.tapDoors"
        case PrefSprint: return "marlow.sprint"
        case PrefSteering: return CityChoices.steeringKey
        case PrefFeel: return CityChoices.feelKey
        case PrefNorth: return "city.north"
        case PrefMiles: return "city.miles"
        case PrefSound: return "marlow.sound"
        case PrefCaptions: return "marlow.captions"
        case PrefHaptics: return "marlow.haptics"
        case PrefBrightness: return "marlow.bright"
        case PrefPicture: return "marlow.picture"
        case PrefStats: return "stats"
        default: return nil
        }
    }

    // The Swift game saved Game.Settings as JSON and stored the governor
    // mode separately. Early C++ builds instead saved a single Ultra toggle.
    private static func legacy(_ key: MarlowOption, name: String, defaults: UserDefaults) -> NSNumber? {
        if key == PrefPicture {
            if let ultra = defaults.object(forKey: "marlow.ultra") as? Bool { return ultra ? 0 : 2 }
            switch defaults.string(forKey: "quality") {
            case "Automatic": return 0
            case "Sharpest": return 1
            case "Coolest": return 3
            default: return nil
            }
        }
        guard name.hasPrefix("marlow."), let data = defaults.data(forKey: "settings"),
              let settings = try? JSONSerialization.jsonObject(with: data) as? [String: Any] else { return nil }
        return settings[String(name.dropFirst("marlow.".count))] as? NSNumber
    }

    private static let steering = ["slide", "buttons", "tilt"]

    @objc(read:fallback:) static func read(_ raw: UInt32, fallback: Float) -> Float {
        read(MarlowOption(rawValue: raw), fallback: fallback, defaults: .standard)
    }

    static func read(_ key: MarlowOption, fallback: Float, defaults: UserDefaults) -> Float {
        guard let name = name(key) else { return fallback }
        if key == PrefSteering, let value = defaults.string(forKey: name),
           let index = steering.firstIndex(of: value) { return Float(index) }
        guard let stored = defaults.object(forKey: name) as? NSNumber ?? legacy(key, name: name, defaults: defaults),
              stored.floatValue.isFinite else { return fallback }
        return stored.floatValue
    }

    @objc(write:value:) static func write(_ raw: UInt32, value: Float) {
        write(MarlowOption(rawValue: raw), value: value, defaults: .standard)
    }

    static func write(_ key: MarlowOption, value: Float, defaults: UserDefaults) {
        guard value.isFinite, let name = name(key) else { return }
        switch key {
        case PrefSteering:
            guard (0...2).contains(value) else { return }
            defaults.set(steering[Int(value)], forKey: name)
        case PrefPicture:
            guard (0...3).contains(value) else { return }
            defaults.set(Int(value), forKey: name)
        case PrefLook, PrefFeel, PrefBrightness:
            defaults.set(Double(value), forKey: name)
        default:
            defaults.set(value >= 0.5, forKey: name)
        }
    }

    static func refresh() {
        func get(_ key: MarlowOption, _ fallback: Float = 0) -> Float {
            read(key, fallback: fallback, defaults: .standard)
        }
        captions = get(PrefCaptions, 1) != 0
        miles = get(PrefMiles, 1) != 0
        tapsOnly = get(PrefTapDoors) != 0
        vibration = get(PrefHaptics, 1) != 0
        sprint = get(PrefSprint) != 0
        look = min(2, max(0.4, get(PrefLook, 1)))
        invert = get(PrefInvert) != 0
    }
}
