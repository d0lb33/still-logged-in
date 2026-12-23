#include "drive.hpp"
#include "settings.hpp"
#include "assets.hpp"
#include "ours.hpp"

#include <algorithm>
#include <cmath>
#include <cstring>
#include <utility>

#include "motor.inl"

namespace {
using std::abs;
using std::max;
using std::min;
using space::V2;
using space::V3;
using space::clamp;
using space::mix;
using space::smooth;
using space::turnOf;
constexpr float pi=space::pi;
constexpr float eyeHeight=1.60f, armLength=2.7f;

float wrap(float a) { return std::remainder(a, 2*pi); }
V2 forward(float yaw) { return {std::sin(yaw),std::cos(yaw)}; }
V2 right(V2 f) { return {f.y,-f.x}; }

float halfFloat(unsigned b) {
    const int exponent = int((b >> 10)&31);
    const float value = std::ldexp(float((b&1023) + (exponent ? 1024 : 0)),max(exponent,1)-25);
    return (b & 32768) ? -value : value;
}
struct Lens {
    V3 eye;
    float yaw=0, pitch=0, roll=0, fov=58;
    Lens() = default;
    explicit Lens(const Walk& w) : eye{w.x,w.y,w.z},yaw(w.yaw),pitch(w.pitch),roll(w.roll),fov(w.fov) {}
    void apply(Walk& w) const {
        w.x=eye.x; w.y=eye.y; w.z=eye.z;
        w.yaw=yaw; w.pitch=pitch; w.roll=roll; w.fov=fov;
    }
};
Lens between(const Lens& a,const Lens& b,float t) {
    const float k=t*t*(3-2*t);
    Lens l;
    l.eye=mix(a.eye,b.eye,k);
    l.yaw=turnOf(a.yaw+wrap(b.yaw-a.yaw)*k);
    l.pitch=mix(a.pitch,b.pitch,k);
    l.roll=mix(a.roll,b.roll,k);
    l.fov=mix(a.fov,b.fov,k);
    return l;
}
// Out of a box, for somebody this thick.
V2 off(V2 p,const motor::Mover& s,float r) {
    const V2 u=forward(s.yaw), v=right(u), d=p-s.at.plan();
    const float x=dot(d,v), y=dot(d,u), a=s.half.x+r-abs(x), b=s.half.y+r-abs(y);
    if (!(a>0 && b>0)) return p;
    return a<b ? p+v*(x<0 ? -a:a) : p+u*(y<0 ? -b:b);
}
} // namespace

bool CityGround::load() {
    auto bounds = readAsset("bounds.bin"), grid = readAsset("ground.bin"), elev = readAsset("hill.bin");
    auto valid = [](const auto& bytes, int stride) {
        if (bytes.size()<8) return false;
        std::uint32_t shape[2];
        std::memcpy(shape,bytes.data(),8);
        return shape[0]>=2 && shape[1]>=2 && shape[0]<=16384 && shape[1]<=16384 &&
               8+std::size_t(shape[0])*shape[1]*stride==bytes.size();
    };
    if (bounds.size()!=20 || !valid(grid,3) || !valid(elev,2)) return false;
    float b[5];
    std::memcpy(b,bounds.data(),20);
    if (!(b[2]>b[0] && b[3]>b[1] && b[4]>=0 && b[4]<1)) return false;
    std::memcpy(&w,grid.data(),4); std::memcpy(&h,grid.data()+4,4);
    std::memcpy(&hw,elev.data(),4); std::memcpy(&hh,elev.data()+4,4);
    left=b[0]; bottom=b[1]; kerb=b[4];
    cellScale=w/(b[2]-b[0]); cellSize=(b[2]-b[0])/w; hillScale=hw/(b[2]-b[0]);
    cells=std::move(grid);
    hill.resize(hw*hh);
    for (int i=0; i<hw*hh; ++i)
        hill[i]=halfFloat(elev[8+i*2]+256u*elev[9+i*2]);
    return true;
}

