// Jules's own arms, played live as in Swift's Hands.swift: recorded movements of
// the bones, corrective shapes at every knuckle, flesh pressed by what is held,
// a thumb that goes to any place on the glass, two hands that pass a wheel round.
// Everything is reckoned in the axes of `space`: the car while driving, else the
// eye. So hands that lie still on a wheel cost nothing while the car moves.
struct Quat {
    float x=0,y=0,z=0,w=1;
    Quat operator*(Quat b) const {
        return {w*b.x+x*b.w+y*b.z-z*b.y,w*b.y-x*b.z+y*b.w+z*b.x,w*b.z+x*b.y-y*b.x+z*b.w,w*b.w-x*b.x-y*b.y-z*b.z};
    }
    Quat inverse() const {return {-x,-y,-z,w};}
    Quat unit() const {
        float k=1/std::sqrt(std::max(1e-12f,x*x+y*y+z*z+w*w));
        return {x*k,y*k,z*k,w*k};
    }
    float dot(Quat b) const {return x*b.x+y*b.y+z*b.z+w*b.w;}
    Vec apply(Vec v) const {
        Vec u{x,y,z},t=u.cross(v)*2;
        return v+t*w+u.cross(t);
    }
    Frame frame() const {return {apply({1,0,0}),apply({0,1,0}),apply({0,0,1})};}
};
Quat turned(const Frame& m){
    float t=m.x.x+m.y.y+m.z.z;
    if(t>0){
        float s=2*std::sqrt(t+1);
        return Quat{(m.y.z-m.z.y)/s,(m.z.x-m.x.z)/s,(m.x.y-m.y.x)/s,.25f*s}.unit();
    }
    if(m.x.x>m.y.y && m.x.x>m.z.z){
        float s=2*std::sqrt(1+m.x.x-m.y.y-m.z.z);
        return Quat{.25f*s,(m.y.x+m.x.y)/s,(m.z.x+m.x.z)/s,(m.y.z-m.z.y)/s}.unit();
    }
    if(m.y.y>m.z.z){
        float s=2*std::sqrt(1+m.y.y-m.x.x-m.z.z);
        return Quat{(m.y.x+m.x.y)/s,.25f*s,(m.z.y+m.y.z)/s,(m.z.x-m.x.z)/s}.unit();
    }
    float s=2*std::sqrt(1+m.z.z-m.x.x-m.y.y);
    return Quat{(m.z.x+m.x.z)/s,(m.z.y+m.y.z)/s,.25f*s,(m.x.y-m.y.x)/s}.unit();
}
Quat slerp(Quat a,Quat b,float k){
    float c=a.dot(b);
    if(c<0){b={-b.x,-b.y,-b.z,-b.w};c=-c;}
    float p=1-k,q=k;
    if(c<.9995f){
        float r=std::acos(std::min(1.f,c)),s=std::sin(r);
        p=std::sin((1-k)*r)/s;q=std::sin(k*r)/s;
    }
    return Quat{a.x*p+b.x*q,a.y*p+b.y*q,a.z*p+b.z*q,a.w*p+b.w*q}.unit();
}
Quat about(Vec v){ // a turn vector
    float a=std::sqrt(v.squared());
    if(a<1e-6f)return {};
    v=v*(std::sin(a*.5f)/a);
    return {v.x,v.y,v.z,std::cos(a*.5f)};
}
Frame bend(Vec axis,float degrees){return about(axis.unit()*(degrees*deg)).frame();}
Quat mirrored(Quat q){return {q.x,-q.y,-q.z,q.w};}
Vec lerp(Vec a,Vec b,float k){return a+(b-a)*k;}
Frame flipped(const Frame& m){return {{m.x.x,m.y.x,m.z.x},{m.x.y,m.y.y,m.z.y},{m.x.z,m.y.z,m.z.z}};} // the turn undone
Frame inverse(const Frame& m){Frame r=flipped(m);r.p=r.apply(m.p)*-1.f;return r;}
Frame between(const Frame& a,const Frame& b,float k){
    if(k>.999f)return b;
    auto plain=[](const Frame& m){return turned({m.x.unit(),m.y.unit(),m.z.unit()});};
    Frame m=slerp(plain(a),plain(b),k).frame();
    m.p=lerp(a.p,b.p,k);
    return m;
}
float glide(float a,float b,float x){return smooth((x-a)/(b-a));}
float halfFloat(std::uint16_t h){
    int e=h>>10&31,m=h&1023;
    float v=e?std::ldexp(float(m+1024),e-25):std::ldexp(float(m),-24);
    return h>>15?-v:v;
}

