import Combine
import Foundation

/// What the game may want to react to. One stream, in the order things happen.
enum CaseEvent: Equatable {
    /// A record was opened, by hand or by touching the real thing. `first` is true the first time only.
    case opened(String, first: Bool)
    /// Evidence in a room was picked up for the first time and is now filed on the phone.
    case found(String)
    case pinned(String), unpinned(String)
    /// The right two records were connected. `reconstruct` says a hands-on step comes before the reveal.
    case connected(question: Int, reconstruct: Bool)
    case missed(question: Int)
    /// The player has read the reveal and moved on. `chapter` is the one that starts now.
    case deduced(question: Int, chapter: Int)
    /// Records that have just reached the phone.
    case arrived([String])
    case theory(String)
    /// A name was sent with the clock set right.
    case accused(String, right: Bool)
    /// Play this sound: tap, switch, open, close, unlock, page, pin, unpin, connect, message, notify, miss, solve.
    case cue(String)
    /// An evidence recording started or stopped. Quieten everything else while it is true.
    case listening(Bool)
    /// The player put the phone away.
    case lower
    case ended(Int)
    case restarted
}

/// Where the phone was left. Kept here so it is still there when the phone comes back up.
@MainActor final class PhonePlace: ObservableObject {
    enum Screen: Equatable { case locked, home, app(Story.App), search }
    @Published var screen = Screen.locked
    @Published var records = [Story.App: String]()
    @Published var board = false
    /// Arrived while the phone was down and not yet seen on the lock screen.
    @Published var fresh = [String]()
}

@MainActor final class CaseStore: ObservableObject {
    let pack: StoryPack
    var story: Story { pack.story }
    @Published private(set) var state: Casebook
    /// Everything that happens, for the game to stage.
    let events = PassthroughSubject<CaseEvent, Never>()
    let place = PhonePlace()
    /// Set when a save could not be written. Play goes on; it tries again at the next change.
    @Published private(set) var saveError: String?

    let file: URL?
    private var later: DispatchWorkItem?

    /// Opens a pack and its save. One pack is open at a time.
    convenience init(pack: StoryPack) { self.init(pack: pack, file: Self.saveFile(pack.id)) }

    /// `file: nil` keeps the case in memory only, for tests and previews.
    init(pack: StoryPack, file: URL?) {
        self.pack = pack
        self.file = file
        PhoneFiles.pack = pack.url
        state = Self.load(pack, file)
        if state.started, state.revealing == nil { place.screen = .home }
    }

    /// Every pack keeps its own save.
    nonisolated static func saveFile(_ pack: String) -> URL {
        URL.applicationSupportDirectory.appending(path: "Saves/\(pack).json")
    }
    private static func spare(_ file: URL) -> URL { file.deletingPathExtension().appendingPathExtension("backup.json") }

    private static func load(_ pack: StoryPack, _ file: URL?) -> Casebook {
        guard let file else { return Casebook() }
        func read(_ url: URL) -> Casebook {
            guard let data = try? Data(contentsOf: url) else { return Casebook() }
            // A save from another version is replayed against this one. A save from another story is not touched.
            if let owner = (try? JSONDecoder().decode(Owner.self, from: data))?.pack, owner != pack.id { return Casebook() }
            return Casebook.restore(pack.story, data)
        }
        let save = read(file)
        return save.started ? save : read(spare(file))
    }

    private struct Owner: Codable { var pack: String?, packVersion: String? }
    /// The case, with the pack it belongs to written beside it.
    private struct Save: Encodable {
        let owner: Owner, state: Casebook
        func encode(to encoder: Encoder) throws {
            try state.encode(to: encoder)
            try owner.encode(to: encoder)
        }
    }

    // MARK: Asking

    var solved: Int { state.solved }
    var chapter: Int { state.chapter(in: story) }
    var question: Story.Question? { state.question(in: story) }
    /// True once the record has reached the phone. A place should give a thought, not the record, until then.
    func isAvailable(_ id: String) -> Bool { state.isAvailable(id, in: story) }
    func isRead(_ id: String) -> Bool { state.readIds.contains(id) }
    func isPinned(_ id: String) -> Bool { state.pins.contains(id) }
    var available: [Story.Item] { story.items.filter { isAvailable($0.id) } }
    /// Evidence the player still has to walk to before the current question can be answered. Never show these ids or titles.
    var missing: [String] { state.missing(in: story) }
    /// The hints for right now, vaguest first. `state.hints` of them have been given; `send(.hint)` gives the next.
    var guidance: [String] { state.guidance(in: story) }
    /// The last hint given, for "Where next?".
    var hint: String? { state.hints > 0 ? guidance[min(state.hints, guidance.count) - 1] : nil }
    var unread: [Story.Item] { available.filter { !isRead($0.id) } }
    /// All six deductions are made and nobody has been named yet.
    var canAccuse: Bool {
        state.solved == story.questions.count && state.ending == nil && (state.checkpoint?.scene ?? .accuse) == .accuse
    }
    /// All three night shift records have been read.
    var nightShiftFound: Bool { story.nightShift.ids.allSatisfy(isRead) }

    // MARK: Doing