// Whose nearest wall was the post itself? For those, every other place around
// that knows a wall says how far it is at most.
void CityGround::forget(space::V2 at,float r) {
    if (!w) return;
    constexpr float reach=5;
    const float cs=cellSize;
    const int n=int((reach+r)/cs)+2, qx=int((at.x-left)/cs-.5f), qy=int((at.y-bottom)/cs-.5f);
    const int i0=max(0,qx-2*n), j0=max(0,qy-2*n), i1=min(w-1,qx+2*n), j1=min(h-1,qy+2*n);
    if (i1<=i0 || j1<=j0) return;
    struct Known { V2 p; float d; };
    std::vector<int> gone;
    std::vector<Known> known, rim;
    auto place=[&](int i,int j) { return V2{left+(i+.5f)*cs,bottom+(j+.5f)*cs}; };
    for (int j=j0;j<=j1;j++) for (int i=i0;i<=i1;i++) {
        const int k=8+(j*w+i)*3;
        const float d=cells[k]*.02f;
        const V2 p=place(i,j);
        if (!(d<reach-.03f)) continue;
        if (abs(max(0.f,space::gap(p,at)-r)-d)<.16f) gone.push_back(k);
        else { known.push_back({p,d}); if (d<.6f) rim.push_back({p,d}); }
    }
    const auto& use=rim.empty() ? known:rim; // those near a wall are enough: the others say nothing that these do not say better
    for (int k : gone) {
        const int c=(k-8)/3;
        const V2 p=place(c%w,c/w);
        float best=reach;
        for (const auto& q : use) {
            const float room=best-q.d;
            if (room>0 && space::len2(p-q.p)<room*room) best=q.d+space::gap(p,q.p);
        }
        lost.push_back({k,cells[k]});
        cells[k]=(unsigned char)min(250.f,best/.02f);
    }
}
void CityGround::recall() {
    for (size_t i=lost.size();i-->0;) cells[lost[i].first]=lost[i].second;
    lost.clear();
}

float CityGround::read(float x, float y, int channel) const {
    if (!w) return 0;
    const float u=clamp((x-left)*cellScale-.5f,0.f,float(w)-1.001f);
    const float v=clamp((y-bottom)*cellScale-.5f,0.f,float(h)-1.001f);
    const int i=int(u), j=int(v), k=8+(j*w+i)*3+channel, r=3*w;
    const float s=u-i, t=v-j; // in the native game's order: a kerb can hang on the last bit
    return (cells[k]*(1-s)+cells[k+3]*s)*(1-t)+(cells[k+r]*(1-s)+cells[k+r+3]*s)*t;
}
float CityGround::rise(float x, float y) const {
    if (!hw) return 0;
    const float u=clamp((x-left)*hillScale-.5f,0.f,float(hw)-1.001f);
    const float v=clamp((y-bottom)*hillScale-.5f,0.f,float(hh)-1.001f);
    const int i=int(u), j=int(v), k=j*hw+i;
    const float s=u-i, t=v-j;
    return (hill[k]*(1-s)+hill[k+1]*s)*(1-t)+(hill[k+hw]*(1-s)+hill[k+hw+1]*s)*t;
}
float CityGround::height(float x, float y) const {
    return rise(x,y)+(read(x,y,1)>128 ? kerb : 0);
}
float CityGround::edge(float x, float y) const { return (read(x,y,1)-128)*.02f; }
int CityGround::surface(float x, float y) const {
    if (!w) return 0;
    const int i=clamp(int((x-left)*cellScale),0,w-1), j=clamp(int((y-bottom)*cellScale),0,h-1);
    const int value=cells[8+3*(j*w+i)+2];
    return value<8 ? value : 0;
}
float CityGround::clearance(float x, float y) const {
    float d=min(5.f,read(x,y,0)*.02f);
    if (w) d=min(d,min(min(x-left,left+w/cellScale-x),min(y-bottom,bottom+h/cellScale-y)));
    return max(0.f,d);
}
space::V3 CityGround::normal(space::V2 p) const {
    constexpr float d=.7f;
    return space::unit(space::V3((rise(p.x-d,p.y)-rise(p.x+d,p.y))/(2*d),
                                 (rise(p.x,p.y-d)-rise(p.x,p.y+d))/(2*d),1));
}
// How far the nearest solid thing is, and the way out of it.
space::Clear CityGround::clear(space::V2 p) const {
    constexpr float reach=5;
    if (!w) return {reach,{}};
    const float u=clamp((p.x-left)*cellScale-.5f,0.f,float(w)-1.001f);
    const float v=clamp((p.y-bottom)*cellScale-.5f,0.f,float(h)-1.001f);
    const int i=int(u), j=int(v), k=8+(j*w+i)*3, r=3*w;
    const float s=u-i, t=v-j, a=cells[k], b=cells[k+3], c=cells[k+r], d=cells[k+r+3];
    const float value=(a*(1-s)+b*s)*(1-t)+(c*(1-s)+d*s)*t, far=min(reach,value*.02f);
    const space::V2 grow{(b-a)*(1-t)+(d-c)*t,(c-a)*(1-s)+(d-b)*s};
    const float l=space::len(grow);
    if (l>.05f) return {far,grow/l};
    if (far>=reach) return {reach,{}};
    // Deep inside, or on a ridge between two walls: the way to the most room close by.
    space::V2 best{0,1};
    float most=-1;
    for (float ring : {.5f,1.5f,4.f}) {
        for (int n=0;n<12;n++) {
            const space::V2 q{std::cos(n*pi/6),std::sin(n*pi/6)};
            const float m=read(p.x+q.x*ring,p.y+q.y*ring,0);
            if (m>most) { most=m; best=q; }
        }
        if (most>value+3) break;
    }
    return {far,best};
}

