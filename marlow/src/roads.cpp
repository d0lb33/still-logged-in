#include "roads.hpp"
#include "assets.hpp"
#include "settings.hpp"
#include <algorithm>
#include <cmath>
#include <sstream>
#include <stdexcept>
#include "plan.inl"
#include "network.inl"
#include "traffic.inl"
#include "loose.inl"
#include "places.inl"
#include "pileup.inl"

namespace {
// The lamps are asked for by anybody, so their clock belongs to nobody.
network::Signals clocks;
V2 plain(MapPoint p) {return {p.x,p.y};}
bool same(const motor::Mover& a,const motor::Mover& b) {return a.half.x==b.half.x && a.half.y==b.half.y && a.mass==b.mass;}
}

void Roads::load() {
    *this=Roads{};
    const auto data=readAsset("roads.dat");
    std::istringstream in(std::string(data.begin(),data.end()));
    int n,m,l,p,s;
    if(!(in>>n>>m>>l>>p>>s) || n<=0 || n>100 || m<1 || m>500 || l<0 || l>999 ||
       p<1 || p>100 || s<0 || s>999) throw std::runtime_error("Missing road network");
    const auto cast=readAsset("crowd.dat");
    std::istringstream meta(std::string(cast.begin(),cast.end()));
    int count;
    if(!(meta>>count>>crowdLayers) || count!=10 || crowdLayers<2 || crowdLayers>96)
        throw std::runtime_error("Invalid street cast. Run tools/episode.sh");
    figures.resize(count);
    for(auto& f:figures){
        std::string name;
        if(!(meta>>name>>f.pace>>f.mouth>>f.ahead) || !(f.pace>.2f && f.pace<3))
            throw std::runtime_error("Invalid street performer");
    }
    std::string name;
    for(int i=0;i<n;i++)in>>name;
    streets.resize(m);
    for(auto& e:streets) {
        int count;
        if(!(in>>e.road>>e.width>>count) || e.road<0 || e.road>=n || count<2 || count>2048)
            throw std::runtime_error("Bad street");
        e.points.resize(count);
        for(auto& q:e.points)in>>q.x>>q.y;
    }
    lamps.resize(l);
    for(auto& post:lamps) in>>post.x>>post.y>>post.z>>post.tall;
    signals.resize(s);
    for(auto& v:signals)in>>v.x>>v.y>>v.z>>v.fx>>v.fy>>v.step>>v.node>>v.branch;
    if(!in)throw std::runtime_error("Truncated road network");

    plan=std::make_shared<Plan>();
    plan->load();
    if(plan->signals.size()!=signals.size())throw std::runtime_error("The city plan is of another city. Run tools/cook_plan.py");
    for(size_t i=0;i<signals.size();i++){signals[i].node=plan->signals[i].node;signals[i].branch=plan->signals[i].road;}
    clocks=network::Signals{};
    clocks.make(*plan);
    known=std::make_shared<places::Streets>();
    known->make(*plan);
    guide.streets=known.get();
    things=std::make_shared<loose::Things>();
    things->make(plan->loose);
    visited.assign(plan->places.size(),false);
}
// 0 = stop, 1 = amber, 2 = go.
int Roads::light(int node,int branch,float time) {return clocks.light(node,branch,time);}

const std::vector<Plan::Place>& Roads::spots() const {
    static const std::vector<Plan::Place> none;
    return plan?plan->places:none;
}
int Roads::places() const {return int(std::count(visited.begin(),visited.end(),true));}
places::Way Roads::wayTo(int place,MapPoint from,float yaw) const {
    return known && place>=0 && place<int(plan->places.size())?known->route(plain(from),&yaw,plan->places[place].at):places::Way{};
}

// MARK: the way there

