import SwiftUI

/// Puts each screen in a real window at a phone's size, lets it settle, and saves what it drew.
@MainActor enum Shots {
    struct Shot { let name: String, view: (CaseStore) -> AnyView, solved: Int; var type = DynamicTypeSize.large; var still = false; var prepare: (CaseStore) -> Void = { _ in } }
    struct Size { let w, h: CGFloat; let inset: UIEdgeInsets }
    static let sizes = [
        Size(w: 393, h: 852, inset: .init(top: 59, left: 0, bottom: 34, right: 0)),
        Size(w: 440, h: 956, inset: .init(top: 62, left: 0, bottom: 34, right: 0)),
        Size(w: 375, h: 667, inset: .init(top: 20, left: 0, bottom: 0, right: 0)),
        Size(w: 956, h: 440, inset: .init(top: 0, left: 62, bottom: 21, right: 62)),
    ]

    static func store(_ solved: Int, _ more: (CaseStore) -> Void) -> CaseStore {
        let s = CaseStore(pack: Demo.pack, file: nil)
        s.send(.start)
        for q in s.story.questions.prefix(solved) {
            if s.solved == 3 { s.send(.theory("sam")) }
            for id in q.solutions[0] { s.find(record: id); s.send(.pin(id)); s.send(.select(id)) }
            for a in [CaseAction.check, .reconstructed, .continue] { s.send(a) }
        }
        s.place.board = false
        more(s)
        return s
    }
    static func phone(_ s: CaseStore) -> AnyView { AnyView(PhoneScreen(store: s)) }
    static func shot(_ name: String, _ solved: Int, type: DynamicTypeSize = .large, _ prepare: @escaping (CaseStore) -> Void) -> Shot {
        Shot(name: name, view: phone, solved: solved, type: type, prepare: prepare)
    }
    static func record(_ id: String, _ solved: Int, type: DynamicTypeSize = .large) -> Shot { shot("rec-" + id + (type == .large ? "" : "-big"), solved, type: type) { $0.find(record: id); $0.show(id) } }
    static func app(_ a: Story.App, _ solved: Int) -> Shot { shot("app-" + a.rawValue, solved) { for id in ["mom", "kit", "show"] { $0.send(.read(id)) }; $0.send(.pin("mom")); $0.place.screen = .app(a) } }
    static func pair(_ s: CaseStore, _ ids: [String], _ extra: [String] = []) {
        for id in extra + ids where !s.isPinned(id) { s.find(record: id); s.send(.pin(id)) }
        for id in ids { s.send(.select(id)) }
        s.place.board = true
    }

