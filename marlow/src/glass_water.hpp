#pragma once

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <vector>

// The world renderer never steps the drops while drawing a second view.
// This part of the simulation lives entirely in millimetres on each pane.
namespace glass::water {
constexpr float pi=3.14159265359f;
struct P {
    float x=0,y=0;
    P operator+(P p) const {return {x+p.x,y+p.y};}
    P operator-(P p) const {return {x-p.x,y-p.y};}
    P operator*(float k) const {return {x*k,y*k};}
    float dot(P p) const {return x*p.x+y*p.y;}
    float length() const {return std::sqrt(dot(*this));}
    P across() const {return {-y,x};}
};
struct V {
    float x=0,y=0,z=0;
    V operator+(V p) const {return {x+p.x,y+p.y,z+p.z};}
    V operator-(V p) const {return {x-p.x,y-p.y,z-p.z};}
    V operator*(float k) const {return {x*k,y*k,z*k};}
    V cross(V a) const {return {y*a.z-z*a.y,z*a.x-x*a.z,x*a.y-y*a.x};}
    float dot(V a) const {return x*a.x+y*a.y+z*a.z;}
};
inline float cube(float r){return r*r*r;}
inline float sat(float a){return std::clamp(a,0.f,1.f);}
inline float smooth(float a,float b,float x){
    float t=sat((x-a)/(b-a));
    return t*t*(3-2*t);
}
struct Dice {
    std::uint64_t state;
    float unit(){
        state^=state<<13;state^=state>>7;state^=state<<17;
        return float(state>>40)*(1.f/16777216.f);
    }
};

// Anchors, axes and end points of the Halden's two rubber strips, in the
// exported model frame. The rotation is identical to joints 8 and 9.
struct Line { P heel,tip; };
inline Line rotor(int which,float stroke) {
    struct Rest {V pivot,axis,heel,tip;};
    static constexpr Rest strips[2]={
        {{.52f,-.703691f,.931572f},{.174779f,-.740422f,.649020f},
         {.507856f,-.660602f,.966298f},{.044266f,-.704962f,.986298f}},
        {{-.06f,-.750670f,.953195f},{-.003401f,-.761156f,.648560f},
         {-.063961f,-.705024f,.985931f},{-.527575f,-.656218f,.965387f}}
    };
    const auto& b=strips[which];
    const float sn=std::sin(-stroke*.5f*pi),cs=std::cos(-stroke*.5f*pi);
    auto rotate=[&](V end)->P {
        V d=end-b.pivot;
        V p=b.pivot+d*cs+b.axis.cross(d)*sn+b.axis*((1-cs)*b.axis.dot(d));
        return {740+1000*p.x,730.54f*p.y+682.87f*p.z-120};
    };
    return {rotate(b.heel),rotate(b.tip)};
}
struct Bead {
    P at,go;
    float r,seed,age,tail=0,spill=0;
    bool moving=false,dead=false;
};
// Where a run has gone by, or the rubber, a film stays that thins and breaks up
// into beads. loss: how much it had lost at the last picture, and now.
struct Trail {P from,to; float width,was,loss;};
struct Sweep {Line then,now; float was,loss,worn1,worn2; int blade,angle; bool back;};
// What is too small to be a drop of its own is painted on a sheet that stays
// from one picture to the next: spray lands on it, and whatever runs or wipes
// past takes it off again.
enum class Fine {bead,run};
struct Touch {P a,b; float r; Fine kind;};
struct Blade {
    static constexpr int count=40;
    Line line{};
    std::array<float,count> water{};
    std::array<float,32> elapsed{};
    float side=1,rate=0,worn1=0,worn2=0;
    bool moving=false;
    static float width(float volume,float step){
        return std::min(40.f,4.4f*std::sqrt(std::max(0.f,volume/step)));
    }
};

struct Pane {
    static constexpr float cell=12,solid=.68f;
    static constexpr std::size_t maxFine=1500;
    void touch(const Touch& t){if(fine.size()<maxFine)fine.push_back(t);}
    P size{},origin{};
    V u{},v{},n{};
    Dice dice{1};
    int columns=0,rows=0;
    std::size_t limit=0;
    std::vector<int> head,next;
    std::vector<Bead> rain,spill;
    std::vector<Trail> trails;
    std::vector<Sweep> wipes;
    std::vector<Touch> fine;
    std::array<Blade,2> blades{};
    std::array<float,4096> grip{};
    float debt=0,spray=0,owed=0;
    bool front=false,wraps=false;
    float unit(){return dice.unit();}
    bool on(P p) const {
        return p.x>0 && p.y>0 && p.x<size.x && p.y<size.y;
    }
    P project(V a) const {return {a.dot(u),a.dot(v)};}

