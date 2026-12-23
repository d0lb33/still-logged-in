#include "sokol_app.h"
#include "sokol_gfx.h"
#include "sokol_glue.h"
#include "sokol_log.h"
#include "ambience.hpp"
#include "hud.hpp"
#include "episode.hpp"
#include "rooms.hpp"
#include "characters.hpp"
#include "assets.hpp"
#include "renderer.hpp"
#include "touch.hpp"
#include "settings.hpp"
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <stdexcept>
#include <unordered_map>

#if defined(__EMSCRIPTEN__)
#include <emscripten.h>
#elif defined(__APPLE__)
#include <TargetConditionals.h>
#if TARGET_OS_IOS
#include "ios/ControlsBridge.h"
int MarlowOverMinimap(float x,float y){return episode::canMap() && hud::overMinimap(x,y);}
#endif
#endif

namespace {
#if defined(__EMSCRIPTEN__)
EM_JS(void, pageEdges,(float* out),{
    const s=getComputedStyle(document.getElementById("edges"));
    HEAPF32.set([s.paddingTop,s.paddingRight,s.paddingBottom,s.paddingLeft].map(v=>parseFloat(v)||0),out>>2);
});
bool mobile=false;   // fingers, not keys
bool lean=false;     // the detail of a phone
bool firstFrame=true;
#elif defined(__ANDROID__) || (defined(__APPLE__) && TARGET_OS_IOS)
constexpr bool mobile=true;
#else
constexpr bool mobile=false;
#endif
#ifdef __APPLE__
constexpr bool native=true;
#else
constexpr bool native=false;
#endif
Drive game;
TouchSurface surface;
float lookX=0,lookY=0,leanX=0,leanY=0,keyboard=0;
bool draggingDoor=false;
float downX=0,downY=0,downTime=0,dragDistance=0;
Roads roads;
std::array<bool,512> held{};
std::array<float,MarlowRun+1> axes{};
std::unordered_map<uintptr_t,MarlowAction> buttons;
float clockTime=0,frameStep=0;
bool lockedUI=false;
bool loaded=false,suspended=false,mapOpen=false;
int station=0;
bool smoke=false;
int smokeFrames=0;
float enteredX=0,enteredY=0;
std::chrono::steady_clock::time_point beginTest;
float startX=0;
// Out in the city, not in a story. Its evening is kept apart from the story's.
bool exploring=false,wasInside=false;
float sinceKept=0,dark=0;
void stopInput(){
    axes.fill(0);
    held.fill(false);
    buttons.clear();
    hud::resetMap();
    game.clearInput();
    game.pad={};game.holding=false;keyboard=0;
    surface.clear();
}
void clear(){
    draggingDoor=false;lookX=lookY=leanX=leanY=0;
    episode::cancelTouch();
    stopInput();
#if defined(__APPLE__) && TARGET_OS_IOS
    MarlowCancelControls();
#endif
    if(!mobile && sapp_mouse_locked())sapp_lock_mouse(false);
}
void keep(){
    // Not on the title: whoever stands there has already left.
    if(!exploring || smoke || episode::storyMode() || (episode::modal() && !episode::paused()))return;
    sinceKept=0;roads.unsaved=false;
    if(!places::keep(roads.remember(game)))std::fprintf(stderr,"Could not save the place in the city\n");
}
void visit(float dt){
    const bool now=!episode::storyMode() && (episode::paused() || !episode::modal());
    if(now!=exploring){
        exploring=roads.exploring=now;
        game.renew(); // every visit begins with a whole car and all the lamps standing
        if(now){
            if(smoke)roads.park(game,{-10,-24},false);
            else if(!roads.resume(game,places::recall()))roads.begin(game);
            dark=smoke?0:1;sinceKept=0;
            roads.update(game,0,clockTime);
        }
    }
    if(exploring && ((sinceKept+=dt)>10 || roads.unsaved))keep();
}
sg_pixel_format screenFormat;
void start(int part){
    if(part<=0){
        if(!game.load())throw std::runtime_error("Invalid city ground");
        roads.load();
        roads.update(game,0,0);
    }
#if defined(__EMSCRIPTEN__)
    if(part<4)street::load(screenFormat,lean,part);
#else
    street::load(screenFormat,mobile);
#endif
    if(part>=0 && part<4)return;
    hud::load(screenFormat,mobile,native);
    episode::load(screenFormat,mobile,smoke);
    characters::setPortrait(storyui::portrait());
    ambience::start();
    loaded=true;
    startX=game.car.x;
#ifdef __APPLE__
    MarlowInstallControls();
#endif
}
bool failed=false;
void attempt(int part){
    try{start(part);}
    catch(const std::exception& e){
        failed=true;
        std::fprintf(stderr,"Marlow could not start: %s\n",e.what());
#ifdef __EMSCRIPTEN__
        EM_ASM({ window.marlowError(UTF8ToString($0)); }, e.what());
#endif
        sapp_quit();
    }
}
#if defined(__EMSCRIPTEN__)
// Six parts, so the page never holds more of the files than one of them needs:
// the street, the rooms, people, the city, the story, and what the first picture asks for.
EM_JS(int, partReady,(int part),{return globalThis["MarlowAssets"]["part"](part)?1:0;});
bool opening(){
    static int part=0;
    if(failed)return true;
    if(part>5)return false;
    if(!partReady(part))return true;
    if(part<5)attempt(part);
    ++part;
    return true;
}
#endif
void init(){
    sg_desc desc{};
    desc.environment=sglue_environment();
    desc.logger.func=slog_func;
    street::configure(desc);
    sg_setup(desc);
#if defined(__APPLE__) && TARGET_OS_IOS
    MarlowDiagnosticsStart();
#endif
    screenFormat=desc.environment.defaults.color_format;
    plainPictures(!sg_query_pixelformat(SG_PIXELFORMAT_ASTC_4x4_RGBA).sample);
#if !defined(__EMSCRIPTEN__)
    attempt(-1);
#endif
}
void overlay(){
    auto state=MarlowGetState();
    hud::draw(game,roads,state,clockTime);
    if(!mapOpen)episode::draw(state,sapp_width(),sapp_height(),frameStep);
}
void frame(){
    int w=sapp_width(),h=sapp_height();
#if defined(__EMSCRIPTEN__)
    if(opening())return;
#endif
    if(!loaded || suspended || w<1 || h<1)return;
    static auto previous=std::chrono::steady_clock::now();
    auto now=std::chrono::steady_clock::now();
    float real=std::chrono::duration<float>(now-previous).count();
#if defined(__APPLE__) && TARGET_OS_IOS
    MarlowDiagnosticsRate(mapOpen || episode::idleScreen()?30:performance::governor.effort().fps);
#else
    if(!smoke && prefs::get(PrefPicture)==3 && real<.031f)return;
#endif
    previous=now;
    episode::frame(real,w);
    float dt=std::clamp(real,.001f,.067f);
    visit(dt);
    dark=dark>.004f?dark*std::exp(-dt*2.4f):0;
    hud::tick(dt,dark,prefs::calm());
    unsigned down=0;
    for(auto& b:buttons)down|=1u<<b.second;
    hud::press(down);
#if defined(__APPLE__) && TARGET_OS_IOS
    // Read again for every picture: the phone may have been turned or folded.
    float four[4];
    if(MarlowSafeArea(four)){
        const Edges e{four[0],four[1],four[2],four[3]};
        hud::size(w,h,sapp_dpi_scale(),&e);
    }else
#endif
#if defined(__EMSCRIPTEN__)
    if(mobile){
        // What a notch and the bar at the bottom cover, from the page's own style.
        static float four[4];
        static int asked=0;
        if(asked--<=0){
            asked=20;
            pageEdges(four);
        }
        const Edges e{four[0],four[1],four[2],four[3]};
        hud::size(w,h,sapp_dpi_scale(),&e);
    }else
#endif
    hud::size(w,h,sapp_dpi_scale());
    game.setAspect(float(w)/h);
    if(smoke){
        dt=1.f/60.f;
        if(smokeFrames==12){
            MarlowInput(MarlowEnterExit,1);
            if(!game.driving)std::fprintf(stderr,"Smoke test could not enter the car\n");
            enteredX=game.car.x;enteredY=game.car.y;
            MarlowDestination(140,150);
            beginTest=std::chrono::steady_clock::now();
        }
        // Model a held pedal during the drive. Focus and resize events deliberately
        // release user controls, so an input replay samples the pedal each frame.
        if(smokeFrames>=12 && smokeFrames<135)MarlowInput(MarlowThrottle,1);
        if(smokeFrames==45)MarlowInput(MarlowRadio,1);
        if(smokeFrames==60 || smokeFrames==100 || smokeFrames==120)MarlowInput(MarlowCamera,1);
        if(smokeFrames==134 && (!game.seated() || std::hypot(game.car.x-enteredX,game.car.y-enteredY)<.5f))
            std::fprintf(stderr,"Smoke test could not drive off\n"); // getting in takes the first second of it
        if(smokeFrames==135 || smokeFrames==144)MarlowInput(MarlowMap,1);
        if(smokeFrames==150){
            const auto at=roads.spots()[0].at;
            roads.visited[0]=true;
            MarlowTravel(0);
            if(std::hypot(game.car.x-at.x,game.car.y-at.y)>25)std::fprintf(stderr,"Smoke test could not travel to a place\n");
        }
    }
    frameStep=dt;
    if(!mapOpen && !episode::paused()){
        clockTime+=dt;
#if defined(__APPLE__) && TARGET_OS_IOS
        if(!episode::modal())MarlowSampleControls(dt);
#endif
        if(!episode::modal())game.look((held[SAPP_KEYCODE_RIGHT]-held[SAPP_KEYCODE_LEFT])*dt*660,
                  (held[SAPP_KEYCODE_DOWN]-held[SAPP_KEYCODE_UP])*dt*470);
        if(rooms::active() && !episode::modal()){
            float blend=std::min(1.f,dt*22);
            leanX+=(lookX-leanX)*blend;leanY+=(lookY-leanY)*blend;
            game.look(leanX/rooms::zoom(),leanY/rooms::zoom());
        }else leanX=leanY=0;
        lookX=lookY=0;
        Controls controls{};
        controls.right=held[SAPP_KEYCODE_D]-held[SAPP_KEYCODE_A]+axes[MarlowWalkRight];
        controls.forward=held[SAPP_KEYCODE_W]-held[SAPP_KEYCODE_S]+axes[MarlowWalkForward];
        controls.steer=held[SAPP_KEYCODE_D]-held[SAPP_KEYCODE_A]+axes[MarlowSteer];
        controls.throttle=std::max(float(held[SAPP_KEYCODE_W]),axes[MarlowThrottle]);
        controls.brake=std::max(float(held[SAPP_KEYCODE_S]),axes[MarlowBrake]);
        controls.analogWalk=axes[MarlowWalkForward]!=0 || axes[MarlowWalkRight]!=0;
        controls.sprint=held[SAPP_KEYCODE_LEFT_SHIFT]||held[SAPP_KEYCODE_RIGHT_SHIFT]||axes[MarlowRun]>0;
        controls.handbrake=std::max(float(held[SAPP_KEYCODE_SPACE]),axes[MarlowHandbrake]);
        if(!mobile && game.driving && !game.cold && !episode::modal()){
            float rate=(keyboard*controls.steer<0?6.f:2.6f)*prefs::get(PrefFeel);
            if(!controls.steer)rate=9;
            keyboard+=std::clamp(controls.steer-keyboard,-dt*rate,dt*rate);
            controls.steer=keyboard;
        }
        if(mobile && !native && game.driving){
            game.pad.sample(dt,game.veil,surface.touched());
            controls.steer+=game.pad.steer;
            controls.throttle=std::max(controls.throttle,game.pad.gas);
            controls.brake=std::max(controls.brake,game.pad.brake);
        }
        roads.update(game,dt,clockTime);
        if(roads.dark>0){dark=roads.dark;roads.dark=0;}
        episode::night(dark);
        episode::tick(game,roads,dt,controls);
        roads.after(game);
        if(wasInside && !rooms::active())game.follow();
        wasInside=rooms::active();
        vehicles::cockpit(controls.handbrake, station);
        float wipe=vehicles::player(game,clockTime).wipePhase;
        bool horn=axes[MarlowHorn]>0 || held[SAPP_KEYCODE_H];
        episode::horn(game.driving && horn);
        ambience::pedals(controls.throttle,controls.brake);
        ambience::doors(rooms::frontOpening());
        ambience::update(dt,game,horn,&roads,wipe,rooms::inside());
    }
    if(lockedUI!=episode::modal()){
        lockedUI=episode::modal();
        clear();
    }
    if(!mobile && episode::capture() && sapp_mouse_locked())sapp_lock_mouse(false);
#ifdef __APPLE__
    MarlowRefreshControls(MarlowGetState());
#endif
    sg_pass pass{};
    pass.swapchain=sglue_swapchain();
    if(pass.swapchain.width>0){
        if(mapOpen || episode::covered()){
            // The map and blackout hide the world. Keep the story
            // and audio clocks alive without running unseen HDR or rain passes.
            pass.action.colors[0].load_action=SG_LOADACTION_CLEAR;
            pass.action.colors[0].clear_value={.03f,.05f,.09f,1};
            sg_begin_pass(pass);
            overlay();
            sg_end_pass();
        }else street::draw(game,roads,w,h,clockTime,pass,false,overlay,episode::paused());
    }
#if defined(__APPLE__) && TARGET_OS_IOS
    MarlowDiagnosticsFrame();
#endif
    sg_commit();
#ifdef __EMSCRIPTEN__
    if(firstFrame && pass.swapchain.width>0){
        firstFrame=false;
        EM_ASM({ window.marlowReady(); });
    }
#endif
    if(smoke && ++smokeFrames==165){
        double seconds=std::chrono::duration<double>(std::chrono::steady_clock::now()-beginTest).count();
        std::printf("Marlow drive: %d frames, %.2f m east, %.2fs elapsed, %d traffic cars, route %.0fm\n",
                    smokeFrames,game.car.x-startX,seconds,roads.trafficCount(),roads.metres);
        std::printf("Bridge: driving %d, camera %d, station %d, map %d\n",int(game.driving),game.view,station,int(mapOpen));
        std::fflush(stdout);
        sapp_quit();
    }
}
void event(const sapp_event* e){
    if(!loaded)return;
    if(smoke && e->type<SAPP_EVENTTYPE_RESIZED)return; // its window takes the keyboard: whatever somebody types just then is not part of the test
    switch(e->type){
    case SAPP_EVENTTYPE_KEY_DOWN:
    case SAPP_EVENTTYPE_KEY_UP:
        if(static_cast<unsigned>(e->key_code)<held.size())held[e->key_code]=e->type==SAPP_EVENTTYPE_KEY_DOWN;
        if(e->type==SAPP_EVENTTYPE_KEY_DOWN && !e->key_repeat){
            if(!mapOpen && episode::key(e->key_code,game,roads))break;
            switch(e->key_code){
                case SAPP_KEYCODE_ESCAPE:if(mapOpen)MarlowInput(MarlowMap,1);else clear();break;
                case SAPP_KEYCODE_E:MarlowInput(MarlowEnterExit,1);break;
                case SAPP_KEYCODE_V:MarlowInput(MarlowCamera,1);break;
                case SAPP_KEYCODE_Q:MarlowInput(MarlowRadio,1);break;
                case SAPP_KEYCODE_R:MarlowInput(MarlowReset,1);break;
                case SAPP_KEYCODE_M:MarlowInput(MarlowMap,1);break;
#ifdef __EMSCRIPTEN__
                case SAPP_KEYCODE_G:
                    episode::picture(street::isUltra()?2:1);
                    hud::toast(street::isUltra()?"Graphics   /   Ultra":"Graphics   /   Balanced",clockTime);
                    break;
#endif
                case SAPP_KEYCODE_F:if(!mobile)sapp_toggle_fullscreen();break;
                default:break;
            }
        }
        break;
    case SAPP_EVENTTYPE_MOUSE_DOWN:
        if(!mobile && e->mouse_button==SAPP_MOUSEBUTTON_LEFT && sapp_mouse_locked()){
            if(rooms::active())MarlowTap(.5f,.5f);
        }else if(!mobile && e->mouse_button==SAPP_MOUSEBUTTON_LEFT){
            if(mapOpen){hud::mapContact(0,0,e->mouse_x/sapp_width(),e->mouse_y/sapp_height());break;}
            if(episode::contact(0,0,e->mouse_x/sapp_width(),e->mouse_y/sapp_height(),game,roads))break;
            float x=e->mouse_x/std::max(1,sapp_width()),y=e->mouse_y/std::max(1,sapp_height());
            if(rooms::active() && !prefs::on(PrefTapDoors) && MarlowGrab(x,y)){
                draggingDoor=true;downX=x;downY=y;downTime=clockTime;dragDistance=0;break;
            }
            if(rooms::active() && MarlowTap(x,y))break;
            if(!episode::capture() && (rooms::active() || !hud::pointer(e->mouse_x/std::max(1,sapp_width()),e->mouse_y/std::max(1,sapp_height()),true,mapOpen)))
                sapp_lock_mouse(true);
        }
        break;
    case SAPP_EVENTTYPE_MOUSE_SCROLL:
        if(episode::modal())storyui::scroll(e->scroll_y);
        else if(rooms::active() && !mapOpen)MarlowPinch(std::exp(e->scroll_y*.12f));
        else if(mapOpen)hud::scroll(e->scroll_y,e->mouse_x/sapp_width(),e->mouse_y/sapp_height());
        break;
    case SAPP_EVENTTYPE_MOUSE_UP:
        if(draggingDoor){
            MarlowReleaseDoor();draggingDoor=false;
            if(dragDistance<6 && clockTime-downTime<.45f)MarlowTap(downX,downY);
            break;
        }
        if(!mobile && !mapOpen && e->mouse_button==SAPP_MOUSEBUTTON_LEFT)episode::contact(0,2,e->mouse_x/sapp_width(),e->mouse_y/sapp_height(),game,roads);
        else if(!mobile && mapOpen)hud::mapContact(0,2,e->mouse_x/sapp_width(),e->mouse_y/sapp_height());
        break;
    case SAPP_EVENTTYPE_MOUSE_MOVE:
        if(draggingDoor){
            dragDistance+=std::hypot(e->mouse_dx,e->mouse_dy);
            if(dragDistance>=6)MarlowPull(e->mouse_dx/std::max(1,sapp_width()),e->mouse_dy/std::max(1,sapp_height()));
            break;
        }
        if(!mobile && mapOpen)hud::mapContact(0,1,e->mouse_x/sapp_width(),e->mouse_y/sapp_height());
        else if(!mobile && !sapp_mouse_locked())episode::contact(0,1,e->mouse_x/sapp_width(),e->mouse_y/sapp_height(),game,roads);
        else if(sapp_mouse_locked())MarlowLook(e->mouse_dx*prefs::get(PrefLook),e->mouse_dy*prefs::get(PrefLook)*(prefs::on(PrefInvert)?-1:1));
        break;
    case SAPP_EVENTTYPE_TOUCHES_BEGAN:
    case SAPP_EVENTTYPE_TOUCHES_MOVED:
    case SAPP_EVENTTYPE_TOUCHES_ENDED:
    case SAPP_EVENTTYPE_TOUCHES_CANCELLED:{
        int phase=e->type==SAPP_EVENTTYPE_TOUCHES_BEGAN?0:e->type==SAPP_EVENTTYPE_TOUCHES_MOVED?1:2;
        float w=float(std::max(sapp_width(),1)),h=float(std::max(sapp_height(),1));
        for(int i=0;i<e->num_touches;i++){
            const auto& t=e->touches[i];
            if(!t.changed)continue;
            float x=t.pos_x/w,y=t.pos_y/h;
            if(mapOpen){
                hud::mapContact(t.identifier,e->type==SAPP_EVENTTYPE_TOUCHES_CANCELLED?3:phase,x,y);
                continue;
            }
            if(episode::contact(t.identifier,e->type==SAPP_EVENTTYPE_TOUCHES_CANCELLED?3:phase,x,y,game,roads))continue;
            MarlowAction action=MarlowMap;
            if(!phase && !rooms::active() && hud::pointer(x,y,true,mapOpen,&action)){
                if(action!=MarlowMap){
                    game.pad.quiet[action==MarlowHandbrake?1:2]=0;
                    buttons[t.identifier]=action;
                }
                continue;
            }
            auto it=buttons.find(t.identifier);
            if(it!=buttons.end()){
                auto action=it->second;
                if(phase==2)buttons.erase(it);
                if(hud::heldAction(action))MarlowInput(action,phase!=2 && hud::overControl(x,y,action));
                else if(e->type==SAPP_EVENTTYPE_TOUCHES_ENDED && hud::overControl(x,y,action))
                    MarlowInput(action,1);
            }else if(!mapOpen)surface.input(game,t.identifier,e->type==SAPP_EVENTTYPE_TOUCHES_CANCELLED?3:phase,x,y,w/h,clockTime,rooms::active());
        }
        break;
    }
    case SAPP_EVENTTYPE_RESIZED:episode::save();keep();clear();break;
    case SAPP_EVENTTYPE_UNFOCUSED:
        if(!smoke && !mapOpen)episode::stepAside(game,roads);
        episode::save();keep();clear();break;
    case SAPP_EVENTTYPE_SUSPENDED:
    case SAPP_EVENTTYPE_ICONIFIED:
        if(!smoke && !mapOpen)episode::stepAside(game,roads);
        episode::save();keep();clear();suspended=true;ambience::suspend(true);break;
    case SAPP_EVENTTYPE_RESUMED:
    case SAPP_EVENTTYPE_RESTORED:suspended=false;ambience::suspend(false);break;
    default:break;
    }
}
void cleanup(){
    if(loaded){
        keep();
#ifdef __APPLE__
        MarlowRemoveControls();
#endif
        ambience::stop();episode::release();hud::release();street::release();
        loaded=false;
    }
#if defined(__APPLE__) && TARGET_OS_IOS
    MarlowDiagnosticsStop();
#endif
    sg_shutdown();
}
} // namespace

