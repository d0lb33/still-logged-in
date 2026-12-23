// Render production story UI without the city, a window or an audio device.
// The phone lies flat in the picture, in the very place the hands would hold it.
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

namespace prefs { bool calm() { return false; } }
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

void save(sg_image image,const string& path) {
    @autoreleasepool {
        auto info=sg_query_image_desc(image);
        int w=info.width,h=info.height;
        auto metal=sg_mtl_query_image_info(image);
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
    }
}

void picture(const string& path,const Device& device,const storyui::State& state,
             const Story& s,const MarlowState& info) {
    @autoreleasepool {
        int w=device.width*device.scale,h=device.height*device.scale;
        storyui::draw(state,s,info,w,h,1.5f); // it lays out before it is drawn
        float mean[3];
        const bool maya=s.screen==Screen::maya;
        auto glass=state.up?storyui::page(maya,false,float(device.scale)*2,mean):sg_view{};
        if(state.up && !glass.id)throw std::runtime_error(path+" has no page");
        if(state.up && !(mean[0]>=0 && mean[0]<2))throw std::runtime_error(path+" page light");
        if(state.up)sg_commit();
        if(state.up)save(sg_query_view_image(glass),path.substr(0,path.size()-4)+"-page.png");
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

        save(output,path);
        sg_destroy_view(pass.attachments.colors[0]);
        sg_destroy_image(output);
    }
}

struct Control {const char* label; Input input; bool glass=false;};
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
        if(c.input.cmd==Cmd::fine || c.input.cmd==Cmd::coarse){ // these follow the finger, and do nothing when tapped
            float at[2];
            Input down,moved;
            if(!storyui::find(c.input,at))throw std::runtime_error(string("Unreachable control: ")+c.label);
            storyui::contact(1,0,at[0],at[1],down);
            storyui::contact(1,1,at[0]+.02f,at[1],moved);
            if(moved.cmd!=Cmd::action || moved.action!=Action::seek)throw std::runtime_error(string("Does not seek: ")+c.label);
            storyui::contact(1,2,at[0]+.02f,at[1],moved);
            if(moved.action!=Action::drop)throw std::runtime_error("Seek did not release");
            continue;
        }
        auto b=bounds[key(c.input)];
        if(b.right<0)throw std::runtime_error(string("Unreachable control: ")+c.label);
        int w=b.right-b.left+1,h=b.bottom-b.top+1;
        // On the glass a key is as large as the phone allows, as on any telephone.
        bool small=d.touch && std::min(w,h)<(c.glass?26:40);
        if(small)throw std::runtime_error(string("Small touch target: ")+c.label);
        std::printf("  %s %dx%d%s",c.label,w,h,small?"*":"");
    }
    std::puts("");
}

void run(Device d) {
    storyui::reset();
    storyui::State state{};
    state.touch=d.touch;
    state.saved=true;
    Story s;
    storyui::watch(&s);
    MarlowState info{};
    auto shot=[&](const char* name,std::initializer_list<Control> controls){
        // What the renderer would report of the phone in the world.
        state.up=state.held=state.seen=state.mode==storyui::Mode::story && s.screen!=Screen::none && !s.black && !s.title;
        state.side=s.screen==Screen::maya && s.s.unlocked && s.page==Page::tape && !s.incoming && !s.showing;
        state.scale=float(d.scale);
        if(state.up){
            float box[]={float(d.width),float(d.height)},edge[4]{};
            storyui::measure(box,edge);
            auto at=handset::seat(box,edge,false,state.side);
            float lon=at.longs/2,lat=lon*handset::pageW/handset::pageH;
            // The page's corners in turn: upper left, upper right, lower right, lower left.
            const float up[4][2]={{-lat,-lon},{lat,-lon},{lat,lon},{-lat,lon}},on[4][2]={{-lon,lat},{-lon,-lat},{lon,-lat},{lon,lat}};
            for(int i=0;i<4;i++){
                auto& q=state.side?on[i]:up[i];
                state.quad[i][0]=(at.x+q[0])/box[0];state.quad[i][1]=(at.y+q[1])/box[1];
            }
        }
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
    shot("phone",{{"call",Cmd::callMaya,true},{"pause",Cmd::pause}});
    s.s.rang=s.window=true;
    s.s.calls=1; s.s.battery=5;
    s.line=Line::calling;
    s.hint="Wind the window down.";
    s.subtitle={"Jules","That's her phone."};
    state.winder=true;state.winderAt[0]=.12f;state.winderAt[1]=.55f; // the crank on the door, as the car has it
    shot("calling",{{"window",Cmd::wind},{"hang-up",Action::hangUp,true}});
    state.winder=false;
    s.s.declined=true;
    s.line=Line::idle;
    s.hint.clear(); s.subtitle={};
    shot("recents",{{"call",Cmd::callMaya,true},{"away",Action::phone,true}});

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
    shot("lock",{{"close",Action::phone,true}});
    if(!storyui::keypad())throw std::runtime_error("Lock tap did not open keypad");
    s.digits="12";
    shot("keypad",{{"1",{Action::digit,1},true},{"0",{Action::digit,0},true},{"delete",Action::erase,true}});
    s.digits.clear();s.tries=4;s.hint="Your own birthday. Check the chalk on the balcony door frame. Month, then day.";
    shot("assist",{{"help",Action::birthday,true},{"0",{Action::digit,0},true},{"delete",Action::erase,true}});
    s.hint.clear(); s.tries=1; s.knowing=true;
    s.subtitle={"Jules","She was terrible at these."};
    shot("passcode",{{"close",Action::phone,true}});
    s.knowing=false; s.subtitle={};
    s.s.unlocked=true;
    s.t=440;
    s.hint="Drag along the recording. Something happens in it.";
    shot("tape",{{"fine",Cmd::fine,true},{"coarse",Cmd::coarse,true},
                 {"previous",{Action::jump,-1},true},{"play",Action::toggle,true},{"next",{Action::jump,1},true},
                 {"messages",Action::messages,true},{"close",Action::phone,true}});
    s.hint.clear();
    s.playing=true;
    s.t=484;
    shot("caption",{{"pause",Action::toggle,true}});
    s.t=787;
    shot("playing",{{"pause",Action::toggle,true}});
    s.playing=false;
    s.page=Page::messages;
    shot("messages",{{"play-seven",Action::playSeven,true},{"tape",Action::tape,true},{"close",Action::phone,true}});
    s.incoming=true;
    shot("incoming",{{"answer",Action::answer,true}});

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
        // (kept from the first iPhone build)
        for(int y=85;y<=139;y++)for(int x=36;x<=152;x++)
            if(storyui::hit(1.f-x*float(d.height)/(416*d.width),y/416.f))
                throw std::runtime_error("Story target overlaps the cabin toolbar");
    }
    s.choices=true; s.statement=Statement::right;
    s.standing={"Sam","We were all right, me and her."};
    shot("choice",{{"go",Action::go},{"press",Action::press},{"play",Action::play},{"pause",Cmd::pause}});
    s.showing=true;
    s.s.heard={"fall","back","speakers"};
    shot("exhibits",{{"fall",Action::show,true},{"voicemail",{Action::show,int(Exhibit::voicemail)},true},{"cancel",Action::cancel,true}});
    state.paused=true;
    shot("pause",{{"resume",Cmd::resume},{"settings",Cmd::settings},{"home",Cmd::home}});
}
}

int main(){
    @autoreleasepool {
        try {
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
