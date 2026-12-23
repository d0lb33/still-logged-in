#include "renderer.hpp"
#include "enlarge.hpp"
#include "settings.hpp"
#include "rooms.hpp"
#include "characters.hpp"
#include "blocks.hpp"
#include "atmosphere.hpp"
#include "rays.hpp"
#include "glass.hpp"
#include "pond.hpp"
#include "dark.hpp"
#include "felled.hpp"
#include "governor.hpp"
#include "means.hpp"
#include "assets.hpp"
#include "pixels.hpp"
#include "street.glsl.h"
#include <algorithm>
#ifdef __APPLE__
#include <TargetConditionals.h>
#if TARGET_OS_IPHONE
#include <os/proc.h>
#endif
#endif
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
    bool coded=false; // light, but as its logarithm in bytes: 16*log2(1+256*light) over the range of a byte
    void setup(const sg_image_desc& desc) {
        image = sg_make_image(desc);
        require(sg_query_image_state(image)==SG_RESOURCESTATE_VALID,"Texture creation failed");
        sg_view_desc v{};
        v.texture.image = image;
        view = sg_make_view(v);
    }
    void load(const char* name, unsigned maximum=4096) {take(readAsset(name),name,maximum);}
    // Baked light. Squeezed, it comes as light in blocks for whatever chip reads that, and for the others coded.
    void loadLight(const std::string& name, unsigned maximum=4096) {
        std::vector<unsigned char> data;
        if(sg_query_pixelformat(SG_PIXELFORMAT_ASTC_6x6_HDR).sample)data=readAsset(("h_"+name).c_str());
        if(data.empty())data=readAsset(name.c_str());
        take(data,name.c_str(),maximum);
    }
    void take(const std::vector<unsigned char>& data, const char* name, unsigned maximum) {
        auto w=read<uint32_t>(data,0), h=read<uint32_t>(data,4), mips=read<uint32_t>(data,8);
        const auto form=pixels::squeezed(mips);
        require(w>0 && h>0 && w<=4096 && h<=4096 && mips>=1 && mips<=13,name);
        size_t expected=12;
        for (unsigned i=0; i<mips; ++i) expected+=pixels::bytes(std::max(1u,w>>i),std::max(1u,h>>i),form);
        require(expected==data.size(),name);
        size_t offset=12;
        while((w>maximum || h>maximum) && mips>1 && !form.original){
            offset+=pixels::bytes(w,h,form);
            w=std::max(1u,w/2); h=std::max(1u,h/2); --mips;
        }
        sg_image_desc desc{};
        desc.width=int(w); desc.height=int(h); desc.num_mipmaps=int(mips);
        desc.pixel_format=pixels::format(form);
        desc.data={data.data()+offset,expected-offset};
        desc.label=name;
        setup(desc);
        coded=!form.light && !form.bright;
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
    struct Extent {float lo[3]={1e9f,1e9f,1e9f},hi[3]={-1e9f,-1e9f,-1e9f};};
    std::vector<Extent> extents; // parallel to parts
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
        for(const auto& p:parts){
            auto& e=extents.emplace_back();
            for(unsigned i=0;i<p.count;i++)for(int k=0;k<3;k++){
                const float x=read<float>(data,base+read<uint32_t>(data,base+vsize+4*(p.start+i))*32+k*4);
                e.lo[k]=std::min(e.lo[k],x);e.hi[k]=std::max(e.hi[k],x);
            }
        }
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
enum class Geometry { screen, mesh, particles, spray, flare, block, pavement, bare, hull, hits }; // bare, hull: only the places, of a block and of the mesh
enum class Depth { none, read, write };
// Where one of the car's mirrors looks from.
struct Behind {
    Walk eye;                       // only where it is
    vertex_frame_t cam;
    sky_camera_t sky;
};
struct State {
    Mesh mesh;
    std::vector<Texture> plates; // parallel to mesh.parts, one per baked surface
    Texture sky, film, ground[6], weather, wind;
    Atmosphere air;
    sg_buffer instances{},flares{},hits{};
    Texture airLight,airLeft; // airLeft: without the lamps that are out
    int airVersion=0;
    float airGrid[4]={},airSpan[4]={};
    struct Beacon { float x,y,z,r,g,b,size,every,phase,turns; };
    struct Flare { float x,y,z,hot,r,g,b,halo,dx,dy,dz,length; };
    static constexpr int flareLimit=1024;
    std::vector<Beacon> beacons;
    std::vector<Lamp> lamps;
    std::vector<vehicles::Glow> shining;
    std::vector<Flare> burning;
    headlights_t beams{};
    storm_t storm{};
    // Only while a street lamp is out or a hydrant broken: what each dead lamp
    // used to light, and the programs that know of it.
    struct Dark {
        sg_image image{};
        sg_view view{},target{};
        sg_sampler compare{};
        sg_pipeline city{},road{},walls{},look{},wipe{};
        dark_lamps_t light{};
        bool on=false,wet=false;
    } dark;
    // What stands in the way of the player's headlamps, as they see it. The picture
    // is made when they come on, given back when they have been off for a while.
    struct Shade {
        sg_image image{};
        sg_view view{},target{};
        sg_pipeline tiles{},hero{},things{},lid{}; // lid: tiles for the rain, cover()
        int idle=0;
    } shade;
    // What the rain meets first round the player, seen from straight above: what stands
    // still, drawn again when they have gone a little way, and what does not.
    struct Cover {
        static constexpr float width=38,deep=24;
        sg_image image[2]{};
        sg_view view[2]{},target[2]{};
        sg_sampler exact{};
        float x=1e6f,y=0,z=0,since=0;
        std::vector<int> tiles;
        bool clear=false; // nothing is in the second one
    } cover;
    // What lies in the street. Made with the first crash.
    struct Lying {sg_pipeline solid{},glass{},spill{},cloud{};sg_buffer marks{},clouds{};} lying;
    vehicles::Car driver{};
    float level=1; // how much of the live mirror the road shows
    float mirrorZ=0;
    bool ultra=true;
    sg_sampler clamp{}, tiled{}, smooth{};
    sg_pipeline city{}, cityCut{}, glass{}, paving{}, pavingCut{}, // Cut: may leave holes
                 solids{}, panes{}, skyPass{}, sea{}, rain{}, splash{}, spray{}, flare{}, ripple{}, blur{}, reconstruct{}, grade{};
    sg_pixel_format hdr{};
    int samples=1;
    bool mobile=false;
    float grass=1;     // of the distance to which it is drawn, by the governor
    float orientation=1;
    // The rain lights its drops from the last frame's blurred mirror. Its vertices
    // would otherwise wait until this frame's is drawn, and the GPU with them.
    Target pastReflection;
    Target scene, reflection, smaller, softReflection, waves, glow[6];
    // The three mirrors of the car: Engine/Cabin.swift. One is drawn at a time, into rear,
    // and shrunk into its slice of the sheet.
    struct Mirrors {
        static constexpr int w=640,h=224,wide=960;
        Target rear;
        sg_image sheet{};
        sg_view view{},slices[3]{};
        sg_pipeline shrink{};
        Behind behind[3]{};
        int which[3]{},due=0,turn=0,next=0;     // due: how many are drawn for this picture
        bool seen=false;
    } glasses;
    float lastX=0,lastY=0,lastStep=-4;
    std::vector<sg_shader> shaders;
    std::vector<sg_pipeline> pipelines;
    sg_pipeline pipeline(ShaderFn fn, Geometry geometry, Depth depth, sg_pixel_format format,
                         bool additive=false, int n=1,bool exact=false) {
        sg_pipeline_desc p{};
        p.shader=sg_make_shader(fn(sg_query_backend()));
        require(sg_query_shader_state(p.shader)==SG_RESOURCESTATE_VALID,"Shader compile failed");
        shaders.push_back(p.shader);
        p.colors[0].pixel_format=format;
        p.sample_count=n;
        p.depth.pixel_format=depth==Depth::none ? SG_PIXELFORMAT_NONE:SG_PIXELFORMAT_DEPTH;
        p.depth.compare=depth==Depth::none ? SG_COMPAREFUNC_ALWAYS:SG_COMPAREFUNC_LESS_EQUAL;
        p.depth.write_enabled=depth==Depth::write;
        if(fn==look_shader_desc || fn==look_clear_shader_desc){ // no colour, only how far
            p.colors[0].pixel_format=SG_PIXELFORMAT_NONE;
            p.depth.pixel_format=format;
            if(fn==look_clear_shader_desc)p.depth.compare=SG_COMPAREFUNC_ALWAYS;
        }
        if(fn==beam_shader_desc || fn==beam_thing_shader_desc)rays::caster(p,exact);
        if(additive){
            auto& b=p.colors[0].blend;
            b.enabled=true; b.src_factor_rgb=SG_BLENDFACTOR_ONE; b.dst_factor_rgb=fn==restore_bloom_shader_desc?SG_BLENDFACTOR_SRC_ALPHA:
                // Panes and beads hide some of what is behind them. Light in the air has no cover.
                fn==city_shader_desc || fn==rain_shader_desc || fn==splash_shader_desc || fn==spray_shader_desc || fn==flare_shader_desc ||
                fn==shard_shader_desc || fn==spill_shader_desc?SG_BLENDFACTOR_ONE_MINUS_SRC_ALPHA:SG_BLENDFACTOR_ONE;
        }
        if(geometry==Geometry::mesh){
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
        } else if(geometry==Geometry::bare || geometry==Geometry::hull){
            p.index_type=SG_INDEXTYPE_UINT32;
            p.layout.buffers[0].stride=geometry==Geometry::hull?32:28;
            p.layout.attrs[0].format=SG_VERTEXFORMAT_FLOAT3;
        } else if(geometry==Geometry::spray || geometry==Geometry::flare){
            static_assert(sizeof(Atmosphere::Instance)==48 && sizeof(Flare)==48 && sizeof(felled::Mark)==48 && sizeof(Atmosphere::Cloud)==48);
            p.primitive_type=SG_PRIMITIVETYPE_TRIANGLE_STRIP;
            p.layout.buffers[0].stride=48;
            p.layout.buffers[0].step_func=SG_VERTEXSTEP_PER_INSTANCE;
            for(int i=0;i<3;++i){
                p.layout.attrs[i].format=SG_VERTEXFORMAT_FLOAT4;
                p.layout.attrs[i].offset=i*16;
            }
        } else if(geometry==Geometry::hits){
            static_assert(sizeof(Atmosphere::Hit)==16);
            p.primitive_type=SG_PRIMITIVETYPE_TRIANGLE_STRIP;
            p.layout.buffers[0].stride=16;
            p.layout.buffers[0].step_func=SG_VERTEXSTEP_PER_INSTANCE;
            p.layout.attrs[0].format=SG_VERTEXFORMAT_FLOAT4;
        } else if(geometry==Geometry::particles) p.primitive_type=SG_PRIMITIVETYPE_TRIANGLE_STRIP;
        auto result=sg_make_pipeline(p);
        require(sg_query_pipeline_state(result)==SG_RESOURCESTATE_VALID,"Pipeline creation failed");
        pipelines.push_back(result);
        return result;
    }
    // The finished picture when it is smaller than the screen, and as large as it (enlarge.hpp).
    sg_pixel_format output{};
    sg_pipeline put{};
    struct { Target graded; Texture color; int wide=0,high=0; void clear(){graded.clear();color.clear();wide=high=0;} } large;
    void resize(int width, int height){
        // Bound both edges and pixel count on tablets and large Retina displays.
        float limit=mobile ? (ultra?2880.f:1560.f):(ultra?3840.f:2440.f);
        float area=mobile ? (ultra?3900000.f:1600000.f):(ultra?8400000.f:4200000.f);
        float ratio=std::min({1.f,limit/std::max(width,height),std::sqrt(area/(float(width)*height))});
        const auto& governor=performance::governor;
        // Only the iPhone and the browser set a mode. At its fullest on a computer nothing is held back.
        bool managed=governor.mode>=0 && (mobile || governor.tier>0);
        if(managed)ratio=std::min(ratio,governor.effort().scale);
        int w=std::max(64,int(width*ratio)&~1), h=std::max(64,int(height*ratio)&~1);
        int rw=w*(ultra?2:1)/(ultra?3:2),rh=h*(ultra?2:1)/(ultra?3:2);
        if(managed){
            rw=int(w*governor.effort().mirror);
            rh=int(h*governor.effort().mirror);
        }
        if(scene.w==w && scene.h==h && reflection.w==rw && reflection.h==rh && large.wide==width && large.high==height) return;
        large.clear();large.wide=width;large.high=height;
        if(w<width*.99f){
            large.color.image=enlarge::make(w,h,width,height,output);
            if(large.color.image.id){
                sg_view_desc v{};v.texture.image=large.color.image;
                large.color.view=sg_make_view(v);
                large.graded.create(w,h,output,false);
            }
        }
        scene.clear(); reflection.clear(); smaller.clear(); softReflection.clear(); pastReflection.clear();
        for(auto& t:glow)t.clear();
        scene.create(w,h,hdr,true,samples);
        reflection.create(rw,rh,hdr,true,samples);
        // A third, and beside it a ninth, in one sheet.
        int tw=std::max(4,rw/9),th=std::max(4,rh/9);
        smaller.create(tw*3,th*3,hdr,false);
        softReflection.create(tw*4,th*3,hdr,false);
        pastReflection.create(tw*4,th*3,hdr,false);
        pastReflection.begin();sg_end_pass(); // black until there is one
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
    d.max_anisotropy=!mips ? 1:wrap ? 8:4; // as in Common.h: materials, then baked light
    d.wrap_u=d.wrap_v=d.wrap_w=wrap ? SG_WRAP_REPEAT:SG_WRAP_CLAMP_TO_EDGE;
    return sg_make_sampler(d);
}
template<typename T> void uniforms(int index,const T& block){
    sg_range range{&block,sizeof(T)};
    sg_apply_uniforms(index,range);
}

// Light in the air, cooked by tools/cook_weather.py: a grid of six directions
// at two heights, then the lamps that blink or turn over the roofs.
void loadMirrors(){
    auto& g=s.glasses;
    g.rear.create(g.w,g.h,s.hdr,true,s.samples);
    sg_image_desc d{};
    d.type=SG_IMAGETYPE_ARRAY;d.width=g.wide;d.height=g.h;d.num_slices=3;
    d.pixel_format=s.hdr;d.usage.color_attachment=true;d.label="The car's mirrors";
    g.sheet=sg_make_image(d);
    sg_view_desc v{};
    v.texture.image=g.sheet;
    g.view=sg_make_view(v);
    for(int i=0;i<3;i++){
        v={};v.color_attachment.image=g.sheet;v.color_attachment.slice=i;
        g.slices[i]=sg_make_view(v);
        require(sg_query_view_state(g.slices[i])==SG_RESOURCESTATE_VALID,"Cannot draw the mirrors");
    }
    g.shrink=s.pipeline(mirror_copy_shader_desc,Geometry::screen,Depth::none,s.hdr);
}
void loadAir(){
    const auto data=readAsset("airlight.bin");
    require(data.size()>32 && !std::memcmp(data.data(),"AIR1",4),"No airlight.bin. Run tools/cook_weather.py");
    auto nx=read<uint32_t>(data,4),ny=read<uint32_t>(data,8),n=read<uint32_t>(data,12);
    require(nx>1 && nx<500 && ny>1 && ny<500 && n<512,"Invalid light in the air");
    size_t w=6*(nx+2),h=2*(ny+2),base=32+w*h*8;
    auto posts=read<uint32_t>(data,28);
    static_assert(sizeof(Lamp)==16);
    require(posts<4096 && data.size()==base+n*sizeof(State::Beacon)+posts*sizeof(Lamp),"Truncated light in the air");
    s.lamps.resize(posts);
    if(posts)std::memcpy(s.lamps.data(),data.data()+base+n*sizeof(State::Beacon),posts*sizeof(Lamp));
    sg_image_desc d{};
    d.width=int(w);d.height=int(h);d.pixel_format=SG_PIXELFORMAT_RGBA16F;
    d.data={data.data()+32,w*h*8};
    s.airLight.setup(d);
    float step=read<float>(data,24);
    require(step>.1f,"Invalid light in the air");
    s.airGrid[0]=read<float>(data,16);s.airGrid[1]=read<float>(data,20);s.airGrid[2]=1/step;
    s.airSpan[0]=float(nx);s.airSpan[1]=float(ny);
    s.beacons.resize(n);
    if(n)std::memcpy(s.beacons.data(),data.data()+base,n*sizeof(State::Beacon));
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
    // Four, as in the Swift game: hair needs them. On Apple's chips they never leave
    // the tile memory and take none of the phone's (sokol_gfx.h, "memoryless"). Keep
    // the same count for both world passes so they share compiled pipelines.
    s.samples=sg_query_pixelformat(s.hdr).msaa && sg_query_pixelformat(SG_PIXELFORMAT_DEPTH).msaa ? 4:1;
#if defined(SOKOL_GLES3) && !defined(__EMSCRIPTEN__)
    s.samples=1;
#endif
    std::printf("Marlow: backend %d, HDR %d, samples %d\n",int(sg_query_backend()),int(s.hdr),s.samples);
    s.clamp=makeSampler(false,true); s.tiled=makeSampler(true,true); s.smooth=makeSampler(false,false);
    s.city=s.pipeline(city_shader_desc,Geometry::block,Depth::write,s.hdr,false,s.samples);
    s.cityCut=s.pipeline(city_cut_shader_desc,Geometry::block,Depth::write,s.hdr,false,s.samples);
    s.glass=s.pipeline(city_shader_desc,Geometry::block,Depth::read,s.hdr,true,s.samples);
    s.paving=s.pipeline(road_shader_desc,Geometry::pavement,Depth::write,s.hdr,false,s.samples);
    s.pavingCut=s.pipeline(road_cut_shader_desc,Geometry::pavement,Depth::write,s.hdr,false,s.samples);
    s.solids=s.pipeline(building_shader_desc,Geometry::mesh,Depth::write,s.hdr,false,s.samples);
    s.panes=s.pipeline(building_shader_desc,Geometry::mesh,Depth::read,s.hdr,true,s.samples);
    s.skyPass=s.pipeline(sky_shader_desc,Geometry::screen,Depth::read,s.hdr,false,s.samples);
    s.sea=s.pipeline(sea_shader_desc,Geometry::mesh,Depth::write,s.hdr,false,s.samples);
    s.flare=s.pipeline(flare_shader_desc,Geometry::flare,Depth::read,s.hdr,true,s.samples);
    s.rain=s.pipeline(rain_shader_desc,Geometry::particles,Depth::read,s.hdr,true,s.samples);
    s.splash=s.pipeline(splash_shader_desc,Geometry::hits,Depth::read,s.hdr,true,s.samples);
    s.spray=s.pipeline(spray_shader_desc,Geometry::spray,Depth::read,s.hdr,true,s.samples);
    s.shade.tiles=s.pipeline(beam_shader_desc,Geometry::bare,Depth::write,SG_PIXELFORMAT_NONE);
    s.shade.lid=s.pipeline(beam_shader_desc,Geometry::bare,Depth::write,SG_PIXELFORMAT_NONE,false,1,true);
    s.shade.hero=s.pipeline(beam_shader_desc,Geometry::hull,Depth::write,SG_PIXELFORMAT_NONE);
    s.shade.things=s.pipeline(beam_thing_shader_desc,Geometry::bare,Depth::write,SG_PIXELFORMAT_NONE);
    sg_buffer_desc buffer{};
    buffer.size=sizeof(Atmosphere::Instance)*Atmosphere::capacity;
    buffer.usage.write_transient=true;
    s.instances=sg_make_buffer(buffer);
    buffer.size=sizeof(State::Flare)*State::flareLimit;
    s.flares=sg_make_buffer(buffer);
    buffer.size=sizeof(Atmosphere::Hit)*Atmosphere::hitLimit;
    s.hits=sg_make_buffer(buffer);
    for(int i=0;i<2;i++){
        auto& k=s.cover;
        sg_image_desc img{};
        img.width=img.height=i && mobile?512:1024;
        img.pixel_format=SG_PIXELFORMAT_DEPTH;
        img.usage.depth_stencil_attachment=true;
        img.label=i?"what moves in the rain":"what stands in the rain";
        k.image[i]=sg_make_image(img);
        sg_view_desc v{};v.texture.image=k.image[i];k.view[i]=sg_make_view(v);
        v={};v.depth_stencil_attachment.image=k.image[i];k.target[i]=sg_make_view(v);
        require(sg_query_view_state(k.view[i])==SG_RESOURCESTATE_VALID && sg_query_view_state(k.target[i])==SG_RESOURCESTATE_VALID,"No room for the rain");
    }
    sg_sampler_desc exact{};
    exact.min_filter=exact.mag_filter=exact.mipmap_filter=SG_FILTER_NEAREST;
    exact.wrap_u=exact.wrap_v=SG_WRAP_CLAMP_TO_EDGE;
    s.cover.exact=sg_make_sampler(exact);
    s.ripple=s.pipeline(rings_shader_desc,Geometry::hits,Depth::none,SG_PIXELFORMAT_RGBA16F,true);
    s.blur=s.pipeline(down_shader_desc,Geometry::screen,Depth::none,s.hdr);
    s.reconstruct=s.pipeline(restore_bloom_shader_desc,Geometry::screen,Depth::none,s.hdr,true);
    s.grade=s.pipeline(film_shader_desc,Geometry::screen,Depth::none,output);
    s.put=s.pipeline(enlarged_shader_desc,Geometry::screen,Depth::none,output);
    s.output=output;
    int ringSize=mobile?768:1024;
    s.waves.create(ringSize,ringSize,SG_PIXELFORMAT_RGBA16F,false);
    loadMirrors();
    s.mesh.load();
    for(const auto& part:s.mesh.parts) {
        s.plates.emplace_back();
        const std::string name(part.name);
        if(name=="name" || name=="trim" || name=="bulb" || name=="pane" || name=="ground") continue;
        require(name.find_first_not_of("abcdefghijklmnopqrstuvwxyz_")==std::string::npos,"Invalid plate name");
        s.plates.back().loadLight(name+".tex",mobile?2048:4096);
    }
    const char* files[]={"ground.tex","water.tex","tar-color.tex","tar-shape.tex","slab-color.tex","slab-shape.tex"};
    for(int i=0;i<6;i++){
        const auto bytes=readAsset(files[i]);
        if(i==1)s.air.puddles(bytes);
        s.ground[i].take(bytes,files[i],mobile?1024:2048);
    }
    auto map=readAsset("weather.bin");
    auto w=read<uint32_t>(map,0),h=read<uint32_t>(map,4);
    require(w==1408 && h==1040 && map.size()==8+8*w*h,"Invalid rain field");
    sg_image_desc img{};
    img.width=int(w);img.height=int(h);img.pixel_format=SG_PIXELFORMAT_RGBA16F;
    img.data={map.data()+8,map.size()-8};
    s.weather.setup(img);
    s.wind.load("wind.tex");
    loadAir();
    s.air.load();
    rays::load();
    pond::load(mobile);
    glass::load(mobile);
    vehicles::load(s.hdr,s.samples);
    s.sky.loadLight("sky.tex"); s.film.loadFilm();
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
    if(part.info[3]!=0){
        // Grass ends where it ends in the native game. The rest is joined in wider bands.
        const float reach=part.reach()*(part.thins()?(mirrored?.4f:1.f)*s.grass:mirrored?.43f:s.mobile?.85f:1.f);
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
// The terrazzo owns a patch of the pavement's plane. Only these parts leave it out.
bool underLobby(const blocks::Surface& p){
    return p.lo[0]<7.8f && p.hi[0]>-4.4f && p.lo[1]<6 && p.hi[1]>.7f && p.lo[2]<.2f && p.hi[2]>.12f;
}
// The light in the air, without the lamps that are out.
sg_view airView(){return s.airLeft.view.id?s.airLeft.view:s.airLight.view;}
bool inTheDark(const blocks::Tile& tile){
    if(!s.dark.on || !tile.detailed)return false;
    const auto b=blocks::box(tile.index);
    return dark::reaches(b.x0,b.y0,b.x1,b.y1);
}
// Water out of the ground runs along the kerbs of this block, or something fell in it.
bool awash(const blocks::Tile& tile){
    if(!s.dark.wet || !tile.detailed)return false;
    const auto b=blocks::box(tile.index);
    for(const auto& j:s.dark.light.burst)if(j[3]>0 &&
        std::max({b.x0-j[0],j[0]-b.x1,b.y0-j[1],j[1]-b.y1})<26)return true;
    for(const auto& q:s.dark.light.bare)for(int i=0;i<4;i+=2)
        if(std::max({b.x0-q[i],q[i]-b.x1,b.y0-q[i+1],q[i+1]-b.y1})<1)return true;
    return false;
}
void darkness(sg_bindings& bind){
    bind.views[VIEW_airCells]=airView();
    bind.views[VIEW_unlit]=s.dark.view;
    bind.samplers[SMP_unlitSampler]=s.dark.compare;
}
// Everything of dark lamps and burst hydrants that a picture needs before its
// first pass. While all is whole this is a look at three empty lists.
void dim(const Drive& d,float pavement){
    const auto& p=rooms::active()?d.camera:d.lens();
    dark::update(d.ground,{p.x,p.y,p.z});
    auto& k=s.dark;
    if(const float* air=dark::air()){
        if(s.airVersion!=dark::version() || !s.airLeft.view.id){
            s.airVersion=dark::version();
            const int nx=int(s.airSpan[0]),ny=int(s.airSpan[1]),w=6*(nx+2),h=2*(ny+2);
            std::vector<uint16_t> sheet(size_t(w)*h*4);
            for(int y=0;y<h;y++)for(int x=0;x<w;x++){
                const int side=x/(nx+2)+6*(y/(ny+2));
                const int i=std::clamp(x%(nx+2)-1,0,nx-1),j=std::clamp(y%(ny+2)-1,0,ny-1);
                const float* c=air+((size_t(j)*nx+i)*12+side)*3;
                auto* to=&sheet[(size_t(y)*w+x)*4];
                for(int n=0;n<3;n++){
                    int e=0;
                    const float m=std::frexp(std::min(c[n],65000.f),&e);
                    to[n]=c[n]<=0?0:e>=-13?uint16_t(((e+14)<<10)+std::lround((m*2-1)*1024)):uint16_t(std::lround(std::ldexp(c[n],24)));
                }
                to[3]=0x3c00;
            }
            s.airLeft.clear();
            sg_image_desc img{};
            img.width=w;img.height=h;img.pixel_format=SG_PIXELFORMAT_RGBA16F;
            img.data={sheet.data(),sheet.size()*2};
            s.airLeft.setup(img);
        }
    }else if(s.airLeft.view.id)s.airLeft.clear();
    k.on=dark::any();k.wet=false;
    k.light={};
    // The two nearest holes that water comes out of.
    const crash::Jet* jets[2]={};
    auto away=[&](const crash::Jet& a){return space::len2(a.at-space::V3(p.x,p.y,p.z));};
    for(const auto& j:crash::scene.jets){
        const auto* next=&j;
        for(auto& slot:jets){
            if(!slot || away(*next)<away(*slot))std::swap(slot,next);
            if(!next)break;
        }
    }
    for(int i=0;i<2;i++)if(const auto* j=jets[i];j && away(*j)<120*120){
        k.wet=true;
        const float b[4]={j->at.x,j->at.y,j->age,j->hard};
        std::copy_n(b,4,k.light.burst[i]);
    }
    // And where rain falls again that a post kept off.
    int bare=0;
    for(const auto& one:crash::scene.downs)if(bare<8 && space::len2(one.foot-space::V3(p.x,p.y,p.z))<45*45){
        auto* to=k.light.bare[bare/2]+bare%2*2;
        to[0]=one.foot.x;to[1]=one.foot.y;++bare;
    }
    k.wet|=bare>0;
    for(;bare<8;bare++)k.light.bare[bare/2][bare%2*2]=1e6f;
    if(!k.on && !k.wet)return;
    std::copy_n(s.airGrid,3,k.light.darkGrid);k.light.darkGrid[3]=pavement;
    std::copy_n(s.airSpan,4,k.light.darkSpan);
    constexpr int size=256;
    if(!k.image.id){
        const auto f=sg_query_pixelformat(SG_PIXELFORMAT_DEPTH16);
        sg_image_desc img{};
        img.width=img.height=size*6;
        img.pixel_format=f.sample && f.render && f.depth?SG_PIXELFORMAT_DEPTH16:SG_PIXELFORMAT_DEPTH;
        img.usage.depth_stencil_attachment=true;
        img.label="what dead lamps lit";
        k.image=sg_make_image(img);
        sg_view_desc v{};v.texture.image=k.image;k.view=sg_make_view(v);
        v={};v.depth_stencil_attachment.image=k.image;k.target=sg_make_view(v);
        require(sg_query_view_state(k.view)==SG_RESOURCESTATE_VALID && sg_query_view_state(k.target)==SG_RESOURCESTATE_VALID,"No room for the dark");
        sg_sampler_desc q{};
        q.min_filter=q.mag_filter=SG_FILTER_LINEAR;q.compare=SG_COMPAREFUNC_LESS_EQUAL;
        q.wrap_u=q.wrap_v=q.wrap_w=SG_WRAP_CLAMP_TO_EDGE;
        k.compare=sg_make_sampler(q);
        k.city=s.pipeline(city_dark_shader_desc,Geometry::block,Depth::write,s.hdr,false,s.samples);
        k.road=s.pipeline(road_dark_shader_desc,Geometry::pavement,Depth::write,s.hdr,false,s.samples);
        k.walls=s.pipeline(building_dark_shader_desc,Geometry::mesh,Depth::write,s.hdr,false,s.samples);
        k.look=s.pipeline(look_shader_desc,Geometry::bare,Depth::write,img.pixel_format);
        k.wipe=s.pipeline(look_clear_shader_desc,Geometry::screen,Depth::write,img.pixel_format);
        sg_pass pass{};
        pass.attachments.depth_stencil=k.target;
        pass.action.depth={SG_LOADACTION_CLEAR,SG_STOREACTION_STORE,1};
        sg_begin_pass(pass);sg_end_pass();
    }
    auto* lamps=dark::lamps();
    // One look round from each new one tells what it used to light.
    bool looking=false;
    for(int n=0;n<dark::most;n++){
        auto& l=lamps[n];
        if(l.gone<=0)continue;
        const float at[4]={l.at.x,l.at.y,l.at.z,l.gone},way[4]={l.way.x,l.way.y,l.way.z,l.tall?1.f:0.f};
        std::copy_n(at,4,k.light.darkAt[n]);std::copy_n(way,4,k.light.darkWay[n]);
        if(!l.fresh)continue;
        l.fresh=false;
        if(!looking){
            looking=true;
            sg_pass pass{};
            pass.attachments.depth_stencil=k.target;
            pass.action.depth={SG_LOADACTION_LOAD,SG_STOREACTION_STORE,1};
            sg_begin_pass(pass);
        }
        const auto own=felled::post(l.post);
        for(int face=0;face<6;face++){
            const int x=((n&1)*3+face%3)*size,y=((n>>1)*2+face/3)*size;
            sg_apply_viewport(x,y,size,size,s.orientation>0);
            sg_apply_scissor_rect(x,y,size,size,s.orientation>0);
            sg_apply_pipeline(k.wipe);
            sg_draw(0,3,1);
            sg_apply_pipeline(k.look);
            const int axis=face/2;
            const float sign=face%2?-1.f:1.f;
            look_frame_t u{{l.at.x,l.at.y,l.at.z,1e6f},{float(axis),sign,-s.orientation,s.orientation>0?0.f:1.f}};
            for(const auto* tile:blocks::close()){
                const auto b=blocks::box(tile->index);
                if(std::max({b.x0-l.at.x,l.at.x-b.x1,b.y0-l.at.y,l.at.y-b.y1})>40)continue;
                sg_bindings bind{};
                bind.vertex_buffers[0]=tile->verts;bind.index_buffer=tile->indices;
                sg_apply_bindings(bind);
                uniforms(UB_look_frame,u);
                for(size_t i=0;i<tile->parts.size();++i){
                    const auto& part=tile->parts[i];
                    if(part.kind()!=0)continue;
                    float far=0;
                    for(int a=0;a<3;a++){
                        const float c=(&l.at.x)[a],off=c-std::clamp(c,part.lo[a],part.hi[a]);
                        far+=off*off;
                    }
                    if((sign>0?part.hi[axis]-(&l.at.x)[axis]:(&l.at.x)[axis]-part.lo[axis])<.07f)continue;
                    const float reach=part.reach()>0?std::min(45.f,part.reach()*.8f):45.f;
                    if(far>reach*reach)continue;
                    felled::spans(own,tile->index,i,part.first,part.count,[](uint32_t first,uint32_t count){sg_draw(int(first),int(count),1);});
                    // The thin bars round the flame throw no shadow anybody could see.
                    for(const auto& r:own)if(r.tile==uint32_t(tile->index) && r.part==i){
                        u.lookAt[3]=l.at.z-.33f;
                        uniforms(UB_look_frame,u);
                        sg_draw(int(r.first),int(r.count),1);
                        u.lookAt[3]=1e6f;
                        uniforms(UB_look_frame,u);
                    }
                }
            }
        }
    }
    if(looking)sg_end_pass();
}

// What the player's headlamps see, and so where their light stops. City.swift, shadows().
void cast(const Drive& d,const Roads& roads){
    auto& k=s.shade;
    if(s.driver.lights<=0){
        // While nothing burns this costs neither time nor memory.
        if(k.image.id && ++k.idle>240){
            rays::headlamps({});
            sg_destroy_view(k.view);sg_destroy_view(k.target);sg_destroy_image(k.image);
            k.image={};k.view=k.target={};
        }
        return;
    }
    k.idle=0;
    if(!k.image.id){
        sg_image_desc img{};
        img.width=img.height=1024;
        img.pixel_format=SG_PIXELFORMAT_DEPTH;
        img.usage.depth_stencil_attachment=true;
        img.label="in the way of the headlamps";
        k.image=sg_make_image(img);
        sg_view_desc v{};v.texture.image=k.image;k.view=sg_make_view(v);
        v={};v.depth_stencil_attachment.image=k.image;k.target=sg_make_view(v);
        require(sg_query_view_state(k.view)==SG_RESOURCESTATE_VALID && sg_query_view_state(k.target)==SG_RESOURCESTATE_VALID,"No room for the headlamps");
        rays::headlamps(k.view);
    }
    vehicles::Lamplight l{};
    std::copy_n(s.beams.carPose,3,l.at);l.at[3]=s.orientation;
    std::copy_n(s.beams.forwardCar,3,l.way);
    headlamp_view_t view{};
    std::copy_n(l.at,4,view.lampAt);std::copy_n(l.way,4,view.lampWay);
    // As much of a box as a ball round it says.
    const auto lit=[&](const float* lo,const float* hi,float reach){
        float far=0;
        for(int i=0;i<3;i++){const float off=l.at[i]-std::clamp(l.at[i],lo[i],hi[i]);far+=off*off;}
        if(far>reach*reach)return false;
        // Outside one of the four sides, or behind.
        const float wide=std::max(.2f,std::hypot(l.way[0],l.way[1]));
        const float side[3]={l.way[1]/wide,-l.way[0]/wide,0};
        const float top[3]={-l.way[2]*l.way[0]/wide,-l.way[2]*l.way[1]/wide,wide};
        for(int plane=0;plane<5;plane++){
            float most=0;
            for(int i=0;i<3;i++){
                const float n=l.way[i]*(plane==4?1.f:.965689f)+(plane==4?0.f:(plane&1?1.f:-1.f)*(plane<2?side:top)[i]);
                most+=n*((n>0?hi[i]:lo[i])-l.at[i]);
            }
            if(most<0)return false;
        }
        return true;
    };
    sg_pass pass{};
    pass.attachments.depth_stencil=k.target;
    pass.action.depth={SG_LOADACTION_CLEAR,SG_STOREACTION_STORE,1};
    pass.label="headlamps";
    sg_begin_pass(pass);
    sg_apply_pipeline(k.tiles);
    uniforms(UB_headlamp_view,view);
    blocks::look(d.car.x,d.car.y,l.at[0],l.at[1]);
    for(const auto* tile:blocks::visible()){
        bool bound=false;
        for(size_t i=0;i<tile->parts.size();++i){
            const auto& part=tile->parts[i];
            if(part.kind()!=0 || !tile->inSight(i))continue; // grass, twigs and wire are cards with holes in them: they would throw the shadow of the whole card
            if(!lit(part.lo,part.hi,part.reach()>0?std::min(90.f,part.reach()*.7f):90.f))continue;
            if(!bound){
                bound=true;
                sg_bindings bind{};
                bind.vertex_buffers[0]=tile->verts;bind.index_buffer=tile->indices;
                sg_apply_bindings(bind);
            }
            felled::spans(felled::gone,tile->detailed?tile->index:-1,i,part.first,part.count,[](uint32_t first,uint32_t count){sg_draw(int(first),int(count),1);});
        }
    }
    // The Marlow's own front.
    bool worn=false;
    for(size_t i=0;i<s.mesh.parts.size();i++){
        const auto& part=s.mesh.parts[i];
        if(!std::strcmp(part.name,"pane") || !std::strcmp(part.name,"ground") || !lit(s.mesh.extents[i].lo,s.mesh.extents[i].hi,90))continue;
        if(!worn){worn=true;sg_apply_pipeline(k.hero);uniforms(UB_headlamp_view,view);sg_apply_bindings(s.mesh.binding());}
        sg_draw(int(part.start),int(part.count),1);
    }
    worn=false;
    for(const auto& t:felled::things()){
        if(!vehicles::inLamplight(l,t.middle.x,t.middle.y,t.middle.z,t.radius,60))continue;
        if(!worn){worn=true;sg_apply_pipeline(k.things);uniforms(UB_headlamp_view,view);}
        thing_pose_t pose{};
        std::copy_n(t.pose[0],4,pose.rowX);std::copy_n(t.pose[1],4,pose.rowY);std::copy_n(t.pose[2],4,pose.rowZ);
        sg_bindings bind{};
        bind.vertex_buffers[0]=t.verts;bind.index_buffer=t.indices;
        sg_apply_bindings(bind);
        uniforms(UB_thing_pose,pose);
        for(size_t i=0;i<t.count;i++)if(t.paints[t.pieces[i].paint].tint[3]!=5)sg_draw(int(t.pieces[i].first),int(t.pieces[i].count),1);
    }
    vehicles::cast(l,roads.visible);
    characters::cast(l);
    sg_end_pass();
}

// What the rain meets first: Rain.swift, look(). ahead: the way the lens looks, level.
void cover(const Roads& roads,const Walk& p,float time){
    auto& k=s.cover;
    const float x=p.x+std::sin(p.yaw)*9,y=p.y+std::cos(p.yaw)*9,half=k.width/2;
    std::vector<int> tiles;
    for(const auto* t:blocks::close())tiles.push_back(t->index);
    const bool renew=std::hypot(x-k.x,y-k.y)>4 || std::abs(p.z-k.z)>1.5f || tiles!=k.tiles || time-k.since>6 || time<k.since;
    if(renew){
        // Whole cells of the picture, or edges would crawl.
        constexpr float cell=k.width/1024;
        k.x=std::round(x/cell)*cell;k.y=std::round(y/cell)*cell;k.z=p.z;k.since=time;k.tiles=std::move(tiles);
    }
    const vehicles::Lamplight above{{k.x,k.y,k.z+k.deep/2,s.orientation},{0,0,k.deep,half}};
    headlamp_view_t view{};
    std::copy_n(above.at,4,view.lampAt);std::copy_n(above.way,4,view.lampWay);
    sg_pass pass{};
    pass.action.depth={SG_LOADACTION_CLEAR,SG_STOREACTION_STORE,1};
    if(renew){
        pass.attachments.depth_stencil=k.target[0];
        pass.label="what stands in the rain";
        sg_begin_pass(pass);
        sg_apply_pipeline(s.shade.lid);
        uniforms(UB_headlamp_view,view);
        for(const auto* tile:blocks::close()){
            const auto b=blocks::box(tile->index);
            if(std::max({b.x0-k.x,k.x-b.x1,b.y0-k.y,k.y-b.y1})>half+20)continue; // eaves and trees hang over
            bool bound=false;
            for(size_t i=0;i<tile->parts.size();++i){
                const auto& part=tile->parts[i];
                if(part.kind()==3 || part.kind()==4)continue; // light, and rooms behind the panes
                float far=0;
                const float eye[3]={p.x,p.y,p.z};
                for(int a=0;a<3;a++){const float off=eye[a]-std::clamp(eye[a],part.lo[a],part.hi[a]);far+=off*off;}
                const float reach=part.reach()*.8f*(part.thins()?s.grass:1.f);
                if((reach>0 && far>reach*reach) || part.lo[0]>k.x+half || part.hi[0]<k.x-half || part.lo[1]>k.y+half || part.hi[1]<k.y-half)continue;
                if(!bound){
                    bound=true;
                    sg_bindings bind{};
                    bind.vertex_buffers[0]=tile->verts;bind.index_buffer=tile->indices;
                    sg_apply_bindings(bind);
                }
                felled::spans(felled::gone,tile->index,i,part.first,part.count,[](uint32_t first,uint32_t count){sg_draw(int(first),int(count),1);});
            }
        }
        sg_end_pass();
    }
    static std::vector<vehicles::Car> own(1);
    own[0]=s.driver;
    const bool any=vehicles::inLamplight(above,s.driver.x,s.driver.y,s.driver.z,3,0) || !roads.people.empty() ||
        std::any_of(roads.visible.begin(),roads.visible.end(),[&](const auto& c){return vehicles::inLamplight(above,c.x,c.y,c.z,6,0);});
    if(any || !k.clear){
        k.clear=!any;
        pass.attachments.depth_stencil=k.target[1];
        pass.label="what moves in the rain";
        sg_begin_pass(pass);
        if(any){
            vehicles::cast(above,roads.visible);
            vehicles::cast(above,own);
            characters::cast(above);
        }
        sg_end_pass();
    }
    auto& u=s.storm;
    u.lid[0]=k.x-half;u.lid[1]=k.y-half;u.lid[2]=1/k.width;u.lid[3]=above.at[2];
    u.lidDeep[0]=k.deep;u.lidDeep[1]=s.level;
}

// Posts out of their blocks, their stumps, bits of cars.
void drawThings(const vertex_frame_t& cam,bool glass){
    if(felled::things().empty())return;
    const float sign=cam.camUp[3];
    bool worn=false;
    for(const auto& t:felled::things()){
        blocks::Surface box{};
        for(int a=0;a<3;a++){
            box.lo[a]=(&t.middle.x)[a]-t.radius;
            box.hi[a]=(&t.middle.x)[a]+t.radius;
        }
        if(!inView(cam,box))continue;
        thing_material_t u{};
        std::copy_n(cam.eyeTime,4,u.thingEye);
        u.flags[2]=sign;u.flags[3]=s.mirrorZ;
        float near[3];
        rays::nearest(t.home.x,t.home.y,t.home.z,near);
        std::copy_n(near,3,u.around2);u.around2[3]=t.lamp;
        std::copy_n(s.airGrid,3,u.thingGrid);u.thingGrid[3]=s.storm.impacts[2];
        std::copy_n(s.airSpan,4,u.thingSpan);
        const Lamp* close[4]={};
        auto far=[&](const Lamp& l){return space::len2(space::V3(l.x,l.y,l.z)-t.home);};
        for(const auto& l:s.lamps){
            if(dark::off(l.x,l.y,l.z))continue;
            const Lamp* next=&l;
            for(auto& slot:close){
                if(!slot || far(*next)<far(*slot))std::swap(slot,next);
                if(!next)break;
            }
        }
        for(int i=0;i<4;i++){
            if(close[i])std::memcpy(u.bulbs[i],close[i],16);
            else u.bulbs[i][2]=1e5f;
        }
        thing_pose_t pose{};
        std::copy_n(t.pose[0],4,pose.rowX);std::copy_n(t.pose[1],4,pose.rowY);std::copy_n(t.pose[2],4,pose.rowZ);
        sg_bindings bind{};
        bind.vertex_buffers[0]=t.verts;bind.index_buffer=t.indices;
        rays::bind(bind,vehicles::panoramas());
        bind.views[VIEW_airCells]=airView();
        bind.samplers[SMP_linearSampler]=s.clamp;
        bind.samplers[SMP_repeatSampler]=s.tiled;
        for(size_t i=0;i<t.count;i++){
            const auto& piece=t.pieces[i];
            const auto& paint=t.paints[piece.paint];
            if((paint.tint[3]==5)!=glass)continue;
            const auto color=felled::texture(paint.color),shape=felled::texture(paint.shape);
            if(!worn){
                worn=true;
                sg_apply_pipeline(glass?s.lying.glass:s.lying.solid);
                uniforms(UB_vertex_frame,cam);
                if(!glass)uniforms(UB_headlights,s.beams);
            }
            if(!glass){
                bind.views[VIEW_albedo]=color.id?color:s.sky.view;
                bind.views[VIEW_normals]=shape.id?shape:s.sky.view;
            }
            sg_apply_bindings(bind);
            uniforms(UB_thing_pose,pose);
            std::copy_n(paint.tint,4,u.tint);
            std::copy_n(paint.rough,4,u.roughness);
            std::copy_n(paint.more,4,u.more);
            u.flags[0]=color.id?1.f:0.f;u.flags[1]=shape.id?1.f:0.f;
            uniforms(UB_thing_material,u);
            sg_draw(int(piece.first),int(piece.count),1);
        }
    }
}
constexpr size_t markLimit=128;
void drawSpill(const vertex_frame_t& cam){
    const auto n=std::min(felled::marks().size(),markLimit);
    if(!n)return;
    sg_apply_pipeline(s.lying.spill);
    sg_bindings bind{};
    bind.vertex_buffers[0]=s.lying.marks;
    bind.views[VIEW_pictures]=felled::spill();
    bind.views[VIEW_airCells]=airView();
    rays::bind(bind,vehicles::panoramas());
    bind.samplers[SMP_linearSampler]=s.clamp;
    bind.samplers[SMP_repeatSampler]=s.tiled;
    sg_apply_bindings(bind);
    uniforms(UB_vertex_frame,cam);
    uniforms(UB_headlights,s.beams);
    spill_light_t u{};
    std::copy_n(cam.eyeTime,4,u.spillEye);
    std::copy_n(s.airGrid,3,u.spillGrid);u.spillGrid[3]=s.storm.impacts[2];
    std::copy_n(s.airSpan,4,u.spillSpan);
    uniforms(UB_spill_light,u);
    sg_draw(0,4,int(n));
}
// What fell and what flies, before the first pass.
void gather(const Drive& d){
    const auto& p=rooms::active()?d.camera:d.lens();
    felled::update(d.ground,{p.x,p.y,p.z});
    auto& l=s.lying;
    if(felled::things().empty() && felled::marks().empty() && s.air.clouds.empty())return;
    if(!l.solid.id){
        l.solid=s.pipeline(thing_shader_desc,Geometry::block,Depth::write,s.hdr,false,s.samples);
        l.glass=s.pipeline(shard_shader_desc,Geometry::block,Depth::read,s.hdr,true,s.samples);
        l.spill=s.pipeline(spill_shader_desc,Geometry::spray,Depth::read,s.hdr,true,s.samples);
        l.cloud=s.pipeline(cloud_shader_desc,Geometry::spray,Depth::read,s.hdr,true,s.samples);
        sg_buffer_desc buffer{};
        buffer.usage.write_transient=true;
        buffer.size=sizeof(felled::Mark)*markLimit;
        l.marks=sg_make_buffer(buffer);
        buffer.size=sizeof(Atmosphere::Cloud)*Atmosphere::cloudLimit;
        l.clouds=sg_make_buffer(buffer);
    }
    auto send=[](sg_buffer to,const void* from,size_t bytes){
        if(!bytes)return;
        sg_write_buffer_desc write{};
        write.src.data={from,bytes};write.dst.buffer=to;
        sg_write_buffer_transient(write);
    };
    send(l.marks,felled::marks().data(),std::min(felled::marks().size(),markLimit)*sizeof(felled::Mark));
    send(l.clouds,s.air.clouds.data(),s.air.clouds.size()*sizeof(Atmosphere::Cloud));
}
void drawTiles(const vertex_frame_t& cam,bool glass){
    const float sign=cam.camUp[3];
    sg_pipeline now{};
    auto wear=[&](sg_pipeline next){
        if(next.id==now.id)return;
        now=next;
        sg_apply_pipeline(now);
        uniforms(UB_vertex_frame,cam);
        uniforms(UB_headlights,s.beams);
        if(now.id==s.dark.city.id)uniforms(UB_dark_lamps,s.dark.light);
    };
    for(const auto* tile:blocks::visible()){
        if(glass && !tile->detailed)continue;
        sg_bindings bind{};
        bind.vertex_buffers[0]=tile->verts; bind.index_buffer=tile->indices;
        bind.views[VIEW_sheet]=tile->light;
        bind.views[VIEW_horizon]=s.sky.view;
        rays::bind(bind,vehicles::panoramas());
        bind.samplers[SMP_linearSampler]=s.clamp;
        bind.samplers[SMP_repeatSampler]=s.tiled;
        const bool unlit=!glass && inTheDark(*tile);
        if(unlit)darkness(bind);
        for(size_t i=0;i<tile->parts.size();++i){
            const auto& part=tile->parts[i];
            if(!tile->inSight(i))continue;
            if(part.kind()==2 || (part.kind()==5)!=glass)continue;
            if(!inView(cam,part))continue;
            // The mirror clips at its plane and leaves out what faces away.
            wear(glass?s.glass:unlit?s.dark.city:sign<0 || part.kind()==1 || underLobby(part)?s.cityCut:s.city);
            bind.views[VIEW_albedo]=part.color ? blocks::material(part.color):tile->light;
            bind.views[VIEW_normals]=part.shape ? blocks::material(part.shape):tile->light;
            bind.views[VIEW_way]=tile->way;
            bind.views[VIEW_age]=tile->age;
            sg_apply_bindings(bind);
            block_material_t u{};
            std::copy_n(cam.eyeTime,4,u.blockEye);
            std::copy_n(part.tint,4,u.tint);
            std::copy_n(part.rough,4,u.roughness);
            std::copy_n(part.info,4,u.info);
            u.flags[0]=float(part.color);u.flags[1]=float(part.shape);
            u.flags[2]=sign;u.flags[3]=s.mirrorZ;
            u.capture[0]=rays::first(tile->index);u.capture[1]=s.sky.coded?1.f:0.f;
            uniforms(UB_block_material,u);
            felled::spans(felled::gone,tile->detailed?tile->index:-1,i,part.first,part.count,[](uint32_t first,uint32_t count){sg_draw(int(first),int(count),1);});
        }
    }
}

// Everything that burns in the wet air: street lamps far down the road, the
// signals that face you, cars, tower lights and the lighthouse.
void kindle(const Drive& d,const Roads& roads,float time){
    const auto& p=rooms::active()?d.camera:d.lens();
    auto& list=s.burning;
    list.clear();
    auto add=[&](const float* at,float hot,float r,float g,float b,float halo){
        if(list.size()<State::flareLimit && r+g+b>1e-4f)list.push_back({at[0],at[1],at[2],hot,r,g,b,halo,0,0,0,0});
    };
    for(const auto& b:s.beacons){
        float to[3]={p.x-b.x,p.y-b.y,p.z-b.z},far=std::max(1.f,std::sqrt(to[0]*to[0]+to[1]*to[1]+to[2]*to[2]));
        float t=time/std::max(.1f,b.every)+b.phase;t-=std::floor(t);
        if(b.turns>.5f){
            // Two beams, back to back. It only blinds when one comes round to you.
            float a=t*6.2831853f,way[3]={std::sin(a),std::cos(a),-.012f};
            float hit=std::pow(std::abs(way[0]*to[0]+way[1]*to[1]+way[2]*to[2])/far,90.f),k=.5f+26*hit;
            add(&b.x,b.size,b.r*k,b.g*k,b.b*k,3+22*hit);
            for(float side:{1.f,-1.f}){
                float x=way[0]*side,y=way[1]*side,z=way[2];
                float cx=y*to[2]-z*to[1],cy=z*to[0]-x*to[2],cz=x*to[1]-y*to[0],l=std::sqrt(cx*cx+cy*cy+cz*cz);
                if(l<1 || list.size()>=State::flareLimit)continue;
                // Seen end on it would be a wall of light, so it thins out as it turns to you.
                float thin=std::clamp((l/far-.02f)/.28f,0.f,1.f);thin*=thin*(3-2*thin)*.028f;
                list.push_back({b.x,b.y,b.z,0,b.r*thin,b.g*thin,b.b*thin,11,x,y,z,170});
            }
        }else{
            auto ease=[](float a,float b,float x){x=std::clamp((x-a)/(b-a),0.f,1.f);return x*x*(3-2*x);};
            float on=ease(0,.12f,t)*(1-ease(.42f,.62f,t));
            if(on>.01f)add(&b.x,b.size,b.r*on,b.g*on,b.b*on,1.6f);
        }
    }
    auto from=[&](float x,float y){return (p.x-x)*(p.x-x)+(p.y-y)*(p.y-y);};
    const auto& blind=crash::scene.blindSignals;
    for(const auto& sig:roads.signals){
        if(!blind.empty() && std::count(blind.begin(),blind.end(),int(&sig-roads.signals.data())))continue;
        float d2=from(sig.x,sig.y);
        if(d2>170*170)continue;
        float facing=((p.x-sig.x)*sig.fx+(p.y-sig.y)*sig.fy)/std::max(.1f,std::sqrt(d2));
        if(facing<.05f)continue;
        int on=Roads::light(sig.node,sig.branch,time);
        static constexpr float tint[3][3]={{1,.05f,.02f},{1,.38f,.03f},{.05f,.9f,.45f}};
        const float* c=tint[on<1?0:on<2?1:2];
        float k=.55f*std::min(1.f,facing*2.5f),at[3]={sig.x+.05f*sig.fx,sig.y+.05f*sig.fy,sig.z+sig.step*on};
        add(at,.08f,c[0]*k,c[1]*k,c[2]*k,.75f);
    }
    auto lampsOf=[&](const vehicles::Car& c){
        float d2=from(c.x,c.y);
        if(d2>260*260)return;
        s.shining.clear();
        vehicles::flares(c,p.x,p.y,p.z,s.shining);
        for(const auto& l:s.shining)add(l.at,l.size,l.color[0],l.color[1],l.color[2],l.halo);
    };
    for(const auto& c:roads.visible)lampsOf(c);
    if(!d.inCabin())lampsOf(s.driver);
    for(const auto& l:s.lamps){
        if(from(l.x,l.y)>420*420 || dark::off(l.x,l.y,l.z))continue;
        bool tall=l.tall>.5f;
        add(&l.x,.05f,tall?1.3f:1.f,tall?.65f:.36f,tall?.221f:.085f,tall?1.7f:1.15f);
    }
    for(const auto& k:crash::scene.sparks)add(&k.at.x,k.size,k.color.x,k.color.y,k.color.z,.35f);
    vehicles::burning.clear();
    for(const auto& l:list)if(l.length==0)vehicles::burning.push_back({{l.x,l.y,l.z},l.hot,{l.r,l.g,l.b},l.halo});
    if(list.empty())return;
    sg_write_buffer_desc write{};
    write.src.data={list.data(),list.size()*sizeof(State::Flare)};
    write.dst.buffer=s.flares;
    sg_write_buffer_transient(write);
}
// What one mirror of the car sees.
// Of the rain in the air, and of the drops that land near you. Engine/Renderer.swift, Effort.
static int dropsWanted(){
    return performance::governor.mode>=0?performance::governor.effort().drops:s.mobile?11000:14000;
}
void drawWorld(const Drive& d,const Roads& roads,float time,const Target& target,bool mirrored,const Behind* rear=nullptr) {
    const auto& p=rear?rear->eye:(rooms::active()?d.camera:d.lens());
    target.begin();
    vertex_frame_t cam=rear?rear->cam:camera(p,time,target,mirrored);
    const auto eye=cam.eyeTime;
    const float sign=cam.camUp[3];
    if(d.driving) {
        const bool behind=d.view==0; // that eye has a way of its own
        cam.motion[1]=behind?s.air.velocity[0]:d.car.vx;cam.motion[2]=behind?s.air.velocity[1]:d.car.vy;
        cam.motion[3]=float(d.view);
    }else{
        cam.motion[1]=s.air.velocity[0];cam.motion[2]=s.air.velocity[1];
    }
    blocks::Surface hero{};
    hero.lo[0]=-58;hero.lo[1]=-6;hero.lo[2]=0;
    hero.hi[0]=58;hero.hi[1]=45;hero.hi[2]=30;
    bool theatre=inView(cam,hero);
    // From indoors the street is what both ends of the doorway see. In the car,
    // what the headlamps reach counts too.
    if(rooms::active() && p.y>0)blocks::look(-2.4f,-.5f,2.4f,-.5f);
    else if(d.driving)blocks::look(p.x,p.y,d.car.x,d.car.y);
    else blocks::look(p.x,p.y,p.x,p.y);
    bool dimmed=false;
    auto drawPart=[&](const Part& part,sg_view sheet,float type,float power){
        auto bind=s.mesh.binding();
        bind.views[VIEW_sheet]=sheet;
        rays::bind(bind,vehicles::panoramas());
        bind.samplers[SMP_linearSampler]=s.clamp;
        if(dimmed)darkness(bind);
        sg_apply_bindings(bind);
        uniforms(UB_material,material_t{{p.x,p.y,p.z,time},{type,power,sign,s.mirrorZ}});
        sg_draw(int(part.start),int(part.count),1);
    };
    if(theatre){
    dimmed=s.dark.on && dark::reaches(-34,-12,35,21);
    sg_apply_pipeline(dimmed?s.dark.walls:s.solids);
    uniforms(UB_headlights,s.beams);
    uniforms(UB_vertex_frame,cam);
    if(dimmed)uniforms(UB_dark_lamps,s.dark.light);
    for(size_t i=0;i<s.mesh.parts.size();++i){
        const auto& part=s.mesh.parts[i];
        if(s.plates[i].view.id) drawPart(part,s.plates[i].view,s.plates[i].coded?-1:0,0);
        if(!std::strcmp(part.name,"trim")) drawPart(part,s.sky.view,1,6);
        if(!std::strcmp(part.name,"name")) drawPart(part,s.sky.view,1,9);
        if(!std::strcmp(part.name,"bulb")) drawPart(part,s.sky.view,2,0);
    }
    dimmed=false;
    }
    drawTiles(cam,false);
    drawThings(cam,false);
    if(!mirrored) {
        sg_apply_pipeline(s.sea);
        auto b=s.mesh.binding();
        b.views[VIEW_mirrored]=s.reflection.color.view;
        b.views[VIEW_broadLights]=s.softReflection.color.view;
        b.views[VIEW_windField]=s.wind.view;
        b.views[VIEW_horizon]=s.sky.view;
        b.samplers[SMP_linearSampler]=s.clamp; b.samplers[SMP_repeatSampler]=s.tiled;
        sg_apply_bindings(b);
        uniforms(UB_vertex_frame,cam);
        road_frame_t frame{{p.x,p.y,p.z,time},
            {cam.camRight[0],cam.camRight[1],0,cam.camRight[3]},
            {-cam.camRight[1],cam.camRight[0],0,cam.camFront[3]},
            {cam.extent[2],cam.extent[3],s.orientation,1-s.level},{rear?1.f:0.f,0,s.sky.coded?1.f:0.f,0},
            {},{0,s.mirrorZ,s.ultra&&!rear?1.f:0.f,rear?0.f:s.storm.impacts[1]},{},{}};
        std::memcpy(frame.roadLamps,s.storm.passing,sizeof frame.roadLamps);
        std::memcpy(frame.roadAxes,s.storm.axes,sizeof frame.roadAxes);
        std::copy_n(s.air.gust,4,frame.roadWind);
        uniforms(UB_road_frame,frame);
        for(const auto& part:s.mesh.parts) if(!std::strcmp(part.name,"ground"))sg_draw(int(part.start),int(part.count),1);
        b.views[VIEW_water]=s.ground[1].view;
        b.views[VIEW_waves]=s.waves.color.view;
        b.views[VIEW_pond]=pond::view();
        b.views[VIEW_terrain]=s.weather.view;
        rays::bind(b,vehicles::panoramas());
        sg_pipeline now{};
        const auto pave=[&](sg_pipeline next){
            if(now.id==next.id)return;
            now=next;
            sg_apply_pipeline(now);
            uniforms(UB_vertex_frame,cam);
            uniforms(UB_headlights,s.beams);
            if(now.id==s.dark.road.id)uniforms(UB_dark_lamps,s.dark.light);
        };
        for(const auto* tile:blocks::visible()) if(tile->detailed){
            b.vertex_buffers[0]=tile->verts;b.index_buffer=tile->indices;
            b.views[VIEW_sheet]=tile->light;
            b.views[VIEW_way]=tile->way;
            frame.calm[1]=rays::first(tile->index);
            const bool hurt=inTheDark(*tile) || awash(*tile);
            if(hurt)darkness(b);
            else{b.views[VIEW_airCells]={};b.views[VIEW_unlit]={};b.samplers[SMP_unlitSampler]={};}
            for(size_t i=0;i<tile->parts.size();++i)if(const auto& part=tile->parts[i];part.kind()==2 && tile->inSight(i) && inView(cam,part)){
                pave(hurt?s.dark.road:underLobby(part)?s.pavingCut:s.paving);
                frame.pavement[0]=part.info[1];
                bool setts=part.info[1]==3;
                int stone=part.info[1]==4 ? 4:2;
                b.views[VIEW_tarColor]=setts && part.color ? blocks::material(part.color):s.ground[stone].view;
                b.views[VIEW_tarShape]=setts && part.shape ? blocks::material(part.shape):s.ground[stone+1].view;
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
    if(rear)c=rear->sky;
    c.skyEye[3]=s.sky.coded?1.f:0.f;
    uniforms(UB_sky_camera,c);
    sg_draw(0,3,1);
    if(!mirrored) {
        drawSpill(cam);
        drawTiles(cam,true);
        drawThings(cam,true);
        sg_apply_pipeline(s.panes);
        uniforms(UB_headlights,s.beams);
        uniforms(UB_vertex_frame,cam);
        if(theatre)for(const auto& part:s.mesh.parts) if(!std::strcmp(part.name,"pane"))drawPart(part,s.sky.view,s.sky.coded?4:3,0);
    }
    if((!rear && rooms::active()) || (theatre && seesDoors(cam))){
        float aspect=float(target.w)/target.h;
        if(mirrored)rooms::mirror(p,time,aspect,s.mirrorZ);
        else{
            const rooms::Sight other{cam.eyeTime,cam.camRight,cam.camFront,cam.camUp};
            rooms::draw(p,time,aspect,!rear && s.mirrorZ==.16f?s.reflection.color.view:sg_view{},rear?&other:nullptr,rear?0:target.h);
        }
    }
    characters::draw(eye,cam.camRight,cam.camFront,cam.camUp,s.mirrorZ,rear!=nullptr);
    vehicles::draw(eye,cam.camRight,cam.camFront,cam.camUp,s.driver,roads.visible,s.mirrorZ,mirrored||rear ? sg_view{}:s.glow[0].color.view,rear!=nullptr,s.ultra,s.glow[5].color.view);
    if(!s.burning.empty()){
        sg_apply_pipeline(s.flare);
        sg_bindings lamps{};
        lamps.vertex_buffers[0]=s.flares;
        sg_apply_bindings(lamps);
        uniforms(UB_vertex_frame,cam);
        sg_draw(0,4,int(s.burning.size()));
    }
    if(!mirrored && !rear){
        sg_apply_pipeline(s.rain);
        sg_bindings rain{};
        rain.views[VIEW_rainMap]=s.weather.view;
        rain.views[VIEW_steamNoise]=s.wind.view;
        rain.views[VIEW_sheets]=s.wind.view;
        rain.views[VIEW_airSheet]=airView();
        rain.views[VIEW_lidStill]=s.cover.view[0];
        rain.views[VIEW_lidMoving]=s.cover.view[1];
        rain.samplers[SMP_lidExact]=s.cover.exact;
        rain.samplers[SMP_rainSample]=s.smooth;
        rain.samplers[SMP_airRepeat]=s.tiled;
        rain.samplers[SMP_cloudRepeat]=s.tiled;
        sg_apply_bindings(rain);
        uniforms(UB_storm,s.storm);
        uniforms(UB_vertex_frame,cam);
        sg_draw(0,4,225+dropsWanted());
        if(const int flying=int(s.air.hits.size())-s.air.rings;flying>0){
            sg_apply_pipeline(s.splash);
            rain.views[VIEW_sheets]={};
            rain.views[VIEW_reflectedLight]=s.pastReflection.color.view;
            rain.vertex_buffers[0]=s.hits;
            rain.vertex_buffer_offsets[0]=s.air.rings*int(sizeof(Atmosphere::Hit));
            sg_apply_bindings(rain);
            uniforms(UB_storm,s.storm);
            uniforms(UB_vertex_frame,cam);
            sg_draw(0,4,flying);
            rain.vertex_buffer_offsets[0]=0;
        }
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
        if(!s.air.clouds.empty()){
            sg_apply_pipeline(s.lying.cloud);
            sg_bindings cloud{};
            cloud.vertex_buffers[0]=s.lying.clouds;
            cloud.views[VIEW_rainMap]=s.weather.view;
            cloud.views[VIEW_steamNoise]=s.wind.view;
            cloud.views[VIEW_airSheet]=airView();
            cloud.samplers[SMP_rainSample]=s.smooth;
            cloud.samplers[SMP_cloudRepeat]=s.tiled;
            sg_apply_bindings(cloud);
            uniforms(UB_storm,s.storm);
            uniforms(UB_vertex_frame,cam);
            uniforms(UB_cloud_clock,cloud_clock_t{{time,0,0,0}});
            sg_draw(0,4,int(s.air.clouds.size()));
        }
    }
    sg_end_pass();
}

// The street from where the eye would be if it stood behind the glass, with the
// glass itself as the frame: x and y run from one edge of it to the other, and
// nothing nearer than the glass is drawn.
Behind behind(const vehicles::Looking& g,int glass,const Walk& p,float time){
    using space::V3;
    const auto vec=[](const float* a){return V3{a[0],a[1],a[2]};};
    const V3 eye{p.x,p.y,p.z},middle=vec(g.center),n=space::unit(vec(g.out)),x=space::unit(vec(g.right));
    V3 up=space::cross(n,x);
    if(space::dot(up,vec(g.up))<0)up=up*-1;
    // The passenger's one is bowed, so it takes in more.
    const float wide=glass==2?1.9f:glass==1?1.25f:1,hx=space::len(vec(g.right))*wide,hy=space::len(vec(g.up))*wide;
    const V3 back=eye-n*(2*space::dot(eye-middle,n)),to=middle-back;
    const float far=space::dot(to,n),ox=space::dot(to,x)/far,oy=space::dot(to,up)/far;
    const float k=.045f/(1.02f*far),sx=far/hx,sy=far/hy,w=float(State::Mirrors::w),h=float(State::Mirrors::h);
    const V3 a=x-n*ox,b=up-n*oy,ahead=n+x*ox+up*oy;
    Behind out;
    out.eye.x=back.x;out.eye.y=back.y;out.eye.z=back.z;
    out.cam={{back.x,back.y,back.z,time},{a.x,a.y,a.z,sx*k},{n.x*k,n.y*k,n.z*k,sy*k},{b.x,b.y,b.z,1},
             {w,h,1/w,1/h},{s.mirrorZ,0,0,0}};
    out.sky={{back.x,back.y,back.z,time},{x.x,x.y,x.z,sx},{ahead.x,ahead.y,ahead.z,sy},{up.x,up.y,up.z,1}};
    return out;
}
// Brings one of the mirrors that can be seen up to date, every second picture.
// Which glasses are drawn for this picture. Sam has to know before he is dressed.
void glimpses(const Drive& d,float time){
    auto& g=s.glasses;
    g.due=0;
    if(!d.inCabin()){g.seen=false;return;}
    const auto& p=d.lens();
    const auto main=camera(p,time,s.scene,false);
    const bool first=!g.seen;       // all of them, or the last street would still be in them
    g.seen=true;
    if(!first && ++g.turn%2)return;
    for(int step=1,from=g.next;step<=3;step++){
        const int i=(from+step)%3;
        const auto glass=vehicles::looking(s.driver,i);
        const auto shown=[&](float side){
            float q[3];
            for(int j=0;j<3;j++)q[j]=glass.center[j]+glass.right[j]*side-main.eyeTime[j];
            const auto along=[&](const float* a){return q[0]*a[0]+q[1]*a[1]+q[2]*a[2];};
            const float z=along(main.camFront);
            return z>0 && std::abs(along(main.camRight))*main.camRight[3]<z*1.05f && std::abs(along(main.camUp))*main.camFront[3]<z*1.05f;
        };
        float before=0;
        for(int j=0;j<3;j++)before+=(main.eyeTime[j]-glass.center[j])*glass.out[j];
        if(before<=.05f || !(first || shown(0) || shown(1) || shown(-1)))continue;
        g.next=i;
        g.behind[g.due]=behind(glass,i,p,time);
        g.which[g.due++]=i;
        if(!first)break;
    }
}
void mirrors(const Drive& d,const Roads& roads,float time){
    auto& g=s.glasses;
    if(!g.seen){vehicles::rearView({});return;}
    for(int k=0;k<g.due;k++){
        drawWorld(d,roads,time,g.rear,false,&g.behind[k]);
        sg_pass pass{};
        pass.attachments.colors[0]=g.slices[g.which[k]];
        pass.action.colors[0].load_action=SG_LOADACTION_DONTCARE;
        sg_begin_pass(pass);
        sg_apply_pipeline(g.shrink);
        sg_bindings bind{};
        bind.views[VIEW_sheet]=g.rear.color.view;
        bind.samplers[SMP_linearSampler]=s.smooth;
        sg_apply_bindings(bind);
        for(int level=0,x=0,y=0;level<6;level++){
            const int w=g.w>>level,h=g.h>>level;
            sg_apply_viewport(x,y,w,h,s.orientation>0);
            uniforms(UB_mirror_step,mirror_step_t{{1.f/g.w,1.f/g.h,-s.orientation,float(level?1<<(level-1):0)}});
            sg_draw(0,3,1);
            if(level==0)x=w;
            else if(level==1)y=h;
            else x+=w;
        }
        sg_end_pass();
    }
    vehicles::rearView(g.view);
}
} // namespace

void configure(sg_desc& desc){
    desc.buffer_pool_size=768;
    desc.image_pool_size=1152;
    desc.view_pool_size=1536;
    desc.shader_pool_size=112;
    desc.pipeline_pool_size=144;
    desc.uniform_buffer_size=12*1024*1024;
}
void setUltra(bool enabled){s.ultra=enabled;}
bool isUltra(){return s.ultra;}
void load(sg_pixel_format outputFormat, bool mobile, int part) {
    if(part<=0)setup(outputFormat,mobile);
    if((part<0 || part==1) && !rooms::load(s.hdr,s.samples,mobile))throw std::runtime_error("Could not open the Marlow");
    if(part<0 || part==2)characters::load(s.hdr,s.samples,mobile,[](sg_bindings& b){rays::bind(b,vehicles::panoramas());});
    if(part<0 || part==3)blocks::load(mobile);
}

// How many of the other cars may be bent at one time, by the memory there is.
// Engine/Means.swift: a bent one costs about 4.5 MB.
static int wrecksHeld(){
#if defined(__APPLE__) && TARGET_OS_IPHONE && !TARGET_OS_SIMULATOR
    const auto left=os_proc_available_memory();
    if(left<350000000u+12000000u)return 0;
    const auto size=means::size(true);
    return size==means::large?4:size==means::middle?2:1;
#else
    return s.mobile?2:4;
#endif
}
static void renderScene(const Drive& d,const Roads& roads,int width,int height,float time,bool wait){
    const auto& p=rooms::active()?d.camera:d.lens();
    const auto& car=d.car;
    s.resize(width,height);
    s.driver=vehicles::player(d,time);
    // On a phone the governor says when faces must go lighter, as in the native app.
    bool faces=performance::governor.mode>=0 ? !performance::governor.lighter:s.ultra;
    characters::quality(faces,s.scene.h);
    crash::wrecks=std::min(performance::governor.mode>=0?performance::governor.effort().wrecks:4,wrecksHeld());
    s.grass=performance::governor.mode>=0?performance::governor.effort().grass:1.f;
    float pavement=d.ground.rise(p.x,p.y);
    float approach=std::clamp((p.y+4.f)/2.5f,0.f,1.f)*std::clamp((7.f-std::abs(p.x))/3.f,0.f,1.f);
    if(rooms::active())approach=1;
    else if(p.y>1.f)approach=0;
    s.mirrorZ=approach==1?.16f:pavement+(.16f-pavement)*approach;
    // The hill has no level water worth drawing the city twice for. There the
    // road shows what the nearest captures saw.
    s.level=rooms::active()?1.f:std::clamp(5.5f-p.z,0.f,1.f)*std::clamp((252-p.y)*.1f,0.f,1.f);
    auto mainView=camera(p,time,s.scene,false);
    const auto left=vehicles::beams(s.driver);
    glimpses(d,time);
    characters::SceneView seen{mainView.camRight,mainView.camFront,mainView.camUp,
                               s.mirrorZ,s.driver.dome,s.driver.door,rooms::active(),&left,s.driver.lights};
    for(;seen.glasses<s.glasses.due;seen.glasses++){
        const auto& cam=s.glasses.behind[seen.glasses].cam;
        seen.mirrors[seen.glasses]={cam.eyeTime,cam.camRight,cam.camFront,cam.camUp};
    }
    characters::update(d,roads,time,seen);
    const float aspect=float(s.scene.w)/s.scene.h;
    if(rooms::active())rooms::prepare(p,time,aspect);
    // Keep nearby blocks resident and complete pending uploads even when
    // the player starts from a checkpoint facing away from the street.
    blocks::stream(d,wait,rooms::inside() && p.z>=4.f);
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
        rooms::draw(p,time,aspect,floor,nullptr,s.scene.h);
        characters::draw(cam.eyeTime,cam.camRight,cam.camFront,cam.camUp);
        sg_end_pass();
    }else{
    float sx=std::sin(car.yaw),sy=std::cos(car.yaw);
    s.beams={{left.at[0],left.at[1],left.at[2],s.driver.lights},
             {left.way[0],left.way[1],left.way[2],s.ultra?1.f:0.f},{left.left,left.right,0,0}};
    dim(d,pavement);
    auto& u=s.storm;
    u={};
    u.car[0]=car.x; u.car[1]=car.y; u.car[2]=car.z; u.car[3]=std::abs(car.speed);
    u.impacts[0]=prefs::on(PrefSteady);
    u.impacts[2]=pavement;
    std::copy_n(s.airGrid,4,u.airGrid);
    std::copy_n(s.airSpan,4,u.airSpan);
    u.axle[0]=sx;u.axle[1]=sy;u.axle[2]=s.orientation;u.axle[3]=s.driver.lights*(left.left+left.right)*.5f;
    auto lamps=s.lamps;
    if(s.dark.on)lamps.erase(std::remove_if(lamps.begin(),lamps.end(),[](const auto& l){return dark::off(l.x,l.y,l.z);}),lamps.end());
    auto closer=[&](const auto& a,const auto& b){
        auto dist=[&](const auto& v){return (v.x-p.x)*(v.x-p.x)+(v.y-p.y)*(v.y-p.y);};
        return dist(a)<dist(b);
    };
    auto n=std::min(size_t(16),lamps.size());
    std::partial_sort(lamps.begin(),lamps.begin()+n,lamps.end(),closer);
    for(size_t i=0;i<n;i++)std::memcpy(u.lamps[i],&lamps[i],16);
    u.impacts[3]=float(n);
    kindle(d,roads,time);
    // Route order has no relation to distance. The nearest two cars
    // illuminate the air and the road.
    std::array<const vehicles::Car*,2> nearCars{};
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
    const auto lens=camera(p,time,s.scene,false);
    s.air.update(d,roads,time,s.lastX,s.lastY,s.lastStep,s.ultra,{lens.eyeTime,lens.camRight,lens.camFront,lens.camUp},dropsWanted());
    std::copy_n(s.air.gust,4,u.gust);
    if(!s.air.instances.empty()){
        sg_write_buffer_desc write{};
        write.src.data={s.air.instances.data(),s.air.instances.size()*sizeof(Atmosphere::Instance)};
        write.dst.buffer=s.instances;
        sg_write_buffer_transient(write);
    }
    if(!s.air.hits.empty()){
        sg_write_buffer_desc write{};
        write.src.data={s.air.hits.data(),s.air.hits.size()*sizeof(Atmosphere::Hit)};
        write.dst.buffer=s.hits;
        sg_write_buffer_transient(write);
    }
    gather(d);
    float rain=s.air.rainAt(car.x+sx*.85f,car.y+sy*.85f);
    glass::update(d,s.driver,time,rain,s.air.gust[2],s.air.gust[3]);
    vehicles::fold();
    cast(d,roads);
    cover(roads,p,time);
    pond::update(d,roads,time,s.ground[1].view,s.weather.view,s.lastX,s.lastY,s.lastStep);
    s.waves.begin();
    if(s.air.rings>0){
        sg_apply_pipeline(s.ripple);
        sg_bindings hits{};
        hits.vertex_buffers[0]=s.hits;
        sg_apply_bindings(hits);
        auto waveCamera=lens;
        waveCamera.motion[3]=s.orientation;
        uniforms(UB_vertex_frame,waveCamera);
        sg_draw(0,4,s.air.rings);
    }
    sg_end_pass();
    if(s.level>0){
    drawWorld(d,roads,time,s.reflection,true);
    // The softer copies: a third by itself, then that beside its own third.
    auto shrink=[&](const Target& from,float reach){
        sg_apply_pipeline(s.blur);
        sg_bindings soft{};
        soft.views[VIEW_sheet]=from.color.view;
        soft.samplers[SMP_linearSampler]=s.smooth;
        sg_apply_bindings(soft);
        uniforms(UB_blur_frame,blur_frame_t{{reach/from.w,reach/from.h,-s.orientation,0}});
        sg_draw(0,3,1);
    };
    s.smaller.begin();
    shrink(s.reflection,1.35f);
    sg_end_pass();
    std::swap(s.softReflection,s.pastReflection);
    s.softReflection.begin();
    sg_apply_viewport(0,0,s.smaller.w,s.smaller.h,s.orientation>0);
    shrink(s.smaller,.35f);
    sg_apply_viewport(s.smaller.w,0,s.smaller.w/3,s.smaller.h/3,s.orientation>0);
    shrink(s.smaller,1.35f);
    sg_end_pass();
    }
    mirrors(d,roads,time);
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
    const bool larger=s.large.color.view.id;
    if(larger)s.large.graded.begin();
    else sg_begin_pass(output);
    sg_apply_pipeline(s.grade);
    sg_bindings b{};
    b.views[VIEW_sheet]=s.scene.color.view;
    b.views[VIEW_glow1]=s.glow[0].color.view;
    b.views[VIEW_response]=s.film.view;
    b.samplers[SMP_linearSampler]=s.smooth;
    sg_apply_bindings(b);
    auto phone=characters::glass(float(width)/height);
    lens_frame_t lens{{time,-s.orientation,float(width),float(height)},
             {p.stickActive && !larger ? p.stickX:-1.f,p.stickY,p.knobX,p.knobY},{phone.x,phone.y,phone.w,phone.h},{prefs::get(PrefBrightness),paused?1.f:0.f,s.mobile?1.f:0.f,0},{}};
    for(int i=0;i<9;i++)lens.stock[i/3][i%3]=rooms::response()[i];
    uniforms(UB_lens_frame,lens);
    sg_draw(0,3,1);
    if(larger){ // the thumb's ring and the overlay stay as fine as the screen
        sg_end_pass();
        enlarge::draw(s.large.graded.color.image,s.large.color.image);
        sg_begin_pass(output);
        sg_apply_pipeline(s.put);
        b={};
        b.views[VIEW_sheet]=s.large.color.view;
        b.samplers[SMP_linearSampler]=s.smooth;
        sg_apply_bindings(b);
        enlarged_frame_t put{{-s.orientation,float(width),float(height),0},{p.stickActive ? p.stickX:-1.f,p.stickY,p.knobX,p.knobY}};
        uniforms(UB_enlarged_frame,put);
        sg_draw(0,3,1);
    }
    if(overlay)overlay();
    sg_end_pass();
    if(!larger)enlarge::draw({},{});
}
int renderWidth() { return s.scene.w; }
void release() {
    vehicles::rearView({});
    s.scene.clear(); s.reflection.clear(); s.waves.clear(); s.large.clear();
    if(s.glasses.sheet.id){
        s.glasses.rear.clear();sg_destroy_view(s.glasses.view);
        for(auto v:s.glasses.slices)sg_destroy_view(v);
        sg_destroy_image(s.glasses.sheet);
    }
    s.smaller.clear();s.softReflection.clear();s.pastReflection.clear();s.wind.clear();s.airLight.clear();
    sg_destroy_buffer(s.instances);sg_destroy_buffer(s.flares);sg_destroy_buffer(s.hits);
    for(int i=0;i<2;i++){sg_destroy_view(s.cover.view[i]);sg_destroy_view(s.cover.target[i]);sg_destroy_image(s.cover.image[i]);}
    sg_destroy_sampler(s.cover.exact);
    s.airLeft.clear();
    if(s.lying.solid.id){sg_destroy_buffer(s.lying.marks);sg_destroy_buffer(s.lying.clouds);}
    if(s.dark.image.id){
        sg_destroy_view(s.dark.view);sg_destroy_view(s.dark.target);sg_destroy_image(s.dark.image);
        sg_destroy_sampler(s.dark.compare);
    }
    if(s.shade.image.id){sg_destroy_view(s.shade.view);sg_destroy_view(s.shade.target);sg_destroy_image(s.shade.image);}
    felled::release();dark::release();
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
