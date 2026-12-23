// The production renderer from the very places the native engine was photographed from:
// tests/parity/swift.sh writes the pictures and state.txt, this draws the same cameras.
// parity VIEWS STATE OUTFOLDER [only=a,b] [time=frames]
#include "roads.hpp"        // before AppKit, which has a global pi of its own
#define crash carbonCrash     // and a crash
#import <Metal/Metal.h>
#import <objc/runtime.h>
#import <AppKit/AppKit.h>
#undef crash
#define SOKOL_LOG_IMPL
#define SOKOL_GFX_IMPL
#include "sokol_log.h"
#include "sokol_gfx.h"
#include "sokol_audio.h"
#undef SOKOL_GFX_IMPL
#include "renderer.hpp"
#include "enlarge.hpp"
#include "rooms.hpp"
#include "blocks.hpp"
#include "governor.hpp"
#include "means.hpp"
#include "assets.hpp"
#include "crash.hpp"
#include "characters.hpp"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <filesystem>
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
std::vector<vehicles::Car> guests; // one of the town's cars, for its own picture
bool followed=false;               // guests are all the traffic there was in the native game

// Paths of the command line are meant from where we were started (lay() below goes elsewhere).
std::string from(const std::string& path){
    static const auto here=std::filesystem::current_path();
    return (here/path).string();
}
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
    void save(const std::string& name){
        const auto path=from(name);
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
    if(stamps || !std::getenv("PASSES"))return; // once: a second time it would call itself for ever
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
    if(followed){roads.visible.clear();roads.people.clear();}
    else if(!traffic){
        roads.visible.erase(std::remove_if(roads.visible.begin(),roads.visible.end(),
            [](const vehicles::Car& c){return c.driverId!=0 || std::hypot(c.x-game.car.x,c.y-game.car.y)>.5f;}),roads.visible.end());
        roads.people.clear();
    }
    roads.visible.insert(roads.visible.end(),guests.begin(),guests.end());
    street::draw(game,roads,target.w,target.h,time,target.pass,true);
    id<MTLCommandBuffer> commands=_sg.mtl.cmd_buffer;
    sg_commit();
    [commands waitUntilCompleted];
    if(commands.error)throw std::runtime_error(commands.error.localizedDescription.UTF8String);
    return (commands.GPUEndTime-commands.GPUStartTime)*1000;
}

// The pictures the app itself has, as tools/apple.sh laid them for the phone and for the Mac: the
// native game's own. build/content holds smaller plain copies for Windows; CONTENT=plain takes those.
void lay(bool mobile){
    static const std::filesystem::path build=from("");
    const char* wish=std::getenv("CONTENT");
    const auto app=build/(mobile?"phone":"macos");
    const auto cooked=build/"content/vehicles.bin",laid=app/"content/vehicles.bin";
    if((wish && std::string(wish)=="plain") || !std::filesystem::exists(laid)){std::filesystem::current_path(build);return;}
    if(std::filesystem::exists(cooked) && std::filesystem::last_write_time(cooked)>std::filesystem::last_write_time(laid))
        std::printf("STALE: %s is older than build/content, run tools/apple.sh\n",app.c_str());
    std::filesystem::current_path(app);
}
void start(id<MTLDevice> device,bool mobile){
    lay(mobile);
    sg_desc d{};
    d.environment.metal.device=(__bridge const void*)device;
    d.environment.defaults={SG_PIXELFORMAT_RGBA8,SG_PIXELFORMAT_NONE,1};
    d.logger.func=slog_func;
    street::configure(d);
    sg_setup(d);
    if(std::getenv("SMALL"))means::pretend=means::small;
    street::load(SG_PIXELFORMAT_RGBA8,mobile);
    performance::governor={};
    watchPasses(device);
    enlarge::wanted=!std::getenv("PLAIN"); // PLAIN=1: only stretched, as where there is no MetalFX
    if(mobile)performance::governor.review(0,0,false);          // Automatic on a cool phone, as in the native picture
    street::setUltra(true);
}
}

