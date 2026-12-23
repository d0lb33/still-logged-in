#include "renderer.hpp"
#include "settings.hpp"
#include "rooms.hpp"
#include "characters.hpp"
#include "blocks.hpp"
#include "atmosphere.hpp"
#include "rays.hpp"
#include "glass.hpp"
#include "pond.hpp"
#include "assets.hpp"
#include "street.glsl.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <stdexcept>
#include <string>
#include <vector>

namespace street {
namespace {
using Bytes = std::vector<unsigned char>;
void require(bool ok, const char* why) {
    if (!ok) throw std::runtime_error(why);
}
template<class T> T read(const Bytes& bytes, size_t offset) {
    require(offset <= bytes.size() && sizeof(T) <= bytes.size()-offset, "Truncated scene file");
    T value;
    std::memcpy(&value,bytes.data()+offset,sizeof value);
    return value;
}
struct Texture {
    sg_image image{};
    sg_view view{};
    void setup(const sg_image_desc& desc) {
        image = sg_make_image(desc);
        require(sg_query_image_state(image)==SG_RESOURCESTATE_VALID,"Texture creation failed");
        sg_view_desc v{};
        v.texture.image = image;
        view = sg_make_view(v);
    }
    void load(const char* name, unsigned maximum=4096) {
        const auto data = readAsset(name);
        auto w=read<uint32_t>(data,0), h=read<uint32_t>(data,4), mips=read<uint32_t>(data,8);
        require(w>0 && h>0 && w<=4096 && h<=4096 && mips>=1 && mips<=13,name);
        size_t expected=12;
        for (unsigned i=0; i<mips; ++i) expected+=4*std::max(1u,w>>i)*std::max(1u,h>>i);
        require(expected==data.size(),name);
        size_t offset=12;
        while((w>maximum || h>maximum) && mips>1){
            offset+=w*h*4;
            w=std::max(1u,w/2); h=std::max(1u,h/2); --mips;
        }
        sg_image_desc desc{};
        desc.width=int(w); desc.height=int(h); desc.num_mipmaps=int(mips);
        desc.pixel_format=SG_PIXELFORMAT_RGBA8;
        desc.data={data.data()+offset,expected-offset};
        desc.label=name;
        setup(desc);
    }
    void loadFilm() {
        // Keep the full native film LUT. GLES without norm16 uses a half-float
        // representation of the same values, including the dark toe of the curve.
        const auto data=readAsset("film.lut");
        require(data.size()==48*48*48*8,"Invalid film.lut");
        sg_image_desc desc{};
        desc.type=SG_IMAGETYPE_3D;
        desc.width=desc.height=desc.num_slices=48;
        auto f=sg_query_pixelformat(SG_PIXELFORMAT_RGBA16);
        std::vector<uint16_t> converted;
        if(f.sample && f.filter){
            desc.pixel_format=SG_PIXELFORMAT_RGBA16;
            desc.data={data.data(),data.size()};
        }else{
            desc.pixel_format=SG_PIXELFORMAT_RGBA16F;
            converted.resize(data.size()/2);
            for(size_t i=0;i<converted.size();++i){
                auto u=data[2*i]+256u*data[2*i+1];
                if(u<4){converted[i]=uint16_t(u*256);continue;}
                // The only subnormal values here are 1, 2 and 3 divided by 65535.
                int e=0;
                float m=std::frexp(float(u)/65535.f,&e);
                converted[i]=uint16_t(((e+14)<<10)+std::lround((m*2-1)*1024));
            }
            desc.data={converted.data(),data.size()};
        }
        setup(desc);
    }
    void clear() {
        if (view.id) sg_destroy_view(view);
        if (image.id) sg_destroy_image(image);
        *this={};
    }
};

struct Target {
    int w{}, h{};
    Texture color;
    sg_image depth{}, multi{};
    sg_attachments attach{};
    void create(int width, int height, sg_pixel_format format, bool z, int samples=1) {
        w=width; h=height;
        sg_image_desc d{};
        d.width=w; d.height=h; d.sample_count=1; d.pixel_format=format;
        d.usage.color_attachment=samples==1;
        d.usage.resolve_attachment=samples>1;
        color.setup(d);
        sg_view_desc v{};
        if(samples>1){
            v.resolve_attachment.image=color.image;
            attach.resolves[0]=sg_make_view(v);
            d.usage={}; d.usage.color_attachment=true; d.sample_count=samples;
            multi=sg_make_image(d);
        }
        v={};
        v.color_attachment.image=multi.id ? multi:color.image;
        attach.colors[0]=sg_make_view(v);
        if(z){
            d.usage={}; d.usage.depth_stencil_attachment=true;
            d.pixel_format=SG_PIXELFORMAT_DEPTH;
            depth=sg_make_image(d);
            v={}; v.depth_stencil_attachment.image=depth;
            attach.depth_stencil=sg_make_view(v);
        }
    }
    void begin(bool preserve=false) const {
        sg_pass pass{};
        pass.attachments=attach;
        pass.action.colors[0].load_action=preserve?SG_LOADACTION_LOAD:SG_LOADACTION_CLEAR;
        pass.action.colors[0].clear_value={0,0,0,1};
        if(multi.id) pass.action.colors[0].store_action=SG_STOREACTION_DONTCARE;
        pass.action.depth.load_action=SG_LOADACTION_CLEAR;
        pass.action.depth.clear_value=1;
        pass.action.depth.store_action=SG_STOREACTION_DONTCARE;
        sg_begin_pass(pass);
    }
    void clear(){
        if(attach.depth_stencil.id) sg_destroy_view(attach.depth_stencil);
        if(attach.colors[0].id) sg_destroy_view(attach.colors[0]);
        if(attach.resolves[0].id) sg_destroy_view(attach.resolves[0]);
        if(multi.id) sg_destroy_image(multi);
        if(depth.id) sg_destroy_image(depth);
        color.clear();
        *this={};
    }
};

struct Part { char name[16]; uint32_t start, count; };
static_assert(sizeof(Part)==24);
struct Mesh {
    sg_buffer vertices{},indices{};
    std::vector<Part> parts;
    void load(){
        auto data=readAsset("street.bin");
        uint32_t nv=read<uint32_t>(data,0), ni=read<uint32_t>(data,4), np=read<uint32_t>(data,8);
        require(nv>0 && nv<2000000 && ni<6000000 && np>=10 && np<=32,"Bad Marlow mesh header");
        size_t base=12+np*sizeof(Part), vsize=nv*32, isize=ni*4;
        require(data.size()==base+vsize+isize,"Truncated Marlow geometry");
        for (unsigned i=0;i<np;i++){
            auto p=read<Part>(data,12+i*sizeof(Part));
            require(p.name[15]==0 && p.count>0 && p.start<=ni && p.count<=ni-p.start,"Bad submesh");
            // The street bake includes a sealed copy of the foyer. Use the
            // resident room mesh and its working hinges from every viewpoint.
            if(!std::strcmp(p.name,"lobby"))continue;
            if(!std::strcmp(p.name,"pane")){
                // cook_mesh appends the static door panes after the city glass.
                while(p.count>=3){
                    auto id=read<uint32_t>(data,base+vsize+4*(p.start+p.count-1));
                    require(id<nv,"Invalid window index");
                    if(read<float>(data,base+id*32+24)<.5f)break;
                    p.count-=3;
                }
                if(!p.count)continue;
            }
            parts.push_back(p);
        }
        for(unsigned i=0;i<ni;i++) require(read<uint32_t>(data,base+vsize+i*4)<nv,"Bad triangle");
        sg_buffer_desc b{};
        b.data={data.data()+base,vsize};
        vertices=sg_make_buffer(b);
        b.usage.index_buffer=true;
        b.data={data.data()+base+vsize,isize};
        indices=sg_make_buffer(b);
        require(sg_query_buffer_state(vertices)==SG_RESOURCESTATE_VALID &&
                sg_query_buffer_state(indices)==SG_RESOURCESTATE_VALID,"Could not upload Marlow geometry");
        std::printf("Marlow: %u vertices, %u triangles\n",nv,ni/3);
    }
    sg_bindings binding() const {
        sg_bindings b{};
        b.vertex_buffers[0]=vertices; b.index_buffer=indices;
        return b;
    }
};

using ShaderFn = const sg_shader_desc* (*)(sg_backend);
enum class Geometry { screen, mesh, grip, particles, spray, block, pavement };
enum class Depth { none, read, write };
struct State {
    Mesh mesh;
    std::vector<Texture> plates; // parallel to mesh.parts, one per baked surface
    Texture sky, film, ground[6], weather, wind;
    Atmosphere air;
    sg_buffer instances{};
    headlights_t beams{};
    storm_t storm{};
    vehicles::Car driver{};
    float mirrorZ=0, lastRear=-1, rearX=0, rearY=0, rearYaw=0;
    bool ultra=true;
    sg_sampler clamp{}, tiled{}, smooth{};
    sg_pipeline city{}, glass{}, paving{}, solids{}, panes{}, skyPass{}, road{}, rain{}, spray{}, ripple{}, blur{}, reconstruct{}, grade{};
    sg_pixel_format hdr{};
    int samples=1;
    bool mobile=false;
    float orientation=1;
    sg_pipeline maskPass{};
    Target mask;
    Target scene, reflection, softReflection, rear, waves, glow[6];
    float lastX=0,lastY=0,lastStep=-4;
    std::vector<sg_shader> shaders;
    std::vector<sg_pipeline> pipelines;
    sg_pipeline pipeline(ShaderFn fn, Geometry geometry, Depth depth, sg_pixel_format format,
                         bool additive=false, int n=1) {
        sg_pipeline_desc p{};
        p.shader=sg_make_shader(fn(sg_query_backend()));
        require(sg_query_shader_state(p.shader)==SG_RESOURCESTATE_VALID,"Shader compile failed");
        shaders.push_back(p.shader);
        p.colors[0].pixel_format=format;
        p.sample_count=n;
        p.depth.pixel_format=depth==Depth::none ? SG_PIXELFORMAT_NONE:SG_PIXELFORMAT_DEPTH;
        p.depth.compare=depth==Depth::none ? SG_COMPAREFUNC_ALWAYS:SG_COMPAREFUNC_LESS_EQUAL;
        p.depth.write_enabled=depth==Depth::write;
        if(additive){
            auto& b=p.colors[0].blend;
            b.enabled=true; b.src_factor_rgb=SG_BLENDFACTOR_ONE; b.dst_factor_rgb=fn==restore_bloom_shader_desc?SG_BLENDFACTOR_SRC_ALPHA:SG_BLENDFACTOR_ONE;
        }
        if(geometry==Geometry::grip){
            p.index_type=SG_INDEXTYPE_UINT32;
            p.layout.buffers[0].stride=48;
            p.layout.attrs[0].format=SG_VERTEXFORMAT_FLOAT3;
            p.layout.attrs[1].format=SG_VERTEXFORMAT_FLOAT;
            p.layout.attrs[1].offset=32;
        } else if(geometry==Geometry::mesh){
            p.index_type=SG_INDEXTYPE_UINT32;
            p.layout.buffers[0].stride=32;
            p.layout.attrs[0].format=SG_VERTEXFORMAT_FLOAT3;
            p.layout.attrs[1].format=SG_VERTEXFORMAT_FLOAT3;
            p.layout.attrs[2].format=SG_VERTEXFORMAT_FLOAT2;
        } else if(geometry==Geometry::pavement || geometry==Geometry::block){
            p.index_type=SG_INDEXTYPE_UINT32;
            p.layout.buffers[0].stride=28;
            p.layout.attrs[0].format=SG_VERTEXFORMAT_FLOAT3;
            p.layout.attrs[1].format=SG_VERTEXFORMAT_BYTE4N;
            p.layout.attrs[1].offset=12;
            p.layout.attrs[2].format=SG_VERTEXFORMAT_USHORT2N;
            p.layout.attrs[2].offset=24;
            if(geometry==Geometry::block){
                p.layout.attrs[2].format=SG_VERTEXFORMAT_FLOAT2;
                p.layout.attrs[2].offset=16;
                p.layout.attrs[3].format=SG_VERTEXFORMAT_USHORT2N;
                p.layout.attrs[3].offset=24;
            }
        } else if(geometry==Geometry::spray){
            p.primitive_type=SG_PRIMITIVETYPE_TRIANGLE_STRIP;
            p.layout.buffers[0].stride=sizeof(Atmosphere::Instance);
            p.layout.buffers[0].step_func=SG_VERTEXSTEP_PER_INSTANCE;
            for(int i=0;i<3;++i){
                p.layout.attrs[i].format=SG_VERTEXFORMAT_FLOAT4;
                p.layout.attrs[i].offset=i*16;
            }
        } else if(geometry==Geometry::particles) p.primitive_type=SG_PRIMITIVETYPE_TRIANGLE_STRIP;
        auto result=sg_make_pipeline(p);
        require(sg_query_pipeline_state(result)==SG_RESOURCESTATE_VALID,"Pipeline creation failed");
        pipelines.push_back(result);
        return result;
    }
    void resize(int width, int height){
        // Bound both edges and pixel count on tablets and large Retina displays.
        float limit=mobile ? (ultra?2880.f:1560.f):(ultra?3840.f:2440.f);
        float area=mobile ? (ultra?3900000.f:1600000.f):(ultra?8400000.f:4200000.f);
        float ratio=std::min({1.f,limit/std::max(width,height),std::sqrt(area/(float(width)*height))});
        const auto& governor=performance::governor;
        bool managed=mobile && governor.mode>=0;
        if(managed)ratio=std::min(ratio,governor.effort().scale);
        int w=std::max(64,int(width*ratio)), h=std::max(64,int(height*ratio));
        int rw=w*(ultra?2:1)/(ultra?3:2),rh=h*(ultra?2:1)/(ultra?3:2);
        if(managed){
            rw=int(w*governor.effort().mirror);
            rh=int(h*governor.effort().mirror);
        }
        if(scene.w==w && scene.h==h && reflection.w==rw && reflection.h==rh) return;
        scene.clear(); reflection.clear(); softReflection.clear();
        for(auto& t:glow)t.clear();
        scene.create(w,h,hdr,true,samples);
        reflection.create(rw,rh,hdr,true,samples);
        softReflection.create(rw/3,rh/3,hdr,false);
        for(auto& t:glow) {
            w=std::max(1,w/2); h=std::max(1,h/2);
            t.create(w,h,hdr,false);
        }
    }
} s;

sg_sampler makeSampler(bool wrap, bool mips) {
    sg_sampler_desc d{};
    d.min_filter=d.mag_filter=SG_FILTER_LINEAR;
    d.mipmap_filter=mips ? SG_FILTER_LINEAR:SG_FILTER_NEAREST;
    d.max_anisotropy=mips ? 4:1;
    d.wrap_u=d.wrap_v=d.wrap_w=wrap ? SG_WRAP_REPEAT:SG_WRAP_CLAMP_TO_EDGE;
    return sg_make_sampler(d);
}
template<typename T> void uniforms(int index,const T& block){
    sg_range range{&block,sizeof(T)};
    sg_apply_uniforms(index,range);
}

void setup(sg_pixel_format output,bool mobile){
    s.mobile=mobile;
    s.orientation=sg_query_features().origin_top_left ? 1.f:-1.f;
    s.hdr=SG_PIXELFORMAT_RG11B10F;
    auto good=[](sg_pixel_format fmt){
        auto f=sg_query_pixelformat(fmt);
        return f.render && f.filter && f.blend;
    };
    if(!good(s.hdr)) s.hdr=SG_PIXELFORMAT_RGBA16F;
    require(good(s.hdr),"Need filterable floating point color targets");
    // 4x is widely supported on Apple tile GPUs. Keep the same sample count
    // for both world passes so they share compiled pipelines.
    s.samples=sg_query_pixelformat(s.hdr).msaa && sg_query_pixelformat(SG_PIXELFORMAT_DEPTH).msaa
               ? (mobile ? 2:4):1;
#if defined(SOKOL_GLES3)
    s.samples=1;
#endif
    std::printf("Marlow: backend %d, HDR %d, samples %d\n",int(sg_query_backend()),int(s.hdr),s.samples);
    s.clamp=makeSampler(false,true); s.tiled=makeSampler(true,true); s.smooth=makeSampler(false,false);
    s.maskPass=s.pipeline(grip_mask_shader_desc,Geometry::grip,Depth::none,SG_PIXELFORMAT_R8);
    s.city=s.pipeline(city_shader_desc,Geometry::block,Depth::write,s.hdr,false,s.samples);
    s.glass=s.pipeline(city_shader_desc,Geometry::block,Depth::read,s.hdr,true,s.samples);
    s.paving=s.pipeline(road_shader_desc,Geometry::pavement,Depth::write,s.hdr,false,s.samples);
    s.solids=s.pipeline(building_shader_desc,Geometry::mesh,Depth::write,s.hdr,false,s.samples);
    s.panes=s.pipeline(building_shader_desc,Geometry::mesh,Depth::read,s.hdr,true,s.samples);
    s.skyPass=s.pipeline(sky_shader_desc,Geometry::screen,Depth::read,s.hdr,false,s.samples);
    s.road=s.pipeline(road_shader_desc,Geometry::mesh,Depth::write,s.hdr,false,s.samples);
    s.rain=s.pipeline(rain_shader_desc,Geometry::particles,Depth::read,s.hdr,true,s.samples);
    s.spray=s.pipeline(spray_shader_desc,Geometry::spray,Depth::read,s.hdr,true,s.samples);
    sg_buffer_desc buffer{};
    buffer.size=sizeof(Atmosphere::Instance)*Atmosphere::capacity;
    buffer.usage.write_transient=true;
    s.instances=sg_make_buffer(buffer);
    s.ripple=s.pipeline(rings_shader_desc,Geometry::particles,Depth::none,SG_PIXELFORMAT_RGBA16F,true);
    s.blur=s.pipeline(down_shader_desc,Geometry::screen,Depth::none,s.hdr);
    s.reconstruct=s.pipeline(restore_bloom_shader_desc,Geometry::screen,Depth::none,s.hdr,true);
    s.grade=s.pipeline(film_shader_desc,Geometry::screen,Depth::none,output);
    int ringSize=mobile?768:1024;
    s.waves.create(ringSize,ringSize,SG_PIXELFORMAT_RGBA16F,false);
    s.rear.create(mobile?320:448,mobile?112:160,s.hdr,true,s.samples);
    s.mesh.load();
    for(const auto& part:s.mesh.parts) {
        s.plates.emplace_back();
        const std::string name(part.name);
        if(name=="name" || name=="trim" || name=="bulb" || name=="pane" || name=="ground") continue;
        require(name.find_first_not_of("abcdefghijklmnopqrstuvwxyz_")==std::string::npos,"Invalid plate name");
        s.plates.back().load((name+".tex").c_str(),mobile?2048:4096);
    }
    const char* files[]={"ground.tex","water.tex","tar-color.tex","tar-shape.tex","slab-color.tex","slab-shape.tex"};
    for(int i=0;i<6;i++) s.ground[i].load(files[i],mobile?1024:2048);
    auto map=readAsset("weather.bin");
    auto w=read<uint32_t>(map,0),h=read<uint32_t>(map,4);
    require(w==1408 && h==1040 && map.size()==8+8*w*h,"Invalid rain field");
    sg_image_desc img{};
    img.width=int(w);img.height=int(h);img.pixel_format=SG_PIXELFORMAT_RGBA16F;
    img.data={map.data()+8,map.size()-8};
    s.weather.setup(img);
    s.wind.load("wind.tex");
    s.air.load();
    rays::load();
    pond::load(mobile);
    glass::load(mobile);
    vehicles::load(s.hdr,s.samples);
    if(!rooms::load(s.hdr,s.samples,mobile))throw std::runtime_error("Could not open the Marlow");
    characters::load(s.hdr,s.samples,mobile,[](sg_bindings& b){rays::bind(b,vehicles::panoramas());});
    blocks::load(mobile);
    s.sky.load("sky.tex"); s.film.loadFilm();
}

vertex_frame_t camera(const Walk& p,float time,const Target& target,bool mirrored) {
    float w=float(target.w),h=float(target.h), aspect=w/h;
    float halfWide=std::tan(p.fov*.008726646f)*std::max(1.f,aspect)/rooms::zoom();
    float sy=std::sin(p.yaw),cy=std::cos(p.yaw),sp=std::sin(p.pitch),cp=std::cos(p.pitch);
    float cr=std::cos(p.roll),sr=std::sin(p.roll);
    return {{p.x,p.y,p.z,time},{cy*cr-sy*sp*sr,-sy*cr-cy*sp*sr,cp*sr,1.f/halfWide},
            {sy*cp,cy*cp,sp,aspect/halfWide},
            {-sy*sp*cr-cy*sr,-cy*sp*cr+sy*sr,cp*cr,mirrored ? -1.f:1.f},
            {w,h,1/w,1/h},{s.mirrorZ,0,0,0}};
}

// Test the support vertex against each inward-facing frustum plane.
// Reflect the camera for the wet-road pass instead of expanding world bounds.
bool inView(const vertex_frame_t& cam,const blocks::Surface& part){
    const bool mirrored=cam.camUp[3]<0;
    float dist2=0;
    for(int i=0;i<3;i++){
        float x=cam.eyeTime[i];
        float delta=x-std::clamp(x,part.lo[i],part.hi[i]);
        dist2+=delta*delta;
    }
    if(part.info[3]>0){
        float reach=part.info[3]*(mirrored?.43f:(s.mobile?.85f:1.f));
        if(dist2>reach*reach)return false;
    }
    for(auto axis:{cam.camRight,cam.camUp})for(float dir:{-1.f,1.f}){
        float side=0;
        for(int i=0;i<3;i++){
            float n=cam.camFront[i]+dir*axis[i]*(axis==cam.camRight?cam.camRight[3]:cam.camFront[3]);
            float eye=cam.eyeTime[i];
            if(i==2 && mirrored){n=-n;eye=2*cam.motion[0]-eye;}
            side+=n*((n>0?part.hi[i]:part.lo[i])-eye);
        }
        if(side<-.1f)return false;
    }
    return true;
}
// A conservative opening shared by the main and reflected views. Include
// all six glass leaves, the transoms and the recess beneath the marquee.
bool seesDoors(const vertex_frame_t& cam){
    blocks::Surface doors{};
    doors.lo[0]=-3.45f;doors.lo[1]=.45f;doors.lo[2]=.08f;
    doors.hi[0]= 3.45f;doors.hi[1]=1.05f;doors.hi[2]=3.75f;
    return inView(cam,doors);
}
void drawTiles(const vertex_frame_t& cam,bool glass){
    sg_apply_pipeline(glass?s.glass:s.city);
    uniforms(UB_vertex_frame,cam);
    uniforms(UB_headlights,s.beams);
    const float sign=cam.camUp[3];
    for(const auto* tile:blocks::visible()){
        if(glass && !tile->detailed)continue;
        sg_bindings bind{};
        bind.vertex_buffers[0]=tile->verts; bind.index_buffer=tile->indices;
        bind.views[VIEW_sheet]=tile->light;
        bind.views[VIEW_horizon]=s.sky.view;
        rays::bind(bind,vehicles::panoramas());
        bind.samplers[SMP_linearSampler]=s.clamp;
        bind.samplers[SMP_repeatSampler]=s.tiled;
        for(const auto& part:tile->parts){
            if(part.kind()==2 || (part.kind()==5)!=glass)continue;
            if(!inView(cam,part))continue;
            bind.views[VIEW_albedo]=part.color ? blocks::material(part.color):tile->light;
            bind.views[VIEW_normals]=part.shape ? blocks::material(part.shape):tile->light;
            sg_apply_bindings(bind);
            block_material_t u{};
            std::copy_n(cam.eyeTime,4,u.blockEye);
            if(sign<0)u.blockEye[2]=2*s.mirrorZ-u.blockEye[2];
            std::copy_n(part.tint,4,u.tint);
            std::copy_n(part.rough,4,u.roughness);
            std::copy_n(part.info,4,u.info);
            u.flags[0]=float(part.color);u.flags[1]=float(part.shape);
            u.flags[2]=sign;u.flags[3]=s.mirrorZ;
            uniforms(UB_block_material,u);
            sg_draw(int(part.first),int(part.count),1);
        }
    }
}

void drawWorld(const Drive& d,const Roads& roads,float time,const Target& target,bool mirrored,const Walk* rear=nullptr) {
    const auto& p=rear?*rear:(rooms::active()?d.camera:d.lens());
    target.begin();
    vertex_frame_t cam=camera(p,time,target,mirrored);
    const auto eye=cam.eyeTime;
    const float sign=cam.camUp[3];
    if(d.driving) {
        cam.motion[1]=d.car.vx;cam.motion[2]=d.car.vy;
        cam.motion[3]=float(d.view);
    }else{
        cam.motion[1]=s.air.velocity[0];cam.motion[2]=s.air.velocity[1];
    }
    blocks::Surface hero{};
    hero.lo[0]=-58;hero.lo[1]=-6;hero.lo[2]=0;
    hero.hi[0]=58;hero.hi[1]=45;hero.hi[2]=30;
    bool theatre=inView(cam,hero);
    auto drawPart=[&](const Part& part,sg_view sheet,float type,float power){
        auto bind=s.mesh.binding();
        bind.views[VIEW_sheet]=sheet;
        rays::bind(bind,vehicles::panoramas());
        bind.samplers[SMP_linearSampler]=s.clamp;
        sg_apply_bindings(bind);
        uniforms(UB_material,material_t{{p.x,p.y,(p.z-s.mirrorZ)*sign+s.mirrorZ,time},{type,power,sign,s.mirrorZ}});
        sg_draw(int(part.start),int(part.count),1);
    };
    if(theatre){
    sg_apply_pipeline(s.solids);
    uniforms(UB_headlights,s.beams);
    uniforms(UB_vertex_frame,cam);
    for(size_t i=0;i<s.mesh.parts.size();++i){
        const auto& part=s.mesh.parts[i];
        if(s.plates[i].view.id) drawPart(part,s.plates[i].view,0,0);
        if(!std::strcmp(part.name,"trim")) drawPart(part,s.sky.view,1,6);
        if(!std::strcmp(part.name,"name")) drawPart(part,s.sky.view,1,9);
        if(!std::strcmp(part.name,"bulb")) drawPart(part,s.sky.view,2,0);
    }
    }
    drawTiles(cam,false);
    if(!mirrored) {
        sg_apply_pipeline(s.road);
        auto b=s.mesh.binding();
        for(int i=0;i<6;i++) b.views[i]=s.ground[i].view;
        b.views[VIEW_waves]=s.waves.color.view;
        b.views[VIEW_mirrored]=s.reflection.color.view;
        b.views[VIEW_pond]=pond::view();
        b.views[VIEW_windField]=s.wind.view;
        b.views[VIEW_broadLights]=s.softReflection.color.view;
        rays::bind(b,vehicles::panoramas());
        b.views[VIEW_marlowGround]=s.ground[0].view;
        b.views[VIEW_terrain]=s.weather.view;
        b.samplers[SMP_linearSampler]=s.clamp; b.samplers[SMP_repeatSampler]=s.tiled;
        sg_apply_bindings(b);
        uniforms(UB_vertex_frame,cam);
        uniforms(UB_headlights,s.beams);
        road_frame_t frame{{p.x,p.y,p.z,time},
            {cam.camRight[0],cam.camRight[1],0,cam.camRight[3]},
            {-cam.camRight[1],cam.camRight[0],0,cam.camFront[3]},
            {cam.extent[2],cam.extent[3],s.orientation,rear?1.f:0.f},
            {},{0,s.mirrorZ,s.ultra&&!rear?1.f:0.f,rear?0.f:s.storm.impacts[1]},{},{}};
        std::memcpy(frame.roadLamps,s.storm.passing,sizeof frame.roadLamps);
        std::memcpy(frame.roadAxes,s.storm.axes,sizeof frame.roadAxes);
        std::copy_n(s.air.gust,4,frame.roadWind);
        uniforms(UB_road_frame,frame);
        for(const auto& part:s.mesh.parts) if(!std::strcmp(part.name,"ground"))sg_draw(int(part.start),int(part.count),1);
        sg_apply_pipeline(s.paving);
        uniforms(UB_vertex_frame,cam);
        uniforms(UB_headlights,s.beams);
        for(const auto* tile:blocks::visible()) if(tile->detailed){
            b.vertex_buffers[0]=tile->verts;b.index_buffer=tile->indices;
            b.views[VIEW_sheet]=tile->light;
            for(const auto& part:tile->parts)if(part.kind()==2 && inView(cam,part)){
                frame.pavement[0]=part.info[1];
                bool setts=part.info[1]==3;
                b.views[VIEW_tarColor]=setts && part.color ? blocks::material(part.color):s.ground[2].view;
                b.views[VIEW_tarShape]=setts && part.shape ? blocks::material(part.shape):s.ground[3].view;
                sg_apply_bindings(b);
                uniforms(UB_road_frame,frame);
                sg_draw(int(part.first),int(part.count),1);
            }
        }
    }

    sg_apply_pipeline(s.skyPass);
    sg_bindings sky{};
    sky.views[VIEW_sheet]=s.sky.view;
    sky.samplers[SMP_linearSampler]=s.smooth;
    sg_apply_bindings(sky);
    sky_camera_t c{};
    std::copy_n(eye,4,c.skyEye);
    std::copy_n(cam.camRight,4,c.skyRight);
    std::copy_n(cam.camFront,4,c.skyFront);
    std::copy_n(cam.camUp,4,c.skyUp);
    uniforms(UB_sky_camera,c);
    sg_draw(0,3,1);
    if(!mirrored) {
        drawTiles(cam,true);
        sg_apply_pipeline(s.panes);
        uniforms(UB_headlights,s.beams);
        uniforms(UB_vertex_frame,cam);
        if(theatre)for(const auto& part:s.mesh.parts) if(!std::strcmp(part.name,"pane"))drawPart(part,s.sky.view,3,0);
    }
    if((!rear && rooms::active()) || (theatre && seesDoors(cam))){
        float aspect=float(target.w)/target.h;
        if(mirrored)rooms::mirror(p,time,aspect,s.mirrorZ);
        else rooms::draw(p,time,aspect,!rear && s.mirrorZ==.16f?s.reflection.color.view:sg_view{});
    }
    if(!rear)characters::draw(eye,cam.camRight,cam.camFront,cam.camUp,s.mirrorZ);
    vehicles::draw(eye,cam.camRight,cam.camFront,cam.camUp,s.driver,roads.visible,s.mirrorZ,mirrored||rear ? sg_view{}:s.glow[0].color.view,rear!=nullptr,s.ultra);
    if(!mirrored && !rear){
        sg_apply_pipeline(s.rain);
        sg_bindings rain{};
        rain.views[VIEW_rainMap]=s.weather.view;
        rain.views[VIEW_steamNoise]=s.wind.view;
        rain.views[VIEW_sheets]=s.wind.view;
        rain.views[VIEW_reflectedLight]=s.softReflection.color.view;
        rain.views[VIEW_impactWater]=s.ground[1].view;
        rain.samplers[SMP_rainSample]=s.smooth;
        rain.samplers[SMP_airRepeat]=s.tiled;
        rain.samplers[SMP_cloudRepeat]=s.tiled;
        sg_apply_bindings(rain);
        uniforms(UB_storm,s.storm);
        uniforms(UB_vertex_frame,cam);
        int drops=s.ultra?(s.mobile?39500:68000):(s.mobile?15500:26000);
        if(s.mobile && performance::governor.mode>=0)drops=performance::governor.effort().drops;
        sg_draw(0,4,368+int(s.storm.impacts[0])+drops);
        if(!s.air.instances.empty()){
            sg_apply_pipeline(s.spray);
            rain.views[VIEW_sheets]={};rain.views[VIEW_reflectedLight]={};
            rain.views[VIEW_puddleMap]=s.ground[1].view;
            rain.vertex_buffers[0]=s.instances;
            sg_apply_bindings(rain);
            uniforms(UB_storm,s.storm);
            uniforms(UB_vertex_frame,cam);
            sg_draw(0,4,int(s.air.instances.size()));
        }
    }
    sg_end_pass();
}
} // namespace

void configure(sg_desc& desc){
    desc.buffer_pool_size=768;
    desc.image_pool_size=1152;
    desc.view_pool_size=1536;
    desc.shader_pool_size=96;
    desc.pipeline_pool_size=128;
    desc.uniform_buffer_size=12*1024*1024;
}
void setUltra(bool enabled){s.ultra=enabled;}
bool isUltra(){return s.ultra;}
void load(sg_pixel_format outputFormat, bool mobile) { setup(outputFormat,mobile); }

static void renderScene(const Drive& d,const Roads& roads,int width,int height,float time,bool wait){
    const auto& p=rooms::active()?d.camera:d.lens();
    const auto& car=d.car;
    s.resize(width,height);
    s.driver=vehicles::player(d,time);
    characters::quality(s.ultra,s.scene.h);
    float pavement=d.ground.rise(p.x,p.y);
    float approach=std::clamp((p.y+4.f)/2.5f,0.f,1.f)*std::clamp((7.f-std::abs(p.x))/3.f,0.f,1.f);
    if(rooms::active())approach=1;
    else if(p.y>1.f)approach=0;
    s.mirrorZ=approach==1?.16f:pavement+(.16f-pavement)*approach;
    auto mainView=camera(p,time,s.scene,false);
    characters::update(d,roads,time,{mainView.camRight,mainView.camFront,mainView.camUp,
                                    s.mirrorZ,s.driver.dome,s.driver.door,rooms::active()});
    const float aspect=float(s.scene.w)/s.scene.h;
    auto phone=characters::glass(aspect);
    if(phone.h>0){
        // Keep the native-resolution UI behind the actual skin silhouette.
        // Only the in-front portion of the grip can obscure the glass.
        if(!s.mask.w || s.mask.w!=s.scene.w || s.mask.h!=s.scene.h){
            s.mask.clear();
            s.mask.create(s.scene.w,s.scene.h,SG_PIXELFORMAT_R8,false);
        }
        float depth=(phone.wide?.03215f:.0698f)*mainView.camFront[3]/phone.h;
        s.mask.begin();
        sg_apply_pipeline(s.maskPass);
        uniforms(UB_grip_frame,grip_frame_t{{mainView.camRight[3],mainView.camFront[3],depth,s.orientation},
                                             {(2*phone.x-1)*depth,(1-2*phone.y)*depth,0,0}});
        characters::drawGripMask(phone.wide);
        sg_end_pass();
    }
    if(rooms::active())rooms::prepare(p,time,aspect);
    // Keep nearby blocks resident and complete pending uploads even when
    // the player starts from a checkpoint facing away from the street.
    blocks::stream(d,wait);
    if(rooms::inside() && (p.z>=4.f ||
          (!seesDoors(mainView) && !seesDoors(camera(p,time,s.reflection,true))))){
        // Reuse the street mirror only when neither view can see outside.
        sg_view floor{};
        if(rooms::inside() && !rooms::upstairs()){
            s.reflection.begin();
            rooms::mirror(p,time,aspect,.16f);
            sg_end_pass();
            floor=s.reflection.color.view;
        }
        s.scene.begin();
        auto cam=camera(p,time,s.scene,false);
        rooms::draw(p,time,aspect,floor);
        characters::draw(cam.eyeTime,cam.camRight,cam.camFront,cam.camUp);
        sg_end_pass();
    }else{
    float sx=std::sin(car.yaw),sy=std::cos(car.yaw);
    s.beams={{car.x+2.21f*sx,car.y+2.21f*sy,car.z+.66f+2.21f*car.pitch,s.driver.lights},
             {sx,sy,car.pitch,s.ultra?1.f:0.f}};
    auto& u=s.storm;
    u={};
    u.car[0]=car.x; u.car[1]=car.y; u.car[2]=car.z; u.car[3]=std::abs(car.speed);
    // Keep the same landing grid and puddle ripples. Secondary splash
    // particles cost another two full grids, even on dry ground.
    bool secondary=s.ultra && (!s.mobile || performance::governor.mode<0 || performance::governor.tier==0);
    u.impacts[0]=float(9216*(secondary?3:1));
    u.axle[0]=sx;u.axle[1]=sy;u.axle[2]=s.orientation;u.axle[3]=s.driver.lights;
    auto lamps=roads.lamps;
    auto closer=[&](const auto& a,const auto& b){
        auto dist=[&](const auto& v){return (v.x-p.x)*(v.x-p.x)+(v.y-p.y)*(v.y-p.y);};
        return dist(a)<dist(b);
    };
    auto n=std::min(size_t(12),lamps.size());
    std::partial_sort(lamps.begin(),lamps.begin()+n,lamps.end(),closer);
    for(size_t i=0;i<n;i++)std::memcpy(u.lamps[i],&lamps[i],16);
    for(auto& sig:u.signals)sig[3]=-1;
    int j=0;
    for(auto& sig:roads.signals){
        auto dx=p.x-sig.x,dy=p.y-sig.y;
        if(dx*dx+dy*dy>95*95 || dx*sig.fx+dy*sig.fy<0)continue;
        int on=Roads::light(sig.node,sig.branch,time);
        u.signals[j][0]=sig.x+.1f*sig.fx;
        u.signals[j][1]=sig.y+.1f*sig.fy;
        u.signals[j][2]=sig.z+sig.step*on;
        u.signals[j][3]=float(on);
        if(++j==32)break;
    }
    // Route order has no relation to distance. Keep the closest four cars
    // for halos, and illuminate the air and road with the nearest two.
    std::array<const vehicles::Car*,4> nearCars{};
    for(const auto& car:roads.visible){
        const auto* next=&car;
        for(auto& slot:nearCars){
            if(!slot || closer(*next,*slot))std::swap(slot,next);
            if(!next)break;
        }
    }
    for(size_t i=0;i<nearCars.size() && nearCars[i];++i){
        const auto& c=*nearCars[i];
        float pair[2][4];
        vehicles::halos(c,p.x,p.y,pair);
        std::memcpy(u.halos+i*2,pair,sizeof pair);
        if(!s.ultra || i>=2)continue;
        float dist=std::hypot(c.x-p.x,c.y-p.y);
        if(dist>=38)continue;
        float dx=std::sin(c.yaw),dy=std::cos(c.yaw);
        vehicles::halos(c,c.x+dx,c.y+dy,pair);
        for(int a=0;a<3;++a)u.passing[i][a]=(pair[0][a]+pair[1][a])*.5f;
        u.passing[i][3]=pair[0][3]*std::min(1.f,(38-dist)/10);
        u.axes[i][0]=dx;u.axes[i][1]=dy;u.axes[i][2]=c.pitch;
        u.axes[i][3]=.5f*std::hypot(pair[0][0]-pair[1][0],pair[0][1]-pair[1][1]);
        u.impacts[1]+=1.f;
    }
    float step=std::hypot(p.x-s.lastX,p.y-s.lastY);
    if(d.driving || step>2 || time<s.lastStep || s.lastStep==-4){
        s.lastX=p.x;s.lastY=p.y;s.lastStep=-3;
    }else if(step>(p.fast?.93f:.68f)){
        s.lastX=p.x;s.lastY=p.y;s.lastStep=time;
    }
    s.air.update(d,roads,time,s.lastX,s.lastY,s.lastStep,s.ultra);
    std::copy_n(s.air.gust,4,u.gust);
    if(!s.air.instances.empty()){
        sg_write_buffer_desc write{};
        write.src.data={s.air.instances.data(),s.air.instances.size()*sizeof(Atmosphere::Instance)};
        write.dst.buffer=s.instances;
        sg_write_buffer_transient(write);
    }
    float rain=s.air.rainAt(car.x+sx*.85f,car.y+sy*.85f);
    glass::update(d,s.driver,time,rain,s.air.gust[2],s.air.gust[3]);
    pond::update(d,roads,time,s.ground[1].view,s.weather.view,s.lastX,s.lastY,s.lastStep);
    s.waves.begin();
    sg_apply_pipeline(s.ripple);
    auto waveCamera=camera(p,time,s.scene,false);
    waveCamera.motion[3]=s.orientation;
    uniforms(UB_vertex_frame,waveCamera);
    sg_draw(0,4,9216);
    sg_end_pass();
    drawWorld(d,roads,time,s.reflection,true);
    s.softReflection.begin();
    sg_apply_pipeline(s.blur);
    sg_bindings soft{};
    soft.views[VIEW_sheet]=s.reflection.color.view;
    soft.samplers[SMP_linearSampler]=s.smooth;
    sg_apply_bindings(soft);
    uniforms(UB_blur_frame,blur_frame_t{{1.35f/s.reflection.w,1.35f/s.reflection.h,-s.orientation,0}});
    sg_draw(0,3,1);
    sg_end_pass();
    if(d.driving && d.view==1){
        // One wide, rear-facing picture shared by the three mirrors. No recursion.
        float interval=s.ultra?(s.mobile?.032f:.015f):.064f;
        if(time-s.lastRear>=interval || time<s.lastRear || std::abs(car.yaw-s.rearYaw)>.05f ||
           std::hypot(car.x-s.rearX,car.y-s.rearY)>1.5f){
            Walk eye;
            eye.x=car.x-sx;eye.y=car.y-sy;eye.z=car.z+1.23f;
            eye.yaw=car.yaw+3.14159265f;eye.pitch=-.085f-car.pitch;
            eye.fov=114.59156f*std::atan(std::tan(55*.017453293f)*s.rear.h/s.rear.w);
            vehicles::rearView({});
            drawWorld(d,roads,time,s.rear,false,&eye);
            s.lastRear=time;s.rearX=car.x;s.rearY=car.y;s.rearYaw=car.yaw;
            vehicles::rearView(s.rear.color.view);
        }
    }else{vehicles::rearView({});s.lastRear=-1;}
    drawWorld(d,roads,time,s.scene,false);
    }
    Target* previous=&s.scene;
    for(auto& t:s.glow){
        t.begin();
        sg_apply_pipeline(s.blur);
        sg_bindings b{};
        b.views[VIEW_sheet]=previous->color.view;
        b.samplers[SMP_linearSampler]=s.smooth;
        sg_apply_bindings(b);
        uniforms(UB_blur_frame,blur_frame_t{{1.f/previous->w,1.f/previous->h,-s.orientation,previous==&s.scene?1.f:0.f}});
        sg_draw(0,3,1);
        sg_end_pass();
        previous=&t;
    }
    // Each upsample adds a filtered coarse image to the finer one already
    // stored in this attachment. Source alpha supplies the destination weight.
    constexpr float weights[6]={.36f,.14f,.18f,.10f,.12f,.10f};
    for(int i=4;i>=0;--i){
        auto& src=s.glow[i+1];
        s.glow[i].begin(true);
        sg_apply_pipeline(s.reconstruct);
        sg_bindings b{};
        b.views[VIEW_sheet]=src.color.view;
        b.samplers[SMP_linearSampler]=s.smooth;
        sg_apply_bindings(b);
        uniforms(UB_reconstruct_frame,reconstruct_frame_t{{1.f/src.w,1.f/src.h,-s.orientation,0},
                 {i==4?weights[5]:1.f,weights[i],0,0}});
        sg_draw(0,3,1);
        sg_end_pass();
    }
}

// The sheet animates over the last resolved scene and glow pyramid. Only
// a resize needs another world pass while simulation and sound are paused.
void draw(const Drive& d,const Roads& roads,int width,int height,float time,sg_pass output,bool wait,void (*overlay)(),bool paused){
    static int lastWidth=0,lastHeight=0;
    if(!paused || !s.scene.w || width!=lastWidth || height!=lastHeight){
        renderScene(d,roads,width,height,time,wait);
        lastWidth=width;lastHeight=height;
    }
    const auto& p=rooms::active()?d.camera:d.lens();
    output.action.colors[0].load_action=SG_LOADACTION_DONTCARE;
    sg_begin_pass(output);
    sg_apply_pipeline(s.grade);
    sg_bindings b{};
    b.views[VIEW_sheet]=s.scene.color.view;
    b.views[VIEW_glow1]=s.glow[0].color.view;
    b.views[VIEW_response]=s.film.view;
    b.samplers[SMP_linearSampler]=s.smooth;
    sg_apply_bindings(b);
    auto phone=characters::glass(float(width)/height);
    uniforms(UB_lens_frame,lens_frame_t{{time,-s.orientation,float(width),float(height)},
             {p.stickActive ? p.stickX:-1.f,p.stickY,p.knobX,p.knobY},{phone.x,phone.y,phone.w,phone.h},{prefs::get(PrefBrightness),paused?1.f:0.f,s.mobile?1.f:0.f,0}});
    sg_draw(0,3,1);
    if(overlay)overlay();
    sg_end_pass();
}
sg_view fingerMask(){return s.mask.color.view;}
int renderWidth() { return s.scene.w; }
void release() {
    vehicles::rearView({});
    s.mask.clear();s.scene.clear(); s.reflection.clear(); s.waves.clear();
    s.rear.clear();s.softReflection.clear();s.wind.clear();
    sg_destroy_buffer(s.instances);
    for(auto& g:s.glow)g.clear();
    for(auto& t:s.plates)t.clear();
    for(auto& t:s.ground)t.clear();
    s.sky.clear(); s.film.clear(); s.weather.clear();
    characters::release();rooms::release();
    rays::release();vehicles::release();glass::release();pond::release();blocks::release();
    sg_destroy_buffer(s.mesh.vertices); sg_destroy_buffer(s.mesh.indices);
    sg_destroy_sampler(s.clamp); sg_destroy_sampler(s.tiled); sg_destroy_sampler(s.smooth);
    for(auto p:s.pipelines)sg_destroy_pipeline(p);
    for(auto h:s.shaders)sg_destroy_shader(h);
    s=State{};
}
} // namespace street