struct Drive::State {
    motor::Car body;
    motor::Rig rig;
    float aspect=1;
    Lens from, eyes;            // where the door blend began; the walker behind a blended lens
    bool borrowed=false;
    float blend=1, glide=1, door=0;
    float key=2;                // seconds since the key was turned
    // On foot.
    V2 at, sway;
    float high=0, stride=0, swing=0, bob=0;
    bool left=false;
    void restore(Walk& w) { if (borrowed) eyes.apply(w); borrowed=false; }
};

Drive::Drive() : s(new State) {}
Drive::~Drive() = default;

bool Drive::load() {
    if (!ground.load()) return false;
    auto felt=[this](float strength) {
        if (strength<=.25f) return;
        car.impact=max(car.impact,strength);
        bump=max(bump,min(1.f,.2f+strength*.12f));
        s->rig.kick(strength);
    };
    s->body.onImpact=[felt](float k,V3) { felt(k); };
    s->body.onLanding=[this](float k) { s->rig.kick(k); car.landing=max(car.landing,k); bump=max(bump,min(.8f,k*.3f)); };
    s->body.onKerb=[this](float k,int) { car.kerb=max(car.kerb,k); bump=max(bump,min(.6f,k*.25f)); };
    metal=std::make_shared<crash::Ours>(ground);
    metal->posts.forget=[this](V2 at,float r) { ground.forget(at,r); };
    s->body.metal=&metal->metal;
    s->body.smash=&metal->smash;
    metal->wreck.spare=own;
    reset();
    return true;
}

void Drive::mend() {
    if (!metal || (metal->wreck.untouched() && !metal->metal.awake)) return;
    metal->wreck.mend();
    s->body.mend();
}
void Drive::renew() {
    if (!metal) return;
    mend();
    metal->clear();
    ground.recall();
}
void Drive::launch(float x,float y,float yaw,float speed) {
    s->body.put({x,y,ground.height(x,y)},yaw,&ground);
    s->body.launch(V3(forward(yaw)*speed,0));
    publish();
}
int Drive::damage() const { return metal ? metal->metal.version:0; }
bool Drive::ready() const { return driving && s->blend>=.85f && !cold && s->key>1; }
bool Drive::wants() const {
    const auto& h=s->body.controls;
    return max(h.throttle,h.brake)>.25f && h.handbrake<.5f;
}

void Drive::reset() {
    view=own ? 1:0;
    // Facing the marquee from Maya's pavement with the Halden parked to the left.
    spawn(-9.96f,-22.10f,pi/2,false);
    stand(-7.60f,-24.60f,std::atan2(7.60f,24.60f));
    camera.pitch=std::atan2(4.2f-camera.z,std::hypot(camera.x,camera.y));
}

void Drive::ownEyes(bool only) {
    if (only==own) return;
    own=only;
    if (metal) metal->wreck.spare=only;
    if (only) mend(); // the story begins with a whole car, and what it takes on the way never stops it
    onFoot=only ? 0:1;
    orbit=false;
    arm=armLength;
    if (only && view==0) { view=1; s->rig.reset(); }
}

