#include "circuit.hpp"
#include <algorithm>
#include <cmath>
#include <string>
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

// The Halden on Maya's pavement, and Jules at its door.
void beside(Drive& g) { g.spawn(-9.96f,-22.10f,1.57079632679f,false); }

void walking(Drive& g,int hz) {
    // Measure one second on the unobstructed lane beside the parked car,
    // after the initial acceleration has settled.
    auto measure=[&](float forward,bool analog,bool sprint,bool touch=false) {
        g.spawn(-36,-16,1.57079632679f,false);
        Controls input;
        input.forward=forward;
        input.analogWalk=analog;
        input.sprint=sprint;
        if (touch) {
            g.touch(1,0,.2f,.8f,2);
            g.touch(1,1,.2f,.6f,2);
        }
        auto second=[&] { for(int i=0;i<hz;i++) g.update(1.f/hz,input); };
        second();
        const float x=g.camera.x;
        second();
        return g.camera.x-x;
    };
    auto close=[](float a,float b) { return std::abs(a-b)<.01f; };
    check(close(measure(.03f,true,true),0),"sprint does not move a resting stick");
    check(close(measure(.5f,true,false),1.25f),"half stick walks");
    check(close(measure(.7f,true,false),1.75f),"walking plateau");
    check(close(measure(.93f,true,false),2.9f),"smooth transition to run");
    check(close(measure(1,true,false),4.05f) && g.camera.fast,"full stick runs");
    check(close(measure(.5f,true,true),4.05f),"sprint button at half stick");
    // Over the shoulder Jules turns round and runs. Their own eyes back away slowly.
    check(close(measure(-1,true,false),-4.05f),"run toward the lens");
    g.ownEyes(true);
    check(close(measure(-1,true,false),-4.05f*.7f),"slower backward movement");
    g.ownEyes(false);
    check(close(measure(1,false,false),1.75f),"keyboard walks by default");
    check(close(measure(1,false,true),4.05f),"keyboard shift sprints");
    check(close(measure(0,false,false,true),4.05f),"floating stick runs at full throw");
    g.touch(1,2,.2f,.6f,2);
    for(int i=0;i<hz;i++) g.update(1.f/hz,{});
    const float stopped=g.camera.x;
    g.update(1.f/hz,{});
    check(!g.camera.fast && close(g.camera.x,stopped),"lifting the thumb stops the runner");
    beside(g);
    g.touch(2,0,.2f,.8f,2);
    g.touch(2,1,.2f,.6f,2);
    g.update(1.f/hz,{});
    check(g.canEnter() && g.toggleCar(),"enter with walk stick held");
    for(int i=0;i<hz;i++) g.update(1.f/hz,{});
    check(!g.camera.stickActive && !g.camera.fast && close(g.car.speed,0),
          "walk stick does not leak into throttle");
}
}

static void touchPedals(){
    for(PadLayout p:{PadLayout{904,416},PadLayout{416,904}}){
        check(p.pedal(p.right-10,p.bottom-112),"missing throttle target");
        check(!p.pedal(p.edge+10,p.bottom-115),"parking brake overlaps pedal");
        check(p.slide(p.left+96,p.bottom-34),"missing steering target");
        DrivePad pad;
        pad.press(true,200);
        pad.steering=true;pad.center=100;pad.slide(137);
        for(int i=0;i<15;i++)pad.sample(1.f/60);
        check(std::abs(pad.steer-.2825f)<.001f && std::abs(pad.gas-.58f)<.001f,"initial pressure or steering curve");
        pad.press(true,120);pad.slide(250);
        for(int i=0;i<15;i++)pad.sample(1.f/60);
        check(pad.steer==1 && pad.gas==1 && pad.center==162,"steering track did not follow thumb");
        pad.press(false,175);pad.steering=false;
        for(int i=0;i<15;i++)pad.sample(1.f/60);
        check(!pad.gas && !pad.steer && std::abs(pad.brake-.58f)<.001f,"rolling to brake");
        // A second thumb on the gas: that one counts, and when it lifts the first again.
        pad.press(true,200,1);
        for(int i=0;i<15;i++)pad.sample(1.f/60);
        check(!pad.brake && std::abs(pad.gas-.58f)<.001f,"the last pedal pressed counts");
        pad.lift(1);
        for(int i=0;i<15;i++)pad.sample(1.f/60);
        check(!pad.gas && std::abs(pad.brake-.58f)<.001f,"the other thumb still brakes");
        pad.lift();
        for(int i=0;i<15;i++)pad.sample(1.f/60);
        check(!pad.brake,"stuck brake after release");
    }
}

