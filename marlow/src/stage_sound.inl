#include "stage_sound.hpp"
#include "assets.hpp"

#include <algorithm>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <map>
#include <memory>
#ifndef __EMSCRIPTEN__
#include <condition_variable>
#include <mutex>
#include <thread>
#endif

namespace stagesound {
namespace {
constexpr int hz=44100, span=2041, blockBytes=1024;     // the files' rate, and one channel's IMA block
constexpr int chunk=64;                                 // frames rendered at a time
constexpr float pi=3.14159265f;
constexpr int placed=24, inHead=6, voices=placed+inHead;
constexpr int beds=4, scores=3, streams=beds+scores;
using std::clamp;
using std::max;
using std::min;
float decibels(float db){return std::pow(10.f,db/20);}
float ramp(float a,float b,float x){float t=clamp((x-a)/(b-a),0.f,1.f);return t*t*(3-2*t);}
float toward(float x,float goal,float most){return x+clamp(goal-x,-most,most);}
float lag(float seconds,float tau){return 1-std::exp(-seconds/tau);}
float pole(float f){return 1-std::exp(-2*pi*f/hz);}

// MARK: files

struct Take {const unsigned char* ima=nullptr;const int16_t* pcm=nullptr;int frames=0;};
struct Long {std::string name;std::vector<unsigned char> bytes;int frames=0,wide=1;};
struct Sound {std::string name,caption;float gain=0,near=1;bool loop=false,stream=false;std::vector<int> takes;};
struct Zone {std::string name,bed;int room=0;float wet=0,blend=0;};
struct Block {std::string zone;float lo[2],hi[2];};
struct Said {double at,to;std::string who,text;};
struct Station {std::string id,name;double seconds;std::vector<Said> lines,records;};

std::vector<unsigned char> bank;
std::vector<int16_t> plain;             // the loops the engine reads at any speed, with their ends joined
std::vector<Take> takes;
std::map<std::string,Sound> book;
std::map<std::string,Zone> zones;
std::vector<Block> blocks;
std::vector<Emitter> places;
std::vector<Station> dial;

uint32_t word(const unsigned char* p){return p[0]|p[1]<<8|p[2]<<16|uint32_t(p[3])<<24;}

/// One channel of a sound, forward, a sample at a time. Any frame can be sought.
struct Reader {
    const unsigned char* base=nullptr;const int16_t* pcm=nullptr;
    int frames=0,at=0,stride=blockBytes,k=0,level=0,index=0;
    const unsigned char* p=nullptr;
    void open(const Take& t){base=t.ima;pcm=t.pcm;frames=t.frames;stride=blockBytes;seek(0);}
    void open(const Long& l,int side,int from){
        base=l.bytes.data()+16+side*blockBytes;pcm=nullptr;frames=l.frames;stride=blockBytes*l.wide;seek(from);
    }
    void seek(int to){
        at=clamp(to,0,max(0,frames-1));
        if(pcm || !base)return;
        const int into=at%span;
        p=base+size_t(at/span)*stride;k=0;at-=into;
        for(int i=0;i<into;i++)next();
    }
    /// The sample here, and on to the one after. The one after the last is the first.
    float next(){
        if(pcm){float x=pcm[at];if(++at>=frames)at=0;return x*(1/32768.f);}
        static constexpr short steps[]={7,8,9,10,11,12,13,14,16,17,19,21,23,25,28,31,34,37,41,45,50,55,60,66,73,80,
            88,97,107,118,130,143,157,173,190,209,230,253,279,307,337,371,408,449,494,544,598,658,724,796,876,
            963,1060,1166,1282,1411,1552,1707,1878,2066,2272,2499,2749,3024,3327,3660,4026,4428,4871,5358,5894,
            6484,7132,7845,8630,9493,10442,11487,12635,13899,15289,16818,18500,20350,22385,24623,27086,29794,32767};
        static constexpr signed char jumps[]={-1,-1,-1,-1,2,4,6,8};
        if(k==0){level=int16_t(p[0]|p[1]<<8);index=min(88,int(p[2]));}
        else{
            const int code=(p[4+(k-1)/2]>>(4*((k-1)&1)))&15, s=steps[index];
            int d=s>>3;
            if(code&4)d+=s;
            if(code&2)d+=s>>1;
            if(code&1)d+=s>>2;
            level=clamp(code&8?level-d:level+d,-32768,32767);
            index=clamp(index+jumps[code&7],0,88);
        }
        if(++k==span){k=0;p+=stride;}
        if(++at>=frames){at=0;k=0;p=base;}
        return level*(1/32768.f);
    }
};

std::shared_ptr<Long> fetch(const std::string& name){
    auto l=std::make_shared<Long>();
    l->name=name;l->bytes=readAsset(("long_"+name+".ima").c_str());
    const auto& b=l->bytes;
    if(b.size()<16 || std::memcmp(b.data(),"MSL1",4) || word(&b[12])!=uint32_t(hz))return nullptr;
    const uint32_t n=word(&b[4]),wide=word(&b[8]);
    if(!n || n>uint32_t(hz)*3600 || wide<1 || wide>2 || b.size()!=16+size_t((n+span-1)/span)*blockBytes*wide)return nullptr;
    l->frames=int(n);l->wide=int(wide);
    return l;
}
/// Long pieces are read away from the game thread. The browser already has its files in memory.
class Library {
public:
    using Piece=std::shared_ptr<Long>;
    /// The piece if it is here. Otherwise it is on its way, and asking again later will find it.
    Piece get(const std::string& name){
        auto it=have.find(name);
        if(it!=have.end())return it->second;
#ifdef __EMSCRIPTEN__
        if(!prepareBlock(("long_"+name).c_str()))return nullptr;
        return have[name]=fetch(name);
#else
        std::lock_guard<std::mutex> hold(lock);
        if(!worker.joinable()){quit=false;worker=std::thread([this]{work();});}
        for(auto& w:wanted)if(w==name)return nullptr;
        wanted.push_back(name);bell.notify_one();
        return nullptr;
#endif
    }
    void collect(){
#ifndef __EMSCRIPTEN__
        std::unique_lock<std::mutex> hold(lock,std::try_to_lock);
        if(!hold)return;
        for(auto& d:done){
            if(!d.second)std::fprintf(stderr,"Missing or damaged long_%s.ima\n",d.first.c_str());
            have[d.first]=d.second;
            wanted.erase(std::remove(wanted.begin(),wanted.end(),d.first),wanted.end());
        }
        done.clear();
#endif
    }
    void drop(const std::string& name){have.erase(name);}
    void close(){
#ifndef __EMSCRIPTEN__
        {std::lock_guard<std::mutex> hold(lock);quit=true;bell.notify_one();}
        if(worker.joinable())worker.join();
        wanted.clear();done.clear();
#endif
        have.clear();
    }
private:
    std::map<std::string,Piece> have;
#ifndef __EMSCRIPTEN__
    std::mutex lock;std::condition_variable bell;std::thread worker;bool quit=false;
    std::vector<std::string> wanted;std::vector<std::pair<std::string,Piece>> done;
    void work(){
        std::unique_lock<std::mutex> hold(lock);
        while(!quit){
            std::string next;
            for(auto& w:wanted)if(std::none_of(done.begin(),done.end(),[&](auto& d){return d.first==w;})){next=w;break;}
            if(next.empty()){bell.wait(hold);continue;}
            hold.unlock();
            auto piece=fetch(next);
            hold.lock();
            done.emplace_back(next,piece);
        }
    }
#endif
} library;

// MARK: what goes across to the audio thread

struct VoiceAim {uint32_t serial=0;int take=0;bool loop=false,head=false;float rate=1,gain=0,side=0,ahead=1,wet=0,shut=0;};
struct StreamAim {uint32_t serial=0;const Long* piece=nullptr;int from=0;bool loop=false,outside=false;float gain=0;};
enum Track {Engine,Slow,Fast,Setts,Skid,Squeal,Scrape,Horn,Roof,Heater,tracks};
struct CarAim {
    float level=0,inside=0,rpm=820,pull=0,burble=0,left=0,right=0,air=15000;
    float gain[tracks]={},rate[tracks]={1,1,1,1,1,1,1,1,1,1};
};
struct Shot {int take=0;float gain=0,rate=1,lid=0;};
struct PassAim {float moving=0,standing=0,pace=1,idle=1,side=0,air=8000;bool bus=false;};
struct RadioAim {const Long* piece=nullptr;uint32_t serial=0;int from=0;bool on=false;float volume=0,lid=0,poor=0,talk=0,burst=0;uint32_t bursts=0;};
struct StemAim {const Long* piece[4]={};uint32_t serial=0;bool on=false;float want[4]={},trim[4]={},fade=1,talk=0;};
struct Aim {
    uint32_t seq=0;
    VoiceAim voice[voices];
    StreamAim stream[streams];
    float cut=20000,bedGain=1,roomLevel=0;
    int room=1;
    bool speakers=false,rest=false;
    CarAim car;Shot shot[16];uint32_t shots=0;
    PassAim pass[4];
    RadioAim radio;StemAim stems;
};
/// The newest snapshot, handed over without a lock. Everything in it is a state, so one that is never seen costs nothing.
struct Handover {
    Aim slot[3];
    std::atomic<int> middle{1};
    int writing=0,reading=2;
    void send(const Aim& a){slot[writing]=a;writing=middle.exchange(writing|4,std::memory_order_acq_rel)&3;}
    const Aim& take(){
        if(middle.load(std::memory_order_relaxed)&4)reading=middle.exchange(reading,std::memory_order_acq_rel)&3;
        return slot[reading];
    }
    void reset(){for(auto& a:slot)a=Aim{};middle=1;writing=0;reading=2;}
} across;
std::atomic<uint32_t> seen{0};          // the last snapshot the audio thread has finished with the one before
std::atomic<float> hushed{0};
std::atomic<bool> switchedOn{true};
std::atomic<int> radioAt{-1};
std::atomic<bool> storyOver{false};     // nothing of the world but the title music
constexpr const char* titleMusic="score_title";

// MARK: the audio thread

struct Biquad {
    float b0=1,b1=0,b2=0,a1=0,a2=0;
    static Biquad make(float b0,float b1,float b2,float a0,float a1,float a2){return {b0/a0,b1/a0,b2/a0,a1/a0,a2/a0};}
    static Biquad low(float f,float q){float w=2*pi*f/hz,c=std::cos(w),k=std::sin(w)/(2*q);return make((1-c)/2,1-c,(1-c)/2,1+k,-2*c,1-k);}
    static Biquad high(float f,float q){float w=2*pi*f/hz,c=std::cos(w),k=std::sin(w)/(2*q);return make((1+c)/2,-1-c,(1+c)/2,1+k,-2*c,1-k);}
    static Biquad peak(float f,float q,float db){float w=2*pi*f/hz,c=std::cos(w),k=std::sin(w)/(2*q),g=std::pow(10.f,db/40);return make(1+k*g,-2*c,1-k*g,1+k/g,-2*c,1-k/g);}
    float run(float x,float (&z)[2]) const {float y=b0*x+z[0];z[0]=b1*x-a1*y+z[1];z[1]=b2*x-a2*y;return y;}
};
/// Nothing may take the whole ceiling, however much breaks at once. Up to `knee` it is untouched; above, it leans.
float lean(float x,float knee){
    float a=std::abs(x);
    return a<=knee?x:std::copysign(knee+.6f*knee*std::tanh((a-knee)/(.6f*knee)),x);
}
/// Between the samples, by a curve through four of them.
float curve(float a,float b,float c,float d,float t){
    float u=.5f*(c-a),v=a-2.5f*b+2*c-.5f*d,w=.5f*(d-a)+1.5f*(b-c);
    return ((w*t+v)*t+u)*t+b;
}
float read(const int16_t* p,double x){
    int i=int(x);
    return curve(p[i-1],p[i],p[i+1],p[i+2],float(x-i))*(1/32768.f);
}
struct Glide {              // from one value to the next in a straight line, a block at a time
    float now=0,step=0;
    void to(float goal,float k,int n){float next=now+(goal-now)*k;step=(next-now)/n;}
    float next(){float v=now;now+=step;return v;}
};

// The rooms, fitted to what Apple's presets measure: milliseconds before the first echo, seconds to fall
// sixty decibels low and at 5 kHz, how far apart the walls are, how bright, and the energy of the whole tail.
struct Room {const char* name;float before,low,high,size,bright,energy;};
constexpr Room rooms[]={
    {"smallRoom",3.4f,.24f,.13f,.20f,16000,1.2465f},{"mediumRoom",9.1f,.82f,.50f,.52f,9000,.4160f},{"largeRoom",10.f,.97f,.77f,.75f,11000,.7016f},
    {"mediumChamber",6.2f,1.18f,.80f,.72f,8500,.5532f},{"mediumHall",8.f,2.2f,1.74f,1.02f,8500,.4350f},{"largeHall",6.7f,2.95f,2.5f,1.25f,8500,.1857f}};
int roomNamed(const std::string& n){for(int i=0;i<int(sizeof rooms/sizeof *rooms);i++)if(n==rooms[i].name)return i;return 1;}

struct Reverb {
    static constexpr int lines=8,room=5400,early=1024;
    float line[lines][room]={},wait[early]={},smear[4][512]={};
    int size[lines]={},at[lines]={},smearAt[4]={},waitAt=0,before=0,is=-1;
    float keep[lines]={},damp[lines]={},held[lines]={},toneL=0,toneR=0,bright=1,level=0,energy=1;
    void shape(int kind){
        if(kind==is)return;
        is=kind;
        const auto& r=rooms[kind];
        static constexpr int base[lines]={1423,1777,2011,2311,2531,2749,3109,3461};
        for(int i=0;i<lines;i++){
            size[i]=min(room-1,int(base[i]*r.size)|1);
            const float t=size[i]/float(hz),low=std::pow(10.f,-3*t/r.low),high=std::pow(10.f,-3*t/r.high),ratio=high/low;
            // One pole that takes the 5 kHz loss: |H|^2 = (1-d)^2/(1-2d cos w+d^2).
            const float c=std::cos(2*pi*5000/hz),q=ratio*ratio,A=1-q,B=2*(q*c-1);
            damp[i]=A<1e-5f?0:clamp((-B-std::sqrt(max(0.f,B*B-4*A*A)))/(2*A),0.f,.99f);
            keep[i]=low*(1-damp[i]);
            at[i]=0;held[i]=0;
        }
        std::memset(line,0,sizeof line);std::memset(wait,0,sizeof wait);std::memset(smear,0,sizeof smear);
        before=min(early-1,int(r.before*.001f*hz));
        bright=pole(r.bright);energy=r.energy;toneL=toneR=0;
    }
    void run(const float* in,float* l,float* r,int n,float want){
        static constexpr int smears[4]={142,107,379,277};
        const float from=level,step=(want-from)/n;
        for(int k=0;k<n;k++){
            wait[waitAt]=in[k]+1e-20f;
            float x=wait[(waitAt-before)&(early-1)];
            waitAt=(waitAt+1)&(early-1);
            for(int i=0;i<4;i++){
                float& z=smear[i][smearAt[i]];
                const float g=i<2?.72f:.6f,y=z-g*x;
                z=x+g*y;x=y;
                if(++smearAt[i]>=smears[i])smearAt[i]=0;
            }
            float out[lines],sum=0;
            for(int i=0;i<lines;i++){held[i]=line[i][at[i]]*keep[i]+held[i]*damp[i];out[i]=held[i];sum+=out[i];}
            sum*=2.f/lines;
            for(int i=0;i<lines;i++){line[i][at[i]]=x*(i&2?-.5f:.5f)+out[i]-sum;if(++at[i]>=size[i])at[i]=0;}
            const float g=energy*(from+step*k);
            toneL+=(out[0]-out[2]+out[4]-out[6]-toneL)*bright;toneR+=(out[1]+out[3]-out[5]-out[7]-toneR)*bright;
            l[k]+=toneL*g;r[k]+=toneR*g;
        }
        level=want;
    }
} reverb;

/// Something in the way: quieter, and duller faster. Fitted to the occlusion of Apple's mixer.
float throughWall(float decibelsShut){
    static constexpr float d[]={0,3,7,15,30,60,80},f[]={20000,12000,7000,4000,2000,900,700};
    const float x=clamp(-decibelsShut,0.f,80.f);
    int i=0;while(i<5 && x>d[i+1])i++;
    const float t=(x-d[i])/(d[i+1]-d[i]);
    return std::exp(std::log(f[i])*(1-t)+std::log(f[i+1])*t);
}
struct Voice {
    uint32_t serial=0;bool on=false,loop=false,head=false,first=true;
    Reader src;float h[4]={};double phase=0;float rate=1;
    int left=0;                         // samples of a sound that ends
    Glide gain,wet,dry,loss,low[2],high[2],late[2];
    float open=1,wall=0,tone[2]={},line[64]={};int w=0;
    void begin(const VoiceAim& a){
        serial=a.serial;on=false;
        if(!a.serial || a.take<0 || a.take>=int(takes.size()))return;
        const auto& t=takes[a.take];
        src.open(t);loop=a.loop;head=a.head;rate=a.rate;phase=0;left=t.frames;
        h[0]=0;h[1]=src.next();h[2]=src.next();h[3]=src.next();
        std::memset(line,0,sizeof line);wall=tone[0]=tone[1]=0;w=0;first=on=true;
    }
    void run(const VoiceAim& a,bool speakers,float* l,float* r,float* room,int n){
        const float dt=n/float(hz),k=first?1:lag(dt,.009f);
        // A new sound is where it is at once.
        auto set=[&](Glide& g,float goal,float amount){if(first){g.now=goal;g.step=0;}else g.to(goal,amount,n);};
        set(gain,a.gain,k);
        float lowGoal[2],highGoal[2],lateGoal[2]={};
        if(head)lowGoal[0]=lowGoal[1]=highGoal[0]=highGoal[1]=1;
        else if(speakers){
            // Two small speakers a hand apart are hard over by 45 degrees, so nothing is allowed past about 30.
            const float p=clamp(std::atan2(a.side,a.ahead+1.9f)/(pi/4),-1.f,1.f);
            lowGoal[0]=highGoal[0]=std::cos((p+1)*pi/4);lowGoal[1]=highGoal[1]=std::sin((p+1)*pi/4);
        }else for(int e=0;e<2;e++){
            // A head: the far ear hears it later, a little quieter and much duller. What is behind is duller in both.
            const float s=e?a.side:-a.side,back=a.ahead<0?-5.5f*a.ahead*a.ahead:0;
            lowGoal[e]=decibels(s>0?-3.1f+1.7f*s:-3.1f+.6f*s);
            highGoal[e]=decibels((s>0?-2+3.8f*s:-2-17*std::pow(-s,1.5f))+back);
            const float turned=s<0?std::asin(min(1.f,-s)):0;
            lateGoal[e]=10.67f*(turned+std::sin(turned));
        }
        for(int e=0;e<2;e++){set(low[e],lowGoal[e],k);set(high[e],highGoal[e],k);set(late[e],lateGoal[e],k);}
        set(wet,head?0:std::sqrt(a.wet),k);set(dry,head?1:std::sqrt(1-a.wet),k);
        const float shut=clamp(a.shut,-80.f,0.f);
        set(loss,decibels(.122f*shut),k);
        const float cut=shut>-.1f?1:pole(throughWall(shut));
        open=first?cut:open+(cut-open)*k;
        first=false;
        static const float split=pole(1500);
        for(int i=0;i<n;i++){
            float x=curve(h[0],h[1],h[2],h[3],float(phase))*gain.next();
            phase+=rate;
            while(phase>=1){
                phase-=1;h[0]=h[1];h[1]=h[2];h[2]=h[3];
                if(!loop && --left<3)h[3]=0;else h[3]=src.next();
            }
            if(head){l[i]+=x;r[i]+=x;continue;}
            wall+=(x-wall)*open;x=wall*loss.next();
            room[i]+=x*wet.next();
            line[w]=x*dry.next();
            for(int e=0;e<2;e++){
                const float d=late[e].next();const int j=int(d);const float t=d-j;
                const float y=line[(w-j)&63]*(1-t)+line[(w-j-1)&63]*t;
                tone[e]+=(y-tone[e])*split;
                (e?r:l)[i]+=tone[e]*low[e].next()+(y-tone[e])*high[e].next();
            }
            w=(w+1)&63;
        }
        if(!loop && left<=0)on=false;
    }
};
struct StreamVoice {
    uint32_t serial=0;Reader side[2];bool on=false,loop=false;int left=0;
    Glide gain;float cut=20000,z[2][2]={};
    void run(const StreamAim& a,float wantCut,float trim,bool filtered,float* l,float* r,int n){
        if(a.serial!=serial){
            serial=a.serial;on=a.piece!=nullptr;gain={};cut=wantCut;std::memset(z,0,sizeof z);
            if(on){for(int s=0;s<2;s++)side[s].open(*a.piece,min(s,a.piece->wide-1),a.from);loop=a.loop;left=a.piece->frames-a.from;}
        }
        if(!on)return;
        gain.to(a.gain*trim,lag(n/float(hz),.012f),n);
        cut*=std::pow(wantCut/cut,lag(n/float(hz),.03f));
        const auto f=Biquad::low(min(cut,20000.f),.7071f);
        for(int i=0;i<n;i++){
            const float g=gain.next();
            float x=0,y=0;
            if(loop || left>0){x=side[0].next();y=side[1].next();left--;}
            // The filter stays in while it is open: switching it in later would click.
            if(filtered){x=f.run(x,z[0]);y=f.run(y,z[1]);}
            l[i]+=x*g;r[i]+=y*g;
        }
    }
};

/// The car. One crank turns, and every loop of the engine is read at that crank's angle.
struct CarVoice {
    struct Loop {const int16_t* p=nullptr;double n=0,turns=1;float gain=0;};
    struct Playing {const int16_t* p=nullptr;int n=0;double at=0,step=1;float gain=0,lid=0;};
    static constexpr float speeds[5]={820,1500,2500,3500,4800};
    Loop engine[10],track[tracks],pop[4];
    Playing shot[10];
    float share[10]={},gain[tracks]={},rate[tracks]={};
    double head[tracks]={},crank=0;
    float rpm=820,slow=820,pull=0,inside=0,level=0,left=0,right=0,air=1,wait=0,deaf=0,z[3][2]={},echo[1024]={};
    int at=0;uint32_t seed=77,shots=0;
    float dice(){seed^=seed<<13;seed^=seed>>17;seed^=seed<<5;return float(seed>>8)/16777216;}
    void put(const Playing& s){
        int best=0;double least=1e18;
        for(int i=0;i<10;i++){
            if(!shot[i].p){shot[i]=s;return;}
            const double l=shot[i].n-shot[i].at;
            if(l<least){least=l;best=i;}
        }
        shot[best]=s;
    }
    void orders(const Aim& a){
        if(a.shots-shots>16)shots=a.shots-16;
        for(;shots!=a.shots;shots++){
            const auto& s=a.shot[shots%16];
            if(s.take<0 || s.take>=int(takes.size()))continue;
            const auto& t=takes[s.take];
            if(t.pcm)put({t.pcm,t.frames,0,s.rate,s.gain,s.lid});
        }
    }
    void run(const CarAim& g,float* l,float* r,int n){
        if(level<1e-4f && g.level<=0)return;
        static const auto shut=Biquad::low(1250,.62f),boom=Biquad::peak(92,1.1f,3),doors=Biquad::peak(265,.9f,3.5f);
        // How much the cabin keeps out: some of the road comes up through the floor.
        static constexpr float lids[tracks]={1,.95f,.93f,.7f,.85f,1,.55f,.75f,0,0};
        float outdoors[chunk]={},close[chunk]={};double angle[chunk];
        const float dt=n/float(hz),per=1.f/n;
        auto ease=[&](float& x,float goal,float tau){Glide q{x,0};q.to(goal,lag(dt,tau),n);x+=q.step*n;return q;};
        // Two gentle lags, so sixty steps a second from the game become a glide.
        ease(slow,g.rpm,.016f);
        const auto turn=ease(rpm,slow,.016f);
        ease(pull,g.pull,.045f);
        for(int k=0;k<n;k++){crank+=(turn.now+turn.step*k)/120./hz;angle[k]=crank;}
        if(crank>5000000)crank=0;
        ease(gain[0],g.gain[0],.03f);
        int i=0;while(i<3 && rpm>speeds[i+1])i++;
        const float x=clamp(std::log(rpm/speeds[i])/std::log(speeds[i+1]/speeds[i]),0.f,1.f);
        // Two loops agree about some of the pulses and none of the noise.
        auto pair=[](float x,float alike,float& a,float& b){a=1-x;b=x;const float s=1/std::sqrt(a*a+b*b+2*alike*a*b);a*=s;b*=s;};
        float lo,hi,off,on;pair(x,.08f,lo,hi);pair(pull,.3f,off,on);
        for(int j=0;j<10;j++){
            const auto& e=engine[j];
            const float want=gain[0]*(j/2==i?lo:j/2==i+1?hi:0)*(j&1?on:off)*e.gain;
            float s=share[j];const float d=(want-s)*per;
            share[j]=want;
            if(!e.p || (s<=1e-5f && want<=1e-5f))continue;
            const double f=e.n/e.turns;
            for(int k=0;k<n;k++){
                const double y=(angle[k]-std::floor(angle[k]/e.turns)*e.turns)*f;
                outdoors[k]+=read(e.p,min(y,e.n-.001))*s;s+=d;
            }
        }
        // The road, the weather and the dashboard.
        for(int t=1;t<tracks;t++){
            const auto& e=track[t];
            const float want=g.gain[t]*e.gain;
            float s=gain[t];
            gain[t]+=(want-s)*lag(dt,t==Horn?.012f:.05f);
            const float d=(gain[t]-s)*per;
            rate[t]+=(g.rate[t]-rate[t])*lag(dt,.06f);
            if(!e.p || (s<=1e-5f && want<=1e-5f))continue;
            double y=head[t];
            for(int k=0;k<n;k++){
                const float v=read(e.p,y)*s;
                outdoors[k]+=v*lids[t];close[k]+=v*(1-lids[t]);
                s+=d;y+=rate[t];if(y>=e.n)y-=e.n;
            }
            head[t]=y;
        }
        // Unburnt fuel.
        if(g.burble>.02f && (wait-=dt*(.6f+9*g.burble))<=0){
            const float a=dice(),b=dice();const auto& e=pop[int(dice()*3.99f)];
            wait=-std::log(max(.02f,a))*1.3f+.12f;
            if(e.p)put({e.p,int(e.n),0,.8f+.45f*dice(),e.gain*(.12f+.88f*b*b)*g.burble*gain[0],1});
        }
        for(auto& s:shot){
            if(!s.p)continue;
            for(int k=0;k<n && s.at<s.n;k++){const float v=read(s.p,s.at)*s.gain;outdoors[k]+=v*s.lid;close[k]+=v*(1-s.lid);s.at+=s.step;}
            if(s.at>=s.n)s.p=nullptr;
        }
        // Where we hear it from.
        auto in=ease(inside,g.inside,.09f),lv=ease(level,g.level,.08f),gl=ease(left,g.left,.05f),gr=ease(right,g.right,.05f);
        ease(air,pole(g.air),.05f);
        for(int k=0;k<n;k++){
            const float o=outdoors[k],c=close[k],seat=in.next(),v=lv.next();
            deaf+=(o+c-deaf)*air;
            float y=boom.run(shut.run(o,z[0])+.05f*o,z[1]);
            y=doors.run(y,z[2])*.82f+c;
            // Two short echoes off the glass, different for each ear, are what makes it a room.
            echo[at]=y;
            const float a=echo[(at-233)&1023],b=echo[(at-347)&1023],out=(1-seat)*deaf;
            at=(at+1)&1023;
            l[k]+=lean(v*(seat*(y+.32f*a-.10f*b)+out*gl.next()),.38f);
            r[k]+=lean(v*(seat*(y+.32f*b-.10f*a)+out*gr.next()),.38f);
        }
    }
};
constexpr float CarVoice::speeds[5];

/// Up to four other cars, heard where they are.
struct Passing {
    struct Slot {float a=0,b=0,pace=1,idle=1,side=0,air=.5f,one=0,two=0,shade=0,line[64]={};double x=0,y=0;int w=0;} slot[4];
    CarVoice::Loop road,motor[2];
    void run(const PassAim (&aims)[4],float* l,float* r,int n){
        float a0[chunk]={},b0[chunk]={};bool any=false;
        const float dt=n/float(hz);
        for(int i=0;i<4;i++){
            const auto& g=aims[i];auto& s=slot[i];const auto& m=motor[g.bus];
            if(!road.p || !m.p || (g.moving+g.standing<=1e-5f && s.a+s.b<=1e-5f))continue;
            any=true;
            if(s.a+s.b<1e-5f){s.pace=g.pace;s.idle=g.idle;s.side=g.side;}      // from nothing: no swoop
            auto ease=[&](float& x,float goal,float tau){Glide q{x,0};q.to(goal,lag(dt,tau),n);x+=q.step*n;return q;};
            auto a=ease(s.a,g.moving*road.gain,.04f),b=ease(s.b,g.standing*m.gain,.04f),p=ease(s.pace,g.pace,.04f),q=ease(s.idle,g.idle,.04f),side=ease(s.side,g.side,.04f);
            ease(s.air,pole(g.air),.05f);
            s.x=s.x>=road.n?std::fmod(s.x,road.n):s.x;s.y=s.y>=m.n?std::fmod(s.y,m.n):s.y;
            for(int k=0;k<n;k++){
                const float dry=read(road.p,s.x)*a.next()+read(m.p,s.y)*b.next();
                s.x+=p.next();if(s.x>=road.n)s.x-=road.n;
                s.y+=q.next();if(s.y>=m.n)s.y-=m.n;
                s.one+=(dry-s.one)*s.air;s.two+=(s.one-s.two)*min(1.f,s.air*1.6f);      // air, and heads turned away
                s.line[s.w]=s.two;
                const float e=side.next(),late=std::abs(e)*26;                         // 0.6 ms round the head
                const int j=int(late);const float t=late-j,old=s.line[(s.w-j)&63]*(1-t)+s.line[(s.w-j-1)&63]*t;
                s.w=(s.w+1)&63;
                s.shade+=(old-s.shade)*(1-.62f*std::abs(e));                           // and round it, duller
                const float x=e*.6f;
                a0[k]+=(e>0?s.shade:s.two)*std::cos((x+1)*pi/4)*1.2f;
                b0[k]+=(e>0?s.two:s.shade)*std::sin((x+1)*pi/4)*1.2f;
            }
        }
        if(any)for(int k=0;k<n;k++){l[k]+=lean(a0[k],.25f);r[k]+=lean(b0[k],.25f);}
    }
};

/// The set itself: a cheap four inch speaker in a tin dashboard, and an aerial that has been bent back straight.
struct RadioSet {
    Reader src;const Long* piece=nullptr;uint32_t serial=0,bursts=0,seed=991;
    float power=0,clear=1,aim=1,wait=0,burst=0,whistle=0,tune=0,z[4][2]={},n=0,lid=0,dull=0,room[1024]={};int at=0;
    float dice(){seed=seed*1664525u+1013904223u;return float(seed>>8)/8388608-1;}
    void run(const RadioAim& g,float* l,float* r,int m){
        if(g.serial!=serial){serial=g.serial;piece=g.piece;if(piece)src.open(*piece,0,g.from);}
        if(!g.on && power<1e-4f){radioAt.store(-1,std::memory_order_relaxed);return;}
        static const auto high=Biquad::high(210,.8f),body=Biquad::peak(620,.8f,4),rasp=Biquad::peak(2300,1.4f,5),low=Biquad::low(4300,.75f);
        const float dt=m/float(hz);
        if(bursts!=g.bursts){bursts=g.bursts;burst=g.burst;tune=1;}
        burst=max(0.f,burst-dt);tune*=std::exp(-dt/.16f);
        // Reception comes and goes many times a second when it is poor.
        if((wait-=dt)<0){wait=.03f+.16f*std::abs(dice());aim=1-g.poor*(.35f+.65f*std::abs(dice()));}
        const bool lost=burst>0 || !piece;
        auto ease=[&](float& x,float goal,float tau){Glide q{x,0};q.to(goal,lag(dt,tau),m);x+=q.step*m;return q;};
        auto near=ease(clear,lost?.03f:aim,lost?.02f:.035f);
        auto loud=ease(power,g.on?g.volume*decibels(-9*g.talk):0,g.on?.09f:.03f);
        lid+=(g.lid-lid)*lag(dt,.15f);
        const float shut=pole(9000-8300*lid),beat=g.poor*g.poor*.05f+tune*.12f,turn=2*pi*(900+2600*tune+500*aim)/hz;
        for(int i=0;i<m;i++){
            const float c=near.next(),noise=dice();
            n+=(noise-n)*.45f;
            whistle+=turn;if(whistle>2*pi)whistle-=2*pi;
            float x=(piece?src.next():0)*c+n*(.012f+.3f*(1-c))+std::sin(whistle)*beat*(1-c);
            if(g.poor>.1f && noise>.9995f)x+=.7f*g.poor;
            x=rasp.run(body.run(high.run(x,z[0]),z[1]),z[2]);
            x=x*1.5f/(1+std::abs(x)*.9f);                       // paper, at the end of its travel
            x=low.run(x,z[3])*loud.next()*.42f;
            dull+=(x-dull)*shut;
            x=dull*(1+.8f*lid);
            // The same few early echoes the voices have: glass, glass, roof, seat backs.
            room[at&1023]=x;
            auto back=[&](int d){return room[(at-d)&1023];};
            l[i]+=x+.22f*back(93)-.15f*back(163)+.12f*back(260)-.08f*back(410)+.05f*back(640);
            r[i]+=x+.20f*back(105)-.16f*back(149)+.12f*back(281)-.07f*back(437)+.05f*back(672);
            at=(at+1)&1023;
        }
        radioAt.store(piece?src.at:-1,std::memory_order_relaxed);
    }
};
/// Calm, pressed and broken are three gains, not three players.
struct StemSet {
    Reader src[4][2];const Long* piece[4]={};uint32_t serial=0;float gain[4]={},duck=1;
    void run(const StemAim& g,float* l,float* r,int n){
        if(g.serial!=serial){
            serial=g.serial;
            for(int i=0;i<4;i++){piece[i]=g.piece[i];if(piece[i])for(int s=0;s<2;s++)src[i][s].open(*piece[i],min(s,piece[i]->wide-1),0);}
        }
        if(!g.on && *std::max_element(gain,gain+4)<1e-4f)return;
        const float dt=n/float(hz);
        // A straight line, `fade` seconds from nothing to full. Time does not run while the pieces are still being read.
        const bool here=piece[0]!=nullptr;
        Glide d{duck,0};d.to(decibels(-5*g.talk),lag(dt,.25f),n);duck+=d.step*n;
        float both[chunk];for(auto& v:both){v=d.next();}
        for(int i=0;i<4;i++){
            if(!piece[i])continue;
            const float b=toward(gain[i],g.want[i],here?dt/g.fade:0);
            Glide q{gain[i],(b-gain[i])/n};gain[i]=b;
            for(int k=0;k<n;k++){const float v=q.next()*g.trim[i]*both[k];l[k]+=src[i][0].next()*v;r[k]+=src[i][1].next()*v;}
        }
    }
};

struct Machine {
    Voice voice[voices];StreamVoice stream[streams];
    CarVoice car;Passing passing;RadioSet radio;StemSet stems;
    // dB the loudest instant of the game stays under full scale, and how far while somebody speaks, stepping back
    // included. Voices are mixed in after this: they need the room.
    static constexpr float roof=3,low=17;
    float roofNow=roof;
    float quiet=0,master=0,out=0,squeeze=1,ahead[2][chunk]={};
    uint32_t seq=0;
    // Between our rate and the device's.
    static constexpr int taps=32,phases=256;
    float kernel[phases+1][taps]={};int kernelRate=0;
    float past[2][taps*2]={};int pastAt=0;double phase=0;
    float ready[chunk*2]={};int readyAt=chunk;

