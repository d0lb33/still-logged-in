#include "seating.hpp"

using namespace space;
namespace {
const Boarding way{true,{.36f,.1435f,1.2285f}};     // where Jules sits when the car is looked at from outside
}

void Seating::goIn(V2 at,float front) {
    on=nearing=into=true; free=false; waited=0;
    was=at; wasYaw=pi-front;
}
std::optional<V2> Seating::goOut(const Frame& car,const std::function<float(V2)>& clear) {
    const auto s=way.start(car);
    on=nearing=into=free=false;
    if (!(clear(s.at)>.30f)) return {};
    on=true; was=s.at; wasYaw=s.yaw;
    return s.at;
}

bool Seating::near(float dt,const Frame& car,V2& at,float& front,const std::function<Clear(V2)>& clear) {
    waited+=dt;
    const auto s=way.start(car);
    const V2 door=s.at;
    auto local=[&](V2 p) { return car.inside({p.x,p.y,car.at.z}).plan(); };
    auto world=[&](V2 p) { return car.point({p.x,p.y,0}).plan(); };
    const V2 goal=world(Boarding::route(local(at),local(door),[&](V2 p) { return clear(world(p)).distance>.3f; }));
    const V2 d=goal-at;
    const float l=len(d),left=gap(at,door),far=std::min(l,dt*(left>1.2f?3.f:1.9f));
    if (l>1e-4f) at+=d/l*far;
    const auto c=clear(at);
    if (c.distance<.25f) at+=c.away*(.25f-c.distance);
    const float to=left>.7f?std::atan2(d.x,d.y):pi-s.yaw,t=turnOf(to-front);
    front+=std::max(-9*dt,std::min(9*dt,t*std::min(1.f,dt*12)));
    if (!(left<.22f || waited>2.6f)) return false;
    nearing=false; was=at; wasYaw=pi-front;
    if (left>.6f) on=false;
    return true;
}

std::optional<Seating::Body> Seating::body(float blend,const Frame& car,float clock,const std::function<float(V2)>& height) const {
    if (!on || nearing || free || !(blend<1)) return {};
    const float u=along(blend);
    const auto s=way.start(car);
    const float g=height(s.at);
    auto q=way.pose(u,car,g,{.525f,-.215f,.945f},{.195f,-.215f,.945f});
    if (into) {     // from where they really stood when it began
        const float k=1-smooth(0,.16f,u);
        q.at.x+=(was.x-s.at.x)*k; q.at.y+=(was.y-s.at.y)*k;
        q.yaw+=turnOf(wasYaw-s.yaw)*k;
    }
    return Body{{q.at,q.yaw,0,1,clock},q.pose,way.eye(u,car,g,1.60f).at};
}

std::optional<Seating::Eye> Seating::eye(float blend,const Frame& car,const std::function<float(V2)>& height,Eye from,Eye to) const {
    if (!on || nearing) return {};
    const auto e=way.eye(along(blend),car,height(way.start(car).at),1.60f);
    const float a=smooth(0,.22f,blend),b=smooth(into?.80f:.62f,1,blend);
    auto turn=[](float x,float y,float k) { return x+turnOf(y-x)*k; };
    // The eyes go to the hand and back, but not all the way: the whole picture would swing.
    const float base=turn(from.yaw,to.yaw,smooth(.1f,.9f,blend)),low=from.pitch+(to.pitch-from.pitch)*blend;
    const float yaw=turn(base,std::atan2(e.toward.x,e.toward.y),.90f);
    const float pitch=low+(std::asin(clamp(e.toward.z,-1,1))-low)*.90f;
    V3 at=from.at+(e.at-from.at)*a;
    at+=(to.at-at)*b;
    return Eye{at,turn(turn(from.yaw,yaw,a),to.yaw,b),(from.pitch+(pitch-from.pitch)*a)*(1-b)+to.pitch*b};
}