struct Arms {
    enum Clip { steer, phoneUp, phoneDown, phoneHold, wideUp, wideDown, wideHold, phoneTurn, phoneUnturn, cradleTap, windowDown, doorPush, handlePull, clips };
    enum { gPhone=0, gPick=9, gEar=1, gPress=10, gSide=11 };
#pragma pack(push,1)
    struct Point { Vec p; float sky; std::uint8_t bone[4],weight[4]; U32 ring[6]; std::uint8_t feel[4]; };
    struct Fix { std::uint8_t id[8]; std::uint16_t d[8][2][3]; };
    struct Drawn { U32 base; std::uint16_t uv[2]; std::uint16_t way[4]; };
    struct Coat { Vec p; std::int8_t n[3],kind; float u,v; std::uint8_t more[4]; };
#pragma pack(pop)
    static_assert(sizeof(Point)==52 && sizeof(Fix)==104 && sizeof(Drawn)==16 && sizeof(Coat)==28);
    struct Skin { Vec p; std::int16_t n[4]; std::int8_t t[4],b[4]; std::uint16_t uv[2]; std::uint8_t feel[4]; };
    static_assert(sizeof(Skin)==36);
    struct Movement { int first,count,hands,left,loop,a,b,zooms; float zoom,out; };
    struct Hold { Frame turn; Vec at; };
    // One hand at one moment, before it is anywhere.
    struct Hand {
        Vec eye,thing;
        Quat eyeTurn,thingTurn;
        float on=0,joint[22]{},grip[12]{},own=0,act=0;
        Vec slipTurn,slip;
    };
    struct Rim { float hold=0,at=0,free=1,longs=.3f,a=0,b=0; };
    struct Out { // what is drawn of one arm
        sg_buffer skin{},still{}; // moving, and the same picture kept
        std::vector<Hand> last;
        Frame fore,mid,upper,top;
        float lens=1;
        bool left=false,close=true;
    };

    std::vector<Point> points;
    struct Shape { U32 at; std::uint8_t id,big; Vec d; };
    std::vector<Shape> shapes;
    std::vector<std::array<float,4>> pressed;
    std::vector<Drawn> drawn;
    std::vector<std::array<float,41>> frames;
    std::vector<float> thumb[2];
    std::vector<Vec> posed,normal;
    std::vector<float> shade,bent;
    std::vector<Skin> stream;
    Vec joints[19],axes[19][3];
    int parent[19]{};
    float rest[5][5]{},half[27]{},full[27]{},across[3]{},tall[2][3]{};
    Hold holds[12];
    struct { Vec from,to; Quat turn; float zoom=1; } read;
    Movement moves[clips]{};
    sg_buffer faces{},coat{},coatFaces{};
    int skinCount=0,sleeveCount=0,shoulderCount=0;
    Out out[2];
    int count=0;

    // where, and what it is made for, all in the axes of `space`
    Frame space,place,body,thing;
    // what they are doing
    int playing=-1,next=-1;
    float time=0,speed=1;
    bool done=true,atWheel=false,onRim=false,jump=false;
    std::vector<Hand> from,poses,plain;
    float ease=1,easeTime=.18f,closer=0,near=0,zoom=1;
    bool touching=false;
    Vec touchAt; // z: 1 on the glass
    struct { Vec at; float hold=0; } thumbs[2];
    Rim rims[2];
    float wheelWas=0,wheelRate=0,wheelRest=0;
    struct { int clip=-1; float time=0,speed=1; Frame thing; bool back=false; float act=0; } lever;
    bool holding=false;
    Frame held;
    Frame door; // what they hold on to, in the world
    bool fore=false; // in the car, the hand with the phone lies in front of everything, as the phone does

