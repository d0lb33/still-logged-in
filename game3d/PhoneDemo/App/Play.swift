import SwiftUI

/// Plays the whole phone side of the story by pressing the real buttons, the way VoiceOver would, and says where it got stuck.
/// Launch with "-play DIR". Only touching things in rooms and the staged scenes are done for it.
@MainActor enum Play {
    static var log = [String]()

    static func run(to dir: String) {
        try? FileManager.default.createDirectory(atPath: dir, withIntermediateDirectories: true)
        let scene = UIApplication.shared.connectedScenes.compactMap { $0 as? UIWindowScene }.first!
        Task { @MainActor in
            var failed = 0
            for size in Shots.sizes where UserDefaults.standard.string(forKey: "widths").map({ $0.contains("\(Int(size.w))") }) ?? true {
                let file = URL(fileURLWithPath: dir).appending(path: "save-\(Int(size.w)).json")
                for old in [file, file.deletingPathExtension().appendingPathExtension("backup.json")] { try? FileManager.default.removeItem(at: old) }
                let store = CaseStore(pack: Demo.pack, file: file)
                let (window, host) = Shots.window(size, scene, AnyView(PhoneScreen(store: store)))
                await settle(700)
                do { try await story(store, host.view, shoot: { Shots.save(window, "\(dir)/\($0)-\(Int(size.w)).png") }) }
                catch { failed += 1; Shots.save(window, "\(dir)/stuck-\(Int(size.w)).png"); say("STUCK at \(Int(size.w)): \(error)\n   on screen: \(labels(host.view).prefix(40))") }
                say("\(Int(size.w)): solved \(store.solved), \(store.state.checkpoint?.scene.rawValue ?? "no scene")")
                window.isHidden = true
                window.rootViewController = nil
            }
            try? log.joined(separator: "\n").write(toFile: dir + "/play.txt", atomically: true, encoding: .utf8)
            exit(failed == 0 ? 0 : 1)
        }
    }
    static func say(_ s: String) { log.append(s) }
    static func settle(_ ms: Int = 450) async { try? await Task.sleep(for: .milliseconds(ms)) }

    struct Stuck: Error, CustomStringConvertible { let description: String }

    /// Everything VoiceOver could reach, in order.
    static func elements(_ root: Any) -> [NSObject] {
        guard let node = root as? NSObject else { return [] }
        if let view = node as? UIView, view.isHidden || view.accessibilityElementsHidden { return [] }
        if node.accessibilityElementsHidden { return [] }
        var out = node.isAccessibilityElement ? [node] : []
        if let kids = node.accessibilityElements, !kids.isEmpty { out += kids.flatMap(elements) }
        else {
            let n = node.accessibilityElementCount()
            if n > 0, n != NSNotFound { out += (0..<n).compactMap { node.accessibilityElement(at: $0) }.flatMap(elements) }
            else if let view = node as? UIView { out += view.subviews.flatMap(elements) }
        }
        return out
    }
    static func labels(_ root: UIView) -> [String] { elements(root).compactMap(\.accessibilityLabel) }

    static func press(_ root: UIView, _ label: String, wait: Int = 450) async throws {
        let all = elements(root)
        guard let hit = all.first(where: { $0.accessibilityLabel == label }) ?? all.first(where: { $0.accessibilityLabel?.hasPrefix(label) == true }) else { throw Stuck(description: "nothing called “\(label)”") }
        guard !hit.accessibilityTraits.contains(.notEnabled) else { throw Stuck(description: "“\(label)” is disabled") }
        guard hit.accessibilityActivate() else { throw Stuck(description: "“\(label)” did not respond") }
        say("   " + (hit.accessibilityLabel ?? ""))
        await settle(wait)
    }
    static func gone(_ root: UIView, _ words: String) throws {
        if let leak = labels(root).first(where: { $0.contains(words) }) { throw Stuck(description: "early sight of “\(words)” in “\(leak)”") }
    }

    /// Opens a record by hand from the phone, then pins it.
    static func collect(_ store: CaseStore, _ root: UIView, _ id: String) async throws {
        let item = store.story.item(id)!
        if store.place.board { try await press(root, store.phoneName) }
        if !store.isAvailable(id) {
            // Not a word of it until somebody walks up to it.
            try gone(root, item.title)
            guard store.find(record: id) else { throw Stuck(description: "\(id) cannot be found yet") }
        }
        if store.place.screen == .locked { try await press(root, "Open the phone") }
        if store.place.screen != .home { try await press(root, "Home") }
        try await press(root, item.app.name)
        if let other = store.place.records[item.app], other != id { try await press(root, "Back to") }
        let row = labels(root).first { $0.contains(item.title) && $0.contains(item.time) }
        guard store.place.records[item.app] == id || row != nil else { throw Stuck(description: "\(item.title) is not in \(item.app.name)") }
        if store.place.records[item.app] != id { try await press(root, row!) }
        guard store.place.records[item.app] == id, store.isRead(id) else { throw Stuck(description: "\(item.title) did not open") }
        try await press(root, "Pin to the board")
        guard store.isPinned(id) else { throw Stuck(description: "\(item.title) did not pin") }
    }

