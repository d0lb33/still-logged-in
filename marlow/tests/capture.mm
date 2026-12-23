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
#include "blocks.hpp"
#include "governor.hpp"
#include "means.hpp"
#include <cstring>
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
// The hill's grass: every layer ends where it was sown to, and what a small phone reads of the block stands by itself.
static void grassTest(){
    auto need=[](bool ok,const char* what){if(!ok)throw std::runtime_error(what);};
    const auto geo=readAsset("t_hill.bin");
    need(!geo.empty(),"No hill");
    const auto all=blocks::extent(geo,false),few=blocks::extent(geo,true);
    need(few.parts<all.parts && few.indices<all.indices && few.vertices<all.vertices,"A small phone reads all of the hill. Run tools/cook_city.py");
    uint32_t end=0,most=0,thins[2]={};
    for(uint32_t i=0;i<all.parts;i++){
        blocks::Surface p;
        std::memcpy(&p,geo.data()+12+i*sizeof p,sizeof p);
        need(p.first==end,"The draws of the hill do not follow each other");
        end+=p.count;
        if(i+1==few.parts)need(end==few.indices,"What a small phone reads ends inside a draw");
        if(p.thins()){
            ++thins[i>=few.parts];
            need(p.reach()>=5 && p.reach()<=60 && p.hi[0]-p.lo[0]<20 && p.hi[1]-p.lo[1]<20,"Layers of grass were joined");
        }else need(i<few.parts,"A small phone goes without more than grass");
    }
    need(thins[0] && thins[1] && end==all.indices,"The hill has no grass");
    for(uint32_t i=0;i<few.indices;i++){
        uint32_t k;std::memcpy(&k,geo.data()+all.list+i*4u,4);
        most=std::max(most,k);
    }
    need(most<few.vertices,"What a small phone reads points past its end");
    const float want[]={1,1,.75f,.5f,.4f,.4f};
    for(int i=0;i<6;i++)need(performance::tiers[i].grass==want[i],"Grass of another build of the native game");
    std::printf("grass: %u and %u draws, a small phone reads %.1f of %.1f MB\n",thins[0],thins[1],
        (few.vertices*28.+few.indices*4.)/1e6,(all.vertices*28.+all.indices*4.)/1e6);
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
        // Fewer draws on a warm phone, and fewer again on a small one.
        grassTest();
        auto draws=[&](const char* name){
            picture(p,1440,864,10,name);picture(p,1440,864,10,name); // the first has every pass in it
            return int(sg_query_stats().prev_frame.num_draw);
        };
        sg_enable_stats();
        p.x=-88;p.y=280;p.z=game.ground.height(p.x,p.y)+1.62f;p.pitch=-.35f;p.yaw=.4f;
        performance::governor.mode=0;performance::governor.tier=1;
        const int cool=draws("grass.png");
        performance::governor.tier=4;
        const int warm=draws("grass-warm.png");
        performance::governor.tier=1;
        means::pretend=means::small;
        blocks::release();blocks::load(argc>1);
        const int few=draws("grass-small.png");
        means::pretend=-1;
        blocks::release();blocks::load(argc>1);
        performance::governor={};
        // What Swift lets go of deep inside, and once the memory has run short: City.swift, thin() and lighten().
        auto kept=[&](means::Size size,bool deep,bool tight){
            means::pretend=size;means::pinch=tight;
            blocks::release();blocks::load(true);
            Drive there;there.ground=game.ground;there.driving=false;there.camera=p;
            there.camera.x=0;there.camera.y=9;
            blocks::stream(there,true);
            for(int i=0;i<61;i++)blocks::stream(there,false,deep);
            float far=0;
            for(auto* t:blocks::close())far=std::max(far,t->distance);
            std::printf("blocks: size %d%s%s, %d here, the farthest %.0f m\n",int(size),deep?", deep inside":"",tight?", tight":"",blocks::resident(),far);
            return far;
        };
        const bool thinned=kept(means::small,true,false)<=46 && kept(means::middle,true,false)<=70 && kept(means::small,false,true)<=60 && kept(means::small,false,false)<=105;
        means::pretend=means::pinch=-1;
        blocks::release();blocks::load(argc>1);
        if(!thinned)throw std::runtime_error("A small phone keeps too many blocks");
        sg_disable_stats();
        std::printf("grass: %d draws, warm %d, small phone %d\n",cool,warm,few);
        if(!(warm<cool && few<cool))throw std::runtime_error("The grass does not thin");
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
