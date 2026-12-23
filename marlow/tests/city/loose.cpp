// Our loose things with the script of tests/city/loose/main.swift.
#include "drive.hpp"
#include "loose.hpp"
#include <cstdio>
using namespace space;
int main() {
    CityGround ground;
    if(!ground.load())return 1;
    Plan plan;plan.load();
    loose::Things all;all.make(plan.loose);
    for(int f=0;f<900;f++) {
        if(f%5==0 && f/5<int(all.things.size())){const int i=f/5;const float a=i*.7f;all.struck(i,V3(std::sin(a),std::cos(a),0)*(2+float(i%9)),1);}
        if(f%7==0 && f/7<int(all.things.size()))all.kicked(f/7,{1.2f,.4f});
        all.step(1.f/60,ground,{});
        if(f%30==29)for(int i=0;i<int(all.things.size());i++) {
            auto& t=all.things[i];
            if(!(t.calm>0) && !t.moving)continue;
            const auto s=t.solid();const V3 m=t.foot();
            std::printf("%d %d %s %s %zu",f,i,t.make().name,t.moving?"true":"false",all.knocks.size());
            for(float x:{t.middle.x,t.middle.y,t.middle.z,t.turn.x,t.turn.y,t.turn.z,t.turn.w,s.yaw,s.at.z,m.x,m.y,m.z})std::printf(" %.4f",x);
            std::puts("");
        }
    }
}
