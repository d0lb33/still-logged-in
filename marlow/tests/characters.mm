// Offscreen acting test. Run tools/shaders.sh first, then from marlow/
// clang++ -std=c++17 -O2 -fobjc-arc -DSOKOL_METAL -DSOKOL_DEBUG -Ithird_party/sokol
// -Ibuild/generated -Isrc tests/characters.mm src/{characters,drive,walk,assets}.cpp
// -framework AppKit -framework Metal -framework QuartzCore -o build/acting && (cd build && ./acting)
#import <Metal/Metal.h>
#import <AppKit/AppKit.h>
#define SOKOL_LOG_IMPL
#define SOKOL_GFX_IMPL
#include "sokol_log.h"
#include "sokol_gfx.h"
#undef SOKOL_GFX_IMPL
#include "characters.hpp"
#include "roads.hpp"
#include "assets.hpp"
#include <cmath>
#include <cassert>
#include <algorithm>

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
        sg_setup(d);
        assert(game.load());
        load(SG_PIXELFORMAT_RGBA16F,1,true);
        quality(true,768);
        auto& p=game.camera;
        game.car={};game.car.yaw=3.14159265f;
        p.x=.36f;p.y=.18f;p.z=1.18f;
        Pose pose{Sam::passenger,Hand::none,"s.maya",.18f,.56f};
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
        pose={};pose.hand=Hand::phone;
        shot("actor-lift.png",pose,0,0,1.3f);
        for(int i=0;i<3;i++){now+=.1f;update(game,roads,now);sg_commit();}
        shot("actor-phone.png",pose,0,0,1.9f);
        auto ui=readAsset("episode.ui");
        constexpr size_t offset=512*sizeof(float)+2048*2048;
        if(ui.size()>=offset+1536*1536*4){
            sg_image_desc photo{};
            photo.width=photo.height=1536;
            photo.pixel_format=SG_PIXELFORMAT_RGBA8;
            photo.data={ui.data()+offset,1536*1536*4};
            auto image=sg_make_image(photo);
            sg_view_desc v{};v.texture.image=image;
            auto view=sg_make_view(v);
            setPortrait(view);
            pose.calling=true;
            shot("actor-maya.png",pose,0,0,2.1f);
            setPortrait({});
            sg_destroy_view(view);sg_destroy_image(image);
        }
        pose.hand=Hand::torch;set(pose);
        for(int i=0;i<4;i++){now+=.1f;update(game,roads,now);sg_commit();}
        shot("actor-torch.png",pose,0,0,1.9f);
        game.driving=true;game.view=1;p.x=.36f;p.y=.18f;p.z=1.18f;
        pose.hand=Hand::wheel;
        shot("actor-wheel.png",pose,3.14159265f,-.48f,1.48f);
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
        game.reset();game.cycleFoot();
        game.camera.yaw=0;game.facing=3.14159f;
        game.update(.08f,{});
        assert(game.orbit);
        shot("actor-jules-coat.png",{},0,-.22f,2.15f);
        game.cycleFoot();
        game.update(.08f,{});
        shot("actor-jules-close.png",{},0,-.025f,3.f);
        game.cycleFoot();assert(&game.lens()==&game.camera);
        release();sg_shutdown();
    }
}
