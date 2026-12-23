// Jules's own right hand on the doors of the theatre: a step up to it, the hand on
// the plate, the bar or the knob, and it stays there while the door goes. The door
// moves as it always has; the hand holds on to where it is. Without hands in memory,
// or with something in them, doors open as they did. After Game/DoorHand.swift.
using space::V3;
struct DoorHand {
    enum Phase { near, reach, turn, hold, away };
    struct Grip { body::DoorWork::Clip clip; float along,high,off; };   // metres in from the free edge, above the sill, out from the middle of the leaf
    const Door* leaf=nullptr;
    Grip grip{};
    Phase phase=near;
    float t=0,side=1,shake=0,pitch=0;
    int times=0;
    bool held=false,gave=false,refused=false,level=false;   // held: a finger is still on the door, and the hand stays until it is lifted
    Event act=Event::none;

    static void line(const Door& d,V3& a,V3& b){
        const float k=angle(d),c=std::cos(k),s=std::sin(k);
        a={d.x,d.y,d.z};b={d.x+c*d.dx-s*d.dy,d.y+s*d.dx+c*d.dy,d.z};
    }
    static bool office(const Door& d){return !d.front() && std::strncmp(d.name,"front",5) && std::strncmp(d.name,"stalls_",7);}
    // What there is to take hold of. pushes: it swings away from Jules.
    static Grip taken(const Door& d,bool pushes,bool outside){
        using C=body::DoorWork;
        if(!std::strncmp(d.name,"stalls_",7))return pushes?Grip{C::push,.085f,1.25f,.032f}:Grip{C::pull,.012f,1.16f,.020f};
        if(!office(d))return outside?Grip{C::push,.068f,1.16f,.116f}:Grip{C::pull,.22f,1.02f,.076f};
        return {C::pull,.068f,1.07f,.060f};
    }
    // Where the hand goes: x to Jules's right along the door, y into it, z up.
    space::Frame place() const {
        V3 a,b;line(*leaf,a,b);
        const V3 d=space::unit(b-a),n=V3{-d.y,d.x,0}*side,y=-n,z{0,0,1};
        return {space::cross(y,z),y,z,b-d*grip.along+n*grip.off+z*grip.high};
    }
    bool take(const Walk& w,const Door& d,Event then,bool dragging,bool no);
    void step(float dt);
    void give();
    void end(bool stop);
    void drop(){if(leaf){give();held=false;end(true);}}
};
DoorHand hand;
Event given=Event::none;    // what a door did under the hand, for whoever asks next
Event work(Event e,const Door& d);
Hinge& hinge(const Door& d){return d.front()?player.front:d.is("stair")?player.stair:player.booth;}
float amount(const Door& d){return angle(d)/(d.degrees*rad);}

// False: no hand for it, do it now.
bool DoorHand::take(const Walk& w,const Door& d,Event then,bool dragging,bool no){
    if(leaf || !body::handFree)return false;
    V3 a,b;line(d,a,b);
    const V3 e=space::unit(b-a),who=V3{player.x,player.y,0}-V3{a.x,a.y,0},n{-e.y,e.x,0};
    const bool opens=amount(d)<.5f,from=space::dot(n*(d.degrees<0?-1.f:1.f),who)<0;
    const float was=side;
    leaf=&d;side=space::dot(n,who)<0?-1.f:1.f;
    grip=taken(d,from==opens,player.y<d.y);
    const V3 p=place().at;
    const float far=std::hypot(p.x-player.x,p.y-player.y),to=std::atan2(p.x-player.x,p.y-player.y);
    if(!(far>.12f && far<2 && std::abs(std::remainder(to-w.yaw,6.2831853f))<1.2f)){leaf=nullptr;side=was;return false;}
    act=then;gave=false;refused=no;t=0;held=dragging;shake=0;
    phase=dragging || far<.72f?reach:near;
    if((level=!dragging)){
        pitch=w.pitch;
        const V3 look=space::unit(p+V3{0,0,.18f}-V3{player.x,player.y,w.z});
        player.gaze={std::atan2(look.x,look.y),std::clamp(std::asin(look.z),-1.2f,1.2f),.35f,true};
    }
    ++times;
    return true;
}
// Once a picture, before the doors move.
void DoorHand::step(float dt){
    if(!leaf)return;
    if(!body::handFree){give();end(false);return;}      // the hand has something else to do
    t+=dt*std::min(1.5f,1+.08f*times);
    body::door.at=place();
    const V3 p=body::door.at.at;
    const float x=p.x-player.x,y=p.y-player.y,far=std::hypot(x,y);
    const bool pull=grip.clip==body::DoorWork::pull;
    auto scrub=[&](float frame){body::door.clip=grip.clip;body::door.frame=frame;};
    switch(phase){
    case near:{
        const float k=std::min(dt*2.6f,std::max(0.f,far-.58f))/std::max(far,.01f);
        settle(x*k,y*k);
        if(far<.66f || t>.6f){
            if(far>.95f){give();end(true);}
            else{phase=reach;t=0;}
        }
        break;
    }
    case reach:
        scrub(std::min(1.f,t/.27f)*34);
        if(t>.27f){phase=pull?turn:hold;t=0;if(!pull)give();}
        break;
    case turn:                                          // the knob, or taking the weight
        scrub(44+std::min(1.f,t/.13f)*30);
        if(t>.13f){phase=hold;t=0;give();}
        break;
    case hold:{
        scrub(pull?80:46);
        if(held){if(far>.95f)held=false;break;}
        if((refused || hinge(*leaf).goal<0) && amount(*leaf)<.02f){                 // it does not give: twice against it
            shake=t<.36f?.010f*std::abs(std::sin(t*16)):0;
            if(t>.36f){phase=away;t=0;}
        }else if(t>.42f || far>.86f || far<.24f){phase=away;t=0;}
        break;
    }
    case away:
        scrub(pull?122+34*std::min(1.f,t/.30f):106+32*std::min(1.f,t/.30f));
        if(t>.30f)end(true);
    }
}
void DoorHand::give(){
    if(gave)return;
    gave=true;
    if(act!=Event::none)given=work(act,*leaf);
}
void DoorHand::end(bool){
    body::door.clip=body::DoorWork::none;
    if(level && (!player.gaze.on || player.gaze.left<0))player.gaze={player.lastYaw,pitch,.5f,true};
    leaf=nullptr;held=level=false;shake=0;
}

