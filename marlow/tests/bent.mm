// Cars after a crash, from the very places the native game was photographed
// from. The notes say what a patched Harness/blow.swift saw: its camera, every
// car, where each joint went, what is left of the lamps and the glass.
// bent NOTES OUT.png W H [mobile] [whole] [time=frames] [warm=frames]
#include "roads.hpp"        // before AppKit, which has a global pi of its own
#include "bent.hpp"
#include "characters.hpp"
#define crash carbonCrash     // and a crash
#import <Metal/Metal.h>
#import <AppKit/AppKit.h>
#undef crash
#define SOKOL_LOG_IMPL
#define SOKOL_GFX_IMPL
#include "sokol_log.h"
#include "sokol_gfx.h"
#include "sokol_audio.h"
#undef SOKOL_GFX_IMPL
#include "renderer.hpp"
#include "rooms.hpp"
#include "governor.hpp"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <fstream>
#include <sstream>
#include <stdexcept>

namespace prefs { bool calm() { return false; } } // the app asks the system
// Nothing is heard here.
void saudio_setup(const saudio_desc*){}
bool saudio_isvalid(){return false;}
int saudio_sample_rate(){return 44100;}
void saudio_shutdown(){}

namespace {
using space::V3;
Drive game;
Roads roads;
std::vector<vehicles::Car> cars;
vehicles::Car own;

struct Target {
    int w,h;
    sg_image image;
    sg_pass pass{};
    Target(int w,int h):w(w),h(h) {
        sg_image_desc d{};
        d.width=w;d.height=h;d.usage.color_attachment=true;d.pixel_format=SG_PIXELFORMAT_RGBA8;
        image=sg_make_image(d);
        sg_view_desc v{};
        v.color_attachment.image=image;
        pass.attachments.colors[0]=sg_make_view(v);
    }
    ~Target() {sg_destroy_view(pass.attachments.colors[0]);sg_destroy_image(image);}
    void save(const char* path) {
        auto info=sg_mtl_query_image_info(image);
        id<MTLTexture> from=(__bridge id<MTLTexture>)info.tex[info.active_slot];
        id<MTLCommandQueue> queue=(__bridge id<MTLCommandQueue>)sg_mtl_command_queue();
        const int stride=(4*w+255)&~255;
        auto buffer=[queue.device newBufferWithLength:stride*h options:MTLResourceStorageModeShared];
        auto cmd=[queue commandBuffer];
        auto blit=[cmd blitCommandEncoder];
        [blit copyFromTexture:from sourceSlice:0 sourceLevel:0 sourceOrigin:MTLOriginMake(0,0,0) sourceSize:MTLSizeMake(w,h,1)
              toBuffer:buffer destinationOffset:0 destinationBytesPerRow:stride destinationBytesPerImage:stride*h];
        [blit endEncoding];
        [cmd commit];[cmd waitUntilCompleted];
        auto* bytes=static_cast<unsigned char*>(buffer.contents);
        for(int i=3;i<stride*h;i+=4)bytes[i]=255;
        auto bitmap=[[NSBitmapImageRep alloc] initWithBitmapDataPlanes:&bytes pixelsWide:w pixelsHigh:h bitsPerSample:8
            samplesPerPixel:4 hasAlpha:YES isPlanar:NO colorSpaceName:NSDeviceRGBColorSpace bytesPerRow:stride bitsPerPixel:32];
        if(![[bitmap representationUsingType:NSBitmapImageFileTypePNG properties:@{}] writeToFile:@(path) atomically:YES])throw std::runtime_error("PNG write");
    }
};
double frame(Target& target,float time) {
    roads.update(game,0,time);
    roads.people.clear();
    roads.visible=cars;
    game.car.x=own.x;game.car.y=own.y;game.car.z=own.z;game.car.yaw=own.yaw;game.car.pitch=own.pitch;game.car.roll=own.roll;
    street::draw(game,roads,target.w,target.h,time,target.pass,true);
    id<MTLCommandBuffer> commands=_sg.mtl.cmd_buffer;
    sg_commit();
    [commands waitUntilCompleted];
    if(commands.error)throw std::runtime_error(commands.error.localizedDescription.UTF8String);
    return (commands.GPUEndTime-commands.GPUStartTime)*1000;
}
// A pose given as the car's own X, Y, Z and place.
void pose(std::istream& s,vehicles::Car& c) {
    V3 x,y,z,p;
    for(V3* v:{&x,&y,&z,&p})s>>v->x>>v->y>>v->z;
    c.x=p.x;c.y=p.y;c.z=p.z;
    c.pitch=-std::asin(space::clamp(y.z,-1,1));
    c.yaw=space::pi-std::atan2(-y.x,y.y);
    c.roll=std::atan2(x.z,z.z);
}
struct Notes {float eye[8]={};int view=0;crash::Scene scene;};
Notes read(const char* path) {
    Notes out;
    V3 side,along,up;
    std::ifstream f(path);
    std::string line;
    while(std::getline(f,line)) {
        std::stringstream s(line);
        std::string what;
        s>>what;
        if(what=="shot") {for(float& x:out.eye)s>>x;s>>out.view;}
        else if(what=="car") {const auto here=s.tellg();s>>side.x>>side.y>>side.z>>along.x>>along.y>>along.z>>up.x>>up.y>>up.z;s.seekg(here);pose(s,own);s>>own.speed>>own.lights>>own.steer>>own.brake;}
        else if(what=="auto") {
            vehicles::Car c;
            int blink;
            s>>c.driverId>>c.model;pose(s,c);
            s>>c.lights>>c.brake>>blink>>c.spin>>c.steer>>c.paint[0]>>c.paint[1]>>c.paint[2]>>c.speed;
            c.steer=-c.steer;c.blink=blink==3?2:blink==1?-1:blink==2?1:0;
            cars.push_back(c);
        }else if(what=="dead") {
            crash::V4 l;
            s>>l.x>>l.y;
            out.scene.deadLamps.push_back(l);
        }else if(what=="harm") {
            crash::Hurt h;
            std::string kind;
            std::size_t n;
            s>>h.id>>kind>>h.harm.version>>h.harm.leaks>>n;
            h.bones=crash::bones(kind);
            if(!h.bones || h.bones->at.size()!=n)throw std::runtime_error("Other joints than the native game has");
            h.harm.joints.resize(n);
            for(auto& j:h.harm.joints)s>>j.x>>j.y>>j.z>>j.w;
            s>>n;h.harm.rub.resize(n);
            for(float& r:h.harm.rub)s>>r;
            for(float& l:h.harm.lamps)s>>l;
            for(auto& k:h.harm.cracks)s>>k.x>>k.y>>k.z>>k.w;
            for(auto& l:h.lamps)s>>l.x>>l.y>>l.z;
            for(int i=0;i<4;i++)s>>h.wheelMove[i].x>>h.wheelMove[i].y>>h.wheelMove[i].z>>h.wheelTurn[i];
            s>>h.steam;
            if(h.id==-1 && h.steam>0) {                          // Roam.dress: out of the radiator, wherever that is now
                const auto m=crash::moved(*h.bones,h.harm,V3(0,-1.72f,.80f));
                const V3 q(m.x,-1.72f+m.y,.80f+m.z);
                V3 at(own.x,own.y,own.z);
                at=at+side*q.x+along*q.y+up*q.z;
                out.scene.steam.push_back({at,h.steam});
            }
            out.scene.cars.push_back(h);
        }
        if(!s && !s.eof())throw std::runtime_error("Bad note: "+what);
    }
    return out;
}
}