// What a crash left in the native game (the notes of a patched Harness/blow.swift):
// parity damage NOTES OUT.png W H [mobile] [time=frames] [whole] [away], whole: the same without the damage,
// away: after a trip so far that the blocks were streamed out and in again
int damage(int argc,char** argv){
    if(argc<6)return 2;
    bool mobile=false,whole=false,away=false;
    int repeats=0;
    for(int i=6;i<argc;i++){
        const std::string a=argv[i];
        mobile|=a=="mobile";whole|=a=="whole";away|=a=="away";
        if(a.rfind("time=",0)==0)repeats=std::stoi(a.substr(5));
    }
    float eye[7]={},car[5]={};
    crash::Scene scene;
    std::ifstream f(argv[2]);std::string line;
    while(std::getline(f,line)){
        std::stringstream s(line);std::string what;s>>what;
        auto v3=[&](space::V3& v){s>>v.x>>v.y>>v.z;};
        auto turn=[&](space::Quat& q){s>>q.x>>q.y>>q.z>>q.w;};
        if(what=="shot")for(float& x:eye)s>>x;
        else if(what=="car")for(float& x:car)s>>x;
        else if(what=="down"){crash::Down d{};int loose;s>>d.post>>loose>>d.lamp>>d.kink>>d.way.x>>d.way.y;v3(d.foot);v3(d.at);v3(d.middle);turn(d.q);d.loose=loose;scene.downs.push_back(d);}
        else if(what=="bit"){crash::Bit b;s>>b.shape;v3(b.at);turn(b.q);scene.bits.push_back(b);}
        else if(what=="stain"){crash::Stain t;v3(t.at);s>>t.yaw>>t.size>>t.much>>t.seed>>t.kind;scene.stains.push_back(t);}
        else if(what=="spark"){crash::Spark t;v3(t.at);s>>t.size;v3(t.color);scene.sparks.push_back(t);}
        else if(what=="jet"){crash::Jet j;v3(j.at);s>>j.hard>>j.age;scene.jets.push_back(j);}
        else if(what=="steam"){crash::Steam j;v3(j.at);s>>j.hard;scene.steam.push_back(j);}
        else if(what=="dead"){crash::V4 l;s>>l.x>>l.y;scene.deadLamps.push_back(l);}
        else if(what=="lamps"){ // of the car: its metal is new here, only its light is not
            scene.cars.emplace_back();auto& h=scene.cars.back();
            h.bones=crash::bones("halden");h.harm.version=1;
            for(const auto& p:h.bones->at)h.harm.joints.emplace_back(p,0);
            for(int i=0;i<10;i++)h.lamps[i]={(i%2?-1.f:1.f)*(i<2?.479f:.62f),i<4?-2.17f:2.16f,i<4?.678f:.748f};
            for(float& x:h.harm.lamps)s>>x;
        }
        else if(what=="blind"){int i;s>>i;scene.blindSignals.push_back(i);}
        if(!s && !s.eof())throw std::runtime_error("Bad note: "+line);
    }
    scene.bitsVersion=1;
    id<MTLDevice> device=MTLCreateSystemDefaultDevice();
    if(!device || !game.load())return 3;
    roads.load();
    start(device,mobile);
    {
        Target target(std::stoi(argv[4]),std::stoi(argv[5]));
        game.setAspect(float(target.w)/target.h);
        game.spawn(car[0],car[1],car[3],false);
        game.car.x=car[0];game.car.y=car[1];game.car.yaw=car[3];
        auto& e=game.camera;
        e.x=eye[0];e.y=eye[1];e.z=eye[2];e.yaw=eye[3];e.pitch=eye[4];e.roll=0;e.fov=eye[5];
        rooms::house(true);
        for(int i=0;i<150;i++)frame(target,eye[6]-3+i/60.f,false);
        auto weigh=[&](const char* when){std::printf("%s %.1f MB on the chip\n",when,device.currentAllocatedSize/1e6);};
        auto clock=[&](const char* when){
            if(!repeats)return;
            std::vector<double> times;
            for(int i=0;i<repeats;i++,usleep(9000))times.push_back(frame(target,eye[6]+(i+1)/60.f,false));
            std::sort(times.begin(),times.end());
            std::printf("%s gpu quick %.2f ms, median %.2f, p90 %.2f\n",when,times[times.size()/10],times[times.size()/2],times[times.size()*9/10]);
        };
        weigh("whole");clock("whole");
        if(!whole)crash::scene=scene;
        for(int i=0;i<31;i++){frame(target,eye[6]-.5f+i/60.f,false);usleep(3000);}
        if(away){
            auto here=[]{std::vector<int> out;for(auto* t:blocks::close())out.push_back(t->index);return out;};
            const auto near=here();
            auto go=[&](float x,float y,int frames){
                e.x=eye[0]+x;e.y=eye[1]+y;game.car.x=car[0]+x;game.car.y=car[1]+y;
                for(int i=0;i<frames;i++){frame(target,eye[6],false);usleep(3000);}
            };
            go(260,150,500);
            const auto then=here();
            int still=0;
            for(int t:near)still+=int(std::count(then.begin(),then.end(),t));
            go(0,0,500);
            std::printf("away: %d blocks in full before, %d of them still held there, %d in full again\n",int(near.size()),still,int(here().size()));
        }
        target.save(argv[3]);
        weigh("damaged");clock("damaged");
        crash::scene.clear();
        for(int i=0;i<700;i++)frame(target,eye[6]+i/60.f,false);
        weigh("mended");clock("mended");
    }
    street::release();
    sg_shutdown();
    return 0;
}

