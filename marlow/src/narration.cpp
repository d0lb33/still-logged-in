#include "narration.hpp"
#include "assets.hpp"
#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <stdexcept>

namespace narration {
namespace {
using namespace story;
struct Sound {
    std::string name;
    const unsigned char* pcm;
    int count, hz;
};
std::vector<unsigned char> bank, reel;
std::vector<Sound> clips;
uint32_t word(const unsigned char* p){
    uint32_t n; std::memcpy(&n,p,4);return n;
}
int sample(const unsigned char* p){
    int16_t n;std::memcpy(&n,p,2);return n;
}
// One independently seekable IMA block. Only the audio thread touches the decoder.
struct Decoder {
    int block=-1;
    int16_t frames[2041]{};
    float get(int at){
        const int id=at/2041;
        if(block!=id){
            static constexpr int steps[]={7,8,9,10,11,12,13,14,16,17,19,21,23,25,28,31,34,37,41,45,50,55,60,66,73,80,
              88,97,107,118,130,143,157,173,190,209,230,253,279,307,337,371,408,449,494,544,598,658,724,796,876,
              963,1060,1166,1282,1411,1552,1707,1878,2066,2272,2499,2749,3024,3327,3660,4026,4428,4871,5358,5894,
              6484,7132,7845,8630,9493,10442,11487,12635,13899,15289,16818,18500,20350,22385,24623,27086,29794,32767};
            static constexpr int jumps[]={-1,-1,-1,-1,2,4,6,8};
            block=id;
            auto p=reel.data()+id*1024;
            int level=sample(p), index=std::min(88,int(p[2]));
            frames[0]=int16_t(level);
            for(int i=0;i<2040;++i){
                int code=(p[4+i/2]>>(4*(i%2)))&15;
                int delta=(2*(code&7)+1)*steps[index]/8;
                level=std::clamp(level+(code&8 ? -delta:delta),-32768,32767);
                index=std::clamp(index+jumps[code&7],0,88);
                frames[i+1]=int16_t(level);
            }
        }
        return frames[at%2041]/32768.f;
    }
};
// Adjacent samples can cross an IMA boundary in either direction. Keeping both
// blocks avoids decoding 2,041 samples again for each tap at a boundary.
Decoder blocks[2];
constexpr int radius=10, phases=256;
float kernels[2][phases][radius*2];
void initKernels(){
    for(int down=0;down<2;down++)for(int p=0;p<phases;p++){
        const double cutoff=down?44100./48000.:1.;
        auto& row=kernels[down][p];
        double sum=0;
        for(int i=0;i<radius*2;i++){
            double x=(i-radius+1-p/double(phases))*3.141592653589793;
            double window=.42+.5*std::cos(x/radius)+.08*std::cos(2*x/radius);
            row[i]=float(window*(x?std::sin(x*cutoff)/x:cutoff));
            sum+=row[i];
        }
        for(float& k:row)k/=float(sum);
    }
}
float sourceFrame(const Sound& s,int i){
    if(s.pcm)return sample(s.pcm+i*2)/32768.f;
    return blocks[(i/2041)&1].get(i);
}
float resample(const Sound& s,double at,int rate){
    int i=int(at);
    if(rate==s.hz && at==i)return sourceFrame(s,i);
    int p=int((at-i)*phases+.5);
    if(p==phases){p=0;i++;}
    if(!p && rate>=s.hz)return sourceFrame(s,std::min(i,s.count-1));
    const auto& row=kernels[rate<s.hz][p];
    float value=0;
    for(int j=0;j<2*radius;j++){
        int k=std::clamp(i+j-radius+1,0,s.count-1);
        value+=row[j]*sourceFrame(s,k);
    }
    return value;
}
struct Clip {
    const Sound* src=nullptr;
    double at=0, end=0;
    float gain=0, goal=0, pan=0, fade=0;
    bool loop=false;
    float back=0;           // how far the world steps back while it plays
    float next(double dt,int rate){
        if(!src)return 0;
        gain+=std::clamp(goal-gain,-fade*float(dt),fade*float(dt));
        if(gain==0 && !loop && goal==0){src=nullptr;return 0;}
        float s=resample(*src,at,rate);
        at+=src->hz*dt;
        if(at>=end){if(loop)at-=end;else src=nullptr;}
        return s*gain;
    }
};
constexpr int voice=0,line=1,ring=2,tape=3,bed=4,fx=5,music=15,total=31;
std::array<Clip,total> channels{};
int nextFx=0;
struct Job { int slot=0;Clip clip; };
// Single producer (game), single consumer (device). No locks, copies of asset data
// or string lookups on the real-time audio callback.
std::array<Job,256> queue;
std::atomic<unsigned> head{0},tail{0};
std::atomic<float> rain{1},pan{0},loud{1};
float wet=1,duck=1,listenerPan=0,listenerVolume=1;
int lastBed=0;
const Host* world=nullptr;
std::atomic<bool> hosted{false}, talking{false};
std::atomic<float> stepBack{0};
// One source in front of two ears, as Apple's mixer places it: equal power, three decibels down in the middle.
void sides(float pan,float& l,float& r){
    const float a=(std::clamp(pan,-1.f,1.f)+1)*.78539816f;
    l=pan>=1?0:std::cos(a);r=pan<=-1?0:std::sin(a);
}
void enqueue(int slot,Clip clip={}){
    unsigned i=head.load(std::memory_order_relaxed);
    if(i-tail.load(std::memory_order_acquire)>=queue.size())return;
    queue[i%queue.size()]={slot,clip};
    head.store(i+1,std::memory_order_release);
}
Clip make(const std::string& id,float gain,float side=0,double from=0,double to=0){
    for(auto& c:clips)if(c.name==id){
        int hz=c.hz;
        double end=to>0?std::min(double(c.count),to*hz):c.count;
        if(from<0 || !std::isfinite(from) || from*hz>=end)return {};
        return {&c,from*hz,end,gain,gain,side,500,false};
    }
    if(!id.empty())std::fprintf(stderr,"Missing Voicemail sound %s\n",id.c_str());
    return {};
}
}
void load(){
    bank=readAsset("episode.pcm");
    reel=readAsset("episode.ima");
    initKernels();
    const bool modern=bank.size()>=12 && !std::memcmp(bank.data(),"MRV2",4);
    const int tapeHz=modern?int(word(bank.data()+8)):16000;
    if(bank.size()<4 || (modern && tapeHz!=32000) || reel.size()%1024 ||
       reel.size()/1024*2041<size_t(7091*tapeHz) || reel.size()/1024*2041>=size_t(7092*tapeHz))
        throw std::runtime_error("Invalid or mismatched recording. Refresh episode assets.");
    auto p=bank.data()+(modern?12:4), end=bank.data()+bank.size();
    const int header=modern?56:52;
    for(unsigned i=0;i<word(bank.data()+(modern?4:0));i++){
        if(end-p<header || p[47] || !word(p+48) || word(p+48)>unsigned((end-p-header)/2))throw std::runtime_error("Invalid voice bank");
        const int hz=modern?int(word(p+52)):22050;
        if(hz!=48000 && hz!=44100 && hz!=22050)throw std::runtime_error("Invalid sample rate");
        clips.push_back({reinterpret_cast<char*>(p),p+header,int(word(p+48)),hz});
        p+=header+word(p+48)*2;
    }
    if(p!=end)throw std::runtime_error("Trailing voice bank data");
    clips.push_back({"recording",nullptr,int(reel.size()/1024*2041),tapeHz});
    reset();
}
void release(){
    channels={};head=0;tail=0;for(auto& block:blocks)block.block=-1;
    clips.clear();bank={};reel={};
}
void host(const Host* h){world=h;hosted=h!=nullptr;}
float hush(){return stepBack.load(std::memory_order_relaxed);}
bool speaking(){return talking.load(std::memory_order_relaxed);}
void reset(){if(world)world->reset();enqueue(-1);lastBed=0;rain=1;pan=0;loud=1;}
void stage(int room,float window,float side,float gain){
    rain=room==3?.025f:room==2?.065f:room==1?.12f:.55f+.45f*window;
    pan=std::clamp(side,-1.f,1.f);loud=std::clamp(gain,0.f,2.f);
    if(world){world->stage(room);return;}
    if(room!=lastBed){
        Clip bg;
        if(room){bg=make(room==1?"bed_lobby":room==2?"bed_stairs":"bed_booth",.58f);bg.loop=true;bg.gain=0;bg.fade=.75f;}
        enqueue(bed,bg);lastBed=room;
    }
}
void send(const Event& e){
    if(world && world->take(e))return;
    switch(e.kind){
    case Kind::pauseTape:enqueue(tape);return;
    case Kind::hangUp:enqueue(line);enqueue(ring);return;
    case Kind::score:{
        int i=music;
        for(auto& s:clips)if(s.name.find("score_")==0 && i<total){
            bool stairs=e.name.find("score_stairs_")==0 && s.name.find("score_stairs_")==0;
            bool drive=e.name.find("score_drive_")==0 && s.name.find("score_drive_")==0;
            bool active=e.name==s.name || (stairs && s.name<=e.name) || (drive && s.name=="score_drive_floor");
            Clip c=make(s.name,0);
            c.loop=active||stairs||drive;
            c.goal=active?.52f*e.gain:0;
            if(s.name=="score_drive_floor" && e.name=="score_drive_broken")c.goal*=.7f;
            c.fade=.52f/std::max(.08f,e.fade);
            enqueue(i++,c);
        }
        return;
    }
    case Kind::voice:case Kind::line:case Kind::ring:case Kind::effect:case Kind::tape:{
        int slot=e.kind==Kind::voice?voice:e.kind==Kind::line?line:e.kind==Kind::ring?ring:e.kind==Kind::tape?tape:fx+(nextFx++%(music-fx));
        Clip c=make(e.name,e.gain,e.pan,e.start,e.end);
        // Slice.say and Slice.clip: less for Jules, who is in the same head as the listener, and least for the
        // recording played out loud in the car. In the hand it does not disturb the street at all.
        if(slot==voice)c.back=e.name.compare(0,2,"j.")==0?.47f:.57f;
        else if(slot==tape && e.gain<1)c.back=.45f;
        enqueue(slot,c);
        return;
    }
    default:return;
    }
}
void mix(float* out,int frames,int rate){
    if(frames<=0 || rate<=0)return;
    auto start=tail.load(std::memory_order_relaxed), stop=head.load(std::memory_order_acquire);
    while(start!=stop){
        auto j=queue[start++%queue.size()];
        if(j.slot<0){channels={};continue;}
        auto& c=channels[j.slot];
        if(j.slot>=music){
            if(c.src==j.clip.src){j.clip.at=c.at;j.clip.gain=c.gain;}
            if(!j.clip.loop && !j.clip.gain)j.clip={};
        }
        c=j.clip;
    }
    tail.store(start,std::memory_order_release);
    float target=rain, side=pan, vol=loud;
    // Interpolate listener motion across the buffer instead of stepping at the
    // frame rate. A newly started line can go straight to its initial position.
    if(!channels[voice].src || channels[voice].at==0){listenerPan=side;listenerVolume=vol;}
    const bool guest=hosted.load(std::memory_order_relaxed);
    float ears[total][2];
    for(int n=0;n<total;n++)if(channels[n].src)sides(channels[n].pan,ears[n][0],ears[n][1]);
    float l0,r0,l1,r1;sides(listenerPan,l0,r0);sides(side,l1,r1);
    const float dl=(l1-l0)/frames,dr=(r1-r0)/frames,dv=(vol-listenerVolume)/frames;
    double dt=1./rate;
    for(int i=0;i<frames;i++,out+=2){
        l0+=dl;r0+=dr;listenerVolume+=dv;
        ears[voice][0]=i+1==frames?l1:l0;ears[voice][1]=i+1==frames?r1:r0;
        bool speaking=channels[voice].src || channels[line].src || channels[tape].src;
        duck+=((speaking?.42f:1.f)-duck)*(speaking?.0018f:.00008f);
        wet+=(target-wet)*.00024f;
        const float bg=guest?1:wet*duck;
        float left=out[0]*bg,right=out[1]*bg;
        for(int n=0;n<total;n++){
            auto& c=channels[n];
            if(!c.src)continue;
            float x=c.next(dt,rate);
            if(n>=music || n==bed)x*=duck;
            if(n==voice)x*=listenerVolume;
            left+=x*ears[n][0];right+=x*ears[n][1];
        }
        // Link both ears and roll off only the peaks of overlapping sounds.
        float peak=std::max(std::abs(left),std::abs(right));
        float trim=peak>.85f?(.85f+.15f*(peak-.85f)/(peak-.7f))/peak:1.f;
        out[0]=left*trim;out[1]=right*trim;
    }
    listenerPan=side;
    float back=0;for(auto& c:channels)if(c.src)back=std::max(back,c.back);
    stepBack.store(back,std::memory_order_relaxed);
    talking.store(channels[voice].src!=nullptr,std::memory_order_relaxed);
}
}
