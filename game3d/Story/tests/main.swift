// The rule tests from src/game/engine.test.ts, story.test.ts and reconstruction.test.ts, against the Swift port.
// Run with Story/tests/run.sh
import Foundation

var checks = 0, failures = 0
func expect(_ ok: @autoclosure () -> Bool, _ what: String = "", line: Int = #line) {
    checks += 1
    if !ok() { failures += 1; print("  FAILED line \(line) \(what)") }
}
func equal<T: Equatable>(_ a: T, _ b: T, _ what: String = "", line: Int = #line) {
    checks += 1
    if a != b { failures += 1; print("  FAILED line \(line) \(what)\n    got      \(a)\n    expected \(b)") }
}
func test(_ name: String, _ body: () throws -> Void) {
    let before = failures
    do { try body() } catch { failures += 1; print("  threw \(error)") }
    print((failures == before ? "ok      " : "FAILED  ") + name)
}

let pack = try StoryPack(url: URL(fileURLWithPath: CommandLine.arguments[1]))
let story = pack.story
let fixture = Story(
    id: "test", title: "", owner: "test", people: [],
    items: ["a", "b", "c", "d"].map { Story.Item(id: $0, app: .mail, title: $0, time: "", unlock: $0 == "d" ? 1 : 0) },
    questions: [
        .init(title: "", prompt: "", hints: ["one", "two"], solutions: [["a", "b"], ["a", "c"]], reveal: ""),
        .init(title: "", prompt: "", hints: [], solutions: [["d"]], reveal: ""),
    ],
    suspects: ["test"], culprit: "test",
    endings: [.init(choice: "one", title: "", paragraphs: []), .init(choice: "two", title: "", paragraphs: [])])

func act(_ s: Casebook, _ actions: CaseAction..., on story: Story = fixture) -> Casebook { actions.reduce(s) { $0.step(story, $1) } }
func reload(_ s: Casebook, _ story: Story = fixture) -> Casebook { .restore(story, try! JSONEncoder().encode(s)) }
func json(_ v: [String: Any]) -> Data { try! JSONSerialization.data(withJSONObject: v) }
let started = act(Casebook(), .start)
let pinned = act(started, .pin("a"), .pin("b"), .pin("c"))
let firstProof = act(pinned, .select("c"), .select("a"), .check)
func item(_ id: String) -> Story.Item { story.item(id)! }

// MARK: engine.test.ts

