#include "glass_water.hpp"
#include <cassert>
#include <cstdio>

using namespace glass::water;

static void drops() {
    Pane p;
    p.init(0,true);
    p.step(1.f/60,{}, {},0);
    p.land({300,500},2);
    p.land({301,500},2);
    assert(p.rain.size()==1);
    assert(std::abs(cube(p.rain.front().r)-16)<.001f);
    p.step(1.f/60,{0,-6.7f},{},0);
    assert(!p.rain.front().moving);
    p.land({300,500},5);
    p.step(1.f/60,{0,-6.7f},{},0);
    assert(p.rain.front().moving && p.rain.front().go.y<0 && !p.trails.empty());
    // Wind climbing a moving windshield should lift a heavy run.
    for(int i=0;i<10;++i)p.step(1.f/60,{0,-6.7f},{0,29},0);
    assert(p.rain.front().go.y>0);
}

static void sideRunoff(bool mobile) {
    Pane p;
    p.init(2,mobile);
    const float dt=1.f/60;
    const auto pull=p.project({0,0,-9.81f});
    // Shelter is dry. A side-window run gets
    // carried toward the tail by vehicle motion as gravity pulls it down.
    for(int i=0;i<60;++i)p.step(dt,pull,{},0);
    assert(p.rain.empty() && p.trails.empty());
    p.land({p.size.x*.5f,p.size.y-8},5);
    p.step(dt,pull,{},0);
    assert(!p.rain.empty() && p.rain[0].at.y>p.size.y-15);
    const auto start=p.rain[0].at;
    for(int i=0;i<8;++i)p.step(dt,pull,p.project({0,21,0}),0);
    assert(!p.rain.empty() && !p.trails.empty());
    assert(p.rain[0].at.x>start.x && p.rain[0].at.y<start.y);
    p.rain.clear();
    for(int i=0;i<60;++i){p.step(dt,pull,{},0);p.painted();}
    assert(p.trails.empty());
}

static void clearing(int hz) {
    Pane pane;
    pane.init(0,false);
    auto middle=rotor(0,.5f);
    P moving=middle.heel+(middle.tip-middle.heel)*.55f;
    pane.rain.push_back({moving,{},3,.34f,1});
    pane.rain.push_back({{55,490},{},3,.53f,1});
    int frames=hz*3/5;
    for(int i=1;i<=frames;++i){
        pane.wipe(1.f/hz,.5f-.5f*std::cos(pi*float(i)/frames),1);
        for(auto& b:pane.blades){
            float len=(b.line.tip-b.line.heel).length();
            assert(len>430 && len<490);
            for(float w:b.water)assert(w>=0 && std::isfinite(w));
        }
    }
    bool corner=false;
    for(auto& d:pane.rain){
        assert((d.at-moving).length()>5);
        if(d.at.x==55 && d.at.y==490)corner=true;
    }
    assert(corner && !pane.wipes.empty());
    pane.wipe(1.f/hz,1,1);
    for(int i=0;i<hz;++i){pane.wipe(1.f/hz,1,0);pane.painted();}
    assert(pane.wipes.empty());
}

static void cycle(bool mobile) {
    Pane p;
    p.init(0,mobile);
    constexpr float dt=1.f/60;
    std::size_t peak=0;
    for(int i=0;i<1800;++i){
        float t=i*dt;
        float speed=t<10 ? 0.f:23.f;
        float hits=t<20 ? 1.f+speed*.14f:0.f;
        p.step(dt,{std::sin(t)*4,-6.7f},{0,speed},hits);
        p.wipe(dt,.5f-.5f*std::cos(pi*t/.58f),hits);
        p.painted();
        assert(p.rain.size()<=p.limit && p.trails.size()<=900 && p.wipes.size()<=256);
        peak=std::max(peak,p.rain.size());
        for(auto& d:p.rain)assert(p.on(d.at) && d.r>0 && d.r<=9.001f && std::isfinite(d.go.x+d.go.y));
    }
    assert(peak>150);
    std::printf("Windscreen %s: peak %zu drops, %zu after shelter\n",mobile?"mobile":"desktop",peak,p.rain.size());
}

int main(){
    drops();
    sideRunoff(false);sideRunoff(true);
    for(int hz:{30,60,120})clearing(hz);
    cycle(true);cycle(false);
}
