#include "bent.hpp"
#include "assets.hpp"
#include "vehicles.glsl.h"

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <future>
#include <map>
#include <stdexcept>
#include <string>

namespace bent {
using crash::V4;
using space::V3;
bool busy=false;
namespace {
constexpr int across=1024,mostJoints=256,most=8;    // cars at once: the player's and crash::wrecks others
constexpr float nose=-.74f,tail=1.18f;              // what lies before and behind bends by itself; the middle is the part that holds
constexpr std::uint32_t under=1u<<31;
using Bytes=std::vector<unsigned char>;
void check(bool good,const char* error) {if(!good)throw std::runtime_error(error);}
template<class T> T get(const unsigned char* p) {T v;std::memcpy(&v,p,sizeof v);return v;}

struct Part {std::uint8_t glass,group,zone,spare;std::uint32_t first,count;};
static_assert(sizeof(Part)==12);
// A mesh cut finer, as tools/cook_bent.py left it, with every point worked out.
struct Payload {
    int points=0;
    Bytes vertices,indices;
    std::vector<Part> parts;
    std::vector<V3> pivots;
    std::vector<std::string> names;
};
Payload fetch(const std::string& kind) {
    Payload out;
    const Bytes file=readAsset(("bent-"+kind+".bin").c_str());
    check(file.size()>=28 && !std::memcmp(file.data(),"BEN2",4),"Incorrect bent car. Run tools/cook_bent.py");
    std::uint32_t n[6];
    std::memcpy(n,file.data()+4,sizeof n);
    const std::size_t old=n[0],fresh=n[1],indices=n[2],parts=n[3],pivots=n[4],names=n[5],soft=(fresh+3)&~std::size_t(3);
    check(old && old<2000000 && fresh<2000000 && indices<6000000 && parts<1000 && pivots<100 && names<100 &&
          file.size()==28+parts*12+pivots*12+names*24+old*48+fresh*8+soft+indices*4,"Bent car out of bounds");
    const auto* p=file.data()+28;
    out.parts.resize(parts);
    std::memcpy(out.parts.data(),p,parts*12);p+=parts*12;
    for(auto& q:out.parts)check(q.first<=indices && q.count<=indices-q.first && q.zone<7 && (!names || q.group<names),"Invalid part of a bent car");
    for(std::size_t i=0;i<pivots;i++,p+=12)out.pivots.emplace_back(get<float>(p),get<float>(p+4),get<float>(p+8));
    for(std::size_t i=0;i<names;i++,p+=24) {
        check(p[23]==0,"Invalid name in a bent car");
        out.names.emplace_back(reinterpret_cast<const char*>(p));
    }
    out.points=int(old+fresh);
    out.vertices.resize((old+fresh)*48);
    auto* v=out.vertices.data();
    std::memcpy(v,p,old*48);p+=old*48;
    const auto *pairs=p,*gives=p+fresh*8;
    const auto way=[](const unsigned char* q) {return V3(float(std::int8_t(q[12])),float(std::int8_t(q[13])),float(std::int8_t(q[14])));};
    for(std::size_t i=0;i<fresh;i++) {
        const auto a=get<std::uint32_t>(pairs+i*8),c=get<std::uint32_t>(pairs+i*8+4),b=c&~under;
        check(a<old+i && b<old+i,"Invalid point of a bent car");
        auto* to=v+(old+i)*48;
        const auto *x=v+std::size_t(a)*48,*y=v+std::size_t(b)*48;
        std::memcpy(to,x,48);
        to[47]=gives[i];
        const auto face=[&](V3 w) {
            const float k[3]={w.x,w.y,w.z};
            for(int j=0;j<3;j++)to[12+j]=static_cast<unsigned char>(std::int8_t(space::clamp(std::round(k[j]*127),-127,127)));
        };
        if(c&under) { // the other side of the bonnet, seven millimetres below
            const V3 w=space::unit(way(x)),at=V3(get<float>(x),get<float>(x+4),get<float>(x+8))-w*.007f;
            std::memcpy(to,&at,12);
            face(-w);
            continue;
        }
        for(int j:{0,4,8,16,20}) {const float f=(get<float>(x+j)+get<float>(y+j))*.5f;std::memcpy(to+j,&f,4);}
        face(space::unit(way(x)+way(y)+V3(0,0,1e-4f)));
        for(int j:{35,37,39})to[j]=static_cast<unsigned char>((x[j]+y[j])/2);
        for(int j:{40,42}) {const auto l=std::uint16_t((unsigned(get<std::uint16_t>(x+j))+get<std::uint16_t>(y+j))/2);std::memcpy(to+j,&l,2);}
    }
    p+=fresh*8+soft;
    for(std::size_t i=0;i<indices;i++)check(get<std::uint32_t>(p+i*4)<old+fresh,"Invalid triangle of a bent car");
    out.indices.assign(p,p+indices*4);
    return out;
}

struct Picture {
    sg_image image{};
    sg_view view{};
    std::size_t bytes=0;
    void drop() {sg_destroy_view(view);sg_destroy_image(image);*this={};}
};
// The mesh of a kind: every bent car of it shares one.
struct Mesh {
    bool ready=false;
    int points=0;
    double used=0;
    std::size_t bytes=0;
    sg_buffer vertices{},indices{};
    std::vector<Part> parts;
    std::vector<V3> pivots;
    std::vector<std::string> names;
    std::future<Payload> coming;
    void take(Payload p) {
        points=p.points;parts=std::move(p.parts);pivots=std::move(p.pivots);names=std::move(p.names);
        sg_buffer_desc b{};
        b.data={p.vertices.data(),p.vertices.size()};b.label="Bent car vertices";
        vertices=sg_make_buffer(b);
        b.usage.index_buffer=true;
        b.data={p.indices.data(),p.indices.size()};b.label="Bent car triangles";
        indices=sg_make_buffer(b);
        check(sg_query_buffer_state(vertices)==SG_RESOURCESTATE_VALID && sg_query_buffer_state(indices)==SG_RESOURCESTATE_VALID,"Bent car geometry allocation failed");
        bytes=p.vertices.size()+p.indices.size();
        ready=true;
    }
    void drop() {if(ready){sg_destroy_buffer(vertices);sg_destroy_buffer(indices);}ready=false;}
};
// Where every point has gone, one texel for each.
struct Places {
    sg_image image{};
    sg_view in{},out{};
    int high=0;
    bool fresh=true;
    void make(int points) {
        high=(points+across-1)/across;
        sg_image_desc d{};
        d.usage.color_attachment=true;d.width=across;d.height=high;d.pixel_format=SG_PIXELFORMAT_RGBA16F;d.label="Bent places";
        image=sg_make_image(d);
        sg_view_desc v{};
        v.texture.image=image;in=sg_make_view(v);
        v={};v.color_attachment.image=image;out=sg_make_view(v);
        check(sg_query_view_state(in)==SG_RESOURCESTATE_VALID && sg_query_view_state(out)==SG_RESOURCESTATE_VALID,"Bent places");
    }
    void drop() {if(image.id){sg_destroy_view(in);sg_destroy_view(out);sg_destroy_image(image);}*this={};}
};
struct Body {
    Look look;
    Mesh *mesh=nullptr,*bay=nullptr;
    Places places,bayPlaces;
    sg_image sheets[2]{};
    sg_view layers[2][6]{};
    int wide=0,tall=0,row=0;                        // row: its line among the joints
    bool own=false,seen=true;
    bend_points_frame_t u{};
    float ends[2]{};
    // As in Bent.swift: what was last written, and what has moved since each sheet was.
    std::vector<V4> sent;
    std::array<std::vector<char>,6> late;
    std::array<bool,6> pressed{};
    std::array<bool,3> worked{};
    std::array<bool,2> liner{true,true};
    float push=0;
    int shown=-1,told=0,moved=-1,half=0,rest=0;
    bool running=false,skip=false;
    std::vector<Run> list[2][2][2];                 // bay, glass, fine
    std::uint64_t what=~std::uint64_t(0);
};
struct State {
    sg_shader shaders[2]{};
    sg_pipeline points{},skin{};
    sg_sampler exact{};
    sg_image joints{};
    sg_view line{};
    std::vector<float> sums;
    std::map<std::string,Mesh> meshes;
    std::map<int,Body> bodies;
    Picture pictures[5];
    std::future<Bytes> coming;
    Art art{};
    bool painted=false;
    double paintUsed=0;
    int written=0;
} s;

double now() {return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count();}
template<class F> auto later(F f) {
#if defined(__EMSCRIPTEN__)
    return std::async(std::launch::deferred,f);
#else
    return std::async(std::launch::async,f);
#endif
}
template<class T> bool arrived(std::future<T>& f) {
    return f.valid() && f.wait_for(std::chrono::seconds(0))!=std::future_status::timeout;
}
Mesh* mesh(const std::string& kind,double t) {
    auto& m=s.meshes[kind];
    m.used=t;
    if(m.ready)return &m;
    if(!m.coming.valid() && !prepareBlock(("bent-"+kind).c_str()))return nullptr;
    if(!m.coming.valid())m.coming=later([kind]{return fetch(kind);});
    if(!arrived(m.coming))return nullptr;
    m.take(m.coming.get());
    return &m;
}
// The broken glass, the scratches and what the bay wears.
bool paints(double t) {
    s.paintUsed=t;
    if(s.painted)return true;
    if(!s.coming.valid() && !prepareBlock("bent-art"))return false;
    if(!s.coming.valid())s.coming=later([]{return readAsset("bent-art.bin");});
    if(!arrived(s.coming))return false;
    const Bytes file=s.coming.get();
    check(file.size()>4 && !std::memcmp(file.data(),"BEA1",4),"Incorrect pictures of broken cars. Run tools/cook_bent.py");
    std::size_t at=4;
    for(int i=0;i<5;i++) {
        const std::size_t head=i<3?12:16;
        check(at+4+head<file.size(),"Truncated pictures of broken cars");
        const std::size_t size=get<std::uint32_t>(&file[at]);
        at+=4;
        check(size>head && size<=file.size()-at,"Truncated pictures of broken cars");
        const auto* p=&file[at];
        const auto w=get<std::uint32_t>(p),h=get<std::uint32_t>(p+4),levels=get<std::uint32_t>(p+8);
        check(w && w<=2048 && h && h<=2048 && levels && levels<=12,"Invalid picture of a broken car");
        std::size_t n=0;
        for(unsigned l=0;l<levels;l++)n+=std::size_t(4)*std::max(w>>l,1u)*std::max(h>>l,1u);
        check(n==size-head,"Incomplete picture of a broken car");
        sg_image_desc d{};
        d.type=i<3?SG_IMAGETYPE_2D:SG_IMAGETYPE_ARRAY;
        d.width=int(w);d.height=int(h);d.num_mipmaps=int(levels);d.num_slices=1;d.pixel_format=SG_PIXELFORMAT_RGBA8;d.label="Broken cars";
        d.data={p+head,n};
        auto& q=s.pictures[i];
        q.image=sg_make_image(d);q.bytes=n;
        sg_view_desc v{};
        v.texture.image=q.image;
        q.view=sg_make_view(v);
        check(sg_query_view_state(q.view)==SG_RESOURCESTATE_VALID,"Picture of a broken car");
        at+=size;
    }
    s.art={s.pictures[0].view,s.pictures[1].view,s.pictures[2].view,s.pictures[3].view,s.pictures[4].view};
    return s.painted=true;
}
std::string kindOf(const crash::Hurt& h) {
    if(h.id<0)return "halden";
    for(auto name:{"sedan","hatch","estate","taxi","coupe","pickup","van","bus","lorry","police"})
        if(crash::bones(name)==h.bones)return name;
    return {};
}

void put(float (&to)[4],float x,float y,float z,float w) {to[0]=x;to[1]=y;to[2]=z;to[3]=w;}
void put(float (&to)[4],V4 v) {put(to,v.x,v.y,v.z,v.w);}
void begin(Body& b,const crash::Hurt& h) {
    const auto& shape=h.bones->shape;
    b.own=h.id<0;
    b.wide=b.own?640:384;b.tall=b.own?208:128;
    b.places.make(b.mesh->points);
    for(int k=0;k<2;k++) {
        sg_image_desc d{};
        d.type=SG_IMAGETYPE_ARRAY;d.usage.color_attachment=true;d.width=b.wide;d.height=b.tall;d.num_slices=6;
        d.pixel_format=k?SG_PIXELFORMAT_RGBA8:SG_PIXELFORMAT_RG16F;d.label="Bent skin";
        b.sheets[k]=sg_make_image(d);
        for(int l=0;l<6;l++) {
            sg_view_desc v{};
            v.color_attachment.image=b.sheets[k];v.color_attachment.slice=l;
            b.layers[k][l]=sg_make_view(v);
        }
        sg_view_desc v{};
        v.texture.image=b.sheets[k];
        (k?b.look.hurts:b.look.way)=sg_make_view(v);
        check(sg_query_view_state(b.layers[k][5])==SG_RESOURCESTATE_VALID,"Bent skin");
    }
    auto& u=b.u;
    const int rows=int(shape.rows.size());
    const int first=shape.roof.empty()?99:shape.roof.begin()->first,last=shape.roof.empty()?-1:shape.roof.rbegin()->first;
    check(rows>=2 && rows<=16 && h.bones->at.size()<=mostJoints,"A car with too many joints");
    for(int j=0;j<rows;j++) {
        const auto r=shape.roof.find(j);
        const bool open=r==shape.roof.end();
        put(u.row[j],shape.rows[j],shape.half[j]*.95f,shape.half[j],shape.half[j]);
        put(u.tall[j],shape.low[j],shape.mid[j],shape.top[j],open?shape.top[j]+.001f:r->second.y);
        u.wide[j][0]=open?shape.half[j]:r->second.z;
    }
    put(u.info,float(rows),float(h.bones->columns),float(first),float(last));
    if(b.own) {
        put(u.box,4.84f,1.76f,.15f,1.30f);put(u.look,.90f,1,1.75f,.92f);put(u.arch,-1.43f,.31f,.87f,0);put(u.pane,.88f,-.15f,.76f,0);
        b.ends[0]=nose;b.ends[1]=tail;
    }else { // where its skin lies, for the sheets
        const float half=*std::max_element(shape.half.begin(),shape.half.end()),low=.12f;
        float high=*std::max_element(shape.top.begin(),shape.top.end());
        for(auto& r:shape.roof)high=std::max(high,r.second.y);
        high+=.05f;
        const float length=shape.rows.back()-shape.rows[0]+.12f,waist=shape.top[shape.cell[0]];
        put(u.box,length,half*2+.06f,low,high-low);
        put(u.look,high-low,0,length/2-.45f,high>1.8f?high:.92f);
        put(u.arch,shape.hubs[0].y,shape.hubs[0].z,half,shape.rows[shape.cell[0]]-.15f);
        put(u.pane,waist-.08f,(shape.roof.empty()?0:shape.rows[first])+.05f,half-.08f,0);
        b.ends[0]=shape.rows[shape.cell[0]]-.02f;b.ends[1]=shape.rows[shape.cell[1]]+.02f;
    }
    std::memcpy(b.look.box,u.box,16);std::memcpy(b.look.look,u.look,16);std::memcpy(b.look.pane,u.pane,16);
    b.look.vertices=b.mesh->vertices;b.look.indices=b.mesh->indices;b.look.places=b.places.in;b.look.across=across;
    b.look.pivots=b.mesh->pivots.size()==bolted?b.mesh->pivots.data():nullptr;
    b.pressed.fill(true);
}
void end(Body& b) {
    b.places.drop();b.bayPlaces.drop();
    for(int k=0;k<2;k++) {
        for(auto v:b.layers[k])sg_destroy_view(v);
        sg_destroy_view(k?b.look.hurts:b.look.way);
        sg_destroy_image(b.sheets[k]);
    }
}

// Which parts there are of it now: Bent.shape and Bent.show.
void parts(Body& b,const crash::Hurt& hurt) {
    const auto& h=hurt.harm;
    const auto& at=hurt.bones->at;
    if(b.told!=h.version) {
        if(h.version<b.told)b.worked={};            // mended in between
        b.told=h.version;b.push=0;
        float corner[2]{};
        for(std::size_t i=0;i<at.size();i++) {
            const V3 q=at[i],gone=h.joints[i].xyz()-q;
            const int z=q.y<b.ends[0]-.01f?0:q.y>b.ends[1]+.01f?2:1;
            if(space::len2(gone)>.000016f || h.joints[i].w>.01f || (i<h.rub.size() && h.rub[i]>.05f))b.worked[z]=true;
            if(q.y<-1.9f) {
                b.push=std::max(b.push,space::len(gone));
                if(std::abs(q.x)>.5f) {auto& c=corner[q.x>0?0:1];c=std::max(c,space::len(gone));}
            }
        }
        b.liner={corner[0]<.06f,corner[1]<.06f};
    }
    const bool open=b.push>.03f,wide=b.push>.09f;
    bool dead[7]{};                                 // head lamps, front indicators, (the radiator,) tail lamps: a broken one stands in their place
    for(int i=0;i<7;i++)if(i!=4)dead[i]=i<4?h.lamps[i]<=.001f:std::min(h.lamps[i-1],h.lamps[i+3])<=.001f;
    std::uint64_t what=0;
    for(bool q:{open,wide,h.leaks,b.liner[0],b.liner[1],b.bay!=nullptr,b.worked[0],b.worked[1],b.worked[2],
                dead[0],dead[1],dead[2],dead[3],dead[5],dead[6]})what=what<<1|(q?1:0);
    if(what==b.what)return;
    b.what=what;
    // The other cars have no such pieces: all of theirs is group 0.
    const auto keeps=[&](int group) {
        const int i=group-1;
        return i<0 || (i==4?!open:i>6?b.liner[i-7]:!dead[i]);
    };
    const auto shows=[&](const std::string& n) {
        static const char* const lamps[]={"lamp.l","lamp.r","blink.l","blink.r","","tail.l","tail.r"};
        for(int i=0;i<7;i++)if(n==lamps[i])return dead[i];
        if(n.compare(0,3,"bay"))return wide;        // the engine and the bonnet's frame
        return n=="bay.leads"?wide:n=="bay.whole"?open && !h.leaks:n=="bay.burst"?open && h.leaks:open;
    };
    for(int bay=0;bay<2;bay++)for(int glass=0;glass<2;glass++)for(int fine=0;fine<2;fine++) {
        auto& list=b.list[bay][glass][fine];
        list.clear();
        const Mesh* m=bay?b.bay:b.mesh;
        if(!m)continue;
        for(const auto& p:m->parts) {
            if(p.glass!=glass || !(bay?shows(m->names[p.group]):keeps(p.group)))continue;
            // Each part of the skin is there twice: 1 to 3 as it was, 4 to 6 finer.
            if(p.zone && (p.zone>3)!=(fine && b.worked[(p.zone-1)%3]))continue;
            if(!list.empty() && list.back().first+list.back().count==int(p.first))list.back().count+=int(p.count);
            else list.push_back({int(p.first),int(p.count)});
        }
    }
}

// The joints as the shaders want them, and which of them have moved. False: nothing to write.
bool stir(Body& b,const crash::Hurt& hurt) {
    const auto& h=hurt.harm;
    const auto& at=hurt.bones->at;
    const auto& shape=hurt.bones->shape;
    // Everybody else's metal is written for every second picture: at sixty of them
    // nobody sees it, and in a pile-up it halves the work.
    b.skip=!b.own && b.running && !b.skip && !busy;
    if(b.skip)return false;
    if(b.shown==h.version && !busy && b.rest<=0) {b.running=false;return false;}
    b.shown=h.version;
    const int rows=int(shape.rows.size()),nx=hurt.bones->columns,all=int(at.size()),over=shape.roof.empty()?0:shape.roof.begin()->first;
    const auto has=[&](int j,int k) {return k<3?j>=0 && j<rows:shape.roof.count(j)>0;};
    const auto J=[&](int i,int j,int k) {return k<3?(j*3+k)*nx+i:rows*3*nx+(j-over)*nx+i;};
    // Where the bonnet's lock and its hinges went: a stiff sheet takes the middle of what its edge does, and its slant.
    const auto edge=[&](float y,float (&to)[2][4]) {
        int j=0;
        for(int k=1;k<rows;k++)if(std::abs(shape.rows[k]-y)<std::abs(shape.rows[j]-y))j=k;
        V3 sum,lean;
        float square=0;
        for(int i=0;i<nx;i++) {
            const int n=J(i,j,2);
            const V3 gone=h.joints[n].xyz()-at[n];
            sum+=gone;lean+=gone*at[n].x;square+=at[n].x*at[n].x;
        }
        put(to[0],V4(sum/float(nx),0));put(to[1],V4(lean/square,0));
    };
    edge(-2.1f,b.u.lock);edge(-.72f,b.u.hinge);
    b.u.lock[0][3]=.37f;
    // How much shorter the metal round a joint has become, along the car and across it.
    const auto less=[&](int a,int c) {return space::clamp(1-space::gap(h.joints[a].xyz(),h.joints[c].xyz())/space::gap(at[a],at[c]),0,.92f);};
    std::vector<V4> q(std::size_t(all)*2);
    for(int i=0;i<all;i++) {
        q[i*2]=V4(h.joints[i].xyz()-at[i],h.joints[i].w);
        q[i*2+1].z=i<int(h.rub.size())?h.rub[i]:0;
    }
    for(int k=0;k<4;k++)for(int j=0;j<rows;j++) {
        if(!has(j,k))continue;
        for(int i=0;i<nx;i++) {
            float a=0,n=0,c=0,m=0;
            if(has(j-1,k)) {a+=less(J(i,j,k),J(i,j-1,k));n++;}
            if(has(j+1,k)) {a+=less(J(i,j,k),J(i,j+1,k));n++;}
            if(i>0) {c+=less(J(i,j,k),J(i-1,j,k));m++;}
            if(i+1<nx) {c+=less(J(i,j,k),J(i+1,j,k));m++;}
            auto& to=q[J(i,j,k)*2+1];
            to.x=a/std::max(n,1.f);to.y=c/std::max(m,1.f);
        }
    }
    // Which joints have moved since: only what hangs on them is written again.
    if(int(b.sent.size())!=all*2) {
        b.sent.assign(std::size_t(all)*2,{});
        for(auto& l:b.late)l.assign(std::size_t(all),1);
    }
    std::vector<char> stirs(std::size_t(all),0);
    bool front=false;
    for(int i=0;i<all;i++) {
        const V4 a=q[i*2]-b.sent[i*2],c=q[i*2+1]-b.sent[i*2+1];
        const bool far=std::max({std::abs(a.x),std::abs(a.y),std::abs(a.z)})>.0003f ||
            std::max({std::abs(a.w),std::abs(c.x),std::abs(c.y),std::abs(c.z)})>.002f;
        if(!far && !(busy && space::len2(q[i*2].xyz())>.000009f))continue;
        stirs[i]=1;b.sent[i*2]=q[i*2];b.sent[i*2+1]=q[i*2+1];
        if(at[i].y<b.ends[0]+.1f)front=true;
    }
    auto near=stirs;                                // and their neighbours, for the slopes
    for(int k=0;k<4;k++)for(int j=0;j<rows;j++) {
        if(!has(j,k))continue;
        for(int i=0;i<nx;i++) {
            if(!stirs[J(i,j,k)])continue;
            for(int c=std::max(0,j-1);c<=std::min(rows-1,j+1);c++)for(int a=std::max(0,i-1);a<=std::min(nx-1,i+1);a++) {
                if(k<3)near[J(a,c,k)]=1;
                if(k>1 && has(c,3))near[J(a,c,3)]=near[J(a,c,2)]=1;
            }
        }
    }
    for(auto& l:b.late)for(int i=0;i<all;i++)if(near[i])l[i]=1;
    const int first=b.running?b.half:0;
    for(int i=0;i<all;i++) {
        bool sheet=b.late[first][i]!=0;
        if(!b.running)for(auto& l:b.late)sheet=sheet || l[i];
        q[i*2+1].w=(near[i]?1.f:0.f)+(sheet?2.f:0.f);
    }
    std::memcpy(&s.sums[std::size_t(b.row)*2*mostJoints*4],q.data(),q.size()*sizeof(V4));
    b.u.lock[1][3]=front?1:0;
    if(front)b.pressed.fill(true);
    b.u.hinge[0][3]=!b.running || b.pressed[first]?1:0;
    b.u.to[0]=float(b.row);
    b.u.to[2]=sg_query_features().origin_top_left?-1.f:1.f;
    return true;
}
void points(const Body& b,Places& to,const Mesh& m) {
    sg_pass pass{};
    pass.attachments.colors[0]=to.out;
    pass.action.colors[0].load_action=to.fresh?SG_LOADACTION_CLEAR:SG_LOADACTION_LOAD;
    pass.action.colors[0].store_action=SG_STOREACTION_STORE;
    pass.label="Bend";
    to.fresh=false;
    sg_begin_pass(pass);
    sg_apply_pipeline(s.points);
    sg_bindings bind{};
    bind.vertex_buffers[0]=m.vertices;
    bind.views[VIEW_pointsJoints]=s.line;bind.samplers[SMP_pointsExact]=s.exact;
    sg_apply_bindings(bind);
    auto u=b.u;
    put(u.size,across,float(to.high),0,0);
    sg_apply_uniforms(UB_bend_points_frame,sg_range{&u,sizeof u});
    sg_draw(0,m.points,1);
    sg_end_pass();
}
void sheets(Body& b) {
    // All six with the first picture of a crash; then one of them each time, and what is left over follows with the next.
    const int first=b.running?b.half:0,n=b.running?1:6;
    b.rest=!b.running?0:b.moved==b.shown?b.rest-1:5;
    for(int l=first;l<first+n;l++) {
        sg_pass pass{};
        for(int k=0;k<2;k++) {
            pass.attachments.colors[k]=b.layers[k][l];
            pass.action.colors[k].load_action=SG_LOADACTION_LOAD;
            pass.action.colors[k].store_action=SG_STOREACTION_STORE;
        }
        pass.label="Bent skin";
        sg_begin_pass(pass);
        sg_apply_pipeline(s.skin);
        sg_bindings bind{};
        bind.views[VIEW_skinJoints]=s.line;bind.samplers[SMP_skinExact]=s.exact;
        sg_apply_bindings(bind);
        static_assert(sizeof(bend_skin_frame_t)==sizeof(bend_points_frame_t));
        auto u=b.u;
        u.to[1]=float(l);
        put(u.size,float(b.wide),float(b.tall),0,0);
        sg_apply_uniforms(UB_bend_skin_frame,sg_range{&u,sizeof u});
        sg_draw(0,3,1);
        sg_end_pass();
        std::fill(b.late[l].begin(),b.late[l].end(),0);
        b.pressed[l]=false;
    }
    b.half=(first+n)%6;b.moved=b.shown;b.running=true;
}
}

void load() {
    const auto backend=sg_query_backend();
    s.shaders[0]=sg_make_shader(bend_points_shader_desc(backend));
    s.shaders[1]=sg_make_shader(bend_skin_shader_desc(backend));
    sg_pipeline_desc p{};
    p.shader=s.shaders[0];
    p.primitive_type=SG_PRIMITIVETYPE_POINTS;
    p.layout.buffers[0].stride=48;
    p.layout.attrs[ATTR_bend_points_position].format=SG_VERTEXFORMAT_FLOAT3;
    p.layout.attrs[ATTR_bend_points_grain].format=SG_VERTEXFORMAT_UBYTE4N;
    p.layout.attrs[ATTR_bend_points_grain].offset=44;
    p.colors[0].pixel_format=SG_PIXELFORMAT_RGBA16F;
    p.depth.pixel_format=SG_PIXELFORMAT_NONE;
    p.sample_count=1;
    s.points=sg_make_pipeline(p);
    p={};
    p.shader=s.shaders[1];
    p.color_count=2;
    p.colors[0].pixel_format=SG_PIXELFORMAT_RG16F;p.colors[1].pixel_format=SG_PIXELFORMAT_RGBA8;
    p.depth.pixel_format=SG_PIXELFORMAT_NONE;
    p.sample_count=1;
    s.skin=sg_make_pipeline(p);
    check(sg_query_pipeline_state(s.points)==SG_RESOURCESTATE_VALID && sg_query_pipeline_state(s.skin)==SG_RESOURCESTATE_VALID,"Bent car pipeline failed");
    sg_sampler_desc n{};
    n.min_filter=n.mag_filter=n.mipmap_filter=SG_FILTER_NEAREST;
    n.wrap_u=n.wrap_v=SG_WRAP_CLAMP_TO_EDGE;
    s.exact=sg_make_sampler(n);
    s.sums.assign(std::size_t(most)*2*mostJoints*4,0);
    sg_image_desc d{};
    d.usage.write_transient=true;d.width=2*mostJoints;d.height=most;d.pixel_format=SG_PIXELFORMAT_RGBA32F;d.label="Joints";
    s.joints=sg_make_image(d);
    sg_view_desc v{};
    v.texture.image=s.joints;
    s.line=sg_make_view(v);
}
void release() {
    for(auto& b:s.bodies)end(b.second);
    for(auto& m:s.meshes)m.second.drop();
    if(s.painted)for(auto& p:s.pictures)p.drop();
    sg_destroy_view(s.line);sg_destroy_image(s.joints);sg_destroy_sampler(s.exact);
    sg_destroy_pipeline(s.points);sg_destroy_pipeline(s.skin);
    for(auto shader:s.shaders)sg_destroy_shader(shader);
    s=State{};
}

void fold() {
    s.written=0;
    const auto& scene=crash::scene;
    if(scene.cars.empty() && scene.soon.empty() && s.bodies.empty() && s.meshes.empty() && !s.painted)return;
    const double t=now();
    for(auto& name:scene.soon) {mesh(name,t);paints(t);}
    for(auto& b:s.bodies)b.second.seen=false;
    std::vector<Body*> moving;
    int others=0;
    for(const auto& h:scene.cars) {
        if(!h.bones || !h.harm.version || h.harm.joints.size()!=h.bones->at.size())continue;
        if(h.id>=0 && ++others>std::min(crash::wrecks,most-1))continue;
        const auto kind=kindOf(h);
        if(kind.empty())continue;
        // All of them are asked for at once; until they have come the car is still drawn whole.
        const bool ready=paints(t);
        Mesh *m=mesh(kind,t),*bay=h.id<0?mesh("haldenbay",t):nullptr;
        if(!ready || !m || (h.id<0 && !bay))continue;
        auto found=s.bodies.find(h.id);
        if(found==s.bodies.end()) {
            unsigned taken=0;
            for(auto& b:s.bodies)taken|=1u<<b.second.row;
            int row=0;
            while(row<most && (taken>>row&1))row++;
            if(row==most)continue;
            auto& b=s.bodies[h.id];
            b.row=row;b.mesh=m;b.bay=bay;
            begin(b,h);
            if(bay) {
                b.bayPlaces.make(bay->points);
                b.look.bayVertices=bay->vertices;b.look.bayIndices=bay->indices;b.look.bayPlaces=b.bayPlaces.in;
                b.look.bayPivots=bay->pivots.size()==blocks?bay->pivots.data():nullptr;
            }
            found=s.bodies.find(h.id);
        }
        auto& b=found->second;
        b.seen=true;b.look.hurt=&h;
        parts(b,h);
        if(stir(b,h))moving.push_back(&b);
    }
    for(auto i=s.bodies.begin();i!=s.bodies.end();)if(i->second.seen)++i;else {end(i->second);i=s.bodies.erase(i);}
    // What nobody has needed for ten seconds goes: until then somebody else may be in a crash.
    for(auto i=s.meshes.begin();i!=s.meshes.end();)
        if(t-i->second.used>10 && (i->second.ready || arrived(i->second.coming))) {i->second.drop();i=s.meshes.erase(i);}else ++i;
    if(s.painted && t-s.paintUsed>10) {for(auto& p:s.pictures)p.drop();s.painted=false;s.art={};}
    if(moving.empty())return;
    sg_write_image_desc write{};
    write.src.data={s.sums.data(),s.sums.size()*4};
    write.dst.image=s.joints;
    sg_write_image_transient(write);
    for(auto* b:moving) {
        points(*b,b->places,*b->mesh);
        if(b->bay)points(*b,b->bayPlaces,*b->bay);
        sheets(*b);
        s.written++;
    }
}
const Look* of(int id) {
    if(s.bodies.empty())return nullptr;
    const auto b=s.bodies.find(id);
    return b==s.bodies.end()?nullptr:&b->second.look;
}
const Art& art() {return s.art;}
const std::vector<Run>& runs(int id,bool bay,bool glass,bool fine) {
    static const std::vector<Run> none;
    const auto b=s.bodies.find(id);
    return b==s.bodies.end()?none:b->second.list[bay][glass][fine];
}
std::size_t bytes() {
    std::size_t n=0;
    for(auto& m:s.meshes)n+=m.second.bytes;
    for(auto& p:s.pictures)n+=p.bytes;
    for(auto& b:s.bodies)n+=std::size_t(across)*8*(b.second.places.high+b.second.bayPlaces.high)+std::size_t(b.second.wide)*b.second.tall*6*8;
    return n;
}
int written() {return s.written;}
}