void Drive::spawn(float x,float y,float yaw,bool inside) {
    driving=inside;
    onFoot=own ? 0:1;
    if (own && view==0) view=1;
    car={};
    around.clear();kicks.clear();movers.clear();
    s->body.controls={};
    s->body.occupy(driving && !cold);
    s->body.put({x,y,ground.height(x,y)},yaw,&ground);
    s->key=cold ? 0:2;
    s->rig.look={};
    s->rig.reset();
    publish();
    if (driving) {
        s->blend=s->glide=1; s->door=0; s->borrowed=false; orbit=false;
        camera.reset();
        aim(.001f);
    } else {
        V2 p{x,y};
        p-=right(forward(yaw))*1.6f;
        exitPoint(p.x,p.y);
        stand(p.x,p.y,yaw);
    }
}

void Drive::stand(float x,float y,float yaw) {
    driving=false;
    s->body.occupy(false);
    s->body.controls={0,0,0,1};
    publish();
    s->blend=s->glide=1; s->door=0; s->borrowed=false;
    s->sway={}; s->stride=s->swing=s->bob=0;
    s->high=ground.height(x,y);
    camera.reset();
    camera.x=x; camera.y=y; camera.z=s->high+eyeHeight;
    camera.yaw=facing=yaw; camera.pitch=onFoot ? -.10f:-.02f;
    walked=0; rest=1; arm=armLength; orbit=false;
}

void Drive::follow() {
    s->restore(camera);
    s->from=Lens(camera);
    s->glide=0; s->sway={};
    s->high=ground.height(camera.x,camera.y);
    facing=camera.yaw; rest=0; arm=onFoot ? .3f:armLength;
}

motor::Mover Drive::solid() const {
    const auto& c=s->body;
    motor::Mover m;
    m.at=c.position(); m.yaw=c.yaw(); m.half=c.spec.body/2;
    m.velocity=c.velocity; m.spin=c.yawRate(); m.mass=c.spec.mass;
    return m;
}

void Drive::setTraffic(const std::vector<Obstacle>& obstacles) {
    movers.clear(); around.clear();
    for (const auto& o : obstacles) {
        motor::Mover m;
        m.at={o.x,o.y,ground.height(o.x,o.y)}; m.yaw=o.yaw;
        m.half={o.halfWidth,o.halfLength,.72f}; m.velocity={o.vx,o.vy,0};
        if (space::gap(m.at.plan(),{car.x,car.y})<24) movers.push_back(m);
        around.push_back({m,-1});
    }
}

void Drive::setAspect(float aspect) {
    if (aspect>0) s->aspect=aspect;
}

bool Drive::settled() const { return s->blend>=1 && s->glide>=1; }
float Drive::doorSwing() const { return s->door; }

bool Drive::canEnter() const {
    if (driving || s->blend<1) return false;
    const auto& c=s->body;
    const V2 at=(s->borrowed ? s->eyes.eye:V3{camera.x,camera.y,0}).plan();
    if (space::gap(at,c.world({1.5f,.1f,0}).plan())<1.9f) return true;
    const V2 d=at-c.position().plan(), f=forward(c.yaw());
    return abs(dot(d,right(f)))<c.spec.body.x/2+1.2f && abs(dot(d,f))<c.spec.body.y/2+1.2f;
}

bool Drive::exitPoint(float& x,float& y) const {
    auto open=[&](float side,float along,float room) {
        const V2 p=s->body.world({side,along,0}).plan();
        if (ground.clear(p).distance<=room) return false;
        for (const auto& o : around) if (o.thing<0 && !(off(p,o.box,.30f)==p)) return false;
        x=p.x; y=p.y;
        return true;
    };
    for (float side : {1.42f,-1.42f}) for (float along : {.2f,.9f,-.6f}) if (open(side,along,.34f)) return true;
    // Narrow gaps and posts can block both doors. Never leave Jules in a wall.
    for (float along : {2.98f,-2.98f}) for (float side : {0.f,-.8f,.8f}) if (open(side,along,.34f)) return true;
    return false;
}

bool Drive::canLeave() const { return driving && abs(car.speed)<2.2f && s->blend>=1; }