test("unknown or locked content cannot be read, pinned, selected or used early") {
    for id in ["ghost", "d"] { equal(act(started, .read(id), .pin(id), .select(id)), started) }
    equal(act(started, .select("a"), .continue, .finish(1)), started)
}
test("read receipts repeat safely, unpinning removes a selection, clearing keeps pins") {
    equal(act(pinned, .read("b")), pinned)
    let one = act(pinned, .select("a"), .select("c"), .pin("c"))
    equal(one.selected, ["a"])
    equal(one.readIds, ["a", "b", "c"])
    equal(act(one, .clear).pins, ["a", "b"])
    equal(act(one, .clear).selected, [])
    equal(act(one, .check), one)
}
test("a failed choice can be corrected without losing selections or hints, also after a reload") {
    let attempt = act(pinned, .select("b"), .select("c"), .select("a"), .check)
    equal(attempt.selected, ["b", "c"])
    expect(attempt.failed)
    equal(attempt.solved, 0)
    let helped = act(attempt, .hint, .hint, .hint)
    equal(helped.hints, 2)
    equal(reload(helped), helped)
    let corrected = act(reload(helped), .select("c"), .select("a"), .check)
    equal(corrected.revealing, ["b", "a"])
    equal(corrected.hints, 0)
    expect(!corrected.failed)
}
test("an alternate proof works in reverse and only acknowledgement unlocks what follows") {
    equal(firstProof.revealing, ["c", "a"])
    equal(reload(firstProof), firstProof)
    equal(act(firstProof, .pin("d"), .select("a"), .hint, .check), firstProof)
    let done = act(reload(firstProof), .pin("a"), .continue, .continue)
    equal(done.proofs, [["c", "a"]])
    equal(done.solved, 1)
    equal(reload(done), done)
    expect(act(done, .pin("d")).pins.contains("d"))
}
test("endings are gated, survive a restart and clear on reset") {
    let final = act(firstProof, .continue, .pin("d"), .select("d"), .check)
    equal(act(final, .finish(0)), final)
    let solved = act(final, .continue)
    equal(act(solved, .finish(2)), solved)
    for index in [0, 1] {
        let ended = act(solved, .finish(index))
        equal(ended.ending, index)
        equal(reload(ended), ended)
        equal(act(ended, .finish(1 - index)), ended)
        equal(act(reload(ended), .reset), Casebook())
    }
}
test("damaged or stale saves recover only the playable part of the case") {
    for raw in ["", "invalid", "[]", "null", #"{"started":1}"#, #"{"started":"true"}"#] {
        equal(Casebook.restore(fixture, Data(raw.utf8)), Casebook(), raw)
    }
    equal(Casebook.restore(fixture, nil), Casebook())
    let stale = Casebook.restore(fixture, json([
        "started": true, "solved": 2, "proofs": [["a", "b"], ["removed"]], "selected": ["d"], "readIds": 45,
        "pins": ["d", "d", "removed", 7], "ending": 1, "revealing": ["d"],
    ]))
    equal(stale.solved, 1)
    equal(stale.pins, ["d"])
    equal(stale.selected, [])
    equal(stale.revealing, nil)
    equal(stale.ending, nil)
    equal(act(stale, .select("d"), .check, .continue).solved, 2)
    var early = started
    (early.readIds, early.pins, early.selected) = (["d"], ["d"], ["d"])
    equal(reload(early), started)
}
test("retry keeps the strongest half and a weak link is replaced in one tap") {
    var single = fixture
    single.questions = [.init(title: "", prompt: "", hints: ["one", "two"], solutions: [["a", "b"]], reveal: "")]
    let miss = act(act(pinned, .select("b"), .select("c")), .check, on: single)
    expect(miss.failed)
    equal(act(miss, .retry, on: single).selected, ["b"])
    let corrected = act(miss, .select("a"), on: single)
    equal(corrected.selected, ["b", "a"])
    expect(!corrected.failed)
    equal(act(corrected, .check, on: single).revealing, corrected.selected)
    var none = miss
    none.selected = ["x", "c"]
    equal(act(none, .retry, on: single).selected, [])
}
test("the optional projection survives a reload and clears only on a restart") {
    let shown = act(started, .project)
    expect(shown.projected)
    equal(act(shown, .project), shown)
    expect(reload(shown).projected)
    expect(!act(shown, .reset).projected)
    expect(!Casebook.restore(fixture, json(["started": true])).projected)
}

// MARK: story.test.ts