void Roads::follow() {
    navigating=guide.active && !guide.route.empty();
    if(!navigating){route.clear();metres=0;return;}
    if(route.size()!=guide.route.points.size() || (!route.empty() && !(plain(route.front())==guide.route.points.front()))) {
        route.clear();
        for(auto q:guide.route.points)route.push_back({q.x,q.y});
    }
    metres=std::max(0.f,guide.route.length()-guide.done);
}
void Roads::destination(MapPoint point,MapPoint at,const std::vector<MapPoint>& via,float yaw) {
    // Somewhere with a name is said by its name.
    places::Goal goal{plain(point),{},-1};
    for(size_t i=0;i<plan->places.size();i++)if(space::gap(plan->places[i].at,goal.at)<12)
        goal={plan->places[i].at,plan->places[i].name,int(i)};
    target=point;route.clear();
    std::vector<V2> by;
    for(auto p:via)by.push_back(plain(p));
    guide.head(goal,plain(at),yaw,-100,by);
    if(guide.route.empty()){cancel();return;}
    follow();
}
void Roads::head(int place,MapPoint at) {
    if(place<0 || place>=int(plan->places.size())){cancel();return;}
    destination({plan->places[place].at.x,plan->places[place].at.y},at);
}
void Roads::cancel() {guide.stop();follow();}
void Roads::navigate(MapPoint at) {
    street=guide.road=known->road(plain(at),guide.road);
    if(navigating && space::gap(plain(at),guide.goal.at)<17)cancel();
}
void Roads::discover(V2 at,float dt) {
    if(found>=0 && (foundLeft-=dt)<=0)found=-1;
    if((wait-=dt)>=0)return;
    wait=1;
    for(size_t i=0;i<visited.size();i++)if(!visited[i] && space::gap(plan->places[i].at,at)<13) {
        visited[i]=true;found=int(i);foundLeft=5;unsaved=true;
        break;
    }
}

// MARK: arriving, leaving, saving

void Roads::park(Drive& d,MapPoint near,bool seated,const float* facing) {
    const V2 p=plain(near);
    float best=network::forever,wide=5;
    V2 at,u{0,1};
    for(auto& e:plan->edges)if(e.lanes>0)for(size_t i=1;i<e.points.size();i++) {
        const V2 a=e.points[i-1].plan(),b=e.points[i].plan();
        const float l=space::gap(a,b);
        if(!(l>.1f))continue;
        const V2 way=(b-a)/l,q=a+way*space::clamp(space::dot(p-a,way),0,l);
        const float far=space::gap(p,q);
        if(far<best){best=far;at=q;u=way;wide=e.width;}
    }
    V2 r{u.y,-u.x};
    if(facing?space::dot(u,V2{std::sin(*facing),std::cos(*facing)})<0:space::dot(p-at,r)<0){u=-u;r=-r;}
    // A parked car may already stand there. Nor may a post, a wall or the bend of the kerb be anywhere along its length, not only at its middle.
    auto spot=[&](float k){return at+r*(wide/2-1.35f)+u*k;};
    float most=-1,far=0;
    for(float k:{0.f,3.f,-3.f,6.f,-6.f,9.f,-9.f,12.f,-12.f,15.f,-15.f,18.f,-18.f,24.f,-24.f,30.f,-30.f}) {
        float room=1e9f;
        for(float l:{-2.1f,-1.4f,-.7f,0.f,.7f,1.4f,2.1f})room=std::min(room,d.ground.clear(spot(k)+u*l).distance);
        if(room>most){most=room;far=k;}
        if(room>1)break;
    }
    const V2 q=spot(far);
    d.spawn(q.x,q.y,std::atan2(u.x,u.y),seated);
    fresh=true;
}
void Roads::begin(Drive& d) {
    d.view=0;d.onFoot=1;
    park(d,{-95.9f,389.3f},false);
    d.stand(-86,362.5f,std::atan2(86.f,-362.5f));
    guide.stop();follow();
}
bool Roads::resume(Drive& d,const std::string& text) {
    places::Saved s;
    if(!places::understand(text,s))return false;
    for(size_t i=0;i<visited.size();i++)
        visited[i]=std::find(s.visited.begin(),s.visited.end(),plan->places[i].id)!=s.visited.end();
    d.view=s.view;
    d.spawn(s.car.x,s.car.y,s.carYaw,s.driving);
    if(!s.driving)d.stand(s.at.x,s.at.y,s.yaw);
    d.onFoot=s.shoulder && !d.own;
    guide.stop();follow();
    fresh=true;found=-1;
    return true;
}
std::string Roads::remember(const Drive& d) const {
    places::Saved s;
    s.car={d.car.x,d.car.y,d.car.z};s.carYaw=d.car.yaw;
    s.at=d.driving?V2{d.car.x,d.car.y}:V2{d.camera.x,d.camera.y};
    s.yaw=d.driving?d.car.yaw:d.camera.yaw;
    // Never left inside a building: the city starts again on the step outside.
    if(s.at.x>-9 && s.at.x<9 && s.at.y>.15f && s.at.y<24)s.at={0,-2.55f};
    s.driving=d.driving;s.view=d.view;s.shoulder=d.onFoot!=0;
    for(size_t i=0;i<visited.size();i++)if(visited[i])s.visited.push_back(plan->places[i].id);
    return places::words(s);
}
// Straight there, in the car.
void Roads::travel(Drive& d,MapPoint to,const float* facing) {
    park(d,to,true,facing);
}
void Roads::right(Drive& d) {
    const MapPoint p{d.car.x,d.car.y};
    park(d,p,d.driving);
    if(d.boardable())return;
    d.mend();
    for(auto q:{MapPoint{12,0},MapPoint{-12,0},MapPoint{0,12},MapPoint{0,-12},MapPoint{25,0},MapPoint{-25,0}})
        if(!d.boardable())park(d,{p.x+q.x,p.y+q.y},d.driving);
}
bool Roads::queuing(const Drive& d) const {
    const V2 p{d.car.x,d.car.y},f{std::sin(d.car.yaw),std::cos(d.car.yaw)};
    auto before=[&](V2 q,float along,float wide) {
        const V2 o=q-p;
        const float a=space::dot(o,f);
        return a>1 && a<along && std::abs(o.x*f.y-o.y*f.x)<wide;
    };
    for(auto& n:plan->nodes)if(n.signals && before(n.at,30,12))return true;
    if(city)for(auto& a:city->autos)if(before(a->at,12,2.6f))return true;
    return false;
}

