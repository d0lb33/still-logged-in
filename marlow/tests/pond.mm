// Read back the production solver on a Mac. The city terrain is real; a
// constant water plate makes the reference road uniformly deep or dry.
#define crash carbonCrash   // Script.h has one of its own
#import <Metal/Metal.h>
#undef crash
#define SOKOL_LOG_IMPL
#define SOKOL_GFX_IMPL
#include "sokol_log.h"
#include "sokol_gfx.h"
#undef SOKOL_GFX_IMPL
#include "assets.hpp"
#include "pond.hpp"
#include "roads.hpp"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <array>

// Use known pivots instead of loading the car meshes in this isolated test.
void vehicles::wheelContacts(const vehicles::Car& c,float (&xy)[4][2]) {
    for(int i=0;i<4;i++){
       xy[i][0]=c.x+(i&1 ? .82f:-.82f);
       xy[i][1]=c.y+(i<2 ? 1.3f:-1.3f);
    }
}

struct Field {
    sg_image image;
    sg_view view;
    Field(int width,int height,sg_pixel_format format,const void* p,size_t length){
        sg_image_desc d{};
        d.width=width;
        d.height=height;
        d.pixel_format=format;
        d.data={p,length};
        image=sg_make_image(d);
        sg_view_desc v{};
        v.texture.image=image;
        view=sg_make_view(v);
    }
    ~Field(){ sg_destroy_view(view); sg_destroy_image(image); }
};

struct Frame {
    using Bytes=std::array<_Float16,4>;
    id<MTLBuffer> read;
    int n;
    Frame(){
        auto texture=sg_mtl_query_image_info(sg_query_view_image(pond::view()));
        auto source=(__bridge id<MTLTexture>)texture.tex[texture.active_slot];
        n=int(source.width);
        assert(source.height==source.width && source.pixelFormat==MTLPixelFormatRGBA16Float);
        auto queue=(__bridge id<MTLCommandQueue>)sg_mtl_command_queue();
        read=[queue.device newBufferWithLength:n*n*8 options:MTLResourceStorageModeShared];
        auto cmd=[queue commandBuffer];
        auto blit=[cmd blitCommandEncoder];
        [blit copyFromTexture:source sourceSlice:0 sourceLevel:0 sourceOrigin:MTLOriginMake(0,0,0)
                   sourceSize:MTLSizeMake(n,n,1) toBuffer:read destinationOffset:0
                   destinationBytesPerRow:n*8 destinationBytesPerImage:n*n*8];
        [blit endEncoding];
        [cmd commit]; [cmd waitUntilCompleted];
        assert(!cmd.error);
        for(int i=0;i<n*n;i++){
            auto b=static_cast<Bytes*>(read.contents)[i];
            for(float value:b) assert(std::isfinite(value));
            assert(std::abs(float(b[2]))<.051f && b[3]>=0 && b[3]<=1);
        }
    }
    Bytes at(float x,float y) const {
        auto slot=[&](float p){return (int(std::floor(p*n/24))%n+n)%n;};
        return static_cast<Bytes*>(read.contents)[slot(x)+slot(y)*n];
    }
};

void test(bool mobile) {
    auto map=readAsset("weather.bin");
    Field terrain(1408,1040,SG_PIXELFORMAT_RGBA16F,map.data()+8,map.size()-8);
    uint32_t low=0x66666666,high=0xffffffff;
    Field water(1,1,SG_PIXELFORMAT_RGBA8,&low,4);
    Field dry(1,1,SG_PIXELFORMAT_RGBA8,&high,4);
    Drive d;
    Roads roads;
    d.camera.x=0;d.camera.y=-15;
    pond::load(mobile);
    float time=0;
    float step=-2;
    auto plate=water.view;
    auto tick=[&](float dt=1.f/60){
        pond::update(d,roads,time+=dt,plate,terrain.view,0,-15,step);
        sg_commit();
    };
    tick();
    assert(Frame().at(0,-15)[2]==0);
    step=time+.01f;
    tick();
    Frame shoes;
    auto foot=shoes.at(0,-15);
    printf("%d cells, foot h=%g foam=%g\n",shoes.n,float(foot[2]),float(foot[3]));
    assert(foot[2]<-.006f && foot[3]>.18f);
    // Moving the viewer must not move the water.
    d.camera.x=3;
    d.camera.y=-13;
    tick();
    auto shifted=Frame().at(0,-15);
    assert(shifted[3]>.16f && shifted[3]<foot[3]);
    // The original pressure impulse has faded but the crest is travelling.
    for(int i=0;i<30;i++)tick();
    auto ring=Frame().at(.26,-15);
    printf("ring at .26 m: slope=%g h=%g\n",float(ring[0]),float(ring[2]));
    assert(std::abs(float(ring[0]))>.005f);
    // The same texel gets a new world cell after moving an entire window.
    d.camera.x+=24;
    tick();
    assert(Frame().at(24,-15)[3]==0);
    d.camera.x=0;
    d.driving=true;
    for(int i=0;i<4;i++) {
        d.car.wheels[i].x=float(i)-2;
        d.car.wheels[i].y=-16;
    }
    vehicles::Car car;
    car.x=5;car.y=-14;car.model="sedan";
    roads.visible.push_back(car);
    tick();
    for(int i=0;i<6;i++){
        for(auto& w:d.car.wheels)w.y+=.2f;
        roads.visible[0].y+=.1f;
        tick();
    }
    Frame tracks;
    auto player=tracks.at(-1,-15.4);
    auto other=tracks.at(5-.82f,-14-1.3f+.3f);
    printf("tracks h=%g foam=%g traffic h=%g foam=%g\n",float(player[2]),float(player[3]),float(other[2]),float(other[3]));
    assert(player[3]>.1f && player[2]<-.01f);
    assert(other[3]>.1f && other[2]<-.005f);
    for(int i=0;i<120;i++)tick(.066f);
    assert(Frame().at(-1,-15.4)[3]<.001f);
    // A long pause resets stale waves. No fresh impulse should affect dry ground.
    plate=dry.view;
    d.driving=false;
    tick(2);
    step=time+.01f;
    tick();
    auto bare=Frame().at(0,-15);
    assert(bare[2]==0 && bare[3]==0);
    pond::release();
}

int main(){
    @autoreleasepool{
        id<MTLDevice> device=MTLCreateSystemDefaultDevice();
        if(!device){fprintf(stderr,"Metal unavailable\n");return 2;}
        sg_desc d{};
        d.environment.metal.device=(__bridge const void*)device;
        d.environment.defaults={SG_PIXELFORMAT_RGBA8,SG_PIXELFORMAT_NONE,1};
        d.logger.func=slog_func;
        sg_setup(d);
        test(false);test(true);
        sg_shutdown();
        puts("pond OK");
    }
}