MarlowState MarlowGetState(){
    MarlowState s{};
    if(!loaded)return s;
    s.driving=game.driving;
    s.canEnter=!game.driving && game.canEnter();s.canLeave=game.driving && game.canLeave();
    s.ultra=street::isUltra();
    s.view=game.view;s.station=station;s.mapOpen=mapOpen;
    s.speedKmh=std::abs(game.car.speed)*3.6f;s.rpm=game.car.rpm;s.gear=game.car.gear;
    s.carX=game.car.x;s.carY=game.car.y;
    s.x=s.driving?s.carX:game.camera.x;s.y=s.driving?s.carY:game.camera.y;
    s.yaw=s.driving?game.car.yaw:game.camera.yaw;
    s.waypointMetres=roads.metres;
    std::snprintf(s.street,sizeof s.street,"%s",roads.street.c_str());
    std::snprintf(s.hint,sizeof s.hint,"%s",roads.guide.hint.c_str());
    s.found=roads.places();s.places=int(roads.spots().size());
    s.veil=game.veil;s.hushed=game.hushed;
    s.side=roads.guide.side;s.about=roads.guide.about;
    s.record=ambience::radioRecord();s.radioWords=prefs::on(PrefCaptions)?ambience::radioWords():"";
    episode::state(s);
#if defined(__APPLE__) && TARGET_OS_IOS
    s.nativeHUD=!s.modal && !s.mapOpen;
#endif
    return s;
}
MarlowDialogue MarlowGetDialogue(){return loaded && !mapOpen?episode::dialogue():MarlowDialogue{};}
void MarlowChoose(MarlowStoryAction action){
    if(loaded && !mapOpen)episode::choose(action,game,roads);
}
static float gameAspect(){return float(std::max(1,sapp_width()))/std::max(1,sapp_height());}
const char* MarlowObjective(){return loaded?episode::objective():"";}
int MarlowDots(MarlowDot* out,int capacity){
    return loaded && !mapOpen && !episode::modal()?rooms::dots(game.camera,gameAspect(),out,capacity):0;
}
int MarlowKeys(MarlowDot* out,int capacity){return loaded && !mapOpen?episode::keys(out,capacity):0;}
void MarlowPressKey(int key){if(loaded && !mapOpen)episode::pressKey(key,game,roads);}
void MarlowVoiceOver(int running){episode::voiceOver(running);}
int MarlowSpokenList(MarlowSpoken* out,int capacity){return loaded && !mapOpen?episode::spokenList(out,capacity):0;}
void MarlowPressSpoken(int key,const char* label){if(loaded && !mapOpen)episode::pressSpoken(key,label,game,roads);}
void MarlowListenSpoken(int key){storyui::listen(key);}
int MarlowTap(float x,float y){
    return loaded && !mapOpen && episode::tap(game.camera,gameAspect(),x,y);
}
int MarlowHolding(){return loaded && !mapOpen && !episode::modal() && rooms::holding();}
void MarlowSpin(float dx,float dy){
    if(MarlowHolding() && std::isfinite(dx) && std::isfinite(dy))rooms::spin(game.camera,dx,dy);
}
int MarlowGrab(float x,float y){
    return loaded && !mapOpen && !episode::modal() && rooms::grab(game.camera,gameAspect(),x,y);
}
void MarlowPull(float dx,float dy){
    if(loaded && !mapOpen && std::isfinite(dx) && std::isfinite(dy))episode::pull(game.camera,gameAspect(),dx,dy);
}
void MarlowReleaseDoor(){rooms::letGo();}
void MarlowPinch(float factor){if(loaded && !mapOpen && !episode::modal())rooms::pinch(factor);}
int MarlowStoryHit(float x,float y){return loaded && !mapOpen && (episode::modal() || storyui::hit(x,y));}
void MarlowClearInput(){if(loaded)clear();}
void MarlowInput(MarlowAction action,float value){
    if(!loaded || unsigned(action)>=axes.size() || !std::isfinite(value))return;
    if(action==MarlowQuality){
        episode::picture(value>.5f?1:2);
        return;
    }
    if(episode::modal())return;
    if(mapOpen && action!=MarlowMap && action!=MarlowReset)return;
    axes[action]=std::clamp(value,-1.f,1.f);
    if(value<=0)return;
    switch(action){
        case MarlowEnterExit:
            if(episode::use(game.camera))break;
            if(game.driving?!episode::canLeave():!episode::canEnter())break;
            if(game.toggleCar()){
                stopInput();
            }
            else hud::toast(game.driving?"Stop beside the kerb":"Move closer to the car",clockTime);
            break;
        case MarlowCamera:
            if(game.driving)game.cycleView();
            else if(!rooms::active())game.cycleFoot();
            break;
        case MarlowRadio:
            if(game.driving)station=ambience::cycleRadio();
            break;
        case MarlowReset:
            mapOpen=false;roads.cancel();clear();
            if(!episode::retry(game,roads)){roads.recover(game);dark=1;keep();}
            ambience::hold(false);
            break;
        case MarlowMap:
            if(!mapOpen && !episode::canMap())break;
            mapOpen=!mapOpen;clear();keep();ambience::hold(mapOpen || episode::paused());break;
        default:break;
    }
}
void MarlowDestination(float east,float north){
    if(!loaded || !episode::canMap())return;
    auto s=MarlowGetState();
    if(!std::isfinite(east) || !std::isfinite(north)){roads.cancel();return;}
    roads.destination({east,north},{s.x,s.y});
    if(mapOpen)MarlowInput(MarlowMap,1);
}
float MarlowTakeBump(){return loaded?std::max(game.takeBump(),episode::takeBump()):0;}
int MarlowTakeNotice(){return loaded?episode::takeNotice():0;}
// Straight to a place that was found before, in the car at its kerb.
void MarlowTravel(int place){
    if(!loaded || !exploring || !episode::canMap() || place<0 || place>=int(roads.visited.size()) || !roads.visited[size_t(place)])return;
    rooms::end();wasInside=false;
    const auto at=roads.spots()[size_t(place)].at;
    if(roads.navigating && roads.guide.goal.place==place)roads.cancel();
    roads.travel(game,{at.x,at.y});
    dark=1;
    if(mapOpen)MarlowInput(MarlowMap,1);else keep();
}
void MarlowLookHeld(int held){if(loaded)game.holding=held && game.driving;}
void MarlowLook(float dx,float dy){
    if(!loaded || mapOpen || episode::modal() || !std::isfinite(dx) || !std::isfinite(dy))return;
    if(rooms::holding())rooms::spin(game.camera,dx/std::max(1,sapp_width()),dy/std::max(1,sapp_height()));
    else if(rooms::active()){lookX+=dx;lookY+=dy;}
    else game.look(dx,dy);
}

sapp_desc sokol_main(int argc,char** argv){
#ifdef __EMSCRIPTEN__
    // The page knows how Play was pressed and what detail was chosen.
    mobile=EM_ASM_INT({return globalThis.MarlowTouch ? 1 : 0;})!=0;
    lean=EM_ASM_INT({return globalThis.MarlowDetail ?? 2;})<2;
#endif
    smoke=!mobile && argc==2 && std::strcmp(argv[1],"--smoke")==0;
    sapp_desc d{};
    d.init_cb=init; d.frame_cb=frame; d.event_cb=event; d.cleanup_cb=cleanup;
    d.width=1360;d.height=820;d.high_dpi=true;
    d.window_title="Marlow  /  The Last Showing";
    d.depth_format=SAPP_PIXELFORMAT_NONE;
    d.logger.func=slog_func;
    return d;
}