test("the cast is unambiguous and every record is readable and reachable") {
    let cast = Set(story.people.map(\.id))
    equal(cast.count, story.people.count)
    expect(cast.contains(story.owner))
    expect(story.suspects.contains(story.culprit))
    for id in story.suspects {
        expect(cast.contains(id), id)
        if id != story.culprit { expect(!(story.rebuttals[id] ?? "").isEmpty, id) }
    }
    equal(Set(story.items.map(\.id)).count, story.items.count)
    for item in story.items {
        expect((0...story.questions.count).contains(item.unlock), item.id)
        expect(!(item.body ?? "").isEmpty || item.image != nil || !(item.lines ?? []).isEmpty, item.id)
        expect(!item.short.isEmpty, item.id)
    }
}
test("the last hint names a complete set of evidence as it appears on the phone") {
    for q in story.questions {
        expect(q.solutions.contains { $0.allSatisfy { q.hints.last!.contains(item($0).title) } }, q.title)
    }
}
/// Plays the whole case with one route through question five, reloading after every single action.
func playThrough(_ reloaded: (Casebook) -> Casebook) -> Casebook {
    var state = act(Casebook(), .start, on: story)
    for (index, q) in story.questions.enumerated() {
        equal(state.solved, index)
        equal(state.chapter(in: story), index + 1)
        expect(!q.hints.isEmpty && q.required > 0, q.title)
        let start = state
        for solution in q.solutions {
            equal(solution.count, q.required, q.title)
            equal(Set(solution).count, q.required, q.title)
            state = start
            for id in solution {
                expect(item(id).unlock <= state.solved, q.title + " needs " + id)
                state = act(state, .find(id), on: story)
                if !state.pins.contains(id) { state = act(state, .pin(id), on: story) }
                state = reloaded(state)
            }
            for id in solution.reversed() { state = reloaded(act(state, .select(id), on: story)) }
            state = reloaded(act(state, .check, on: story))
            expect(state.revealing != nil, q.title)
            equal(state.reconstructing, q.reconstruction != nil)
            if q.reconstruction != nil {
                equal(act(state, .continue, on: story), state)
                state = reloaded(act(state, .reconstructed, on: story))
                expect(!state.reconstructing)
            }
            state = reloaded(act(state, .continue, on: story))
            equal(state.solved, index + 1, q.title)
        }
    }
    return state
}
test("every deduction can be made, with every alternate pair, after a reload at each step") {
    let state = playThrough { s in
        let loaded = reload(s, story)
        equal(loaded, s)
        return loaded
    }
    for index in story.endings.indices {
        expect(!story.endings[index].paragraphs.isEmpty)
        equal(reload(act(state, .finish(index), on: story), story).ending, index)
    }
}
test("each highlighted passage is in its record word for word") {
    for q in story.questions {
        equal(Set(q.excerpts!.keys), Set(q.solutions.flatMap { $0 }), q.title)
        for (id, excerpt) in q.excerpts! { expect(item(id).text.contains(excerpt), id + " needs " + excerpt) }
    }
}
test("wrong matches keep the good half and never name the missing one") {
    for q in story.questions {
        for route in q.solutions {
            for id in route {
                let feedback = q.correction(["mom", id], in: story)
                equal(feedback.keep, [id])
                expect(!feedback.reason.contains(item(route.first { $0 != id }!).title))
                expect(!feedback.reason.contains("The evidence leaves a gap"))
            }
        }
    }
    let q = story.questions[0]
    expect(q.correction(["diet", "siblings"], in: story).reason != q.correction(["diet", "show"], in: story).reason)
}
let halfwaySave: [String: Any] = ["started": true, "solved": 3, "proofs": story.questions.prefix(3).map { $0.solutions[0] }, "theory": NSNull()]
test("first impressions work only at halfway and do not change the solution") {
    let start = act(Casebook(), .start, on: story)
    equal(act(start, .theory("kit"), on: story), start)
    let halfway = Casebook.restore(story, json(halfwaySave))
    equal(halfway.solved, 3)
    equal(act(halfway, .theory("maya"), on: story), halfway)
    for id in story.suspects + ["open"] {
        let guess = act(halfway, .theory(id), on: story)
        var expected = halfway
        expected.theory = id
        equal(guess, expected)
        equal(act(guess, .theory("kit"), on: story), guess)
        equal(reload(guess, story), guess)
        equal(act(guess, .reset, on: story).theory, nil)
    }
}
test("the late receipt ties both clocks to the print and brackets the fall only once converted") {
    let r = story.receipt, log = item("jam").body!
    for t in r.exposures { expect(log.contains(t)) }
    expect(log.contains(r.file) && log.contains("Booth " + r.booth) && log.lowercased().contains("session " + r.session))
    equal(r.adjust(r.camera, by: r.drift), r.terminal)
    equal(r.adjust(r.camera, by: -15), "8:53:00")
    let fits = (-15...15).filter { n in
        let times = r.exposures.map { r.adjust($0, by: n) }
        return times[1] < r.fall && times[2] > r.fall
    }
    equal(fits, [r.drift])
}
test("closing the game remembers the draft, the clock and the confession, only after six proofs") {
    let start = Casebook.restore(story, json(["started": true, "solved": 6, "proofs": story.questions.map { $0.solutions[0] }]))
    typealias Point = Casebook.Checkpoint
    let draft = Point(scene: .accuse, suspect: "kit", adjustment: 3, frame: 0)
    func test(_ v: Point) -> Casebook { act(start, .checkpoint(v), on: story) }
    equal(act(Casebook(), .checkpoint(draft), on: story).checkpoint, nil)
    equal(test(Point(scene: .accuse, suspect: "maya", adjustment: 3, frame: 0)), start)
    equal(test(Point(scene: .accuse, suspect: "kit", adjustment: 123, frame: 0)), start)
    equal(test(Point(scene: .confession, suspect: "kit", adjustment: 3, frame: 0)), start)
    for scene in [Point.Scene.accuse, .confession, .ring, .call] {
        let v = scene == .accuse ? draft : Point(scene: scene, suspect: story.culprit, adjustment: 7, frame: scene == .confession ? 2 : 0)
        let state = test(v)
        equal(reload(state, story).checkpoint, v)
        equal(state.chapter(in: story), scene == .ring || scene == .call ? 8 : 7)
        equal(act(state, .finish(0), on: story).checkpoint, nil)
        equal(act(state, .reset, on: story).checkpoint, nil)
    }
}

