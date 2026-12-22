// Use the production renderer in an offscreen Metal pass. The only native
// test code here is device creation and image readback, never the scene.
#import <Metal/Metal.h>
#import <AppKit/AppKit.h>
#define SOKOL_LOG_IMPL
#define SOKOL_GFX_IMPL
#include "sokol_log.h"
#include "renderer.hpp"
#include "assets.hpp"
#include <cstdio>
#include <stdexcept>
#include <cmath>

static void picture(const Walk& p,int w,int h,float time,const char* name) {
    sg_image_desc d{};
    d.width=w; d.height=h; d.usage.color_attachment=true;
    d.pixel_format=SG_PIXELFORMAT_RGBA8;
    auto output=sg_make_image(d);
    sg_view_desc v{};
    v.color_attachment.image=output;
    sg_pass pass{};
    pass.attachments.colors[0]=sg_make_view(v);
    street::draw(p,w,h,time,pass);
    sg_commit();
    auto info=sg_mtl_query_image_info(output);
    id<MTLTexture> src=(__bridge id<MTLTexture>)info.tex[info.active_slot];
    id<MTLCommandQueue> queue=(__bridge id<MTLCommandQueue>)sg_mtl_command_queue();
    auto cmd=[queue commandBuffer];
    int stride=(4*w+255)&~255;
    auto buffer=[queue.device newBufferWithLength:stride*h options:MTLResourceStorageModeShared];
    auto blit=[cmd blitCommandEncoder];
    [blit copyFromTexture:src sourceSlice:0 sourceLevel:0 sourceOrigin:MTLOriginMake(0,0,0)
           sourceSize:MTLSizeMake(w,h,1) toBuffer:buffer destinationOffset:0
           destinationBytesPerRow:stride destinationBytesPerImage:stride*h];
    [blit endEncoding];
    [cmd commit]; [cmd waitUntilCompleted];
    if(cmd.error)throw std::runtime_error(cmd.error.localizedDescription.UTF8String);
    unsigned char* bytes=(unsigned char*)buffer.contents;
    unsigned long long total=0;
    for(int y=0;y<h;y++)for(int x=0;x<w;x++)total+=bytes[y*stride+4*x];
    if(total<2ull*w*h || total>250ull*w*h) throw std::runtime_error("Blank frame");
    auto bitmap=[[NSBitmapImageRep alloc] initWithBitmapDataPlanes:&bytes pixelsWide:w pixelsHigh:h
        bitsPerSample:8 samplesPerPixel:4 hasAlpha:YES isPlanar:NO colorSpaceName:NSDeviceRGBColorSpace
        bytesPerRow:stride bitsPerPixel:32];
    NSData* png=[bitmap representationUsingType:NSBitmapImageFileTypePNG properties:@{}];
    if(![png writeToFile:[NSString stringWithUTF8String:name] atomically:YES]) throw std::runtime_error("PNG write");
    std::printf("%s at %.2f %.2f %.2f\n",name,p.x,p.y,p.z);
    sg_destroy_view(pass.attachments.colors[0]); sg_destroy_image(output);
}
int main(int argc,char** argv) {
    @autoreleasepool {
        id<MTLDevice> device=MTLCreateSystemDefaultDevice();
        if(!device) return 2;
        sg_desc d{};
        d.environment.metal.device=(__bridge const void*)device;
        d.environment.defaults={SG_PIXELFORMAT_RGBA8,SG_PIXELFORMAT_NONE,1};
        d.logger.func=slog_func;
        sg_setup(d);
        Walk p;
        auto nav=readAsset("nav.bin");
        if(!p.load(nav.data(),nav.size()))return 3;
        street::load(SG_PIXELFORMAT_RGBA8,argc>1);
        picture(p,1440,864,3,"arrival.png");
        for(int i=0;i<240;i++)p.tick(1.f/60,0,1,false);
        p.pitch=.31f;
        picture(p,1440,864,7,"crossing.png");
        for(int i=0;i<325;i++)p.tick(1.f/60,0,1,false);
        p.pitch=.06f;
        picture(p,1440,864,12.4,"canopy.png");
        p.reset();
        p.touch(1,0,.16f,.82f,.5f); p.touch(1,1,.17f,.775f,.5f);
        picture(p,720,1440,3,"portrait.png");
        p.reset();
        p.yaw=3.14159f; p.pitch=0;
        picture(p,1040,560,3,"reverse.png");
        p.yaw=1.5708f;
        picture(p,1040,560,3,"side.png");
        p.yaw=-1.5708f;
        picture(p,1040,560,3,"west.png");
        street::release();
        sg_shutdown();
    }
    return 0;
}
