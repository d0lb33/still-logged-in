// As tests/city/boarding/main.swift, through our own Boarding, Seating and Companion.
#include "companion.hpp"
#include "seating.hpp"
#include <cstdint>
#include <cstdio>
#include <string>
using namespace space;
struct Dice {
    std::uint64_t s;
    float roll() { s=(s*1103515245+12345)&0x7fffffff; return float(s>>8)/float(1<<23); }
    float roll(float a,float b) { return a+(b-a)*roll(); }
};
static Dice dice{1984},place{7};
struct Box { V2 at,half; };
static std::vector<Box> walls;
static Clear clear(V2 p) {
    Clear best{5,{0,1}};
    for (const auto& b : walls) {
        const V2 d=p-b.at;
        const float x=std::abs(d.x)-b.half.x,y=std::abs(d.y)-b.half.y,sx=d.x<0?-1:1,sy=d.y<0?-1:1;
        float l; V2 n;
        if (x>0 && y>0) { l=std::sqrt(x*x+y*y); n={sx*x/l,sy*y/l}; }
        else if (x>y) { l=std::max(0.f,x); n={sx,0}; }
        else { l=std::max(0.f,y); n={0,sy}; }
        if (l<best.distance) best={l,n};
    }
    return best;
}
static float height(V2 p) { return .05f*p.x+.02f*p.y+(p.x>1?.12f:0); }
using List=std::vector<float>;
static List& operator<<(List& o,float v) { o.push_back(v); return o; }
static List& operator<<(List& o,V3 p) { return o<<p.x<<p.y<<p.z; }
static List& operator<<(List& o,const body::Pose& p) {
    o<<p.bend;
    if (p.look) o<<p.look->x<<p.look->y; else o<<9<<9;
    if (p.eyes) o<<p.eyes->at<<p.eyes->w; else o<<9;
    if (p.knees) o<<*p.knees; else o<<9;
    o<<(p.rooted?1:0);
    for (const auto& h : p.hands) if (h) { o<<h->at<<h->fingers<<h->back<<h->shut<<h->w; if (h->elbow) o<<*h->elbow; else o<<9; } else o<<9;
    for (const auto& h : p.steps) if (h) o<<h->ankle<<h->yaw<<h->w<<h->tilt; else o<<9;
    return o;
}
static void show(const std::string& s,const List& v) {
    std::printf("%s ",s.c_str());
    for (size_t i=0;i<v.size();i++) std::printf("%s%.4f",i?" ":"",v[i]);
    std::printf("\n");
}
static std::string yes(bool b) { return b?"true":"false"; }
int main() {
    constexpr float dt=1/30.f;
    using std::to_string;
    for (int run=0;run<60;run++) {
        const float yaw=place.roll(-3,3);
        V2 at; at.x=place.roll(-6,6); at.y=place.roll(-6,6);
        const Quat q=Quat::about(-yaw,{0,0,1})*Quat::about(.03f,{0,1,0});
        const Frame f(q,{}),car{-f.x,-f.y,f.z,{at,height(at)}};
        walls.clear();
        for (int i=0;i<run%6;i++) {
            Box b;
            b.at.x=place.roll(-14,14); b.at.y=place.roll(-14,14); b.half.x=place.roll(.2f,2.5f); b.half.y=place.roll(.2f,2.5f);
            if (gap(b.at,at)>5.5f) walls.push_back(b);
        }
        Seating s;
        V2 p; p.x=place.roll(-7,7); p.y=place.roll(-7,7);
        float front=place.roll(-3,3);
        int n=0;
        s.goIn(p,front);
        while (s.nearing && n<200) {
            s.near(dt,car,p,front,clear); ++n;
            show("near "+to_string(run)+" "+to_string(n)+" "+yes(s.nearing)+" "+yes(s.on),{p.x,p.y,front});
        }
        for (int way=0;way<2;way++) {
            if (way==1) {
                const auto q=s.goOut(car,[](V2 p) { return clear(p).distance; });
                show("out "+to_string(run)+" "+yes(s.on),q?List{q->x,q->y}:List{9});
            }
            for (int i=0;i<=20;i++) {
                const float b=float(i)/20;
                show("seat "+to_string(run)+" "+to_string(way)+" "+to_string(i)+" "+yes(s.into),{s.door(b),s.opens(),s.shuts(),s.loose(),s.held(b),s.seconds()});
                if (auto q=s.body(b,car,3,height)) { List o; o<<q->folk.at<<q->folk.yaw<<q->head<<q->pose; show("body",o); }
                if (auto e=s.eye(b,car,height,{{p,1.6f},front,-.1f},{{at,1.2f},yaw,.05f})) { List o; o<<e->at<<e->yaw<<e->pitch; show("eye",o); }
            }
            s.end();
        }
        body::samReady=true;
        Companion c;
        c.dice=[](float a,float b) { return dice.roll(a,b); };
        c.onSound=[](const char* n,V3 at) { List o; o<<at; show(std::string("sound ")+n,o); };
        V3 from; from.x=at.x+place.roll(-14,14); from.y=at.y+place.roll(-14,14);
        c.wait(from,place.roll(-3,3));
        V2 j; j.x=place.roll(-12,12); j.y=place.roll(-12,12);
        bool driving=false;
        int sat=0,away=0;
        if (run%5==4) c.follow();
        for (int f=0;f<1500;f++) {
            if (f==40) c.goToCar();
            if (f==300) c.getIn();
            if (f==700 && run%7==6) c.getOut(true,false);
            if (c.state()==Companion::State::seated && ++sat==30) {
                if (run%2==0) c.trail({at+V2{6,0},at+V2{9,9}});
                c.getOut(run%3==0,true);
            }
            if (c.state()==Companion::State::leaving && ++away==60) c.shut();
            if (f>280) driving=true;
            const V2 d=at-j;
            const float l=len(d);
            if (l>2.2f && !driving && (f<80 || f>130)) j+=d/l*1.6f*dt;
            c.step(dt,{car,driving?at:j,{j,1.6f},float(f)*dt,driving,clear,height});
            if (f%5==0) {
                List o{c.at().x,c.at().y,c.yaw(),c.doorOpen()};
                const auto& b=body::sam;
                if (b.there) o<<b.folk.at<<b.folk.walked<<b.folk.still<<b.folk.time;
                if (b.posed) o<<b.pose;
                show("sam "+to_string(run)+" "+to_string(f)+" "+Companion::name(c.state())+" "+yes(c.done()),o);
            }
        }
    }
}
