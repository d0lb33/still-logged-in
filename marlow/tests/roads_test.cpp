#include "roads.hpp"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <algorithm>
#include <string>
#include <vector>

static void require(bool ok,const char* message){
    if(!ok){std::fprintf(stderr,"Traffic test: %s\n",message);std::exit(1);}
}


static float gap(MapPoint a,MapPoint b) {return std::hypot(a.x-b.x,a.y-b.y);}

// Where the evening starts, and that it comes back as it was left.
static void saving(Drive& d) {
    Roads roads;
    roads.load();
    roads.exploring=true;
    require(roads.spots().size()==17 && roads.places()==0,"seventeen places, none found yet");
    require(!roads.resume(d,"") && !roads.resume(d,"MARLOWCITY1\n1 2") && !roads.resume(d,"MARLOWCITY1\n1 2 nan 0 0 0 0 0 0 0 0 end"),
            "a damaged save was taken");
    roads.begin(d);
    require(!d.driving && gap({d.camera.x,d.camera.y},{-86,362.5f})<.5f,"the first evening starts at the lookout");
    require(gap({d.car.x,d.car.y},{-95.9f,389.3f})<25,"the car waits near by");
    for(int i=0;i<330;i++){roads.update(d,1.f/60,i/60.f);d.update(1.f/60,{});}
    // Walk up to a place: it is found once, by name.
    const auto spot=roads.spots()[4];
    d.stand(spot.at.x,spot.at.y,0);
    for(int i=0;i<90;i++)roads.update(d,1.f/60,6+i/60.f);
    require(roads.places()==1 && roads.visited[4] && roads.found==4 && roads.unsaved,"a place was not found");
    for(int i=0;i<330;i++)roads.update(d,1.f/60,8+i/60.f);
    require(roads.found<0,"the name of the place stays up");
    const auto words=roads.remember(d);
    require(places::keep(words) && places::recall()==words,"the save did not come back from the disk");
    Drive other;
    require(other.load(),"ground");
    Roads later;
    later.load();
    require(later.resume(other,places::recall()),"the save was refused");
    require(!other.driving && gap({other.camera.x,other.camera.y},{d.camera.x,d.camera.y})<.5f &&
            gap({other.car.x,other.car.y},{d.car.x,d.car.y})<.5f && later.places()==1 && later.visited[4],"another evening came back");
    // Nobody wakes up inside a building.
    d.stand(0,8,0);
    require(later.resume(other,roads.remember(d)) && other.camera.y<0,"saved inside the theatre");
    d.camera.x=0;d.camera.y=-5;
}

// Straight to every place, and by road to every place, doing as told.
static void ways(Drive& d) {
    Roads roads;
    roads.load();
    roads.exploring=true;
    float clock=0;
    int turns=0;
    for(int i=0;i<int(roads.spots().size());i++) {
        const auto& p=roads.spots()[i];
        const MapPoint at{p.at.x,p.at.y};
        roads.travel(d,at);
        require(d.driving && gap({d.car.x,d.car.y},at)<45,"put down far from the place");
        const auto stood=d.ground.clear({d.car.x,d.car.y}).distance;
        require(stood>.85f,"put down in a wall");
        roads.update(d,0,clock);
        const int next=(i*5+3)%17==i?0:(i*5+3)%17;
        roads.head(next,{d.car.x,d.car.y});
        require(roads.navigating && roads.guide.goal.place==next && roads.guide.goal.name==roads.spots()[next].name,"no way to a place");
        const auto way=roads.guide.route;
        roads.visited[next]=false;
        for(float s=0;s<way.length() && roads.navigating;s+=.4f) {
            size_t k=1;
            while(k+1<way.points.size() && way.along[k]<s)k++;
            const auto a=way.points[k-1],u=space::unit(way.points[k]-a),q=a+u*(s-way.along[k-1]);
            d.car.x=q.x;d.car.y=q.y;d.car.yaw=std::atan2(u.x,u.y);
            d.camera.x=q.x;d.camera.y=q.y;
            const int was=roads.guide.side;
            roads.update(d,1.f/30,clock+=1.f/30);
            turns+=roads.guide.side!=0 && was==0;
        }
        if(roads.navigating)require(gap({way.points.back().x,way.points.back().y},{roads.spots()[next].at.x,roads.spots()[next].at.y})>=16,"never arrived");
        else require(roads.visited[next] && roads.found>=0,"arrived without finding it");
        roads.cancel();
        require(roads.route.empty() && !roads.navigating && roads.guide.hint.empty(),"still guided");
    }
    require(turns>20,"no turns were announced");
    std::printf("Ways: every place reached, %d turns announced\n",turns);
}

