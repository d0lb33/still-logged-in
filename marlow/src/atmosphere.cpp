#include "atmosphere.hpp"
#include "assets.hpp"
#include "body.hpp"
#include "crash.hpp"
#include "settings.hpp"
#include <algorithm>
#include <cmath>
#include <cstring>
#include <stdexcept>

namespace {
float hash(unsigned n) {
    n=(n<<13)^n;
    n=n*(n*n*15731u+789221u)+1376312589u;
    return float(n&0x7fffffff)/2147483648.f;
}
float sq(float x) {return x*x;}
float fract(float x) {return x-std::floor(x);}
}
void Atmosphere::load(){
    auto data=readAsset("runoff.bin");
    if(data.empty() || data.size()%sizeof(Source))throw std::runtime_error("Invalid rain sources");
    sources.resize(data.size()/sizeof(Source));
    std::memcpy(sources.data(),data.data(),data.size());
    for(unsigned i=0;i<sources.size();++i){
        float x=16*std::floor(sources[i].x/16)+8,y=16*std::floor(sources[i].y/16)+8;
        if(groups.empty()||x!=groups.back().x||y!=groups.back().y)groups.push_back({x,y,i,i});
        groups.back().end=i+1;
    }
    roof=readAsset("shelter.bin");
    if(roof.size()!=1408*1040/8)throw std::runtime_error("Invalid shelter mask");
    instances.reserve(capacity);
    hits.reserve(hitLimit);flying.reserve(hitLimit);
    drops.resize(most);
}
void Atmosphere::puddles(const std::vector<unsigned char>& water){
    unsigned head[3];
    if(water.size()<12)throw std::runtime_error("Invalid water.tex");
    std::memcpy(head,water.data(),12);
    size_t at=12,n=head[0];
    for(;n>256;n/=2)at+=n*n*4;
    if(head[0]!=head[1] || n!=256 || head[2]>13 || water.size()<at+n*n*4)throw std::runtime_error("water.tex has to stay a plain square picture");
    low.resize(n*n);
    for(size_t i=0;i<low.size();i++)low[i]=water[at+i*4];
}
float Atmosphere::rainAt(float x,float y) const {
    if(std::abs(x)<9.5f && y> -5 && y<-.8f)
        return sq(std::max(0.f,std::abs(x)-3.8f))+sq(std::max(0.f,-2.51f-y))<1.25f*1.25f ? 0:1;
    int u=int((x+352)*2),v=int((y+80)*2);
    if(u<0 || u>=1408 || v<0 || v>=1040)return 1;
    int i=u+v*1408;
    return float((roof[i/8]&(1<<(i%8)))==0);
}
void Atmosphere::update(const Drive& d,const Roads& roads,float now,float stepX,float stepY,float stepTime,bool ultra,const Lens& lens,int wanted){
    const auto& p=d.camera;
    float dt=now-previous;
    bool warp=previous<0 || dt<0 || dt>.5f || sq(oldX-p.x)+sq(oldY-p.y)>16*16;
    if(warp){particles={};dt=1.f/60;gust[0]=gust[1]=0;}
    if(!warp && dt>0 && !(d.driving && d.blend()<1) && sq(oldX-p.x)+sq(oldY-p.y)<sq((d.driving?90:6)*dt)){
        float response=d.driving?1:1-std::exp(-dt*18); // behind the car the eye swings round it
        velocity[0]+=((p.x-oldX)/dt-velocity[0])*response;
        velocity[1]+=((p.y-oldY)/dt-velocity[1])*response;
    }else velocity[0]=velocity[1]=0;
    previous=now;oldX=p.x;oldY=p.y;
    float g=.5f+.28f*std::sin(now*.37f)+.22f*std::sin(now*.83f+1.7f)+.12f*std::sin(now*1.9f+.4f);
    float blow=prefs::on(PrefSteady)?.6f:.35f+1.5f*std::max(0.f,g);
    gust[2]=-.93f*blow;gust[3]=-.30f*blow;
    gust[0]+=gust[2]*dt;gust[1]+=gust[3]*dt;
    instances.clear();
    land(d,roads,lens,now,dt,warp,wanted);
    auto add=[&](Instance e){if(instances.size()<capacity)instances.push_back(e);};
    float fx=std::sin(p.yaw),fy=std::cos(p.yaw);
    // A new burst only on the footfall, never tied to the render rate.
    auto throwFrom=[&](float x,float y,float z,float vx,float vy,float speed,bool foot,unsigned seed){
        float density=std::min(22.f,speed)*(ultra?40:18)*std::min(dt,.066f);
        int count=foot?26:int(density+hash(seed+unsigned(now*1049)));
        for(int j=0;j<count;j++){
            float r=hash(write*733+seed+unsigned(now*521));
            auto& bead=particles[write++%particles.size()];
            float t=foot?0.f:std::min(dt,.066f)*r;
            bead={x-vx*t,y-vy*t,z,foot?4.f:3.f,now-t,speed,0,r,vx,vy,0,z};
        }
    };
    // What a tyre grinds to mist hangs behind it, and leaves slowly the other way.
    auto mistFrom=[&](float x,float y,float z,float gx,float gy,float gz,float strength,float floor){
        particles[write%particles.size()]={x,y,z,0,now,strength*.36f,0,hash(write*7),gx,gy,gz,floor};
        ++write;
    };
    if(!d.driving && stepTime==now && !warp)
        throwFrom(stepX,stepY,d.ground.height(stepX,stepY),fx,fy,1,true,73);
    auto vehicle=[&](float x,float y,float z,float yaw,float speed,float gas,const vehicles::Car* other,unsigned id){
        const bool mine=!other;
        const float away=sq(x-p.x)+sq(y-p.y);
        if(away>45*45)return;
        float sx=std::sin(yaw),sy=std::cos(yaw);
        float vx=mine?d.car.vx:sx*speed,vy=mine?d.car.vy:sy*speed;
        if(std::abs(speed)>1.5f && away<30*30){
            float contacts[4][2]={};
            if(other)vehicles::wheelContacts(*other,contacts);
            for(int i=0;i<4;i++){
                float tx=mine?d.car.wheels[i].x:contacts[i][0];
                float ty=mine?d.car.wheels[i].y:contacts[i][1];
                float tz=d.ground.height(tx,ty);
                throwFrom(tx,ty,tz,vx,vy,std::abs(speed),false,id+i*97);
                float wet=mine?d.car.wheels[i].spray:0;
                if(wet>.04f)for(owed[i]=std::min(8.f,owed[i]+wet*dt*46);owed[i]>1;owed[i]-=1){
                    float wide=(.2f+.9f*hash(write*31+i))*(i%2?1.f:-1.f),back=.6f+std::abs(speed)*.10f;
                    float high=(.7f+.9f*hash(write*57+i))*(.6f+wet);
                    mistFrom(tx-sx*.2f,ty-sy*.2f,tz+.05f,sy*wide-sx*back,-sx*wide-sy*back,high,wet,tz);
                }
            }
        }
        if(other && speed>4 && hash(id+unsigned(now*1117))<std::min(1.f,dt*14)){
            float side=hash(id*3+unsigned(now*733))<.5f?-.7f:.7f,back=.5f+speed*.08f;
            float u=x+sy*side-sx*1.6f,v=y-sx*side-sy*1.6f;
            mistFrom(u,v,z+.08f,-sx*back,-sy*back,.7f+.6f*hash(write*57),std::min(.7f,speed/16),z);
        }
        // Cold exhaust at the player's own tailpipe. It keeps with the car, as in the native
        // game: left behind, a dozen puffs are nothing. Engine load brightens it.
        int n=mine && std::abs(speed)<9?12:0;
        for(int j=0;j<n;j++){
            float cycle=now/1.5f+(j+.6f*hash(id+j*61))/n,k=fract(cycle),t=k*1.5f;
            float rnd=hash(id+j*29+unsigned(cycle)*13);
            float dist=2.37f+(1-std::exp(-2.6f*t))*(.30f+.45f*gas);
            float u=x-sx*dist+sy*.43f+gust[2]*t*t*.16f+(rnd-.5f)*.10f*t;
            float v=y-sy*dist-sx*.43f+gust[3]*t*t*.16f;
            add({u,v,z+.246f+.05f*t+.10f*t*t,1,k,(.19f+.16f*gas)*(.65f+.35f*rnd),.035f+.34f*k,rnd,0,0,0,z});
        }
    };
    if(d.driving)vehicle(d.car.x,d.car.y,d.car.z,d.car.yaw,d.car.speed,d.car.load,nullptr,1);
    unsigned id=100;
    for(auto& c:roads.visible){
        vehicle(c.x,c.y,c.z,c.yaw,c.speed,.23f,&c,id);
        id+=59;
    }
    // The spray shader handles the first and last part of each puff's life.
    auto folk=roads.people;
    // Sam and Jules breathe too: mouths and paces from their own files, as crowd.dat has them of the others.
    if(body::sam.there){const auto& f=body::sam.folk;folk.push_back({8999,0,f.at.x,f.at.y,f.at.z,3.14159265f-f.yaw,f.walked,f.still>0?0:1.228f,f.still,1.6095f,.1635f});}
    if(body::jules.there && !body::jules.headless){const auto& f=body::jules.folk;folk.push_back({9000,0,f.at.x,f.at.y,f.at.z,3.14159265f-f.yaw,f.walked,f.still>0?0:1.222f,f.still,1.5735f,.1599f});}
    for(const auto& w:folk){
        if(sq(w.x-p.x)+sq(w.y-p.y)>81)continue;
        const bool friends=w.id>=8999;
        const float t=w.id==8999?body::sam.folk.time:w.id==9000?body::jules.folk.time:now;
        const unsigned n=w.id==9000 && body::sam.there; // Sam comes first in the native game's list
        unsigned who=w.id*71+(friends?n*13:0);
        float every=2.9f+.9f*hash(who);
        float cycle=friends?t/every+.18f*std::sin(t*.31f+n)+(t<1?1:0):now/every+.18f*std::sin(now*.31f+w.id)+hash(who+47)+1;
        unsigned k=unsigned(cycle);
        float big=hash(who+k*7);
        if(big<.42f)continue;
        float length=.55f+.6f*hash(who+k*11),life=.75f+.35f*big;
        float sx=std::sin(w.yaw),sy=std::cos(w.yaw);
        for(int j=0;j<6;j++){
            float r=hash(who+k*5+j*17),r2=hash(who+k*3+j*29);
            float born=(j+.7f*r)*length/6,age=fract(cycle)*every-born;
            if(age<=0 || age>=life)continue;
            float q=age/life,out=w.ahead+.015f+(1-std::exp(-3.4f*age))*(.13f+.11f*r)-w.speed*age;
            float side=(r2-.5f)*.16f*q;
            float fall=.45f+.55f*std::sin(3.14159f*std::min(1.f,(born+.12f)/length));
            // None of it inside the face of somebody who walks.
            float clear=std::clamp((out-w.ahead*.35f)/(w.ahead*.65f+.03f),0.f,1.f);
            float opacity=.34f*big*fall*(.55f+.45f*r2)*clear*clear*(3-2*clear);
            add({w.x+sx*out+sy*side+gust[2]*age*.16f,w.y+sy*out-sx*side+gust[3]*age*.16f,
                w.z+w.mouth+(.09f*r-.03f)*age,1.25f,q,opacity,.018f+(.055f+.05f*r)*std::sqrt(q),r,0,0,0,w.z});
        }
    }
    for(auto& item:particles){
        if(item.b>0 && now-item.a<1.3f && sq(item.x-p.x)+sq(item.y-p.y)<sq(item.kind==0?47.f:32.f))add(item);
    }
    // Vents and water dripping off awnings. Only visit blocks around the lens.
    for(auto& group:groups){
        if(sq(group.x-p.x)+sq(group.y-p.y)>54*54)continue;
        for(unsigned i=group.start;i<group.end;i++){
            auto& s=sources[i];
            float dx=s.x-p.x,dy=s.y-p.y;
            float reach=s.rate>0 ? 24:s.rate==-1 ? 26:42;
            if(dx*fx+dy*fy<-3 || dx*dx+dy*dy>reach*reach)continue;
            float z=d.ground.height(s.x,s.y);
            if(s.rate>0){
                float phase=now*s.rate+hash(i);
                int n=std::min(ultra?7:4,1+int(s.rate*1.2f));
                for(int j=0;j<n;j++){
                    float age=(fract(phase)+j)/s.rate;
                    if(s.z-4.905f*age*age<z)break;
                    add({s.x,s.y,s.z,2,age,s.rate,0,hash(i+unsigned(phase-j)*13),0,0,0,z});
                }
                add({s.x,s.y,s.z,2,-1,s.rate,fract(phase),hash(i),0,0,0,z});
                // The last one to reach the ground, where they have worn themselves a puddle.
                const float fall=std::sqrt(std::max(s.z-z,.05f)/4.905f),nth=std::floor(phase-fall*s.rate);
                const float landed=(phase-nth)/s.rate-fall,r=hash(i+unsigned(nth)*13),kerb=d.ground.edge(s.x,s.y);
                show(lens,s.x+(r-.5f+gust[2]*.11f)*fall,s.y+(.3f*r-.15f+gust[3]*.11f)*fall,z,landed,1.25f+.5f*r,
                     i*97+unsigned(nth)*31,kerb>0 && kerb<.36f?0:1,wanted>=10000?1:wanted>=8000?.75f:.5f);
            }else if(const unsigned i=unsigned(s.z);s.rate==-2 || i%2==0){ // its place in the native game's list, which has every other drain steam
                int count=s.rate==-2?12:6;
                for(int j=0;j<count;j++){
                    float cycle=now/3.4f+(j+hash(i*97+j))/count,k=fract(cycle),t=k*3.4f;
                    float rnd=hash(i*131+j*17+unsigned(cycle)*7);
                    float x=s.x+(rnd-.5f)*.3f+gust[2]*t*t*.10f;
                    float y=s.y+(hash(i+j*53+unsigned(cycle))-.5f)*.3f+gust[3]*t*t*.10f;
                    add({x,y,z+.02f+.62f*t-.05f*t*t,1,k,(.55f+.45f*hash(i*31))*(count==12?.34f:.19f),
                         .16f+.85f*k,rnd,0,0,0,z});
                }
            }
        }
    }
    burst(p,now);
    rings=int(hits.size());
    hits.insert(hits.end(),flying.begin(),flying.end());
}
// Does water stand here? Rain.metal, poolAt(), and pond_common.glsl.
bool Atmosphere::wet(const CityGround& ground,float x,float y) const {
    const int s=ground.surface(x,y);
    if(s>=4)return false;
    const float kerb=ground.edge(x,y);
    if(kerb>0 && kerb<.36f)return false; // the kerbstone stands proud and drains
    auto ease=[](float a,float b,float v){v=std::clamp((v-a)/(b-a),0.f,1.f);return v*v*(3-2*v);};
    float u=(x+20)/44,v=-(y+24)/44;
    const float away=ease(0,22,std::max(std::abs(x-2)-16,0.f)+std::max(std::abs(y+8)-12,0.f));
    v+=away*(.055f*std::sin(x*.093f+.8f)+.040f*std::sin(x*.231f+y*.05f)+.022f*std::sin(x*.61f+2));
    u+=away*.045f*std::sin(y*.17f+1.3f);
    auto fold=[](float a){return std::abs(fract(a*.5f)*2-1);};
    auto read=[&](float a,float b){return low[size_t(std::min(int(b*256),255))*256+size_t(std::min(int(a*256),255))]/255.f;};
    const float m=.45f+.17f*away;
    const float deep=read(1-fold(u),fold(v))*(1-m)+read(1-fold(v*.37f+.31f),1-fold(u*.37f+.31f))*m;
    const float gx=(ground.rise(x+.7f,y)-ground.rise(x-.7f,y))/1.4f,gy=(ground.rise(x,y+.7f)-ground.rise(x,y-.7f))/1.4f;
    const float slope=std::min(1.f,(gx*gx+gy*gy)*20),g=kerb<.03f && s<2?ease(-.52f,-.06f,kerb):0;
    return (s==3?5.865f:s==2?6.6f:7.55f)-deep*10-.42f*(s==3?1.6f:s==2?2.6f:4.2f)-slope*3+g*g*2.3f>0;
}
static bool inView(const Atmosphere::Lens& l,float x,float y,float z,float more){
    const float a=x-l.eye[0],b=y-l.eye[1],c=z-l.eye[2],w=a*l.front[0]+b*l.front[1]+c*l.front[2];
    return w>.25f && std::abs(a*l.right[0]+b*l.right[1]+c*l.right[2])*l.right[3]<w*more+.12f &&
           std::abs(a*l.up[0]+b*l.up[1]+c*l.up[2])*l.front[3]<w*more+.12f;
}
// The same of a place on the ground. Paving and steps lie up to this much over the coarse map it
// comes from, and where exactly only the graphics chip knows: near your feet that decides.
static bool groundInView(const Atmosphere::Lens& l,float x,float y,float z,float more){
    return inView(l,x,y,z,more) || inView(l,x,y,z+.35f,more);
}
constexpr float falls=.16f,stands=.95f,dries=.24f; // seconds in sight before it lands; after it, in water and on stone
// The drops that land near you live on, each until its last ring is gone. Rain.metal, rainLand().
void Atmosphere::land(const Drive& d,const Roads& roads,const Lens& l,float now,float dt,bool cut,int wanted){
    hits.clear();flying.clear();
    ++picture;
    const int count=std::min(most,wanted);
    if(!count)return;
    const float flat=std::max(.01f,std::hypot(l.right[0],l.right[1])),fx=-l.right[1]/flat,fy=l.right[0]/flat;
    const bool level=l.front[2]>-.55f;
    const float fine=prefs::on(PrefSteady)?-1:wanted>=10000?1.f:wanted>=8000?.75f:.5f;
    // Cars near by, whose metal keeps it off the road.
    struct Shell {float x,y,sx,sy,wide,ahead,back,high;};
    Shell shells[12];int cars=0;
    auto shell=[&](float x,float y,float z,float yaw,const std::string& model){
        if(cars==12 || sq(x-l.eye[0])+sq(y-l.eye[1])>24*24)return;
        const bool bus=model=="bus",lorry=model=="lorry",mine=model=="halden";
        shells[cars++]={x,y,std::sin(yaw),std::cos(yaw),bus?1.25f:lorry?1.1f:.89f,bus?5.4f:lorry?3.5f:2.3f,bus?5.4f:lorry?3.4f:2.3f,
                        z+(bus?3.f:lorry?2.8f:mine?1.42f:1.4f)};
    };
    shell(d.car.x,d.car.y,d.car.z,d.car.yaw,"halden");
    for(const auto& c:roads.visible)shell(c.x,c.y,c.z,c.yaw,c.model);
    // When the lens is torn round, all of them are to be thrown anew. Not in one picture.
    int patience=cut?count*5:6000;
    for(int n=0;n<count;n++){
        const unsigned k=(first+unsigned(n))%unsigned(count);
        auto& a=drops[k];
        const bool lost=a.kind==7 || !groundInView(l,a.x,a.y,a.z,1.3f);
        const float past=now-a.when;
        if(cut || lost || past>(a.kind==1?stands:dries) || past<-.5f){
            if(patience<=0){a.kind=7;continue;}
            const unsigned seed=k*1664525u+picture*22695477u;
            for(unsigned i=0;i<5;i++){
                --patience;
                const float h=hash(seed+i*7919),r=level?.4f+16*h:6*h,t=(hash(seed+i*7919+57131)*2-1)*(level?1.15f:3.14159265f);
                const float c=std::cos(t),s=std::sin(t);
                a.x=l.eye[0]+r*(fx*c+fy*s)+velocity[0]*.12f;a.y=l.eye[1]+r*(fy*c-fx*s)+velocity[1]*.12f;
                a.z=d.ground.height(a.x,a.y);
                if(inView(l,a.x,a.y,a.z,1.25f))break;
            }
            const float h=hash(seed+104729);
            a.big=.55f+.95f*h*h*h;a.seed=seed>>3;
            a.kind=-1;
            for(int i=0;i<cars && a.kind<0;i++){
                const auto& c=shells[i];
                const float dx=a.x-c.x,dy=a.y-c.y,along=dx*c.sx+dy*c.sy;
                if(std::abs(dx*c.sy-dy*c.sx)>c.wide || along>c.ahead || along<-c.back)continue;
                a.kind=2;
                const bool cabin=c.ahead>3 || (along<.75f && along>-1.5f); // not its bonnet or its boot
                a.z=cabin?c.high:c.high-.45f;
            }
            if(a.kind<0)a.kind=rainAt(a.x,a.y)<.5f?7:a.z<-1?3:wet(d.ground,a.x,a.y)?1:0;
            if(a.kind==3)a.z=-1.7f;
            // One thrown away because the lens turned comes back in the middle of its life, or the ground would fall quiet.
            const float late=hash(seed+104729+57131);
            a.when=now+falls-(cut || lost || dt>.1f?late*(falls+(a.kind==1?stands:dries)):.03f*late);
        }
        show(l,a.x,a.y,a.z,now-a.when,a.big,a.seed,a.kind,fine);
    }
    first=(first+7919)%unsigned(count);
}
void Atmosphere::show(const Lens& l,float x,float y,float z,float age,float big,unsigned seed,int kind,float fine){
    if(kind==7 || age<=-falls || age>stands || !groundInView(l,x,y,z,1.12f))return;
    seed&=4095;
    const auto put=[&](std::vector<Hit>& to,int shape){
        if(to.size()>=hitLimit/2)return;
        const float n=float(1+shape+(int(std::clamp((big-.5f)*170,0.f,255.f))<<4)+int(seed<<12));
        to.push_back({x,y,age,kind==1?-n:n});
    };
    if(age<0){put(flying,0);return;}
    const bool pool=kind==1 || kind==3;
    const float far=std::sqrt(sq(x-l.eye[0])+sq(y-l.eye[1])+sq(z-l.eye[2]));
    if(age<.10f && far<8 && big>(kind==1?.62f:.85f))put(flying,1);
    // A big drop throws a few beads you can follow. Most are too small to throw anything you would see.
    if(age<(kind==1?.34f:.22f) && fine>0){
        const float k=std::clamp((big-.55f)/.45f,0.f,1.f);
        for(int i=0,few=int((far<5?5:3)*fine*k*k*(3-2*k)+hash(seed)*.9f);i<few;i++)put(flying,3+i);
    }
    if(pool && age>.045f && age<.24f && far<9 && big>1.05f)put(flying,2);
    if(kind==1 && big>.66f)put(hits,1);
}
void Atmosphere::burst(const Walk& eye,float now){
    clouds.clear();
    const auto& scene=crash::scene;
    if(scene.steam.empty() && scene.jets.empty())return;
    auto ease=[](float a,float b,float x){x=std::clamp((x-a)/(b-a),0.f,1.f);return x*x*(3-2*x);};
    auto die=[](int n){return hash(unsigned(n));};
    auto far2=[&](space::V3 a){return sq(a.x-eye.x)+sq(a.y-eye.y)+sq(a.z-eye.z);};
    for(int i=0;i<int(scene.steam.size());i++){
        const auto& e=scene.steam[i];
        if(far2(e.at)>=40*40)continue;
        for(int j=0;j<44;j++){  // hot: it climbs fast, then the wind has it
            float x=now/2.6f+(j+.7f*die(i*53+j))/44,k=fract(x),t=k*2.6f;
            float s=die(i*23+j*31+int(x)*17),z=die(i*7+j*41+int(x)*5);
            float px=e.at.x+(s-.5f)*(.55f+.30f*t)+gust[2]*t*t*.13f,py=e.at.y+(z-.5f)*(.30f+.30f*t)+gust[3]*t*t*.13f;
            float pz=e.at.z+.85f*(1-std::exp(-1.3f*t))+.16f*t;
            clouds.push_back({{px,py,pz,k},{0,0,0,.42f*e.hard*(.5f+.5f*z)*ease(0,.10f,k)*std::pow(1-k,1.5f)},{.07f+.50f*k,pz-9,s,1}});
        }
    }
    for(int i=0;i<int(scene.jets.size());i++){
        const auto& e=scene.jets[i];
        if(far2(e.at)>=70*70)continue;
        for(int j=0;j<190;j++){
            float x=now/2+(j+.8f*die(i*59+j))/190,k=fract(x),t=k*2;
            int n=i*29+j*37+int(x)*19;
            float s=die(n),z=die(n+7),a=6.283f*die(n+13);
            // It comes in gulps: some throw high and thick, some hardly come up.
            // And the higher it is, the more the wind has of it.
            float born=now-t,gulp=.5f+.28f*std::sin(born*7.3f+i*2)+.22f*std::sin(born*17.9f+1.3f*std::sin(born*3.1f));
            float pull=.30f+.14f*std::sin(born*1.1f)+.12f*s,up=(6.6f+1.7f*gulp+1.3f*z*z)*std::sqrt(e.hard),wide=.12f+1.05f*s*s;
            float gx=std::cos(a)*wide*t+gust[2]*t*t*pull,gy=std::sin(a)*wide*t+gust[3]*t*t*pull,gz=up*t-4.9f*t*t;
            if(gz<=-.1f)continue;
            float fall=ease(.55f,1.10f,t); // whole on its way up, rags on its way down
            float px=e.at.x+gx,py=e.at.y+gy,pz=e.at.z+gz;
            clouds.push_back({{px,py,pz,fall},
                {std::cos(a)*wide+gust[2]*t*2*pull,std::sin(a)*wide+gust[3]*t*2*pull,up-9.8f*t,e.hard*(.50f-.16f*fall)*(.15f+.85f*gulp)*(.4f+.6f*z)},
                {.055f+.07f*std::min(t,1.f)+.12f*fall,e.at.z-(t<.2f?1.f:.02f),s,4}});
            if(j%5==0)clouds.push_back({{px,py,pz,k},{0,0,0,e.hard*.10f*ease(.3f,.8f,t)},{.25f+.3f*fall,e.at.z-.02f,s,0}});
        }
        for(int j=0;j<22;j++){  // and what it beats out of the road
            float x=now/.7f+(j+die(i*43+j))/22,k=fract(x);
            int n=i*11+j*47+int(x)*23;
            float s=die(n),a=6.283f*die(n+5),r=.3f+1.5f*std::sqrt(s);
            clouds.push_back({{e.at.x+std::cos(a)*r,e.at.y+std::sin(a)*r,e.at.z+.05f+.5f*k,k},
                {0,0,0,.16f*e.hard*(1-k)*ease(0,.15f,k)},{.16f+.4f*k,e.at.z-.02f,s,0}});
        }
    }
    if(clouds.size()>cloudLimit)clouds.resize(cloudLimit);
}
