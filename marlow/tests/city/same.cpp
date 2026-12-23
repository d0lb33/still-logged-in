// Half an hour of driving without a crash, with metal and without: every bit of
// where the car is must be the same. game3d/Bench/same.swift does the same.
// WAS: the car as it was before it had metal, to hold beside them.
#include "motor.hpp"
#ifndef WAS
#include "ours.hpp"
#endif
#include <cstdint>
#include <cstdio>
#include <cstring>
using namespace space;
struct Field:Floor {
    float height(V2 p) const override {return .4f*std::sin(p.x*.05f)*std::cos(p.y*.04f)+(std::fmod(p.x,23.f)>20?.12f:0);}
    V3 normal(V2 p) const override {
        const float e=.05f;
        return unit(V3((height(p-V2{e,0})-height(p+V2{e,0}))/(2*e),(height(p-V2{0,e})-height(p+V2{0,e}))/(2*e),1));
    }
    int surface(V2) const override {return 0;}
    Clear clear(V2 p) const override {const float d=400-p.x;return d>=5?Clear{5,{}}:Clear{std::max(0.f,d),{-1,0}};}
};
static uint64_t drive(bool with) {
    Field g;
    motor::Car car;
    car.put({0,0,g.height({0,0})},.3f);
#ifndef WAS
    crash::Crush metal(crash::halden());
    crash::Smash smash;
    smash.cars={&metal};
    crash::Smash::Post far;far.at={9000,0};far.r=.1f;far.high=4;far.hold=1;far.way=1;
    smash.posts={far};
    if(with){car.metal=&metal;car.smash=&smash;}
#endif
    uint64_t h=14695981039346656037ull,seed=3;
    int bumps=0;
    float top=0,most=0;
    auto f=[&]{seed=seed*6364136223846793005ull+1442695040888963407ull;return float(seed>>40)/float(1<<24);};
    auto add=[&](float x){uint32_t b;std::memcpy(&b,&x,4);h=(h^b)*1099511628211ull;};
    car.onImpact=[&](float k,V3){bumps++;add(k);};
    for(int n=0;n<108000;n++) {
        const bool slow=n/1500%3==0;
        if(n%1500==0){const float y=f()*100;car.put({slow?396.5f:0,y,0},slow?1.2f+f()*.7f:f()*6);}
        auto& c=car.controls;
        if(n%40==0){c.throttle=std::max(0.f,f()*1.6f-.3f);c.brake=f()>.8f?f():0;c.steer=f()*2-1;c.handbrake=f()>.95f?1:0;}
        if(slow){c.throttle=std::min(c.throttle,.3f);if(car.speed>1.2f){c.throttle=0;c.brake=.3f;}}
        car.step(1/60.f,g);
        for(V3 v:{car.position(),car.velocity,car.turning}){add(v.x);add(v.y);add(v.z);}
        add(car.rpm);add(car.steering);top=std::max(top,car.speed);most=std::max(most,len(car.position()));
#ifndef WAS
        if(metal.version>0){std::printf("bent at frame %d\n",n);return 0;}
#endif
    }
    std::printf("%016llx bumps %d top %.2f m/s, furthest %.1f\n",(unsigned long long)h,bumps,top,most);
    return h;
}
int main() {
#ifdef WAS
    drive(false);
#else
    return drive(false)==drive(true)?0:1;
#endif
}