// In the story nothing may end the drive. Wanting to go for nine seconds and
// getting nowhere, or for twenty and only to and fro, wedged or behind a wreck:
// the picture goes dark and the car stands at the kerb, the road clear.
void Roads::stranded(Drive& d,float dt) {
    const V2 p{d.car.x,d.car.y};
    if(!d.own || !d.ready())return;      // out to have a look and in again: the time so far still counts
    const bool wants=d.wants();
    if(space::gap(p,stuck.at)>3.5f)stuck={p,0};else if(wants && std::abs(d.car.speed)<1.5f)stuck.t+=dt;
    if(space::gap(p,penned.at)>12)penned={p,0};else if(wants)penned.t+=dt;
    if(!(stuck.t>9 || penned.t>20))return;
    stuck={p,0};penned=stuck;
    rescues++;dark=1;
    const float yaw=d.car.yaw;
    travel(d,{p.x,p.y},&yaw);
}
int Roads::put(const std::string& model,MapPoint at,float yaw,float speed) {
    for(int k=0;k<traffic::kinds;k++)if(city && model==traffic::kindNames[k])
        return city->put(traffic::Kind(k),{at.x,at.y},space::pi/2-yaw,speed);
    return -1;
}

// MARK: each frame

// What the car and the walker did to the others in their last step.
void Roads::react(Drive& d) {
    const bool ours=d.movers.size()==sent.size() && sent.size()==cars.size()+small.size();
    if(ours)for(size_t i=0;i<sent.size();i++) {
        const auto& m=d.movers[i];
        if(!(m.struck>0) || !same(m,sent[i]))continue;
        if(i<cars.size())city->pushed(cars[i],m,m.struck);
        else things->struck(small[i-cars.size()],m.velocity,m.struck);
    }
    for(auto& k:d.kicks)if(k.thing>=0 && k.thing<int(things->things.size()))things->kicked(k.thing,k.pace);
    d.kicks.clear();
    // Other people drive over things too.
    const V2 p{d.car.x,d.car.y};
    std::vector<int> under;
    for(auto& a:city->autos)if(a->speed>.5f && space::len2(a->at-p)<6400) {
        things->near(a->at,4,under);
        for(int i:under)if(!things->things[i].moving) {
            traffic::Touch t;
            if(traffic::touch(city->solid(*a),things->things[i].solid(),t))things->struck(i,V3(a->ahead()*(a->speed*1.1f),0),1);
        }
    }
}
void Roads::surround(Drive& d) {
    const V2 p{d.car.x,d.car.y},at{d.camera.x,d.camera.y};
    cars.clear();sent.clear();
    if(pileup)pileup->before(p,{d.car.vx,d.car.vy});
    city->litter.clear();
    if(d.metal)for(auto& l:d.metal->posts.litter)city->litter.push_back({l.at,l.along,l.half});
    city->solids(p,9+std::abs(d.car.speed)*.4f,sent,cars);
    if(pileup)for(size_t i=0;i<sent.size();i++)if(auto* g=pileup->find(cars[i])){sent[i].soft=true;sent[i].trimmed=g->hurt();}
    things->near(p,6+std::abs(d.car.speed)*.2f,small);
    for(int i:small)sent.push_back(things->things[i].solid());
    d.movers=sent;
    d.around.clear();
    std::vector<motor::Mover> boxes;
    std::vector<int> ids;
    city->solids(at,9,boxes,ids);
    for(auto& b:boxes)d.around.push_back({b,-1});
    things->near(at,2,ids);
    for(int i:ids)d.around.push_back({things->things[i].solid(),i});
}