// Somebody at p, going `way`, is held up by the post or the leaf of a door that
// stands open. The way round it and through, point by point, and which way "through"
// is. Nobody means to walk into a door. wide: they keep pushing, so a door a little
// further along the wall is meant as well. World.round.
struct Aside { std::vector<V3> points; V3 through; };
bool around(V3 p,V3 way,bool more,Aside& out){
    bool any=false;
    V3 goal,through;float least=0;
    for(const auto& r:theatre.halls)for(const auto& l:r.doors){
        if(amount(l)<=.35f || std::abs(l.z-p.z)>=1.2f)continue;
        const V3 a{l.x,l.y,0};V3 b{l.x+l.dx,l.y+l.dy,0};
        for(const auto& q:r.doors)              // its other half, if that is open too
            if(&q!=&l && amount(q)>.35f && std::strchr(l.name,'.') && !std::strncmp(q.name,l.name,std::strchr(l.name,'.')-l.name+1))b={q.x,q.y,0};
        const float wide=space::len(b-a);
        if(wide<=.5f)continue;
        const V3 d=(b-a)/wide,m=(a+b)*.5f-V3{p.x,p.y,0};
        const float off=std::abs(space::dot(m,d));
        V3 n{-d.y,d.x,0};
        float far=space::dot(m,n);
        if(std::abs(far)<.25f?space::dot(way,n)<0:far<0){n=-n;far=-far;}
        if(!(far<1.6f && off<wide/2+(more?1.10f:.45f) && space::dot(way,n)>.42f))continue;
        if(!any || off<least){any=true;goal=m+n*.45f;through=n;least=off;}
    }
    if(!any)return false;
    // The shortest way over a small net of places where one can stand.
    constexpr float e=.1f;
    constexpr int r=24,w=2*r+1;
    const V3 x{through.y,-through.x,0};
    const int gi=int(std::round(space::dot(goal,x)/e)),gj=int(std::round(space::dot(goal,through)/e));
    if(std::abs(gi)>r || std::abs(gj)>r)return false;
    static float cost[w*w];static int from[w*w];static bool done[w*w];static V3 at[w*w];
    std::fill_n(cost,w*w,1e9f);std::fill_n(from,w*w,-1);std::fill_n(done,w*w,false);std::fill_n(at,w*w,p);
    std::vector<int> open{r*w+r};
    cost[open[0]]=0;
    const int last=(gj+r)*w+gi+r;
    auto guess=[&](int k){return cost[k]+std::hypot(float(k%w-r-gi),float(k/w-r-gj));};
    while(!open.empty()){
        size_t o=0;float low=guess(open[0]);
        for(size_t i=1;i<open.size();i++)if(const float g=guess(open[i]);g<low){low=g;o=i;}
        const int k=open[o];
        open.erase(open.begin()+long(o));
        if(done[k])continue;
        done[k]=true;
        if(k==last)break;
        constexpr int ways[8][2]={{1,0},{-1,0},{0,1},{0,-1},{1,1},{1,-1},{-1,1},{-1,-1}};
        for(auto& v:ways){
            const int i=k%w+v[0],j=k/w+v[1],q=j*w+i;
            if(i<0 || j<0 || i>=w || j>=w || done[q])continue;
            const float c=cost[k]+(v[0] && v[1]?1.414f:1.f);
            if(!(c<cost[q] && c<38))continue;
            V3 s=p+x*(float(i-r)*e)+through*(float(j-r)*e);
            s.z=at[k].z;
            const Floor f=floorAt(s.x,s.y,s.z);
            float u=s.x,t=s.y;
            doorPush(u,t,s.z);
            if(f.clearance<radius || std::hypot(u-s.x,t-s.y)>=.004f){done[q]=true;continue;}
            s.z=f.z;at[q]=s;cost[q]=c;from[q]=k;open.push_back(q);
        }
    }
    if(!done[last] || from[last]<0)return false;
    out.points.clear();out.through=through;
    for(int k=last;from[k]>=0;k=from[k])out.points.push_back(at[k]);
    std::reverse(out.points.begin(),out.points.end());
    return true;
}
struct Round { Aside way; bool on=false; float held=0,tired=0; } around_;
