#include "atmosphere.hpp"
#include "assets.hpp"
#include "body.hpp"
#include "crash.hpp"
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
}
float Atmosphere::rainAt(float x,float y) const {
    if(std::abs(x)<9.5f && y> -5 && y<-.8f)
        return sq(std::max(0.f,std::abs(x)-3.8f))+sq(std::max(0.f,-2.51f-y))<1.25f*1.25f ? 0:1;
    int u=int((x+352)*2),v=int((y+80)*2);
    if(u<0 || u>=1408 || v<0 || v>=1040)return 1;
    int i=u+v*1408;
    return float((roof[i/8]&(1<<(i%8)))==0);
}
void Atmosphere::update(const Drive& d,const Roads& roads,float now,float stepX,float stepY,float stepTime,bool ultra){
    const auto& p=d.camera;
    float dt=now-previous;
    bool warp=previous<0 || dt<0 || dt>.5f || sq(oldX-p.x)+sq(oldY-p.y)>16*16;
    if(warp){particles={};dt=1.f/60;}
    if(!warp && dt>0 && !(d.driving && d.blend()<1) && sq(oldX-p.x)+sq(oldY-p.y)<sq((d.driving?90:6)*dt)){
        float response=d.driving?1:1-std::exp(-dt*18); // behind the car the eye swings round it
        velocity[0]+=((p.x-oldX)/dt-velocity[0])*response;
        velocity[1]+=((p.y-oldY)/dt-velocity[1])*response;
    }else velocity[0]=velocity[1]=0;
    previous=now;oldX=p.x;oldY=p.y;
    float g=.5f+.28f*std::sin(now*.37f)+.22f*std::sin(now*.83f+1.7f)+.12f*std::sin(now*1.9f+.4f);
    float blow=.35f+1.5f*std::max(0.f,g);
    float bearing=.32f+.21f*std::sin(.49f*now)+.085f*std::sin(1.1f*now);
    gust[2]=-std::cos(bearing)*blow;gust[3]=-std::sin(bearing)*blow;
    gust[0]+=gust[2]*dt;gust[1]+=gust[3]*dt;
    instances.clear();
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
            float dist=2.34f+(1-std::exp(-2.6f*t))*(.30f+.45f*gas);
            float u=x-sx*dist+sy*.43f+gust[2]*t*t*.16f+(rnd-.5f)*.10f*t;
            float v=y-sy*dist-sx*.43f+gust[3]*t*t*.16f;
            add({u,v,z+.21f+.05f*t+.10f*t*t,1,k,(.19f+.16f*gas)*(.65f+.35f*rnd),.035f+.34f*k,rnd,0,0,0,z});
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
            }else if(s.rate==-2 || i%2==0){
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
