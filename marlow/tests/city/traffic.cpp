// Our traffic with the script of tests/city/traffic/main.swift.
#include "drive.hpp"
#include "traffic.hpp"
#include <algorithm>
#include <cstdio>
#include <cstdlib>
using namespace space;
namespace {
void put(std::initializer_list<float> v) {for(float x:v)std::printf(" %.4f",x);std::puts("");}
const char* yes(bool b) {return b?"true":"false";}
}
int main(int n,char** v) {
    if(n<3)return 1;
    const int seconds=std::atoi(v[1]);
    CityGround ground;
    if(!ground.load())return 1;
    Plan plan;plan.load();
    traffic::City t;
    t.make(plan,ground,uint64_t(std::atoi(v[2])));
    for(auto& w:t.roads.ways) {
        const auto &a=t.roads.spot[w.first],&b=t.roads.spot[w.first+w.count-1],&m=t.roads.spot[w.first+w.count/2];
        std::printf("way %d %d %d %d %s %d %zu %zu %zu",w.id,int(w.turn),w.road,w.node,yes(w.traffic),w.count,w.next.size(),w.over.size(),w.cross.size());
        put({w.length,w.time,w.off,a.x,a.y,a.z,a.w,m.x,m.y,m.z,m.w,b.x,b.y,b.z,b.w,w.tight>1e6f?0:w.tight});
    }
    for(auto& l:t.paths.links) {
        const auto m=t.paths.place(l.id,l.length/2);
        std::printf("link %d %d %d %d %d %d",l.id,l.a,l.b,int(l.kind),l.zebra,l.count);put({l.length,l.wall,m.x,m.y,m.z});
    }
    for(auto& s:t.stops){auto name=s.name;for(char& c:name)if(c==' ')c='_';std::printf("stop %s",name.c_str());put({s.at.x,s.at.y,s.facing.x,s.facing.y});}
    for(int s=0;s<140;s+=7)for(int k=0;k<int(plan.nodes.size());k++)if(plan.nodes[k].signals) {
        std::printf("light %d %d",s,k);
        for(int r:t.roads.nodes[k].roads)std::printf(" %d",t.signals.light(k,r,float(s)));
        std::printf(" %.3f\n",t.signals.walk(k,float(s)));
    }
    constexpr float dt=1.f/60;
    traffic::Solid car;
    car.at={-60,-8.6f,0};car.yaw=-pi/2;car.half={.86f,2.375f,.72f};car.mass=1340;
    V2 foot;
    bool afoot=false;
    auto look=[&]{return V3(std::sin(car.yaw),std::cos(car.yaw),-.1f);};
    auto eye=[&]{const V2 at=afoot?foot:car.at.plan()-look().plan()*5;return V3(at,1.8f);};
    t.settle(0,eye(),look(),&car,nullptr);
    for(int i=0;i<seconds*60;i++) {
        const float now=i*dt;
        const int k=i/60%60;
        float fast=0;
        if(k<40)fast=9;else if(k>45){afoot=true;foot={car.at.x+.6f*(k-45),-5.2f};}
        if(k<45)afoot=false;
        if(car.at.x<-230){car.yaw=pi/2;car.at.y=-19.4f;}else if(car.at.x>150){car.yaw=-pi/2;car.at.y=-8.6f;}
        car.velocity={std::sin(car.yaw)*fast,0,0};
        if(fast>0)for(auto& a:t.autos){const V2 d=a->at-car.at.plan();const float f=d.x*std::sin(car.yaw);if(f>0 && f<9 && std::abs(d.y)<2.4f)car.velocity={};}
        car.at+=car.velocity*dt;
        if(k==30 && i%60==0 && !t.autos.empty()) {
            auto& a=**std::min_element(t.autos.begin(),t.autos.end(),[&](auto& x,auto& y){return gap(x->at,car.at.plan())<gap(y->at,car.at.plan());});
            auto s=t.solid(a);
            s.velocity={-3,1.5f,0};s.spin=1.2f;t.pushed(a.id,s,3*s.mass);
        }
        t.step(dt,now+dt,eye(),look(),&car,afoot?&foot:nullptr);
        if(i%60==59) {
            for(auto& p:t.autos) {
                auto& a=*p;
                std::printf("auto %d %d %s %d %d %s",i/60,a.id,traffic::kindNames[a.kind],int(a.state),a.lamps,yes(a.horn));
                put({a.at.x,a.at.y,a.z,turnOf(a.heading),a.speed,a.steer,a.paint.x,a.up.x,a.up.y});
            }
            for(auto& w:t.walkers){std::printf("walker %d %d %d %d",i/60,w.id,w.figure,int(w.state));put({w.at.x,w.at.y,w.at.z,turnOf(w.heading),w.speed,w.walked});}
        }
    }
}
