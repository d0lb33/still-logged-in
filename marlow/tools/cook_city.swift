// Offline translator for the city and car packs. Read the source ASTC/sRGB
// images with MetalKit, then filter in linear light. .tex has the same layout
// as cook_textures.swift; flags in the count of levels say what is not RGBA8
// (src/pixels.hpp). Light stays light: three nine-bit numbers and their exponent,
// the age beside it. The logarithmic transfer is for what metal shows, and for the
// roads of the far city (with the age in it).
import Foundation
import MetalKit

let source = """
#include <metal_stdlib>
using namespace metal;
static uchar4 shared(float3 v) {
    float most=max3(v.r,v.g,v.b);
    int e=most>0 ? max(-15,ilogb(most)+1):-15;
    if(round(ldexp(most,9-e))>511) e++;
    uint3 m=uint3(clamp(round(ldexp(v,9-e)),0.0f,511.0f));
    return as_type<uchar4>(m.r|m.g<<9|m.b<<18|uint(e+15)<<27);
}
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
    // The rooms' light and age keep the smaller sizes they were baked with, as the native game has them.
    float lod=log2(float(src.get_width())/float(size.x));
    if(offset==0 || (mode>6 && lod<float(src.get_num_mip_levels()))) {
        float2 t=(float2(id)+0.5)/float2(size);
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
    if(mode==1 || mode==2) v.rgb=log2(1.0f+256.0f*v.rgb)/16.0f;
    if(mode==7) output[index]=shared(v.rgb);
    else if(mode==8) ((device uchar2*)output)[index]=uchar2(round(saturate(v.rg)*255.0));
    else if(mode<3) output[index]=uchar4(round(saturate(v)*255.0));
}
// What lies in a block's light sheet: its light, age or lean. Between the pieces
// it is empty. Smaller copies take the mean of what is not (.a counts it) ...
kernel void gather(texture2d<float,access::read> src [[texture(0)]], texture2d<float,access::read> light [[texture(1)]],
                   device float4 *scratch [[buffer(1)]], constant uint4 &params [[buffer(2)]], constant uint2 &prior [[buffer(3)]],
                   uint2 id [[thread_position_in_grid]], uint2 size [[threads_per_grid]]) {
    float4 v=0;
    if(params.x==0) {
        uint wide=src.get_width()/size.x, many=light.get_width()/src.get_width();
        for(uint y=0;y<wide;y++) for(uint x=0;x<wide;x++) {
            uint2 p=id*wide+uint2(x,y);
            float used=0;
            for(uint j=0;j<many;j++) for(uint i=0;i<many;i++) used+=float(any(light.read(p*many+uint2(i,j)).rgb>0));
            v+=float4(max(src.read(p).rgb,0.0f),1)*used/float(wide*wide*many*many);
        }
    } else {
        uint at=params.y+id.y*2*prior.x+id.x*2, dx=prior.x>1, dy=prior.y>1?prior.x:0;
        v=(scratch[at]+scratch[at+dx]+scratch[at+dy]+scratch[at+dy+dx])*0.25f;
    }
    scratch[params.x+id.y*size.x+id.x]=v;
}
// ... and then the empty places what the next smaller copy has there, from the
// smallest up, or their black would creep over the edges of thin things.
kernel void settle(device uchar4 *output [[buffer(0)]], device float4 *scratch [[buffer(1)]], constant uint4 &params [[buffer(2)]],
                   constant uint2 &next [[buffer(3)]], uint2 id [[thread_position_in_grid]], uint2 size [[threads_per_grid]]) {
    uint index=params.x+id.y*size.x+id.x, mode=params.z;
    float4 v=scratch[index];
    if(v.a>0) v.rgb/=v.a;
    else if(next.x) v.rgb=scratch[params.y+min(id.y/2,next.y-1)*next.x+min(id.x/2,next.x-1)].rgb;
    v.a=1;
    scratch[index]=v;
    if(mode==4) output[index]=shared(v.rgb);
    else if(mode==5) ((device uchar2*)output)[index]=uchar2(round(saturate(v.rg)*255.0));
    else output[index]=uchar4(round(saturate(v)*255.0));
}
"""
let modes=["material","radiance","light","float","sheet","age","way","bright","wear"]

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
    let gather=try device.makeComputePipelineState(function:lib.makeFunction(name:"gather")!)
    let settle=try device.makeComputePipelineState(function:lib.makeFunction(name:"settle")!)
    let loader=MTKTextureLoader(device:device)
    func load(_ url:URL) throws -> MTLTexture {
        try loader.newTexture(URL:url,options:[
            .textureStorageMode:MTLStorageMode.private.rawValue,
            .textureUsage:MTLTextureUsage.shaderRead.rawValue])
    }

    // Job per line, tab-separated: input, output, max side, one of the modes. "float" writes four floats a dot.
    let jobs=try String(contentsOfFile:file,encoding:.utf8).split(separator:"\n")
    for job in jobs {
        try autoreleasepool {
            let p=job.split(separator:"\t").map(String.init)
            guard p.count==4,let limit=Int(p[2]),limit>0,limit<=4096,
                  let mode=modes.firstIndex(of:p[3]) else { throw Failure("Bad job: \(job)") }
            let input=URL(fileURLWithPath:p[0])
            let out=URL(fileURLWithPath:p[1])
            let tex=try load(input)
            let blocks=mode>3 && mode<7, beside=mode==2 ? "vary.ktx":blocks ? "light.ktx":nil
            let other=try beside.map { try load(input.deletingLastPathComponent().appendingPathComponent($0)) } ?? tex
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
                  let scratch=device.makeBuffer(length:16*pixels,options:mode==3 ? .storageModeShared:.storageModePrivate),
                  let cb=queue.makeCommandBuffer(), let encoder=cb.makeComputeCommandEncoder() else {
                throw Failure("Metal allocation failed: \(job)")
            }
            encoder.setComputePipelineState(blocks ? gather:pipe)
            encoder.setTexture(tex,index:0)
            encoder.setTexture(other,index:1)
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
            if blocks {
                encoder.setComputePipelineState(settle)
                previous=SIMD2<UInt32>(0,0)
                for size in levels.reversed() {
                    encoder.memoryBarrier(scope:.buffers)
                    let next=off
                    off-=size.width*size.height
                    var params=SIMD4<UInt32>(UInt32(off),UInt32(next),UInt32(mode),0)
                    encoder.setBytes(&params,length:16,index:2)
                    encoder.setBytes(&previous,length:8,index:3)
                    encoder.dispatchThreads(size,threadsPerThreadgroup:MTLSize(width:16,height:16,depth:1))
                    previous=SIMD2<UInt32>(UInt32(size.width),UInt32(size.height))
                }
            }
            encoder.endEncoding()
            cb.commit()
            cb.waitUntilCompleted()
            if let error=cb.error { throw error }
            let pair=mode==5 || mode==8, form=mode==4 || mode==7 ? 1<<25:pair ? 1<<24:0
            let from=mode==3 ? scratch:output, length=pixels*(mode==3 ? 16:pair ? 2:4)
            var bytes=Data(capacity:length+12)
            for value in [levels[0].width,levels[0].height,levels.count|form] {
                withUnsafeBytes(of:UInt32(value).littleEndian) { bytes.append(contentsOf:$0) }
            }
            bytes.append(from.contents().assumingMemoryBound(to:UInt8.self),count:length)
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
