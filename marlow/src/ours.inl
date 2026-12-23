// Included by crash.cpp.
namespace crash {
static std::vector<std::pair<int,float>> blows;
void felt(int id,float blow) {if(blows.size()<32)blows.push_back({id,blow});}

Ours::Ours(const Floor& g):posts(smash,g),ground(g) {
    smash.cars={&metal};
    wreck.onEvent=[this](Event e){broke(e,wreck,-1,now.body,now.velocity);};
    posts.onDown=[](int k){
        News n{};
        n.kind=News::post;n.id=k;n.at=uproot()[k].at;
        if(sounds.news.size()<64)sounds.news.push_back(n);
    };
    posts.onKnock=[](const char* s,V3 at,float k,float r){if(sounds.knocks.size()<64)sounds.knocks.push_back({s,at,k,r});};
}
Ours::~Ours() {scene.clear();sounds.clear();}
void Ours::clear() {
    posts.stand();shards.clear();
    scene.clear();scene.bitsVersion++;sounds.clear();shown=-1;
}

// Roam.scatter.
void Ours::broke(Event e,const Wreck& w,int id,const Frame& m,V3 v) {
    const Shape& s=w.metal.bones.shape;
    auto there=[&](V3 p){return m.point(p+w.metal.moved(p).xyz());};
    auto beside=[](V3 p,bool left){return left?p:V3(-p.x,p.y,p.z);};
    const V3 flat(v.x,v.y,0);
    Broke b{};
    b.id=id;b.known=true;
    switch(e.what) {
    case Event::hard:
        shards.spill("deb.paint",std::min(8,int(e.k)),w.metal.struck>1?w.metal.struckAt:there({0,s.rows[0]+.05f,.5f}),v,.4f);
        return;                                     // whoever felt it has told it already
    case Event::headlight:
        b.what=Broke::headlight;b.side=e.i;b.both=e.both;
        b.at=there(beside(w.places[0],e.i==0)+V3(0,-.074f,-.018f));
        shards.spill("deb.glass",16,b.at,v);shards.spill("deb.black",3,b.at,v);shards.spill("deb.filler",2,b.at,v);shards.spill("deb.strip",1,b.at,v,.12f,.8f);
        shards.crumbs(b.at+flat*.10f,.55f,.45f);
        break;
    case Event::lamp: {
        const bool red=e.i>=4 && e.i<8;
        b.what=Broke::lamp;b.side=e.i%2;b.at=there(w.side(e.i));
        shards.spill(red?"deb.red":"deb.amber",red?6:7,b.at,v);shards.spill("deb.paint",2,b.at,v);
        break;
    }
    case Event::glass:
        if(e.i==0){b.what=Broke::windscreen;b.at=there({0,s.rows[1],1});break;}
        b.what=Broke::pane;b.side=e.i;
        b.at=there(e.i==3?V3(0,w.own?1.55f:s.rows[s.cell[1]],.95f)
                         :V3((e.i==1?1:-1)*(s.half[s.cell[0]]+.08f),w.own?.2f:(s.rows[s.cell[0]]+s.rows[s.cell[1]])/2,.7f));
        shards.spill("deb.glass",5,b.at,v,.3f);
        for(int i=0;i<2;i++) {
            const float x=dice.roll(-.3f,.3f),y=dice.roll(-.3f,.3f);
            shards.crumbs(b.at+V3(x,y,0)+flat*.12f,dice.roll(.5f,.8f),1);
        }
        break;
    }
    if(sounds.broke.size()<64)sounds.broke.push_back(b);
}

void hull(const Frame& m,V3 h,V3 v,V3 w,float nose,std::vector<Posts::Pusher>& out) {
    out.push_back({m,{-h.x,-h.y+nose,.20f},{h.x,h.y,.90f},v,w});
    out.push_back({m,{-h.x*.80f,-h.y*.22f,.90f},{h.x*.80f,h.y*.62f,h.z*2-.02f},v,w});
}
void Ours::step(float dt,const Now& car) {
    now=car;
    for(auto& b:blows)if(b.first==-1)wreck.felt(b.second);else if(others)others->felt(b.first,b.second);
    blows.clear();
    if(others)others->after(dt);
    if(!posts.downs.empty()) {
        push.clear();
        float n=0;
        if(!wreck.untouched()){n=1e9f;for(float x:{-.6f,0.f,.6f})n=std::min(n,metal.moved({x,-2.25f,.5f}).y);}
        hull(now.body,now.half,now.velocity,{0,0,-now.turning},std::max(0.f,n),push);
        if(others)others->hulls(now.at.plan(),push);
        posts.step(dt,push);
    }
    wreck.update(dt);
    if(others)others->update(dt);
    shards.step(dt,ground);
    if(wreck.steam>0) {
        const V3 m=metal.moved({0,-1.72f,.80f}).xyz();
        shards.leak(now.body.point({.1f+m.x,-1.85f+m.y,0}),std::abs(now.speed),wreck.steam,dt);
    }
    tell();
}

// Roam.dress: what is bolted to the bent body goes where it goes.
void show(Hurt& h,const Wreck& w,int id) {
    const Crush& c=w.metal;
    const bool same=h.id==id && h.bones==&c.bones && h.harm.version==w.harm.version;
    if(same){h.harm.lamps=w.harm.lamps;h.harm.cracks=w.harm.cracks;h.harm.leaks=w.harm.leaks;}
    else h.harm=w.harm;
    h.id=id;h.bones=&c.bones;h.steam=w.steam;
    if(same)return;
    for(int i=0;i<10;i++)h.lamps[i]=w.lamp(i);
    const float most=w.own?.5f:.4f;
    for(int k=0;k<4;k++) {
        const V3 p=c.bones.shape.hubs[k];
        const V4 m=c.moved({p.x*.8f,p.y,p.z*1.2f}),e=c.moved(p+V3(0,.25f,0)),i=c.moved({p.x*.55f,p.y,p.z});
        float back=0;
        if(w.own && k<2)                            // pushed back by the corner in front of it, against the sill
            back=clamp(-1.86f+c.moved({p.x>0?.78f:-.78f,-1.86f,.45f}).y+.03f-(p.y-.31f+m.y),0,.17f);
        h.wheelMove[k]={m.x,m.y+back,m.z*.3f};
        h.wheelTurn[k]=clamp((m.x-e.x)*1.1f+(i.y-m.y)*.9f+(p.x>0?1:-1)*back*1.3f,-most,most);
    }
    h.pane=c.moved({.25f,-.55f,1.05f}).xyz();
}
One hear(Crush& c,const Wreck& w,int id,V3 at,V3 ahead,V3 velocity) {
    One o;
    o.id=id;o.bones=&c.bones;o.own=w.own;o.at=at+V3(0,0,.6f);o.ahead=ahead;o.velocity=velocity;
    o.awake=c.awake;o.folded=c.folded;o.torn=c.torn;o.struck=c.struck;o.struckAt=c.struckAt;o.scraped=c.scraped;
    o.steam=w.steam;o.leaks=w.harm.leaks;
    c.scraped=0;
    return o;
}
void Ours::tell() {
    sounds.cars.clear();
    sounds.cars.push_back(hear(metal,wreck,-1,now.at,now.ahead,now.velocity));
    size_t n=0;
    if(!wreck.untouched()) {
        if(scene.cars.empty() || scene.cars[0].id!=-1)scene.cars.insert(scene.cars.begin(),Hurt{});
        show(scene.cars[0],wreck,-1);
        n=1;
    } else if(!scene.cars.empty() && scene.cars[0].id==-1)scene.cars.erase(scene.cars.begin());
    if(others)others->tell(scene,sounds);else scene.cars.resize(n);

    scene.steam.clear();
    if(wreck.steam>0)scene.steam.push_back({now.body.point(V3(0,-1.72f,.80f)+metal.moved({0,-1.72f,.80f}).xyz()),wreck.steam});

    scene.downs.clear();scene.deadLamps.clear();scene.sparks.clear();scene.jets.clear();
    for(auto& d:posts.downs) {
        scene.downs.push_back({d.post,d.foot,d.middle,d.at,d.q,d.loose,d.lamp,d.kink,d.way});
        const int lamp=uproot()[d.post].lamp;
        if(d.loose && lamp>=0)scene.deadLamps.push_back({float(lamp),d.lamp>.5f?0.f:1.f,0,0});
    }
    for(auto& s:posts.sparks) {
        const float k=1-s.left/s.life;
        scene.sparks.push_back({s.at,.006f+.004f*k,V3(1,.62f*(.5f+.5f*k),.22f*k)*(2.2f*k)});
    }
    for(auto& j:posts.jets) {
        const float hard=std::min(1.f,j.age*5)*clamp((75-j.age)/12,0,1);
        if(hard>0)scene.jets.push_back({j.at,hard,j.age});
    }
    if(scene.blindSignals.size()!=posts.blind.size())scene.blindSignals=posts.blind;

    scene.stains.clear();
    for(auto& s:shards.stains)scene.stains.push_back({V3(s.at.plan(),ground.height(s.at.plan())),s.yaw,s.size,s.much,s.seed,s.wet?11:10});
    if(shown==shards.version)return;
    shown=shards.version;
    scene.bitsVersion++;
    scene.bits.resize(shards.bits.size());
    for(size_t i=0;i<shards.bits.size();i++) {
        const auto& b=shards.bits[i];
        auto& to=scene.bits[i];
        if(to.shape!=shards.name(b.shape))to.shape=shards.name(b.shape);
        to.at=b.at;to.q=b.q;
    }
}
}
