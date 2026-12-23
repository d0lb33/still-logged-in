import Metal

extension Room {
    /// The one way to change points of a block that is already there. at: the byte where each change starts, 28 bytes at most from there. Main thread only.
    /// Today the mesh is ordinary memory and is written directly. Memory's patch brings an `edit` of its own for meshes mapped from the disk; then this file goes, and the compiler says so.
    func edit(_ at: [Int], _ body: (UnsafeMutableRawPointer) -> Void) { body(mesh.contents()) }
}
