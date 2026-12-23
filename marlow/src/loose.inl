namespace loose {
using namespace space;
const Make makes[kinds]={
    {"bag",{.284f,.29f,.261f},11,Sound::bag,1,.8f,0},
    {"barrel",{.296f,.293f,.441f},24,Sound::bin,.65f,.35f,.3f},
    {"bin",{.275f,.275f,.406f},14,Sound::bin,1,.4f,.3f},
    {"chair",{.21f,.259f,.431f},6,Sound::sign,1.25f,.45f,.25f},
    {"cone",{.19f,.19f,.355f},5,Sound::cone,1,.65f,.35f},
    {"crate",{.30f,.212f,.177f},9,Sound::crate,1,.5f,.2f},
    {"paperbox",{.22f,.228f,.557f},40,Sound::crash,1.2f,.4f,.15f},
    {"sign",{.31f,.237f,.502f},13,Sound::sign,1,.5f,.15f}};

// As a car sees it: a box standing on the ground, big enough for the way it lies.
motor::Mover Thing::solid() const {
    const V3 up=turn.act({0,0,1}),half=make().half;
    const bool stands=std::abs(up.z)>.7f;
    const float wide=std::max(half.x,half.y);
    const V3 u=stands?turn.act({0,1,0}):up;
    motor::Mover m;
    m.half=stands?half:V3(wide,half.z,wide);
    m.at=middle-V3(0,0,m.half.z);m.yaw=std::atan2(u.x,u.y);
    m.velocity=velocity;m.spin=-spin.z;m.mass=make().mass;
    return m;
}
void Things::make(const std::vector<Plan::Loose>& plan) {
    homes.clear();knocks.clear();bank=0;dice=traffic::Dice(1984);
    for(auto& l:plan)for(int k=0;k<kinds;k++)if(l.kind==makes[k].name) {
        Thing t;
        t.kind=k;t.middle=l.at+V3(0,0,makes[k].half.z);t.turn=Quat::about(l.yaw,{0,0,1});
        homes.push_back(t);
    }
    things=homes;
}
void Things::near(V2 p,float far,std::vector<int>& out) const {
    out.clear();
    for(int i=0;i<int(things.size());i++)if(len2(things[i].middle.plan()-p)<far*far)out.push_back(i);
}
void Things::knock(int i,float k) {
    auto& t=things[i];
    if(t.quiet>0 || !(k>.04f))return;
    t.quiet=.16f;
    knocks.push_back({&t.make(),t.middle,k});
}
void Things::struck(int i,V3 v,float) {
    auto& t=things[i];
    const V2 go=v.plan();
    const float fast=len(go);
    t.moving=true;t.calm=0;
    // Hit low, so it goes up and over.
    t.velocity={go.x,go.y,std::max(t.velocity.z,std::min(4.5f,fast*dice.roll(.12f,.30f)))};
    if(fast>.3f) {
        const V3 axis=V3(-go.y,go.x,0)/fast;
        const float turn=std::min(16.f,fast*dice.roll(.5f,1.1f)/std::max(.3f,t.make().half.z))*(dice.roll()<.5f?1:-.6f);
        const float a=dice.roll(-2,2),b=dice.roll(-2,2),c=dice.roll(-4,4);
        t.spin=axis*turn+V3(a,b,c)*std::min(1.f,fast/5);
    }
    knock(i,std::min(1.f,fast/9));
}
// Nudged along the way somebody is walking.
void Things::kicked(int i,V2 v) {
    if(!(len(v)>.4f))return;
    auto& t=things[i];
    t.moving=true;t.calm=0;
    const float light=std::min(1.f,9/t.make().mass);
    const V3 push=V3(v,0)*light;
    if(dot(t.velocity,push)<len2(push)){t.velocity+=push*.6f;t.spin+=V3(-v.y,v.x,0)*(light*.9f);}
    knock(i,.12f*light);
}
void Things::step(float dt,const Floor& ground,V2 eye) {
    bank=std::min(bank+dt,.1f);
    constexpr float h=1/120.f;
    while(bank>=h){bank-=h;for(int i=0;i<int(things.size());i++)if(things[i].moving)tick(i,h,ground);}
    // Out of sight for good, things are put back where they stood: the city tidies up after you.
    for(size_t i=0;i<things.size();i++)if(!things[i].moving && things[i].calm>0 &&
        gap(things[i].middle.plan(),eye)>140 && gap(homes[i].middle.plan(),eye)>140)things[i]=homes[i];
}
void Things::tick(int i,float h,const Floor& ground) {
    Thing t=things[i];
    const Make& m=t.make();
    const V3 e=m.half;
    t.quiet-=h;
    t.velocity.z-=9.81f*h;
    t.velocity*=1-.05f*h;t.spin*=1-.5f*h;
    t.middle+=t.velocity*h;
    const float w=len(t.spin);
    if(w>1e-4f)t.turn=(Quat::about(w*h,t.spin/w)*t.turn).unit();
    // Turning is as heavy as a ball of about its size: near enough for something this light.
    const float inertia=m.mass*len2(e)*.36f;
    float deep=0,loud=0;
    int touching=0;
    for(int k=0;k<8;k++) {
        const V3 c=t.turn.act({k&1?e.x:-e.x,k&2?e.y:-e.y,k&4?e.z:-e.z}),p=t.middle+c;
        const float under=ground.height(p.plan())-p.z;
        if(!(under>0 && under<.6f))continue;
        touching++;
        deep=std::max(deep,under);
        const V3 n=ground.normal(p.plan()),v=t.velocity+cross(t.spin,c);
        const float into=dot(v,n);
        if(!(into<0))continue;
        loud=std::max(loud,-into);
        const V3 rn=cross(c,n);
        const float j=-(1+(into<-.7f?m.bounce:0))*into/(1/m.mass+dot(rn,rn)/inertia)*.5f;
        t.velocity+=n*(j/m.mass);t.spin+=rn*(j/inertia);
        const V3 along=v-n*into;
        const float s=len(along);
        if(s>1e-3f) {
            const V3 d=along/s,rd=cross(c,d);
            const float f=std::min(m.slide*j,s/(1/m.mass+dot(rd,rd)/inertia)*.5f);
            t.velocity-=d*(f/m.mass);t.spin-=rd*(f/inertia);
        }
    }
    t.middle.z+=deep*.4f;
    // Walls, posts and parked cars.
    const Clear c=ground.clear(t.middle.plan());
    const float r=std::min(e.x,e.y);
    if(c.distance<r) {
        t.middle+=V3(c.away*((r-c.distance)*.5f),0);
        const float into=dot(t.velocity.plan(),c.away);
        if(into<0){t.velocity-=V3(c.away*(into*(1+m.bounce)),0);t.spin*=.8f;loud=std::max(loud,-into);}
    }
    if(touching)t.spin*=1-1.6f*h;
    // On a kerb's edge it would rock for ever; half a second of hardly moving is enough.
    const float going=len(t.velocity)+len(t.spin)*.3f;
    t.calm=going<.35f?t.calm+h:going>.8f?.0001f:t.calm;
    if(t.calm>.5f || t.middle.z<-20){t.moving=false;t.velocity={};t.spin={};}
    things[i]=t;
    if(loud>.9f)knock(i,std::min(1.f,loud/7)*.7f);
}
}
