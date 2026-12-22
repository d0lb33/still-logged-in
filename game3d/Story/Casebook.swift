import Foundation

/// Everything the player has done, and the only rules that change it. A faithful port of `src/game/engine.ts`:
/// a value in, a value out, no clocks, no files, no surprises.
struct Casebook: Equatable {
    struct Checkpoint: Codable, Equatable {
        enum Scene: String, Codable { case accuse, confession, ring, call }
        var scene: Scene, suspect: String, adjustment: Int, frame: Int
    }

    var checkpoint: Checkpoint?
    var started = false
    /// A private first impression. "open" explicitly leaves it undecided.
    var theory: String?
    var projected = false
    var reconstructing = false
    var solved = 0
    /// The player's actual evidence, including alternate valid proofs.
    var proofs = [[String]]()
    var readIds = [String]()
    var pins = [String]()
    var selected = [String]()
    var hints = 0
    var failed = false
    /// The deduction has been made but not yet acknowledged.
    var revealing: [String]?
    var ending: Int?

    // The world around the phone. Older saves have none of these.
    /// Durable facts about places, such as "door.front.open".
    var flags = Set<String>()
    var place = ""
    /// Where the player stands and which way they face, in whatever order the game likes.
    var spot = [Float]()
    /// Evidence picked up in the rooms. Only records the pack lists as `worldFirst` are ever in here.
    var found = Set<String>()

    /// One for each deduction, then the accusation, then going home. 1 to 8 for a story with six deductions.
    func chapter(in story: Story) -> Int {
        let n = story.questions.count
        if ending != nil || checkpoint?.scene == .ring || checkpoint?.scene == .call { return n + 2 }
        return min(solved, n) + 1
    }
}

enum CaseAction: Equatable {
    case start, reset, hint, check, `continue`, clear, project, retry, reconstructed
    case pin(String), read(String), select(String)
    case finish(Int)
    case theory(String)
    case checkpoint(Casebook.Checkpoint)
    // The world.
    case flag(String), unflag(String)
    case stand(place: String, spot: [Float])
    /// The real thing was touched. Files a `worldFirst` record on the phone, read.
    case find(String)
}

extension Story {
    var worldFirst: [String] { evidence?.worldFirst ?? [] }
    /// Suspicion is asked for once, half way through the deductions.
    var halfway: Int { questions.count / 2 }
}

extension Story.Question {
    func proves(_ ids: [String]) -> Bool {
        solutions.contains { set in set.count == ids.count && set.allSatisfy(ids.contains) }
    }

    /// Keep only links that fit one proof, even if the player mixed two alternate routes.
    func supporting(_ selected: [String]) -> [String] {
        solutions.map { set in selected.filter(set.contains) }.reduce([]) { $1.count > $0.count ? $1 : $0 }
    }

    /// What to say about a wrong pair, and which half of it was right. Never names later evidence.
    func correction(_ selected: [String], in story: Story) -> (keep: [String], reason: String) {
        let keep = supporting(selected)
        let guide = story.casework.directions[solutions[0][0]]
        let reason = keep.first.flatMap { guide?.found[$0] }
            ?? selected.lazy.compactMap { guide?.distractions[$0] }.first
            ?? guide?.missing ?? story.casework.fallback
        return (keep, reason)
    }
}

extension Casebook {
    /// Unlocked by the story, whether or not anybody has found it yet.
    private func isUnlocked(_ id: String, in story: Story) -> Bool {
        story.items.contains { $0.id == id && $0.unlock <= solved }
    }
    /// On the phone: unlocked, and found first if it is something in a room.
    func isAvailable(_ id: String, in story: Story) -> Bool {
        isUnlocked(id, in: story) && (found.contains(id) || !story.worldFirst.contains(id))
    }

    /// What the player still has to walk to before this question can be answered, by the shortest way through.
    func missing(in story: Story) -> [String] {
        let ways = (question(in: story)?.solutions ?? []).map { $0.filter { !isAvailable($0, in: story) } }
        return ways.min { $0.count < $1.count } ?? []
    }

    /// Hints for now: towards the evidence in the rooms while some is missing, then the story's own about the pair.
    func guidance(in story: Story) -> [String] {
        if let id = missing(in: story).first, let way = story.evidence?.hints?[id], !way.isEmpty { return way }
        return question(in: story)?.hints ?? []
    }

    /// What to say about a wrong pair. If the other half is still out in a room, it adds where to look.
    func correction(in story: Story) -> (keep: [String], reason: String)? {
        guard failed, let q = question(in: story) else { return nil }
        let said = q.correction(selected, in: story)
        guard let id = missing(in: story).first, let way = story.evidence?.hints?[id]?.first else { return said }
        return (said.keep, said.reason + " " + way)
    }

    /// The question being worked on. Nil while a deduction is waiting to be acknowledged, and after the last one.
    func question(in story: Story) -> Story.Question? {
        revealing == nil && story.questions.indices.contains(solved) ? story.questions[solved] : nil
    }

    private static func toggle(_ ids: [String], _ id: String) -> [String] {
        ids.contains(id) ? ids.filter { $0 != id } : ids + [id]
    }