// In the rooms, or at their front doors: what of the doors, the lamp in the hand and the lights a player would have there.
void stand(const View& v,Walk& eye){
    const Walk to=eye;
    const bool torch=v.flags.find("torch")!=std::string::npos;
    const auto at=v.flags.find("door=");
    const float open=at==std::string::npos?0:std::stof(v.flags.substr(at+5));
    using rooms::Spawn;
    rooms::end();
    if(v.mode=="front"){
        eye.x=0;eye.y=-.88f;eye.yaw=0;
        rooms::begin(eye,Spawn::approach);
        const Controls still{};
        const Walk door=eye;
        for(int k=0;k<4 && open>0 && rooms::frontOpening()<=0;k++){ // it sticks, then it gives
            rooms::use(eye);
            for(int i=0;i<1500 && rooms::frontOpening()<=0;i++){rooms::tick(eye,.002f,still,torch,false,false);eye=door;}
        }
        for(int i=0;i<4000 && rooms::frontOpening()<open-.002f;i++)rooms::tick(eye,.001f,still,torch,false,false);
    }else rooms::begin(eye,v.mode=="lobby"?Spawn::entrance:v.mode=="stairs"?Spawn::stairs:v.mode=="landing"?Spawn::landing:Spawn::booth);
    eye=to;
    rooms::house(v.flags.find("lit")!=std::string::npos); // up there they take their time to come on, and eyes to get used to them
    for(int i=0;i<60 && v.mode!="front";i++){
        eye.yaw=to.yaw;eye.pitch=to.pitch;
        rooms::tick(eye,.05f,Controls{},torch,v.mode=="landing",false);
    }
    eye=to;
}

