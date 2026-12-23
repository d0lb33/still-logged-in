#include "boarding.hpp"
#include <initializer_list>
#include <limits>

using namespace space;
namespace {
const V3 hinge{.836f,-.588f,0};
const V3 outside{.892f,.150f,.792f},edge{.800f,.180f,.900f},inside{.748f,0,.700f}; // the pull; the sill of its window; the armrest

struct Key { float u; V3 p; };
// Through some points, without a halt at any of them.
V3 path(std::initializer_list<Key> list,float u) {
    const Key* k=list.begin();
    const int n=int(list.size());
    if (u<=k[0].u) return k[0].p;
    if (u>=k[n-1].u) return k[n-1].p;
    int i=0;
    while (i+1<n && k[i+1].u<=u) ++i;
    auto slope=[&](int j) { return j==0 || j==n-1?V3{}:(k[j+1].p-k[j-1].p)/(k[j+1].u-k[j-1].u); };
    const float h=k[i+1].u-k[i].u,t=(u-k[i].u)/h,t2=t*t,t3=t2*t;
    const V3 m=slope(i)*h,e=slope(i+1)*h;
    return k[i].p*(2*t3-3*t2+1)+m*(t3-2*t2+t)+k[i+1].p*(3*t2-2*t3)+e*(t3-t2);
}
// The eyes on their way under the edge of the roof: down first, then in.
V3 ducking(float u,V3 seat) {
    return path({{.50f,{1.03f,.14f,1.62f}},{.64f,{.80f,.02f,1.20f}},{.76f,{.50f,.08f,1.12f}},{.92f,seat}},u);
}
}

V3 Boarding::onDoor(V3 p,float d) {
    const float a=d*swing,c=std::cos(a),s=std::sin(a);
    const V3 r=p-hinge;
    return hinge+V3(r.x*c+r.y*s,r.y*c-r.x*s,r.z);
}

Boarding::Start Boarding::start(const Frame& car) const {
    const V3 k=stands(0);
    return {car.point({k.x*side(),k.y,0}).plan(),std::atan2(car.x.y,car.x.x)-side()*k.z};
}

V2 Boarding::route(V2 a,V2 b,const std::function<bool(V2)>& free) {
    constexpr float x=1.42f,y=2.75f;
    auto crosses=[](V2 a,V2 b) {
        for (int i=0;i<=24;i++) {
            const V2 p=a+(b-a)*(float(i)/24);
            if (std::abs(p.x)<1.15f && std::abs(p.y)<2.50f) return true;
        }
        return false;
    };
    if (!crosses(a,b)) return b;
    V2 best=b;
    float least=std::numeric_limits<float>::infinity();
    for (float s : {1.f,-1.f}) {                    // by the tail or by the nose
        const V2 one{a.x<0?-x:x,y*s},two{b.x<0?-x:x,y*s};
        const bool direct=!crosses(a,two) || gap(a,one)<.35f;
        const V2 next=direct?two:one;
        const float far=gap(a,next)+gap(next,two)+gap(two,b)+(free(next)?0:20)+(free(two)?0:20);
        if (far<least) { least=far; best=next; }
    }
    return best;
}

float Boarding::door(float u) { return smooth(.13f,.36f,u)*(1-smooth(.80f,.985f,u)); }

// The middle of the hips over the ground, and how far they are turned toward the
// car (pi/2: facing it; 0: facing as the car does).
V3 Boarding::stands(float u) const {
    return path({{0,{1.30f,.50f,1.05f}},{.13f,{1.28f,.48f,1.05f}},{.36f,{1.34f,.46f,.80f}},
                 {.54f,{1.02f,.30f,.10f}},{.72f,{.52f,.27f,0}},{.90f,{seat.x,.24f,0}}},u);
}

