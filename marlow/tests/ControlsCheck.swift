import CoreMotion
import UIKit

/// Run the production UIKit views offscreen. UIKit handles hit testing and target
/// dispatch. The stub records what reaches the engine across the C boundary.
@main
@MainActor
struct ControlsCheck {
    static func main() {
        UIView.setAnimationsEnabled(false)
        checkPreferences()
        checkStick()
        for (w, h) in [(375, 667), (393, 852), (440, 956), (540, 720)] {
            check(CGSize(width: w, height: h))
            check(CGSize(width: h, height: w))
        }
    }

    private static func checkPreferences() {
        let suite = "com.marlow.controls-test." + UUID().uuidString
        let defaults = UserDefaults(suiteName: suite)!
        defer { defaults.removePersistentDomain(forName: suite) }
        func get(_ key: MarlowOption) -> Float {
            ControlPreferences.read(key, fallback: -1, defaults: defaults)
        }
        defaults.set(Data(#"{"look":1.25,"bright":0.75,"steady":true,"sound":false}"#.utf8), forKey: "settings")
        precondition(get(PrefLook) == 1.25 && get(PrefBrightness) == 0.75 && get(PrefSteady) == 1 && get(PrefSound) == 0)
        defaults.set("Coolest", forKey: "quality")
        precondition(get(PrefPicture) == 3)
        defaults.set(true, forKey: "marlow.ultra")
        precondition(get(PrefPicture) == 0)
        defaults.set(false, forKey: "marlow.ultra")
        precondition(get(PrefPicture) == 2)
        let cases: [(MarlowOption, Float)] = [
            (PrefLook, 1.5), (PrefInvert, 1), (PrefSteady, 0), (PrefTapDoors, 1), (PrefSprint, 1),
            (PrefFeel, 1.25), (PrefMiles, 0), (PrefNorth, 1), (PrefSound, 1), (PrefCaptions, 0),
            (PrefHaptics, 1), (PrefBrightness, 1.25), (PrefStats, 1), (PrefPicture, 0),
            (PrefPicture, 1), (PrefPicture, 2), (PrefPicture, 3), (PrefSteering, 0),
            (PrefSteering, 1), (PrefSteering, 2)
        ]
        for (key, value) in cases {
            ControlPreferences.write(key, value: value, defaults: defaults)
            precondition(get(key) == value)
        }
        precondition(defaults.string(forKey: "city.steering") == "tilt" && defaults.bool(forKey: "city.north"))
        print("Native defaults, legacy settings and all shared menu options OK")
    }

    private static func checkStick() {
        var stick = WalkStick(start: CGPoint(x: 80, y: 200))
        func push(_ points: CGFloat) -> SIMD2<Float> {
            stick.move(to: CGPoint(x: 80, y: 200 - points))
        }
        guard push(9) == .zero, !stick.active,
              push(26) == SIMD2(0, 0.5), stick.active,
              push(52) == SIMD2(0, 1),
              push(120).y > 1, stick.start == CGPoint(x: 80, y: 138),
              push(62) == .zero else {
            print("Walking stick did not match the original dead zone, travel or floating origin")
            exit(1)
        }
        print("Walking stick OK at 9, 26, 52 and 120 points")
    }

    private static func checkDriving(_ controls: FreeRoamControls, require: (Bool, String) -> Void) {
        guard let drive = controls.subviews.compactMap({ $0 as? DriveControls }).first else {
            require(false, "missing driving overlay")
            return
        }
        drive.choices = CityChoices()
        let w = controls.bounds.width, h = controls.bounds.height
        let steering = CGPoint(x: 80, y: h - 48)
        let gas = CGPoint(x: w - 54, y: h - 62)
        let floorGas = CGPoint(x: gas.x, y: gas.y - 32)
        let brake = CGPoint(x: w - 130, y: floorGas.y)
        for p in [steering, gas, brake] {
            require(controls.hitTest(p, with: nil) === drive, "thumb blocked at \(p)")
        }
        // Use two stable identities through the same point handlers as UITouch.
        let fingers = (NSObject(), NSObject())
        defer { withExtendedLifetime(fingers) {} }
        let left = ObjectIdentifier(fingers.0), right = ObjectIdentifier(fingers.1)
        func expect(_ steer: Float, _ throttle: Float, _ stop: Float) {
            // Let the original game's steering and pedal ramps settle.
            for _ in 0..<20 { controls.sample(1 / 60) }
            for (action, value) in [(MarlowSteer, steer), (MarlowThrottle, throttle), (MarlowBrake, stop)] {
                let actual = StubValue(action)
                require(abs(actual - value) < 0.001, "axis \(action.rawValue) yielded \(actual), expected \(value)")
            }
        }
        drive.startFinger(left, at: steering)
        drive.startFinger(right, at: gas)
        expect(0, 0.58, 0)
        drive.moveFinger(left, to: CGPoint(x: steering.x + 74, y: steering.y))
        drive.moveFinger(right, to: floorGas)
        expect(1, 1, 0)
        drive.moveFinger(right, to: brake)
        expect(1, 0, 0.58)
        drive.endFinger(right)
        expect(1, 0, 0)
        drive.endFinger(left)
        expect(0, 0, 0)

        drive.startFinger(left, at: steering)
        drive.moveFinger(left, to: CGPoint(x: steering.x - 74, y: steering.y))
        drive.startFinger(right, at: gas)
        expect(-1, 0.58, 0)
        controls.releaseInputs()
        controls.refresh(MarlowGetState())
        drive.moveFinger(right, to: floorGas)
        expect(0, 0, 0)

        // Two thumbs on the pedals: the last one counts, and the other again when it lifts.
        drive.startFinger(left, at: brake)
        drive.startFinger(right, at: gas)
        expect(0, 0.58, 0)
        drive.endFinger(right)
        expect(0, 0, 0.58)
        drive.endFinger(left)
        expect(0, 0, 0)

        // A finger that lies still on the view still holds it.
        drive.startFinger(left, at: CGPoint(x: w / 2, y: h * 0.3))
        controls.sample(1 / 60)
        require(StubLooking() == 1, "a resting finger does not hold the view")
        drive.endFinger(left)
        controls.sample(1 / 60)
        require(StubLooking() == 0, "the view is still held")

        // Something to watch: the pad steps aside, and comes back for a finger, unless the car may not move.
        var state = MarlowGetState()
        func pedal() -> CGFloat {
            StubSetState(state); controls.refresh(state)
            for _ in 0..<120 { controls.sample(1 / 60) }
            return drive.taken.isEmpty ? -1 : drive.shownPedal
        }
        let usual = pedal()
        state.veil = 1
        require(usual > 0.1 && pedal() < 0.02, "the pad stays over what there is to watch")
        drive.startFinger(left, at: steering)
        require(pedal() > 0.1, "the pad does not come back for a finger")
        state.veil = 2
        require(pedal() < 0.02, "the pad shows though the car may not move")
        drive.endFinger(left)
        state.veil = 0
        require(pedal() > 0.1, "the pad stays away")
        for r in drive.taken { require(controls.bounds.contains(r), "taken lies outside at \(r)") }
    }

    private static func check(_ size: CGSize) {
        let name = "\(Int(size.width))×\(Int(size.height))"
        func require(_ condition: Bool, _ reason: String) {
            if !condition {
                print("Controls check failed on \(name) — \(reason)")
                exit(1)
            }
        }
        var state = MarlowState()
        state.canEnter = 1
        StubSetState(state)
        MarlowClearInput()
        let controls = FreeRoamControls(frame: CGRect(origin: .zero, size: size))
        func update() {
            StubSetState(state)
            controls.refresh(state)
            controls.layoutIfNeeded()
            controls.sample(1 / 60)
        }
        func find(_ label: String, in view: UIView) -> UIControl? {
            if view.isHidden { return nil }
            if let button = view as? UIControl, button.accessibilityLabel == label { return button }
            for child in view.subviews {
                if let found = find(label, in: child) { return found }
            }
            return nil
        }
        func button(_ label: String) -> UIControl {
            guard let view = find(label, in: controls) else {
                print("Controls check failed on \(name) — missing \(label)")
                exit(1)
            }
            let frame = view.convert(view.bounds, to: controls)
            let point = CGPoint(x: frame.midX, y: frame.midY)
            require(controls.bounds.contains(frame), "\(label) outside display at \(frame)")
            require(view.isEnabled && controls.hitTest(point, with: nil) === view,
                    "\(label) cannot receive taps at \(point)")
            return view
        }
        func tap(_ label: String, _ action: MarlowAction) {
            let pad = button(label)
            let before = StubPresses(action)
            pad.sendActions(for: .touchDown)
            pad.sendActions(for: .touchUpInside)
            require(StubPresses(action) == before + 1, "\(label) should send one press")
        }
        func hold(_ label: String, _ action: MarlowAction) {
            let pad = button(label)
            for end in [UIControl.Event.touchUpInside, .touchUpOutside, .touchCancel] {
                pad.sendActions(for: .touchDown)
                controls.sample(1 / 60)
                require(StubValue(action) > 0, "\(label) did not engage")
                pad.sendActions(for: end)
                controls.sample(1 / 60)
                require(StubValue(action) == 0, "\(label) stuck after \(end)")
            }
        }

        update()
        var felt: [Float] = []
        controls.shake = { felt.append($0) }
        let wanted = ControlPreferences.vibration
        ControlPreferences.vibration = true
        StubBump(0.5)
        update(); update()
        require(felt == [0.5], "a bump should be felt once, got \(felt)")
        ControlPreferences.vibration = false
        StubBump(0.5)
        update()
        ControlPreferences.vibration = true
        update()
        require(felt == [0.5], "a bump with vibration off should be dropped, got \(felt)")
        // Ringing and refusing have their own shakes, and one ring is one shake.
        var noticed: [Int32] = []
        controls.notify = { noticed.append($0) }
        state.story = 1
        state.rings += 1
        StubNotice(2)
        update(); update()
        ControlPreferences.vibration = false
        StubNotice(3)
        update()
        ControlPreferences.vibration = true
        update()
        require(noticed == [2] && felt == [0.5], "a ring should be felt once, got \(noticed) and \(felt)")
        state.story = 0
        // Behind the map the car may still have just landed.
        state.mapOpen = 1
        StubBump(0.3)
        update()
        require(felt == [0.5, 0.3], "a bump was lost as the map opened")
        state.mapOpen = 0
        ControlPreferences.vibration = wanted
        update()
        _ = button("Pause")
        hold("Sprint", MarlowRun)
        let enter = button("Get in")
        enter.sendActions(for: .touchDown)
        enter.sendActions(for: .touchCancel)
        require(StubPresses(MarlowEnterExit) == 0, "cancelled tap entered car")

        // The player can step out of reach before the finger lifts.
        enter.sendActions(for: .touchDown)
        state.canEnter = 0
        StubSetState(state)
        enter.sendActions(for: .touchUpInside)
        require(StubPresses(MarlowEnterExit) == 0, "stale tap entered car")
        state.canEnter = 1
        update()
        tap("Get in", MarlowEnterExit)
        state.canEnter = 0
        state.driving = 1
        state.canLeave = 1
        update()
        checkDriving(controls, require: require)
        hold("Horn", MarlowHorn)
        hold("Handbrake", MarlowHandbrake)
        tap("Change the view", MarlowCamera)
        tap("Radio", MarlowRadio)
        let door = button("Get out")
        door.sendActions(for: .touchDown)
        state.canLeave = 0
        StubSetState(state)
        door.sendActions(for: .touchUpInside)
        require(StubPresses(MarlowEnterExit) == 0, "stale tap exited moving car")
        state.canLeave = 1
        update()
        tap("Get out", MarlowEnterExit)

        state.driving = 0
        state.canLeave = 0
        state.canEnter = 1
        update()
        let run = button("Sprint")
        run.sendActions(for: .touchDown)
        run.sendActions(for: .touchDragExit)
        require(StubValue(MarlowRun) == 0, "sprint stuck after sliding off")
        run.sendActions(for: .touchDragEnter)
        require(StubValue(MarlowRun) > 0, "sprint did not resume on sliding back")
        state.mapOpen = 1
        update()
        require(StubValue(MarlowRun) == 0, "sprint stuck on map")
        let center = CGPoint(x: size.width / 2, y: size.height / 2)
        require(controls.hitTest(center, with: nil) == nil, "controls intercept map touches")
        state.mapOpen = 0
        update()
        tap("Get in", MarlowEnterExit)
        state.story = 1
        state.nativeHUD = 1
        state.canEnter = 0
        state.indoors = 1
        StubDialogue(1)
        update()
        let layer = controls.subviews.compactMap { $0 as? StoryOverlay }.first!
        let tall = size.height > size.width
        func checkLayout(_ tag: String) {
            let cutout: CGFloat = size.width == 667 || size.width == 375 ? 0 : 59
            layer.insets = tall ? .init(top: cutout, left: 0, bottom: 34, right: 0)
                                : .init(top: 0, left: cutout, bottom: 21, right: cutout)
            layer.layoutIfNeeded()
            let visible = layer.subviews.filter { !$0.isHidden && ($0 is UIControl || $0 is UILabel) }
            for (i, v) in visible.enumerated() {
                require(layer.bounds.inset(by: layer.insets).contains(v.frame), "outside safe area \(v)")
                for other in visible.dropFirst(i+1) {
                    require(!other.frame.intersects(v.frame), "overlap \(v) and \(other)")
                }
                if let key = v as? UIControl {
                    let point = CGPoint(x: key.frame.midX, y: key.frame.midY)
                    require(key.frame.height >= 44 && key.frame.width >= 44, "small action \(key)")
                    require(controls.hitTest(point, with: nil) === key, "blocked story action \(key)")
                } else if let label = v as? UILabel {
                    let needed = label.sizeThatFits(CGSize(width: label.bounds.width, height: .greatestFiniteMagnitude))
                    require(needed.height <= label.bounds.height + 1, "clipped line \(label)")
                    let p = CGPoint(x: label.frame.midX, y: label.frame.midY)
                    require(layer.hitTest(p, with: nil) == nil, "subtitle blocked a gesture")
                }
            }
            let png = UIGraphicsImageRenderer(size: size).image { context in
                UIColor(white: 0.24, alpha: 1).setFill()
                context.fill(layer.bounds)
                controls.layer.render(in: context.cgContext)
            }
            try! png.pngData()!.write(to: URL(fileURLWithPath: "build/controls-test/\(name)-\(tag).png"))
        }
        func choose(_ name: String, _ action: MarlowStoryAction) {
            button(name).sendActions(for: .touchUpInside)
            require(StubChoice() == Int32(action.rawValue), "wrong story action for \(name)")
        }
        checkLayout("lobby")
        choose("Phone", MarlowPhone)
        choose("Torch on", MarlowFlashlight)
        let dots = layer.subviews.compactMap { $0 as? ObjectDots }.first!
        require(!dots.isHidden && dots.subviews.first?.accessibilityLabel == "Read fire notice", "object dots missing")
        require(controls.hitTest(center, with: nil) === controls, "dot blocked gesture")
        do {        // what is drawn in the picture has its names, also while everything else steps aside
            let root = UIView(frame: controls.bounds), over = FreeRoamControls(frame: controls.bounds)
            root.addSubview(over)
            over.drawn.always = true
            var held = MarlowGetState()
            held.modal = 1
            StubKeys(1)
            over.refresh(held)
            let keys = over.drawn.subviews.filter { !$0.isHidden }
            require(over.isHidden && !over.drawn.isHidden && over.drawn.superview === root, "the drawn keys went with the rest")
            require(keys.map(\.accessibilityLabel) == ["Wind the window down", "Put the phone away"], "names of the drawn keys")
            require(keys[1].accessibilityActivate() && StubPressed() == 1, "a drawn key does nothing")
            require(root.hitTest(CGPoint(x: size.width * 0.9, y: size.height * 0.9), with: nil) !== keys[1], "a drawn key took a touch")
            StubKeys(0)
            over.refresh(held)
            require(over.drawn.subviews.allSatisfy(\.isHidden), "a drawn key stayed")
            func said() -> [UIView] { over.drawn.subviews.filter { !$0.isHidden } }
            func one(_ name: String) -> UIView? { said().first { $0.accessibilityLabel == name } }
            StubPage(1)
            over.refresh(held)
            require(said().map(\.accessibilityLabel) == ["2 of 4 numbers", "Put it away", "Delete"], "words and buttons beside the phone")
            let away = one("Put it away")
            require(one("2 of 4 numbers")?.accessibilityTraits == .staticText && away?.accessibilityTraits == .button && one("Delete")?.accessibilityTraits == [.button, .notEnabled], "traits beside the phone")
            require(away?.accessibilityActivate() == true && StubSpoke() == 1, "a button beside the phone does nothing")
            one("2 of 4 numbers")?.accessibilityElementDidBecomeFocused()
            require(StubListened() == 0, "the page does not hear which line is read")
            StubPage(2)
            over.refresh(held)
            require(one("Put it away") === away && one("Home") != nil, "the reader lost its place on another page")
            require(away?.accessibilityActivate() == true && StubSpoke() == 2, "a button that moved does nothing")
            StubPage(0)
            over.refresh(held)
            require(said().isEmpty, "words of a phone that went away")
        }
        let fingers = (NSObject(), NSObject())
        defer { withExtendedLifetime(fingers) {} }
        let id = ObjectIdentifier(fingers.0), id2 = ObjectIdentifier(fingers.1)
        func point(_ x: CGFloat, _ y: CGFloat) -> CGPoint { CGPoint(x: x * size.width, y: y * size.height) }
        let taps = StubTaps(), released = StubReleased()
        for p in [center, point(0.3, 0.5)] {
            controls.startFinger(id, at: p, time: 1)
            controls.finishFinger(id, at: p, time: 1.2, tap: true)
        }
        require(StubTaps() == taps + 2, "both sides should allow taps")
        controls.startFinger(id, at: point(0.1, 0.6), time: 2)
        controls.moveFinger(id, to: point(0.1, 0.7))
        controls.finishFinger(id, at: point(0.1, 0.7), time: 2.2, tap: true)
        require(abs(StubPull() - 0.1) < 0.001 && StubReleased() == released + 1, "door pull")
        StubHolding(1)
        controls.startFinger(id, at: point(0.1, 0.6), time: 3)
        controls.moveFinger(id, to: point(0.3, 0.6))
        controls.finishFinger(id, at: point(0.3, 0.6), time: 3.2, tap: true)
        require(abs(StubSpin() - 0.2) < 0.001, "held object spin")
        StubHolding(0)
        controls.startFinger(id, at: center, time: 4)
        controls.startFinger(id2, at: point(0.6, 0.5), time: 4)
        controls.moveFinger(id2, to: point(0.7, 0.5))
        require(abs(StubPinch() - 2) < 0.001, "relative pinch")
        controls.finishFinger(id2, at: point(0.7, 0.5), time: 4.2, tap: true)
        controls.finishFinger(id, at: center, time: 4.2, tap: true)
        require(StubPinch() == 0 && StubTaps() == taps + 2, "gesture triggered a tap or zoom stuck")
        button("Pause").sendActions(for: .touchUpInside)
        require(StubChoice() == Int32(MarlowPause.rawValue), "pause unreachable")
        state.paused = 1
        update()
        require(controls.isHidden && controls.hitTest(center, with: nil) == nil, "controls intercepted the shared pause menu")
        state.paused = 0
        state.indoors = 0
        state.driving = 1
        StubDialogue(2)
        update()
        checkLayout("replies")
        choose("Let it go", MarlowLetGo)
        choose("Press", MarlowPress)
        choose("Play it to him", MarlowPlayEvidence)
        checkDriving(controls, require: require)
        state.parkedIntro = 1
        state.canLeave = 1
        StubDialogue(3)
        update()
        checkLayout("parked")
        let exitKey = button("Get out")
        exitKey.sendActions(for: .touchUpInside)
        require(StubPresses(MarlowEnterExit) == 1, "parked exit not connected")
        state.modal = 1
        update()
        require(controls.isHidden, "modal did not dismiss native controls")
        print("UIKit controls and story OK on \(name)")
    }
}

// The command-line Catalyst runner has no motion service. Stand in for a
// device without tilt sensing so UIKit can run without opening an app window.
final class CMMotionManager {
    let isDeviceMotionAvailable = false
    let isDeviceMotionActive = false
    let deviceMotion: CMDeviceMotion? = nil
    var deviceMotionUpdateInterval = 0.0
    func startDeviceMotionUpdates() {}
    func stopDeviceMotionUpdates() {}
}