    /// Every way in (the phone, the board, a thing in a room) obeys the same rules.
    func step(_ story: Story, _ action: CaseAction) -> Casebook {
        let finished = !story.questions.indices.contains(solved)
        let active = question(in: story)
        var s = self
        switch action {
        case .reset:
            return Casebook()
        case .start:
            s.started = true
        case .theory(let id):
            guard active != nil, solved == story.halfway, theory == nil, id == "open" || story.suspects.contains(id) else { return self }
            s.theory = id
        case .project:
            s.projected = true
        case .read(let id), .pin(let id):
            guard isAvailable(id, in: story) else { return self }
            if !readIds.contains(id) { s.readIds.append(id) }
            guard case .pin = action else { return s }
            s.pins = Self.toggle(pins, id)
            s.failed = failed && !selected.contains(id)
            s.selected = selected.filter { $0 != id }
        case .select(let id):
            guard let q = active, pins.contains(id) else { return self }
            if failed, !selected.contains(id) {
                s.selected = q.supporting(selected) + [id]
            } else {
                if selected.count >= q.required, !selected.contains(id) { return self }
                s.selected = Self.toggle(selected, id)
            }
            s.failed = false
        case .retry:
            guard let q = active, failed else { return self }
            s.selected = q.supporting(selected)
            s.failed = false
        case .clear:
            guard !selected.isEmpty else { return self }
            s.selected = []
            s.failed = false
        case .hint:
            guard active != nil, hints < guidance(in: story).count else { return self }
            s.hints += 1
        case .check:
            guard let q = active, selected.count == q.required else { return self }
            guard q.proves(selected) else { s.failed = true; return s }
            s.revealing = selected
            s.reconstructing = q.reconstruction != nil
            s.selected = []
            s.hints = 0
            s.failed = false
        case .reconstructed:
            guard reconstructing, revealing != nil else { return self }
            s.reconstructing = false
        case .continue:
            guard let revealing, !reconstructing else { return self }
            s.solved += 1
            s.proofs.append(revealing)
            s.revealing = nil
        case .checkpoint(let v):
            guard finished, revealing == nil, ending == nil, story.suspects.contains(v.suspect),
                  abs(v.adjustment) <= 15, v.frame >= 0, v.scene == .accuse || v.suspect == story.culprit
            else { return self }
            s.checkpoint = v
        case .finish(let index):
            guard finished, revealing == nil, ending == nil, story.endings.indices.contains(index) else { return self }
            s.checkpoint = nil
            s.ending = index
        case .flag(let name):
            s.flags.insert(name)
        case .unflag(let name):
            s.flags.remove(name)
        case .stand(let place, let spot):
            guard spot.allSatisfy(\.isFinite) else { return self }
            s.place = place
            s.spot = spot
        case .find(let id):
            guard isUnlocked(id, in: story) else { return self }
            // Something that was on the phone all along is simply read.
            guard story.worldFirst.contains(id) else { return step(story, .read(id)) }
            let old = missing(in: story)
            s.found.insert(id)
            if !readIds.contains(id) { s.readIds.append(id) }
            // The hints were pointing here. Start again with whatever is next.
            if old != s.missing(in: story) { s.hints = 0 }
        }
        return s
    }
}

// MARK: - Saving

extension Casebook: Codable {
    private enum Key: String, CodingKey {
        case checkpoint, started, theory, projected, reconstructing, solved, proofs, readIds, pins, selected, hints
        case failed, revealing, ending, flags, place, spot, found
    }

    /// Empty answers are written as null, so a save shows every field it knows about.
    func encode(to encoder: Encoder) throws {
        var c = encoder.container(keyedBy: Key.self)
        try c.encode(checkpoint, forKey: .checkpoint)
        try c.encode(started, forKey: .started)
        try c.encode(theory, forKey: .theory)
        try c.encode(projected, forKey: .projected)
        try c.encode(reconstructing, forKey: .reconstructing)
        try c.encode(solved, forKey: .solved)
        try c.encode(proofs, forKey: .proofs)
        try c.encode(readIds, forKey: .readIds)
        try c.encode(pins, forKey: .pins)
        try c.encode(selected, forKey: .selected)
        try c.encode(hints, forKey: .hints)
        try c.encode(failed, forKey: .failed)
        try c.encode(revealing, forKey: .revealing)
        try c.encode(ending, forKey: .ending)
        try c.encode(flags.sorted(), forKey: .flags)
        try c.encode(place, forKey: .place)
        try c.encode(spot, forKey: .spot)
        try c.encode(found.sorted(), forKey: .found)
    }

