namespace traffic {
const char* const kindNames[kinds]={"sedan","hatch","estate","taxi","coupe","pickup","van","bus","lorry","police"};
// length, width, height, between the axles, front axle ahead of the middle, wheel, mass, how common, pull
const Make makes[kinds]={
    {4.52f,1.76f,1.42f,2.64f,1.42f,.30f,1300,5,1.7f},
    {3.69f,1.61f,1.38f,2.40f,1.22f,.28f,900,3.5f,1.7f},
    {4.73f,1.78f,1.45f,2.76f,1.46f,.30f,1400,2.5f,1.6f},
    {4.91f,1.85f,1.50f,2.86f,1.50f,.32f,1600,2.6f,1.8f},
    {4.36f,1.77f,1.30f,2.50f,1.35f,.31f,1200,1.6f,2.2f},
    {5.05f,1.83f,1.65f,2.95f,1.62f,.34f,1600,1.6f,1.5f},
    {5.09f,1.96f,2.05f,2.90f,1.60f,.33f,1900,1.8f,1.3f},
    {10.97f,2.50f,3.05f,5.60f,2.90f,.48f,10500,1,.95f},
    {6.93f,2.35f,3,3.90f,2.45f,.42f,6500,.9f,.95f},
    {4.52f,1.76f,1.42f,2.64f,1.42f,.30f,1450,.45f,2.2f}};
namespace {
struct Paint {int rgb;float many;};
const std::vector<Paint>& paints(Kind k) {
    static const std::vector<Paint> plain{{0xB9BBB8,3},{0x2B2D30,3},{0xD9D5C8,3},{0x5A1F1E,2},{0x24364F,2.4f},{0x4B5A4A,1.3f},
        {0x8A7A5C,1.6f},{0x6E7F8D,1.8f},{0x9B2F24,1},{0x3F2E27,1.2f},{0x74352B,.8f},{0x9DB0B4,.8f}},
        cab{{0xD9A21B,1}},work{{0xD6D3C6,4},{0x4C6A7D,1.5f},{0x7B5B3A,1},{0x3D4F3B,1},{0x8E2D22,.7f}},
        coach{{0x2E5B4C,1}},freight{{0x8C8F86,2},{0x31506B,1.2f},{0x7A3224,1},{0xB59A55,.8f}},law{{0xE6E6E0,1}};
    return k==taxi?cab:k==van?work:k==bus?coach:k==lorry?freight:k==police?law:plain;
}
// A colour as it looks, turned into light.
V3 light(int h) {
    auto one=[](int v) {
        const float c=(v&255)/255.f;
        return c<.04045f?c/12.92f:std::pow((c+.055f)/1.055f,2.4f);
    };
    return {one(h>>16),one(h>>8),one(h)};
}
V2 look2(const Solid& s) {return {std::sin(s.yaw),std::cos(s.yaw)};}
}

bool touch(V2 ca,V2 ua,V2 ha,V2 cb,V2 ub,V2 hb,Touch& t) {
    const V2 ra=rightOf(ua),rb=rightOf(ub),d=ca-cb;
    float deep=forever;
    V2 out;
    for(V2 n:{ra,ua,rb,ub}) {
        const float c=dot(d,n);
        const float e=std::abs(dot(ra,n))*ha.x+std::abs(dot(ua,n))*ha.y+std::abs(dot(rb,n))*hb.x+std::abs(dot(ub,n))*hb.y-std::abs(c);
        if(e<=0)return false;
        if(e<deep){deep=e;out=c<0?-n:n;}
    }
    V2 sum;
    int many=0;
    for(int i=0;i<4;i++) {
        const float x=i&1?-1:1,y=i&2?-1:1;
        const V2 p=ca+ra*(x*ha.x)+ua*(y*ha.y),e=p-cb;
        if(std::abs(dot(e,rb))<hb.x+.02f && std::abs(dot(e,ub))<hb.y+.02f){sum+=p;many++;}
        const V2 q=cb+rb*(x*hb.x)+ub*(y*hb.y),g=q-ca;
        if(std::abs(dot(g,ra))<ha.x+.02f && std::abs(dot(g,ua))<ha.y+.02f){sum+=q;many++;}
    }
    t={many?sum/float(many):(ca+cb)/2,out,deep};
    return true;
}
bool touch(const Solid& a,const Solid& b,Touch& t) {
    return touch(a.at.plan(),look2(a),a.half.plan(),b.at.plan(),look2(b),b.half.plan(),t);
}
bool meet(V2 ca,V2 ua,V2 ha,V2 cb,V2 ub,V2 hb) {
    const V2 d=cb-ca;
    const float c=std::abs(dot(ua,ub)),s=std::abs(ua.x*ub.y-ua.y*ub.x);
    if(std::abs(dot(d,ua))>=ha.y+hb.y*c+hb.x*s)return false;
    if(std::abs(ua.x*d.y-ua.y*d.x)>=ha.x+hb.x*c+hb.y*s)return false;
    if(std::abs(dot(d,ub))>=hb.y+ha.y*c+ha.x*s)return false;
    return std::abs(ub.x*d.y-ub.y*d.x)<hb.x+ha.x*c+ha.y*s;
}

Auto::Auto(int number,Kind k,V3 colour,uint64_t seed):id(number),kind(k),make(makes[k]),paint(colour),dice(seed) {
    habit=dice.roll(-.18f,.18f);hurry=dice.roll(.84f,1.04f);room=dice.roll(1.6f,2.7f);time=dice.roll(1,1.7f);
    blink=dice.roll();honk=dice.roll(3.5f,7);
    if(make.length>6){habit*=.3f;hurry*=.85f;time+=.4f;}
    if(kind==taxi){hurry=1.05f;time=.95f;}
}

void City::make(const Plan& p,const Floor& floor,uint64_t seed) {
    autos.clear();walkers.clear();stops.clear();posts.clear();strolls.clear();boxes.clear();
    strollSum=0;number=beat=0;time=0;
    ground=&floor;
    roads.make(p);paths.make(roads,p);signals.make(p);
    dice=Dice(seed);
    street={roads.named("harbour"),roads.named("ferry"),roads.named("park"),roads.named("exchange"),roads.named("cannery"),roads.named("hill")};
    std::vector<Plan::Shape> solid;
    for(auto& b:p.blocks) {
        bool open=false; // what can be seen across
        for(auto n:{"park","hill","beyond","cliffs","gasworks","depot","mole","market","quay","ferry","cannery_quay","station"})open=open || b.name==n;
        if(!open)solid.insert(solid.end(),b.lots.begin(),b.lots.end());
    }
    walls=Area(solid);
    busy.assign(roads.zebras.size(),0);
    for(auto& w:roads.ways)if(w.turn==Turn::lane && w.traffic && w.length>22)
        for(float s=8;s<w.length-8;s+=12)posts.push_back({w.id,s});
    struct Liked {const char* road;float k;};
    static const Liked liked[]={{"harbour",1},{"lantern",1.3f},{"bell",1.5f},{"station",.8f},{"park",.7f},{"exchange",.7f},
                                {"mill",.5f},{"ferry",.4f},{"cannery",.15f},{"upper",.15f}};
    for(auto& l:paths.links)if(l.kind==Paths::Kind::pavement && l.length>4) {
        float k=.3f;
        for(auto& q:liked)if(roads.key[l.road]==q.road)k=q.k;
        for(float s=2;s<l.length-1;s+=8){strollSum+=k;strolls.push_back({l.id,s,strollSum});}
    }
    auto stop=[&](const char* name,int road,int way,V2 at) {
        int best=-1;
        float off=forever;
        for(auto& w:roads.ways)if(w.turn==Turn::lane && w.road==road && w.way==way && (w.beside<0 || w.index==1)) {
            const float o=roads.near(w.id,at).off;
            if(o<off){off=o;best=w.id;}
        }
        if(best<0)return;
        const Way& w=roads.ways[best];
        const float s=roads.near(best,at).s;
        const Spot q=roads.place(best,s);
        const V2 out=-leftOf(dirOf(q.w)),kerb=q.plan()+out*(w.half-w.off);
        Stop x{name,kerb,-out,road,best,s};
        off=forever;
        for(auto& l:paths.links)if(l.kind==Paths::Kind::pavement && l.road==road) {
            const auto n=nearest(l.id,kerb);
            if(n.off<off){off=n.off;x.link=l.id;x.linkS=n.s;}
        }
        stops.push_back(x);
    };
    stop("Theatre Row",street.harbour,-1,{-36,-8});
    stop("Ferry pier",street.harbour,-1,{-146,-8});
    stop("Bus station",street.park,1,{-72,146});
}
Lanes::Near City::nearest(int link,V2 p) const {
    const auto& l=paths.links[link];
    float best=forever;
    int at=0;
    for(int k=0;k<l.count;k++) {
        const float d=len2(p-paths.spot[l.first+k].plan());
        if(d<best){best=d;at=k;}
    }
    return {at*l.step,std::sqrt(best)};
}
const Auto* City::find(int id) const {
    for(auto& a:autos)if(a->id==id)return a.get();
    return nullptr;
}
void City::solids(V2 p,float r,std::vector<Solid>& out,std::vector<int>& ids) const {
    for(auto& a:autos) {
        const float far=r+a->make.length/2;
        if(len2(a->at-p)<far*far){out.push_back(solid(*a));ids.push_back(a->id);}
    }
}
Solid City::solid(const Auto& a) const {
    Solid s;
    s.at=V3(a.at+a.ahead()*((a.cut.y-a.cut.x)/2),a.z);s.yaw=a.yaw();s.half={a.make.width/2,(a.make.length-a.cut.x-a.cut.y)/2,a.make.height/2};
    s.velocity=V3(a.going(),0);s.spin=-a.turning();s.mass=a.make.mass;
    return s;
}
// Give a car back after the player's has run into it. blow: N s it took.
void City::pushed(int id,const Solid& s,float blow) {
    Auto* a=const_cast<Auto*>(find(id));
    if(!(blow>0) || !a || a->state==State::folding)return;
    const float hard=blow/a->make.mass;
    a->heading=pi/2-s.yaw;a->at=s.at.plan()-a->ahead()*((a->cut.y-a->cut.x)/2);
    a->front=a->at+a->ahead()*a->make.front;
    a->settled=false;
    if(hard<.2f && a->state!=State::sliding) { // a nudge
        a->speed=std::min(a->speed,std::max(0.f,dot(s.velocity.plan(),a->ahead())));
        return;
    }
    a->blow=std::max(a->blow,hard);
    knock(*a,s.velocity.plan(),-s.spin);
}
// The push two boxes give each other where they touch.
V2 City::blow(Solid& a,Solid& b,const Touch& t) {
    const V2 n=t.normal,ra=t.at-a.at.plan(),rb=t.at-b.at.plan();
    const float ia=a.mass*(a.half.x*a.half.x+a.half.y*a.half.y)/3,ib=b.mass*(b.half.x*b.half.x+b.half.y*b.half.y)/3;
    auto apart=[&] {return a.velocity.plan()+leftOf(ra)*-a.spin-b.velocity.plan()-leftOf(rb)*-b.spin;};
    auto ease=[&](V2 k) {const float x=side(ra,k),y=side(rb,k);return 1/a.mass+1/b.mass+x*x/ia+y*y/ib;};
    auto give=[&](V2 k) {
        a.velocity+=V3(k/a.mass,0);b.velocity-=V3(k/b.mass,0);
        a.spin-=side(ra,k)/ia;b.spin+=side(rb,k)/ib;
    };
    const float into=-dot(apart(),n);
    if(!(into>0))return {};
    const float j=into*(1.05f+.2f*std::exp(-into/3))/ease(n);
    give(n*j);
    const V2 u=leftOf(n);
    const float k=clamp(-dot(apart(),u)/ease(u),-.3f*j,.3f*j);
    give(u*k);
    return n*j+u*k;
}
void City::knock(Auto& a,V2 v,float spin) {
    a.struck=std::max(a.struck,len(v-a.going()));
    if(a.struck>1.5f)alarm(a);
    a.state=State::sliding;a.velocity=v;a.spin=clamp(spin,-5,5);a.settled=false;
    a.shift={};a.claims.clear();a.tries=0;a.dwell=0;
}

// It banged: whoever comes along behind or towards it brakes, looks, and then goes on or round.
void City::alarm(const Auto& a) {
    for(auto& p:autos) {
        Auto& o=*p;
        if(&o==&a || o.state!=State::driving || !(o.shock<=0 && o.speed>1))continue;
        const V2 d=a.at-o.at;
        const float far=len(d);
        if(far<38 && dot(d,o.ahead())>far*.55f)o.shock=o.dice.roll(1.3f,2.4f);
    }
}

// MARK: folding

void City::carry(Auto& a,const Frame& m,V3 v,float spin) {
    if(a.state!=State::folding){knock(a,v.plan(),spin);a.state=State::folding;a.wrecked=a.wrecked || a.lies;}
    const V2 f=-m.y.plan();
    a.at=m.at.plan();a.z=m.at.z;
    if(len(f)>.1f)a.heading=std::atan2(f.y,f.x);
    a.front=a.at+a.ahead()*a.make.front;
    a.velocity=v.plan();a.spin=clamp(spin,-5,5);a.speed=dot(a.velocity,a.ahead());a.pull=0;
    a.across=m.x;a.along=m.y;a.up=m.z;a.body=m;a.settled=false;
}
void City::release(Auto& a,V2 cut,bool wrecked,float hard) {
    a.cut=cut;a.wrecked=a.wrecked || wrecked;a.blow=std::max(a.blow,hard);a.struck=std::max(a.struck,hard);a.state=State::sliding;
    if(a.body.z.z<.75f) {
        a.lies=a.wrecked=true;a.state=State::dead;a.speed=0;a.velocity={};a.rest=INFINITY;
        return;
    }
    const Frame was=a.body;
    level(a,0,true);
    const Frame m(a.across,a.along,a.up,{});
    a.over=Frame(m.own(was.x),m.own(was.y),m.own(was.z),{}).turn().unit();
}
void City::clear(V2 p,float d) {
    autos.erase(std::remove_if(autos.begin(),autos.end(),[&](auto& a){return gap(a->at,p)<d;}),autos.end());
}
int City::put(Kind kind,V2 p,float heading,float speed) {
    const auto& choice=paints(kind);
    const int last=number++;    // enter() counts first too, or this one has the name of whoever came last, and a crash finds the wrong car
    auto made=std::make_unique<Auto>(number,kind,light(choice[size_t(last)%choice.size()].rgb),uint64_t(last+77));
    Auto& a=*made;
    a.at=p;a.heading=heading;a.front=p+a.ahead()*a.make.front;a.z=ground->height(p);
    a.state=speed==0?State::dead:State::sliding;a.rest=1e9f;a.velocity=a.ahead()*speed;a.speed=speed;
    level(a,0,true);
    a.body={a.across,a.along,a.up,V3(a.at,a.z)};
    autos.push_back(std::move(made));
    return a.id;
}

// Cars and people about, as if they had always been there.
void City::settle(float t,V3 e,V3 l,const Solid* c,const V2* f) {
    autos.clear();walkers.clear();
    time=t;hasCar=c;if(c)car=*c;
    hasFoot=f;if(f)foot=*f;
    aim(e,l);
    for(int i=0;i<600;i++)if(int(autos.size())<most)enter(25);
    for(int i=0;i<600;i++)if(int(walkers.size())<people)stroll(12);
}
void City::step(float dt,float t,V3 e,V3 l,const Solid* c,const V2* f) {
    if(!(dt>0) || !std::isfinite(dt))return;
    float left=std::min(dt,.1f);
    time=t-left;
    hasCar=c;if(c)car=*c;
    hasFoot=f;if(f)foot=*f;
    aim(e,l);
    for(auto& a:autos){a->knock=a->blow;a->blow=0;}
    while(left>.0001f) {
        const float h=std::min(left,1/40.f);
        left-=h;time+=h;
        tick(h);
    }
}
void City::aim(V3 e,V3 l) {
    eye=e;
    const V2 f=l.plan();
    const float n=len(f);
    if(n>.05f){look=f/n;wide=std::cos(std::min(pi,fov/2+.22f));}
    else wide=-1; // looking straight down shows all round
}
// Whether a thing here could be seen now. Corners hide, darkness does not.
bool City::seen(V2 p,float near) const {
    const V2 d=p-eye.plan();
    const float l=len(d);
    if(l<near)return true;
    if(l>330 || dot(d,look)<l*wide)return false;
    return eye.z>12 || !walls.cuts(eye.plan(),p);
}
void City::tick(float dt) {
    beat++;
    gather();
    for(auto& p:autos) {
        Auto& a=*p;
        switch(a.state) {
        case State::driving:drive(a,dt);break;
        case State::sliding:slide(a,dt);break;
        case State::hurt:recover(a,dt);break;
        case State::shuffling:shuffle(a,dt);break;
        case State::folding:break;
        case State::dead: // another go, now and then
            a.speed=0;a.rest-=dt;if(a.rest<0){a.state=State::hurt;a.tries=6;}
            break;
        }
    }
    crash(dt);
    for(auto& a:autos)show(*a,dt);
    walk(dt);
    if(int(autos.size())<most)enter(90);
    if(int(walkers.size())<people)stroll(34);
    if(beat%20==0)leave();
}
void City::gather() {
    boxes.clear();
    for(auto& p:autos) {
        const Auto& a=*p;
        boxes.push_back({a.at,a.ahead(),a.half(),a.state==State::sliding?a.velocity:a.ahead()*a.speed,a.id});
    }
    if(hasCar) {
        const V2 u=look2(car),v=car.velocity.plan(),h=car.half.plan(),at=car.at.plan();
        boxes.push_back({at,u,h,v,playerCar});
        if(len2(v)>4)boxes.push_back({at+v*.6f,u,h,v,playerSoon});
    }
    for(auto& q:litter)boxes.push_back({q.at,q.along,q.half,{},thing});
    if(hasFoot)boxes.push_back({foot,{1,0},{.55f,.55f},{},onFoot});
    for(auto& w:walkers)if(w.crossing)boxes.push_back({w.at.plan(),{1,0},{.4f,.4f},{},person});
    if(hasFoot)for(size_t i=0;i<roads.zebras.size();i++) { // the player at a zebra counts like anybody
        const Zebra& z=roads.zebras[i];
        const V2 d=foot-z.at;
        if(len2(d)<170 && std::abs(dot(d,z.along))<1.8f && std::abs(side(z.along,d))<z.half+(z.rule==Rule::signal?0:.7f))
            busy[i]=std::max(busy[i],time+.3f);
    }
}

// Where the front axle should be, some way ahead.
City::Track City::track(const Auto& a,float d) const {
    size_t i=0;
    float s=a.s+d;
    while(i<a.path.size()-1 && s>roads.ways[a.path[i]].length){s-=roads.ways[a.path[i]].length;i++;}
    const int w=a.path[i];
    const Spot q=roads.place(w,s);
    const float k=roads.bendAt(w,s);
    // Long ones swing wide so the back wheels clear the kerb.
    const float off=a.habit-clamp(k*a.make.base*a.make.base/4,-.8f,.8f)+swerve(a,a.odo+d);
    return {q.plan()+V2{-std::sin(q.w),std::cos(q.w)}*off,q.w};
}
float City::swerve(const Auto& a,float o) {
    const auto& h=a.shift;
    if(h.size==0 || o<h.from || o>h.to+h.out)return 0;
    if(o<h.from+h.in)return h.size*smooth(0,1,(o-h.from)/h.in);
    return o<h.to?h.size:h.size*(1-smooth(0,1,(o-h.to)/h.out));
}
// The turn to take at the end of a lane.
int City::choose(Auto& a,int lane,int beforeWay) {
    const Way& w=roads.ways[lane];
    if(a.kind==bus) {
        struct Line {int on,at,into,way;};
        const Line line[]={{street.harbour,street.ferry,street.ferry,1},{street.ferry,street.park,street.park,1},
                           {street.park,street.exchange,street.exchange,-1},{street.exchange,street.harbour,street.harbour,-1}};
        for(auto& r:line)if(r.on==w.road) {
            const bool turns=has(roads.nodes[w.node].roads,r.at);
            for(int t:w.next) {
                const Way& v=roads.ways[t];
                if(turns?v.road==r.into && v.way==r.way:v.turn==Turn::straight && v.road==w.road)return t;
            }
        }
    }
    float sum=0;
    int pick=-1,spare=-1;
    const Way* before=beforeWay>=0?&roads.ways[beforeWay]:nullptr;
    const bool tight=w.length<a.make.length+.6f;
    for(int t:w.next) {
        const Way& v=roads.ways[t];
        if(!v.traffic)continue;
        spare=t;
        if(v.tight<a.make.base*1.3f)continue;
        const Way& on=roads.ways[v.next[0]];
        // A long one would stand across the crossing if it had to stop on a short piece.
        if(on.length<a.make.length+.6f && v.turn!=Turn::straight)continue;
        if(tight && before && before->turn==Turn::straight && v.turn!=Turn::straight)continue;
        if(v.turn==Turn::back && a.make.length>6)continue;
        const float k=v.turn==Turn::straight?1.2f:v.turn==Turn::right?.7f:.6f;
        sum+=k*(v.road==street.hill || v.road==street.cannery?.5f:1);
        if(a.dice.roll()*sum<k)pick=t;
    }
    return pick>=0?pick:spare;
}
void City::plan(Auto& a) {
    while(a.path.size()<6) {
        const int l=a.path.back();
        if(roads.ways[l].turn!=Turn::lane){a.path.push_back(roads.ways[l].next[0]);continue;}
        const int t=choose(a,l,a.path.size()>1?a.path[a.path.size()-2]:-1);
        if(t<0)break;
        a.path.push_back(t);
    }
}
bool City::passed(const Auto& o,const Auto::Hold& h,float b1) {
    return h.start<forever && o.odo-h.start+o.make.nose()-o.make.length>b1+.8f;
}
// Will a light further on still be green when it gets there, slowly or fast?
bool City::lasts(const Auto& a,int k) const {
    const Way& w=roads.ways[a.path[k]];
    float far=-a.s;
    for(int i=0;i<k;i++)far+=roads.ways[a.path[i]].length;
    for(float v:{4.f,7.f,13.f})if(signals.light(w.node,w.out,time+far/std::max(v,a.speed*.7f))!=2)return false;
    return true;
}
// May it go through the crossroads now? k: which part of its path the turn is.
bool City::free(const Auto& a,int k,float need) const {
    const Way& w=roads.ways[a.path[k]];
    const Rule rule=roads.nodes[w.node].rule;
    if(rule==Rule::signal) {
        const int l=signals.light(w.node,w.out,time);
        if(l==0 || (l==1 && need<3))return false;
        if(k>1 && !lasts(a,k))return false;
    } else if(rule==Rule::sign && (k>1 || a.halted<0 || time-a.halted<.7f))return false;
    auto crossing=[&](int other)->const Cross* {
        for(auto& c:w.cross)if(c.other==other)return &c;
        return nullptr;
    };
    // Whoever already has the crossing.
    for(auto& o:autos)if(o.get()!=&a)for(auto& h:o->holds)if(roads.ways[h.way].node==w.node) {
        if(a.asked>40 && o->held>40 && (o->state!=State::driving || o->blocker!=nobody))continue; // broken down or shut in there: round it, then
        if(const Cross* c=crossing(h.way))if(!passed(*o,h,c->b1))return false;
    }
    // Whoever should go first.
    if(rule!=Rule::open)for(auto& p:autos) {
        const Auto& o=*p;
        if(&o==&a || o.state!=State::driving || o.path.size()<2 || !o.holds.empty())continue;
        const int u=o.path[1];
        const Way& v=roads.ways[u];
        if(roads.ways[o.path[0]].turn!=Turn::lane || v.node!=w.node)continue;
        const Cross* c=crossing(u);
        if(!c)continue;
        if(rule==Rule::sign) {
            if(((o.halted>=0 && o.halted<a.halted) || (o.halted==a.halted && o.id<a.id)) && o.asked<12)return false;
        } else {
            if(signals.light(v.node,v.out,time)!=2)continue;
            const float far=roads.ways[o.path[0]].length-o.s-o.make.nose();
            if(a.asked>25){if(o.asked>25 && o.id<a.id)return false;continue;}
            if(o.asked>25 && far<3)return false;
            if(w.turn==Turn::left && v.turn!=Turn::left && far/std::max(o.speed,4.f)<(c->a1+a.make.length)/6+1.2f)return false;
        }
    }
    // Somewhere to go on the other side, clear of the zebra.
    if(k+1>=int(a.path.size()))return true;
    const int on=a.path[k+1];
    const Way& v=roads.ways[on];
    float room=forever;
    for(auto& p:autos) {
        const Auto& o=*p;
        if(&o==&a)continue;
        if(!o.path.empty() && o.path[0]==on)
            room=std::min(room,o.s-o.make.front-o.make.length/2+(o.state==State::driving?o.speed*o.speed/5:0));
        else if(std::any_of(o.holds.begin(),o.holds.end(),[&](auto& h){auto& n=roads.ways[h.way].next;return !n.empty() && n[0]==on;}))
            room=std::min(room,v.length)-o.make.length-2.5f;
    }
    // The player left standing there while the light was green: go up to it, then round it.
    if(hasCar && (a.shut<12 || len2(car.velocity)>.1f)) {
        const V2 p=car.at.plan();
        if(len2(p-roads.place(on,0).plan())<400) {
            const auto n=roads.near(on,p);
            if(n.off<2.4f && n.s>.1f)room=std::min(room,n.s-car.half.y+len2(car.velocity)/5);
        }
    }
    if(room<a.make.length+1)return false;
    if(v.length<a.make.length+.05f)return k+2<int(a.path.size()) && (holds(a,a.path[k+2]) || free(a,k+2,0));
    return true;
}
bool City::holds(const Auto& a,int t) {
    for(auto& h:a.holds)if(h.way==t)return true;
    return false;
}
void City::take(Auto& a,int k) {
    if(!holds(a,a.path[k]))a.holds.push_back({a.path[k],forever});
    if(k+2<int(a.path.size()) && roads.ways[a.path[k+1]].length<a.make.length+.05f)take(a,k+2);
}

void City::drive(Auto& a,float dt) {
    const Make& m=a.make;
    const float v=a.speed,nose=m.nose();
    plan(a);
    float pull=8;
    const Way& w=roads.ways[a.path[0]];
    auto letGo=[&]{a.holds.erase(std::remove_if(a.holds.begin(),a.holds.end(),[](auto& h){return h.start==forever;}),a.holds.end());};

    // The road itself: limits, bends, and what the next piece asks for.
    float top=roads.capAt(a.path[0],a.s)*a.hurry*(m.length>6 && w.turn!=Turn::lane?.8f:1);
    float rest=w.length-a.s;
    for(size_t i=1;i<std::min<size_t>(4,a.path.size());i++)if(rest<45) {
        const float c=roads.capAt(a.path[i],0)*a.hurry*(m.length>6?.85f:1);
        top=std::min(top,std::sqrt(c*c+2*1.5f*std::max(0.f,rest)));
        rest+=roads.ways[a.path[i]].length;
    }
    if(a.shift.size!=0 && a.odo<a.shift.to+a.shift.out && a.stop<0)top=std::min(top,5.f);
    if(v<=top){const float r=v/std::max(top,.1f);pull=m.pull*(1-r*r*r*r);}
    else pull=std::max(-3.f,(top-v)*1.4f);
    auto halt=[&](float d) { // come to rest within d
        if(d<.35f && v<.5f){pull=std::min(pull,-v/dt);return;}
        const float need=v*v/(2*std::max(d,.05f));
        if(need>1.25f)pull=std::min(pull,-std::min(need*1.03f,8.5f));
        else if(d<6)pull=std::min(pull,(std::sqrt(2*1.2f*d)-v)*2);
    };

    // Crossroads and zebras ahead.
    float d=-a.s;
    bool wants=false;
    for(int i=0;i<int(a.path.size());i++) {
        const Way& t=roads.ways[a.path[i]];
        const float line=d-nose; // from the bumper to where this piece begins
        if(line>60)break;
        if(t.turn!=Turn::lane) {
            const Rule rule=roads.nodes[t.node].rule;
            if(i>0 && d>0 && line>-1) {
                const float need=v*v/(2*std::max(line,.05f));
                bool mine=holds(a,t.id);
                if(mine && rule==Rule::signal && i==1 && need<3 &&
                   (signals.light(t.node,t.out,time)!=2 ||
                    (a.path.size()>3 && holds(a,a.path[3]) && roads.nodes[roads.ways[a.path[3]].node].rule==Rule::signal && !lasts(a,3))))
                    {letGo();mine=false;}
                if(rule==Rule::sign && i==1 && !mine && line<1.3f && v<.35f && a.halted<0)a.halted=time;
                if(!mine) {
                    if(i==1 && line<v*v/3+v*.6f+7) {
                        wants=v<.5f;
                        if(free(a,i,need)){take(a,i);mine=true;}
                    }
                    if(!mine){halt(line-.05f);break;}
                }
                // Only the first at the line may keep it for himself.
                if(i==1 && a.held>2 && std::any_of(autos.begin(),autos.end(),[&](auto& o){
                       return o.get()!=&a && !o->path.empty() && o->path[0]==a.path[0] && o->s>a.s && o->speed<.3f;}))
                    {letGo();halt(line-.05f);break;}
                // People on the bars, seen from the stop line.
                if(need<6 && std::any_of(t.over.begin(),t.over.end(),[&](auto& o){return busy[o.zebra]>time && o.a<6;}))
                    {halt(line-.05f);break;}
            }
            for(auto& o:t.over)if(busy[o.zebra]>time) {
                const float z=d+o.a-nose;
                if(z>-.3f && v*v/(2*std::max(z-.6f,.05f))<7)halt(std::max(z-.6f,0.f));
            }
        }
        d+=t.length;
    }
    a.asked=wants?a.asked+dt:v>1?0:a.asked;
    // Asking where a light says go, or where there is no light at all: what keeps it back is standing there.
    const bool lit=roads.nodes[(a.path.size()>1?roads.ways[a.path[1]]:w).node].rule==Rule::signal;
    if(wants && (!lit || signals.light(roads.ways[a.path[0]].node,w.road,time)==2))a.shut+=dt;
    else if(v>1)a.shut=0;
    if((a.asked>50 || a.shut>9) && wants && a.kind!=bus && beat%80==a.id%80 &&
       std::none_of(a.holds.begin(),a.holds.end(),[](auto& h){return h.start==forever;})) { // tired of waiting: another way
        const int same=a.path[1];
        for(int i=0;i<6;i++){a.path.resize(1);plan(a);if(a.path.size()>1 && a.path[1]!=same)break;}
    }

    // Somebody going round something in our lane.
    for(auto& o:autos)if(o.get()!=&a)for(auto& c:o->claims)if(c.way==a.path[0] && a.s+nose<c.a+.5f) {
        const float r=c.a-a.s-nose-1;
        if(v*v/(2*std::max(r,.05f))<6)halt(std::max(0.f,r));
    }
    // The bus and its stops.
    if(a.kind==bus)pull=std::min(pull,serve(a,dt,[&](float far){const float was=pull;halt(far);const float p=pull;pull=was;return p;}));

    // Everything standing or moving where we are about to be.
    const float reach=std::min(48.f,v*v/3.2f+v*a.time+9);
    close.clear();
    const V2 mid=a.front+a.ahead()*(reach/2);
    for(auto& b:boxes)if(b.tag!=a.id){const float r=reach/2+b.h.y+3;if(len2(b.at-mid)<r*r)close.push_back(b);}
    a.blocker=nobody;a.gap=100;
    if(!close.empty()) {
        constexpr float stride=1.2f;
        const V2 half{m.width/2+.2f,stride/2+.05f};
        for(float x=nose+.3f;x<reach && !close.empty();x+=stride) {
            const Track t=track(a,x);
            const V2 p=t.p,u=dirOf(t.h);
            for(size_t i=0;i<close.size();) {
                const Box b=close[i];
                const float far=b.h.y+2.2f;
                if(!(len2(b.at-p)<far*far) || !meet(p,u,half,b.at,b.u,b.h)){i++;continue;}
                close[i]=close.back();close.pop_back();
                // Our own place now may already overlap the lane of one beside us.
                const float e=std::abs(dot(u,b.u))*b.h.y+std::abs(side(u,b.u))*b.h.x,near=x-nose+dot(b.at-p,u)-e;
                const float gap=std::max(0.f,near),fast=dot(b.v,u);
                float keep=a.room,T=a.time;
                if(b.tag==playerSoon){keep=.5f;T=.3f;}
                if(b.tag==onFoot || b.tag==person){keep=1.6f;T=.5f;}
                if(fast<.3f && gives(b.tag) && (w.turn!=Turn::lane || w.length-a.s-gap>22) && a.shift.size==0)keep=5.6f; // room to go round
                const float s1=keep+std::max(0.f,v*T+v*(v-fast)/(2*std::sqrt(m.pull*2))),r=s1/std::max(gap,.1f);
                const float share=v/std::max(top,.1f);
                const float q=std::max(-8.5f,m.pull*(1-share*share*share*share-r*r));
                if(q<pull)pull=q;
                if(gap<a.gap){a.gap=gap;a.blocker=b.tag;}
                if(gap<.6f && v<1)pull=std::min(pull,-v/dt);
            }
        }
    }
    if(a.shock>0){a.shock-=dt;pull=std::min(pull,v>2.5f?-4.5f:.3f);}
    const float was=a.pull;
    pull=pull<was?std::max(pull,was-(pull<-4?60:14)*dt):std::min(pull,was+7*dt);
    a.pull=pull;
    float fast=std::max(0.f,v+pull*dt);
    if(fast<.02f && pull<.05f)fast=0;

    // Held up.
    if(v<.3f && a.blocker!=nobody)a.block+=dt;else if(v>1.5f)a.block=0;
    if(v>3)a.tries=0;
    const bool facing=a.block>9 && a.gap<4 && a.stop<0 && yields(a);
    if(a.block>4 && a.gap<9 && a.stop<0 && int(a.block*40)%20==0 && (facing || gives(a.blocker))) {
        if(a.shift.size==0 && !facing)goRound(a);
        if(a.block>9 && a.gap<4) { // nose to nose: back a little, then try again
            a.shift={};a.claims.clear();
            a.state=State::shuffling;a.gear=-1;a.went=0;a.rest=3.6f;a.tries=3;a.block=0;
            return;
        }
    }
    const bool ours=a.blocker==playerCar || a.blocker==onFoot;
    a.honk-=dt;
    if(ours && v<.5f && a.gap<9 && a.block>3.5f && a.honk<0){a.toot=a.dice.roll(.25f,.9f);a.honk=a.dice.roll(5,13);}
    if((ours || a.blocker==playerSoon) && pull<-5.5f && v>4 && a.honk<0){a.toot=.7f;a.honk=4;}

    // Steering: the front axle follows the lane, the rest is drawn after it.
    const Track here=track(a,0),soon=track(a,.8f);
    const V2 u=soon.p-here.p;
    const float h=len2(u)>.01f?std::atan2(u.y,u.x):here.h,off=side(dirOf(h),a.front-here.p);
    float want=clamp(turnOf(h-a.heading)-std::atan(1.5f*off/(fast+1.4f)),-.66f,.66f);
    if(a.dodge!=0 && !roads.road.holds(a.front+a.ahead()*(nose+.3f)+leftOf(a.ahead())*((a.dodge>0?1:-1)*(m.width/2+.3f))))a.dodge=0; // not over the kerb
    if(a.dodge!=0){want=a.dodge>0?.35f:-.35f;a.dodge=std::abs(a.dodge)<=dt?0:a.dodge-(a.dodge>0?dt:-dt);}
    const float quick=(.5f+std::min(fast,4.f)*.5f)*dt;
    if(fast>.05f || a.dodge!=0)a.steer+=clamp(want-a.steer,-quick,quick);
    const V2 next=a.front+dirOf(a.heading+a.steer)*(fast*dt);
    const float turned=a.heading+fast*std::sin(a.steer)/m.base*dt;
    const V2 mid2=next-dirOf(turned)*m.front;
    if(fast>0) { // last word: never into anybody
        const V2 u2=dirOf(turned),grown=a.half()+V2{.06f,.06f};
        for(auto& b:boxes)if(b.tag!=a.id && b.tag!=playerSoon && b.tag!=person && len2(b.at-mid2)<160) {
            Touch t,now;
            if(!touch(mid2,u2,grown,b.at,b.u,b.h,t))continue;
            const float deep=touch(a.at,a.ahead(),grown,b.at,b.u,b.h,now)?now.depth:0;
            if(!(t.depth>deep+(t.depth>.04f?.00001f:.0002f)))continue; // sliding past or coming away is allowed
            if(std::abs(dot(t.normal,u2))<.5f)a.dodge=side(u2,t.normal)>0?.8f:-.8f; // beside it: steer away
            fast=0;a.pull=std::min(0.f,a.pull);
            if(a.blocker==nobody){a.blocker=b.tag;a.gap=0;}
            a.pinned+=dt;
            break;
        }
    }
    // Caught against somebody's side, where no gap says so: back out of it, and try again.
    if(fast>.6f)a.pinned=0;
    else if(a.pinned>5) {
        a.pinned=0;a.shift={};a.claims.clear();
        a.state=State::shuffling;a.gear=-1;a.went=0;a.rest=3.6f;a.tries=3;a.block=0;a.speed=0;
        return;
    }
    if(fast>0) {
        a.front=next;a.heading=turnOf(turned);a.at=mid2;
        const Spot q=roads.place(a.path[0],a.s);
        const float ds=clamp(dot(a.front-q.plan(),dirOf(q.w)),0,fast*dt*2);
        a.s+=ds;a.odo+=ds;
        a.settled=false;
    }
    a.speed=fast;
    while(a.s>roads.ways[a.path[0]].length && a.path.size()>1) {
        a.s-=roads.ways[a.path[0]].length;
        a.path.erase(a.path.begin());
        const Way& t=roads.ways[a.path[0]];
        if(t.turn!=Turn::lane) {
            auto i=std::find_if(a.holds.begin(),a.holds.end(),[&](auto& x){return x.way==t.id;});
            if(i!=a.holds.end())i->start=a.odo-a.s;else a.holds.push_back({t.id,a.odo-a.s});
            a.halted=-1;a.asked=0;
        }
    }
    a.holds.erase(std::remove_if(a.holds.begin(),a.holds.end(),[&](auto& x){
        return x.start<forever && a.odo-x.start+nose-m.length>roads.ways[x.way].length+.3f;}),a.holds.end());
    if(a.shift.size!=0 && a.odo>a.shift.to+a.shift.out){a.shift={};a.claims.clear();}
    else if(!a.claims.empty() && a.odo>a.shift.to+a.shift.out*.7f)a.claims.clear();
}

// Things worth driving round: the player's car left in the road, a wreck, a bus taking people on.
bool City::gives(int tag) const {
    if(tag==playerCar)return hasCar && len2(car.velocity)<.1f;
    const Auto* o=tag>=0?find(tag):nullptr;
    return o && (o->state==State::hurt || o->state==State::dead || o->dwell>3);
}
// Two that wait for each other: the one out of its lane backs away, or else the younger.
bool City::yields(const Auto& a) const {
    const Auto* o=a.blocker>=0?find(a.blocker):nullptr;
    if(!o || o->state!=State::driving || o->blocker!=a.id || !(o->speed<.1f))return false;
    return (a.shift.size!=0)==(o->shift.size!=0)?a.id>o->id:a.shift.size!=0;
}
void City::goRound(Auto& a) {
    const auto found=std::find_if(boxes.begin(),boxes.end(),[&](auto& b){return b.tag==a.blocker;});
    if(found==boxes.end())return;
    const Box b=*found;
    const Way& w=roads.ways[a.path[0]];
    const float hw=a.make.width/2,nose=a.make.nose();
    float lo=forever,hi=-forever,end=0;
    for(int i=0;i<30;i++) {
        const float x=float(i);
        const Track t=track(a,x);
        const V2 u=dirOf(t.h);
        for(int c=0;c<4;c++) {
            const V2 q=b.at+b.u*(c&1?-b.h.y:b.h.y)+leftOf(b.u)*(c&2?-b.h.x:b.h.x),d=q-t.p;
            const float f=dot(d,u);
            if(std::abs(f)<=.7f){lo=std::min(lo,side(u,d));hi=std::max(hi,side(u,d));end=std::max(end,x+f);}
        }
    }
    if(!(hi>lo))return;
    const float stop=end+a.make.length/2+a.make.front+.8f,out=9;
    if(w.turn==Turn::lane && a.s+stop+5>w.length) { // out past the stop line: only when the crossing is ours
        if(!(a.block>12) || a.path.size()<=2)return;
        if(a.halted<0)a.halted=time-1;
        if(!holds(a,a.path[1]) && !free(a,1,0))return;
        take(a,1);
    }
    for(float size:{hi+hw+.5f,lo-hw-.5f}) {
        if(!(std::abs(size)<4.8f && std::abs(size)>.1f))continue;
        const Auto::Shift s{a.odo,std::max(3.5f,a.gap+nose+.8f),a.odo+stop,out,size};
        a.shift=s;
        bool ok=true;
        for(float x=0;x<stop+out && ok;x++) {
            const Track t=track(a,x);
            const V2 u=dirOf(t.h),l=leftOf(u);
            for(float k:{1.f,-1.f})if(!roads.road.holds(t.p+l*(k*(hw+.35f))))ok=false;
            if(ground->clear(t.p).distance<std::min(hw+.15f,5.f))ok=false;
            if(ok && x>nose)for(auto& c:boxes)
                if(c.tag!=b.tag && c.tag!=a.id && c.tag!=playerSoon && meet(t.p,u,{hw+.25f,.7f},c.at,c.u,c.h)){ok=false;break;}
        }
        a.shift={};
        if(!ok)continue;
        // Whose lane is it, and can they stop?
        std::vector<Auto::Claim> claims;
        const V2 far=track(a,stop+out*.6f).p,here=track(a,nose).p;
        if(w.turn==Turn::lane)for(auto& v:roads.ways) {
            if(v.edge!=w.edge || v.turn!=Turn::lane || v.id==w.id)continue;
            const float s1=roads.near(v.id,far).s,s0=roads.near(v.id,here).s,low=std::min(s0,s1),high=std::max(s0,s1);
            const Spot q=roads.place(v.id,(low+high)/2);
            const Track mine=track(a,stop/2);
            if(std::abs(side(dirOf(mine.h),q.plan()-mine.p)-size)>hw+1.4f)continue;
            for(auto& p:autos) {
                const Auto& o=*p;
                if(&o==&a)continue;
                float r=forever;
                const auto k=std::find(o.path.begin(),o.path.end(),v.id);
                if(!o.path.empty() && o.path[0]==v.id){r=low-o.s-o.make.nose();if(o.s-o.make.front-o.make.length/2>high)r=forever;}
                else if(k!=o.path.end() && k-o.path.begin()<3 && !o.holds.empty())r=low+(roads.ways[o.path[0]].length-o.s);
                if(r<o.speed*o.speed/3.6f+4)ok=false;
            }
            claims.push_back({v.id,low-1,high});
        }
        else for(auto& o:autos)if(o.get()!=&a && o->speed>1 && gap(o->at,a.at)<14+o->speed*2)ok=false;
        if(!ok)continue;
        a.shift=s;a.claims=claims;a.block=0;
        return;
    }
}
float City::serve(Auto& a,float dt,const std::function<float(float)>& halt) {
    if(a.stop<0) {
        for(int i=0;i<int(stops.size());i++) {
            const Stop& x=stops[i];
            if(i==a.served || x.way!=a.path[0] || !(x.s>a.s+8 && x.s<a.s+34))continue;
            a.stop=i;a.dwell=0;
            const float d=x.s-a.s;
            const Way& w=roads.ways[x.way];
            const float most=w.half-w.off-a.make.width/2-.5f;
            const Spot q=roads.place(x.way,x.s);
            const V2 f=dirOf(q.w),l=leftOf(f);
            float pull=0;
            for(float k:{most,most*.5f,.3f}) { // as near the kerb as parked cars allow
                bool room=true;
                for(int j=-2;j<=1;j++)room=room && ground->clear(q.plan()+f*(j*3.5f)-l*k).distance>std::min(5.f,a.make.width/2+.1f);
                if(room){pull=k;break;}
            }
            a.shift={a.odo+std::max(0.f,d-17),13,forever,13,-pull};
        }
        return 100;
    }
    const float d=stops[a.stop].s-a.s;
    if((a.speed<.1f && d<1.2f) || a.dwell>0) {
        a.dwell+=dt;
        if(a.dwell>13+float(a.id%5) && std::none_of(boxes.begin(),boxes.end(),[&](auto& b){ // out again when the lane is free
               const V2 r=b.at-a.at;
               const float f=dot(r,a.ahead()),l=side(a.ahead(),r),v=dot(b.v,a.ahead());
               return b.tag!=a.id && l>.5f && l<4.2f && f<8 && f>-8-std::max(0.f,v)*2 && v>.5f;}))
            {a.served=a.stop;a.stop=-1;a.shift.to=a.odo;a.dwell=0;return 100;}
        return -a.speed/dt;
    }
    return halt(std::max(0.f,d));
}

void City::slide(Auto& a,float dt) {
    const V2 u=a.ahead(),l=leftOf(u);
    float f=dot(a.velocity,u),c=dot(a.velocity,l);
    const float stop=4.2f*dt,scrub=6.2f*dt,twist=5.5f*dt; // wet tar
    f-=clamp(f,-stop,stop);c-=clamp(c,-scrub,scrub);a.spin-=clamp(a.spin,-twist,twist);
    a.velocity=u*f+l*c;
    a.at+=a.velocity*dt;
    a.heading=turnOf(a.heading+a.spin*dt);
    a.steer*=1-2*dt;
    // Walls, posts, the edge of the quay.
    if(len2(a.velocity)>.01f || std::abs(a.spin)>.05f) {
        const V2 v=a.ahead(),n=leftOf(v),h=a.half()-V2{.25f,.25f};
        const float I=len2(a.half())/3;
        for(int k=0;k<6;k++) {
            const V2 r=v*(k<2?h.y:k<4?-h.y:0)+n*(k&1?-h.x:h.x);
            const Clear g=ground->clear(a.at+r);
            if(!(g.distance<.25f && len2(g.away)>.2f))continue;
            a.at+=g.away*std::min(.25f-g.distance,(len(a.velocity)+2)*dt);
            const float into=-dot(a.velocity+leftOf(r)*a.spin,g.away);
            if(into>0) {
                const float x=side(r,g.away),j=into*1.15f/(1+x*x/I);
                a.velocity+=g.away*j;a.spin=clamp(a.spin+x*j/I,-5,5);
            }
        }
    }
    a.front=a.at+a.ahead()*a.make.front;
    a.speed=f;a.pull=0;a.settled=false;
    if(len2(a.velocity)<.01f && std::abs(a.spin)<.04f){
        a.state=State::hurt;a.speed=0;a.velocity={};a.spin=0;a.rest=a.dice.roll(5,10);
        if(a.struck>1){a.angry=a.struck>4?3:2;a.honk=a.dice.roll(.5f,1.3f);}
        a.struck=0;
    }
}
// How far two may be put apart at once: as deep as they can have come since the last picture, and a little. What is deeper was left by a crash, the metal of one in the other: that eases.
static float apart(float deep,const Solid& a,const Solid& b,float dt) {
    return std::min(deep,(len((a.velocity-b.velocity).plan())+std::abs(a.spin-b.spin)*2+1)*dt/2);
}
// Cars pushed into cars. Only blows can start this: driving never ends in a touch.
void City::crash(float dt) {
    if(std::none_of(autos.begin(),autos.end(),[](auto& a){return a->state!=State::driving;}))return;
    const size_t n=autos.size();
    for(size_t i=0;i<n;i++)for(size_t j=i+1;j<n;j++) { // things at rest that were pushed into each other ease apart
        Auto &a=*autos[i],&b=*autos[j];
        if((a.state==State::driving && b.state==State::driving) || a.loose() || b.loose() || !(len2(a.at-b.at)<150))continue;
        Touch t;
        if(!touch(solid(a),solid(b),t) || !(t.depth>.002f))continue;
        const float one=a.state!=State::driving && b.state!=State::driving?.5f:1;
        const V2 push=t.normal*(t.depth*std::min(1.f,dt*5)*one);
        if(a.state!=State::driving){a.at+=push;a.front+=push;a.settled=false;}
        if(b.state!=State::driving){b.at-=push;b.front-=push;b.settled=false;}
    }
    for(int round=0;round<4;round++) {
        for(size_t i=0;i<n;i++)for(size_t j=i+1;j<n;j++) {
            Auto &a=*autos[i],&b=*autos[j];
            if((a.state!=State::sliding && b.state!=State::sliding) || a.state==State::folding || b.state==State::folding || !(len2(a.at-b.at)<150))continue;
            Solid x=solid(a),y=solid(b);
            Touch t;
            if(!touch(x,y,t))continue;
            if(metal && metal(a.id) && metal(b.id) && -dot((x.velocity-y.velocity).plan(),t.normal)>1.7f)continue; // Smash.from: that is for the metal
            const float share=y.mass/(x.mass+y.mass);
            const V2 out=t.normal*apart(t.depth*1.02f,x,y,dt);
            x.at+=V3(out*share,0);y.at-=V3(out*(1-share),0);
            const float hard=len(blow(x,y,t));
            auto give=[&](Auto& c,const Solid& s) {
                c.at=s.at.plan()-c.ahead()*((c.cut.y-c.cut.x)/2);c.front=c.at+c.ahead()*c.make.front;c.settled=false;
                if(hard/c.make.mass>.15f || c.state==State::sliding){knock(c,s.velocity.plan(),-s.spin);c.knock=std::max(c.knock,hard/c.make.mass);}
            };
            give(a,x);give(b,y);
        }
        if(hasCar)for(auto& p:autos) {
            Auto& a=*p;
            Touch t;
            if(a.state!=State::sliding || !(len2(a.at-car.at.plan())<150) || !touch(solid(a),car,t))continue;
            // The player's car answers for itself; here we only get out of it.
            a.at+=t.normal*apart(t.depth*.5f,solid(a),car,dt);a.front=a.at+a.ahead()*a.make.front;
            const float into=-dot(a.velocity-car.velocity.plan(),t.normal);
            if(into>0)a.velocity+=t.normal*(into*.6f);
        }
    }
}
void City::recover(Auto& a,float dt) {
    a.speed=0;a.pull=0;
    if(a.wrecked){a.state=State::dead;a.rest=INFINITY;return;}
    a.rest-=dt;
    if(!(a.rest<=0))return;
    a.rest=1.5f;
    // Which lane now? The one it was on, or whatever is under it.
    float best=1e9f,at=0,off=0;
    int pick=-1;
    for(auto& w:roads.ways)if(w.traffic && (w.turn==Turn::lane || (!a.path.empty() && a.path[0]==w.id))) {
        if(gap(roads.spot[w.first+w.count/2].plan(),a.front)>w.length/2+10)continue;
        const auto n=roads.near(w.id,a.front);
        if(n.off>8 || (w.turn==Turn::lane && n.s>w.length-1))continue;
        const Spot q=roads.place(w.id,n.s);
        const float wrong=std::abs(turnOf(q.w-a.heading)),c=n.off+wrong*5+(has(a.path,w.id)?0:2);
        if(c<best){best=c;pick=w.id;at=n.s;off=side(dirOf(q.w),a.front-q.plan());}
    }
    if(pick<0 || a.tries>=14){a.state=State::dead;a.rest=25;return;}
    const Way& w=roads.ways[pick];
    const Spot q=roads.place(pick,at);
    const float wrong=turnOf(q.w-a.heading);
    a.tries++;
    a.path={pick};a.s=at;a.holds.clear();
    plan(a);
    if(std::abs(wrong)>.75f) {
        a.state=State::shuffling;a.went=0;a.rest=24;a.gear=wrong*side(a.ahead(),q.plan()-a.at)>0?1:-1;
        return;
    }
    if(w.turn!=Turn::lane) {
        for(auto& o:autos)if(o.get()!=&a)for(auto& h:o->holds)for(auto& c:w.cross)if(c.other==h.way && !passed(*o,h,c.b1))return;
        a.holds.push_back({pick,a.odo-at});
    }
    // Back to the lane in a long easy line, if that is free.
    a.shift={a.odo-1,0,a.odo,std::max(7.f,std::abs(off)*5),off-a.habit};
    bool ok=true;
    for(float x=a.make.nose()+.4f;x<9 && ok;x++) {
        const Track t=track(a,x);
        if(ground->clear(t.p).distance<std::min(5.f,a.make.width/2))ok=false;
        for(auto& b:boxes)if(b.tag!=a.id && b.tag!=playerSoon && meet(t.p,dirOf(t.h),{a.make.width/2+.15f,.6f},b.at,b.u,b.h))ok=false;
    }
    // Wait for a gap.
    for(auto& o:autos)if(o.get()!=&a && o->state==State::driving && o->speed>1) {
        const V2 d=a.at-o->at;
        const float f=dot(d,o->ahead());
        if(f>0 && f<o->speed*o->speed/4+10 && std::abs(side(o->ahead(),d))<5)ok=false;
    }
    if(ok){a.state=State::driving;a.halted=-1;a.asked=0;a.block=0;a.pull=0;a.served=a.stop;a.stop=-1;}
    else {a.shift={};a.holds.clear();if(a.tries%4==3){a.state=State::shuffling;a.went=0;a.gear=-1;a.rest=6;}}
}
// Back and forth until it points along its lane again.
void City::shuffle(Auto& a,float dt) {
    const Spot q=roads.place(a.path[0],roads.near(a.path[0],a.front).s);
    const float wrong=turnOf(q.w-a.heading);
    const Make& m=a.make;
    a.rest-=dt;
    if((std::abs(wrong)<.4f && a.tries%4!=3) || a.rest<0){a.speed=0;a.state=State::hurt;a.rest=.6f;a.tries++;return;}
    const float want=(wrong>0?1:-1)*a.gear*(std::abs(wrong)<.4f?0:.6f);
    a.steer+=clamp(want-a.steer,-1.1f*dt,1.1f*dt);
    const float v=a.speed+clamp(a.gear*1.3f-a.speed,-1.2f*dt,1.2f*dt);
    const V2 front=a.front+dirOf(a.heading+a.steer)*(v*dt);
    const float turned=a.heading+v*std::sin(a.steer)/m.base*dt;
    const V2 u=dirOf(turned),mid=front-u*m.front,probe=mid+u*(a.gear*.7f);
    bool ok=a.went<6;
    for(int k=0;k<2 && ok;k++)
        if(ground->clear(probe+u*(a.gear*(m.length/2-.4f))+leftOf(u)*((k?-1:1)*(m.width/2-.3f))).distance<.35f)ok=false;
    for(auto& b:boxes)if(ok && b.tag!=a.id && b.tag!=playerSoon && len2(b.at-probe)<160) {
        // Room all round, or, for one that already touches, at least no deeper in.
        const V2 h=a.half()+V2{.1f,.1f};
        Touch t,now;
        if(touch(probe,u,h,b.at,b.u,b.h,t) && t.depth>(touch(a.at,a.ahead(),h,b.at,b.u,b.h,now)?now.depth:0)+.002f)ok=false;
    }
    for(auto& w:walkers)for(float t:{0.f,.45f,.9f})if(ok && meet(probe,u,a.half()+V2{.4f,.4f},w.at.plan()+dirOf(w.heading)*(w.speed*t),{1,0},{.3f,.3f}))ok=false;
    // The end that swings out: nobody may stand there either.
    for(auto& w:walkers)if(ok) {
        const V2 h=a.half()+V2{.2f,.2f};
        Touch t,now;
        if(touch(mid,u,h,w.at.plan(),{1,0},{.3f,.3f},t) && t.depth>(touch(a.at,a.ahead(),h,w.at.plan(),{1,0},{.3f,.3f},now)?now.depth:0))ok=false;
    }
    if(!ok){a.speed=0;a.gear=-a.gear;a.went=0;return;}
    a.speed=v;a.went+=std::abs(v)*dt;a.front=front;a.heading=turnOf(turned);a.at=mid;a.settled=false;
}

void City::show(Auto& a,float dt) {
    const Make& m=a.make;
    a.wheel+=a.speed/m.wheel*dt;
    if(std::abs(a.wheel)>628)a.wheel-=200*pi*(a.wheel>0?1:-1);
    a.held=std::abs(a.speed)<.1f?a.held+dt:0;
    if(a.toot>0)a.toot-=dt;
    // Hit, and now it stands: first the fright, then the horn, twice or three times.
    if(a.angry>0 && (a.state==State::hurt || a.state==State::dead || a.state==State::shuffling) && !a.lies) {
        a.honk-=dt;
        if(a.honk<0){a.toot=a.dice.roll(.5f,1.1f);a.honk=a.dice.roll(3.1f,4.6f);a.angry--;}
    } else if(a.state==State::driving)a.angry=0;
    a.horn=a.toot>0;
    a.blink+=dt*1.45f;if(a.blink>1)a.blink-=1;
    int l=head;
    if(a.kind==bus || a.kind==taxi)l|=sign;
    const bool on=a.blink<.55f;
    if(a.state==State::driving) {
        if((a.pull<-.7f && a.speed>.2f) || a.speed<.1f)l|=brake;
        if(on) {
            const Way& w=roads.ways[a.path[0]];
            const Turn t=w.turn!=Turn::lane?w.turn:w.length-a.s<38 && a.path.size()>1?roads.ways[a.path[1]].turn:Turn::straight;
            if(t==Turn::left || t==Turn::back)l|=left;
            else if(t==Turn::right || a.stop>=0)l|=right;
            else if(a.shift.size!=0 && std::abs(a.shift.size)>.4f)l|=(a.odo<a.shift.to)==(a.shift.size>0)?left:right;
        }
    } else if(a.state==State::shuffling) {
        if(a.gear<0)l|=reverse;
        if(on)l|=left|right;
    } else {
        l|=brake;
        if(on && a.state!=State::sliding)l|=left|right;
    }
    a.lamps=uint8_t(l);
    if(a.lies){a.body.at.x=a.at.x;a.body.at.y=a.at.y;}
    if(a.state==State::folding || a.lies)return;
    // The body on its springs: nose down on the brakes, out in the bends.
    const float push=a.state==State::driving?a.pull:a.state==State::sliding?-3*clamp(a.speed,-1,1):0,out=a.speed*a.speed*std::sin(a.steer)/m.base;
    const V2 to=V2{clamp(push*.0065f,-.05f,.03f),clamp(out*.011f,-.07f,.07f)}*(m.length>6?.7f:1);
    const float k=m.length>6?45:80;
    a.leaning+=((to-a.lean)*k-a.leaning*(std::sqrt(k)*.7f))*dt;
    a.lean+=a.leaning*dt;
    if(a.settled && len2(a.leaning)<1e-7f)return;
    if(!a.settled)level(a,dt,false);
    // Pitch about x and roll about y, near the ground.
    const Quat bend=Quat::about(-a.lean.x,{1,0,0})*Quat::about(-a.lean.y,{0,1,0});
    const Frame stands(a.across,a.along,a.up,V3(a.at,a.z));
    a.body=stands*bend;
    a.body.at=stands.point(V3(0,0,.3f)-bend.act({0,0,.3f}));
    if(std::abs(a.over.w)<.99999f){a.body=a.body*a.over;a.over=slerp(a.over,{},std::min(1.f,dt*7));a.settled=false;}
}
// Its wheels on the ground, the way it points.
void City::level(Auto& a,float dt,bool now) {
    const Make& m=a.make;
    const V2 u=a.ahead(),n=leftOf(u);
    const float hf=ground->height(a.at+u*m.front),hb=ground->height(a.at+u*(m.front-m.base));
    const float hl=ground->height(a.at+n*(m.width/2-.15f)),hr=ground->height(a.at-n*(m.width/2-.15f));
    const float rise=(hf-hb)/m.base,tilt=clamp((hl-hr)/(m.width-.3f),-.2f,.2f);
    float z=hb+rise*(m.base-m.front);
    if(a.state!=State::driving)z=std::max(z,(hl+hr)/2);
    if(!now)a.z=a.z==0 && a.odo==0?z:a.z+(z-a.z)*std::min(1.f,dt*18); // a kerb is climbed, not jumped
    const V3 f=unit(V3(u,rise)),s=unit(V3(n,tilt));
    a.up=unit(cross(f,s));a.across=cross(a.up,f);a.along=-f;  // nose toward -Y, so +X is the car's left
    a.settled=a.speed==0 && a.state!=State::sliding && std::abs(z-a.z)<.001f;
}

void City::enter(float least) {
    int pick=-1;
    float best=-1;
    const V2 here=eye.plan();
    for(int i=0;i<4;i++) {
        const int at=dice.pick(int(posts.size()));
        const Post& c=posts[at];
        const Spot q=roads.place(c.way,c.s);
        const V2 p=q.plan();
        const float d=gap(p,here);
        if(!(d>least && d<160 && hidden(p,dirOf(q.w))))continue;
        if(std::any_of(autos.begin(),autos.end(),[&](auto& a){return len2(a->at-p)<24*24;}))continue;
        if(hasCar && len2(car.at.plan()-p)<40*40 && least>50)continue;
        // Rather ahead, rather coming our way.
        float k=dice.roll()+dot(p-here,look)/d*.35f-dot(dirOf(q.w),p-here)/d*.45f;
        const int road=roads.ways[c.way].road;
        if(road==street.cannery || road==street.hill)k-=.4f;
        if(k>best){best=k;pick=at;}
    }
    if(pick<0)return;
    const Post c=posts[pick];
    Kind kind=sedan;
    float sum=0;
    const Way& line=roads.ways[c.way];
    const int way=line.road==street.harbour || line.road==street.exchange?-1:line.road==street.ferry || line.road==street.park?1:0;
    const bool route=way==line.way && (line.beside<0 || line.index==1);
    auto about=[&](Kind k){return std::any_of(autos.begin(),autos.end(),[&](auto& a){return a->kind==k;});};
    for(int i=0;i<kinds;i++) {
        const Kind k=Kind(i);
        float w=makes[k].weight;
        if(k==bus)w=route && !about(bus) && c.s>14?14:0;
        if(k==police && about(police))w=0;
        if(k==lorry && (line.length<40 || c.s<10 || about(lorry)))w=0;
        sum+=w;
        if(dice.roll()*sum<w)kind=k;
    }
    if(kind==bus) { // only on the part of its line it really drives
        const Spot x=roads.place(c.way,c.s);
        if(line.road==street.park && (x.x<-170 || x.x>130))kind=sedan;
        if((line.road==street.ferry || line.road==street.exchange) && x.y>145)kind=sedan;
        if(line.road==street.harbour && (x.x<-170 || x.y>5 || x.x>135))kind=sedan;
    }
    number++;
    const auto& choice=paints(kind);
    float all=0;
    for(auto& p:choice)all+=p.many;
    float r=dice.roll()*all;
    int paint=choice[0].rgb;
    for(auto& p:choice){r-=p.many;if(r<=0){paint=p.rgb;break;}}
    auto made=std::make_unique<Auto>(number,kind,light(paint),uint64_t(number)*7919+13);
    Auto& a=*made;
    a.path={c.way};a.s=c.s;
    plan(a);
    const Track t=track(a,0);
    a.front=t.p;a.heading=turnOf(t.h);a.at=t.p-dirOf(t.h)*a.make.front;
    const float left=std::max(0.f,line.length-c.s-a.make.nose()-1);
    a.speed=std::min(roads.capAt(c.way,c.s)*a.hurry,std::sqrt(2*1.3f*left));
    for(auto& o:autos)if(!o->path.empty() && o->path[0]==c.way && o->s>c.s)
        a.speed=std::min(a.speed,std::sqrt(o->speed*o->speed+2*1.5f*std::max(0.f,o->s-c.s-12)));
    autos.push_back(std::move(made));
    show(*autos.back(),.001f);
}
void City::leave() {
    const V2 here=eye.plan();
    autos.erase(std::remove_if(autos.begin(),autos.end(),[&](auto& p) {
        const Auto& a=*p;
        const float d=gap(a.at,here);
        const V2 e=a.ahead()*(a.make.length/2);
        const float near=a.held>patience*1.5f?25:60,least=std::min(near,30.f); // one that stands for good may go from closer by, but never while anybody looks
        if(d<near || seen(a.at,least) || seen(a.at+e,least) || seen(a.at-e,least))return false;
        return d>190 || a.held>patience || (a.state==State::dead && patience<forever);
    }),autos.end());
    walkers.erase(std::remove_if(walkers.begin(),walkers.end(),[&](auto& w) {
        const V2 p=w.at.plan();
        return gap(p,here)>120 && !seen(p) && !seen(p+V2{1.5f,0}) && !seen(p-V2{1.5f,0});
    }),walkers.end());
}

void City::stroll(float least) {
    const float r=dice.roll()*strollSum;
    int lo=0,hi=int(strolls.size())-1;
    while(lo<hi){const int m=(lo+hi)/2;if(strolls[m].many<r)lo=m+1;else hi=m;}
    const V2 here=eye.plan();
    int link=strolls[lo].link,stop=-1;
    float s=strolls[lo].s;
    for(int i=0;i<int(stops.size());i++) {
        const Stop& x=stops[i];
        if(x.link>=0 && gap(x.at,here)<110 &&
           std::count_if(walkers.begin(),walkers.end(),[&](auto& w){return w.stop==i;})<2 && dice.roll()<.05f)
            {link=x.link;s=x.linkS+dice.roll(-2.5f,2.5f);stop=i;}
    }
    const auto q=paths.place(link,s);
    const V2 p=q.plan();
    const float d=gap(p,here);
    if(!(d>least && d<105) || seen(p) || seen(p+V2{1.5f,1.5f}) || seen(p+V2{-1.5f,1.5f}) || seen(p+V2{1.5f,-1.5f}) || seen(p-V2{1.5f,1.5f}))return;
    if(std::any_of(walkers.begin(),walkers.end(),[&](auto& w){const float g=len2(w.at.plan()-p);return (g<25 && stop<0) || g<.9f;}))return;
    number++;
    Walker w;
    w.id=number;w.figure=dice.pick(1000);
    w.link=link;w.s=s;w.way=dice.roll()<.5f?1:-1;w.pace=dice.roll(1.15f,1.65f);w.side=dice.roll(-.5f,.5f);w.stop=stop;
    w.heading=q.z+(w.way>0?0:pi);
    w.off=w.side;
    w.at=V3(p+leftOf(dirOf(q.z))*w.off,0);
    if(std::any_of(boxes.begin(),boxes.end(),[&](auto& b){return b.tag!=playerSoon && meet(b.at,b.u,b.h+V2{.3f,.3f},w.at.plan(),{1,0},{.3f,.3f});}))return; // not into a car that a crash left on the pavement
    w.at.z=ground->height(w.at.plan());
    if(stop>=0) {
        w.state=Walker::State::bus;w.rest=dice.roll(50,160);w.side=-paths.links[link].wall*dice.roll(.1f,.6f);
        w.face=std::atan2(stops[stop].facing.y,stops[stop].facing.x)+dice.roll(-.6f,.6f);
    }
    w.next=onward(w);
    walkers.push_back(w);
}
// Where to at the next corner: mostly on, sometimes over the road, never straight back.
int City::onward(const Walker& w) {
    const auto& l=paths.links[w.link];
    float sum=0;
    int pick=-1;
    for(int n:paths.corners[w.way>0?l.b:l.a].links)if(n!=w.link) {
        const bool zebra=paths.links[n].kind==Paths::Kind::zebra;
        if(zebra && l.kind==Paths::Kind::zebra)continue;
        const float q=zebra?.55f:1;
        sum+=q;
        if(dice.roll()*sum<q)pick=n;
    }
    return pick;
}
// May somebody step off the kerb here?
bool City::safe(const Walker& w,const Paths::Link& l) const {
    const float half=l.length/2;
    const auto mid=paths.place(l.id,half);
    const V2 at=mid.plan(),over=dirOf(mid.z);
    if(hasCar) { // the player keeps to no rules
        const V2 v=car.velocity.plan(),d=at-car.at.plan();
        const float fast=len(v);
        if(fast>1) {
            const V2 u=v/fast;
            const float f=dot(d,u);
            if(f>-4 && f<fast*5+8 && std::abs(side(u,d))<half+2)return false;
        }
        if(meet(at,over,{1.7f,half-.8f},car.at.plan(),look2(car),car.half.plan()))return false;
    }
    if(l.kind!=Paths::Kind::zebra)return true;
    const Zebra& z=roads.zebras[l.zebra];
    for(auto& b:boxes)if(b.tag>=0 && meet(at,over,{1.6f,z.half},b.at,b.u,b.h))return false;
    if(z.rule==Rule::signal)return signals.walk(z.node,time)>(z.half*2+1.5f)/w.pace+.5f;
    for(auto& p:autos) { // everyone who is coming must be able to stop
        const Auto& a=*p;
        if(a.state!=State::driving)continue;
        float d=-a.s;
        for(size_t i=0;i<std::min<size_t>(4,a.path.size());i++) {
            const Way& y=roads.ways[a.path[i]];
            if(y.turn!=Turn::lane)for(auto& o:y.over)if(o.zebra==l.zebra) {
                const float r=d+o.a-a.make.nose();
                if(d+o.b-a.make.nose()+a.make.length>0 && r<60 && (a.speed>.3f || r<.4f) && a.speed*a.speed/(2*std::max(r-1,.05f))>2.2f)return false;
            }
            d+=y.length;
        }
    }
    for(auto& a:autos)if(a->state==State::sliding && len2(a->at-at)<400)return false;
    return true;
}
void City::walk(float dt) {
    for(size_t i=0;i<walkers.size();) {
        Walker w=walkers[i];
        if(feet(w,int(i),dt))walkers[i++]=w;
        else walkers.erase(walkers.begin()+std::ptrdiff_t(i)); // nobody is ever touched
    }
}
bool City::feet(Walker& w,int me,float dt) {
    using Way=Walker::State;
    const auto pavement=Paths::Kind::pavement,zebra=Paths::Kind::zebra,mouth=Paths::Kind::mouth;
    const auto l=paths.links[w.link];
    V2 p=w.at.plan();
    const float kerb=l.kind==mouth?.35f:1.15f;
    if(paceOf)if(const float own=paceOf(w.id);own>0)w.pace=own;
    float want=w.pace;
    if(w.rest>0) {
        w.rest-=dt;want=0;
        if(w.rest<=0 && w.state!=Way::kerb){w.state=Way::walking;w.stop=-1;w.side=dice.roll(-.5f,.5f);}
    } else if(l.kind==pavement && dice.roll()<dt*.006f) {
        w.rest=dice.roll(6,25);w.state=Way::standing;w.face=w.heading+dice.roll(-1.2f,1.2f);
    }
    if(l.kind!=pavement) {
        const float done=w.way>0?w.s:l.length-w.s;
        if(!w.going && l.kind==zebra && done>kerb+.3f && done<l.length-kerb && roads.road.holds(p)) {
            // Pushed or frightened into the road: on over, or back if that is nearer.
            w.going=true;
            if(done<2.6f){w.way=-w.way;w.next=onward(w);}
        }
        if(!w.going && (done>kerb-.35f || l.kind==mouth)) {
            want=0;w.state=Way::kerb;w.waited+=dt;
            w.face=paths.place(w.link,w.s).z+(w.way>0?0:pi);
            if(w.waited>.6f+(w.id%7)*.12f && w.fright<=0 && safe(w,l)){w.going=true;w.state=Way::walking;w.waited=0;}
            else if(w.waited>75){w.way=-w.way;w.going=false;w.state=Way::walking;w.waited=0;w.next=onward(w);} // thinks better of it
        }
        w.crossing=w.going && (l.kind==mouth?roads.road.holds(p):done>kerb && done<l.length-kerb);
        if(w.going && done<l.length-kerb+.2f) {
            if(l.zebra>=0)busy[l.zebra]=time+.25f;
            want=w.pace*1.12f;
        }
    } else {w.crossing=roads.road.holds(p);w.going=false;} // jumped off the kerb: back at once
    if(want>0)w.state=Way::walking;

    // Along the way, back to our own side of it, and clear of others.
    const auto q=paths.place(w.link,w.s);
    const V2 g=dirOf(q.z),f=g*w.way,n=leftOf(g);
    V2 v=f*want;
    const float lat=side(g,p-q.plan());
    const float goal=l.kind!=pavement?clamp(w.side,-.8f,.8f):w.s<5 || w.s>l.length-5?w.side*.2f:w.side; // close round the corners
    v+=n*(l.kind==pavement && w.crossing?clamp((goal-lat)*3,-1.9f,1.9f):clamp((goal-lat)*1.2f,-.6f,.6f));
    for(int j=0;j<int(walkers.size());j++)if(j!=me) {
        const Walker& o=walkers[j];
        const V2 d=p-o.at.plan();
        const float r=len2(d);
        if(r<2.2f && r>1e-6f) {
            const float x=std::sqrt(r),k=(1.48f-x)/1.48f;
            const V2 u=d/x;
            if(want>0 && dot(u,f)<-.6f) { // step round, or slow down behind
                v+=n*((side(f,u)*w.way>=0?1:-1)*k*1.4f);
                if(o.speed>.4f && dot(dirOf(o.heading),f)>0)v-=f*(k*.8f);
            }
            v+=u*(std::max(0.f,.75f-x)*2.5f);
        }
    }
    if(hasFoot){const V2 d=p-foot;const float x=len(d);if(x<1.3f && x>1e-3f)v+=d/x*((1.3f-x)*3);}
    if(l.kind==pavement){const Clear c=ground->clear(p);if(c.distance<.42f)v+=c.away*((.42f-c.distance)*6);}

    const V2 carAt=car.at.plan(),carU=look2(car),carH=car.half.plan();
    // A car left across the pavement: turn round, there is another way.
    w.turned-=dt;
    if(l.kind==pavement && want>0 && w.turned<=0) {
        bool shut=hasCar && len2(car.velocity)<1 && meet(p+f*1.5f,f,{.35f,1.2f},carAt,carU,carH);
        for(auto& a:autos)if(a->state!=State::driving && !shut && len2(a->at-p)<60)shut=meet(p+f*1.5f,f,{.35f,1.2f},a->at,a->ahead(),a->half());
        if(shut){w.way=-w.way;w.next=onward(w);w.turned=5;}
    }
    // A car on the very spot we would step back to: go on along the pavement.
    if(l.kind==pavement && hasCar && len2(car.velocity)<1 && len2(carAt-q.plan())<30 &&
       meet(q.plan(),g,{.1f,.1f},carAt,carU,carH+V2{.4f,.4f})) {
        const float k=dot(p-carAt,g)>0?1:-1;
        w.s=clamp(w.s+k*1.6f*dt,.06f,l.length-.06f);
        if(w.way!=k){w.way=k;w.next=onward(w);w.turned=5;}
    }

    // Something coming at us.
    w.fright-=dt;
    auto threat=[&](V2 at,V2 u,V2 h,V2 vel) {
        const float fast=len(vel);
        const V2 d=p-at;
        if(!(fast>1.5f && len2(d)<2500))return;
        const V2 k=vel/fast;
        const float a=dot(d,k),c=side(k,d),e=std::abs(side(k,u))*h.y+std::abs(dot(k,u))*h.x;
        if(!(a>-h.y && a<fast*1.7f+h.y+1 && std::abs(c)<e+1))return;
        // Out sideways, on the nearer side if there is ground to stand on.
        V2 out=leftOf(k)*(c>=0?1.f:-1.f);
        const float need=e+1.05f-std::abs(c);
        if(ground->clear(p+out*std::min(need,1.f)).distance<.3f) {
            const float far=e+1.05f+std::abs(c);
            if(ground->clear(p-out*std::min(far,2.f)).distance>.3f && a>fast*far/5)out=-out;
        }
        const float soon=std::max(.12f,(a-h.y)/fast);
        w.push=out*clamp(need/soon*1.3f,1.6f,6);
        w.fright=2.6f;w.face=std::atan2(-k.y,-k.x);
    };
    if(hasCar)threat(carAt,carU,carH,car.velocity.plan());
    for(auto& a:autos)if(a->state==State::sliding)threat(a->at,a->ahead(),a->half(),a->velocity);
    w.startled=w.fright>0;
    if(w.startled) {
        v=w.push;
        w.push*=std::max(0.f,1-dt*4);
        if(w.fright<2 && (!w.crossing || !w.going))v*=.2f;
        else if(w.crossing)v=w.fright<2.2f?f*(w.pace*1.5f):w.push+f*.4f; // off the road before anything else
    }
    // Feet stay on the pavement unless they are crossing or running for it.
    V2 step=v*dt;
    if(!w.startled) {
        if((l.kind==pavement?!w.crossing:!w.going) && roads.road.holds(p+step)) {
            const V2 back=q.plan()+f*.3f-p;
            const float far=len(back);
            step=far>.01f?back/far*std::min(far,1.2f*dt):V2{};
        }
        if(l.kind==pavement) {
            const bool corner=w.s<3 || w.s>l.length-3;
            const float toWall=corner?.6f:1,toKerb=corner?.5f:1.25f,now=side(g,p+step-q.plan());
            const float good=l.wall>0?clamp(now,-toKerb,toWall):clamp(now,-toWall,toKerb);
            step+=n*clamp(good-now,-2*dt,2*dt);
        }
    }
    // Cars, moving or not, are solid, and that is the last word.
    auto solid=[&](V2 at,V2 u,V2 h) {
        const V2 d=p+step-at;
        const float a=dot(d,u),b=side(u,d),x=h.y+.33f-std::abs(a),y=h.x+.33f-std::abs(b);
        if(!(x>0 && y>0))return true;
        V2 out=y<x+.6f?leftOf(u)*(b>=0?y:-y):u*(a>=0?x:-x);
        if(ground->clear(p+step+out).distance<.12f) {
            out=leftOf(u)*(b>=0?-(2*h.x+.66f-y):2*h.x+.66f-y);
            if(len(out)>.6f)return false;
        }
        const float far=len(out),most=std::min(x,y)>.08f?far:6*dt; // beside it, ease away; close to it, out at once
        step+=far>most?out*(most/far):out;
        return true;
    };
    if(hasCar && len2(carAt-p)<30 && !solid(carAt,carU,carH))return false;
    for(auto& a:autos)if(len2(a->at-p)<60 && !solid(a->at,a->ahead(),a->half()))return false;
    // Between two cars, out of one can be into the other.
    auto pinched=[&](V2 x) {
        if(hasCar && meet(carAt,carU,carH,x,{1,0},{.24f,.24f}))return true;
        for(auto& a:autos)if(len2(a->at-x)<60 && meet(a->at,a->ahead(),a->half(),x,{1,0},{.24f,.24f}))return true;
        return false;
    };
    if(pinched(p+step)) {
        bool found=false;
        for(int r=1;r<=14 && !found;r++)for(int k=0;k<16;k++) {
            const V2 x=p+step+dirOf(k*pi/8)*(r*.2f);
            if(ground->clear(x).distance>.2f && !pinched(x)){step=x-p;found=true;break;}
        }
        if(!found)return false;
    }
    p+=step;
    const auto q2=paths.place(w.link,w.s);
    const V2 g2=dirOf(q2.z),d2=p-q2.plan();
    w.off=side(g2,d2);
    w.s+=dot(d2,g2);
    const float moved=gap(p,w.at.plan()),quick=moved/dt;
    w.speed+=(quick-w.speed)*std::min(1.f,dt*12);
    w.walked+=moved;
    w.at=V3(p,w.at.z);
    w.at.z+=(ground->height(p)-w.at.z)*std::min(1.f,dt*14);
    // Turn to where we go; standing, to what we look at.
    const float to=(w.startled && w.speed<1.2f) || quick<.25f?w.face:quick>.25f?std::atan2(step.y,step.x):w.heading;
    if(quick>.25f || w.state!=Way::walking || w.startled)w.heading=turnOf(w.heading+clamp(turnOf(to-w.heading),-5*dt,5*dt));

    // The end of this piece.
    if(w.way>0?w.s>=l.length-.05f:w.s<=.05f) {
        const int c=w.way>0?l.b:l.a;
        if(w.next<0) { // the pavement ends: look at the water for a while, then go back
            w.way=-w.way;w.rest=dice.roll(8,24);w.state=Way::standing;w.face=w.heading;
            w.next=onward(w);
        } else {
            const V2 was=paths.corners[c].at;
            const bool through=l.kind==mouth && w.going;
            w.link=w.next;
            const auto& on=paths.links[w.link];
            w.way=on.a==c?1:-1;
            w.s=w.way>0?.06f:on.length-.06f;
            w.s+=dot(p-was,dirOf(paths.place(w.link,w.s).z));
            w.s=clamp(w.s,.06f,on.length-.06f);
            w.going=through && on.kind==mouth;w.waited=0;
            if(on.wall!=0 && w.side*on.wall>.45f)w.side*=.5f;
            w.next=onward(w);
        }
    }
    return true;
}
}
