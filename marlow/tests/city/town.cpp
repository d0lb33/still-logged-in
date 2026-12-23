// Drives the real car over the real ground of the whole city, by itself, and
// writes down whatever no car and no camera should do: the counterpart of
// game3d/Bench/town.swift, with the same dice.
//   town MODE SEED MINUTES [fps]     MODE: roads, wild, back, spots, hill, crash
#include "drive.hpp"
#include "ours.hpp"
#include "traffic.hpp"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <map>
#include <set>
using namespace space;
using crash::Crush;
using crash::Smash;
namespace {
struct Watch {
    motor::Car& car;
    motor::Rig rig;
    const CityGround& ground;
    std::map<std::string,int> faults;
    std::map<std::string,float> told;
    std::vector<V2> ring;
    float seconds=0,metres=0,top=0;
    int events=0;
    V3 was,wasAt,eye,camSpeed,restAt;
    V2 hungAt;
    float noise=9,hung=0,rest=0,still=0,tilted=0;
    int calm=0,rescues=0;
    Watch(motor::Car& c,const CityGround& g):car(c),ground(g) {
        const float w=c.spec.body.x/2-.24f,l=c.spec.body.y/2-.24f;
        for(int i=0;i<5;i++){const float x=-w+2*w*i/4;ring.push_back({x,-l});ring.push_back({x,l});}
        for(int i=1;i<14;i++){const float y=-l+2*l*i/14;ring.push_back({-w,y});ring.push_back({w,y});}
        c.onImpact=[this](float,V3){noise=0;events++;};
        c.onKerb=[this](float,int){noise=0;};
        c.onLanding=[this](float){noise=0;};
    }
    void fresh() {
        was=car.velocity;wasAt=car.position();noise=0;hung=0;hungAt=wasAt.plan();rest=0;calm=0;rig.reset();still=0;tilted=0;
    }
    template<class... A> void fault(const char* k,const char* f,A... a) {
        auto t=told.find(k);
        if(t!=told.end() && seconds-t->second<6)return;
        told[k]=seconds;faults[k]++;
        char text[200];std::snprintf(text,sizeof text,f,a...);
        const V3 p=car.position();
        std::printf("FAULT\t%s\t%.1f\t%.1f\t%.2f\t%.0f\t%s\n",k,p.x,p.y,p.z,seconds,text);
    }
    V2 outline(V2 p) const {return car.world({p.x,p.y,.48f}).plan();}
    void look(float dt) {
        seconds+=dt;noise+=dt;
        const V3 p=car.position(),v=car.velocity;
        const bool folding=car.metal->awake;
        metres+=gap(p,wasAt);top=std::max(top,std::abs(car.speed));
        if(!std::isfinite(p.x+v.x)){fault("number","%s","not a number");return;}
        if(car.rescues>rescues){rescues=car.rescues;fault("rescue","%s","had to be put back");}
        const float up=car.up().z,kmh=car.speed*3.6f;
        for(int i=0;i<4;i++) {
            const V3 w=car.shownWheel(i),h=car.world({i%2==0?car.spec.track/2:-car.spec.track/2,i<2?car.spec.axle:car.spec.axle+car.spec.wheelbase,car.spec.radius+w.z});
            const float low=h.z-car.spec.radius-ground.height(h.plan());
            if(low<-.10f && up>.9f && !folding)fault("sunk","wheel %d %.2f m in the ground",i,-low);
        }
        const float high=p.z-ground.height(p.plan());
        if(high>1.2f && up>.8f)fault("flies","%.1f m up at %.0f km/h",high,kmh);
        tilted=up<.75f && ground.normal(p.plan()).z>.85f?tilted+dt:0;
        if(tilted>4)fault("tipped","lies on its side, up %.2f",up);
        if(!car.metal->version && up>.9f) {
            float deep=0;
            for(V2 q:ring)deep=std::max(deep,.24f-ground.clear(outline(q)).distance);
            if(deep>.16f)fault("inwall","%.2f m into something at %.0f km/h",deep,kmh);
        }
        const float hop=len(p-wasAt)-std::max(len(v),len(was))*dt;
        if(hop>.10f)fault("hops","%.2f m in one picture at %.0f km/h%s",hop,kmh,folding?", folding":car.metal->version?", bent":"");
        const V3 dv=v-was;
        const float flat=len(dv.plan());
        if(flat>18*dt+.25f && noise>.12f && !folding)fault("shove","%.1f m/s in one picture at %.0f km/h",flat,kmh);
        const V3 n=ground.normal(p.plan());
        const float climb=-(v.x*n.x+v.y*n.y)/n.z;
        if(v.z-climb>2.2f)fault("launch","%.1f m/s off the ground at %.0f km/h",v.z-climb,kmh);
        if(std::abs(car.yawRate())>4)fault("spin","%.1f rad/s",car.yawRate());
        const auto& c=car.controls;
        if(c.throttle>.4f && c.brake<.05f && c.handbrake<.1f && !folding && car.speed>-.3f) {
            hung+=dt;
            if(gap(p.plan(),hungAt)>1.5f){hung=0;hungAt=p.plan();}
        }else {hung=0;hungAt=p.plan();}
        if(hung>3) {
            float free=9;
            for(V2 q:ring)if(q.y<0)free=std::min(free,ground.clear(outline(q)).distance);
            if(free>.34f)fault("held","foot down %.0f s, goes %.1f m; nearest wall in front %.2f m",hung,gap(p.plan(),hungAt),free);
        }
        if(c.throttle<.02f && c.brake<.02f && c.handbrake<.02f && len(v)<.3f) {
            still+=dt;
            if(still>2.5f) {
                if(rest==0)restAt=p;
                rest+=dt;
                if(gap(p,restAt)>.10f){fault("creeps","%.2f m in %.0f s, up %.3f",gap(p,restAt),rest,up);rest=0;}
            }
        }else still=rest=0;
        rig.step(dt,car,ground);
        const V3 e=rig.eye;
        if(!std::isfinite(e.x+rig.yaw))fault("eye number","%s","not a number");
        if(rig.view==0) {
            const auto g=ground.clear(e.plan());
            const V3 l=car.frame().inside(e);
            const float over=e.z-ground.height(e.plan());
            if(over<.25f)fault("eye low","%.2f m over the ground",over);
            if(g.distance<.05f)fault("eye wall","%.2f m, %.1f m from the car",g.distance,gap(e,p));
            if(g.distance<.38f && ground.clear(e.plan()-g.away*(g.distance+.5f)).distance<.1f)fault("eye near","%.2f m from something wide, %.1f m from the car",g.distance,gap(e,p));
            if(std::abs(l.x)<.75f && std::abs(l.y)<1.7f && l.z>=1.5f && up>.8f)fault("eye above","over the car: %.1f %.1f %.1f",l.x,l.y,l.z);
            if(std::abs(l.x)<.9f && std::abs(l.y)<2.4f && l.z<1.5f && l.z>0)fault("eye in car","%.2f %.2f %.2f",l.x,l.y,l.z);
        }
        const V3 cs=(e-eye)/dt-v;
        if(rig.cut || calm<3)calm=rig.cut?0:calm+1;
        else if(len(cs-camSpeed)>9 && noise>.4f && !folding)fault("eye jump","view %d %.1f m/s in one picture",rig.view,len(cs-camSpeed));
        camSpeed=cs;eye=e;was=v;wasAt=p;
    }
};
}
int main(int n,char** a) {
    const std::string mode=n>1?a[1]:"roads";
    const int seed=n>2?std::atoi(a[2]):1;
    const float minutes=n>3?float(std::atof(a[3])):10,fps=n>4?float(std::atof(a[4])):60;
    CityGround ground;
    Plan plan;
    if(!ground.load())return 1;
    plan.load();
    network::Lanes roads;roads.make(plan);
    motor::Car car;
    Crush metal(crash::halden());
    Smash smash;
    car.metal=&metal;car.smash=&smash;smash.cars={&metal};
    crash::Posts posts(smash,ground);
    posts.forget=[&](V2 at,float r){ground.forget(at,r);};
    Watch w(car,ground);
    traffic::Dice dice{uint64_t(seed)};
    float left=minutes*60;
    auto step=[&](motor::Hands c) {
        const float dt=fps>0?1/fps:dice.roll(.006f,.045f);
        car.controls=c;car.step(dt,ground);w.look(dt);left-=dt;
    };
    auto stand=[&](V2 p,float yaw){car.mend();car.put({p.x,p.y,ground.height(p)},yaw,&ground);w.fresh();};
    auto view=[&]{w.rig.view=dice.pick(3);};
    auto here=[&]{return car.position().plan();};
    constexpr float tick=1.f/60;
    constexpr float bounds[]={-352,-80,352,440}; // as in city.json
    if(mode=="roads") {
        std::vector<int> count(roads.ways.size());
        std::set<int> covered;
        auto least=[&](const std::vector<int>& v){int b=-1;for(int i:v)if(b<0 || count[i]<count[b])b=i;return b;};
        int laps=0;
        while(left>0) {
            int i=-1;
            auto before=[&](int x,int y){return std::pair<int,int>(count[x],(x*seed)%97)<std::pair<int,int>(count[y],(y*seed)%97);};
            for(auto& q:roads.ways)if(q.turn==network::Turn::lane && q.length>4 && (i<0 || before(q.id,i)))i=q.id;
            const auto q=roads.place(i,.5f);
            const float aside=dice.pick(5)==0?dice.roll(-3.5f,3.5f):0;
            stand({q.x,q.y},pi/2-q.w);view();
            constexpr float limits[]={5,9,14,20,30,50};
            const float limit=limits[dice.pick(6)];
            const bool backward=dice.pick(6)==0;
            float s=.5f,slow=0;
            int legs=0,tries=0;
            laps++;
            while(left>0 && legs<14) {
                count[i]+=s<1;covered.insert(i);
                const V2 p=here();
                const float v=car.speed;
                s=roads.near(i,p).s;
                if(s>roads.ways[i].length-1.5f){const int t=least(roads.ways[i].next);if(t<0)break;i=t;s=0;legs++;count[i]++;continue;}
                if(backward)break;
                int j=i;
                float f=s+std::max(4.f,v*.65f);
                while(f>roads.ways[j].length){f-=roads.ways[j].length;const int t=least(roads.ways[j].next);if(t<0)break;j=t;}
                const auto g=roads.place(j,f);
                const V2 to=V2{g.x,g.y}+V2{std::sin(g.w),-std::cos(g.w)}*aside-p,fw{std::sin(car.yaw()),std::cos(car.yaw())};
                const float e=std::atan2(to.x*fw.y-to.y*fw.x,dot(to,fw));
                const float most=std::min(std::tan(car.spec.steer)/car.spec.wheelbase,8.6f/std::max(v*v,1.f));
                const float steer=clamp(2*std::sin(e)/std::max(len(to),3.f)/most,-1,1);
                const float goal=std::min(limit,std::max(3.5f,roads.capAt(j,f)*(limit>20?1.8f:1.15f)));
                step({steer,clamp((goal-v)*.6f,0,1),clamp((v-goal-.8f)*.4f,0,1),0});
                slow=len(car.velocity)<.4f?slow+tick:0;
                if(slow>2 && tries<5) {     // as anybody would: back a bit, with the wheel over, and again
                    constexpr float over[]={0,1,-1,.5f,-.5f};
                    const float o=over[tries++];slow=0;
                    for(float t=0;t<2.2f && left>0;){t+=tick;step({o,0,1,0});}
                    for(float t=0;t<.7f && left>0;){t+=tick;step({0,.3f,0,0});}
                    continue;
                }
                if(s>12)tries=0;
                if(slow>5){w.fault("stuck","on its way along way %d at %.0f of %.0f m, aside %.1f",i,s,roads.ways[i].length,aside);break;}
            }
            if(backward)for(float t=0;t<12 && left>0;) {
                t+=tick;
                const auto g=roads.place(i,std::max(0.f,roads.near(i,here()).s));
                step({clamp(-turnOf(pi/2-g.w-car.yaw())*2,-1,1),0,1,0});
            }
        }
        std::printf("lanes and turns driven: %zu, %d starts\n",covered.size(),laps);
    }else if(mode=="wild" || mode=="back") {
        const bool b=mode=="back";
        while(left>0) {
            const auto& q=roads.ways[dice.pick(int(roads.ways.size()))];
            const auto g=roads.place(q.id,dice.roll()*q.length);
            stand({g.x,g.y},dice.roll(-3.1f,3.1f));view();
            float t=0,next=0;
            motor::Hands c;
            while(t<90 && left>0) {
                if(t>=next) {
                    next=t+dice.roll(.2f,2.4f);
                    c={};
                    c.steer=std::pow(dice.roll(-1.2f,1.2f),3.f);
                    if(!b && dice.roll()<.8f)c.throttle=dice.roll(.2f,1.1f);
                    if(b)c.brake=dice.roll()<.85f?1:0;
                    else if(dice.roll()<.12f)c.brake=dice.roll();
                    if(dice.roll()<.1f)c.handbrake=1;
                    if(!b && std::abs(car.speed)<.6f && dice.roll()<.75f){c={dice.roll(-1,1),0,1,0};next=t+2.2f;}
                    if(dice.roll()<.08f){c={};next=t+7;}
                    if(dice.roll()<.05f)view();
                }
                step(c);t+=tick;
            }
        }
    }else if(mode=="spots") {
        std::vector<V2> cell;
        for(float y=bounds[1]+3;y<bounds[3];y+=6)for(float x=bounds[0]+3;x<bounds[2];x+=6)if(ground.clear(V2{x,y}).distance>1.1f)cell.push_back({x,y});
        size_t k=seed%17;
        int done=0;
        const float often=std::max(fps,30.f);
        while(left>0 && k<cell.size()) {
            const float yaw=dice.roll(-3.1f,3.1f);
            const V2 p=cell[k];
            k+=17;done++;
            stand(p,yaw);
            bool tight=false;
            for(V2 q:w.ring)tight|=ground.clear(w.outline(q)).distance<.26f;
            if(tight)continue;
            view();
            for(int i=0;i<int(5*often);i++)step({});
            const float s=dice.roll(-1,1);
            for(int i=0;i<int(3*often);i++)step({s,.7f,0,0});
            for(int i=0;i<int(3*often);i++)step({-s,0,1,0});
        }
        std::printf("stood at %d of %zu places\n",done,cell.size());
    }else if(mode=="hill") {
        // Into a post or a barrier up at Signal Hill, seen from outside, then the wheel hard over with the gas held.
        std::vector<int> up;
        for(auto& q:roads.ways){const auto g=roads.place(q.id,q.length/2);if(gap(V2{g.x,g.y},V2{-95.9f,389.3f})<110)up.push_back(q.id);}
        while(left>0) {
            const auto& q=roads.ways[up[dice.pick(int(up.size()))]];
            const auto g=roads.place(q.id,dice.roll()*q.length);
            const float side=dice.pick(2)==0?-1.f:1.f;
            stand({g.x,g.y},pi/2-g.w+dice.roll(-1.2f,1.2f));w.rig.view=0;
            const int e=w.events;
            for(float t=0;t<8 && w.events==e && left>0;){t+=tick;step({0,1,0,0});}
            for(float t=0;t<6 && left>0;){t+=tick;step({side,1,0,0});}
            for(float t=0;t<2.5f && left>0;){t+=tick;step({-side,0,1,0});}
        }
    }else if(mode=="crash") {
        // At something, at any speed and from any side; then away from it, trying what anybody would try.
        int away=0,never=0;
        while(left>0) {
            const auto& q=roads.ways[dice.pick(int(roads.ways.size()))];
            const auto g=roads.place(q.id,dice.roll()*q.length);
            stand({g.x,g.y},dice.roll(-3.1f,3.1f));view();
            for(int go=0;go<3 && left>0;go++) {
                const int e=w.events;
                const float s=dice.roll(-.5f,.5f);
                const bool k=dice.pick(4)==0;
                const float hand=dice.pick(5)==0?1.f:0;
                for(float t=0;t<9 && w.events==e && left>0;){t+=tick;step({t>1.5f?s:0,k?0.f:1.f,k?1.f:0,t>2.5f?hand:0});}
                if(w.events==e)break;
                for(float t=0;t<dice.roll(.3f,2.5f) && left>0;){t+=tick;step({0,k?0.f:1.f,k?1.f:0,0});}
                for(float t=0;t<1.5f && left>0;){t+=tick;step({});}
                const V2 from=here();
                bool free=false;
                constexpr float tries[8][2]={{1,0},{0,0},{1,1},{0,-1},{1,-1},{0,1},{1,.4f},{0,-.4f}};
                for(auto& y:tries) {
                    if(free || left<=0)break;
                    for(float t=0;t<3 && !free && left>0;){t+=tick;step({y[1],y[0]==0?.9f:0,y[0]==1?1.f:0,0});free=gap(here(),from)>2;}
                }
                if(free)away++;
                else if(left>0){never++;w.told.erase("trapped");w.fault("trapped","24 s of trying, %.2f m from there, up %.2f",gap(here(),from),car.up().z);break;}
            }
        }
        std::printf("away from %d crashes, never from %d\n",away,never);
    }else return 2;
    int all=0;
    for(auto& f:w.faults)all+=f.second;
    std::printf("%s seed %d: %.1f hours, %.0f km, top %.0f km/h, %d blows, %d faults\n",mode.c_str(),seed,w.seconds/3600,w.metres/1000,w.top*3.6f,w.events,all);
}
