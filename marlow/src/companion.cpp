#include "companion.hpp"
#include <limits>

using namespace space;
namespace {
const Boarding way{false,{.36f,.19f,1.18f}};        // the passenger's seat, mirrored
float facing(V2 d) { return std::atan2(d.x,-d.y); }
V2 there(const Companion::World& w,float x,float y) { return w.car.point({x,y,0}).plan(); }
V2 local(const Companion::World& w,V2 p) { return w.car.inside({p.x,p.y,w.car.at.z}).plan(); }
}

const char* Companion::name(State s) {
    static constexpr const char* names[]={"away","waiting","following","toCar","atDoor","gettingIn","seated","gettingOut","leaving"};
    return names[int(s)];
}
float Companion::thrown(float a,float b) {
    return dice?dice(a,b):std::uniform_real_distribution<float>(a,b)(chance);
}
void Companion::show() {
    body::callSam=true;     // whoever tells him anything will want to see him: his body is fetched
    body::sam={};
    if (!bodied()) return;
    body::sam.there=true;
    body::sam.folk={{place,high},heading,walked,len(v)<.2f?1.f:0.f,clock};
    if (doing) { body::sam.posed=true; body::sam.pose=*doing; }
}

void Companion::wait(V3 p,float f) { fresh(p.plan(),f); high=p.z; now=State::waiting; show(); }
void Companion::follow() {
    if (now==State::away || now==State::gettingIn || now==State::gettingOut || now==State::seated) return;
    now=State::following; alone=0;
}
void Companion::goToCar() {
    if (now!=State::waiting && now!=State::following && now!=State::leaving && now!=State::atDoor) return;
    now=State::toCar; boards=false; alone=0;
}
void Companion::getIn() {
    if (now==State::atDoor) { u=0; now=State::gettingIn; }
    else if (now==State::waiting || now==State::following || now==State::toCar || now==State::leaving) { now=State::toCar; boards=true; }
}
void Companion::getOut(bool leaveDoorOpen,bool thenWalkAway) {
    if (now==State::gettingIn) {                    // changed his mind half way
        leaves={leaveDoorOpen,thenWalkAway}; now=State::gettingOut;
        return;
    }
    if (now!=State::seated) return;
    leaves={leaveDoorOpen,thenWalkAway}; u=1; finished=false;
    fresh(place,heading);
    now=State::gettingOut;
}
void Companion::trail(std::vector<V2> points) {
    if (points.size()>path.size()) { tried=0; hop=12; }
    path=std::move(points);
}
void Companion::sit() { now=State::seated; path.clear(); open=0; v={}; finished=false; doing.reset(); show(); }
void Companion::remove() { now=State::away; open=0; v={}; finished=true; doing.reset(); show(); }
void Companion::fresh(V2 p,float a) {
    place=p; heading=a; v={}; finished=false;
    if (now==State::seated) open=0;
    alone=side=0; known=false;
}

void Companion::step(float dt,const World& w) { live(dt,w); show(); }

void Companion::live(float dt,const World& w) {
    clock=w.clock;
    if (!(dt>0) || now==State::away) return;
    if (known && gap(w.jules,was)<2) pace+=((w.jules-was)/dt-pace)*std::min(1.f,dt*5);
    else pace={};
    was=w.jules; known=true;
    if (now==State::seated) return;
    if (now==State::gettingIn || now==State::gettingOut) { board(dt,w); return; }
    const auto start=way.start(w.car);
    const V2 door=start.at;
    Goal g{place,1.35f,.12f};
    const float* end=nullptr;
    switch (now) {
    case State::following: g=beside(w); break;
    case State::toCar: {
        // Together as long as Jules comes too; if they do not, he waits a little
        // and then goes ahead.
        const float mine=gap(place,door),theirs=gap(w.jules,w.car.at.plan()),behind=theirs-mine,near=gap(w.jules,place);
        alone=len(pace)<.3f && !w.driving && theirs>3.5f?alone+dt:std::max(0.f,alone-dt*2);
        if (theirs>6 && near<9 && alone<5 && behind>-4) {
            g=beside(w);
            if (len(pace)<.3f) g.at=place;
        } else {
            g={route(w,door),w.driving?1.9f:std::max(1.35f,std::min(2.4f,1.35f+(mine-theirs)*.12f)),.05f};
            if (mine<.5f) end=&start.yaw;
        }
        if (mine<.10f && std::abs(turnOf(heading-start.yaw))<.35f) now=State::atDoor;
        break;
    }
    case State::atDoor:
        g.at=door; g.stop=.05f; end=&start.yaw;
        if (gap(place,door)>.6f) now=State::toCar;                  // the car was moved
        if (boards) { boards=false; u=0; now=State::gettingIn; }
        break;
    case State::leaving:
        if (!path.empty()) {        // a way somebody chose for him; if he is held up on it he finds his own
            const V2 next=path.front();
            g.at=next; tried+=dt;
            const float l=gap(place,next);
            if (l<1.3f || tried>6+1.5f*hop) {
                const V2 d=next-place;
                if (l<1.3f) path.erase(path.begin()); else path.clear();
                tried=0; hop=path.empty()?0:gap(place,path.front());
                if (path.empty() && l>.05f) course=d/l;
            }
        } else g.at=place+away(w)*3;
        g.brisk=1.45f;
        if (gap(place,w.eye.plan())>60) { remove(); return; }
        break;
    default: break;
    }
    walk(dt,w,g.at,g.brisk,g.stop,end);
    if (now==State::leaving) set({});
    else if (now==State::toCar && gap(place,door)<1.5f && len(v)>.2f) set(V2{0,.12f});
    else look(dt,w);
    if (!leaves.open && (now==State::leaving || now==State::waiting)) open=std::max(0.f,open-dt*1.6f);
}