Boarding::Doing Boarding::pose(float u,const Frame& car,float ground,V3 outer,V3 inner) const {
    const float q=side(),d=door(u),facing=std::atan2(car.x.y,car.x.x);
    const V3 k=stands(u);
    auto out=[&](V3 p) { return car.point({p.x*q,p.y,p.z}); };
    auto way=[&](V3 p) { return car.way({p.x*q,p.y,p.z}); };
    Doing o{{car.point({k.x*q,k.y,0}).plan(),ground},facing-q*k.z,{}};
    body::Pose& p=o.pose;
    p.rooted=true;
    const float sits=smooth(.50f,.64f,u);
    if (sits>0) p.eyes=body::Pose::Eyes{out(ducking(u,seat)),sits};
    p.bend={.16f*smooth(.02f,.13f,u)*(1-smooth(.2f,.36f,u))+.62f*smooth(.48f,.64f,u)*(1-smooth(.70f,.90f,u))
                -.11f*smooth(.76f,.92f,u),
            q*.20f*smooth(.76f,.84f,u)*(1-smooth(.90f,.99f,u)),0};     // out after the door
    // The boots: the one next to the car first.
    auto boot=[&](float a,float b,V3 from,V3 to) -> std::optional<body::Pose::Step> {
        if (!(u>a)) return {};
        const float t=smooth(a,b,u);
        V3 g=from+(to-from)*t;
        g.z+=.24f*std::sin(pi*t);
        return body::Pose::Step{out(g),facing,smooth(a,a+.03f,u),0};
    };
    const float kerb=ground-car.at.z;
    const auto near=boot(.50f,.66f,{.92f,.26f,kerb+.10f},{seat.x-.085f,-.49f,.335f});
    const auto far=boot(.66f,.82f,{1.08f,.24f,kerb+.10f},{seat.x+.105f,-.50f,.335f});
    p.steps[0]=left?far:near;
    p.steps[1]=left?near:far;
    if (u>.5f) p.knees=way({.05f,-.5f,1});
    // The hand away from the car has the door, outside and then inside.
    using Hold=body::Pose::Hold;
    const float a=d*swing,grip=smooth(0,.11f,u),over=smooth(.36f,.46f,u),lap=smooth(.93f,1,u);
    const V3 along{std::sin(a),std::cos(a),0},off{std::cos(a),-std::sin(a),0}; // of the door: from the hinge to the lock, and away from the car
    std::optional<Hold> holds,rests;
    // It never lets go: from the handle to the edge of the door, and down to the
    // armrest as the body sits.
    if (u>0 && u<=.50f)
        holds=Hold{out(mix(onDoor(outside,d),onDoor(edge,d),over)),
                   way(-off*.75f+along*.55f+V3(0,0,.1f)),
                   way(off*.2f+V3(0,0,-.35f+1.1f*over)-along*.8f*(1-over)),
                   smooth(.09f,.13f,u)*(1-.4f*over),grip,way({.5f,.3f,-1})};
    else if (u>.50f) {
        const V3 g=out(onDoor(mix(edge,inside,smooth(.54f,.78f,u)),d)),r=out(outer);
        holds=Hold{g+(r-g)*lap,way(mix(off*.8f-along*.5f,V3(-.35f,-.85f,-.2f),lap)),
                   way(mix(V3(0,0,1)+along*.3f,V3(.3f,-.2f,.9f),lap)),
                   .6f*(1-lap)+.15f*lap,1,way({.7f,.4f,-.8f})};
    }
    if (u>.56f) rests=Hold{out(inner),way({.25f,-.9f,-.2f}),way({-.3f,-.2f,.9f}),.15f,smooth(.62f,.80f,u),way({-.6f,.5f,-.8f})};
    p.hands[0]=left?holds:rests;
    p.hands[1]=left?rests:holds;
    // Eyes on the handle, then where they are going, then back over the shoulder for the door.
    const float there=smooth(0,.08f,u)*(1-smooth(.3f,.42f,u)),back=smooth(.74f,.82f,u)*(1-smooth(.90f,.99f,u));
    p.look=V2{q*(.55f*back+.25f*there),.42f*there+.30f*smooth(.44f,.52f,u)*(1-smooth(.66f,.76f,u))+.22f*back};
    return o;
}

Boarding::Eye Boarding::eye(float u,const Frame& car,float ground,float tall) const {
    const float q=side(),d=door(u);
    const V3 k=stands(u);
    const float face=std::atan2(car.x.y,car.x.x)-q*k.z;
    const V2 on=car.point({k.x*q,k.y,0}).plan()
        +V2{std::sin(face),-std::cos(face)}*(.13f+.10f*smooth(.02f,.13f,u)*(1-smooth(.2f,.36f,u)));
    const V3 e=ducking(u,seat),low=car.point({e.x*q,e.y,e.z}),high(on,ground+tall);
    const V3 at=high+(low-high)*smooth(.50f,.64f,u),hand=onDoor(outside,d),pull=onDoor(inside,d);
    const V3 t=path({{0,hand},{.30f,hand},{.52f,{.36f,-.45f,.80f}},{.70f,{.36f,-1.2f,.95f}},
                     {.84f,{pull.x,pull.y-.5f,pull.z+.1f}},{1,{seat.x,seat.y-6,seat.z-.3f}}},u);
    return {at,unit(car.point({t.x*q,t.y,t.z})-at)};
}
