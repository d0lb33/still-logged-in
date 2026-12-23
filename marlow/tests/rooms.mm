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
#include "body.hpp"
#include "MarlowBridge.h"
#include <cstring>
#include "assets.hpp"
#include "drive.hpp"

#include <algorithm>
#include <chrono>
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
    assert(rooms::use(eye)==e);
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

// Jules's hand on the doors, as if the arms were in memory: what the hand does and
// when, and that every door still does what it does without one.
struct Hand { int clips=0; float last=-1,most=0; bool seen=false; };
static Hand handled(float seconds,float forward=0) {
    Hand h;
    Controls c{}; c.forward=forward;
    for (int i=0;i<int(seconds*60);i++) {
        auto e=rooms::tick(eye,1.f/60,c,!dark,dark,picked,1,0,dark?.7f:.5f);
        if (e==Event::frontOpen) crossed=true;
        const auto& d=body::door;
        if (d.clip==body::DoorWork::none) { if (h.seen) break; continue; }
        h.seen=true; h.clips|=1<<int(d.clip);
        assert(d.frame>=h.last); h.last=d.frame;             // the clip never runs backwards
        const auto p=d.at.at;
        if (d.frame<=80) h.most=std::max(h.most,std::hypot(p.x-eye.x,p.y-eye.y));  // after that it lets go
        assert(std::isfinite(p.x+p.y+p.z) && h.most<1.05f);
    }
    return h;
}
static void doors() {
    using W=body::DoorWork;
    dark=picked=crossed=outside=false;
    body::handFree=true;
    eye.x=0; eye.y=-.88f; eye.yaw=0; eye.pitch=0;
    rooms::begin(eye,Spawn::approach);
    for (int i=0;i<90;i++) step(1);
    // Stuck: the hand is asked first, and the door answers once it is there.
    assert(rooms::focus()==Event::doorStuck && rooms::use(eye)==Event::none);
    int answers=0;
    Hand h;
    for (int i=0;i<150;i++) {
        const auto e=rooms::tick(eye,1.f/60,{},true,false,false,1,0,.5f);
        if (e==Event::doorStuck) { answers++; assert(body::door.clip!=W::none); }
        if (body::door.clip!=W::none) { h.seen=true; h.clips|=1<<int(body::door.clip); h.last=body::door.frame; }
    }
    assert(answers==1 && h.seen && body::door.clip==W::none && rooms::frontOpening()<.02f);
    assert(h.clips==1<<int(W::push));
    std::printf("stuck: pushed, last frame %.0f\n",h.last);
    // Lifted: it goes.
    assert(rooms::focus()==Event::frontLift && rooms::use(eye)==Event::none);
    h=handled(2.5f);
    assert(h.seen && h.last>=130); for (int i=0;i<60;i++) step(0);
    assert(rooms::frontOpening()>.95f);
    std::printf("lifted: last frame %.0f, reached %.2f m\n",h.last,h.most);
    // Nobody is caught by the open doors, in or out, a little to the side of them or
    // looking a little past them.
    int walks=0,steps=0;
    double spent=0,slowest=0;
    for (int out=0;out<2;out++) for (int i=-6;i<=6;i++) for (int turn=-2;turn<=2;turn++) {
        eye.x=0; eye.y=-.88f; eye.yaw=0; eye.pitch=0;
        rooms::begin(eye,Spawn::entrance);
        outside=false;
        if (!out) { rooms::leave(); eye.x=i*.1f; eye.y=-1.05f; eye.yaw=turn*.12f; eye.pitch=0; rooms::begin(eye,Spawn::approach); }
        else {
            walk(0,1.7f); walk(i*.1f,1.7f);
            eye.yaw=3.1415927f+turn*.12f;
        }
        int n=0;
        const auto from=std::chrono::steady_clock::now();
        const auto there=[&]{ return out?outside:eye.y>.75f; };
        while (!there() && n++<480) {
            const auto a=std::chrono::steady_clock::now();
            step(1);
            const double ms=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-a).count();
            slowest=std::max(slowest,ms);
        }
        spent+=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-from).count(); steps+=n;
        if (!there()) { std::fprintf(stderr,"Caught going %s from %.1f turned %.2f at %.2f %.2f\n",out?"out":"in",i*.1f,turn*.12f,eye.x,eye.y); std::abort(); }
        walks++;
    }
    std::printf("%d walks through the open doors, nobody caught; %.3f ms a picture, %.2f at worst\n",walks,spent/steps,slowest);
    // The knob of the stair door, and one that is locked.
    body::handFree=true;
    eye.yaw=0; rooms::begin(eye,Spawn::entrance);
    walk(0,3.45f); walk(6.6f,3.45f); walk(6.6f,4.8f); look(0);
    assert(rooms::focus()==Event::stairOpen && rooms::use(eye)==Event::none);
    answers=0; h={};
    for (int i=0;i<150;i++) {
        const auto e=rooms::tick(eye,1.f/60,{},true,false,false,1,0,.5f);
        answers+=e==Event::stairOpen;
        if (body::door.clip!=W::none) { h.seen=true; h.clips|=1<<int(body::door.clip); h.last=std::max(h.last,body::door.frame); }
    }
    assert(answers==1 && h.clips==1<<int(W::pull) && h.last>=148);
    std::printf("stair door: pulled, last frame %.0f\n",h.last);
    // Tapped again it is pulled to, and falls shut; and once more it opens.
    for (int i=0;i<120;i++) step(0);
    const auto touch=[](float x,float y,float z) {      // a finger on a place in the world
        const float u=x-eye.x,v=y-eye.y,w=z-eye.z,across=u*std::cos(eye.yaw)-v*std::sin(eye.yaw),far=u*std::sin(eye.yaw)+v*std::cos(eye.yaw);
        const float ahead=far*std::cos(eye.pitch)+w*std::sin(eye.pitch),up=w*std::cos(eye.pitch)-far*std::sin(eye.pitch);
        const float k=std::tan(eye.fov*.00872665f);
        return 1<<int(rooms::tap(eye,16.f/9,.5f+.5f*across/ahead/(k*16/9),.5f-.5f*up/ahead/k));
    };
    const auto told=[](float seconds) { int n=0; for (int i=0;i<int(seconds*60);i++) n|=1<<int(rooms::tick(eye,1.f/60,{},true,false,false,1,0,.5f)); return n; };
    const auto bit=[](Event e){ return 1<<int(e); };
    walk(6.1f,5.3f); look(1.3f,-.1f);
    int said=touch(6.97f,5.6f,1.6f)|told(3);           // the open leaf, which stands into the lobby
    assert((said&bit(Event::doorClose)) && (said&bit(Event::stairShut)) && !(said&bit(Event::stairOpen)));
    look(.6f); photograph("shut-again");
    said=touch(6.6f,6.07f,1.6f); said|=told(3);
    assert((said&bit(Event::stairOpen)) && !(said&bit(Event::stairShut)));
    walk(6.6f,5.3f); walk(6.6f,6.7f);
    // The front doors: both leaves, and out in the street they stay as they were left.
    rooms::begin(eye,Spawn::entrance);
    walk(0,3.f); walk(0,1.9f); look(-2.05f,-.1f);
    assert(rooms::frontOpening()==1);
    said=touch(-1.05f,1.35f,1.6f); said|=told(3);
    assert((said&bit(Event::frontShut)) && rooms::frontOpening()==0);
    look(-2.8f,-.1f); said=touch(-.4f,.75f,1.6f); said|=told(3);
    assert((said&bit(Event::frontLift)) && rooms::frontOpening()==1);
    walk(0,1.f); outside=false; for (int i=0;i<240 && !outside;i++) { eye.yaw=3.1415927f; step(1); }
    assert(outside);
    rooms::leave(); for (int i=0;i<300;i++) assert(rooms::settleDoors(1.f/60)==Event::none);
    assert(rooms::frontOpening()==1);
    rooms::shut(); assert(rooms::frontOpening()==0);
    rooms::end();
    std::puts("tapped shut and open again");
    // The hand has something else to do half way: the door opens all the same.
    rooms::begin(eye,Spawn::entrance);
    walk(0,3.45f); walk(6.6f,3.45f); walk(6.6f,4.8f); look(0);
    assert(rooms::use(eye)==Event::none);
    for (int i=0;i<4;i++) step(0);
    body::handFree=false;
    answers=0;
    for (int i=0;i<90;i++) answers+=rooms::tick(eye,1.f/60,{},true,false,false,1,0,.5f)==Event::stairOpen;
    assert(answers==1 && body::door.clip==W::none);
    // And one pulled open with a finger: the hand stays until it is lifted.
    body::handFree=true;
    rooms::begin(eye,Spawn::entrance);
    walk(0,3.45f); walk(6.6f,3.45f); walk(6.6f,5.3f); look(0,-.2f);
    bool taken=false; float at=0;
    for (float y=.2f;y<.95f && !taken;y+=.05f) for (float x=.1f;x<.95f && !taken;x+=.05f) if ((taken=rooms::grab(eye,16.f/9,x,y))) at=x;
    assert(taken);
    for (int i=0;i<60;i++) { rooms::pull(eye,16.f/9,(at<.5f?1:-1)*(i<4?.004f:0),0); step(0);}
    assert(body::door.clip==W::pull && body::door.frame==80);
    rooms::letGo();
    h=handled(1.5f);
    assert(body::door.clip==W::none);
    std::puts("pulled with a finger, and let go");
    // Put away in the middle of it: nothing is left hanging in the air.
    rooms::begin(eye,Spawn::entrance);
    walk(0,3.45f); walk(6.6f,3.45f); walk(6.6f,4.8f); look(0);
    rooms::use(eye); for (int i=0;i<20;i++) step(0);
    rooms::end();
    assert(body::door.clip==W::none);
    body::handFree=false;
}

