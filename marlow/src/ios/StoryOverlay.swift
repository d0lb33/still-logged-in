import UIKit

// Mirrors game3d/Slice/SliceViews.swift. Labels and dots never own a touch.
// A finger can start a walk, grab or look even directly over a word.
final class StoryOverlay: UIView {
    private struct Content: Equatable {
        var speaker = "", words = "", caption = "", hint = ""
        var phone = false, torch = false, lit = false, hang = false, replies = false
        var inside = false, driving = false, enter = false
    }
    private var model = Content()
    private let dots = ObjectDots()
    private let speech = UILabel(), note = UILabel(), advice = UILabel(), plate = UIView(), captionPlate = UIView()
    private let phone = RoundButton("iphone.gen1", "Phone", small: true)
    private let torch = RoundButton("flashlight.off.fill", "Torch on", small: true)
    private let lit = RoundButton("flashlight.on.fill", "Torch off", small: true)
    private let hang = RoundButton("phone.down.fill", "Hang up", small: true)
    private let replies = [UIButton(), UIButton(), UIButton()]
    private let shade = UIView()
    var insets = UIEdgeInsets.zero { didSet { if oldValue != insets { setNeedsLayout() } } }
    private var idle: Float = 0
    private var quiet = false

    override init(frame: CGRect) {
        super.init(frame: frame)
        isMultipleTouchEnabled = true
        addSubview(dots)
        for background in [plate, captionPlate] {
            background.backgroundColor = UIColor.black.withAlphaComponent(0.5)
            background.layer.cornerRadius = 8
            background.isUserInteractionEnabled = false
            addSubview(background)
        }
        for label in [speech, note, advice] {
            label.numberOfLines = 0
            label.textAlignment = .center
            label.textColor = CityInk.cream
            label.shadow(radius: 2)
            label.isUserInteractionEnabled = false
            label.adjustsFontForContentSizeCategory = true
            addSubview(label)
        }
        note.font = .preferredFont(forTextStyle: .footnote)
        note.textColor = CityInk.cream.withAlphaComponent(0.85)
        for (key, action) in [(phone, MarlowPhone), (torch, MarlowFlashlight), (lit, MarlowFlashlight), (hang, MarlowHangUp)] {
            key.go = { [weak self] in self?.wake(); MarlowChoose(action) }
            addSubview(key)
        }
        shade.isUserInteractionEnabled = false
        shade.backgroundColor = UIColor.black.withAlphaComponent(0.2)
        shade.layer.cornerRadius = 22
        shade.shadow(radius: 14)
        addSubview(shade)
        for (i, item) in [("Let it go", MarlowLetGo), ("Press", MarlowPress), ("Play it to him", MarlowPlayEvidence)].enumerated() {
            let button = replies[i]
            button.setTitle(item.0, for: .normal)
            button.accessibilityLabel = item.0
            button.titleLabel?.font = .systemFont(ofSize: 17, weight: .semibold)
            button.titleLabel?.adjustsFontSizeToFitWidth = true
            button.titleLabel?.minimumScaleFactor = 0.8
            button.setTitleColor(CityInk.amber, for: .normal)
            button.setTitleColor(CityInk.cream, for: .highlighted)
            button.titleLabel?.shadow(radius: 2)
            button.shadow(radius: 8)
            button.addAction(UIAction { _ in MarlowChoose(item.1) }, for: .touchUpInside)
            addSubview(button)
        }
        for view in subviews { view.isHidden = true }
    }
    required init?(coder: NSCoder) { fatalError() }

    override func hitTest(_ point: CGPoint, with event: UIEvent?) -> UIView? {
        let target = super.hitTest(point, with: event)
        return target === self ? nil : target
    }

    func wake() {
        idle = 0
        fade(false)
    }

    func tick(_ dt: Float) {
        idle += dt
        fade(idle >= 4 && !UIAccessibility.isVoiceOverRunning && !UIAccessibility.isDarkerSystemColorsEnabled)
    }

    private func fade(_ on: Bool) {
        guard on != quiet else { return }
        quiet = on
        UIView.animate(withDuration: UIAccessibility.isReduceMotionEnabled ? 0 : 0.8,
                       delay: 0, options: [.allowUserInteraction, .beginFromCurrentState]) {
            for key in [self.phone, self.torch, self.lit] { key.alpha = on ? 0.4 : 1 }
        }
    }

    func update(_ state: MarlowState, _ data: MarlowDialogue) {
        dots.refresh()
        dots.isHidden = dots.empty
        func copy(_ text: UnsafePointer<CChar>?) -> String { text.map { String(cString: $0) } ?? "" }
        let next = Content(speaker: copy(data.speaker), words: copy(data.words),
                           caption: state.story != 0 || ControlPreferences.captions ? copy(data.caption) : "",
                           hint: copy(data.hint), phone: data.phone != 0, torch: data.flashlight != 0,
                           lit: data.lit != 0, hang: data.hangingUp != 0, replies: data.replies != 0,
                           inside: state.indoors != 0, driving: state.driving != 0,
                           enter: state.canEnter != 0)
        guard next != model else { return }
        let old = model
        model = next
        phone.isHidden = !next.phone || next.hang || next.replies
        torch.isHidden = !next.torch || next.lit
        lit.isHidden = !next.torch || !next.lit
        hang.isHidden = !next.hang
        note.text = next.caption
        for view in [shade] + replies { view.isHidden = !next.replies }
        if next.phone != old.phone || next.torch != old.torch || next.inside != old.inside { wake() }
        if next.replies && !old.replies && !UIAccessibility.isReduceMotionEnabled {
            for view in [shade] + replies { view.alpha = 0 }
            UIView.animate(withDuration: 0.25, delay: 0, options: [.allowUserInteraction, .beginFromCurrentState]) {
                for view in [self.shade] + self.replies { view.alpha = 1 }
            }
        }
        setNeedsLayout()
    }

