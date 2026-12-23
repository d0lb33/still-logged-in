// The game itself without a picture: streets, traffic, crashes, getting out
// and in, being put back on the road. The counterpart of
// game3d/Bench/play.swift, with the same dice.
//   play MODE SEED MINUTES     MODE: trips, rest, doors, feet
#include "drive.hpp"
#include "roads.hpp"
#include "traffic.hpp"
#include <cstdio>
#include <cstdlib>
#include <map>
#include <string>
using namespace space;
int main(int n,char** a) {
    if(n<4)return 2;
    const std::string mode=a[1];
    const int seed=std::atoi(a[2]);
    const float minutes=float(std::atof(a[3]));
    Drive game;
    Roads city;
    if(!game.load())return 1;
    city.load();city.exploring=true;
    game.setAspect(2);
    const auto& ground=game.ground;
    const auto& car=game.car;
    city.travel(game,{0,-5});
    city.update(game,1/60.f,0);
    const auto& life=*city.streetLife();
    const auto& roads=life.roads;
    traffic::Dice dice{uint64_t(seed)};
    constexpr float bounds[]={-352,-80,352,440}; // as in city.json
    float t=0,lastBlow=-9,metres=0;
    std::map<std::string,float> told;
    std::map<int,V2> seen;
    int faults=0,blows=0,rammed=0,outs=0,puts=0,passed=0,fresh=1;
    auto here=[&]{return V2{car.x,car.y};};
    auto feet=[&]{return V2{game.camera.x,game.camera.y};};
    auto fault=[&](const char* k,V2 p,const std::string& s) {
        auto u=told.find(k);
        if(u!=told.end() && t-u->second<5)return;
        told[k]=t;faults++;
        std::printf("FAULT\t%s\t%.1f\t%.1f\t%.2f\t%.0f\t%s\n",k,p.x,p.y,ground.height(p),t,s.c_str());
    };
    auto say=[](const char* f,auto... v){char s[200];std::snprintf(s,sizeof s,f,v...);return std::string(s);};
    auto view=[&](V2 p) { // could it be seen from the eye, nothing solid between
        const Walk& e=game.lens();
        const V2 d=p-V2{e.x,e.y};
        const float l=len(d);
        if(l>=70 || std::abs(turnOf(std::atan2(d.x,d.y)-e.yaw))>=.75f)return false;
        for(float u=1.5f;u<l-3;u+=.5f)if(ground.clear(V2{e.x,e.y}+d/l*u).distance<.05f)return false;
        return true;
    };
    std::vector<V2> outline;
    for(float y=-2.135f;y<=2.14f;y+=.305f){outline.push_back({.62f,y});outline.push_back({-.62f,y});}
    for(float x=-.4f;x<=.41f;x+=.2f){outline.push_back({x,2.135f});outline.push_back({x,-2.135f});}
    auto tight=[&]{float m=9;const Frame f=game.frame();for(V2 q:outline)m=std::min(m,ground.clear(f.point({q.x,q.y,.48f}).plan()).distance);return m;};
    auto onCar=[&]()->const traffic::Auto* {
        const Frame f=game.frame();
        for(auto& b:life.autos)for(V2 o:outline) {
            const V2 d=f.point({o.x,o.y,0}).plan()-b->at,u=b->ahead();
            if(std::abs(dot(d,V2{u.y,-u.x}))<b->half().x && std::abs(dot(d,u))<b->half().y)return b.get();
        }
        return nullptr;
    };
    auto step=[&](Controls h,float dt=0) {
        if(dt==0)dt=seed%3==0?1/30.f:1/60.f;
        const V2 was=here();
        t+=dt;
        city.update(game,dt,t);game.update(dt,h);city.after(game);
        metres+=gap(was,here());
        game.noises.clear();city.horns.clear();city.knocks.clear();
        auto& s=crash::sounds;s.broke.clear();s.news.clear();s.knocks.clear();
        if(game.takeBump()>=.35f && game.seated()){blows++;lastBlow=t;}
        if(mode=="feet")return;
        if(fresh>0){fresh--;seen.clear();for(auto& b:life.autos)seen[b->id]=b->at;}
        std::map<int,V2> next;
        for(auto& p:life.autos) {
            auto& b=*p;
            const char* kind=traffic::kindNames[b.kind];
            const bool going=b.state==traffic::State::driving;
            next[b.id]=b.at;
            auto old=seen.find(b.id);
            if(old==seen.end()) {
                if(view(b.at))fault("appears",b.at,say("%s out of nowhere, %.0f m off",kind,gap(b.at,{game.lens().x,game.lens().y})));
            }else if(gap(old->second,b.at)>std::abs(b.speed)*dt+len(b.going())*dt+.35f)fault("skips",b.at,say("%s moves %.2f m in a picture at %.1f m/s, state %d",kind,gap(old->second,b.at),b.speed,int(b.state)));
            if(going && ground.clear(b.at).distance<.6f)fault("in wall",b.at,say("%s drives through something solid",kind));
            if(going && b.held>100)fault("jam",b.at,say("%s stands %.0f s, blocked by %d; we are %.0f m off",kind,b.held,b.blocker,gap(b.at,here())));
            if(going)for(auto& c:life.autos)if(c->id>b.id && c->state==traffic::State::driving) {
                traffic::Touch m;
                if(traffic::touch(b.at,b.ahead(),b.half(),c->at,c->ahead(),c->half(),m) && m.depth>.2f)fault("through",b.at,say("%s and %s %.2f m in each other",kind,traffic::kindNames[c->kind],m.depth));
            }
        }
        for(auto& p:seen)if(!next.count(p.first)) {
            const float d=gap(p.second,{game.lens().x,game.lens().y});
            if(d<55 && view(p.second))fault("vanishes",p.second,say("%.0f m off",d));
        }
        seen=std::move(next);
        if(!std::isfinite(game.lens().x+car.x))fault("number",here(),"");
    };
    auto go=[&](float s,Controls h){const float end=t+s;while(t<end)step(h);};
    auto hands=[](float steer=0,float throttle=0,float brake=0){Controls c;c.steer=steer;c.throttle=throttle;c.brake=brake;return c;};
    auto place=[&](V2 p){city.travel(game,{p.x,p.y});city.update(game,0,t);fresh=2;seen.clear();};
    auto somewhere=[&]{const auto& q=roads.ways[dice.pick(int(roads.ways.size()))];const auto g=roads.place(q.id,dice.roll()*q.length);return V2{g.x,g.y};};
    auto anywhere=[&](float least,float most){V2 h;do h={dice.roll(bounds[0]+5,bounds[2]-5),dice.roll(bounds[1]+5,bounds[3]-5)};while(ground.clear(h).distance<least || ground.clear(h).distance>most);return h;};
    while(t<minutes*60) {
        if(mode=="trips") {
            place(somewhere());game.view=dice.pick(3);
            go(1.5f,hands());
            int i=-1;
            float close=1e9f;
            for(auto& w:roads.ways)if(w.turn==network::Turn::lane){const float d=roads.near(w.id,here()).off;if(d<close){close=d;i=w.id;}}
            float slow=0;
            constexpr float limits[]={8,14,25};
            const float limit=limits[dice.pick(3)],end=t+240;
            const bool rude=dice.pick(4)==0;
            while(t<end) {
                const V2 p=here();
                const float v=car.speed;
                float s=roads.near(i,p).s;
                if(s>roads.ways[i].length-1.5f){const auto& x=roads.ways[i].next;if(x.empty())break;i=x[dice.pick(int(x.size()))];s=0;}
                int j=i;
                float f=s+std::max(5.f,v*.7f);
                while(f>roads.ways[j].length){f-=roads.ways[j].length;if(roads.ways[j].next.empty())break;j=roads.ways[j].next[0];}
                const auto g=roads.place(j,f);
                const V2 to=V2{g.x,g.y}-p,fw{std::sin(car.yaw),std::cos(car.yaw)},r{fw.y,-fw.x};
                float goal=std::min(limit,std::max(3.5f,roads.capAt(j,f)*1.1f));
                if(!rude)for(auto& b:life.autos){const V2 q=b->at-p;const float y=dot(q,fw);if(y>0 && y<8+v*1.5f && std::abs(dot(q,r))<2.1f)goal=std::min(goal,std::max(0.f,y-7)*.6f);}
                step(hands(clamp(std::atan2(dot(to,r),dot(to,fw))*1.9f,-1,1),clamp((goal-v)*.6f,0,1),clamp((v-goal-.7f)*.4f,0,1)));
                slow=std::abs(v)<.4f && goal>2?slow+1/60.f:0;
                if(slow>3){go(2,hands(dice.roll(-1,1),0,1));slow=0;if(dice.pick(3)==0)break;}
            }
        }else if(mode=="rest") {
            // Stood in the lane with a foot on the brake: nobody may run into it, and it may not hold them up for ever.
            std::vector<int> w;
            for(auto& q:roads.ways)if(q.turn==network::Turn::lane && q.length>40 && q.traffic)w.push_back(q.id);
            const auto& q=roads.ways[w[dice.pick(int(w.size()))]];
            const auto g=roads.place(q.id,q.length*dice.roll(.35f,.8f));
            place({g.x,g.y});game.mend();game.spawn(g.x,g.y,pi/2-g.w);city.clear({g.x,g.y},12);fresh=2;
            game.view=dice.pick(3);
            const bool foot=dice.pick(3)==0;
            go(1.2f,hands());
            if(foot) { // and over to the pavement: nobody drives over a person to get past
                game.toggleCar();go(1.5f,hands());
                const V2 r{std::sin(car.yaw+pi/2),std::cos(car.yaw+pi/2)};
                for(float d=4;d<=16;d+=.5f){const V2 p=here()+r*d;if(!roads.road.holds(p) && ground.clear(p).distance>.5f){game.stand(p.x,p.y,car.yaw);fresh=2;break;}}
            }
            const float from=t;
            float speed=0;
            while(t<from+150) {
                step(hands());
                const float moved=len(game.frame().at.plan()-V2{g.x,g.y});
                if(moved>.6f && speed==0 && t>from+.5f){speed=moved;rammed++;fault("rammed",here(),foot?"standing empty in the lane":"standing in the lane");break;}
            }
            passed++;
        }else if(mode=="doors") {
            const V2 h=anywhere(.5f,1e9f);
            place(dice.pick(2)==0?h:somewhere());puts++;
            if(tight()<.235f)fault("put into",here(),say("%.2f m from something solid",tight()));
            if(auto* b=onCar())fault("put onto",here(),say("a %s stands there",traffic::kindNames[b->kind]));
            go(2,hands());
            if(std::abs(car.speed)>.4f)fault("rolls",here(),"after being put there");
            if(dice.pick(2)==0) {
                go(dice.roll(1,6),hands(dice.roll(-1,1),.7f));go(3,hands());
                for(int k=0;std::abs(car.speed)>.4f && k<400;k++)step(hands(0,car.speed<0?.3f:0,car.speed>0?1:0));
            }
            if(!game.canLeave())continue;
            if(!game.toggleCar()){fault("no way out",here(),"the door does not open");continue;}
            outs++;
            for(int k=0;k<150 && !game.settled();k++)step(hands());
            if(game.driving || !game.settled()){fault("no way out",here(),"");continue;}
            if(ground.clear(feet()).distance<.22f)fault("out into",feet(),say("stands %.2f m from something solid",ground.clear(feet()).distance));
            for(auto& b:life.autos)if(gap(b->at,feet())<.8f)fault("out under",feet(),traffic::kindNames[b->kind]);
            const V2 from=feet();
            Controls w;
            const float way=dice.roll(-pi,pi),k=dice.roll(.4f,1);
            w.analogWalk=true;w.right=std::cos(way)*k;w.forward=std::sin(way)*k;
            go(1.2f,w);
            const V3 q=game.frame().inside({feet().x,feet().y,car.z});
            if(std::abs(q.x)<.8f && std::abs(q.y)<2)fault("in own car",feet(),say("%.2f to the side, %.2f along",q.x,q.y));
            if(gap(from,feet())<.1f){w.right=-w.right;w.forward=-w.forward;go(1.2f,w);if(gap(from,feet())<.1f)fault("cannot walk",feet(),"");}
            const V2 door=game.frame().point({1.5f,.1f,0}).plan();
            game.stand(door.x,door.y,0);fresh=2;
            step(hands());
            if(!game.canEnter())fault("cannot get in",feet(),"");
            else {game.toggleCar();for(int i=0;i<240 && !game.seated();i++)step(hands());if(!game.seated())fault("not in",here(),"");}
        }else if(mode=="feet") {
            // Up to something solid within 1.6 m, then on against it for two seconds: never into it or through it, and never held up where there is a way on half a metre to the side.
            const V2 h=anywhere(.35f,1.6f);
            if(gap(h,here())<6)continue;
            const auto c=ground.clear(h);
            const float slant=dice.roll(-1.45f,1.45f),way=std::atan2(-c.away.x,-c.away.y)+slant;
            constexpr float often[]={1/60.f,1/30.f,1/15.f};
            const float dt=often[dice.pick(3)];
            const V2 on{std::sin(way),std::cos(way)},side{on.y,-on.x};
            city.clear({h.x,h.y},9);
            game.stand(h.x,h.y,way);outs++;
            Controls w;w.analogWalk=true;w.forward=dice.pick(2)==0?.7f:1;
            V2 was=h;
            float stuck=0;
            for(int i=0;i<int(2.2f/dt);i++) {
                step(w,dt);
                const V2 p=feet();
                const float d=gap(p,was),room=ground.clear(p).distance;
                metres+=d;
                if(room<.12f){fault("foot in wall",p,say("%.2f m from it at %.0f pictures a second, pushing %.0f deg off the straight",room,1/dt,slant*57.3f));break;}
                bool through=false;
                const int m=std::max(1,int(d/.04f));
                for(int k=1;k<m;k++)through|=ground.clear(was+(p-was)*(k/float(m))).distance<.05f;
                if(through){fault("foot through",p,say("from %.2f %.2f, %.2f m in a picture",was.x,was.y,d));break;}
                stuck=d<.12f*dt?stuck+dt:0;
                bool free=false;
                for(float k:{-.55f,-.4f,-.25f,.25f,.4f,.55f}) {
                    bool ok=ground.clear(p+side*k*.5f).distance>.3f;
                    for(float u:{0.f,.2f,.4f})ok&=ground.clear(p+side*k+on*u).distance>.33f;
                    free|=ok;
                }
                if(stuck>.8f && free){fault("foot caught",p,say("%.0f deg off the straight, on %.2f %.2f, room %.2f",slant*57.3f,on.x,on.y,room));break;}
                was=p;
            }
        }else return 2;
    }
    std::printf("%s seed %d: %.1f hours, %.0f km, %d blows, %d put back, %d times out, %d stood, %d rammed, %d faults\n",mode.c_str(),seed,t/3600,metres/1000,blows,puts,outs,passed,rammed,faults);
}
