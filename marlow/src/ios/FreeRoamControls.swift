import simd
import UIKit

// The same floating stick as LensView in game3d/App/Stage.swift. Touch
// distances are UIKit points, independent of the Metal render resolution.
struct WalkStick {
    var start: CGPoint
    private(set) var active = false

    mutating func move(to p: CGPoint) -> SIMD2<Float> {
        var v = SIMD2(Float(p.x - start.x), Float(p.y - start.y))
        let distance = simd_length(v)
        active = active || distance > 9
        if distance > 58 {
            v *= 58 / distance
            start = CGPoint(x: p.x - CGFloat(v.x), y: p.y - CGFloat(v.y))
        }
        return active ? SIMD2(v.x, -v.y) / 52 : .zero
    }
}

@objc(MRFreeRoamControls) final class FreeRoamControls: UIView {
    private let dialogue = StoryOverlay(frame: .zero)
    private let drive = DriveControls(frame: .zero)
    private let enter = MarlowButton(frame: .zero)
    private let sprint = MarlowButton(frame: .zero)
    private let walkCamera = RoundButton("camera.rotate", "Change walking camera")
    private let radio = RoundButton("radio", "Radio")
    private let settings = MarlowButton(frame: .zero)
    private let stats = UILabel()
    private let ring = CAShapeLayer(), knob = CAShapeLayer()
    private var walker: ObjectIdentifier?
    private var stick = WalkStick(start: .zero)
    private var eyes: [ObjectIdentifier: CGPoint] = [:]
    private var state = MarlowState()
    private var needsBegin = true
    private var sprintHeld = false
    private var statsTime: Float = 0
    private var ultra = (UserDefaults.standard.object(forKey: "marlow.ultra") as? Bool) ?? true
    private var cooling = false
    private var showStats = UserDefaults.standard.bool(forKey: "stats")

