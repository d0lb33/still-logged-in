// The C++ side of tests/parity/car.swift. Same grounds, same thumbs, same rows.
#include "drive.hpp"
#include "motor.hpp"
#include "ours.hpp"
#include <cstdio>
#include <cstring>
using namespace space;
struct Made:Floor {
    int kind;
    explicit Made(int k):kind(k) {}
    float height(V2 p) const override {
        if(kind==1)return 4*std::sin(p.y*.03f)+.05f*p.x;
        if(kind==2)return p.y-20*std::floor(p.y/20)>14?.16f:0;
        return 0;
    }
    V3 normal(V2 p) const override {return kind==1?unit(V3(-.05f,-.12f*std::cos(p.y*.03f),1)):V3(0,0,1);}
    int surface(V2 p) const override {return kind==2 && height(p)>0?3:0;}
    Clear clear(V2 p) const override {
        const float d=12-p.x;
        if(kind!=3 || d>=3)return {3,{}};
        return {std::max(0.f,d),{-1,0}};
    }
};
static motor::Hands thumbs(float t) {
    const float k=std::fmod(t,15.f);
    return {.55f*std::sin(t*.7f),k<7?.9f:k>8.5f && k<11?.5f:0,k>11.5f && k<14.6f?.8f:0,k>10.2f && k<10.7f?1.f:0};
}
static void row(const char* n,float t,const motor::Car& c,const motor::Rig& r) {
    const V3 p=c.position();
    std::printf("%s",n);
    for(float v:{t,p.x,p.y,p.z,c.yaw(),c.speed,c.rpm,float(c.gear),c.slide,c.steering,r.eye.x,r.eye.y,r.eye.z,r.yaw,r.pitch,r.fov})std::printf(" %.5f",v);
    std::puts("");
}
int main(int argc,char** argv) {
    const char* names[]={"flat","hill","kerb","wall"};
    constexpr float dt=1.f/60;
    for(int k=0;k<4;k++) {
        Made g(k);
        motor::Car car;motor::Rig rig;
        car.put({},0,&g);rig.view=k%3;
        for(int i=0;i<3600;i++) {
            const float t=i/60.f;
            car.controls=thumbs(t);
            if(k==3) {car.controls.steer=t<3?.35f:.1f*std::sin(t);car.controls.handbrake=0;}
            if(k==2) {
                car.controls.steer=clamp(.3f*std::sin(t*.7f)-2*car.yaw()-.1f*car.position().x,-1,1);
                car.controls.handbrake=0;
            }
            car.step(dt,g);rig.step(dt,car,g);
            if(i%30==29)row(names[k],t,car,rig);
        }
    }
    for(float v:{6.f,13.f,24.f}) { // into the wall with bones: the car folds, the belt holds, the eye flies on
        Made g(3);
        motor::Car car;motor::Rig rig;
        crash::Crush metal(crash::halden());crash::Smash smash;
        smash.cars={&metal};car.metal=&metal;car.smash=&smash;
        car.put({},1.4f,&g);rig.view=1;
        car.launch(V3(std::sin(1.4f),std::cos(1.4f),0)*v);
        for(int i=0;i<240;i++) {
            car.controls={0,.5f,0,0};
            car.step(dt,g);rig.step(dt,car,g);
            if(i%3==2)row("crash",i/60.f,car,rig);
        }
    }
    {
        Made g(0);
        motor::Car car;motor::Rig rig;
        std::vector<motor::Mover> m(2);
        m[0].at={.5f,40,0};m[0].yaw=1.2f;m[0].half={.9f,2.3f,.7f};m[0].mass=1250;
        m[1].at={.4f,20,0};m[1].half={.19f,.19f,.355f};m[1].mass=5;
        car.put({},0,&g);
        for(int i=0;i<600;i++) {
            car.controls={i>420?.4f:0,i<300?.8f:0,i>420?1.f:0,0};
            car.step(dt,g,m);rig.step(dt,car,g);
            for(auto& o:m) {o.velocity*=.98f;o.velocity.z=0;o.spin*=.97f;}
            if(i%15==14) {row("push",i/60.f,car,rig);std::printf("other %f %f %f %f\n",m[0].at.x,m[0].at.y,m[0].yaw,m[0].struck);}
        }
    }
    CityGround g;
    if(argc<2 || !g.load())return 1;
    std::vector<V3> way;
    if(auto* f=std::fopen(argv[1],"r")) {
        V3 p;
        while(std::fscanf(f,"%f %f %f",&p.x,&p.y,&p.z)==3)way.push_back(p);
        std::fclose(f);
    }
    if(way.size()<9)return 1;
    // Looking about while driving: a finger that drags, one that lies still, something worth seeing, every view.
    for(int n=0;n<24;n++) {
        motor::Car c;motor::Rig r;
        const V3 a=way[2+n*(way.size()-6)/24],b=way[4+n*(way.size()-6)/24];
        c.put(a,std::atan2(b.x-a.x,b.y-a.y)+(n%5)*.5f,&g);
        r.view=n%4==1?1:n%4==3?2:0;r.tall=n%3==1;r.steady=n%6==5;
        for(int i=0;i<1200;i++) {
            const float t=i/60.f;
            c.controls={.5f*std::sin(t*.9f+n),t<8?.45f:0,t>9?.6f:0,0};
            r.held=t>3 && t<7;
            if(t>3 && t<4.5f)r.drag({.02f*std::sin(float(n)),.004f});
            r.toward.reset();
            if(t>10 && t<15)r.toward=V2{1.2f*std::cos(float(n)),.1f};
            if(n%7==2 && i==960)r.kick(4);
            c.step(dt,g);r.step(dt,c,g);
            if(i%6==5)row("look",t,c,r);
        }
    }
    motor::Car car;motor::Rig rig;
    car.put(way[2],std::atan2(way[4].x-way[2].x,way[4].y-way[2].y),&g);
    size_t k=3;
    for(int i=0;i<3600;i++) {
        const V3 p=car.position();
        while(k<way.size()-1 && gap(way[k].plan(),p.plan())<7+car.speed*.4f)k++;
        const float off=turnOf(std::atan2(way[k].x-p.x,way[k].y-p.y)-car.yaw()),top=std::max(3.f,11-std::abs(off)*12);
        car.controls={clamp(off*2,-1,1),car.speed<top?.7f:0,car.speed>top+2?.5f:0,0};
        car.step(dt,g);rig.step(dt,car,g);
        if(i%30==29)row("city",i/60.f,car,rig);
    }
}
