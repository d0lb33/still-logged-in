// Offscreen acting test. Run tools/shaders.sh first, then from marlow/
// clang++ -std=c++17 -O2 -fobjc-arc -DSOKOL_METAL -DSOKOL_DEBUG -Ithird_party/sokol
// -Ibuild/generated -Isrc tests/characters.mm
// src/{walk,assets,renderer,felled,dark,rooms,characters,roads,vehicles,bent,drive,boarding,seating,companion,crash,blocks,atmosphere,pond,glass,rays,hud}.cpp
// -framework AppKit -framework Metal -framework QuartzCore -o build/acting && (cd build && ./acting)
#define crash carbonCrash   // Script.h has one of its own
#import <Metal/Metal.h>
#import <AppKit/AppKit.h>
#undef crash
#define SOKOL_LOG_IMPL
#define SOKOL_GFX_IMPL
#include "sokol_log.h"
#include "sokol_gfx.h"
#undef SOKOL_GFX_IMPL
#include "MarlowBridge.h"
#include "renderer.hpp"
#include "characters.hpp"
#include "roads.hpp"
#include "assets.hpp"
#include <cmath>
#include <cassert>
#include <algorithm>

namespace prefs { bool calm() { return false; } }
void MarlowInput(MarlowAction,float) {}
void MarlowDestination(float,float) {}
void MarlowTravel(int) {}
using namespace characters;
static Drive game;
static Roads roads;
static float now=3;
static unsigned long long shot(const char* name,Pose pose,float yaw,float pitch,float projection,
                               Studio* studio=nullptr){
    constexpr int w=768,h=768;
    const Walk& p=game.lens();
    float eye[4]={p.x,p.y,p.z,now};
    float right[4]={cosf(yaw),-sinf(yaw),0,projection};
    float forward[4]={sinf(yaw)*cosf(pitch),cosf(yaw)*cosf(pitch),sinf(pitch),projection};
    float up[4]={-sinf(pitch)*sinf(yaw),-sinf(pitch)*cosf(yaw),cosf(pitch),1};
    if(studio)characters::studio(*studio,eye,.4f);
    else {set(pose);update(game,roads,now);}
    now+=.1f;
    sg_image_desc d{};
    d.width=w;d.height=h;d.pixel_format=SG_PIXELFORMAT_RGBA16F;
    d.usage.color_attachment=true;
    auto image=sg_make_image(d);
    d.usage.color_attachment=false;d.usage.depth_stencil_attachment=true;
    d.pixel_format=SG_PIXELFORMAT_DEPTH;
    auto depth=sg_make_image(d);
    sg_pass pass{};
    sg_view_desc v{};v.color_attachment.image=image;
    pass.attachments.colors[0]=sg_make_view(v);
    v={};v.depth_stencil_attachment.image=depth;
    pass.attachments.depth_stencil=sg_make_view(v);
    pass.action.colors[0].load_action=SG_LOADACTION_CLEAR;
    pass.action.colors[0].clear_value={.015,.016,.019,1};
    sg_begin_pass(pass);draw(eye,right,forward,up);sg_end_pass();sg_commit();
    auto info=sg_mtl_query_image_info(image);
    id<MTLTexture> src=(__bridge id<MTLTexture>)info.tex[info.active_slot];
    id<MTLCommandQueue> queue=(__bridge id<MTLCommandQueue>)sg_mtl_command_queue();
    auto cmd=[queue commandBuffer];
    auto dst=[queue.device newBufferWithLength:w*h*8 options:MTLResourceStorageModeShared];
    auto blit=[cmd blitCommandEncoder];
    [blit copyFromTexture:src sourceSlice:0 sourceLevel:0 sourceOrigin:MTLOriginMake(0,0,0)
        sourceSize:MTLSizeMake(w,h,1) toBuffer:dst destinationOffset:0
        destinationBytesPerRow:w*8 destinationBytesPerImage:w*h*8];
    [blit endEncoding];[cmd commit];[cmd waitUntilCompleted];
    assert(!cmd.error);
    const auto* hdr=(const __fp16*)dst.contents;
    static auto film=readAsset("film.lut");
    assert(film.size()==48*48*48*8);
    std::vector<unsigned char> bytes(w*h*4);
    size_t visible=0;
    unsigned long long hash=0;
    for(int i=0;i<w*h;i++){
        int index=0;
        for(int c=2;c>=0;c--){
            float k=hdr[4*i+c];
            assert(std::isfinite(k));
            index=index*48+std::clamp(int(std::round((std::log2(std::max(k,.0001f))+11)*47/17)),0,47);
        }
        for(int c=0;c<4;c++)bytes[i*4+c]=film[index*8+2*c+1];
        visible+=hdr[i*4]!=hdr[0];
        hash=hash*31+bytes[i*4];
    }
    auto data=bytes.data();
    auto bitmap=[[NSBitmapImageRep alloc] initWithBitmapDataPlanes:&data pixelsWide:w pixelsHigh:h
        bitsPerSample:8 samplesPerPixel:4 hasAlpha:YES isPlanar:NO colorSpaceName:NSDeviceRGBColorSpace
        bytesPerRow:w*4 bitsPerPixel:32];
    NSData* png=[bitmap representationUsingType:NSBitmapImageFileTypePNG properties:@{}];
    assert([png writeToFile:[NSString stringWithUTF8String:name] atomically:YES]);
    sg_destroy_view(pass.attachments.colors[0]);sg_destroy_view(pass.attachments.depth_stencil);
    sg_destroy_image(image);sg_destroy_image(depth);
    printf("%s (%zu pixels)\n",name,visible);
    assert(visible>1000);
    return hash;
}
int main(){
    @autoreleasepool {
        id<MTLDevice> device=MTLCreateSystemDefaultDevice();
        assert(device);
        sg_desc d{};d.environment.metal.device=(__bridge const void*)device;
        d.environment.defaults={SG_PIXELFORMAT_RGBA8,SG_PIXELFORMAT_NONE,1};
        d.logger.func=slog_func;
        street::configure(d);sg_setup(d);
        assert(game.load());
        roads.load();
        load(SG_PIXELFORMAT_RGBA16F,1,true);
        quality(true,768);
        auto& p=game.camera;
        game.car={};game.car.yaw=3.14159265f;
        p.x=.36f;p.y=.18f;p.z=1.18f;
        Pose pose{Sam::passenger,Phone::away,"s.maya",.18f,.56f};
        auto idle=shot("actor-seat.png",pose,-1.52f,-.08f,3.3f);
        pose.lineSeconds=.6f;
        auto speech=shot("actor-speech.png",pose,-1.52f,-.08f,3.3f);
        assert(idle!=speech);
        float z=game.ground.height(-11.4f,-26.2f);
        p.x=-7.68f;p.y=-16.92f;p.z=z+1.67f;
        pose={};pose.sam=Sam::street;
        shot("actor-stand.png",pose,-2.7616f,-.08f,10.);
        p.x=-10.28f;p.y=-23.41f;
        shot("actor-street.png",pose,-2.7616f,-.245f,3.);
        shot("actor-face.png",pose,-2.7616f,-.02f,14.);
        // Jules's own arms: held upright, on its side, down by the corner, and at the wheel.
        auto settle=[&](int frames){for(int i=0;i<frames;i++){now+=1/30.f;update(game,roads,now);sg_commit();}};
        auto page=[](bool,int,float,float* mean){mean[0]=.3f;mean[1]=.35f;mean[2]=.45f;return sg_view{};};
        pose={};pose.phone=Phone::hand;pose.page=page;pose.box[0]=768;pose.box[1]=768;
        p.fov=62;p.yaw=p.pitch=0;
        const float held=1/std::tan(31*3.14159265f/180);
        set(pose);update(game,roads,now);sg_commit();
        settle(9);
        shot("actor-lift.png",pose,0,0,held);
        settle(70);
        shot("actor-phone.png",pose,0,0,held);
        assert(characters::held().up);
        for(auto& q:characters::held().quad)assert(q[0]>.05f && q[0]<.98f && q[1]>-.02f && q[1]<1.02f);
        pose.touching=true;pose.touch[0]=.25f;pose.touch[1]=.6f;set(pose);settle(20);
        shot("actor-thumb.png",pose,0,0,held);
        pose.touching=false;pose.maya=pose.wide=true;set(pose);settle(90);
        shot("actor-wide.png",pose,0,0,held);
        pose.maya=pose.wide=false;pose.phone=Phone::corner;pose.calling=true;set(pose);settle(90);
        shot("actor-corner.png",pose,0,0,held);
        pose.phone=Phone::away;set(pose);settle(80);
        assert(!characters::held().seen);
        game.driving=true;game.view=1;p.x=.36f;p.y=.18f;p.z=1.18f;p.yaw=3.14159265f;
        pose.phone=Phone::cradle;pose.clamp=true;pose.calling=false;set(pose);settle(30);
        shot("actor-wheel.png",pose,3.14159265f,-.38f,1.48f);
        game.car.steer=.11f;settle(30);
        shot("actor-turn.png",pose,3.14159265f,-.38f,1.48f);
        game.car.steer=0;settle(30);
        assert(windWindow(false));settle(40);
        shot("actor-winder.png",pose,2.3f,-.5f,1.48f);
        p.x=0;p.y=-.71f;p.z=-.04f;
        Studio q;
        q.scripted=true;
        q.light=3;
        q.warm=.4f;
        auto rest=shot("actor-studio.png",{},0,0,4.4f,&q);
        q.weights[30]=.8f;q.weights[14]=1;q.weights[15]=1;
        q.extra[6]=q.extra[7]=1;
        q.glasses=false;
        auto expression=shot("actor-studio-open.png",{},0,0,4.4f,&q);
        assert(rest!=expression);
        q={};q.light=1;q.old=true;
        shot("actor-studio-drive.png",{},0,0,4.4f,&q);
        // Recreate mobile targets in both directions. The same expression
        // and lamp phase should survive a quality round trip.
        q={};q.scripted=true;q.idle=false;q.lookAtMe=false;q.light=1;
        now=4.15f;
        auto approach=shot("actor-drive-near.png",{},0,0,4.4f,&q);
        now=5.f;
        auto passing=shot("actor-drive-pass.png",{},0,0,4.4f,&q);
        assert(approach!=passing);
        quality(false,768);
        now=4.15f;
        shot("actor-drive-mobile.png",{},0,0,4.4f,&q);
        quality(true,768);
        now=4.15f;
        auto repeat=shot("actor-drive-repeat.png",{},0,0,4.4f,&q);
        assert(approach==repeat);
        q={};q.jules=true;q.light=3;q.warm=.45f;q.wet=.32f;
        shot("actor-jules.png",{},0,0,4.4f,&q);
        q.extra[14]=q.extra[15]=1;
        shot("actor-jules-blink.png",{},0,0,4.4f,&q);
        // On foot there are two ways to look: over Jules's shoulder, and out of
        // their own eyes. The key only goes from one to the other and back.
        game.reset();if(!game.onFoot)game.cycleFoot();
        assert(game.onFoot==1);
        game.camera.yaw=0;game.facing=3.14159f;
        for(int i=0;i<20;i++)game.update(.08f,{});
        assert(game.orbit && &game.lens()==&game.shoulder);
        // How they look on foot, in the street's light, is for tests/bodies.mm.
        game.cycleFoot();
        assert(!game.onFoot && !game.orbit && &game.lens()==&game.camera);
        game.update(.08f,{});
        assert(!game.orbit && &game.lens()==&game.camera);
        game.cycleFoot();
        for(int i=0;i<20;i++)game.update(.08f,{});
        assert(game.onFoot==1 && game.orbit && &game.lens()==&game.shoulder);
        // Nobody else's eyes in the story: the key does nothing there.
        game.ownEyes(true);
        game.cycleFoot();
        assert(!game.onFoot && &game.lens()==&game.camera);
        game.ownEyes(false);
        release();sg_shutdown();
    }
}