int main(int argc,char** argv) {
    @autoreleasepool {
        if(argc<5)return 2;
        bool mobile=false,whole=false;
        int repeats=0,warm=180;     // warm: where the wipers are when the picture is taken
        characters::Pose pose;      // sam: beside the driver. street: where he waits
        for(int i=5;i<argc;i++) {
            const std::string a=argv[i];
            mobile|=a=="mobile";whole|=a=="whole";
            if(a=="sam")pose.sam=characters::Sam::passenger;
            if(a=="street")pose.sam=characters::Sam::street;
            if(a.rfind("time=",0)==0)repeats=std::stoi(a.substr(5));
            if(a.rfind("warm=",0)==0)warm=std::stoi(a.substr(5));
        }
        id<MTLDevice> device=MTLCreateSystemDefaultDevice();
        if(!device || !game.load())return 3;
        roads.load();
        const auto notes=read(argv[1]);
        sg_desc d{};
        d.environment.metal.device=(__bridge const void*)device;
        d.environment.defaults={SG_PIXELFORMAT_RGBA8,SG_PIXELFORMAT_NONE,1};
        d.logger.func=slog_func;
        street::configure(d);
        sg_setup(d);
        street::load(SG_PIXELFORMAT_RGBA8,mobile);
        performance::governor={};
        if(mobile)performance::governor.review(0,0,false);          // Automatic on a cool phone
        street::setUltra(true);
        {
            Target target(std::stoi(argv[3]),std::stoi(argv[4]));
            game.setAspect(float(target.w)/target.h);
            game.view=notes.view;
            game.spawn(own.x,own.y,own.yaw,own.lights>0);
            game.car.speed=own.speed;game.car.braking=own.brake>0;
            auto& e=game.camera;
            const float *eye=notes.eye,at=eye[7];
            e.x=eye[0];e.y=eye[1];e.z=eye[2];e.yaw=eye[3];e.pitch=eye[4];e.roll=eye[5];e.fov=eye[6];
            rooms::house(true);
            characters::set(pose);
            for(int i=0;i<warm;i++)frame(target,at-1+(i-warm)/60.f);        // the panes get wet
            const auto weigh=[&](const char* when) {
                std::printf("%s: %.1f MB on the chip, bent cars %.1f\n",when,double(device.currentAllocatedSize)/1e6,double(bent::bytes())/1e6);
            };
            const auto clock=[&](const char* when) {
                if(!repeats)return;
                std::vector<double> times; // paced like a game, or the chip changes its clock between frames
                for(int i=0;i<repeats;i++,usleep(9000))times.push_back(frame(target,at+i/60.f));
                std::sort(times.begin(),times.end());
                std::printf("%s: gpu quick %.2f ms, median %.2f, p90 %.2f\n",when,times[times.size()/10],times[times.size()/2],times[times.size()*9/10]);
            };
            weigh("whole");clock("whole");
            if(!whole)crash::scene=notes.scene;
            for(int i=0;i<60;i++) {frame(target,at-1+i/60.f);usleep(4000);}
            target.save(argv[2]);
            weigh("bent");clock("bent");
            if(repeats) {
                bent::busy=true;clock("written for every picture");bent::busy=false;
                crash::scene.clear();
                for(int i=0;i<1200;i++) {frame(target,at+i/60.f);usleep(9000);}
                weigh("mended");clock("mended");
            }
        }
        street::release();
        sg_shutdown();
    }
    return 0;
}
