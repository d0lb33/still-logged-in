#include "roads.hpp"
#include "assets.hpp"
#include <algorithm>
#include <cmath>
#include <sstream>
#include <stdexcept>
#include <queue>

namespace {
float gap(MapPoint a,MapPoint b) {return std::hypot(a.x-b.x,a.y-b.y);}
float sq(float x){return x*x;}
}
void Roads::load() {
    *this=Roads{};
    auto data=readAsset("roads.dat");
    std::istringstream in(std::string(data.begin(),data.end()));
    int n,m,l,p,s;
    if(!(in>>n>>m>>l>>p>>s) || n<=0 || n>100 || m<1 || m>500 || l<0 || l>999 ||
       p<1 || p>100 || s<0 || s>999) throw std::runtime_error("Missing road network");
    auto cast=readAsset("crowd.dat");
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
    names.resize(n);
    for(auto& name:names) {in>>name; std::replace(name.begin(),name.end(),'_',' ');}
    streets.resize(m);
    for(auto& e:streets) {
        int count;
        if(!(in>>e.road>>e.width>>count) || e.road<0 || e.road>=n || count<2 || count>2048)
            throw std::runtime_error("Bad street");
        e.points.resize(count);
        int prev=-1;
        for(int i=0;i<count;i++){
            auto& q=e.points[i];
            in>>q.x>>q.y;
            int subdivisions=i ? std::max(1,int(std::ceil(gap(q,e.points[i-1])/4))):1;
            for(int j=1;j<=subdivisions;j++) {
                auto a=i ? e.points[i-1]:q;
                MapPoint point{a.x+(q.x-a.x)*j/subdivisions,a.y+(q.y-a.y)*j/subdivisions};
                int id=int(graph.size());
                if(!i || i+1==count){
                    int k=nearest(point);
                    if(k>=0 && gap(point,graph[k].p)<.25f)id=k;
                }
                if(id==int(graph.size()))graph.push_back({point,e.road,{}});
                if(prev>=0 && id!=prev) {
                    graph[prev].links.push_back(id); graph[id].links.push_back(prev);
                }
                prev=id;
            }
        }
    }
    lamps.resize(l);
    for(auto& post:lamps) in>>post.x>>post.y>>post.z>>post.tall;
    signals.resize(s);
    for(auto& v:signals)in>>v.x>>v.y>>v.z>>v.fx>>v.fy>>v.step>>v.node>>v.branch;
    lanes.resize(p);
    const char* fleet[]={"sedan","taxi","hatch","van","estate","coupe","pickup","sedan","police","hatch"};
    constexpr float colors[][3]={{.09,.13,.18},{.44,.39,.31},{.22,.025,.02},{.035,.045,.048},{.12,.18,.14},{.28,.25,.21}};
    for(int k=0;k<p;k++){
        auto& lane=lanes[k];
        int count;
        if(!(in>>count) || count<2 || count>5000)throw std::runtime_error("Bad traffic lane");
        lane.resize(count);
        for(auto& q:lane)in>>q.x>>q.y>>q.limit>>q.node>>q.branch>>q.stop;
        if(!in)throw std::runtime_error("Truncated traffic route");
        // cook_world connects the two stop lines with a 12-segment curve.
        // Mark its interior separately: signals only apply on the approach.
        constexpr int curve=12;
        for(int i=0;i<count;++i) {
            const auto& entry=lane[i];
            if(entry.node<0 || entry.stop!=0) continue;
            const auto& prev=lane[(i+count-1)%count];
            const auto& exit=lane[(i+curve)%count];
            float in=std::atan2(entry.x-prev.x,entry.y-prev.y);
            float out=std::atan2(exit.x-entry.x,exit.y-entry.y);
            bool left=std::remainder(out-in,6.283185307f)<-.3f;
            for(int j=1;j<curve;++j) {
                auto& point=lane[(i+j)%count];
                point.crossing=entry.node;
                point.left=left;
            }
            for(int j=i;j>=0 && lane[j].node==entry.node;--j) lane[j].left=left;
        }
        for(int j=0;j<3;j++) {
            int i=(count*(j*13+2+(k*7)%9)/39)%count;
            auto& a=lane[i];
            if(gap({a.x,a.y},{-10,-22})<19)continue;
            bool busy=false;
            for(auto& other:actors) if(gap({a.x,a.y},{other.car.x,other.car.y})<13)busy=true;
            if(busy) continue;
            vehicles::Car car;
            car.x=a.x;car.y=a.y;car.speed=5;car.lights=1;
            car.model=fleet[(k*3+j)%10];
            if(car.model!="taxi" && car.model!="police")
                std::copy_n(colors[(k+3*j)%6],3,car.paint);
            car.driverId=int(actors.size())+1;
            actors.push_back({car,k,i,0});
        }
    }
}

