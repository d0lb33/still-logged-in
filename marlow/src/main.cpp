#include "sokol_app.h"
#include "sokol_gfx.h"
#include "sokol_glue.h"
#include "sokol_log.h"
#include "assets.hpp"
#include "ambience.hpp"
#include "renderer.hpp"
#include "walk.hpp"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <stdexcept>

#if defined(__APPLE__)
#include <TargetConditionals.h>
#endif
namespace {
#if defined(__ANDROID__) || (defined(__APPLE__) && TARGET_OS_IOS)
constexpr bool mobile=true;
#else
constexpr bool mobile=false;
#endif
Walk player;
std::array<bool,512> held{};
float clockTime=0;
bool loaded=false, suspended=false;
bool smoke=false;
int smokeFrames=0;
float initialY=0;

void init() {
    sg_desc desc{};
    desc.environment=sglue_environment();
    desc.logger.func=slog_func;
    sg_setup(desc);
    try {
        auto nav=readAsset("nav.bin");
        if(!player.load(nav.data(),nav.size()))throw std::runtime_error("Invalid street navigation grid");
        street::load(desc.environment.defaults.color_format,mobile);
        ambience::start();
        initialY=player.y;
        loaded=true;
    } catch(const std::exception& e) {
        std::fprintf(stderr,"Marlow could not start: %s\n",e.what());
        sapp_quit();
    }
}
void frame(){
    if(!loaded || suspended || sapp_width()<1 || sapp_height()<1)return;
    float dt=std::clamp(float(sapp_frame_duration()),.001f,.05f);
    if(smoke) {
        dt=1.f/60.f;
        held[SAPP_KEYCODE_W]=true;
    }
    clockTime+=dt;
    player.look((held[SAPP_KEYCODE_RIGHT]-held[SAPP_KEYCODE_LEFT])*dt*660,
                (held[SAPP_KEYCODE_DOWN]-held[SAPP_KEYCODE_UP])*dt*470);
    player.tick(dt,float(held[SAPP_KEYCODE_D]-held[SAPP_KEYCODE_A]),
              float(held[SAPP_KEYCODE_W]-held[SAPP_KEYCODE_S]),
              held[SAPP_KEYCODE_LEFT_SHIFT]||held[SAPP_KEYCODE_RIGHT_SHIFT]);
    ambience::update(dt,player.x,player.y,player.fast);
    sg_pass pass{};
    pass.swapchain=sglue_swapchain();
    if(pass.swapchain.width>0) street::draw(player,sapp_width(),sapp_height(),clockTime,pass);
    sg_commit();
    if(smoke && ++smokeFrames==90) {
        std::printf("Marlow walk test: %d frames, %.2f metres forward\n",smokeFrames,player.y-initialY);
        std::fflush(stdout);
        sapp_quit();
    }
}
void clear(){
    player.clearInput();
    held.fill(false);
    if(!mobile && sapp_mouse_locked())sapp_lock_mouse(false);
}
void event(const sapp_event* e) {
    switch(e->type){
    case SAPP_EVENTTYPE_KEY_DOWN:
    case SAPP_EVENTTYPE_KEY_UP:
        if(static_cast<unsigned>(e->key_code)<held.size()) held[e->key_code]=e->type==SAPP_EVENTTYPE_KEY_DOWN;
        if(e->type==SAPP_EVENTTYPE_KEY_DOWN && !e->key_repeat){
            if(e->key_code==SAPP_KEYCODE_ESCAPE)clear();
            if(e->key_code==SAPP_KEYCODE_R)player.reset();
            if(e->key_code==SAPP_KEYCODE_F && !mobile)sapp_toggle_fullscreen();
        }
        break;
    case SAPP_EVENTTYPE_MOUSE_DOWN:
        if(!mobile && e->mouse_button==SAPP_MOUSEBUTTON_LEFT)sapp_lock_mouse(true);
        break;
    case SAPP_EVENTTYPE_MOUSE_MOVE:
        if(sapp_mouse_locked())player.look(e->mouse_dx,e->mouse_dy);
        break;
    case SAPP_EVENTTYPE_TOUCHES_BEGAN:
    case SAPP_EVENTTYPE_TOUCHES_MOVED:
    case SAPP_EVENTTYPE_TOUCHES_ENDED:
    case SAPP_EVENTTYPE_TOUCHES_CANCELLED:{
        int phase=e->type==SAPP_EVENTTYPE_TOUCHES_BEGAN ? 0:e->type==SAPP_EVENTTYPE_TOUCHES_MOVED ? 1:2;
        float w=float(std::max(sapp_width(),1)),h=float(std::max(sapp_height(),1));
        for(int i=0;i<e->num_touches;i++){
            auto& t=e->touches[i];
            if(t.changed)player.touch(t.identifier,phase,t.pos_x/w,t.pos_y/h,w/h);
        }
        break;
    }
    case SAPP_EVENTTYPE_RESIZED:
    case SAPP_EVENTTYPE_UNFOCUSED:clear();break;
    case SAPP_EVENTTYPE_SUSPENDED:
    case SAPP_EVENTTYPE_ICONIFIED:clear(); suspended=true; ambience::suspend(true); break;
    case SAPP_EVENTTYPE_RESUMED:
    case SAPP_EVENTTYPE_RESTORED:suspended=false; ambience::suspend(false);break;
    default:break;
    }
}
void cleanup(){
    if(loaded){ambience::stop();street::release();}
    sg_shutdown();
}
}
sapp_desc sokol_main(int argc, char** argv) {
    smoke=!mobile && argc==2 && std::strcmp(argv[1],"--smoke")==0;
    sapp_desc d{};
    d.init_cb=init; d.frame_cb=frame; d.event_cb=event; d.cleanup_cb=cleanup;
    d.width=1360; d.height=820; d.high_dpi=true;
    d.window_title="The Marlow";
    d.depth_format=SAPP_PIXELFORMAT_NONE;
    d.logger.func=slog_func;
    d.icon.sokol_default=false;
    return d;
}
