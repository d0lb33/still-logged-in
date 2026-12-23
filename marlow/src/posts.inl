// Included by crash.cpp. In the order of city/Posts.swift. What Swift hands to
// another thread for a picture or two is done at once here: it was cooked.
namespace crash {
Turn Turn::back() const {
    const V3 p=cross(y,z),q=cross(z,x),r=cross(x,y);
    const float d=dot(x,p);
    return {p/d,q/d,r/d};
}
Turn Turn::turned(Quat q) const {
    const Frame f(q,{});
    auto one=[&](V3 v){return f.way(act(f.own(v)));};
    return {one({1,0,0}),one({0,1,0}),one({0,0,1})};
}
namespace {
Turn heavy(const Lift& l,float mass) {
    const float* t=l.turn;
    return Turn{V3(t[0],t[3],t[4])*mass,V3(t[3],t[1],t[5])*mass,V3(t[4],t[5],t[2])*mass}.back();
}
}

Posts::Posts(Smash& s,const Floor& g):smash(s),ground(g),entries(uproot()) {
    stand();
    smash.onTouch=[this](int k){lean(k);};
    smash.onBreak=[this](int k,V2 v){snap(k,v);};
}
void Posts::stand() {
    downs.clear();sparks.clear();jets.clear();blind.clear();litter.clear();bare.clear();bank=0;
    smash.posts.clear();
    for(auto& e:entries) {
        const Make& m=make(e.kind);
        Smash::Post p;
        p.at=e.at.plan();p.r=e.r;p.low=e.at.z-.2f;p.high=e.at.z+e.high;p.hold=m.hold;p.way=m.way;
        smash.posts.push_back(p);
    }
}
Posts::Fallen* Posts::find(int k) {
    for(auto& d:downs)if(d.post==k)return &d;
    return nullptr;
}
// Out of the block it goes, whole, at the first hard touch.
void Posts::lean(int k) {
    if(find(k) || k>=int(entries.size()))return;
    const Entry& e=entries[k];
    if(e.whole.touch.empty())return;
    Fallen d;
    d.post=k;d.kind=e.kind;d.foot=e.at;d.mass=make(e.kind).mass;
    d.touch=e.whole.touch;d.middle=e.whole.middle;d.turnIn=heavy(e.whole,d.mass);
    d.at=e.at+d.middle;
    downs.push_back(std::move(d));
}
// The foot has let go. v: how fast the metal went that broke it.
void Posts::snap(int k,V2 v) {
    lean(k);
    Fallen* found=find(k);
    if(!found || found->loose)return;
    Fallen& d=*found;
    const Entry& e=entries[k];
    const Make& m=make(e.kind);
    const float fast=len(v);
    const V2 way=fast>.1f?v/fast:V2{0,1};
    pose(d);
    d.loose=d.moving=true;d.age=0;
    // Struck low: the foot flies ahead with the bumper and the head stays behind.
    const V3 hit=e.at+V3(smash.posts[k].gone,std::min(.55f,e.high*.6f)),r=hit-d.at,n(way,0);
    const Turn i=d.turnIn.turned(d.q);
    const V3 rn=cross(r,n);
    const float j=fast*(d.mass>60?.62f:1)/(1/d.mass+dot(rn,i.act(rn)));
    d.v+=n*(j/d.mass);d.w+=i.act(rn*j);
    if(d.mass<60) {
        d.v.z+=std::min(2.5f,fast*dice.roll(.05f,.16f));
        const float a=dice.roll(-1,1),b=dice.roll(-1,1),c=dice.roll(-2,2);
        d.w+=V3(a,b,c)*std::min(1.f,fast/8);
    }
    // Cut, and folded where the bumper met it: that side is flat, the tube has gone wide, and the foot hangs back.
    if(!e.broken.touch.empty()) {
        d.kink=m.kink*std::min(1.4f,.5f+fast/14);d.way=way;
        const V3 w(way,0),middle=e.broken.middle+w*(d.kink*e.broken.near);
        d.touch=e.broken.touch;
        if(d.kink>0)for(auto& p:d.touch) {
            if(!(p.z<1.2f))continue;
            const float near=std::max(0.f,1-std::abs(p.z-.55f)/(p.z<.55f?std::min(.36f,.55f-std::max(m.open,0.f)):.36f)),along=dot(p,w);
            p+=w*(d.kink*near-along*.42f*near*(along<0?1.2f:.4f));
        }
        d.at+=d.q.act(middle-d.middle);
        d.middle=middle;d.turnIn=heavy(e.broken,m.mass);
    }
    if(e.lamp>=0)d.dying=0;
    for(int s:e.signals)if(std::find(blind.begin(),blind.end(),s)==blind.end())blind.push_back(s);
    if(onDown)onDown(k);
    if(onKnock)onKnock(m.sound,hit,std::min(1.f,.45f+fast/25),m.rate);
    if(e.lamp>=0 || !e.signals.empty())spark(e.at+V3(0,0,std::max(.1f,m.cut)),26,3.4f);
    if(e.kind==hydrant)jets.push_back({e.at+V3(0,0,.02f),0});
    if(forget)forget(e.at.plan(),e.r);
}
void Posts::spark(V3 p,int n,float v) {
    for(int i=0;i<n;i++) {
        const float a=dice.roll(-1,1),b=dice.roll(-1,1),c=dice.roll();
        sparks.push_back({p,V3(a,b,c*1.1f)*v,0,dice.roll(.25f,.9f)});
    }
    if(sparks.size()>160)sparks.erase(sparks.begin(),sparks.end()-160);
}
// Still held by its foot: it leans as far as it was pushed.
void Posts::pose(Fallen& d) const {
    const V2 g=smash.posts[d.post].gone;
    const float l=len(g);
    d.q=l>1e-4f?Quat::about(std::min(.5f,std::atan(l/.55f)),V3(-g.y,g.x,0)/l):Quat{};
    d.at=d.foot+d.q.act(d.middle);
}

// MARK: each picture

// push: the cars that are near.
void Posts::step(float dt,const std::vector<Pusher>& push) {
    for(size_t i=sparks.size();i-->0;) {
        auto& s=sparks[i];
        s.left+=dt;s.v.z-=9.8f*dt;s.at+=s.v*dt;
        const float z=ground.height(s.at.plan())+.01f;
        if(s.at.z<z){s.at.z=z;s.v={s.v.x*.6f,s.v.y*.6f,-s.v.z*.35f};}
        if(s.left>s.life)sparks.erase(sparks.begin()+i);
    }
    for(auto& j:jets)j.age+=dt;
    if(downs.empty())return;
    bool moved=false;
    for(auto& d:downs) {
        if(!d.loose)pose(d);
        // The lamp stutters, burns up once and is out; its light goes from the street with it.
        if(d.dying>=0 && d.lamp>0) {
            d.dying+=dt;
            const float t=d.dying,life=d.kind==old?.16f:.42f,beat=std::sin(t*71)+std::sin(t*43+1)*.8f;
            d.lamp=t>life?0:beat>-.3f?1:.02f;
        }
        // Somebody drives into it, or over it.
        if(d.loose && !d.moving && std::any_of(push.begin(),push.end(),[&](auto& p){return near(p,d);})){d.moving=true;d.calm=0;}
        moved=moved || d.moving;
    }
    bank=std::min(bank+dt,.1f);
    constexpr float h=1/240.f;
    while(bank>=h){bank-=h;for(auto& d:downs)if(d.moving)tick(d,h,push);}
    if(moved)lie();
}
bool Posts::near(const Pusher& p,const Fallen& d) {
    if(!(len2(p.v)>.04f && len2(p.m.at-d.at)<80))return false;
    return std::any_of(d.touch.begin(),d.touch.end(),[&](V3 t) {
        const V3 l=p.m.inside(d.at+d.q.act(t-d.middle));
        return l.x>p.lo.x-.12f && l.y>p.lo.y-.12f && l.z>p.lo.z-.12f && l.x<p.hi.x+.12f && l.y<p.hi.y+.12f && l.z<p.hi.z+.12f;
    });
}
void Posts::tick(Fallen& d,float h,const std::vector<Pusher>& push) {
    const Make& m=make(d.kind);
    const float one=1/d.mass;
    d.age+=h;d.quiet-=h;
    d.v.z-=9.81f*h;
    d.v*=1-.03f*h;d.w*=1-.15f*h;
    d.at+=d.v*h;
    const float s=len(d.w);
    if(s>30)d.w*=30/s;
    if(s>1e-4f)d.q=(Quat::about(s*h,d.w/s)*d.q).unit();
    const Turn i=d.turnIn.turned(d.q);
    const Frame lies(d.q,{});
    const float top=entries[d.post].high-1.2f;
    float lift=0,loud=0;
    V3 place=d.at;
    bool resting=false,head=false;
    auto blow=[&](V3 r,V3 n,float into,float bounce,float rub,V3 u) {
        const V3 rn=cross(r,n);
        const float j=-(1+bounce)*into/(one+dot(rn,i.act(rn)));
        d.v+=n*(j*one);d.w+=i.act(rn*j);
        const V3 flat=u-n*dot(u,n);
        const float l=len(flat);
        if(l>1e-3f) {
            const V3 t=flat/l,rt=cross(r,t);
            const float f=std::min(rub*j,l/(one+dot(rt,i.act(rt))));
            d.v-=t*(f*one);d.w-=i.act(rt*f);
        }
    };
    for(V3 t:d.touch) {
        const V3 r=lies.way(t-d.middle),p=d.at+r;
        const V2 g=p.plan();
        if(p.z<d.foot.z+1.5f) {
            const float deep=ground.height(g)-p.z;
            if(deep>-.004f) {
                resting=true;
                const V3 n=ground.normal(g),u=d.v+cross(d.w,r);
                const float into=dot(u,n);
                if(into<0){if(-into>loud){loud=-into;place=p;head=t.z>top;}blow(r,n,into,into<-.6f?m.bounce:0,.55f,u);}
                lift=std::max(lift,deep-.004f);
            }
        }
        if(d.age>.02f && p.z<d.foot.z+9) {
            const Clear c=ground.clear(g);
            if(c.distance<.03f && len2(c.away)>.25f && len2(g-d.foot.plan())>.4f) {
                const V3 n(c.away,0),u=d.v+cross(d.w,r);
                const float into=dot(u,n);
                if(into<0){if(-into>loud){loud=-into;place=p;head=t.z>top;}blow(r,n,into,.05f,.4f,u);}
            }
        }
        for(auto& c:push) {
            const V3 l=c.m.inside(p),a=l-c.lo,b=c.hi-l;
            if(!(a.x>0 && a.y>0 && a.z>0 && b.x>0 && b.y>0 && b.z>0))continue;
            // the nearest way out, never downward
            float best=b.z;
            V3 n{0,0,1};
            if(a.x<best){best=a.x;n={-1,0,0};}
            if(b.x<best){best=b.x;n={1,0,0};}
            if(a.y<best){best=a.y;n={0,-1,0};}
            if(b.y<best){best=b.y;n={0,1,0};}
            const V3 w=c.m.way(n),u=d.v+cross(d.w,r)-c.v-cross(c.w,p-c.m.at);
            const float into=dot(u,w)-std::min(1.5f,best*4);
            if(into<0){if(-into>loud){loud=-into;place=p;}blow(r,w,into,0,.35f,u);}
        }
    }
    d.at.z+=lift*.35f;
    if(resting){d.w*=1-1.2f*h;d.v*=1-.4f*h;}
    if(loud>1.2f && d.quiet<=0) {
        d.quiet=.14f;
        if(onKnock)onKnock(m.lands?m.lands:m.sound,place,std::min(1.f,loud/9)*(d.mass>60?.9f:.6f),m.rate*dice.roll(.94f,1.08f));
        if(head && loud>2.5f && entries[d.post].lamp>=0 && bare.insert(d.post).second && onKnock)onKnock("car_glass",place,.9f,1.05f);
        if(loud>2.5f && d.mass>60)spark(place,7,1.8f);
    }
    const float going=len(d.v)+len(d.w)*.5f;
    d.calm=going<.12f?d.calm+h:going>.35f?0:d.calm;
    if(d.calm>.4f || d.at.z<-30){d.moving=false;d.v=d.w={};}
    if(!(len2(d.at)<1e12f)){d.at=d.foot;d.moving=false;d.v=d.w={};d.q={};}
}
// A post across the road, as a box on the ground.
void Posts::lie() {
    litter.clear();
    for(auto& d:downs) {
        if(!d.loose || d.moving || !(d.mass>60) || d.touch.size()<2)continue;
        const V2 c=d.at.plan();
        auto on=[&](V3 t){return (d.at+d.q.act(t-d.middle)).plan();};
        float most=-1,lo=1e9f,hi=-1e9f;
        V2 far;
        for(V3 t:d.touch){const V2 p=on(t);if(len2(p-c)>most){most=len2(p-c);far=p;}}
        const V2 u=unit(far-c+V2{1e-5f,0});
        for(V3 t:d.touch){const float a=dot(on(t)-c,u);lo=std::min(lo,a);hi=std::max(hi,a);}
        if(hi-lo>1.2f)litter.push_back({c+u*((lo+hi)/2),u,{.2f,(hi-lo)/2}});
    }
}
}
