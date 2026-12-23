// Use the production renderer in an offscreen Metal pass. The only native
// test code here is device creation and image readback, never the scene.
#define crash carbonCrash   // Script.h has one of its own
#import <Metal/Metal.h>
#import <AppKit/AppKit.h>
#undef crash
#define SOKOL_LOG_IMPL
#define SOKOL_GFX_IMPL
#include "sokol_log.h"
#include "sokol_gfx.h"
#undef SOKOL_GFX_IMPL
#include "renderer.hpp"
#include "assets.hpp"
#include "hud.hpp"
#include <cstdio>
#include <stdexcept>
#include <cmath>

namespace prefs { bool calm() { return false; } } // the app asks the system
static Drive game;
static Roads roads;
static bool showHUD=false,showMap=false;
// The offscreen pass has no window. Use the same HUD snapshot without device input.
void MarlowInput(MarlowAction,float) {}
void MarlowDestination(float,float) {}
void MarlowTravel(int) {}
static void drawHUD(){
    MarlowState s{};
    s.driving=game.driving;
    s.canEnter=game.canEnter();
    s.canLeave=game.canLeave();
    s.speedKmh=std::abs(game.car.speed)*3.6f;
    s.mapOpen=showMap;
    hud::draw(game,roads,s,5);
}
static void picture(const Walk& p,int w,int h,float time,const char* name) {
    sg_image_desc d{};
    d.width=w; d.height=h; d.usage.color_attachment=true;
    d.pixel_format=SG_PIXELFORMAT_RGBA8;
    auto output=sg_make_image(d);
    sg_view_desc v{};
    v.color_attachment.image=output;
    sg_pass pass{};
    pass.attachments.colors[0]=sg_make_view(v);
    roads.update(game,0,time);
    hud::size(w,h);
    street::draw(game,roads,w,h,time,pass,true,showHUD?drawHUD:nullptr);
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
        street::configure(d);
        sg_setup(d);
        if(!game.load())return 3;
        roads.load();
        auto& p=game.camera;
        street::load(SG_PIXELFORMAT_RGBA8,argc>1);
        hud::load(SG_PIXELFORMAT_RGBA8,argc>1,false);
        picture(p,1440,864,3,"arrival.png");
        showHUD=true;
        picture(p,1440,864,3,"hud.png");
        showHUD=false;
        picture(p,720,1440,3,"portrait.png");
        p.yaw=3.14159f;p.pitch=0;
        picture(p,1200,720,3,"reverse.png");
        for(auto car:roads.visible)if(car.driverId && (car.model=="sedan" || car.model=="hatch")){
            float c=std::cos(car.yaw),s=std::sin(car.yaw);
            p.x=car.x-1.9f*c+.65f*s;p.y=car.y+1.9f*s+.65f*c;p.z=car.z+1.24f;
            p.yaw=car.yaw+1.95f;p.pitch=-.05f;
            picture(p,1200,720,3,"driver.png");
            break;
        }
        game.spawn(-46,-16,1.5708f);
        picture(p,1440,864,5,"chase.png");
        roads.destination({-96,390},{game.car.x,game.car.y});
        showHUD=showMap=true;
        picture(p,1440,864,5,"map.png");
        showMap=false;
        picture(p,1170,540,5,"guide.png");
        picture(p,540,1170,5,"pad-tall.png");
        showHUD=false;
        game.view=1;
        game.spawn(-46,-16,1.5708f);
        picture(p,1440,864,6,"cabin.png");
        p.yaw+=.37f; p.pitch=.015f;
        picture(p,1440,864,6.02f,"mirror.png");
        p.pitch=-.32f;
        picture(p,1440,864,6.04f,"console.png");
        game.view=0;
        game.spawn(140,72,0);
        picture(p,1360,820,8,"exchange.png");
        game.spawn(-176,170,0);
        picture(p,1360,820,9,"bridge.png");
        game.spawn(-95.9,389.3,3.14159f,false);
        p.x=-95.9;p.y=389.3;p.z=game.ground.height(p.x,p.y)+1.62f;
        p.pitch=-.15;p.yaw=2.96;
        picture(p,1440,864,10,"lookout.png");
        game.reset();
        p.x=-17.3f;p.y=-3.25f;p.z=1.72f;p.yaw=1.39f;p.pitch=-.23f;
        picture(p,1440,864,10.5f,"walker.png");
        game.reset();p.x=0;p.y=-3.2;p.z=1.78;p.yaw=0;p.pitch=.16;
        picture(p,1360,820,11,"canopy.png");
        p.x=.1f;p.y=-15.5f;p.z=1.62f;p.pitch=-.36f;p.yaw=.035f;
        picture(p,1440,864,12,"puddles.png");
        // Reallocate both the scene and reflection, as the live thermal
        // fallback would do mid-session on iPhone. Exercise both directions.
        street::setUltra(false);
        picture(p,1920,900,12.03f,"balanced.png");
        if(street::isUltra() || (argc>1 && street::renderWidth()>1560))
            throw std::runtime_error("Balanced scale");
        street::setUltra(true);
        picture(p,1920,900,12.06f,"ultra.png");
        if(!street::isUltra() || street::renderWidth()!=1920)
            throw std::runtime_error("Ultra scale");
        hud::release();
        street::release();
        sg_shutdown();
    }
    return 0;
}