    bool ready() const {return !points.empty();}
    void load(){
        if(ready())return;
        Reader f{readAsset("jules_hands.bin")};
        check(!std::memcmp(f.take(4),"JHD1",4),"Run tools/cook_hands.py");
        U32 n[9];
        for(auto& k:n)k=f.get<U32>();
        check(n[0] && n[0]<40000 && n[1]<60000 && n[2]%3==0 && n[2]<400000 && n[3]<20000 && n[4]==clips &&
              n[5]<200000 && n[6]<600000 && n[7]+n[8]==n[6]);
        std::memcpy(joints,f.take(sizeof joints),sizeof joints);
        std::memcpy(axes,f.take(sizeof axes),sizeof axes);
        std::memcpy(parent,f.take(sizeof parent),sizeof parent);
        std::memcpy(rest,f.take(sizeof rest),sizeof rest);
        std::memcpy(half,f.take(sizeof half),sizeof half);
        std::memcpy(full,f.take(sizeof full),sizeof full);
        for(int i=0;i<19;i++)check(parent[i]>=-1 && parent[i]<i);
        for(auto& h:holds){h.turn={f.get<Vec>(),f.get<Vec>(),f.get<Vec>()};h.at=f.get<Vec>();}
        std::memcpy(across,f.take(12),12);
        std::memcpy(tall,f.take(24),24);
        check(across[2]>=2 && tall[0][2]>=2 && tall[1][2]>=2 && across[2]*tall[0][2]==30 && across[2]*tall[1][2]==30);
        read.from=f.get<Vec>();read.to=f.get<Vec>();read.turn=f.get<Quat>();read.zoom=f.get<float>();
        for(auto& m:moves){
            m=f.get<Movement>();
            check(m.first>=0 && m.count>1 && (m.hands==1 || m.hands==2) && U32(m.first+m.count*m.hands)<=n[3] &&
                  m.a>=-1 && m.a<12 && m.b>=-1 && m.b<12);
        }
        f.read(points,n[0]);
        std::vector<Fix> fix;f.read(fix,n[0]);
        for(U32 i=0;i<n[0];i++){
            for(int k=0;k<4;k++)check(points[i].bone[k]<19);
            for(auto r:points[i].ring)check(r<n[0]);
            points[i].feel[2]=std::min<int>(points[i].feel[2],18);
            for(int k=0;k<8;k++)for(int big=0;big<2;big++){
                auto* d=fix[i].d[k][big];
                Vec v{halfFloat(d[0]),halfFloat(d[1]),halfFloat(d[2])};
                if(fix[i].id[k]<27 && v.squared()>1e-8f)shapes.push_back({i,fix[i].id[k],std::uint8_t(big),v*.001f});
            }
        }
        std::vector<std::array<std::uint16_t,4>> raw;f.read(raw,n[0]*12);
        pressed.resize(raw.size());
        for(size_t i=0;i<raw.size();i++)for(int k=0;k<4;k++)pressed[i][k]=halfFloat(raw[i][k])*(k<3?.001f:1.f);
        f.read(drawn,n[1]);
        for(auto& d:drawn)check(d.base<n[0]);
        std::vector<U32> ids;f.read(ids,n[2]);
        for(auto i:ids)check(i<n[1]);
        f.read(frames,n[3]);
        for(auto& t:thumb)f.read(t,2*30*28);
        std::vector<Coat> cloth;f.read(cloth,n[5]);
        std::vector<U32> cut;f.read(cut,n[6]);
        for(auto i:cut)check(i<n[5]);
        f.end();
        posed.resize(n[0]);normal.resize(n[0]);shade.resize(n[0]);bent.resize(n[0]);
        stream.resize(n[1]);
        for(size_t i=0;i<stream.size();i++)std::memcpy(stream[i].uv,drawn[i].uv,4);
        sg_buffer_desc b{};
        b.usage.index_buffer=true;b.data={ids.data(),ids.size()*4};faces=sg_make_buffer(b);
        b.data={cut.data(),cut.size()*4};coatFaces=sg_make_buffer(b);
        b={};b.data={cloth.data(),cloth.size()*sizeof(Coat)};coat=sg_make_buffer(b);
        for(auto& o:out){b={};b.size=stream.size()*sizeof(Skin);b.usage.write_transient=true;o.skin=sg_make_buffer(b);}
        skinCount=int(n[2]);sleeveCount=int(n[7]);shoulderCount=int(n[8]);
        for(auto q:{faces,coat,coatFaces,out[0].skin,out[1].skin})
            check(sg_query_buffer_state(q)==SG_RESOURCESTATE_VALID,"Arms allocation failed");
    }
    void release(){
        for(auto q:{faces,coat,coatFaces,out[0].skin,out[1].skin,out[0].still,out[1].still})if(q.id)sg_destroy_buffer(q);
    }