bool Drive::toggleCar() {
    if (!driving) {
        if (!canEnter()) return false;
        s->from=Lens(lens());
        clearInput();
        s->restore(camera);
        s->blend=0; s->glide=1;
        driving=true; orbit=false; cold=false;
        s->body.occupy(true);
        s->rig.look={}; s->rig.reset();
        s->key=0;
        return true;
    }
    if (!canLeave()) return false;
    s->from=Lens(camera);
    V2 at=s->body.world({1.5f,.1f,0}).plan();
    exitPoint(at.x,at.y);
    const float yaw=car.yaw;
    const Lens from=s->from;
    const float door=s->door;
    clearInput();
    stand(at.x,at.y,yaw);
    s->from=from; s->blend=0; s->door=door;
    s->body.controls={0,0,1,1};
    aim(.0001f);
    return true;
}

void Drive::cycleView() {
    if (!driving) return;
    view=own ? (view==1 ? 2:1) : (view+1)%3;
    s->rig.reset();
    aim(.0001f);
}

void Drive::look(float dx,float dy) {
    if (dx==0 && dy==0) return;
    if (!driving) {
        if (s->borrowed) { s->eyes.yaw=turnOf(s->eyes.yaw+dx*.0025f); s->eyes.pitch=clamp(s->eyes.pitch-dy*.0025f,-1.35f,1.35f); }
        else camera.look(dx,dy);
        return;
    }
    s->rig.drag({dx*.0025f,-dy*.0025f});
}

void Drive::touch(std::uintptr_t id,int phase,float nx,float ny,float aspect) {
    s->restore(camera);
    const float yaw=camera.yaw, pitch=camera.pitch;
    camera.touch(id,phase,nx,ny,aspect);
    if (driving) {
        look(wrap(camera.yaw-yaw)*400,(pitch-camera.pitch)*400);
        camera.yaw=yaw; camera.pitch=pitch;
    }
}

void Drive::clearInput() {
    camera.clearInput();
}

void Drive::cycleFoot(){
    if(driving)return;
    onFoot=own?0:1-onFoot;
    arm=onFoot?.4f:armLength;
    orbit=false;
}

bool Drive::wipersReady() const {
    return driving && !cold && s->key>1.6f;
}

void Drive::walk(float elapsed,const Controls& controls) {
    State& a=*s;
    if (onFoot) camera.pitch=clamp(camera.pitch,-.75f,.85f);
    V2 stick{controls.right+camera.rightAxis(),controls.forward+camera.forwardAxis()};
    const bool analog=controls.analogWalk || camera.stickActive;
    const float amount=len(stick), l=min(1.f,amount);
    if (amount>1) stick=stick/amount;
    // Half way is a walk. All the way is a run. Keys walk until Shift.
    const float run=controls.sprint && l>=.05f ? 1.f:analog ? smooth(.86f,1,l):0.f;
    const float speed=l<.05f ? 0:controls.sprint ? 4.05f:1.75f*min(1.f,l/(analog ? .7f:1.f))+2.3f*run;
    const V2 f=forward(camera.yaw), r=right(f);
    const V2 want=l<.05f ? V2{}:(f*stick.y+r*stick.x)/l*speed*(stick.y<-.2f && !onFoot ? .7f:1.f);
    V2 pace{camera.paceX,camera.paceY};
    pace+=(want-pace)*min(1.f,elapsed*(l<.05f ? 11.f:7.f));
    camera.paceX=pace.x; camera.paceY=pace.y;
    // The body is where the rooms or the story put it, without the last step's sway.
    const V2 at=V2{camera.x,camera.y}-a.sway;
    V2 p=at;
    const float r0=.30f;
    const motor::Mover parked=solid();
    if (a.blend>.6f) {
        V2 left=pace*elapsed;
        for (int n=0;n<4;n++) {
            const float far=len(left);
            const V2 part=far>.12f ? left*(.12f/far):left;
            left-=part;
            p+=part;
            for (int k=0;k<2;k++) {
                const auto c=ground.clear(p);
                if (c.distance<r0) p+=c.away*(r0-c.distance);
                p=off(p,parked,r0);
                for (const auto& o : around) {
                    const V2 q=off(p,o.box,r0);
                    if (q==p) continue;
                    if (o.thing>=0) kicks.push_back({o.thing,pace});
                    p=q;
                }
            }
            if (space::len2(left)<1e-8f) break;
        }
        if (space::gap(p,at)>=1) p=at;
    }
    const float gone=space::gap(p,at);
    const float h=ground.height(p.x,p.y);
    a.high+=(h-a.high)*min(1.f,elapsed*12);
    if (abs(h-a.high)>.6f) a.high=h;
    a.stride+=gone;
    // The body turns to where it is going; the eye may look elsewhere.
    if (len(pace)>.25f) facing=turnOf(facing+turnOf(std::atan2(pace.x,pace.y)-facing)*min(1.f,elapsed*9));
    walked+=gone;
    const float v=gone/elapsed, length=.62f+.13f*max(0.f,v-1.4f);
    rest=clamp(rest+(v>.2f ? -elapsed:elapsed)*4,0,1);
    a.bob+=((v>.3f ? 1:0)-a.bob)*min(1.f,elapsed*6);
    camera.fast=v>2.6f;
    if (a.stride>length) { a.stride=min(a.stride-length,length); a.left=!a.left; }
    a.swing=a.stride/length;

    const float t=(a.swing+(a.left ? 1:0))*pi, k=prefs::on(PrefSteady) ? 0:a.bob;
    a.sway=r*(std::sin(t)*.018f*k);
    camera.x=p.x+a.sway.x; camera.y=p.y+a.sway.y;
    camera.z=a.high+eyeHeight-abs(std::cos(t))*.03f*k;
    camera.roll=std::sin(t)*.0035f*k;
    camera.fov=a.aspect<1 ? 60:58;
}

