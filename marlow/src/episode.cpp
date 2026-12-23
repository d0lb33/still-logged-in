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
float torchClick=0,phoneClick=0; // felt in the hand, until taken
float aspect=1;
Story script;
// The street as the story asks it (Roam.swift).
struct Pavement final:Street {
    Drive* d=nullptr;
    Roads* r=nullptr;
    float gloom=0,gas=0;
    Companion& sam() override {return d->sam();}
    void passenger(bool there) override {d->samAboard=there;}
    float dark() const override {return gloom;}
    float blend() const override {return d->blend();}
    bool seated() const override {return d->seated();}
    bool samSits() const override {return d->samSits();}
    std::optional<space::V3> samAt() const override {return d->samAt();}
    bool samUnseen() const override {return d->samUnseen();}
    bool outside() const override {return d->outside();}
    float seatBearing() const override {return d->seatBearing();}
    space::V3 eye() const override {auto& l=d->lens();return {l.x,l.y,l.z};}
    space::Frame car() const override {return d->frame();}
    float throttle() const override {return gas;}
    float farDoor() const override {return d->farDoor;}
    bool farDoorFree() const override {return d->farDoorFree();}
    bool boardable() const override {return d->boardable();}
    bool queuing() const override {return r->queuing(*d);}
    float left() const override {
        return r->navigating && std::hypot(r->target.x-hillX,r->target.y-hillY)<12?std::max(0.f,r->guide.left()):0;
    }
    float clear(space::V2 p) const override {return d->ground.clear(p).distance;}
    float height(space::V2 p) const override {return d->ground.height(p);}
    void hold(bool on) override {d->held=on;}
    void sit() override {d->spawn(d->car.x,d->car.y,d->car.yaw,true);}
    void park(space::V2 p) override {r->park(*d,{p.x,p.y},d->driving);}
    void right() override {r->right(*d);}
    void toward(std::optional<space::V2> way) override {d->toward=way;}
    void whole() override {d->mend();d->farDoorShut();r->park(*d,{hillX,hillY},true);}
    void own(bool only) override {d->ownEyes(only);}
    void shutDoors() override {rooms::shut();}
} pavement;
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
// The phones of the story in the world, after Handset.swift: where each one is,
// and what a finger on it does. It reads the story once a frame and tells it
// nothing: the buttons on the glass do that.
struct Handset {
    bool pending=false;    // a finger is on its way to the phone on the dash
    float waited=0;
    float turning=-1,opened=0; // looking round for the window's handle
    bool cranking=false;
    bool driving=false,seated=false;
    float lull=0;          // how long the car has stood: a short stop is no stop
    int dots=0;            // the width of the drawn picture in its own dots
} set;
void spawn(Spawn where,Drive& d,Roads& roads){
    rooms::end();roads.cancel();MarlowClearInput();
    step=0;set={};
    d.window=d.lamp=0;
    d.cold=where==Spawn::car;
    switch(where){
    case Spawn::free:d.reset();break;
    case Spawn::car:d.view=1;roads.park(d,{3,-4.5f},true);break;
    case Spawn::drive:d.view=1;roads.park(d,{6,-4.5f},true);break;
    case Spawn::lookout:d.view=1;roads.park(d,{hillX,hillY},true);break;
    default:
        d.view=1;
        roads.park(d,{6,-4.5f},false);
        d.stand(0,-3.6f,3.141593f);
        if(where!=Spawn::street) rooms::begin(d.camera,where==Spawn::booth?rooms::Spawn::booth:
                         where==Spawn::landing?rooms::Spawn::landing:rooms::Spawn::entrance);
    }
}
void events(Drive& d,Roads& roads){
    for(auto& e:script.takeEvents()){
        switch(e.kind){
        case Kind::spawn:spawn(e.spawn,d,roads);break;
        case Kind::route:{
            std::vector<MapPoint> by;
            if(e.scenic)for(auto p:scenic)by.push_back({p.x,p.y});
            roads.destination({hillX,hillY},{d.car.x,d.car.y},by,d.car.yaw);
            break;
        }
        case Kind::save:save();break;
        default:narration::send(e);break;
        }
    }
}
void start(Mode mode,bool resume,Drive& d,Roads& roads){
    MarlowClearInput();rooms::end();roads.cancel();
    narration::reset();characters::set({});
    settings::flush();ui.settings=ui.credits=false;ui.notice.clear();
    storyui::reset();set={};ui.held=ui.rolling=false;ui.mode=mode;ui.paused=false;ui.prompt.clear();
    script.menu=false;
    d.window=d.lamp=0;d.cold=false;
    d.ownEyes(mode==Mode::story); // told through Jules's own eyes, never over a shoulder
    d.renew();                    // a whole car, and every post where it stood
    d.sam().remove();d.samAboard=d.held=false;d.toward.reset();d.farDoorShut();d.veil=0;
    pavement.d=&d;pavement.r=&roads;pavement.gas=0;script.street=&pavement;
    ambience::hold(false);
    if(prefs::calm())prefs::values[PrefSteady]=1;
    if(mode==Mode::story){
        if(!resume || !script.restore(checkpoint))script.begin();
        events(d,roads);save();
    }else d.reset();
}
// What the story wants on somebody's screen, and where. How fast the car goes has
// no say in it: what Jules has picked up stays in the hand until it is put down.
characters::Phone wanted(bool seated){
    using P=characters::Phone;
    const auto& s=script;
    if(s.black)return P::away;
    if(s.showing || s.screen!=Screen::none)return P::hand;
    if(s.line!=Line::idle && !seated)return P::corner;
    return seated && s.canPhone()?P::cradle:P::away;
}
void phone(characters::Pose& pose,Drive& d,float dt){
    const auto& s=script;
    if(set.pending && ((set.waited+=dt)>.6f || characters::reaching()>.9f)){ // whatever the hand does, what was touched happens
        set.pending=false;script.act(Action::hangUp);
    }
    const float speed=std::abs(d.car.speed);
    set.lull=speed>1?0:set.lull+dt;
    ui.wheel=d.driving;ui.rolling=d.driving && (speed>1.6f || (ui.rolling && set.lull<=2));
    set.driving=d.driving;set.seated=d.driving || d.inCabin();
    pose.phone=wanted(set.seated);
    pose.maya=s.screen==Screen::maya || s.showing || (s.s.beat!=Beat::car && s.s.beat!=Beat::marlow);
    if(s.screen==Screen::jules && !s.showing)pose.maya=false;
    if(pose.phone==characters::Phone::corner)pose.maya=false; // Jules is the one who calls
    ui.held=pose.phone==characters::Phone::hand;ui.corner=pose.phone==characters::Phone::corner;
    pose.wide=ui.held && pose.maya && aspect>1.2f && !d.driving && s.s.unlocked && !s.incoming && !s.showing && storyui::wideTape();
    ui.side=pose.wide;ui.her=pose.maya;
    storyui::follow(&script,ui,dt);
    pose.wheel=d.driving;pose.rolling=ui.rolling;
    pose.desk=!s.s.unlocked;
    pose.calling=s.line!=Line::idle;
    pose.ringing=s.incoming && !s.picked;pose.rings=s.ripples;
    pose.clamp=!s.black && s.s.beat!=Beat::after;
    pose.still=prefs::calm();
    storyui::measure(pose.box,pose.edge);
    pose.seat=storyui::seat(ui);
    pose.dots=set.dots>0?set.dots/pose.box[0]:3;
    pose.touching=storyui::finger(pose.touch);
    pose.page=storyui::page;
    d.hushed=storyui::hushes(); // standing, the large phone lies where the way is told
}
// Jules looks round, takes the handle and turns it. The glass goes as far as the
// handle has been turned.
void window(Drive& d,float dt){
    if(!d.driving){set.turning=-1;set.cranking=false;return;}
    if(set.turning<0)return;
    const float was=set.turning;
    set.turning+=dt;
    const float k=std::min(1.f,dt*(prefs::on(PrefSteady)?1.2f:2.f)*1.6f);
    d.look(std::remainder(d.car.yaw-.86f-d.camera.yaw,6.2831853f)*k/.0025f,(d.camera.pitch+.62f)*k/.0025f);
    if(was<.7f && set.turning>=.7f){
        script.act(Action::wind);
        set.opened=script.wound;
        set.cranking=!ui.rolling && !prefs::calm() && characters::windWindow(!script.wound);
    }
    if(set.turning>(set.cranking?5.f:2.9f)){set.turning=-1;set.cranking=false;}
}
void interact(rooms::Event hit){
    using R=rooms::Event;
    auto act=[](Action action){if(storyMode())script.act(action);};
    switch(hit){
    case R::doorStuck:fx("door_front_stuck_1");act(Action::doorStuck);break;
    case R::refused:fx("door_front_stuck_1",.3f);break;
    case R::frontLift:fx("door_front_open_2");break;
    case R::frontOpen:act(Action::enter);break;
    case R::exit:
        if(rooms::inside())act(Action::outside);
        rooms::leave();break;                   // the doors stay as they were left
    case R::frontShut:fx("door_front_close");break;
    case R::stairOpen:fx("door_swing_1");break;
    case R::stairShut:case R::boothShut:fx(hit==R::boothShut?"door_office_close_2":"door_office_close_1");break;
    case R::boothOpen:fx("door_swing_2");break;
    case R::seats:case R::fire:case R::paper:case R::jamb:case R::examine:{
        std::string key=hit==R::seats?"lobby/door.stalls":rooms::examined();
        for(auto& t:props::all)if(key==t.key){
            if(*t.sound)fx(t.sound,t.volume);
            if(storyMode())script.examine(t.key);
            else{ui.caption=t.caption;ui.captionTime=2.4f;}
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
        MarlowClearInput();ambience::hold(ui.paused);
        if(ui.paused)save();
        break;
    case Cmd::use:MarlowInput(MarlowEnterExit,1);break;
    case Cmd::callMaya:
        if(!storyMode() || !script.canCall())break;
        perform(Action::call,d,r);
        if(!d.driving && script.line!=Line::idle)script.screen=Screen::none; // low in the hand, by the ear
        break;
    case Cmd::lower: // back on the dash, or into the pocket
        if(!storyMode() || script.incoming)break;
        if(script.dragging)script.act(Action::drop);
        if(script.showing)script.act(Action::cancel);
        script.screen=Screen::none;
        break;
    case Cmd::click:
        if(in.value==1)fx("ui_key",.10f);
        phoneClick=in.value==1?.22f:in.value==2?.6f:.14f;
        break;
    case Cmd::hangCradle:
        if(set.pending)break;
        if(!ui.rolling && !ui.spoken && !prefs::calm() && characters::tapCradle(0,-.040f)){set.pending=true;set.waited=0;}
        else perform(Action::hangUp,d,r);
        break;
    case Cmd::wind:
        if(!storyMode() || !script.window || set.turning>=0)break;
        if(script.screen!=Screen::none || script.showing)perform(Cmd::lower,d,r); // it takes a hand
        set.turning=0;break;
    case Cmd::action:
        if(!storyMode()){
            if(in.action==Action::torch && rooms::inside()){ui.torch=!ui.torch;fx(ui.torch?"torch_on":"torch_off");torchClick=.3f;}
            break;
        }
        if(script.act(in.action,in.value)){
            if(in.action==Action::torch){fx(script.torch?"torch_on":"torch_off");torchClick=.3f;}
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
void night(float dark){pavement.gloom=dark;}
void stepAside(Drive& d,Roads& r){
    if(testing || ui.mode==Mode::title || ui.paused)return;
    if(storyMode() && (script.black || script.title || script.closing))return;
    perform(Cmd::pause,d,r);
}
void release(){save();storyui::release();narration::release();}
bool paused(){return ui.paused;}
bool idleScreen(){
    return ui.paused || ui.mode==Mode::title || script.black ||
           ((script.screen!=Screen::none || script.showing) && characters::held().up && storyui::idle());
}
bool covered(){
    return !paused() && storyMode() && storyui::opaque(script);
}
void cancelTouch(){
    storyui::cancelTouch();
    if(storyMode() && script.dragging)script.act(Action::drop);
}
bool storyMode(){return ui.mode==Mode::story;}
bool modal(){return paused() || ui.mode==Mode::title || (storyMode() && (script.black || script.menu || (!set.driving && wanted(set.seated)==characters::Phone::hand)));}
bool capture(){return modal() || (storyMode() && (script.choices || ui.held));}
bool canLeave(){return !modal() && !(storyMode() && script.watching);}
bool canEnter(){return !modal() && !rooms::active();}
bool canMap(){return !modal() && !rooms::active();}
void horn(bool down){
    static bool previous=false;
    if(down && !previous && storyMode() && !modal())script.act(Action::horn);
    previous=down;
}
bool use(const Walk& eye){
    if(!rooms::active())return false;
    interact(rooms::use(eye));return true;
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
float takeBump(){
    const float b=std::max({rooms::takeBump(),torchClick,phoneClick});
    torchClick=phoneClick=0;
    return b;
}
int takeNotice(){
    const auto k=storyMode()?script.feel:Feel::none;
    script.feel=Feel::none;
    return int(k);
}
void state(MarlowState& out){
    out.paused=paused();out.story=storyMode();out.modal=modal();out.indoors=rooms::active();
    out.parkedIntro=out.driving && storyMode() && script.s.beat==Beat::car;
    out.rings=storyMode()?script.ripples:0;
    out.canEnter&=canEnter();out.canLeave&=canLeave();
}
MarlowDialogue dialogue(){
    MarlowDialogue out{};
    if(modal() || (storyMode() && ui.held))return out; // beside the phone the words have their own place
    out.prompt=ui.prompt.c_str();
    if(!storyMode()){
        out.speaker=out.words=out.hint="";out.caption=ui.caption.c_str();
        out.flashlight=rooms::inside();out.lit=ui.torch;
        return out;
    }
    if(script.showing)return out; // what there is to play him has its own words
    const auto& sub=script.choices && script.subtitle.text.empty()?script.standing:script.subtitle;
    static std::string speaker;
    speaker=sub.name();
    out.speaker=speaker.c_str();out.words=sub.text.c_str();
    out.caption=script.caption.c_str();out.hint=script.tip.c_str();
    out.replies=script.choices;
    out.phone=script.canPhone() && !set.driving && !script.incoming && !script.watching && script.line!=Line::calling; // at the wheel it has a button of its own
    out.flashlight=script.hasTorch();out.lit=script.torch;
    out.hangingUp=0; // the phone itself, low in the hand or on the dash, has that button
    out.call=script.canCall() && rooms::active();
    return out;
}
// What is drawn here and not by the system, by the names it has in the native game.
static const Input small[]{Cmd::wind,Cmd::lower,Action::phone};
int keys(MarlowDot* out,int capacity){
    if(!storyMode() || paused() || script.black)return 0;
    int n=0;
    for(int i=0;i<3 && n<capacity;i++){
        if(i==1 && !ui.held)continue;
        if(i==2 && (!set.driving || ui.held))continue;      // on foot the system's own button does it
        float at[2];
        if(!storyui::find(small[i],at))continue;
        out[n++]={at[0],at[1],i,i==0?script.wound?"Close the window":"Wind the window down":i==1?"Put the phone away":"Phone"};
    }
    return n;
}
void pressKey(int key,Drive& d,Roads& r){
    MarlowDot now[3];
    for(int i=0,n=keys(now,3);i<n;i++)if(now[i].nearby==key)perform(small[key],d,r);
}
void voiceOver(bool on){ui.spoken=on;}
int spokenList(MarlowSpoken* out,int capacity){return storyMode() && !paused()?storyui::spoken(out,capacity):0;}
void pressSpoken(int key,const char* label,Drive& d,Roads& r){
    Input in;
    if(!storyMode() || paused() || !label || !storyui::speak(key,label,in))return;
    if(in.cmd!=Cmd::none)perform(in,d,r);
    while(storyui::next(in))perform(in,d,r);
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
    case MarlowCall:if(current.call)perform(Cmd::callMaya,d,r);break;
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
    if(ui.touch){ui.scale=sapp_dpi_scale();ui.safe=glassPoints.width>0?&glassPoints.edge:nullptr;}
    const auto& h=characters::held();
    std::copy_n(&h.quad[0][0],8,&ui.quad[0][0]);
    ui.seen=h.seen;ui.up=h.up;ui.parked=h.parked;set.dots=width;
    ui.winder=storyMode() && script.window && set.turning<0 && characters::winderAt(ui.winderAt);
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
    // A visitor has a torch in the rooms as well.
    bool torch=story?script.torch && script.hasTorch():ui.torch && rooms::inside();
    // Locked, her phone goes back on the desk and can be taken up from there again.
    bool picked=!story || script.s.unlocked || script.screen==Screen::maya || script.incoming ||
        characters::held().hers;
    d.cold=story && script.s.beat==Beat::car;
    if(d.cold && set.cranking && characters::reaching()>=0)
        d.window=std::clamp(characters::reaching()/1150,0.f,1.f);
    else{
        float window=story?(d.cold && script.wound?1.f:script.windowGoal):0,rate=d.cold?.45f:.95f;
        d.window+=std::clamp(window-d.window,-dt*rate,dt*rate);
    }
    d.lamp=story?script.lamp:0;
    rooms::picture(aspect,prefs::on(PrefSteady));
    interact(rooms::settleDoors(dt));
    rooms::calling(story && script.line==story::Line::calling);
    rooms::boothStands(story && script.s.beat==Beat::booth);
    rooms::house(!story || script.s.beat==Beat::after);
    // While Sam is along the doors of the Marlow stay shut.
    const bool open=!story || script.s.beat==Beat::after ||
        (script.s.declined && script.s.beat!=Beat::drive && script.s.beat!=Beat::lookout);
    if(open && !rooms::active() && !d.driving && std::abs(w.x)<3.2f && w.y>-.95f && w.y<.75f)
        rooms::begin(w,rooms::Spawn::approach);
    if(rooms::active()){
        if(story)rooms::laptop(storyui::minute(script,script.s.beat!=Beat::car && script.s.beat!=Beat::marlow));
        float x=w.x,y=w.y;
        interact(rooms::tick(w,dt,modal()?Controls{}:controls,torch,story&&script.s.dark,picked,
            story?script.glow:0,story?script.swing:0,story && script.s.beat==Beat::marlow?.5f:.7f));
        if(rooms::inside())step+=std::hypot(w.x-x,w.y-y);else step=0;
        if(rooms::inside() && step>.64f){
            step=0;fx(std::string(rooms::upstairs()?"step_boards_":"step_terrazzo_")+std::to_string(1+foot%6),.37f);
            ++foot;
        }
        // The street goes on while somebody stands in a room off it.
        d.linger(dt);
    }else d.update(dt,modal()?Controls{}:controls);
    ui.prompt=rooms::active()?rooms::prompt():"";
    ui.dotCount=modal()?0:rooms::dots(w,aspect,ui.dots,32);

    int room=!rooms::inside()?0:!rooms::upstairs()?1:rooms::height()>6.9f?3:2;
    if((ui.captionTime-=dt)<=0)ui.caption.clear();
    // What a thing looks like comes before what is heard. The story has its own words for its sounds.
    auto heard=ambience::takeCaption();
    if(!story && !heard.empty() && ui.caption.empty() && prefs::on(PrefCaptions)){ui.caption=std::move(heard);ui.captionTime=2.6f;}
    if(!story){
        narration::stage(room,1,0,1);
        ui.held=ui.side=ui.rolling=ui.corner=false;ui.wheel=d.driving;d.hushed=false;
        storyui::follow(nullptr,ui,dt);
        characters::set({});
        return;
    }
    World world{};
    world.driving=d.driving;
    world.x=d.driving?d.car.x:w.x;world.y=d.driving?d.car.y:w.y;
    world.z=d.driving?d.car.z:rooms::active()?rooms::height():w.z-1.60f;
    world.yaw=d.driving?d.car.yaw:w.yaw;
    world.look=d.driving?w.yaw-d.car.yaw:0;
    world.speed=d.car.speed;
    world.room=!rooms::inside()?Room::street:rooms::upstairs()?Room::upstairs:Room::lobby;
    pavement.gas=modal()?0:controls.throttle;
    script.act(Action::bump,knock(d.car.impact,d.car.landing));
    if(const float hit=d.takeHit();hit>0)script.act(Action::struck,hit);
    script.update(dt,world);
    events(d,r);
    d.veil=!script.watching?0:d.held?2:1;       // nothing to do but look after him
    if((autosave+=dt)>5){autosave=0;save();}
    narration::stage(room,d.driving?d.window:1,script.pan,script.loud);
    characters::Pose pose;
    pose.sam=script.sam==Sam::passenger?d.samSits()?characters::Sam::passenger:characters::Sam::absent:
        script.sam==Sam::none?characters::Sam::absent:characters::Sam::street;
    if(body::sam.there && pose.sam==characters::Sam::street)pose.sam=characters::Sam::absent; // never two of him
    pose.lamp=script.lamp;
    // The face goes on for a moment after the voice.
    if(const auto& l=script.lips;!l.id.empty() && (l.cut<0 || script.now-l.cut<.35)){
        pose.line=l.id;pose.lineSeconds=float(script.now-l.zero);pose.lineFrom=float(l.from);
        pose.lineCut=l.cut<0?-1:float(l.cut-l.zero);
    }
    pose.listening=script.voice.find("j.")==0;
    pose.saying=script.voice.find("s.")==0;
    pose.grief=script.grief;pose.hears=script.clipping;
    pose.since=float(script.now-script.heardAt);pose.clock=float(std::fmod(script.now,5.3*3600));
    phone(pose,d,dt);
    for(Input in;storyui::next(in);)perform(in,d,r);
    window(d,dt);
    characters::set(pose);
}
bool contact(uintptr_t id,int phase,float x,float y,Drive& d,Roads& r){
    Input in;
    if(!storyui::contact(id,phase,x,y,in))return modal();
    if(in.cmd!=Cmd::none)perform(in,d,r);
    while(storyui::next(in))perform(in,d,r);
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
    if(storyMode() && script.closing){
        if(k==SAPP_KEYCODE_ENTER)return run(Action::goOn);
        if(k==SAPP_KEYCODE_ESCAPE)return run(Cmd::home);
        return true;
    }
    if(k==SAPP_KEYCODE_ESCAPE){
        if(storyMode() && script.showing)return run(Action::cancel);
        if(storyMode() && !script.incoming && script.screen!=Screen::none)return run(Cmd::lower);
        if(!sapp_mouse_locked())return run(Cmd::pause);
        return false;
    }
    if(!storyMode())return k==SAPP_KEYCODE_T && rooms::inside() && run(Action::torch);
    if(k==SAPP_KEYCODE_P)return run(script.screen!=Screen::none || script.showing?Input(Cmd::lower):Input(Action::phone));
    if(script.screen==Screen::maya){
        if(script.incoming && k==SAPP_KEYCODE_ENTER)return run(Action::answer);
        if(!script.s.unlocked && storyui::keypad()){
            if(k>=SAPP_KEYCODE_0 && k<=SAPP_KEYCODE_9)return run(Input(Action::digit,k-SAPP_KEYCODE_0));
            if(k==SAPP_KEYCODE_BACKSPACE)return run(Action::erase);
        }
        if(set.driving && !(k==SAPP_KEYCODE_ENTER || k==SAPP_KEYCODE_T || k==SAPP_KEYCODE_C))return false; // the other keys drive
        if(k==SAPP_KEYCODE_SPACE)return run(Action::toggle);
        if(k==SAPP_KEYCODE_LEFT || k==SAPP_KEYCODE_RIGHT)return run(Input(Action::jump,k==SAPP_KEYCODE_RIGHT?1:-1));
        return true;
    }
    if(k==SAPP_KEYCODE_C)return run(script.line==Line::calling?Input(Action::hangUp):Input(Cmd::callMaya));
    if(k==SAPP_KEYCODE_T)return run(Action::torch);
    if(k==SAPP_KEYCODE_ENTER && script.window && script.line==Line::calling)return run(Cmd::wind);
    if(k==SAPP_KEYCODE_ENTER && script.screen==Screen::jules && script.line==Line::idle)return run(Cmd::callMaya);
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
