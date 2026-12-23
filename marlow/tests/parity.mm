// The production renderer from the very places the native engine was photographed from:
// tests/parity/swift.sh writes the pictures and state.txt, this draws the same cameras.
// parity VIEWS STATE OUTFOLDER [only=a,b] [time=frames]
#include "roads.hpp"        // before AppKit, which has a global pi of its own
#import <Metal/Metal.h>
#import <objc/runtime.h>
#import <AppKit/AppKit.h>
#define SOKOL_LOG_IMPL
#define SOKOL_GFX_IMPL
#include "sokol_log.h"
#include "sokol_gfx.h"
#include "sokol_audio.h"
#undef SOKOL_GFX_IMPL
#include "renderer.hpp"
#include "rooms.hpp"
#include "blocks.hpp"
#include "governor.hpp"
#include "assets.hpp"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <fstream>
#include <map>
#include <set>
#include <sstream>
#include <stdexcept>

namespace prefs { bool calm() { return false; } } // the app asks the system
// Nothing is heard here.
void saudio_setup(const saudio_desc*){}
bool saudio_isvalid(){return false;}
int saudio_sample_rate(){return 44100;}
void saudio_shutdown(){}

namespace {
struct View { std::string name,mode,flags; float n[10]; int w,h; };
struct State { float eye[8],car[5]; };
Drive game;
Roads roads;

struct Target {
    int w,h;
    sg_image image;
    sg_pass pass{};
    Target(int w,int h):w(w),h(h){
        sg_image_desc d{};
        d.width=w; d.height=h; d.usage.color_attachment=true;
        d.pixel_format=SG_PIXELFORMAT_RGBA8;
        image=sg_make_image(d);
        sg_view_desc v{};
        v.color_attachment.image=image;
        pass.attachments.colors[0]=sg_make_view(v);
    }
    ~Target(){sg_destroy_view(pass.attachments.colors[0]);sg_destroy_image(image);}
    void save(const std::string& path){
        auto info=sg_mtl_query_image_info(image);
        id<MTLTexture> from=(__bridge id<MTLTexture>)info.tex[info.active_slot];
        id<MTLCommandQueue> queue=(__bridge id<MTLCommandQueue>)sg_mtl_command_queue();
        int stride=(4*w+255)&~255;
        auto buffer=[queue.device newBufferWithLength:stride*h options:MTLResourceStorageModeShared];
        auto cmd=[queue commandBuffer];
        auto blit=[cmd blitCommandEncoder];
        [blit copyFromTexture:from sourceSlice:0 sourceLevel:0 sourceOrigin:MTLOriginMake(0,0,0)
              sourceSize:MTLSizeMake(w,h,1) toBuffer:buffer destinationOffset:0
              destinationBytesPerRow:stride destinationBytesPerImage:stride*h];
        [blit endEncoding];
        [cmd commit]; [cmd waitUntilCompleted];
        auto* bytes=static_cast<unsigned char*>(buffer.contents);
        for(int i=3;i<stride*h;i+=4)bytes[i]=255;
        auto bitmap=[[NSBitmapImageRep alloc] initWithBitmapDataPlanes:&bytes pixelsWide:w pixelsHigh:h
            bitsPerSample:8 samplesPerPixel:4 hasAlpha:YES isPlanar:NO colorSpaceName:NSDeviceRGBColorSpace
            bytesPerRow:stride bitsPerPixel:32];
        NSData* png=[bitmap representationUsingType:NSBitmapImageFileTypePNG properties:@{}];
        if(![png writeToFile:@(path.c_str()) atomically:YES])throw std::runtime_error("PNG write");
    }
};

// One frame, waited for: how long the GPU was at it, in milliseconds.
// PASSES=1: what each pass took, from the GPU's own clock.
id<MTLCounterSampleBuffer> stamps;
int stamped=0;
IMP begins;
std::vector<std::string> passNames;
id begin(id self,SEL name,MTLRenderPassDescriptor* d){
    if(stamps && stamped<60){
        auto a=d.sampleBufferAttachments[0];
        a.sampleBuffer=stamps;
        a.startOfVertexSampleIndex=stamped*4;a.endOfVertexSampleIndex=stamped*4+1;
        a.startOfFragmentSampleIndex=stamped*4+2;a.endOfFragmentSampleIndex=stamped*4+3;
        ++stamped;
        auto t=d.colorAttachments[0].texture?:d.depthAttachment.texture;
        passNames.push_back(std::to_string(t.width)+"x"+std::to_string(t.height)+" s"+std::to_string(t.sampleCount)+" "+(t.label?t.label.UTF8String:""));
    }
    return reinterpret_cast<id(*)(id,SEL,id)>(begins)(self,name,d);
}
void watchPasses(id<MTLDevice> device){
    if(!std::getenv("PASSES"))return;
    auto d=[MTLCounterSampleBufferDescriptor new];
    for(id<MTLCounterSet> set in device.counterSets)if([set.name isEqualToString:MTLCommonCounterSetTimestamp])d.counterSet=set;
    d.storageMode=MTLStorageModeShared;d.sampleCount=240;
    stamps=[device newCounterSampleBufferWithDescriptor:d error:nil];
    id<MTLCommandBuffer> any=[[device newCommandQueue] commandBuffer];
    Method m=class_getInstanceMethod([any class],@selector(renderCommandEncoderWithDescriptor:));
    begins=method_setImplementation(m,reinterpret_cast<IMP>(begin));
}
void showPasses(){
    if(!stamps)return;
    NSData* data=[stamps resolveCounterRange:NSMakeRange(0,stamped*4)];
    auto t=static_cast<const MTLCounterResultTimestamp*>(data.bytes);
    auto from=t[0].timestamp;
    for(int i=0;i<stamped;i++){
        auto ms=[&](int k){return double(t[i*4+k].timestamp-from)*1e-6;};
        std::printf("  %2d vertex %.2f+%.2f  fragment %.2f+%.2f  %s\n",i,ms(0),ms(1)-ms(0),ms(2),ms(3)-ms(2),passNames[i].c_str());
    }
}
double frame(Target& target,float time,bool traffic){
    stamped=0;passNames.clear();
    roads.update(game,0,time);
    if(!traffic){
        roads.visible.erase(std::remove_if(roads.visible.begin(),roads.visible.end(),
            [](const vehicles::Car& c){return c.driverId!=0 || std::hypot(c.x-game.car.x,c.y-game.car.y)>.5f;}),roads.visible.end());
        roads.people.clear();
    }
    street::draw(game,roads,target.w,target.h,time,target.pass,true);
    id<MTLCommandBuffer> commands=_sg.mtl.cmd_buffer;
    sg_commit();
    [commands waitUntilCompleted];
    if(commands.error)throw std::runtime_error(commands.error.localizedDescription.UTF8String);
    return (commands.GPUEndTime-commands.GPUStartTime)*1000;
}

void start(id<MTLDevice> device,bool mobile){
    sg_desc d{};
    d.environment.metal.device=(__bridge const void*)device;
    d.environment.defaults={SG_PIXELFORMAT_RGBA8,SG_PIXELFORMAT_NONE,1};
    d.logger.func=slog_func;
    street::configure(d);
    sg_setup(d);
    street::load(SG_PIXELFORMAT_RGBA8,mobile);
    performance::governor={};
    watchPasses(device);
    if(mobile)performance::governor.review(0,0,false);          // Automatic on a cool phone, as in the native picture
    street::setUltra(true);
}
}

