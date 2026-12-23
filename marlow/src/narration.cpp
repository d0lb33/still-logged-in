#include "narration.hpp"
#include "assets.hpp"
#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <condition_variable>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <mutex>
#include <stdexcept>
#include <thread>

namespace narration {
namespace {
using namespace story;
// How a clip is kept: 16-bit samples, IMA blocks, or eight bits a sample under a scale for every 126 of them.
enum Form { plain, ima, scaled };
struct Sound {
    std::string name;
    const unsigned char* data;
    int count, hz, wide=1;
    Form form=plain;
};
#if defined(__EMSCRIPTEN__)
std::vector<unsigned char> bank, reel;
#else
AssetView bank, reel;         // two hundred megabytes, of which the system keeps what is being heard
#endif
std::vector<Sound> clips;
uint32_t word(const unsigned char* p){
    uint32_t n; std::memcpy(&n,p,4);return n;
}
#if defined(__EMSCRIPTEN__)
// Two hundred megabytes of voices are too much for a phone's browser. Here a
// sound's data is a place in all of it (tools/pack_web.py), and the megabytes
// around whatever plays are read when they are needed.
constexpr size_t leafSize=1<<20,leafEnd=1024;     // the longest piece read at once may run over
constexpr int leafCount=28;
struct Leaf {int id=-1;unsigned used=0;std::vector<unsigned char> data;} leaves[leafCount];
std::vector<signed char> leafOf;
unsigned leafClock=0;
const unsigned char* here(const unsigned char* p){
    const size_t at=reinterpret_cast<size_t>(p),id=at/leafSize;
    if(id>=leafOf.size() || leafOf[id]<0)return nullptr;
    auto& l=leaves[int(leafOf[id])];
    l.used=leafClock;
    return l.data.data()+at%leafSize;
}
bool open(size_t id){
    if(id>=leafOf.size())return true;
    if(leafOf[id]>=0){leaves[int(leafOf[id])].used=leafClock;return true;}
    char name[16];
    std::snprintf(name,sizeof name,"v_%03u",unsigned(id));
    if(!prepareBlock(name))return false;
    auto data=readAsset(name);
    if(data.size()!=leafSize+leafEnd)return false;
    auto* l=&leaves[0];
    for(auto& q:leaves)if(q.id<0 || (l->id>=0 && q.used<l->used))l=&q;
    if(l->id>=0)leafOf[size_t(l->id)]=-1;
    l->id=int(id);l->used=leafClock;l->data=std::move(data);
    leafOf[id]=(signed char)(l-leaves);
    return true;
}
#else
const unsigned char* here(const unsigned char* p){return p;}
#endif
int sample(const unsigned char* p){
    int16_t n;std::memcpy(&n,p,2);return n;
}
// One independently seekable IMA block. Only the audio thread touches the decoder.
struct Decoder {
    const unsigned char* block=nullptr;
    int16_t frames[2041]{};
    float get(const unsigned char* p,int at){
        if(block!=p){
            static constexpr int steps[]={7,8,9,10,11,12,13,14,16,17,19,21,23,25,28,31,34,37,41,45,50,55,60,66,73,80,
              88,97,107,118,130,143,157,173,190,209,230,253,279,307,337,371,408,449,494,544,598,658,724,796,876,
              963,1060,1166,1282,1411,1552,1707,1878,2066,2272,2499,2749,3024,3327,3660,4026,4428,4871,5358,5894,
              6484,7132,7845,8630,9493,10442,11487,12635,13899,15289,16818,18500,20350,22385,24623,27086,29794,32767};
            static constexpr int jumps[]={-1,-1,-1,-1,2,4,6,8};
            const auto* name=p;
            p=here(p);
            if(!p)return 0;
            block=name;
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
        return frames[at]/32768.f;
    }
};
// Adjacent samples can cross an IMA boundary in either direction. Keeping both
// blocks avoids decoding 2,041 samples again for each tap at a boundary.
using Blocks=Decoder[2];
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
float sourceFrame(const Sound& s,int i,int side,Blocks& blocks){
    if(s.form==plain){auto p=here(s.data+(i*s.wide+side)*2);return p?sample(p)/32768.f:0;}
    if(s.form==ima)return blocks[(i/2041)&1].get(s.data+size_t(i/2041*s.wide+side)*1024,i%2041);
    auto p=here(s.data+size_t(i/126*s.wide+side)*128);
    if(!p)return 0;
    return float(static_cast<signed char>(p[2+i%126]))*float(p[0]|p[1]<<8)*(1/(254*32768.f));
}
// Where the data of one moment of a sound begins.
size_t place(const Sound& s,double i){
    const size_t n=size_t(std::clamp(i,0.,double(s.count-1)));
    return reinterpret_cast<size_t>(s.data)+(s.form==plain?n*s.wide*2:s.form==ima?n/2041*s.wide*1024:n/126*s.wide*128);
}
#if defined(__EMSCRIPTEN__)
// All that will be heard of it in the next moment is here. Asks for that and for what follows if not.
bool within(const Sound& s,double at){
    const size_t now=place(s,at-radius)/leafSize,soon=(place(s,at+.3*s.hz)+2047)/leafSize,later=place(s,at+6.*s.hz)/leafSize;
    bool all=true;
    for(size_t id=now;id<=soon;id++)all=open(id) && all;
    for(size_t id=soon+1;id<=later;id++)open(id);
    return all;
}
#endif
float resample(const Sound& s,double at,int rate,int side,Blocks& blocks){
    int i=int(at);
    if(rate==s.hz && at==i)return sourceFrame(s,i,side,blocks);
    int p=int((at-i)*phases+.5);
    if(p==phases){p=0;i++;}
    if(!p && rate>=s.hz)return sourceFrame(s,std::min(i,s.count-1),side,blocks);
    const auto& row=kernels[rate<s.hz][p];
    float value=0;
    for(int j=0;j<2*radius;j++){
        int k=std::clamp(i+j-radius+1,0,s.count-1);
        value+=row[j]*sourceFrame(s,k,side,blocks);
    }
    return value;
}
struct Clip {
    const Sound* src=nullptr;
    double at=0, end=0;
    float gain=0, goal=0, pan=0, fade=0;
    bool loop=false;
    float back=0;           // how far the world steps back while it plays
    bool on() const {return src && goal>0;}
    void leave(float seconds){fade=gain/seconds;goal=0;loop=false;}
    float next(double dt,int rate,Blocks* blocks,float* other=nullptr){
        if(!src)return 0;
        gain+=std::clamp(goal-gain,-fade*float(dt),fade*float(dt));
        if(gain==0 && !loop && goal==0){src=nullptr;return 0;}
        float s=resample(*src,at,rate,0,blocks[0]);
        if(other)*other=(src->wide>1?resample(*src,at,rate,1,blocks[1]):s)*gain;
        at+=src->hz*dt;
        if(at>=end){if(loop)at-=end;else src=nullptr;}
        return s*gain;
    }
};
// Somebody's voice and the room around it, twice: a line which is broken off can fade while the next one begins,
// and the room of one that is done may ring out.
constexpr int voices=0,airs=2,line=4,ring=5,tape=6,bed=7,fx=8,music=18,total=34;
constexpr int clear=-1,quieten=-2;
std::array<Clip,total> channels{};
Blocks blocks[total][2];
int nextFx=0;
struct Speaker { uint32_t serial=0;float pan=0,volume=1; } speakers[2];
int speaker=0;
struct Job { int slot=0;Clip clip,air;uint32_t serial=0;bool over=false; };
// Single producer (game), single consumer (device). No locks, copies of asset data
// or string lookups on the real-time audio callback.
std::array<Job,256> queue;
std::atomic<unsigned> head{0},tail{0};
std::atomic<float> rain{1};
// Where the one who speaks is, and how loud: serial of the line, pan and volume in one piece, so that the end of
// one line is never heard from the place of the next.
std::atomic<uint64_t> turned{0};
uint32_t said=0;
void turn(float pan,float volume){
    turned=uint64_t(said)<<32|uint64_t(uint16_t(int16_t(std::lround(std::clamp(pan,-1.f,1.f)*32767))))<<16|
        uint64_t(std::lround(std::clamp(volume,0.f,1.f)*32768));
}
std::atomic<bool> still{false};
float wet=1,duck=1;
int lastBed=0;
const Host* world=nullptr;
std::atomic<bool> hosted{false}, talking{false};
std::atomic<float> stepBack{0};
// One source in front of two ears, as Apple's mixer places it: equal power, three decibels down in the middle.
void sides(float pan,float& l,float& r){
    const float a=(std::clamp(pan,-1.f,1.f)+1)*.78539816f;
    l=pan>=1?0:std::cos(a);r=pan<=-1?0:std::sin(a);
}
#if !defined(__EMSCRIPTEN__)
// The sound card must never wait for the disk. Whoever starts a sound looks at its beginning first, and a
// thread of its own keeps four seconds ahead of everything that plays.
constexpr double ahead=4;
struct Reach {std::atomic<size_t> from{0},to{0},again{0};} reach[total];       // and where a loop begins anew
std::thread reader;
std::mutex readerLock;
std::condition_variable readerWake;
bool readerDone=false;
void touch(size_t from,size_t to){
    constexpr size_t page=4096,most=2<<20;
    for(const auto* file:{&bank,&reel}){
        const size_t first=reinterpret_cast<size_t>(file->data()),last=first+file->size();
        if(!file->mapped() || from<first || from>=last)continue;
        for(size_t p=from,end=std::min({to+2*page,last,from+most});p<end;p+=page)
            (void)*reinterpret_cast<const volatile unsigned char*>(p);
    }
}
void read(){
    std::unique_lock<std::mutex> hold(readerLock);
    while(!readerWake.wait_for(hold,std::chrono::milliseconds(60),[]{return readerDone;}))
        for(auto& r:reach){
            const size_t from=r.from.load(std::memory_order_relaxed),again=r.again.load(std::memory_order_relaxed);
            if(from)touch(from,r.to.load(std::memory_order_relaxed));
            if(again)touch(again,again+(256<<10));
        }
}
void stopReader(){
    if(!reader.joinable())return;
    {std::lock_guard<std::mutex> hold(readerLock);readerDone=true;}
    readerWake.notify_one();reader.join();readerDone=false;
}
struct Leaving {~Leaving(){stopReader();}} leaving;     // the program may end without release()
void begin(const Clip& c){if(c.src)touch(place(*c.src,c.at-radius),place(*c.src,c.at+.4*c.src->hz));}
#else
void begin(const Clip&){}
#endif
void enqueue(int slot,Clip clip={},Clip air={},bool over=false){
    begin(clip);begin(air);
    unsigned i=head.load(std::memory_order_relaxed);
    if(i-tail.load(std::memory_order_acquire)>=queue.size())return;
    queue[i%queue.size()]={slot,clip,air,said,over};
    head.store(i+1,std::memory_order_release);
}
Clip make(const std::string& id,float gain,float side=0,double from=0,double to=0,bool must=true){
    for(auto& c:clips)if(c.name==id){
        int hz=c.hz;
        double end=to>0?std::min(double(c.count),to*hz):c.count;
        if(from<0 || !std::isfinite(from) || from*hz>=end)return {};
        return {&c,from*hz,end,gain,gain,side,500,false};
    }
    if(must && !id.empty())std::fprintf(stderr,"Missing Voicemail sound %s\n",id.c_str());
    return {};
}
}
void load(){
#if defined(__EMSCRIPTEN__)
    bank=readAsset("voices.idx");     // the head of the bank, the lengths of it and of the reel, and the heads of the sounds
    if(bank.size()<20)throw std::runtime_error("Old voice bank. Refresh episode assets.");
    const size_t bankSize=word(bank.data()+12),reelSize=word(bank.data()+16),reelAt=(bankSize+leafSize-1)/leafSize*leafSize;
    leafOf.assign((reelAt+reelSize+leafSize-1)/leafSize,-1);
#else
    bank=AssetView("episode.pcm");
    reel=AssetView("episode.ima");
    const size_t reelSize=reel.size();
#endif
    initKernels();
    if(bank.size()<12 || std::memcmp(bank.data(),"MRV3",4))throw std::runtime_error("Old voice bank. Refresh episode assets.");
    const int tapeHz=int(word(bank.data()+8));
    if(tapeHz!=32000 || reelSize%1024 ||
       reelSize/1024*2041<size_t(7091*tapeHz) || reelSize/1024*2041>=size_t(7092*tapeHz))
        throw std::runtime_error("Invalid or mismatched recording. Refresh episode assets.");
    constexpr int header=64;
#if defined(__EMSCRIPTEN__)
    auto p=bank.data()+20;
    size_t at=12;
    if(bank.size()!=20+size_t(word(bank.data()+4))*header)throw std::runtime_error("Invalid voice bank");
#else
    auto p=bank.data()+12, end=bank.data()+bank.size();
#endif
    for(unsigned i=0;i<word(bank.data()+4);i++){
#if !defined(__EMSCRIPTEN__)
        if(end-p<header)throw std::runtime_error("Invalid voice bank");
#endif
        if(p[47])throw std::runtime_error("Invalid voice bank");
        const uint32_t count=word(p+48),hz=word(p+52),wide=word(p+56),form=word(p+60);
        if(!count || count>48000u*7200 || wide<1 || wide>2 || form>scaled)throw std::runtime_error("Invalid voice bank");
        if(hz!=48000 && hz!=44100 && hz!=24000 && hz!=22050)throw std::runtime_error("Invalid sample rate");
        const size_t size=size_t(wide)*(form==plain?count*size_t(2):form==ima?(count+size_t(2040))/2041*1024:(count+size_t(125))/126*128);
#if defined(__EMSCRIPTEN__)
        clips.push_back({reinterpret_cast<char*>(p),reinterpret_cast<const unsigned char*>(at+header),int(count),int(hz),int(wide),Form(form)});
        p+=header;at+=header+size;
    }
    if(at!=bankSize)throw std::runtime_error("Trailing voice bank data");
    clips.push_back({"recording",reinterpret_cast<const unsigned char*>(reelAt),int(reelSize/1024*2041),tapeHz,1,ima});
#else
        if(size>size_t(end-p-header))throw std::runtime_error("Invalid voice bank");
        clips.push_back({reinterpret_cast<const char*>(p),p+header,int(count),int(hz),int(wide),Form(form)});
        p+=header+size;
    }
    if(p!=end)throw std::runtime_error("Trailing voice bank data");
    clips.push_back({"recording",reel.data(),int(reelSize/1024*2041),tapeHz,1,ima});
#endif
    reset();
#if !defined(__EMSCRIPTEN__)
    stopReader();
    if(bank.mapped() || reel.mapped())reader=std::thread(read);
#endif
}
void release(){
#if !defined(__EMSCRIPTEN__)
    stopReader();
    for(auto& r:reach){r.from=0;r.again=0;}
#endif
    channels={};head=0;tail=0;still=false;
    for(auto& clip:blocks)for(auto& side:clip)for(auto& block:side)block.block=nullptr;
    clips.clear();bank={};reel={};
}
void host(const Host* h){world=h;hosted=h!=nullptr;}
float hush(){return stepBack.load(std::memory_order_relaxed);}
bool speaking(){return talking.load(std::memory_order_relaxed);}
void hold(bool on){still=on;}
void reset(){if(world)world->reset();enqueue(clear);lastBed=0;rain=1;turn(0,1);}
void stage(int room,float window,float side,float gain){
    rain=room==3?.025f:room==2?.065f:room==1?.12f:.55f+.45f*window;
    turn(side,gain);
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
    case Kind::voice:{
        // Broken off, or somebody speaking. The room answers from all round, and stays where it is when the head turns.
        if(e.name.empty()){enqueue(quieten);return;}
        Clip c=make(e.name,1,e.pan,e.start,e.end),air=make(e.name+"_air",1,0,e.start,0,false);
        // Slice.say: less for Jules, who is in the same head as the listener.
        c.back=e.name.compare(0,2,"j.")==0?.47f:.57f;
        ++said;turn(e.pan,e.gain);
        enqueue(voices,c,air,e.over);
        return;
    }
    case Kind::line:case Kind::ring:case Kind::effect:case Kind::tape:{
        int slot=e.kind==Kind::line?line:e.kind==Kind::ring?ring:e.kind==Kind::tape?tape:fx+(nextFx++%(music-fx));
        Clip c=make(e.name,e.gain,e.pan,e.start,e.end);
        // Slice.clip: least for the recording played out loud in the car. In the hand it does not disturb the
        // street at all.
        if(slot==tape && e.gain<1)c.back=.45f;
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
        if(j.slot==clear){channels={};continue;}
        // Not chopped off: thirty milliseconds, so that nothing clicks.
        auto leave=[]{for(int n:{voices,airs})channels[n+speaker].leave(.03f);};
        if(j.slot==quieten){leave();continue;}
        if(j.slot==voices){
            const auto& last=channels[voices+speaker];
            if(!j.over && last.on() && last.end-last.at>.03*last.src->hz)leave();     // otherwise the last one is done, and its room may ring out
            speaker=1-speaker;
            channels[voices+speaker]=j.clip;channels[airs+speaker]=j.air;
            speakers[speaker]={j.serial,j.clip.pan,1};
            continue;
        }
        auto& c=channels[j.slot];
        if(j.slot>=music){
            if(c.src==j.clip.src){j.clip.at=c.at;j.clip.gain=c.gain;}
            if(!j.clip.loop && !j.clip.gain)j.clip={};
        }
        c=j.clip;
    }
    tail.store(start,std::memory_order_release);
    const float target=rain;
    const bool guest=hosted.load(std::memory_order_relaxed),held=still.load(std::memory_order_relaxed);
    // Interpolate listener motion across the buffer instead of stepping at the
    // frame rate. A newly started line can go straight to its initial position.
    auto& who=speakers[speaker];
    const uint64_t t=turned.load(std::memory_order_acquire);
    float side=who.pan,vol=who.volume;
    if(uint32_t(t>>32)==who.serial){side=int16_t(uint16_t(t>>16))/32767.f;vol=(t&65535)/32768.f;}
    if(!channels[voices+speaker].src || channels[voices+speaker].at==0){who.pan=side;who.volume=vol;}
    float ears[total][2];
    for(int n=line;n<total;n++)if(channels[n].src)sides(channels[n].pan,ears[n][0],ears[n][1]);
    // Far away, less of a voice is the voice itself and more of it the street.
    struct Heard {float l=0,r=0,air=0,dl=0,dr=0,da=0;} heard[2];
    auto hear=[](float pan,float volume){Heard h;sides(pan,h.l,h.r);h.l*=volume;h.r*=volume;h.air=std::pow(volume,.6f);return h;};
    for(int k=0;k<2;k++)heard[k]=hear(speakers[k].pan,speakers[k].volume);
    const auto to=hear(side,vol);
    auto& h=heard[speaker];
    h.dl=(to.l-h.l)/frames;h.dr=(to.r-h.r)/frames;h.da=(to.air-h.air)/frames;
    // What stands still while the game does: whoever speaks now, the line, the ring and the recording.
    bool runs[total];
    for(int n=0;n<total;n++)runs[n]=!held || !(n==voices+speaker || n==airs+speaker || n==line || n==ring || n==tape);
#if defined(__EMSCRIPTEN__)
    // Whatever is not here yet waits a moment for it.
    ++leafClock;
    for(int n=0;n<total;n++){
        const auto& c=channels[n];
        if(c.src && (c.goal>0 || c.gain>0) && !within(*c.src,c.at))runs[n]=false;
        else if(c.src && c.loop && c.at+6*c.src->hz>c.end)within(*c.src,0);
    }
#endif
    double dt=1./rate;
    for(int i=0;i<frames;i++,out+=2){
        bool speaking=channels[voices].src || channels[voices+1].src || channels[line].src || channels[tape].src;
        duck+=((speaking?.42f:1.f)-duck)*(speaking?.0018f:.00008f);
        wet+=(target-wet)*.00024f;
        const float bg=guest?1:wet*duck;
        float left=out[0]*bg,right=out[1]*bg;
        if(i+1==frames)h=to;
        else{h.l+=h.dl;h.r+=h.dr;h.air+=h.da;}
        for(int k=0;k<2;k++){
            if(channels[voices+k].src && runs[voices+k]){
                const float x=channels[voices+k].next(dt,rate,blocks[voices+k]);
                left+=x*heard[k].l;right+=x*heard[k].r;
            }
            if(channels[airs+k].src && runs[airs+k]){
                float y=0;const float x=channels[airs+k].next(dt,rate,blocks[airs+k],&y);
                left+=x*heard[k].air;right+=y*heard[k].air;
            }
        }
        for(int n=line;n<total;n++){
            auto& c=channels[n];
            if(!c.src || !runs[n])continue;
            float x=c.next(dt,rate,blocks[n]);
            if(n>=music || n==bed)x*=duck;
            left+=x*ears[n][0];right+=x*ears[n][1];
        }
        // Link both ears and roll off only the peaks of overlapping sounds.
        float peak=std::max(std::abs(left),std::abs(right));
        float trim=peak>.85f?(.85f+.15f*(peak-.85f)/(peak-.7f))/peak:1.f;
        out[0]=left*trim;out[1]=right*trim;
    }
    who.pan=side;who.volume=vol;
#if !defined(__EMSCRIPTEN__)
    for(int n=0;n<total;n++){
        const auto& c=channels[n];
        const bool on=c.src && (c.goal>0 || c.gain>0);
        reach[n].from.store(on?place(*c.src,c.at-radius):0,std::memory_order_relaxed);
        reach[n].to.store(on?place(*c.src,std::min(c.end,c.at+ahead*c.src->hz)):0,std::memory_order_relaxed);
        reach[n].again.store(on && c.loop && c.at+ahead*c.src->hz>c.end?place(*c.src,0):0,std::memory_order_relaxed);
    }
#endif
    float back=0;for(auto& c:channels)if(c.on())back=std::max(back,c.back);
    stepBack.store(back,std::memory_order_relaxed);
    talking.store(channels[voices+speaker].on(),std::memory_order_relaxed);
}
}
