// The mixer of the city, the car and the rooms, without a sound card.
//   sound_test            checks levels, silence, clicks, side, pitch, ducking, loops and what it costs
//   sound_test --write D  also writes the scenes that tools/test_sound.sh can hold against the Swift engine
#include "../src/stage_sound.inl"
#include "../src/din.cpp"
#include <cstdio>
#include <thread>
#include <fstream>
#include <sstream>

namespace crash {Scene scene;Sounds sounds;int felt_=0;void felt(int,float) {felt_++;}}

namespace ss=stagesound;
using ss::At;
namespace {
int faults=0;
#if defined(__SANITIZE_THREAD__) || defined(__SANITIZE_ADDRESS__)
constexpr bool slow=true;
#elif defined(__has_feature)
constexpr bool slow=__has_feature(thread_sanitizer) || __has_feature(address_sanitizer);
#else
constexpr bool slow=false;
#endif
#define CHECK(test,...) do{const bool ok=(test);std::printf("%s  ",ok?"ok  ":"FAIL");std::printf(__VA_ARGS__);std::puts("");faults+=!ok;}while(0)
constexpr int frame=735;
constexpr float dt=frame/44100.f;
using Pcm=std::vector<float>;
std::string folder;

float db(double x){return float(10*std::log10(std::max(x,1e-20)));}
double power(const Pcm& p,double from,double to,int side=-1){
    double e=0;size_t n=0;
    for(size_t i=size_t(from*44100);i<size_t(to*44100) && 2*i+1<p.size();i++)for(int c=0;c<2;c++)if(side<0 || side==c){e+=double(p[2*i+c])*p[2*i+c];n++;}
    return n?e/n:0;
}
float level(const Pcm& p,double a,double b,int side=-1){return db(power(p,a,b,side));}
float peak(const Pcm& p){float m=0;for(float x:p)m=std::max(m,std::abs(x));return m;}
/// The largest second difference: a click is a corner no sound here has.
float corner(const Pcm& p,double a,double b){
    float m=0;
    for(size_t i=std::max<size_t>(2,size_t(a*44100));i<size_t(b*44100) && 2*i+1<p.size();i++)for(int c=0;c<2;c++)m=std::max(m,std::abs(p[2*i+c]-2*p[2*i-2+c]+p[2*i-4+c]));
    return m;
}
void wav(const std::string& name,const Pcm& p){
    if(folder.empty())return;
    std::ofstream f(folder+"/"+name+".wav",std::ios::binary);
    auto w32=[&](uint32_t v){f.write(reinterpret_cast<char*>(&v),4);};auto w16=[&](uint16_t v){f.write(reinterpret_cast<char*>(&v),2);};
    const uint32_t n=uint32_t(p.size()*4);
    f.write("RIFF",4);w32(36+n);f.write("WAVEfmt ",8);w32(16);w16(3);w16(2);w32(44100);w32(44100*8);w16(8);w16(32);f.write("data",4);w32(n);
    f.write(reinterpret_cast<const char*>(p.data()),n);
}
/// A fresh stage and a script run before each sixtieth of a second. Long pieces are waited for, as a test may.
template<class F> Pcm record(const char* name,float seconds,F script,bool keep=false){
    if(!keep){if(!ss::load()){std::puts("FAIL  no sounds: run tools/cook_sounds.py");std::exit(1);}}
    Pcm out;
    const auto from=std::chrono::steady_clock::now();
    for(int k=0;k*dt<seconds;k++){
        script(k*dt);
        ss::update(dt);
        const size_t at=out.size();out.resize(at+frame*2);
        ss::mix(&out[at],frame,44100);
        std::this_thread::sleep_for(std::chrono::microseconds(k<30?1500:20));
        if(!std::strcmp(name,"radio"))std::this_thread::sleep_until(from+std::chrono::duration<double>(k*dt));   // the programme goes by the clock
    }
    bool finite=true;for(float x:out)finite&=std::isfinite(x);
    const float top=peak(out);
    if(!finite || top>1.f)CHECK(false,"%s: peak %.2f, finite %d",name,top,int(finite));
    wav(name,out);
    return out;
}
struct Once {std::map<std::string,bool> done;template<class F> void operator()(const std::string& k,F f){if(!done[k]){done[k]=true;f();}}};

/// Enough of a car to drive the voice: as city/sound/test/main.swift.
struct Toy {
    float rpm=820,v=0,clutch=0,load=0;int gear=0;bool shifted=false;
    void step(float gas,float brake,float shiftAt){
        static constexpr float ratio[]={0,178,102,68,50},force[]={0,6,4.2f,2.9f,1.9f};
        shifted=false;
        if(gear==0 && gas>0){gear=1;clutch=0;}
        clutch=std::min(1.f,clutch+dt/(gear==1?.9f:.28f));
        const float wheel=std::max(820.f,v*ratio[gear]);
        rpm+=((gear==0?820:wheel+(1-clutch)*(gas>0?900:0))-rpm)*(1-std::exp(-dt/.07f));
        load+=((clutch>.4f || gear==1?gas:0)-load)*std::min(1.f,dt*14);
        const float drag=.012f*v*v*.06f+(gas<.05f && v>.3f?.55f:.05f);
        v=std::max(0.f,v+dt*(load*force[gear]-drag-brake*7));
        if(gear>0 && gear<4 && rpm>shiftAt && clutch==1 && gas>.2f){gear++;clutch=0;shifted=true;}
        if(gear>1 && rpm<1150){gear--;clutch=.3f;}
        if(v<.4f && gas==0)gear=0;
    }
};
void run(const char* name,bool inside,bool bed){
    Toy toy;Once once;
    record(name,46,[&](float t){
        once("bed",[&]{if(bed){ss::enter("oldtown",.1f);if(inside)ss::muffle("bed",.55f);}});
        once("key",[]{ss::car::start();});
        float gas=0,brake=0,slip=.2f;
        if(t<6){}else if(t<19)gas=std::min(1.f,(t-6)/.4f);else if(t<27)gas=.32f;else if(t<33){}else if(t<36)brake=.35f;else if(t<38.2f){brake=1;slip=2.8f;}else brake=.3f;
        toy.step(gas,brake,t<19?4500:2600);
        if(toy.shifted)ss::car::hit("car_gear");
        if(toy.v<.2f)slip=0;
        if(t>43)once("off",[]{ss::car::stop();});
        ss::car::Now n;n.rpm=toy.rpm;n.throttle=gas;n.load=toy.load;n.speed=toy.v;n.slip=slip;n.brake=brake;n.inside=inside;n.distance=3;
        ss::car::update(dt,n);
    });
}
/// The crash the native engine folded and wrote down, frame for frame: tests/sound/reference.swift.
struct Crash {
    crash::Bones bones[2];
    struct Frame {std::vector<crash::One> cars;std::vector<crash::Broke> broke;};
    std::vector<Frame> frames;
    bool read(const std::string& path){
        std::ifstream f(path);std::string line;
        while(std::getline(f,line)){
            std::istringstream s(line);char k;int i;s>>k;
            if(k=='F'){frames.emplace_back();continue;}
            s>>i;
            if(k=='B'){float span,half;s>>bones[i].total>>bones[i].length>>span>>half;bones[i].shape.rows={0,span};bones[i].shape.half={half};}
            if(k=='C'){
                crash::One c;c.id=i?i:-1;c.own=!i;c.bones=&bones[i];
                s>>c.at.x>>c.at.y>>c.at.z>>c.ahead.x>>c.ahead.y>>c.velocity.x>>c.velocity.y>>c.velocity.z>>c.awake>>c.folded>>c.torn>>c.struck>>c.struckAt.x>>c.struckAt.y>>c.struckAt.z>>c.scraped>>c.steam>>c.leaks;
                frames.back().cars.push_back(c);
            }
            if(k=='X'){int what,side;bool both;s>>what>>side>>both;frames.back().broke.push_back({crash::Broke::What(what),i?i:-1,side,both,false,{}});}
        }
        return frames.size()>60;
    }
};
void crashes(){
    for(int n=0;n<3;n++){
        const char* name=n==0?"crash_seat":n==1?"crash_street":"crash_spoken";
        Crash c;if(!c.read(folder+"/../native/"+name+".txt"))continue;
        const bool inside=n!=1;const At eye=inside?At{0,0,1.2f}:At{7,0,1.6f};
        size_t k=0;Once o;
        const auto p=record(name,7,[&](float t){
            o("s",[&]{din::close();ss::enter("oldtown",.1f);ss::car::running(true);ss::listener(eye,0);});
            if(n==2)ss::hush(t>.55f?.57f:0);
            if(k<c.frames.size()){crash::sounds.cars=c.frames[k].cars;crash::sounds.broke=c.frames[k].broke;k++;}
            din::reports();din::update(dt,{eye.x,eye.y,eye.z},inside,inside?.6f:1);
            ss::car::Now now;now.rain=0;now.inside=inside;now.distance=3;now.scrape=din::rub(-1);ss::car::update(dt,now);});
        std::string told;bool hit=false,other=false;
        for(auto& w:din::takeNews()){static constexpr const char* names[]={"hit","headlight","lamp","windscreen","window","steam","post","other"};told+=std::string(" ")+names[w.kind];hit|=w.kind==crash::News::hit && w.side==0 && w.hard>5;other|=w.kind==crash::News::other;}
        CHECK(hit && other,"%s: peak %.2f; told:%s",name,peak(p),told.c_str());
        if(n==2){float top=0;for(size_t i=size_t(.62f*44100)*2;i<p.size();i++)top=std::max(top,std::abs(p[i]));CHECK(top<.15f,"a crash while somebody speaks stays 17 dB down: peak %.3f",top);}
        din::close();crash::sounds.clear();
    }
}
void scenes(){
    crashes();
    run("run_inside",true,true);run("run_outside",false,true);
    for(int k=0;k<3;k++)record(k==0?"sweep_on":k==1?"sweep_off":"sweep_cabin",44,[&](float t){
        ss::car::running(true);ss::car::Now n;n.rain=0;n.rpm=820*std::pow(5600/820.f,t<22?t/22:2-t/22);n.throttle=n.load=k==1?0:1;n.inside=k==2;n.distance=3;ss::car::update(dt,n);});
    record("roads",48,[&](float t){
        static constexpr struct{int s;float v,slip;} kinds[]={{0,5,.2f},{0,20,.2f},{2,9,.2f},{5,7,.2f},{4,5,.2f},{0,14,3.5f},{3,12,.2f},{7,8,.2f}};
        const auto& k=kinds[std::min(7,int(t/6))];
        ss::car::Now n;n.speed=k.v;n.slip=k.slip;n.surface=k.s;n.rain=0;n.distance=3;ss::car::update(dt,n);});
    const char* hits[]={"car_kerb","car_thump","car_splash","car_crash_light","car_crash_heavy","car_glass","car_horn","car_door_open","car_door_close","car_handbrake","car_indicator_tick","car_indicator_tock","car_gear","car_crunch","car_buckle","car_tear","car_lamp","car_screen","car_debris","car_settle"};
    Once h;
    record("hits",20*2.5f,[&](float t){const int k=int(t/2.5f);if(k<20)h(std::to_string(k),[&]{ss::car::hit(hits[k]);});ss::car::Now n;n.rain=0;n.inside=true;ss::car::update(dt,n);});
    auto others=[](std::vector<ss::traffic::Car> c){ss::listener({0,0,1.6f},0);ss::traffic::update(dt,c);};
    record("passing",30,[&](float t){
        std::vector<ss::traffic::Car> c;
        if(t<9)c.push_back({7,{-60+14*t,4,.6f},14,false});
        if(t>9 && t<18)c.push_back({8,{60-14*(t-9),6,.6f},14,false});
        if(t>18 && t<23)c.push_back({9,{0,-7,1},0,true});
        if(t>23)for(int i=0;i<6;i++)c.push_back({20+i,{i*11-70+13*(t-23),i%2?-5.f:3.f,.6f},13,false});
        others(c);});
    const char* zones[]={"night_quay","oldtown","night_market","industrial","gardens","night_hill","lobby","stairs"};
    Once z;
    record("districts",64,[&](float t){const int k=std::min(7,int(t/8));z(std::to_string(k),[&]{ss::enter(zones[k],.6f);});});
    const char* loops[]={"loop_downpipe","loop_gutter","loop_generator","loop_lighthouse","loop_diner","loop_bar_door","loop_neon","loop_projector","loop_rain_door"};
    Once l;
    record("things",36,[&](float t){const int k=std::min(8,int(t/4));l(std::to_string(k),[&]{if(k)ss::stop("l"+std::to_string(k-1),.1f);ss::emit("l"+std::to_string(k),loops[k],{0,3,0});});});
    // The same three things in a place with a tail, close and far.
    Once e;
    record("tails",40,[&](float t){
        static constexpr const char* where[]={"lobby","stairs","night_station","industrial","oldtown"};
        const int k=std::min(4,int(t/8));
        e("z"+std::to_string(k),[&]{ss::enter(where[k],.1f);ss::muffle("bed",1);});
        const int j=int(std::fmod(t,8)/2);
        if(j)e("k"+std::to_string(k*8+j),[&]{const At at{0,j*4.f,0};ss::play("knock_bin",&at);});});
    const char* strikes[]={"post_hit","post_fall","post_iron","car_crash_heavy","car_crunch","car_buckle","car_tear","car_lamp","car_screen","car_debris","car_settle"};
    Once k;
    record("strikes",35.5f,[&](float t){
        const int n=int(t/2.5f);
        if(n<11)k(std::to_string(n),[&]{const At at{0,6,0};ss::play(strikes[n],&at);});
        if(t>27.5f)k("jet",[]{ss::emit("jet","loop_jet",{0,6,0});});
        if(t>31.5f)k("hiss",[]{ss::stop("jet",.1f);ss::emit("hiss","car_hiss",{0,6,0});});});
    record("score",40,[&](float t){
        static Once s;
        s("a",[]{ss::stems::play({"score_drive_floor","score_drive_calm","score_drive_pressed","score_drive_broken"});ss::stems::blend({1,0,0,0},1);});
        if(t>10)s("b",[]{ss::stems::blend({1,1,0,0},2);});
        if(t>20)s("c",[]{ss::stems::blend({1,0,1,0},2);});
        if(t>30)s("d",[]{ss::stems::blend({.7f,0,0,1},2);});});
    record("radio",12,[&](float t){ss::radio::tune(t<6?0:1);ss::radio::update(dt,1,0,-40,-20,false);});
}

float hum(const Pcm& p,double a,double b,float f){     // power at one pitch
    double c=0,s=0;size_t n=0;
    for(size_t i=size_t(a*44100);i<size_t(b*44100);i++,n++){const double w=2*3.14159265358979*f*i/44100;const float x=p[2*i]+p[2*i+1];c+=x*std::cos(w);s+=x*std::sin(w);}
    return float((c*c+s*s)/(double(n)*n));
}
void checks(){
    {   // nothing asked for, nothing heard
        const auto p=record("silence",1,[](float){});
        CHECK(peak(p)==0,"silence: peak %g",peak(p));
    }
    {   // the side a thing is on, both ways of listening
        for(int way=0;way<2;way++){
            Once o;
            const auto p=record(way?"sides_speaker":"sides_head",6,[&](float t){
                o("s",[&]{ss::speakers(way);ss::emit("x","loop_gutter",{-4,0,0});});
                if(t>2)ss::emit("x","loop_gutter",{0,4,0});
                if(t>4)ss::emit("x","loop_gutter",{4,0,0});});
            const float a=level(p,.5,1.9,0)-level(p,.5,1.9,1),b=level(p,2.5,3.9,0)-level(p,2.5,3.9,1),c=level(p,4.5,5.9,0)-level(p,4.5,5.9,1);
            CHECK(a>5 && std::abs(b)<1.2f && c<-5,"%s: left %+.1f dB, ahead %+.1f, right %+.1f",way?"speakers":"headphones",a,b,c);
        }
        Once o;
        const auto p=record("turned",3,[&](float){o("s",[]{ss::emit("x","loop_gutter",{0,4,0});});ss::listener({0,0,0},1.5708f);});
        const float d=level(p,1,2.9,0)-level(p,1,2.9,1);
        CHECK(d>5,"facing east, a thing to the north is on the left: %+.1f dB",d);
    }
    {   // near and far
        Once o;
        const auto p=record("distance",9,[&](float t){o("s",[]{ss::emit("x","loop_generator",{0,4,0});});if(t>3)ss::emit("x","loop_generator",{0,8,0});if(t>6)ss::emit("x","loop_generator",{0,16,0});});
        const float a=level(p,1,2.9),b=level(p,4,5.9),c=level(p,7,8.9);
        CHECK(std::abs(a-b-6)<1.5f && std::abs(b-c-6)<1.5f,"twice as far is %.1f and %.1f dB less",a-b,b-c);
    }
    {   // a shut door
        Once o;
        const auto p=record("muffled",6,[&](float t){o("s",[]{ss::emit("x","loop_rain_door",{0,2,0});});if(t>2)ss::muffle("x",.8f);});
        CHECK(level(p,.5,1.9)-level(p,3,5.9)>10,"behind a door: %.1f dB less",level(p,.5,1.9)-level(p,3,5.9));
    }
    {   // the world steps back for a voice, and comes forward again
        for(float h:{.47f,.57f}){
            Once o;
            const auto p=record("hush",10,[&](float t){o("s",[]{ss::enter("night_market",.05f);});ss::hush(t>4 && t<6?h:0);});
            // Against the same moments with nobody speaking.
            const float before=level(p,2,4),during=level(p,4.6,6),want=20*std::log10((1-h)*(1-h)),after=level(p,7.5,10);
            double down=0,up=0;
            for(double t=4;t<4.6;t+=.02)if(level(p,t,t+.06)-before<want+1.5f){down=t-4;break;}
            for(double t=6;t<8;t+=.02)if(level(p,t,t+.06)-before>-1.5f){up=t-6;break;}
            CHECK(std::abs(during-before-want)<2 && std::abs(after-before)<2 && down<.4 && up>.5 && up<1.4,"hush %.2f: %.1f dB (wants %.1f), down in %.2f s, up in %.2f s",h,during-before,want,down,up);
        }
    }
    {   // the switch
        Once o;
        const auto p=record("switch",5,[&](float t){o("s",[]{ss::enter("oldtown",.05f);});ss::setOn(t<2 || t>3);});
        CHECK(power(p,2.3,2.95)==0 && level(p,3.5,5)>-60 && corner(p,1.9,2.4)<=corner(p,.5,1.9),"switched off is silence, and it comes back (%.1f dB; corner %.3f, %.3f before)",level(p,3.5,5),corner(p,1.9,2.4),corner(p,.5,1.9));
    }
    {   // a car that goes by drops in pitch: the pace that is asked for, either side of the nearest point
        float nearing=0,leaving=0;
        ss::load();
        for(int k=0;k<520;k++){
            const float t=k*dt;
            ss::listener({0,0,1.6f},0);
            std::vector<ss::traffic::Car> c{{7,{-60+14*t,4,.6f},14,false}};
            ss::traffic::update(dt,c);
            if(k==200)nearing=ss::desk->aim.pass[0].pace;
            if(k==320)leaving=ss::desk->aim.pass[0].pace;
        }
        const float want=((343.f/(343-14))/(343.f/(343+14)));
        CHECK(std::abs(nearing/leaving-want)<.01f,"a car at 14 m/s: pitch falls by %.3f (wants %.3f)",nearing/leaving,want);
        const auto p=record("pass_side",8.6f,[&](float t){ss::listener({0,0,1.6f},0);std::vector<ss::traffic::Car> c{{7,{-60+14*t,4,.6f},14,false}};ss::traffic::update(dt,c);});
        const float l=level(p,2.8,3.8,0)-level(p,2.8,3.8,1),r=level(p,4.8,5.8,0)-level(p,4.8,5.8,1);
        CHECK(l>3 && r<-3,"it comes from the left (%+.1f dB) and goes to the right (%+.1f)",l,r);
    }
    {   // the engine's note follows the crank: a four-cylinder fires twice a turn
        for(float rpm:{1500.f,3000.f}){
            const auto p=record("crank",4,[&](float){ss::car::running(true);ss::car::Now n;n.rpm=rpm;n.throttle=n.load=1;n.distance=3;ss::car::update(dt,n);});
            const float f=rpm/30,on=hum(p,1,3.9,f),off=std::max(hum(p,1,3.9,f*.93f),hum(p,1,3.9,f*1.07f));
            CHECK(on>8*off,"%.0f rpm: %.0f Hz stands %.1f dB over its neighbours",rpm,f,db(on/off));
        }
    }
    {   // loop seams: the corner at the join is no sharper than anywhere else in the piece
        float worst=0;const char* which="";
        for(auto& s:ss::book){
            if(!s.second.loop || s.second.stream || s.second.takes.empty())continue;
            const auto& t=ss::takes[s.second.takes[0]];
            ss::Reader r;r.open(t);
            float a=0,b=0,inside=0,seam=0;
            for(int i=0;i<t.frames+64;i++){const float x=r.next(),c=std::abs(x-2*b+a);a=b;b=x;if(i<2)continue;if(i>=t.frames-2 && i<t.frames+4)seam=std::max(seam,c);else inside=std::max(inside,c);}
            if(seam/std::max(inside,1e-4f)>worst){worst=seam/std::max(inside,1e-4f);which=s.first.c_str();}
        }
        CHECK(worst<=1,"short loops: worst seam is %.2f of the sharpest corner in its own loop (%s)",worst,which);
        worst=0;
        for(auto& s:ss::book)if(s.second.loop && s.second.stream){
            auto l=ss::fetch(s.first);
            if(!l){CHECK(false,"%s is missing",s.first.c_str());continue;}
            for(int side=0;side<l->wide;side++){
                ss::Reader r;r.open(*l,side,l->frames-44100);
                float a=0,b=0,inside=0,seam=0;
                for(int i=0;i<88200;i++){const float x=r.next(),c=std::abs(x-2*b+a);a=b;b=x;if(i<2)continue;if(i>=44098 && i<44104)seam=std::max(seam,c);else inside=std::max(inside,c);}
                if(seam/inside>worst){worst=seam/inside;which=s.first.c_str();}
            }
        }
        CHECK(worst<=1,"long loops: worst seam %.2f (%s)",worst,which);
    }
    {   // the worst moment: flat out, along a wall, and everything breaks at once, in a crowd of thirty
        Once o;
        const auto p=record("worst",8,[&](float t){
            o("s",[]{ss::car::running(true);ss::enter("night_market",.05f);});
            ss::car::Now n;n.scrape=12;n.horn=t>2;n.rpm=5800;n.throttle=n.load=1;n.speed=25;n.slip=4;n.surface=2;n.inside=true;
            if(t>3)o("bang",[]{for(auto* s:{"car_crash_heavy","car_crash_light","car_glass","car_kerb","car_thump","car_splash"})ss::car::hit(s);
                for(int i=0;i<40;i++){const At at{i%5-2.f,2,0};ss::play("knock_bin",&at);}});
            ss::car::update(dt,n);
            std::vector<ss::traffic::Car> c;for(int i=0;i<4;i++)c.push_back({i,{3,float(i),0},15,false});
            ss::traffic::update(dt,c,1,true);});
        CHECK(peak(p)<=.709f && peak(p)>.5f,"everything at once: peak %.3f, three decibels of room",peak(p));
    }
    {   // stealing: far more than there is room for, and the loops keep their places
        ss::load();ss::listener({0,0,0},0);
        for(int i=0;i<10;i++)ss::emit("loop"+std::to_string(i),"loop_neon",{float(i),1,0});
        int most=0;Pcm b(frame*2);
        for(int k=0;k<200;k++){const At at{1,1,0};ss::play("knock_cone",&at);ss::update(dt);ss::mix(b.data(),frame,44100);most=std::max(most,ss::busy());}
        int kept=0;for(int i=0;i<10;i++)kept+=ss::named("loop"+std::to_string(i))!=nullptr;
        CHECK(most<=24 && kept==10,"two hundred knocks: never more than %d voices, %d of 10 loops kept",most,kept);
    }
    {   // the end of the story
        Once o;
        const auto p=record("ending",22,[&](float t){
            o("s",[]{ss::enter("night_hill",.05f);});
            if(t>3)o("q",[]{ss::silence(true);});
            if(t>6)o("t",[]{ss::music("score_title",.9f);});
            if(t>17)o("e",[]{ss::music("score_end",.1f);});});
        CHECK(level(p,4,5.9)<-90 && level(p,8,12)>-50 && level(p,19.5,22)>-50,"the world stops (%.0f dB), the title plays (%.1f), and the end begins (%.1f)",level(p,4,5.9),level(p,8,12),level(p,19.5,22));
    }
    {   // the radio: where the clock says, through static between the stations
        Once o;
        const auto p=record("tuning",8,[&](float t){ss::radio::tune(t<4?0:t<7?1:-1);ss::radio::update(dt,1,0,-40,-20,false);
            if(t>3)o("w",[]{const double at=ss::radioAt/44100.,now=std::fmod(ss::clockNow()-ss::desk->began,685.418);CHECK(std::abs(at-now)<3,"the programme is at %.2f s and its clock says %.2f",at,now);});});
        CHECK(level(p,1,4)>-60 && level(p,7.4,8)<-90,"it plays (%.1f dB) and is switched off (%.0f)",level(p,1,4),level(p,7.4,8));
        std::string first;for(auto& l:ss::dial[0].lines){first=l.text;break;}
        CHECK(ss::dial.size()==2 && ss::dial[0].lines.size()==59 && !first.empty(),"two stations, %zu lines on the first",ss::dial[0].lines.size());
    }
    {   // another rate comes out at the same level and pitch
        float at[2];
        for(int k=0;k<2;k++){
            ss::load();const int rate=k?48000:44100;Pcm p;
            for(int i=0;i<180;i++){ss::car::running(true);ss::car::Now n;n.rpm=3000;n.throttle=n.load=1;ss::car::update(1/60.f,n);ss::update(1/60.f);const size_t a=p.size();p.resize(a+rate/60*2);ss::mix(&p[a],rate/60,rate);}
            double e=0;for(size_t i=p.size()/2;i<p.size();i++)e+=p[i]*p[i];
            at[k]=db(e/(p.size()/2));
        }
        CHECK(std::abs(at[0]-at[1])<.5f,"44.1 kHz %.2f dB, 48 kHz %.2f dB",at[0],at[1]);
    }
    {   // the device pulling on a thread of its own while the game changes everything (for the thread sanitizer)
        ss::load();
        std::atomic<bool> stop{false};std::atomic<int> bad{0};
        std::thread device([&]{Pcm b(1024);while(!stop){ss::mix(b.data(),512,48000);for(float x:b)if(!(std::abs(x)<=1))bad++;std::this_thread::sleep_for(std::chrono::microseconds(300));}});
        const char* zones[]={"lobby","oldtown","night_market","stairs","night_hill"};
        for(int k=0;k<900;k++){
            if(k%9==0)ss::enter(zones[k/9%5],.05f);
            if(k%40==0)ss::music(k%80?"score_car":"score_booth",.05f);
            if(k%60==0)ss::stems::play({"score_stairs_1","score_stairs_2","score_stairs_3"});
            if(k%30==0)ss::radio::tune(k/30%3-1);
            if(k%200>150)ss::rest(true);else ss::rest(false);
            ss::stems::blend({1,1,1},.1f);ss::radio::update(.03f,1,0,0,0,false);
            const At at{1,1,0};ss::play("knock_cone",&at);ss::hush(k%50<20?.5f:0);
            ss::car::hit("car_thump");ss::update(.03f);
            std::this_thread::sleep_for(std::chrono::microseconds(500));
        }
        ss::rest(false);
        for(int k=0;k<40;k++){ss::update(.03f);std::this_thread::sleep_for(std::chrono::milliseconds(2));}
        const size_t waiting=ss::desk->graves.size();
        stop=true;device.join();
        CHECK(!bad && waiting==0,"nine hundred changes under a running device: %d bad samples, %zu pieces never let go",bad.load(),waiting);
    }
    {   // what it costs
        ss::load();ss::listener({0,0,0},0);ss::enter("lobby",.1f);
        ss::stems::play({"score_drive_floor","score_drive_calm","score_drive_pressed","score_drive_broken"});ss::stems::blend({1,1,1,1},.1f);
        for(int i=0;i<24;i++)ss::emit("l"+std::to_string(i),i%2?"loop_neon":"loop_gutter",{float(i%7)-3,2,0});
        Pcm b(1024);std::vector<double> took;
        for(int k=0;k<2000;k++){
            for(int i=0;i<6;i++)if(k%80==i)ss::play("paper");
            ss::car::running(true);ss::car::Now n;n.rpm=3000;n.load=1;n.speed=20;n.slip=3;n.inside=true;n.surface=2;n.horn=true;ss::car::update(1/90.f,n);
            std::vector<ss::traffic::Car> c;for(int i=0;i<4;i++)c.push_back({i,{3,float(i),0},15,false});
            ss::traffic::update(1/90.f,c);ss::radio::tune(0);ss::radio::update(1/90.f,1,0,0,0,false);
            ss::update(1/90.f);
            if(k<40)std::this_thread::sleep_for(std::chrono::milliseconds(3));
            const auto a=std::chrono::steady_clock::now();
            ss::mix(b.data(),512,48000);
            if(k>200)took.push_back(std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-a).count());
        }
        std::sort(took.begin(),took.end());double sum=0;for(double t:took)sum+=t;
        CHECK(slow || took[took.size()*99/100]<1,"512 frames with %d voices, the car, four others, four stems, a bed and the radio: %.3f ms on average, %.3f at the 99th, %.3f at worst",ss::busy(),sum/took.size(),took[took.size()*99/100],took.back());
    }
}
}
int main(int argc,char** argv){
    if(argc>2 && !std::strcmp(argv[1],"--write")){folder=argv[2];scenes();}
    checks();
    ss::release();
    std::printf(faults?"%d faults\n":"All sound checks passed.\n",faults);
    return faults!=0;
}