    static var all: [Shot] {
        [
            shot("lock", 0) { _ in }, shot("lock-new", 1) { $0.place.screen = .locked },
            shot("home", 0) { $0.place.screen = .home }, shot("home-new", 2) { $0.place.screen = .home },
            shot("search", 1) { $0.place.screen = .search },
            app(.messages, 3), app(.mail, 3), app(.notes, 3), app(.photos, 3), app(.feed, 2), app(.audio, 3),
            record("mom", 0), record("handover", 1), record("help", 1), record("sam", 0), record("mom", 0, type: .accessibility1),
            record("door", 2), record("van", 1), record("jam", 4), record("show", 0),
            record("rota", 3), record("walk", 0), record("speech", 4),
            record("cat", 0), record("print", 5), record("bird", 3),
            record("ovation", 0), record("broadcast", 2), record("ruthTape", 4), record("take", 0), record("rain", 1), record("samStrip", 5),
            shot("board-empty", 0) { $0.place.board = true },
            shot("board-one", 0) { pair($0, ["take"], ["mom", "tradition", "diet", "show"]) },
            shot("board-two", 0) { pair($0, ["ovation", "take"], ["mom", "cat", "show", "diet"]) },
            shot("board-wrong", 0) { pair($0, ["take", "show"], ["mom", "ovation", "cat"]); $0.send(.check) },
            shot("board-hint", 1) { pair($0, ["rain"], ["van"]); $0.send(.hint); $0.send(.hint); $0.send(.hint) },
            shot("reveal-1", 0) { pair($0, ["ovation", "take"]); $0.send(.check) },
            shot("reveal-3", 2) { pair($0, ["door", "handover"]); $0.send(.check); $0.send(.reconstructed) },
            shot("reveal-5", 4) { pair($0, ["incident", "rota"]); $0.send(.check) },
            shot("reveal-6", 5) { pair($0, ["print", "jam"]); $0.send(.check); $0.send(.reconstructed) },
            shot("sync", 1) { pair($0, ["rain", "van"]); $0.send(.check) },
            shot("access", 2) { pair($0, ["door", "handover"]); $0.send(.check) },
            Shot(name: "keys", view: { AnyView(PhoneScreen(store: $0).environment(\.startTraced, true)) }, solved: 2) { pair($0, ["door", "handover"]); $0.send(.check) },
            shot("splice", 3) { pair($0, ["broadcast", "five"]); $0.send(.theory("open")); $0.send(.select("broadcast")); $0.send(.select("five")); $0.send(.select("broadcast")); $0.send(.select("five")); $0.send(.check) },
            shot("photo", 5) { pair($0, ["print", "jam"]); $0.send(.check) },
            Shot(name: "flashes", view: { AnyView(PhoneScreen(store: $0).environment(\.startTraced, true)) }, solved: 5) { pair($0, ["print", "jam"]); $0.send(.check) },
            shot("theory", 3) { for id in ["sam", "kit"] { $0.send(.read(id)) }; $0.place.board = true },
            shot("journal", 6) { $0.place.board = true },
            shot("accuse", 6) { $0.send(.checkpoint(.init(scene: .accuse, suspect: "sam", adjustment: 4, frame: 0))); $0.place.board = true },
            Shot(name: "mini", view: { s in AnyView(HStack { PhoneMini(store: s, height: 300); PhoneMini.glass(s).map { Image(decorative: $0, scale: 6) } }) }, solved: 0),
        ]
    }

    /// A real window at a phone's size, with that phone's safe area.
    static func window(_ size: Size, _ scene: UIWindowScene, _ view: AnyView) -> (UIWindow, UIViewController) {
        let window = UIWindow(windowScene: scene)
        window.frame = CGRect(x: 0, y: 0, width: size.w, height: size.h)
        let host = UIHostingController(rootView: ZStack { Room(); view }.environment(\.colorScheme, .dark))
        host.overrideUserInterfaceStyle = .dark
        window.rootViewController = host
        window.isHidden = false
        window.layoutIfNeeded()
        // The Mac window has a title bar of its own. Take it back out.
        let bar = window.safeAreaInsets
        host.additionalSafeAreaInsets = .init(top: size.inset.top - bar.top, left: size.inset.left - bar.left, bottom: size.inset.bottom - bar.bottom, right: size.inset.right - bar.right)
        return (window, host)
    }
    static func save(_ window: UIWindow, _ path: String) {
        let format = UIGraphicsImageRendererFormat()
        format.scale = 2
        let image = UIGraphicsImageRenderer(size: window.bounds.size, format: format).image { _ in window.drawHierarchy(in: window.bounds, afterScreenUpdates: true) }
        try? image.pngData()?.write(to: URL(fileURLWithPath: path))
    }

    static func run(to dir: String) {
        try? FileManager.default.createDirectory(atPath: dir, withIntermediateDirectories: true)
        let only = UserDefaults.standard.string(forKey: "only").map { $0.split(separator: ",").map(String.init) }
        let widths = UserDefaults.standard.string(forKey: "widths").map { $0.split(separator: ",").compactMap { Double($0) } }
        let jobs = sizes.filter { widths?.contains(Double($0.w)) ?? true }.flatMap { size in all.filter { shot in only?.contains { shot.name.hasPrefix($0) } ?? true }.map { ($0, size) } }
        let scene = UIApplication.shared.connectedScenes.compactMap { $0 as? UIWindowScene }.first!
        Task { @MainActor in
            for (shot, size) in jobs {
                let store = store(shot.solved, shot.prepare)
                let (window, _) = window(size, scene, AnyView(shot.view(store).dynamicTypeSize(shot.type)))
                try? await Task.sleep(for: .milliseconds(shot.name.hasPrefix("reveal") ? 1900 : 700))
                save(window, "\(dir)/\(shot.name)-\(Int(size.w)).png")
                window.isHidden = true
                window.rootViewController = nil
            }
            exit(0)
        }
    }
}