int Roads::nearest(MapPoint p) const {
    float best=1e9; int index=-1;
    for(size_t i=0;i<graph.size();++i){
        auto q=graph[i].p;
        float d=sq(p.x-q.x)+sq(p.y-q.y);
        if(d<best){best=d;index=int(i);}
    }
    return index;
}
void Roads::destination(MapPoint point, MapPoint at){
    target=point;
    lastNode=-1;
    navigating=true;
    navigate(at);
}
void Roads::navigate(MapPoint at){
    int start=nearest(at);
    if(start<0)return;
    street=names[graph[start].road];
    if(!navigating)return;
    int finish=nearest(target);
    if(gap(at,graph[finish].p)<9){cancel();return;}
    if(start==lastNode)return;
    lastNode=start;
    std::vector<float> dist(graph.size(),1.e9f);
    std::vector<int> prev(graph.size(),-1);
    using Pair=std::pair<float,int>;
    std::priority_queue<Pair,std::vector<Pair>,std::greater<Pair>> queue;
    dist[start]=0;
    queue.emplace(0,start);
    while(!queue.empty()){
        auto [cost,i]=queue.top();
        queue.pop();
        if(cost>dist[i])continue;
        if(i==finish)break;
        for(int j:graph[i].links){
            float next=cost+gap(graph[i].p,graph[j].p);
            if(next<dist[j]){
                prev[j]=i; dist[j]=next; queue.emplace(next,j);
            }
        }
    }
    route.clear();
    if(dist[finish]>1e8f){cancel();return;}
    metres=dist[finish];
    for(int i=finish;i>=0;i=prev[i])route.push_back(graph[i].p);
    std::reverse(route.begin(),route.end());
}

