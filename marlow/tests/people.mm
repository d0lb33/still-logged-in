// The strangers of the street, stood in front of the production renderer: in
// rows, walking, face by face, from behind, far off and in a car. Pictures go
// to the folder given. The Swift pictures beside them are made from the same
// places (build/parity/people-*.jpg). Run from build/, after tools/shaders.sh.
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
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <functional>
#include <map>
#include <stdexcept>
#include <string>
#include <thread>

namespace prefs { bool calm() { return false; } } // the app asks the system
void MarlowInput(MarlowAction,float) {}
void MarlowDestination(float,float) {}
void MarlowTravel(int) {}
static Drive game;
static Roads roads;
static const vehicles::Car* held=nullptr;
static std::string folder="people";

static unsigned long long shoot(const char* name,std::vector<Roads::Person> folk,float x,float y,float z,float yaw,float pitch,float fov,
                  float go=0,int rounds=40,const std::function<float(int)>& step=nullptr){
    constexpr int w=1200,h=700;
    sg_image_desc d{};
    d.width=w;d.height=h;d.usage.color_attachment=true;d.pixel_format=SG_PIXELFORMAT_RGBA8;
    auto output=sg_make_image(d);
    sg_view_desc v{};
    v.color_attachment.image=output;
    sg_pass pass{};
    pass.attachments.colors[0]=sg_make_view(v);
    auto& p=game.camera;
    double worst=0;
    for(int i=0;i<rounds;i++){
        const float time=step?step(i):10+i/30.f;
        roads.update(game,0,time);
        for(auto& f:folk){
            const float a=3.14159265f-f.yaw;
            f.x+=std::sin(a)*go/30;f.y-=std::cos(a)*go/30;f.walked+=go/30;
        }
        roads.people=folk;
        if(held){auto car=*held;roads.visible={car};}
        if(!step){p.x=x;p.y=y;p.z=z;p.yaw=yaw;p.pitch=pitch;p.roll=0;p.fov=fov;}
        const auto from=std::chrono::steady_clock::now();
        street::draw(game,roads,w,h,time,pass,true,nullptr);
        sg_commit();
        worst=std::max(worst,std::chrono::duration<double>(std::chrono::steady_clock::now()-from).count());
        std::this_thread::sleep_for(std::chrono::milliseconds(20)); // they are read beside the game
    }
    auto info=sg_mtl_query_image_info(output);
    id<MTLTexture> src=(__bridge id<MTLTexture>)info.tex[info.active_slot];
    id<MTLCommandQueue> queue=(__bridge id<MTLCommandQueue>)sg_mtl_command_queue();
    auto cmd=[queue commandBuffer];
    const int stride=(4*w+255)&~255;
    auto buffer=[queue.device newBufferWithLength:stride*h options:MTLResourceStorageModeShared];
    auto blit=[cmd blitCommandEncoder];
    [blit copyFromTexture:src sourceSlice:0 sourceLevel:0 sourceOrigin:MTLOriginMake(0,0,0)
           sourceSize:MTLSizeMake(w,h,1) toBuffer:buffer destinationOffset:0
           destinationBytesPerRow:stride destinationBytesPerImage:stride*h];
    [blit endEncoding];[cmd commit];[cmd waitUntilCompleted];
    if(cmd.error)throw std::runtime_error(cmd.error.localizedDescription.UTF8String);
    unsigned char* bytes=(unsigned char*)buffer.contents;
    unsigned long long total=0;
    for(int k=0;k<h;k++)for(int i=0;i<w*4;i++)total+=bytes[k*stride+i]*(unsigned long long)(1+(i+k*7)%251);
    auto bitmap=[[NSBitmapImageRep alloc] initWithBitmapDataPlanes:&bytes pixelsWide:w pixelsHigh:h
        bitsPerSample:8 samplesPerPixel:4 hasAlpha:YES isPlanar:NO colorSpaceName:NSDeviceRGBColorSpace
        bytesPerRow:stride bitsPerPixel:32];
    NSData* png=[bitmap representationUsingType:NSBitmapImageFileTypePNG properties:@{}];
    const auto path=folder+"/"+name+".png";
    if(![png writeToFile:[NSString stringWithUTF8String:path.c_str()] atomically:YES])throw std::runtime_error("PNG write");
    std::printf("%s, longest picture %.0f ms\n",path.c_str(),worst*1000);
    sg_destroy_view(pass.attachments.colors[0]);sg_destroy_image(output);
    return total;
}
int main(int argc,char** argv){
    @autoreleasepool {
        if(argc>1)folder=argv[1];
        const bool mobile=argc>2 && !std::strcmp(argv[2],"mobile");
        [NSFileManager.defaultManager createDirectoryAtPath:[NSString stringWithUTF8String:folder.c_str()]
            withIntermediateDirectories:YES attributes:nil error:nil];
        id<MTLDevice> device=MTLCreateSystemDefaultDevice();
        if(!device)return 2;
        sg_desc d{};
        d.environment.metal.device=(__bridge const void*)device;
        d.environment.defaults={SG_PIXELFORMAT_RGBA8,SG_PIXELFORMAT_NONE,1};
        d.logger.func=slog_func;
        street::configure(d);
        sg_setup(d);
        if(!game.load())return 3;
        roads.load();
        street::load(SG_PIXELFORMAT_RGBA8,mobile);
        game.spawn(-40,-16,1.5708f);
        const float x=-14,y=-6,ground=game.ground.height(x,y);
        std::printf("ground %.3f\n",ground);
        auto who=[&](int i,float px,float py,float turn,float still){
            Roads::Person p;
            p.id=i;p.model=i%10;p.x=px;p.y=py;p.z=ground;p.yaw=3.14159265f-turn;p.rest=still; // Swift's figure turn
            return p;
        };
        unsigned long long there=0;
        for(int row=0;row<2;row++){
            std::vector<Roads::Person> five;
            for(int i=0;i<5;i++)five.push_back(who(row*5+i,x+(i-2)*.85f,y,0,1));
            auto n=shoot(row?"stand-1":"stand-0",five,x,y-3.4f,ground+1.5f,0,-.14f,45);
            if(n==there)throw std::runtime_error("The same people twice");
            there=n;
            for(auto& p:five){p.rest=0;p.yaw=3.14159265f-.6f;}
            shoot(row?"walk-1":"walk-0",five,x,y-5.2f,ground+1.5f,0,-.14f,45,1);
        }
        for(int i=0;i<10;i++)
            shoot(("face-"+std::to_string(i+1)).c_str(),{who(i,x,y,.35f,1)},x+.05f,y-1,ground+1.62f,0,-.02f,34);
        for(int i:{2,7})
            shoot(("back-"+std::to_string(i+1)).c_str(),{who(i,x,y,2.6f,1)},x,y-1.5f,ground+1.35f,0,-.08f,45);
        std::vector<Roads::Person> crowd;
        for(int i=0;i<10;i++)crowd.push_back(who(i,x+(i-4.5f)*1.1f,y+float(i%3),float(i),1));
        shoot("far",crowd,x-3,y-13,ground+1.6f,.2f,-.04f,40);
        // Jules over the shoulder: setting off, walking, turning, and standing again.
        game.ownEyes(false);
        if(!game.onFoot)game.cycleFoot();
        game.spawn(-40,-16,1.5708f,false);
        game.stand(x,y,.4f);
        float clock=20;
        for(const char* name:{"jules-start","jules-walk","jules-turn","jules-stand"}){
            const bool starts=!std::strcmp(name,"jules-start"),stops=!std::strcmp(name,"jules-stand"),turns=!std::strcmp(name,"jules-turn");
            shoot(name,{},0,0,0,0,0,0,0,starts?12:stops?60:36,[&](int){
                Controls c;
                c.forward=stops?0:.6f;c.analogWalk=true;
                if(turns)game.camera.yaw+=.03f;
                game.update(1/30.f,c);
                return clock+=1/30.f;
            });
        }
        game.cycleFoot();
        // One car of each kind, held where it is, from beside the driver and from in front.
        std::map<std::string,vehicles::Car> kinds;
        const float far[][2]={{-40,-16},{140,72},{-176,170},{0,0},{260,-60}};
        for(auto& place:far){
            game.spawn(place[0],place[1],1.5708f);
            for(int i=0;i<900;i++){
                roads.update(game,1/30.f,20+i/30.f);
                for(auto& car:roads.visible)if(car.driverId)kinds.emplace(car.model,car);
            }
        }
        game.spawn(-40,-16,1.5708f);
        for(const char* kind:{"sedan","hatch","taxi","coupe","pickup","van","lorry","bus"}){
            if(!kinds.count(kind)){std::printf("no %s\n",kind);continue;}
            const auto car=kinds[kind];
            const float c=std::cos(car.yaw),s=std::sin(car.yaw),high=car.z+(car.model=="bus" || car.model=="lorry"?2.f:car.model=="van" || car.model=="pickup"?1.5f:1.25f);
            const float fore=car.model=="bus"?5.f:car.model=="lorry"?3.1f:car.model=="van"?1.3f:.7f;
            held=&car;
            shoot((std::string("car-")+kind).c_str(),{},car.x-1.35f*c+fore*s,car.y+1.35f*s+fore*c,high,car.yaw+2.2f,-.1f,50);
            held=nullptr;
        }
        // Nobody left: what was read whole is let go again.
        auto empty=shoot("empty",{},x-3,y-13,ground+1.6f,.2f,-.04f,40,0,2);
        if(empty==there)throw std::runtime_error("Nobody can be told from somebody");
        street::release();
        sg_shutdown();
    }
}
