// Sam and Jules on their feet, drawn by the production renderer while the real
// drive and companion move them: waiting, walking, running, at the car, getting
// in, seated and seen from outside, walking away; and strangers in borrowed coats.
// Writes what they were told, once a picture, to bodies.txt; tests/parity/people.sh
// has the native game do the same from it. bodies FOLDER [mobile] [time=N]
// tools/test_bodies.sh builds and runs it.
#define crash carbonCrash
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
#include "characters.hpp"
#include "body.hpp"
#include "hud.hpp"
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <stdexcept>
#include <string>
#include <thread>
#include <vector>

namespace prefs { bool calm() { return false; } }
void MarlowInput(MarlowAction,float) {}
void MarlowDestination(float,float) {}
void MarlowTravel(int) {}
using space::V2;using space::V3;
static int chartDot(int x,int y,int k){
    if(y>1100)return (x/4+y/4)%2?230:30;
    if(y>700)return k==(x/256)?200:40;
    return (x/96+y/100*8)*255/63;
}
static Drive game;
static Roads roads;
static std::string folder;
static FILE *script,*numbers;
static bool tells=false;
void peopleSeen(int who,const float* joints,const float* at,float yaw,const float* limbs,int stride,const float* lean,const float* shut,const short* cloth,int points){
    if(!tells)return;
    if(who<0)who=100+int(std::lround((at[0]+14)/.62f+4.5f)); // strangers, by where they were put
    std::fprintf(numbers,"who %d\nat %.6f %.6f %.6f %.6f\nlean %.6f %.6f %.6f %.6f\n",who,at[0],at[1],at[2],3.14159265f-yaw,lean[0],lean[1],shut[0],shut[1]);
    for(int b=0;b<27;b++)std::fprintf(numbers,"row %.6f %.6f %.6f %.6f\n",joints[b*4],joints[b*4+1],joints[b*4+2],joints[b*4+3]);
    // in this file: left arm, right arm, left leg, right leg; whether it is there comes first
    for(int i=0;i<4;i++){
        const float* l=limbs+i*stride;
        const bool on=*reinterpret_cast<const bool*>(l-1);
        std::fprintf(numbers,"limb %d",int(on));
        for(int k=0;k<20;k++)std::fprintf(numbers," %.6f",on?l[k]:0.f);
        std::fprintf(numbers,"\n");
    }
    for(int i=0;i<points;i+=points/40)std::fprintf(numbers,"cloth %d %d %d\n",cloth[i*6],cloth[i*6+1],cloth[i*6+2]);
}
void faceSeen(const float* sky,const float* at,const float* color,int lamps,float calm){
    if(!tells)return;
    std::fprintf(numbers,"face calm %.4f\n",calm);
    for(int i=0;i<9;i++)std::fprintf(numbers,"sky %.5f %.5f %.5f\n",sky[i*4],sky[i*4+1],sky[i*4+2]);
    for(int i=0;i<lamps;i++)std::fprintf(numbers,"lamp %.3f %.3f %.3f %.3f  %.4f %.4f %.4f %.1f\n",at[i*4],at[i*4+1],at[i*4+2],at[i*4+3],color[i*4],color[i*4+1],color[i*4+2],color[i*4+3]);
}
void handSeen(const float* sky,const float* at,const float* color,int lamps){
    if(!tells)return;
    for(int i=0;i<4;i++)std::fprintf(numbers,"hand sky %.5f %.5f %.5f\n",sky[i*4],sky[i*4+1],sky[i*4+2]);
    for(int i=0;i<lamps;i++)std::fprintf(numbers,"hand lamp %.3f %.3f %.3f %.3f  %.4f %.4f %.4f %.1f\n",at[i*4],at[i*4+1],at[i*4+2],at[i*4+3],color[i*4],color[i*4+1],color[i*4+2],color[i*4+3]);
}
static void tell(int who,const body::Stand& b){
    const auto& f=b.folk;const auto& p=b.pose;
    std::fprintf(script,"B %d %.9g %.9g %.9g %.9g %.9g %.9g %.9g %d %d",who,f.at.x,f.at.y,f.at.z,f.yaw,f.walked,f.still,f.time,int(b.posed),int(b.headless));
    if(b.posed){
        auto v=[&](V3 q){std::fprintf(script," %.6f %.6f %.6f",q.x,q.y,q.z);};
        for(auto& h:p.hands){std::fprintf(script," %d",int(!!h));if(h){v(h->at);v(h->fingers);v(h->back);std::fprintf(script," %.5f %.5f %d",h->shut,h->w,int(!!h->elbow));if(h->elbow)v(*h->elbow);}}
        for(auto& s:p.steps){std::fprintf(script," %d",int(!!s));if(s){v(s->ankle);std::fprintf(script," %.6f %.5f %.5f",s->yaw,s->w,s->tilt);}}
        std::fprintf(script," %d",int(!!p.knees));if(p.knees)v(*p.knees);
        v(p.bend);
        std::fprintf(script," %d",int(!!p.look));if(p.look)std::fprintf(script," %.6f %.6f",p.look->x,p.look->y);
        std::fprintf(script," %d",int(!!p.eyes));if(p.eyes){v(p.eyes->at);std::fprintf(script," %.6f",p.eyes->w);}
        std::fprintf(script," %d",int(p.rooted));
    }
    std::fprintf(script,"\n");
}
void phoneSeen(const float* aim,float closer,float bright,float wet,const float* mean,float focus,const float* glass,bool held,float shaded){
    std::fprintf(script,"H %d %.6f %.6f %.6f %.6f %.6f %.4f %.5f %.5f %.5f %.5f %.5f %.4f",int(held),aim[0],aim[1],aim[2],aim[3],closer,bright,wet,mean[0],mean[1],mean[2],focus,shaded);
    for(int i=0;i<8;i++)std::fprintf(script," %.6f",glass[i]);
    std::fprintf(script,"\n");
}
// What is on the phone, in both games: greys, colours, and lines as fine as letters.
static sg_view chart(bool,int,float,float* mean){
    static sg_view view{};
    static float sum[3]{};
    if(!view.id){
        const int cw=768,ch=1664;
        std::vector<unsigned char> px(size_t(cw)*ch*4);
        double all[3]{};
        for(int y=0;y<ch;y++)for(int x=0;x<cw;x++)for(int k=0;k<4;k++){
            const int v=k==3?255:chartDot(x,y,k);
            px[(size_t(y)*cw+x)*4+k]=(unsigned char)v;
            if(k<3)all[k]+=v/255.*v/255.;
        }
        for(int k=0;k<3;k++)sum[k]=float(all[k]/cw/ch);
        size_t at=0;int levels=1;
        for(int a=cw,b=ch;levels<4;levels++,a/=2,b/=2){
            const size_t to=px.size();
            px.resize(to+size_t(a/2)*(b/2)*4);
            for(int y=0;y<b/2;y++)for(int x=0;x<a/2;x++)for(int k=0;k<4;k++){
                auto c=[&](int i,int j){return int(px[at+(size_t(y*2+j)*a+x*2+i)*4+k]);};
                auto light=[&](int i,int j){return std::pow(c(i,j)/255.,2.2);};
                px[to+(size_t(y)*(a/2)+x)*4+k]=(unsigned char)(std::pow((light(0,0)+light(1,0)+light(0,1)+light(1,1))/4,1/2.2)*255+.5);
            }
            at=to;
        }
        sg_image_desc d{};d.width=cw;d.height=ch;d.num_mipmaps=levels;d.pixel_format=SG_PIXELFORMAT_RGBA8;d.data={px.data(),px.size()};
        sg_view_desc v{};v.texture.image=sg_make_image(d);view=sg_make_view(v);
    }
    std::copy_n(sum,3,mean);
    return view;
}
static float clock_=100;
static constexpr int w=1200,h=700;
static sg_image output{};
static sg_view screen{};
static Walk lens;
static std::vector<Roads::Person> folk;
static characters::Pose pose;
static std::vector<double> spent;
static double card=0; // ms on the card, the last picture
static int repeats=0;
// One picture. The camera is ours; the game's own comes back afterwards.
static void picture(bool told=true){
    roads.update(game,0,clock_);
    roads.people=folk;roads.visible.clear();
    const Walk own=game.camera;
    const bool orbit=game.orbit;
    game.camera=lens;game.orbit=false;
    body::jules.headless=false;
    characters::set(pose);
    const auto& c=game.car;
    if(told){
    std::fprintf(script,"F %.5f %.5f %.5f %.5f %.6f %.6f %.6f %.5f %.4f %.4f %d %d %.5f %.5f %.5f %.6f %.6f %.3f\n",clock_,c.x,c.y,c.z,c.yaw,c.pitch,c.roll,c.steer,game.doorSwing(),game.farDoor,
        int(pose.sam==characters::Sam::passenger),int(game.atWheel()),lens.x,lens.y,lens.z,lens.yaw,lens.pitch,lens.fov);
    if(body::sam.there)tell(1,body::sam);
    if(body::jules.there)tell(0,body::jules);
    for(auto& p:folk)std::fprintf(script,"P %d %.5f %.5f %.5f %.6f %.4f %.3f %.5f\n",p.id,p.x,p.y,p.z,3.14159265f-p.yaw,p.walked,p.rest,clock_+float(p.id%97)*1.7f);
    }
    sg_pass pass{};
    pass.attachments.colors[0]=screen;
    const auto from=std::chrono::steady_clock::now();
    street::draw(game,roads,w,h,clock_,pass,true,nullptr);
    id<MTLCommandBuffer> commands=_sg.mtl.cmd_buffer;
    sg_commit();
    spent.push_back(std::chrono::duration<double>(std::chrono::steady_clock::now()-from).count()*1000);
    game.camera=own;game.orbit=orbit;
    [commands waitUntilCompleted];
    card=(commands.GPUEndTime-commands.GPUStartTime)*1000;
}
static void save(const std::string& name){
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
    auto bitmap=[[NSBitmapImageRep alloc] initWithBitmapDataPlanes:&bytes pixelsWide:w pixelsHigh:h bitsPerSample:8 samplesPerPixel:4
        hasAlpha:YES isPlanar:NO colorSpaceName:NSDeviceRGBColorSpace bytesPerRow:stride bitsPerPixel:32];
    NSData* png=[bitmap representationUsingType:NSBitmapImageFileTypePNG properties:@{}];
    [png writeToFile:[NSString stringWithUTF8String:(folder+"/"+name+".png").c_str()] atomically:YES];
}
// Looks at a place from so far off; round: from which side, clockwise from the north.
static void look(V3 at,float round,float far,float up,float fov){
    lens=game.camera;
    lens.x=at.x+std::sin(round)*far;lens.y=at.y+std::cos(round)*far;lens.z=at.z+up;
    lens.yaw=std::atan2(at.x-lens.x,at.y-lens.y);
    lens.pitch=std::atan2(-up,far);lens.roll=0;lens.fov=fov;
}
template<class Step> static void scene(const char* name,int frames,Step&& step){
    spent.clear();
    std::fprintf(script,"S %s\n",name);std::fprintf(numbers,"scene %s\n",name);
    clock_+=5; // everybody starts afresh
    for(int i=0;i<frames;i++){
        clock_+=1/30.f;
        step(i);
        if(!i && !std::strncmp(name,"coats",5))for(int k=0;k<60;k++){picture(false);std::this_thread::sleep_for(std::chrono::milliseconds(20));}
        tells=i%15==14 || i+1==frames;
        if(tells)std::fprintf(numbers,"frame %d\n",i);
        picture();
        tells=false;
    }
    save(name);
    std::sort(spent.begin(),spent.end());
    std::fprintf(script,"E\n");
    if(repeats){
        // With them and without, in turn, for the machine is seldom idle.
        std::vector<double> t,u;
        const auto a=body::jules,b=body::sam;const auto c=folk;const auto d=pose;
        for(int i=0;i<repeats;i++){
            for(int k=0;k<4;k++)picture(false);
            t.push_back(card);
            body::jules.there=body::sam.there=false;folk.clear();pose.sam=characters::Sam::absent;
            for(int k=0;k<4;k++)picture(false);
            u.push_back(card);
            body::jules=a;body::sam=b;folk=c;pose=d;
        }
        std::sort(t.begin(),t.end());std::sort(u.begin(),u.end());
        std::printf("%-10s gpu quick %.2f ms, median %.2f; without people %.2f, %.2f\n",name,t[t.size()/10],t[t.size()/2],u[u.size()/10],u[u.size()/2]);
    }
    std::printf("%-10s ready %d, drawn in %.2f ms, longest %.1f, on the card %.0f MB\n",name,int(body::samReady),spent[spent.size()/2],spent.back(),
        double(((__bridge id<MTLDevice>)sg_mtl_device()).currentAllocatedSize)/1e6);
    std::fflush(stdout);
}
int main(int argc,char** argv){
    @autoreleasepool {
        folder=argc>1?argv[1]:"bodies";
        const bool mobile=argc>2 && !std::strcmp(argv[2],"mobile");
        for(int i=2;i<argc;i++)if(!std::strncmp(argv[i],"time=",5))repeats=std::atoi(argv[i]+5);
        [NSFileManager.defaultManager createDirectoryAtPath:[NSString stringWithUTF8String:folder.c_str()] withIntermediateDirectories:YES attributes:nil error:nil];
        script=std::fopen((folder+"/bodies.txt").c_str(),"w");numbers=std::fopen((folder+"/numbers-cpp.txt").c_str(),"w");
        sg_desc d{};
        d.environment.metal.device=(__bridge const void*)MTLCreateSystemDefaultDevice();
        d.environment.defaults={SG_PIXELFORMAT_RGBA8,SG_PIXELFORMAT_NONE,1};
        d.logger.func=slog_func;
        street::configure(d);sg_setup(d);
        if(!game.load())return 3;
        roads.load();street::load(SG_PIXELFORMAT_RGBA8,mobile);
        sg_image_desc o{};
        o.width=w;o.height=h;o.usage.color_attachment=true;o.pixel_format=SG_PIXELFORMAT_RGBA8;
        output=sg_make_image(o);
        sg_view_desc v{};v.color_attachment.image=output;screen=sg_make_view(v);
        game.ownEyes(false);
        const float dt=1/30.f;
        // The car at the kerb, Jules beside it, Sam a few steps off.
        const V2 spot{-14,-6};
        const float ground=game.ground.height(spot.x,spot.y);
        const V3 at{spot.x,spot.y,ground};
        auto afoot=[&](V2 p,float yaw){
            game.spawn(-40,-16,1.5708f,false);
            game.stand(p.x,p.y,yaw);
            if(!game.onFoot)game.cycleFoot();
        };
        afoot({-16,-9},.4f);
        body::callSam=true;
        look(at,3.14f,3,1.4f,40);
        for(int i=0;i<400 && !body::samReady;i++){clock_+=dt;picture();std::this_thread::sleep_for(std::chrono::milliseconds(5));}
        if(!body::samReady)throw std::runtime_error("Sam was not read");
        std::rewind(script);std::rewind(numbers);
        ftruncate(fileno(script),0);ftruncate(fileno(numbers),0);
        auto& sam=game.sam();
        auto idle=[&]{Controls c;game.update(dt,c);};
        for(float far:{1.f,3.f,9.f}){
            sam.wait(at,.35f);
            const std::string name="wait-"+std::to_string(int(far));
            scene(name.c_str(),far==3?270:90,[&](int){idle();look({at.x,at.y,at.z+(far<2?1.62f:1.0f)},3.14159f+.05f,far,far<2?.02f:.5f,far<2?34:far<4?45:30);});
        }
        auto beside=[&](V3 p,float heading,float far){look({p.x,p.y,p.z+1.0f},heading,far,.5f,42);};
        auto his=[&]{return body::sam.folk.at;};
        // Walking with Jules, and running to catch up.
        afoot({-20,-7},1.5708f);
        sam.wait({-22,-7.5f,game.ground.height(-22,-7.5f)},1.5708f);sam.follow();
        scene("walk",110,[&](int){Controls c;c.forward=.6f;c.analogWalk=true;game.update(dt,c);beside(his(),2.4f,3);});
        afoot({-9,-7},1.5708f);
        sam.wait({-24,-7.5f,game.ground.height(-24,-7.5f)},1.5708f);sam.follow();
        scene("run",60,[&](int){Controls c;c.forward=1;game.update(dt,c);beside(his(),2.4f,3);});
        // To his door, in, and both of them in the car, seen from outside.
        game.spawn(-40,-16,1.5708f,false);
        const auto car=game.frame();
        auto by=[&](float x,float y){const V3 p=car.point({x,y,0});return V3{p.x,p.y,game.ground.height(p.x,p.y)};};
        V3 q=by(-2.6f,1.2f);
        V3 j=by(2.2f,1.4f);
        game.stand(j.x,j.y,1.5708f);
        if(!game.onFoot)game.cycleFoot();
        sam.wait(q,0);sam.goToCar();
        auto door=[&](float far){const V3 p=by(-1.0f,.2f);look({p.x,p.y,p.z+.95f},1.5708f+2.1f,far,.35f,46);};
        for(int i=0;i<400 && sam.state()!=Companion::State::atDoor;i++)idle();
        sam.getIn();
        scene("door",22,[&](int){idle();door(3);});
        scene("halfway",22,[&](int){idle();door(3);});
        for(int i=0;i<200 && sam.state()!=Companion::State::seated;i++)idle();
        // Jules, by the driver's door.
        game.toggleCar();
        auto mine=[&](float far){const V3 p=by(1.0f,.2f);look({p.x,p.y,p.z+.95f},1.5708f-2.1f,far,.35f,46);};
        for(int i=0;i<200 && (game.seating.nearing || game.blend()<.12f);i++)idle();
        game.view=0;pose.sam=characters::Sam::passenger;
        scene("jules-door",7,[&](int){idle();mine(3);});
        scene("jules-half",8,[&](int){idle();mine(3);});
        for(int i=0;i<90;i++)idle();
        const V3 wind=by(0,-.6f);
        scene("seated",40,[&](int){idle();game.view=0;look({wind.x,wind.y,wind.z+1.15f},1.5708f+.45f,3,.35f,40);});
        scene("seated-side",20,[&](int){idle();game.view=0;look({wind.x,wind.y,wind.z+1.15f},1.5708f+1.2f,2.2f,.2f,40);});
        // And from Jules's own place, half a metre from him: how the street falls on his face and his jacket.
        scene("beside",30,[&](int){idle();game.view=1;lens=game.camera;const auto& c=game.car;const V3 e=by(.12f,-.25f);
            lens.x=e.x;lens.y=e.y;lens.z=c.z+1.17f;const V3 h=by(-.36f,.16f);lens.yaw=std::atan2(h.x-e.x,h.y-e.y);lens.pitch=-.30f;lens.roll=0;lens.fov=60;});
        // Jules's hands on the wheel, and with the phone up; then the same phone out in the rain.
        auto within=[&]{game.view=1;lens=game.camera;pose.cabin=true;pose.still=true;pose.box[0]=w;pose.box[1]=h;pose.dots=1;pose.page=chart;};
        scene("hands-wheel",12,[&](int){idle();within();});
        scene("phone-car",75,[&](int){idle();within();pose.phone=characters::Phone::hand;});
        pose.phone=characters::Phone::away;pose.cabin=false;
        // Jules gets out again.
        game.toggleCar();
        for(int i=0;i<20;i++)idle();
        scene("jules-out",24,[&](int){idle();mine(3);});
        for(int i=0;i<200 && (game.driving || game.blend()<1);i++)idle();
        pose.sam=characters::Sam::absent;
        scene("phone-street",75,[&](int){idle();body::jules={};lens=game.camera;pose.phone=characters::Phone::hand;});
        pose=characters::Pose{};
        for(int i=0;i<3;i++){clock_+=dt;picture(false);}
        // Then he does, on his own, and off he goes.
        game.spawn(-40,-16,1.5708f,false);
        game.stand(j.x,j.y,1.5708f);
        sam.sit();sam.getOut(false,true);
        for(int i=0;i<25;i++)idle();
        scene("sam-out",24,[&](int){idle();door(3);});
        for(int i=0;i<200 && sam.state()!=Companion::State::leaving;i++)idle();
        scene("away",75,[&](int){idle();look({his().x,his().y,his().z+1},3.14159f-body::sam.folk.yaw+2.6f,3,.5f,42);});
        sam.remove();
        // Strangers: each figure in each of the coats it can have.
        for(int coat=0;coat<4;coat++){
            folk.clear();
            for(int i=0;i<10;i++){
                Roads::Person p;
                p.id=coat*10+i;p.model=i;p.x=spot.x+(i-4.5f)*.62f;p.y=spot.y+float(i%2)*.9f;p.z=game.ground.height(p.x,p.y);p.yaw=3.14159265f-.1f;p.rest=1;
                folk.push_back(p);
            }
            scene(("coats-"+std::to_string(coat)).c_str(),30,[&](int){idle();body::jules={};look({at.x,at.y,at.z+1},3.14159f,5.6f,.6f,42);std::this_thread::sleep_for(std::chrono::milliseconds(20));});
        }
        folk.clear();
        std::fclose(script);std::fclose(numbers);
        street::release();sg_shutdown();
    }
}