    /// Reads the raw fields only. Use `restore` to load a save, because it also checks them against the story.
    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: Key.self)
        checkpoint = try c.decodeIfPresent(Checkpoint.self, forKey: .checkpoint)
        started = try c.decodeIfPresent(Bool.self, forKey: .started) ?? false
        theory = try c.decodeIfPresent(String.self, forKey: .theory)
        projected = try c.decodeIfPresent(Bool.self, forKey: .projected) ?? false
        reconstructing = try c.decodeIfPresent(Bool.self, forKey: .reconstructing) ?? false
        solved = try c.decodeIfPresent(Int.self, forKey: .solved) ?? 0
        proofs = try c.decodeIfPresent([[String]].self, forKey: .proofs) ?? []
        readIds = try c.decodeIfPresent([String].self, forKey: .readIds) ?? []
        pins = try c.decodeIfPresent([String].self, forKey: .pins) ?? []
        selected = try c.decodeIfPresent([String].self, forKey: .selected) ?? []
        hints = try c.decodeIfPresent(Int.self, forKey: .hints) ?? 0
        failed = try c.decodeIfPresent(Bool.self, forKey: .failed) ?? false
        revealing = try c.decodeIfPresent([String].self, forKey: .revealing)
        ending = try c.decodeIfPresent(Int.self, forKey: .ending)
        flags = Set(try c.decodeIfPresent([String].self, forKey: .flags) ?? [])
        place = try c.decodeIfPresent(String.self, forKey: .place) ?? ""
        spot = try c.decodeIfPresent([Float].self, forKey: .spot) ?? []
        found = Set(try c.decodeIfPresent([String].self, forKey: .found) ?? [])
    }

    /// Replays only the still-valid chain. A removed clue must never strand the next case, and a damaged field
    /// costs only itself.
    static func restore(_ story: Story, _ data: Data?) -> Casebook {
        guard let data, let save = (try? JSONSerialization.jsonObject(with: data)) as? [String: Any], flag(save["started"])
        else { return Casebook() }

        var state = Casebook()
        state.started = true
        state.projected = flag(save["projected"])
        state.flags = Set((save["flags"] as? [Any] ?? []).compactMap { $0 as? String })
        state.place = save["place"] as? String ?? ""
        if let spot = save["spot"] as? [Any] {
            let numbers = spot.compactMap { number($0).map(Float.init) }
            if numbers.count == spot.count, numbers.allSatisfy(\.isFinite) { state.spot = numbers }
        }

        // Anything read, pinned or proved was in the player's hand, even if that version of the pack kept it elsewhere.
        func ids(_ value: Any?) -> [String] { (value as? [Any] ?? []).compactMap { $0 as? String } }
        let held = ids(save["found"]) + ids(save["readIds"]) + ids(save["pins"]) + (save["proofs"] as? [Any] ?? []).flatMap(ids) + ids(save["revealing"])
        state.found = Set(held).intersection(story.worldFirst)

        func visible(_ value: Any?) -> [String] {
            var out = [String]()
            for case let id as String in value as? [Any] ?? [] where !out.contains(id) && state.isAvailable(id, in: story) {
                out.append(id)
            }
            return out
        }
        for proof in save["proofs"] as? [Any] ?? [] {
            let valid = visible(proof)
            guard story.questions.indices.contains(state.solved), story.questions[state.solved].proves(valid) else { break }
            state.proofs.append(valid)
            state.solved += 1
        }
        if state.solved >= story.halfway, let theory = save["theory"] as? String, theory == "open" || story.suspects.contains(theory) {
            state.theory = theory
        }
        state.found = state.found.filter { state.isUnlocked($0, in: story) }
        state.pins = visible(save["pins"])
        for id in visible(save["readIds"]) + state.pins + state.proofs.flatMap({ $0 }) where !state.readIds.contains(id) {
            state.readIds.append(id)
        }
        for id in state.found.sorted() where !state.readIds.contains(id) { state.readIds.append(id) }
        guard whole(save["solved"]) == state.solved else { return state }

        if story.questions.indices.contains(state.solved) {
            let q = story.questions[state.solved]
            let pending = visible(save["revealing"])
            if q.proves(pending) {
                state.revealing = pending
                state.reconstructing = q.reconstruction != nil && flag(save["reconstructing"])
            } else {
                state.selected = Array(visible(save["selected"]).filter(state.pins.contains).prefix(q.required))
                state.hints = max(0, min(whole(save["hints"]) ?? 0, state.guidance(in: story).count))
                state.failed = flag(save["failed"]) && state.selected.count == q.required && !q.proves(state.selected)
            }
        }
        if number(save["ending"]) != nil {
            return whole(save["ending"]).map { state.step(story, .finish($0)) } ?? state
        }
        if let raw = save["checkpoint"] as? [String: Any],
           let scene = (raw["scene"] as? String).flatMap(Checkpoint.Scene.init), let suspect = raw["suspect"] as? String,
           let adjustment = whole(raw["adjustment"]), let frame = whole(raw["frame"]) {
            return state.step(story, .checkpoint(.init(scene: scene, suspect: suspect, adjustment: adjustment, frame: frame)))
        }
        return state
    }

    private static func isBool(_ v: Any?) -> Bool { (v as? NSNumber).map { CFGetTypeID($0) == CFBooleanGetTypeID() } ?? false }
    private static func flag(_ v: Any?) -> Bool { isBool(v) && (v as? Bool) == true }
    private static func number(_ v: Any?) -> Double? { isBool(v) ? nil : (v as? NSNumber)?.doubleValue }
    private static func whole(_ v: Any?) -> Int? { number(v).flatMap { Int(exactly: $0) } }
}