// MARK: reconstruction.test.ts

test("only one trip spans the fall, and it used the spare left in the office") {
    let report = item("door").body!
    var inside = [String: String](), trips = [[String]]()
    for m in report.matches(of: /(\d:\d\d:\d\d)\s+(IN|OUT)\s+(\d+)\s+([^\n]+)/) {
        let (time, way, pass) = (String(m.1), String(m.2), String(m.3))
        if way == "IN" { expect(inside[pass] == nil); inside[pass] = time }
        else if let from = inside.removeValue(forKey: pass), from < story.receipt.fall, time > story.receipt.fall { trips.append([pass, from, time]) }
    }
    equal(trips, [["24", "9:09:41", "9:14:02"]])
    equal(Array(inside.keys), ["08"])
    expect(item("handover").lines![0].text.contains(/cash office. Number 24/))
    expect(report.contains(/9:16:03\s+Pass 24 returned by Kit Reyes/))
    equal(item("handover").lines!.filter { $0.text.contains(/\b(moon|sun)\b/) }.count, 2)
    equal(Set(story.keys.map(\.answer)).isSubset(of: Set(story.staff.map(\.id))), true)
}
test("each suspect has a readable thread before the halfway question") {
    for id in story.suspects {
        let thread = item(story.leads[id]!.chat)
        equal(thread.app, .messages)
        expect(thread.unlock <= 3)
        expect(thread.lines!.contains { $0.from == id } && thread.lines!.contains { $0.from == story.owner })
    }
}
test("the photo puzzle has four ordered times and gives nothing later away") {
    let q = story.questions.first { $0.reconstruction == .photo }!
    equal(q.solutions, [["print", "jam"]])
    for pair in [["strip", "print"], ["print", "strip"]] {
        let reply = q.correction(pair, in: story)
        equal(reply.keep, ["print"])
        expect(reply.reason.contains("time") && !reply.reason.contains(/9:12|seven minutes|alibi/))
    }
    equal(item("jam").body!.matches(of: /(\d:\d\d:\d\d) PM/).map { String($0.1) }, story.receipt.exposures)
    expect(!q.reveal.contains(/9:12|seven minutes|alibi/))
}

// MARK: New here

test("every locked record is refused at every stage, by every way in") {
    for solved in 0...6 {
        let save = Casebook.restore(story, json(["started": true, "solved": solved, "theory": NSNull(),
                                                 "proofs": story.questions.prefix(solved).map { $0.solutions[0] }]))
        equal(save.solved, solved)
        for item in story.items {
            let waiting = story.worldFirst.contains(item.id) && !save.found.contains(item.id)
            equal(save.isAvailable(item.id, in: story), item.unlock <= solved && !waiting, item.id)
            if item.unlock > solved { equal(act(save, .find(item.id), .read(item.id), .pin(item.id), .select(item.id), on: story), save, item.id) }
        }
    }
}
// MARK: Evidence in the rooms

var roomy = fixture
roomy.evidence = .init(worldFirst: ["b", "d"], hints: ["b": ["a place", "a thing", "plainly"], "d": ["later"]])