// 0 = stop, 1 = amber, 2 = go. Crossroads share their clock with the lamps.
int Roads::light(int node,int branch,float time){
    float cycle=std::fmod(time+float(node)*5.75f+float(branch)*14,28.f);
    return cycle<10.5f ? 2:cycle<12.5f ? 1:0;
}
void Roads::update(Drive& d,float dt,float time){
    visible.clear(); obstacles.clear();
    const auto& eye=d.camera;
    navigate(d.driving ? MapPoint{d.car.x,d.car.y}:MapPoint{eye.x,eye.y});
    for(auto& driver:actors){
        auto& c=driver.car;
        auto& lane=lanes[driver.lane];
        const int size=int(lane.size());
        auto tangent=[&](int index) {
            const auto& a=lane[(index+size-1)%size];
            const auto& b=lane[(index+1)%size];
            return std::atan2(b.x-a.x,b.y-a.y);
        };
        auto angle=[](float a){return std::remainder(a,6.283185307f);};
        const auto& now=lane[driver.index];
        if(c.spin==0) c.yaw=tangent(driver.index);
        float goal=now.limit;
        bool yield=now.node>=0 && light(now.node,now.branch,time)!=2;
        float sx=std::sin(c.yaw), sy=std::cos(c.yaw);
        auto follow=[&](float x,float y,float half){
            float dx=x-c.x,dy=y-c.y;
            float ahead=dx*sx+dy*sy;
            if(ahead>0 && ahead<26 && std::abs(dx*sy-dy*sx)<half)
                goal=std::min(goal,std::max(0.f,(ahead-6)*.92f));
        };
        const Driver* oncoming=nullptr;
        float nearestStop=1e9f;
        for(const auto& other:actors) if(&other!=&driver) {
            follow(other.car.x,other.car.y,1.85f);
            if(now.node<0 || yield) continue;
            const auto& peer=lanes[other.lane][other.index];
            // Opposing approaches share green. Hold a left turn outside
            // until through traffic passes, then let it finish crossing.
            if(peer.crossing==now.node && (now.left || peer.left)) yield=true;
            if(now.left && peer.node==now.node && peer.branch==now.branch &&
               peer.stop<nearestStop && std::cos(other.car.yaw-c.yaw)<-.5f) {
                nearestStop=peer.stop;
                oncoming=&other;
            }
        }
        // Only the front vehicle can enter. A through car queued behind a
        // left-turner must not make both front drivers wait for each other.
        if(oncoming) {
            const auto& first=lanes[oncoming->lane][oncoming->index];
            if(!first.left || oncoming->lane<driver.lane) yield=true;
        }
        if(yield) goal=std::min(goal,std::max(0.f,(now.stop-3)*.85f));
        follow(d.car.x,d.car.y,2.15f);
        if(!d.driving)follow(eye.x,eye.y,1.35f);
        c.brake=goal<c.speed-.35f || c.speed<.4f;
        const float previous=c.speed;
        c.speed+=std::clamp(goal-c.speed,-8.5f*dt,2.35f*dt);
        float ease=1-std::exp(-dt*7);
        float accel=(c.speed-previous)/std::max(.001f,dt);
        c.lean+=(std::clamp(-.016f*accel,-.015f,.13f)-c.lean)*ease;
        c.sway+=(std::clamp(.013f*c.speed*c.speed*std::tan(c.steer)/2.65f,-.1f,.1f)-c.sway)*ease;
        c.glance+=(-.7f*c.steer-.11f*c.blink-c.glance)*ease;
        driver.along+=dt*c.speed;
        c.spin=angle(c.spin+dt*c.speed/.31f);
        for(int step=0;step<4;step++){
            auto& a=lane[driver.index];
            int next=(driver.index+1)%int(lane.size());
            auto& b=lane[next];
            float length=std::max(.01f,std::hypot(b.x-a.x,b.y-a.y));
            if(driver.along>=length){driver.along-=length;driver.index=next;continue;}
            float f=driver.along/length;
            c.x=a.x+(b.x-a.x)*f;c.y=a.y+(b.y-a.y)*f;
            // Blend the two knot tangents through the wrap at ±pi. Steering
            // follows signed curvature, using a typical sedan wheelbase.
            float from=tangent(driver.index), bend=angle(tangent(next)-from);
            c.yaw=angle(from+f*bend);
            float target=std::clamp(std::atan2(2.65f*bend,length),-.55f,.55f);
            c.steer+=(target-c.steer)*(1-std::exp(-dt*12));
            // Look ahead far enough to indicate before stopping at the light.
            int k=next;
            float reach=length-driver.along;
            for(int n=0;n<15 && reach<14;++n){
                int j=(k+1)%size;
                reach+=std::hypot(lane[j].x-lane[k].x,lane[j].y-lane[k].y);
                k=j;
            }
            float turn=angle(tangent(k)-c.yaw);
            if(std::abs(turn)>.50f)c.blink=turn>0?1.f:-1.f;
            else if(std::abs(turn)<.16f && std::abs(c.steer)<.08f)c.blink=0;
            break;
        }
        if(std::hypot(c.x-eye.x,c.y-eye.y)>115)continue;
        sx=std::sin(c.yaw);sy=std::cos(c.yaw);
        c.z=d.ground.rise(c.x,c.y);
        c.pitch=std::atan2(d.ground.rise(c.x+sx,c.y+sy)-d.ground.rise(c.x-sx,c.y-sy),2.f);
        visible.push_back(c);
        obstacles.push_back({c.x,c.y,c.yaw,.92f,2.24f,c.speed*sx,c.speed*sy});
    }
    stroll(d,dt);
    d.setTraffic(obstacles);
}

