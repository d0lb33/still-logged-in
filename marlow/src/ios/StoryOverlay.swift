import UIKit

/// One layout for the text and its actions. Only actual buttons consume a touch.
final class StoryOverlay: UIView {
    private struct Content: Equatable {
        var speaker = "", words = "", caption = "", hint = "", prompt = ""
        var phone = false, torch = false, lit = false, call = false, hang = false, replies = false
        var inside = false, driving = false, opening = false, exit = false, enter = false
    }
    private var model = Content()
    private let speech = UILabel(), note = UILabel(), plate = UIView()
    private let phone = RoundButton("iphone.gen1", "Phone", side: 46)
    private let torch = RoundButton("flashlight.off.fill", "Torch on", side: 46)
    private let lit = RoundButton("flashlight.on.fill", "Torch off", side: 46)
    private let call = RoundButton("phone.fill", "Call Maya", side: 46)
    private let hang = RoundButton("phone.down.fill", "Hang up", side: 46)
    private let prompt = MarlowButton(frame: .zero)
    private let replies = [MarlowButton(frame: .zero), MarlowButton(frame: .zero), MarlowButton(frame: .zero)]
    private let leave = MarlowButton(frame: .zero)
    var onLeave: (() -> Void)?
    var insets = UIEdgeInsets.zero { didSet { if oldValue != insets { setNeedsLayout() } } }

    override init(frame: CGRect) {
        super.init(frame: frame)
        isMultipleTouchEnabled = true
        plate.backgroundColor = UIColor.black.withAlphaComponent(0.53)
        plate.layer.cornerRadius = 11
        plate.layer.cornerCurve = .continuous
        plate.isUserInteractionEnabled = false
        addSubview(plate)
        for label in [speech, note] {
            label.numberOfLines = 0
            label.textAlignment = .center
            label.textColor = CityInk.cream
            label.shadowColor = UIColor.black.withAlphaComponent(0.95)
            label.shadowOffset = CGSize(width: 0, height: 1)
            label.isUserInteractionEnabled = false
            addSubview(label)
        }
        note.font = .systemFont(ofSize: 13, weight: .medium)
        for (key, action) in [(phone, MarlowPhone), (torch, MarlowFlashlight), (lit, MarlowFlashlight),
                              (call, MarlowCall), (hang, MarlowHangUp)] {
            key.go = { MarlowChoose(action) }
            key.layer.cornerRadius = 23
            addSubview(key)
        }
        call.fill = UIColor(marlow: MARLOW_POSITIVE)
        hang.fill = UIColor(marlow: MARLOW_NEGATIVE)
        lit.fill = UIColor(red: 0.62, green: 0.36, blue: 0.11, alpha: 1)
        func configure(_ button: UIButton, _ title: String, _ action: @escaping () -> Void) {
            button.setTitle(title, for: .normal)
            button.accessibilityLabel = title
            button.titleLabel?.font = .systemFont(ofSize: 15, weight: .semibold)
            button.titleLabel?.adjustsFontSizeToFitWidth = true
            button.titleLabel?.minimumScaleFactor = 0.8
            button.setTitleColor(CityInk.cream, for: .normal)
            button.setTitleColor(UIColor(marlow: MARLOW_ACCENT), for: .highlighted)
            button.addAction(UIAction { _ in action() }, for: .touchUpInside)
            addSubview(button)
        }
        for (i, item) in [("Let it go", MarlowLetGo), ("Press", MarlowPress), ("Play it to him", MarlowPlayEvidence)].enumerated() {
            configure(replies[i], item.0) { MarlowChoose(item.1) }
        }
        configure(prompt, "") { MarlowChoose(MarlowInteract) }
        configure(leave, "Get out") { [weak self] in self?.onLeave?() }
        leave.caption("Get out", symbol: "figure.walk", size: 15)
        for v in subviews { v.isHidden = true }
    }
    required init?(coder: NSCoder) { fatalError() }

    override func hitTest(_ point: CGPoint, with event: UIEvent?) -> UIView? {
        let target = super.hitTest(point, with: event)
        return target === self ? nil : target
    }

    func update(_ state: MarlowState, _ data: MarlowDialogue) {
        func copy(_ text: UnsafePointer<CChar>?) -> String { text.map { String(cString: $0) } ?? "" }
        let next = Content(speaker: copy(data.speaker), words: copy(data.words), caption: copy(data.caption),
                           hint: copy(data.hint), prompt: copy(data.prompt), phone: data.phone != 0,
                           torch: data.flashlight != 0, lit: data.lit != 0, call: data.call != 0,
                           hang: data.hangingUp != 0, replies: data.replies != 0, inside: state.indoors != 0,
                           driving: state.driving != 0, opening: state.parkedIntro != 0,
                           exit: state.canLeave != 0, enter: state.canEnter != 0)
        guard next != model else { return }
        let old = model
        model = next
        phone.isHidden = !next.phone
        torch.isHidden = !next.torch || next.lit
        lit.isHidden = !next.torch || !next.lit
        call.isHidden = !next.call || next.hang
        hang.isHidden = !next.hang
        leave.isHidden = !next.opening || !next.exit
        prompt.isHidden = next.prompt.isEmpty || next.replies
        if next.prompt != old.prompt { prompt.caption(next.prompt, symbol: "arrow.right", size: 15) }
        note.text = next.caption
        for button in replies { button.isHidden = !next.replies }
        setNeedsLayout()
        if !UIAccessibility.isReduceMotionEnabled {
            let reveal: [UIView] = next.replies && !old.replies ? replies : (old.prompt.isEmpty && !prompt.isHidden ? [prompt] : [])
            for view in reveal {
                view.alpha = 0
                UIView.animate(withDuration: 0.18, delay: 0, options: [.allowUserInteraction, .beginFromCurrentState]) {
                    view.alpha = 1
                }
            }
        }
    }

