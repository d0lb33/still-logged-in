// Decode the tracked KTX files with the benchmark's MetalKit loader settings.
// The portable .tex layout is three little-endian uint32s (width, height, levels)
// followed by tightly packed, top-down RGBA8 mip levels, largest first.
import Foundation
import MetalKit

let shader = """
#include <metal_stdlib>
using namespace metal;

float4 clean(float4 v) {
    return select(float4(0), max(v, 0.0f), isfinite(v));
}

kernel void cook(texture2d<float, access::read> base [[texture(0)]],
                 texture2d<float, access::read> neon [[texture(1)]],
                 texture2d<float, access::read> house [[texture(2)]],
                 device uchar4 *output [[buffer(0)]],
                 device float4 *tail [[buffer(1)]],
                 constant uint4 &params [[buffer(2)]],
                 uint2 p [[thread_position_in_grid]], uint2 size [[threads_per_grid]]) {
    uint level = params.x, offset = params.y, tailStart = params.z, mode = params.w;
    uint index = offset + p.y * size.x + p.x;
    float4 c;
    if (level < base.get_num_mip_levels()) {
        // Metal linearizes the two sRGB color maps while reading the texels.
        c = clean(base.read(p, level));
        if (mode >= 2) {
            float3 n = clean(neon.read(p, level)).rgb;
            float3 h = clean(house.read(p, level)).rgb;
            c.a = 1.0f;
            // The ground shader also needs the sheen's intensity. Keep its
            // luminance in alpha until after all linear-space filtering.
            if (mode == 3) {
                float3 sheen = c.rgb * 0.25f + n * 0.5f + h * 5.0f;
                c.a = dot(sheen, float3(0.2126f, 0.7152f, 0.0722f));
            }
            c.rgb += n + h;
        }
    } else {
        // Extend the final authored level through 1x1. The sky is rectangular.
        uint2 prev = max(uint2(1), uint2(base.get_width(), base.get_height()) >> (level - 1));
        uint start = offset - tailStart - prev.x * prev.y;
        uint i = start + 2 * (p.y * prev.x + p.x);
        uint dx = uint(prev.x > 1), dy = prev.y > 1 ? prev.x : 0;
        c = (tail[i] + tail[i + dx] + tail[i + dy] + tail[i + dx + dy]) * 0.25f;
    }
    if (offset >= tailStart) tail[index - tailStart] = c;
    if (mode == 3) {
        float lum = dot(c.rgb, float3(0.2126f, 0.7152f, 0.0722f));
        c.a = c.a / max(5.0f * lum, 1e-12f);
    }
    if (mode == 1 || mode == 2) {
        // Light stays light: three nine-bit numbers and their exponent.
        float most = max3(c.r, c.g, c.b);
        int e = most > 0 ? max(-15, ilogb(most) + 1) : -15;
        if (round(ldexp(most, 9 - e)) > 511) e++;
        uint3 m = uint3(clamp(round(ldexp(c.rgb, 9 - e)), 0.0f, 511.0f));
        output[index] = as_type<uchar4>(m.r | m.g << 9 | m.b << 18 | uint(e + 15) << 27);
        return;
    }
    if (mode != 0) c.rgb = log2(1.0f + 256.0f * c.rgb) / 16.0f;
    output[index] = uchar4(round(saturate(c) * 255.0f));
}
"""

enum Mode: UInt32 { case material, sky, lit, ground }
struct CookError: Error, CustomStringConvertible {
    let description: String
    init(_ message: String) { description = message }
}