    void init(int index,bool mobile) {
        // Front, rear and both pairs of side windows, all in one 3760x1152
        // logical sheet. The mullions and frame mask out unused areas. The
        // last is an endless piece of wet glass for everybody else's.
        front=index==0;wraps=index==4;
        if(front) {
            size={1480,620};origin={60,20};u={1,0,0};v={0,.73054f,.68287f};n={0,-.68287f,.73054f};
        } else if(index==1) {
            size={1440,540};origin={1680,60};u={-1,0,0};v={0,-.64845f,.76126f};n={0,.76126f,.64845f};
        } else if(wraps) {
            size={600,600};origin={3224,16};u={1,0,0};v={0,0,1};n={0,-1,0};
        } else {
            float side=index==2?1.f:-1.f;
            size={1580,440};origin={index==2?10.f:1610.f,684};
            u={0,1,0};v={-.352f*side,0,.936f};n={.936f*side,0,.352f};
        }
        (void)mobile;
        limit=front?6500:wraps?1300:2200;
        next.resize(limit);
        columns=int(std::ceil(size.x/cell));rows=int(std::ceil(size.y/cell));
        head.resize(columns*rows);
        rain.reserve(limit);spill.reserve(128);trails.reserve(700);fine.reserve(maxFine);
        dice.state=std::uint64_t(index+3)*0x2545F4914F6CDD1DULL|1;
        for(auto& a:grip)a=.65f+1.35f*unit()*unit();
        for(int k=0;k<2;++k){
            Blade& b=blades[k];b.elapsed.fill(6);b.line=rotor(k,0);
            b.worn1=(.30f+.20f*unit())*465;b.worn2=(.70f+.16f*unit())*465;
        }
    }
    void link(int i) {
        const auto& p=rain[i].at;
        int slot=std::clamp(int(p.y/cell),0,rows-1)*columns+std::clamp(int(p.x/cell),0,columns-1);
        next[i]=head[slot];head[slot]=i;
    }
    template<class F> void near(P p,float reach,F use) {
        int x0=std::max(0,int((p.x-reach)/cell)),x1=std::min(columns-1,int((p.x+reach)/cell));
        int y0=std::max(0,int((p.y-reach)/cell)),y1=std::min(rows-1,int((p.y+reach)/cell));
        for(int y=y0;y<=y1;++y)for(int x=x0;x<=x1;++x)
            for(int i=head[y*columns+x];i>=0;i=next[i])if(!rain[i].dead)use(rain[i]);
    }
    void land(P p,float radius) {
        Bead* hit=nullptr;
        float best=1e8f;
        near(p,radius+5,[&](Bead& d){
            P dx=d.at-p;
            float r=(d.r+radius)*.8f,d2=dx.dot(dx);
            if(d2<r*r && d2<best){hit=&d;best=d2;}
        });
        if(hit){
            float m=cube(hit->r),k=cube(radius),a=m/(m+k);
            hit->at=p+(hit->at-p)*a; hit->go=hit->go*a;
            hit->r=std::min(9.f,std::cbrt(m+k));hit->age=std::min(.03f,hit->age);
        } else if(rain.size()<limit) {
            rain.push_back({p,{},radius,unit(),0});
            link(int(rain.size()-1));
        }
    }