    override func layoutSubviews() {
        super.layoutSubviews()
        guard bounds.width > 0, bounds.height > 0 else { return }
        let wide = bounds.width > bounds.height
        let left = max(insets.left, 16) + (wide ? 2 : 0)
        let right = bounds.width - max(insets.right, 16) - (wide ? 2 : 0)
        let top = wide ? max(insets.top, 14) : max(insets.top + 4, 16)
        let bottom = bounds.height - max(insets.bottom, 14) - (wide ? 4 : 10)
        let center = (left + right) / 2
        let width = right - left
        let driving = model.driving && !model.opening
        // Slot zero is Pause. Slot one belongs to the camera or the radio outside.
        func slot(_ index: Int) -> CGPoint {
            let step = CGFloat(index) * (index == 1 ? 62 : 60)
            return CGPoint(x: right - 25 - (wide ? step : 0), y: top + 25 + (wide ? 0 : step))
        }
        let first = model.inside || model.opening ? 1 : 2
        phone.center = slot(first)
        torch.center = slot(first + (model.phone ? 1 : 0))
        lit.center = torch.center
        call.center = CGPoint(x: right - 25, y: bottom - (model.inside || model.opening ? 24 : 96))
        hang.center = leave.isHidden ? call.center : CGPoint(x: left + 25, y: bottom - 24)
        leave.frame = CGRect(x: right - 112, y: bottom - 46, width: 112, height: 46)

        // Keep the center of the scene available for looking and investigating.
        // Match the actual driving deck, including the brake and camera above it.
        let lane = min(520, width - (wide && driving ? min(326, width - 280) : wide ? 150 : 12))
        var edge = bottom - (driving ? (wide ? 12 : 198) :
                             model.inside ? (wide ? 10 : 58) :
                             model.opening ? 62 : model.enter ? 134 : (wide ? 62 : 84))
        if model.replies {
            if wide {
                let span = min(lane, 456), gap: CGFloat = 7
                let available = span - 2*gap
                let extra = max(0, (available - 270)/3)
                let widths: [CGFloat] = [88 + extra, 66 + extra, available - 154 - 2*extra]
                edge = bottom - 110
                var x = center - span/2
                for (button, w) in zip(replies, widths) {
                    button.frame = CGRect(x: x, y: edge, width: w, height: 48)
                    x += w + gap
                }
            } else {
                let item = min(218, width)
                edge = bottom - 204 - 156
                for (i, button) in replies.enumerated() {
                    button.frame = CGRect(x: center - item/2, y: edge + CGFloat(i)*54, width: item, height: 48)
                }
            }
            edge -= 10
        } else if !prompt.isHidden {
            let span = min(width - (model.hang || model.call ? 116 : 24), max(126, prompt.intrinsicContentSize.width))
            let y = bottom - 46
            prompt.frame = CGRect(x: center - span/2, y: y, width: span, height: 46)
            edge = y - 10
        }
        let talking = !model.words.isEmpty
        let words = talking ? model.words : (prompt.isHidden ? model.hint : "")
        let named = talking && !model.speaker.isEmpty && model.speaker != "Jules"
        let size: CGFloat = talking ? (wide && lane < 360 ? 16 : 18) : 15
        let font = UIFontMetrics(forTextStyle: .body).scaledFont(for: .systemFont(ofSize: size, weight: .medium),
                                                                  maximumPointSize: size + 3)
        let line = NSMutableAttributedString()
        if named {
            line.append(NSAttributedString(string: model.speaker + "  ", attributes: [
                .font: UIFont.systemFont(ofSize: 13, weight: .bold), .foregroundColor: CityInk.amber]))
        }
        line.append(NSAttributedString(string: words, attributes: [.font: font, .foregroundColor: CityInk.cream]))
        speech.attributedText = line
        speech.textAlignment = .center
        speech.isHidden = words.isEmpty
        plate.isHidden = words.isEmpty
        if !words.isEmpty {
            let fit = speech.sizeThatFits(CGSize(width: lane - 24, height: .greatestFiniteMagnitude))
            let w = min(lane - 24, ceil(fit.width) + 1)
            speech.frame = CGRect(x: center - w/2, y: edge - ceil(fit.height) - 7, width: w, height: ceil(fit.height))
            plate.frame = speech.frame.insetBy(dx: -11, dy: -6)
            plate.backgroundColor = UIColor.black.withAlphaComponent(talking ? 0.55 : 0.36)
            edge = plate.frame.minY - 8
        }
        note.isHidden = model.caption.isEmpty
        if !note.isHidden {
            let h = ceil(note.sizeThatFits(CGSize(width: lane, height: .greatestFiniteMagnitude)).height)
            note.frame = CGRect(x: center - lane/2, y: edge - h, width: lane, height: h)
        }
    }
}