    // ---- movements
    void play(int clip,int then,float rate=1,float t=.18f){
        bool any=false;
        for(auto& p:poses)any|=p.on<.9f;
        if(!any)jump=true; // nothing before the eyes yet: the lens may change unseen
        from=plain;ease=from.empty()?1:0;
        easeTime=atWheel?std::max(.36f,t):std::max(.001f,t);
        playing=clip;next=then;time=0;speed=rate;done=false;atWheel=false;
    }
    // One moment of a movement, for whoever knows how far it has got: a door.
    void scrub(int clip,float frame){
        if(playing!=clip){from=plain;ease=from.empty()?1:0;easeTime=.25f;}
        playing=clip;next=-1;speed=0;time=std::clamp(frame,0.f,float(moves[clip].count-1))/60;done=false;atWheel=false;
    }
    bool atDoor() const {return playing==doorPush || playing==handlePull;}
    void stop(){
        playing=next=-1;poses.clear();plain.clear();from.clear();holding=false;lever.clip=-1;
        zoom=1;near=0;onRim=atWheel=false;done=true;count=0;
    }
    bool busy() const {return playing>=0 && !atWheel && !(done && next<0);}
    std::vector<Hand> sample(int clip,float t) const {
        const auto& c=moves[clip];
        float x=std::max(0.f,t*60);
        int i=c.loop?int(x)%c.count:std::min(int(x),c.count-1),j=c.loop?(i+1)%c.count:std::min(i+1,c.count-1);
        float k=x-std::floor(x);
        std::vector<Hand> r(c.hands);
        for(int h=0;h<c.hands;h++){
            const auto& a=frames[c.first+h*c.count+i];const auto& b=frames[c.first+h*c.count+j];
            auto v=[&](int o){return a[o]+(b[o]-a[o])*k;};
            auto q=[&](int o){
                Quat p{a[o],a[o+1],a[o+2],a[o+3]},r{b[o],b[o+1],b[o+2],b[o+3]};
                if(p.dot(p)<.1f)return Quat{};
                float s=p.dot(r)<0?-k:k;
                return Quat{p.x*(1-k)+r.x*s,p.y*(1-k)+r.y*s,p.z*(1-k)+r.z*s,p.w*(1-k)+r.w*s}.unit();
            };
            auto& p=r[h];
            p.eye={v(0),v(1),v(2)};p.eyeTurn=q(3);p.thing={v(7),v(8),v(9)};p.thingTurn=q(10);p.on=v(14);
            for(int m=0;m<22;m++)p.joint[m]=v(15+m);
            if(c.a>=0)p.grip[c.a]+=std::max(0.f,v(37));
            if(c.b>=0)p.grip[c.b]+=std::max(0.f,v(38));
            p.own=v(39);p.act=v(40);
        }
        return r;
    }
    static Hand mix(const Hand& a,const Hand& b,float k){
        Hand o=b;
        o.eye=lerp(a.eye,b.eye,k);o.eyeTurn=slerp(a.eyeTurn,b.eyeTurn,k);o.on=a.on+(b.on-a.on)*k;
        if(a.on>.01f){o.thing=lerp(a.thing,b.thing,k);o.thingTurn=slerp(a.thingTurn,b.thingTurn,k);}
        for(int i=0;i<22;i++)o.joint[i]=a.joint[i]+(b.joint[i]-a.joint[i])*k;
        for(int i=0;i<12;i++)o.grip[i]=a.grip[i]+(b.grip[i]-a.grip[i])*k;
        o.slipTurn=lerp(a.slipTurn,b.slipTurn,k);o.slip=lerp(a.slip,b.slip,k);
        return o;
    }
    // Moves the thumb to `at` with weight k. The phone stays; the hand moves on it.
    void press(Hand& p,Vec at,float k,bool wide) const {
        if(k<=.002f)return;
        const auto& table=thumb[wide];const auto& ys=tall[wide];const auto& h=holds[wide?gSide:gPhone];
        int nx=int(across[2]),ny=int(ys[2]);
        float x=std::clamp(((at.x-.5f)*64.3f-across[0])/(across[1]-across[0])*(nx-1),0.f,nx-.35f); // to the far edge, and a little past the last place measured
        float y=std::clamp(((at.y-.5f)*139.6f-ys[0])/(ys[1]-ys[0])*(ny-1),0.f,ny-1.001f);
        int i=std::min(int(x),nx-2),j=int(y);
        x-=i;y-=j;
        float r[28];
        for(int c=0;c<28;c++){
            auto g=[&](int up,int a,int b){return table[((up*ny+b)*nx+a)*28+c];};
            auto f=[&](int up){return (g(up,i,j)*(1-x)+g(up,i+1,j)*x)*(1-y)+(g(up,i,j+1)*(1-x)+g(up,i+1,j+1)*x)*y;};
            r[c]=f(1)+(f(0)-f(1))*(1-at.z);
        }
        for(int c=0;c<22;c++)p.joint[c]+=(r[c]-p.joint[c])*k;
        p.slipTurn=Vec{r[22],r[23],r[24]}*k;p.slip=Vec{r[25],r[26],r[27]}*k;
        Quat old=p.eyeTurn;
        p.eyeTurn=old*about(p.slipTurn).inverse();
        p.eye=p.eye+(old.apply(h.at)-p.eyeTurn.apply(h.at+p.slip))*.001f;
        p.grip[gPress]=glide(.75f,1,at.z)*k;
        p.eye.y+=.0011f*glide(.8f,1,at.z)*k; // the phone gives a little under it
    }
    // ---- on a steering wheel
    void take(float w){
        wheelWas=w;wheelRate=0;
        float home=std::clamp(w,-70.f,70.f);
        for(auto& r:rims){r={};r.hold=w-home;}
    }
    std::vector<Hand> rim(float w,float dt,bool both){
        if(dt>0)wheelRate+=((w-wheelWas)/dt-wheelRate)*std::min(1.f,dt*14);
        wheelWas=w;
        wheelRest=std::abs(wheelRate)<12?wheelRest+dt:0;
        // Seen from the right hand's side: it goes down with +, over the top with -.
        auto side=[](int i){return i?-1.f:1.f;};
        auto off=[&](int i){return (w-rims[i].hold)*side(i);};
        for(int i=0;i<2;i++)if(rims[i].free<1){
            rims[i].free=std::min(1.f,rims[i].free+dt/rims[i].longs);
            if(rims[i].free>=1)rims[i].hold=w-rims[i].b*side(i);
        }
        float longs=wheelRest>.7f?.46f:std::clamp(.36f-std::abs(wheelRate)*.0003f,.19f,.36f);
        if(lever.clip<0 && rims[0].free>=1 && rims[1].free>=1){
            int best=-1;float most=0,goal=0;
            for(int i=both?0:1;i<2;i++){
                float d=off(i),rate=wheelRate*side(i);
                float other=both?std::min(off(1-i),std::clamp(off(1-i)-rate*longs,-78.f,112.f)):200;
                auto clear=[&](float t){return std::max(t,-(other+54));}; // no nearer to the other than a hand is wide
                float much=0,to=0;
                if(rate>0 && d>82){much=d-62;to=clear(-42);}
                else if(rate<0 && d<-52){much=-51-d;to=44;}
                else if(wheelRest>.7f && std::abs(d)>(std::abs(w)<14?16:62)){much=.5f;to=clear(0);}
                if(much>most && std::abs(to-d)>14){most=much;best=i;goal=to;}
            }
            if(best>=0){auto& r=rims[best];r.free=0;r.a=off(best);r.b=goal;r.longs=longs;}
        }
        std::vector<Hand> p;
        for(int i=0;i<2;i++){
            auto& g=rims[i];
            float d=g.free<1?g.a+(g.b-g.a)*smooth(g.free):off(i),slide=0;
            constexpr float lo=-78,hi=112;
            // Too quick for hands: the rim runs through a loose one.
            if(g.free>=1 && (d<lo || d>hi)){float k=std::clamp(d,lo,hi);g.hold+=(d-k)*side(i);d=k;slide=1;}
            if(g.free<1 && both){
                float bar=-(std::clamp(off(1-i),lo,hi)+50);
                float before=d;
                d=std::max(d,bar);
                g.b=std::max(g.b,before<g.b?g.b:std::min(d,bar));
            }
            g.at=d;
            Hand q=sample(steer,(std::clamp(d*side(i),-120.f,120.f)+120)/60)[i];
            float open=std::max(g.free<1?glide(0,.22f,g.free)*(1-glide(.76f,1,g.free)):0.f,slide*.22f);
            if(open>0){
                float round=(122-d)*deg-pi/2,up=g.free<1?std::sin(sat((g.free-.08f)/.84f)*pi):0;
                q.thing=q.thing+Vec{std::cos(round)*.030f,std::sin(round)*.030f,.046f}*up;
                const float loose[]={.42f,.62f,.5f};
                for(int f=0;f<4;f++)for(int k=0;k<3;k++)q.joint[f*4+k]*=1-loose[k]*open;
                q.joint[17]+=16*open;q.joint[19]*=1-.5f*open;
                for(auto& v:q.grip)v*=1-open;
            }
            p.push_back(q);
        }
        return p;
    }
    // The same moment, said from the eye instead of from the thing.
    Hand seen(const Hand& p,const Frame& t,bool left) const {
        if(p.on<=0)return p;
        Frame m=inverse(place)*t;
        Vec s{left?-1.f:1.f,1,1};
        auto mul=[](Vec a,Vec b){return Vec{a.x*b.x,a.y*b.y,a.z*b.z};};
        Vec at=mul(m.point(mul(p.thing,s)),s);
        Quat r=turned(m)*(left?mirrored(p.thingTurn):p.thingTurn);
        Hand o=p;
        o.eye=lerp(p.eye,at,p.on);
        o.eyeTurn=slerp(p.eyeTurn,left?mirrored(r):r,p.on);
        o.on=0;
        return o;
    }
    static Frame seat(){return {{-1,0,0},{0,-1,0},{0,0,1},{.36f,.18f,1.18f}};}
    static Frame column(){return {{-1,0,0},{0,-.40674f,.91355f},{0,.91355f,.40674f},{.36f,-.262f,.878f}};}
    static Frame winder(){return {{0,-1,0},{0,0,1},{-1,0,0},{.7977f,-.288f,.565f}};}
    // Both hands at the wheel. radians: positive to the right.
    void drive(const Frame& car,float radians,float dt){
        space=car;place=body=seat();thing=column();touching=false;
        float w=radians/deg;
        if(!atWheel){
            from=poses;ease=from.empty()?1:0;easeTime=from.size()==1?.45f:.3f;
            if(poses.size()<2 || !onRim)take(w);else{rims[0]={};rims[0].hold=w;}
            atWheel=true;playing=steer;next=-1;done=false;
        }
        auto p=rim(w,dt,true);
        onRim=true;
        if(lever.clip>=0){
            lever.time+=dt*lever.speed;
            const auto& c=moves[lever.clip];
            float longs=(c.count-1)/60.f,k=glide(0,.30f,lever.time)*(1-glide(longs-.34f,longs,lever.time));
            int i=c.left?1:0;
            auto q=seen(sample(lever.clip,lever.back?longs-lever.time:lever.time)[0],lever.thing,i==1);
            p[i]=mix(seen(p[i],thing,i==1),q,k);
            lever.act=q.act;
            if(lever.time>=longs){lever.clip=-1;rims[i].hold=w;}
        }
        if(ease<1 && !from.empty()){
            ease=std::min(1.f,ease+dt/easeTime);
            for(size_t i=0;i<p.size() && i<from.size();i++)p[i]=mix(from[i],p[i],smooth(ease));
        }
        poses=plain=p;near=0;
        zoom+=(1-zoom)*(1-std::exp(-dt*6));
        settle(steer);
    }
    // One hand leaves the wheel, does this at `at` in the car, and comes back.
    bool reach(int clip,const Frame& at,float rate=1,bool back=false){
        if(!atWheel || lever.clip>=0)return false;
        lever.clip=clip;lever.time=0;lever.speed=rate;lever.thing=at;lever.back=back;lever.act=0;
        return true;
    }
    // Before the eye: `eye` is where the hand is shown from. car: null on foot.
    void show(const Frame& eye,const Frame* car,float radians,float dt){
        space=eye;place={};
        Frame back=inverse(eye);
        if(car){body=back*(*car*seat());thing=back*(*car*column());}
        else{
            Vec right=Vec{eye.x.x,eye.x.y,0}.unit(),up{0,0,1};
            Frame stand{right,up.cross(right),up,eye.p};
            body=back*stand;
        }
        if(atDoor())thing=back*door;
        time+=dt*speed;
        float end=(moves[playing].count-1)/60.f;
        if(!moves[playing].loop && speed>0 && time>=end){
            if(next>=0){playing=next;next=-1;time-=end;from=plain;ease=0;easeTime=.12f;}
            else{time=end;done=true;}
        }
        const auto& clip=moves[playing];
        auto p=sample(playing,time);
        if(ease<1 && !from.empty()){
            ease=std::min(1.f,ease+dt/easeTime);
            for(size_t i=0;i<p.size() && i<from.size();i++)p[i]=mix(from[i],p[i],smooth(ease));
        }
        plain=p;
        // The thumb goes its own way over the glass, quick at first and soft at the end.
        bool wide=p.size()==2 && p[0].grip[gSide]>.5f,holds_=p[0].own>.99f && (wide || p[0].grip[gPhone]>.5f);
        for(int i=0;i<2;i++){
            auto& t=thumbs[i];
            // Sideways, the thumb whose half it is; to the left hand the phone lies the other way up.
            bool mine=touching && holds_ && (wide?(touchAt.y<.5f)==(i==0):i==0);
            t.hold+=((mine?1.f:0.f)-t.hold)*std::min(1.f,dt*14);
            if(mine){
                if(t.hold<.2f && wide)t.at={.28f,.05f,0};
                float k=1-std::exp(-dt*19);
                t.at.x+=(touchAt.x-t.at.x)*k;
                t.at.y+=((wide && i?1-touchAt.y:touchAt.y)-t.at.y)*k;
                t.at.z+=(touchAt.z-t.at.z)*(1-std::exp(-dt*34));
            }
            if(size_t(i)<p.size() && (!i || wide))press(p[i],t.at,t.hold,wide);
        }
        // closer to the eye
        near+=(closer-near)*(1-std::exp(-dt*7));
        if(std::abs(closer-near)<.0005f)near=closer;
        float goal=clip.zooms?clip.zoom:1;
        Hand f=p[0];
        float share=f.grip[gPhone]/std::max(.001f,f.grip[gPhone]+f.grip[gSide]+f.grip[gEar]+f.grip[gPick]);
        float over=clip.b!=gSide?smooth(share):clip.loop?0:clip.zooms && clip.zoom==1?glide(.42f,1,time):
            f.grip[gPhone]>.001f || time<.4f?1-glide(0,.4f,time):0; // turned over: spread along the turn
        float any=0;
        for(float g:f.grip)any=std::max(any,g);
        float k=near*f.own*(any>.001f?over:0);
        if(k>.0005f){
            Quat D=slerp({},read.turn,k);
            p[0].eye=lerp(read.from,read.to,k)+D.apply(f.eye-read.from);p[0].eyeTurn=D*f.eyeTurn;
            if(!clip.zooms)goal=1+(read.zoom-1)*k;
            if(p.size()>1 && clip.b==gSide){
                auto m=[](Vec v){return Vec{-v.x,v.y,v.z};};
                Hand g=p[1];
                p[1].eye=m(lerp(read.from,read.to,k))+mirrored(D).apply(g.eye-m(read.from));p[1].eyeTurn=mirrored(D)*g.eyeTurn;
            }
        }
        if(clip.zooms && clip.zoom==1)goal=1+(read.zoom-1)*near; // on its way back to the upright hold
        zoom+=(goal-zoom)*(1-std::exp(-dt*6));
        if(jump || std::abs(goal-zoom)<.001f){zoom=goal;jump=false;}
        if(car && p.size()==1){
            float w=radians/deg;
            if(!onRim)take(w);
            Hand l=rim(w,dt,false)[1];
            if(ease<1 && from.size()>1)l=mix(from[1],l,smooth(ease));
            p.push_back(l);plain.push_back(l);onRim=true;
        }else onRim=false;
        poses=p;
        settle(playing);
    }