// Sample each side of the authored centre lines at half-metre intervals.
// Split at driveways, walls and intersections instead of crossing live lanes.
void Roads::makePavements(const CityGround& g){
    for(const auto& street:streets)for(int side:{-1,1}){
        Walkway run;
        float offset=street.width*.5f+(street.road==0?2.2f:street.road==3?2.f:1.75f);
        auto finish=[&]{
            if(run.path.size()>=24){
                int id=int(residents.size()),model=(7*id+3)%int(figures.size());
                auto f=figures[model];
                Person p{id,model};
                p.mouth=f.mouth;p.ahead=f.ahead;
                float start=(.15f+.7f*((id*43)%97)/97.f)*(run.path.size()-1);
                residents.push_back({p,int(pavements.size()),start,f.pace*(1.05f+.01f*(id*37%21)),0,id%2?1:-1});
                pavements.push_back(std::move(run));
            }
            run={};
        };
        for(size_t i=1;i<street.points.size();++i){
            auto a=street.points[i-1],b=street.points[i];
            float length=gap(a,b);
            if(length<.01f)continue;
            float dx=(b.x-a.x)/length,dy=(b.y-a.y)/length;
            for(float t=0;t<length;t+=.5f){
                MapPoint q{a.x+t*dx+side*dy*offset,a.y+t*dy-side*dx*offset};
                if(g.edge(q.x,q.y)<.38f || g.clearance(q.x,q.y)<.5f){finish();continue;}
                if(!run.path.empty()){
                    auto prev=run.path.back();
                    float len=gap(q,prev);
                    if(len<.22f)continue;
                    if(len>1.1f || g.clearance((q.x+prev.x)*.5f,(q.y+prev.y)*.5f)<.44f)finish();
                }
                run.path.push_back(q);
            }
        }
        finish();
    }
}
void Roads::stroll(const Drive& d,float dt){
    if(figures.empty())return;
    if(pavements.empty())makePavements(d.ground);
    people.clear();
    for(auto& r:residents){
        auto& w=r.who;
        const auto& points=pavements[r.path].path;
        float end=float(points.size()-1);
        auto position=[&](float t){
            t=std::clamp(t,0.f,end);
            int i=std::min(int(t),int(end)-1);
            auto a=points[i],b=points[i+1];
            return MapPoint{a.x+(b.x-a.x)*(t-i),a.y+(b.y-a.y)*(t-i)};
        };
        auto here=position(r.along);
        auto forward=position(r.along+2*r.direction),back=position(r.along-2*r.direction);
        float target=std::atan2(forward.x-back.x,forward.y-back.y);
        float turn=std::remainder(target-w.yaw,6.2831853f);
        if(!w.walked)w.yaw=target;
        else w.yaw+=std::clamp(turn,-dt*3,dt*3);
        float pace=r.pace;
        if(r.wait>0 || (w.walked && std::abs(turn)>.6f))pace=0;
        auto q=position(r.along+1.3f*r.direction);
        if(!d.driving && gap(q,{d.camera.x,d.camera.y})<.73f)pace=0;
        float dx=q.x-d.car.x,dy=q.y-d.car.y,s=std::sin(d.car.yaw),c=std::cos(d.car.yaw);
        if(std::abs(dx*c-dy*s)<1.35f && std::abs(dx*s+dy*c)<2.8f)pace=0;
        r.wait=std::max(0.f,r.wait-dt);
        w.speed+=std::clamp(pace-w.speed,-dt*3,dt*2);
        float step=gap(position(r.along+.5f),position(r.along-.5f));
        r.along=std::clamp(r.along+r.direction*w.speed*dt/std::max(.28f,step),0.f,end);
        if((r.direction==1 && r.along==end)||(r.direction==-1 && r.along==0)){
            r.direction=-r.direction;r.wait=1.6f+.45f*(w.id%7);w.speed=0;
        }
        auto at=position(r.along);
        w.walked+=gap(here,at);
        w.rest=std::clamp(1-w.speed/r.pace,0.f,1.f);
        w.x=at.x;w.y=at.y;
        if(gap(at,{d.camera.x,d.camera.y})>78)continue;
        w.z=d.ground.height(w.x,w.y);
        people.push_back(w);
    }
}
