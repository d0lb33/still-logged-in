#include "vehicles.hpp"
#include "drive.hpp"
#include "glass.hpp"
#include "bent.hpp"
#include "dark.hpp"
#include "rays.hpp"
#include "assets.hpp"
#include "pixels.hpp"
#include "vehicles.glsl.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <stdexcept>
#include <vector>

namespace vehicles {
namespace {
constexpr float pi=3.14159265359f;
struct Vec {
    float x,y,z;
    Vec operator+(Vec r) const {return {x+r.x,y+r.y,z+r.z};}
    Vec operator-(Vec r) const {return {x-r.x,y-r.y,z-r.z};}
    Vec operator*(float s) const {return {x*s,y*s,z*s};}
    float dot(Vec b) const {return x*b.x+y*b.y+z*b.z;}
    float dot(const float* b) const {return x*b[0]+y*b[1]+z*b[2];}
};
struct Frame {
    Vec x{1,0,0},y{0,1,0},z{0,0,1},p{};
    Vec apply(Vec v) const {return x*v.x+y*v.y+z*v.z;}
    Frame operator*(Frame b) const {return {apply(b.x),apply(b.y),apply(b.z),apply(b.p)+p};}
};
struct Pivot {Vec p,a;};
Frame rotate(Pivot axis,float theta){
    const auto [x,y,z]=axis.a;
    float c=std::cos(theta),s=std::sin(theta),t=1-c;
    Frame r{{x*x*t+c,x*y*t+z*s,x*z*t-y*s},
            {x*y*t-z*s,y*y*t+c,y*z*t+x*s},
            {x*z*t+y*s,y*z*t-x*s,z*z*t+c}};
    r.p=axis.p-r.apply(axis.p);
    return r;
}
Frame placed(const Car& c,float pitch,float roll) {
    // In the baked models +X is the driver's side, -Y is forward.
    Frame f=rotate({{},{0,0,1}},pi-c.yaw)*rotate({{},{1,0,0}},-pitch)*rotate({{},{0,1,0}},-roll);
    f.p={c.x,c.y,c.z};
    return f;
}
Frame worldFrame(const Car& c) {
    Frame f=placed(c,c.pitch,c.roll);
    if(c.dive==0 && c.tip==0)return f;
    // The body leans about a point near the ground, not about the road.
    const Frame flat=placed(c,c.pitch-c.dive,c.roll-c.tip);
    f.p=f.p+(flat.z-f.z)*.3f;
    return f;
}
// Where the axles are: the wheels stay on the road when the body leans.
Frame axles(const Car& c) {return placed(c,c.pitch-c.dive,c.roll-c.tip);}
struct Model {
    char name[16];
    std::uint32_t start, glass, end;
    Pivot joints[21];
};
struct Point {float x,y,z,w;};
struct Box {Vec low,high;};
static_assert(sizeof(Model)==532 && sizeof(Point)==16);
struct Instance {
    const Model* model;
    const Car* car;
    float distance;
    Frame frame;
    car_transform_t pose;
    car_light_t light;
    const bent::Look* bent=nullptr;       // after a crash: the mesh that folds
    std::uint32_t bolts=0;                // where its joints are, in s.bolts
};

void check(bool condition, const char* error) {
    if(!condition) throw std::runtime_error(error);
}
using Bytes=std::vector<unsigned char>;
struct Reader {
    Bytes bytes;
    std::size_t at=0;
    const unsigned char* take(std::size_t n){
        check(at<=bytes.size() && n<=bytes.size()-at,"Truncated vehicle data");
        const auto* p=bytes.data()+at;
        at+=n;
        return p;
    }
    std::uint32_t number(){
        std::uint32_t value=0;
        std::memcpy(&value,take(4),4);
        return value;
    }
    template<class T> void entries(std::vector<T>& result,std::size_t n){
        result.resize(n);
        std::memcpy(result.data(),take(n*sizeof(T)),n*sizeof(T));
    }
};

struct Map {
    sg_image image{};
    sg_view view{};
    void load(const char* path,bool array,bool light=false){load(path,Reader{readAsset(path)},array,light);}
    void load(const char* path,Reader reader,bool array,bool light=false){
        auto w=reader.number(),h=reader.number(),levels=reader.number(),layers=array?reader.number():1;
        const auto form=pixels::squeezed(levels);
        check(w>0 && w<=2048 && h>0 && h<=2048 && levels>0 && levels<=12 && layers>0 && layers<=256,path);
        std::size_t n=0;
        for(unsigned i=0;i<levels;i++) n+=pixels::bytes(std::max(w>>i,1u),std::max(h>>i,1u),form)*layers;
        check(n==reader.bytes.size()-reader.at,path);
        sg_image_desc img{};
        img.type=array?SG_IMAGETYPE_ARRAY:SG_IMAGETYPE_2D;
        img.width=int(w); img.height=int(h); img.num_mipmaps=int(levels); img.num_slices=int(layers);
        img.pixel_format=light?SG_PIXELFORMAT_RG11B10F:pixels::format(form); img.label=path;
        img.data={reader.take(n),n};
        image=sg_make_image(img);
        sg_view_desc v{};
        v.texture.image=image;
        view=sg_make_view(v);
        check(sg_query_view_state(view)==SG_RESOURCESTATE_VALID,path);
    }
};
// The city pack stores six directions of diffuse light at two heights on a
// six-metre grid. Interpolate once per vehicle so the same baked street light
// reaches the door cards, roof liner and body without another shader sampler.
struct Air {
    int nx=0,ny=0,ix=0,iy=0;
    std::vector<Vec> field;
    void load(){
        Reader r{readAsset("v-air.bin")};
        nx=int(r.number()); ny=int(r.number()); ix=int(r.number()); iy=int(r.number());
        check(nx>=2 && ny>=2 && nx<=512 && ny<=512 &&
            r.bytes.size()==16+size_t(nx)*ny*12*6,"Invalid vehicle light field");
        auto channel=[&](){
            const unsigned char* b=r.take(2);
            const unsigned bits=b[0]+(b[1]<<8), e=bits>>10;
            if(e>=31)return 0.f;
            return std::ldexp(float((bits&1023)+(e?1024:0)),std::max(int(e),1)-25);
        };
        field.resize(nx*ny*12);
        for(auto& ray:field)ray={channel(),channel(),channel()};
    }
    void sample(const Car& c,car_light_t& u) const {
        float x=std::clamp(c.x/6-ix,0.f,float(nx-1)), y=std::clamp(c.y/6-iy,0.f,float(ny-1));
        int a=std::min(int(x),nx-2), b=std::min(int(y),ny-2);
        x-=a; y-=b;
        const float up=(1.2f-.7f)/1.9f;
        const Vec* now=dark::air()?reinterpret_cast<const Vec*>(dark::air()):field.data(); // without the lamps that are out
        for(int k=0;k<6;++k){
            auto at=[&](int dx,int dy){
                auto i=12*((b+dy)*nx+a+dx)+k;
                return now[i]*(1-up)+now[i+6]*up;
            };
            Vec v=(at(0,0)*(1-x)+at(1,0)*x)*(1-y)+(at(0,1)*(1-x)+at(1,1)*x)*y;
            u.air[k][0]=v.x;u.air[k][1]=v.y;u.air[k][2]=v.z;
        }
    }
};

// Moving cabin trim follows the vehicle, not the camera. Integrate once
// per simulated frame, including while driving from the chase view.
struct Trim {
    float across=0,along=0,hand=0,wiping=0,volume=0,tune=0;
    float sway[2]{},rate[2]{};
    void step(const Car& car,const Drive& d,float dt,float held,int station){
        auto slip=[dt](float& v,float target,float k){v+=(target-v)*std::min(1.f,dt*k);};
        int g=car.gear;
        float tx=g==0 ? 0:g<0 || g==5 ? 7:g<3 ? -7:0;
        float ty=g==0 ? 0:g>0 && g%2 ? 9:-9;
        if(std::abs(across-tx)>.6f){
            slip(along,0,22);
            if(std::abs(along)<1.5f)slip(across,tx,26);
        }else{across=tx;slip(along,ty,20);}
        slip(hand,d.driving && !d.cold?1-held:0,9);
        slip(wiping,d.wipersReady() && car.wipePhase<1 ? 1:0,16);
        slip(volume,station?.35f:0,10);
        slip(tune,station==2?.54f:station==1?-.46f:0,12);
        // Fourteen centimetres of elastic. Body acceleration uses right
        // and forward axes, the opposite of the model's left and back.
        int n=std::max(1,int(std::ceil(dt*240)));
        float h=dt/n;
        for(int k=0;k<2;k++){
            float force=std::clamp(k?d.car.ahead:d.car.aside,-12.f,12.f);
            for(int i=0;i<n;i++){
                rate[k]+=((force-9.81f*sway[k])/.14f-1.1f*rate[k])*h;
                sway[k]=std::clamp(sway[k]+h*rate[k],-.44f,.44f);
            }
        }
    }
};

struct LooseModel {char name[16];std::uint32_t start,glass,end;};
struct LooseItem {const LooseModel* model;const Prop* prop;float distance;car_transform_t pose;car_light_t light;};
struct State {
    // Body, glass, marks, what of the body has holes in it, and body and glass of a car that is bent.
    sg_pipeline pipelines[6]{};
    sg_shader shaders[6]{};
    sg_pipeline shades[4]{};              // in the headlamps' picture: whole, bent. Then the same for the rain's
    sg_shader shaded[2]{};
    sg_pipeline riding{};                 // whoever sits beside the driver
    sg_shader ridden{};
    std::vector<bent_transform_t> bolts;  // of each bent car, and of the bay of the player's
    sg_buffer vertices{},indices{};
    // What can be knocked over, with a street sheet and scans of its own.
    std::vector<LooseModel> looseModels;
    std::vector<LooseItem> looseVisible;
    sg_buffer looseVertices{},looseIndices{};
    Map looseMaps[3];
    sg_sampler wrap{},exact{},leafed{},sheeted{};
    Map maps[10];
    Air air;
    Trim trim;
    sg_view rear{};
    float hand=0;
    int station=0;
    sg_view history{},shown{};
    struct {float glint[10][4],glow[10][4];} shining{};
    Vec lastEye{}, lastForward{};
    float historyTime=-1;
    std::vector<Model> models;
    std::vector<std::uint32_t> holes; // where in each model's body the triangles with holes begin
    std::vector<Point> lamps,probes;
    std::vector<Box> boxes;
    std::vector<Instance> visible;
    float lastTime=-1,stroke=0,strokeDuration=.72f,pause=0;
    int brisk=0;                         // the wipers: 0 now and then, 1, 2 without a rest
    Bytes roof;                          // shelter.bin: half a metre a bit, something overhead keeps the rain off
} s;

// CAR4 groups the glass and crank with the driver's door (joint 13).
// Split them into two extra pose slots at upload, leaving the pack unchanged.
void splitDoor(unsigned char* vertices,size_t count){
    for(size_t i=0;i<count;i++){
        auto v=vertices+48*i;
        auto& joint=v[15];
        if(joint!=13)continue;
        if((v[36]&7)==2){joint=21;continue;} // Car glass
        // The plastic arm and chrome handle share this bounding box with
        // the rough rubber mounting ring, which must stay on the door.
        if(v[32]>127)continue;
        Vec p;
        std::memcpy(&p,v,sizeof p);
        if(p.x>.750f && p.x<.796f && p.y>-.377f && p.y<-.263f && p.z>.540f && p.z<.630f)
            joint=22;
    }
}

void geometry(){
    Reader file{readAsset("vehicles.bin")};
    check(std::memcmp(file.take(4),"CAR4",4)==0,"Incorrect vehicle geometry version");
    auto nm=file.number(),nl=file.number(),np=file.number(),nv=file.number(),ni=file.number();
    check(nm>0 && nm<128 && nl>=4 && nl<8192 && np>=2 && np<=256 &&
          nv>0 && nv<2000000 && ni>0 && ni<6000000,"Vehicle count out of bounds");
    file.entries(s.models,nm); file.entries(s.lamps,nl); file.entries(s.probes,np); file.entries(s.boxes,np);
    for(size_t i=0;i<np;i++)check(s.probes[i].w==float(i),"Invalid reflection probe ID");
    for(const auto& m:s.models) {
        check(m.name[15]==0 && m.start<m.glass && m.glass<=m.end && m.end<=ni,"Invalid vehicle mesh");
    }
    sg_buffer_desc b{};
    auto vertices=file.bytes.data()+file.at;
    // Only the car's two picture sheets have holes. What wears them goes last in
    // the body, so that all the rest can hide what is behind it before it is shaded.
    check(file.bytes.size()-file.at>=std::size_t(nv)*48+std::size_t(ni)*4,"Truncated vehicle data");
    using Triangle=std::array<std::uint32_t,3>;
    std::vector<Triangle> body;
    s.holes.clear();
    for(const auto& m:s.models){
        auto* from=vertices+std::size_t(nv)*48+std::size_t(m.start)*4;
        body.resize((m.glass-m.start)/3);
        std::memcpy(body.data(),from,body.size()*sizeof(Triangle));
        for(const auto& t:body)for(auto k:t)check(k<nv,"Invalid vehicle triangle");
        auto edge=std::stable_partition(body.begin(),body.end(),[&](const Triangle& t){
            const auto sheet=vertices[std::size_t(t[0])*48+38]>>2;
            return sheet!=1 && sheet!=2;
        });
        std::memcpy(from,body.data(),body.size()*sizeof(Triangle));
        s.holes.push_back(m.start+3*std::uint32_t(edge-body.begin()));
    }
    b.data={file.take(nv*48),nv*48}; b.label="Vehicle vertices";
    splitDoor(vertices,nv);
    s.vertices=sg_make_buffer(b);
    b.usage.index_buffer=true;
    b.data={file.take(ni*4),ni*4}; b.label="Vehicle triangles";
    s.indices=sg_make_buffer(b);
    check(file.at==file.bytes.size() && sg_query_buffer_state(s.vertices)==SG_RESOURCESTATE_VALID &&
          sg_query_buffer_state(s.indices)==SG_RESOURCESTATE_VALID,"Could not load vehicle geometry");
    std::printf("Vehicles: %u models, %u probes, %u lights\n",nm,np,nl);
}
void looseThings(){
    Reader file{readAsset("loose.bin")};
    check(std::memcmp(file.take(4),"LOO2",4)==0,"Incorrect loose things. Run tools/cook_loose.py");
    const auto nm=file.number(),nv=file.number(),ni=file.number();
    check(nm>0 && nm<64 && nv>0 && nv<1000000 && ni>0 && ni<3000000,"Loose things out of bounds");
    file.entries(s.looseModels,nm);
    for(const auto& m:s.looseModels)
        check(m.name[15]==0 && m.start<=m.glass && m.glass<=m.end && m.end<=ni,"Invalid loose thing");
    const auto* vertices=file.take(nv*48);
    const auto* indices=file.take(ni*4);
    for(size_t i=0;i<ni;i++){std::uint32_t v;std::memcpy(&v,indices+4*i,4);check(v<nv,"Invalid loose triangle");}
    sg_buffer_desc b{};
    b.data={vertices,nv*48}; b.label="Loose vertices";
    s.looseVertices=sg_make_buffer(b);
    b.usage.index_buffer=true;
    b.data={indices,ni*4}; b.label="Loose triangles";
    s.looseIndices=sg_make_buffer(b);
    for(int i=0;i<3;i++){
        const auto n=file.number();
        const auto* data=file.take(n);
        s.looseMaps[i].load("Loose materials",Reader{Bytes(data,data+n)},i<2);
    }
    check(file.at==file.bytes.size(),"Trailing data in loose.bin");
}
template<std::size_t N> auto closest(const std::vector<Point>& points,Vec p,bool burning=false){
    struct Entry {float d2; Point point;};
    std::array<Entry,N> result{};
    for(auto& e:result) e.d2=1e20f;
    for(auto q:points){
        Vec d=p-Vec{q.x,q.y,q.z};
        float d2=d.dot(d);
        if(d2>=result[N-1].d2 || (burning && dark::off(q.x,q.y,q.z))) continue;
        size_t i=N-1;
        for(;i>0 && result[i-1].d2>d2;--i) result[i]=result[i-1];
        result[i]={d2,q};
    }
    return result;
}

void put(float* dest,Vec v,float w) {
    dest[0]=v.x; dest[1]=v.y; dest[2]=v.z; dest[3]=w;
}
template<typename T> void bind(int slot,const T& u){
    sg_range data{&u,sizeof u};
    sg_apply_uniforms(slot,data);
}
// Rows of a joint, as the vertex shader takes them.
void put(float (*to)[4],const Frame& f){
    put(to[0],{f.x.x,f.y.x,f.z.x},f.p.x);
    put(to[1],{f.x.y,f.y.y,f.z.y},f.p.y);
    put(to[2],{f.x.z,f.y.z,f.z.z},f.p.z);
}
Vec place(crash::V3 p){return {p.x,p.y,p.z};}
constexpr int nearDoor=13,farDoor=20,pane=21,winder=22; // joints
constexpr Vec crank{.7977f,-.288f,.565f}; // of the driver's window
Frame driverWindow(float open){
    // The glass initially slides along its rake, then the bottom guide
    // straightens it to fit inside the door skin.
    constexpr float lean=.365f;
    float down=open*.447f;
    float depth=std::max(.001f,down-.028f);
    float angle=lean-std::min(lean,std::asin(std::min(1.f,.049f/depth)));
    Frame pane=rotate({{.795f,0,.905f},{0,1,0}},angle);
    pane.p=pane.p+pane.apply({std::sin(lean)*down,0,-std::cos(lean)*down});
    return pane;
}
void articulate(Instance& e){
    auto& c=*e.car;
    constexpr float deg=pi/180;
    auto& t=s.trim;
    float angles[21]={0,0,0,0,0,(c.individual?-15:3)*c.steer, // hands stay on the wheel in traffic, so less than a real one turns
        -1.5f*pi*std::min(1.f,std::abs(c.speed)*2.237f/120),
        -1.5f*pi*std::min(1.f,c.rpm/7000),-c.wiper*pi*.5f,-c.wiper*pi*.5f,
        -t.sway[0],deg*t.along,deg*17*t.hand,-c.door*1.08f,
        0,-deg*280*t.volume,-deg*140*(t.tune+1),deg*11*t.wiping,
        c.dome>.02f?deg*14:0,deg*28*std::min(1.f,c.door*3),c.farDoor*1.08f};
    int num=c.individual || c.model=="halden" ? 23:5;
    // What is bolted to a bent body goes where it goes.
    const auto* hurt=e.bent?e.bent->hurt:nullptr;
    const auto gone=[&](Vec p){return place(crash::moved(*hurt->bones,hurt->harm,{p.x,p.y,p.z}).xyz());};
    const auto shift=[&](Vec p){Frame f=e.frame;f.p=f.p+f.apply(gone(p));return f;};
    const Vec screen{.25f,-.55f,1.05f};
    for(int i=0;i<num;++i){
        Frame f=e.frame;
        if(hurt && i>4){
            // A door stays in its folded frame until somebody opens it, and its pane with it.
            if(i==8 || i==9)f=shift(screen);
            else if(i==winder)f=shift(crank);
            else if(i!=pane && (i!=nearDoor || c.door>=.02f) && (i!=farDoor || c.farDoor>=.02f))f=shift(e.model->joints[i].p);
        }
        if(i>=pane){
            Frame door=rotate(e.model->joints[nearDoor],angles[nearDoor]);
            Frame part=i==pane?driverWindow(c.window):
                rotate({crank,{-1,0,0}},deg*1150*c.window);
            f=f*door*part;
        } else if(i>0 && i<=4){
            Pivot pivot=e.model->joints[i];
            auto tire=c.individual?c.tires[i-1]:Car::Tire{i<3?c.steer:0.f,c.spin,0.f};
            Frame joint=rotate({pivot.p,{0,0,1}},-tire.steer)*rotate(pivot,tire.spin);
            joint.p.z+=tire.travel;
            f=axles(c)*joint;
            if(hurt){ // it stands where its hub was pushed to
                Frame turn=rotate({pivot.p,{0,0,1}},hurt->wheelTurn[i-1]);
                turn.p=turn.p+place(hurt->wheelMove[i-1]);
                f=e.frame*turn*joint;
            }
        } else if(i>4){
            Pivot pivot=e.model->joints[i];
            Frame joint=rotate(pivot,angles[i]);
            if(i==10)joint=rotate({pivot.p,{1,0,0}},t.sway[1])*joint;
            if(i==11)joint=joint*rotate({pivot.p,{0,1,0}},deg*t.across);
            if(i==14)joint.p.x=-.045f*t.tune;
            if(i==19)joint=rotate(e.model->joints[13],angles[13])*joint;
            f=f*joint;
        }
        put(e.pose.joints+i*3,f);
    }
    if(!hurt)return;
    e.bolts=std::uint32_t(s.bolts.size());
    auto& u=s.bolts.emplace_back();
    std::copy_n(e.pose.eyeTime,20,u.bentEye);
    u.bentPlane[1]=float(e.bent->across);
    std::copy_n(e.pose.joints[0],num*12,u.bentJoints[0]);
    if(!e.bent->pivots)return;
    for(int i=0;i<bent::bolted;i++){
        const auto& p=e.bent->pivots[i];
        Frame f=shift(place(p));
        // The cranks and the far lever turn with their doors.
        if(i==bent::bolted-1)f=f*rotate(e.model->joints[nearDoor],angles[nearDoor]);
        if(i==2 || i==3)f=f*rotate(e.model->joints[farDoor],angles[farDoor]);
        put(u.bentJoints+(23+i)*3,f);
    }
    if(!e.bent->bayPivots)return;
    auto& bay=s.bolts.emplace_back(s.bolts.back());
    for(int i=0;i<bent::blocks;i++)put(bay.bentJoints+(1+i)*3,shift(place(e.bent->bayPivots[i])));
}
// What the shaders of a bent car ask for besides the rest.
bent_harm_t harm(const Instance& e,bool bay){
    const auto& h=e.bent->hurt->harm;
    bent_harm_t u{};
    std::copy_n(e.bent->box,4,u.hurtBox);std::copy_n(e.bent->look,4,u.hurtLook);std::copy_n(e.bent->pane,4,u.hurtPane);
    std::copy_n(h.lamps.begin(),10,u.hurtLamp[0]);
    u.hurtLamp[2][2]=1;u.hurtLamp[2][3]=bay?0.f:1.f;
    for(int i=0;i<4;i++)put(u.hurtCrack[i],place(h.cracks[i].xyz()),h.cracks[i].w);
    u.hurtPane[3]=s.shown.id?(sg_query_features().origin_top_left?-1.f:1.f):0.f;
    u.hurtKind[0]=bay?1.f:0.f;
    return u;
}
// The ten brightest things about: each is a point of light in every drop.
// The lighthouse too, when its beam comes round.
void glints(Vec eye){
    static std::vector<Glow> shining;
    shining=burning;
    auto power=[&](const Glow& g){
        Vec to=Vec{g.at[0],g.at[1],g.at[2]}-eye;
        return std::max({g.color[0],g.color[1],g.color[2]})*g.halo*g.halo/(4+to.dot(to));
    };
    auto most=std::min(shining.size(),size_t(10));
    std::partial_sort(shining.begin(),shining.begin()+most,shining.end(),[&](auto& a,auto& b){return power(a)>power(b);});
    s.shining={};
    for(size_t k=0;k<most;k++){
        auto& g=shining[k];
        put(s.shining.glint[k],{g.at[0],g.at[1],g.at[2]},g.size);
        put(s.shining.glow[k],{g.color[0],g.color[1],g.color[2]},0);
    }
}
void lights(Instance& e,bool mine,const Car& driver,const std::vector<Car>& others,bool rearPass){
    auto& c=*e.car;
    auto& q=e.light;
    std::copy_n(e.pose.eyeTime,4,q.viewTime);
    if(e.pose.camUp[3]<0) q.viewTime[2]=2*e.pose.plane[0]-q.viewTime[2];
    std::copy_n(c.paint,3,q.colorBrake);
    q.colorBrake[3]=c.brake;
    put(q.weather,{c.wipePhase,mine?1.f:0.f,e.pose.camUp[3]},e.pose.plane[0]);
    put(q.lamp,{c.lights,c.blink,float(c.view)},c.speed);
    const Frame& f=e.frame;
    put(q.glassX,f.x,c.x);put(q.glassY,f.y,c.y);put(q.glassZ,f.z,c.z);
    std::copy_n(e.pose.camRight,4,q.screenX);
    std::copy_n(e.pose.camUp,4,q.screenY);
    std::copy_n(e.pose.camFront,4,q.screenZ);
    s.air.sample(c,q);
    // The two places nearest to where it stands. Where the third takes over from the second, that counts for nothing: City.swift.
    auto probes=closest<3>(s.probes,Vec{c.x,c.y,c.z});
    const float third=std::sqrt(probes[2].d2),x=std::max(.001f,third-std::sqrt(probes[0].d2)),y=std::max(0.f,third-std::sqrt(probes[1].d2));
    const float blend=y/(x+y);
    put(q.probes,{0,c.window,blend},0);
    for(int k=0;k<2;k++){
        auto probe=probes[k].point;
        auto& box=s.boxes[size_t(probe.w)];
        put(q.probeAt[k],{probe.x,probe.y,probe.z},probe.w);
        put(q.probeLow[k],box.low,c.model=="bus"?.09f:c.inner);
        put(q.probeHigh[k],box.high,c.farDoor*1.08f);
    }
    int i=0;
    for(auto v:closest<4>(s.lamps,Vec{c.x,c.y,c.z},true)) std::memcpy(q.bulbs[i++],&v.point,16);
    if(e.distance<18*18){
        std::copy_n(s.shining.glint[0],40,q.glint[0]);
        std::copy_n(s.shining.glow[0],40,q.glow[0]);
    }
    if(!mine){
        // The cars before you stand in your light.
        const Frame m=worldFrame(driver);
        const Beams beam=beams(driver);
        const Vec from{beam.at[0],beam.at[1],beam.at[2]},to=f.p-from;
        if(driver.lights>0 && to.dot(m.y)<3 && to.dot(to)<80*80){
            put(q.headlamp[0],from,driver.lights);
            put(q.headlamp[1],{beam.way[0],beam.way[1],beam.way[2]},0);
            put(q.headlamp[2],{beam.left,beam.right,0},0);
        }
        return;
    }
    glass::blade(0,q.blade[0]);glass::blade(1,q.blade[1]);
    if(rearPass)q.lamp[2]=0;        // that eye stands outside, before the glass of the mirror
    float flip=rearPass?2.f:c.view==1 && q.weather[2]>0 && s.rear.id ?
        (sg_query_features().origin_top_left?-1.f:1.f):0.f;
    put(q.cabinState,{c.dome,c.gear?c.lights:0.f,c.door*1.08f},flip);
    // Passing headlights cast moving bands across the dashboard through
    // the actual window apertures. Light falls off outside the beam cone.
    int j=0;
    for(auto& car:others){
        if(car.lights<=0 || std::hypot(car.x-c.x,car.y-c.y)>=28)continue;
        Frame m=worldFrame(car);
        Vec from=m.p+m.apply({0,-2.2f,.65f});
        Vec to=f.p+Vec{0,0,1.1f}-from;
        float straight=-m.y.dot(to)/std::sqrt(std::max(.001f,to.dot(to)));
        if(straight<=.30f)continue;
        put(q.headlamp[j++],from,70.f*straight*straight*straight*car.lights);
        if(j==4)break;
    }
    constexpr Vec pane[]={{0,-.475f,1.14f},{.72f,.1f,1.12f},{-.72f,.1f,1.12f},{0,1.36f,1.15f}};
    constexpr Vec normal[]={{0,-.6972f,.7169f},{.936f,0,.352f},{-.936f,0,.352f},{0,.7695f,.6386f}};
    // Only lamps, as the native cabin has always looked: its shader asks for
    // the skylight too, from a slot that is empty in that pass.
    for(int k=0;k<4;k++){
        Vec o=f.p+f.apply(pane[k]),n=f.apply(normal[k]);
        Vec amount{};
        auto incoming=[&](Vec at,Vec energy){
            Vec d=at-o;
            float r2=d.dot(d);
            if(r2>900 || r2<.01f)return;
            float soft=std::min(1.f,(900-r2)/400);
            float light=std::max(0.f,d.dot(n)/std::sqrt(r2))/(1+r2);
            amount=amount+energy*(light*soft*soft*(3-2*soft)*.32f);
        };
        for(auto& l:s.lamps)if(!dark::off(l.x,l.y,l.z))incoming({l.x,l.y,l.z},l.w>.5f?Vec{95,47.5f,16.15f}:Vec{40,12.8f,1.2f});
        for(auto& b:q.headlamp)if(b[3]>0)incoming({b[0],b[1],b[2]},Vec{1,.86f,.66f}*b[3]);
        put(q.bounce[k],amount,0);
    }
}
// The player's car squats and dives on its springs; its shadow stays on the
// road all the same, or the road would cut it off in a line behind the bumper.
void lay(Frame& flat,const Car& c){
    const auto& w=c.contact;
    const auto at=[&](int i){return Vec{w[i][0],w[i][1],w[i][2]};};
    Vec side=at(0)+at(2)-at(1)-at(3),back=at(2)+at(3)-at(0)-at(1);
    const float wide=std::sqrt(side.dot(side)),deep=std::sqrt(back.dot(back));
    const Vec middle=(at(0)+at(1)+at(2)+at(3))*.25f;
    if(wide<.5f || deep<.5f || std::abs(middle.x-c.x)+std::abs(middle.y-c.y)>.6f)return;
    flat.x=side*(1/wide);flat.y=back*(1/deep);
    flat.p.z=middle.z;
}
void marks(const Instance& e){
    auto& c=*e.car;
    auto& pose=e.pose;
    car_marks_t u{};
    std::copy_n(pose.eyeTime,4,u.markEye);
    std::copy_n(pose.camRight,4,u.markRight);
    std::copy_n(pose.camFront,4,u.markFront);
    std::copy_n(pose.camUp,4,u.markUp);
    // Half of what they are wide and long, as the traffic knows them.
    struct Size {const char* model;float wide,deep;};
    static constexpr Size sizes[]={
        {"sedan",.88f,2.26f},{"halden",.86f,2.375f},{"hatch",.805f,1.845f},{"estate",.89f,2.365f},{"taxi",.925f,2.455f},{"coupe",.885f,2.18f},
        {"pickup",.915f,2.525f},{"van",.98f,2.545f},{"bus",1.25f,5.485f},{"lorry",1.175f,3.465f}
    };
    const Size* size=&sizes[0]; // The police cruiser uses the sedan's body.
    for(const auto& one:sizes)if(c.model==one.model){size=&one;break;}
    const bool player=e.light.weather[1]>.5f;
    Frame flat=axles(c);
    if(player)lay(flat,c);
    put(u.origin,flat.p+Vec{0,0,.024f},0);
    put(u.side,flat.x,size->wide);
    put(u.ahead,flat.y*(-1),size->deep);
    // The pool stays when both lamps are broken, as in the native game: without
    // it only the red is left on the road between wrecks.
    put(u.energy,{c.lights,player?c.brake*c.lights:c.brake,.8f},0);
    bind(UB_car_marks,u);
    sg_draw(0,4,c.lights>0 && !player?3:2);
}
void shadow(const LooseItem& e){
    const auto& p=*e.prop;
    car_marks_t u{};
    std::copy_n(e.pose.eyeTime,4,u.markEye);
    std::copy_n(e.pose.camRight,4,u.markRight);
    std::copy_n(e.pose.camFront,4,u.markFront);
    std::copy_n(e.pose.camUp,4,u.markUp);
    const float c=std::cos(p.yaw),n=std::sin(p.yaw);
    put(u.origin,Vec{p.under[0],p.under[1],p.under[2]+.012f},0);
    put(u.side,{c,-n,0},p.halfWidth*1.7f/1.5f);
    put(u.ahead,{n,c,0},p.halfLength*1.7f/1.2f);
    u.energy[2]=.60f;
    bind(UB_car_marks,u);
    sg_draw(0,4,1);
}
} // namespace

void cockpit(float handbrake,int station){s.hand=std::clamp(handbrake,0.f,1.f); s.station=station;}
void rearView(sg_view sheet){s.rear=sheet;}
Looking looking(const Car& c,int glass){
    // things/halden/cabin.json: the glasses as they were modelled.
    static constexpr Vec places[3][4]={
        {{.00164f,-.16111f,1.29175f},{.10731f,-.04525f,0},{.00193f,.00459f,.02854f},{.38281f,.90771f,-.1718f}},
        {{.90174f,-.47093f,.98589f},{.07435f,.02247f,0},{.00131f,-.00432f,.04339f},{-.28782f,.95209f,.1034f}},
        {{-.90178f,-.47117f,.98589f},{.06834f,-.0369f,0},{-.00127f,-.00235f,.04355f},{.47424f,.87826f,.06129f}}};
    Frame f=worldFrame(c);
    if(glass==1)f=f*rotate({{.8385f,-.588f,0},{0,0,1}},-c.door*1.08f);
    if(glass==2)f=f*rotate({{-.8385f,-.588f,0},{0,0,1}},c.farDoor*1.08f);
    const auto& g=places[glass];
    const Vec ways[4]={f.p+f.apply(g[0]),f.apply(g[1]),f.apply(g[2]),f.apply(g[3])};
    Looking out;
    float* to[4]={out.center,out.right,out.up,out.out};
    for(int i=0;i<4;i++){to[i][0]=ways[i].x;to[i][1]=ways[i].y;to[i][2]=ways[i].z;}
    return out;
}
sg_view panoramas(){return s.maps[VIEW_panoramas].view;}
void wheelContacts(const Car& c,float (&xy)[4][2]){
    auto model=std::find_if(s.models.begin(),s.models.end(),[&](const Model& m){return c.model==m.name;});
    auto frame=worldFrame(c);
    for(int k=0;k<4;k++){
        Vec p=frame.p;
        if(model!=s.models.end())p=p+frame.apply(model->joints[k+1].p);
        xy[k][0]=p.x;xy[k][1]=p.y;
    }
}

static bool covered(float x,float y){
    if(x<-352 || y<-80)return false;
    const auto u=size_t((x+352)*2),v=size_t((y+80)*2),i=u+v*1408;
    return u<1408 && v<1040 && i/8<s.roof.size() && s.roof[i/8]>>(i%8)&1;
}
Car player(const Drive& d,float time){
    Car c;
    const auto& a=d.car;
    c.x=a.x; c.y=a.y; c.z=a.z; c.yaw=a.yaw; c.pitch=a.pitch; c.roll=a.roll;
    c.speed=a.speed; c.steer=a.steer; c.spin=a.spin;
    const bool running=d.driving && !d.cold;
    for(int i=0;i<4;i++){c.contact[i][0]=a.wheels[i].x;c.contact[i][1]=a.wheels[i].y;c.contact[i][2]=a.wheels[i].z;}
    c.gear=running?a.gear:0;
    c.rpm=running?a.rpm:0;
    c.lights=!d.cold && (d.driving || std::hypot(d.camera.x-c.x,d.camera.y-c.y)<32)?1:0;
    c.brake=running && a.braking?1:0;
    c.window=std::clamp(d.window,0.f,1.f);
    c.view=!d.driving || (d.view==1 && !d.inCabin())?0:d.view; // still out in the street at first
    c.individual=true;
    for(int i=0;i<4;i++) c.tires[i]={a.wheels[i].steer,a.wheels[i].turned,a.wheels[i].travel};
    // Advance once per visible frame, never once per mirror. Finish each
    // sweep before changing the interval so acceleration cannot snap a blade.
    const bool cut=s.lastTime<0 || time<s.lastTime || time-s.lastTime>.25f;
    if(cut){s.trim={};s.stroke=0;s.pause=0;s.brisk=0;}
    const float dt=cut?0:std::clamp(time-s.lastTime,0.f,.1f);
    c.door=d.doorSwing(); // Glass, handle and winder share its hinge.
    c.farDoor=d.farDoor;
    c.dome=std::clamp(std::max(d.lamp,std::max(c.door,c.farDoor)*3),0.f,1.f);
    // Dials, the lamp in the roof, and from outside a little more, so that one sees who sits there.
    c.inner=(d.inCabin()?.022f:c.door>.05f?.05f*c.door:d.outside() && company?.13f:.004f)+d.lamp*.16f;
    s.lastTime=time;
    // Roam.swift, wipe(): at rest it decides how hard to go next, and does not waver between two.
    bool going=s.stroke>0;
    if(!going) {
        s.pause+=dt;
        const float v=std::abs(c.speed),up=s.brisk?1.5f:0;
        s.brisk=covered(c.x,c.y) || v<3-up?0:v<19-up || (s.brisk!=2 && v<20)?1:2;
        going=d.wipersReady() && s.pause>(s.brisk==0?1.7f:s.brisk==1?.12f:0.f);
        if(going){s.pause=0;s.strokeDuration=s.brisk==0?.72f:s.brisk==1?.58f:.40f;}
    }
    if(going){
        s.stroke+=dt/s.strokeDuration;
        if(s.stroke>=2)s.stroke=0;
    }
    c.wipePhase=s.stroke>0?s.stroke:2+s.pause/s.strokeDuration;
    c.wiper=.5f-.5f*std::cos(s.stroke*pi);
    if(dt>0)s.trim.step(c,d,dt,s.hand,s.station);
    return c;
}

// What a crash left of a car. Null while it is whole.
static const crash::Hurt* hurtOf(const Car& c){
    if(crash::scene.cars.empty())return nullptr;
    const auto* h=crash::scene.car(c.individual?-1:c.driverId);
    return h && h->harm.version?h:nullptr;
}
Beams beams(const Car& c){
    Beams b;
    float ahead=2.20f;
    const auto* h=crash::scene.car(-1);
    if(h && h->harm.version){
        b.left=h->harm.lamps[0];b.right=h->harm.lamps[1];
        ahead=(b.left>.02f?-h->lamps[0].y:b.right>.02f?-h->lamps[1].y:2.166f)+.034f;
    }
    const Frame m=worldFrame(c);
    const Vec at=m.p+m.apply({0,-ahead,.678f}),way=m.apply(Vec{0,-1,-.030f}*(1/std::sqrt(1.0009f)));
    b.at[0]=at.x;b.at[1]=at.y;b.at[2]=at.z;
    b.way[0]=way.x;b.way[1]=way.y;b.way[2]=way.z;
    return b;
}
void cast(const Lamplight& light,const std::vector<Car>& others){
    if(s.models.empty())return;
    headlamp_view_t view{};
    std::copy_n(light.at,4,view.lampAt);std::copy_n(light.way,4,view.lampWay);
    s.bolts.clear();
    sg_pipeline now{};
    const auto wear=[&](int which){
        if(light.way[3]>0)which+=2;
        if(now.id==s.shades[which].id)return;
        now=s.shades[which];
        sg_apply_pipeline(now);
        bind(UB_headlamp_view,view);
    };
    sg_bindings whole{};
    whole.vertex_buffers[0]=s.vertices;whole.index_buffer=s.indices;
    for(const auto& c:others){
        if(!inLamplight(light,c.x,c.y,c.z+1,c.model=="bus"?6.f:c.model=="lorry"?4.f:3.f,75))continue;
        const auto model=std::find_if(s.models.begin(),s.models.end(),[&](const Model& m){return c.model==m.name;});
        if(model==s.models.end())continue;
        Instance e{&*model,&c,0,worldFrame(c),{},{},bent::of(c.individual?-1:c.driverId)};
        articulate(e);
        if(!e.bent){
            wear(0);
            sg_apply_bindings(whole);
            bind(UB_car_transform,e.pose);
            sg_draw(int(model->start),int((light.way[3]>0?model->end:model->glass)-model->start),1); // rain does not go through its panes
            continue;
        }
        const auto& runs=bent::runs(c.individual?-1:c.driverId,false,false,false);
        if(runs.empty())continue;
        wear(1);
        sg_bindings b{};
        b.vertex_buffers[0]=e.bent->vertices;b.index_buffer=e.bent->indices;
        b.views[VIEW_places]=e.bent->places;b.samplers[SMP_placed]=s.exact;
        sg_apply_bindings(b);
        bind(UB_bent_transform,s.bolts[e.bolts]);
        for(const auto& run:runs)sg_draw(run.first,run.count,1);
    }
    whole.vertex_buffers[0]=s.looseVertices;whole.index_buffer=s.looseIndices;
    for(const auto& p:props){
        if(p.kind<0 || p.kind>=int(s.looseModels.size()) || !inLamplight(light,p.at[0],p.at[1],p.at[2],1.2f,45))continue;
        const auto& m=s.looseModels[size_t(p.kind)];
        if(m.start==m.glass)continue;
        car_transform_t pose{};
        put(pose.joints,{{p.axes[0][0],p.axes[0][1],p.axes[0][2]},{p.axes[1][0],p.axes[1][1],p.axes[1][2]},
                         {p.axes[2][0],p.axes[2][1],p.axes[2][2]},{p.at[0],p.at[1],p.at[2]}});
        wear(0);
        sg_apply_bindings(whole);
        bind(UB_car_transform,pose);
        sg_draw(int(m.start),int(m.glass-m.start),1);
    }
}
void fold(){bent::fold();}

void halos(const Car& c,float viewerX,float viewerY,float (&out)[2][4]){
    // Lens positions in the original models, mirrored across the car.
    struct Pair {const char* model; Vec head,tail;};
    static constexpr Pair lamps[]={
        {"sedan",  {.505f,-2.11f,.605f}, {.655f,2.12f,.705f}},
        {"halden", {.479f,-2.166f,.678f},{.620f,2.16f,.748f}},
        {"hatch",  {.479f,-1.72f,.582f}, {.590f,1.71f,.658f}},
        {"estate", {.485f,-2.19f,.623f}, {.645f,2.22f,.620f}},
        {"taxi",   {.560f,-2.31f,.682f}, {.693f,2.30f,.733f}},
        {"coupe",  {.400f,-2.09f,.569f}, {.545f,2.10f,.675f}},
        {"pickup", {.586f,-2.37f,.695f}, {.838f,2.40f,.705f}},
        {"van",    {.585f,-2.38f,.700f}, {.851f,2.46f,.770f}},
        {"bus",    {.850f,-5.36f,.689f}, {1.026f,5.37f,.775f}},
        {"lorry",  {.660f,-3.46f,.570f}, {.942f,3.38f,.515f}}
    };
    const Pair* model=&lamps[0]; // The police cruiser uses the sedan's body.
    for(const auto& entry:lamps) if(c.model==entry.model){model=&entry;break;}
    auto frame=worldFrame(c);
    Vec to{viewerX-c.x,viewerY-c.y,0};
    float facing=-frame.y.dot(to);
    bool head=facing>0;
    Vec local=head?model->head:model->tail;
    local.y+=head?-.054f:.054f;
    float glow=head?c.lights:-std::max(c.lights,c.brake);
    if(std::abs(facing)<.18f*std::sqrt(to.dot(to))) glow=0;
    const auto* hurt=hurtOf(c);
    for(int k=0;k<2;k++){
        Vec at=local;
        float left=1;
        if(hurt){
            at=place(hurt->lamps[size_t(head?k:4+k)]);
            at.y+=head?-.054f:.054f;
            left=head?hurt->harm.lamps[size_t(k)]:std::max(hurt->harm.lamps[size_t(4+k)]*c.lights,hurt->harm.lamps[size_t(6+k)]*c.brake)/std::max(.001f,std::max(c.lights,c.brake));
        }
        put(out[k],frame.apply(at)+frame.p,glow*left);
        local.x=-local.x;
    }
}

void flares(const Car& c,float x,float y,float z,std::vector<Glow>& out){
    // Lens positions in the original models, mirrored across the car.
    struct Set {const char* model; Vec head,front,tail,brake,rear;};
    static constexpr Set sets[]={
        {"sedan",  {.505f,-2.11f,.605f}, {.686f,-2.08f,.605f}, {.655f,2.12f,.705f},{.426f,2.15f,.705f},{.531f,2.14f,.747f}},
        {"halden", {.479f,-2.166f,.678f},{.738f,-2.126f,.678f},{.620f,2.16f,.748f},{.738f,2.136f,.748f},{.738f,2.128f,.829f}},
        {"hatch",  {.479f,-1.72f,.582f}, {.635f,-1.69f,.588f}, {.590f,1.71f,.658f},{.590f,1.69f,.801f},{.590f,1.70f,.737f}},
        {"estate", {.485f,-2.19f,.623f}, {.680f,-2.16f,.623f}, {.645f,2.22f,.620f},{.645f,2.22f,.722f},{.645f,2.22f,.799f}},
        {"taxi",   {.560f,-2.31f,.682f}, {.650f,-2.31f,.530f}, {.693f,2.30f,.733f},{.541f,2.32f,.733f},{.421f,2.32f,.768f}},
        {"coupe",  {.400f,-2.09f,.569f}, {.525f,-2.05f,.365f}, {.545f,2.10f,.675f},{.415f,2.12f,.675f},{.290f,2.13f,.675f}},
        {"pickup", {.586f,-2.37f,.695f}, {.600f,-2.38f,.527f}, {.838f,2.40f,.705f},{.838f,2.40f,.814f},{.836f,2.40f,.901f}},
        {"van",    {.585f,-2.38f,.700f}, {.757f,-2.34f,.705f}, {.851f,2.46f,.770f},{.850f,2.46f,.896f},{.848f,2.46f,.996f}},
        {"bus",    {.850f,-5.36f,.689f}, {.780f,-5.38f,.882f}, {1.026f,5.37f,.775f},{1.026f,5.37f,.955f},{1.026f,5.37f,1.120f}},
        {"lorry",  {.660f,-3.46f,.570f}, {.829f,-3.46f,.570f}, {.942f,3.38f,.515f},{.808f,3.38f,.515f},{.665f,3.38f,.515f}}
    };
    const Set* l=&sets[0]; // The police cruiser uses the sedan's body.
    for(const auto& entry:sets)if(c.model==entry.model){l=&entry;break;}
    const Frame f=worldFrame(c);
    const Vec to=Vec{x,y,z}-f.p;
    const float k=-f.y.dot(to)/std::max(.01f,std::sqrt(to.dot(to)));
    // Close by you see the bulb behind its glass; only from further off is a lamp one blinding spot.
    const float t=std::clamp((std::sqrt(to.dot(to))-4)/14,0.f,1.f),hot=.014f+.041f*t*t*(3-2*t);
    const auto* hurt=hurtOf(c);
    for(float side:{-1.f,1.f}){
        // which: of crash::Harm::lamps, the left one of the pair.
        auto add=[&](int which,Vec p,float ahead,float size,Vec color,float halo){
            p.x*=side;
            if(hurt){ // each where it is now, as bright as it still is
                const size_t i=size_t(which+(side>0?0:1));
                p=place(hurt->lamps[i]);
                color=color*hurt->harm.lamps[i];
            }
            const Vec at=f.p+f.apply({p.x,p.y+ahead,p.z});
            out.push_back({{at.x,at.y,at.z},size,{color.x,color.y,color.z},halo});
        };
        if(c.lights>0 && k>0)add(0,l->head,-.05f,hot,Vec{1,.86f,.62f}*(c.lights*k*k*k*1.6f),.35f+std::pow(k,8.f));
        if(c.lights>0 && k<0)add(4,l->tail,.05f,.045f,Vec{1,.05f,.02f}*(-.085f*k),.40f);
        if(c.brake>0 && k<0)add(6,l->brake,.05f,.055f,Vec{1,.05f,.02f}*(-.55f*k),.5f);
        if(c.blink==2 || c.blink*side<0)add(k>0?2:8,k>0?l->front:l->rear,k>0?-.05f:.05f,.04f,Vec{1,.42f,.03f}*.3f,.35f);
    }
}

void load(sg_pixel_format hdr,int samples){
    geometry();
    looseThings();
    s.air.load();
    s.roof=readAsset("shelter.bin");
    bent::load();
    s.maps[VIEW_cabins].load("v-cabin.array",true);
    s.maps[VIEW_trimNormals].load("v-normal.array",true);
    s.maps[VIEW_panoramas].load("v-street.array",true,true); // light itself, filtered as light
    s.maps[VIEW_coach].load("v-halden_sheet.tex",false);
    s.maps[VIEW_cockpit].load("v-halden_more.tex",false);
    s.maps[VIEW_traffic].load("v-traffic_sheet.tex",false);
    s.maps[VIEW_upholstery].load("v-trim.array",true);
    sg_sampler_desc wrap{};
    wrap.mag_filter=wrap.min_filter=wrap.mipmap_filter=SG_FILTER_LINEAR;
    wrap.wrap_u=wrap.wrap_v=SG_WRAP_REPEAT;
    wrap.max_anisotropy=8;          // the roof lining is seen along its length
    s.wrap=sg_make_sampler(wrap);
    wrap.max_anisotropy=1;
    wrap.wrap_u=wrap.wrap_v=SG_WRAP_CLAMP_TO_EDGE;
    s.leafed=sg_make_sampler(wrap);
    wrap.max_anisotropy=4;
    s.sheeted=sg_make_sampler(wrap);
    wrap.max_anisotropy=1;
    wrap.mag_filter=wrap.min_filter=wrap.mipmap_filter=SG_FILTER_NEAREST;
    s.exact=sg_make_sampler(wrap);
    auto backend=sg_query_backend();
    const sg_shader_desc* desc[]={auto_paint_shader_desc(backend),auto_glass_shader_desc(backend),
                                  auto_mark_shader_desc(backend),auto_paint_cut_shader_desc(backend),
                                  bent_paint_shader_desc(backend),bent_glass_shader_desc(backend)};
    for(int i=0;i<6;i++){
        sg_pipeline_desc p{};
        p.shader=s.shaders[i]=sg_make_shader(desc[i]);
        check(sg_query_shader_state(p.shader)==SG_RESOURCESTATE_VALID,"Vehicle shader failed");
        p.sample_count=samples;
        p.depth.pixel_format=SG_PIXELFORMAT_DEPTH;
        p.depth.compare=SG_COMPAREFUNC_LESS_EQUAL;
        p.depth.write_enabled=i==0 || i==3 || i==4;
        p.colors[0].pixel_format=hdr;
        if(i==1 || i==2 || i==5){
            auto& b=p.colors[0].blend;
            b.enabled=true;
            b.src_factor_rgb=SG_BLENDFACTOR_ONE;
            b.dst_factor_rgb=SG_BLENDFACTOR_ONE_MINUS_SRC_ALPHA;
        }
        if(i==2) p.primitive_type=SG_PRIMITIVETYPE_TRIANGLE_STRIP;
        else {
            p.index_type=SG_INDEXTYPE_UINT32;
            p.layout.buffers[0].stride=48;
            p.layout.attrs[0].format=SG_VERTEXFORMAT_FLOAT3;
            p.layout.attrs[1].format=SG_VERTEXFORMAT_BYTE4N;
            p.layout.attrs[2].format=SG_VERTEXFORMAT_FLOAT2;
            p.layout.attrs[3].format=SG_VERTEXFORMAT_HALF4;
            p.layout.attrs[4].format=SG_VERTEXFORMAT_UBYTE4N;
            p.layout.attrs[5].format=SG_VERTEXFORMAT_UBYTE4N;
            p.layout.attrs[6].format=SG_VERTEXFORMAT_USHORT2N;
            p.layout.attrs[7].format=SG_VERTEXFORMAT_UBYTE4N;
        }
        s.pipelines[i]=sg_make_pipeline(p);
        check(sg_query_pipeline_state(s.pipelines[i])==SG_RESOURCESTATE_VALID,"Vehicle pipeline failed");
    }
    {
        sg_pipeline_desc p{};
        p.shader=s.ridden=sg_make_shader(auto_rider_shader_desc(backend));
        p.sample_count=samples;p.colors[0].pixel_format=hdr;p.index_type=SG_INDEXTYPE_UINT32;
        p.depth.pixel_format=SG_PIXELFORMAT_DEPTH;p.depth.compare=SG_COMPAREFUNC_LESS_EQUAL;p.depth.write_enabled=true;
        p.layout.buffers[0].stride=48;
        p.layout.attrs[0].format=p.layout.attrs[1].format=SG_VERTEXFORMAT_FLOAT3;p.layout.attrs[1].offset=12;
        p.layout.attrs[2].format=p.layout.attrs[3].format=SG_VERTEXFORMAT_FLOAT2;p.layout.attrs[2].offset=24;p.layout.attrs[3].offset=40;
        s.riding=sg_make_pipeline(p);
        check(sg_query_pipeline_state(s.riding)==SG_RESOURCESTATE_VALID,"Rider pipeline failed");
    }
    for(int i=0;i<2;i++){
        sg_pipeline_desc p{};
        p.shader=s.shaded[i]=sg_make_shader(i?bent_beam_shader_desc(backend):auto_beam_shader_desc(backend));
        rays::caster(p);
        p.index_type=SG_INDEXTYPE_UINT32;
        p.layout.buffers[0].stride=48;
        p.layout.attrs[0].format=SG_VERTEXFORMAT_FLOAT3;
        p.layout.attrs[1].format=SG_VERTEXFORMAT_BYTE4N;
        p.layout.attrs[1].offset=12;
        if(i){p.layout.attrs[2].format=SG_VERTEXFORMAT_UBYTE4N;p.layout.attrs[2].offset=44;}
        for(int k=i;k<4;k+=2){
            if(k>1)p.depth.bias=p.depth.bias_slope_scale=p.depth.bias_clamp=0;
            s.shades[k]=sg_make_pipeline(p);
            check(sg_query_pipeline_state(s.shades[k])==SG_RESOURCESTATE_VALID,"Vehicle shadow failed");
        }
    }
}

void draw(const float* eye,const float* right,const float* front,const float* up,
          const Car& mine,const std::vector<Car>& others,float mirrorZ,sg_view previousScene,bool rearPass,bool ultra,sg_view previousBroad){
    const Rider rides=rider;
    rider.there=false;              // for this picture only
    if(s.models.empty()) return;
    s.visible.clear();
    s.bolts.clear();
    const bool mirror=up[3]<0;
    // Only sample the previous resolved scene if the same cabin and drawable
    // survived this frame. Resizing, switching cameras or jumping resets it.
    bool history=false;
    if(!mirror && !rearPass){
        Vec at{eye[0],eye[1],eye[2]};
        Vec shift=at-s.lastEye;
        const bool steady=previousScene.id && shift.dot(shift)<9.f && s.lastForward.dot(front)>.94f &&
            eye[3]>=s.historyTime && eye[3]-s.historyTime<.125f;
        history=mine.view==1 && s.history.id==previousScene.id && steady;
        s.history=mine.view==1?previousScene:sg_view{};
        s.shown=steady?previousScene:sg_view{};     // broken glass shows it whoever looks
        s.lastEye=at; s.lastForward={front[0],front[1],front[2]}; s.historyTime=eye[3];
    }
    else s.shown={};
    glints({eye[0],eye[1],eye[2]});
    const float far=std::sqrt(front[0]*front[0]+front[1]*front[1]+front[2]*front[2]); // not 1 for a mirror's eye: its near plane is the glass
    auto include=[&](const Car& c,bool player){
        Vec delta{c.x-eye[0],c.y-eye[1],c.z+1.f-eye[2]};
        float d2=delta.dot(delta);
        float z=delta.dot(front);
        float radius=c.model=="bus"?6.f:c.model=="lorry"?4.f:3.f;
        if(d2>(mirror?110.f*110.f:185.f*185.f))return;
        if(z < -radius*far || std::abs(delta.dot(right))*right[3]>z+radius*(far+right[3])){
            // Out of sight itself, but the pool of its lamps on the road before it may not be.
            if(mirror || c.lights<=0 || player)return;
            const Vec pool=delta+axles(c).y*-(radius+7.f);
            if(pool.dot(front) < -9*far || std::abs(pool.dot(right))*right[3]>pool.dot(front)+9*(far+right[3]))return;
        }
        auto model=std::find_if(s.models.begin(),s.models.end(),[&](const Model& m){return c.model==m.name;});
        if(model==s.models.end()) return;
        auto& item=s.visible.emplace_back();
        item.car=&c; item.model=&*model; item.distance=d2; item.frame=worldFrame(c);
        item.bent=bent::of(player?-1:c.driverId);
        auto& pose=item.pose;
        std::copy_n(eye,4,pose.eyeTime); std::copy_n(right,4,pose.camRight);
        std::copy_n(front,4,pose.camFront); std::copy_n(up,4,pose.camUp);
        pose.plane[0]=mirrorZ;
        articulate(item);
        lights(item,player,mine,others,rearPass);
        if(ultra && !mirror && !rearPass && d2<24*24)item.light.probes[0]=1;
        if(player && history) item.light.probes[3]=sg_query_features().origin_top_left?-1.f:1.f;
    };
    include(mine,true);
    for(const auto& c:others) include(c,false);
    s.looseVisible.clear();
    for(const auto& p:props){
        const Vec at{p.at[0],p.at[1],p.at[2]},delta=at-Vec{eye[0],eye[1],eye[2]};
        const float d2=delta.dot(delta),z=delta.dot(front);
        if(d2>(mirror?40.f*40.f:75.f*75.f) || z<-far || std::abs(delta.dot(right))*right[3]>z+far+right[3] ||
           p.kind<0 || p.kind>=int(s.looseModels.size()))continue;
        auto& item=s.looseVisible.emplace_back();
        item.model=&s.looseModels[size_t(p.kind)];item.prop=&p;item.distance=d2;
        std::copy_n(eye,4,item.pose.eyeTime);std::copy_n(right,4,item.pose.camRight);
        std::copy_n(front,4,item.pose.camFront);std::copy_n(up,4,item.pose.camUp);
        item.pose.plane[0]=mirrorZ;
        // The light on it is worked out as for a small car without lamps.
        Car plain;
        plain.model=item.model->name;plain.x=at.x;plain.y=at.y;plain.z=at.z;plain.wipePhase=2;
        Instance one{nullptr,&plain,d2,{{p.axes[0][0],p.axes[0][1],p.axes[0][2]},{p.axes[1][0],p.axes[1][1],p.axes[1][2]},
                     {p.axes[2][0],p.axes[2][1],p.axes[2][2]},at},item.pose,{}};
        const Frame& f=one.frame;
        put(one.pose.joints[0],{f.x.x,f.y.x,f.z.x},f.p.x);
        put(one.pose.joints[1],{f.x.y,f.y.y,f.z.y},f.p.y);
        put(one.pose.joints[2],{f.x.z,f.y.z,f.z.z},f.p.z);
        lights(one,false,mine,others,rearPass);
        item.pose=one.pose;item.light=one.light;
    }
    if(s.visible.empty() && s.looseVisible.empty()) return;
    std::sort(s.visible.begin(),s.visible.end(),[](const auto& a,const auto& b){return a.distance<b.distance;});
    if(!mirror){
        sg_apply_pipeline(s.pipelines[2]);
        for(auto& item:s.visible) marks(item);
        for(auto& item:s.looseVisible) if(item.prop->grounded) shadow(item);
    }
    sg_bindings b{};
    b.vertex_buffers[0]=s.vertices;
    b.index_buffer=s.indices;
    b.samplers[SMP_wrapped]=s.wrap;
    b.views[VIEW_waterSheet]=glass::waterSheet();
    b.views[VIEW_waterSmaller]=glass::waterSmaller();
    b.views[VIEW_panoramas]=panoramas();
    auto paint=b;
    paint.samplers[SMP_sheeted]=s.sheeted;
    for(int i=1;i<5;i++)paint.views[i]=s.maps[i].view;
    paint.views[VIEW_cabins]=s.maps[VIEW_cabins].view;
    paint.views[VIEW_trimNormals]=s.maps[VIEW_trimNormals].view;
    paint.views[VIEW_rearStreet]=!rearPass && !mirror && s.rear.id ? s.rear:s.maps[VIEW_upholstery].view;
    rays::bind(paint,panoramas());
    b.views[VIEW_lastScene]=history?previousScene:s.maps[VIEW_coach].view;
    b.views[VIEW_broadScene]=history && previousBroad.id?previousBroad:s.maps[VIEW_coach].view;
    b.views[VIEW_grime]=glass::grime();
    // A car that is bent, and what shows under its bonnet. Finer where the native
    // game is: up to ten metres, and never in the wet road.
    const auto folded=[&](const Instance& e,bool glass){
        const int id=e.car==&mine?-1:e.car->driverId;
        const bool fine=!mirror && e.distance<100;
        const auto& art=bent::art();
        for(int bay=0;bay<(e.bent->bayPivots?2:1);bay++){
            const auto& runs=bent::runs(id,bay,glass,fine);
            if(runs.empty())continue;
            auto own=glass?b:paint;
            own.vertex_buffers[0]=bay?e.bent->bayVertices:e.bent->vertices;
            own.index_buffer=bay?e.bent->bayIndices:e.bent->indices;
            own.views[VIEW_places]=bay?e.bent->bayPlaces:e.bent->places;
            own.samplers[SMP_placed]=s.exact;own.samplers[SMP_leafed]=s.leafed;
            if(glass){
                own.views[VIEW_cracks]=art.crack;own.views[VIEW_crumbs]=art.crumbs;
                if(s.shown.id)own.views[VIEW_lastScene]=s.shown;
            }else{
                own.views[VIEW_scuffs]=art.scuffs;own.views[VIEW_skinWay]=e.bent->way;own.views[VIEW_skinHurt]=e.bent->hurts;
                if(bay){own.views[VIEW_upholstery]=art.color;own.views[VIEW_trimNormals]=art.shape;}
            }
            sg_apply_pipeline(s.pipelines[glass?5:4]);
            sg_apply_bindings(own);
            bind(UB_bent_transform,s.bolts[e.bolts+size_t(bay)]);
            auto light=e.light;
            if(bay){light.weather[1]=0;light.headlamp[0][3]=0;} // its shade is its own, not the cabin's
            bind(UB_car_light,light);
            bind(UB_bent_harm,harm(e,bay));
            for(const auto& run:runs)sg_draw(run.first,run.count,1);
        }
    };
    if(rides.there)for(const auto& e:s.visible){
        if(e.car!=&mine)continue;
        rider_pose_t pose{};
        std::copy_n(e.pose.eyeTime,4,pose.eyeTime);std::copy_n(e.pose.camRight,4,pose.camRight);
        std::copy_n(e.pose.camFront,4,pose.camFront);std::copy_n(e.pose.camUp,4,pose.camUp);
        std::copy_n(e.pose.plane,4,pose.plane);std::copy_n(rides.posture,4,pose.posture);
        const Frame& f=e.frame;
        put(pose.seatX,{f.x.x,f.y.x,f.z.x},f.p.x);put(pose.seatY,{f.x.y,f.y.y,f.z.y},f.p.y);put(pose.seatZ,{f.x.z,f.y.z,f.z.z},f.p.z);
        sg_apply_pipeline(s.riding);
        for(const auto& piece:rides.pieces){
            if(!piece.count)continue;
            sg_bindings own{};
            own.vertex_buffers[0]=rides.vertices;own.index_buffer=rides.indices;
            own.samplers[SMP_wrapped]=s.wrap;own.samplers[SMP_sheeted]=s.sheeted;
            own.views[VIEW_waterSheet]=glass::waterSheet();own.views[VIEW_waterSmaller]=glass::waterSmaller();
            own.views[VIEW_panoramas]=panoramas();
            own.views[VIEW_wornColor]=piece.color;own.views[VIEW_wornShape]=piece.shape;own.views[VIEW_wornFolds]=rides.folds;
            sg_apply_bindings(own);
            bind(UB_rider_pose,pose);bind(UB_car_light,e.light);
            bind(UB_rider_look,rider_look_t{{piece.metal?1.f:0.f,0,0,0}});
            sg_draw(piece.first,piece.count,1);
        }
    }
    if(!mirror){ // the mirror clips at its plane, so there everything may leave holes
        sg_apply_pipeline(s.pipelines[0]);
        sg_apply_bindings(paint);
        for(const auto& e:s.visible){
            const auto& m=*e.model;
            const auto edge=s.holes[std::size_t(&m-s.models.data())];
            if(edge==m.start || e.bent)continue;
            bind(UB_car_transform,e.pose);
            bind(UB_car_light,e.light);
            sg_draw(m.start,edge-m.start,1);
        }
    }
    for(int i=0;i<2;i++) {
        sg_apply_pipeline(s.pipelines[i==0?3:1]);
        sg_apply_bindings(i==0?paint:b);
        for(size_t j=0;j<s.visible.size();++j){
            auto& e=s.visible[i==0?j:s.visible.size()-1-j];
            const auto& m=*e.model;
            if(i==1 && (m.glass==m.end || e.distance>95.f*95.f)) continue;
            if(e.bent){
                folded(e,i==1);
                sg_apply_pipeline(s.pipelines[i==0?3:1]);
                sg_apply_bindings(i==0?paint:b);
                continue;
            }
            const auto from=i==1?m.glass:mirror?m.start:s.holes[std::size_t(&m-s.models.data())],to=i==1?m.end:m.glass;
            if(from==to)continue;
            bind(UB_car_transform,e.pose);
            bind(UB_car_light,e.light);
            sg_draw(from,to-from,1);
        }
        if(s.looseVisible.empty())continue;
        auto own=i==0?paint:b;
        own.vertex_buffers[0]=s.looseVertices;own.index_buffer=s.looseIndices;
        if(i==0){
            own.views[VIEW_upholstery]=s.looseMaps[0].view;
            own.views[VIEW_trimNormals]=s.looseMaps[1].view;
            own.views[VIEW_traffic]=s.looseMaps[2].view;
        }
        sg_apply_bindings(own);
        for(auto& e:s.looseVisible){
            const auto& m=*e.model;
            const auto from=i==0?m.start:m.glass,to=i==0?m.glass:m.end;
            if(from==to)continue;
            bind(UB_car_transform,e.pose);
            bind(UB_car_light,e.light);
            sg_draw(int(from),int(to-from),1);
        }
    }
}

void release(){
    bent::release();
    sg_destroy_sampler(s.exact);sg_destroy_sampler(s.leafed);
    for(auto& map:s.looseMaps)if(map.image.id){sg_destroy_view(map.view);sg_destroy_image(map.image);}
    sg_destroy_buffer(s.looseVertices);sg_destroy_buffer(s.looseIndices);
    for(auto& map:s.maps)if(map.image.id){sg_destroy_view(map.view);sg_destroy_image(map.image);}
    sg_destroy_buffer(s.vertices); sg_destroy_buffer(s.indices); sg_destroy_sampler(s.wrap);
    for(auto p:s.pipelines) sg_destroy_pipeline(p);
    for(auto shader:s.shaders) sg_destroy_shader(shader);
    sg_destroy_pipeline(s.riding);sg_destroy_shader(s.ridden);
    for(auto p:s.shades)sg_destroy_pipeline(p);
    for(auto shader:s.shaded)sg_destroy_shader(shader);
    s=State{};
}
}