    /// Opens a record from anywhere: marks it read and says so. False, with nothing changed, if it is still locked.
    @discardableResult func open(record id: String) -> Bool {
        guard isAvailable(id) else { return false }
        let first = !isRead(id)
        send(.read(id))
        events.send(.opened(id, first: first))
        return true
    }

    /// Call when the player touches the real thing. Files it in its app, marks it read and says so.
    /// False, with nothing changed, if the story has not got that far: give a thought instead.
    /// Safe to call every time, and for records that were on the phone all along. It does not raise the phone.
    @discardableResult func find(record id: String) -> Bool {
        let new = story.worldFirst.contains(id) && !state.found.contains(id)
        guard new else { return open(record: id) }
        send(.find(id))
        guard state.found.contains(id) else { return false }
        events.send(.found(id))
        events.send(.opened(id, first: true))
        return true
    }

    func togglePin(_ id: String) {
        guard isAvailable(id) else { return }
        let adding = !isPinned(id)
        send(.pin(id))
        cue(adding ? "pin" : "unpin")
        events.send(adding ? .pinned(id) : .unpinned(id))
    }

    func send(_ action: CaseAction) {
        let old = state, new = state.step(story, action)
        guard new != old else { return }
        state = new
        if case .stand = action { saveSoon() } else { save() }
        switch action {
        case .reset:
            place.screen = .locked
            place.records = [:]
            place.board = false
            place.fresh = []
            events.send(.restarted)
        case .check:
            if new.failed { events.send(.missed(question: old.solved)) }
            else { events.send(.connected(question: old.solved, reconstruct: new.reconstructing)) }
        case .continue:
            events.send(.deduced(question: old.solved, chapter: new.chapter(in: story)))
            let ids = arriving(after: old.solved)
            if !ids.isEmpty {
                // The phone lights up on the counter, or in the hand.
                place.fresh = ids
                place.records = [:]
                place.screen = .locked
                cue("notify")
                events.send(.arrived(ids))
            }
        case .theory(let id): events.send(.theory(id))
        case .finish(let index): events.send(.ended(index))
        default: break
        }
    }

    /// What reaches the phone by itself once a question is answered. Things in rooms are not counted.
    func arriving(after question: Int) -> [String] {
        story.items.filter { $0.unlock == question + 1 && isAvailable($0.id, after: question + 1) }.map(\.id)
    }
    private func isAvailable(_ id: String, after solved: Int) -> Bool {
        var s = state
        s.solved = solved
        return s.isAvailable(id, in: story)
    }

    enum Verdict: Equatable { case clockWrong, wrong(String), right }
    /// Sends the file with a name on it. When it is right the save moves on to the confession.
    @discardableResult func accuse(_ id: String) -> Verdict {
        guard canAccuse, story.suspects.contains(id) else { return .clockWrong }
        let adjustment = state.checkpoint?.adjustment ?? 0
        guard adjustment == story.receipt.drift else { cue("miss"); return .clockWrong }
        if id == story.culprit {
            send(.checkpoint(.init(scene: .confession, suspect: id, adjustment: adjustment, frame: 0)))
            cue("solve")
            events.send(.accused(id, right: true))
            return .right
        }
        cue("miss")
        events.send(.accused(id, right: false))
        return .wrong(story.rebuttals[id] ?? "")
    }

    func cue(_ name: String) { events.send(.cue(name)) }

    // MARK: Saving

    /// Writes anything still waiting. Call when the app leaves the foreground.
    func flush() { if later != nil { save() } }

    /// Walking changes the save constantly, so those writes wait and share one.
    private func saveSoon() {
        guard later == nil else { return }
        let work = DispatchWorkItem { [weak self] in self?.save() }
        later = work
        DispatchQueue.main.asyncAfter(deadline: .now() + 3, execute: work)
    }

    private func save() {
        later?.cancel()
        later = nil
        guard let file else { return }
        do {
            guard state.started else {
                // Never bring back an erased story from its spare.
                for url in [Self.spare(file), file] where FileManager.default.fileExists(atPath: url.path) {
                    try FileManager.default.removeItem(at: url)
                }
                saveError = nil
                return
            }
            let data = try JSONEncoder().encode(Save(owner: .init(pack: pack.id, packVersion: pack.version), state: state))
            try FileManager.default.createDirectory(at: file.deletingLastPathComponent(), withIntermediateDirectories: true)
            try data.write(to: file, options: .atomic)
            try data.write(to: Self.spare(file), options: .atomic)
            saveError = nil
        } catch {
            saveError = error.localizedDescription
        }
    }
}

// MARK: - The phone's own clock and battery

extension CaseStore {
    private func now<T>(_ list: [T]) -> T? { list.isEmpty ? nil : list[min(solved, list.count - 1)] }
    /// The night moves with the case, never with the wall clock.
    var phoneClock: String {
        let late = state.ending != nil || state.checkpoint.map { $0.scene != .accuse } ?? false
        return (late ? pack.phone.late : nil) ?? now(pack.phone.clock) ?? story.clock
    }
    /// Somebody's old phone, off its charger.
    var battery: Int { now(pack.phone.battery) ?? 50 }
}