// A place at Jules's side, a little behind, on the side with more room.
Companion::Goal Companion::beside(const World& w) {
    const float go=len(pace);
    if (!(go>.3f)) {
        const V2 d=place-w.jules;
        const float l=std::max(.01f,len(d));
        return {l>1.7f?w.jules+d/l*1.3f:l<.7f?w.jules+d/l*.95f:place,1.3f,.25f};
    }
    const V2 f=pace/go,r{f.y,-f.x};
    auto room=[&](float s) {
        const V2 p=w.jules+r*(.85f*s);
        return std::min(w.clear(p).distance,w.clear(p+f*1.2f).distance);
    };
    if (side==0) side=dot(place-w.jules,r)>=0?1.f:-1.f;
    if (room(side)<.32f && room(-side)>.45f) side=-side;
    const V2 at=w.jules+r*(.85f*side)-f*.30f;
    const float off=dot(at-place,f);
    return {at+f*.9f,std::max(.5f,std::min(3.2f,go+off*.9f)),.05f};
}
// Round the car, not through it.
V2 Companion::route(const World& w,V2 door) const {
    const V2 p=Boarding::route(local(w,place),local(w,door),[&](V2 q) { return w.clear(there(w,q.x,q.y)).distance>.3f; });
    return there(w,p.x,p.y);
}
// Where he goes when he has had enough: forward along the pavement, past the bonnet
// and through the light of the headlamps, so that whoever sits at the wheel sees him
// go. Any other way only when that one is not free.
V2 Companion::away(const World& w) {
    const V2 c=w.car.at.plan();
    if (course==V2{} || w.clear(place+course*1.2f).distance<.4f) {
        const V2 ahead=-unit(w.car.y.plan()),out=-unit(w.car.x.plan());
        if (dot(place-c,ahead)>-3) for (float lean : {.06f,.16f,0.f,.28f,.42f}) {
            const V2 d=unit(ahead+out*lean);
            float free=0;
            while (free<12 && w.clear(place+out*.35f+d*(free+.6f)).distance>.45f) free+=.6f;
            if (free>=8) return course=d;
        }
        float most=-std::numeric_limits<float>::infinity();
        V2 best{0,1};
        for (int i=0;i<16;i++) {
            const float a=float(i)/16*2*pi;
            const V2 d{std::cos(a),std::sin(a)};
            float free=0;
            while (free<12 && w.clear(place+d*(free+.6f)).distance>.45f) free+=.6f;
            const float k=free+5*dot(d,unit(place-c))+4*dot(d,course)+2*dot(d,ahead);
            if (k>most) { most=k; best=d; }
        }
        course=best;
    }
    return course;
}