// The laptop on the sound desk tells the story's hour: another minute, another picture.
static void hour() {
    dark=picked=false;
    rooms::begin(eye,Spawn::entrance);
    eye.x=4.5f; eye.y=6.6f; eye.yaw=1.5708f; eye.pitch=-.42f; eye.z=1.28f;
    rooms::laptop(23*60+7); auto a=photograph("laptop-2307");
    rooms::laptop(23*60+7); assert(photograph("laptop-again")==a);
    const auto from=std::chrono::steady_clock::now();
    rooms::laptop(23*60+52);
    std::printf("a new minute takes %.2f ms\n",std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-from).count());
    assert(photograph("laptop-2352")!=a);
    rooms::end();
}

// Nobody runs in here, and nobody is slower going backwards (Game.step).
static void pace() {
    for (float way:{1.f,-1.f}) {
        eye.yaw=0; rooms::begin(eye,Spawn::entrance);
        if (way<0) { walk(0,3.4f); eye.yaw=0; }
        Controls c{}; c.forward=way; c.sprint=c.analogWalk=true;
        auto go=[&](int n) { const float was=eye.y; for (int i=0;i<n;i++) rooms::tick(eye,1.f/60,c,true,false,false,1,0,.5f); return std::abs(eye.y-was)/n*60; };
        go(40);
        const float v=go(20);
        std::printf("full stick %+.0f: %.2f m/s\n",way,v);
        assert(std::abs(v-1.75f)<.06f);
        c.forward=0; go(30);
        assert(go(10)<.001f);
    }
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
        doors();
        hour();
        pace();
        rooms::release();
        sg_shutdown();
        std::puts("Theatre route passed.");
    }
}
