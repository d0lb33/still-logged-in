#include "stage_sound.inl"
#include "narration.hpp"
#include "din.hpp"
#include "ambience.hpp"
#include "settings.hpp"
#include "drive.hpp"
#include "roads.hpp"
#include "sokol_audio.h"

#ifdef __APPLE__
#include <TargetConditionals.h>
#endif

// What the city, the car and the rooms sound like: Roam.hear, Doorway.follow and Slice.score, and the audio
// device they all come out of. The mixing itself is in stage_sound.inl.
namespace ambience {
namespace {
using std::clamp;
using stagesound::At;

std::atomic<bool> away{false}, held{false};
std::atomic<int> outputRate{44100};     // a last callback may overlap the backend's shutdown, so it is not asked
bool ready=false;

void mix(float* out,int frames,int channels){
    if(channels!=2){std::fill_n(out,frames*channels,0.f);return;}
    const int rate=outputRate.load(std::memory_order_relaxed);
    const bool gone=away.load(std::memory_order_relaxed),still=gone || held.load(std::memory_order_relaxed);
    // Behind a menu the street goes on, a long way off, and whoever was talking stops where they were.
    stagesound::setOn(prefs::audible.load(std::memory_order_relaxed));      // it is changed from a menu, where the game stands still
    stagesound::hush(still?.75f:narration::hush());
    stagesound::mix(out,frames,rate);
    if(gone)return;
    narration::hold(still);
    if(prefs::audible.load(std::memory_order_relaxed)){narration::mix(out,frames,rate);return;}
    // The switch is off. Lines still take their time, so that the story and its words stay together.
    float unheard[512];
    for(int n=0;n<frames;n+=256){std::fill_n(unheard,512,0.f);narration::mix(unheard,std::min(256,frames-n),rate);}
}

bool active=false;
int station=-1;
struct Listener {
    bool known=false,seated=false,running=false;
    float x=0,y=0,stride=0,knock=0,splash=0,lastWipe=-1,listened=0,shiftWait=0;
    int gear=0,room=0;
    float open=0;                       // the theatre's doors
    float throttle=-1,brake=-1;
    std::string bed;
    At eye;float yaw=0;
    std::vector<char> near;             // which of the city's emitters are going
    std::string cue,mixed;
} ear;
uint32_t scatter=7;

std::vector<unsigned char> shelter;      // half a metre a bit: something overhead keeps the rain off here
bool sheltered(float x,float y){
    if(x<-352 || y<-80)return false;
    const int u=int((x+352)*2),v=int((y+80)*2);
    if(u>=1408 || v>=1040 || shelter.size()!=1408*1040/8)return false;
    const int i=u+v*1408;
    return shelter[i/8]>>(i%8)&1;
}

// MARK: feet

/// What the floors upstairs are made of: stone on the stairs and the landing, boards in the booth, wet steel outside.
void roomStep(){
    const auto& e=ear.eye;
    if(ear.room<2)stagesound::step("terrazzo");
    else if(e.x<-8.3f)stagesound::step("metal",true);
    else stagesound::step(e.z>8.8f && e.x<2.05f?"boards":"pavement");
}
void feet(const Drive& drive,float dt){
    const auto& p=drive.camera;
    const float gone=std::hypot(p.x-ear.x,p.y-ear.y),v=gone/dt;
    if(!ear.known || ear.seated || gone>=1){ear.stride=0;return;}
    ear.stride+=gone;
    const float reach=.62f+.13f*std::max(0.f,v-1.4f);
    if(ear.stride<=reach)return;
    ear.stride=std::min(ear.stride-reach,reach);
    const int k=drive.ground.surface(p.x,p.y);
    const char* name=k==2 || k==3?"pavement":k==5?"boards":k==6?"metal":k==4?"carpet":"asphalt";
    stagesound::step(name,k!=4,v>2.6f?1:.75f);
}

// MARK: the car

void motor(const Drive& drive,float dt,bool horn,float wipe,float through){
    const auto& c=drive.car;
    const bool inside=drive.inCabin();
    const float speed=std::abs(c.speed);
    stagesound::car::Now now;
    now.level=through;
    now.rpm=c.rpm>0?c.rpm:820;now.load=clamp(c.load,0.f,1.f);
    now.throttle=ear.throttle>=0?ear.throttle:now.load;
    now.brake=ear.brake>=0?ear.brake:c.braking?1:0;
    now.speed=c.speed;now.scrape=std::max(std::abs(c.scrape),din::rub(-1));
    now.surface=drive.ground.surface(c.x,c.y);
    float spray=0;
    for(auto& w:c.wheels){now.slip=std::max(now.slip,w.slip);spray=std::max(spray,w.spray);}
    now.inside=inside;now.horn=drive.driving && horn;
    if(drive.driving){now.distance=drive.view==0?4:.5f;now.bearing=0;}
    else{
        const float x=c.x-ear.eye.x,y=c.y-ear.eye.y,z=c.z-ear.eye.z;
        now.distance=std::sqrt(x*x+y*y+z*z);now.bearing=std::atan2(x,y)-ear.yaw;
    }
    if(drive.driving && !drive.cold){
        ear.shiftWait-=dt;
        if(ear.running && c.gear!=ear.gear && ear.shiftWait<=0){stagesound::car::hit("car_gear",.5f);ear.shiftWait=.1f;}
        if(inside && wipe>=0){
            const float pace=speed<3?.72f:speed<19?.58f:.40f;      // seconds for one stroke
            if(wipe<1 && (ear.lastWipe>=1 || ear.lastWipe<0))stagesound::car::hit("car_wipe_out",.35f,.58f/pace);
            if(wipe>=1 && wipe<2 && ear.lastWipe>=0 && ear.lastWipe<1)stagesound::car::hit("car_wipe_back",.32f,.58f/pace);
        }
        ear.knock-=dt;ear.splash-=dt;
        if(c.impact>.25f && ear.knock<=0){
            // A hard one is the metal's own affair: see Din.
            stagesound::car::hit(c.impact>1.6f?"car_crash_light":"car_thump",std::min(1.f,.25f+.12f*c.impact));
            ear.knock=.09f;
        }
        if(c.kerb>0)stagesound::car::hit("car_kerb",std::min(1.f,c.kerb*.5f));
        if(c.landing>0)stagesound::car::hit("car_thump",std::min(1.f,c.landing*.35f));
        if(spray>.35f && ear.splash<=0){
            stagesound::car::hit("car_splash",.37f*spray);
            ear.splash=1.1f+std::abs(std::sin(c.y*.5f+c.x))*.9f;
        }
    }
    ear.gear=c.gear;ear.lastWipe=drive.driving?wipe:-1;
    stagesound::car::update(dt,now);
}

// MARK: places

void quietStreet(float amount){
    const auto& all=stagesound::emitters();
    for(size_t i=0;i<all.size();i++)if(ear.near[i] && all[i].room=="city")stagesound::muffle("place "+std::to_string(i),amount);
}
/// Things that hum, drip and mutter, as the blocks and the rooms say.
void things(){
    const auto& all=stagesound::emitters();
    ear.near.resize(all.size());
    for(size_t i=0;i<all.size();i++){
        const auto& p=all[i];
        const float x=p.at.x-ear.eye.x,y=p.at.y-ear.eye.y,z=p.at.z-ear.eye.z,d=std::sqrt(x*x+y*y+z*z);
        // The rooms stay heard for one another: the projector comes down the stairs.
        const bool room=p.room!="city",wanted=room?ear.room>0:d<45;
        const auto id="place "+std::to_string(i);
        if(wanted && !ear.near[i]){ear.near[i]=1;stagesound::emit(id,p.sound,p.at,p.volume);}
        else if(ear.near[i] && (room?!wanted:d>60)){ear.near[i]=0;stagesound::stop(id,1);}
    }
}
void surroundings(const Drive& drive,float dt){
    const bool indoors=ear.room>0;
    // Doorway: the rain comes in through the front doors as far as they stand open.
    const bool lobby=ear.room==1;
    if(lobby)stagesound::emit("door.rain","loop_rain_door",{0,.75f,1.5f},.9f);
    else stagesound::stop("door.rain",1.2f);
    stagesound::muffle("door.rain",.8f*(1-ear.open));
    if((ear.listened-=dt)>0)return;
    ear.listened=.5f;
    const std::string bed=lobby?"lobby":indoors?"stairs":stagesound::district(drive.driving?drive.car.x:ear.eye.x,drive.driving?drive.car.y:ear.eye.y);
    if(bed!=ear.bed){
        const bool walked=!ear.bed.empty();
        stagesound::enter(bed,indoors || ear.bed=="lobby" || ear.bed=="stairs"?walked?2.2f:.6f:3);
        ear.bed=bed;
    }
    stagesound::muffle("bed",drive.inCabin()?.55f-.4f*clamp(drive.window,0.f,1.f):!indoors && sheltered(ear.eye.x,ear.eye.y)?.35f:0);
    things();
    quietStreet(indoors?.75f*(1-ear.open):0);
}

// MARK: the story's own

bool begins(const std::string& s,const char* with){return s.compare(0,std::strlen(with),with)==0;}
void score(const story::Event& e){
    const auto& n=e.name;
    const std::string cue=begins(n,"score_stairs_")?"stairs":begins(n,"score_drive_")?"drive":n.empty()?"":n;
    if(n=="silence"){stagesound::silence(true);return;}
    if(cue!=ear.cue){
        if(ear.cue=="stairs" || ear.cue=="drive")stagesound::stems::stop(ear.cue=="stairs"?1.2f:std::max(.5f,e.fade));
        else if(!ear.cue.empty())stagesound::music("",ear.cue=="score_car"?3:std::max(.5f,e.fade));
        ear.cue=cue;ear.mixed="";
        if(cue=="stairs")stagesound::stems::play({"score_stairs_1","score_stairs_2","score_stairs_3"});
        else if(cue=="drive")stagesound::stems::play({"score_drive_floor","score_drive_calm","score_drive_pressed","score_drive_broken"});
        else if(!cue.empty())stagesound::music(cue,e.fade);
    }
    if(n==ear.mixed)return;
    ear.mixed=n;
    if(cue=="stairs"){const char k=n.back();stagesound::stems::blend({1,k>'1'?1.f:0.f,k>'2'?1.f:0.f},k=='1'?5:8);}
    if(cue=="drive"){
        const bool calm=n=="score_drive_calm",pressed=n=="score_drive_pressed",broken=n=="score_drive_broken";
        stagesound::stems::blend({broken?.7f:1,calm?1.f:0,pressed?1.f:0,broken?1.f:0},calm?10:pressed?6:broken?9:8);
    }
}
/// What the game plays in the room, at the place it comes from. What Ear plays stays against the ear.
bool effect(const story::Event& e){
    std::string n=e.name;
    if(begins(n,"step_")){roomStep();return true;}
    // A take of a sound that has several: any of them will do, and never the same twice running.
    if(!begins(n,"score_ring_") && n.size()>2 && n[n.size()-2]=='_' && std::isdigit(n.back()))n.resize(n.size()-2);
    // A door the script opens is one of Ear's, with a level of its own. One opened by hand comes at episode.cpp's usual .6.
    if(begins(n,"door_front") && e.gain!=.6f)return false;
    if(begins(n,"phone_") || begins(n,"ui_") || begins(n,"keys") || !stagesound::known(n))return false;
    const auto& p=ear.eye;
    const At hand{p.x+std::sin(ear.yaw)*.9f,p.y+std::cos(ear.yaw)*.9f,p.z-.3f},front{0,.75f,1.2f},booth{1.6f,6.26f,8.8f},stair{6.6f,6.07f,1.3f},stalls{2.6f,11.1f,1.4f};
    if(begins(n,"car_") || begins(n,"score_") || begins(n,"torch_"))stagesound::play(n,nullptr,e.gain);
    else if(begins(n,"door_front"))stagesound::play(n,&front,n=="door_front_close"?.8f:1);
    else if(n=="door_office_close")stagesound::play(n,e.name=="door_office_close_2"?&booth:&stair,.8f);
    else if(n=="door_swing"){
        // The two doors on the stairs are the offices' kind. The swing doors are the stalls'.
        const bool atBooth=e.name=="door_swing_2",atStair=!atBooth && std::hypot(p.x-stair.x,p.y-stair.y)<2.4f;
        if(atBooth || atStair)stagesound::play("door_office_open",atBooth?&booth:&stair,1);
        else stagesound::play(n,&stalls,e.gain);
    }else stagesound::play(n,&hand,e.gain);
    return true;
}
bool take(const story::Event& e){
    if(e.kind==story::Kind::score){score(e);return true;}
    return e.kind==story::Kind::effect && effect(e);
}
void stage(int room){if(room!=ear.room){ear.room=room;ear.listened=0;}}
void restart(){
    stagesound::stems::stop(.5f);stagesound::music("",.5f);stagesound::silence(false);
    ear.cue=ear.mixed="";ear.known=false;ear.listened=0;
}
constexpr narration::Host host{take,stage,restart};
}

void start(){
    if(active)return;
    if(!(ready=stagesound::load()))std::fprintf(stderr,"The city is silent: run tools/cook_sounds.py\n");
#if defined(__ANDROID__) || (defined(TARGET_OS_IOS) && TARGET_OS_IOS)
    speakers(true);
#endif
    if(ready)narration::host(&host);
    shelter=readAsset("shelter.bin");
    station=-1;ear={};
    away=held=false;
    saudio_desc desc{};
    desc.sample_rate=48000;
    desc.num_channels=2;
#ifdef __EMSCRIPTEN__
    // WebAudio pulls on the main thread. Leave room for scene uploads.
    desc.buffer_frames=2048;
#elif defined(__APPLE__)
    // Two Core Audio buffers. Give the callback headroom during streaming.
    desc.buffer_frames=1024;
#else
    desc.buffer_frames=512;
#endif
    desc.stream_cb=mix;
    outputRate=desc.sample_rate;
    saudio_setup(&desc);
    active=saudio_isvalid();
    if(active)outputRate=std::max(8000,saudio_sample_rate());
    else saudio_shutdown();
}

void update(float dt,const Drive& drive,bool horn,Roads* roads,float wipe,bool indoors){
    if(!active || !ready || away || held || dt<=0)return;
    const auto& lens=indoors?drive.camera:drive.lens();     // in the rooms there is only the one eye
    ear.eye={lens.x,lens.y,lens.z};ear.yaw=lens.yaw;
    stagesound::listener(ear.eye,ear.yaw);
    if(indoors && !ear.room)ear.room=1;     // when nobody has said which room
    if(!indoors)ear.room=0;
    const bool running=drive.engine();
    // Put somewhere else in one step: whatever was going on there is already going on.
    const bool jumped=!ear.known || std::hypot(drive.camera.x-ear.x,drive.camera.y-ear.y)>6;
    if(jumped)stagesound::car::running(running);
    // The doors of the car, Sam's boots, a bush. The starter comes once the door is shut.
    for(auto& n:drive.noises){
        const At at{n.at.x,n.at.y,n.at.z};
        if(begins(n.name,"car_door"))stagesound::car::hit(n.name,n.volume);
        else if(begins(n.name,"step:"))stagesound::step(n.name+5,std::strcmp(n.name+5,"carpet")!=0,n.volume);
        else{
            scatter=scatter*747796405u+2891336453u;
            stagesound::play(n.name,&at,n.volume,.92f+.16f*float(scatter>>24)/255);
        }
    }
    drive.noises.clear();
    if(!jumped && ear.running!=running){if(running)stagesound::car::start();else stagesound::car::stop();}
    // From the lobby some of the street is seen through the glass, and heard as far as the doors stand open.
    const float through=!indoors?1:ear.room==1?.22f+.78f*ear.open:0;
    if(!drive.driving && !indoors)feet(drive,dt);
    // What a crash sounds like. How much of the street comes into the car: less behind shut windows.
    // The lobby hears what it hears of everything else out there; deeper inside, the street is let go.
    if(through>0){
        const bool cabin=!indoors && drive.inCabin();float lid=through;
        if(cabin){
            float open=drive.window;
            if(auto* own=crash::scene.car(-1))for(int i=1;i<4;i++)open=std::max(open,std::min(1.f,own->harm.cracks[i].w));
            lid=.6f+.4f*open;
        }
        din::reports();
        din::update(dt,{ear.eye.x,ear.eye.y,ear.eye.z},cabin,lid);
    }else{din::reports();din::close();}
    drive.blow=std::max(drive.blow,din::takeHit());
    motor(drive,dt,horn,wipe,through);
    std::vector<stagesound::traffic::Car> cars;
    if(roads)for(auto& c:roads->visible)if(!c.wrecked)
        cars.push_back({c.driverId,{c.x,c.y,c.z+.5f},c.speed,c.model=="bus" || c.model=="lorry"});
    if(roads){
        // What has been knocked over, and who has lost patience. Both are ours to empty.
        static constexpr const char* names[]={"knock_cone","knock_bin","knock_crate","knock_sign","knock_bag","car_crash_light"}; // loose::Sound
        for(auto& k:roads->knocks){
            const At at{k.at.x,k.at.y,k.at.z};
            const float some=.92f+.16f*std::abs(std::sin(k.at.x*7.3f+k.at.y*3.1f+k.hard*41));
            if(!indoors)stagesound::play(names[int(k.make->sound)%6],&at,std::min(1.f,.2f+.8f*k.hard),k.make->rate*some);
        }
        for(auto& h:roads->horns){const At at{h.x,h.y,h.z};if(!indoors)stagesound::play(h.big?"horn_truck":"horn_small",&at,.8f);}
        roads->knocks.clear();roads->horns.clear();
    }
    const bool cabin=drive.inCabin();
    stagesound::traffic::update(dt,cars,through,cabin);
    stagesound::radio::update(dt,cabin && !drive.cold?1:drive.driving && !drive.cold?.3f:0,cabin?0:.8f,drive.car.x,drive.car.y,sheltered(drive.car.x,drive.car.y));
    stagesound::stems::talk(narration::speaking()?1:0);
    surroundings(drive,dt);
    stagesound::update(dt);
    ear.x=drive.camera.x;ear.y=drive.camera.y;
    ear.known=true;ear.seated=drive.driving;ear.running=running;
}

int cycleRadio(){
    station=station+1<stagesound::radio::stations()?station+1:-1;
    stagesound::radio::tune(station);
    return station+1;
}
const char* radioRecord(){return ready?stagesound::radio::record():"";}
const char* radioWords(){return ready?stagesound::radio::words():"";}
std::string takeCaption(){return stagesound::takeCaption();}
void play(const char* name,float x,float y,float z,float volume,float rate){const At p{x,y,z};stagesound::play(name,&p,volume,rate);}
void doors(float open){ear.open=clamp(open,0.f,1.f);}
void pedals(float throttle,float brake){ear.throttle=clamp(throttle,0.f,1.f);ear.brake=clamp(brake,0.f,1.f);}
void speakers(bool yes){stagesound::speakers(yes);}

void hold(bool value){
    if(value && !held){din::rest();stagesound::quietCars();}
    held=value;
}
void suspend(bool value){
    away=value;
    stagesound::rest(value);
}

void stop(){
    narration::host(nullptr);
    if(active)saudio_shutdown();
    active=ready=false;
    din::close();
    shelter={};
    stagesound::release();
}
} // namespace ambience
