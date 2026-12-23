// Included by roads.cpp. In the order of city/Pileup.swift. The finer mesh of
// a kind is the picture's own affair; here it only counts whose there is room for.
using crash::Crush;
using crash::Smash;
using space::V2;
using space::V3;
using space::Quat;

Pileup::Pileup(traffic::City& c,std::shared_ptr<crash::Ours> o,const space::Floor& g):city(c),ours(std::move(o)),ground(g) {
    ours->others=this;
    ours->smash.before=[this](float dt){tick(dt);};
    city.metal=[this](int id){return find(id)!=nullptr;};
}
Pileup::~Pileup() {
    ours->others=nullptr;ours->smash.before=nullptr;ours->smash.cars={&ours->metal};
    crash::scene.cars.clear();crash::scene.soon.clear();
}
Pileup::Guest* Pileup::find(int id) const {
    for(auto& g:guests)if(g->id==id)return g.get();
    return nullptr;
}
void Pileup::before(V2 p,V2 v) {
    // One that is gone is gone, in the middle of folding too.
    guests.erase(std::remove_if(guests.begin(),guests.end(),[&](auto& g) {
        for(auto& a:city.autos)if(a->id==g->id){g->car=a.get();return false;}
        return true;
    }),guests.end());
    const int most=std::max(crash::wrecks,shown());
    std::fill(std::begin(soon),std::end(soon),99.f);
    list.clear();wild.clear();
    for(auto& a:city.autos)if(a->state==traffic::State::sliding || a->state==traffic::State::folding)wild.push_back(a.get());
    for(auto& at:city.autos) {
        auto& a=*at;
        const V2 going=a.going();
        float far=-1;
        auto near=[&](V2 q,V2 u,float length) {
            const float d=space::gap(a.at,q),s=space::len(u-going);
            if(s>1.2f && d<a.make.length/2+length+1.5f+s*.35f)far=far<0?d:std::min(far,d);
        };
        if(space::len2(v)>0 || space::len2(going)>1.4f)near(p,v,2.5f);
        for(auto* b:wild)if(b!=&a)near(b->at,b->going(),b->make.length/2);
        if(a.state==traffic::State::sliding && space::len(going)>1.5f)far=far<0?6:std::min(far,6.f);
        // Its finer mesh takes a while to fetch, so that is asked for while there are still seconds to go.
        const float gap=space::gap(a.at,p)-a.make.length/2-2.5f,fast=space::len(v-going);
        if(gap<45 && (fast>4 || gap<6))soon[a.kind]=std::min(soon[a.kind],gap/std::max(fast,4.f));
        if(auto* g=find(a.id)){if(far>=0 || g->metal.awake)list.push_back({g,g->metal.awake?-1:far});}
        else if(far>=0)if(auto* n=guest(a))list.push_back({n,far});
    }
    tend(most);
    std::stable_sort(list.begin(),list.end(),[](auto& a,auto& b){return a.far<b.far;});
    for(auto& c:list)if(!c.g->metal.awake) {
        const auto& a=*c.g->car;
        const V2 u=a.going();
        c.g->metal.stand(a.body.point(c.g->metal.bones.shape.middle),a.body.turn().unit(),V3(u,0),{0,0,a.turning()});
    }
    auto& cars=ours->smash.cars;
    cars.clear();cars.push_back(&ours->metal);
    for(size_t i=0;i<list.size() && i<7;i++)cars.push_back(&list[i].g->metal);
    // Whoever was never touched and is out of reach needs no bones.
    guests.erase(std::remove_if(guests.begin(),guests.end(),[&](auto& g) {
        return !g->hurt() && !g->metal.awake && std::none_of(list.begin(),list.end(),[&](auto& c){return c.g==g.get();});
    }),guests.end());
}
Pileup::Guest* Pileup::guest(traffic::Auto& a) {
    const auto* b=crash::bones(traffic::kindNames[a.kind]);
    if(!b)return nullptr;
    guests.push_back(std::make_unique<Guest>(a,*b));
    Guest* g=guests.back().get();
    g->wreck.onEvent=[this,g](crash::Event e){ours->broke(e,g->wreck,g->id,g->car->body,g->metal.velocity);};
    return g;
}
// The metal gives way whether or not there is room for the picture of it: otherwise a car that came too suddenly, or
// one too many, would be a block of stone. Two kinds lie ready at the most.
void Pileup::tend(int most) {
    auto& names=crash::scene.soon;
    names.clear();
    bool used[traffic::kinds]{};
    for(auto& g:guests)if(g->bent)used[g->car->kind]=true;else if(g->hurt() || g->metal.awake)soon[g->car->kind]=-1;
    const int room=std::min(2,most-shown());
    while(int(names.size())<room) {
        int k=-1;
        for(int i=0;i<traffic::kinds;i++)if(!used[i] && soon[i]<2.5f && (k<0 || soon[i]<soon[k]))k=i;
        if(k<0)break;
        used[k]=true;names.push_back(traffic::kindNames[k]);
    }
}
// Each tick of the crash: those still stiff drive on; those that fold stand on their tyres.
void Pileup::tick(float dt) {
    for(auto* c:ours->smash.cars) {
        if(c==&ours->metal)continue;
        if(c->awake){tyres(*c,dt);continue;}
        const float w=c->turning.z*dt;
        c->stand(c->place+c->velocity*dt,std::abs(w)>1e-7f?(Quat::about(w,{0,0,1})*c->pose).unit():c->pose,c->velocity,c->turning);
        if(!(space::len2(c->velocity)>Smash::from*Smash::from))continue;
        // One that was knocked away and now meets a wall.
        const auto& s=c->bones.shape;
        const int n=int(s.rows.size())-1,at[6][2]={{0,1},{0,-1},{n,1},{n,-1},{0,0},{n,0}};
        for(auto& k:at) {
            const V2 w2=(c->place+c->pose.act(V3(s.half[k[0]]*float(k[1]),s.rows[k[0]],s.mid[k[0]])-s.middle)).plan();
            const auto g=ground.clear(w2);
            if(g.distance<.03f+space::len(c->velocity)*dt*1.5f && space::len2(g.away)>.25f && space::dot(c->velocity.plan(),g.away)<-Smash::from &&
               std::none_of(ours->smash.posts.begin(),ours->smash.posts.end(),[&](auto& q){return !q.broken && space::len2(q.at-w2)<.36f;})){c->wake(-space::dot(c->velocity.plan(),g.away));break;}
        }
    }
}
// Four springs that can only push, weight, and tyres that hold as much as wet tar lets them.
void Pileup::tyres(Crush& c,float dt) const {
    const auto& s=c.bones.shape;
    constexpr float g=9.81f,high=1.2f;
    const float m=s.mass,length=s.rows.back()-s.rows.front(),wide=*std::max_element(s.half.begin(),s.half.end())*2;
    const Quat q=c.pose,back=q.back();
    const V3 I=V3(length*length+high*high,wide*wide+high*high,length*length+wide*wide)*(m/12);
    const bool upright=q.act({0,0,1}).z>.3f;
    V3 du(0,0,-g*dt),dw;
    for(auto& h:s.hubs) {
        const V3 r=q.act(V3(h.x,h.y,.02f)-s.middle),p=c.place+r;
        const float deep=ground.height(p.plan())+.02f-p.z;
        if(!(deep>-.08f && upright))continue;
        const V3 u=c.velocity+cross(c.turning,r);
        const float k=m*g/4,up=space::clamp(k*(1+deep/.08f)-u.z*m*1.6f,0,k*6)*dt;
        const V3 flat(u.x,u.y,0);
        const float l=space::len(flat);
        V3 j(0,0,up);
        if(l>1e-3f)j-=flat/l*std::min(up*.55f,l*m*.12f);
        du+=j/m;
        const V3 t=back.act(cross(r,j));
        dw+=q.act({t.x/I.x,t.y/I.y,t.z/I.z});
    }
    c.push(du,dw);
}
void Pileup::after(float) {
    const int most=std::max(crash::wrecks,shown());
    for(auto& at:guests) {
        Guest& g=*at;
        const Crush& m=g.metal;
        auto& a=*g.car;
        if(!g.bent && (m.awake || g.hurt()) && shown()<most)g.bent=true;
        if(!m.awake && !g.up)continue;
        if(!g.up){g.up=true;g.from=V3(a.going(),0);}
        city.carry(a,space::Frame(m.pose,m.place-m.pose.act(m.bones.shape.middle)),m.velocity,m.turning.z);
        if(m.awake)continue;
        g.up=false;
        // One that looks whole keeps its length, and goes on.
        const bool seen=g.bent || shown()<most;
        const V2 cut=seen?m.shorter():V2{};
        float wheel=0;
        for(auto& h:m.bones.shape.hubs)wheel=std::max(wheel,space::len(m.moved(h).xyz().plan()));
        city.release(a,cut,seen && (cut.x>.28f || cut.y>.6f || wheel>.10f || g.wreck.harm.leaks),space::len(m.velocity-g.from));
    }
}
void Pileup::update(float dt) {for(auto& g:guests)if(g->hurt())g->wreck.update(dt);}
void Pileup::hulls(V2 p,std::vector<crash::Posts::Pusher>& out) {
    for(auto& a:city.autos)if(out.size()<14 && space::len2(a->at-p)<900)
        crash::hull(a->body,V3(a->make.width,a->make.length,a->make.height)/2,V3(a->ahead()*a->speed,0),{},0,out);
}
void Pileup::tell(crash::Scene& scene,crash::Sounds& sounds) {
    size_t n=!scene.cars.empty() && scene.cars[0].id==-1?1:0;
    for(auto& g:guests) {
        const auto& a=*g->car;
        sounds.cars.push_back(crash::hear(g->metal,g->wreck,g->id,V3(a.at,a.z),V3(a.ahead(),0),V3(a.going(),0)));
        if(!g->bent || !g->hurt())continue;
        if(scene.cars.size()<=n)scene.cars.emplace_back();
        crash::show(scene.cars[n++],g->wreck,g->id);
    }
    scene.cars.resize(n);
}
void Pileup::felt(int id,float blow) {if(auto* g=find(id))g->wreck.felt(blow);}