void Companion::walk(float dt,const World& w,V2 goal,float brisk,float stop,const float* end) {
    const V2 d=goal-place;
    const float l=len(d);
    V2 want;
    if (l>stop) {
        // The straightest way that is free.
        const V2 to=d/l;
        V2 best;
        float most=-std::numeric_limits<float>::infinity();
        for (float a : {0.f,.35f,-.35f,.7f,-.7f,1.1f,-1.1f,1.6f,-1.6f}) {
            const float c=std::cos(a),s=std::sin(a);
            const V2 q{to.x*c-to.y*s,to.x*s+to.y*c};
            float k=-std::abs(a)*.8f+(l>.8f && len(v)>.2f?.25f*dot(q,unit(v)):0);
            for (float r : {.35f,.8f,1.3f}) if (r<l+.3f) {
                const V2 p=place+q*r;
                if (room(w,p)<.30f) k-=3/(r+.4f);
                if (gap(p,w.jules)<.55f && !w.driving) k-=1.2f/(r+.4f);
            }
            if (k>most) { most=k; best=q; }
        }
        want=best*std::min(brisk,std::max(.35f,l*1.9f));
    }
    const V2 change=want-v;
    const float most=(len(want)>len(v)?3.2f:4.5f)*dt,c=len(change);
    v+=c>most?change/c*most:change;
    V2 p=place+v*dt;
    for (int n=0;n<2;n++) {
        const auto c=w.clear(p);
        if (c.distance<.28f) p+=c.away*(.28f-c.distance);
        const V2 q=local(w,p);
        const float a=.88f+.26f-std::abs(q.x),b=2.24f+.26f-std::abs(q.y);
        if (a>0 && b>0) p=a<b?there(w,q.x<0?q.x-a:q.x+a,q.y):there(w,q.x,q.y<0?q.y-b:q.y+b);
        if (!w.driving) {
            const V2 d=p-w.jules;
            const float l=len(d);
            if (l<.55f && l>.01f) p+=d/l*(.55f-l);
        }
    }
    const float gone=gap(p,place);
    if (gone>.5f) v={};
    place=p; walked+=gone; strode+=gone;
    if (strode>.72f) { strode=0; if (onSound) onSound("step",{place,high}); }
    const float h=w.height(place);
    high+=(h-high)*std::min(1.f,dt*12);
    if (std::abs(h-high)>.6f) high=h;
    // He turns to where he is going, and at rest to whoever he is with.
    const float to=facing(w.jules-place);
    float aim=heading,rate=5;
    if (end) aim=*end;
    else if (len(v)>.3f) aim=facing(v);
    else if ((now!=State::leaving && std::abs(turnOf(to-heading))>.7f) || turning) {
        aim=to; rate=2.6f; turning=std::abs(turnOf(aim-heading))>.12f;
    }
    heading+=std::max(-rate*dt,std::min(rate*dt,turnOf(aim-heading)*std::min(1.f,dt*9)));
}
float Companion::room(const World& w,V2 p) const {
    const V2 q=local(w,p);
    const float c=std::max(std::abs(q.x)-.88f,std::abs(q.y)-2.24f),free=std::min(w.clear(p).distance,c);
    if (!(open>.1f)) return free;
    const V2 h{-.836f,-.588f},e=V2{-std::sin(open*1.08f),std::cos(open*1.08f)}*1.05f;     // his own door, standing open
    return std::min(free,gap(q,h+e*clamp(dot(q-h,e)/len2(e),0,1))-.02f);
}
// He looks at Jules when they talk, and otherwise where he goes; a look lasts a second or two.
void Companion::look(float dt,const World& w) {
    glance-=dt;
    if (glance<0) {
        looks=!looks;
        glance=looks?thrown(1.4f,3):thrown(1.2f,2.6f);
        if (len(v)<.3f) looks=looks || thrown(0,1)<.5f;
    }
    const float a=turnOf(facing(w.jules-place)-heading);
    set(looks && std::abs(a)<2?V2{clamp(a,-1.05f,1.05f),.02f}:V2{0,.05f});
}
void Companion::set(std::optional<V2> l) { doing.emplace(); doing->look=l; }

void Companion::board(float dt,const World& w) {
    const bool out=now==State::gettingOut;
    const float before=u,least=out && leaves.open?.37f:0;
    u+=(out?-dt:dt)/seconds*(out?1.1f:1);
    v={};
    u=std::max(least,std::min(1.f,u));
    auto passed=[&](float x) { return (before-x)*(u-x)<=0 && before!=u; };
    const V3 latch=w.car.point({-.87f,.15f,.8f});
    if (onSound && passed(out?.985f:.13f)) onSound("open",latch);
    if (onSound && passed(out?.13f:.985f)) onSound("close",latch);
    const float g=w.height(there(w,-1.15f,.3f));
    const auto q=way.pose(u,w.car,g,{.445f,.02f,.655f},{.275f,.02f,.655f});
    place=q.at.plan(); heading=q.yaw; high=g; open=way.door(u); doing=q.pose;
    if (now==State::gettingIn && u>=1) sit();
    else if (out && u<=least) { doing.reset(); course={}; now=leaves.away?State::leaving:State::waiting; }
}
