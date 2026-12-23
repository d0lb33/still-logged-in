import Foundation
import simd

/// What the wheels and the feet are on.
enum Surface: UInt8, Codable { case tar, paint, setts, slab, grass, boards, metal, water }

/// The solid city, as cars, traffic and people feel it. Metres, Z up, +Y north. Safe to call hundreds of times a frame.
protocol Ground: AnyObject {
    /// Height of what a wheel would stand on at this place. Kerbs are real steps.
    func height(_ p: SIMD2<Float>) -> Float
    func normal(_ p: SIMD2<Float>) -> SIMD3<Float>
    func surface(_ p: SIMD2<Float>) -> Surface
    /// Distance to the nearest solid thing at bumper height (walls, posts, parked cars, the edge of the quay), never more than `reach`, and the way out of it. 0 when inside something.
    func clear(_ p: SIMD2<Float>) -> (distance: Float, away: SIMD2<Float>)
    var reach: Float { get }
    /// The same for metal that is being pressed into it: inside something the distance goes on below 0, and the way out is still the nearest one.
    func wall(_ p: SIMD2<Float>) -> (distance: Float, away: SIMD2<Float>)
    /// How thick the bushes are here, 0 to 1: one goes through them, and they hold one back a little (city/plants.py).
    func leaves(_ p: SIMD2<Float>) -> Float
}
extension Ground { func leaves(_ p: SIMD2<Float>) -> Float { 0 }; func wall(_ p: SIMD2<Float>) -> (distance: Float, away: SIMD2<Float>) { clear(p) } }

/// The plan, as city/plan.py writes it into the pack (city.json).
struct CityPlan: Decodable {
    /// A lamp far up that can be seen from everywhere. every: seconds; a "turn" is a lighthouse's round, a "blink" the red lamps on a mast.
    struct Beacon: Decodable { var at: SIMD3<Float>, color: SIMD3<Float>, size: Float, every: Float, kind: String, phase: Float }
    var beacons: [Beacon]?
    struct Shape: Decodable { var poly: [SIMD2<Float>], holes: [[SIMD2<Float>]] }
    struct Road: Decodable { var label: String, width: Float, lanes: Int, speed: Float, line: [SIMD2<Float>] }
    struct Node: Decodable { var at: SIMD2<Float>, roads: [String], signals: Bool }
    /// A stretch between two crossroads. points run from a to b. lanes: how many each way; 0 means one narrow lane both ways share.
    struct Edge: Decodable { var road: String, a: Int, b: Int, width: Float, lanes: Int, speed: Float, points: [SIMD3<Float>] }
    struct Lamp: Decodable { var at: SIMD3<Float>, yaw: Float, road: String, kind: String }
    struct Block: Decodable { var name: String, label: String, poly: [SIMD2<Float>], holes: [[SIMD2<Float>]], box: [Float], lot: [Shape] }
    /// A painted stop line: metres along the road's line, and the way the traffic that must stop there is going (1 with the line, -1 against it).
    struct Stop: Decodable { var road: String, s: Float, way: Int }
    var bounds: [Float], kerb: Float, blocks: [Block], road: [Shape], land: [SIMD2<Float>], canal: [SIMD2<Float>], water: [SIMD2<Float>]
    var roads: [String: Road], nodes: [Node], edges: [Edge], lamps: [Lamp], stops: [Stop]
}