// Where the picture is taken from: the rig in the car, the walker's eyes or
// over their right shoulder, and the way between when a door has just opened.
void Drive::aim(float elapsed) {
    State& a=*s;
    const bool tall=a.aspect<1;
    if (driving) {
        a.rig.tall=tall; a.rig.steady=prefs::on(PrefSteady); a.rig.view=view;
        if (cold) a.rig.hold();
        a.rig.step(elapsed,a.body,ground);
        Lens l;
        l.eye=a.rig.eye; l.yaw=a.rig.yaw; l.pitch=a.rig.pitch; l.roll=a.rig.roll; l.fov=a.rig.fov;
        if (a.blend<1) {
            l=between(a.from,l,a.blend);
            if (view==0) l.eye.z+=std::sin(a.blend*a.blend*(3-2*a.blend)*pi)*.25f;
        }
        l.apply(camera);
        orbit=false;
        return;
    }
    Lens l(camera);
    orbit=false;
    if (onFoot) {
        const V2 at=V2{camera.x,camera.y}-a.sway, f=forward(camera.yaw), side=right(f);
        const float c=std::cos(camera.pitch);
        const V3 to(f.x*c,f.y*c,std::sin(camera.pitch));
        // How far a lens can go this way before a wall. A post does not count.
        auto room=[&](V2 from,V2 way,float far) {
            float t=0,hit=-1;
            while (t<far) {
                t=min(far,t+.1f);
                if (ground.clear(from+way*t).distance<.16f) {
                    if (hit<0) hit=t;
                    if (t-hit>.4f || t>=far) return max(0.f,hit-.12f);
                } else hit=-1;
            }
            return far;
        };
        // Drawn in where a wall or a car stands behind.
        const float over=min(.42f,room(at,side,.7f)-.2f);
        const V3 hub(at+side*max(0.f,over),a.high+1.46f);
        float free=room(hub.plan(),-f,armLength+(tall ? .7f:0));
        auto behind=[&](const motor::Mover& o) {
            for (int n=1;n<=max(1,int(free/.25f));n++) {
                const float q=n*.25f;
                const V2 p=hub.plan()-to.plan()*q;
                if (!(off(p,o,.2f)==p) && hub.z-to.z*q<o.at.z+o.half.z+.4f) { free=min(free,max(.35f,q-.15f)); return; }
            }
        };
        behind(solid());
        for (const auto& o : around) if (o.thing<0) behind(o.box);
        arm+=(free-arm)*min(1.f,elapsed*(free<arm ? 30.f:2.5f));
        // The rooms take the player over in their own eyes, so the arm is
        // drawn in before the narrow doorway and let out again on the pavement.
        const float gap=std::hypot(max(0.f,abs(at.x)-3.7f),max(0.f,-1.4f-at.y));
        const float out=at.y<1 ? smooth(0,3,gap):1;
        Lens far;
        far.eye=hub-to*arm;
        far.eye.z=max(far.eye.z,ground.height(far.eye.x,far.eye.y)+.3f);
        far.yaw=camera.yaw; far.pitch=camera.pitch; far.fov=tall ? 62:55;
        if (out>=1) l=far;
        else if (out>0) { l.eye=mix(l.eye,far.eye,out); l.roll*=1-out; l.fov=mix(l.fov,far.fov,out); }
        orbit=out>0;
    }
    if (a.blend<1) {
        l=between(a.from,l,a.blend);
        if (view==0) l.eye.z+=std::sin(a.blend*a.blend*(3-2*a.blend)*pi)*.25f;
    }
    if (a.glide<1) l=between(a.from,l,a.glide);
    if (orbit) l.apply(shoulder);
    else if (a.blend<1 || a.glide<1) {
        a.eyes=Lens(camera);
        a.borrowed=true;
        l.apply(camera);
    }
}

