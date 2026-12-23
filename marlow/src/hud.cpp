#include "hud.hpp"
#include "assets.hpp"
#include "hud.glsl.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <stdexcept>

namespace hud {
namespace {
using P=MapPoint;
using Color=uint32_t;
constexpr Color ivory=0xffedf2f7, gold=0xff78beff, dim=0xffabc0c9;
constexpr float pi=3.14159265f;
struct Vertex {float x,y,u,v; Color c;};
std::vector<Vertex> mesh;
sg_pipeline pipe{};
sg_shader shader{};
sg_view view{};
sg_sampler sampler{};
sg_image atlas{}, maps[2]{};
sg_view charts[2]{};
sg_sampler chartSampler{};
float panX=0,panY=0,zoom=1;
float chartTop=0,chartBottom=0;
struct Contact { uintptr_t id; P p,start; };
std::vector<Contact> contacts;
bool dragged=false;
sg_buffer buffer{};
float widths[96],width=1280,height=800,mapScale=1,centerY=400,miniX=94,miniY=94,radius=64;
std::string message;
float until=-1;
bool small=false,nativeControls=false;
struct Hit {float x,y,r;MarlowAction action;};
std::vector<Hit> controls;

Vertex vertex(P a,Color c,float u=.9965f,float v=.992f){
    return {a.x*2/width-1,1-a.y*2/height,u,v,c};
}
void quad(Vertex a,Vertex b,Vertex c,Vertex d){
    mesh.insert(mesh.end(),{a,b,c,c,d,a});
}
void rect(float x,float y,float w,float h,Color c){
    quad(vertex({x,y},c),vertex({x+w,y},c),vertex({x+w,y+h},c),vertex({x,y+h},c));
}
void disk(float x,float y,float r,Color c,int steps=40){
    for(int i=0;i<steps;i++){
        float a=2*pi*i/steps,b=2*pi*(i+1)/steps;
        mesh.insert(mesh.end(),{vertex({x,y},c),vertex({x+r*std::cos(a),y+r*std::sin(a)},c),
                     vertex({x+r*std::cos(b),y+r*std::sin(b)},c)});
    }
}
constexpr Color rgba(uint32_t c){
    return (c>>24)|((c>>8)&0xff00u)|((c<<8)&0xff0000u)|(c<<24);
}
void capsule(float x,float y,float width,float radius,Color c){
    float span=std::max(0.f,width*.5f-radius);
    rect(x-span,y-radius,2*span,2*radius,c);
    for(float side:{-1.f,1.f}){
        float cx=x+side*span;
        auto point=[&](int i){
            float a=(i/28.f-.5f)*pi;
            return vertex({cx+side*radius*std::cos(a),y+radius*std::sin(a)},c);
        };
        for(int i=0;i<28;i++)mesh.insert(mesh.end(),{vertex({cx,y},c),point(i),point(i+1)});
    }
}
void line(P a,P b,float w,Color c){
    float k=w*.5f/std::max(.001f,std::hypot(b.x-a.x,b.y-a.y));
    P n{(a.y-b.y)*k,(b.x-a.x)*k};
    quad(vertex({a.x+n.x,a.y+n.y},c),vertex({a.x-n.x,a.y-n.y},c),
         vertex({b.x-n.x,b.y-n.y},c),vertex({b.x+n.x,b.y+n.y},c));
}

float measure(const std::string& t,float size){
    float x=0;
    for(unsigned char c:t)if(c>=32 && c<128)x+=size*widths[c-32]/40;
    return x;
}
void text(float x,float y,const std::string& t,float size,Color color,bool middle=false){
    if(middle)x-=measure(t,size)/2;
    float k=size/40.f;
    for(unsigned char ch:t)if(ch>=32 && ch<128){
        int i=ch-32;
        float u=(i%16)*64.f,v=(i/16)*64.f;
        auto at=[&](float a,float b){
            return vertex({x+(a-6)*k,y+(b-32)*k},color,(u+a)/1024,(v+b)/384);
        };
        quad(at(1,1),at(62,1),at(62,62),at(1,62));
        x+=widths[i]*k;
    }
}
P city(P p){return {width/2+panX+p.x*mapScale*zoom,centerY+panY+(156-p.y)*mapScale*zoom};}
void constrain(){
    float dx=std::max(0.f,380*mapScale*zoom-width/2+20);
    float dy=std::max(0.f,306*mapScale*zoom-(chartBottom-chartTop)/2);
    panX=std::clamp(panX,-dx,dx);panY=std::clamp(panY,-dy,dy);
}
void arrow(P a,float angle,float r,Color c){
    auto v=[&](float x,float y){
        return vertex({a.x+(std::cos(angle)*x-std::sin(angle)*y)*r,
                       a.y+(std::sin(angle)*x+std::cos(angle)*y)*r},c);
    };
    quad(v(0,-1.15f),v(.72f,.89f),v(0,.52f),v(-.72f,.89f));
}
void hint(float,float,const std::string&,float,Color);
void map(const Drive& d,const Roads& roads,bool full){
    P at=d.driving ? P{d.car.x,d.car.y}:P{d.camera.x,d.camera.y};
    float yaw=d.driving?d.car.yaw:d.camera.yaw;
    bool fixed=prefs::on(PrefNorth);
    float sx=fixed?0:std::sin(yaw),sy=fixed?1:std::cos(yaw);
    float scale=radius/(d.driving?100:52);
    auto project=[&](P p){
        if(full)return city(p);
        float x=p.x-at.x,y=p.y-at.y;
        return P{miniX+(x*sy-y*sx)*scale,miniY-(x*sx+y*sy)*scale};
    };
    auto stroke=[&](P a,P b,float w,Color ink){
        a=project(a);b=project(b);
        if(!full){
            // Clip to a circle without a stencil buffer.
            float x=a.x-miniX,y=a.y-miniY,dx=b.x-a.x,dy=b.y-a.y;
            float l=dx*dx+dy*dy, dot=x*dx+y*dy;
            float r=radius-3-w*.5f;
            float det=dot*dot-l*(x*x+y*y-r*r);
            if(det<=0 || l<.0001f)return;
            float from=std::max(0.f,(-dot-std::sqrt(det))/l),to=std::min(1.f,(-dot+std::sqrt(det))/l);
            if(from>=to)return;
            b={a.x+dx*to,a.y+dy*to};a={a.x+dx*from,a.y+dy*from};
        }
        line(a,b,w,ink);
    };
    if(full){
        rect(0,0,width,height,0xf5180e08);
        quad(vertex(city({-380,462}),ivory,2,0),vertex(city({380,462}),ivory,3,0),
             vertex(city({380,-150}),ivory,3,1),vertex(city({-380,-150}),ivory,2,1));
    }else{
        disk(miniX,miniY,radius+1.5f,0xbf96b7d0,80);
        auto local=[&](float dx,float dy){
            float east=at.x+(dx*sy-dy*sx)/scale;
            float north=at.y+(-dx*sx-dy*sy)/scale;
            return vertex({miniX+dx,miniY+dy},0xf7ffffff,4+(east+352)/704,(440-north)/520);
        };
        auto atAngle=[&](int n){
            float a=2*pi*n/80;
            return local(radius*std::cos(a),radius*std::sin(a));
        };
        for(int i=0;i<80;i++)mesh.insert(mesh.end(),{local(0,0),atAngle(i),atAngle(i+1)});
    }
    for(size_t i=1;i<roads.route.size();++i)
        stroke(roads.route[i-1],roads.route[i],full?4.2f:3.1f,gold);
    auto marker=[&](P p,float r,Color c){
        P a=project(p);
        if(!full && std::hypot(a.x-miniX,a.y-miniY)>radius-r-2)return;
        disk(a.x,a.y,r+1.6f,0xff160e08,20);
        disk(a.x,a.y,r,c,20);
    };
    marker({0,0},3.6f,0xff655af3);
    if(!d.driving)marker({d.car.x,d.car.y},3.5f,0xffefc88a);
    if(roads.navigating && !roads.route.empty())marker(roads.route.back(),5,gold);
    if(!full)text(miniX-sx*(radius-11),miniY-sy*(radius-11),"N",10,ivory,true);
    arrow(project(at),(full || fixed)?yaw:0,small?9:11,0xff100e0a);
    arrow(project(at),(full || fixed)?yaw:0,small?7:9,gold);
    if(full){
        rect(0,0,width,chartTop,0xff180e08);
        rect(0,chartBottom,width,height-chartBottom,0xff180e08);
        float y=chartBottom+26;
        text(width/2,chartTop-22,small?"Tap a road to set a route":"Click a road to set a route",small?13:17,ivory,true);
        text(width/2,y,small?"Pinch to zoom":"Scroll to zoom",small?11:14,dim,true);
        hint(width/2-(small?125:185),y,small?"Close":"M   Close",small?13:15,gold);
        if(roads.navigating)hint(width/2+(small?125:185),y,"Clear route",small?12:15,gold);
    }
}

void hint(float x,float y,const std::string& label,float size,Color ink=ivory){
    float w=measure(label,size)+36;
    float radius=small?21.f:size+6;
    capsule(x,y,w+2,radius+1,rgba(MARLOW_EDGE));
    capsule(x,y,w,radius,rgba(MARLOW_SURFACE));
    text(x,y,label,size,ink,true);
}
}
void load(sg_pixel_format format,bool mobile,bool native){
    small=mobile; nativeControls=native;
    auto data=readAsset("hud.font");
    if(data.size()!=sizeof(widths)+1024*384)throw std::runtime_error("Bad HUD atlas");
    std::memcpy(widths,data.data(),sizeof widths);
    sg_image_desc im{};im.width=1024;im.height=384;im.pixel_format=SG_PIXELFORMAT_R8;
    im.data={data.data()+sizeof(widths),1024*384};
    atlas=sg_make_image(im);
    sg_view_desc v{};v.texture.image=atlas;view=sg_make_view(v);
    sg_sampler_desc sd{};sd.min_filter=sd.mag_filter=SG_FILTER_LINEAR;
    sampler=sg_make_sampler(sd);
    sd.mipmap_filter=SG_FILTER_LINEAR;
    sd.wrap_u=sd.wrap_v=SG_WRAP_CLAMP_TO_EDGE;
    chartSampler=sg_make_sampler(sd);
    for(int i=0;i<2;i++){
        auto bytes=readAsset(i?"city_map_clean.tex":"city_map.tex");
        uint32_t header[3]{};
        if(bytes.size()<12)throw std::runtime_error("No city chart");
        std::memcpy(header,bytes.data(),12);
        if(header[0]>4096 || header[1]>4096 || header[2]!=4)throw std::runtime_error("Bad city chart");
        im.width=header[0];im.height=header[1];im.num_mipmaps=4;
        im.pixel_format=SG_PIXELFORMAT_RGBA8;
        im.data={bytes.data()+12,bytes.size()-12};
        maps[i]=sg_make_image(im);
        v.texture.image=maps[i];charts[i]=sg_make_view(v);
    }
    sg_buffer_desc b{};b.size=sizeof(Vertex)*48000;b.usage.write_transient=true;
    buffer=sg_make_buffer(b);
    sg_pipeline_desc p{};
    shader=sg_make_shader(hud_shader_desc(sg_query_backend()));p.shader=shader;
    p.colors[0].pixel_format=format;
    p.depth.pixel_format=SG_PIXELFORMAT_NONE;
    auto& blend=p.colors[0].blend;
    blend.enabled=true;blend.src_factor_rgb=SG_BLENDFACTOR_SRC_ALPHA;
    blend.dst_factor_rgb=SG_BLENDFACTOR_ONE_MINUS_SRC_ALPHA;
    blend.src_factor_alpha=SG_BLENDFACTOR_ONE;
    blend.dst_factor_alpha=SG_BLENDFACTOR_ONE_MINUS_SRC_ALPHA;
    p.layout.attrs[0].format=p.layout.attrs[1].format=SG_VERTEXFORMAT_FLOAT2;
    p.layout.attrs[2].format=SG_VERTEXFORMAT_UBYTE4N;
    pipe=sg_make_pipeline(p);
    if(sg_query_pipeline_state(pipe)!=SG_RESOURCESTATE_VALID)throw std::runtime_error("HUD pipeline failed");
}
void size(int w,int h){
    float k=std::min(w,h)/(small?416.f:840.f);
    width=w/k;height=h/k;
    bool tall=width<height;
    radius=small?36:63;
    miniX=radius+(small?(tall?16:56):26);
    miniY=radius+(small?(tall?67:16):26);
    chartTop=small?(tall?105:43):68;
    chartBottom=height-(small?70:76);
    centerY=(chartTop+chartBottom)*.5f;
    mapScale=std::min((width-20)/760,(chartBottom-chartTop)/612);
    constrain();
}
void toast(const std::string& t,float time){
    message=t;until=time+2.6f;
}
static void fadeFrom(size_t first,float opacity){
    for(size_t i=first;i<mesh.size();i++){
        auto& color=mesh[i].c;
        color=(color&0xffffffu)|(Color((color>>24)*opacity)<<24);
    }
}
static void glyph(float x,float y,MarlowAction action,Color color){
    auto stroke=[&](float u,float v,float a,float b){
        line({x+u,y+v},{x+a,y+b},2,color);
    };
    auto arc=[&](float cx,float cy,float r,float start,float end){
        for(int i=0;i<24;i++){
            float a=start+(end-start)*i/24,b=start+(end-start)*(i+1)/24;
            stroke(cx+r*std::cos(a),cy+r*std::sin(a),cx+r*std::cos(b),cy+r*std::sin(b));
        }
    };
    switch(action){
    case MarlowHorn:
        stroke(-10,-3,-5,-3);stroke(-10,3,-5,3);stroke(-10,-3,-10,3);
        stroke(-5,-3,2,-9);stroke(-5,3,2,9);stroke(2,-9,2,9);
        arc(2,0,5,-.72f,.72f);arc(2,0,9,-.76f,.76f);break;
    case MarlowHandbrake:
        arc(0,0,9,0,2*pi);arc(0,0,13,-.7f,.7f);arc(0,0,13,pi-.7f,pi+.7f);
        stroke(-2,5,-2,-5);stroke(-2,-5,1,-5);arc(1,-2,3,-pi/2,pi/2);stroke(1,1,-2,1);break;
    case MarlowCamera:
        stroke(-10,-6,3,-6);stroke(-10,6,3,6);stroke(-10,-6,-10,6);stroke(3,-6,3,6);
        stroke(4,-2,10,-6);stroke(4,2,10,6);stroke(10,-6,10,6);break;
    case MarlowRadio:
        disk(x,y,2.5f,color,12);
        for(float r:{6.f,10.f})for(float a:{0.f,pi})arc(0,0,r,a-.86f,a+.86f);
        break;
    default:{
        bool run=action==MarlowRun;
        disk(x+(run?5:2),y-9,2.8f,color,12);
        stroke(run?3:1,-5,-2,2);stroke(-2,2,4,5);stroke(4,5,6,11);
        stroke(-2,2,-6,run?5:10);stroke(-6,run?5:10,-10,run?3:10);
        stroke(1,-4,-5,-3);stroke(-5,-3,-8,1);stroke(1,-4,6,0);stroke(6,0,10,run?-3:0);
    }}
}
// Tapered pedal with a rounded outline and a fill that follows pressure.
static void pedal(float x,float bottom,float w,float h,float amount,Color tint){
    float scale=1-.03f*amount;
    bottom-=h*(1-scale)*.5f;w*=scale;h*=scale;
    auto half=[&](float y){
        float d=std::max(0.f,13.f-std::min(y,h-y));
        return w*(.5f-.07f*y/h)-13+std::sqrt(std::max(0.f,169-d*d));
    };
    auto point=[&](float y,float side){return P{x+side*half(y),bottom-h+y};};
    for(float top=0;top<h;){
        float end=std::min(h,top+2.f);
        Color c=end>h*(1-amount)?tint:0x64050404;
        quad(vertex(point(top,-1),c),vertex(point(top,1),c),vertex(point(end,1),c),vertex(point(end,-1),c));
        for(float s:{-1.f,1.f})line(point(top,s),point(end,s),1.2f,0x9dd9e6f0);
        top=end;
    }
    for(float y:{0.f,h})line(point(y,-1),point(y,1),1.2f,0x9dd9e6f0);
    int count=int((h-26)/11);
    for(int i=0;i<count;i++){
        float y=h*.5f+(i-(count-1)*.5f)*11;
        float length=half(y)-14;
        line({x-length,bottom-h+y},{x+length,bottom-h+y},2,0x70e0ebfa);
    }
}
void draw(const Drive& d,const Roads& roads,MarlowState state,float time){
    mesh.clear();
    controls.clear();
    if(state.indoors || state.modal || state.parkedIntro)return;
    map(d,roads,state.mapOpen);
    if(!state.mapOpen && !state.nativeHUD){
        float x=miniX+radius+11,y=miniY;
        auto label=[&](float py,const std::string& str,Color color,float size){
            text(x+1,py+1,str,size,0xee000000);text(x,py,str,size,color);
        };
        label(y-11,roads.street,ivory,small?12:17);
        if(d.driving){
            bool miles=prefs::on(PrefMiles);
            char speed[48];std::snprintf(speed,sizeof speed,"%s   %d %s",int(d.car.gear)<0?"R":"D",
                int(state.speedKmh*(miles?.621371f:1.f)+.5f),miles?"mph":"km/h");
            // Keep the numerals legible over bright instrument and glass reflections.
            const float fs=small?13.f:19.f;
            const float sw=measure(speed,fs);
            const float r=fs*.73f;
            rect(x,y+9-r,sw,r*2,0xa009080a);
            disk(x,y+9,r,0xa009080a,20);
            disk(x+sw,y+9,r,0xa009080a,20);
            label(y+9,speed,gold,fs);
        }else label(y+8,small?"City map":"M   /   City map",gold,small?11:14);
        if(roads.navigating){
            bool miles=prefs::on(PrefMiles);
            label(y+28,std::to_string(int(roads.metres*(miles?1.09361f:1)))+(miles?" yd":" m"),ivory,small?11:14);
        }
        if(time<until)hint(width/2,height*(small?.31f:.21f),message,small?12:16,gold);
        if(!small && !state.story){
            if((!d.driving && state.canEnter) || (d.driving && state.canLeave))
                hint(width/2,height-88,d.driving?"E    Get out":"E    Get in the Halden",16,gold);
            if(time<16 || state.canEnter || (d.driving && state.speedKmh<3))
                hint(width/2,height-39,d.driving?"W S   Pedals       A D   Steer       Space   Handbrake       V   Camera       Q   Radio":
                     "W A S D   Walk       Click to look       Shift   Run       M   Map",14);
        }else if(small && !nativeControls){
            auto button=[&](float bx,float by,MarlowAction a){
                size_t start=mesh.size();
                disk(bx,by,27,0x64000000);
                if(a==MarlowEnterExit && !d.driving)text(bx,by,"Get in",12,ivory,true);
                else glyph(bx,by,a,rgba(MARLOW_TYPE));
                if(d.driving && a!=MarlowEnterExit)fadeFrom(start,d.pad.opacity[a==MarlowHandbrake?1:2]);
                controls.push_back({bx,by,27,a});
            };
            PadLayout p{width,height};
            if(state.canEnter)button(p.right-27,p.bottom-111,MarlowEnterExit);
            if(!d.driving && (!state.story || prefs::on(PrefSprint)))button(p.right-27,p.bottom-27,MarlowRun);
            if(!d.driving && !state.story){
                button(p.right-93,p.bottom-27,MarlowCamera);
            }
            if(d.driving && !state.parkedIntro){
                const auto& pad=d.pad;
                float stop=p.edge+p.brakeWidth*.5f,gas=p.right-p.gasWidth*.5f;
                size_t start=mesh.size();
                pedal(stop,p.bottom,p.brakeWidth,p.brakeHeight,pad.brake,0xa04d5acc);
                pedal(gas,p.bottom,p.gasWidth,p.gasHeight,pad.gas,0xa057adfc);
                fadeFrom(start,pad.opacity[1]);start=mesh.size();
                float cx=pad.steering?pad.center:p.left+96,cy=pad.steering?pad.y:p.bottom-34;
                if(prefs::on(PrefSteering)){
                    for(float side:{-1.f,1.f}){
                        float x=p.buttonX(side),y=p.buttonY();
                        disk(x,y,34,pad.steering && side*pad.aim>0?0xaa3777ae:0x70000000);
                        for(float dy:{-9.f,9.f})line({x-side*4,y+dy},{x+side*5,y},2.4f,ivory);
                    }
                }else{
                capsule(cx,cy,192,22,0x62090706);
                for(float side:{-1.f,1.f})for(float dy:{-5.f,5.f})
                    line({cx+side*75,cy+dy},{cx+side*80,cy},1.5f,0x99e1ecfa);
                line({cx,cy-9},{cx,cy+9},1.2f,0x99e1ecfa);
                disk(cx+(pad.steering?pad.aim:pad.steer)*p.reach,cy,17,pad.steering?gold:0x99e1ecfa);
                }
                fadeFrom(start,pad.opacity[0]);
                button(p.left+27,p.bottom-97,MarlowHorn);
                button(stop,p.bottom-p.brakeHeight-39,MarlowHandbrake);
                if(state.canLeave)button(p.wide && p.edge>p.left+255?p.edge-39:stop,
                    p.wide && p.edge>p.left+255?p.bottom-25:p.bottom-p.brakeHeight-101,MarlowEnterExit);
                if(!state.story){
                    button(gas,p.bottom-p.gasHeight-39,MarlowCamera);
                    button(p.left+92,p.bottom-97,MarlowRadio);
                }
            }
        }
    }
    if(mesh.empty() || mesh.size()>48000)return;
    sg_range bytes{mesh.data(),mesh.size()*sizeof(Vertex)};
    sg_write_buffer_desc update{}; update.src.data=bytes;update.dst.buffer=buffer;
    sg_write_buffer_transient(update);
    sg_bindings b{};b.vertex_buffers[0]=buffer;b.views[VIEW_glyphs]=view;b.samplers[SMP_maskSampler]=sampler;
    b.views[VIEW_chart]=charts[0];b.views[VIEW_localPlan]=charts[1];b.samplers[SMP_sheetSampler]=chartSampler;
    sg_apply_pipeline(pipe);sg_apply_bindings(b);sg_draw(0,int(mesh.size()),1);
}
bool overMinimap(float nx,float ny){
    float x=nx*width,y=ny*height;
    return std::hypot(x-miniX,y-miniY)<radius+6 ||
        (small && x>miniX && x<miniX+radius+94 && std::abs(y-miniY)<24);
}
bool overControl(float nx,float ny,MarlowAction action){
    for(auto& hit:controls)if(hit.action==action && std::hypot(hit.x-nx*width,hit.y-ny*height)<hit.r)return true;
    return false;
}
bool pointer(float nx,float ny,bool down,bool open, MarlowAction* pressed){
    float x=nx*width,y=ny*height;
    if(!down)return false;
    if(open)return true;
    if(overMinimap(nx,ny)){
        MarlowInput(MarlowMap,1);
        return true;
    }
    for(auto& hit:controls)if(std::hypot(hit.x-x,hit.y-y)<hit.r){
        if(pressed)*pressed=hit.action;
        if(!pressed || heldAction(hit.action))MarlowInput(hit.action,1);
        return true;
    }
    return false;
}
void resetMap(){
    contacts.clear();dragged=false;zoom=1;panX=panY=0;
}
void scroll(float delta,float nx,float ny){
    float before=zoom;
    zoom=std::clamp(zoom*std::exp(delta*.11f),1.f,5.f);
    panX+=(nx*width-width/2-panX)*(1-zoom/before);
    panY+=(ny*height-centerY-panY)*(1-zoom/before);
    constrain();
}
void mapContact(uintptr_t id,int phase,float nx,float ny){
    P point{nx*width,ny*height};
    if(!phase){
        dragged=!contacts.empty();
        contacts.push_back({id,point,point});
        return;
    }
    auto it=std::find_if(contacts.begin(),contacts.end(),[id](auto& c){return c.id==id;});
    if(it==contacts.end())return;
    float dx=point.x-it->p.x,dy=point.y-it->p.y;
    if(std::hypot(point.x-it->start.x,point.y-it->start.y)>4)dragged=true;
    if(phase==1){
        if(contacts.size()==2){
            auto q=contacts[it==contacts.begin()?1:0].p;
            float old=std::max(4.f,std::hypot(it->p.x-q.x,it->p.y-q.y));
            float size=std::max(4.f,std::hypot(point.x-q.x,point.y-q.y));
            scroll(std::log(size/old)/.11f,q.x/width,q.y/height);
        }else if(dragged){panX+=dx;panY+=dy;constrain();}
        it->p=point;
        return;
    }
    contacts.erase(it);
    if(phase!=2 || dragged || !contacts.empty())return;
    if(point.y>chartBottom && point.x>width/2+60)MarlowDestination(NAN,NAN);
    else if(point.y>=chartTop && point.y<chartBottom &&
            std::abs(point.x-width/2-panX)<380*mapScale*zoom && std::abs(point.y-centerY-panY)<306*mapScale*zoom)
        MarlowDestination((point.x-width/2-panX)/(mapScale*zoom),156-(point.y-centerY-panY)/(mapScale*zoom));
    else MarlowInput(MarlowMap,1);
}
void release(){
    for(int i=0;i<2;i++){sg_destroy_view(charts[i]);sg_destroy_image(maps[i]);}
    sg_destroy_sampler(chartSampler);
    sg_destroy_pipeline(pipe);sg_destroy_shader(shader);sg_destroy_buffer(buffer);
    sg_destroy_view(view);sg_destroy_image(atlas);sg_destroy_sampler(sampler);
}
}
