#pragma once
#include "drive.hpp"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <stdexcept>
#include <vector>

namespace marlow_test {
// With no traffic and no teleports, drive Harbour → Bell → Station → Signal
// Hill → Ferry → Harbour, then get out and walk up to the Marlow doors.
// The controller uses only steering, throttle and brakes, like a player.
template<class Observer>
void circuit(Drive& g,int hz,Observer observe,bool full=false) {
    auto check=[](bool good,const char* message) {
        if (!good) throw std::runtime_error(message);
    };
    bool portrait=hz==60;
    auto orient=[&]() { g.setAspect(portrait ? 390.f/844 : 844.f/390); };
    orient();
    int tick=0;
    g.spawn(-9.96f,-22.10f,1.57079632679f,false);
    const float door=g.lens().x;
    g.setTraffic({});
    check(g.toggleCar(),"enter for city circuit");
    const auto& c=g.car;
    struct Point { float x,y; };
    std::vector<Point> path{{-10,-22.1f},{0,-21},{19,-15}};
    if (full) path.insert(path.end(),{{140,-14},{140,62}});
    else path.push_back({48,-14});
    path.insert(path.end(),{{48,62},{48,127},{66,150},{141,233},
        {150,244},{158,253},{166,262},{172,273},{176,284},{177,296},{175,308},{171,320},{164,329},
        {154,337},{143,342},{132,346},{120,348},{108,349},{84,348},{60,346},{36,343},{24,342},
        {11,343},{0,345},{-12,349},{-23,353},{-34,358},{-44,365},{-54,372},{-65,378},{-76,382},
        {-88,384},{-100,383},{-112,380},{-122,374},{-131,366},{-139,357},{-146,347},{-150,335},
        {-157,312},{-165,289},{-171,266},{-176,236}});
    // A longer loop through the old centre and past the western depot gives
    // the renderer a chance to load all of the city's detailed geometry.
    if (full) path.insert(path.end(),{{-176,150},{-112,150},{-112,62},{-176,62},
                                      {-176,150},{-290,150},{-290,-14}});
    path.insert(path.end(),{{-176,-14},{1,-14}});
    int index=1; int n=path.size(); float distance=0,maxHeight=0,maxImpact=0;
    for(int frame=0;frame<hz*(full?360:240);++frame) {
        // Exercise each view at driving speed, while rotating the phone.
        if (frame>0 && frame%(hz*7)==0) g.cycleView();
        if (frame>0 && frame%(hz*11)==0) {
            portrait=!portrait;
            orient();
        }
        const float x=c.x,y=c.y;
        auto gap=[&](Point p) { return std::hypot(p.x-x,p.y-y); };
        while(index<n-1 && gap(path[index])<5.5f) ++index;
        Point to=path[index];
        const float aim=std::atan2(to.x-x,to.y-y);
        const float diff=std::remainder(aim-c.yaw,6.2831853f);
        float goal=9.f;
        if(index<n-1) {
            Point next=path[index+1];
            float bend=std::abs(std::remainder(std::atan2(next.x-to.x,next.y-to.y)-aim,6.2831853f));
            if(bend>.45f) goal=std::clamp(.4f*gap(to),4.f,9.f);
        } else goal=std::clamp(.65f*gap(to),0.f,9.f);
        if (std::abs(diff)>.6f) goal=4;
        Controls input;
        input.steer=std::clamp(diff*2.f-c.yawRate*.18f,-1.f,1.f);
        input.throttle=std::clamp((goal-c.speed)*.6f,0.f,1.f);
        input.brake=std::clamp((c.speed-goal)*.4f,0.f,1.f);
        g.update(1.f/hz,input);
        observe(g,++tick,portrait);
        const Walk& eye=g.camera;
        check(std::isfinite(eye.x+eye.y+eye.z+eye.pitch+eye.roll+eye.yaw),"finite camera pose");
        check(eye.z>g.ground.height(eye.x,eye.y)+.14f,"above road after view change");
        if (frame==0) check(std::abs(eye.x-door)<.1f,"entering shot starts on foot");
        if (frame<hz && frame>0) check(g.ground.clearance(eye.x,eye.y)>.12f,"camera clears lamp");
        distance+=std::hypot(c.x-x,c.y-y);
        maxHeight=std::max(maxHeight,c.z);
        maxImpact=std::max(maxImpact,c.impact);
        if(index==n-1 && gap(to)<3 && c.speed<1.8f) break;
    }
    std::printf("Route at %d Hz: %.1f m driven, %.1f m climbed, max impact %.2f m/s, arrived (%.1f,%.1f)\n",
                hz,distance,maxHeight,maxImpact,c.x,c.y);
    check(index==n-1 && std::abs(c.x)<5 && std::abs(c.y+14)<1,"arrived back outside Marlow");
    check(maxHeight>18 && maxImpact<.5f && distance>1300,"complete circuit without crashes");
    if (g.view==1) g.cycleView();
    if (g.view==2) g.cycleView();
    const float chaseX=g.camera.x;
    check(g.canLeave() && g.toggleCar(),"step out of car at the theatre");
    g.look(std::remainder(std::atan2(-g.camera.x,-g.camera.y)-g.camera.yaw,6.2831853f)/.0025f,0);
    Controls foot;
    foot.forward=1;
    for (int i=0;i<10*hz;i++) {
        g.update(1.f/hz,foot);
        observe(g,++tick,portrait);
        if (!i) check(std::abs(g.lens().x-chaseX)<.2f,"exit shot starts in chase");
    }
    check(std::abs(g.camera.x)<1 && g.camera.y>0 && g.camera.y<.4f,"walk to the lobby doors");
}

inline void circuit(Drive& g,int hz) {
    circuit(g,hz,[](const Drive&,int,bool){});
}
} // namespace marlow_test
