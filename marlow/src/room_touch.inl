// The same camera basis is used for rendering, the projected HUD and the
// inverse ray through the player's fingertip. All positions are normalized.
namespace {
struct ScreenPoint {float x=0,y=0;bool valid=false;};
ScreenPoint project(const room_camera_t& c,float x,float y,float z){
    auto dot=[&](const float* a){return (x-c.roomEye[0])*a[0]+(y-c.roomEye[1])*a[1]+(z-c.roomEye[2])*a[2];};
    float depth=dot(c.roomForward);
    if(depth<=.1f)return {};
    return {.5f+.5f*dot(c.roomRight)*c.roomRight[3]/depth,.5f-.5f*dot(c.roomUp)*c.roomForward[3]/depth,true};
}
struct Pick {
    Event event=Event::none;
    const Door* door=nullptr;
    const props::Thing* item=nullptr;
    Point target{};
    float distance=1e6f,size=1e6f;
};
const props::Thing* thingAt(int room,const char* id){
    for(auto& t:props::all){
        const char* name=std::strchr(t.key,'/');
        if(name && (t.key[0]=='l')==(room==0) && !std::strcmp(name+1,id))return &t;
    }
    return nullptr;
}
Pick object(int room,const Point& p){
    Pick hit;
    if(!player.entered || p.size[0]<=0)return hit;
    if(!std::strcmp(p.name,"booth.phone")){
        if(player.dark && !player.picked)hit.event=Event::phone;
    }else if((hit.item=thingAt(room,p.name))){
        hit.event=!std::strcmp(p.name,"jamb")?Event::jamb:
            !std::strcmp(p.name,"fire.front")?Event::fire:
            !std::strcmp(p.name,"fire.paper")?Event::paper:Event::examine;
    }
    hit.target=p;
    return hit;
}
Pick leaf(int room,const Door& d){
    Pick hit;
    hit.door=&d;
    if(d.front())hit.event=player.tried?Event::frontLift:Event::doorStuck;
    else if(d.is("stair"))hit.event=Event::stairOpen;
    else if(d.is("booth"))hit.event=Event::boothOpen;
    else if(!std::strncmp(d.name,"stalls_",7))hit.event=Event::seats;
    else{
        const char* key=d.is("balcony")?"door.balcony":d.is("office_manager")?"door.manager":
            d.is("office_cash")?"door.cash":!std::strncmp(d.name,"front0",6)?"door.front0":"door.front2";
        if((hit.item=thingAt(room,key)))hit.event=Event::examine;
    }
    return hit;
}
ScreenPoint handle(const room_camera_t& c,const Door& d,float a){
    return project(c,d.x+.88f*(std::cos(a)*d.dx-std::sin(a)*d.dy),
                     d.y+.88f*(std::cos(a)*d.dy+std::sin(a)*d.dx),d.z+1.1f);
}
Pick pick(const Walk& w,float aspect,float x,float y){
    Pick best;
    if(!player.playing || !(aspect>0 && x>=0 && x<=1 && y>=0 && y<=1))return best;
    auto c=camera(w,0,aspect);
    float dir[3]{},length=0;
    for(int i=0;i<3;i++){
        dir[i]=c.roomForward[i]+c.roomRight[i]*(2*x-1)/c.roomRight[3]+c.roomUp[i]*(1-2*y)/c.roomForward[3];
        length+=dir[i]*dir[i];
    }
    for(auto& v:dir)v/=std::sqrt(length);
    auto contains=[](const Point& p,const Point& q){
        return std::abs(p.x-q.x)<p.size[0]*.5f && std::abs(p.y-q.y)<p.size[1]*.5f && std::abs(p.z-q.z)<p.size[2]*.5f;
    };
    auto offer=[&](Pick h,float t,float size,float reach){
        if(h.event==Event::none || t>reach)return;
        if(!h.door && !best.door && size>best.size && contains(h.target,best.target))return;
        if(t<best.distance-.35f || (size<best.size && (t<best.distance+.35f ||
            (!h.door && !best.door && contains(best.target,h.target))))){
            h.distance=t;h.size=size;best=h;
        }
    };
    for(int i=0;i<2;i++){
        auto& r=theatre.halls[i];
        for(auto& p:r.uses){
            auto h=object(i,p);
            if(h.event==Event::none)continue;
            float lo=0,hi=1e6f;
            float delta[]={p.x-w.x,p.y-w.y,p.z-w.z};
            for(int j=0;j<3;j++){
                float half=std::max(.05f,p.size[j]*.5f);
                float d=std::abs(dir[j])<1e-6f?1e-6f:dir[j];
                float a=(delta[j]-half)/d,b=(delta[j]+half)/d;
                lo=std::max(lo,std::min(a,b));hi=std::min(hi,std::max(a,b));
            }
            if(lo<=hi)offer(h,lo,std::hypot(p.size[0],p.size[1],p.size[2]),p.reach+.5f);
        }
        for(auto& d:r.doors){
            float a=angle(d),dx=d.dx*std::cos(a)-d.dy*std::sin(a),dy=d.dx*std::sin(a)+d.dy*std::cos(a);
            float k=dx*dir[1]-dy*dir[0];
            if(std::abs(k)<.05f)continue;
            float t=((d.y-w.y)*dx-(d.x-w.x)*dy)/k;
            float along=((w.x+t*dir[0]-d.x)*dx+(w.y+t*dir[1]-d.y)*dy)/(dx*dx+dy*dy);
            float z=w.z+t*dir[2]-d.z;
            if(t>0 && along>-.02f && along<1.02f && z>0 && z<2.4f)offer(leaf(i,d),t,2.2f,2.4f);
        }
    }
    return best;
}
float& opening(const Door& d){return d.front()?player.frontAngle:d.is("stair")?player.stairAngle:player.boothAngle;}
bool& opened(const Door& d){return d.front()?player.lifted:d.is("stair")?player.stair:player.booth;}
}
int dots(const Walk& w,float aspect,MarlowDot* out,int capacity){
    if(!active() || holding() || player.hold>0 || !out || capacity<=0)return 0;
    auto c=camera(w,0,aspect);
    int n=0,nearest=-1;
    float best=1e6f;
    auto add=[&](ScreenPoint q,float dist,float reach,const char* label){
        if(n>=capacity || dist>=reach+.9f || !q.valid || q.x<=.06f || q.x>=.94f || q.y<=.08f || q.y>=.92f)return;
        float center=std::hypot(q.x-.5f,q.y-.5f);
        if(dist<reach+.35f && std::abs(q.x-.5f)<.24f && std::abs(q.y-.5f)<.22f && center<best){nearest=n;best=center;}
        out[n++]={std::round(q.x*500)/500,std::round(q.y*500)/500,0,label};
    };
    for(int i=0;i<2;i++){
        auto& r=theatre.halls[i];
        for(auto& p:r.uses){
            auto h=object(i,p);
            if(h.event!=Event::none)add(project(c,p.x,p.y,p.z),std::hypot(p.x-w.x,p.y-w.y,p.z-w.z),
                p.reach,h.item?h.item->label:"Phone");
        }
        for(auto& d:r.doors){
            if(!(d.front() || d.is("stair") || d.is("booth")) || opened(d) || d.is("front1.r"))continue;
            add(handle(c,d,angle(d)),std::hypot(d.x+.88f*d.dx-w.x,d.y+.88f*d.dy-w.y,d.z+1.1f-w.z),2.15f,
                d.front()?(player.tried?"Lift and push":"Front doors"):d.is("stair")?"Stairs":"Projection booth");
        }
    }
    if(nearest>=0)out[nearest].nearby=1;
    return n;
}
Event tap(const Walk& w,float aspect,float x,float y){
    if(holding()){player.lowering=true;return Event::none;}
    if(player.hold>0){player.hold=0;return Event::none;}
    auto h=pick(w,aspect,x,y);
    if(h.event==Event::none)return Event::none;
    player.item=h.item;player.target=h.target;player.offer=h.event;
    return use();
}
bool grab(const Walk& w,float aspect,float x,float y){
    if(holding() || player.drag || player.hold>0)return false;
    auto h=pick(w,aspect,x,y);
    auto d=h.door;
    if(!d || !(d->front() || d->is("stair") || d->is("booth")))return false;
    auto q=handle(camera(w,0,aspect),*d,angle(*d));
    if(!q.valid || std::abs(q.x-x)>.16f || std::abs(q.y-y)>.16f)return false;
    player.drag=d;player.lift=0;return true;
}
Event pull(const Walk& w,float aspect,float dx,float dy){
    auto& p=player;
    if(!p.drag)return Event::none;
    const auto& d=*p.drag;
    if(d.front() && !p.lifted){
        p.lift-=dy;
        if(!p.tried && (std::abs(p.lift)>.015f || std::abs(dx)>.01f)){
            p.drag=nullptr;p.offer=Event::doorStuck;return use();
        }
        if(p.lift>.07f){p.offer=Event::frontLift;return use();}
        return Event::none;
    }
    auto c=camera(w,0,aspect);
    auto a=handle(c,d,angle(d)),b=handle(c,d,angle(d)+d.degrees*rad*.04f);
    if(!a.valid || !b.valid)return Event::none;
    float u=(b.x-a.x)/.04f,v=(b.y-a.y)/.04f;
    if(std::hypot(u,v)<.12f){u=0;v=-.35f;}
    auto& amount=opening(d);
    float step=std::clamp((dx*u+dy*v)/(u*u+v*v),-.2f,.2f);
    bool started=amount<.02f && step>0;
    amount=std::clamp(amount+step,0.f,1.f);
    if(started && !d.front()){p.offer=d.is("stair")?Event::stairOpen:Event::boothOpen;return use();}
    return Event::none;
}
void letGo(){
    if(auto d=player.drag){
        if(!d->front())opened(*d)=opening(*d)>.08f;
        player.drag=nullptr;
    }
}
bool holding(){return player.liftedNode!=0;}
float takeBump(){const float b=player.bump;player.bump=0;return b;}
void spin(const Walk& w,float dx,float dy){
    if(!holding() || player.lowering)return;
    auto c=camera(w,0,1);
    auto rotate=[&](const float* axis,float delta){
        float* q=player.turn;
        float k=std::sin(2*delta),a=std::cos(2*delta);
        float x=k*axis[0],y=k*axis[1],z=k*axis[2];
        float next[]={a*q[0]+x*q[3]+y*q[2]-z*q[1],a*q[1]+y*q[3]+z*q[0]-x*q[2],
                      a*q[2]+z*q[3]+x*q[1]-y*q[0],a*q[3]-x*q[0]-y*q[1]-z*q[2]};
        float norm=0;
        for(float v:next)norm+=v*v;
        for(int i=0;i<4;i++)q[i]=next[i]/std::sqrt(norm);
    };
    rotate(c.roomRight,dy);rotate(c.roomUp,dx);
}
void pinch(float factor){
    if(!active() || !std::isfinite(factor))return;
    if(factor>0){player.hold=0;player.pinch=std::clamp(player.pinch*factor,1.f,2.6f);}
    else if(player.pinch<1.15f)player.pinch=1;
}
