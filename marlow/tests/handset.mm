// Render production story UI without the city, a window or an audio device.
#import <AppKit/AppKit.h>
#import <Metal/Metal.h>
#define SOKOL_LOG_IMPL
#define SOKOL_GFX_IMPL
#include "sokol_log.h"
#include "sokol_gfx.h"
#undef SOKOL_GFX_IMPL
#include "story_ui.hpp"
#include <algorithm>
#include <cstdio>
#include <map>
#include <stdexcept>

namespace {
using namespace story;
using storyui::Cmd;
using storyui::Input;
using std::string;

struct Device {
    const char* name;
    int width,height,scale; // points and pixels per point
    bool touch;
};

void picture(const string& path,const Device& device,const storyui::State& state,
             const Story& s,const MarlowState& info) {
    @autoreleasepool {
        int w=device.width*device.scale,h=device.height*device.scale;
        sg_image_desc d{};
        d.width=w; d.height=h; d.usage.color_attachment=true;
        d.pixel_format=SG_PIXELFORMAT_RGBA8;
        auto output=sg_make_image(d);
        sg_view_desc v{};
        v.color_attachment.image=output;
        sg_pass pass{};
        pass.attachments.colors[0]=sg_make_view(v);
        pass.action.colors[0].load_action=SG_LOADACTION_CLEAR;
        pass.action.colors[0].clear_value={.065f,.075f,.105f,1};
        sg_begin_pass(pass);
        storyui::draw(state,s,info,w,h,1.5f); // settle the handset slide and title fade
        sg_end_pass();
        sg_commit();

        auto metal=sg_mtl_query_image_info(output);
        id<MTLTexture> src=(__bridge id<MTLTexture>)metal.tex[metal.active_slot];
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
        int bright=0;
        for(int y=0;y<h;y++)for(int x=0;x<w;x++)bright+=bytes[y*stride+4*x]>180;
        if(bright<100)throw std::runtime_error(path+" blank or missing text");
        auto bitmap=[[NSBitmapImageRep alloc] initWithBitmapDataPlanes:&bytes pixelsWide:w pixelsHigh:h
            bitsPerSample:8 samplesPerPixel:4 hasAlpha:YES isPlanar:NO colorSpaceName:NSDeviceRGBColorSpace
            bytesPerRow:stride bitsPerPixel:32];
        NSData* png=[bitmap representationUsingType:NSBitmapImageFileTypePNG properties:@{}];
        if(![png writeToFile:[NSString stringWithUTF8String:path.c_str()] atomically:YES])
            throw std::runtime_error(path+" PNG write failed");
        sg_destroy_view(pass.attachments.colors[0]);
        sg_destroy_image(output);
    }
}

struct Control {const char* label; Input input;};
struct Bounds {
    int left=10000,top=10000,right=-1,bottom=-1;
    void include(int x,int y){
        left=std::min(left,x); top=std::min(top,y);
        right=std::max(right,x); bottom=std::max(bottom,y);
    }
};

// Sample the public hit/dispatch path at point centres. No game actions are
// executed. The lock and tab taps can change local UI state after readback.
void check(const Device& d,std::initializer_list<Control> expected) {
    using Key=std::pair<Cmd,std::pair<Action,int>>;
    auto key=[](Input i){return Key{i.cmd,{i.action,int(i.value)}};};
    std::map<Key,Bounds> bounds;
    // Distinguish the two seek strips by their separate vertical spans.
    int lastSeek=-2,strip=0;
    for(int y=0;y<d.height;y++)for(int x=0;x<d.width;x++){
        float nx=(x+.5f)/d.width,ny=(y+.5f)/d.height;
        if(!storyui::hit(nx,ny))continue;
        Input down,up;
        if(!storyui::contact(1,0,nx,ny,down) || !storyui::contact(1,2,nx,ny,up))
            throw std::runtime_error("Hit rejected by contact");
        if(down.cmd==Cmd::action && down.action==Action::seek){
            if(up.cmd!=Cmd::action || up.action!=Action::drop)
                throw std::runtime_error("Seek did not release");
            if(y>lastSeek+1)++strip;
            lastSeek=y;
            bounds[key(Input(Action::seek,strip))].include(x,y);
        }else if(up.cmd!=Cmd::none)bounds[key(up)].include(x,y);
    }
    for(auto& c:expected){
        auto b=bounds[key(c.input)];
        if(b.right<0)throw std::runtime_error(string("Unreachable control: ")+c.label);
        int w=b.right-b.left+1,h=b.bottom-b.top+1;
        bool small=d.touch && std::min(w,h)<44;
        if(small)throw std::runtime_error(string("Small touch target: ")+c.label);
        std::printf("  %s %dx%d%s",c.label,w,h,small?"*":"");
    }
    std::puts("");
}

void checkThumbs(){
    for(int fps:{30,60,120}){
        handset::Motion motion;
        auto step=[&](int frames,bool wide){
            while(frames--)motion.advance(1.f/fps,wide);
        };
        step(fps,false);
        motion.touch(0,.23f,.62f);
        motion.touch(2,.23f,.62f);
        step(fps/10,false);
        auto& right=motion.thumb[0];auto& left=motion.thumb[1];
        if(right.press<.94f || right.x>.37f || left.weight)
            throw std::runtime_error("A short tap never reached the screen");
        step(fps,false);
        if(right.press>.001f || right.x<.999f)
            throw std::runtime_error("Upright thumb did not lift after tap");
        step(1,true);
        motion.touch(0,.19f,.6f);
        step(fps/2,true);
        if(left.weight<.99f || left.press<.99f || right.weight ||
           std::abs(left.x-.4f)>.001f || std::abs(left.y-.19f)>.001f)
            throw std::runtime_error("Left grip missed landscape glass");
        motion.touch(1,.7f,.55f);
        step(fps/2,true);
        if(right.weight<.99f || left.weight || std::abs(right.y-.3f)>.001f)
            throw std::runtime_error("Landscape drag did not hand off");
        motion.touch(3,0,0);
        step(fps/2,true);
        if(right.weight || left.weight || motion.down)
            throw std::runtime_error("Thumb remained pressed after interruption");
    }
}

void run(Device d) {
    storyui::reset();
    storyui::State state{};
    state.touch=d.touch;
    state.saved=true;
    Story s;
    MarlowState info{};
    auto shot=[&](const char* name,std::initializer_list<Control> controls){
        string path=string("handset/")+d.name+"-"+name+".png";
        picture(path,d,state,s,info);
        std::printf("%s",path.c_str());
        check(d,controls);
    };
    shot("title",{{"continue",Cmd::play},{"explore",Cmd::explore},{"settings",Cmd::settings}});
    state.settings=true;
    shot("settings",{{"done",Cmd::dismiss},{"back",Cmd::back},{"invert",Input(Cmd::option,PrefInvert)}});
    state.settings=false;
    storyui::reset(); // scanning Start over opens the local confirmation
    state.mode=storyui::Mode::story;
    s.begin();
    s.title=true;
    shot("intro",{});
    s.title=false;
    s.black=false;
    s.screen=Screen::jules;
    s.hint="Call her.";
    shot("phone",{{"call",Action::call},{"pause",Cmd::pause}});
    s.s.rang=s.window=true;
    s.s.calls=1; s.s.battery=5;
    s.line=Line::calling;
    s.hint="Wind the window down.";
    s.subtitle={"Jules","That's her phone."};
    shot("calling",{{"window",Action::wind},{"hang-up",Action::hangUp},{"away",Action::phone}});
    s.s.declined=true;
    s.line=Line::idle;
    s.hint.clear(); s.subtitle={};
    shot("recents",{{"call",Action::call},{"away",Action::phone}});

    s.screen=Screen::none;
    if(d.touch){
        info.driving=info.parkedIntro=info.canLeave=1;
        shot("parked",{{"get-out",Cmd::use}});
        info={};
    }
    s.s.beat=Beat::marlow;
    World lobby{};
    lobby.room=Room::lobby;
    lobby.paused=true; // set the room without ticking scripted dialogue
    s.update(0,lobby);
    info.indoors=1;
    state.prompt="Read fire notice";
    s.subtitle={"Jules","People still ask me if I remember it."};
    state.dotCount=1;
    state.dots[0]={.48f,.51f,1,"The night of the fire"};
    shot("lobby",{{"phone",Action::phone},{"torch",Action::torch}});
    state.dotCount=0;
    state.prompt.clear();
    s.subtitle={};
    s.s.dark=true;
    s.s.beat=Beat::booth;
    s.screen=Screen::maya;
    shot("lock",{{"close",Action::phone}});
    if(!storyui::keypad())throw std::runtime_error("Lock tap did not open keypad");
    s.digits="12";
    shot("keypad",{{"1",{Action::digit,1}},{"0",{Action::digit,0}},{"delete",Action::erase}});
    s.digits.clear();s.tries=4;s.hint="Your own birthday. Check the chalk on the balcony door frame. Month, then day.";
    shot("assist",{{"help",Action::birthday},{"0",{Action::digit,0}},{"delete",Action::erase}});
    s.hint.clear(); s.tries=1; s.knowing=true;
    s.subtitle={"Jules","She was terrible at these."};
    shot("passcode",{{"close",Action::phone}});
    s.knowing=false; s.subtitle={};
    s.s.unlocked=true;
    s.t=440;
    s.hint="Drag along the recording. Something happens in it.";
    shot("tape",{{"fine",{Action::seek,1}},{"coarse",{Action::seek,2}},
                 {"previous",{Action::jump,-1}},{"play",Action::toggle},{"next",{Action::jump,1}},
                 {"messages",Action::messages},{"close",Action::phone}});
    s.hint.clear();
    s.playing=true;
    s.t=484;
    shot("caption",{{"pause",Action::toggle}});
    s.t=787;
    shot("playing",{{"pause",Action::toggle}});
    s.playing=false;
    s.page=Page::messages;
    shot("messages",{{"play-seven",Action::playSeven},{"tape",Action::tape},{"close",Action::phone}});
    s.incoming=true;
    shot("incoming",{{"answer",Action::answer}});

    info.indoors=0; info.driving=1;
    World street{};
    street.paused=true;
    s.update(0,street);
    s.incoming=false;
    s.s.beat=Beat::drive;
    s.screen=Screen::none;
    s.s.unlocked=true;
    s.choices=false;
    shot("passenger",{{"phone",Action::phone},{"pause",Cmd::pause}});
    if(d.touch && d.width>d.height){
        // In the cabin the radio and view targets are 27 pt circles at y=112
        // in a 416 pt high HUD. They must not intercept a story control.
        for(int y=85;y<=139;y++)for(int x=36;x<=152;x++)
            if(storyui::hit(1.f-x*float(d.height)/(416*d.width),y/416.f))
                throw std::runtime_error("Story target overlaps the cabin toolbar");
    }
    s.choices=true; s.statement=Statement::right;
    s.standing={"Sam","We were all right, me and her."};
    shot("choice",{{"go",Action::go},{"press",Action::press},{"play",Action::play},{"pause",Cmd::pause}});
    s.showing=true;
    s.s.heard={"fall","back","speakers"};
    shot("exhibits",{{"fall",Action::show},{"voicemail",{Action::show,int(Exhibit::voicemail)}},{"cancel",Action::cancel}});
    state.paused=true;
    shot("pause",{{"resume",Cmd::resume},{"settings",Cmd::settings},{"home",Cmd::home}});
}
}

int main(){
    @autoreleasepool {
        try {
            checkThumbs();
            auto device=MTLCreateSystemDefaultDevice();
            if(!device)throw std::runtime_error("No Metal device");
            sg_desc d{};
            d.environment.metal.device=(__bridge const void*)device;
            d.environment.defaults={SG_PIXELFORMAT_RGBA8,SG_PIXELFORMAT_NONE,1};
            d.logger.func=slog_func;
            sg_setup(d);
            storyui::load(SG_PIXELFORMAT_RGBA8);
            std::puts("Tap bounds in points (* below 44 points on mobile, rounded to nearest point)");
            run({"desktop",1440,900,1,false});
            run({"portrait",390,844,2,true});
            run({"landscape",844,390,2,true});
            run({"short-portrait",375,667,2,true});
            run({"short-landscape",667,375,2,true});
            storyui::release();
            sg_shutdown();
        } catch(const std::exception& e){
            std::fprintf(stderr,"Handset QA failed: %s\n",e.what());
            return 1;
        }
    }
}
