// Every page of the two phones, each as one picture and with the places that can be
// pressed on it: the same pages, states and names as Swift's own sheet makes.
// phone_pages OUT [compare: spots.json of the Swift game]
#import <AppKit/AppKit.h>
#import <Metal/Metal.h>
#define SOKOL_LOG_IMPL
#define SOKOL_GFX_IMPL
#include "sokol_log.h"
#include "sokol_gfx.h"
#undef SOKOL_GFX_IMPL
#include "story_ui.hpp"
#include "characters.hpp"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <map>
#include <stdexcept>

namespace prefs { bool calm() { return false; } }
namespace {
using namespace story;
using handset::App;
using std::string;
string out;
NSArray* swift;
int pages=0,worse=0,places=0;

void save(sg_image image,const string& path){
    auto info=sg_query_image_desc(image);
    const int w=info.width,h=info.height,stride=(4*w+255)&~255;
    auto metal=sg_mtl_query_image_info(image);
    id<MTLTexture> src=(__bridge id<MTLTexture>)metal.tex[metal.active_slot];
    id<MTLCommandQueue> queue=(__bridge id<MTLCommandQueue>)sg_mtl_command_queue();
    auto cmd=[queue commandBuffer];
    auto buffer=[queue.device newBufferWithLength:stride*h options:MTLResourceStorageModeShared];
    auto blit=[cmd blitCommandEncoder];
    [blit copyFromTexture:src sourceSlice:0 sourceLevel:0 sourceOrigin:MTLOriginMake(0,0,0) sourceSize:MTLSizeMake(w,h,1)
                 toBuffer:buffer destinationOffset:0 destinationBytesPerRow:stride destinationBytesPerImage:stride*h];
    [blit endEncoding];[cmd commit];[cmd waitUntilCompleted];
    unsigned char* bytes=(unsigned char*)buffer.contents;
    auto map=[[NSBitmapImageRep alloc] initWithBitmapDataPlanes:&bytes pixelsWide:w pixelsHigh:h bitsPerSample:8 samplesPerPixel:4
        hasAlpha:YES isPlanar:NO colorSpaceName:NSDeviceRGBColorSpace bytesPerRow:stride bitsPerPixel:32];
    if(![[map representationUsingType:NSBitmapImageFileTypePNG properties:@{}] writeToFile:@((path).c_str()) atomically:YES])
        throw std::runtime_error("Cannot write "+path);
}
Story s;
void shot(const char* name,bool maya,int how=characters::nearPage){
    @autoreleasepool {
        static float scale=3;
        storyui::repaint();
        float mean[3];
        auto view=storyui::page(maya,how,scale,mean);
        if(!view.id)throw std::runtime_error(string(name)+" has no page");
        sg_commit();
        save(sg_query_view_image(view),out+"/"+name+".png");
        pages++;
        if(how!=characters::nearPage)return;
        for(NSDictionary* q in swift)if([q[@"page"] isEqual:@(name)]){
            auto& sh=storyui::shell(maya);
            if(string([q[@"layer"] UTF8String])!=sh.layer()){std::printf("%s: layer %s, Swift %s\n",name,sh.layer().c_str(),[q[@"layer"] UTF8String]);worse++;}
            std::map<string,const handset::Spot*> mine;
            for(auto& p:sh.spots)if(p.layer==sh.layer() || p.layer=="bar")mine[p.id]=&p;
            for(NSDictionary* p in q[@"spots"]){
                const string id=[p[@"id"] UTF8String];
                places++;
                auto it=mine.find(id);
                if(it==mine.end()){std::printf("%s: no \"%s\"\n",name,id.c_str());worse++;continue;}
                const auto& r=it->second->rect;
                const float have[]={r.x,r.y,r.w,r.h};
                float most=0;
                for(int i=0;i<4;i++)most=std::max(most,std::abs(have[i]-[p[@"rect"][i] floatValue]));
                // The Mac sets letters wider than a phone does, and the locked page is as wide as a row of them.
                if(most>(id=="unlock"?4.5f:1.5f) || it->second->on!=[p[@"on"] boolValue] || it->second->area!=[p[@"area"] UTF8String]){
                    std::printf("%s: \"%s\" %.1f %.1f %.1f %.1f on %d, Swift %s on %d\n",name,id.c_str(),r.x,r.y,r.w,r.h,it->second->on,
                        [[p[@"rect"] componentsJoinedByString:@" "] UTF8String],[p[@"on"] boolValue]);worse++;
                }
                mine.erase(it);
            }
            for(auto& m:mine){std::printf("%s: \"%s\" is not in Swift\n",name,m.first.c_str());worse++;}
        }
    }
}
void all(){
    storyui::State none{};
    auto &j=storyui::shell(false),&m=storyui::shell(true);
    auto at=[](handset::Shell& sh,App a,bool d=false){sh.app=a;sh.front.set(1);sh.depth(a).set(d);};
    s.screen=Screen::jules;s.black=false;s.s.beat=Beat::car;s.now=0;
    storyui::follow(&s,none,0);
    at(j,App::phone);shot("j-recents",false);j.tab="people";shot("j-people",false);j.tab="voicemail";shot("j-voicemail",false);j.tab="recents";
    s.s.rang=s.s.declined=true;shot("j-recents-after",false);s.s.declined=false;
    j.front.set(0);shot("j-home",false);
    at(j,App::messages);shot("j-chats",false);j.thread="pruitt";at(j,App::messages,true);shot("j-pruitt",false);j.thread="maya";shot("j-maya",false);
    for(App a:{App::calendar,App::clock,App::mail,App::photos,App::camera,App::weather,App::maps,App::music,App::notes,App::sums,App::settings,App::web}){
        at(j,a);shot((string("j-")+handset::key(a)).c_str(),false);
    }
    at(j,App::phone);s.line=Line::calling;j.call.set(1);s.now=.6;shot("j-calling",false);shot("j-far-calling",false,characters::farPage);
    s.line=Line::declined;shot("j-declined",false);s.line=Line::idle;j.call.set(0);
    shot("j-far",false,characters::farPage);
    j.front.set(.5f);shot("j-half",false);j.front.set(.15f);shot("j-little",false);j.front.set(1);
    j.aside=true;s.line=Line::calling;shot("j-pill",false);s.line=Line::idle;j.aside=false;
    j.notify({App::messages,"Officer Pruitt","I am so sorry for your loss. Call me on this number at any hour.",nullptr});
    j.drop.set(1);shot("j-banner",false);j.drop.set(0);
    s.screen=Screen::maya;s.s.beat=Beat::booth;
    m.lock.set(1);m.pad.set(0);shot("m-lock",true);shot("m-far",true,characters::farPage);
    m.pad.set(.5f);shot("m-lock-half",true);m.pad.set(1);s.digits="09";shot("m-pad",true);
    s.digits="";s.tries=4;shot("m-pad-wrong",true);s.tries=0;
    s.s.unlocked=true;m.lock.set(0);m.pad.set(0);m.front.set(0);shot("m-home",true);
    for(const char* t:{"recents","people","voicemail"}){m.tab=t;at(m,App::phone);shot((string("m-phone-")+t).c_str(),true);}
    at(m,App::messages);shot("m-chats",true);
    for(const char* t:{"jules","sam"}){m.thread=t;at(m,App::messages,true);shot((string("m-chat-")+t).c_str(),true);}
    m.scroll("chat sam",150);shot("m-chat-sam-low",true);
    at(m,App::mail);shot("m-inbox",true);at(m,App::mail,true);shot("m-letter",true);at(m,App::mail);
    m.depth(App::mail).set(.5f);shot("m-letter-half",true);
    at(m,App::clock);shot("m-clock",true);
    at(m,App::recorder);shot("m-recordings",true);at(m,App::recorder,true);s.t=555;shot("m-tape",true);s.playing=true;shot("m-tape-playing",true);
    m.wide=true;shot("m-wide",true);m.wide=false;s.playing=false;
    s.s.beat=Beat::drive;s.s.heard={"fall","back","speakers"};s.showing=true;m.sheet.set(1);shot("m-pieces",true);
    m.sheet.set(.5f);shot("m-pieces-half",true);m.sheet.set(0);s.showing=false;s.s.beat=Beat::booth;
    s.incoming=true;m.call.set(1);s.now=.6;shot("m-ring",true);s.picked=true;shot("m-picked",true);
}
}
int main(int argc,char** argv){
    @autoreleasepool {
        try {
            out=argc>1?argv[1]:".";
            if(argc>2){
                NSData* d=[NSData dataWithContentsOfFile:@(argv[2])];
                swift=d?[NSJSONSerialization JSONObjectWithData:d options:0 error:nil]:nil;
                if(!swift)throw std::runtime_error("No list of Swift's places");
            }
            auto device=MTLCreateSystemDefaultDevice();
            sg_desc d{};
            d.environment.metal.device=(__bridge const void*)device;
            d.environment.defaults={SG_PIXELFORMAT_RGBA8,SG_PIXELFORMAT_NONE,1};
            d.logger.func=slog_func;
            sg_setup(d);
            storyui::load(SG_PIXELFORMAT_RGBA8);
            all();
            storyui::release();sg_shutdown();
            std::printf("%d pages, %d places compared, %d differ\n",pages,places,worse);
            return worse>0;
        }catch(const std::exception& e){std::fprintf(stderr,"Phone pages failed: %s\n",e.what());return 1;}
    }
}
