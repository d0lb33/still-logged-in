#include "characters.hpp"
#include "rooms.hpp"
#include "assets.hpp"
#include "pixels.hpp"
#include "dark.hpp"
#include "samtex.hpp"
#include "roads.hpp"
#include "rays.hpp"
#include "vehicles.hpp"
#include "body.hpp"
#include "characters.glsl.h"

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <future>
#include <map>
#include <stdexcept>
#include <unordered_map>
#include <vector>

#if defined(PEOPLE_TEST) // tests/bodies.mm compares these with the native game's
void phoneSeen(const float* aim,float closer,float bright,float wet,const float* mean,float focus,const float* glass,bool held,float shaded);
void handSeen(const float* sky,const float* at,const float* color,int lamps);
void faceSeen(const float* sky,const float* at,const float* color,int lamps,float calm);
void peopleSeen(int who,const float* joints,const float* at,float yaw,const float* limbs,int stride,const float* lean,const float* shut,const short* cloth,int points);
#endif
namespace characters {
namespace {
using U32=std::uint32_t;
constexpr float pi=3.14159265359f, deg=pi/180;
float sat(float x){return std::clamp(x,0.f,1.f);}
float smooth(float x){x=sat(x);return x*x*(3-2*x);}
struct Vec {
    float x=0,y=0,z=0;
    Vec operator+(Vec b) const {return {x+b.x,y+b.y,z+b.z};}
    Vec operator-(Vec b) const {return {x-b.x,y-b.y,z-b.z};}
    Vec operator*(float k) const {return {x*k,y*k,z*k};}
    float dot(Vec b) const {return x*b.x+y*b.y+z*b.z;}
    Vec cross(Vec b) const {return {y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};}
    Vec unit() const {return *this*(1/std::sqrt(std::max(1.e-14f,dot(*this))));}
    float squared() const {return dot(*this);}
};
Vec vec(const float* q){return {q[0],q[1],q[2]};}
void put(float* q,Vec p,float w){q[0]=p.x;q[1]=p.y;q[2]=p.z;q[3]=w;}
struct Frame {
    Vec x{1,0,0},y{0,1,0},z{0,0,1},p{};
    Vec apply(Vec v) const {return x*v.x+y*v.y+z*v.z;}
    Vec point(Vec v) const {return p+apply(v);}
    Vec local(Vec v) const {v=v-p;return {x.dot(v),y.dot(v),z.dot(v)};}
    Frame operator*(const Frame& b) const {return {apply(b.x),apply(b.y),apply(b.z),point(b.p)};}
    void copy(float* a,float* b,float* c) const {put(a,x,p.x);put(b,y,p.y);put(c,z,p.z);}
};
// Transform the skull into chest space so the base of the neck moves
// with the collar and the upper neck follows the performed head pose.
Frame relative(const Frame& chest,const Frame& skull){
    auto local=[&](Vec p){return chest.local(chest.p+p);};
    return {local(skull.x),local(skull.y),local(skull.z),chest.local(skull.p)};
}
Frame rx(float r){float c=std::cos(r),s=std::sin(r);return {{1,0,0},{0,c,s},{0,-s,c}};}
Frame ry(float r){float c=std::cos(r),s=std::sin(r);return {{c,0,-s},{0,1,0},{s,0,c}};}
Frame rz(float r){float c=std::cos(r),s=std::sin(r);return {{c,s,0},{-s,c,0},{0,0,1}};}
void check(bool ok,const char* what="Invalid actor data"){
    if(!ok)throw std::runtime_error(what);
}

struct Reader {
    std::vector<unsigned char> bytes;
    size_t offset=0;
    const unsigned char* take(size_t n){
        check(n<=bytes.size()-offset);
        auto p=bytes.data()+offset;
        offset+=n;
        return p;
    }
    template<class T> T get(){
        T value;
        std::memcpy(&value,take(sizeof(T)),sizeof(T));
        return value;
    }
    template<class T> void read(std::vector<T>& dst,size_t count){
        const auto* src=take(sizeof(T)*count);
        dst.resize(count);
        std::memcpy(dst.data(),src,sizeof(T)*count);
    }
    void end() const {check(offset==bytes.size());}
};
struct Maps {
    sg_image image{};
    sg_view view{};
    void detail(const char* stem,const char* actor){
        if(samtex::load(stem,image,view,actor))return;
        auto name=std::string("actor_")+actor+"_"+stem+".bin";
        Reader file{readAsset(name.c_str())};
        sg_image_desc d{};
        d.width=int(file.get<U32>());d.height=int(file.get<U32>());
        // The high bit marks sRGB plates. Existing unmarked caches are linear.
        const auto levels=file.get<U32>();
        d.num_mipmaps=int(levels & 0x7fffffffu);
        check(d.width==d.height && d.num_mipmaps>=11 && d.num_mipmaps<=13 &&
              d.width==(1<<(d.num_mipmaps-1)),name.c_str());
        size_t length=0;
        for(int i=0;i<d.num_mipmaps;++i)length+=4*(d.width>>i)*(d.height>>i);
        d.data={file.take(length),length};file.end();
        d.pixel_format=(levels & 0x80000000u)?SG_PIXELFORMAT_SRGB8A8:SG_PIXELFORMAT_RGBA8;
        d.label=stem;
        image=sg_make_image(d);
        sg_view_desc v{};v.texture.image=image;
        view=sg_make_view(v);
        check(sg_query_view_state(view)==SG_RESOURCESTATE_VALID,stem);
    }
    void load(const char* name,U32 layers,int size=1024){
        Reader file{readAsset(name)};
        sg_image_desc d{};
        d.type=SG_IMAGETYPE_ARRAY;
        d.width=int(file.get<U32>());d.height=int(file.get<U32>());
        U32 levels=file.get<U32>();
        const auto form=pixels::squeezed(levels);
        d.num_mipmaps=int(levels);d.num_slices=int(file.get<U32>());
        check(d.width==size && d.height==size && d.num_mipmaps==(size==512?10:11) && d.num_slices==int(layers),name);
        size_t length=0;
        for(int i=0;i<d.num_mipmaps;++i)length+=layers*pixels::bytes(U32(d.width>>i),U32(d.height>>i),form);
        d.data={file.take(length),length};file.end();
        d.pixel_format=pixels::format(form);d.label=name;
        image=sg_make_image(d);
        sg_view_desc v{};v.texture.image=image;
        view=sg_make_view(v);
        check(sg_query_view_state(view)==SG_RESOURCESTATE_VALID,name);
    }
    void none(){
        const U32 black=0xff000000u;
        sg_image_desc d{};
        d.type=SG_IMAGETYPE_ARRAY;d.width=d.height=d.num_slices=1;d.pixel_format=SG_PIXELFORMAT_RGBA8;
        d.data={&black,sizeof black};d.label="nothing";
        image=sg_make_image(d);
        sg_view_desc v{};v.texture.image=image;
        view=sg_make_view(v);
    }
    void clear(){
        if(view.id)sg_destroy_view(view);
        if(image.id)sg_destroy_image(image);
    }
};
struct Vertex {
    Vec p,n;
    float u,v,material,weight,sky,extra;
};
struct Mesh {
    sg_buffer vertices{},indices{};
    int count=0;
    // triangles: kept, for whoever wants to draw some of them only.
    void load(Reader& file,std::vector<Vertex>* dynamic=nullptr,std::vector<U32>* triangles=nullptr){
        U32 nv=file.get<U32>(),ni=file.get<U32>();
        check(nv && nv<500000 && ni && ni<1500000 && ni%3==0);
        if(dynamic)file.read(*dynamic,nv);
        const void* src=dynamic?nullptr:file.take(sizeof(Vertex)*nv);
        const auto* ids=file.take(sizeof(U32)*ni);
        if(triangles){triangles->resize(ni);std::memcpy(triangles->data(),ids,sizeof(U32)*ni);}
        setup(src,nv,ids,ni);
    }
    void setup(const void* src,size_t nv,const void* idx,size_t ni){
        sg_buffer_desc b{};
        b.size=sizeof(Vertex)*nv;
        if(src)b.data={src,b.size};
        else b.usage.write_transient=true;
        vertices=sg_make_buffer(b);
        b={};b.usage.index_buffer=true;
        b.data={idx,sizeof(U32)*ni};
        indices=sg_make_buffer(b);
        check(sg_query_buffer_state(vertices)==SG_RESOURCESTATE_VALID &&
              sg_query_buffer_state(indices)==SG_RESOURCESTATE_VALID,"Actor allocation failed");
        count=int(ni);
    }
    void stream(const std::vector<Vertex>& data) const {
        sg_write_buffer_desc write{};
        write.src.data={data.data(),data.size()*sizeof(Vertex)};
        write.dst.buffer=vertices;
        sg_write_buffer_transient(write);
    }
    void clear(){
        if(vertices.id)sg_destroy_buffer(vertices);
        if(indices.id)sg_destroy_buffer(indices);
    }
};


// The same 60 facial channels drive the camera-independent mesh in every
// pass, including the reflection. Normals use matching subdivision stencils.
struct Delta { U32 index; std::int16_t p[3],n[3]; };
using Sample=std::array<float,65>; // 60 shapes, head Euler angles, meet, breath
static_assert(sizeof(Delta)==16 && sizeof(Vertex)==48 && sizeof(Sample)==260);
#include "grief.inl"
struct Performance {
    std::vector<Vertex> rest,posed;
    std::array<std::vector<Delta>,60> shapes;
    std::unordered_map<std::string,std::vector<Sample>> takes;
    Vec eyes[2]{};
    std::array<U32,192> lids{};
    std::array<U32,8> mouth{};
    bool enamel=false;
    Frame gaze[2];
    float pupil=2.35f,aperture=0;
    float adapted=0,adaptTime=-1;
    void adapt(float time,float luminance){
        // A pupil follows sustained illumination, not the brightest pixel
        // or every lamp flash. Use a slower recovery on the dark side.
        float target=1.72f+1.18f/(1.f+3.2f*luminance);
        float dt=time-adaptTime;
        if(adaptTime<0 || dt<0 || dt>.5f)adapted=target;
        else adapted+=(target-adapted)*(1-std::exp(-dt/(target<adapted?.32f:.95f)));
        adaptTime=time;
        pupil=std::clamp(pupil*adapted/2.35f,1.3f,3.6f);
    }
    static Vec fixation(float time){
        // Absolute time makes fast eye corrections identical at every refresh
        // rate and when the studio advances the playhead a frame at a time.
        auto random=[](U32 k){
            k^=k>>16;k*=0x7feb352du;k^=k>>15;k*=0x846ca68bu;k^=k>>16;
            return float(k&65535)/65535.f;
        };
        float step=time/.59f;
        U32 i=U32(std::max(0.f,std::floor(step)));
        auto pick=[&](U32 j){
            return Vec{random(j*3+17)-.5f,random(j*3+18)-.5f,0};
        };
        Vec a=pick(i),b=pick(i+1);
        float phase=step-std::floor(step)-.15f-.60f*random(i*3+19);
        Vec aim=a+(b-a)*smooth(phase/.075f);
        return {.85f*aim.x+.055f*std::sin(time*5.1f),.5f*aim.y+.04f*std::sin(time*3.4f),0};
    }
    float fps=0,lead=0,meet=0,follow=0,listen=0;
    Frame turn;
    Sample offsets{},neutral{};
    bool leadActor=false;
    float pigment[4]={.030f,.012f,.005f,.38f},radius=15.315f;
    std::array<float,4> folds{};
    void load(Reader& file){
        // Legacy SAM1 files have neither enamel colours nor lip references.
        size_t count=0;
        for(auto& vertex:rest){
            if(vertex.material!=18 || vertex.extra>=0)continue;
            float id=-vertex.extra-1;
            check(count<mouth.size() && id>=0 && id<float(rest.size()));
            mouth[count++]=U32(id);
            vertex.extra=0;
        }
        enamel=count==mouth.size();
        for(auto& eye:eyes)eye=file.get<Vec>();
        for(auto& group:shapes){
            U32 n=file.get<U32>();
            check(n<=rest.size());
            if(n)file.read(group,n);
            for(auto& d:group)check(d.index<rest.size());
        }
    }
    void lips(Reader& file){
        U32 count=file.get<U32>();
        fps=file.get<float>();lead=file.get<float>();
        check(count>0 && count<512 && fps==60 && lead==.5f);
        for(U32 i=0;i<count;i++){
            auto label=file.get<std::array<char,32>>();
            auto n=file.get<U32>();
            check(label.back()==0 && n>0 && n<=10000);
            file.read(takes[label.data()],n);
        }
        check(takes.count("idle")>0);
        posed=rest;
    }
    static Sample at(const std::vector<Sample>& clip,float frame,bool loop=false){
        frame=std::max(0.f,frame);
        frame=loop?std::fmod(frame,float(clip.size())):std::min(frame,float(clip.size()-1));
        // The bounded cubic from Slice/Lips.swift keeps plosives crisp even
        // when the sound clock falls between authored 60 Hz samples.
        size_t a=size_t(frame),last=clip.size()-1;
        size_t b=a<last?a+1:(loop?0:last);
        size_t p=a?a-1:(loop?last:0);
        size_t q=b<last?b+1:(loop?0:last);
        float f=frame-float(a),f2=f*f,f3=f*f2;
        Sample out;
        for(size_t i=0;i<out.size();i++){
            float x=clip[a][i],y=clip[b][i];
            float m=.5f*(y-clip[p][i]),n=.5f*(clip[q][i]-x);
            float v=x*(2*f3-3*f2+1)+m*(f3-2*f2+f)+y*(3*f2-2*f3)+n*(f3-f2);
            out[i]=std::clamp(v,std::min(x,y),std::max(x,y));
        }
        return out;
    }
    Frame neck; // how it is bent as he stands; the talking and the looking come on top
    void animate(const Pose& pose,Vec observer,float time,float dt,const Mesh& mesh,bool near,const Studio* studio=nullptr){
        Sample w=at(takes.at("idle"),time*fps,true);
        auto it=takes.find(pose.line);
        if(it!=takes.end()){
            float k=(pose.lineSeconds+lead)*fps;
            Sample line=at(it->second,k);
            float end=pose.lineCut>=0?pose.lineCut+.3f:(float(it->second.size())-1)/fps-lead;
            float alpha=smooth(std::min((pose.lineSeconds-pose.lineFrom+.35f)/.3f,(end-pose.lineSeconds)/.4f));
            for(size_t i=0;i<w.size();i++)w[i]+=(line[i]-w[i])*alpha;
        }
        if(!studio && !leadActor)grieve(w,pose);
        if(studio){
            if(studio->scripted)std::copy_n(studio->weights,w.size(),w.begin());
            else if(!studio->idle)w={};
            for(size_t i=0;i<60;i++){
                offsets[i]+=(studio->extra[i]-offsets[i])*(1-std::exp(-dt/.07f));
                bool speech=(i>=28 && i<=54) || i==57 || i==58;
                w[i]=sat(w[i]*(speech?studio->lips:1)+offsets[i]);
            }
            for(int i=60;i<63;i++)w[i]*=studio->head;
            w[63]=studio->lookAtMe ? std::max(w[63],studio->scripted?0.f:.75f) : 0.f;
        }
        if(leadActor){
            for(int i=0;i<60;++i)w[i]+=neutral[i]*(1-sat(w[i]));
            if(!studio){w[63]=0;for(int i=60;i<63;i++)w[i]*=.26f;}
        }
        // Eye contact leads the head by two short, critically damped stages.
        listen+=(float(pose.listening)-listen)*(1-std::exp(-dt/.32f));
        float contact=sat(w[63]+(leadActor?0.f:.65f)*listen*(1-w[63]));
        float e=1-std::exp(-dt/.09f);
        if(studio)follow+=(contact-follow)*(1-std::exp(-dt/.16f));
        else{meet+=(contact-meet)*e;follow+=(meet-follow)*e;}
        // The head comes round by 13 degrees at most, all of it from 24 degrees aside.
        float aim=39*deg*std::clamp(observer.x/std::max(.01f,std::hypot(observer.x,observer.y))/.4f,-1.f,1.f);
        if(studio)aim=39*deg*std::clamp(std::atan2(observer.x,-observer.y)/(45*deg),-1.f,1.f);
        turn=rz(w[60]*deg+aim*follow/3)*rx(-w[61]*deg)*ry(w[62]*deg);
        Vec pivot{0,.078f,-.105f};
        turn.p=pivot-turn.apply(pivot)+Vec{0,0,.0012f*w[64]};
        turn=neck*turn;          // before the eyes are aimed, which then make up for it

        bool alive=!studio || studio->idle;
        Vec correction=alive?fixation(time):Vec{};
        if(alive){
            // Resting lid tension and a slight unilateral brow response.
            // Preserve full blinks and the actor's intentionally wide eyes.
            float focus=.5f+.5f*std::sin(time*1.45f+.22f*std::sin(time*.9f));
            for(int i=0;i<2;i++){
                float slack=(1-sat(w[14+i]))*(1-sat(w[26+i]));
                w[14+i]+=slack*(i?.033f:.012f);
                w[24+i]=sat(w[24+i]+slack*(i?.052f:.024f)*(.5f+focus));
            }
            w[7]=sat(w[7]+.035f*focus);
            w[10]=sat(w[10]+.025f*(1-focus));
            if((!studio && pose.line.empty()) || (studio && !studio->scripted && !studio->extra[30])){
                w[32]=sat(w[32]+.045f*(1-smooth(w[30]*9)));
            }
        }
        auto both=[&](int i){return .5f*(w[i]+w[i+1]);};
        float smile=both(49),squint=both(12),inner=both(4);
        folds={sat(.8f*inner+.5f*both(6)),sat(both(2)+.35f*inner),
               sat(.8f*squint+.6f*both(24)+.25f*both(14)+.5f*smile),
               sat(smile+.4f*squint+.3f*both(35)+.3f*both(51))};
        pupil=2.35f*(.95f+.75f*both(0));
        aperture=smooth((w[30]-w[32]-.032f)/.06f);
        for(int i=0;i<2;i++){
            // Both eyes converge on the same point, including a close camera.
            Vec u=turn.local(observer)-eyes[i];
            float sign=i==0?1.f:-1.f;
            float yaw=34*deg*(w[20+i]-w[18+i])*sign+contact*std::clamp(std::atan2(u.x,-u.y),-38*deg,38*deg);
            float pitch=deg*(27*w[22+i]-30*w[16+i])+contact*std::atan2(u.z,std::hypot(u.x,u.y));
            float settle=(1-sat(w[14+i]))*deg;
            yaw+=correction.x*settle;
            pitch+=correction.y*settle;
            w[20+i]=std::max(0.f,sign*yaw)/(34*deg);
            w[18+i]=std::max(0.f,-sign*yaw)/(34*deg);
            w[22+i]=std::max(0.f,pitch)/(27*deg);
            w[16+i]=std::max(0.f,-pitch)/(30*deg);
            gaze[i]=rz(yaw+2*deg*sign)*rx(-std::clamp(pitch,-30*deg,27*deg));
        }
        posed=rest;
        if(near){
            for(size_t i=0;i<shapes.size();i++){
                if(std::abs(w[i])<.001f)continue;
                const float a=w[i]/500000,b=w[i]/16000;
                for(auto& d:shapes[i]){
                    auto& p=posed[d.index];
                    p.p=p.p+Vec{d.p[0]*a,d.p[1]*a,d.p[2]*a};
                    p.n=p.n+Vec{d.n[0]*b,d.n[1]*b,d.n[2]*b};
                }
            }
            for(auto it=posed.rbegin();it!=posed.rend() && it->material==4;++it){
                int side=it->p.x>0?0:1;
                it->p=gaze[side].apply(it->p-eyes[side])+eyes[side];
                it->n=gaze[side].apply(it->n);
                // Follow the real lid margins, including during a blink.
                for(int row=0;row<2;row++){
                    int from=(side*2+row)*48;
                    float value=1;
                    if(it->n.y<-.50f){
                        Vec a=posed[lids[from]].p;
                        for(int j=1;j<48;j++){
                            Vec b=posed[lids[from+j]].p,e=b-a,g=it->p-a;
                            Vec d=g-e*sat(g.dot(e)/std::max(e.squared(),1.e-10f));
                            value=std::min(value,d.squared());a=b;
                        }
                    }
                    (row==0?it->sky:it->extra)=std::sqrt(value);
                }
            }
        }
        mesh.stream(posed);
    }
};
// Render all 1,252,140 authored knots. A strand is stored once, in the
// moving tangent frame of its root, with paired vertices for a thin ribbon.
struct Groom {
    Mesh fixed,lens,water,tracks;
    // Waterline borrows the animated face vertices. Only its indices are owned.
    sg_buffer waterline{};
    int marginCount=0;
    struct Track {U32 index;Vec point,normal;};
    std::vector<Track> runs;
    std::vector<Vec> runTangent;
    std::vector<Vertex> film;
    bool running=false;
    Vec opticalCenter[2]{};
    float opticalRadius[2]{};
    struct Drop {U32 index;Vec point,radius,up;};
    std::vector<Drop> drops;
    std::vector<Vec> dropTangent;
    std::vector<Vertex> beads;
    bool wet=false;
    sg_buffer vertices{};
    Maps frames;
    std::vector<U32> root;
    std::vector<Vec> tangent;
    std::vector<unsigned char> table;
    // A tuft as the native game has it. A part of its strands, from the first on, is still the whole tuft.
    struct Tuft {U32 kind,first,count,knots;Vec at;float r;Vec axis;float spread,wide,missing,widen,none;};
    static_assert(sizeof(Tuft)==64);
    std::vector<Tuft> tufts;
    // The triangles of a tuft, for all of its knots and for every second one: the same for every tuft of a kind.
    struct Strip {U32 knots,step;sg_buffer indices;};
    std::vector<Strip> strips;
    // What of the hair is drawn, and how wide: for an eye, or for a lamp that throws its shadow.
    struct Comb {Frame head;Vec eye;float pixel=0,share=1;bool shadow=false;float least=0;}; // least: never less than this part, 1 is every knot
    template<class Seen,class Width> void comb(const Comb& c,sg_sampler sampler,Seen&& seen,Width&& width) const {
        for(const auto& g:tufts){
            if(c.shadow && (g.kind==2 || g.kind>3))continue;
            const Vec to=c.eye-c.head.point(g.at);
            const float far=std::sqrt(to.squared());
            if(g.kind<3){ // all of it on the far side of the head
                const float a=std::clamp(c.head.apply(g.axis).dot(to)/far,-1.f,1.f);
                if(std::cos(std::max(0.f,std::acos(a)-std::acos(std::clamp(g.spread,-1.f,1.f))))<-.45f)continue;
            }
            if(!c.shadow && !seen(to*-1.f,g.r))continue;
            const float dot=std::max(1e-6f,c.pixel*far);
            const U32 step=c.least<1 && g.kind<2 && (c.shadow || dot>.0007f)?2:1;
            float share=c.shadow?(g.kind==0?c.share:g.kind==1?std::min(1.f,c.share*2):1):
                g.kind<3?std::min(1.f,std::max(.12f,2*g.wide/dot*2.2f))*c.share:1;
            share=std::clamp(std::max(share,c.least),.02f,1.f);
            const U32 count=std::max(1u,U32(float(g.count)*share));
            width(std::pow(g.missing/share,c.shadow?g.widen:.6f)*(step==2?1.3f:1)*(g.kind==3?1.35f:g.kind==1?1.15f:1));
            sg_bindings b{};
            b.vertex_buffers[0]=vertices;b.vertex_buffer_offsets[0]=int(g.first*48);
            for(auto& s:strips)if(s.knots==g.knots && s.step==step)b.index_buffer=s.indices;
            b.views[VIEW_rootFrames]=frames.view;b.samplers[SMP_rootSampler]=sampler;
            sg_apply_bindings(b);
            sg_draw(0,int(count*((g.knots-2)/step+1)*6),1);
        }
    }
    void load(Reader& file){
        U32 nv=file.get<U32>(),ni=file.get<U32>();
        check(nv && nv<500000 && ni && ni<1500000 && ni%3==0);
        std::vector<Vertex> v;
        std::vector<U32> ids;
        file.read(v,nv);file.read(ids,ni);
        std::vector<U32> a,b;
        for(U32 i:ids){
            check(i<nv);
            (v[i].material==22?b:a).push_back(i);
        }
        // Allow for the thickness of the studio jersey over the shoulders.
        // The collar itself stays snug at the throat as the head turns.
        for(auto& vertex:v)if(vertex.material==46){
            Vec& p=vertex.p;
            float seam=smooth((std::abs(p.x)-.026f)/.038f);
            p.x*=1+.037f*seam;
            p.z+=.0016f*seam;
        }
        fixed.setup(v.data(),nv,a.data(),a.size());
        if(b.empty())return;
        lens.setup(v.data(),nv,b.data(),b.size());
        // Measure each lens from the original modeled rim in head coordinates.
        for(int side=0;side<2;++side){
            Vec lo{9,9,9},hi{-9,-9,-9};
            for(U32 i:b){
                Vec q=v[i].p;
                if((q.x>0?0:1)!=side)continue;
                lo={std::min(lo.x,q.x),std::min(lo.y,q.y),std::min(lo.z,q.z)};
                hi={std::max(hi.x,q.x),std::max(hi.y,q.y),std::max(hi.z,q.z)};
            }
            opticalCenter[side]=(lo+hi)*.5f;
            opticalRadius[side]=.5f*std::max(hi.x-lo.x,hi.z-lo.z);
        }
    }
    void strands(Performance& face){
        size_t faceCount=face.rest.size();
        Reader file{readAsset(face.leadActor?"actor_jules_groom.bin":"actor_sam_groom.bin")};
        check(!std::memcmp(file.take(4),"GRM3",4),"Old hair: run tools/cook_characters.py");
        U32 n=file.get<U32>(),ng=file.get<U32>(),nk=file.get<U32>();
        check(n && n<=faceCount && ng && ng<1000 && nk && nk<3500000);
        file.read(root,n);file.read(tangent,n);file.read(tufts,ng);
        for(auto i:root)check(i<faceCount);
        sg_buffer_desc d{};
        {
            // One knot on disk. The two sides of a ribbon share its tangent and root.
            std::vector<unsigned char> ribbon(size_t(nk)*48);
            const auto* knots=file.take(size_t(nk)*24);
            std::int16_t side=32767;
            for(U32 i=0;i<nk;i++){
                auto* p=ribbon.data()+48*size_t(i);
                std::memcpy(p,knots+24*size_t(i),24);
                std::memcpy(p+24,p,24);
                std::memcpy(p+30,&side,2);
            }
            d.data={ribbon.data(),ribbon.size()};
            vertices=sg_make_buffer(d);
        }
        for(const auto& g:tufts){
            check(g.kind<6 && g.count && g.count<100000 && g.knots>=3 && g.knots<=64 &&
                  g.first<nk && size_t(g.count)*g.knots<=nk-g.first);
            if(std::any_of(strips.begin(),strips.end(),[&](const Strip& s){return s.knots==g.knots;}))continue;
            U32 most=0;
            for(const auto& o:tufts)if(o.knots==g.knots)most=std::max(most,o.count);
            for(U32 step:{1u,2u}){
                std::vector<U32> index;index.reserve(size_t(most)*((g.knots-2)/step+1)*6);
                for(U32 i=0;i<most;i++)for(U32 j=0;j<g.knots-1;j+=step){
                    const U32 a=2*(i*g.knots+j),c=2*(i*g.knots+std::min(j+step,g.knots-1));
                    index.insert(index.end(),{a,a+1,c,c,a+1,c+1});
                }
                check(index.size()==size_t(most)*((g.knots-2)/step+1)*6);
                d={};d.usage.index_buffer=true;d.data={index.data(),index.size()*4};
                strips.push_back({g.knots,step,sg_make_buffer(d)});
                check(sg_query_buffer_state(strips.back().indices)==SG_RESOURCESTATE_VALID,"Groom allocation failed");
            }
        }
        face.lids=file.get<std::array<U32,192>>();
        for(auto i:face.lids)check(i<faceCount);
        U32 many=file.get<U32>();check(many && many<5000);
        file.read(drops,many);file.read(dropTangent,many);
        if(file.offset<file.bytes.size()){
            check(!std::memcmp(file.take(4),"WET1",4));
            U32 nm=file.get<U32>(),nr=file.get<U32>(),nt=file.get<U32>();
            check(nm && nm<100000 && nm%3==0 && nr && nr<100000 && nt && nt<500000 && nt%3==0);
            std::vector<U32> edges;
            file.read(edges,nm);
            for(U32 id:edges)check(id<faceCount && face.rest[id].material==48);
            d={};d.usage.index_buffer=true;d.data={edges.data(),nm*sizeof(U32)};
            waterline=sg_make_buffer(d);marginCount=int(nm);
            check(sg_query_buffer_state(waterline)==SG_RESOURCESTATE_VALID,"Tear film");
            file.read(runs,nr);file.read(runTangent,nr);file.read(edges,nt);
            for(auto& run:runs)check(run.index<faceCount);
            for(U32 id:edges)check(id<nr);
            film.resize(nr);
            tracks.setup(nullptr,nr,edges.data(),nt);
        }
        file.end();
        std::vector<U32> tri;
        for(U32 i=0;i<many;++i){
            check(drops[i].index<faceCount);
            for(U32 ring=0;ring<4;ring++)for(U32 j=0;j<10;j++){
                U32 a=i*50+ring*10+j,b=i*50+ring*10+(j+1)%10;
                tri.insert(tri.end(),{a,b,a+10,a+10,b,b+10});
            }
        }
        beads.resize(many*50);
        water.setup(nullptr,beads.size(),tri.data(),tri.size());
        sg_image_desc img{};
        img.width=1024;img.height=int((3*n+1023)/1024);
        table.resize(size_t(img.width)*img.height*4);
        img.usage.write_transient=true;img.pixel_format=SG_PIXELFORMAT_RGBA8;
        frames.image=sg_make_image(img);
        sg_view_desc v{};v.texture.image=frames.image;
        frames.view=sg_make_view(v);
        check(sg_query_view_state(frames.view)==SG_RESOURCESTATE_VALID &&
              sg_query_buffer_state(vertices)==SG_RESOURCESTATE_VALID,"Groom allocation failed");
    }
    void droplets(const Performance& face,bool visible,float damp){
        wet=visible && damp>.02f;
        running=wet && damp>.10f && !runs.empty();
        if(running){
            for(size_t i=0;i<runs.size();i++){
                auto& run=runs[i];
                auto& origin=face.posed[run.index];
                Vec t=runTangent[i],n=origin.n.unit();
                t=(t-n*t.dot(n)).unit();
                Frame f{t,t.cross(n),n,origin.p};
                film[i]={f.point(run.point),f.apply(run.normal),origin.u,origin.v,49,origin.weight,1,0};
            }
            tracks.stream(film);
        }
        if(!wet)return;
        static const auto hemisphere=[]{
            std::array<Vec,50> points{};
            for(int k=0;k<50;k++){
                float theta=(k%10)*(.2f*pi),phi=float(k/10)*.405f;
                points[k]={std::cos(theta)*std::sin(phi),std::sin(theta)*std::sin(phi),std::cos(phi)};
            }
            return points;
        }();
        for(size_t i=0;i<drops.size();i++){
            auto& drop=drops[i];
            const auto& origin=face.posed[drop.index];
            Vec t=dropTangent[i],n=origin.n.unit();
            t=(t-n*t.dot(n)).unit();
            Frame frame{t,t.cross(n),n,origin.p};
            Vec e=drop.radius*.72f;
            float r=std::max(drop.radius.x,drop.radius.y);
            for(size_t j=0;j<50;j++){
                auto u=hemisphere[j];
                Vec offset{u.x*e.x,u.y*e.y,u.z*e.z};
                Vec m{u.x/std::max(e.x/r,.2f),u.y/std::max(e.y/r,.2f),u.z/std::max(e.z/r,.2f)};
                beads[i*50+j]={frame.point(offset+drop.point),frame.apply(m.unit()),origin.u,origin.v,47,
                               origin.weight,float(j/10)*.25f,
                               std::round((n.x+1)*1023.f)+2048.f*std::round((n.y+1)*1023.f)+(n.z<0?4194304.f:0)};
            }
        }
        water.stream(beads);
    }
    void animate(const Performance& face){
        auto dir=[](unsigned char* dst,Vec q){
            dst[0]=static_cast<unsigned char>(sat(.5f+.5f*q.x)*255+.5f);
            dst[1]=static_cast<unsigned char>(sat(.5f+.5f*q.y)*255+.5f);
            dst[2]=static_cast<unsigned char>(sat(.5f+.5f*q.z)*255+.5f);
        };
        for(size_t i=0;i<root.size();i++){
            auto j=root[i];
            const auto& v=face.posed[j];
            Vec n=v.n.unit(),axis=face.rest[j].n.cross(n);
            float k=1/std::max(.02f,1+face.rest[j].n.dot(n));
            Vec t=tangent[i],d=axis.cross(t);
            t=(t+d+axis.cross(d)*k).unit();
            unsigned char* dst=table.data()+12*i;
            auto encode=[&](int c,float x){
                U32 u=U32(sat((x+.255f)/.51f)*65280+.5f);
                dst[c]=static_cast<unsigned char>(u>>8);
                dst[c+3]=static_cast<unsigned char>(u&255);
            };
            encode(0,v.p.x);encode(1,v.p.y);encode(2,v.p.z);
            dir(dst+6,t);dir(dst+9,n);
        }
        sg_write_image_desc write{};
        write.src.data={table.data(),table.size()};
        write.dst.image=frames.image;
        sg_write_image_transient(write);
    }
    void clear(){
        fixed.clear();lens.clear();water.clear();tracks.clear();frames.clear();
        if(waterline.id)sg_destroy_buffer(waterline);
        if(vertices.id)sg_destroy_buffer(vertices);
        for(auto& strip:strips)sg_destroy_buffer(strip.indices);
        strips.clear();
    }
};
void strandLayout(sg_pipeline_desc& p){
    p.layout={};
    p.layout.attrs[0].format=SG_VERTEXFORMAT_SHORT4N;
    p.layout.attrs[1].format=SG_VERTEXFORMAT_BYTE4N;
    p.layout.attrs[2].format=SG_VERTEXFORMAT_BYTE4N;
    p.layout.attrs[3].format=SG_VERTEXFORMAT_UBYTE4N;
    p.layout.attrs[4].format=SG_VERTEXFORMAT_FLOAT;
}
struct Shadow {
    sg_shader shader{},strandShader{};
    sg_pipeline pipeline{},hair{};
    sg_image color{},depth{};
    sg_view target{},z{},view{};
    cast_rows_t rows{};
    bool enabled=false;
    int size=0;
    void init(bool mobile){
        size=mobile?768:1536;
        sg_image_desc d{};
        d.width=d.height=size;d.usage.color_attachment=true;
        d.pixel_format=SG_PIXELFORMAT_RGBA8;
        color=sg_make_image(d);
        d.usage.color_attachment=false;d.usage.depth_stencil_attachment=true;
        d.pixel_format=SG_PIXELFORMAT_DEPTH;
        depth=sg_make_image(d);
        sg_view_desc v{};
        v.color_attachment.image=color;target=sg_make_view(v);
        v={};v.depth_stencil_attachment.image=depth;z=sg_make_view(v);
        v={};v.texture.image=color;view=sg_make_view(v);
        sg_pipeline_desc p{};
        p.shader=shader=sg_make_shader(face_shadow_shader_desc(sg_query_backend()));
        p.sample_count=1;p.depth.pixel_format=SG_PIXELFORMAT_DEPTH;
        p.depth.compare=SG_COMPAREFUNC_LESS_EQUAL;p.depth.write_enabled=true;
        p.colors[0].pixel_format=SG_PIXELFORMAT_RGBA8;
        p.index_type=SG_INDEXTYPE_UINT32;
        p.layout.buffers[0].stride=sizeof(Vertex);
        p.layout.attrs[0].format=SG_VERTEXFORMAT_FLOAT3;
        p.layout.attrs[1].format=SG_VERTEXFORMAT_FLOAT4;
        p.layout.attrs[1].offset=24;
        pipeline=sg_make_pipeline(p);
        strandLayout(p);
        p.shader=strandShader=sg_make_shader(groom_shadow_shader_desc(sg_query_backend()));
        hair=sg_make_pipeline(p);
        check(sg_query_pipeline_state(pipeline)==SG_RESOURCESTATE_VALID &&
              sg_query_pipeline_state(hair)==SG_RESOURCESTATE_VALID,"Face shadow pipeline failed");
    }
    // coat: draws what they wear, in the same picture.
    template<class Coat> void cast(Vec light,const Frame& turn,const Mesh& face,const Groom& groom,sg_sampler sampler,bool standalone,bool glasses,Coat&& coat){
        const Vec origin{0,.08f,-.05f};
        Vec f=(origin-light).unit();
        Vec x=f.cross(std::abs(f.z)>.99f?Vec{0,1,0}:Vec{0,0,1}).unit();
        Vec y=x.cross(f);
        put(rows.shadowRight,x*4.8f,-x.dot(origin)*4.8f);
        put(rows.shadowUp,y*4.8f,-y.dot(origin)*4.8f);
        put(rows.shadowDepth,f,-f.dot(origin));
        turn.copy(rows.rotateX,rows.rotateY,rows.rotateZ);
        rows.flags[2]=std::max(.31f,std::sqrt((light-origin).squared()));
        rows.flags[3]=1+.30f/rows.flags[2];
        rows.flags[0]=standalone;rows.flags[1]=glasses;
        sg_pass pass{};
        pass.attachments.colors[0]=target;
        pass.attachments.depth_stencil=z;
        pass.action.colors[0].load_action=SG_LOADACTION_CLEAR;
        pass.action.colors[0].clear_value={1,1,1,1};
        sg_begin_pass(pass);
        sg_apply_pipeline(pipeline);
        for(auto mesh:{face,groom.fixed}){
            sg_bindings b{};b.vertex_buffers[0]=mesh.vertices;b.index_buffer=mesh.indices;
            sg_apply_bindings(b);
            sg_apply_uniforms(UB_cast_rows,sg_range{&rows,sizeof rows});
            sg_draw(0,mesh.count,1);
        }
        sg_apply_pipeline(hair);
        // A tenth of the hair on a light phone, a quarter elsewhere, and so much wider.
        groom.comb({turn,light,0,size<1024?.1f:.25f,true},sampler,[](Vec,float){return true;},[&](float wide){
            rows.tress[0]=wide;sg_apply_uniforms(UB_cast_rows,sg_range{&rows,sizeof rows});
        });
        coat(rows);
        sg_end_pass();
    }
    void clear(){
        if(!pipeline.id)return;
        sg_destroy_pipeline(hair);sg_destroy_shader(strandShader);
        sg_destroy_pipeline(pipeline);sg_destroy_shader(shader);
        sg_destroy_view(view);sg_destroy_view(target);sg_destroy_view(z);
        sg_destroy_image(color);sg_destroy_image(depth);
    }
};
// The visibility transfer is static. The lighting and surface metric change
// with each pose and are shared by every view (including wet reflections).
struct Diffusion {
    Maps transfer;
    U32 points=0;
    sg_pipeline gather{},spread{};
    sg_shader flatShader{},spreadShader{};
    sg_sampler clamp{};
    struct Plane {
        sg_image image{};
        sg_view target{},texture{};
        void create(int size){
            sg_image_desc d{};
            d.width=d.height=size;d.pixel_format=SG_PIXELFORMAT_RGBA16F;
            d.usage.color_attachment=true;d.sample_count=1;
            image=sg_make_image(d);
            sg_view_desc v{};
            v.color_attachment.image=image;target=sg_make_view(v);
            v={};v.texture.image=image;texture=sg_make_view(v);
            check(sg_query_view_state(texture)==SG_RESOURCESTATE_VALID,"Skin diffusion surface");
        }
        void clear(){
            sg_destroy_view(target);sg_destroy_view(texture);sg_destroy_image(image);
        }
    } energy,metric,scratch;
    void load(Reader& file,size_t vertices){
        if(file.offset==file.bytes.size())return; // pre-transfer SAM1
        check(!std::memcmp(file.take(4),"SHT2",4));
        points=file.get<U32>();check(points && points<=vertices);
        std::vector<unsigned short> texels;
        file.read(texels,20*points);
        texels.resize((texels.size()+4095)/4096*4096);
        sg_image_desc d{};
        d.width=1024;d.height=int(texels.size()/4096);
        d.pixel_format=SG_PIXELFORMAT_RGBA16F;
        d.data={texels.data(),texels.size()*sizeof(unsigned short)};
        transfer.image=sg_make_image(d);
        sg_view_desc v{};v.texture.image=transfer.image;
        transfer.view=sg_make_view(v);
        check(sg_query_view_state(transfer.view)==SG_RESOURCESTATE_VALID,"Skin transfer");
    }
    void init(int size){
        if(gather.id)return;
        energy.create(size);metric.create(size);scratch.create(size);
        sg_sampler_desc sampler{};
        sampler.mag_filter=sampler.min_filter=SG_FILTER_LINEAR;
        sampler.wrap_u=sampler.wrap_v=SG_WRAP_CLAMP_TO_EDGE;
        clamp=sg_make_sampler(sampler);
        sg_pipeline_desc p{};
        p.sample_count=1;p.depth.pixel_format=SG_PIXELFORMAT_NONE;
        p.colors[0].pixel_format=SG_PIXELFORMAT_RGBA16F;
        p.shader=spreadShader=sg_make_shader(skin_spread_shader_desc(sg_query_backend()));
        spread=sg_make_pipeline(p);
        p.shader=flatShader=sg_make_shader(skin_light_shader_desc(sg_query_backend()));
        p.color_count=2;p.colors[1].pixel_format=SG_PIXELFORMAT_RGBA16F;
        p.index_type=SG_INDEXTYPE_UINT32;
        p.layout.attrs[0].format=SG_VERTEXFORMAT_FLOAT3;
        p.layout.attrs[1].format=SG_VERTEXFORMAT_FLOAT3;
        p.layout.attrs[2].format=SG_VERTEXFORMAT_FLOAT4;
        p.layout.attrs[3].format=SG_VERTEXFORMAT_FLOAT2;
        gather=sg_make_pipeline(p);
        check(sg_query_pipeline_state(gather)==SG_RESOURCESTATE_VALID &&
              sg_query_pipeline_state(spread)==SG_RESOURCESTATE_VALID,"Skin scattering pipeline");
    }
    void render(const Mesh& face,sg_bindings b,const actor_pose_t& pose,const actor_light_t& light){
        sg_pass pass{};
        pass.attachments.colors[0]=energy.target;
        pass.attachments.colors[1]=metric.target;
        for(int i=0;i<2;i++){
            pass.action.colors[i].load_action=SG_LOADACTION_CLEAR;
            pass.action.colors[i].clear_value={0,0,0,0};
        }
        sg_begin_pass(pass);
        sg_apply_pipeline(gather);
        b.vertex_buffers[0]=face.vertices;b.index_buffer=face.indices;
        sg_apply_bindings(b);
        sg_apply_uniforms(UB_actor_pose,sg_range{&pose,sizeof pose});
        sg_apply_uniforms(UB_actor_light,sg_range{&light,sizeof light});
        sg_draw(0,face.count,1);
        sg_end_pass();
        for(int i=0;i<2;++i){
            pass={};
            pass.attachments.colors[0]=i?energy.target:scratch.target;
            pass.action.colors[0].load_action=SG_LOADACTION_DONTCARE;
            sg_begin_pass(pass);
            sg_apply_pipeline(spread);
            b={};
            b.views[VIEW_metricMap]=metric.texture;
            b.views[VIEW_irradianceMap]=i?scratch.texture:energy.texture;
            b.samplers[SMP_spreadSampler]=clamp;
            sg_apply_bindings(b);
            spread_axis_t axis{};
            axis.direction[i]=1;axis.direction[2]=pose.mode[3];
            sg_apply_uniforms(UB_spread_axis,sg_range{&axis,sizeof axis});
            sg_draw(0,3,1);
            sg_end_pass();
        }
    }
    void reset(){
        if(!gather.id)return;
        energy.clear();metric.clear();scratch.clear();
        sg_destroy_pipeline(gather);sg_destroy_pipeline(spread);
        sg_destroy_shader(flatShader);sg_destroy_shader(spreadShader);
        sg_destroy_sampler(clamp);
        gather={};
    }
};
struct Sit {
    float age=0,cycle=0,next=7,since=9,turn=.37f;
    Vec lean,pace;
    std::array<float,4> now{};
    Vec step(float dt,const Car& c,bool seated){
        age+=dt;since+=dt;next-=dt;
        cycle=std::fmod(cycle+dt/(3.5f+.5f*std::sin(age*.23f)),1.f);
        float b=cycle<.4f ? .5f-.5f*std::cos(pi*cycle/.4f) :
                cycle<.88f ? .5f+.5f*std::cos(pi*(cycle-.4f)/.48f) : 0;
        Vec target=seated ? Vec{std::clamp(c.aside*.0042f,-.020f,.020f),std::clamp(c.ahead*.0036f,-.024f,.012f),0}
                          : Vec{.003f*std::sin(age*.71f),0,0};
        for(int i=0;i<4;i++){
            float h=std::min(dt,.05f)/4;
            pace=pace+((target-lean)*70-pace*9)*h;
            lean=lean+pace*h;
        }
        if(next<=0){since=0;turn=std::fmod(turn*7.13f+.31f,1.f);next=11+14*turn;}
        float k=since<1.3f?std::sin(pi*since/1.3f):0;
        float cold=.0009f*k*k*std::sin(age*2*pi*9.3f)*(.7f+.3f*std::sin(age*17));
        now={b,lean.x,lean.y,cold};
        return {lean.x+cold,lean.y,.002f*b};
    }
};

// Full cloth and rigid parts use the same time weights as the head bones.
struct Actor {
    bool visible=false,ready=false;
    Frame body,head;
    Mesh face,coat[3];
    struct Piece {int first=0,count=0;} pieces[4];     // of the last
    Mesh open;                  // the face with only as much neck as an open collar shows
    Maps wardrobe,skin[7];
    Groom details;
    Shadow shadow[2];
    Diffusion diffusion;
    actor_light_t lighting{};
    actor_light_t cloth{};      // for what Sam wears while he waits: the street as it is
    actor_pose_t skinPose{};
    Performance performance;
    void load(bool lead){
        if(ready)return;
        // Jules's clothes are with the walking body; here is only something to bind.
        if(lead)wardrobe.none();
        else wardrobe.load("actor_sam_maps.bin",11);
        const char* stems[]={"skin-c","skin-s","neck-c","neck-s","eye","crease0","crease1"};
        for(int i=0;i<7;i++)skin[i].detail(stems[i],lead?"jules":"sam");
        Reader file{readAsset(lead?"actor_jules_face.bin":"actor_sam.bin")};
        check(!std::memcmp(file.take(4),lead?"JFC1":"SAM1",4));
        performance.leadActor=lead;
        if(lead){
            std::memcpy(performance.pigment,file.take(16),16);
            performance.radius=file.get<float>();
            std::memcpy(performance.neutral.data(),file.take(240),240);
        }
        std::vector<U32> triangles;
        face.load(file,&performance.rest,&triangles);
        if(!lead)collar(triangles);
        performance.load(file);
        details.load(file);
        performance.lips(file);
        if(!lead)for(auto& mesh:coat){
            const size_t from=file.offset+8;
            std::vector<U32> ids;
            mesh.load(file,nullptr,&ids);
            if(&mesh!=&coat[2])continue;
            // Jacket, trousers, what is small, hands: one after the other.
            for(size_t i=0;i<ids.size();i+=3){
                float kind;
                std::memcpy(&kind,file.bytes.data()+from+ids[i]*sizeof(Vertex)+offsetof(Vertex,material),4);
                const int k=int(kind)-11;
                check(k>=0 && k<4 && (!pieces[k].count || pieces[k].first+pieces[k].count==int(i)),"What Sam wears in the car");
                if(!pieces[k].count)pieces[k].first=int(i);
                pieces[k].count+=3;
            }
        }
        diffusion.load(file,performance.rest.size());
        file.end();
        std::vector<unsigned char>().swap(file.bytes);
        details.strands(performance);
        ready=true;
    }
    // For clothes that lie closer to the nape than the skin under them goes: behind,
    // the neck ends inside the collar; in front it goes down to the T-shirt's band.
    void collar(const std::vector<U32>& triangles){
        // How high that band lies, 11 mm apart from the middle outwards.
        static constexpr float ring[]={-.2093f,-.2078f,-.2040f,-.1978f,-.1910f,-.1835f,-.1782f,-.1740f,-.1657f};
        auto shows=[&](U32 i){
            const Vertex& v=performance.rest[i];
            if(v.material!=2)return true;
            const float x=std::abs(v.p.x),q=std::min(x/.011f,7.999f);
            const int k=int(q);
            if(v.p.y<.133f && v.p.z<ring[k]+(ring[k+1]-ring[k])*(q-k)-.0070f-.11f*std::min(x,.07f))return false;
            return v.p.y<.078f+.025f || v.p.z>-.105f-.034f;
        };
        std::vector<U32> kept;
        for(size_t i=0;i<triangles.size();i+=3)
            if(shows(triangles[i]) && shows(triangles[i+1]) && shows(triangles[i+2]))kept.insert(kept.end(),triangles.begin()+i,triangles.begin()+i+3);
        sg_buffer_desc b{};
        b.usage.index_buffer=true;b.data={kept.data(),kept.size()*sizeof(U32)};
        open.vertices=face.vertices;open.indices=sg_make_buffer(b);open.count=int(kept.size());
        check(sg_query_buffer_state(open.indices)==SG_RESOURCESTATE_VALID,"Collar");
    }
    void resetLighting(){
        for(auto& map:shadow){map.clear();map={};}
        diffusion.reset();
    }
    void clear(){
        if(open.indices.id)sg_destroy_buffer(open.indices);
        face.clear();details.clear();resetLighting();diffusion.transfer.clear();
        for(auto& mesh:coat)mesh.clear();
        wardrobe.clear();
        for(auto& map:skin)map.clear();
    }
};
#include "air.inl"
#include "garment.inl"
// What shines on people. The game's own list differs from the city's at the
// theatre: the two lanterns at the ends of its front light the street only.
const std::vector<Lamp>& lampsFor(const Roads& roads){
    static std::vector<Lamp> list;
    static size_t known=0;
    if(known!=roads.lamps.size()){
        known=roads.lamps.size();list.clear();
        for(auto& l:roads.lamps)if(std::abs(l.y+4.45f)>.01f || (std::abs(l.x+10.6f)>.01f && std::abs(l.x-17.6f)>.01f))list.push_back(l);
        for(Lamp l:{Lamp{14.7f,20,3.61f,0},Lamp{8.8f,14.5f,3.61f,0}}){
            bool there=false;
            for(auto& q:list)there|=std::abs(q.x-l.x)<.01f && std::abs(q.y-l.y)<.01f;
            if(!there)list.push_back(l);
        }
    }
    return list;
}
#include "crowd.inl"
// What he wears in the car, in the native game's own blocks: src/vehicles.cpp draws it.
struct Seat {
    Crowd::Wear pictures[9];
    void load(bool small){
        if(pictures[0].view.id)return;
        static constexpr const char* names[]={"jacket-c","jacket-s","trousers-c","trousers-s","bits-c","bits-s","hands-c","hands-s","light"};
        const bool astc=Crowd::blocks();
        for(int i=0;i<9;i++){
            const auto data=readAsset((std::string(astc?"actor_wear_seat_":"actor_worn_seat_")+names[i]+(astc?".astc":".bin")).c_str());
            check(astc?Crowd::hang(pictures[i],data,(small?2048u:4096u)>>(i==8)):Crowd::plain(pictures[i],data),"What Sam wears in the car: run tools/cook_crowd.py");
        }
    }
    void clear(){
        for(auto& p:pictures)if(p.view.id){sg_destroy_view(p.view);sg_destroy_image(p.image);}
        *this={};
    }
};
#include "hands.inl"
#include "phone.inl"
// The car as his head sees it from the passenger's seat: tools/cook_cars.py.
struct CabinSeen {
    int side=0;
    std::vector<float> rows; // red, green, blue, and how much of it is only glass
    void load(){
        if(side)return;
        Reader file{readAsset("cabin-seen.bin")};
        check(!std::memcmp(file.take(4),"SEE1",4),"Run tools/cook_cars.py");
        side=int(file.get<U32>());
        check(side>=8 && side<=128);
        std::vector<std::uint16_t> half;
        file.read(half,size_t(side)*side*24);file.end();
        for(auto h:half){
            const int e=h>>10&31;
            rows.push_back(e?std::ldexp(float((h&1023)+1024),e-25):std::ldexp(float(h&1023),-24));
        }
    }
    // d: in the car's own space. wide: how many dots either way count.
    std::array<float,4> at(Vec d,float wide=0) const {
        const float v[]={d.x,d.y,d.z},m[]={std::abs(d.x),std::abs(d.y),std::abs(d.z)};
        const int axis=m[0]>=m[1] && m[0]>=m[2]?0:m[1]>=m[2]?1:2,face=axis*2+(v[axis]<0);
        const float a=v[axis?0:1]/m[axis],b=v[axis==2?1:2]/m[axis];
        std::array<float,4> sum{};
        const int n=wide>0?3:1;
        for(int j=0;j<n;j++)for(int i=0;i<n;i++){
            const float x=std::clamp((a+1)*side/2-.5f+(n>1?(i-1)*wide:0),0.f,side-1.001f),y=std::clamp((b+1)*side/2-.5f+(n>1?(j-1)*wide:0),0.f,side-1.001f);
            const int c=int(x),r=int(y);
            for(int k=0;k<4;k++){
                const auto dot=[&](int cx,int ry){return rows[((size_t(face)*side+ry)*side+cx)*4+k];};
                const float top=dot(c,r)+(dot(c+1,r)-dot(c,r))*(x-c),low=dot(c,r+1)+(dot(c+1,r+1)-dot(c,r+1))*(x-c);
                sum[k]+=(top+(low-top)*(y-r))/float(n*n);
            }
        }
        return sum;
    }
};
struct State {
    Crowd crowd;
    Pose pose;
    Studio controls;
    bool standalone=false;
    Sam previous=Sam::absent;
    Arms arms;
    Phones phones;
    ArmPaint paint;
    actor_light_t armLight{};
    float armWet=0;
    Actor sam,lead;
    Seat seat;
    CabinSeen round;
    bool inside=false;              // the eye is in the car
    bool afoot=false;               // Sam is on his own feet, and his body is there
    int faced=-1;                   // whose finished head Jules's is: in crowd.visible
    float glow=0,calm=1;            // inside the car; what is left of the lamps for Sam's face in the street
    bool seated(const Actor& a) const {return !a.performance.leadActor && !afoot && pose.sam==Sam::passenger;}
    ReflectionBinder reflections=nullptr;
    Maps skin[3],marquee;
    struct SkySample { Vec direction,radiance; };
    std::vector<SkySample> sky;
    Sit sit;
    Frame car;
    sg_pipeline pipe{},lensPipe{};
    sg_shader shader{},strandShader{},beamShader{};
    sg_pipeline strandPipe{},beamPipe{};    // beam: in the headlamps' picture, made for a street only
    sg_sampler sampler,pores,flesh{},compare{};
    sg_image fallback{},nothing{};
    sg_view blank{},unshaded{};     // the last: no headlamps, where there is no street
    bool mobile=false,look=false,ultra=false;
    float sceneHeight=1080,offscreen=0;
    float last=-1,offstage=0,dome=0,door=0;
    int outfit=0;
    sg_pixel_format hdr{};
    int samples=1;
    void loadArms(){
        if(!skin[0].view.id){
            if(!prepareBlock("hands"))return;
            const char* stems[]={"hand-c","hand-s","hand-m"};
            for(int i=0;i<3;i++)skin[i].detail(stems[i],"jules");
        }
        arms.load();phones.load(hdr,samples);paint.load(hdr,samples,mobile);
    }
    // Reflection pictures of the rooms, boiled down to what lights a hand.
    struct RoomLight { Vec at,lo,hi,key,keyColor,side,sideColor,sky[9]; };
    std::vector<RoomLight> rooms;
    void moveArms(const Pose&,const Drive&,const Roads&,const Walk&,const SceneView&,float dt);
} s;

void lightingMaps(Actor& actor,sg_bindings& b){
    b.views[VIEW_faceShade]=actor.shadow[0].enabled?actor.shadow[0].view:s.blank;
    b.views[VIEW_otherShade]=actor.shadow[1].enabled?actor.shadow[1].view:s.blank;
    b.views[VIEW_transferMap]=actor.diffusion.transfer.view.id?actor.diffusion.transfer.view:s.blank;
    b.samplers[SMP_actorLinear]=s.sampler;
    b.samplers[SMP_transferSampler]=s.sampler;
}

void paint(Actor& actor,const Mesh& mesh,const Maps& map,const Frame& pose,const Frame& joint,
           actor_pose_t& frame,const actor_light_t& light,int mode){
    pose.copy(frame.frameX,frame.frameY,frame.frameZ);
    joint.copy(frame.bendX,frame.bendY,frame.bendZ);
    frame.mode[0]=float(mode);
    sg_bindings b{};
    b.vertex_buffers[0]=mesh.vertices;
    b.index_buffer=mesh.indices;
    b.views[VIEW_actorMaps]=map.view;
    if(s.reflections)s.reflections(b);
    else{
        b.views[VIEW_localField]=s.blank;
        b.views[VIEW_localPanoramas]=s.marquee.view.id?s.marquee.view:map.view;
        b.samplers[SMP_localSampler]=s.sampler;
        b.views[VIEW_beamDepth]=s.unshaded;
        b.samplers[SMP_beamSampler]=s.compare;
    }
    lightingMaps(actor,b);
    b.views[VIEW_scattered]=light.rig[1]>.5f?actor.diffusion.energy.texture:s.blank;
    for(int i=0;i<7;i++)b.views[VIEW_faceColor+i]=actor.skin[i].view.id?actor.skin[i].view:s.blank;
    b.samplers[SMP_actorLinear]=s.pores;
    sg_apply_bindings(b);
    sg_apply_uniforms(UB_actor_pose,sg_range{&frame,sizeof frame});
    sg_apply_uniforms(UB_actor_light,sg_range{&light,sizeof light});
    sg_draw(0,mesh.count,1);
}
} // namespace

void set(const Pose& pose){s.pose=pose;vehicles::company=pose.sam==Sam::passenger;}
const Held& held(){return s.phones.out;}
// The clear part of the picture: the glass before the eyes. While it comes up
// or goes, the clear part is larger than the picture and shrinks onto it.
handset::Glass glass(float){
    const auto& h=s.phones.out;
    if(!h.seen || h.focus<.02f)return {};
    float x0=1e9f,x1=-1e9f,y0=1e9f,y1=-1e9f;
    for(auto& q:h.quad){x0=std::min(x0,q[0]);x1=std::max(x1,q[0]);y0=std::min(y0,q[1]);y1=std::max(y1,q[1]);}
    float more=2.4f*(1-h.focus);
    return {(x0+x1)/2,(y0+y1)/2,x1-x0+more,y1-y0+more,s.phones.wide};
}
void drawGripMask(bool){}
bool tapCradle(float x,float y){
    Frame at;at.p={x,y,Phones::deep};
    return s.arms.reach(Arms::cradleTap,Phones::dash()*at,1.5f);
}
bool windWindow(bool up){return s.arms.reach(Arms::windowDown,Arms::winder(),1,up);}
bool winderAt(float* at){
    return s.phones.cabin && Phones::project(s.car.point({.77f,-.288f,.565f}),s.phones.eye,s.phones.across,s.phones.upward,at) &&
        at[0]>=.04f && at[0]<=.96f && at[1]>=.04f && at[1]<=.96f;
}
float reaching(){return s.arms.lever.clip<0?-1:s.arms.lever.act;}

void quality(bool ultra,int sceneHeight){
    if(s.ultra!=ultra && s.mobile){
        s.sam.resetLighting();s.lead.resetLighting();
    }
    s.ultra=ultra;
    s.sceneHeight=float(std::max(1,sceneHeight));
}

void load(sg_pixel_format hdr,int samples,bool mobile,ReflectionBinder reflections){
    s.reflections=reflections;
    s.crowd.setup(hdr,samples);
    s.mobile=mobile;s.hdr=hdr;s.samples=samples;
    if(reflections){
        sg_pipeline_desc p{};
        p.shader=s.beamShader=sg_make_shader(actor_beam_shader_desc(sg_query_backend()));
        rays::caster(p);
        p.index_type=SG_INDEXTYPE_UINT32;
        p.layout.buffers[0].stride=sizeof(Vertex);
        p.layout.attrs[0].format=SG_VERTEXFORMAT_FLOAT3;
        p.layout.attrs[1].format=SG_VERTEXFORMAT_FLOAT4;p.layout.attrs[1].offset=24;
        s.beamPipe=sg_make_pipeline(p);
        check(sg_query_pipeline_state(s.beamPipe)==SG_RESOURCESTATE_VALID,"Actor shadow pipeline failed");
    }
    // Separate studio and offscreen runs do not load the handset atlas.
    U32 black=0xff000000u;
    sg_image_desc bitmap{};
    bitmap.width=bitmap.height=1;bitmap.pixel_format=SG_PIXELFORMAT_RGBA8;
    bitmap.data={&black,sizeof black};
    s.fallback=sg_make_image(bitmap);
    sg_view_desc view{};view.texture.image=s.fallback;
    s.blank=sg_make_view(view);
    sg_sampler_desc sampler{};
    sampler.mag_filter=sampler.min_filter=sampler.mipmap_filter=SG_FILTER_LINEAR;
    sampler.wrap_u=sampler.wrap_v=SG_WRAP_REPEAT;
    s.sampler=sg_make_sampler(sampler);
    sampler.max_anisotropy=8;
    s.pores=sg_make_sampler(sampler);
    sampler.max_anisotropy=4;sampler.wrap_u=sampler.wrap_v=SG_WRAP_CLAMP_TO_EDGE;
    s.flesh=sg_make_sampler(sampler);
    if(!reflections){
        sampler={};
        sampler.mag_filter=sampler.min_filter=SG_FILTER_LINEAR;sampler.compare=SG_COMPAREFUNC_LESS_EQUAL;
        s.compare=sg_make_sampler(sampler);
        sg_image_desc one{};
        one.width=one.height=4;one.pixel_format=SG_PIXELFORMAT_DEPTH;one.usage.depth_stencil_attachment=true;
        s.nothing=sg_make_image(one);
        view.texture.image=s.nothing;
        s.unshaded=sg_make_view(view);
    }
    sg_pipeline_desc p{};
    p.shader=s.shader=sg_make_shader(actor_shader_desc(sg_query_backend()));
    check(sg_query_shader_state(p.shader)==SG_RESOURCESTATE_VALID,"Actor shader failed");
    p.colors[0].pixel_format=hdr;p.sample_count=samples;
    p.depth.pixel_format=SG_PIXELFORMAT_DEPTH;p.depth.compare=SG_COMPAREFUNC_LESS_EQUAL;p.depth.write_enabled=true;
    p.index_type=SG_INDEXTYPE_UINT32;
    p.layout.attrs[0].format=SG_VERTEXFORMAT_FLOAT3;
    p.layout.attrs[1].format=SG_VERTEXFORMAT_FLOAT3;
    p.layout.attrs[2].format=SG_VERTEXFORMAT_FLOAT4;
    p.layout.attrs[3].format=SG_VERTEXFORMAT_FLOAT2;
    s.pipe=sg_make_pipeline(p);
    check(sg_query_pipeline_state(s.pipe)==SG_RESOURCESTATE_VALID,"Actor pipeline failed");
    p.depth.write_enabled=false;
    auto& blend=p.colors[0].blend;
    blend.enabled=true;
    blend.src_factor_rgb=SG_BLENDFACTOR_SRC_ALPHA;
    blend.dst_factor_rgb=SG_BLENDFACTOR_ONE_MINUS_SRC_ALPHA;
    blend.src_factor_alpha=SG_BLENDFACTOR_ONE;
    blend.dst_factor_alpha=SG_BLENDFACTOR_ONE_MINUS_SRC_ALPHA;
    // The original coated lenses add reflected radiance, using their
    // independent opacity only to attenuate the surface behind the glass.
    blend.src_factor_rgb=SG_BLENDFACTOR_ONE;
    s.lensPipe=sg_make_pipeline(p);
    blend.src_factor_rgb=SG_BLENDFACTOR_SRC_ALPHA;
    check(sg_query_pipeline_state(s.lensPipe)==SG_RESOURCESTATE_VALID,"Actor lens failed");
    p.shader=s.strandShader=sg_make_shader(strands_shader_desc(sg_query_backend()));
    strandLayout(p);
    p.depth.write_enabled=true;
    blend.enabled=samples==1;
    p.alpha_to_coverage_enabled=samples>1 && !Crowd::masks();
    s.strandPipe=sg_make_pipeline(p);
    check(sg_query_pipeline_state(s.strandPipe)==SG_RESOURCESTATE_VALID,"Groom pipeline failed");
}

static void prepareFace(Actor& actor,float time,bool close,const Roads* roads);
// Somebody who sets off leans, and that slants them: the same as a turn.
static Frame upright(const Frame& f){
    Frame o;
    o.z=f.z.unit();o.x=f.y.cross(o.z).unit();o.y=o.z.cross(o.x);o.p=f.p;
    return o;
}
static bool headVisible(Vec sight,const float* right,const float* front,const float* up,float r=.29f){
    const float far=vec(front).squared();  // 1, or less for a mirror's eye
    auto inFrame=[&](Vec axis,float scale){
        return std::abs(sight.dot(axis))*scale<=sight.dot(vec(front))+r*std::sqrt(far+scale*scale);
    };
    return inFrame(vec(right),right[3]) && inFrame(vec(up),front[3]);
}
void update(const Drive& d,const Roads& roads,float time,SceneView view){
    s.dome=view.dome;s.door=view.door;
    s.standalone=false;
    float dt=std::clamp(time-s.last,0.f,.1f);
    if(time-s.last>1 && s.last>=0){ // nobody saw what the hands did behind the black, or the map
        s.arms.stop();s.phones.place=Phone::away;s.phones.shown=false;s.phones.carry=0;s.phones.out={};
    }
    s.last=time;
    const auto& c=d.car;
    auto& actor=s.sam;
    const auto& camera=view.indoors?d.camera:d.lens();
    const Vec eye{camera.x,camera.y,camera.z};
    s.crowd.mobile=s.mobile;s.crowd.ultra=s.ultra;s.crowd.reflections=s.reflections;s.crowd.blank=s.blank;
    if(view.front)s.crowd.pixel=2/(s.sceneHeight*view.front[3]);
    auto& lead=s.lead;
    if(s.mobile && !lead.visible && lead.ready){
        s.offscreen+=dt;
        // Keep rapid camera changes warm, but give back the long hair,
        // animation streams and skin targets once the player drives away.
        if(s.offscreen>(d.driving?2.f:24.f) && (d.driving || !d.onFoot)){
            lead.clear();lead={};
        }
    }
    // How bright it is inside the car.
    s.glow=(d.inCabin()?.022f:s.door>.05f?.05f*s.door:d.outside() && s.pose.sam==Sam::passenger?.13f:.004f)+.16f*sat(std::max(s.dome,s.pose.lamp));
    s.crowd.glow=s.glow;s.inside=d.inCabin();
    // The player's own headlamps.
    s.crowd.beam[3]=0;
    if(view.beams){
        put(s.crowd.beam,vec(view.beams->at),view.lights);put(s.crowd.beamWay,vec(view.beams->way),0);
        s.crowd.beamLeft[0]=view.beams->left;s.crowd.beamLeft[1]=view.beams->right;
    }
    s.crowd.prepare(d,roads,eye,view,time);
    s.car=rz(pi-c.yaw)*rx(-c.pitch)*ry(-c.roll);
    s.car.p={c.x,c.y,c.z};
    // His face goes on the shoulders that the crowd draws, once both are read.
    if(s.crowd.friends[Crowd::sam].walk && (actor.ready || prepareBlock("sam"))){actor.load(false);s.seat.load(s.mobile && !s.ultra);}
    body::samReady=actor.ready && s.crowd.friends[Crowd::sam].walk>0;
    const bool afoot=body::samReady && body::sam.there;
    if(s.previous!=s.pose.sam || s.afoot!=afoot){
        s.sit={};s.look=false;actor.performance.adaptTime=-1;
        actor.performance.meet=actor.performance.follow=actor.performance.listen=0;
        s.previous=s.pose.sam;s.afoot=afoot;
    }
    actor.visible=s.pose.sam!=Sam::absent && !afoot;
    if(afoot)for(auto& v:s.crowd.visible)if(v.guest==Crowd::sam && v.seat<0 && v.dist<9 && !v.headless){
        const Frame chest=upright(v.chest),skull=upright(v.skull);
        const Vec to=(eye-skull.p).unit();
        if(-skull.y.dot(to)<=-.72f)break;       // the back of his head: the light one looks the same
        v.bare=actor.visible=true;
        actor.body=v.stand;actor.head=chest;
        const Vec observer=chest.local(eye);
        actor.performance.neck=relative(chest,skull);
        actor.performance.animate(s.pose,observer,time,dt,actor.face,true);
        actor.details.animate(actor.performance);
        prepareFace(actor,time,observer.squared()<(s.ultra?15.f:6.25f),&roads);
        break;
    }
    if(!actor.ready && !afoot && !(actor.visible && prepareBlock("sam")))actor.visible=false; // a browser is still fetching them
    if(actor.visible && !afoot){
        actor.load(false);
        const bool seated=s.seated(actor);
        if(seated)s.seat.load(s.mobile && !s.ultra);
        Frame& neck=actor.performance.neck;
        neck={};
        if(seated){
            actor.body=s.car;
            actor.head={};actor.head.p={-.36f,.19f,1.18f};
            s.outfit=2;
        }else{
            constexpr float x=-11.4f,y=-26.2f;
            actor.body=rz(pi-.38f);actor.body.p={x,y,d.ground.height(x,y)};
            if((!d.driving && std::hypot(eye.x-x,eye.y-y)<=9) || !s.pose.line.empty())s.look=true;
            // Same two bind frames as Roam.stance in the standing-body pack.
            Frame skull=s.look ? rz(-4*deg)*rx(-9*deg) : rz(-6*deg)*ry(-6*deg)*rx(16*deg);
            skull.p=s.look ? Vec{.036752f,-.128080f,1.694943f} : Vec{.016727f,-.217193f,1.618268f};
            actor.head=rz(-deg)*ry(3*deg)*rx((s.look?1:7)*deg);
            actor.head.p=s.look?Vec{.05439f,-.13009f,1.67762f}:Vec{.05218f,-.18152f,1.65746f};
            neck=relative(actor.head,skull);
            s.outfit=s.look?1:0;
        }
        actor.head.p=actor.head.p+s.sit.step(dt,c,seated);
        actor.head=actor.body*actor.head;
        Vec observer=actor.head.local(eye);
        actor.visible=observer.squared()<110*110;
        if(actor.visible){
            // Continue dialogue and posture when looking at the road. Pay for
            // the two light views and skin only when a camera can see the head.
            Vec sight=actor.head.p-eye,reflected=sight;
            reflected.z+=2*(view.mirrorZ-actor.head.p.z);
            bool needed=!view.front || headVisible(sight,view.right,view.front,view.up) ||
                        headVisible(reflected,view.right,view.front,view.up);
            for(int i=0;i<view.glasses;i++){
                const auto& glass=view.mirrors[i];
                needed|=headVisible(actor.head.p-vec(glass.at),glass.right,glass.front,glass.up);
            }
            actor.performance.animate(s.pose,observer,time,dt,actor.face,needed && observer.squared()<(s.mobile?100:196));
            if(needed)actor.details.animate(actor.performance);
            prepareFace(actor,time,needed && observer.squared()<(s.ultra?15.f:6.25f),&roads);
        }
    }
    // Jules's finished head, when it is near and its face can be seen.
    const bool was=s.faced>=0;
    s.faced=-1;lead.visible=false;
    for(size_t i=0;i<s.crowd.visible.size();i++){
        auto& v=s.crowd.visible[i];
        if(v.guest!=Crowd::jules || v.seat>=0 || v.headless || v.dist>=3.4f+(was?.15f:0))continue;
        const Frame chest=upright(v.chest),skull=upright(v.skull);
        if(-skull.y.dot((eye-chest.p).unit())<=(was?-.76f:-.71f))continue;
        if(!lead.ready && !prepareBlock("jules"))continue;
        lead.load(true);
        lead.visible=v.bare=true;s.faced=int(i);s.offscreen=0;
        lead.body=v.stand;lead.head=chest;
        auto& perf=lead.performance;
        const Vec observer=chest.local(eye);
        // The neck follows the chest, the skull follows the walking track.
        perf.neck=relative(chest,skull);
        perf.animate(s.pose,observer,time,dt,lead.face,true);
        lead.details.animate(perf);
        prepareFace(lead,time,observer.squared()<(s.ultra?15.f:4.f),&roads);
    }
    // Jules's own hands and the phones. Seen over the shoulder there are none.
    Pose pose=s.pose;
    if(body::jules.there && (!body::jules.headless || pose.phone!=Phone::cradle))pose.phone=Phone::away;
    pose.cabin=d.inCabin() && !d.byHand() && wheelHands;
    if(view.indoors)s.loadArms();       // a hand for the doors
    const bool door=body::door.clip!=body::DoorWork::none;
    const bool wanted=pose.phone!=Phone::away || pose.cabin || door || (pose.desk && view.indoors);
    s.offstage=wanted?0:s.offstage+dt;
    if(wanted || s.phones.shown || s.arms.busy())s.moveArms(pose,d,roads,camera,view,dt);
    else{s.arms.stop();s.phones.shown=s.phones.clamp=s.phones.lies=false;s.phones.out={};s.phones.place=Phone::away;}
    const auto& hold=s.phones;
    body::handFree=s.arms.ready() && !pose.cabin && (hold.place==Phone::away || hold.place==Phone::cradle) &&
        (!s.arms.busy() || s.arms.atDoor());
}

sg_view loadStudioSky(){
    if(s.marquee.view.id)return s.marquee.view;
    Reader file{readAsset("studio_marlow.tex")};
    U32 width=file.get<U32>(),height=file.get<U32>(),levels=file.get<U32>();
    check(width==512 && height==256 && levels==5,"Invalid studio panorama");
    size_t bytes=0;
    for(U32 i=0;i<levels;i++)bytes+=(width>>i)*(height>>i)*4;
    auto src=file.take(bytes);file.end();
    sg_image_desc d{};
    d.width=width;d.height=height;d.type=SG_IMAGETYPE_ARRAY;d.num_slices=1;
    // The file has logarithms, the street's panoramas and the shader light itself (RG11B10F).
    std::vector<U32> light(bytes/4);
    const auto pack=[](unsigned char c,int fine){
        const float v=(std::exp2(c*(16.f/255))-1)/256;
        if(v<std::ldexp(1.f,-14))return U32(v*std::ldexp(1.f,14+fine)+.5f);
        int e;const float m=std::frexp(v,&e);
        return std::min((U32(e+14)<<fine)+U32((m*2-1)*(1<<fine)+.5f),(31u<<fine)-1);
    };
    for(size_t i=0;i<light.size();++i)light[i]=pack(src[i*4],6)|pack(src[i*4+1],6)<<11|pack(src[i*4+2],5)<<22;
    d.num_mipmaps=levels;d.pixel_format=SG_PIXELFORMAT_RG11B10F;
    d.data={light.data(),bytes};s.marquee.image=sg_make_image(d);
    sg_view_desc v{};v.texture.image=s.marquee.image;s.marquee.view=sg_make_view(v);
    check(sg_query_view_state(s.marquee.view)==SG_RESOURCESTATE_VALID,"Studio panorama");
    // Integrate solid angle over every source texel once. During animation
    // only the binned light directions need projecting into the head frame.
    constexpr int nx=48,ny=24;
    s.sky.resize(nx*ny);
    for(U32 y=0;y<height;++y){
        float lat=pi*(.5f-(y+.5f)/height);
        float solid=std::cos(lat)*(2*pi/(width*height)); // dOmega / pi
        for(U32 x=0;x<width;++x){
            auto& bin=s.sky[(y*ny/height)*nx+x*nx/width];
            auto pixel=src+(x+y*width)*4;
            auto decode=[](unsigned char c){return (std::exp2(c*(16.f/255))-1)/256;};
            Vec e{decode(pixel[0]),decode(pixel[1]),decode(pixel[2])};
            float a=2*pi*((x+.5f)/width-.5f);
            Vec dir{std::sin(a)*std::cos(lat),std::cos(a)*std::cos(lat),std::sin(lat)};
            bin.radiance=bin.radiance+e*solid;
            bin.direction=bin.direction+dir*(e.dot({.3f,.59f,.11f})*solid);
        }
    }
    for(auto& bin:s.sky)bin.direction=bin.direction.unit();
    return s.marquee.view;
}

void studio(const Studio& controls,const float* eyeTime,float dt){
    auto& actor=controls.jules?s.lead:s.sam;
    actor.load(controls.jules);
    s.lead.visible=s.sam.visible=s.afoot=false;
    s.standalone=true;s.controls=controls;
    actor.body={};actor.head={};s.pose={};actor.visible=true;
    actor.performance.neck={};
    actor.performance.animate(s.pose,vec(eyeTime),eyeTime[3],std::max(0.f,dt),actor.face,true,&s.controls);
    actor.details.animate(actor.performance);
    prepareFace(actor,eyeTime[3],!controls.old,nullptr);
}

namespace {
using Sky=std::array<Vec,9>;
void project(Sky& sky,Vec d,Vec e,float first=.98f,float second=.945f){
    float y[]={.282095f,.488603f*d.y,.488603f*d.z,.488603f*d.x,
        1.092548f*d.x*d.y,1.092548f*d.y*d.z,.315392f*(3*d.z*d.z-1),
        1.092548f*d.x*d.z,.546274f*(d.x*d.x-d.y*d.y)};
    for(int i=0;i<9;++i)sky[i]=sky[i]+e*(pi*y[i]*(i==0?1.f:i<4?first:second));
}
struct Rig {
    struct Source {Vec p,c;float size,power;int order=-1;};
    // The studio's authored drive uses an ordered, eight-lobe environment.
    // Keep the city independent of authoring order and use every nearby post.
    std::array<Source,14> row{};
    int rowCount=0;
    bool studioRow=false;
    Vec mid;
    Frame head;
    Sky local{},world{};
    Source best[3]{},inside[2]{};
    int interiors=0;
    const CabinSeen* seen=nullptr;  // he sits in the car: only what comes in by a window reaches him
    Frame car;
    explicit Rig(Frame pose):mid(pose.point({0,.03f,-.03f})),head(pose){}
    void ambient(Vec color){
        local[0]=local[0]+color*(4*pi*.282095f);
        world[0]=local[0];
    }
    void street(Vec at,float ground,float power){
        auto six=air.sample(at,ground);
        for(int i=0;i<6;i++){
            Vec d;
            (&d.x)[i/2]=i%2?-1.f:1.f;
            // A side's light falls off with the square of the cosine: exactly this much in each band.
            Vec e=six[i]*(power*2/3);
            project(world,d,e,.75f,.4f);
            project(local,(head.local(mid+d)-head.local(mid)).unit(),e,.75f,.4f);
        }
    }
    // The street through the windows, and what the light inside makes of the rest.
    void aboard(const CabinSeen& round,const Frame& at,float ground,float power,Vec inside){
        seen=&round;car=at;
        const auto six=air.sample(mid,ground);
        constexpr int many=96;
        for(int i=0;i<many;i++){
            const float z=1-2*(i+.5f)/many,r=std::sqrt(1-z*z),a=i*2.399963f;
            const Vec d{std::cos(a)*r,std::sin(a)*r,z},w=car.apply(d);
            const auto o=seen->at(d);
            const Vec e=(six[w.x>0?0:1]*(w.x*w.x)+six[w.y>0?2:3]*(w.y*w.y)+six[w.z>0?4:5]*(w.z*w.z))*(power*o[3])+Vec{o[0]*inside.x,o[1]*inside.y,o[2]*inside.z};
            project(world,w,e*(4.f/many),1,1);
            project(local,(head.local(mid+w)-head.local(mid)).unit(),e*(4.f/many),1,1);
        }
    }
    void indirect(Source lamp,float weight){
        if(weight<=0 || lamp.power<=0)return;
        Vec d=lamp.p-mid;
        if(seen)weight*=.85f*seen->at((car.local(lamp.p)-car.local(mid)).unit(),.7f)[3];
        Vec e=lamp.c*(weight/std::max(.01f,d.squared()));
        project(world,d.unit(),e);
        project(local,(head.local(lamp.p)-head.local(mid)).unit(),e);
    }
    void add(Vec at,Vec color,float size,bool interior=false){
        float strength=color.dot({.30f,.59f,.11f})/std::max(.01f,(at-mid).squared());
        if(strength<=0)return;
        Source a{at,color,size,strength};
        if(interior){
            if(interiors<2)inside[interiors++]=a;
            return;
        }
        if(studioRow){
            a.order=rowCount;
            row[rowCount++]=a;
        }
        for(auto& b:best)if(a.power>b.power)std::swap(a,b);
        if(!studioRow)indirect(a,1);
    }
    int finish(actor_pose_t& pose,actor_light_t& light){
        int n=0;
        auto direct=[&](Source a,float fraction,bool exterior){
            put(light.emitter[n],a.p,a.size);
            put(light.powerRGB[n++],a.c*fraction,float(exterior));
        };
        // Crossfade the shadow budget into angular lighting at a tie. The
        // next lamp has no direct energy at the instant a slot changes.
        float remaining[2]={1,1};
        for(int k=0;k<2;k++)if(best[k].power>0){
            float f=best[2].power>0?smooth((best[k].power/best[2].power-1)/.6f):1;
            remaining[k]=1-f;
            if(!studioRow)indirect(best[k],1-f);
            if(f>0)direct(best[k],f,true);
        }
        if(studioRow){
            // Fade a lobe into its slot over the first part of the handoff.
            // An abrupt eviction here causes a visible flash in the reference.
            float slots=8;
            for(int j=0;j<rowCount && slots>0;j++){
                float f=j==best[0].order?remaining[0]:j==best[1].order?remaining[1]:1;
                indirect(row[j],f*sat(slots));
                slots-=smooth(std::sqrt(f/.24f));
            }
        }else indirect(best[2],1);
        int mapped=n;
        for(int i=0;i<interiors;i++)direct(inside[i],1,false);
        light.rig[0]=float(n);
        for(int i=0;i<9;i++){
            put(pose.airSH[i],local[i],0);
            put(light.environment[i],world[i],0);
        }
        return mapped;
    }
};

void studioLights(Rig& rig,const Studio& q,float time){
    float k=std::exp2(q.bright),a=q.azimuth*deg,b=q.elevation*deg;
    Vec way{std::sin(a)*std::cos(b),-std::cos(a)*std::cos(b),std::sin(b)};
    Vec cold{.62f,.72f,.85f},mid{1,.76f,.52f},hot{1,.44f,.12f};
    Vec c=q.warm<.5f?cold+(mid-cold)*(2*q.warm):mid+(hot-mid)*(2*q.warm-1);
    if(q.light==5){
        // Late-night portrait at the street capture. The hot sign colours
        // the edge of the face, with a shop window as a large key.
        for(const auto& bin:s.sky){
            Vec d=bin.direction,e=bin.radiance*(.24f*k);
            project(rig.world,d,e);
            project(rig.local,rig.head.local(rig.head.p+d),e);
        }
        rig.add(way*2.1f,c*(3.65f*k),.69f);
        rig.add({-.88f,1.65f,.76f},Vec{1,.105f,.048f}*(7.8f*k),.64f);
        rig.add({1.55f,-.32f,.2f},Vec{.26f,.60f,1}*(.19f*k),.48f,true);
        return;
    }
    rig.ambient(q.light==3?Vec{.024f,.018f,.0135f}:q.light==4?Vec{.21f,.165f,.12f}*k:Vec{.0035f,.005f,.0075f});
    if(q.light<3)rig.add({-.28f,-.70f,-.36f},Vec{.55f,.85f,.75f}*(.055715f*(q.light==2?k:1)),.14f,true);
    switch(q.light){
        case 1:
            rig.studioRow=true;
            for(int i=-3;i<=3;i++){
                float y=-26.f*i+std::fmod(time*13,26.f);
                rig.add({3.4f,y,6.2f},c*(47*k),.30f);
                rig.add({-8.2f,y+13,6.2f},c*(47*k),.30f);
            }
            break;
        case 2: break;
        case 3:
            rig.add(way*2.2f,c*(3.039f*k),.7f);
            rig.add({1.6f,-.6f,.4f},Vec{.85f,.78f,.68f}*(.8104f*k),.6f);
            break;
        case 4: rig.add(way*2.4f,c*(1.4182f*k),1.1f);break;
        default:
            rig.add(way*2.35f,c*(4.6598f*k),.16f);
            rig.add({1.3f,.25f,.55f},Vec{1,.55f,.22f}*(1.6208f*k),.12f);
    }
}

// Every street lamp near by, and the lamps of the cars. Inside a car only what
// comes in at a window.
// strength: how much of a lamp gets through a clear pane, or is wanted in the street.
// calm: no more than a certain sum reaches a face in the street; how much is left.
void posts(Rig& rig,const Roads& roads,bool seated,float strength=2.4f*.85f,bool cars=true,float* calm=nullptr);
void streetLights(Actor& actor,Rig& rig,const Roads& roads){
    const bool seated=s.seated(actor);
    float lamp=sat(std::max(s.dome,s.pose.lamp));
    if(seated){
        // The roof and the doors keep some two thirds of the street's light off.
        const float roof=sat((s.glow-.03f)/.16f);
        const Vec dash=Vec{.55f,.85f,.75f}*.112f,at=s.car.point({-.08f,-.51f,.82f});
        s.round.load();
        rig.aboard(s.round,s.car,s.car.p.z,2.4f,Vec{.004f,.004f,.004f}+(s.inside?Vec{1,.75f,.45f}*(.5f*(.03f+.16f*lamp)):
            Vec{1,.75f,.45f}*(.5f*s.glow)+Vec{1,.80f,.55f}*(.12f*roof)));
        // The dials and the bulb. The native game has a third lamp behind his head for when he is looked at
        // from outside, but four are all a face can have, and two are always in the street: strand_fs draws that edge.
        rig.add(at,dash,.14f,true);
        const float bulb=s.inside?.14f*lamp:.10f*roof;
        if(bulb>0)rig.add(s.car.point({-.06f,.09f,1.45f}),Vec{1,.70f,.40f}*bulb,.06f,true);
        posts(rig,roads,true,2.4f);
    }else if(actor.performance.leadActor){
        // The even light has the street lamps in it already, so there is less of both.
        rig.ambient({.002f,.002f,.002f});
        rig.street(rig.mid,actor.body.p.z,.8f);
        posts(rig,roads,false,.55f,false);
    }else{
        s.calm=1;
        posts(rig,roads,false,1,true,&s.calm);
        rig.ambient({.002f,.002f,.002f});
        rig.street(rig.mid,actor.body.p.z,.55f+.45f*s.calm);
        if(!s.afoot)rig.add(actor.body.point(s.look?Vec{-.04f,-.25f,1.28f}:Vec{-.06f,-.15f,1.58f}),
                Vec{.51f,.70f,1}*(s.look?.048f:.002f),.085f,true);
    }
}
void posts(Rig& rig,const Roads& roads,bool seated,float strength,bool cars,float* calm){
    std::vector<Rig::Source> lamps;
    auto window=[&](Vec pos){
        if(!seated || rig.seen)return strength; // the window is then found for each spot of his face
        // Match the three raked planes and apertures in vehicles.glsl.
        // Integrate across a head-width at the window to soften pillar crossings.
        Vec a=s.car.local(rig.mid),b=(s.car.local(pos)-a).unit();
        bool driver=b.x>0;
        if(!driver)a.x=-a.x;
        b.x=std::abs(b.x);
        auto cross=[&](Vec p,Vec n){return b.dot(n)>.001f?(p-a).dot(n)/b.dot(n):1000.f;};
        float tf=cross({0,-.475f,1.1431f},{0,-.6972f,.7169f});
        float ts=cross({.72f,.2f,1.123f},{.936f,0,.352f});
        float tb=cross({0,1.3647f,1.1502f},{0,.7695f,.6386f});
        float t=std::min({tf,ts,tb});
        if(t>50)return 0.f;
        Vec h=a+b*t;
        float edge;
        if(t==ts){
            float y=h.y,z=h.z;
            float front=std::min({y+.475f-.31f*sat((z-.945f)/.36f),.228f-y,z-.942f,1.306f-z});
            if(driver && s.door>.25f)front=std::max(front,std::min({y+.55f,.26f-y,z-.34f,1.33f-z}));
            float back=std::min({y-.315f,1.015f-.155f*sat((z-.95f)/.36f)-y,z-.95f,1.306f-z,std::abs(y-.8f)-.012f});
            edge=std::max(front,back);
        }else{
            float bottom=tf<tb?.944f:.968f;
            float top=sat((h.z-bottom)/(1.336f-bottom));
            float width=tf<tb?.715f-.125f*top:.690f-.090f*top;
            edge=std::min({width-std::abs(h.x),h.z-bottom,1.336f-h.z});
        }
        float blur=.095f+.035f*t;
        return strength*smooth(.5f+.5f*edge/blur);
    };
    for(auto l:lampsFor(roads)){
        Vec pos{l.x,l.y,l.z};
        float d2=(pos-rig.mid).squared();
        if(d2>=45*45 || dark::off(l.x,l.y,l.z))continue;
        float fade=(1-smooth((std::sqrt(d2)-30)/15))*window(pos);
        bool tall=l.tall>.5f;
        lamps.push_back({pos,(tall?Vec{1,.5f,.17f}*47:Vec{1,.36f,.085f}*24)*fade,tall?.30f:.20f,0});
    }
    if(cars)for(const auto& car:roads.visible)if(car.lights>0){
        Frame m=rz(pi-car.yaw)*rx(-car.pitch)*ry(-car.roll);
        m.p={car.x,car.y,car.z};
        Vec bulb=m.point({0,-2.2f,.68f});
        Vec delta=rig.mid-bulb;
        float dist=std::sqrt(delta.squared()),beam=-delta.unit().dot(m.y);
        if(dist>=60 || beam<=.5f)continue;
        float focus=sat(2*beam-1);
        float watts=60*car.lights*(1-dist/60)*window(bulb)*std::pow(focus,6.f);
        lamps.push_back({bulb,Vec{1,.88f,.70f}*watts,.5f,0});
    }
    if(calm){
        // Close to a lamp there is so much of its light that dark skin goes pale and
        // black hair ginger. A cameraman would close the lens a little.
        constexpr float most=.37f;
        float sum=0;
        for(auto& l:lamps)sum+=l.c.x/((l.p-rig.head.p).squared()+1);
        *calm=sum>most?most*(1+.35f*std::log(sum/most))/sum:1;
        for(auto& l:lamps)l.c=l.c**calm;
    }
    for(auto& l:lamps)rig.add(l.p,l.c,l.size);
}
} // namespace

void State::moveArms(const Pose& pose,const Drive& d,const Roads& roads,const Walk& camera,const SceneView& view,float dt){
    loadArms();
    if(!arms.ready())return;
    if(rooms.empty()){
        Reader f{readAsset("room_light.dat")};
        check(!std::memcmp(f.take(4),"RML1",4),"Run tools/cook_room_light.py");
        U32 n=f.get<U32>();
        check(n && n<=32);
        f.read(rooms,n);f.end();
    }
    Frame eye;
    float across,upward;
    if(view.front && view.right){
        eye={vec(view.right),vec(view.front),vec(view.up),{camera.x,camera.y,camera.z}};
        across=1/view.right[3];upward=1/view.front[3];
    }else{
        eye=rz(-camera.yaw)*rx(camera.pitch)*ry(camera.roll);
        eye.p={camera.x,camera.y,camera.z};
        const float aspect=pose.box[0]/pose.box[1];
        across=std::tan(camera.fov*deg*.5f)*std::max(1.f,aspect);upward=across/aspect;
    }
    const bool out=!view.indoors && !pose.cabin && !pose.wheel;
    // How much of the street's light reaches them. Less than all while they belong
    // to somebody in a car, though the eye is outside it.
    const float shaded=pose.cabin || view.indoors?1:pose.wheel?.22f:.4f;
    phones.tick(arms,pose,eye,car,across,upward,d.car.steer*15,out,dt);
    if(!arms.count && !phones.shown && !phones.clamp && !phones.lies)return;
#if defined(PEOPLE_TEST)
    phoneSeen(phones.at,arms.closer,phones.bright,phones.wet,phones.mean,phones.focus,phones.out.quad[0],phones.shown,shaded);
#endif
    // The light where the hands are.
    Frame here;
    here.p=arms.count?arms.space.point(arms.middle()):phones.shown?phones.item.p:phones.lies?phones.desk.p:phones.rest.p;
    Rig rig(here);
    rig.mid=here.p;
    armLight={};
    armWet=.4f*(pose.cabin?.5f:shaded<1?.3f:1);
    const RoomLight* room=nullptr;
    if(view.indoors){
        float best=1e9f;
        for(const auto& r:rooms){
            Vec q{std::clamp(eye.p.x,r.lo.x,r.hi.x),std::clamp(eye.p.y,r.lo.y,r.hi.y),std::clamp(eye.p.z,r.lo.z,r.hi.z)};
            float off=std::sqrt((q-eye.p).squared());
            if(off>.6f)continue;
            off=off*10+std::sqrt((r.at-eye.p).squared());
            if(off<best){best=off;room=&r;}
        }
    }
    phones.room=room!=nullptr;
    if(room){
        rig.ambient({.004f,.004f,.004f});
        for(int i=0;i<9;i++)rig.world[i]=rig.world[i]+room->sky[i]*1.3f;
        const Vec Y{.3f,.6f,.1f};
        float help=std::clamp(1.9f*room->keyColor.dot(Y)/std::max(1e-5f,room->sideColor.dot(Y)),1.f,5.f);
        rig.add(here.p+room->key*3,room->keyColor*(9*1.3f),.6f);
        rig.add(here.p+room->side*3,room->sideColor*(9*2.4f*help),.9f);
    }else{
        const float inner=std::max(dome,s.pose.lamp);
        if(pose.cabin){
            rig.ambient(Vec{.002f,.002f,.002f}+Vec{1,.75f,.45f}*(.27f*(.03f+.16f*inner)));
            rig.street(here.p,d.car.z,.23f);
            rig.add(car.point({.36f,-.44f,.90f}),Vec{.80f,.78f,.62f}*.015f,.10f,true); // behind the dials
            if(inner>0)rig.add(car.point({0,.09f,1.45f}),Vec{1,.70f,.40f}*(.10f*inner),.06f,true);
        }else{
            rig.ambient(Vec{.002f,.002f,.002f}*shaded);
            rig.street(here.p,eye.p.z-1.60f,shaded);
        }
        posts(rig,roads,pose.cabin,pose.cabin?.8f:shaded);
    }
    actor_pose_t unused{};
    int count=rig.finish(unused,armLight);
    car.copy(armLight.carX,armLight.carY,armLight.carZ);
    // The windows are in the lamps already, for the hand as a whole. The strongest
    // lamp throws the shadows, the car's too, as in Swift: near the wheel that is the
    // one behind the dials, and the dashboard keeps all of it off.
    put(armLight.city,{0,float(pose.cabin),door},0);
    for(int i=0;i<int(armLight.rig[0]);i++)armLight.powerRGB[i][3]=0;
    if(pose.cabin && int(armLight.rig[0])>count){
        const auto power=[&](int i){return armLight.powerRGB[i][0]/std::max(.01f,(vec(armLight.emitter[i])-here.p).squared());};
        if(!count || power(count)>power(0)){
            put(armLight.powerRGB[count],{0,0,0},0);
            count=0;
        }else armLight.powerRGB[0][3]=1;
    }
    armLight.studioAmbient[0]=1;
    paint.shadow.enabled=count>0 && arms.count>0;
#if defined(PEOPLE_TEST)
    handSeen(&armLight.environment[0][0],&armLight.emitter[0][0],&armLight.powerRGB[0][0],int(armLight.rig[0]));
#endif
    if(paint.shadow.enabled)paint.cast(arms,arms.space.local(vec(armLight.emitter[0])),armLight);
}

static void prepareFace(Actor& actor,float time,bool close,const Roads* roads){
    actor.lighting={};actor.skinPose={};
    auto& light=actor.lighting;
    auto& pose=actor.skinPose;
    Rig rig(actor.head*actor.performance.turn);
    if(roads)streetLights(actor,rig,*roads);
    else studioLights(rig,s.controls,time);
    int count=rig.finish(pose,light);
    if(roads && !actor.performance.leadActor && !s.afoot && !s.seated(actor)){ // what he wears has the street's light as it is
        Rig plain(rig.head);
        plain.ambient({.002f,.002f,.002f});
        plain.street(plain.mid,actor.body.p.z,1);
        posts(plain,*roads,false,1);
        actor_pose_t unused{};
        actor.cloth={};plain.finish(unused,actor.cloth);
    }
#if defined(PEOPLE_TEST)
    if(!actor.performance.leadActor)faceSeen(&light.environment[0][0],&light.emitter[0][0],&light.powerRGB[0][0],int(light.rig[0]),s.calm);
#endif
    float level=light.environment[0][1]*.282095f;
    for(int i=0;i<int(light.rig[0]);++i){
        Vec d=vec(light.emitter[i])-actor.head.p;
        level+=light.powerRGB[i][1]*(.12f+.88f*sat(-d.unit().dot(rig.head.y)))/std::max(.01f,d.squared());
    }
    actor.performance.adapt(time,level);
    pose.airSH[0][3]=float(actor.diffusion.points);
    if(roads && s.reflections){
        s.car.copy(light.carX,light.carY,light.carZ);
        const bool cabin=s.seated(actor);
        put(light.city,{s.ultra && close?1.f:cabin?0.f:.25f,float(cabin),s.door},std::max(s.dome,s.pose.lamp));
    }
    light.studioAmbient[0]=s.standalone?std::exp2(s.controls.bright):1;
    light.studioAmbient[3]=s.standalone?float(s.controls.light+1):0;
    bool glasses=!actor.performance.leadActor && (!s.standalone || s.controls.glasses);
    std::copy_n(actor.performance.pigment,4,light.dye);
    light.rig[2]=actor.performance.radius;
    for(int i=0;i<2;++i){
        auto& map=actor.shadow[i];
        map.enabled=close && i<count;
        if(!map.enabled)continue;
        if(!map.pipeline.id)map.init(s.mobile && !s.ultra);
        const bool lead=actor.performance.leadActor && !s.standalone && s.faced>=0;
        map.cast(actor.head.local(vec(light.emitter[i])),actor.performance.turn,s.afoot && !lead?actor.open:actor.face,actor.details,s.sampler,s.standalone,glasses,[&](const cast_rows_t& q){
            if(lead)s.crowd.over(s.crowd.visible[size_t(s.faced)],actor.head,q.shadowRight,q.shadowUp,q.shadowDepth,q.flags[2],q.flags[3]);
        });
        std::copy_n(map.rows.shadowRight,4,light.shadeX[i]);
        std::copy_n(map.rows.shadowUp,4,light.shadeY[i]);
        std::copy_n(map.rows.shadowDepth,4,light.shadeZ[i]);
        light.shadeMeta[i][0]=map.rows.flags[2];
        light.shadeMeta[i][1]=1.f/map.size;
    }
    float flip=sg_query_features().origin_top_left?-1.f:1.f;
    put(light.shadowInfo,{close?float(count):0.f,flip,0},actor.performance.aperture);
    if(close && sg_query_pixelformat(SG_PIXELFORMAT_RGBA16F).render){
        actor.diffusion.init(s.mobile && !s.ultra?512:1024);
        light.rig[1]=1;
        actor.head.copy(pose.frameX,pose.frameY,pose.frameZ);
        actor.performance.turn.copy(pose.bendX,pose.bendY,pose.bendZ);
        pose.mode[3]=flip;
        sg_bindings b{};
        lightingMaps(actor,b);
        actor.diffusion.render(actor.face,b,pose,light);
    }
    light.finish[0]=s.standalone?s.controls.wet:actor.performance.leadActor?.12f+.24f*s.crowd.rain:s.seated(actor)?.22f:.42f;
    if(roads && s.seated(actor))light.headLeft[3]=s.glow;
    actor.details.droplets(actor.performance,close,light.finish[0]);
}

static void drawActor(Actor& actor,const float* eyeTime,const float* right,const float* front,const float* up,float mirrorZ){
    bool mirrored=up[3]<0;
    if(!actor.visible)return;
    // In the wet ground those who walk have the light head on.
    if(mirrored && !s.standalone && (actor.performance.leadActor || s.afoot))return;
    sg_apply_pipeline(s.pipe);
    actor_pose_t frame=actor.skinPose;
    actor_light_t light=actor.lighting;
    std::copy_n(eyeTime,4,frame.eyeTime);
    std::copy_n(eyeTime,4,light.viewer);
    std::copy_n(right,4,frame.camRight);
    std::copy_n(front,4,frame.camFront);
    std::copy_n(up,4,frame.camUp);
    std::copy_n(s.sit.now.data(),4,frame.posture);
    frame.mode[3]=mirrorZ;
    light.play[2]=up[3];light.play[3]=mirrorZ;
    const bool seated=s.seated(actor);
    light.finish[1]=actor.performance.leadActor || (s.standalone && !s.controls.glasses)?0:1;
    light.finish[2]=s.standalone && s.controls.old?1:0;
    if(!s.standalone && !s.afoot && !actor.performance.leadActor){
        frame.mode[1]=seated?1:0;
        if(seated){
            auto& r=vehicles::rider;
            r.vertices=actor.coat[2].vertices;r.indices=actor.coat[2].indices;r.folds=s.seat.pictures[8].view;
            for(int i=0;i<4;i++)r.pieces[i]={actor.pieces[i].first,actor.pieces[i].count,s.seat.pictures[i*2].view,s.seat.pictures[i*2+1].view,i==2};
            std::copy_n(s.sit.now.data(),4,r.posture);
            r.there=true;
        }else{ // he has stood in the rain; his hand gets a little less than his face
            actor_light_t worn=light;
            std::copy_n(&actor.cloth.emitter[0][0],16,&worn.emitter[0][0]);std::copy_n(&actor.cloth.powerRGB[0][0],16,&worn.powerRGB[0][0]);
            std::copy_n(&actor.cloth.environment[0][0],36,&worn.environment[0][0]);worn.rig[0]=actor.cloth.rig[0];
            worn.headLeft[3]=s.calm*.8f;
            std::copy_n(s.crowd.beam,4,worn.headFrom);std::copy_n(s.crowd.beamWay,4,worn.headWay);
            std::copy_n(s.crowd.beamLeft,2,worn.headLeft);worn.headLeft[2]=1;
            paint(actor,actor.coat[s.outfit],actor.wardrobe,actor.body,{},frame,worn,1);
        }
    }
    // The passenger stays in the car even looking straight ahead. Avoid
    // submitting millions of groom vertices when only a sleeve is in frame.
    Vec sight=actor.head.p-vec(eyeTime);
    if(mirrored)sight.z+=2*(mirrorZ-actor.head.p.z);
    if(actor.visible && (s.standalone || headVisible(sight,right,front,up))){
        frame.mode[1]=seated?1:0;
        std::copy_n(actor.performance.folds.data(),4,light.crease);
        Frame jaws=actor.head*actor.performance.turn;
        if(actor.performance.enamel){
            for(size_t i=0;i<actor.performance.mouth.size();i++){
                Vec p=actor.performance.posed[actor.performance.mouth[i]].p;
                put(light.mouth[i],jaws.point(p),0);
            }
            light.mouth[3][3]=1;
        }
        light.mouth[0][3]=-jaws.y.x;
        light.mouth[1][3]=-jaws.y.y;
        light.mouth[2][3]=-jaws.y.z;
        for(int i=0;i<2;i++){
            Frame eye=actor.head*actor.performance.turn*actor.performance.gaze[i];
            put(light.gaze[3*i],eye.x,actor.performance.pupil);
            put(light.gaze[3*i+1],eye.y,0);
            put(light.gaze[3*i+2],eye.z,0);
        }
        if(light.finish[1]){
            Frame glasses=actor.head*actor.performance.turn;
            for(int i=0;i<2;++i)put(frame.lenses[i],glasses.point(actor.details.opticalCenter[i]),actor.details.opticalRadius[i]);
            put(frame.lensAxis,glasses.y*-1.f,-1.75f);
        }
        const bool collar=s.afoot && !actor.performance.leadActor && !s.standalone;
        paint(actor,collar?actor.open:actor.face,actor.wardrobe,actor.head,actor.performance.turn,frame,light,0);
        paint(actor,actor.details.fixed,actor.wardrobe,actor.head,actor.performance.turn,frame,light,0);
        const bool few=s.mobile && !s.ultra && !s.standalone;
        const float pixel=2/(front[3]*(s.standalone?s.controls.height:s.sceneHeight));
        // No hair is drawn narrower than this; it is let fade instead. Where a hair cannot
        // pick its own samples, narrower ones come closest.
        frame.mode[2]=pixel*(!Crowd::masks()?.82f:few?1.f:1.4f);
        frame.mode[0]=float(s.samples);
        sg_apply_pipeline(s.strandPipe);
        sg_apply_uniforms(UB_actor_light,sg_range{&light,sizeof light});
        // The standalone view shows every strand, or half of them as on an old phone. Ultra on a computer has
        // all of them within 2.5 m, more than the native game; a phone has the native game's share.
        const float far=std::sqrt((actor.head.p-vec(eyeTime)).squared());
        const float least=s.standalone?(s.controls.old?.5f:1.f):s.ultra && !s.mobile?std::min(1.f,2.5f/std::max(.25f,far)):0.f;
        Vec from=vec(eyeTime);
        if(mirrored)from.z=2*mirrorZ-from.z;
        actor.details.comb({actor.head*actor.performance.turn,from,pixel,few?.45f:1.f,false,least},
            s.sampler,[&](Vec sight,float r){
                if(mirrored)sight.z=-sight.z;
                return headVisible(sight,right,front,up,r);
            },[&](float wide){
                frame.mode[1]=wide;sg_apply_uniforms(UB_actor_pose,sg_range{&frame,sizeof frame});
            });
        sg_apply_pipeline(s.lensPipe);
        if(actor.details.wet)paint(actor,actor.details.water,actor.wardrobe,actor.head,actor.performance.turn,frame,light,0);
        if(actor.details.marginCount){
            Mesh margin{actor.face.vertices,actor.details.waterline,actor.details.marginCount};
            paint(actor,margin,actor.wardrobe,actor.head,actor.performance.turn,frame,light,0);
        }
        if(actor.details.running)paint(actor,actor.details.tracks,actor.wardrobe,actor.head,actor.performance.turn,frame,light,0);
        if(light.finish[1] && actor.details.lens.count)
            paint(actor,actor.details.lens,actor.wardrobe,actor.head,actor.performance.turn,frame,light,0);
    }
}

void cast(const vehicles::Lamplight& light){
    s.crowd.block(light);
    if(!s.beamPipe.id)return;
    const auto stand=[&](Actor& actor,const Mesh& coat){
        const Vec p=actor.body.p;
        if(!actor.visible || !vehicles::inLamplight(light,p.x,p.y,p.z+1,1.1f,45))return;
        headlamp_view_t view{};
        std::copy_n(light.at,4,view.lampAt);std::copy_n(light.way,4,view.lampWay);
        sg_apply_pipeline(s.beamPipe);
        sg_apply_uniforms(UB_headlamp_view,sg_range{&view,sizeof view});
        const auto show=[&](const Mesh& mesh,const Frame& at,const Frame& neck){
            if(!mesh.count)return;
            beam_pose_t u{};
            at.copy(u.standX,u.standY,u.standZ);neck.copy(u.neckX,u.neckY,u.neckZ);
            sg_bindings b{};
            b.vertex_buffers[0]=mesh.vertices;b.index_buffer=mesh.indices;
            sg_apply_bindings(b);
            sg_apply_uniforms(UB_beam_pose,sg_range{&u,sizeof u});
            sg_draw(0,mesh.count,1);
        };
        show(coat,actor.body,{});
        show(actor.face,actor.head,actor.performance.turn);
    };
    // In the car they sit behind the lamps; on his own feet he is one of the crowd.
    if(s.pose.sam==Sam::street && !s.afoot)stand(s.sam,s.sam.coat[s.outfit]);
}
void draw(const float* eyeTime,const float* right,const float* front,const float* up,float mirrorZ,bool behind){
    // How wide a hair is depends on how many pixels there are, and a mirror has its own.
    const float pixel=s.crowd.pixel,height=s.sceneHeight;
    if(behind){s.sceneHeight=224;s.crowd.pixel=2/(s.sceneHeight*front[3]);}
    if(!s.standalone)s.crowd.draw(eyeTime,right,front,up,mirrorZ,behind);
    drawActor(s.sam,eyeTime,right,front,up,mirrorZ);
    if(s.lead.visible)drawActor(s.lead,eyeTime,right,front,up,mirrorZ);
    if(!s.standalone && up[3]>0 && !behind){
        s.paint.draw(s.arms,s.armLight,s.skin,s.blank,s.flesh,s.phones,s.armWet,eyeTime,right,front,up);
        s.phones.draw(s.armLight,eyeTime,right,front,up);
    }
    s.crowd.pixel=pixel;s.sceneHeight=height;
}
void release(){
    s.crowd.clear();
    s.sam.clear();s.lead.clear();s.seat.clear();
    s.arms.release();s.phones.release();s.paint.release();
    for(auto& map:s.skin)map.clear();
    s.marquee.clear();
    if(s.strandPipe.id)sg_destroy_pipeline(s.strandPipe);
    if(s.strandShader.id)sg_destroy_shader(s.strandShader);
    if(s.beamPipe.id){sg_destroy_pipeline(s.beamPipe);sg_destroy_shader(s.beamShader);}
    if(s.lensPipe.id)sg_destroy_pipeline(s.lensPipe);
    if(s.pipe.id)sg_destroy_pipeline(s.pipe);
    if(s.shader.id)sg_destroy_shader(s.shader);
    if(s.blank.id)sg_destroy_view(s.blank);
    if(s.fallback.id)sg_destroy_image(s.fallback);
    if(s.sampler.id)sg_destroy_sampler(s.sampler);
    if(s.pores.id)sg_destroy_sampler(s.pores);
    if(s.flesh.id)sg_destroy_sampler(s.flesh);
    if(s.compare.id){sg_destroy_sampler(s.compare);sg_destroy_view(s.unshaded);sg_destroy_image(s.nothing);}
    s={};
}
}