void Roads::update(Drive& d,float dt,float time) {
    if(!city) {
        city=std::make_shared<traffic::City>();
        city->make(*plan,d.ground);
        // Everybody walks as they were recorded, or up to a quarter faster.
        auto& cast=figures;
        city->paceOf=[cast](int id){return cast[size_t(id)%cast.size()].pace*(1.05f+float(id*37%21)*.01f);};
    }
    if(d.metal && !pileup)pileup=std::make_shared<Pileup>(*city,d.metal,d.ground);
    crash::sounds.cars.clear();          // filled again when the car moves
    if(dt>0)stranded(d,dt);
    const Walk& lens=d.lens();
    const V3 eye(lens.x,lens.y,lens.z);
    const V3 ahead(std::sin(lens.yaw)*std::cos(lens.pitch),std::cos(lens.yaw)*std::cos(lens.pitch),std::sin(lens.pitch));
    const V2 me=d.driving?V2{d.car.x,d.car.y}:V2{d.camera.x,d.camera.y},foot{d.camera.x,d.camera.y};
    const motor::Mover mine=d.solid();
    if(space::gap(me,last)>30)fresh=true;  // put somewhere else in one step
    last=me;
    city->fov=std::max(.5f,lens.fov*space::pi/180*1.7f);
    if(fresh) {
        city->settle(time,eye,ahead,&mine,d.driving?nullptr:&foot);
        d.kicks.clear();seats.clear();still.clear();
        fresh=false;
    } else if(dt>0) {
        react(d);
        things->step(dt,d.ground,{d.car.x,d.car.y});
        city->step(dt,time,eye,ahead,&mine,d.driving?nullptr:&foot);
    }
    surround(d);
    for(auto& k:things->knocks)knocks.push_back(k);
    things->knocks.clear();
    for(auto& a:city->autos)if(a->horn) {
        auto it=honked.find(a->id);
        if(it!=honked.end() && time>=it->second && time-it->second<3)continue;
        honked[a->id]=time;
        horns.push_back({a->at.x,a->at.y,a->z+.8f,a->make.length>6});
    }
    // Nobody listening: a test, or the sound is off.
    if(horns.size()>32)horns.clear();
    if(knocks.size()>64)knocks.clear();

    guide.miles=prefs::on(PrefMiles);
    guide.driving=d.driving;
    if(guide.streets!=known.get())guide.streets=known.get();
    const auto goal=guide.goal;
    if(guide.update(me,d.driving?d.car.yaw:d.camera.yaw,time) && exploring && goal.place>=0 && !visited[goal.place]) {
        visited[goal.place]=true;found=goal.place;foundLeft=5;unsaved=true;
    }
    street=guide.road;
    follow();
    if(exploring)discover(me,dt);else found=-1;
    show(d,dt,time);
}

