#include "rays.hpp"
#include "assets.hpp"
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <stdexcept>
#include <vector>

namespace rays {
namespace {
struct Map {
    sg_image image{};
    sg_view view{};
    void create(int w,int h,const uint8_t* data,const char* label) {
        sg_image_desc d{};
        d.width=w; d.height=h; d.pixel_format=SG_PIXELFORMAT_RGBA16F;
        d.label=label;
        d.data={data,size_t(w)*h*8};
        image=sg_make_image(d);
        sg_view_desc v{};
        v.texture.image=image;
        view=sg_make_view(v);
        if(sg_query_view_state(view)!=SG_RESOURCESTATE_VALID)
            throw std::runtime_error("Cannot upload local ray field");
    }
    void destroy() {
        if(view.id)sg_destroy_view(view);
        if(image.id)sg_destroy_image(image);
        image={};view={};
    }
};
Map scene;
sg_sampler linear{},compare{};
sg_image nothing{};      // stands in for the headlamps' picture while they are off
sg_view unshaded{},beam{};
int layers=0;
float starts[176]{},centres[176][3]{};
sg_view checked{};
} // namespace

void load(){
    constexpr int w=704,h=520;
    const auto data=readAsset("rays.bin");
    uint32_t header[3]{};
    if(data.size()>=16)std::memcpy(header,data.data()+4,sizeof header);
    if(header[0]!=w || header[1]!=h || header[2]<2 || header[2]>w ||
       data.size()!=16+8*w*(h*5+1) || std::memcmp(data.data(),"RAY1",4))
        throw std::runtime_error("Invalid ray field. Run tools/cook_rays.py");
    layers=int(header[2]);
    // Half floats. These are small whole numbers, so the exponent is all there is to undo.
    const auto* row=data.data()+16+8*w*(h*5);
    auto half=[&](int column,int part){
        uint16_t v;
        std::memcpy(&v,row+column*8+part*2,2);
        float size=std::ldexp(1.f+(v&1023)/1024.f,((v>>10)&31)-15);
        return v&0x7fff ? (v&0x8000?-size:size):0.f;
    };
    if(layers>176 || half(352,0)<=half(176,0))throw std::runtime_error("Old ray field. Run tools/cook_rays.py");
    for(int i=0;i<176;++i)starts[i]=half(528+i,0);
    for(int i=0;i<layers;++i)for(int k=0;k<3;++k)centres[i][k]=half(i,k);
    // The table of probe pairs and centres goes under the field, two of its rows in one.
    static_assert((h+1)%2==1);
    std::vector<uint8_t> sheet(data.begin()+16,data.end());
    sheet.resize(size_t(8)*w*2*(h*2+h/2+1));
    scene.create(w*2,h*2+h/2+1,sheet.data(),"facade distance and height");
    sg_sampler_desc d{};
    d.min_filter=d.mag_filter=d.mipmap_filter=SG_FILTER_LINEAR;
    d.wrap_u=SG_WRAP_REPEAT;
    d.wrap_v=d.wrap_w=SG_WRAP_CLAMP_TO_EDGE;
    linear=sg_make_sampler(d);
    d={};
    d.min_filter=d.mag_filter=SG_FILTER_LINEAR;d.compare=SG_COMPAREFUNC_LESS_EQUAL;
    d.wrap_u=d.wrap_v=d.wrap_w=SG_WRAP_CLAMP_TO_EDGE;
    compare=sg_make_sampler(d);
    sg_image_desc one{};
    one.width=one.height=4;one.pixel_format=SG_PIXELFORMAT_DEPTH;one.usage.depth_stencil_attachment=true;
    one.label="nothing in the way of the headlamps";
    nothing=sg_make_image(one);
    sg_view_desc v{};v.texture.image=nothing;
    unshaded=sg_make_view(v);
    if(sg_query_view_state(unshaded)!=SG_RESOURCESTATE_VALID)throw std::runtime_error("Cannot sample depth");
}
void headlamps(sg_view depth){beam=depth;}

float first(int block){return block>=0 && block<176 ? starts[block]:0.f;}

void nearest(float x,float y,float z,float (&out)[3]){
    float d[3]={1e6f,1e6f,1e6f};
    int at[3]={};
    for(int i=0;i<layers;++i){
        const float* c=centres[i];
        const float r=std::sqrt((c[0]-x)*(c[0]-x)+(c[1]-y)*(c[1]-y)+(c[2]-z)*(c[2]-z));
        for(int k=0;k<3;++k)if(r<d[k]){
            for(int j=2;j>k;--j){d[j]=d[j-1];at[j]=at[j-1];}
            d[k]=r;at[k]=i;break;
        }
    }
    // Where the third takes over from the second it counts for nothing, so nothing jumps.
    const float a=std::max(.001f,d[2]-d[0]),b=std::max(0.f,d[2]-d[1]);
    out[0]=float(at[0]);out[1]=float(at[1]);out[2]=b/(a+b);
}

void bind(sg_bindings& b,sg_view panoramas) {
    if(!checked.id || checked.id!=panoramas.id) {
        auto d=sg_query_image_desc(sg_query_view_image(panoramas));
        if(d.type!=SG_IMAGETYPE_ARRAY || d.num_slices!=layers)
            throw std::runtime_error("Panoramas do not match ray grid. Rebuild the city pack");
        checked=panoramas;
    }
    // Slot numbers correspond to local_rays.glsl and headlamps.glsl, shared by the street passes.
    b.views[14]=scene.view;
    b.views[15]=beam.id?beam:unshaded;
    b.views[16]=panoramas;
    b.samplers[4]=linear;
    b.samplers[7]=compare;
}

void release(){
    checked={};
    layers=0;
    scene.destroy();
    if(linear.id){sg_destroy_sampler(linear);sg_destroy_sampler(compare);}
    if(unshaded.id){sg_destroy_view(unshaded);sg_destroy_image(nothing);}
    linear={};compare={};nothing={};unshaded={};beam={};
}
} // namespace rays
