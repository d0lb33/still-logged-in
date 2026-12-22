// Offline translator for the city and car packs. Read the source ASTC/sRGB
// images with MetalKit, then filter in linear light. .tex has the same layout
// as cook_textures.swift. Only radiance maps need the logarithmic transfer.
import Foundation
import MetalKit

let source = """
#include <metal_stdlib>
using namespace metal;
kernel void convert(texture2d<float> src [[texture(0)]],
                    texture2d<float> age [[texture(1)]],
                    device uchar4 *output [[buffer(0)]],
                    device float4 *scratch [[buffer(1)]],
                    constant uint4 &params [[buffer(2)]],
                    constant uint2 &prior [[buffer(3)]],
                    uint2 id [[thread_position_in_grid]], uint2 size [[threads_per_grid]]) {
    constexpr sampler smp(coord::normalized, address::clamp_to_edge, filter::linear, mip_filter::linear);
    uint offset=params.x, start=params.y, mode=params.z;
    uint index=offset+id.y*size.x+id.x;
    float4 v;
    if(offset==0) {
        float2 t=(float2(id)+0.5)/float2(size);
        float lod=log2(float(src.get_width())/float(size.x));
        v=src.sample(smp,t,level(lod));
        if(mode==2) {
            float lod2=log2(float(age.get_width())/float(size.x));
            float2 a=age.sample(smp,t,level(lod2)).rg;
            v=float4(v.rgb*(2*a.r),a.g);
        }
        v=select(float4(0),max(v,0.0f),isfinite(v));
    } else {
        uint2 p=id*2;
        uint at=start+p.y*prior.x+p.x;
        uint dx=prior.x>1,dy=prior.y>1?prior.x:0;
        v=(scratch[at]+scratch[at+dx]+scratch[at+dy]+scratch[at+dy+dx])*0.25f;
    }
    scratch[index]=v;
    if(mode!=0) v.rgb=log2(1.0f+256.0f*v.rgb)/16.0f;
    output[index]=uchar4(round(saturate(v)*255.0));
}
"""

struct Failure: Error, CustomStringConvertible {
    let description: String
    init(_ why: String) { description=why }
}

func convert(_ file: String) throws {
    guard let device=MTLCreateSystemDefaultDevice(), device.supportsFamily(.apple6),
          let queue=device.makeCommandQueue() else { throw Failure("The texture cook needs a Metal device with ASTC HDR.") }
    let options=MTLCompileOptions()
    if #available(macOS 15, *) { options.mathMode = .safe }
    else { options.fastMathEnabled=false }
    let lib=try device.makeLibrary(source:source,options:options)
    guard let kernel=lib.makeFunction(name:"convert") else { throw Failure("Missing conversion kernel") }
    let pipe=try device.makeComputePipelineState(function:kernel)
    let loader=MTKTextureLoader(device:device)
    func load(_ url:URL) throws -> MTLTexture {
        try loader.newTexture(URL:url,options:[
            .textureStorageMode:MTLStorageMode.private.rawValue,
            .textureUsage:MTLTextureUsage.shaderRead.rawValue])
    }

    // Job per line, tab-separated: input, output, max side, material|light|radiance.
    let jobs=try String(contentsOfFile:file,encoding:.utf8).split(separator:"\n")
    for job in jobs {
        try autoreleasepool {
            let p=job.split(separator:"\t").map(String.init)
            guard p.count==4,let limit=Int(p[2]),limit>0,limit<=4096,
                  let mode=["material","radiance","light"].firstIndex(of:p[3]) else { throw Failure("Bad job: \(job)") }
            let input=URL(fileURLWithPath:p[0])
            let out=URL(fileURLWithPath:p[1])
            let tex=try load(input)
            let age=mode==2 ? try load(input.deletingLastPathComponent().appendingPathComponent("vary.ktx")) : tex
            let scale=min(1.0,Double(limit)/Double(max(tex.width,tex.height)))
            var width=max(1,Int((scale*Double(tex.width)).rounded()))
            var height=max(1,Int((scale*Double(tex.height)).rounded()))
            var levels:[MTLSize]=[]
            var pixels=0
            repeat {
                levels.append(MTLSize(width:width,height:height,depth:1))
                pixels+=width*height
                if width==1 && height==1 { break }
                width=max(1,width/2)
                height=max(1,height/2)
            } while true
            guard let output=device.makeBuffer(length:4*pixels,options:.storageModeShared),
                  let scratch=device.makeBuffer(length:16*pixels,options:.storageModePrivate),
                  let cb=queue.makeCommandBuffer(), let encoder=cb.makeComputeCommandEncoder() else {
                throw Failure("Metal allocation failed: \(job)")
            }
            encoder.setComputePipelineState(pipe)
            encoder.setTexture(tex,index:0)
            encoder.setTexture(age,index:1)
            encoder.setBuffer(output,offset:0,index:0)
            encoder.setBuffer(scratch,offset:0,index:1)
            var start=0,off=0
            var previous=SIMD2<UInt32>(0,0)
            for size in levels {
                if off != 0 { encoder.memoryBarrier(scope:.buffers) }
                var params=SIMD4<UInt32>(UInt32(off),UInt32(start),UInt32(mode),0)
                encoder.setBytes(&params,length:16,index:2)
                encoder.setBytes(&previous,length:8,index:3)
                encoder.dispatchThreads(size,threadsPerThreadgroup:MTLSize(width:16,height:16,depth:1))
                start=off
                off+=size.width*size.height
                previous=SIMD2<UInt32>(UInt32(size.width),UInt32(size.height))
            }
            encoder.endEncoding()
            cb.commit()
            cb.waitUntilCompleted()
            if let error=cb.error { throw error }
            var bytes=Data(capacity:output.length+12)
            for value in [levels[0].width,levels[0].height,levels.count] {
                withUnsafeBytes(of:UInt32(value).littleEndian) { bytes.append(contentsOf:$0) }
            }
            bytes.append(output.contents().assumingMemoryBound(to:UInt8.self),count:output.length)
            try bytes.write(to:out,options:.atomic)
        }
    }
    print("Cooked \(jobs.count) portable textures from \(file)")
}
do {
    guard CommandLine.arguments.count==2 else { throw Failure("Usage: cook_city jobs.tsv") }
    try convert(CommandLine.arguments[1])
} catch {
    FileHandle.standardError.write(Data("City cook failed: \(error)\n".utf8))
    exit(1)
}
