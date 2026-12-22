import Foundation
import simd

/// A condition or two, written as short phrases: "solved>=2", "flag power.off", "!flag x", "read rain", "found van", "available door", "room lobby", "ending".
struct Check: Decodable {
    let words: [String]
    init(from d: Decoder) throws { words = try d.singleValueContainer().decode([String].self) }
}

/// One thing that happens. In the file each step is an object with one verb and its options.
struct Step: Decodable {
    enum Verb: String, CodingKey, CaseIterable {
        case think, find, open, sound, loop, stop, flag, unflag, wait, light, dread, turn, move, hide, show, go, phone, lower, torch, face, card, music, hush, paper, black, scene, lift, drained, picture, building, call, rule
    }
    private struct Key: CodingKey { var stringValue: String; var intValue: Int? { nil }; init?(stringValue: String) { self.stringValue = stringValue }; init?(intValue: Int) { nil } }
    enum Value: Decodable {
        case text(String), number(Float), flag(Bool), numbers([Float])
        init(from d: Decoder) throws {
            let c = try d.singleValueContainer()
            if let v = try? c.decode(Bool.self) { self = .flag(v) }
            else if let v = try? c.decode(Float.self) { self = .number(v) }
            else if let v = try? c.decode([Float].self) { self = .numbers(v) }
            else { self = .text(try c.decode(String.self)) }
        }
    }
    let verb: Verb
    let value: Value
    private let options: [String: Value]

    init(from d: Decoder) throws {
        let c = try d.container(keyedBy: Key.self)
        var all: [String: Value] = [:]
        for k in c.allKeys { all[k.stringValue] = try c.decode(Value.self, forKey: k) }
        guard let v = Verb.allCases.first(where: { all[$0.rawValue] != nil }) else {
            throw DecodingError.dataCorrupted(.init(codingPath: d.codingPath, debugDescription: "No known verb in \(all.keys.sorted())"))
        }
        verb = v
        value = all.removeValue(forKey: v.rawValue)!
        options = all
    }
    var text: String { if case .text(let s) = value { return s }; return "" }
    var number: Float { switch value { case .number(let n): return n; case .flag(let b): return b ? 1 : 0; default: return 0 } }
    func text(_ k: String) -> String? { if case .text(let s)? = options[k] { return s }; return nil }
    func number(_ k: String) -> Float? { switch options[k] { case .number(let n)?: return n; case .flag(let b)?: return b ? 1 : 0; default: return nil } }
    func point(_ k: String) -> V3? { if case .numbers(let n)? = options[k], n.count == 3 { return V3(n[0], n[1], n[2]) }; return nil }
    var names: [String] { Array(options.keys) }
}

struct Rule: Decodable {
    var on: String?                // events only: "enter lobby", "deduced 1", "found van", "near stairdoor", "load kitchen"
    var when: Check?
    var once: String?              // happens a single time, remembered in the save under this name
    var `do`: [Step]
}

struct Pack: Decodable {
    static let engine = 1
    struct RoomInfo: Decodable {
        var sound: String
        var baked: String?                      // the street has its own way of being drawn
        var levels: [Level]?                    // the last that holds wins; anything not named is at 1
        var name: String
        var ahead: [String]?                    // rooms reached some other way than a door, worth having ready
        var beam: Ray?                          // a projector's beam through the air
    }
    /// from: the lens. to: the four corners it spreads to, top left, top right, bottom left, bottom right. layer: the light it belongs to.
    struct Ray: Decodable { let from: V3, to: [V3], start: Float?, color: V3, layer: String }
    struct Level: Decodable { let when: Check?; let set: [String: Float] }
    /// glass: seen through even when shut. near: but only from this close, in metres.
    struct Join: Decodable { let a: String, b: String, door: String?, glass: Bool?, near: Float? }
    struct Lock: Decodable { let until: Check, say: String?, sound: String? }
    struct Start: Decodable { var room: String, spot: String }
    var id: String, title: String, version: String, engine: Int
    var start: Start
    var title3d: Start?                         // what stands behind the title
    var opening: [Start]?                       // what stands behind each line of the introduction
    var rooms: [String: RoomInfo]
    var joins: [Join]
    var locks: [String: Lock]                   // by door use
    var things: [String: [Rule]]                // "room/thing": the first rule that holds is what happens
    var events: [Rule]
    var labels: [String: String]?
    var behind: [String: [String]]              // "room/thing": the doors, drawers and piles that have to be out of the way first
    var hums: [String: String]?                 // what a room calls a sound, and what we call it

    init(url: URL) throws {
        self = try JSONDecoder().decode(Pack.self, from: Data(contentsOf: url.appendingPathComponent("pack.json")))
        guard engine <= Self.engine else { throw PackFault.damaged("This story needs a newer version of the game. It") }
    }
    init(from d: Decoder) throws {
        let c = try d.container(keyedBy: K.self)
        id = try c.decode(String.self, forKey: .id)
        title = try c.decode(String.self, forKey: .title)
        version = try c.decode(String.self, forKey: .version)
        engine = try c.decode(Int.self, forKey: .engine)
        start = try c.decode(Start.self, forKey: .start)
        title3d = try c.decodeIfPresent(Start.self, forKey: .title3d)
        opening = try c.decodeIfPresent([Start].self, forKey: .opening)
        rooms = try c.decode([String: RoomInfo].self, forKey: .rooms)
        joins = try c.decode([Join].self, forKey: .joins)
        locks = try c.decodeIfPresent([String: Lock].self, forKey: .locks) ?? [:]
        things = try c.decode([String: [Rule]].self, forKey: .things)
        events = try c.decode([Rule].self, forKey: .events)
        labels = try c.decodeIfPresent([String: String].self, forKey: .labels)
        behind = try c.decodeIfPresent([String: [String]].self, forKey: .behind) ?? [:]
        hums = try c.decodeIfPresent([String: String].self, forKey: .hums)
    }
    private enum K: String, CodingKey { case id, title, version, engine, start, title3d, opening, rooms, joins, locks, things, events, labels, behind, hums }

    func neighbours(_ r: String) -> [String] { joins.compactMap { $0.a == r ? $0.b : $0.b == r ? $0.a : nil } }
}
