#include "vehicles.hpp"
#include "drive.hpp"
#include "glass.hpp"
#include "rays.hpp"
#include "assets.hpp"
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
    Pivot joints[20];
};
struct Point {float x,y,z,w;};
struct Box {Vec low,high;};
static_assert(sizeof(Model)==508 && sizeof(Point)==16);
struct Instance {
    const Model* model;
    const Car* car;
    float distance;
    Frame frame;
    car_transform_t pose;
    car_light_t light;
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
    void load(const char* path,bool array){load(path,Reader{readAsset(path)},array);}
    void load(const char* path,Reader reader,bool array){
        auto w=reader.number(),h=reader.number(),levels=reader.number(),layers=array?reader.number():1;
        check(w>0 && w<=2048 && h>0 && h<=2048 && levels>0 && levels<=12 && layers>0 && layers<=256,path);
        std::size_t n=0;
        for(unsigned i=0;i<levels;i++) n+=std::size_t(4)*std::max(w>>i,1u)*std::max(h>>i,1u)*layers;
        check(n==reader.bytes.size()-reader.at,path);
        sg_image_desc img{};
        img.type=array?SG_IMAGETYPE_ARRAY:SG_IMAGETYPE_2D;
        img.width=int(w); img.height=int(h); img.num_mipmaps=int(levels); img.num_slices=int(layers);
        img.pixel_format=SG_PIXELFORMAT_RGBA8; img.label=path;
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
        for(int k=0;k<6;++k){
            auto at=[&](int dx,int dy){
                auto i=12*((b+dy)*nx+a+dx)+k;
                return field[i]*(1-up)+field[i+6]*up;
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
    sg_pipeline pipelines[4]{}; // body, glass, marks, and what of the body has holes in it
    sg_shader shaders[4]{};
    sg_buffer vertices{},indices{};
    // What can be knocked over, with a street sheet and scans of its own.
    std::vector<LooseModel> looseModels;
    std::vector<LooseItem> looseVisible;
    sg_buffer looseVertices{},looseIndices{};
    Map looseMaps[3];
    sg_sampler wrap{};
    Map maps[10];
    Air air;
    Trim trim;
    sg_view rear{};
    float hand=0;
    int station=0;
    sg_view history{};
    Vec lastEye{}, lastForward{};
    float historyTime=-1;
    std::vector<Model> models;
    std::vector<std::uint32_t> holes; // where in each model's body the triangles with holes begin
    std::vector<Point> lamps,probes;
    std::vector<Box> boxes;
    std::vector<Instance> visible;
    float lastTime=-1,stroke=0,strokeDuration=.58f,pause=0;
} s;

// CAR2 groups the glass and crank with the driver's door (joint 13).
// Split them into two extra pose slots at upload, leaving the pack unchanged.
void splitDoor(unsigned char* vertices,size_t count){
    for(size_t i=0;i<count;i++){
        auto v=vertices+48*i;
        auto& joint=v[15];
        if(joint!=13)continue;
        if(v[36]==2){joint=20;continue;} // Car glass
        // The plastic arm and chrome handle share this bounding box with
        // the rough rubber mounting ring, which must stay on the door.
        if(v[32]>127)continue;
        Vec p;
        std::memcpy(&p,v,sizeof p);
        if(p.x>.750f && p.x<.796f && p.y>-.377f && p.y<-.263f && p.z>.540f && p.z<.630f)
            joint=21;
    }
}

void geometry(){
    Reader file{readAsset("vehicles.bin")};
    check(std::memcmp(file.take(4),"CAR2",4)==0,"Incorrect vehicle geometry version");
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
            const auto sheet=vertices[std::size_t(t[0])*48+38];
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
    check(std::memcmp(file.take(4),"LOO1",4)==0,"Incorrect loose things. Run tools/cook_loose.py");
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
template<std::size_t N> auto closest(const std::vector<Point>& points,Vec p){
    struct Entry {float d2; Point point;};
    std::array<Entry,N> result{};
    for(auto& e:result) e.d2=1e20f;
    for(auto q:points){
        Vec d=p-Vec{q.x,q.y,q.z};
        float d2=d.dot(d);
        if(d2>=result[N-1].d2) continue;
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
    float angles[20]={0,0,0,0,0,-15*c.steer,
        -1.5f*pi*std::min(1.f,std::abs(c.speed)*2.237f/120),
        -1.5f*pi*std::min(1.f,c.rpm/7000),-c.wiper*pi*.5f,-c.wiper*pi*.5f,
        -t.sway[0],deg*t.along,deg*17*t.hand,-c.door*1.08f,
        0,-deg*280*t.volume,-deg*140*(t.tune+1),deg*11*t.wiping,
        c.dome>.02f?deg*14:0,deg*28*std::min(1.f,c.door*3)};
    int num=c.individual || c.model=="halden" ? 22:5;
    for(int i=0;i<num;++i){
        Frame f=e.frame;
        if(i>=20){
            Frame door=rotate(e.model->joints[13],angles[13]);
            Frame part=i==20?driverWindow(c.window):
                rotate({{.7977f,-.288f,.565f},{-1,0,0}},deg*1150*c.window);
            f=f*door*part;
        } else if(i>0 && i<=4){
            Pivot pivot=e.model->joints[i];
            auto tire=c.individual?c.tires[i-1]:Car::Tire{i<3?c.steer:0.f,c.spin,0.f};
            Frame joint=rotate({pivot.p,{0,0,1}},-tire.steer)*rotate(pivot,tire.spin);
            joint.p.z+=tire.travel;
            f=axles(c)*joint;
        } else if(i>4){
            Pivot pivot=e.model->joints[i];
            Frame joint=rotate(pivot,angles[i]);
            if(i==10)joint=rotate({pivot.p,{1,0,0}},t.sway[1])*joint;
            if(i==11)joint=joint*rotate({pivot.p,{0,1,0}},deg*t.across);
            if(i==14)joint.p.x=-.045f*t.tune;
            if(i==19)joint=rotate(e.model->joints[13],angles[13])*joint;
            f=f*joint;
        }
        auto matrix=e.pose.joints+i*3;
        put(matrix[0],{f.x.x,f.y.x,f.z.x},f.p.x);
        put(matrix[1],{f.x.y,f.y.y,f.z.y},f.p.y);
        put(matrix[2],{f.x.z,f.y.z,f.z.z},f.p.z);
    }
}
void lights(Instance& e,bool mine,const std::vector<Car>& others,bool rearPass){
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
    Vec roof{c.x,c.y,c.z+1.35f};
    auto probes=closest<2>(s.probes,roof);
    float w=std::max(0.f,1.f-(std::sqrt(probes[1].d2)-std::sqrt(probes[0].d2))*.125f);
    float blend=.5f*w*w*(3-2*w);
    put(q.probes,{0,c.window,blend},0);
    for(int k=0;k<2;k++){
        auto probe=probes[k].point;
        auto& box=s.boxes[size_t(probe.w)];
        put(q.probeAt[k],{probe.x,probe.y,probe.z},probe.w);
        put(q.probeLow[k],box.low,0);
        put(q.probeHigh[k],box.high,0);
    }
    int i=0;
    for(auto v:closest<4>(s.lamps,roof)) std::memcpy(q.bulbs[i++],&v.point,16);
    if(!mine)return;
    glass::blade(0,q.blade[0]);glass::blade(1,q.blade[1]);
    // The ten brightest things about: each is a point of light in every drop.
    static std::vector<Glow> shining;
    shining.clear();
    for(auto& l:s.lamps){
        bool tall=l.w>.5f;
        shining.push_back({{l.x,l.y,l.z},.05f,{tall?1.3f:1.f,tall?.65f:.36f,tall?.221f:.085f},1});
    }
    for(auto& car:others)flares(car,f.p.x,f.p.y,f.p.z+1.1f,shining);
    auto power=[&](const Glow& g){
        Vec to=Vec{g.at[0],g.at[1],g.at[2]}-f.p;
        return std::max({g.color[0],g.color[1],g.color[2]})*g.size*g.size/(4+to.dot(to));
    };
    auto most=std::min(shining.size(),size_t(10));
    std::partial_sort(shining.begin(),shining.begin()+most,shining.end(),[&](auto& a,auto& b){return power(a)>power(b);});
    for(size_t k=0;k<most;k++){
        auto& g=shining[k];
        put(q.glint[k],{g.at[0],g.at[1],g.at[2]},g.size);
        put(q.glow[k],{g.color[0],g.color[1],g.color[2]},0);
    }
    float flip=!rearPass && c.view==1 && q.weather[2]>0 && s.rear.id ?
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
        for(auto& l:s.lamps)incoming({l.x,l.y,l.z},l.w>.5f?Vec{95,47.5f,16.15f}:Vec{40,12.8f,1.2f});
        for(auto& b:q.headlamp)if(b[3]>0)incoming({b[0],b[1],b[2]},Vec{1,.86f,.66f}*b[3]);
        put(q.bounce[k],amount,0);
    }
}
void marks(const Instance& e){
    auto& c=*e.car;
    auto& pose=e.pose;
    car_marks_t u{};
    std::copy_n(pose.eyeTime,4,u.markEye);
    std::copy_n(pose.camRight,4,u.markRight);
    std::copy_n(pose.camFront,4,u.markFront);
    std::copy_n(pose.camUp,4,u.markUp);
    const bool bus=c.model=="bus", lorry=c.model=="lorry";
    const Frame flat=axles(c);
    put(u.origin,flat.p+Vec{0,0,.024f},0);
    put(u.side,flat.x,bus?1.28f:lorry?1.1f:.89f);
    put(u.ahead,flat.y*(-1),bus?5.42f:lorry?3.48f:c.model=="hatch"?1.75f:2.25f);
    put(u.energy,{c.lights,c.brake*c.lights,.8f},0);
    bind(UB_car_marks,u);
    bool player=e.light.weather[1]>.5f;
    sg_draw(0,4,c.lights>0 && !player?3:(c.brake+c.lights>0?2:1));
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
void rearView(sg_view texture){s.rear=texture;}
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

Car player(const Drive& d,float time){
    Car c;
    const auto& a=d.car;
    c.x=a.x; c.y=a.y; c.z=a.z; c.yaw=a.yaw; c.pitch=a.pitch; c.roll=a.roll;
    c.speed=a.speed; c.steer=a.steer; c.spin=a.spin;
    const bool running=d.driving && !d.cold;
    c.gear=running?a.gear:0;
    c.rpm=running?a.rpm:0;
    c.lights=!d.cold && (d.driving || std::hypot(d.camera.x-c.x,d.camera.y-c.y)<32)?1:0;
    c.brake=running && a.braking?1:0;
    c.window=std::clamp(d.window,0.f,1.f);
    c.view=d.driving?d.view:0;
    c.individual=true;
    for(int i=0;i<4;i++) c.tires[i]={a.wheels[i].steer,a.wheels[i].turned,a.wheels[i].travel};
    // Advance once per visible frame, never once per mirror. Finish each
    // sweep before changing the interval so acceleration cannot snap a blade.
    const bool cut=s.lastTime<0 || time<s.lastTime || time-s.lastTime>.25f;
    if(cut){s.trim={};s.stroke=0;s.pause=0;}
    const float dt=cut?0:std::clamp(time-s.lastTime,0.f,.1f);
    c.door=d.doorSwing(); // Glass, handle and winder share its hinge.
    c.dome=std::clamp(std::max(d.lamp,c.door*3),0.f,1.f);
    s.lastTime=time;
    if(s.stroke>0) {
        s.stroke+=dt/s.strokeDuration;
        if(s.stroke>=2){s.stroke=0;s.pause=0;}
    } else {
        s.pause+=dt;
        float v=std::abs(c.speed);
        if(d.wipersReady() && s.pause>(v<3?1.7f:v<19?.12f:0.f)){
            s.strokeDuration=v<3?.72f:v<19?.58f:.40f;
            s.stroke=.0001f;
        }
    }
    c.wipePhase=s.stroke>0?s.stroke:2+s.pause/s.strokeDuration;
    c.wiper=.5f-.5f*std::cos(s.stroke*pi);
    if(dt>0)s.trim.step(c,d,dt,s.hand,s.station);
    return c;
}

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
    put(out[0],frame.apply(local)+frame.p,glow);
    local.x=-local.x;
    put(out[1],frame.apply(local)+frame.p,glow);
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
    for(float side:{-1.f,1.f}){
        auto add=[&](Vec p,float ahead,float size,Vec color,float halo){
            const Vec at=f.p+f.apply({p.x*side,p.y+ahead,p.z});
            out.push_back({{at.x,at.y,at.z},size,{color.x,color.y,color.z},halo});
        };
        if(c.lights>0 && k>0)add(l->head,-.05f,.055f,Vec{1,.86f,.62f}*(c.lights*k*k*k*1.6f),.35f+std::pow(k,8.f));
        if(c.lights>0 && k<0)add(l->tail,.05f,.045f,Vec{1,.05f,.02f}*(-.085f*k),.40f);
        if(c.brake>0 && k<0)add(l->brake,.05f,.055f,Vec{1,.05f,.02f}*(-.55f*k),.5f);
        if(c.blink==2 || c.blink*side<0)add(k>0?l->front:l->rear,k>0?-.05f:.05f,.04f,Vec{1,.42f,.03f}*.3f,.35f);
    }
}

void load(sg_pixel_format hdr,int samples){
    geometry();
    looseThings();
    s.air.load();
    s.maps[VIEW_cabins].load("v-cabin.array",true);
    s.maps[VIEW_trimNormals].load("v-normal.array",true);
    s.maps[VIEW_panoramas].load("v-probes.array",true);
    s.maps[VIEW_coach].load("v-halden_sheet.tex",false);
    s.maps[VIEW_cockpit].load("v-halden_more.tex",false);
    s.maps[VIEW_traffic].load("v-traffic_sheet.tex",false);
    s.maps[VIEW_upholstery].load("v-trim.array",true);
    sg_sampler_desc wrap{};
    wrap.mag_filter=wrap.min_filter=wrap.mipmap_filter=SG_FILTER_LINEAR;
    wrap.wrap_u=wrap.wrap_v=SG_WRAP_REPEAT;
    s.wrap=sg_make_sampler(wrap);
    auto backend=sg_query_backend();
    const sg_shader_desc* desc[]={auto_paint_shader_desc(backend),auto_glass_shader_desc(backend),
                                  auto_mark_shader_desc(backend),auto_paint_cut_shader_desc(backend)};
    for(int i=0;i<4;i++){
        sg_pipeline_desc p{};
        p.shader=s.shaders[i]=sg_make_shader(desc[i]);
        check(sg_query_shader_state(p.shader)==SG_RESOURCESTATE_VALID,"Vehicle shader failed");
        p.sample_count=samples;
        p.depth.pixel_format=SG_PIXELFORMAT_DEPTH;
        p.depth.compare=SG_COMPAREFUNC_LESS_EQUAL;
        p.depth.write_enabled=i==0 || i==3;
        p.colors[0].pixel_format=hdr;
        if(i==1 || i==2){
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
}

void draw(const float* eye,const float* right,const float* front,const float* up,
          const Car& mine,const std::vector<Car>& others,float mirrorZ,sg_view previousScene,bool rearPass,bool ultra){
    if(s.models.empty()) return;
    s.visible.clear();
    const bool mirror=up[3]<0;
    // Only sample the previous resolved scene if the same cabin and drawable
    // survived this frame. Resizing, switching cameras or jumping resets it.
    bool history=false;
    if(!mirror && !rearPass){
        Vec at{eye[0],eye[1],eye[2]};
        Vec shift=at-s.lastEye;
        history=mine.view==1 && previousScene.id && s.history.id==previousScene.id &&
            shift.dot(shift)<9.f && s.lastForward.dot(front)>.94f &&
            eye[3]>=s.historyTime && eye[3]-s.historyTime<.125f;
        s.history=mine.view==1?previousScene:sg_view{};
        s.lastEye=at; s.lastForward={front[0],front[1],front[2]}; s.historyTime=eye[3];
    }
    auto include=[&](const Car& c,bool player){
        Vec delta{c.x-eye[0],c.y-eye[1],c.z+1.f-eye[2]};
        float d2=delta.dot(delta);
        float z=delta.dot(front);
        float radius=c.model=="bus"?6.f:c.model=="lorry"?4.f:3.f;
        if(d2>(mirror?110.f*110.f:185.f*185.f) || z < -radius ||
           std::abs(delta.dot(right))*right[3]>z+radius*(1+right[3])) return;
        auto model=std::find_if(s.models.begin(),s.models.end(),[&](const Model& m){return c.model==m.name;});
        if(model==s.models.end()) return;
        auto& item=s.visible.emplace_back();
        item.car=&c; item.model=&*model; item.distance=d2; item.frame=worldFrame(c);
        auto& pose=item.pose;
        std::copy_n(eye,4,pose.eyeTime); std::copy_n(right,4,pose.camRight);
        std::copy_n(front,4,pose.camFront); std::copy_n(up,4,pose.camUp);
        pose.plane[0]=mirrorZ;
        articulate(item);
        lights(item,player,others,rearPass);
        if(ultra && !mirror && !rearPass && d2<24*24)item.light.probes[0]=1;
        if(player && history) item.light.probes[3]=sg_query_features().origin_top_left?-1.f:1.f;
    };
    if(!rearPass)include(mine,true);
    for(const auto& c:others) include(c,false);
    s.looseVisible.clear();
    for(const auto& p:props){
        const Vec at{p.at[0],p.at[1],p.at[2]},delta=at-Vec{eye[0],eye[1],eye[2]};
        const float d2=delta.dot(delta),z=delta.dot(front);
        if(d2>(mirror?40.f*40.f:75.f*75.f) || z<-1 || std::abs(delta.dot(right))*right[3]>z+1+right[3] ||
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
        lights(one,false,others,rearPass);
        item.pose=one.pose;item.light=one.light;
    }
    if(s.visible.empty() && s.looseVisible.empty()) return;
    std::sort(s.visible.begin(),s.visible.end(),[](const auto& a,const auto& b){return a.distance<b.distance;});
    if(!mirror){
        sg_apply_pipeline(s.pipelines[2]);
        for(auto& item:s.visible) if(item.distance<78.f*78.f) marks(item);
        for(auto& item:s.looseVisible) if(item.prop->grounded) shadow(item);
    }
    sg_bindings b{};
    b.vertex_buffers[0]=s.vertices;
    b.index_buffer=s.indices;
    b.samplers[SMP_wrapped]=s.wrap;
    b.views[VIEW_waterSheet]=glass::waterSheet();
    b.views[VIEW_panoramas]=panoramas();
    auto paint=b;
    for(int i=1;i<5;i++)paint.views[i]=s.maps[i].view;
    paint.views[VIEW_cabins]=s.maps[VIEW_cabins].view;
    paint.views[VIEW_trimNormals]=s.maps[VIEW_trimNormals].view;
    paint.views[VIEW_rearStreet]=!rearPass && !mirror && s.rear.id ? s.rear:s.maps[VIEW_coach].view;
    rays::bind(paint,panoramas());
    b.views[VIEW_lastScene]=history?previousScene:s.maps[VIEW_coach].view;
    if(!mirror){ // the mirror clips at its plane, so there everything may leave holes
        sg_apply_pipeline(s.pipelines[0]);
        sg_apply_bindings(paint);
        for(const auto& e:s.visible){
            const auto& m=*e.model;
            const auto edge=s.holes[std::size_t(&m-s.models.data())];
            if(edge==m.start)continue;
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
    for(auto& map:s.looseMaps)if(map.image.id){sg_destroy_view(map.view);sg_destroy_image(map.image);}
    sg_destroy_buffer(s.looseVertices);sg_destroy_buffer(s.looseIndices);
    for(auto& map:s.maps)if(map.image.id){sg_destroy_view(map.view);sg_destroy_image(map.image);}
    sg_destroy_buffer(s.vertices); sg_destroy_buffer(s.indices); sg_destroy_sampler(s.wrap);
    for(auto p:s.pipelines) sg_destroy_pipeline(p);
    for(auto shader:s.shaders) sg_destroy_shader(shader);
    s=State{};
}
}
