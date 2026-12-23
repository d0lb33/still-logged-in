#include "felled.hpp"
#include "assets.hpp"
#include "pixels.hpp"
#include "blocks.hpp"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstring>
#include <map>
#include <memory>
#include <stdexcept>
#if !defined(__EMSCRIPTEN__)
#include <chrono>
#include <future>
#endif

namespace felled {
std::vector<Run> gone;
namespace {
using space::V2;
using space::V3;
using Bytes=std::vector<unsigned char>;
void check(bool ok,const char* why){if(!ok)throw std::runtime_error(why);}
struct Reader {
    const Bytes& b;size_t at=0;
    template<class T> void read(std::vector<T>& to,size_t n){
        to.resize(n);
        check(n<=(b.size()-at)/sizeof(T),"Truncated wreckage. Run tools/cook_felled.py");
        if(n)std::memcpy(to.data(),b.data()+at,n*sizeof(T));
        at+=n*sizeof(T);
    }
    uint32_t number(){std::vector<uint32_t> v;read(v,1);return v[0];}
};
// As in the blocks, but uv of the baked light is taken: how open it lies, how
// it has aged (and w of the normal: how much rougher it got).
struct Point {V3 p;int8_t n[4];float u,v;uint16_t open,age;};
static_assert(sizeof(Point)==28 && sizeof(Paint)==56 && sizeof(Piece)==12);

// ---- where each post is in its block
struct Place {uint32_t tile,run,runs,count;};
struct Stretch {uint32_t part,first,count;};
std::vector<Place> places;
std::vector<Stretch> stretches;
void loadPlaces(){
    if(!places.empty())return;
    const auto b=readAsset("posts.bin");
    check(b.size()>16 && !std::memcmp(b.data(),"PST1",4),"No posts.bin. Run tools/cook_felled.py");
    Reader f{b,4};
    const auto n=f.number(),r=f.number();f.number();
    f.read(places,n);f.read(stretches,r);
    for(const auto& p:places)check(p.run+p.runs<=r,"Damaged posts.bin");
}

// ---- lifting and cutting, on the side
using Soup=std::vector<Point>;      // three to a triangle
struct Made {
    std::vector<Paint> paints;
    std::vector<Soup> whole;        // for each paint, uncut
    std::vector<Point> points;
    std::vector<Piece> under,over;  // what stays and what falls
    V3 middle;float radius=0;
    std::string trouble;
};
struct Break {float cut=-1,open=-1,ragged=0,kink=0;V2 way{0,1};};

Point between(const Point& a,const Point& b,float k){
    Point m=a;
    m.p=a.p+(b.p-a.p)*k;
    for(int i=0;i<3;i++)m.n[i]=int8_t(a.n[i]*(1-k)+b.n[i]*k);
    m.u=a.u+(b.u-a.u)*k;m.v=a.v+(b.v-a.v)*k;
    m.age=uint16_t(a.age*(1-k)+b.age*k);
    return m;
}
// Both halves of a triangle that a surface runs through.
template<class F> void split(const Point* t,F f,Soup* under,Soup* over){
    const float d[3]={f(t[0].p),f(t[1].p),f(t[2].p)};
    if(d[0]<=0 && d[1]<=0 && d[2]<=0){if(under)under->insert(under->end(),t,t+3);return;}
    if(d[0]>=0 && d[1]>=0 && d[2]>=0){if(over)over->insert(over->end(),t,t+3);return;}
    Point u[4],o[4];int nu=0,no=0;
    for(int i=0;i<3;i++){
        const int j=(i+1)%3;
        if(d[i]<=0)u[nu++]=t[i];
        if(d[i]>=0)o[no++]=t[i];
        if(d[i]*d[j]<0){const auto m=between(t[i],t[j],d[i]/(d[i]-d[j]));u[nu++]=m;o[no++]=m;}
    }
    auto fan=[](const Point* q,int n,Soup* to){if(to)for(int i=1;i+1<n;i++){to->push_back(q[0]);to->push_back(q[i]);to->push_back(q[i+1]);}};
    fan(u,nu,under);fan(o,no,over);
}
// Room.lift: the stub stays under the break, the rest falls, pushed in at
// bumper height where the metal met it.
void cut(Made& m,const Break& how){
    m.points.clear();m.under.clear();m.over.clear();
    auto edge=[&](V3 p){
        const float a=std::atan2(p.y,p.x);
        return p.z-how.cut-how.ragged*(std::sin(a*3+1.1f)*.55f+std::sin(a*7+.4f)*.45f);
    };
    std::vector<Soup> parts[2];
    parts[0].resize(m.whole.size());parts[1].resize(m.whole.size());
    for(size_t q=0;q<m.whole.size();q++)for(size_t k=0;k+2<m.whole[q].size();k+=3){
        const Point* t=&m.whole[q][k];
        Soup over;
        if(how.cut>=0){
            const bool gap=how.open>how.cut;
            split(t,edge,&parts[0][q],gap?nullptr:&over);
            if(gap)split(t,[&](V3 p){return p.z-how.open;},nullptr,&over);
        }else over.assign(t,t+3);
        if(how.kink>0){
            for(float z:{.25f,.42f,.55f,.68f,.90f}){
                Soup next;
                for(size_t i=0;i<over.size();i+=3)split(&over[i],[&](V3 p){return p.z-z;},&next,&next);
                over.swap(next);
            }
            // Folded where the bumper met it: that side is flat, the tube has
            // gone wide, and the foot hangs back.
            const V3 w(how.way,0);
            for(auto& c:over){
                const float z=c.p.z,wide=z<.55f?std::min(.36f,.55f-std::max(how.open,0.f)):.36f;
                const float near=std::max(0.f,1-std::abs(z-.55f)/wide),along=space::dot(c.p,w);
                if(z<1.2f)c.p+=w*(how.kink*near-along*.42f*near*(along<0?1.2f:.4f));
            }
        }
        parts[1][q].insert(parts[1][q].end(),over.begin(),over.end());
    }
    V3 lo(1e9f,1e9f,1e9f),hi(-1e9f,-1e9f,-1e9f);
    for(int n=0;n<2;n++)for(size_t q=0;q<m.whole.size();q++){
        const auto& s=parts[n][q];
        if(s.empty())continue;
        (n?m.over:m.under).push_back({uint32_t(q),uint32_t(m.points.size()),uint32_t(s.size())});
        for(const auto& c:s)if(n){
            lo={std::min(lo.x,c.p.x),std::min(lo.y,c.p.y),std::min(lo.z,c.p.z)};
            hi={std::max(hi.x,c.p.x),std::max(hi.y,c.p.y),std::max(hi.z,c.p.z)};
        }
        m.points.insert(m.points.end(),s.begin(),s.end());
    }
    m.middle=(lo+hi)*.5f;m.radius=space::len(hi-lo)*.5f;
}
Made lift(std::string name,std::vector<Stretch> runs,V3 foot){
    Made m;
    try{
        const auto geo=readAsset(("t_"+name+".bin").c_str()),way=readAsset(("w_"+name+".tex").c_str());
        uint32_t h[3];
        check(geo.size()>12,"The block of a post is gone");
        std::memcpy(h,geo.data(),12);
        const size_t base=12+h[2]*sizeof(blocks::Surface),list=base+h[0]*28u;
        check(geo.size()==list+h[1]*4u,"The block of a post is damaged");
        uint32_t w=0,l=0;
        if(way.size()>12){std::memcpy(&w,way.data(),4);std::memcpy(&l,way.data()+4,4);}
        if(way.size()<12+size_t(w)*l*4)w=0;
        std::map<uint32_t,uint32_t> worn; // part of the block, paint of ours
        for(const auto& r:runs){
            check(r.part<h[2] && r.first+r.count<=h[1],"posts.bin belongs to another city");
            auto known=worn.find(r.part);
            if(known==worn.end()){
                blocks::Surface s;
                std::memcpy(&s,geo.data()+12+r.part*sizeof s,sizeof s);
                Paint p{int32_t(s.color),int32_t(s.shape),{},{},{s.info[0],1,s.info[2],s.info[2]}};
                std::memcpy(p.tint,s.tint,16);std::memcpy(p.rough,s.rough,16);
                known=worn.emplace(r.part,uint32_t(m.paints.size())).first;
                m.paints.push_back(p);m.whole.emplace_back();
            }
            auto& soup=m.whole[known->second];
            for(uint32_t k=0;k<r.count;k++){
                uint32_t i;std::memcpy(&i,geo.data()+list+(r.first+k)*4,4);
                check(i<h[0],"The block of a post is damaged");
                Point c;std::memcpy(&c,geo.data()+base+i*28u,28);
                c.p-=foot;
                float age=.34f;
                if(w){
                    const auto x=std::min(w-1,uint32_t(c.open/65536.f*w)),y=std::min(l-1,uint32_t(c.age/65536.f*l));
                    age=way[12+(size_t(y)*w+x)*4+3]/255.f;
                }
                c.open=65535;c.age=uint16_t(age*65535);c.n[3]=64;
                soup.push_back(c);
            }
        }
        cut(m,{});
    }catch(const std::exception& e){m.trouble=e.what();}
    return m;
}

struct Solid {
    sg_buffer verts{},indices{};
    void make(const void* points,size_t n,const uint32_t* list,size_t k){
        clear();
        sg_buffer_desc d{};
        d.data={points,n*sizeof(Point)};
        verts=sg_make_buffer(d);
        d.usage.index_buffer=true;
        d.data={list,k*4};
        indices=sg_make_buffer(d);
        check(sg_query_buffer_state(verts)==SG_RESOURCESTATE_VALID && sg_query_buffer_state(indices)==SG_RESOURCESTATE_VALID,"No room for what fell");
    }
    void clear(){if(verts.id){sg_destroy_buffer(verts);sg_destroy_buffer(indices);}*this={};}
};
struct Lifted {
    Made made;
    Solid solid;
    bool ready=false,broken=false,busy=false,failed=false;
#if !defined(__EMSCRIPTEN__)
    std::future<Made> work;
#endif
    void show(){
        std::vector<uint32_t> order(made.points.size());
        for(size_t i=0;i<order.size();i++)order[i]=uint32_t(i);
        solid.make(made.points.data(),made.points.size(),order.data(),order.size());
        made.points={};
    }
};
std::map<int,Lifted> lifted;

// ---- broken ends and bits of cars
struct Shape {std::vector<Point> points;std::vector<std::pair<uint32_t,std::vector<uint32_t>>> parts;};
struct Files {Bytes mesh,color,shape,plate,spill;bool astc=false;};
struct Wreckage {
    std::vector<Paint> paints;
    std::vector<Piece> pieces;
    std::map<std::string,std::pair<uint32_t,uint32_t>> nodes;
    std::map<std::string,Shape> shapes;
    Solid solid;
    sg_image image[4]{};sg_view view[4]{};
    bool ready=false,busy=false;
#if !defined(__EMSCRIPTEN__)
    std::future<Files> work;
#endif
} wreck;
Files fetch(bool astc){
    Files f;
    f.mesh=readAsset("wreck.bin");f.color=readAsset("wreck-c.tex");f.shape=readAsset("wreck-s.tex");f.plate=readAsset("wreck-p.tex");
    if(astc)f.spill=readAsset("spill.astc");
    f.astc=!f.spill.empty();
    if(!f.astc)f.spill=readAsset("spill.bin");
    return f;
}
void picture(int slot,const Bytes& b,bool layers,bool astc){
    Reader f{b};
    sg_image_desc d{};
    d.width=int(f.number());d.height=int(f.number());uint32_t levels=f.number();
    const bool small=pixels::squeezed(levels);
    d.num_mipmaps=int(levels);
    check(d.width>0 && d.width<=4096 && d.height>0 && d.height<=4096 && d.num_mipmaps>0 && d.num_mipmaps<=13,"Damaged picture of the wreckage");
    if(layers){d.type=SG_IMAGETYPE_ARRAY;d.num_slices=int(f.number());check(d.num_slices==3,"Damaged picture of the road");}
    d.pixel_format=astc?SG_PIXELFORMAT_ASTC_6x6_RGBA:pixels::format(small);
    size_t n=0;
    for(int i=0;i<d.num_mipmaps;i++){
        const size_t w=size_t(std::max(1,d.width>>i)),h=size_t(std::max(1,d.height>>i));
        n+=(astc?(w+5)/6*((h+5)/6)*16:pixels::bytes(uint32_t(w),uint32_t(h),small))*(layers?3:1);
    }
    check(b.size()==f.at+n,"Damaged picture of the wreckage");
    d.data={b.data()+f.at,n};
    wreck.image[slot]=sg_make_image(d);
    sg_view_desc v{};v.texture.image=wreck.image[slot];
    wreck.view[slot]=sg_make_view(v);
    check(sg_query_view_state(wreck.view[slot])==SG_RESOURCESTATE_VALID,"No room for the wreckage");
}
void unpack(const Files& files){
    Reader f{files.mesh};
    check(files.mesh.size()>24 && !std::memcmp(files.mesh.data(),"WRK1",4),"No wreck.bin. Run tools/cook_felled.py");
    f.at=4;
    const auto nm=f.number(),nn=f.number(),np=f.number(),nv=f.number(),ni=f.number();
    struct Node {char name[24];uint32_t first,count;};
    std::vector<Node> nodes;std::vector<Point> points;std::vector<uint32_t> list;
    f.read(wreck.paints,nm);f.read(nodes,nn);f.read(wreck.pieces,np);f.read(points,nv);f.read(list,ni);
    for(auto i:list)check(i<nv,"Damaged wreck.bin");
    for(const auto& p:wreck.pieces)check(p.paint<nm && p.first+p.count<=ni,"Damaged wreck.bin");
    for(const auto& p:wreck.paints)for(int id:{p.color,p.shape})if(id>0)blocks::need(unsigned(id));
    for(const auto& n:nodes){
        check(!n.name[23] && n.first+n.count<=np,"Damaged wreck.bin");
        wreck.nodes[n.name]={n.first,n.count};
        if(std::strncmp(n.name,"deb.",4) && std::strncmp(n.name,"leaf",4))continue;
        auto& s=wreck.shapes[n.name];
        std::map<uint32_t,uint32_t> seen;
        for(uint32_t p=n.first;p<n.first+n.count;p++){
            const auto& q=wreck.pieces[p];
            std::vector<uint32_t> l;
            for(uint32_t k=q.first;k<q.first+q.count;k++){
                auto at=seen.emplace(list[k],uint32_t(s.points.size()));
                if(at.second)s.points.push_back(points[list[k]]);
                l.push_back(at.first->second);
            }
            s.parts.emplace_back(q.paint,std::move(l));
        }
    }
    wreck.solid.make(points.data(),nv,list.data(),ni);
    picture(0,files.color,false,false);picture(1,files.shape,false,false);picture(2,files.plate,false,false);
    picture(3,files.spill,true,files.astc);
    wreck.ready=true;
}
void prepare(){
    if(wreck.ready)return;
    const bool astc=sg_query_pixelformat(SG_PIXELFORMAT_ASTC_6x6_RGBA).sample;
#if defined(__EMSCRIPTEN__)
    if(prepareBlock("wreck"))unpack(fetch(astc));
#else
    if(!wreck.busy){wreck.busy=true;wreck.work=std::async(std::launch::async,fetch,astc);}
    else if(wreck.work.wait_for(std::chrono::seconds(0))==std::future_status::ready){wreck.busy=false;unpack(wreck.work.get());}
#endif
}

// One mesh for all the bits, written only while something still flies.
Solid heap;
std::vector<Piece> heapPieces;
V3 heapHome,heapMiddle;float heapRadius=0;int heapVersion=-1;
void rake(){
    const auto& bits=crash::scene.bits;
    if(!wreck.ready || heapVersion==crash::scene.bitsVersion)return;
    heapVersion=crash::scene.bitsVersion;
    heapPieces.clear();
    if(bits.empty()){heap.clear();return;}
    constexpr size_t most=9000;
    std::vector<Point> points;std::map<uint32_t,std::vector<uint32_t>> lists;
    V3 lo(1e9f,1e9f,1e9f),hi(-1e9f,-1e9f,-1e9f);
    heapHome=bits.front().at;
    for(auto b=bits.rbegin();b!=bits.rend();++b){ // the newest matter most, should the room run out
        const auto s=wreck.shapes.find(b->shape);
        if(s==wreck.shapes.end())continue;
        if(points.size()+s->second.points.size()>most)break;
        const auto from=uint32_t(points.size());
        const V3 at=b->at-heapHome;
        for(auto c:s->second.points){
            c.p=b->q.act(c.p)+at;
            const V3 n=b->q.act({float(c.n[0]),float(c.n[1]),float(c.n[2])})*(126/127.f);
            c.n[0]=int8_t(n.x);c.n[1]=int8_t(n.y);c.n[2]=int8_t(n.z);
            c.open=65535;
            lo={std::min(lo.x,c.p.x),std::min(lo.y,c.p.y),std::min(lo.z,c.p.z)};
            hi={std::max(hi.x,c.p.x),std::max(hi.y,c.p.y),std::max(hi.z,c.p.z)};
            points.push_back(c);
        }
        for(const auto& p:s->second.parts)for(auto i:p.second)lists[p.first].push_back(i+from);
    }
    std::vector<uint32_t> order;
    for(const auto& l:lists)if(order.size()+l.second.size()<=most*2){
        heapPieces.push_back({l.first,uint32_t(order.size()),uint32_t(l.second.size())});
        order.insert(order.end(),l.second.begin(),l.second.end());
    }
    if(order.empty()){heap.clear();return;}
    heap.make(points.data(),points.size(),order.data(),order.size());
    heapMiddle=(lo+hi)*.5f;heapRadius=space::len(hi-lo)*.5f;
}

std::vector<Thing> shown;
std::vector<Mark> spots;
int idle=0;

void place(Thing& t,space::Quat q,V3 at,V3 middle){
    const V3 c[3]={q.act({1,0,0}),q.act({0,1,0}),q.act({0,0,1})};
    for(int i=0;i<3;i++)for(int k=0;k<3;k++)t.pose[i][k]=(&c[k].x)[i];
    for(int i=0;i<3;i++)t.pose[i][3]=(&at.x)[i];
    t.middle=q.act(middle)+at;
}
// Lies on the ground: z of `at` over it, turned by a.
void lay(const CityGround& ground,V3 at,float a,float size,float much,float seed,int kind){
    const V3 n=ground.normal(at.plan()),x=space::unit(space::cross({-std::sin(a),std::cos(a),0},n)),y=space::cross(n,x);
    spots.push_back({{at.x,at.y,at.z},float(kind),{x.x*size,x.y*size,x.z*size},much,{y.x*size,y.y*size,y.z*size},seed});
}
void clear(Lifted& l){
#if !defined(__EMSCRIPTEN__)
    if(l.busy)l.work.wait();
#endif
    l.solid.clear();
}
void forget(){
#if !defined(__EMSCRIPTEN__)
    if(wreck.busy)wreck.work.wait();
#endif
    for(auto& l:lifted)clear(l.second);
    lifted.clear();gone.clear();
    wreck.solid.clear();heap.clear();heapPieces.clear();heapVersion=-1;
    for(int i=0;i<4;i++)if(wreck.view[i].id){sg_destroy_view(wreck.view[i]);sg_destroy_image(wreck.image[i]);}
    wreck=Wreckage{};
}
// Out of the block it goes, whole, at the first hard touch, and is cut when
// its foot lets go. Both are worked out aside: until then it stands.
void lifting(){
    const auto& downs=crash::scene.downs;
    bool changed=false;
    for(auto i=lifted.begin();i!=lifted.end();){
        if(std::any_of(downs.begin(),downs.end(),[&](auto& d){return d.post==i->first;})){++i;continue;}
#if !defined(__EMSCRIPTEN__)
        if(i->second.busy && i->second.work.wait_for(std::chrono::seconds(0))!=std::future_status::ready){++i;continue;}
#endif
        clear(i->second);i=lifted.erase(i);changed=true;
    }
    for(const auto& d:downs){
        if(d.post<0 || size_t(d.post)>=places.size())continue;
        auto& l=lifted[d.post];
        if(l.failed)continue;
        const auto& where=places[size_t(d.post)];
        auto done=[&](Made m){
            l.made=std::move(m);
            if(!l.made.trouble.empty() || l.made.points.empty()){l.failed=true;return;}
            for(const auto& p:l.made.paints)for(int id:{p.color,p.shape})if(id>0)blocks::need(unsigned(id));
            l.show();
            if(!l.ready){l.ready=true;changed=true;}
        };
        const auto& make=crash::make(crash::uproot()[size_t(d.post)].kind);
        const Break how{make.cut,make.open,make.ragged,d.kink,d.way};
        const bool cuts=make.cut>=0 || d.kink>0;
        std::vector<Stretch> runs(stretches.begin()+where.run,stretches.begin()+where.run+where.runs);
#if defined(__EMSCRIPTEN__)
        const std::string name=blocks::name(int(where.tile));
        if(!l.ready){
            if(prepareBlock(("t_"+name).c_str()))done(lift(name,runs,d.foot));
        }else if(d.loose && !l.broken){
            l.broken=true;
            if(cuts){Made m=std::move(l.made);cut(m,how);done(std::move(m));}
        }
#else
        if(l.busy){
            if(l.work.wait_for(std::chrono::seconds(0))==std::future_status::ready){l.busy=false;done(l.work.get());}
        }else if(!l.ready){
            l.busy=true;
            l.work=std::async(std::launch::async,lift,blocks::name(int(where.tile)),std::move(runs),d.foot);
        }
        if(l.ready && !l.busy && !l.failed && d.loose && !l.broken){
            l.broken=true;
            if(cuts){
                l.busy=true;
                // It is drawn from these paints and pieces until the cut one is there.
                l.work=std::async(std::launch::async,[](Made m,Break b){cut(m,b);return m;},l.made,how);
            }
        }
#endif
    }
    if(!changed)return;
    gone.clear();
    for(const auto& l:lifted)if(l.second.ready){
        const auto& w=places[size_t(l.first)];
        for(uint32_t i=w.run;i<w.run+w.runs;i++)gone.push_back({w.tile,stretches[i].part,stretches[i].first,stretches[i].count});
    }
    std::sort(gone.begin(),gone.end(),[](auto& a,auto& b){return a.tile!=b.tile?a.tile<b.tile:a.first<b.first;});
}
} // namespace

void update(const CityGround& ground,V3 eye){
    const auto& scene=crash::scene;
    shown.clear();spots.clear();
    if(scene.downs.empty() && scene.bits.empty() && scene.stains.empty()){
        // Mended. A while later nothing of it is held any more.
        if(!lifted.empty())lifting();
        if((wreck.ready || wreck.busy) && ++idle>600)forget();
        return;
    }
    idle=0;
    loadPlaces();prepare();lifting();rake();
    auto far=[&](V3 p){return space::len2(p-eye);};
    for(const auto& d:scene.downs){
        const auto found=lifted.find(d.post);
        if(found==lifted.end() || !found->second.ready || far(d.foot)>110*110)continue;
        const auto& l=found->second;
        Thing t;
        t.verts=l.solid.verts;t.indices=l.solid.indices;t.paints=l.made.paints.data();
        t.home=d.foot;t.lamp=d.lamp;t.radius=l.made.radius;
        const V3 fall=d.at-d.q.act(d.middle);
        if(!l.made.under.empty()){
            t.pieces=l.made.under.data();t.count=l.made.under.size();
            place(t,{},d.foot,{0,0,.2f});
            shown.push_back(t);
        }
        t.pieces=l.made.over.data();t.count=l.made.over.size();
        place(t,d.q,fall,l.made.middle);
        shown.push_back(t);
        if(!d.loose)continue;
        const auto& post=crash::uproot()[size_t(d.post)];
        if(wreck.ready && far(d.foot)<60*60)for(const char* end:{"stub.","cap."}){
            const auto n=wreck.nodes.find(end+post.name());
            if(n==wreck.nodes.end())continue;
            Thing s;
            s.verts=wreck.solid.verts;s.indices=wreck.solid.indices;s.paints=wreck.paints.data();
            s.pieces=&wreck.pieces[n->second.first];s.count=n->second.second;
            s.home=d.foot;s.radius=.6f;s.lamp=0;
            if(*end=='s')place(s,{},d.foot,{0,0,.2f});
            else place(s,d.q,fall,{0,0,.2f});
            shown.push_back(s);
        }
        const auto k=post.kind;
        const float hole=k==crash::old || k==crash::tall || k==crash::signal || k==crash::hydrant?.5f:k==crash::sign || k==crash::meter?.2f:0;
        if(hole>0 && far(d.foot)<40*40)lay(ground,d.foot+V3(0,0,.008f),d.post*2.4f,hole,1,0,12);
    }
    for(const auto& s:scene.stains)if(far(s.at)<45*45)
        lay(ground,{s.at.x,s.at.y,ground.height(s.at.plan())+.009f},s.yaw,s.size,s.much,s.seed,s.kind);
    if(!heapPieces.empty() && far(heapHome)<90*90){
        Thing t;
        t.verts=heap.verts;t.indices=heap.indices;t.paints=wreck.paints.data();
        t.pieces=heapPieces.data();t.count=heapPieces.size();
        t.home=heapHome;t.radius=heapRadius;
        place(t,{},heapHome,heapMiddle);
        shown.push_back(t);
    }
    if(!wreck.ready)spots.clear();
}
std::vector<Run> post(int lamp){
    loadPlaces();
    std::vector<Run> list;
    const auto& all=crash::uproot();
    for(size_t k=0;k<all.size() && k<places.size();k++)if(all[k].lamp==lamp){
        const auto& w=places[k];
        for(uint32_t i=w.run;i<w.run+w.runs;i++)list.push_back({w.tile,stretches[i].part,stretches[i].first,stretches[i].count});
    }
    return list;
}
const std::vector<Thing>& things(){return shown;}
const std::vector<Mark>& marks(){return spots;}
sg_view texture(int32_t id){return id>0?blocks::material(unsigned(id)):id<0?wreck.view[-id-1]:sg_view{};}
sg_view spill(){return wreck.view[3];}
void release(){forget();shown.clear();spots.clear();places.clear();stretches.clear();idle=0;}
}
