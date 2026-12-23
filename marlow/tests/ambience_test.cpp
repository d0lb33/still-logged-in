// Jules walks, gets in, starts the car, drives, stops and goes into the Marlow, with an output device that
// is only an array: what the game asks of the mixer, and what a story asks of it through narration.
#include "drive.hpp"
#include "roads.hpp"
#include "ambience.hpp"
#include "narration.hpp"
#include "din.hpp"
#include "stage_sound.hpp"
#include "settings.hpp"
#include "sokol_audio.h"
#include <chrono>
#include <cmath>
#include <cstdio>
#include <fstream>
#include <thread>
#include <vector>

static saudio_desc device{};
void saudio_setup(const saudio_desc* d){device=*d;}
bool saudio_isvalid(){return device.stream_cb!=nullptr;}
int saudio_sample_rate(){return 48000;}
void saudio_shutdown(){device={};}

namespace {
int faults=0;
#define CHECK(test,...) do{const bool ok=(test);std::printf("%s  ",ok?"ok  ":"FAIL");std::printf(__VA_ARGS__);std::puts("");faults+=!ok;}while(0)
constexpr float dt=1/60.f;
Drive drive;
std::vector<float> all;
bool horn=false,indoors=false;
std::string captions;
/// Seconds of the game, and how loud they were in decibels.
float play(float seconds,Controls c={},bool still=false){
    const size_t from=all.size();
    for(float t=0;t<seconds;t+=dt){
        if(!still)drive.update(dt,c);
        ambience::update(dt,drive,horn,nullptr,drive.driving?std::fmod(all.size()/96000.f,2.f):-1,indoors);
        const auto said=ambience::takeCaption();if(!said.empty())captions+=said+"\n";
        const size_t at=all.size();all.resize(at+1600);
        device.stream_cb(&all[at],800,2);
        std::this_thread::sleep_for(std::chrono::microseconds(150));
    }
    double e=0;for(size_t i=from;i<all.size();i++)e+=all[i]*all[i];
    return float(10*std::log10(e/(all.size()-from)+1e-20));
}
}
int main(int argc,char** argv){
    if(!drive.load()){std::puts("No city: run tools/prepare.sh");return 1;}
    narration::load();ambience::start();
    const auto began=std::chrono::steady_clock::now();
    drive.spawn(-17,-22,1.57f,false);
    play(1);
    const float standing=play(4);
    Controls walk;walk.forward=1;
    const float walking=play(4,walk);
    CHECK(standing>-50 && standing<-15,"the street at night: %.1f dB, %.1f on foot in it",standing,walking);
    drive.spawn(-47,-16,1.57f,true);
    const float idle=play(3);
    Controls gas;gas.throttle=1;
    const float pulling=play(5,gas);
    CHECK(pulling>idle+2,"at the wheel: %.1f dB idling, %.1f pulling away",idle,pulling);
    Controls brake;brake.brake=1;play(4,brake);
    const float before=play(1);horn=true;const float sounding=play(1);horn=false;
    CHECK(sounding>before+2,"the horn is %.1f dB over the idle",sounding-before);
    play(2);
    narration::send({story::Kind::voice,"s.jules"});
    play(.6f);
    CHECK(narration::hush()==.57f && narration::speaking(),"Sam speaks and the world is asked to step back by %.2f",narration::hush());
    narration::send({story::Kind::voice,""});
    play(2);
    story::Event e{story::Kind::score,"score_drive_calm"};e.fade=2;narration::send(e);
    const float scored=play(4);
    e.name="score_drive_broken";narration::send(e);play(3);
    e.name="";narration::send(e);play(4);
    CHECK(scored>-40,"the drive with its score: %.1f dB",scored);
    ambience::cycleRadio();
    std::this_thread::sleep_until(began+std::chrono::milliseconds(6000));   // the programme goes by the clock, and somebody is speaking by now
    play(1);const std::string heard=std::string(ambience::radioRecord())+ambience::radioWords();
    CHECK(!heard.empty(),"the radio is on, and says or plays something");
    ambience::cycleRadio();ambience::cycleRadio();play(1);
    // Into the lobby: the street behind the doors.
    drive.spawn(0,2,0,false);drive.stand(0,2,0);indoors=true;
    ambience::doors(1);narration::stage(1,1,0,1);const float open=(play(2,{},true),play(4,{},true));
    ambience::doors(0);const float shut=(play(2,{},true),play(4,{},true));
    CHECK(open>shut+.5f,"the lobby: %.1f dB with the front doors open, %.1f with them shut",open,shut);
    drive.stand(5.6f,6,1.57f);play(1,{},true);const float quiet=play(1,{},true);
    e={story::Kind::effect,"door_swing_1"};e.gain=.6f;
    narration::send(e);play(.1f,{},true);const float door=play(.2f,{},true);
    CHECK(door>quiet+2,"a door in it: %.1f dB",door);
    play(2,{},true);
    ambience::hold(true);play(1,{},true);const float held=play(2,{},true);
    ambience::hold(false);play(2.5f,{},true);const float back=play(2,{},true);
    CHECK(held<shut-18 && back>shut-3,"behind a menu %.1f dB, and %.1f after it",held,back);
    ambience::suspend(true);play(.5f,{},true);const float away=play(1,{},true);
    ambience::suspend(false);play(1,{},true);const float again=play(2,{},true);
    CHECK(away<-150 && again>shut-3,"away from the app %.0f dB, and %.1f after it",away,again);
    // Into the front of the Marlow, and once more while Sam is speaking.
    narration::stage(0,1,0,1);indoors=false;
    drive.spawn(0,-14,0,true);const float whole=play(2);din::takeNews();
    drive.launch(0,-14,0,17);
    size_t from=all.size();const float crash=play(1.5f);
    float loudest=0;for(size_t i=from;i<all.size();i++)loudest=std::max(loudest,std::abs(all[i]));
    int hits=0,broken=0;float hard=0;
    for(auto& n:din::takeNews()){hits+=n.kind==crash::News::hit;broken+=n.kind>=crash::News::headlight && n.kind<=crash::News::window;hard=std::max(hard,n.hard);}
    CHECK(crash>whole+4 && hits && broken && hard>5,"a wall at 17 m/s: %.1f dB after %.1f, peak %.2f, %d hits, the hardest %.1f m/s, %d lamps and panes",crash,whole,loudest,hits,hard,broken);
    play(3);drive.renew();drive.spawn(0,-14,0,true);play(1);
    drive.launch(0,-14,0,17);
    play(.3f);narration::send({story::Kind::voice,"s.jules"});play(.1f);
    from=all.size();play(.5f);
    const bool goes=narration::speaking() && narration::hush()==.57f;
    loudest=0;for(size_t i=from;i<all.size();i++)loudest=std::max(loudest,std::abs(all[i]));
    din::takeNews();
    CHECK(goes,"the line goes on through a crash, peak %.2f",loudest);
    narration::send({story::Kind::voice,""});play(2);drive.renew();
    e={story::Kind::score,"score_title"};e.fade=.9f;narration::send(e);play(2,{},true);
    const float title=play(4,{},true);
    e={story::Kind::score,"score_end"};e.fade=.1f;narration::send(e);const float end=play(5,{},true);
    CHECK(title>-50 && end>-50,"the title %.1f dB, the end %.1f",title,end);
    float top=0,corner=0;for(size_t i=4;i<all.size();i++){top=std::max(top,std::abs(all[i]));corner=std::max(corner,std::abs(all[i]-2*all[i-2]+all[i-4]));}
    CHECK(top<=1 && top>.1f,"the whole walk: peak %.2f, sharpest corner %.2f",top,corner);
    ambience::stop();narration::release();
    std::printf("Captions on the way:\n%s",captions.c_str());
    if(argc>1){std::ofstream f(argv[1],std::ios::binary);f.write(reinterpret_cast<char*>(all.data()),all.size()*4);}
    std::printf(faults?"%d faults\n":"The game's sound passed.\n",faults);
    return faults!=0;
}