int main(){
    Drive d;
    require(d.load(),"could not load the city ground");
    saving(d);
    Roads roads;
    roads.load();
    d.stand(0,-5,0);
    roads.update(d,0,0);
    require(!roads.people.empty(),"no pedestrians by the Marlow");
    require(roads.trafficCount()>0,"no active drivers");
    float off=0,tight=9;
    for(int frame=1;frame<3600;++frame){
        roads.update(d,1.f/30,frame/30.f);
        for(auto& p:roads.people){
            tight=std::min(tight,d.ground.clearance(p.x,p.y));
            require(p.model>=0 && p.model<10 && p.speed>=0 && p.speed<3 && p.rest>=0 && p.rest<=1,"invalid pedestrian");
            off=std::max(off,-d.ground.edge(p.x,p.y));
        }
    }
    // Every point of every street must be reachable from the theatre.
    int destinations=0;
    for(const auto& street:roads.streets) for(auto point:street.points){
        MapPoint from{d.camera.x,d.camera.y};
        if(gap(point,from)<=20 || street.width==4.7f) continue; // no cars in the passage
        roads.destination(point,from);
        require(roads.navigating && roads.metres>0 && !roads.route.empty(),"unreachable road");
        require(gap(roads.route.back(),point)<14.5f,"wrong route endpoint");
        ++destinations;
    }
    require(destinations>0,"no roads");
    roads.cancel();
    // Four districts without drawing: what the pictures are given.
    constexpr MapPoint eyes[]={{-8,-24},{37,71},{33,208},{-200,23}};
    int checks=0,moving=0,stopped=0,left=0,right=0,steering=0,lit=0;
    float close=9;
    int tick=3600;
    for(auto eye:eyes){
        d.stand(eye.x,eye.y,0);
        for(int frame=0;frame<120*60;frame++,tick++){
            roads.update(d,1.f/60,tick/60.f);
            if(frame%12)continue;
            for(const auto& c:roads.visible){
                require(c.driverId>0 && std::isfinite(c.yaw+c.spin+c.pitch+c.roll+c.lean+c.sway+c.glance) && std::abs(c.steer)<=.8f,"invalid pose");
                close=std::min(close,d.ground.clearance(c.x,c.y));
                ++checks;
                moving+=c.speed>3;stopped+=c.speed<.2f;lit+=c.lights>0;
                left+=c.blink==-1;right+=c.blink==1;steering+=std::abs(c.steer)>.1f;
            }
        }
    }
    require(moving && stopped && left && right && steering && lit,"missing motion, lamps, steering or signal behavior");
    require(close>.5f,"a car in a wall");
    std::printf("Roads: %d routes, %d drivers, %d visible poses, walkers at most %.2f m off the kerb and %.2f m from a wall\n",
                destinations,roads.trafficCount(),checks,off,tight);
    require(tight>0,"walker in a wall");

    // A car driven into a cone, and one left across a lane.
    int cone=-1;
    roads.travel(d,{0,-5});
    float clock=tick/60.f;
    roads.update(d,0,clock);
    std::vector<vehicles::Prop> near=vehicles::props;
    float yaw=0;
    for(size_t i=0;i<near.size() && cone<0;i++)for(int k=0;k<16 && cone<0;k++) {
        yaw=k*.3926991f;
        bool free=true;
        for(float s=2;s<=7;s+=.5f)free&=d.ground.clear({near[i].under[0]-std::sin(yaw)*s,near[i].under[1]-std::cos(yaw)*s}).distance>1.3f;
        if(free)cone=int(i);
    }
    require(cone>=0,"nothing loose by the theatre");
    const auto at=near[size_t(cone)].under;
    d.spawn(at[0]-std::sin(yaw)*6,at[1]-std::cos(yaw)*6,yaw,true);
    int heard=0;
    Controls go;
    go.throttle=1;
    for(int i=0;i<240;i++) {
        roads.update(d,1.f/60,clock+=1.f/60);
        d.update(1.f/60,go);
        heard+=int(roads.knocks.size());roads.knocks.clear();
    }
    require(heard>0,"a car went through a loose thing without a sound");

    float x=0,y=0;
    bool found=false;
    for(auto& c:roads.visible)if(c.speed>6 && !found){x=c.x+std::sin(c.yaw)*25;y=c.y+std::cos(c.yaw)*25;d.spawn(x,y,c.yaw+1.57f,false);d.stand(x+3,y,0);found=true;}
    if(found) {
        int horns=0;
        for(int i=0;i<60*40;i++){roads.update(d,1.f/60,clock+=1.f/60);horns+=int(roads.horns.size());roads.horns.clear();}
        std::printf("A car left across a lane: %d horns in 40 s\n",horns);
    }
    std::printf("Loose things: %d heard\n",heard);
    ways(d);
}
