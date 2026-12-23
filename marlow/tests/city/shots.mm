// The situations of build/parity/swift-city, drawn by our renderer:
// tools/city-shots.sh. Wide and tall, as on a phone.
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
#include "characters.hpp"
#include "hud.hpp"
#include "settings.hpp"
#include <cmath>
#include <cstdio>
#include <stdexcept>
#include <string>

namespace prefs { bool calm() { return false; } } // the app asks the system
static Drive game;
static Roads roads;
static bool showMap=false,native=false;
static float now=0;
void MarlowInput(MarlowAction,float) {}
static float sentX=0,sentY=0;
static int sentTo=-1;
void MarlowDestination(float x,float y) {sentX=x;sentY=y;}
void MarlowTravel(int n) {sentTo=n;}
static void overlay() {
    MarlowState s{};
    s.driving=game.driving;s.canEnter=!game.driving && game.canEnter();s.canLeave=game.driving && game.canLeave();
    s.speedKmh=std::abs(game.car.speed)*3.6f;s.mapOpen=showMap;s.nativeHUD=native && !showMap;
    hud::draw(game,roads,s,99);
}
static void follow(Controls& c) {
    if(!game.driving || !roads.navigating || roads.guide.route.empty())return;
    const auto& r=roads.guide.route;
    size_t i=0;
    while(i+1<r.along.size() && r.along[i]<roads.guide.done+9)i++;
    const float turn=std::remainder(std::atan2(r.points[i].x-game.car.x,r.points[i].y-game.car.y)-game.car.yaw,6.2831853f);
    c.steer=std::clamp(turn*1.6f,-1.f,1.f);
}
static void shot(const char* name,int w,int h) {
    game.setAspect(float(w)/h);
    for(int i=0;i<30 && !showMap;i++){roads.update(game,1.f/60,now+=1.f/60);Controls c;c.throttle=game.driving?.3f:0;follow(c);game.update(1.f/60,c);}
    sg_image_desc d{};
    d.width=w;d.height=h;d.usage.color_attachment=true;d.pixel_format=SG_PIXELFORMAT_RGBA8;
    auto output=sg_make_image(d);
    sg_view_desc v{};v.color_attachment.image=output;
    sg_pass pass{};pass.attachments.colors[0]=sg_make_view(v);
    hud::size(w,h);
    street::draw(game,roads,w,h,now,pass,true,overlay);
    sg_commit();
    auto info=sg_mtl_query_image_info(output);
    id<MTLTexture> src=(__bridge id<MTLTexture>)info.tex[info.active_slot];
    id<MTLCommandQueue> queue=(__bridge id<MTLCommandQueue>)sg_mtl_command_queue();
    auto cmd=[queue commandBuffer];
    const int stride=(4*w+255)&~255;
    auto buffer=[queue.device newBufferWithLength:stride*h options:MTLResourceStorageModeShared];
    auto blit=[cmd blitCommandEncoder];
    [blit copyFromTexture:src sourceSlice:0 sourceLevel:0 sourceOrigin:MTLOriginMake(0,0,0) sourceSize:MTLSizeMake(w,h,1)
        toBuffer:buffer destinationOffset:0 destinationBytesPerRow:stride destinationBytesPerImage:stride*h];
    [blit endEncoding];[cmd commit];[cmd waitUntilCompleted];
    unsigned char* bytes=(unsigned char*)buffer.contents;
    for(int i=3;i<stride*h;i+=4)bytes[i]=255;
    auto bitmap=[[NSBitmapImageRep alloc] initWithBitmapDataPlanes:&bytes pixelsWide:w pixelsHigh:h bitsPerSample:8 samplesPerPixel:4
        hasAlpha:YES isPlanar:NO colorSpaceName:NSDeviceRGBColorSpace bytesPerRow:stride bitsPerPixel:32];
    NSString* path=[NSString stringWithFormat:@"work/city/shots/%s.png",name];
    if(![[bitmap representationUsingType:NSBitmapImageFileTypePNG properties:@{}] writeToFile:path atomically:YES])throw std::runtime_error("PNG write");
    std::printf("%s: %.1f %.1f, %s\n",name,game.lens().x,game.lens().y,roads.guide.hint.c_str());
    sg_destroy_view(pass.attachments.colors[0]);sg_destroy_image(output);
}
static void both(const std::string& name) {
    shot(name.c_str(),1704,786);
    shot((name+"-tall").c_str(),786,1704);
}
static void run(float seconds,Controls c={}) {
    for(int i=0;i<int(seconds*60);i++){if(c.throttle>0)follow(c);roads.update(game,1.f/60,now+=1.f/60);game.update(1.f/60,c);}
}
// A finger on the map, in the points of the picture as it was last drawn.
static void tap(float x,float y,int w,int h) {
    hud::mapContact(7,0,x/w,y/h);hud::mapContact(7,2,x/w,y/h);
    hud::tick(.5f,0,false);hud::size(w,h);overlay();hud::tick(.5f,0,false);
}
static void need(bool ok,const char* what) {if(!ok)throw std::runtime_error(what);}
int main() {
    @autoreleasepool {
        id<MTLDevice> device=MTLCreateSystemDefaultDevice();
        if(!device)return 2;
        sg_desc d{};
        d.environment.metal.device=(__bridge const void*)device;
        d.environment.defaults={SG_PIXELFORMAT_RGBA8,SG_PIXELFORMAT_NONE,1};
        d.logger.func=slog_func;
        street::configure(d);
        sg_setup(d);
        try {
        if(!game.load())return 3;
        roads.load();
        roads.exploring=true;
        street::load(SG_PIXELFORMAT_RGBA8,true);
        hud::load(SG_PIXELFORMAT_RGBA8,true,false);
        roads.begin(game);
        run(2);
        both("01-start");
        // To the car, in, and away down the hill with somewhere to go.
        roads.travel(game,{-95.9f,389.3f});
        run(1);
        roads.head(3,{game.car.x,game.car.y});
        Controls go;go.throttle=.75f;
        run(6.5f,go);
        both("04-driving");
        game.cycleView();
        run(1,go);
        both("06-seat");
        game.cycleView();
        run(1);
        shot("06-bonnet",1704,786);
        game.cycleView();
        // Beside the car on Harbour Street, by the theatre.
        roads.travel(game,{0,-2.4f});
        run(1.2f);
        game.toggleCar();
        run(1.5f);
        both("09-foot");
        roads.head(3,{game.camera.x,game.camera.y});
        roads.update(game,1.f/60,now+=1);
        showMap=true;
        both("12-map");
        showMap=false;hud::size(1704,786);overlay();
        roads.cancel();
        showMap=true;
        both("12-list");
        // The third row, then its first button; the first row, which was found, then its second.
        roads.visited[0]=true;
        shot("12-list",1704,786);
        tap(1300,390,1704,786);
        shot("12-card",1704,786);
        tap(1300,412,1704,786);
        need(std::hypot(sentX-roads.spots()[2].at.x,sentY-roads.spots()[2].at.y)<1,"Show me the way did not arrive");
        tap(1100,80,1704,786);
        shot("12-back",1704,786);
        game.stand(100,-20,0);
        shot("12-far",1704,786);
        tap(1300,100,1704,786);
        shot("12-found",1704,786);
        for(int x=1100;x<1700 && sentTo<0;x+=40)for(int y=250;y<700 && sentTo<0;y+=30)tap(float(x),float(y),1704,786);
        need(sentTo==0,"Go there now did not arrive");
        std::puts("The map's panel answers");
        showMap=false;
        // What stands about in the street, and a car that has knocked it over.
        {
            roads.travel(game,{13.4f,103.8f});
            run(1);
            float best=1e9f,x=0,y=0;
            for(auto& p:vehicles::props){const float l=std::hypot(p.at[0]-game.car.x,p.at[1]-game.car.y);if(l<best && l>6){best=l;x=p.at[0];y=p.at[1];}}
            std::printf("%zu props, the nearest %.1f m off\n",vehicles::props.size(),best);
            const float a=std::atan2(x-game.car.x,y-game.car.y);
            game.stand(x-4*std::sin(a),y-4*std::cos(a),a);
            game.onFoot=0;
            shot("20-props",1704,786);
            const vehicles::Car* c=nullptr;
            for(int i=0;i<900 && !c;i++){run(.1f);for(auto& v:roads.visible)if(v.blink && std::hypot(v.x-game.camera.x,v.y-game.camera.y)<90)c=&v;}
            if(c){
                const float s=std::sin(c->yaw),k=std::cos(c->yaw);
                game.stand(c->x-7*s-3*k,c->y-7*k+3*s,c->yaw+.35f);
                shot("21-indicator",1704,786);
            }
        }
        native=true;
        shot("09-foot-native",1704,786);
        }catch(const std::exception& e){std::fprintf(stderr,"%s\n",e.what());return 1;}
        hud::release();
        street::release();
        sg_shutdown();
    }
}