test("a deduction cannot be made from unfound evidence") {
    let s = act(started, .read("b"), .pin("b"), .select("b"), on: roomy)
    equal(s, started)
    expect(!s.isAvailable("b", in: roomy))
    let half = act(started, .pin("a"), .pin("b"), .select("a"), .select("b"), .check, on: roomy)
    equal(half.revealing, nil)
    equal(half.pins, ["a"])
    let done = act(half, .find("b"), .pin("b"), .select("b"), .check, on: roomy)
    equal(done.revealing, ["a", "b"])
    // Every question in the story, with everything on the phone but nothing found.
    var state = act(Casebook(), .start, on: story)
    for q in story.questions {
        expect(q.solutions.allSatisfy { !Set($0).isDisjoint(with: story.worldFirst) }, q.title + " can be answered from the phone alone")
        for ids in q.solutions {
            var blind = state
            for id in ids { blind = act(blind, .read(id), .pin(id), .select(id), on: story) }
            equal(act(blind, .check, on: story).revealing, nil, q.title)
        }
        for id in q.solutions[0] { state = act(state, .find(id), .pin(id), .select(id), on: story) }
        state = act(state, .theory("open"), .check, .reconstructed, .continue, on: story)
    }
    equal(state.solved, 6)
}
test("finding something before its time is refused and changes nothing") {
    equal(act(started, .find("d"), on: roomy), started)
    equal(act(started, .find("ghost"), on: roomy), started)
    let early = act(Casebook(), .start, on: story)
    for id in story.worldFirst where item(id).unlock > 0 { equal(act(early, .find(id), on: story), early, id) }
}
test("finding files the record read, once, and works for things that were on the phone all along") {
    let s = act(started, .find("b"), on: roomy)
    equal(s.found, ["b"])
    equal(s.readIds, ["b"])
    equal(s.pins, [])
    expect(s.isAvailable("b", in: roomy))
    equal(act(s, .find("b"), on: roomy), s)
    let phone = act(started, .find("a"), on: roomy)
    equal(phone.found, [])
    equal(phone, act(started, .read("a"), on: roomy))
}
test("what was found is saved, and a pack that moves evidence into a room does not take it back") {
    let s = act(started, .find("b"), .pin("b"), on: roomy)
    equal(reload(s, roomy), s)
    // The same record was on the phone in an older version: the save has it read but not found.
    var old = act(started, .pin("a"), .pin("b"), .select("a"), .select("b"), .check, .continue)
    let raw = try JSONSerialization.jsonObject(with: JSONEncoder().encode(old)) as! [String: Any]
    var older = raw
    older["found"] = nil
    let moved = Casebook.restore(roomy, json(older))
    equal(moved.solved, 1)
    equal(moved.found, ["b"])
    older["found"] = ["d", "a", "ghost", 7]
    old = Casebook.restore(roomy, json(older))
    equal(old.found, ["b", "d"])
    let early = Casebook.restore(roomy, json(["started": true, "found": ["d", "b"], "readIds": ["d"]]))
    equal(early.found, ["b"])
    equal(early.readIds, ["b"])
    equal(Casebook.restore(roomy, json(["started": true, "found": "b", "pins": ["a"]])).pins, ["a"])
}
test("hints lead to the place first, then start again on the pair") {
    equal(started.missing(in: roomy), []) // "a" and "c" are both on the phone.
    var only = roomy
    only.questions[0] = .init(title: "", prompt: "", hints: ["one", "two"], solutions: [["a", "b"]], reveal: "")
    var s = act(started, .hint, on: only)
    equal(s.missing(in: only), ["b"])
    equal(s.guidance(in: only), ["a place", "a thing", "plainly"])
    s = act(s, .hint, .hint, .hint, on: only)
    equal(s.hints, 3)
    equal(reload(s, only).hints, 3)
    s = act(s, .find("b"), on: only)
    equal(s.hints, 0)
    equal(s.guidance(in: only), ["one", "two"])
    let miss = act(started, .pin("a"), .pin("c"), .select("a"), .select("c"), .check, on: only)
    let said = miss.correction(in: only)!
    equal(said.keep, ["a"])
    expect(said.reason.hasSuffix(" a place"))
    expect(!act(miss, .find("b"), on: only).correction(in: only)!.reason.contains("a place"))
}
test("every record in a room has directions, and none gives away a title or a later clue") {
    for id in story.worldFirst {
        let way = story.evidence?.hints?[id] ?? []
        expect(!way.isEmpty, id)
        if story.questions.contains(where: { $0.solutions.joined().contains(id) }) { equal(way.count, 3, id) }
        for line in way {
            for other in story.items where other.title.count > 6 { expect(!line.contains(other.title), id + " names " + other.title) }
            expect(!line.lowercased().contains("ruth"), id)
        }
    }
    equal(Set(story.worldFirst).count, story.worldFirst.count)
}
test("the phone's marks, papers and benches match the records they belong to") {
    let d = pack.phone
    for (id, marks) in d.marks {
        for m in marks { expect(item(id).text.contains(m.words), id + " needs " + m.words) }
        equal(marks.map(\.at), marks.map(\.at).sorted())
        expect(story.waves?[id] != nil, id)
        expect(FileManager.default.fileExists(atPath: pack.url.appending(path: "phone/\(id).mp3").path), id)
    }
    for id in Array(d.paper.keys) + Array(d.shape.keys) + [d.portrait!.record] { expect(story.item(id) != nil, id) }
    for image in Set(story.items.compactMap(\.image) + story.people.compactMap(\.avatar) + [d.wallpaper.image, d.splice!.image, d.photo!.image]) {
        expect(FileManager.default.fileExists(atPath: pack.url.appending(path: "phone/\(image).heic").path), image)
    }
    for t in d.access!.route.answer { expect(item(d.access!.log).body!.contains(t), t) }
    equal(d.access!.keys.errors.count, story.keys.count)
    equal(d.splice!.errors.count, story.splice.count)
    expect(d.photo!.faces.answer.allSatisfy { id in story.faces.contains { $0.id == id } })
    expect(item(d.photo!.frames.told!.record).lines!.contains { $0.text.contains(d.photo!.frames.told!.contains) })
    for q in story.questions {
        switch q.reconstruction {
        case .sync: expect(d.sync != nil)
        case .access: expect(d.access != nil)
        case .splice: expect(d.splice != nil)
        case .photo: expect(d.photo != nil)
        case nil: break
        }
    }
}
test("a pack opens from any folder, keeps its own save, and refuses a bad id or an unknown record") {
    let dir = FileManager.default.temporaryDirectory.appending(path: "pack-\(UUID().uuidString)")
    defer { try? FileManager.default.removeItem(at: dir) }
    try FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
    func put(_ name: String, _ text: String) throws { try Data(text.utf8).write(to: dir.appending(path: name)) }
    func refused() -> Bool { (try? StoryPack(url: dir)) == nil }
    expect(refused())
    try JSONEncoder().encode(fixture).write(to: dir.appending(path: "story.json"))
    let bare = try StoryPack(url: dir)
    equal(bare.id, "test")
    equal(bare.story.worldFirst, [])
    equal(bare.phone.refusal, "Not my conversation.")
    try put("pack.json", #"{"id":"second-story","version":3,"title":"x"}"#)
    equal(try StoryPack(url: dir).id, "second-story")
    equal(try StoryPack(url: dir).version, "3")
    expect(CaseStore.saveFile("second-story") != CaseStore.saveFile(pack.id))
    try put("evidence.json", #"{"worldFirst":["ghost"]}"#)
    expect(refused())
    try put("evidence.json", #"{"worldFirst":["b"]}"#)
    equal(try StoryPack(url: dir).story.worldFirst, ["b"])
    for bad in ["../other", "", "A b"] {
        try put("pack.json", #"{"id":"\#(bad)","version":"1"}"#)
        expect(refused(), bad)
    }
}

test("the world is saved with the case, and older saves load without it") {
    let s = act(started, .flag("door.front.open"), .flag("torch"), .unflag("torch"), .stand(place: "lobby", spot: [1.5, 2, -0.25]))
    equal(s.flags, ["door.front.open"])
    equal(reload(s), s)
    equal(act(s, .stand(place: "x", spot: [.nan])), s)
    let old = Casebook.restore(fixture, json(["started": true, "pins": ["a"]]))
    equal(old.flags, [])
    equal(old.place, "")
    equal(old.spot, [])
    equal(old.pins, ["a"])
    let odd = Casebook.restore(fixture, json(["started": true, "flags": 4, "spot": ["left"], "place": 9, "pins": ["a"]]))
    equal(odd.pins, ["a"])
    equal(odd.spot, [])
}
test("an empty theory is written down, so a new save is never mistaken for a first-release one") {
    let raw = try JSONSerialization.jsonObject(with: JSONEncoder().encode(started)) as! [String: Any]
    expect(raw["theory"] is NSNull)
}

MainActor.assumeIsolated {
    test("the store saves, reloads, refuses early records and reports events in order") {
        let file = FileManager.default.temporaryDirectory.appending(path: "case-\(UUID().uuidString)/case.json")
        defer { try? FileManager.default.removeItem(at: file.deletingLastPathComponent()) }
        var heard = [CaseEvent]()
        let store = CaseStore(pack: pack, file: file)
        let watch = store.events.sink { heard.append($0) }
        store.send(.start)
        expect(!store.open(record: "print"))
        equal(heard, [])
        expect(!store.open(record: "take"))
        expect(store.find(record: "take"))
        store.find(record: "take")
        equal(heard, [.found("take"), .opened("take", first: true), .opened("take", first: false)])
        heard = []
        for id in ["take", "mom"] { store.togglePin(id); store.send(.select(id)) }
        store.send(.check)
        expect(heard.last == .missed(question: 0))
        equal(CaseStore(pack: pack, file: file).state, store.state)
        store.togglePin("ovation")
        store.send(.select("ovation"))
        equal(store.state.selected, ["take", "ovation"])
        heard = []
        store.send(.check)
        store.send(.continue)
        equal(Array(heard.prefix(2)), [.connected(question: 0, reconstruct: false), .deduced(question: 0, chapter: 2)])
        var ids = [String]()
        for case .arrived(let new) in heard { ids = new }
        equal(Set(ids), Set(story.items.filter { $0.unlock == 1 && !story.worldFirst.contains($0.id) }.map(\.id)))
        expect(!ids.contains("van"))
        equal(CaseStore(pack: pack, file: file).state, store.state)
        let written = try! JSONSerialization.jsonObject(with: Data(contentsOf: file)) as! [String: Any]
        equal(written["pack"] as? String, pack.id)
        equal(written["packVersion"] as? String, pack.version)
        // Somebody else's save is left alone.
        var foreign = written
        foreign["pack"] = "another-story"
        let other = file.deletingLastPathComponent().appending(path: "other.json")
        try! json(foreign).write(to: other)
        equal(CaseStore(pack: pack, file: other).state, Casebook())
        // A torn main file falls back to the spare. A restart removes both.
        try! Data("{".utf8).write(to: file)
        equal(CaseStore(pack: pack, file: file).state, store.state)
        store.send(.stand(place: "lobby", spot: [1, 2]))
        store.flush()
        equal(CaseStore(pack: pack, file: file).state.place, "lobby")
        store.send(.reset)
        equal(CaseStore(pack: pack, file: file).state, Casebook())
        _ = watch
    }
    test("naming someone needs the clock first, then the right name") {
        let file = FileManager.default.temporaryDirectory.appending(path: "case-\(UUID().uuidString)/case.json")
        defer { try? FileManager.default.removeItem(at: file.deletingLastPathComponent()) }
        try! FileManager.default.createDirectory(at: file.deletingLastPathComponent(), withIntermediateDirectories: true)
        try! json(["started": true, "solved": 6, "theory": "open", "proofs": story.questions.map { $0.solutions[0] }]).write(to: file)
        let store = CaseStore(pack: pack, file: file)
        expect(store.canAccuse)
        equal(store.accuse("ruth"), .clockWrong)
        store.send(.checkpoint(.init(scene: .accuse, suspect: "sam", adjustment: 7, frame: 0)))
        equal(store.accuse("sam"), .wrong(story.rebuttals["sam"]!))
        equal(store.accuse("kit"), .wrong(story.rebuttals["kit"]!))
        expect(store.canAccuse)
        equal(store.accuse("ruth"), .right)
        equal(store.state.checkpoint?.scene, .confession)
        expect(!store.canAccuse)
        equal(CaseStore(pack: pack, file: file).state, store.state)
    }
}
test("the phone's clock only moves forward") {
    var last = ""
    for solved in 0...6 {
        expect(pack.phone.clock[solved] > last)
        last = pack.phone.clock[solved]
    }
    expect(pack.phone.late! > last)
    equal(pack.phone.clock.count, story.questions.count + 1)
    equal(pack.phone.clock[0], story.clock)
}

print("\n\(checks) checks, \(failures) failed")
exit(failures == 0 ? 0 : 1)