int main() {
    touchPedals();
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
    for (int hz : {30,60,120}) walking(g,hz);
    g.reset();
    state(g,"arrive");
    check(!g.driving && !g.canEnter(),"the car is a few steps away");
    run(16,walk);
    state(g,"walk to the theatre");
    check(g.camera.y>0 && g.camera.y<.4f && !g.canEnter(),"closed theatre");
    beside(g);
    g.takeBump();
    check(g.toggleCar() && g.driving && !g.canLeave(),"enter");
    check(!g.settled(),"the eye is on its way to the seat");
    run(.8f,gas);
    check(g.doorSwing()>.05f && std::abs(c.speed)<.05f,"no driving through an open door");
    run(1,gas);
    check(g.settled(),"seated");
    check(g.takeBump()==.25f && g.takeBump()==0,"the door is felt once as it shuts");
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
    float impact=0,felt=0,met=0;
    int times=0;
    g.takeBump();
    for (int i=0;i<180;++i) {
        g.update(1.f/60,gas);
        impact=std::max(impact,c.impact);
        if (c.impact>0) met=std::max(met,std::min(1.f,.2f+c.impact*.12f));
        if (c.kerb>0) met=std::max(met,std::min(.6f,c.kerb*.25f));
        if (c.landing>0) met=std::max(met,std::min(.8f,c.landing*.3f));
        if (i%3!=2) continue; // a slower screen: nothing in between is lost
        const float k=g.takeBump();
        check(k==met && g.takeBump()==0,"a bump is felt once, as hard as the native one");
        felt=std::max(felt,k); times+=k>0; met=0;
    }
    std::printf("Bumps: %d felt, the hardest %.2f\n",times,felt);
    check(felt>=.2f,"a collision is felt");
    state(g,"traffic collision");
    check(g.movers.size()==1 && g.movers[0].at.x>6.5f && g.movers[0].at.x>c.x+4.3f && impact>1,
          "a parked car is pushed along, never driven through");
    g.setTraffic({});
    g.spawn(0,-16,0);
    run(4,gas);
    state(g,"wall");
    check(c.y<-.9f && c.y>-7,"theatre wall");
    g.spawn(-20,-16,east);
    check(g.toggleCar() && !g.driving && !g.canEnter(),"exit");
    run(1.2f); // hands on the door, over a second at first
    check(g.canEnter() && g.toggleCar(),"enter from driver side");
    g.touch(100,0,.2f,.8f,2);
    g.touch(100,1,.2f,.6f,2);
    run(3.5f);
    check(c.speed>3,"left stick gas");
    g.touch(101,0,.7f,.5f,2);
    g.touch(101,1,.9f,.5f,2);
    run(.1f);
    check(std::abs(g.camera.yaw-c.yaw)>.5f,"right touch look");
    g.clearInput();
    check(!g.camera.stickActive,"input cleared on focus loss");
    g.spawn(-238.491f,-24.206f,-3.046f);
    const bool out=g.toggleCar();
    run(1.2f);
    check(out && g.canEnter(),"avoid trapping the driver behind a post");
    g.spawn(-176,150,0);
    run(3,gas);
    Controls lock;
    lock.handbrake=1;
    run(7,lock);
    check(!c.braking && std::abs(c.speed)<.15f && c.gear>0,"handbrake without reversing");
    g.ownEyes(true);
    check(g.view==1 && !g.onFoot,"a story begins in Jules's own eyes");
    for (int v : {0,2,1}) { g.cycleView(); check(g.view==v,"from the seat, from behind, from the bonnet"); }
    g.ownEyes(false);
    // A bush gives way: it takes some of the speed, rustles, and stops nobody. Nor does it stop Jules.
    {
        using space::V2;
        float best=0;V2 at,way;
        for(float y=-60;y<430;y+=1.5f)for(float x=-340;x<340;x+=1.5f)for(V2 u:{V2{1,0},V2{0,1}}) {
            float least=1,open=9;
            for(float s=-2;s<=2;s+=1)least=std::min(least,g.ground.leaves(V2{x,y}+u*s));
            if(least<=best)continue;
            for(float s=-14;s<=14;s+=.7f)open=std::min(open,g.ground.clear(V2{x,y}+u*s).distance);
            if(open>1.3f){best=least;at={x,y};way=u;}
        }
        check(best>.3f,"no bush to drive through");
        const V2 from=at-way*11;
        g.launch(from.x,from.y,std::atan2(way.x,way.y),9);
        g.noises.clear();
        int rustles=0;
        for(int i=0;i<150;i++) {
            g.update(1.f/60,{});
            for(auto& n:g.noises)rustles+=std::string(n.name)=="leaves_brush";
            g.noises.clear();
        }
        std::printf("Bush at (%.1f,%.1f): %d rustles, %.1f m/s on the far side, damage %d\n",at.x,at.y,rustles,c.speed,g.damage());
        check(rustles>0 && c.speed>3 && !g.damage() && space::dot(V2{c.x,c.y}-at,way)>4,"a bush gives way and is heard");
        g.stand(at.x-way.x*3,at.y-way.y*3,std::atan2(way.x,way.y));
        Controls on;on.forward=1;
        for(int i=0;i<300;i++){g.update(1.f/60,on);for(auto& n:g.noises)rustles+=100*(std::string(n.name)=="leaves_brush");g.noises.clear();}
        check(space::dot(V2{g.camera.x,g.camera.y}-at,way)>2 && rustles>=100,"Jules wades through it");
    }
    // Jules in a room off the street: outside the car rolls on and comes to rest.
    g.launch(-36,-16,east,4);
    {
        const float x=c.x;
        for(int i=0;i<60;i++)g.linger(1.f/60);
        check(c.x>x+1,"the street goes on without Jules");
    }
    // Put down somewhere right after reversing: the eye starts behind the car, not still looking back.
    {
        const int was=g.view;
        g.view=0;g.spawn(-10,-16,east);
        Controls back;back.brake=1;
        for(int i=0;i<150;i++)g.update(1.f/60,back);
        check(c.speed<-1,"reverses");
        g.spawn(-36,-16,east);g.update(1.f/60,{});
        check(g.lens().x<c.x-3 && std::abs(std::remainder(g.lens().yaw-east,2*space::pi))<.1f,"the eye is behind a car that was put somewhere");
        g.view=was;
    }
    g.spawn(-36,-16,east);
    marlow_test::circuit(g,30);
    marlow_test::circuit(g,60);
    marlow_test::circuit(g,120);
    std::puts("Driving tests passed");
}
