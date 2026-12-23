// Decode the city's ASTC material maps and HDR reflection probes offline.
// The player only needs common RGBA8 and RG11B10F textures on every backend.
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
// The street as something that rough gives it back: Room.metal, soften(), on a
// panorama. Level k is for roughness (k/(levels-1))^2, as the native game has it.
// Kept as light, not as its logarithm, or the filter would lose the small lamps.
static float3 facing(float2 uv) {
    float a=(uv.x-.5f)*2*M_PI_F, b=(.5f-uv.y)*M_PI_F;
    return float3(sin(a)*cos(b),cos(a)*cos(b),sin(b));
}
kernel void soften(texture2d<float,access::sample> t [[texture(0)]], texture2d<float,access::write> out [[texture(1)]],
                   constant uint4& cfg [[buffer(0)]], uint2 p [[thread_position_in_grid]]) {
    constexpr sampler s(coord::normalized, s_address::repeat, t_address::clamp_to_edge, filter::linear, mip_filter::linear);
    float2 size=float2(out.get_width(),out.get_height()), wide=float2(t.get_width(),t.get_height());
    float2 uv=(float2(p)+.5f)/size;
    float least=log2(wide.x/size.x), root=float(cfg.x)/float(cfg.y-1), rough=root*root;
    float3 n=facing(uv);
    if (cfg.x==0) { out.write(float4(t.sample(s,uv,level(least)).rgb,1),p); return; }
    float a=max(rough*rough,.0005f), w=0;
    float3 up=abs(n.y)<.9f ? float3(0,1,0) : float3(1,0,0), x=normalize(cross(up,n)), y=cross(n,x), c=0;
    const uint N=256;
    for (uint i=0;i<N;i++) {
        float2 e=float2((i+.5f)/N,fract(i*.6180339887f));
        float phi=2*M_PI_F*e.y, ct=sqrt((1-e.x)/(1+(a*a-1)*e.x)), st=sqrt(max(0.f,1-ct*ct));
        float3 h=x*(st*cos(phi))+y*(st*sin(phi))+n*ct, l=2*dot(n,h)*h-n;
        float nl=dot(n,l);
        if (nl<=0) continue;
        float d=ct*ct*(a*a-1)+1, pdf=a*a/(M_PI_F*d*d)*.25f;
        float lod=max(least,.5f*log2(wide.x*wide.y/(2*M_PI_F*M_PI_F*N*pdf))+.5f);
        float2 at=float2(.5f+atan2(l.x,l.y)/(2*M_PI_F),.5f-asin(clamp(l.z,-1.f,1.f))/M_PI_F);
        c+=min(t.sample(s,at,level(lod)).rgb,40.f)*nl;
        w+=nl;
    }
    out.write(float4(c/max(w,1e-4f),1),p);
}
"""
guard let device=MTLCreateSystemDefaultDevice(), let queue=device.makeCommandQueue() else {
    fatalError("Vehicle texture conversion requires Metal")
}
let loader=MTKTextureLoader(device: device)
let library=try device.makeLibrary(source:source,options:nil)
let pipeline=try device.makeComputePipelineState(function:library.makeFunction(name:"plate")!)
let softer=try device.makeComputePipelineState(function:library.makeFunction(name:"soften")!)

func writeLight(_ texture:MTLTexture,_ spec:[String]) throws {
    let w=Int(spec[2])!, levels=Int(spec[3])!, h=w*texture.height/texture.width
    let header=[UInt32(w),UInt32(h),UInt32(levels)]
    var bytes=header.withUnsafeBytes { Data($0) }
    for i in 0..<levels {
        let d=MTLTextureDescriptor.texture2DDescriptor(pixelFormat:.rg11b10Float,width:max(1,w>>i),height:max(1,h>>i),mipmapped:false)
        d.usage=[.shaderWrite]; d.storageMode = .shared
        let out=device.makeTexture(descriptor:d)!, cmd=queue.makeCommandBuffer()!, e=cmd.makeComputeCommandEncoder()!
        var cfg=SIMD4<UInt32>(UInt32(i),UInt32(levels),0,0)
        e.setComputePipelineState(softer)
        e.setTexture(texture,index:0); e.setTexture(out,index:1); e.setBytes(&cfg,length:16,index:0)
        e.dispatchThreads(MTLSize(width:d.width,height:d.height,depth:1),threadsPerThreadgroup:MTLSize(width:8,height:8,depth:1))
        e.endEncoding(); cmd.commit(); cmd.waitUntilCompleted()
        if let e=cmd.error {throw e}
        var level=[UInt32](repeating:0,count:d.width*d.height)
        level.withUnsafeMutableBytes { out.getBytes($0.baseAddress!,bytesPerRow:d.width*4,from:MTLRegionMake2D(0,0,d.width,d.height),mipmapLevel:0) }
        level.withUnsafeBytes { bytes.append(contentsOf:$0) }
    }
    try bytes.write(to:URL(fileURLWithPath:spec[1]),options:.atomic)
}

func writePlate(_ spec: [String]) throws {
    let texture=try loader.newTexture(URL:URL(fileURLWithPath:spec[0]),options:[
        .textureStorageMode: MTLStorageMode.private.rawValue,
        .textureUsage: MTLTextureUsage.shaderRead.rawValue
    ])
    if spec[4]=="light" { return try writeLight(texture,spec) }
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
