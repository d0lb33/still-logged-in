#include "episode.hpp"
#include "settings.hpp"
#include <deque>
#include <sstream>
#include "characters.hpp"
#include "rooms.hpp"
#include "things.hpp"
#include "renderer.hpp"
#include "narration.hpp"
#include "ambience.hpp"
#include "sokol_app.h"
#ifdef __APPLE__
#include <TargetConditionals.h>
#endif
#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <cstdio>
#if defined(__EMSCRIPTEN__)
#include <emscripten.h>
#else
#include <filesystem>
#include <fstream>
#ifdef __ANDROID__
#include <android/native_activity.h>
#endif
#endif

namespace episode {
namespace {
using namespace story;
using storyui::Cmd;
using storyui::Mode;
using storyui::Input;
storyui::State ui;
float aspect=1;
Story script;
std::string checkpoint;
float step=0,autosave=0;
int foot=0;
bool testing=false;
#ifdef __EMSCRIPTEN__
EM_JS(int, writeBrowser,(const char* text),{
    try {localStorage.setItem('marlow.voicemail.1',UTF8ToString(text));return 1;}catch(e){return 0;}
});
EM_JS(void, readBrowser,(char* text),{
    try {stringToUTF8(localStorage.getItem('marlow.voicemail.1')||'',text,8193);}catch(e){}
});
std::string read(){char data[8193]{};readBrowser(data);return data;}
bool write(const std::string& text){return writeBrowser(text.c_str())!=0;}
#else
namespace fs=std::filesystem;
fs::path path(){
    if(auto p=std::getenv("MARLOW_SAVE_DIR"))return fs::path(p)/"voicemail.sav";
#if defined(__ANDROID__)
    auto a=static_cast<const ANativeActivity*>(sapp_android_get_native_activity());
    if(a && a->internalDataPath)return fs::path(a->internalDataPath)/"voicemail.sav";
#elif defined(_WIN32)
    if(auto p=std::getenv("LOCALAPPDATA"))return fs::path(p)/"Marlow"/"voicemail.sav";
#else
    if(auto p=std::getenv("HOME"))return fs::path(p)/"Library/Application Support/Marlow/voicemail.sav";
#endif
    return {};
}
std::string read(){
    std::ifstream file(path(),std::ios::binary);
    char buffer[8193]{};
    file.read(buffer,sizeof buffer);
    return file.gcount()>8192?std::string{}:std::string(buffer,size_t(file.gcount()));
}
bool write(const std::string& text){
    auto dest=path();
    if(dest.empty())return false;
    std::error_code ec;
    fs::create_directories(dest.parent_path(),ec);
    if(ec)return false;
    auto tmp=dest;tmp+=".tmp";
    std::ofstream file(tmp,std::ios::binary|std::ios::trunc);
    file<<text;
    file.close();
    if(!file)return false;
    fs::rename(tmp,dest,ec);
    return !ec;
}
#endif
#include "settings.inl"
void fx(const std::string& name,float gain=.6f){
    Event e{Kind::effect,name};e.gain=gain;narration::send(e);
}
// Same kerb search as Roam. Pick a lane in the direction of traffic, then
// walk along that kerb until the entire door can open next to a clear spot.
void park(Drive& d,const Roads& roads,float x,float y,bool seated){
    float best=1e8f,cx=x,cy=y,dx=1,dy=0,off=0;
    for(auto& e:roads.streets)for(size_t i=1;i<e.points.size();i++){
        if(e.width==4.7f)continue; // Marlow Passage has no vehicle lane.
        auto a=e.points[i-1],b=e.points[i];
        float l=std::hypot(b.x-a.x,b.y-a.y);
        if(l<.1f)continue;
        float u=(b.x-a.x)/l,v=(b.y-a.y)/l;
        float k=std::clamp((x-a.x)*u+(y-a.y)*v,0.f,l),qx=a.x+k*u,qy=a.y+k*v;
        float r=std::hypot(x-qx,y-qy);
        if(r>=best)continue;
        if((x-qx)*v-(y-qy)*u<0){u=-u;v=-v;}
        cx=qx;cy=qy;dx=u;dy=v;off=e.width*.5f-1.35f;best=r;
    }
    d.view=1;
    for(int k:{0,6,-6,12,-12,18,-18}){
        float a=cx+dy*off+dx*k,b=cy-dx*off+dy*k;
        if(k!=-18 && d.ground.clearance(a,b)<=1.f)continue;
        d.spawn(a,b,std::atan2(dx,dy),seated);
        if(!seated || d.canLeave() || k==-18)break;
    }
}
void spawn(Spawn where,Drive& d,Roads& roads){
    rooms::end();roads.cancel();MarlowClearInput();
    step=0;
    d.window=d.lamp=0;
    d.cold=where==Spawn::car;
    switch(where){
    case Spawn::free:d.reset();break;
    case Spawn::car:park(d,roads,3,-4.5f,true);break;
    case Spawn::drive:park(d,roads,-8,-20,true);break;
    case Spawn::lookout:park(d,roads,hillX,hillY,true);break;
    default:
        park(d,roads,6,-4.5f,false);
        if(where==Spawn::street){
            d.camera.x=0;d.camera.y=-3.6f;d.camera.yaw=3.141593f;
            d.camera.z=d.ground.height(0,-3.6f)+1.62f;
        }else rooms::begin(d.camera,where==Spawn::booth?rooms::Spawn::booth:
                         where==Spawn::landing?rooms::Spawn::landing:rooms::Spawn::entrance);
    }
}
void events(Drive& d,Roads& roads){
    for(auto& e:script.takeEvents()){
        switch(e.kind){
        case Kind::spawn:spawn(e.spawn,d,roads);break;
        case Kind::route:roads.destination({hillX,hillY},{d.car.x,d.car.y});break;
        case Kind::save:save();break;
        default:narration::send(e);break;
        }
    }
}
void start(Mode mode,bool resume,Drive& d,Roads& roads){
    MarlowClearInput();rooms::end();roads.cancel();
    narration::reset();characters::set({});
    settings::flush();ui.settings=ui.credits=false;ui.notice.clear();
    storyui::reset();ui.raised=0;ui.mode=mode;ui.paused=false;ui.prompt.clear();
    script.menu=false;
    d.window=d.lamp=0;d.cold=false;
    ambience::suspend(false);
    if(mode==Mode::story){
        if(!resume || !script.restore(checkpoint))script.begin();
        events(d,roads);save();
    }else d.reset();
}
void interact(rooms::Event hit){
    using R=rooms::Event;
    auto act=[](Action action){if(storyMode())script.act(action);};
    switch(hit){
    case R::doorStuck:fx("door_front_stuck_1");act(Action::doorStuck);break;
    case R::frontLift:fx("door_front_open_2");break;
    case R::frontOpen:act(Action::enter);break;
    case R::exit:
        if(rooms::inside()){fx("door_front_close");act(Action::outside);}
        rooms::leave();break;
    case R::stairOpen:fx("door_swing_1");break;
    case R::boothOpen:fx("door_swing_2");break;
    case R::seats:case R::fire:case R::paper:case R::jamb:case R::examine:{
        std::string key=hit==R::seats?"lobby/door.stalls":rooms::examined();
        for(auto& t:props::all)if(key==t.key){
            if(*t.sound)fx(t.sound,t.volume);
            if(storyMode())script.examine(t.key);
            break;
        }
        break;
    }
    case R::phone:act(Action::pickup);break;
    default:break;
    }
}
void perform(Input in,Drive& d,Roads& r){
    switch(in.cmd){
    case Cmd::picker:ui.picker=int(in.value);break;
    case Cmd::settings:ui.picker=-1;ui.settings=true;ui.notice.clear();break;
    case Cmd::credits:ui.credits=true;break;
    case Cmd::back:
        if(ui.picker>=0)ui.picker=-1;
        else if(ui.credits)ui.credits=false;
        else {ui.settings=false;ui.notice.clear();settings::flush();}
        break;
    case Cmd::dismiss:
        ui.picker=-1;ui.credits=ui.settings=false;ui.notice.clear();settings::flush();
        if(ui.paused)perform(Cmd::resume,d,r);
        break;
    case Cmd::option:
        if(ui.settings && in.value>=0 && in.value<int(PrefCount)){
            auto k=MarlowOption(int(in.value));
            float value=in.position<0?std::fmod(prefs::get(k)+1,prefs::high(k)+1):
                prefs::low(k)+in.position*(prefs::high(k)-prefs::low(k));
            settings::set(k,value);
            ui.picker=-1;
        }
        break;
    case Cmd::log:settings::share();break;
    case Cmd::map:case Cmd::reset:
        perform(Cmd::dismiss,d,r);
        MarlowInput(in.cmd==Cmd::map?MarlowMap:MarlowReset,1);break;
    case Cmd::play:case Cmd::restart:start(Mode::story,in.cmd==Cmd::play && ui.saved,d,r);break;
    case Cmd::home:save();start(Mode::title,false,d,r);break;
    case Cmd::explore:start(Mode::explore,false,d,r);break;
    case Cmd::pause:case Cmd::resume:
        if(ui.mode==Mode::title)break;
        if(storyMode() && script.dragging)script.act(Action::drop);
        ui.settings=ui.credits=false;settings::flush();
        ui.paused=in.cmd==Cmd::pause;script.menu=ui.paused;
        MarlowClearInput();ambience::suspend(ui.paused);
        if(ui.paused)save();
        break;
    case Cmd::use:MarlowInput(MarlowEnterExit,1);break;
    case Cmd::action:
        if(storyMode() && script.act(in.action,in.value)){
            if(in.action==Action::torch)fx(script.torch?"torch_on":"torch_off");
            events(d,r);
        }
        break;
    default:break;
    }
}
}
void load(sg_pixel_format format,bool mobile,bool smoke){
    testing=smoke;
    ui.touch=mobile;
    storyui::load(format);narration::load();
    if(smoke){ui.mode=Mode::explore;return;}
    settings::load();
    checkpoint=read();
    Story check;
    ui.saved=check.restore(checkpoint);
}
void frame(float dt,int width){if(!testing)settings::measure(dt,width);}
void picture(int mode){settings::set(PrefPicture,float(mode));}
void save(){
    settings::flush();
    if(!storyMode() || testing)return;
    auto bytes=script.serialize();
    if(ui.saved && bytes==checkpoint && !ui.failed)return;
    ui.failed=!write(bytes);
    checkpoint=std::move(bytes);ui.saved=true;autosave=0;
}
void release(){save();storyui::release();narration::release();}
bool paused(){return ui.paused;}
bool idleScreen(){
    return ui.paused || ui.mode==Mode::title || script.black ||
           ((script.screen!=Screen::none || script.showing) && ui.raised>=1 && storyui::idle());
}
bool covered(){
    return !paused() && storyMode() && storyui::opaque(script);
}
void cancelTouch(){
    storyui::cancelTouch();
    if(storyMode() && script.dragging)script.act(Action::drop);
}
bool storyMode(){return ui.mode==Mode::story;}
bool modal(){return paused() || ui.mode==Mode::title || (storyMode() && (script.still() || script.screen!=Screen::none));}
bool capture(){return modal() || (storyMode() && script.choices);}
bool canLeave(){return !modal() && (!storyMode() || script.s.beat==Beat::after ||
              (script.s.beat==Beat::car && script.s.declined));}
bool canEnter(){return !modal() && !rooms::active() && (!storyMode() || script.s.beat==Beat::after);}
bool canMap(){return !modal() && !rooms::active();}
void horn(bool down){
    static bool previous=false;
    if(down && !previous && storyMode() && !modal())script.act(Action::horn);
    previous=down;
}
bool use(){
    if(!rooms::active())return false;
    interact(rooms::use());return true;
}
const char* objective(){
    static std::string goal;
    goal=storyMode()?script.what():"Explore the city or walk through the Marlow.";
    return goal.c_str();
}
bool tap(const Walk& w,float aspect,float nx,float ny){
    if(modal() || !rooms::active())return false;
    bool puttingBack=rooms::holding();
    auto event=rooms::tap(w,aspect,nx,ny);
    interact(event);
    return puttingBack || event!=rooms::Event::none;
}
void pull(const Walk& w,float aspect,float dx,float dy){
    if(!modal())interact(rooms::pull(w,aspect,dx,dy));
}
bool retry(Drive& d,Roads& roads){
    if(storyMode()){save();start(Mode::story,true,d,roads);return true;}
    rooms::end();return false;
}
void state(MarlowState& out){
    out.paused=paused();out.story=storyMode();out.modal=modal();out.indoors=rooms::active();
    out.parkedIntro=out.driving && storyMode() && script.s.beat==Beat::car;
    out.rings=storyMode()?script.ripples:0;
    out.canEnter&=canEnter();out.canLeave&=canLeave();
}
MarlowDialogue dialogue(){
    MarlowDialogue out{};
    if(modal())return out;
    out.prompt=ui.prompt.c_str();
    if(!storyMode())return out;
    const auto& sub=script.choices && script.subtitle.text.empty()?script.standing:script.subtitle;
    out.speaker=sub.who.c_str();out.words=sub.text.c_str();
    out.caption=script.caption.c_str();out.hint=script.hint.c_str();
    out.replies=script.choices;
    out.phone=script.canPhone() && !script.choices;
    out.flashlight=script.hasTorch();out.lit=script.torch;
    out.hangingUp=script.line==Line::calling;
    out.call=script.canCall() && rooms::active();
    return out;
}
void choose(MarlowStoryAction action,Drive& d,Roads& r){
    if(paused()){
        if(action==MarlowResume)perform(Cmd::resume,d,r);
        if(action==MarlowTitle)perform(Cmd::home,d,r);
        return;
    }
    if(modal())return;
    auto current=dialogue();
    switch(action){
    case MarlowResume:case MarlowTitle:break;
    case MarlowPause:perform(Cmd::pause,d,r);break;
    case MarlowPhone:if(current.phone)perform(Action::phone,d,r);break;
    case MarlowFlashlight:if(current.flashlight)perform(Action::torch,d,r);break;
    case MarlowCall:if(current.call)perform(Action::call,d,r);break;
    case MarlowHangUp:if(current.hangingUp)perform(Action::hangUp,d,r);break;
    case MarlowLetGo:if(current.replies)perform(Action::go,d,r);break;
    case MarlowPress:if(current.replies)perform(Action::press,d,r);break;
    case MarlowPlayEvidence:if(current.replies)perform(Action::play,d,r);break;
    case MarlowInteract:if(current.prompt && *current.prompt)perform(Cmd::use,d,r);break;
    }
}
void draw(MarlowState state,int width,int height,float dt){
    if(testing)return;
    aspect=float(width)/std::max(1,height);
    ui.mask=street::fingerMask();
    storyui::draw(ui,script,state,width,height,dt);
}
void tick(Drive& d,Roads& r,float dt,const Controls& controls){
    if(paused())return;
    if(ui.mode==Mode::title){
        // Keep the marquee clear of the left-aligned title and buttons.
        float offset=aspect>1.15f ? std::atan(.235f*aspect) : .02f;
        d.camera.yaw=std::atan2(-d.camera.x,-d.camera.y)-offset;
        d.camera.pitch=aspect>1.15f?.135f:.025f;
        return;
    }
    bool story=storyMode();
    auto& w=d.camera;
    bool torch=story && script.torch && script.hasTorch() && script.line!=Line::calling;
    bool picked=!story || script.s.beat>=Beat::booth;
    d.cold=story && script.s.beat==Beat::car;
    float window=story?(d.cold && script.wound?1.f:script.windowGoal):0;
    d.window+=std::clamp(window-d.window,-dt*.95f,dt*.95f);
    d.lamp=story?script.lamp:0;
    rooms::settleDoors(dt);
    if(!rooms::active() && !d.driving && std::abs(w.x)<3.2f && w.y>-.95f && w.y<.75f)
        rooms::begin(w,rooms::Spawn::approach);
    if(rooms::active()){
        float x=w.x,y=w.y;
        interact(rooms::tick(w,dt,modal()?Controls{}:controls,torch,story&&script.s.dark,picked,
            story?script.glow:0,story?script.swing:0));
        if(rooms::inside())step+=std::hypot(w.x-x,w.y-y);else step=0;
        if(rooms::inside() && step>.64f){
            step=0;fx(std::string(rooms::upstairs()?"step_boards_":"step_terrazzo_")+std::to_string(1+foot%6),.37f);
            ++foot;
        }
    }else if(!modal() || d.cold)d.update(dt,modal()?Controls{}:controls);
    ui.prompt=rooms::active()?rooms::prompt():"";
    ui.dotCount=modal()?0:rooms::dots(w,aspect,ui.dots,32);

    int room=!rooms::inside()?0:!rooms::upstairs()?1:rooms::height()>6.9f?3:2;
    if(!story){narration::stage(room,1,0,1);return;}
    World world{};
    world.driving=d.driving;
    world.x=d.driving?d.car.x:w.x;world.y=d.driving?d.car.y:w.y;
    world.z=d.driving?d.car.z:rooms::active()?rooms::height():w.z-1.62f;
    world.yaw=d.driving?d.car.yaw:w.yaw;
    world.look=d.driving?w.yaw-d.car.yaw:0;
    world.speed=d.driving?d.car.speed:0;
    world.room=!rooms::inside()?Room::street:rooms::upstairs()?Room::upstairs:Room::lobby;
    if(d.driving && !modal() && d.car.impact>.6f)script.act(Action::bump,d.car.impact);
    script.update(dt,world);
    events(d,r);
    if((autosave+=dt)>5){autosave=0;save();}
    narration::stage(room,d.driving?d.window:1,script.pan,script.loud);
    characters::Pose pose;
    pose.sam=script.sam==Sam::passenger?characters::Sam::passenger:
        script.sam==Sam::none?characters::Sam::absent:characters::Sam::street;
    pose.calling=script.line==Line::calling;
    pose.line=script.voice;pose.lineSeconds=float(script.voiceTime);pose.lamp=script.lamp;
    pose.listening=script.voice.find("j.")==0;
    using Hand=characters::Hand;
    pose.reading=!script.black && (script.screen!=Screen::none || script.showing);
    pose.maya=script.showing || script.screen==Screen::maya;
    pose.widePage=script.showing || (pose.maya && script.s.unlocked && !script.incoming);
    pose.docked=d.driving && d.view==1 && !pose.reading && !script.black && script.canPhone();
    ui.raised=pose.reading?std::min(1.f,ui.raised+dt*3.9f):0;
    pose.raised=ui.raised*ui.raised*(3-2*ui.raised);
    pose.motion=storyui::advanceHands(dt,pose.reading,pose.widePage && aspect>1.44f);
    if(pose.reading)pose.hand=Hand::phone;
    else if(script.screen==Screen::none){
        if(script.line==Line::calling)pose.hand=Hand::call;
        else if(torch)pose.hand=Hand::torch;
        else if(rooms::focus()==rooms::Event::frontLift)pose.hand=Hand::key;
        else if(d.driving && d.view==1 && !d.cold)pose.hand=Hand::wheel;
    }
    characters::set(pose);
}
bool contact(uintptr_t id,int phase,float x,float y,Drive& d,Roads& r){
    Input in;
    if(!storyui::contact(id,phase,x,y,in))return modal();
    if(in.cmd!=Cmd::none)perform(in,d,r);
    return true;
}
bool key(int k,Drive& d,Roads& r){
    if(testing)return false;
    auto run=[&](Input in){perform(in,d,r);return true;};
    if(ui.settings){
        if(k==SAPP_KEYCODE_ESCAPE || k==SAPP_KEYCODE_BACKSPACE)return run(Cmd::back);
        return true;
    }
    if(ui.mode==Mode::title){
        if(k==SAPP_KEYCODE_ENTER)return run(Cmd::play);
        if(k==SAPP_KEYCODE_X)return run(Cmd::explore);
        return false;
    }
    if(paused()){
        if(k==SAPP_KEYCODE_ESCAPE || k==SAPP_KEYCODE_ENTER)return run(Cmd::resume);
        return true;
    }
    if(k==SAPP_KEYCODE_ESCAPE){
        if(storyMode() && !script.incoming && script.screen!=Screen::none && (script.screen!=Screen::jules || script.s.rang))return run(Action::phone);
        if(storyMode() && script.showing)return run(Action::cancel);
        if(!sapp_mouse_locked())return run(Cmd::pause);
        return false;
    }
    if(!storyMode())return false;
    if(k==SAPP_KEYCODE_P && (script.screen!=Screen::jules || script.s.rang))return run(Action::phone);
    if(script.screen==Screen::maya){
        if(script.incoming && k==SAPP_KEYCODE_ENTER)return run(Action::answer);
        if(!script.s.unlocked && storyui::keypad()){
            if(k>=SAPP_KEYCODE_0 && k<=SAPP_KEYCODE_9)return run(Input(Action::digit,k-SAPP_KEYCODE_0));
            if(k==SAPP_KEYCODE_BACKSPACE)return run(Action::erase);
        }
        if(k==SAPP_KEYCODE_SPACE)return run(Action::toggle);
        if(k==SAPP_KEYCODE_LEFT || k==SAPP_KEYCODE_RIGHT)return run(Input(Action::jump,k==SAPP_KEYCODE_RIGHT?1:-1));
        return true;
    }
    if(k==SAPP_KEYCODE_C)return run(script.line==Line::calling?Action::hangUp:Action::call);
    if(k==SAPP_KEYCODE_T)return run(Action::torch);
    if(k==SAPP_KEYCODE_ENTER && script.screen==Screen::jules)return run(script.line==Line::calling?Action::wind:Action::call);
    if(script.choices && k>=SAPP_KEYCODE_1 && k<=SAPP_KEYCODE_5){
        int i=k-SAPP_KEYCODE_1;
        if(script.showing){
            auto list=script.exhibits();
            if(i<int(list.size()))return run(Input(Action::show,int(list[i])));
        }else if(i<3)return run(i==0?Action::go:i==1?Action::press:Action::play);
    }
    return false;
}
}
