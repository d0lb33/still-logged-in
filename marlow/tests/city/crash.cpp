// Crashes without pictures: how far, how hard, how much is left, and what it
// costs. The counterpart of game3d/Bench/crash.swift, line for line, so that
// tools/parity-crash.sh can hold the two side by side.
#include "../../src/ours.hpp"
#include "../../src/motor.hpp"
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <string>
using namespace space;
using crash::Crush;
using crash::Smash;
namespace {
struct Stage:Floor {
    struct Wall {V2 at,half;};
    std::vector<Wall> walls;
    float height(V2) const override {return 0;}
    V3 normal(V2) const override {return {0,0,1};}
    int surface(V2) const override {return 0;}
    Clear clear(V2 p) const override {
        float best=5;
        V2 away;
        for(auto& w:walls) {
            const V2 l=p-w.at,q{std::abs(l.x)-w.half.x,std::abs(l.y)-w.half.y};
            if(q.x<=0 && q.y<=0)return {0,q.x>q.y?V2{l.x<0?-1.f:1.f,0}:V2{0,l.y<0?-1.f:1.f}};
            const V2 o{std::max(q.x,0.f),std::max(q.y,0.f)};
            const float r=len(o);
            if(r<best){best=r;away=V2{l.x<0?-o.x:o.x,l.y<0?-o.y:o.y}/r;}
        }
        return {best,away};
    }
};
double now() {return std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now().time_since_epoch()).count();}
constexpr float mph=.44704f;
int wrong=0;
struct Other {V2 at;float yaw;};
Smash::Post post(V2 at,float r,float high,float hold,float way) {Smash::Post p;p.at=at;p.r=r;p.high=high;p.hold=hold;p.way=way;return p;}

void run(const char* name,float v,const Stage& s,std::vector<Smash::Post> posts={},float yaw=0,const Other* other=nullptr) {
    motor::Car car;
    car.put({0,0,0},yaw);
    Smash smash;
    Crush m(crash::halden());
    car.metal=&m;car.smash=&smash;smash.cars={&m};smash.posts=posts;
    std::unique_ptr<Crush> o;
    if(other) {
        o.reset(new Crush(crash::halden()));
        const Quat q=Quat::about(pi-other->yaw,{0,0,1});
        smash.cars.push_back(o.get());
        o->wake(V3(other->at,0)+q.act(crash::halden().shape.middle),q,{},{});
    }
    for(int i=0;i<60;i++)car.step(1/60.f,s);
    const V3 f(std::sin(yaw),std::cos(yaw),0);
    car.launch(f*(v*mph));
    const float before=.5f*car.spec.mass*len2(car.velocity);
    float t=0,hit=-1,stop=0,peak=0,bounce=0,most=0,least=before,made=0;
    V3 from;
    double cost=0,worst=0;
    int frames=0;
    std::vector<float> window;
    while(t<4) {
        const V3 u=car.velocity;
        const double c0=now();
        if(o)o->push({0,0,-9.81f/240},{});
        car.step(1/240.f,s);
        const double c1=now();
        t+=1/240.f;
        if(m.awake){cost+=c1-c0;worst=std::max(worst,c1-c0);frames++;if(hit<0){hit=t;from=car.position();}}
        if(hit<0)continue;
        float have=m.awake?0:.5f*car.spec.mass*len2(car.velocity);
        for(auto* c:smash.cars)have+=c->folded+(c->awake?c->energy()+c->stored():0);
        if(m.awake){made=std::max(made,have-least);least=std::min(least,have);}
        window.push_back(dot(car.velocity-u,f)*240/9.81f);
        if(window.size()>5)window.erase(window.begin());
        float sum=0;for(float w:window)sum+=w;
        peak=std::max(peak,-sum/float(window.size()));
        if(stop==0 && dot(car.velocity,f)<=.05f)stop=t-hit;
        bounce=std::min(bounce,dot(car.velocity,f));
        most=std::max(most,dot(car.position()-from,f));
        if(!m.awake && t-hit>.6f)break;
    }
    const auto& b=m.bones;
    float front=0,far=0,core=0;
    std::vector<float> all;
    for(int i=0;i<15;i++)front+=m.rest[i].y-b.at[i].y;
    for(int i=0;i<m.n;i++){all.push_back(gap(m.rest[i].xyz(),b.at[i]));far=std::max(far,all.back());}
    for(int i:b.core)core=std::max(core,all[i]);
    const float v1=len(car.velocity);
    bool down=false;for(auto& p:smash.posts)down|=p.broken;
    std::printf("%-26s%4.0f mph  crush %5.1f cm mean %5.1f most  cabin %4.1f  travel %6.1f cm  stops in %4.0f ms  peak %5.1f g  back %4.1f m/s  left %4.0f%%  folded %5.0f kJ of %5.0f  torn %d  %.3f ms a tick (most %.3f)%s",
        name,v,front/15*100,far*100,core*100,most*100,stop*1000,peak,-bounce,100*.5f*car.spec.mass*v1*v1/before,m.folded/1000,before/1000,m.torn,cost/std::max(frames,1),worst,m.fine()?"":"  BROKEN");
    if(made>before*.03f)std::printf("  MADE %.0f kJ",made/1000);
    std::printf("%s\n",down?"  post down":"");
    // A knock in town is a dent; from thirty on the nose folds. Both are wanted.
    const float deep=front/15*100,screen=peak/(m.tough*m.tough)/26;
    if(v<=20 && (deep>13 || screen>1)){wrong++;std::printf("   BAD  that is more than a dent: %.1f cm, windscreen %.2f\n",deep,screen);}
    if(std::string(name)=="wall, straight" && ((v==30 && deep<45) || (v==45 && deep<60))){wrong++;std::printf("   BAD  that should fold more\n");}
    if(!o)return;
    auto flank=[&](int j,int k){const int i=(j*3+k)*5;return std::max(std::abs(o->rest[i].x-b.at[i].x),std::abs(o->rest[i+4].x-b.at[i+4].x))*100;};
    std::printf("%-26sdoors %.1f and %.1f cm, pillar %.1f, sill %.1f\n","",flank(6,1),flank(8,1),flank(7,1),flank(7,0));
    float in=0;for(int i=0;i<o->n;i++)in=std::max(in,gap(o->rest[i].xyz(),b.at[i]));
    std::printf("%-26spushed in %.1f cm, folded %.0f kJ, moves at %.1f m/s, torn %d\n","   the other",in*100,o->folded/1000,len(o->velocity),o->torn);
}