int main(int argc,char** argv){
    @autoreleasepool {
        if(argc<4)return 2;
        std::set<std::string> only;
        int repeats=0;
        for(int i=4;i<argc;i++){
            std::string a=argv[i];
            if(a.rfind("only=",0)==0){std::stringstream s(a.substr(5));std::string n;while(std::getline(s,n,','))only.insert(n);}
            if(a.rfind("time=",0)==0)repeats=std::stoi(a.substr(5));
        }
        std::map<std::string,State> states;
        {
            std::ifstream f(argv[2]);std::string line;
            while(std::getline(f,line)){
                std::stringstream s(line);std::string name;State v;s>>name;
                for(float& x:v.eye)s>>x;
                for(float& x:v.car)s>>x;
                if(s)states[name]=v;
            }
        }
        std::vector<View> views;
        {
            std::ifstream f(argv[1]);std::string line;
            while(std::getline(f,line)){
                if(line.empty() || line[0]=='#')continue;
                std::stringstream s(line);View v;s>>v.name>>v.mode;
                for(int i=0;i<8;i++)s>>v.n[i];
                s>>v.w>>v.h>>v.flags;
                if(s && states.count(v.name) && (only.empty() || only.count(v.name)))views.push_back(v);
            }
        }
        id<MTLDevice> device=MTLCreateSystemDefaultDevice();
        if(!device || !game.load())return 3;
        roads.load();
        for(bool mobile:{false,true}){
            bool any=false;
            for(auto& v:views)any|=(v.flags.find("mobile")!=std::string::npos)==mobile;
            if(!any)continue;
            start(device,mobile);
            for(auto& v:views)if((v.flags.find("mobile")!=std::string::npos)==mobile)@autoreleasepool {
                const State& to=states[v.name];
                const bool foot=v.mode=="foot",traffic=v.flags.find("traffic")!=std::string::npos;
                game.setAspect(float(v.w)/v.h);
                game.view=v.mode=="cabin"?1:v.mode=="bonnet"?2:0;
                game.spawn(to.car[0],to.car[1],to.car[3],!foot);
                game.car.speed=to.car[4];
                game.car.vx=std::sin(to.car[3])*to.car[4];game.car.vy=std::cos(to.car[3])*to.car[4];
                auto& e=game.camera;
                e.x=to.eye[0];e.y=to.eye[1];e.z=to.eye[2];
                e.yaw=to.eye[3];e.pitch=to.eye[4];e.roll=to.eye[5];e.fov=to.eye[6];
                Target target(v.w,v.h);
                rooms::house(true);     // free roam has the lobby lights on, as episode.cpp does
                const float time=to.eye[7],warm=4;
                std::vector<double> times; // paced like a game, or the chip changes its clock between frames
                // The same seconds of rain on the glass and in the puddles before the picture is taken.
                const bool run=v.flags.find("run")!=std::string::npos;
                const struct { Car car; decltype(game.camera) camera; } there{game.car,game.camera};
                for(int i=0;i<int(warm*60);i++){
                    // The car comes the last seconds of the way, so that its spray hangs where it would.
                    if(run){
                        float left=std::min(1.6f,warm-(i+1)/60.f),dx=there.car.vx*left,dy=there.car.vy*left;
                        game.car.x=there.car.x-dx;game.car.y=there.car.y-dy;
                        e.x=there.camera.x-dx;e.y=there.camera.y-dy;
                        float s=std::sin(there.car.yaw),c=std::cos(there.car.yaw);
                        for(int k=0;k<4;k++){
                            auto& w=game.car.wheels[k];
                            float side=k%2?.71f:-.71f,ahead=k<2?1.3f:-1.3f;
                            w.x=game.car.x+c*side+s*ahead;w.y=game.car.y-s*side+c*ahead;w.spray=.15f;
                        }
                    }
                    frame(target,time-warm+(i+1)/60.f,traffic);
                }
                target.save(std::string(argv[3])+"/"+v.name+".png");
                for(int i=0;i<repeats;i++,usleep(9000))times.push_back(frame(target,time+(i+1)/60.f,traffic));
                std::sort(times.begin(),times.end());
                showPasses();
                if(times.empty())std::printf("%s %d\n",v.name.c_str(),street::renderWidth());
                else std::printf("%s gpu quick %.2f ms, median %.2f, p90 %.2f at %d wide\n",v.name.c_str(),times[times.size()/10],times[times.size()/2],times[times.size()*9/10],street::renderWidth());
                std::fflush(stdout);
            }
            street::release();
            sg_shutdown();
        }
    }
    return 0;
}