    override func layoutSubviews() {
        super.layoutSubviews()
        guard bounds.width > 0, bounds.height > 0 else { return }
        dots.frame = bounds
        let area = bounds.inset(by: insets), wide = bounds.width > bounds.height
        let driving = model.driving
        let cornerY = area.maxY - 35 - (model.inside ? 0 : wide ? 150 : 214)
        let right = area.maxX - 43, left = area.minX + 43
        // A square or compact landscape can put the phone on top of Pause.
        let y = max(area.minY + 95, cornerY)
        phone.center = CGPoint(x: right, y: y)
        hang.center = phone.center
        torch.center = CGPoint(x: left, y: y)
        lit.center = torch.center
        let dash = max(0, bounds.width * 0.5 - bounds.height * 0.262 + 8 - insets.right)
        let lane = min(520, area.width - (wide ? bounds.width * 0.36 : 56))
        var center = area.midX
        var edge = area.maxY - (model.inside ? 84 : wide ? 26 : 168)
        if model.replies {
            let leading: CGFloat = wide ? 74 : 0
            let trailing: CGFloat = wide ? dash : 0
            var span = floor(min(372, max(270, area.width - leading - trailing)) / 3) * 3
            center = min(area.maxX - span/2, max(area.minX + leading + span/2, area.midX + (leading - trailing) / 2))
            let y = area.maxY - (wide ? 80 : 226 + (driving ? max(0, 14 - insets.bottom) : 0)) - 56
            // At the wheel they end before the phone's button, as in storyui::answers.
            if driving {
                let key = CGRect(x: bounds.width - max(insets.right, 16) - (wide ? 2 : 0) - 50, y: bounds.height - max(insets.bottom, 14) - (wide ? 4 + 122 : 10 + 128) - 39 - 87, width: 50, height: 50)
                if y < key.maxY, y + 56 > key.minY, center + span/2 > key.minX - 6 {
                    span = min(span, floor((key.minX - 6 - area.minX) / 3) * 3)
                    center = key.minX - 6 - span/2
                }
            }
            shade.frame = CGRect(x: center - span/2, y: y, width: span, height: 56)
            let w = span / 3
            for (i, button) in replies.enumerated() {
                button.frame = CGRect(x: shade.frame.minX + CGFloat(i)*w, y: y, width: w, height: 56)
            }
            edge = y - 6
        } else if driving && !wide {
            edge = min(edge, area.maxY - 245)
        }
        let talking = !model.words.isEmpty
        // At the wheel advice stands at the top: below it are the dials, the buttons and what is said.
        advice.isHidden = !driving || model.hint.isEmpty
        if !advice.isHidden {
            advice.text = model.hint
            advice.font = UIFontMetrics(forTextStyle: .callout).scaledFont(for: .systemFont(ofSize: 16, weight: .medium), maximumPointSize: 24)
            advice.textColor = CityInk.cream.withAlphaComponent(0.92)
            advice.layer.shadowRadius = 5
            let fit = advice.sizeThatFits(CGSize(width: CGFloat(wide ? 330 : 240), height: CGFloat.greatestFiniteMagnitude))
            advice.frame = CGRect(x: bounds.midX - ceil(fit.width)/2, y: area.minY + (wide ? 16 : 70), width: ceil(fit.width), height: ceil(fit.height))
        }
        let words = talking ? model.words : driving ? "" : model.hint
        let line = NSMutableAttributedString()
        if talking && !model.speaker.isEmpty {
            line.append(NSAttributedString(string: model.speaker + "   ", attributes: [
                .font: UIFont.systemFont(ofSize: 13, weight: .bold), .foregroundColor: CityInk.amber]))
        }
        let font = UIFontMetrics(forTextStyle: talking ? .title3 : .callout).scaledFont(
            for: .systemFont(ofSize: talking ? 20 : 16, weight: .medium), maximumPointSize: 24)
        line.append(NSAttributedString(string: words, attributes: [.font: font, .foregroundColor:
            CityInk.cream.withAlphaComponent(talking ? 1 : 0.92)]))
        speech.attributedText = line
        speech.textAlignment = .center
        speech.layer.shadowRadius = talking ? 2 : 5
        speech.isHidden = words.isEmpty
        plate.isHidden = words.isEmpty || !talking
        let available = model.replies ? min(lane, shade.bounds.width) : lane
        func position(_ label: UILabel, _ back: UIView, x: CGFloat, y: CGFloat) {
            guard !label.isHidden else { return }
            let fit = label.sizeThatFits(CGSize(width: max(1, available - 2*x), height: .greatestFiniteMagnitude))
            let width = min(available - 2*x, ceil(fit.width) + 1)
            label.frame = CGRect(x: center - width/2, y: edge - ceil(fit.height) - y, width: width, height: ceil(fit.height))
            back.frame = label.frame.insetBy(dx: -x, dy: -y)
            edge = back.frame.minY - 8
        }
        position(speech, plate, x: 12, y: 6)
        note.isHidden = model.caption.isEmpty
        captionPlate.isHidden = note.isHidden
        position(note, captionPlate, x: 10, y: 4)
        captionPlate.layer.cornerRadius = captionPlate.bounds.height / 2
    }
}