    // Volume, not radius, adds when rain meets a moving drop. Small drops
    // stick until gravity, car acceleration or wind overcomes surface grip.
    void step(float dt,P pull,P wind,float hits) {
        std::fill(head.begin(),head.end(),-1);
        for(int i=0;i<int(rain.size());++i)link(i);
        // A broad distribution of pinned beads with occasional larger hits.
        debt+=270.f*size.x*size.y*1e-6f*hits*dt;
        spray=std::min(spray+900.f*size.x*size.y*1e-6f*hits*dt,700.f);
        for(;spray>=1;--spray){
            P p{unit()*size.x,unit()*size.y};
            float a=unit();
            touch({p,p,.45f+.85f*a*a,Fine::bead});
        }
        while(debt>=1){
            debt-=1;
            P p{unit()*size.x,unit()*size.y};
            float r=1.45f-1.10f*std::log(std::max(.0001f,unit()));
            land(p,std::min(5.2f,r));
        }
        for(auto& t:trails)t.loss+=dt*1.5f;
        P blow=wind*(wind.length()*.105f);
        float part=front?wind.dot(wind)*.05f:0,fade=std::exp(-dt*5);
        spill.clear();
        for(auto& d:rain){
            if(d.dead)continue;
            d.age+=dt;
            d.r=std::min(9.f,d.r+.03f*hits*dt*std::min(1.f,2.4f/d.r));
            P a=pull+(blow+P{part*(d.at.x/size.x-.5f),0})*(1.f/d.r);
            int c=(int(d.at.x*.07f)*31+int(d.at.y*.07f)*197)&4095;
            float hold=78*grip[c]/(d.r*d.r),force=a.length();
            if(force<hold*(d.moving?.5f:1.f)){
                d.moving=false;d.go={};d.tail*=fade;
                continue;
            }
            d.moving=true;
            float speed=std::min(1100.f,(force-hold*.5f)*5.2f*d.r);
            float wiggle=.55f*std::sin(d.at.y*.061f+d.seed*40)
                        +.40f*std::sin(d.at.y*.17f+d.at.x*.11f+d.seed*90);
            P way=a*(1.f/std::max(force,.0001f)),side=way.across();
            P want=way+side*(wiggle*.8f*(1-.6f*smooth(150,700,speed)));
            d.go=d.go+(want*(speed/want.length())-d.go)*std::min(1.f,9*dt);
            P from=d.at;
            d.at=d.at+d.go*dt;
            if(wraps && !on(d.at)){
                d.at={d.at.x-std::floor(d.at.x/size.x)*size.x,d.at.y-std::floor(d.at.y/size.y)*size.y};
                continue;
            }
            if(!on(d.at)){d.dead=true;continue;}
            float pace=d.go.length();
            touch({from,d.at,d.r*.92f,Fine::run});
            d.tail+=(std::min(2.4f,.5f+pace*.006f)-d.tail)*std::min(1.f,8*dt);
            if(trails.size()<900)trails.push_back({from,d.at,d.r*.92f,0,0});
            d.spill+=pace*dt;
            float mass=cube(d.r);
            while(d.spill>0){
                float k=unit();
                d.spill-=2.2f+7*k*k;
                P p=from+(d.at-from)*unit()-way*(d.r*.9f)+side*((unit()-.5f)*d.r*.7f);
                if(unit()<.16f && d.r>2.4f){
                    float r=.9f+.8f*unit();
                    if(on(p))spill.push_back({p,{},r,unit(),1});
                    mass-=cube(r);
                } else {
                    float r=.45f+.55f*unit();
                    mass-=.6f*cube(r);
                    touch({p,p,r,Fine::bead});
                }
            }
            d.r=std::cbrt(std::max(.7f,mass));
            P ahead=d.at+d.go*.004f;
            near(ahead,d.r+6,[&](Bead& q){
                if(&q==&d)return;
                P v=q.at-ahead;
                float r=(q.r+d.r)*.86f;
                if(v.dot(v)>=r*r)return;
                float m=cube(d.r),k=cube(q.r),ratio=k/(m+k);
                d.go=d.go+(q.go-d.go)*ratio;
                d.at=d.at+(q.at-d.at)*(.5f*ratio);
                d.r=std::min(9.f,std::cbrt(m+k));q.dead=true;
            });
        }
        removeDead();
        for(const auto& b:spill)if(rain.size()<limit)rain.push_back(b);
    }
    // A picture has been made of it: what has broken up by now is on the fine sheet.
    void painted(){
        fine.clear();
        for(auto& t:trails)t.was=t.loss;
        for(auto& w:wipes)w.was=w.loss;
        trails.erase(std::remove_if(trails.begin(),trails.end(),[](const auto& t){return t.was>.34f;}),trails.end());
    }
    void removeDead(){
        rain.erase(std::remove_if(rain.begin(),rain.end(),[](const Bead& b){return b.dead;}),rain.end());
    }
    void drain(Blade& b){
        const P line=b.line.tip-b.line.heel;
        const P frontEdge=line.across()*(b.side/line.length());
        float held=0;
        for(int j=0;j<Blade::count;++j){
            held+=b.water[j];b.water[j]=0;
            while(held>14){
                // It gathers until there is enough for the drop it wants to be.
                float want=2.2f+4.6f*unit()*unit()+1.2f*unit(),radius=std::min(want,std::cbrt(held/solid));
                if(radius<want && j+1<Blade::count && unit()<.7f)break;
                held-=solid*cube(radius);
                P p=b.line.heel+line*((float(j)+unit())/Blade::count)+frontEdge*(radius*.6f+2+7*unit());
                if(on(p) && rain.size()<limit)rain.push_back({p,frontEdge*(90+160*unit()),radius,unit(),.05f,0,0,true});
            }
        }
    }
    void wipe(float dt,float stroke,float hits) {
        for(auto& w:wipes)w.loss+=dt*1.5f;
        // Gone, or the rubber has been by again.
        wipes.erase(std::remove_if(wipes.begin(),wipes.end(),[&](const auto& w){
            return w.was>=1 || blades[w.blade].elapsed[w.angle]+.1f<w.loss*(1/1.5f);
        }),wipes.end());
        for(int k=0;k<2;++k) {
            auto& blade=blades[k];
            Line now=rotor(k,stroke),then=blade.line;
            const P line=now.tip-now.heel;
            float length=line.length(),each=length/Blade::count;
            P along=line*(1.f/length),was=then.tip-then.heel;
            was=was*(1.f/was.length());
            float turn=std::atan2(was.across().dot(along),was.dot(along));
            float rate=turn/std::max(.0001f,dt);
            blade.rate=rate;
            for(float& f:blade.elapsed)f+=dt;
            bool moving=std::abs(rate)>.25f;
            float side=rate>0?1.f:-1.f;
            if(blade.moving && (!moving || side!=blade.side))drain(blade);
            blade.moving=moving;
            if(moving)blade.side=side;
            P across=along.across()*blade.side,oldAcross=was.across()*blade.side;
            blade.line=now;
            if(std::abs(turn)>1e-5f){
                int a=std::clamp(int(std::atan2(along.y,along.x)/pi*16+16),0,31);
                float film=.0060f+.0085f*hits*std::min(blade.elapsed[a],5.f);
                blade.elapsed[a]=0;
                for(int j=0;j<Blade::count;++j)
                    blade.water[j]+=std::abs(turn)*(j+.5f)*each*each*film;
                if(wipes.size()<256)wipes.push_back({{then.heel-was*3,then.tip+was*1.5f},{now.heel-along*3,now.tip+along*1.5f},
                                                     -1,0,blade.worn1,blade.worn2,k,a,blade.side<0});
            }
            for(auto& d:rain){
                if(d.dead)continue;
                P to=d.at-now.heel;
                float x=to.dot(along);
                if(x<-3 || x>length+1.5f)continue;
                int j=std::clamp(int(x/each),0,Blade::count-1);
                float y=to.dot(across),width=Blade::width(blade.water[j],each);
                if(moving) {
                    if((d.at-then.heel).dot(oldAcross)<=-2.5f || y>=width*.7f+d.r*.5f)continue;
                    if(y<0 && (std::abs(x-blade.worn1)<1.6f || std::abs(x-blade.worn2)<1.1f)){
                        d.r=std::min(d.r,1.5f);d.moving=false;continue;
                    }
                } else if(!d.moving || y<=-4 || y>=width*.7f+d.r)continue;
                blade.water[j]+=solid*cube(d.r);d.dead=true;
            }
            float out=std::min(.5f,std::abs(turn)*4.2f),tipped=0;
            auto& w=blade.water;
            for(int j=Blade::count-1;j>=0;--j){
                float m=w[j]*out*(j+4)/Blade::count;
                if(j==Blade::count-1){tipped=m*.35f;w[j]-=tipped;}
                else {w[j]-=m;w[j+1]+=m;}
            }
            auto before=w;
            for(int j=0;j<Blade::count;++j){
                w[j]+=(before[std::max(0,j-1)]+before[std::min(Blade::count-1,j+1)]-2*before[j])*.18f;
                if(!moving)w[j]-=std::max(0.f,w[j]-7*each)*std::min(1.f,dt*3);
            }
            while(moving && tipped>2 && rain.size()<limit){
                float radius=std::min(std::cbrt(tipped/solid),1.6f+2.6f*unit());
                tipped-=solid*cube(radius);
                P p=then.tip+(now.tip-then.tip)*unit()+along*(2+radius+5*unit());
                if(on(p))rain.push_back({p,across*(std::abs(rate)*length*.12f)+along*60,radius,unit(),.05f,0,0,true});
            }
            w.back()+=std::max(0.f,tipped);
        }
        removeDead();
    }
};
} // namespace glass::water
