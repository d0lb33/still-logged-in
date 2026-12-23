#include "drive.hpp"
#include "settings.hpp"
#include "assets.hpp"

#include <algorithm>
#include <cmath>
#include <cstring>
#include <utility>

namespace {
using std::abs;
using std::clamp;
using std::max;
using std::min;

constexpr float pi = 3.14159265359f;
constexpr float dt = 1.f / 240;
constexpr float gravity = 9.81f;
constexpr float radius = .31f, wheelbase = 2.65f, track = 1.42f;
constexpr float front = 1.43f, rear = front - wheelbase;
constexpr float mass = 1340, hubMass = 34, sprungMass = mass - 4 * hubMass;
constexpr float halfWidth = .86f, halfLength = 2.375f;
constexpr float idle = 820 * pi / 30;

float wrap(float a) { return std::remainder(a, 2*pi); }
float smooth(float lo, float hi, float x) {
    const float f = clamp((x-lo)/(hi-lo), 0.f, 1.f);
    return f*f*(3-2*f);
}
float mix(float a, float b, float f) { return a + (b-a)*f; }
float beyond(float x, float bound) { return x - clamp(x, -bound, bound); }
float pedalInput(float x) { return std::isfinite(x) ? clamp(x, 0.f, 1.f) : 0; }

struct V {
    float x=0, y=0, z=0;
    V operator+(V b) const { return {x+b.x, y+b.y, z+b.z}; }
    V operator-(V b) const { return {x-b.x, y-b.y, z-b.z}; }
    V operator*(float n) const { return {x*n, y*n, z*n}; }
    V operator/(float n) const { return *this * (1/n); }
    V& operator+=(V b) { return *this = *this + b; }
    V& operator-=(V b) { return *this = *this - b; }
    V flat() const { return {x,y,0}; }
};

float dot(V a, V b) { return a.x*b.x + a.y*b.y + a.z*b.z; }
V cross(V a, V b) { return {a.y*b.z-a.z*b.y, a.z*b.x-a.x*b.z, a.x*b.y-a.y*b.x}; }
float len(V a) { return std::sqrt(dot(a,a)); }
V normal(V a) { return a / max(.000001f, len(a)); }
V forward(float yaw) { return {std::sin(yaw),std::cos(yaw),0}; }
V right(V f) { return {f.y,-f.x,0}; }
V terrainNormal(const CityGround& g, V p) {
    constexpr float d = .7f;
    V n = normal({g.rise(p.x-d,p.y)-g.rise(p.x+d,p.y),
                  g.rise(p.x,p.y-d)-g.rise(p.x,p.y+d), 2*d});
    return n.z > .9f ? n : V{0,0,1};
}
V away(const CityGround& g, V p) {
    V result;
    g.normalAway(p.x,p.y,result.x,result.y);
    return result;
}

// At bumper height the driver has an oriented box. A pedestrian has a circular footprint.
V pedestrianPush(V p, const Obstacle& o, float r) {
    const V d = p-V{o.x,o.y};
    if (abs(d.x)>o.halfWidth+o.halfLength+r || abs(d.y)>o.halfWidth+o.halfLength+r) return {};
    const V f=forward(o.yaw), v=right(f);
    const float x=dot(d,v), y=dot(d,f), a=o.halfWidth+r-abs(x), b=o.halfLength+r-abs(y);
    if (a<=0 || b<=0) return {};
    return a<b ? v*std::copysign(a,x) : f*std::copysign(b,y);
}

float noise(float x, float y) {
    auto sample = [](int a, int b) {
        unsigned h = unsigned(a)*374761393u + unsigned(b)*668265263u;
        h = (h ^ (h>>13))*1274126177u;
        return float((h ^ (h>>16)) & 0xffffu)/32768 - 1;
    };
    const int i = int(std::floor(x)), j = int(std::floor(y));
    const float a=smooth(0,1,x-i), b=smooth(0,1,y-j);
    return mix(mix(sample(i,j),sample(i+1,j),a),mix(sample(i,j+1),sample(i+1,j+1),a),b);
}

struct Material { float grip, bump, drag; };
// In the same order as Ground.swift: tar, paint, setts, slab, grass, boards, metal, water.
constexpr Material wet[] = {{.86f,.0004f,1}, {.66f,.0004f,1}, {.70f,.0034f,1.3f},
                            {.76f,.0010f,1}, {.44f,.0060f,6}, {.58f,.0022f,1.2f},
                            {.52f,.0004f,1}, {.40f,.0010f,9}};

float ratio(int gear) {
    constexpr float gears[] = {-3.45f,3.65f,2.12f,1.42f,1.f,.82f};
    return gears[max(gear,0)] * 3.55f;
}
float torque(float rpm) {
    constexpr float curve[][2] = {{0,70},{800,122},{1500,158},{2500,180},{3500,187},
                                  {4500,183},{5500,174},{6200,156},{6400,60},{6600,0}};
    for (int i=1; i<10; ++i) if (rpm < curve[i][0]) {
        const auto &a = curve[i-1], &b = curve[i];
        return mix(a[1],b[1],(rpm-a[0])/(b[0]-a[0]));
    }
    return 0;
}

float halfFloat(unsigned b) {
    const int exponent = int((b >> 10)&31);
    const float value = std::ldexp(float((b&1023) + (exponent ? 1024 : 0)),max(exponent,1)-25);
    return (b & 32768) ? -value : value;
}
// During a door animation only the rendered eye moves between the two rigs.
// Keep the physical walker, hands and vehicle simulation live throughout.
struct Lens {
    V eye;
    float yaw=0, pitch=0, roll=0, fov=52;
    Lens() = default;
    explicit Lens(const Walk& w) : eye{w.x,w.y,w.z},yaw(w.yaw),pitch(w.pitch),roll(w.roll),fov(w.fov) {}
    void apply(Walk& w) const {
        w.x=eye.x; w.y=eye.y; w.z=eye.z;
        w.yaw=yaw; w.pitch=pitch; w.roll=roll; w.fov=fov;
    }
};

struct DoorMotion {
    Lens start, logical;
    V bend;
    float progress=1;
    bool drawn=false;

    void begin(Lens from,const Walk& to,const CityGround& ground) {
        start=from;
        logical=Lens(to);
        drawn=false;
        progress=1;
        const V ray=logical.eye-start.eye;
        const V side=normal(right(ray));
        // Choose a clear camera arc around the door, avoiding the quay lamp,
        // walls and signs. Use a cut only when the car is tightly boxed in.
        for (float offset : {0.f,.85f,-.85f,1.6f,-1.6f}) {
            bend=side*offset+V{0,0,.37f};
            bool clear=true;
            for (int i=1;i<28;i++) {
                const float t=i/28.f;
                const V p=start.eye+ray*t+bend*(4*t*(1-t));
                if (ground.clearance(p.x,p.y)<.23f) { clear=false; break; }
            }
            if (clear) { progress=0; return; }
        }
    }
    void restore(Walk& camera) {
        if (drawn) logical.apply(camera);
        drawn=false;
    }
    void show(Walk& camera,float seconds) {
        if (progress>=1) return;
        progress+=seconds/.54f;
        if (progress>=1) return;
        logical=Lens(camera);
        const float t=smooth(0,1,progress);
        Lens shot;
        shot.eye=start.eye+(logical.eye-start.eye)*t+bend*(4*t*(1-t));
        shot.yaw=wrap(start.yaw+wrap(logical.yaw-start.yaw)*t);
        shot.pitch=mix(start.pitch,logical.pitch,t);
        shot.roll=mix(start.roll,logical.roll,t);
        shot.fov=mix(start.fov,logical.fov,t);
        shot.apply(camera);
        drawn=true;
    }
};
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
    cellScale=w/(b[2]-b[0]); hillScale=hw/(b[2]-b[0]);
    cells=std::move(grid);
    hill.resize(hw*hh);
    for (int i=0; i<hw*hh; ++i)
        hill[i]=halfFloat(elev[8+i*2]+256u*elev[9+i*2]);
    return true;
}

