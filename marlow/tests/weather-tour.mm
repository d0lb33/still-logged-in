// Two five-second clips from the shipping game cameras. No alternate shaders,
// scripted particle sources or camera paths. Replay walking, gas and look input
// at a fixed cadence so GPU readback time cannot change the simulation.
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
#include "ambience.hpp"
#include "sokol_audio.h"
#include <fstream>
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <filesystem>
#include <stdexcept>

// Supply an offline output device to the actual game mixer. Drain exactly
// one frame of audio per tick, including warm-up ticks that are never saved.
static saudio_desc stream{};
void saudio_setup(const saudio_desc* desc){stream=*desc;stream.sample_rate=44100;} // the device has the last word
bool saudio_isvalid(){return stream.stream_cb!=nullptr;}
int saudio_sample_rate(){return stream.sample_rate;}
void saudio_shutdown(){stream={};}

namespace prefs { bool calm() { return false; } } // the app asks the system
namespace {
constexpr int width=1280, height=720, row=4*width;
constexpr int fps=30, duration=5*fps;
constexpr float east=1.570796327f;
struct Film {
    sg_image output{};
    sg_pass pass{};
    id<MTLBuffer> data;
    id<MTLCommandQueue> queue;
    Film() {
        sg_image_desc d{};
        d.width=width; d.height=height;
        d.usage.color_attachment=true;
        d.pixel_format=SG_PIXELFORMAT_RGBA8;
        output=sg_make_image(d);
        sg_view_desc v{};
        v.color_attachment.image=output;
        pass.attachments.colors[0]=sg_make_view(v);
        queue=(__bridge id<MTLCommandQueue>)sg_mtl_command_queue();
        data=[queue.device newBufferWithLength:row*height options:MTLResourceStorageModeShared];
        if(!data || sg_query_view_state(pass.attachments.colors[0])!=SG_RESOURCESTATE_VALID)
            throw std::runtime_error("Could not allocate film frame");
    }
    ~Film(){
        sg_destroy_view(pass.attachments.colors[0]);
        sg_destroy_image(output);
    }
    void save(const char* dir,int index) {
        auto tex=sg_mtl_query_image_info(output);
        id<MTLTexture> source=(__bridge id<MTLTexture>)tex.tex[tex.active_slot];
        auto cmd=[queue commandBuffer];
        auto blit=[cmd blitCommandEncoder];
        [blit copyFromTexture:source sourceSlice:0 sourceLevel:0 sourceOrigin:MTLOriginMake(0,0,0)
            sourceSize:MTLSizeMake(width,height,1) toBuffer:data destinationOffset:0
            destinationBytesPerRow:row destinationBytesPerImage:row*height];
        [blit endEncoding];
        [cmd commit];
        [cmd waitUntilCompleted];
        if(cmd.error)throw std::runtime_error(cmd.error.localizedDescription.UTF8String);
        auto bytes=static_cast<unsigned char*>(data.contents);
        unsigned long long sum=0;
        for(int i=0;i<row*height;i+=4)sum+=bytes[i];
        if(sum<2ull*width*height || sum>250ull*width*height)throw std::runtime_error("Blank frame");
        auto bitmap=[[NSBitmapImageRep alloc] initWithBitmapDataPlanes:&bytes pixelsWide:width pixelsHigh:height
            bitsPerSample:8 samplesPerPixel:4 hasAlpha:YES isPlanar:NO colorSpaceName:NSDeviceRGBColorSpace
            bytesPerRow:row bitsPerPixel:32];
        NSData* png=[bitmap representationUsingType:NSBitmapImageFileTypePNG properties:@{}];
        auto path=[NSString stringWithFormat:@"%s/frame-%04d.png",dir,index];
        if(![png writeToFile:path atomically:YES])throw std::runtime_error("Could not save PNG");
    }
};

float ease(float a,float b,float t){
    float x=std::clamp((t-a)/(b-a),0.f,1.f);
    return x*x*(3-2*x);
}
void capture(Drive& game,Roads& roads,bool preview){
    const char* dir=preview?"weather-preview":"weather-frames";
    std::filesystem::create_directories(dir);
    Film film;
    ambience::start();
    if(!saudio_isvalid() || stream.num_channels!=2 || stream.sample_rate!=44100)
        throw std::runtime_error("Missing game audio");
    static_assert(44100%fps==0);
    constexpr int count=44100/fps;
    float audio[count*2];
    std::ofstream sound(std::filesystem::path(dir)/"game.f32",std::ios::binary);
    sound.exceptions(std::ios::badbit|std::ios::failbit);
    constexpr int settle=fps;
    constexpr float dt=1.f/fps;
    auto& p=game.camera;
    game.setAspect(float(width)/height);
    for(int clip=0;clip<2;clip++){
        if(clip){
            game.view=1;
            game.spawn(-47,-16,east);
        }else{
            game.spawn(-17,-22,east,false);
            p.x=-7.2f; p.y=-22.4f; p.z=game.ground.height(p.x,p.y)+1.62f;
            p.yaw=.36f; p.pitch=.11f;
        }
        float glance=0,lift=0;
        for(int frame=-settle;frame<duration;frame++) @autoreleasepool {
            float t=frame*dt;
            float time=3.f+(clip*(duration+settle)+frame)*dt;
            Controls controls{};
            if(clip){
                controls.throttle=1-ease(2.55f,3.2f,t);
                controls.brake=.32f*ease(3.5f,4.45f,t);
                float left=-.88f*(ease(1.45f,3.52f,t)-ease(3.65f,4.96f,t));
                float up=.10f*(ease(1.45f,3.52f,t)-ease(3.65f,4.96f,t));
                game.look((left-glance)*400,(lift-up)*400);
                glance=left;lift=up;
            }else{
                float stride=ease(-.16f,.35f,t)*(1-ease(3.25f,4.55f,t));
                controls.forward=.85f*stride;
                controls.right=.32f*stride;
                float yaw=std::atan2(-p.x,-3.f-p.y);
                float pitch=.11f-.36f*ease(.48f,4.8f,t);
                game.look((yaw-p.yaw)*400,(p.pitch-pitch)*400);
            }
            roads.update(game,dt,time);
            game.update(dt,controls);
            street::draw(game,roads,width,height,time,film.pass,true);
            sg_commit();
            ambience::update(dt,game,false,&roads,vehicles::player(game,time).wipePhase);
            stream.stream_cb(audio,count,2);
            if(frame<0)continue;
            // Fade the cut over a few milliseconds to remove discontinuities.
            if(frame==0 || frame==duration-1)for(int i=0;i<count;i++){
                float gain=ease(0,440,frame==0?i:count-1-i);
                audio[i*2]*=gain; audio[i*2+1]*=gain;
            }
            sound.write(reinterpret_cast<const char*>(audio),sizeof audio);
            bool sample=frame%30==0 || frame==duration-1;
            int index=clip*duration+frame;
            if(sample || !preview)film.save(dir,index);
            if(sample){
                std::printf("Frame %04d: camera %.2f %.2f %.2f, speed %.1f km/h\n",
                    index,p.x,p.y,p.z,3.6f*game.car.speed);
                std::fflush(stdout);
            }
        }
    }
}
}

int main(int argc,char** argv){
    if(argc>2 || (argc==2 && std::strcmp(argv[1],"--preview"))){
        std::fprintf(stderr,"Usage: weather-tour [--preview]\n");
        return 1;
    }
    @autoreleasepool {
        id<MTLDevice> device=MTLCreateSystemDefaultDevice();
        if(!device){std::fprintf(stderr,"Metal device unavailable\n");return 2;}
        sg_desc d{};
        d.environment.metal.device=(__bridge const void*)device;
        d.environment.defaults={SG_PIXELFORMAT_RGBA8,SG_PIXELFORMAT_NONE,1};
        d.logger.func=slog_func;
        street::configure(d);
        sg_setup(d);
        Drive game;
        Roads roads;
        if(!game.load())return 3;
        roads.load();
        street::load(SG_PIXELFORMAT_RGBA8,false);
        street::setUltra(true);
        capture(game,roads,argc>1);
        ambience::stop();
        street::release();
        sg_shutdown();
    }
}