func run() throws {
    guard let device = MTLCreateSystemDefaultDevice(), device.supportsFamily(.apple6),
          let queue = device.makeCommandQueue() else {
        throw CookError("An Apple GPU with ASTC HDR support is required. Check Metal access.")
    }
    let options = MTLCompileOptions()
    if #available(macOS 15, *) { options.mathMode = .safe }
    else { options.fastMathEnabled = false }
    let library = try device.makeLibrary(source: shader, options: options)
    guard let function = library.makeFunction(name: "cook") else { throw CookError("Missing cook kernel") }
    let pipeline = try device.makeComputePipelineState(function: function)
    let loader = MTKTextureLoader(device: device)

    func cook(_ name: String, _ mode: Mode, limit: Int = 2048, folder: String = "../benchmark/Assets") throws {
        let layered = mode == .lit || mode == .ground
        let names = layered ? ["night", "neon", "house"].map { "\(name)-\($0)" } : [name]
        let textures = try names.map { source in
            let file = URL(fileURLWithPath: "\(folder)/\(source).ktx")
            return try loader.newTexture(URL: file, options: [
                .textureStorageMode: MTLStorageMode.private.rawValue,
                .textureUsage: MTLTextureUsage.shaderRead.rawValue
            ])
        }
        let base = textures[0]
        let extent = max(base.width, base.height)
        let first = extent > limit ? (extent / limit).trailingZeroBitCount : 0
        guard base.width.nonzeroBitCount == 1, base.height.nonzeroBitCount == 1,
              first < base.mipmapLevelCount, textures.allSatisfy({
                  $0.width == base.width && $0.height == base.height &&
                  $0.mipmapLevelCount == base.mipmapLevelCount && $0.textureType == .type2D
              }) else { throw CookError("Invalid or mismatched mip chains for \(name)") }

        // Preserve all available source mips. Only the final source level and
        // smaller levels need floating-point scratch space for box filtering.
        let levels = first...extent.trailingZeroBitCount
        var sizes = [MTLSize]()
        var pixels = 0, tailStart = 0
        for level in levels {
            let size = MTLSize(width: max(1, base.width >> level), height: max(1, base.height >> level), depth: 1)
            sizes.append(size)
            pixels += size.width * size.height
            if level < base.mipmapLevelCount - 1 { tailStart = pixels }
        }
        guard let output = device.makeBuffer(length: pixels * 4, options: .storageModeShared),
              let tail = device.makeBuffer(length: (pixels - tailStart) * 16, options: .storageModePrivate),
              let command = queue.makeCommandBuffer(),
              let encoder = command.makeComputeCommandEncoder() else {
            throw CookError("Metal allocation failed for \(name)")
        }
        encoder.setComputePipelineState(pipeline)
        for i in 0..<3 { encoder.setTexture(textures[layered ? i : 0], index: i) }
        encoder.setBuffer(output, offset: 0, index: 0)
        encoder.setBuffer(tail, offset: 0, index: 1)
        var offset = 0
        for (level, size) in zip(levels, sizes) {
            if level >= base.mipmapLevelCount { encoder.memoryBarrier(scope: .buffers) }
            var params = SIMD4<UInt32>(UInt32(level), UInt32(offset), UInt32(tailStart), mode.rawValue)
            encoder.setBytes(&params, length: MemoryLayout.size(ofValue: params), index: 2)
            encoder.dispatchThreads(size, threadsPerThreadgroup: MTLSize(width: 16, height: 16, depth: 1))
            offset += size.width * size.height
        }
        encoder.endEncoding()
        command.commit()
        command.waitUntilCompleted()
        if let error = command.error { throw error }

        var data = Data(capacity: 12 + output.length)
        for n in [sizes[0].width, sizes[0].height, sizes.count | (mode == .sky || mode == .lit ? 1 << 25 : 0)] {
            withUnsafeBytes(of: UInt32(n).littleEndian) { data.append(contentsOf: $0) }
        }
        data.append(output.contents().assumingMemoryBound(to: UInt8.self), count: output.length)
        try data.write(to: URL(fileURLWithPath: "build/content/\(name).tex"), options: .atomic)
        print("\(name).tex  \(sizes[0].width)x\(sizes[0].height)  \(sizes.count) levels")
    }

    for name in ["front", "facade", "lobby", "street", "far"] {
        try autoreleasepool { try cook(name, .lit, limit: name == "front" || name == "facade" ? 4096 : 1024) }
    }
    try autoreleasepool { try cook("ground", .ground) }
    try autoreleasepool { try cook("sky", .sky) }
    for name in ["water", "tar-color", "tar-shape", "slab-color", "slab-shape"] {
        try autoreleasepool { try cook(name, .material) }
    }
}

do {
    try run()
} catch {
    FileHandle.standardError.write(Data("Texture cook failed: \(error)\n".utf8))
    exit(1)
}
