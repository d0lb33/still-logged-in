// Offscreen Metal exercise of the interior pass, followed by a real two-way
// walk. Uses the same cooked meshes, navigation fields and Controls as play.
// From marlow/: clang++ -std=c++17 -fobjc-arc -DSOKOL_METAL -DSOKOL_DEBUG
// -Ithird_party/sokol -Ibuild/generated -Isrc tests/rooms.mm src/{rooms,walk,assets}.cpp
// -framework Metal -framework AppKit -o build/room-test && (cd build && ./room-test)
#define crash carbonCrash   // Script.h has one of its own
#import <Metal/Metal.h>
#import <AppKit/AppKit.h>
#undef crash
#define SOKOL_LOG_IMPL
#define SOKOL_GFX_IMPL
#include "sokol_log.h"
#include "sokol_gfx.h"
#undef SOKOL_GFX_IMPL
#include "rooms.hpp"
#include "MarlowBridge.h"
#include <cstring>
#include "assets.hpp"
#include "drive.hpp"

#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdio>
#include <stdexcept>

using rooms::Event;
using rooms::Spawn;
namespace prefs { bool calm() { return true; } }
static Walk eye;
static bool dark=false;
static bool crossed=false;
static bool outside=false;
static bool picked=false;

static unsigned long photograph(const char* name,bool shadow=true,bool mirror=true) {
    constexpr int w=1024,h=576;
    sg_image_desc d{};
    d.width=w; d.height=h; d.usage.color_attachment=true;
    d.pixel_format=SG_PIXELFORMAT_RGBA16F;
    auto image=sg_make_image(d);
    auto reflected=mirror && !rooms::upstairs()?sg_make_image(d):sg_image{};
    d.usage.color_attachment=false; d.usage.depth_stencil_attachment=true;
    d.pixel_format=SG_PIXELFORMAT_DEPTH;
    auto depth=sg_make_image(d);
    sg_pass pass{};
    sg_view_desc v{};
    v.color_attachment.image=image;
    pass.attachments.colors[0]=sg_make_view(v);
    v={}; v.depth_stencil_attachment.image=depth;
    pass.attachments.depth_stencil=sg_make_view(v);
    pass.action.colors[0].load_action=SG_LOADACTION_CLEAR;
    pass.action.colors[0].clear_value={0,0,0,1};
    if (shadow) rooms::prepare(eye,5,float(w)/h);
    sg_view reflection{}, target{};
    if (reflected.id) {
        sg_pass bounce=pass;
        v={}; v.color_attachment.image=reflected;
        bounce.attachments.colors[0]=target=sg_make_view(v);
        v={}; v.texture.image=reflected;
        reflection=sg_make_view(v);
        sg_begin_pass(bounce);
        rooms::mirror(eye,5,float(w)/h,.16f);
        sg_end_pass();
    }
    sg_begin_pass(pass);
    rooms::draw(eye,5,float(w)/h,reflection);
    sg_end_pass();
    sg_commit();
    auto info=sg_mtl_query_image_info(image);
    id<MTLTexture> src=(__bridge id<MTLTexture>)info.tex[info.active_slot];
    id<MTLCommandQueue> queue=(__bridge id<MTLCommandQueue>)sg_mtl_command_queue();
    auto cmd=[queue commandBuffer];
    auto buffer=[queue.device newBufferWithLength:w*h*8 options:MTLResourceStorageModeShared];
    auto blit=[cmd blitCommandEncoder];
    [blit copyFromTexture:src sourceSlice:0 sourceLevel:0 sourceOrigin:MTLOriginMake(0,0,0)
           sourceSize:MTLSizeMake(w,h,1) toBuffer:buffer destinationOffset:0
           destinationBytesPerRow:w*8 destinationBytesPerImage:w*h*8];
    [blit endEncoding]; [cmd commit]; [cmd waitUntilCompleted];
    if (cmd.error) throw std::runtime_error(cmd.error.localizedDescription.UTF8String);
    // Approximate the production film pass with a nearest lookup. No bloom.
    static auto lut=readAsset("film.lut");
    assert(lut.size()==48*48*48*8);
    auto index=[](float c) {
        assert(std::isfinite(c));
        return std::clamp(int((std::log2(std::max(1e-6f,c))+11.f)/17.f*47.f+.5f),0,47);
    };
    const auto* ptr=(const _Float16*)buffer.contents;
    std::vector<unsigned char> pixels(w*h*4);
    unsigned long total=0;
    for (int i=0;i<w*h*4;i+=4) {
        const float* m=rooms::response(); // as the lens does
        auto row=[&](int k){return index(m[k]*ptr[i]+m[k+1]*ptr[i+1]+m[k+2]*ptr[i+2]);};
        int ix=row(0)+48*row(3)+48*48*row(6);
        for (int k=0;k<3;k++) pixels[i+k]=lut[ix*8+2*k+1];
        pixels[i+3]=255;
        total+=pixels[i+1];
    }
    std::printf("Photo %s brightness %.1f\n",name,double(total)/(w*h));
    assert(total>2*w*h && total<250*w*h);
    auto bytes=pixels.data();
    auto bitmap=[[NSBitmapImageRep alloc] initWithBitmapDataPlanes:&bytes pixelsWide:w pixelsHigh:h
        bitsPerSample:8 samplesPerPixel:4 hasAlpha:YES isPlanar:NO colorSpaceName:NSDeviceRGBColorSpace
        bytesPerRow:w*4 bitsPerPixel:32];
    auto png=[bitmap representationUsingType:NSBitmapImageFileTypePNG properties:@{}];
    assert(([png writeToFile:[NSString stringWithFormat:@"room-%s.png",name] atomically:YES]));
    sg_destroy_view(pass.attachments.colors[0]); sg_destroy_view(pass.attachments.depth_stencil);
    sg_destroy_image(image); sg_destroy_image(depth);
    if (reflected.id) {
        sg_destroy_view(reflection); sg_destroy_view(target);
        sg_destroy_image(reflected);
    }
    return total;
}