    void block(float* o){                                       // chunk frames, interleaved
        const auto& a=across.take();
        float l[chunk]={},r[chunk]={},send[chunk]={},safeL[chunk]={},safeR[chunk]={};
        const float dt=chunk/float(hz);
        const bool live=switchedOn.load(std::memory_order_relaxed) && !a.rest;
        const float want=storyOver.load(std::memory_order_relaxed)?1:clamp(hushed.load(std::memory_order_relaxed),0.f,1.f);
        quiet=toward(quiet,want,dt*(want>quiet?2.5f:.5f));      // quick to step back for a voice, slow to come forward again
        master=toward(master,live?1:0,dt*5);
        // A line begins at once and the game takes a fifth of a second to step back: until then the roof is what is
        // low, afterwards a bang is as strong as ever beside it.
        const float roofGoal=want>0?max(roof,low+40*std::log10(max(.01f,1-quiet))):roof;
        roofNow=toward(roofNow,roofGoal,dt*(roofGoal>roofNow?250:120));
        for(int i=0;i<voices;i++)if(a.voice[i].serial!=voice[i].serial)voice[i].begin(a.voice[i]);
        car.orders(a);
        if(!live && master==0){
            // Standing still. Pieces the game has let go of are let go here too.
            for(int i=0;i<streams;i++)if(a.stream[i].serial!=stream[i].serial)stream[i].run(a.stream[i],a.cut,1,i<beds,l,r,1);
            if(a.radio.serial!=radio.serial)radio.run(a.radio,l,r,1);
            if(a.stems.serial!=stems.serial)stems.run(a.stems,l,r,1);
            seen.store(a.seq,std::memory_order_release);
            std::memset(o,0,sizeof(float)*chunk*2);out=0;return;
        }
        for(int i=0;i<voices;i++)if(voice[i].on)voice[i].run(a.voice[i],a.speakers,l,r,send,chunk);
        reverb.shape(a.room);
        reverb.run(send,l,r,chunk,a.roomLevel);
        for(int i=0;i<beds;i++)stream[i].run(a.stream[i],a.cut,a.bedGain,true,l,r,chunk);
        for(int i=beds;i<streams;i++)stream[i].run(a.stream[i],20000,1,false,a.stream[i].outside?safeL:l,a.stream[i].outside?safeR:r,chunk);
        car.run(a.car,l,r,chunk);
        passing.run(a.pass,l,r,chunk);
        radio.run(a.radio,l,r,chunk);
        stems.run(a.stems,l,r,chunk);
        seen.store(a.seq,std::memory_order_release);
        // A limiter that looks one block ahead, so a door slamming in a downpour never clips.
        float top=0;
        for(int k=0;k<chunk;k++)top=max(top,max(std::abs(l[k]),std::abs(r[k])));
        const float need=min(1.f,decibels(-roofNow)/max(top,1e-6f)),now=min(need,limit),next=min(now,squeeze+(1-squeeze)*lag(dt,.05f));
        limit=need;
        const float goal=master*master*(1-quiet)*(1-quiet);
        Glide g{squeeze,(next-squeeze)/chunk},v{out,(goal-out)/chunk};
        for(int k=0;k<chunk;k++){
            const float s=g.next()*v.next();
            o[2*k]=ahead[0][k]*s+safeL[k]*master;o[2*k+1]=ahead[1][k]*s+safeR[k]*master;
            ahead[0][k]=l[k];ahead[1][k]=r[k];
        }
        squeeze=next;out=goal;
    }
    float limit=1;
    void pull(float& l,float& r){
        if(readyAt>=chunk){block(ready);readyAt=0;}
        l=ready[2*readyAt];r=ready[2*readyAt+1];readyAt++;
    }
    void prepare(int rate){
        kernelRate=rate;phase=0;
        const double cut=min(1.,rate/double(hz))*.96;
        for(int p=0;p<=phases;p++){
            double sum=0;
            for(int i=0;i<taps;i++){
                const double x=(i-taps/2+1-p/double(phases)),w=x/(taps/2),t=x*3.141592653589793*cut;
                const double window=std::abs(w)<1?.42+.5*std::cos(3.141592653589793*w)+.08*std::cos(2*3.141592653589793*w):0;
                kernel[p][i]=float((t?std::sin(t)/t:1)*window);sum+=kernel[p][i];
            }
            for(auto& k:kernel[p])k/=float(sum);
        }
    }
    void run(float* o,int frames,int rate){
        if(rate==hz){for(int i=0;i<frames;i++)pull(o[2*i],o[2*i+1]);return;}
        if(rate!=kernelRate)prepare(rate);      // arithmetic only, once when the device is known
        const double step=hz/double(rate);
        for(int i=0;i<frames;i++){
            phase+=step;
            while(phase>=1){phase-=1;float a,b;pull(a,b);past[0][pastAt]=past[0][pastAt+taps]=a;past[1][pastAt]=past[1][pastAt+taps]=b;pastAt=(pastAt+1)%taps;}
            const double at=phase*phases;const int p=int(at);const float t=float(at-p);
            const float *u=kernel[p],*v=kernel[p+1],*x=past[0]+pastAt,*y=past[1]+pastAt;
            float a=0,b=0;
            for(int k=0;k<taps;k++){const float w=u[k]+(v[k]-u[k])*t;a+=x[k]*w;b+=y[k]*w;}
            o[2*i]=a;o[2*i+1]=b;
        }
    }
};
std::unique_ptr<Machine> machine;

// MARK: the game's side

struct Held {
    std::string id;const Sound* info=nullptr;
    bool somewhere=false,busy=false,leaving=false,stolen=false;At at;
    float volume=1,rate=1,fade=1,pace=0,block=0,heard=0;double left=0;
};
struct Piece {
    std::string name;const Sound* info=nullptr;Library::Piece file;
    bool busy=false,opened=false;float level=0,goal=0,pace=.5f,offset=0;double position=0;
};
struct Waiting {const Sound* info;std::string id;bool somewhere;At at;float volume,rate;double since;};
struct Desk {
    Aim aim;
    Held held[voices];Piece piece[streams];
    At ear;float yaw=0;
    const Zone* place=nullptr;float bedFade=2.2f,bedMuffle=0;
    std::string score;float scoreFade=3;bool scoreDone=false;
    std::map<std::string,float> muffles;std::map<std::string,int> lastTake;std::map<std::string,double> spoken;
    std::vector<Waiting> queued;
    std::vector<std::pair<uint32_t,Library::Piece>> graves;
    double now=0;int reverb=-1;float reverbLevel=-40;bool foot=false;
    std::string words;
    uint32_t serial=0,rng=2463534242u;
    // the car
    float engine=0,since=99,hot=0;bool running=false;
    struct Slot {int id=-1;bool bus=false,leaving=false;float far=0,closing=0,fade=0;} passing[4];
    // the radio
    int tuned=-1;double began=0;float poor=0,checked=0;bool reading=false,asked=false;float burst=0;Library::Piece programme;std::string programmeName;
    const Said* line=nullptr;std::string title;
    // the stems
    std::vector<std::string> stemNames;std::vector<Library::Piece> stemFiles;bool stemsWaiting=false;

