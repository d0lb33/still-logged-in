// Decode the city's ASTC material maps and HDR reflection probes offline.
// The player only needs common RGBA8 textures on every backend.
import Foundation
import MetalKit

let source = """
#include <metal_stdlib>
using namespace metal;
kernel void plate(texture2d<float,access::sample> t [[texture(0)]],
                  device uchar4* pixels [[buffer(0)]],
                  constant uint4& cfg [[buffer(1)]],
                  uint2 p [[thread_position_in_grid]], uint2 size [[threads_per_grid]]) {
    constexpr sampler s(coord::normalized, address::clamp_to_edge, filter::linear, mip_filter::nearest);
    uint k = p.y * size.x + p.x;
    float2 uv = (float2(p) + 0.5f) / float2(size);
    float4 v = t.sample(s,uv,level(float(cfg.y)));
    if (cfg.x==1) {
        // Octaves below the last authored probe level need an area average.
        uint stride = max(1u,t.get_width()/size.x/2);
        if(stride>1){
            v=0;
            for(uint y=0;y<stride;y++) for(uint x=0;x<stride;x++){
                float2 q=(float2(p)+(float2(x,y)+0.5f)/stride)/float2(size);
                v += t.sample(s,q,level(0));
            }
            v /= float(stride*stride);
        }
        v.rgb = log2(1.0f + 256.0f * max(v.rgb,0.0f))/16.0f;
        v.a = 1;
    } else if (cfg.x==2) {
        // Sampling sRGB ASTC returned linear light. Re-encode before rounding
        // so dark albedo detail survives the portable 8-bit representation.
        float3 x = saturate(v.rgb);
        v.rgb = select(1.055f * pow(x,float3(1.0f/2.4f)) - 0.055f,
                       12.92f * x, x <= 0.0031308f);
    }
    pixels[k] = uchar4(round(saturate(v)*255.0f));
}
"""
guard let device=MTLCreateSystemDefaultDevice(), let queue=device.makeCommandQueue() else {
    fatalError("Vehicle texture conversion requires Metal")
}
let loader=MTKTextureLoader(device: device)
let library=try device.makeLibrary(source:source,options:nil)
let pipeline=try device.makeComputePipelineState(function:library.makeFunction(name:"plate")!)

func writePlate(_ spec: [String]) throws {
    let texture=try loader.newTexture(URL:URL(fileURLWithPath:spec[0]),options:[
        .textureStorageMode: MTLStorageMode.private.rawValue,
        .textureUsage: MTLTextureUsage.shaderRead.rawValue
    ])
    let top=Int(spec[2])!, levels=Int(spec[3])!
    let start=max(0,texture.width.trailingZeroBitCount-top.trailingZeroBitCount)
    let hdr=spec[4]=="hdr"
    let srgb=spec[4]=="srgb"
    // Wide pictures keep their shape, and the smaller copies they were drawn with.
    let height=hdr || spec[4]=="wide" ? texture.height >> start : top
    var header=[UInt32(top),UInt32(height),UInt32(levels) | (srgb ? 0x8000_0000 : 0)]
    var bytes=header.withUnsafeMutableBytes { Data($0) }
    let cmd=queue.makeCommandBuffer()!
    let encoder=cmd.makeComputeCommandEncoder()!
    encoder.setComputePipelineState(pipeline)
    encoder.setTexture(texture,index:0)
    var buffers=[MTLBuffer]()
    for i in 0..<levels {
        let w=max(1,top>>i), h=max(1,height>>i)
        let b=device.makeBuffer(length:w*h*4,options:.storageModeShared)!
        buffers.append(b)
        var cfg=SIMD4<UInt32>(hdr ? 1 : srgb ? 2 : 0,UInt32(min(start+i,texture.mipmapLevelCount-1)),0,0)
        encoder.setBuffer(b,offset:0,index:0)
        encoder.setBytes(&cfg,length:16,index:1)
        encoder.dispatchThreads(MTLSize(width:w,height:h,depth:1),threadsPerThreadgroup:MTLSize(width:16,height:16,depth:1))
    }
    encoder.endEncoding()
    cmd.commit()
    cmd.waitUntilCompleted()
    if let e=cmd.error {throw e}
    for b in buffers {bytes.append(b.contents().assumingMemoryBound(to:UInt8.self),count:b.length)}
    try bytes.write(to:URL(fileURLWithPath:spec[1]),options:.atomic)
}
for line in try String(contentsOfFile:CommandLine.arguments[1],encoding:.utf8).split(separator:"\n") {
    let fields=line.split(separator:"\t").map(String.init)
    try autoreleasepool {try writePlate(fields)}
}