static void step(float forward) {
    Controls c{};
    c.forward=forward;
    auto e=rooms::tick(eye,1.f/60,c,!dark,dark,picked,1,0,dark?.7f:.5f);
    if (e==Event::frontOpen) crossed=true;
    if (e==Event::exit) outside=true;
}
static void look(float yaw,float pitch=0) {
    eye.yaw=yaw; eye.pitch=pitch;
    for (int i=0;i<35;++i) step(0);
}
static void walk(float x,float y) {
    for (int i=0;i<360;++i) {
        float dx=x-eye.x,dy=y-eye.y;
        float r=std::hypot(dx,dy);
        if (r<.03f) { look(eye.yaw); return; }
        eye.yaw=std::atan2(dx,dy);
        step(std::min(1.f,r*3));
    }
    std::fprintf(stderr,"Blocked going to %.2f %.2f from %.3f %.3f floor %.3f (%s)\n",
                 x,y,eye.x,eye.y,rooms::height(),rooms::prompt());
    std::abort();
}
static void act(Event e) {
    if (rooms::focus()!=e) {
        std::fprintf(stderr,"Wanted %d at %.3f %.3f got '%s'\n",int(e),eye.x,eye.y,rooms::prompt());
        std::abort();
    }
    assert(rooms::use()==e);
}
static void route() {
    eye.x=0; eye.y=-.88f; eye.yaw=0; eye.pitch=0;
    rooms::begin(eye,Spawn::approach);
    assert(!rooms::inside());
    for (int i=0;i<90;i++) step(1);
    assert(eye.y<.6f);
    act(Event::doorStuck); act(Event::frontLift);
    walk(0,1.5f);
    assert(crossed && rooms::inside() && !rooms::upstairs());
    look(0,-.24f);
    auto unshadowed=photograph("unshadowed",false,false);
    auto shadowed=photograph("shadowed",true,false);
    assert(shadowed<unshadowed);
    look(0,-.45f);
    auto dry=photograph("probe",true,false);
    auto live=photograph("polish");
    assert(live!=dry);
    look(0); photograph("lobby");
    walk(0,3.45f); walk(6.6f,3.45f); walk(6.6f,4.8f);
    look(0); photograph("door"); act(Event::stairOpen);
    for (int i=0;i<6;i++) step(0);
    photograph("swing");
    walk(6.6f,6.7f); walk(7.3f,6.7f);
    assert(rooms::upstairs());
    look(0,.35f); photograph("stairs");
    walk(7.3f,10.5f); assert(std::abs(rooms::height()-2.64f)<.02f);
    walk(5.95f,10.5f); walk(5.95f,6.66f); assert(std::abs(rooms::height()-5.12f)<.02f);
    walk(7.3f,6.66f); walk(7.3f,10.5f);
    walk(5.95f,10.5f); walk(5.95f,6.56f);
    assert(std::abs(rooms::height()-7.6f)<.02f);
    dark=true; look(-1.57f,-.14f); photograph("landing");
    walk(4.2f,6.56f); walk(3.1f,6.82f); look(-1.57f); act(Event::boothOpen);
    walk(3.1f,6.77f); walk(1.15f,6.77f);
    look(-.82f,-.1f); photograph("booth");
    walk(.7f,8.9f);
    struct Prop { const char *label,*name; float x,y; };
    for(auto item:{Prop{"Loupe","loupe",1.47f,9.36f},Prop{"Cassette recorder","recorder",1.52f,8.36f}}){
        float dx=item.x-eye.x,dy=item.y-eye.y;
        look(std::atan2(dx,dy),std::atan2(8.49f-eye.z,std::hypot(dx,dy)));
        constexpr float aspect=16.f/9;
        MarlowDot dots[32]{};
        int n=rooms::dots(eye,aspect,dots,32);
        for(int i=0;i<n;i++)if(!std::strcmp(dots[i].label,item.label)){
            assert(rooms::tap(eye,aspect,dots[i].x,dots[i].y)==Event::examine);
            break;
        }
        assert(rooms::holding());
        for(int i=0;i<30;i++)step(0);
        auto original=photograph(item.name);
        rooms::spin(eye,.27f,-.18f);step(0);
        assert(original!=photograph((std::string(item.name)+"-turned").c_str()));
        rooms::tap(eye,aspect,.5f,.5f);
        for(int i=0;i<30;i++)step(0);
        assert(!rooms::holding());
    }
    rooms::pinch(3);
    for(int i=0;i<60;i++)step(0);
    assert(std::abs(rooms::zoom()-2.6f)<.01f);
    rooms::pinch(.4f);rooms::pinch(0);
    for(int i=0;i<60;i++)step(0);
    assert(std::abs(rooms::zoom()-1)<.01f);
    walk(-6.87f,8.9f);
    look(-1.57f,-.25f); photograph("marks"); act(Event::jamb);
    walk(-6.87f,9.82f); look(-1.57f,-.58f); photograph("phone"); act(Event::phone);
    picked=true; look(-1.57f,-.58f); assert(rooms::focus()!=Event::phone);
    photograph("after");
    walk(-6.9f,8.95f); walk(.74f,8.95f); walk(1.15f,6.78f);
    walk(3.1f,6.78f); walk(4.2f,6.56f); walk(5.95f,6.55f);
    walk(5.95f,10.5f); walk(7.3f,10.5f); walk(7.3f,6.66f);
    walk(5.95f,6.66f); walk(5.95f,10.5f); walk(7.3f,10.5f);
    walk(7.3f,6.7f); walk(6.6f,6.7f); walk(6.6f,3.45f);
    assert(!rooms::upstairs());
    walk(0,3.45f); walk(0,-1.45f);
    assert(outside);
    rooms::end();
    assert(!rooms::active());
}