    // ---- bones
    void settle(int clip){
        const auto& c=moves[clip];
        count=int(poses.size());holding=false;
        const Quat turnP=turned(place),turnT=turned(thing);
        const Vec X{1,0,0},Y{0,1,0};
        for(int i=0;i<count;i++){
            const Hand& p=poses[i];
            bool left=i==1 || (count==1 && c.left);
            float flip=left?-1.f:1.f;
            auto side=[&](Vec v){return Vec{v.x*flip,v.y,v.z};};
            Quat qe=turnP*(left?mirrored(p.eyeTurn):p.eyeTurn),qt=turnT*(left?mirrored(p.thingTurn):p.thingTurn);
            Frame H=slerp(qe,qt,p.on).frame();
            Vec at=lerp(place.point(side(p.eye)),thing.point(side(p.thing)),p.on);
            // every joint's own turn
            Frame T[19];
            float ang[27]{};
            const float* j=p.joint;
            for(int d=1;d<5;d++){
                int b=4+3*d,o=(d-1)*4;
                const float* r=rest[d];
                T[b]=bend(X,j[o])*bend(Y,j[o+3])*flipped(bend(X,r[0])*bend(Y,r[3]));
                T[b+1]=bend(axes[b+1][0],j[o+1]-r[1]);T[b+2]=bend(axes[b+2][0],j[o+2]-r[2]);
                for(int k=0;k<3;k++)ang[b+k]=j[o+k];
            }
            T[4]=bend(axes[4][0],j[16])*bend(axes[4][1],j[17])*bend(axes[4][2],j[18]);
            T[5]=bend(axes[5][0],j[19]-rest[0][3]);T[6]=bend(axes[6][0],j[20]-rest[0][4]);
            ang[5]=j[19];ang[6]=j[20];
            for(int k=0;k<3;k++){ang[21+k*2]=std::max(0.f,j[16+k]);ang[22+k*2]=std::max(0.f,-j[16+k]);}
            T[3]=bend(X,j[21]);T[2]=bend(X,j[21]*.45f);
            // the arm: shoulder, elbow, wrist
            constexpr float upperArm=.29f,foreArm=.255f;
            Vec right=body.x,ahead=body.y,up=body.z;
            Vec s=body.p+right*(.19f*flip)-ahead*.11f-up*.27f,w=at-s;
            s=s+w.unit()*std::clamp(std::sqrt(w.squared())-(upperArm+foreArm)*.93f,0.f,.12f); // the shoulder comes along
            w=at-s;
            float far=std::max(.05f,std::sqrt(w.squared())),reach=std::min(far,(upperArm+foreArm)*.995f);
            w=w*(1/far);
            float x=(upperArm*upperArm-foreArm*foreArm+reach*reach)/(2*reach),y=std::sqrt(std::max(0.f,upperArm*upperArm-x*x));
            Vec pole=up*-1.f+right*(flip*c.out)-ahead*.85f;
            pole=(pole-w*w.dot(pole)).unit();
            Vec elbow=at-w*(reach-x)+pole*y;
            // in the hand's own space (the left one's is mirrored)
            Vec a=axes[0][2],b=side(flipped(H).apply((at-elbow).unit())),turn=a.cross(b);
            float n=std::sqrt(turn.squared()),bow=std::min(std::atan2(n,a.dot(b))/deg,62.f);
            Frame R0=n>1e-5f?bend(turn,bow):Frame{};
            T[1]=flipped(R0);
            float flex=std::atan2(T[1].y.z,T[1].z.z)/deg;
            ang[19]=std::max(0.f,flex);ang[20]=std::max(0.f,-flex);
            // bones, from the arm outwards (millimetres)
            Frame M[19];
            for(int q=0;q<19;q++){
                if(parent[q]<0){M[q]=R0;M[q].p=joints[1]-R0.apply(joints[1]);continue;}
                const Frame& m=M[parent[q]];
                Frame r=m*T[q];
                r.p=m.point(joints[q])-r.apply(joints[q]);
                M[q]=r;
            }
            Frame bone[19];
            for(int q=0;q<19;q++){
                auto put=[&](Vec v){return H.apply(side(v));};
                bone[q]={put(M[q].x),put(M[q].y),put(M[q].z),at+put(M[q].p)*.001f};
            }
            float shape[27][3]{};
            for(int q=0;q<27;q++)if(full[q]>0){
                float h=half[q],hi=std::clamp((ang[q]-h)/(full[q]-h),0.f,1.15f);
                shape[q][0]=ang[q]<=h?std::max(0.f,ang[q]/h):1-hi;shape[q][1]=hi;
                shape[q][2]=q<19?sat(ang[q]/75):0;
            }
            auto& o=out[i];
            o.left=left;
            o.close=p.on<.02f;
            o.lens=1+(zoom-1)*(1-p.on);
            o.fore=bone[0];
            // the upper arm: from where the elbow really came to lie, up to the shoulder
            Vec down=bone[0].apply(a).unit(),joint=at-down*foreArm,lift=(joint-s).unit();
            Quat fold;
            if(down.dot(lift)>-.999f){Vec q=down.cross(lift);fold=Quat{q.x,q.y,q.z,1+down.dot(lift)}.unit();}
            Frame whole=fold.frame(),less=slerp({},fold,.5f).frame();
            whole.p=joint-whole.apply(joint);less.p=joint-less.apply(joint);
            o.mid=less*bone[0];o.upper=whole*bone[0];
            o.top={right*flip,ahead,up,s};
            flesh(o,p,bone,shape,flip);
            if(i || p.own<=.001f)continue;
            // The phone goes with the hand; between two grips it slides from one to the other.
            Quat q0{0,0,0,0};Vec v0;float sum=0;
            for(int g:{int(gPhone),int(gEar),int(gPick),int(gSide)})if(p.grip[g]>.001f){
                bool mine=g==gPhone || g==gSide;
                Quat q=turned(holds[g].turn);
                if(mine)q=about(p.slipTurn)*q;
                float m=q0.dot(q)<0?-p.grip[g]:p.grip[g];
                q0={q0.x+q.x*m,q0.y+q.y*m,q0.z+q.z*m,q0.w+q.w*m};
                v0=v0+(mine?holds[g].at+p.slip:holds[g].at)*p.grip[g];sum+=p.grip[g];
            }
            if(sum<.02f){
                if(c.a!=gPhone)continue;
                q0=turned(holds[gPhone].turn);v0=holds[gPhone].at;sum=1;
            }
            held=H*q0.unit().frame();
            held.p=at+H.apply(v0*(1/sum))*.001f;
            holding=true;
        }
    }
    static std::int8_t tiny(float x){return std::int8_t(std::lround(std::clamp(x,-1.f,1.f)*127));}
    void flesh(Out& o,const Hand& pose,const Frame* bone,const float (*shape)[3],float flip){
        // Hands at rest on the wheel are the same picture again. What is streamed
        // lasts one picture, so that one is kept in a buffer of its own.
        bool keep=false;
        if(o.last.size()==1 && atWheel){
            const Hand& a=o.last[0];
            float d=(a.eye-pose.eye).squared()+(a.thing-pose.thing).squared()+std::abs(a.on-pose.on);
            d+=1-std::abs(a.thingTurn.dot(pose.thingTurn))+1-std::abs(a.eyeTurn.dot(pose.eyeTurn));
            for(int i=0;i<22;i++)d+=std::abs(a.joint[i]-pose.joint[i])*1e-3f;
            for(int i=0;i<12;i++)d+=std::abs(a.grip[i]-pose.grip[i])*1e-2f;
            if(d<1e-7f){
                if(o.still.id)return;
                keep=true;
            }
        }
        if(o.still.id){sg_destroy_buffer(o.still);o.still={};}
        o.last.clear();
        if(atWheel)o.last.push_back(pose);
        const size_t n=points.size();
        for(size_t i=0;i<n;i++){posed[i]=points[i].p;shade[i]=points[i].sky;}
        for(const auto& f:shapes){
            float k=shape[f.id][f.big];
            if(k!=0)posed[f.at]=posed[f.at]+f.d*k;
        }
        for(int g=0;g<12;g++)if(pose.grip[g]>.01f){
            const auto* d=&pressed[g*n];
            float k=pose.grip[g];
            for(size_t i=0;i<n;i++){
                posed[i]=posed[i]+Vec{d[i][0],d[i][1],d[i][2]}*k;
                shade[i]+=(d[i][3]-points[i].sky)*k;
            }
        }
        for(size_t i=0;i<n;i++){
            const auto& a=points[i];
            Vec q;float fold=0;
            for(int k=0;k<4;k++)if(a.weight[k]){
                float w=a.weight[k]/255.f;
                q=q+bone[a.bone[k]].point(posed[i])*w;
                fold+=w*shape[a.bone[k]][2];
            }
            float close=a.feel[3]/255.f;
            normal[i]=q; // written over below, once all are placed
            bent[i]=fold+(shape[a.feel[2]][2]-fold)*close;
        }
        posed.swap(normal);
        for(size_t i=0;i<n;i++){
            Vec p=posed[i],a=posed[points[i].ring[0]]-p,first=a,sum;
            for(int k=1;k<=6;k++){
                Vec b=k==6?first:posed[points[i].ring[k]]-p;
                sum=sum+a.cross(b);a=b;
            }
            normal[i]=sum.unit()*flip;
        }
        for(size_t i=0;i<drawn.size();i++){
            const auto& d=drawn[i];const auto& a=points[d.base];
            auto& v=stream[i];
            Vec e=posed[a.ring[0]]-posed[d.base],f=posed[a.ring[1]]-posed[d.base],m=normal[d.base];
            Vec t=(e*halfFloat(d.way[0])+f*halfFloat(d.way[1])).unit(),b=(e*halfFloat(d.way[2])+f*halfFloat(d.way[3])).unit();
            v.p=posed[d.base];
            v.n[0]=std::int16_t(m.x*32767);v.n[1]=std::int16_t(m.y*32767);v.n[2]=std::int16_t(m.z*32767);v.n[3]=0;
            v.t[0]=tiny(t.x);v.t[1]=tiny(t.y);v.t[2]=tiny(t.z);v.t[3]=0;
            v.b[0]=tiny(b.x);v.b[1]=tiny(b.y);v.b[2]=tiny(b.z);v.b[3]=0;
            v.feel[0]=a.feel[0];v.feel[1]=std::uint8_t(a.feel[1]);
            v.feel[2]=std::uint8_t(sat(shade[d.base])*255);v.feel[3]=std::uint8_t(sat(bent[d.base])*255);
        }
        if(keep){
            sg_buffer_desc b{};b.data={stream.data(),stream.size()*sizeof(Skin)};
            o.still=sg_make_buffer(b);
            check(sg_query_buffer_state(o.still)==SG_RESOURCESTATE_VALID);
            return;
        }
        sg_write_buffer_desc write{};
        write.src.data={stream.data(),stream.size()*sizeof(Skin)};
        write.dst.buffer=o.skin;
        sg_write_buffer_transient(write);
    }
    Vec middle() const { // of the hands, in the axes of `space`
        Vec m;
        for(int i=0;i<count;i++)m=m+out[i].fore.point({0,0,.08f});
        return m*(1.f/std::max(1,count));
    }
};