void Roads::show(const Drive& d,float dt,float time) {
    visible.clear();
    for(auto& p:city->autos) {
        const auto& a=*p;
        vehicles::Car c;
        c.model=traffic::kindNames[a.kind];
        c.driverId=a.id;
        c.x=a.at.x;c.y=a.at.y;c.z=a.z;c.yaw=a.yaw();
        c.pitch=std::asin(space::clamp(-a.along.z,-1,1));
        c.roll=std::asin(space::clamp(a.across.z/std::max(.1f,std::cos(c.pitch)),-1,1));
        c.dive=a.lean.x;c.tip=a.lean.y;c.pitch+=c.dive;c.roll+=c.tip;
        c.wrecked=a.wrecked;
        const auto* g=pileup?pileup->find(a.id):nullptr;
        if(a.tumbled() || (g && (g->hurt() || g->metal.awake)))place(c,a);
        c.steer=-a.steer;c.spin=a.wheel;c.speed=a.speed;
        c.lights=a.lamps&traffic::head?1:0;c.brake=a.lamps&traffic::brake?1:0;
        const bool left=a.lamps&traffic::left,right=a.lamps&traffic::right;
        c.blink=left && right?2:right?1:left?-1:0;
        c.paint[0]=a.paint.x;c.paint[1]=a.paint.y;c.paint[2]=a.paint.z;
        ride(c,a,dt,time);
        visible.push_back(c);
    }
    people.clear();
    for(auto& w:city->walkers) {
        auto& rest=still.emplace(w.id,w.speed>.15f?0.f:1.f).first->second;
        rest=space::clamp(rest+(w.speed>.15f?-dt:dt)*3.5f,0,1);
        const int model=w.id%int(figures.size());
        const auto& f=figures[size_t(model)];
        people.push_back({w.id,model,w.at.x,w.at.y,w.at.z,w.yaw(),w.walked,w.speed,rest,f.mouth,f.ahead});
    }
    if(still.size()>200)for(auto it=still.begin();it!=still.end();)
        it=std::any_of(people.begin(),people.end(),[&](auto& p){return p.id==it->first;})?std::next(it):still.erase(it);

    auto& props=vehicles::props;
    props.clear();
    const Walk& lens=d.lens();
    std::vector<int> close;
    things->near({lens.x,lens.y},75,close);
    for(int i:close) {
        const auto& t=things->things[i];
        const V3 x=t.turn.act({1,0,0}),y=t.turn.act({0,1,0}),z=t.turn.act({0,0,1}),at=t.foot();
        const auto box=t.solid();
        vehicles::Prop p{t.kind,{{x.x,x.y,x.z},{y.x,y.y,y.z},{z.x,z.y,z.z}},{at.x,at.y,at.z},
                         {t.middle.x,t.middle.y,d.ground.height(t.middle.x,t.middle.y)},box.half.x,box.half.y,box.yaw,
                         !t.moving || t.velocity.z<.4f};
        props.push_back(p);
    }
}

// Exactly as its body stands, however that is.
void Roads::place(vehicles::Car& c,const traffic::Auto& a) {
    const auto& b=a.body;
    c.x=b.at.x;c.y=b.at.y;c.z=b.at.z;
    c.yaw=std::atan2(-b.y.x,-b.y.y);
    c.pitch=-std::asin(space::clamp(b.y.z,-1,1));
    c.roll=std::atan2(b.x.z,b.z.z);
    c.dive=c.tip=0;
    c.speed=a.speed;c.wrecked=a.wrecked;
}
// After the cars have moved: the metal took some of them further.
void Roads::after(const Drive&) {
    if(!pileup)return;
    for(auto& g:pileup->guests)if(g->up || g->hurt())for(auto& c:visible)if(c.driverId==g->id)place(c,*g->car);
}