float CityGround::read(float x, float y, int channel) const {
    if (!w) return 0;
    const float u=clamp((x-left)*cellScale-.5f,0.f,float(w)-1.001f);
    const float v=clamp((y-bottom)*cellScale-.5f,0.f,float(h)-1.001f);
    const int i=int(u), j=int(v), k=8+(j*w+i)*3+channel, r=3*w;
    return mix(mix(cells[k],cells[k+3],u-i),mix(cells[k+r],cells[k+r+3],u-i),v-j);
}
float CityGround::rise(float x, float y) const {
    if (!hw) return 0;
    const float u=clamp((x-left)*hillScale-.5f,0.f,float(hw)-1.001f);
    const float v=clamp((y-bottom)*hillScale-.5f,0.f,float(hh)-1.001f);
    const int i=int(u), j=int(v), k=j*hw+i;
    return mix(mix(hill[k],hill[k+1],u-i),mix(hill[k+hw],hill[k+hw+1],u-i),v-j);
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
void CityGround::normalAway(float x, float y, float& nx, float& ny) const {
    constexpr float d=.085f;
    float a=clearance(x+d,y)-clearance(x-d,y), b=clearance(x,y+d)-clearance(x,y-d);
    const float length=std::hypot(a,b);
    if (length>.001f) { nx=a/length; ny=b/length; return; }
    // At a flat minimum, find a connected direction of escape.
    float best=-1;
    for (float step : {.5f,1.5f,4.f}) {
        for (int i=0;i<12;i++) {
            const V v=forward(i*pi/6);
            const float gap=clearance(x+v.x*step,y+v.y*step);
            if (gap>best) { best=gap; nx=v.x; ny=v.y; }
        }
        if (best>.06f) break;
    }
}

struct Drive::State {
    struct Tire {
        int surface=0;
        float lift=0, hold=1, along=0, across=0, grip=0;
        V patch, direction, normal, bend, force;
    } tires[4];

    // Body pose at the centre of mass. Axes are right, forward, up, in world space.
    V at, velocity, omega, R{1,0,0}, F{0,1,0}, U{0,0,1};
    V base() const { return at-F*.13f-U*.53f; }
    V inverseInertia(V torque) const {
        return R*(dot(R,torque)/2150) + F*(dot(F,torque)/520) + U*(dot(U,torque)/2250);
    }
    float inverseMass(V arm, V n) const {
        return 1/mass + dot(cross(inverseInertia(cross(arm,n)),arm),n);
    }
    void shove(V arm, V impulse) {
        velocity+=impulse/mass;
        omega+=inverseInertia(cross(arm,impulse));
    }
    float bank=0, engine=idle, shift=0, sinceShift=1, reverseWait=0;
    float ignition=2; // Seconds since turning the key. Sandbox starts ready.
    float thumb=0, aid=0, cut=1, pedal=0, brake=0, hand=0, mood=0, sinceHand=9, pulled=0;
    float still=0, quiet=9, room=0, lastJump=0, air=0, fall=0;
    bool asleep=true;
    std::vector<Obstacle> traffic;
    DoorMotion door;

    V head, headVelocity;
    float walkTime=0, bob=0;
    float aspect=1, lookX=0, lookY=0, looked=9, arm=0, armSpeed=0, back=0, backing=0;
    float reach=6.2f, fraction=1, lift=0, sink=0, sinkSpeed=0, lead=0, wide=0, time=0, kick=0;
    float tilt=0, lean=0, glance=0;

    void pedals(Car& car, const Controls& controls, float side);
    void spin(Car& car);
    void tick(Car& car, const CityGround& g, const Controls& controls);
    void walls(Car& car, const CityGround& g);
    void hit(Car& car, const Obstacle& o);
    void publish(Car& car);
    void impact(Car& car, float strength) {
        if (strength>.35f && quiet>.09f) {
            car.impact=max(car.impact,strength);
            kick=max(kick,min(1.f,strength/6));
            quiet=0;
        }
    }
};

// The Halden's five-speed automatic, wet steering assist and Ackermann geometry.
void Drive::State::pedals(Car& c, const Controls& controls, float side) {
    const float v=abs(c.speed);
    const float gas=pedalInput(controls.throttle), stop=pedalInput(controls.brake);
    if (c.gear<0) {
        if ((gas>.1f && c.speed>-.6f) || c.speed>1.5f) {
            c.gear=1; reverseWait=0; sinceShift=0;
        }
    } else if (stop>.1f && gas<.1f && v<.4f && controls.handbrake<.2f) {
        reverseWait+=dt;
        if (reverseWait>.28f) { c.gear=-1; sinceShift=0; shift=0; }
    } else reverseWait=0;
    const float foot=c.gear<0 ? stop*.75f*(1-smooth(7,9.5f,-c.speed)) : gas;
    float pads=c.gear<0 ? gas : stop;
    c.braking=pads>.04f || controls.handbrake>.2f;
    pedal+=clamp(foot-pedal,-dt*9,dt*5.5f);
    if (v<.45f && foot<.03f) pads=max(pads,.4f);
    mood+=(pedal-mood)*dt*(pedal>.9f ? 8.f:2.2f);
    brake+=clamp(pads-brake,-dt*12,dt*8);
    hand+=clamp(pedalInput(controls.handbrake)-hand,-dt*9,dt*12);
    sinceHand=hand>.2f ? 0 : sinceHand+dt;
    pulled=hand>.2f ? pulled+dt : 0;
    sinceShift+=dt;

    if (shift>0) {
        shift-=dt;
        if (shift<=0) sinceShift=0;
    } else if (c.gear>0 && sinceShift>.45f && hand<.2f) {
        float revs=c.speed/radius*ratio(c.gear)*30/pi;
        const float demand=pedal>.9f ? pedal : mood;
        const float up=2350+3450*std::pow(demand,1.3f), down=1250+2350*demand*demand;
        const bool leaning=abs(c.aside)>4.5f || abs(c.slide)>.2f;
        int next=c.gear;
        if (c.gear<5 && revs>up && (!leaning || engine*30/pi>5950)) next++;
        else if (sinceShift>(pedal>.9f ? .45f:1.4f)) {
            while (next>1 && revs<(leaning && next<3 ? 1150:down)) {
                const float target=revs*ratio(next-1)/ratio(next);
                if (target>up*.86f) break;
                --next;
                revs=target;
            }
        }
        if (next!=c.gear) { c.gear=next; shift=.24f; sinceShift=0; }
    }

    const float ask=clamp(controls.steer,-1.f,1.f);
    const float quick=ask*thumb<0 || abs(ask)<abs(thumb) ?
        7-2*smooth(10,30,v) : 5-2.2f*smooth(8,30,v);
    thumb+=clamp(ask-thumb,-dt*quick,dt*quick);
    const float sharp=min(std::tan(.64f)/wheelbase,wet[tires[0].surface].grip*gravity*1.02f/max(v*v,1.f));
    float goal=std::atan(wheelbase*sharp*thumb)+.055f*smooth(4,14,v)*thumb;
    float help=0;
    if (c.speed>3) {
        const float tail=side+(wheelbase-front+.13f)*omega.z;
        const float extra=beyond(std::atan2(tail,c.speed),.10f);
        const float wanted=thumb*c.speed*sharp;
        const float spun=abs(c.yawRate)>abs(wanted) || c.yawRate*wanted<0 ? c.yawRate-wanted : 0;
        help=(extra*.95f-spun*.085f)*.85f*smooth(4,9,c.speed)*(hand>.2f?.25f:1.f);
    }
    aid+=(help-aid)*dt*22;
    goal=clamp(goal+aid,-.64f,.64f);
    if (hand>.2f) goal=mix(goal,std::atan(std::tan(.64f*.8f)*thumb),.6f);
    c.steer+=clamp((goal-c.steer)*dt*30,-dt*5.5f,dt*5.5f);
    for (int i=0; i<2; i++) {
        const float t=std::tan(c.steer);
        c.wheels[i].steer=abs(t)<.0001f ? c.steer :
            std::atan(wheelbase/(wheelbase/t+(i==0?1:-1)*track*.35f));
    }
}

// Run the tyre contact and driveline twice per chassis tick, at 480 Hz.
// Longitudinal and lateral grip share a friction circle, including under braking.
void Drive::State::spin(Car& c) {
    constexpr float h=dt/2, inertia=.95f, flywheel=.17f;
    const float rpm=engine*30/pi;
    const float gas=rpm>6200 ? 0 : pedal*cut*(shift>0?.1f:1.f);
    const float full=torque(rpm);
    const float made=full*gas-(9+.05f*engine)*(1-gas)+clamp((idle-engine)*4,0.f,90.f);
    c.load+=(gas*min(1.f,full/150)-c.load)*h*14;
    const float G=ratio(c.gear);
    const float bite=shift>0 ? 0 : 340*smooth(820*1.04f,2300,rpm)*(1-smooth(.2f,.5f,hand))
                                          *(.1f+.9f*smooth(0,.16f,sinceShift));
    const float axle=(c.wheels[2].speed+c.wheels[3].speed)*.5f;
    const float pull=-(tires[2].force.x+tires[3].force.x)*radius;
    const float gap=(engine+h*made/flywheel)-(axle+h*pull/(2*inertia))*G;
    const float through=clamp(gap/(h*(1/flywheel+G*G/(2*inertia))+1.f/45),-bite,bite);
    engine=max(0.f,engine+(made-through)/flywheel*h);
    if (shift>0) engine+=(max(abs(axle*G),idle)-engine)*h*16;
    const float out=through*G*(through*G*axle>0?.89f:1.f);
    const float lock=90+abs(out)*.12f;
    const float diff=clamp((c.wheels[2].speed-c.wheels[3].speed)/(h*2/inertia+1.f/60),-lock,lock);
    float wild=0;
    for (int i=0; i<4; ++i) {
        Wheel& w=c.wheels[i];
        Tire& t=tires[i];
        const float turn=(i<2 ? 0.f : out*.5f+(i==2?-diff:diff))-t.force.x*radius;
        const float pads=2450*(i<2?.67f:.33f)*brake*t.hold+(i>1?1700*hand:0)+
                         .013f*wet[t.surface].drag*w.load*radius;
        w.speed=clamp(beyond(w.speed+turn/inertia*h,pads/inertia*h),-260.f,260.f);

        const float roll=abs(w.speed)*radius, py=.125f*(i<2?1.f:.86f);
        const V slip={w.speed*radius-t.along,-t.across};
        const float sliding=len(slip);
        t.bend.x=(t.bend.x+slip.x*h)/(1+h*roll/.20f);
        t.bend.y=(t.bend.y+slip.y*h)/(1+h*roll/.34f);
        V b{t.bend.x/(.20f*.095f),t.bend.y/(.34f*py)};
        const float size=len(b);
        if (size>1) { b=b/size; t.bend=t.bend/size; }
        const float over=len({slip.x/.095f,slip.y/py})/max(roll,1.f);
        w.slip=w.load>40 ? over:0;
        const float k=min(size,1.f);
        const float f=std::sin(1.4f*std::atan(2.08f*k))*(1-.12f*smooth(1.2f,4.5f,over));
        V way=k>.00001f ? b/k : V{};
        const float gone=smooth(1.5f,5,over);
        if (gone>0 && sliding>.01f) way=normal(way*(1-gone)+slip*(gone/sliding));
        t.force=way*(f*t.grip);
        const float slow=1-smooth(.3f,2.5f,len({t.along,t.across}));
        if (slow>0) t.force+=V{slip.x*(w.speed==0?4200.f:900.f),slip.y*4200}*slow;
        const float push=len(t.force);
        if (push>t.grip) t.force=t.force*(t.grip/push);

        const float lead=t.along>=0 ? -slip.x:slip.x, going=abs(t.along);
        const float grab=clamp((lead/max(going,1.f)/.095f-.85f)/.7f,0.f,1.f)*smooth(1.5f,4,going);
        t.hold+=clamp(1-grab-t.hold,-h*40,h*12);
        w.turned+=w.speed*h;
        if (abs(w.turned)>600) w.turned=wrap(w.turned);
        const float film=t.surface==4 || t.surface==5 ? .3f:1.f;
        w.spray=w.load>40 ? film*min(1.f,smooth(3,26,going)+smooth(1,9,abs(slip.x))*.7f+
                                                  smooth(2,9,abs(t.across))*.4f):0;
        if (i>1) wild=max(wild,w.load>40 ? abs(slip.x)/max(going,2.2f)/.095f : 1.5f);
    }
    const float intended=smooth(.1f,.25f,abs(c.slide))*smooth(.5f,.8f,pedal);
    const float goal=1-.75f*(1-.65f*intended)*clamp((wild-1)/1.6f,0.f,1.f)*(hand>.2f?.3f:1.f);
    cut+=clamp(goal-cut,-h*14,h*3.5f);
}

void Drive::State::tick(Car& c, const CityGround& g, const Controls& controls) {
    const float side=dot(velocity,R), speed=len(velocity);
    c.speed=dot(velocity,F);
    c.yawRate=-omega.z;
    c.slide=speed>1.5f ? std::atan2(side,abs(c.speed)):0;
    pedals(c,controls,side);
    quiet+=dt;
    if (asleep && controls.throttle<=.02f && controls.brake<=.1f) {
        engine+=(idle-engine)*dt*3;
        c.load*=.98f;
        c.rough*=.98f;
        c.scrape=0;
        return;
    }
    asleep=false;

    constexpr float barRate[2]={14000,5000}, stiffness[2]={25000,26500};
    constexpr float bump[2]={1750,1800}, rebound[2]={2900,3000};
    constexpr float frontLoad=(.13f-rear)/wheelbase;
    constexpr float rest[2]={frontLoad*sprungMass*gravity/2,(1-frontLoad)*sprungMass*gravity/2};
    constexpr float tireSpring=195000, freeRadius=radius+mass*gravity/(4*tireSpring);
    const float bar[2]={(c.wheels[0].travel-c.wheels[1].travel)*barRate[0],
                        (c.wheels[2].travel-c.wheels[3].travel)*barRate[1]};
    int contacts=0;
    float vertical=0, rough=0;
    V push,twist;
    for (int i=0; i<4; ++i) {
        Wheel& w=c.wheels[i];
        Tire& t=tires[i];
        const int axle=i/2;
        const float left=i%2==0 ? 1.f:-1.f;
        const V arm=R*(-left*track*.5f)+F*((axle==0 ? front:rear)-.13f)+U*(radius+w.travel-.53f);
        const V axleCenter=at+arm, mountingVelocity=velocity+cross(omega,arm);
        const float mount=dot(mountingVelocity,U);
        const V head=F*std::cos(w.steer)+R*std::sin(w.steer);
        const V flat=normal(head.flat()), beside=right(flat);
        const V p=axleCenter.flat();
        const float h0=g.height(p.x,p.y);
        t.surface=g.surface(p.x,p.y);
        t.normal=terrainNormal(g,p);
        const Material m=wet[t.surface];
        const float tread=m.bump*(noise(p.x*7.3f,p.y*7.3f)*.65f+noise(p.x*2.9f+9,p.y*2.9f+4)*.9f);
        rough+=m.bump*min(speed,20.f)*12;

        // Contact on a continuous slope, or against the leading edge of a real kerb.
        constexpr float sample=radius*.93f;
        const float slope=-dot(t.normal,flat)/t.normal.z;
        auto level=[&](V dir,float dist) { return g.height(p.x+dir.x*dist,p.y+dir.y*dist); };
        const float fore=level(flat,sample), aft=level(flat,-sample);
        const bool step=abs(fore-h0-sample*slope)>.05f || abs(aft-h0+sample*slope)>.05f;
        const float under=step ? h0 : .5f*h0+.25f*(fore+aft);
        const float deep=freeRadius-(axleCenter.z-under-tread)*t.normal.z;
        V force;
        if (deep>0) force+=t.normal*clamp(tireSpring*deep-450*t.lift,0.f,26000.f);
        if (step) for (float d : {sample,-sample}) {
            float top=d>0 ? fore:aft;
            if (top-h0-slope*d<=.05f) continue;
            float lo=0,hi=d;
            for (int n=0;n<5;++n) {
                const float mid=(lo+hi)*.5f, h=level(flat,mid);
                if (h-h0-slope*mid>.03f) { hi=mid; top=h; } else lo=mid;
            }
            const float up=max(axleCenter.z-top,.02f), length=std::hypot(hi,up);
            if (length<freeRadius) {
                force+=(V{0,0,up}-flat*hi)*(min(tireSpring*(freeRadius-length),24000.f)/length);
                kick=max(kick,min(.45f,speed*abs(hi)/length*.07f));
            }
        }
        for (float d : {.10f,-.10f}) {
            const float h=level(beside,d);
            if (h-h0<=.05f || h>=axleCenter.z) continue;
            float lo=0,hi=d;
            for (int n=0;n<4;++n) {
                const float mid=(lo+hi)*.5f;
                if (level(beside,mid)-h0>.03f) hi=mid;
                else lo=mid;
            }
            const float across=dot(mountingVelocity,beside)*(d>0?1.f:-1.f);
            const float reaction=clamp(90000*(.1f-abs(hi))+1500*max(across,0.f),0.f,9000.f);
            force-=beside*std::copysign(reaction,d);
        }

        const float give=t.lift-mount;
        float spring=rest[axle]+stiffness[axle]*w.travel+left*bar[axle]+
                     (give>0 ? bump[axle]:rebound[axle])*give;
        if (w.travel>.085f) {
            const float e=w.travel-.085f;
            spring+=130000*e+1800000*e*e+2500*give;
        }
        if (w.travel<-.095f) spring+=90000*(w.travel+.095f)+1500*give;
        spring=clamp(spring,-9000.f,42000.f);
        const float link=clamp(t.force.y*left*.13f/(track*.5f)+(axle==0?-t.force.x:t.force.x)*.12f,
                               -3000.f,3000.f);
        const float straight=dot(force,U);
        t.lift+=((straight-spring-link)/hubMass-gravity*U.z)*dt;
        w.travel=clamp(w.travel+(t.lift-mount)*dt,-.145f,.155f);
        vertical+=spring+link;
        const V lateral=force-U*straight;
        push+=lateral;
        twist+=cross(arm,U*(spring+link)+lateral);
        w.load=max(0.f,straight);
        if (w.load>40) ++contacts;
        t.patch={p.x,p.y,h0};
        t.direction=normal(head-t.normal*dot(head,t.normal));
        const V v=velocity+cross(omega,t.patch-at);
        t.along=dot(v,t.direction);
        t.across=dot(v,cross(t.direction,t.normal));
        t.grip=m.grip*clamp(1+.10f*(1-w.load/(mass*gravity*.25f)),.72f,1.12f)*w.load;
    }
    spin(c); spin(c);
    for (const auto& t : tires) {
        const V force=t.direction*t.force.x+cross(t.direction,t.normal)*t.force.y;
        push+=force;
        twist+=cross(t.patch-at,force);
    }
    push-=velocity*(speed*.5f*1.22f*.90f);
    c.rough+=(min(rough*.25f,1.f)-c.rough)*dt*6;

    // Anti-spin assist softens as the handbrake is pulled or the rear wheels slide on power.
    if (contacts>2 && c.speed>5) {
        const float over=beyond(c.yawRate,wet[tires[2].surface].grip*gravity*1.12f/c.speed);
        const float off=beyond(c.slide,.14f+.26f*smooth(.4f,.8f,pedal));
        const float ease=smooth(0,.35f,sinceHand)*.6f*smooth(4,9,c.speed);
        const float swing=(c.yawRate-c.aside/c.speed)*3*smooth(12,30,c.speed);
        twist.z+=clamp(over*4-off*4+swing,-4.5f,4.5f)*2250*ease;
    }
    if (hand>.3f && contacts>2 && abs(thumb)>.2f && speed>2.5f && c.yawRate*(thumb>0?1:-1)<2.2f)
        twist.z-=thumb*smooth(.35f,.8f,pulled)*1.6f*2250;
    if (U.z<.94f) {
        twist+=cross(U,{0,0,1})*(smooth(.06f,.4f,1-U.z)*520*7)-omega.flat()*(520*.8f);
    }

    const float hard=dot(push,U);
    velocity+=(V{0,0,-gravity}+U*((vertical+hard)/sprungMass)+(push-U*hard)/mass)*dt;
    omega+=inverseInertia(twist)*dt;
    if (contacts==0) { omega=omega*std::exp(-dt*.8f); air+=dt; fall=-velocity.z; }
    else {
        if (air>.12f) { kick=max(kick,min(1.f,max(fall,0.f)/6)); impact(c,fall*.5f); }
        air=0;
    }
    at+=velocity*dt;
    // Exponential rotation followed by an orthonormalization to prevent drift.
    const V step=omega*dt;
    auto turn=[&](V v) {
        const V tangent=cross(step,v);
        return v+tangent+cross(step,tangent)*.5f;
    };
    F=normal(turn(F));
    R=normal(cross(F,turn(U)));
    U=cross(R,F);

    walls(c,g);
    for (const auto& obstacle : traffic) hit(c,obstacle);
    // Belly contact dampens the bounce when a deep curb gets under the sill.
    for (int i=0;i<4;i++) {
        const V arm=R*(i&1?.78f:-.78f)+F*((i&2?2.275f:-2.275f)-.13f)-U*.31f;
        const V p=at+arm;
        const float depth=g.height(p.x,p.y)-p.z;
        if (depth<=0) continue;
        const V v=velocity+cross(omega,arm), up{0,0,1};
        const float normalForce=max(0.f,(min(depth*8,.8f)-v.z)/inverseMass(arm,up));
        shove(arm,up*normalForce);
        if (len(v.flat())>.01f) {
            const V dir=normal(v.flat());
            shove(arm,dir*(-min(normalForce*.4f,len(v.flat())/inverseMass(arm,dir))));
        }
        if (-v.z>1.2f) impact(c,-v.z*.5f);
    }
    const bool parked=dot(velocity,velocity)<.0025f && dot(omega,omega)<.0016f &&
        controls.throttle<=.02f && controls.brake<=.1f && contacts>2;
    still=parked ? still+dt : 0;
    if (still>.7f) {
        asleep=true;
        velocity=omega={};
        for (int i=0; i<4; i++) { c.wheels[i].speed=c.wheels[i].spray=0; tires[i].lift=0; }
    }
}

// Sweep the rounded bumper against the baked signed-distance field. The smallest
// free distance budgets subsequent motion so an open road needs few queries.
void Drive::State::walls(Car& c, const CityGround& g) {
    c.scrape*=.985f;
    room-=(len(velocity)+len(omega)*2.6f)*dt;
    if (room>0) return;
    struct Contact {
        V arm, n;
        float deep, goal, impulse=0, rub=0;
    };
    constexpr float disc=.24f, wide=halfWidth-disc, reach=halfLength-disc;
    Contact touches[38];
    int count=0;
    float free=5;
    auto check=[&](float x,float y) {
        const V arm=R*x+F*(y-.13f)-U*.05f, p=at+arm;
        const float gap=g.clearance(p.x,p.y);
        free=min(free,gap-disc);
        if (gap>=disc) return;
        const V n=away(g,p), hit=arm-n*disc;
        const float into=-dot(velocity+cross(omega,hit),n);
        touches[count++]={hit,n,disc-gap,into>.6f ? into*(.05f+.20f*std::exp(-into/3)):0};
    };
    for (int i=0;i<=5;i++) {
        const float x=wide*(2*i/5.f-1);
        check(x,reach); check(x,-reach);
    }
    for (int i=1;i<14;i++) {
        const float y=reach*(2*i/14.f-1);
        check(-wide,y); check(wide,y);
    }
    room=max(0.f,free-.025f);
    if (!count) return;
    V shift;
    for (int pass=0; pass<4; pass++) {
        float worst=.002f;
        V next;
        for (int i=0; i<count; i++) {
            const auto& t=touches[i];
            const float depth=t.deep-dot(shift,t.n);
            if (depth>worst) { worst=depth; next=t.n*(depth-.001f); }
        }
        shift+=next;
    }
    at+=len(shift)>.3f ? normal(shift)*.3f : shift;
    const V before=velocity;
    for (int pass=0;pass<6;pass++) for (int i=0;i<count;i++) {
        auto& t=touches[i];
        const float v=dot(velocity+cross(omega,t.arm),t.n);
        const float impulse=max(-t.impulse,(t.goal-v)/inverseMass(t.arm,t.n));
        t.impulse+=impulse;
        shove(t.arm,t.n*impulse);
        const V tangent=right(t.n);
        const float speed=dot(velocity+cross(omega,t.arm),tangent), bound=.24f*t.impulse;
        const float k=clamp(t.rub-speed/inverseMass(t.arm,tangent),-bound,bound)-t.rub;
        t.rub+=k;
        shove(t.arm,tangent*k);
        if (pass==5 && t.impulse>0) c.scrape=max(c.scrape,abs(speed));
    }
    omega.z=clamp(omega.z,-3.6f,3.6f);
    impact(c,len(velocity-before));
}

// Traffic owns its own motion. Resolve our half of a moving-box collision using
// relative speed and a point of contact averaged from the overlapping corners.
void Drive::State::hit(Car& c, const Obstacle& o) {
    const V a=base().flat(), b{o.x,o.y}, d=a-b;
    if (dot(d,d)>36+4*(o.halfWidth*o.halfWidth+o.halfLength*o.halfLength)) return;
    const V f=normal(F.flat()), r=right(f), g=forward(o.yaw), s=right(g), vel{o.vx,o.vy};
    float best=1e8f, deep=0;
    V n;
    for (V axis:{f,r,g,s}) {
        const float ra=abs(dot(r,axis))*halfWidth+abs(dot(f,axis))*halfLength;
        const float rb=abs(dot(s,axis))*o.halfWidth+abs(dot(g,axis))*o.halfLength;
        const float mag=dot(d,axis), depth=ra+rb-abs(mag);
        if (depth<=0) return;
        const V dir=mag<0 ? axis*(-1):axis;
        const float score=depth+max(0.f,dot(velocity-vel,dir))*.02f;
        if (score<best) { best=score; n=dir; deep=depth; }
    }
    V sum;
    int count=0;
    for (int i=0;i<4;i++) {
        const float x=i&1 ? 1.f:-1.f, y=i&2 ? 1.f:-1.f;
        const V p=a+r*(x*halfWidth)+f*(y*halfLength);
        if (abs(dot(p-b,s))<o.halfWidth+.02f && abs(dot(p-b,g))<o.halfLength+.02f) {
            sum+=p; ++count;
        }
        const V q=b+s*(x*o.halfWidth)+g*(y*o.halfLength);
        if (abs(dot(q-a,r))<halfWidth+.02f && abs(dot(q-a,f))<halfLength+.02f) {
            sum+=q; ++count;
        }
    }
    const V arm=(count ? sum/float(count) : (a+b)*.5f)-at.flat()-V{0,0,.04f};
    at+=n*min(deep,.25f);
    room=0;
    const float into=-dot(velocity+cross(omega,arm)-vel,n);
    if (into<=0) return;
    const float impulse=into*(1.05f+.20f*std::exp(-into/3))/inverseMass(arm,n);
    shove(arm,n*impulse);
    const V tangent=right(n);
    const float k=-dot(velocity+cross(omega,arm)-vel,tangent)/inverseMass(arm,tangent);
    shove(arm,tangent*clamp(k,-.3f*impulse,.3f*impulse));
    omega.z=clamp(omega.z,-3.6f,3.6f);
    impact(c,impulse/mass);
}

void Drive::State::publish(Car& c) {
    const V p=base();
    c.x=p.x; c.y=p.y; c.z=p.z;
    c.yaw=std::atan2(F.x,F.y);
    c.pitch=std::asin(clamp(F.z,-1.f,1.f));
    c.roll=std::atan2(-R.z,U.z);
    c.vx=velocity.x; c.vy=velocity.y; c.vz=velocity.z;
    c.speed=dot(velocity,F); c.yawRate=-omega.z;
    c.rpm=engine*30/pi; c.spin=c.wheels[0].turned;
    for (int i=0;i<4;i++) {
        Wheel& w=c.wheels[i];
        const V contact=p+R*(i%2==0?-track*.5f:track*.5f)+F*(i<2?front:rear)+U*w.travel;
        w.x=contact.x; w.y=contact.y; w.z=contact.z;
    }
}

Drive::Drive() : s(new State) {}
Drive::~Drive() = default;

bool Drive::load() {
    if (!ground.load()) return false;
    reset();
    return true;
}

void Drive::reset() {
    view=0;
    // Facing the marquee from Maya's pavement with the Halden parked to the left.
    spawn(-9.96f,-22.10f,pi/2,false);
    camera.x=-7.60f; camera.y=-24.60f;
    camera.z=ground.height(camera.x,camera.y)+1.62f;
    camera.yaw=std::atan2(-camera.x,-camera.y);
    camera.pitch=std::atan2(4.2f-camera.z,std::hypot(camera.x,camera.y));
}

void Drive::spawn(float x,float y,float yaw,bool inside) {
    facing=yaw;walked=0;rest=1;arm=0;orbit=false;onFoot=0;
    auto traffic=std::move(s->traffic);
    const float aspect=s->aspect;
    *s=State{};
    s->traffic=std::move(traffic);
    s->aspect=aspect;
    car={};
    camera.reset();
    driving=inside;
    const V f=forward(yaw), r=right(f);
    auto road=[&](float along,float lateral) {
        const V p=V{x,y}+f*along+r*lateral;
        return ground.height(p.x,p.y);
    };
    const float fl=road(front,-track/2), fr=road(front,track/2);
    const float rl=road(rear,-track/2), rr=road(rear,track/2);
    const float dz=(fr+fl-rr-rl)*.5f/wheelbase, lean=(fr+rr-fl-rl)*.5f/track;
    s->U=normal(V{0,0,1}-f*dz-r*lean);
    s->F=normal(f+V{0,0,dz});
    s->R=cross(s->F,s->U);
    const float z=((fr+fl)*(-rear)+(rr+rl)*front)*.5f/wheelbase;
    s->at=V{x,y,z}+s->F*.13f+s->U*.53f;
    s->publish(car);
    if (cold) { s->ignition=0; car.rpm=0; }
    for (auto& w : car.wheels) w.load=mass*gravity*.25f;
    if (driving) rig(0,true);
    else {
        car.rpm=0;
        camera.x=x-r.x*1.6f; camera.y=y-r.y*1.6f;
        exitPoint(camera.x,camera.y);
        camera.z=ground.height(camera.x,camera.y)+1.62f;
        camera.yaw=yaw; camera.pitch=-.055f;
    }
}

void Drive::setTraffic(const std::vector<Obstacle>& obstacles) {
    s->traffic.clear();
    for (const auto& o : obstacles) {
        const float x=o.x-(driving ? car.x:camera.x), y=o.y-(driving ? car.y:camera.y);
        if (x*x+y*y<24*24 && o.halfWidth>0 && o.halfLength>0) s->traffic.push_back(o);
    }
}

void Drive::setAspect(float aspect) {
    if (aspect>0) s->aspect=aspect;
}

static bool clearApproach(const CityGround& ground, const Car& car, V p) {
    const V f=forward(car.yaw), delta{p.x-car.x,p.y-car.y};
    const float side=dot(right(f),delta), ahead=dot(f,delta);
    const float gap=std::hypot(max(0.f,abs(side)-halfWidth),max(0.f,abs(ahead)-halfLength));
    if (gap>1.85f) return false;
    // A railing or wall still counts even if the seat is within arm's reach.
    const V end=right(f)*clamp(side,-halfWidth,halfWidth)+f*clamp(ahead,-halfLength,halfLength);
    for (float t=.1f;t<1;t+=.1f) {
        const V p=V{car.x,car.y}+delta*(1-t)+end*t;
        if (ground.clearance(p.x,p.y)<.14f) return false;
    }
    return true;
}

bool Drive::canEnter() const {
    const V player=s->door.drawn ? s->door.logical.eye : V{camera.x,camera.y};
    return !driving && clearApproach(ground,car,player);
}

bool Drive::exitPoint(float& x,float& y) const {
    const V f=forward(car.yaw), side=right(f);
    auto tryExit=[&](float across,float along) {
        const V p=V{car.x,car.y}+side*across+f*along;
        if (ground.clearance(p.x,p.y)<.34f || !clearApproach(ground,car,p)) return false;
        for (const auto& o : s->traffic) if (len(pedestrianPush(p,o,.36f))>.001f) return false;
        x=p.x; y=p.y;
        return true;
    };
    for (float across : {-1.52f,1.52f})
        for (float along : {-.2f,-.9f,.6f,1.6f,-1.65f}) if (tryExit(across,along)) return true;
    // Narrow gaps and posts can block the normal door positions.
    for (float along : {-2.98f,2.98f})
        for (float across : {0.f,-.8f,.8f}) if (tryExit(across,along)) return true;
    return false;
}

bool Drive::canLeave() const {
    float x,y;
    return driving && len(s->velocity)<2.2f && exitPoint(x,y);
}

bool Drive::toggleCar() {
    const Lens from(camera);
    if (!driving) {
        if (!canEnter()) return false;
        clearInput();
        driving=true;
        s->lookX=s->lookY=0;
        s->engine=idle; car.rpm=cold?0:820;
        s->ignition=cold?0:2;
        rig(0,true);
        if (view==0) s->door.begin(from,camera,ground);
        return true;
    }
    float x,y;
    if (!canLeave() || !exitPoint(x,y)) return false;
    const float yaw=car.yaw;
    spawn(car.x,car.y,yaw,false);
    // Face slightly toward the parked car, leaving the street ahead visible.
    camera.x=x; camera.y=y;
    camera.z=ground.height(x,y)+1.62f;
    const float toward=std::atan2(car.x-x,car.y-y);
    camera.yaw=wrap(yaw+wrap(toward-yaw)*.45f);
    camera.pitch=-.14f;
    if (view==0) s->door.begin(from,camera,ground);
    return true;
}

void Drive::cycleView() {
    if (!driving) return;
    s->door={};
    view=(view+1)%3;
    s->lookX=s->lookY=0;
    rig(0,true);
}

void Drive::look(float dx,float dy) {
    if (dx==0 && dy==0) return;
    if (!driving) { s->door.restore(camera); camera.look(dx,dy); return; }
    s->lookX=wrap(s->lookX+dx*.0025f);
    s->lookY=clamp(s->lookY-dy*.0025f,-.60f,.70f);
    s->looked=0;
}

void Drive::touch(std::uintptr_t id,int phase,float nx,float ny,float aspect) {
    s->door.restore(camera);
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
    onFoot=(onFoot+1)%3;
    if(onFoot==1){facing=camera.yaw;arm=0;camera.pitch=-.10f;}
    if(onFoot==2)camera.pitch=-.025f;
    orbit=false;
}
void Drive::walk(float elapsed,const Controls& controls) {
    const float x=controls.right+camera.rightAxis(), y=controls.forward+camera.forwardAxis();
    const float amount=std::hypot(x,y);
    const bool analog=controls.analogWalk || camera.stickActive;
    // Match Roam's thumb curve. A short push walks, then the outer 14% blends
    // into a run. Holding Sprint can reach the same pace with a shorter push.
    const bool moving=amount>=.05f;
    const float walkSpeed=1.75f*min(1.f,amount/(analog ? .70f:1.f));
    const float runBlend=controls.sprint ? 1.f:analog ? smooth(.86f,1.f,amount):0.f;
    const float speed=moving ? mix(walkSpeed,4.05f,runBlend):0.f;
    const V f=forward(camera.yaw),r=right(f);
    const float reverse=y<-.2f*max(1.f,amount) ? .7f:1.f;
    const V target=(f*y+r*x)*(speed*reverse/max(.05f,amount));
    V motion{camera.paceX,camera.paceY};
    motion+=(target-motion)*min(1.f,elapsed*(moving ? 7.f:11.f));
    camera.paceX=motion.x;camera.paceY=motion.y;
    const int steps=int(std::ceil(elapsed*120));
    const float h=elapsed/steps;
    constexpr float size=.29f;
    const Obstacle parked{car.x,car.y,car.yaw,halfWidth,halfLength};
    V pos{camera.x,camera.y};
    float distance=0;
    for (int step=0;step<steps;step++) {
        V p=pos+motion*h;
        for (int pass=0;pass<3;pass++) {
            const float gap=ground.clearance(p.x,p.y);
            if (gap<size) p+=away(ground,p)*(size-gap+.001f);
            p+=pedestrianPush(p,parked,size);
            for (const auto& o : s->traffic) p+=pedestrianPush(p,o,size);
        }
        if (ground.clearance(p.x,p.y)>=size-.025f) {
            distance+=len(p-pos);
            pos=p;
        }
    }
    const float pace=distance/elapsed;
    const float stride=.62f+.13f*max(0.f,pace-1.4f);
    camera.fast=pace>2.6f;
    s->walkTime=wrap(s->walkTime+distance*pi/stride);
    s->bob+=((pace>.3f && !prefs::on(PrefSteady) ? 1:0)-s->bob)*min(1.f,elapsed*6);
    camera.x=pos.x; camera.y=pos.y;
    const float high=ground.height(pos.x,pos.y)+1.62f-.027f*s->bob*abs(std::cos(s->walkTime));
    camera.z+=(high-camera.z)*(1-std::exp(-elapsed*15));
    camera.roll=std::sin(s->walkTime)*.0035f*s->bob;
    camera.fov=s->aspect<1 ? 57:52;
    walked+=distance;
    rest=clamp(rest+(pace>.2f?-1:1)*elapsed*3.5f,0.f,1.f);
    if(pace>.2f)facing+=wrap(std::atan2(motion.x,motion.y)-facing)*min(1.f,elapsed*9);
    orbit=false;
    if(!onFoot)return;
    // Keep interaction tests at the player, even when the lens meets a wall.
    const bool close=onFoot==2;
    const float angle=clamp(camera.pitch,-.75f,.85f);
    const float reach=close?.86f:(s->aspect<1?3.35f:2.75f);
    const V pivot{pos.x,pos.y,ground.height(pos.x,pos.y)+(close?1.58f:1.43f)};
    const V ray=f*(-std::cos(angle))+V{0,0,-std::sin(angle)};
    auto blocked=[&](V q){
        if(ground.clearance(q.x,q.y)<.16f || q.z<ground.height(q.x,q.y)+.26f)return true;
        if(q.z<car.z+1.62f && len(pedestrianPush(q,parked,.16f))>.001f)return true;
        for(const auto& o:s->traffic)if(len(pedestrianPush(q,o,.16f))>.001f)return true;
        return false;
    };
    V hub=pivot;
    for(int j=0;j<(close?1:6);++j){
        V next=hub+r*.065f;
        if(blocked(next))break;
        hub=next;
    }
    float free=reach;
    for(float t=.10f;t<reach+.08f;t+=.08f)if(blocked(hub+ray*t)){free=max(0.f,t-.1f);break;}
    arm=arm==0?free:min(free,arm+(free-arm)*min(1.f,elapsed*4));
    if(arm<.62f)return;
    // Draw the shoulder camera in before entering the narrow doorway.
    // Keep the user's chosen view and ease it back out on the pavement.
    float gap=std::hypot(max(0.f,abs(pos.x)-3.7f),max(0.f,-1.4f-pos.y));
    float blend=pos.y<1.f?smooth(0.f,3.f,gap):1.f;
    if(blend<.001f)return;
    V eye=V{camera.x,camera.y,camera.z}*(1-blend)+(hub+ray*arm)*blend;
    shoulder.x=eye.x;shoulder.y=eye.y;shoulder.z=eye.z;
    shoulder.yaw=camera.yaw;shoulder.pitch=angle;shoulder.roll=0;
    shoulder.fov=mix(camera.fov,close?38.f:(s->aspect<1?62.f:55.f),blend);
    shoulder.pitch=mix(camera.pitch,angle,blend);shoulder.roll=camera.roll*(1-blend);
    orbit=true;
}

bool Drive::wipersReady() const {
    return driving && !cold && s->ignition>1.6f;
}

void Drive::update(float elapsed,const Controls& input) {
    if (!(elapsed>0) || !std::isfinite(elapsed)) return;
    elapsed=min(.1f,elapsed);
    s->time+=elapsed;
    car.impact=0;
    s->door.restore(camera);
    if (!driving) {
        walk(elapsed,input);
        s->door.show(camera,elapsed);
        return;
    }
    if (cold) {
        // Park without resetting the view or the player's look input.
        if (s->ignition>0) {
            s->ignition=0;
            s->asleep=true;
            s->velocity=s->omega={};
            s->engine=idle;
            s->pedal=s->brake=s->shift=s->reverseWait=s->still=0;
            car.gear=1;
            car.load=car.ahead=car.aside=car.slide=car.scrape=0;
            car.braking=false;
            for (auto& w:car.wheels) w.speed=w.spray=w.slip=0;
            for (auto& t:s->tires) t.lift=0;
            s->publish(car);
        }
        car.rpm=0;
        rig(elapsed,false);
        s->door.show(camera,elapsed);
        return;
    }
    s->ignition=min(2.f,s->ignition+elapsed);
    Controls controls=input;
    controls.steer=clamp(controls.steer+camera.rightAxis(),-1.f,1.f);
    // Dedicated pedals override incidental vertical travel of the steering thumb.
    if (controls.throttle<=0 && controls.brake<=0) {
        controls.throttle=max(0.f,camera.forwardAxis());
        controls.brake=max(0.f,-camera.forwardAxis());
    }
    // Let the starter catch before either pedal can engage a gear.
    if (s->ignition<=1) controls.throttle=controls.brake=0;
    const V before=s->velocity;
    s->bank+=elapsed;
    int ticks=0;
    while (s->bank>=dt) {
        s->bank-=dt;
        ++ticks;
        s->tick(car,ground,controls);
        if (!(dot(s->velocity,s->velocity)<120*120 && dot(s->omega,s->omega)<40*40) ||
            s->U.z<.45f || s->at.z<ground.height(s->at.x,s->at.y)-1) {
            // Recover an extreme rollover at the last displayed position.
            spawn(car.x,car.y,car.yaw);
            return;
        }
    }
    if (ticks) {
        const V acceleration=(s->velocity-before)/(dt*ticks);
        const float k=min(1.f,dt*ticks*14);
        car.ahead=mix(car.ahead,clamp(dot(acceleration,s->F),-30.f,30.f),k);
        car.aside=mix(car.aside,clamp(dot(acceleration,s->R),-30.f,30.f),k);
    }
    s->publish(car);
    rig(elapsed,false);
    s->door.show(camera,elapsed);
}

// A spring-mounted chase arm shortens for walls, and lengthens slowly after
// clearing them. Narrow street furniture should not flick the camera forward.
static float freeArm(const CityGround& g, V hub, V ray, float reach) {
    float blocked=0;
    for (float t=1;t<reach+.01f;) {
        const V p=hub+ray*t;
        const float d=g.clearance(p.x,p.y);
        if (d<.28f) {
            if (!blocked) blocked=t;
            if (t-blocked>.8f || t+.12f>reach) return max(blocked-.1f,.9f);
            t+=.12f;
        } else {
            blocked=0;
            t+=max(d-.28f,.12f);
        }
    }
    return blocked ? max(blocked-.05f,.9f):reach;
}

void Drive::rig(float elapsed,bool cut) {
    State& a=*s;
    const float speed=abs(car.speed);
    const bool tall=a.aspect<1;
    a.looked+=elapsed;
    const float wait=speed>2 ? 1.3f:3.5f;
    if (cold) a.looked=0;
    if (a.looked>wait) {
        const float decay=std::exp(-elapsed*3.2f*min(1.f,(a.looked-wait)*2));
        a.lookX*=decay; a.lookY*=decay;
    }
    a.kick*=std::exp(-elapsed*7);
    const float kick=prefs::on(PrefSteady)?0:a.kick*.03f+car.rough*min(speed/14,1.f)*.003f;
    const V shake=V{std::sin(a.time*41),std::sin(a.time*47+2),std::sin(a.time*37+4)}*kick;
    const int steps=max(1,int(std::ceil(elapsed*120)));
    const float h=elapsed/steps;
    a.wide+=(smooth(6,42,speed)-a.wide)*elapsed*2.2f;
    V eye;
    if (view==0) {
        a.backing=car.gear<0 && car.speed<-.7f ? a.backing+elapsed:0;
        const bool reverse=a.backing>.65f;
        float goal=car.yaw+(reverse ? pi:0);
        if (car.speed>4) goal+=clamp(car.slide,-.9f,.9f)*.45f*smooth(4,10,car.speed);
        if (cut) {
            a.arm=goal; a.armSpeed=a.lead=a.lift=a.sinkSpeed=0;
            a.fraction=1; a.reach=tall?7.5f:6.2f; a.sink=car.z; a.back=a.F.z;
            camera.roll=0;
        }
        const float k=reverse || abs(wrap(goal-a.arm))>1.6f ? 2.5f : 4.2f+2.6f*smooth(2,16,speed);
        for (int i=0;i<steps;i++) {
            a.armSpeed+=(wrap(goal-a.arm)*k*k-(a.armSpeed-car.yawRate*.35f)*2*k)*h;
            a.armSpeed=clamp(a.armSpeed,-4.5f,4.5f);
            a.arm=wrap(a.arm+a.armSpeed*h);
            a.sinkSpeed+=((car.z-a.sink)*64-a.sinkSpeed*16)*h;
            a.sink+=a.sinkSpeed*h;
        }
        const float lead=reverse ? 0 : clamp(car.yawRate*.20f,-.16f,.16f)*smooth(3,12,speed);
        a.lead+=(lead-a.lead)*elapsed*3.5f;
        const float reach=(tall?7.5f:6.2f)+.55f*a.wide+clamp(car.ahead,-8.f,5.f)*.055f;
        a.reach+=(reach-a.reach)*elapsed*3;
        a.back+=(clamp(a.F.z*(reverse?-1:1),-.35f,.35f)-a.back)*elapsed*3;
        const float way=a.arm+a.lookX, up=clamp(-a.lookY,-.22f,.6f);
        const V out=forward(way)*(-1), hub{car.x,car.y,a.sink+1};
        const float high=(.93f-.22f*a.wide+(tall?.25f:0))/6.2f+up*.9f-a.back*.9f;
        float free=freeArm(ground,hub,out,a.reach);
        if (abs(a.armSpeed)>.5f)
            free=min(free,freeArm(ground,hub,forward(way+a.armSpeed*.12f)*(-1),a.reach));
        const float want=free/a.reach;
        if (cut || want<a.fraction) a.fraction=want;
        else a.fraction+=(want-a.fraction)*elapsed*1.6f;
        const float d=a.reach*a.fraction, close=1-smooth(1.6f,3.4f,d);
        eye=hub+out*d+V{0,0,high*d+close*.95f};
        const float floor=ground.height(eye.x,eye.y)+.45f;
        a.lift+=(max(0.f,floor-eye.z)-a.lift)*min(1.f,elapsed*(floor-eye.z>a.lift?18.f:3.f));
        eye.z=max(eye.z+a.lift,floor-.15f);
        eye+=right(forward(way))*(shake.x*1.5f)+V{0,0,shake.y*1.5f};
        camera.yaw=wrap(way+a.lead+shake.z*.4f);
        camera.pitch=std::atan2(hub.z+.1f-eye.z,max(.4f,d))+.02f+shake.y*.5f;
        camera.roll+=(-clamp(car.aside*.0022f,-.018f,.018f)-camera.roll)*elapsed*4;
        camera.fov=(tall?60:47)+9*a.wide;
    } else {
        // Camera roll is right-up while positive vehicle roll is right-down.
        // Local model axes point left and back. The driver's eyes and dash camera
        // follow the physical chassis while the neck absorbs braking and kerb hits.
        const bool cabin=view==1;
        const float loose=cabin?1.f:.35f;
        if (cut) {
            a.head=a.headVelocity={}; a.glance=0; a.tilt=car.pitch; a.lean=-car.roll;
            a.lastJump=dot(a.velocity,a.U);
        }
        const float vertical=dot(a.velocity,a.U);
        const float jerk=clamp((vertical-a.lastJump)/max(elapsed,.004f),-25.f,25.f);
        a.lastJump=vertical;
        const V want=V{-clamp(car.aside,-9.f,9.f)*.0085f,-clamp(car.ahead,-9.f,9.f)*.0095f,-jerk*.0016f}*loose;
        for (int i=0;i<steps;i++) {
            a.headVelocity+=((want-a.head)*85-a.headVelocity*13)*h;
            a.head+=a.headVelocity*h;
        }
        const float glance=clamp(car.steer*.22f+car.yawRate*.13f,-.24f,.24f)*loose*smooth(1,6,speed);
        a.glance+=(glance-a.glance)*elapsed*4.5f;
        a.tilt+=(car.pitch-a.tilt)*min(1.f,elapsed*14);
        a.lean+=(-car.roll*(cabin?.55f:.84f)-a.lean)*min(1.f,elapsed*14);
        const float look=clamp(a.lookX,-2.5f,2.5f);
        eye=a.base()+a.R*((cabin?-.36f:0)+look*.05f*loose+a.head.x+shake.x*.5f)+
            a.F*((cabin?-.18f:.62f)+a.head.y)+a.U*((cabin?1.18f:1.16f)+a.head.z+shake.y*.6f);
        camera.yaw=wrap(car.yaw+a.glance+look);
        // On a landscape phone keep the radio and speedometer in frame.
        const float dip=cabin?(tall?.045f:.112f):.03f;
        camera.pitch=a.tilt*std::cos(look)-a.lean*std::sin(look)+clamp(a.lookY,-.6f,.6f)
                     -dip-a.head.y*.12f*loose+shake.y*.35f;
        camera.roll=a.lean*std::cos(look)+a.tilt*std::sin(look)+a.head.x*.10f+shake.z*.4f;
        camera.fov=(tall?66:54)+5*a.wide;
    }
    camera.x=eye.x; camera.y=eye.y; camera.z=eye.z;
}