void Drive::publish() {
    const auto& b=s->body;
    const V3 p=b.position(), F=b.forward(), R=b.right(), U=b.up();
    car.x=p.x; car.y=p.y; car.z=p.z;
    car.yaw=std::atan2(F.x,F.y);
    car.pitch=std::asin(clamp(F.z,-1,1));
    car.roll=std::atan2(-R.z,U.z);
    car.vx=b.velocity.x; car.vy=b.velocity.y; car.vz=b.velocity.z;
    car.speed=b.speed; car.yawRate=b.yawRate();
    car.rpm=cold ? 0:b.rpm; car.load=b.load; car.steer=b.road();
    car.ahead=b.ahead; car.aside=b.aside; car.slide=b.slide;
    car.scrape=b.scrape; car.rough=b.rough;
    car.gear=b.gear; car.braking=b.braking;
    for (int i=0;i<4;i++) {
        const auto& from=b.wheels[i];
        const V3 shown=b.shownWheel(i);
        Wheel& w=car.wheels[i];
        w.steer=shown.x; w.turned=shown.y; w.travel=shown.z;
        w.spray=from.spray; w.load=from.load; w.slip=from.slip; w.speed=from.speed;
        const V3 at=b.world({i%2==0 ? b.spec.track/2:-b.spec.track/2,
                             i<2 ? b.spec.axle:b.spec.axle+b.spec.wheelbase,shown.z});
        w.x=at.x; w.y=at.y; w.z=at.z;
    }
    car.spin=car.wheels[0].turned;
}

void Drive::update(float elapsed,const Controls& input) {
    if (!(elapsed>0) || !std::isfinite(elapsed)) return;
    elapsed=min(.1f,elapsed);
    State& a=*s;
    a.restore(camera);
    car.impact=car.kerb=car.landing=0;
    a.key+=elapsed;
    const float before=a.blend;
    a.blend=min(1.f,a.blend+elapsed/.95f);
    if (before<.8f && a.blend>=.8f) bump=max(bump,.25f); // the door shuts
    a.glide=min(1.f,a.glide+elapsed/.8f);
    // The door swings while the eye moves between seat and street.
    const float swing=a.blend<1 ? std::sin(min(1.f,a.blend*1.15f)*pi):0;
    a.door+=(max(0.f,swing)-a.door)*min(1.f,elapsed*14);
    const bool running=driving && !cold;
    if (running!=a.body.occupied()) {
        a.body.occupy(running);
        if (running) a.key=0;
    }
    if (running && a.blend>=.85f) {
        motor::Hands h{clamp(input.steer+camera.rightAxis(),-1,1),input.throttle,input.brake,input.handbrake};
        // Dedicated pedals override incidental vertical travel of the steering thumb.
        if (h.throttle<=0 && h.brake<=0) {
            h.throttle=max(0.f,camera.forwardAxis());
            h.brake=max(0.f,-camera.forwardAxis());
        }
        // Let the starter catch first.
        if (a.key<=1) h.throttle=0;
        a.body.controls=h;
    } else if (driving) a.body.controls={0,0,0,1};
    a.body.step(elapsed,ground,movers);
    if (metal) {
        crash::Ours::Now n;
        const auto& b=a.body;
        n.body=b.frame(); n.at=b.position(); n.ahead=b.forward(); n.velocity=b.velocity;
        n.half=b.spec.body/2; n.speed=b.speed; n.turning=b.yawRate();
        metal->step(elapsed,n);
    }
    publish();
    if (!driving) walk(elapsed,input);
    aim(elapsed);
}