    float dice(float a=0,float b=1){rng^=rng<<13;rng^=rng>>17;rng^=rng<<5;return a+(b-a)*(float(rng>>8)/16777216);}
    int pick(const Sound& s){
        const int n=int(s.takes.size());
        if(n<2)return n?s.takes[0]:-1;
        // never the same one twice running
        int k=min(n-2,int(dice()*(n-1)));auto it=lastTake.find(s.name);
        if(it!=lastTake.end() && k>=it->second)k++;
        lastTake[s.name]=k;
        return s.takes[k];
    }
    void bury(Library::Piece p){if(p)graves.emplace_back(aim.seq+1,std::move(p));}
};
std::unique_ptr<Desk> desk;

const Sound* find(const std::string& n){
    auto it=book.find(n);
    if(it!=book.end())return &it->second;
    std::fprintf(stderr,"sound: nothing called %s\n",n.c_str());
    return nullptr;
}
double clockNow(){return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count();}
void caption(const Sound& s){
    auto& d=*desk;
    if(s.caption.empty())return;
    auto it=d.spoken.find(s.name);
    if(it!=d.spoken.end() && d.now-it->second<=8)return;
    d.spoken[s.name]=d.now;d.words=s.caption;
}
Held* named(const std::string& id){
    for(auto& v:desk->held)if(v.busy && !v.leaving && v.id==id)return &v;
    return nullptr;
}
void letGo(Held& v,float fade){if(v.busy && !v.leaving){v.leaving=true;v.pace=-1/max(.05f,fade);}}
void clear(int i){desk->held[i]=Held{};desk->aim.voice[i]=VoiceAim{};}

void place(int i){
    auto& d=*desk;auto& v=d.held[i];auto& a=d.aim.voice[i];
    const float x=v.at.x-d.ear.x,y=v.at.y-d.ear.y,z=v.at.z-d.ear.z,far=v.somewhere?std::sqrt(x*x+y*y+z*z):0;
    const float near=max(.5f,v.info->near),fall=near/max(near,far);
    a.gain=v.heard=min(1.f,decibels(v.info->gain)*v.volume*fall)*v.fade;
    if(!v.somewhere)return;
    const float flat=std::sqrt(x*x+y*y),s=std::sin(d.yaw),c=std::cos(d.yaw),k=1/max(far,1e-4f);
    // A thing overhead is to neither side.
    a.side=far<1e-3f?0:clamp((x*c-y*s)*k,-1.f,1.f);
    a.ahead=far<1e-3f?1:clamp((x*s+y*c)*k,-1.f,1.f);
    if(flat<far)a.ahead=a.ahead<0?-std::sqrt(max(0.f,1-a.side*a.side))*flat*k:std::sqrt(max(0.f,1-a.side*a.side));
    // The further off, the more of the room and the less of the thing.
    a.wet=min(.75f,(d.place?d.place->blend:0)*(1+1.6f*(1-fall)));
    a.shut=-80*v.block-7*clamp((far-8)/40,0.f,1.f);
}
bool give(const Waiting& w){
    auto& d=*desk;
    const int from=w.somewhere?0:placed,to=w.somewhere?placed:voices;
    int i=from;while(i<to && d.held[i].busy)i++;
    if(i==to)return false;
    auto& v=d.held[i];const auto& s=*w.info;
    v=Held{};v.info=&s;v.id=w.id;v.somewhere=w.somewhere;v.at=w.at;v.volume=w.volume;v.rate=clamp(w.rate,.5f,2.f);
    v.busy=true;v.fade=s.loop?0:1;v.pace=s.loop?1/.08f:0;
    auto m=d.muffles.find(w.id);v.block=w.id.empty() || m==d.muffles.end()?0:m->second;
    const int take=d.pick(s);
    v.left=s.loop?1:takes[take].frames/double(hz)/v.rate+.15;
    auto& a=d.aim.voice[i];
    a=VoiceAim{};a.serial=++d.serial;a.take=take;a.loop=s.loop;a.head=!w.somewhere;a.rate=v.rate;
    place(i);
    if(v.heard>.004f)caption(s);
    // Keep a few voices spare by letting go of whatever is hardest to hear.
    int spare=0;Held* faint=nullptr;
    for(int k=from;k<to;k++){
        auto& o=d.held[k];
        if(!o.busy || o.stolen)spare++;
        if(o.busy && !o.leaving && k!=i && !o.info->loop && (!faint || o.heard<faint->heard))faint=&o;
    }
    if(spare<(w.somewhere?4:2) && faint){letGo(*faint,.09f);faint->stolen=true;}
    return true;
}
void begin(const std::string& name,const std::string& id,const At* at,float volume,float rate){
    auto& d=*desk;
    const auto* s=find(name);
    if(!s || s->stream || s->takes.empty())return;
    if((!switchedOn || d.aim.rest) && (id.empty() || !s->loop))return;
    Waiting w{s,id,at!=nullptr,at?*at:At{},volume,rate,d.now};
    if(!give(w) && d.queued.size()<6 && name.compare(0,5,"step_"))d.queued.push_back(w);
}
void shut(int i){
    auto& d=*desk;auto& p=d.piece[i];
    if(!p.busy)return;
    const auto name=p.name;
    if(p.opened){d.aim.stream[i]=StreamAim{};d.aim.stream[i].serial=++d.serial;}
    d.bury(p.file);p=Piece{};
    bool still=false;for(auto& o:d.piece)still|=o.busy && o.name==name;
    if(!still)library.drop(name);
}
/// One wanted stream comes up, every other goes down. Nothing is cut: if all are busy the new one waits.
void blendStreams(int from,int to,const std::string& want,float fade,float dt,bool anywhere){
    auto& d=*desk;
    bool there=want.empty();
    for(int i=from;i<to;i++)there|=d.piece[i].busy && d.piece[i].name==want;
    if(!there)for(int i=from;i<to;i++)if(!d.piece[i].busy){
        if(const auto* s=find(want)){auto& p=d.piece[i];p.busy=true;p.name=want;p.info=s;p.offset=anywhere?d.dice():0;}
        break;
    }
    for(int i=from;i<to;i++){
        auto& p=d.piece[i];
        if(!p.busy)continue;
        p.goal=p.name==want?1:0;
        p.pace=1/(p.name==titleMusic && !p.goal?max(.5f,fade):fade);
        if(!p.file){
            if(p.goal==0){shut(i);continue;}
            p.file=library.get(p.name);
            if(!p.file)continue;
            auto& a=d.aim.stream[i];
            p.position=std::floor(p.offset*p.file->frames);p.opened=true;
            a={++d.serial,p.file.get(),int(p.position),p.info->loop,p.name==titleMusic,0};
        }
        p.level=toward(p.level,p.goal,p.pace*dt);
        p.position+=dt*hz;
        bool ended=false;
        if(p.info->loop)p.position=std::fmod(p.position,p.file->frames);
        else if(p.position>p.file->frames+4000){ended=true;if(p.name==d.score)d.scoreDone=true;}
        // Equal power, so two places never dip in the middle.
        d.aim.stream[i].gain=min(1.f,std::sin(p.level*pi/2)*decibels(p.info->gain));
        if(ended || (p.level<=0 && p.goal==0))shut(i);
    }
}
std::vector<std::string> cells(const std::string& s,char by){
    std::vector<std::string> out;size_t a=0;
    for(;;){size_t b=s.find(by,a);out.push_back(s.substr(a,b==std::string::npos?b:b-a));if(b==std::string::npos)return out;a=b+1;}
}
float number(const std::string& s){float v=std::strtof(s.c_str(),nullptr);return std::isfinite(v)?v:0;}

bool catalogue(){
    const auto bytes=readAsset("sounds.dat");
    const std::string text(bytes.begin(),bytes.end());
    for(auto& row:cells(text,'\n')){
        const auto c=cells(row,'\t');const auto& k=c[0];
        if(k=="sound" && c.size()==8){
            Sound s;s.name=c[1];s.gain=clamp(number(c[2]),-80.f,12.f);s.loop=c[3]=="1";s.near=number(c[4]);s.stream=c[5]=="1";
            if(c[6]!="-")s.caption=c[6];
            if(!s.stream)for(auto& t:cells(c[7],',')){int i=std::atoi(t.c_str());if(i<0 || i>=int(takes.size()))return false;s.takes.push_back(i);}
            book[s.name]=s;
        }else if(k=="zone" && c.size()==6)zones[c[1]]={c[1],c[2],roomNamed(c[3]),number(c[4]),number(c[5])};
        else if(k=="block" && c.size()==6)blocks.push_back({c[1],{number(c[2]),number(c[3])},{number(c[4]),number(c[5])}});
        else if(k=="emitter" && c.size()==7)places.push_back({c[1],c[2],{number(c[3]),number(c[4]),number(c[5])},number(c[6])});
        else if(k=="station" && c.size()==5)dial.push_back({c[1],c[2],std::strtod(c[4].c_str(),nullptr),{},{}});
        else if(k=="line" && c.size()==5 && !dial.empty())dial.back().lines.push_back({std::strtod(c[1].c_str(),nullptr),std::strtod(c[2].c_str(),nullptr),c[3],c[4]});
        else if(k=="record" && c.size()==4 && !dial.empty())dial.back().records.push_back({std::strtod(c[1].c_str(),nullptr),std::strtod(c[2].c_str(),nullptr),"",c[3]});
        else if(!row.empty())return false;
    }
    for(auto& z:zones)if(!book.count(z.second.bed) || !book[z.second.bed].stream)return false;
    for(auto& b:blocks)if(!zones.count(b.zone))return false;
    for(auto& p:places)if(!book.count(p.sound) || !book[p.sound].loop)return false;
    return !book.empty() && !zones.empty() && !blocks.empty();
}
bool openBank(){
    bank=readAsset("sounds.bank");
    if(bank.size()<16 || std::memcmp(bank.data(),"MSB1",4) || word(&bank[8])!=uint32_t(hz) || word(&bank[12])!=bank.size())return false;
    const uint32_t n=word(&bank[4]);
    if(!n || n>4096 || 16+size_t(n)*16>bank.size())return false;
    struct Row {uint32_t at,frames,kind,size;};
    std::vector<Row> rows(n);size_t room=0;
    for(uint32_t i=0;i<n;i++){
        const auto* p=&bank[16+i*16];auto& r=rows[i];
        r={word(p),word(p+4),word(p+8),word(p+12)};
        const size_t need=r.kind==0?size_t(r.frames)*2:size_t((r.frames+span-1)/span)*blockBytes;
        if(r.kind>1 || r.frames<5 || r.frames>uint32_t(hz)*120 || r.size!=need || r.at>bank.size() || need>bank.size()-r.at)return false;
        if(r.kind==0)room+=r.frames+8;
    }
    plain.assign(room,0);takes.resize(n);
    size_t at=0;
    for(uint32_t i=0;i<n;i++){
        const auto& r=rows[i];auto& t=takes[i];
        t.frames=int(r.frames);
        if(r.kind==1){t.ima=&bank[r.at];continue;}
        int16_t* p=&plain[at]+4;at+=r.frames+8;
        for(uint32_t k=0;k<r.frames;k++)p[k]=int16_t(bank[r.at+2*k]|bank[r.at+2*k+1]<<8);
        t.pcm=p;
    }
    return true;
}
/// Reading past either end of a loop finds the other.
void join(const Sound& s){
    for(int i:s.takes){
        auto& t=takes[i];if(!t.pcm)continue;
        auto* p=const_cast<int16_t*>(t.pcm);
        for(int k=1;k<=4;k++){p[-k]=p[t.frames-k];p[t.frames+k-1]=p[k-1];}
    }
}
CarVoice::Loop loopNamed(const std::string& name,double turns=1,int which=0){
    auto it=book.find(name);
    if(it==book.end() || it->second.takes.empty())return {};
    const auto& t=takes[it->second.takes[which%it->second.takes.size()]];
    return {t.pcm,double(t.frames),turns,decibels(it->second.gain)};
}
}

// MARK: calls

bool load(){
    release();
    if(!openBank() || !catalogue()){release();return false;}
    machine=std::make_unique<Machine>();desk=std::make_unique<Desk>();
    for(auto& s:book)if(s.second.loop)join(s.second);
    auto& c=machine->car;
    const char* at[]={"idle","1500","2500","3500","4800"};const double turns[]={28,50,84,116,160};
    for(int i=0;i<10;i++)c.engine[i]=loopNamed(std::string("car_")+at[i/2]+(i&1?"_on":"_off"),turns[i/2]);
    const char* names[tracks]={"","car_tyre_slow","car_tyre_fast","car_setts","car_skid","car_squeal","car_scrape","car_horn_hold","car_roof_rain","car_heater"};
    for(int i=1;i<tracks;i++)c.track[i]=loopNamed(names[i]);
    for(int i=0;i<4;i++)c.pop[i]=loopNamed("car_pop",1,i);
    for(auto& r:c.rate)r=1;
    auto& p=machine->passing;
    p.road=loopNamed("traffic_pass");p.motor[0]=loopNamed("car_idle_off");p.motor[1]=loopNamed("traffic_bus");
    for(int i=0;i<4;i++){p.slot[i].x=i*61000;p.slot[i].y=i*37000;}
    across.reset();reverb.is=-1;seen=0;hushed=0;radioAt=-1;storyOver=false;switchedOn=true;
    desk->began=clockNow();
    return true;
}
void release(){
    library.close();
    machine.reset();desk.reset();
    book.clear();zones.clear();blocks.clear();places.clear();dial.clear();takes.clear();
    bank={};plain={};
}
bool known(const std::string& n){return desk && book.count(n);}
void speakers(bool yes){if(desk)desk->aim.speakers=yes;}
void enter(const std::string& name,float fade){
    if(!desk)return;
    auto it=zones.find(name);
    if(it==zones.end()){std::fprintf(stderr,"sound: no zone %s\n",name.c_str());return;}
    desk->place=&it->second;desk->bedFade=max(.05f,fade);
    if(const auto* s=find(it->second.bed))caption(*s);
}
void listener(At at,float yaw){if(desk){desk->ear=at;desk->yaw=yaw;}}
void play(const std::string& name,const At* where,float volume,float rate){if(desk)begin(name,{},where,volume,rate);}
void emit(const std::string& id,const std::string& sound,At where,float volume){
    if(!desk)return;
    if(auto* v=named(id)){
        if(v->info->name==sound){v->at=where;v->volume=volume;return;}
        letGo(*v,.12f);
    }
    for(auto& q:desk->queued)if(q.id==id){q.at=where;q.volume=volume;return;}
    begin(sound,id,&where,volume,1);
}
void stop(const std::string& id,float fade){
    if(!desk)return;
    if(auto* v=named(id))letGo(*v,fade);
    auto& q=desk->queued;q.erase(std::remove_if(q.begin(),q.end(),[&](auto& w){return w.id==id;}),q.end());
    desk->muffles.erase(id);
}
void muffle(const std::string& id,float amount){if(desk)desk->muffles[id]=clamp(amount,0.f,1.f);}
void step(const std::string& surface,bool wet,float volume){
    if(!desk)return;
    auto& d=*desk;
    d.foot=!d.foot;
    const float side=d.foot?.14f:-.14f,s=std::sin(d.yaw),c=std::cos(d.yaw);
    const At at{d.ear.x+c*side+s*.12f,d.ear.y-s*side+c*.12f,d.ear.z-1.45f};
    begin("step_"+surface+(wet?"_wet":""),{},&at,volume*d.dice(.82f,1),d.dice(.96f,1.05f));
}
void music(const std::string& name,float fade){
    if(!desk || (!name.empty() && !find(name)))return;
    if(name==titleMusic)storyOver=true;
    else if(!name.empty())storyOver=false;
    desk->score=name;desk->scoreFade=max(.05f,fade);desk->scoreDone=false;
}
void silence(bool yes){storyOver=yes;}
void setOn(bool on){switchedOn.store(on,std::memory_order_relaxed);}
void rest(bool away){if(desk && desk->aim.rest!=away){desk->aim.rest=away;desk->aim.seq++;across.send(desk->aim);}}
void quietCars(){
    if(!desk)return;
    desk->aim.car.level=0;
    for(auto& p:desk->aim.pass)p.moving=p.standing=0;
    desk->aim.seq++;across.send(desk->aim);
}
void hush(float amount){hushed.store(amount,std::memory_order_relaxed);}
std::string takeCaption(){if(!desk)return {};std::string s;s.swap(desk->words);return s;}
const std::vector<Emitter>& emitters(){return places;}
const std::string& district(float x,float y){
    static const std::string home="oldtown";
    const std::string* best=&home;float least=1e9f;
    for(auto& b:blocks){
        const float dx=max(max(b.lo[0]-x,x-b.hi[0]),0.f),dy=max(max(b.lo[1]-y,y-b.hi[1]),0.f);
        const float d=std::hypot(dx,dy)+std::sqrt((b.hi[0]-b.lo[0])*(b.hi[1]-b.lo[1]))*.001f;
        if(d<least){least=d;best=&b.zone;}
    }
    return *best;
}
int busy(){int n=0;if(desk)for(auto& v:desk->held)n+=v.busy;return n;}

void update(float dt){
    if(!desk || !(dt>0))return;
    auto& d=*desk;
    dt=min(dt,.1f);d.now+=dt;
    library.collect();
    if(!d.aim.rest){
        blendStreams(0,beds,d.place?d.place->bed:"",d.bedFade,dt,true);
        auto m=d.muffles.find("bed");
        d.bedMuffle=toward(d.bedMuffle,m==d.muffles.end()?0:m->second,3*dt);
        d.aim.cut=20000*std::pow(260/20000.f,d.bedMuffle);d.aim.bedGain=decibels(-7*d.bedMuffle);
        // A piece that ends is not started again until it is asked for.
        blendStreams(beds,streams,d.scoreDone?"":d.score,d.scoreFade,dt,false);
        // The tail goes down before the room changes, so the change is not heard.
        if(d.place){
            if(d.reverb!=d.place->room){d.reverbLevel=toward(d.reverbLevel,-40,120*dt);if(d.reverbLevel<=-40)d.reverb=d.place->room;}
            else d.reverbLevel=toward(d.reverbLevel,d.place->wet,60*dt);
            if(d.reverb>=0)d.aim.room=d.reverb;
            d.aim.roomLevel=decibels(d.reverbLevel);
        }
        for(int i=0;i<voices;i++){
            auto& v=d.held[i];
            if(!v.busy)continue;
            v.fade=clamp(v.fade+v.pace*dt,0.f,1.f);
            auto q=d.muffles.find(v.id);
            v.block=toward(v.block,v.id.empty() || q==d.muffles.end()?0:q->second,3*dt);
            if(!v.info->loop)v.left-=dt;
            // A voice that has faded is heard to nothing before its place is given away.
            if(v.leaving && v.fade==0 && d.aim.voice[i].gain==0)clear(i);
            else if(v.left<=0)clear(i);
            else place(i);
        }
        for(size_t i=0;i<d.queued.size();){
            const auto q=d.queued[i];
            if(d.now-q.since>=.4 && !q.info->loop){d.queued.erase(d.queued.begin()+i);continue;}
            if(give(q))d.queued.erase(d.queued.begin()+i);else i++;
        }
    }
    if(d.stemsWaiting){
        bool all=true;
        for(size_t i=0;i<d.stemNames.size();i++){if(!d.stemFiles[i])d.stemFiles[i]=library.get(d.stemNames[i]);all&=d.stemFiles[i]!=nullptr;}
        if(all){
            d.stemsWaiting=false;
            for(auto& f:d.stemFiles)all&=f->frames==d.stemFiles[0]->frames;
            if(all){auto& s=d.aim.stems;s.serial=++d.serial;for(size_t i=0;i<4;i++)s.piece[i]=i<d.stemFiles.size()?d.stemFiles[i].get():nullptr;}
        }
    }
    d.aim.seq++;
    across.send(d.aim);
    const uint32_t done=seen.load(std::memory_order_acquire);
    d.graves.erase(std::remove_if(d.graves.begin(),d.graves.end(),[&](auto& g){return int32_t(done-g.first)>=0;}),d.graves.end());
}
void mix(float* stereo,int frames,int rate){
    if(frames<=0)return;
    if(!machine || rate<8000){std::fill_n(stereo,frames*2,0.f);return;}
    machine->run(stereo,frames,rate);
}

namespace stems {
void play(const std::vector<std::string>& names){
    if(!desk || names.empty() || names.size()>4)return;
    auto& d=*desk;auto& s=d.aim.stems;
    for(auto& n:names)if(!find(n))return;
    for(auto& f:d.stemFiles)d.bury(f);
    for(auto& n:d.stemNames)library.drop(n);
    d.stemNames=names;d.stemFiles.assign(names.size(),nullptr);d.stemsWaiting=true;
    const float talk=s.talk;s=StemAim{};s.serial=++d.serial;s.talk=talk;s.on=true;s.fade=.05f;
    for(size_t i=0;i<names.size();i++)s.trim[i]=decibels(book[names[i]].gain);
}
void blend(const std::vector<float>& levels,float seconds){
    if(!desk)return;
    auto& s=desk->aim.stems;
    for(size_t i=0;i<4;i++)s.want[i]=i<levels.size()?clamp(levels[i],0.f,1.f):0;
    s.fade=max(.05f,seconds);
}
void stop(float fade){if(!desk)return;auto& s=desk->aim.stems;for(auto& w:s.want)w=0;s.fade=max(.05f,fade);s.on=false;}
void talk(float t){if(desk)desk->aim.stems.talk=clamp(t,0.f,1.f);}
}

namespace car {
void running(bool on){if(!desk || desk->running==on)return;desk->running=on;desk->engine=on?1:0;desk->since=99;}
void start(){if(!desk || desk->running)return;desk->running=true;desk->engine=0;desk->since=0;hit("car_start");}
void stop(){if(!desk || !desk->running)return;desk->running=false;desk->engine=0;hit("car_stop");}
void hit(const std::string& name,float volume,float rate){
    if(!desk)return;
    const auto* s=find(name);
    if(!s || s->loop || s->takes.empty())return;
    // How much of each the bodywork keeps out. What comes through the seat, or happens beside the hand, is not kept out at all.
    static const std::map<std::string,float> lids={
        {"car_start",1.f},{"car_stop",.9f},{"car_pop",1.f},{"car_horn",.75f},{"car_splash",.6f},{"car_crash_light",.3f},{"car_crash_heavy",.2f},{"car_glass",.1f},{"car_crunch",.25f},{"car_buckle",.2f},{"car_tear",.35f},{"car_lamp",.55f},{"car_screen",0.f},{"car_debris",.6f},{"car_settle",.3f},{"car_kerb",.25f},{"car_thump",.15f},
        {"car_gear",0.f},{"car_handbrake",0.f},{"car_indicator_tick",0.f},{"car_indicator_tock",0.f},{"car_wiper_out",.15f},{"car_wiper_back",.15f},{"car_door_open",0.f},{"car_door_close",.1f}};
    auto lid=lids.find(name);
    auto& a=desk->aim;
    a.shot[a.shots%16]={desk->pick(*s),max(0.f,volume)*decibels(s->gain),clamp(rate,.5f,2.f),lid==lids.end()?.4f:lid->second};
    a.shots++;
    if(volume>.15f)caption(*s);
}
void update(float dt,const Now& c){
    if(!desk)return;
    auto& d=*desk;auto& g=d.aim.car;
    const float v=std::abs(c.speed);
    d.since+=dt;
    // The recording of the start has its own engine in it. Ours takes over as that one settles, or as soon as it is asked for something.
    if(d.running && d.engine<1 && (d.since>2.3f || (d.since>1.25f && c.throttle>.05f)))d.engine=min(1.f,d.engine+dt/.35f);
    g.level=c.level;g.inside=c.inside?1:0;
    g.rpm=std::isfinite(c.rpm)?clamp(c.rpm,300.f,7000.f):820;
    g.pull=clamp(.25f*c.throttle+.8f*c.load,0.f,1.f);
    g.gain[Engine]=d.engine;
    // Foot off with the engine spinning: fuel goes into a hot pipe for a second or two.
    d.hot=g.pull>.35f?min(1.f,d.hot+dt*1.2f):max(0.f,d.hot-dt*.55f);
    g.burble=d.running && g.pull<.12f?d.hot*ramp(2000,3000,c.rpm):0;
    // tar, paint, setts, slab, grass, boards, metal, water
    static constexpr float drums[]={0,0,1,.18f,.22f,.55f,.6f,0},paces[]={1,1,1,.55f,.45f,.62f,1.35f,1},films[]={1,1,.7f,1,.6f,.45f,.7f,0};
    const int on=clamp(c.surface,0,7);
    const float film=on==7?1.35f:films[on],fast=ramp(6,17,v);
    g.gain[Slow]=film*ramp(.3f,6,v)*(1-.85f*fast);g.rate[Slow]=.72f+.045f*min(v,12.f);
    g.gain[Fast]=film*fast*(.55f+.45f*ramp(12,34,v));g.rate[Fast]=.78f+.0115f*min(v,40.f);
    g.gain[Setts]=drums[on]*ramp(.4f,5,v)*(.75f+.25f*ramp(5,16,v));g.rate[Setts]=clamp(v/8.3f*paces[on],.4f,1.9f);
    const float loose=ramp(1.05f,2.8f,c.slip);
    g.gain[Skid]=loose*(on==4?.35f:on==7?.5f:1)*(.35f+.65f*ramp(.5f,7,v));g.rate[Skid]=.88f+.012f*min(v,25.f);
    // Foot on the brake: old pads sing a little just before the car stops.
    g.gain[Squeal]=c.brake>.05f && loose<.3f?ramp(.35f,1.2f,v)*(1-ramp(2.5f,7,v))*ramp(.05f,.4f,c.brake):0;g.rate[Squeal]=.94f+.015f*v;
    g.gain[Scrape]=ramp(.15f,5,std::abs(c.scrape));g.rate[Scrape]=.8f+.03f*min(std::abs(c.scrape),14.f);
    g.gain[Horn]=c.horn?1:0;
    g.gain[Roof]=c.inside?clamp(c.rain,0.f,1.f):0;
    g.gain[Heater]=c.inside?clamp(c.heater,0.f,1.f):0;
    // From outside it is one thing in one place.
    const float near=2.6f,far=max(near,c.distance),p=std::sin(c.bearing)*.8f;
    g.left=near/far*std::cos((p+1)*pi/4)*1.5f;g.right=near/far*std::sin((p+1)*pi/4)*1.5f;
    g.air=15000/(1+max(0.f,far-6)/14)*(std::cos(c.bearing)<0?.7f:1);
    if(c.level>.5f){
        if(g.gain[Skid]>.4f)caption(book["car_skid"]);
        if(g.gain[Scrape]>.3f)caption(book["car_scrape"]);
    }
}
}

namespace traffic {
void update(float dt,const std::vector<Car>& cars,float level,bool inside){
    if(!desk)return;
    constexpr float reach=95;
    auto& d=*desk;dt=max(dt,1e-3f);
    const auto e=d.ear;
    auto away=[&](const Car& c){const float x=c.at.x-e.x,y=c.at.y-e.y,z=c.at.z-e.z;return std::sqrt(x*x+y*y+z*z);};
    auto loud=[&](const Car& c){return (.25f+min(1.f,std::abs(c.speed)/12)+(c.bus?.4f:0))/max(3.f,away(c));};
    std::vector<const Car*> wanted;
    for(auto& c:cars)if(away(c)<reach)wanted.push_back(&c);
    std::sort(wanted.begin(),wanted.end(),[&](auto* a,auto* b){const float x=loud(*a),y=loud(*b);return x!=y?x>y:a->id<b->id;});
    // A place is kept until somebody else is clearly louder, and only given away in silence.
    for(auto& p:d.passing)if(p.id>=0){
        size_t rank=0;while(rank<wanted.size() && wanted[rank]->id!=p.id)rank++;
        p.leaving=rank==wanted.size() || (rank>3 && loud(*wanted[rank])<.7f*loud(*wanted[3]));
    }
    for(size_t i=0;i<min<size_t>(4,wanted.size());i++){
        const auto& c=*wanted[i];Desk::Slot* free=nullptr;bool has=false;
        for(auto& p:d.passing){has|=p.id==c.id;if(p.id<0 && !free)free=&p;}
        if(!has && free){*free={};free->id=c.id;free->bus=c.bus;free->far=away(c);}
    }
    for(int i=0;i<4;i++){
        auto& p=d.passing[i];auto& a=d.aim.pass[i];
        if(p.id<0)continue;
        p.fade=clamp(p.fade+(p.leaving?-dt:dt)/.35f,0.f,1.f);
        if(p.leaving && p.fade==0){p={};a.moving=a.standing=0;continue;}
        const Car* c=nullptr;for(auto* w:wanted)if(w->id==p.id)c=w;
        if(!c){a.moving=a.standing=0;continue;}
        const float x=c->at.x-e.x,y=c->at.y-e.y,far=away(*c),v=std::abs(c->speed);
        // How fast it comes nearer, whoever is moving. A jump in place is not a movement.
        const float parting=(far-p.far)/dt;p.far=far;
        if(std::abs(parting)<90)p.closing+=(parting-p.closing)*lag(dt,.07f);
        const float bend=clamp(343/(343+p.closing),.8f,1.25f),turn=std::atan2(x,y)-d.yaw;
        const float side=far>.3f?std::sin(turn):0;const bool behind=far>.3f && std::cos(turn)<0;
        const float near=c->bus?4:3;
        const float fall=near/max(near,far)*(1-ramp(reach*.6f,reach,far))*p.fade*level*(inside?.5f:1);     // a shut door is worth six decibels
        const float own=float((uint32_t(c->id)*2654435761u)>>16)/65536;           // no two engines are quite alike
        a.bus=p.bus;
        a.moving=fall*ramp(.4f,13,v);
        a.standing=fall*(c->bus?.8f:.55f*(1-.7f*ramp(2,10,v)));
        a.pace=bend*(.80f+.018f*min(v,25.f))*(.94f+.12f*own);
        a.idle=bend*(.92f+.16f*own)*(1+(c->bus?.06f:.09f)*min(v,12.f));
        a.side=side;
        a.air=(inside?900:14000/(1+max(0.f,far-5)/16))*(behind?.65f:1);
    }
}
}

namespace radio {
namespace {
const Station* set(){return desk && desk->tuned>=0 && desk->tuned<int(dial.size())?&dial[desk->tuned]:nullptr;}
double position(){auto* s=set();return s && s->seconds>0?std::fmod(clockNow()-desk->began,s->seconds):0;}
void fetchHere(float burst){
    auto& d=*desk;auto* s=set();if(!s)return;
    d.checked=1.5f;d.burst=burst;d.asked=true;
    d.aim.radio.burst=burst;d.aim.radio.bursts++;
}
}
int stations(){return int(dial.size());}
void tune(int to){
    if(!desk)return;
    auto& d=*desk;
    if(to>=int(dial.size()))to=-1;
    if(to==d.tuned)return;
    d.tuned=to;d.line=nullptr;
    if(to>=0 && d.reading)fetchHere(.55f);
}
void update(float dt,float near,float lid,float x,float y,bool covered,float talk){
    if(!desk)return;
    auto& d=*desk;auto& g=d.aim.radio;
    // The mast swamps the receiver beneath it, bridges and roofs hide it, and high ground is clear air.
    const float swamped=1-ramp(14,85,std::hypot(x-13.4f,y-103.8f)),bridge=x>-226 && x<-198 && y>-60 && y<176?.75f:0;
    const float want=clamp(max(max(swamped*.85f,covered?.55f:0),bridge)+(y>330?-.2f:0),0.f,1.f);
    d.poor+=(want-d.poor)*min(1.f,dt/(want>d.poor?.25f:.7f));
    const auto* s=set();
    const bool heard=s && near>.01f;
    g.on=heard;g.volume=.8f*near;g.lid=lid;g.poor=d.poor;g.talk=clamp(talk,0.f,1.f);
    d.checked-=dt;
    if(heard!=d.reading){d.reading=heard;if(heard)fetchHere(.25f);}
    // After a long pause the needle finds the programme where it has got to by itself, through a burst of static.
    if(heard && d.checked<=0){
        d.checked=1;
        const int at=radioAt.load(std::memory_order_relaxed);
        if(at>=0 && !d.asked){
            const double off=std::abs(at/double(hz)-position());
            if(min(off,s->seconds-off)>1.5)fetchHere(.3f);
        }
    }
    if(heard && d.asked){
        if(d.programmeName!=s->id){
            // One programme at a time is kept; the other goes on without being heard.
            if(d.programme){g.piece=nullptr;g.serial=++d.serial;d.bury(d.programme);library.drop(d.programmeName);}
            d.programme=nullptr;d.programmeName=s->id;
        }
        if(!d.programme)d.programme=library.get(s->id);
        if(d.programme){d.asked=false;g.piece=d.programme.get();g.serial=++d.serial;g.from=min(d.programme->frames-1,int(position()*hz));}
    }
    d.line=nullptr;d.title.clear();
    if(!s)return;
    const double t=position();
    if(near>.2f && d.poor<.7f)for(auto& l:s->lines)if(l.at<=t && t<l.to){d.line=&l;break;}
    for(auto& r:s->records)if(r.at<=t && t<r.to)d.title=r.text;
}
const char* station(){auto* s=set();return s?s->name.c_str():"";}
const char* record(){return desk?desk->title.c_str():"";}
const char* words(){return desk && desk->line?desk->line->text.c_str():"";}
const char* speaker(){return desk && desk->line?desk->line->who.c_str():"";}
}
}