int main(int argc,char** argv){
    @autoreleasepool {
        if(argc>1 && std::string(argv[1])=="damage")return damage(argc,argv);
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
                const bool hall=v.mode=="front" || v.mode=="lobby" || v.mode=="stairs" || v.mode=="landing" || v.mode=="booth";
                performance::governor={}; // tier=4: a warm phone, tier=0: a cool one that can do more, as in swift.swift
                if(auto at=v.flags.find("tier=");at!=std::string::npos){performance::governor.mode=0;performance::governor.tier=v.flags[at+5]-'0';}
                else if(mobile)performance::governor.review(0,0,false);
                const bool foot=v.mode=="foot" || hall,traffic=v.flags.find("traffic")!=std::string::npos;
                game.setAspect(float(v.w)/v.h);
                game.farDoor=v.flags.find("fardoor")!=std::string::npos;
                guests.clear();followed=false;
                if(auto at=v.flags.find("car=");at!=std::string::npos){
                    vehicles::Car c;
                    const float yaw=v.n[2]*.0174532925f;
                    c.model=v.flags.substr(at+4,v.flags.find(',',at)-at-4);
                    c.x=v.n[0]+std::sin(yaw)*v.n[4];c.y=v.n[1]+std::cos(yaw)*v.n[4];c.z=game.ground.height(c.x,c.y);
                    c.yaw=yaw-1.5707963f;c.lights=1;c.driverId=0;
                    if(c.model!="mine")guests.push_back(c);
                }
                game.view=v.mode=="cabin"?1:v.mode=="bonnet"?2:0;
                game.spawn(to.car[0],to.car[1],to.car[3],!foot);
                game.car.speed=to.car[4];
                game.car.vx=std::sin(to.car[3])*to.car[4];game.car.vy=std::cos(to.car[3])*to.car[4];
                auto& e=game.camera;
                e.x=to.eye[0];e.y=to.eye[1];e.z=to.eye[2];
                e.yaw=to.eye[3];e.pitch=to.eye[4];e.roll=to.eye[5];e.fov=to.eye[6];
                Target target(v.w,v.h);
                rooms::end();
                if(hall)stand(v,e);
                else for(int i=0;i<30;i++)rooms::settleDoors(.1f); // the film of the last room is gone from the lens, as in the game
                rooms::house(!hall || v.flags.find("lit")!=std::string::npos); // free roam has the lobby lights on, as episode.cpp does
                const float time=to.eye[7],warm=4;
                std::vector<double> times; // paced like a game, or the chip changes its clock between frames
                // The same seconds of rain on the glass and in the puddles before the picture is taken.
                const bool run=v.flags.find("run")!=std::string::npos;
                const struct { Car car; decltype(game.camera) camera; } there{game.car,game.camera};
                // The car and the eye as they went in the native game, picture by picture.
                std::ifstream trail(from(argv[2]).substr(0,from(argv[2]).find_last_of('/')+1)+v.name+".trail");
                characters::wheelHands=false;
                for(int i=0;i<int(warm*60);i++){
                    // The car comes the last seconds of the way, so that its spray hangs where it would.
                    float n[51];int got=0;
                    // (Not >> for the numbers: it stops at one too small for a float.)
                    std::string row,word;std::getline(trail,row);std::istringstream words(row);
                    while(got<51 && words>>word)n[got++]=std::strtof(word.c_str(),nullptr);
                    if(got==51){
                        auto& c=game.car;
                        c.x=n[0];c.y=n[1];c.z=n[2];c.yaw=n[3];c.vx=n[4];c.vy=n[5];c.speed=n[6];c.rpm=n[7];c.gear=int(n[8]);c.load=n[9];
                        c.steer=n[10]/15;c.braking=n[11]>0;c.pitch=n[12];c.roll=n[13];
                        e.x=n[14];e.y=n[15];e.z=n[16];e.yaw=n[17];e.pitch=n[18];e.roll=n[19];e.fov=n[20];
                        for(int k=0;k<4;k++){
                            const float* w=n+21+k*7;auto& to=c.wheels[k];
                            to.x=w[0];to.y=w[1];to.z=w[2];to.spray=w[3];to.steer=w[4];to.turned=w[5];to.travel=w[6];
                        }
                        c.spin=c.wheels[0].turned;c.ahead=n[49];c.aside=n[50];
                        int cars=0;words>>cars;
                        guests.clear();followed=true;
                        for(int k=0;k<cars;k++){
                            vehicles::Car o;float q[13];
                            words>>o.model>>o.driverId;
                            for(float& x:q){words>>word;x=std::strtof(word.c_str(),nullptr);}
                            o.x=q[0];o.y=q[1];o.z=q[2];o.yaw=q[3];o.pitch=q[4];o.roll=q[5];o.speed=q[6];o.steer=-q[7];o.spin=q[8];
                            const int on=int(q[9]);
                            o.lights=on&1;o.brake=on>>1&1;o.blink=(on&12)==12?2:on&8?1:on&4?-1:0;
                            std::copy_n(q+10,3,o.paint);
                            guests.push_back(o);
                        }
                    }else if(run){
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