// Anything at any speed at any angle: does it hold together? The same thousand as over there.
int any() {
    uint64_t seed=7;
    auto f=[&](float a,float b){seed=seed*6364136223846793005ull+1442695040888963407ull;return a+(b-a)*float(seed>>40)/float(1<<24);};
    int up=0,bad=0,through=0,woke=0;
    float fast=0,worst=0,low=0,moved=0;
    double longest=0;
    for(int n=0;n<1000;n++) {
        Stage s;
        {const float x=f(-12,12),w=f(.3f,12);s.walls={{{x,20},{w,8}},{{-30,0},{10,60}},{{30,0},{10,60}}};}
        motor::Car car;
        {const float x=f(-2,2),y=f(-1,1);car.put({x,0,0},y);}
        const float v=f(3,60);
        float top=v;
        Smash smash;
        std::vector<std::unique_ptr<Crush>> metals;
        metals.emplace_back(new Crush(crash::halden()));
        car.metal=metals[0].get();car.smash=&smash;smash.cars={car.metal};
        for(int k=int(f(0,3));k-->0;) {
            metals.emplace_back(new Crush(crash::halden()));
            Crush& o=*metals.back();
            const float a=f(0,6.28f),x=f(-6,6),y=f(6,14);
            const Quat q=Quat::about(a,{0,0,1});
            const float ux=f(-20,20),uy=f(-20,20),w=f(-3,3);
            o.stand(V3(x,y,0)+q.act(crash::halden().shape.middle),q,{ux,uy,0},{0,0,w});
            smash.cars.push_back(&o);top=std::max(top,len(o.velocity));
        }
        for(int k=int(f(0,5));k-->0;){const float x=f(-5,5),y=f(5,12),r=f(.04f,.2f),h=f(5000,400000);smash.posts.push_back(post({x,y},r,4,h,.3f));}
        for(int k=0;k<20;k++)car.step(1/60.f,s);
        const float yaw=car.yaw();
        car.launch(V3(std::sin(yaw),std::cos(yaw),0)*v,f(-4,4));
        for(int k=0;k<240;k++) {
            const double c0=now();
            for(int j=0;j<(k%7==0?6:1);j++) {
                for(size_t i=1;i<smash.cars.size();i++)if(smash.cars[i]->awake)smash.cars[i]->push({0,0,-9.81f/60},{});
                car.step(1/60.f,s);
            }
            longest=std::max(longest,now()-c0);
        }
        if(car.metal->version>0)woke++;
        for(auto* c:smash.cars) {
            up+=c->awake;
            fast=std::max(fast,len(c->velocity)-top);
            if(!c->fine() && !(len(c->place)>150)){bad++;std::printf("run %d speed %.1f not sound\n",n,v);}
            for(int i=0;i<c->n;i++) {
                const float d=gap(c->rest[i].xyz(),c->bones.at[i]);
                worst=std::max(worst,std::isfinite(d)?d:1e9f);
                if(!(d<=3)){bad++;std::printf("run %d speed %.1f joint %d moved %f\n",n,v,i,d);break;}
            }
            for(int i:c->bones.core)moved=std::max(moved,gap(c->rest[i].xyz(),c->bones.at[i]));
        }
        low=std::min(low,car.position().z);
        if(s.clear(car.position().plan()).distance==0)through++;
        if(car.rescues>0){bad++;std::printf("run %d rescued\n",n);}
    }
    std::printf("1000 crashes, %d of them hard: %d bad; a joint moved %.4f m at most, the cabin %.4f m; lowest %.4f m; inside a wall %d; longest frame %.2f ms; still folding after 5 s %d; gained at most %.2f m/s\n",woke,bad,worst,moved,low,through,longest,up,fast);
    return bad;
}
}
int main() {
    if(const char* only=std::getenv("ONLY"))if(std::string(only)=="any")return any()?1:0;
    const auto& b=crash::halden();
    V3 c,I;
    for(size_t i=0;i<b.at.size();i++) {
        c+=b.at[i]*b.mass[i];
        const V3 r=b.at[i]-b.shape.middle;
        I+=V3(r.y*r.y+r.z*r.z,r.x*r.x+r.z*r.z,r.x*r.x+r.y*r.y)*b.mass[i];
    }
    c=c/b.total;
    std::printf("%zu joints %zu bars %zu cells %.3f kg; balance %.4f %.4f %.4f\n",b.at.size(),b.beams.size(),b.cells.size(),b.total,c.x,c.y,c.z);
    std::printf("turning weight %.1f %.1f %.1f lightest joint %.3f kg, heaviest %.3f\n",I.x,I.y,I.z,*std::min_element(b.mass.begin(),b.mass.end()),*std::max_element(b.mass.begin(),b.mass.end()));
    Stage wall,half,free;
    wall.walls={{{0,20},{20,10}}};half.walls={{{-10,20},{10,10}}};
    const Other side{{0,10},pi/2},tail{{.3f,10},0},nose{{.7f,10},pi};
    for(float v:{5.f,10.f,20.f,30.f,45.f,60.f})run("wall, straight",v,wall);
    for(float v:{20.f,30.f,45.f,60.f})run("wall, half the nose",v,half);
    for(float v:{20.f,30.f,45.f,60.f})run("wall, 30 degrees",v,wall,{},pi/6);
    for(float v:{10.f,20.f,30.f,45.f,60.f})run("post that holds",v,free,{post({.1f,10},.11f,4,1e9f,1)});
    for(float v:{10.f,20.f,30.f,45.f,60.f})run("street lamp",v,free,{post({.1f,10},.11f,4,70000,.25f)});
    for(float v:{20.f,30.f,45.f,60.f})run("into a side",v,free,{},0,&side);
    for(float v:{20.f,30.f,45.f,60.f})run("into a tail",v,free,{},0,&tail);
    for(float v:{20.f,30.f,45.f,60.f})run("nose to nose, half",v,free,{},0,&nose);
    if(wrong)std::printf("%d bad\n",wrong);else std::puts("all good");
    return wrong!=0;
}
