#include "circuit.hpp"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <vector>

namespace {
void check(bool condition,const char* message) {
    if (!condition) {
        std::fprintf(stderr,"Driving test failed: %s\n",message);
        std::exit(1);
    }
}

void state(const Drive& drive,const char* stage) {
    const auto& c=drive.car;
    std::printf("%s: car (%.2f,%.2f,%.2f), heading %.3f, %.2f m/s, %.0f rpm, gear %d, eye (%.2f,%.2f,%.2f)\n",
        stage,c.x,c.y,c.z,c.yaw,c.speed,c.rpm,c.gear,drive.camera.x,drive.camera.y,drive.camera.z);
}
}

int main() {
    Drive g;
    check(g.load(),"city pack");
    const auto& c=g.car;
    auto run=[&](float seconds,Controls input={}) {
        for (int i=0;i<int(std::round(seconds*60));i++) {
            g.update(1.f/60,input);
            check(std::isfinite(c.x+c.y+c.z+c.yaw+c.pitch+c.roll+c.speed+c.rpm+g.camera.z),"finite pose");
            check(g.ground.clearance(c.x,c.y)>.1f,"outside buildings and harbour");
            check(g.camera.z>g.ground.height(g.camera.x,g.camera.y)+.15f,"camera clears road");
        }
    };
    constexpr float east=1.57079632679f;
    Controls gas, brake, walk;
    gas.throttle=1; brake.brake=1; walk.forward=1;
    state(g,"arrive");
    check(!g.driving && g.canEnter(),"initial car reach");
    run(16,walk);
    state(g,"walk to the theatre");
    check(g.camera.y>0 && g.camera.y<.4f && !g.canEnter(),"closed theatre");
    g.reset();
    check(g.toggleCar() && g.driving && g.canLeave(),"enter");
    run(1,gas);
    state(g,"pull away");
    run(2,gas);
    state(g,"drive");
    check(c.speed>6 && !g.canLeave() && !g.toggleCar(),"driving and exit lock");
    run(1.8f,brake);
    state(g,"brake");
    run(2,brake);
    state(g,"reverse");
    check(c.speed<-1 && c.gear==-1,"reverse");
    run(2,gas);
    state(g,"forward");
    check(c.speed>0 && c.gear==1,"forward again");
    g.cycleView();
    run(.1f);
    state(g,"cabin");
    check(g.view==1 && g.camera.z>c.z+.95f && g.camera.z<c.z+1.45f,"driver eye");
    g.cycleView();
    run(.1f);
    check(g.view==2,"bonnet camera");
    g.cycleView();
    g.spawn(-36,-16,east);
    run(5,gas);
    state(g,"highway");
    check(c.speed>14 && c.gear>=2,"automatic upshift");
    Controls turn=gas;
    turn.steer=-.7f;
    run(.7f,turn);
    state(g,"turn");
    check(c.yaw<east-.07f && c.wheels[0].steer<0,"wet steering");
    g.spawn(-10,-16,east);
    g.setTraffic({{6,-16,east,.9f,2.4f}});
    float impact=0;
    for (int i=0;i<180;++i) {
        g.update(1.f/60,gas);
        impact=std::max(impact,c.impact);
    }
    state(g,"traffic collision");
    check(c.x<1.4f && impact>1,"stops before a parked car");
    g.setTraffic({});
    g.spawn(0,-16,0);
    run(4,gas);
    state(g,"wall");
    check(c.y<-.9f && c.y>-7,"theatre wall");
    g.spawn(-20,-16,east);
    check(g.toggleCar() && !g.driving,"exit");
    check(g.canEnter() && g.toggleCar(),"enter from driver side");
    g.touch(100,0,.2f,.8f,2);
    g.touch(100,1,.2f,.6f,2);
    run(2);
    check(c.speed>3,"left stick gas");
    g.touch(101,0,.7f,.5f,2);
    g.touch(101,1,.9f,.5f,2);
    run(.1f);
    check(std::abs(g.camera.yaw-c.yaw)>.5f,"right touch look");
    g.clearInput();
    check(!g.camera.stickActive,"input cleared on focus loss");
    g.spawn(-238.491f,-24.206f,-3.046f);
    check(g.toggleCar() && g.canEnter(),"avoid trapping the driver behind a post");
    g.spawn(-176,150,0);
    run(3,gas);
    Controls lock;
    lock.handbrake=1;
    run(4,lock);
    check(c.braking && std::abs(c.speed)<.15f && c.gear>0,"handbrake without reversing");
    marlow_test::circuit(g,30);
    marlow_test::circuit(g,60);
    marlow_test::circuit(g,120);
    std::puts("Driving tests passed");
}