    static func story(_ store: CaseStore, _ root: UIView, shoot: (String) -> Void) async throws {
        store.send(.start)
        for item in store.story.items where item.unlock > 0 { try gone(root, item.title) }
        for (n, q) in store.story.questions.enumerated() {
            for id in q.solutions[0] {
                try await collect(store, root, id)
                if n == 0, Clip.exists(id) {
                    Clip.volume = 0
                    try await press(root, "Play recording", wait: 1500)
                    shoot("playing-" + id)
                    try await press(root, "Pause recording")
                }
            }
            try await press(root, "Evidence board")
            if store.state.theory == nil, n == store.story.halfway {
                try await press(root, store.story.person(store.story.suspects[2])!.name)
                shoot("theory")
                try await press(root, "Suspect ")
                guard store.state.theory != nil else { throw Stuck(description: "no theory") }
            }
            if n == 0 { try await press(root, "A hint"); shoot("hint") }
            for id in q.solutions[0] { store.send(.select(id)) }
            await settle()
            try await press(root, "Connect", wait: 700)
            guard store.state.revealing != nil else { throw Stuck(description: "\(q.title) did not connect") }
            switch q.reconstruction {
            case .sync:
                try await press(root, "Lock time")
                guard store.state.reconstructing else { throw Stuck(description: "a wrong time was accepted") }
                for _ in 0..<Demo.pack.phone.sync!.start { try await press(root, "Earlier", wait: 120) }
                shoot("sync-done")
                try await press(root, "Lock time")
            case .access:
                for t in Demo.pack.phone.access!.route.answer { try await press(root, (labels(root).first { $0.contains(t) }) ?? t, wait: 200) }
                try await press(root, "Check route")
                for key in store.story.keys {
                    try await press(root, key.id + " key", wait: 150)
                    try await press(root, "Give the \(key.id) to \(store.story.staff.first { $0.id == key.answer }!.name)", wait: 250)
                }
                await settle()
                shoot("keys-done")
                try await press(root, "Confirm access")
            case .splice:
                let i = store.story.splice.firstIndex { $0.original != nil }!
                let wrong = store.story.splice[(i + 1) % 3], right = store.story.splice[i]
                try await press(root, wrong.speaker + ": " + wrong.words)
                shoot("splice-wrong")
                try await press(root, right.speaker + ": " + right.words, wait: 900)
                shoot("splice-done")
                try await press(root, "Restore recording")
            case .photo:
                for id in Demo.pack.phone.photo!.faces.answer { try await press(root, store.story.faces.first { $0.id == id }!.name, wait: 200) }
                try await press(root, "Compare faces")
                for id in Demo.pack.phone.photo!.frames.answer { try await press(root, "Frame \(id)", wait: 200) }
                shoot("frames-done")
                try await press(root, "Save frames")
            case nil: break
            }
            guard !store.state.reconstructing else { throw Stuck(description: "\(q.title) was not rebuilt") }
            await settle(700)
            try await press(root, "Continue", wait: 700)
            guard store.solved == n + 1 else { throw Stuck(description: "\(q.title) did not count") }
            for item in store.story.items where item.unlock > store.solved { try gone(root, item.title) }
            // The save is good at every step.
            guard CaseStore(pack: Demo.pack, file: store.file).state == store.state else { throw Stuck(description: "the save after \(q.title) differs") }
        }
        if !store.place.board { try await press(root, "Evidence board") }
        try await press(root, "Name the killer")
        shoot("suspects")
        try await press(root, store.story.person(store.story.suspects[0])!.name)
        try await press(root, "Test my case")
        try await press(root, "Accuse ")
        guard store.canAccuse else { throw Stuck(description: "accused with the clock wrong") }
        for _ in 0..<store.story.receipt.drift { try await press(root, "Add a minute", wait: 100) }
        try await press(root, "Accuse ")
        shoot("rebuttal")
        guard store.canAccuse else { throw Stuck(description: "the wrong name was accepted") }
        try await press(root, store.story.person(store.story.culprit)!.first)
        try await press(root, "Accuse ", wait: 700)
        shoot("accused")
        guard store.state.checkpoint?.scene == .confession else { throw Stuck(description: "the right name was refused") }
    }
}