    override init(frame: CGRect) {
        super.init(frame: frame)
        autoresizingMask = [.flexibleWidth, .flexibleHeight]
        isMultipleTouchEnabled = true
        for (layer, r, alpha) in [(ring, 46.0, 0.10), (knob, 20.0, 0.22)] {
            layer.path = CGPath(ellipseIn: CGRect(x: -r, y: -r, width: 2 * r, height: 2 * r), transform: nil)
            layer.fillColor = CityInk.cream.withAlphaComponent(alpha).cgColor
            layer.opacity = 0
            self.layer.addSublayer(layer)
        }
        for view in [drive, enter, sprint, radio, walkCamera, settings, stats] { addSubview(view) }
        addSubview(dialogue)
        dialogue.onLeave = { [weak self] in self?.changeSeat(entering: false) }
        settings.addAction(UIAction { [weak self] _ in
            if self?.state.story != 0 { MarlowChoose(MarlowPause) }
        }, for: .primaryActionTriggered)
        drive.onCamera = { MarlowInput(MarlowCamera, 1) }
        drive.onHorn = { MarlowInput(MarlowHorn, $0 ? 1 : 0) }
        drive.onMap = { MarlowInput(MarlowMap, 1) }
        drive.onGetOut = { [weak self] in self?.changeSeat(entering: false) }
        walkCamera.go = { MarlowInput(MarlowCamera, 1) }
        radio.go = { MarlowInput(MarlowRadio, 1) }
        enter.caption("Get in", symbol: "car.side", size: 17)
        enter.addAction(UIAction { [weak self] _ in self?.changeSeat(entering: true) }, for: .touchUpInside)
        sprint.caption("Sprint", symbol: "figure.run", size: 15)
        sprint.accessibilityHint = "Hold while moving, or push the left stick all the way."
        sprint.addAction(UIAction { [weak self] _ in self?.setSprint(true) }, for: [.touchDown, .touchDragEnter])
        sprint.addAction(UIAction { [weak self] _ in self?.setSprint(false) },
                         for: [.touchDragExit, .touchUpInside, .touchUpOutside, .touchCancel])
        settings.accessibilityLabel = "Settings"
        settings.setImage(UIImage(systemName: "gearshape.fill"), for: .normal)
        settings.tintColor = CityInk.cream
        settings.showsMenuAsPrimaryAction = true
        settings.addAction(UIAction { _ in MarlowClearInput() }, for: .menuActionTriggered)
        stats.textColor = CityInk.cream
        stats.backgroundColor = UIColor.black.withAlphaComponent(0.64)
        stats.layer.cornerRadius = 7
        stats.clipsToBounds = true
        stats.font = .monospacedDigitSystemFont(ofSize: 12, weight: .medium)
        stats.adjustsFontSizeToFitWidth = true
        stats.minimumScaleFactor = 0.75
        stats.textAlignment = .center
        stats.isHidden = !showStats
        NotificationCenter.default.addObserver(self, selector: #selector(thermalNotice),
            name: ProcessInfo.thermalStateDidChangeNotification, object: nil)
        thermalChange()
        NotificationCenter.default.addObserver(self, selector: #selector(resign), name: UIApplication.willResignActiveNotification, object: nil)
    }

    required init?(coder: NSCoder) { fatalError() }

    private func changeSeat(entering: Bool) {
        let now = MarlowGetState()
        guard now.mapOpen == 0, entering ? now.canEnter != 0 : now.canLeave != 0 else { return }
        MarlowInput(MarlowEnterExit, 1)
        refresh(MarlowGetState())
        UIImpactFeedbackGenerator(style: .light).impactOccurred()
    }

    private func setSprint(_ down: Bool) {
        guard sprintHeld != down, !down || (state.driving == 0 && state.mapOpen == 0) else { return }
        sprintHeld = down
        sprint.isSelected = down
        MarlowInput(MarlowRun, down ? 1 : 0)
    }

    @objc private nonisolated func thermalNotice() {
        DispatchQueue.main.async { [weak self] in self?.thermalChange() }
    }

    private func thermalChange() {
        // Back off at serious. Wait for nominal before raising the resolution,
        // so it doesn't oscillate between levels on a long drive.
        switch ProcessInfo.processInfo.thermalState {
        case .critical, .serious: cooling = true
        case .nominal: cooling = false
        default: break
        }
        MarlowInput(MarlowQuality, ultra && !cooling ? 1 : 0)
        rebuildMenu()
    }

    @objc func toggleGraphics() {
        ultra.toggle()
        UserDefaults.standard.set(ultra, forKey: "marlow.ultra")
        thermalChange()
    }

    private func rebuildMenu() {
        let choices = CityChoices.now
        let steering = CityChoices.Steering.allCases.map { kind in
            UIAction(title: kind.name, attributes: kind == .tilt && !drive.supportsTilt ? .disabled : [],
                     state: kind == choices.steering ? .on : .off) { [weak self] _ in
                UserDefaults.standard.set(kind.rawValue, forKey: CityChoices.steeringKey)
                self?.drive.choices = .now
                self?.rebuildMenu()
            }
        }
        let feel = [0.5, 0.75, 1.0, 1.25, 1.5, 1.8].map { value in
            UIAction(title: "\(value)×", state: Float(value) == choices.feel ? .on : .off) { [weak self] _ in
                UserDefaults.standard.set(value, forKey: CityChoices.feelKey)
                self?.drive.choices = .now
                self?.rebuildMenu()
            }
        }
        let graphics = [false, true].map { high in
            UIAction(title: high ? "Ultra" : "Balanced", state: ultra == high ? .on : .off) { [weak self] _ in
                guard let self else { return }
                ultra = high
                UserDefaults.standard.set(high, forKey: "marlow.ultra")
                thermalChange()
            }
        }
        let show = UIAction(title: "Show measurements", image: UIImage(systemName: "gauge.with.dots.needle.67percent"),
                            state: showStats ? .on : .off) { [weak self] _ in
            guard let self else { return }
            showStats.toggle()
            UserDefaults.standard.set(showStats, forKey: "stats")
            stats.isHidden = !showStats
            statsTime = 0
            rebuildMenu()
        }
        let share = UIAction(title: "Share Metal log", image: UIImage(systemName: "square.and.arrow.up")) { [weak self] _ in
            if let self { MarlowDiagnosticsShare(self.settings) }
        }
        let reset = UIAction(title: state.story != 0 ? "Reload checkpoint" : "Return to the quay", image: UIImage(systemName: "arrow.counterclockwise"),
                             attributes: .destructive) { _ in MarlowInput(MarlowReset, 1) }
        var menu: [UIMenuElement] = []
        if state.story == 0 {
            menu.append(UIAction(title: "Pause", image: UIImage(systemName: "pause.fill")) { _ in MarlowChoose(MarlowPause) })
        }
        settings.menu = UIMenu(children: menu + [
            UIMenu(title: "Steering", options: .singleSelection, children: steering),
            UIMenu(title: "Steering speed", options: .singleSelection, children: feel),
            UIMenu(title: cooling && ultra ? "Graphics · Cooling" : "Graphics", image: UIImage(systemName: "sparkles"),
                   options: .singleSelection, children: graphics),
            UIMenu(options: .displayInline, children: [show, share]),
            UIMenu(options: .displayInline, children: [reset])
        ])
    }

    override func layoutSubviews() {
        super.layoutSubviews()
        let s = safeAreaInsets, wide = bounds.width > bounds.height
        let right = bounds.width - max(s.right, 16) - (wide ? 2 : 0)
        let top = wide ? max(s.top, 14) : max(s.top + 4, 16)
        drive.frame = bounds
        dialogue.frame = bounds
        dialogue.insets = s
        settings.frame = CGRect(x: right - 50, y: top, width: 50, height: 50)
        radio.center = CGPoint(x: right - (wide ? 87 : 25), y: top + (wide ? 25 : 87))
        walkCamera.center = radio.center
        let bottom = bounds.height - s.bottom - 10
        for (button, y) in [(enter, bottom - 64), (sprint, bottom)] {
            let fit = button.sizeThatFits(CGSize(width: 260, height: 90))
            let width = min(bounds.width * 0.53, max(120, fit.width))
            let height = min(56, max(button === enter ? 52 : 50, fit.height))
            button.frame = CGRect(x: bounds.width - s.right - 18 - width, y: y - height, width: width, height: height)
        }
        let statsWidth = min(293, bounds.width - s.left - s.right - 32)
        let statsTop = wide ? top + 60 : top + 125
        stats.frame = CGRect(x: (bounds.width - statsWidth) / 2, y: statsTop, width: statsWidth, height: 24)
    }

    override func safeAreaInsetsDidChange() { super.safeAreaInsetsDidChange(); setNeedsLayout() }

    // Let Sokol handle its illustrated minimap and full-screen map exclusively.
    override func hitTest(_ point: CGPoint, with event: UIEvent?) -> UIView? {
        if MarlowStoryHit(Float(point.x / max(1,bounds.width)), Float(point.y / max(1,bounds.height))) != 0 { return nil }
        guard let hit = super.hitTest(point, with: event) else { return nil }
        if (hit === self || hit === drive) && MarlowOverMinimap(Float(point.x / max(1,bounds.width)),
                                                               Float(point.y / max(1,bounds.height))) != 0 { return nil }
        return hit
    }

    @objc(refresh:) func refresh(_ next: MarlowState) {
        let changed = state.driving != next.driving || state.mapOpen != next.mapOpen || state.modal != next.modal || state.parkedIntro != next.parkedIntro
        let stationChanged = next.station != state.station || changed
        let storyChanged = state.story != next.story
        if next.story != 0 && next.rings > state.rings {
            UINotificationFeedbackGenerator().notificationOccurred(.warning)
        }
        if changed { releaseInputs() }
        state = next
        if storyChanged {
            let story = next.story != 0
            settings.showsMenuAsPrimaryAction = !story
            settings.setImage(UIImage(systemName: story ? "pause.fill" : "gearshape.fill"), for: .normal)
            settings.accessibilityLabel = story ? "Pause" : "Settings"
            settings.accessibilityHint = story ? "Hold for settings" : nil
            rebuildMenu()
        }
        let hide = next.mapOpen != 0 || next.modal != 0
        if isHidden != hide { isHidden = hide }
        guard !isHidden else { return }
        dialogue.isHidden = next.nativeHUD == 0
        if !dialogue.isHidden { dialogue.update(next, MarlowGetDialogue()) }
        let driving = next.driving != 0 && next.parkedIntro == 0
        walkCamera.isHidden = next.driving != 0 || next.indoors != 0
        // The same touch must keep moving the player through the doors.
        if next.indoors != 0 && sprintHeld { setSprint(false) }
        sprint.isHidden = next.driving != 0 || next.indoors != 0
        if needsBegin {
            drive.isHidden = !driving
            radio.isHidden = !driving
            if driving { drive.begin() }
            needsBegin = false
            setNeedsLayout()
        }
        if driving {
            if drive.canLeave != (next.canLeave != 0) || changed { drive.canLeave = next.canLeave != 0 }
            if stationChanged {
                radio.accessibilityValue = next.station == 1 ? "Slack Water" : next.station == 2 ? "After Hours" : "Off"
            }
        }
        let offered = !driving && next.canEnter != 0
        if enter.isHidden == offered {
            if !offered { enter.cancelTracking(with: nil) }
            enter.isHidden = !offered
        }
    }

    @objc(sample:) func sample(_ dt: Float) {
        if showStats {
            statsTime -= dt
            if statsTime <= 0 { statsTime = 0.5; stats.text = MarlowDiagnosticsText() }
        }
        guard !needsBegin, state.mapOpen == 0, state.driving != 0, state.parkedIntro == 0 else { return }
        let wheel = drive.tick(dt, speed: state.speedKmh / 3.6)
        MarlowInput(MarlowSteer, wheel.steer)
        MarlowInput(MarlowThrottle, wheel.throttle)
        MarlowInput(MarlowBrake, wheel.brake)
        MarlowInput(MarlowHandbrake, wheel.handbrake)
        // The bridge takes mouse units, 0.0025 radians per unit.
        MarlowLook(wheel.look.x / 0.0025, -wheel.look.y / 0.0025)
    }

    @objc private func resign() { MarlowClearInput() }

    @objc func releaseInputs() {
        needsBegin = true
        drive.end()
        for control in [enter, sprint, radio] as [UIControl] { control.cancelTracking(with: nil) }
        setSprint(false)
        eyes.removeAll()
        stopWalking()
        for action in [MarlowSteer, MarlowThrottle, MarlowBrake, MarlowHandbrake, MarlowHorn] { MarlowInput(action, 0) }
    }

    private func displayStick(_ p: CGPoint) {
        CATransaction.begin()
        CATransaction.setDisableActions(stick.active || UIAccessibility.isReduceMotionEnabled)
        if stick.active { ring.position = stick.start; knob.position = p }
        ring.opacity = stick.active ? 1 : 0
        knob.opacity = ring.opacity
        CATransaction.commit()
    }

    private func stopWalking() {
        walker = nil
        stick = WalkStick(start: .zero)
        displayStick(.zero)
        MarlowInput(MarlowWalkRight, 0)
        MarlowInput(MarlowWalkForward, 0)
    }

    override func touchesBegan(_ touches: Set<UITouch>, with event: UIEvent?) {
        guard state.driving == 0 || state.parkedIntro != 0, state.mapOpen == 0 else { return }
        for touch in touches {
            let point = touch.location(in: self), id = ObjectIdentifier(touch)
            if state.parkedIntro == 0 && point.x < bounds.width * 0.45 && walker == nil {
                walker = id
                stick = WalkStick(start: point)
            } else { eyes[id] = point }
        }
    }

    override func touchesMoved(_ touches: Set<UITouch>, with event: UIEvent?) {
        for touch in touches {
            let id = ObjectIdentifier(touch), p = touch.location(in: self)
            if id == walker {
                let v = stick.move(to: p)
                MarlowInput(MarlowWalkRight, v.x)
                MarlowInput(MarlowWalkForward, v.y)
                displayStick(p)
            } else if let old = eyes[id] {
                eyes[id] = p
                MarlowLook(Float(p.x - old.x) * 2.24, Float(p.y - old.y) * 2.24)
            }
        }
    }

    private func finish(_ touches: Set<UITouch>) {
        for touch in touches {
            let id = ObjectIdentifier(touch)
            if id == walker { stopWalking() }
            eyes.removeValue(forKey: id)
        }
    }
    override func touchesEnded(_ touches: Set<UITouch>, with event: UIEvent?) { finish(touches) }
    override func touchesCancelled(_ touches: Set<UITouch>, with event: UIEvent?) { finish(touches) }
}
