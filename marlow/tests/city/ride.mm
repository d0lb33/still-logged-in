// Moments of a drive, played and drawn by our engine, beside the native ones
// of tests/city/ride/main.swift: tools/parity-ride.sh.
#include "roads.hpp"        // before AppKit, which has a global pi of its own
#define crash carbonCrash
#import <Metal/Metal.h>
#import <AppKit/AppKit.h>
#undef crash
#define SOKOL_LOG_IMPL
#define SOKOL_GFX_IMPL
#include "sokol_log.h"
#include "sokol_gfx.h"
#include "sokol_audio.h"
#undef SOKOL_GFX_IMPL
#include "renderer.hpp"
#include "rooms.hpp"
#include "body.hpp"
#include <cstdio>
#include <stdexcept>
#include <string>
namespace prefs { bool calm() { return false; } } // the app asks the system
void saudio_setup(const saudio_desc*){}
bool saudio_isvalid(){return false;}
int saudio_sample_rate(){return 44100;}
void saudio_shutdown(){}
static Drive game;
static Roads roads;
static float now=0;
static const int w=1280,h=592;
static sg_image image;
static sg_pass pass;
static Controls hands;
static void go(int n) {
    for(int i=0;i<n;i++) {
        roads.clear({game.car.x,game.car.y},400);
        roads.update(game,1.f/60,now+=1.f/60);
        roads.people.clear();roads.visible.clear();
        game.update(1.f/60,hands);roads.after(game);
        street::draw(game,roads,w,h,now,pass,true);
        id<MTLCommandBuffer> c=_sg.mtl.cmd_buffer;
        sg_commit();[c waitUntilCompleted];
    }
}
static void save(const char* folder,const char* name) {
    auto info=sg_mtl_query_image_info(image);
    id<MTLTexture> from=(__bridge id<MTLTexture>)info.tex[info.active_slot];
    id<MTLCommandQueue> queue=(__bridge id<MTLCommandQueue>)sg_mtl_command_queue();
    const int stride=(4*w+255)&~255;
    auto buffer=[queue.device newBufferWithLength:stride*h options:MTLResourceStorageModeShared];
    auto cmd=[queue commandBuffer];
    auto blit=[cmd blitCommandEncoder];
    [blit copyFromTexture:from sourceSlice:0 sourceLevel:0 sourceOrigin:MTLOriginMake(0,0,0) sourceSize:MTLSizeMake(w,h,1)
          toBuffer:buffer destinationOffset:0 destinationBytesPerRow:stride destinationBytesPerImage:stride*h];
    [blit endEncoding];[cmd commit];[cmd waitUntilCompleted];
    auto* bytes=static_cast<unsigned char*>(buffer.contents);
    for(int i=3;i<stride*h;i+=4)bytes[i]=255;
    auto bitmap=[[NSBitmapImageRep alloc] initWithBitmapDataPlanes:&bytes pixelsWide:w pixelsHigh:h bitsPerSample:8
        samplesPerPixel:4 hasAlpha:YES isPlanar:NO colorSpaceName:NSDeviceRGBColorSpace bytesPerRow:stride bitsPerPixel:32];
    if(![[bitmap representationUsingType:NSBitmapImageFileTypePNG properties:@{}] writeToFile:[NSString stringWithFormat:@"%s/%s.png",folder,name] atomically:YES])throw std::runtime_error("PNG write");
    const Walk& e=game.lens();
    std::printf("%s car %.3f %.3f %.3f %.3f eye %.3f %.3f %.3f %.3f %.3f %.1f\n",name,game.car.x,game.car.y,game.car.z,game.car.yaw,e.x,e.y,e.z,e.yaw,e.pitch,e.fov);
}
static void put(float x,float y,float yaw,float v) {
    game.mend();game.spawn(x,y,yaw,true);go(60);
    if(v>0)game.launch(game.car.x,game.car.y,yaw,v);
}
int main(int argc,char** argv) {
    @autoreleasepool {
        if(argc<2)return 2;
        id<MTLDevice> device=MTLCreateSystemDefaultDevice();
        if(!device || !game.load())return 3;
        roads.load();
        sg_desc d{};
        d.environment.metal.device=(__bridge const void*)device;
        d.environment.defaults={SG_PIXELFORMAT_RGBA8,SG_PIXELFORMAT_NONE,1};
        d.logger.func=slog_func;
        street::configure(d);
        sg_setup(d);
        street::load(SG_PIXELFORMAT_RGBA8,false);
        street::setUltra(true);
        sg_image_desc i{};
        i.width=w;i.height=h;i.usage.color_attachment=true;i.pixel_format=SG_PIXELFORMAT_RGBA8;
        image=sg_make_image(i);
        sg_view_desc v{};v.color_attachment.image=image;
        pass.attachments.colors[0]=sg_make_view(v);
        game.setAspect(float(w)/h);game.view=0;
        const char* out=argv[1];
        put(-43.5f,223.5f,space::pi/2,9);go(80);save(out,"leaves");
        put(-270,76,space::pi,0);hands.brake=1;go(100);hands={};go(20);save(out,"wall");
        put(-9.96f,-22.1f,space::pi/2,0);game.toggleCar();go(25);save(out,"door");go(60);save(out,"beside");
        game.toggleCar();go(45);save(out,"seat");
        std::fflush(stdout);std::_Exit(0);
    }
}