static void investigate() {
    dark=false; picked=false;
    rooms::begin(eye,Spawn::entrance);
    walk(0,3.5f); walk(2.38f,3.5f); walk(2.38f,9.8f);
    look(0); act(Event::seats);
    walk(0,9.8f); look(-.23f); photograph("fire"); act(Event::fire);
    look(.29f); act(Event::paper);
    rooms::begin(eye,Spawn::stairs);
    assert(rooms::upstairs());
    printf("stairs %.2f %.2f yaw %.2f pitch %.2f\n",eye.x,eye.y,eye.yaw,eye.pitch);
    look(eye.yaw,eye.pitch); photograph("stair-foot");
    dark=true;
    rooms::begin(eye,Spawn::landing);
    assert(rooms::upstairs());
    look(-1.57f);
    for (int i=0;i<130;i++) step(1);
    assert(eye.x<3.9f);
    rooms::begin(eye,Spawn::booth);
    assert(rooms::upstairs() && rooms::height()>7.5f);
    walk(.7f,8.9f); walk(-6.75f,8.9f);
    look(-1.95f,-.25f); act(Event::jamb);
    rooms::end();
}

int main() {
    @autoreleasepool {
        setvbuf(stdout,nullptr,_IONBF,0);
        auto device=MTLCreateSystemDefaultDevice();
        if (!device) return 2;
        sg_desc d{};
        d.environment.metal.device=(__bridge const void*)device;
        d.environment.defaults={SG_PIXELFORMAT_RGBA16F,SG_PIXELFORMAT_DEPTH,1};
        d.logger.func=slog_func;
        d.view_pool_size=256; d.image_pool_size=256;
        d.uniform_buffer_size=8*1024*1024;
        sg_setup(d);
        if (!rooms::load(SG_PIXELFORMAT_RGBA16F,1,true)) return 3;
        route();
        investigate();
        rooms::release();
        sg_shutdown();
        std::puts("Theatre route passed.");
    }
}