// How somebody in a car is pressed forward, back and aside, and what they
// look at: a port of Jules.seat and Jules.glance.
void Roads::ride(vehicles::Car& c,const traffic::Auto& a,float dt,float time) {
    auto chance=[](unsigned seed) {
        unsigned x=seed*747796405u+2891336453u;
        x=((x>>((x>>28)+4))^x)*277803737u;
        return float((x>>22)^x)/4294967296.f;
    };
    auto& s=seats[a.id];
    const V3 p(a.at,a.z),ahead=-a.along,left=a.across;
    if(!s.known || dt>.5f || space::gap(p,s.at)>3) {
        const float hit=s.hit;
        s=Sitting{};
        s.known=true;s.hit=time-hit<20 && time>=hit?hit:-100;s.yaw=a.heading;
    } else if(dt>0) {
        // A single jump of the car counts for little.
        const V3 v=(p-s.at)/dt,was=s.speed;
        s.speed+=(v-was)*(1-std::exp(-dt/.09f));
        s.before+=(s.speed-s.before)*(1-std::exp(-dt/.16f));
        s.push=(s.speed-was)/dt;
        if(space::gap(s.speed,s.before)>2.6f && time-s.hit>1)s.hit=time;
        s.bend+=(space::turnOf(a.heading-s.yaw)/dt-s.bend)*(1-std::exp(-dt/.25f));
        s.yaw=a.heading;
        const float held=time-s.hit<1.4f?1.7f:1,h=std::min(dt,.1f)/4;
        const V2 want{std::min(.13f*held,std::max(-.015f,-.016f*space::dot(s.push,ahead))),
                      space::clamp(-.013f*space::dot(s.push,left),-.10f,.10f)};
        for(int i=0;i<4;i++){s.going+=((want-s.lean)*70-s.going*11)*h;s.lean+=s.going*h;}
        for(int i=0;i<2;i++) {
            // Where they would like to look: how far to their left and how far down.
            const int me=a.id*2+i;
            const float since=time-s.hit;
            const V2 road{space::clamp(s.bend*.85f,-.5f,.5f),.02f};
            V2 to=road;
            if(since<1.5f)to={0,.10f};   // holding on
            else if(since<11) {          // is everybody all right, what was that
                const int k=int((since-1.5f)/1.5f);
                const float r=chance(me*31+k);
                to={((k+me)%2?-1:1)*(.35f+.65f*r),.12f*r-.05f};
            } else {
                const bool stands=space::len(s.speed)<.7f;
                const float every=stands?3.1f:4.6f,x=time/every+chance(me)*9;
                const int k=int(x);
                const float t=(x-k)*every,r=chance(me*131+k),r2=chance(me*17+k*7);
                if(i)to=r<.45f?V2{-.55f-.5f*r2,.03f}:r<.60f?V2{.6f,0}:r<.75f?V2{0,.38f}:road; // out of the window, at the driver, down into the lap
                else if(std::abs(s.bend)<=.12f && t<=(stands?2.4f:.95f))
                    to=r<.30f?V2{-.42f,-.06f}:r<.52f?V2{.62f,.05f}:r<.60f && stands?V2{-.75f,0}:road; // the mirrors, the other side
            }
            const float slow=time-s.hit<12?5:7;
            for(int n=0;n<4;n++){s.turning[i]+=((to-s.look[i])*(slow*slow)-s.turning[i]*(2*slow))*h;s.look[i]+=s.turning[i]*h;}
        }
    }
    s.at=p;s.seen=time;
    c.lean=s.lean.x;c.sway=s.lean.y;c.glance=s.look[0].x;
    for(int i=0;i<2;i++){c.look[i][0]=s.look[i].x;c.look[i][1]=s.look[i].y;}
    if(seats.size()>60)for(auto it=seats.begin();it!=seats.end();)it=time-it->second.seen>5 || time<it->second.seen?seats.erase(it):std::next(it);
}
