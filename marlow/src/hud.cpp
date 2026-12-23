#include "hud.hpp"
#include "assets.hpp"
#include "pixels.hpp"
#include "hud.glsl.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <stdexcept>

#ifdef __APPLE__
#include <CoreText/CoreText.h>
#include <CoreGraphics/CoreGraphics.h>
#endif

namespace hud {
namespace {
using P=MapPoint;
using Color=uint32_t;
constexpr float pi=3.14159265f;
// CityInk and Ink in the native game.
constexpr Color ink(uint32_t rgb,float a=1){
    return (rgb>>16&255)|(rgb&0xff00)|((rgb&255)<<16)|(Color(a*255+.5f)<<24);
}
constexpr Color cream=ink(0xefe1c6),amber=ink(0xe3a857),soft=ink(0xb9aba6),night=ink(0x070609),
    raised=ink(0x241b26),rule=ink(0xf3e3c6,.13f),sea=ink(0x080e18),dark=ink(0x0a0e17),white=ink(0xfff6e3);
Color faded(Color c,float a){return (c&0xffffff)|(Color((c>>24)*std::clamp(a,0.f,1.f)+.5f)<<24);}
struct Vertex {float x,y,u,v; Color c;};
std::vector<Vertex> mesh;
constexpr size_t vertexLimit=60000;
sg_pipeline pipe{};
sg_shader shader{};
sg_view view{};
sg_sampler sampler{};
sg_image atlas{}, maps[2]{};
sg_view charts[2]{};
sg_sampler chartSampler{};
sg_buffer buffer{};
float width=1280,height=800,miniX=94,miniY=94;
constexpr float radius=56;               // MiniMap.side/2
std::string message;
float until=-1;
bool small=false,nativeControls=false;
unsigned fingers=0;                     // which of the round buttons have one on them, a bit for each action
// Where the words beside the map must end: the pause button stands there.
float wordsEnd(){return width-(small?std::max(glassPoints.edge.right,16.f)+62:24);}
struct Hit {float x,y,r,half;MarlowAction action;};
std::vector<Hit> controls;

// MARK: the sheet of letters and signs, tools/cook_signs.py

struct Cell {float x,y,w,h,pen,base,step,size;};
enum Font {plain,strong,serif};
enum Sign {theatre,turnLeft=17,turnRight,ahead,turnRound,there,close,back,carDark,saloon,disc,glow,arrowBody,arrowEdge,pinBody,pinEdge,pipBody,pipEdge,solid,signs};
constexpr int letters=96;
std::vector<Cell> cells;
float sheetW=1,sheetH=1;
const Cell& sign(int n){return cells[size_t(3*letters+n)];}

// Everything is cut to these edges while there are any: a x + b y >= c.
struct Edge {float a,b,c;};
std::vector<Edge> edges;
void polygon(const Vertex* in,size_t n){
    static std::vector<Vertex> now,next;
    now.assign(in,in+n);
    for(const auto& e:edges){
        next.clear();
        for(size_t i=0;i<now.size();i++){
            const auto &p=now[i],&q=now[(i+1)%now.size()];
            const float s=e.a*p.x+e.b*p.y-e.c,t=e.a*q.x+e.b*q.y-e.c;
            if(s>=0)next.push_back(p);
            if((s>=0)!=(t>=0)){
                const float k=s/(s-t);
                next.push_back({p.x+(q.x-p.x)*k,p.y+(q.y-p.y)*k,p.u+(q.u-p.u)*k,p.v+(q.v-p.v)*k,p.c});
            }
        }
        now.swap(next);
        if(now.size()<3)return;
    }
    for(size_t i=2;i<now.size();i++)mesh.insert(mesh.end(),{now[0],now[i-1],now[i]});
}
void quad(Vertex a,Vertex b,Vertex c,Vertex d){
    const Vertex all[]={a,b,c,d};
    polygon(all,4);
}
void within(float x,float y,float w,float h){edges={{1,0,x},{-1,0,-x-w},{0,1,y},{0,-1,-y-h}};}
void withinCircle(float x,float y,float r){
    edges.clear();
    for(int i=0;i<72;i++){
        const float a=2*pi*i/72,c=-std::cos(a),s=-std::sin(a);
        edges.push_back({c,s,c*x+s*y-r});
    }
}
// A place on a cell, 0...1, as a corner of something drawn.
Vertex corner(float x,float y,const Cell& c,float u,float v,Color ink){
    return {x,y,(c.x+u*c.w)/sheetW,(c.y+v*c.h)/sheetH,ink};
}
Vertex vertex(P a,Color c){return corner(a.x,a.y,sign(solid),.5f,.5f,c);}
void rect(float x,float y,float w,float h,Color c){
    quad(vertex({x,y},c),vertex({x+w,y},c),vertex({x+w,y+h},c),vertex({x,y+h},c));
}
// One of the pictures. side is that of its 24-point square.
void draw(int n,float x,float y,float side,Color c,float turn=0){
    const Cell& cell=sign(n);
    const float r=side*32/24*.5f,co=std::cos(turn)*r,si=std::sin(turn)*r;
    quad(corner(x-co+si,y-si-co,cell,0,0,c),corner(x+co+si,y+si-co,cell,1,0,c),
         corner(x+co-si,y+si+co,cell,1,1,c),corner(x-co-si,y-si+co,cell,0,1,c));
}
void disk(float x,float y,float r,Color c,int=0){draw(disc,x,y,2*r,c);}
// A box with round corners: the disc in nine pieces.
void round(float x,float y,float w,float h,float r,Color c){
    r=std::min(r,std::min(w,h)*.5f);
    const float m=std::min(1.f,r*.3f),q=(r+m)/(2*r)*.75f; // a little air for the soft edge
    const float X[]={x-m,x+r,x+w-r,x+w+m},Y[]={y-m,y+r,y+h-r,y+h+m},T[]={.5f-q,.5f,.5f,.5f+q};
    for(int i=0;i<3;i++)for(int j=0;j<3;j++)
        quad(corner(X[i],Y[j],sign(disc),T[i],T[j],c),corner(X[i+1],Y[j],sign(disc),T[i+1],T[j],c),
             corner(X[i+1],Y[j+1],sign(disc),T[i+1],T[j+1],c),corner(X[i],Y[j+1],sign(disc),T[i],T[j+1],c));
}
constexpr Color rgba(uint32_t c){
    return (c>>24)|((c>>8)&0xff00u)|((c<<8)&0xff0000u)|(c<<24);
}
void capsule(float x,float y,float width,float radius,Color c){round(x-width/2,y-radius,width,2*radius,radius,c);}
// Soft at both sides, square at its ends.
void line(P a,P b,float w,Color c){
    const float l=std::max(.001f,std::hypot(b.x-a.x,b.y-a.y)),m=std::min(.7f,w*.3f),k=(w*.5f+m)/l,q=(w*.5f+m)/w*.75f;
    const P n{(a.y-b.y)*k,(b.x-a.x)*k};
    const Cell& cell=sign(disc);
    quad(corner(a.x+n.x,a.y+n.y,cell,.5f,.5f-q,c),corner(b.x+n.x,b.y+n.y,cell,.5f,.5f-q,c),
         corner(b.x-n.x,b.y-n.y,cell,.5f,.5f+q,c),corner(a.x-n.x,a.y-n.y,cell,.5f,.5f+q,c));
}
void ring(float x,float y,float r,float w,Color c){
    const Cell& cell=sign(disc);
    const float m=std::min(.6f,w*.3f),q=(w*.5f+m)/w*.75f,in=r-w/2-m,out=r+w/2+m;
    for(int i=0;i<96;i++){
        const float a=2*pi*i/96,b=2*pi*(i+1)/96;
        quad(corner(x+in*std::cos(a),y+in*std::sin(a),cell,.5f,.5f-q,c),corner(x+out*std::cos(a),y+out*std::sin(a),cell,.5f,.5f+q,c),
             corner(x+out*std::cos(b),y+out*std::sin(b),cell,.5f,.5f+q,c),corner(x+in*std::cos(b),y+in*std::sin(b),cell,.5f,.5f-q,c));
    }
}
// A line through many points with round joins.
void path(const std::vector<P>& p,float w,Color c){
    for(size_t i=0;i<p.size();i++){
        if(i)line(p[i-1],p[i],w,c);
        disk(p[i].x,p[i].y,w/2,c);
    }
}
// ASCII and the one curly mark the city's words have.
template<class F> void each(const std::string& t,F f){
    for(size_t i=0;i<t.size();i++){
        const unsigned char c=(unsigned char)t[i];
        if(c>=32 && c<127)f(c-32);
        else if(c==0xe2 && i+2<t.size()){f(95);i+=2;}
        else if(c>=0xc0)f('?'-32);
    }
}
float measure(const std::string& t,float size,Font font=strong){
    float x=0;
    each(t,[&](int n){const auto& c=cells[size_t(font*letters+n)];x+=c.step*size/c.size;});
    return x;
}
// y is the line the letters stand on. even: digits that keep their places.
void letter(float x,float y,const std::string& t,float size,Color color,Font font,bool shade,bool even){
    const float digit=cells[size_t(font*letters+16)].step;
    each(t,[&](int n){
        const auto& c=cells[size_t(font*letters+n)];
        const float k=size/c.size,step=even && n>=16 && n<26?digit:c.step;
        if(n){
            Vertex q[]={corner(x-c.pen*k,y-c.base*k,c,0,0,color),corner(x+(c.w-c.pen)*k,y-c.base*k,c,1,0,color),
                        corner(x+(c.w-c.pen)*k,y+(c.h-c.base)*k,c,1,1,color),corner(x-c.pen*k,y+(c.h-c.base)*k,c,0,1,color)};
            const float move=(step-c.step)*k*.5f;
            for(auto& v:q){v.x+=move;if(shade)v.u+=8;}
            polygon(q,4);
        }
        x+=step*k;
    });
}
void words(float x,float y,const std::string& t,float size,Color color,Font font=plain,float shadow=0,bool even=false){
    if(shadow>0)letter(x,y,t,size,faded(ink(0,shadow),(color>>24)/255.f),font,true,even);
    letter(x,y,t,size,color,font,false,even);
}
// Centred on y, and on x when asked.
void text(float x,float y,const std::string& t,float size,Color color,bool middle=false){
    if(middle)x-=measure(t,size)/2;
    words(x,y+size*.35f,t,size,color,strong);
}
std::vector<std::string> wrap(const std::string& t,float room,float size,Font font){
    std::vector<std::string> out(1);
    size_t at=0;
    while(at<t.size()){
        const size_t end=std::min(t.find(' ',at),t.size());
        const std::string word=t.substr(at,end-at),longer=out.back().empty()?word:out.back()+" "+word;
        if(!out.back().empty() && measure(longer,size,font)>room)out.push_back(word);else out.back()=longer;
        at=end+1;
    }
    return out;
}
#ifdef __APPLE__
// The system's own letters, as the native game has them, set into the same cells.
void ownLetters(std::vector<unsigned char>& sheet){
    CGColorSpaceRef gray=CGColorSpaceCreateDeviceGray();
    CGContextRef c=CGBitmapContextCreate(sheet.data(),size_t(sheetW),size_t(sheetH),8,size_t(sheetW),gray,kCGImageAlphaNone);
    CGColorSpaceRelease(gray);
    if(!c)return;
    const float size=cells[0].size;
    CTFontRef base=CTFontCreateUIFontForLanguage(kCTFontUIFontSystem,size,nullptr);
    for(int f=plain;base && f<=strong;f++){
        const float weight=f?.3f:0,optical=16;
        CFNumberRef w=CFNumberCreate(nullptr,kCFNumberFloatType,&weight),o=CFNumberCreate(nullptr,kCFNumberFloatType,&optical);
        const void *traitKey=kCTFontWeightTrait,*traitValue=w;
        CFDictionaryRef traits=CFDictionaryCreate(nullptr,&traitKey,&traitValue,1,&kCFTypeDictionaryKeyCallBacks,&kCFTypeDictionaryValueCallBacks);
        const void *keys[]={kCTFontTraitsAttribute,kCTFontOpticalSizeAttribute},*values[]={traits,o};
        CFDictionaryRef wish=CFDictionaryCreate(nullptr,keys,values,2,&kCFTypeDictionaryKeyCallBacks,&kCFTypeDictionaryValueCallBacks);
        CTFontDescriptorRef from=CTFontCopyFontDescriptor(base),to=CTFontDescriptorCreateCopyWithAttributes(from,wish);
        CTFontRef font=CTFontCreateWithFontDescriptor(to,size,nullptr);
        for(int n=0;font && n<letters;n++){
            const UniChar ch=UniChar(n<95?32+n:0x2019);
            CGGlyph g=0;
            if(!CTFontGetGlyphsForCharacters(font,&ch,&g,1))continue;
            CGSize step;
            CTFontGetAdvancesForGlyphs(font,kCTFontOrientationHorizontal,&g,&step,1);
            auto& cell=cells[size_t(f*letters+n)];
            cell.step=float(step.width);
            CGContextSaveGState(c);
            CGContextClipToRect(c,CGRectMake(cell.x,sheetH-cell.y-cell.h,cell.w,cell.h));
            CGContextSetGrayFillColor(c,0,1);
            CGContextFillRect(c,CGRectMake(cell.x,sheetH-cell.y-cell.h,cell.w,cell.h));
            CGContextSetGrayFillColor(c,1,1);
            const CGPoint at=CGPointMake(cell.x+cell.pen,sheetH-cell.y-cell.base);
            CTFontDrawGlyphs(font,&g,&at,1,c);
            CGContextRestoreGState(c);
        }
        if(font)CFRelease(font);
        CFRelease(to);CFRelease(from);CFRelease(wish);CFRelease(traits);CFRelease(w);CFRelease(o);
    }
    if(base)CFRelease(base);
    CGContextRelease(c);
}
#endif

// Seconds of real time since the last picture, for things that move while the
// game waits. A picture taken without a clock shows everything settled.
float tickTime=0;
bool settled=true,calm=false;
void ease(float& v,float want,float in,float out){
    if(settled)v=want;
    else {v+=(want-v)*(1-std::exp(-tickTime*(want>v?in:out)));if(std::abs(v-want)<.004f)v=want;}
}
float smoothstep(float a,float b,float x){x=std::clamp((x-a)/(b-a),0.f,1.f);return x*x*(3-2*x);}
#include "city_map.inl"
}
void load(sg_pixel_format format,bool mobile,bool native){
    small=mobile; nativeControls=native;
    auto data=readAsset("city.font");
    uint32_t head[4]{};
    if(data.size()<sizeof head || std::memcmp(data.data(),"SGN1",4))throw std::runtime_error("Bad HUD atlas. Run tools/cook_signs.py");
    std::memcpy(head,data.data(),sizeof head);
    const size_t want=3*letters+signs,pixels=size_t(head[1])*head[2];
    if(head[1]>4096 || head[2]>4096 || head[3]!=want || data.size()!=sizeof head+want*sizeof(Cell)+pixels)throw std::runtime_error("Bad HUD atlas");
    cells.resize(want);
    std::memcpy(cells.data(),data.data()+sizeof head,want*sizeof(Cell));
    sheetW=float(head[1]);sheetH=float(head[2]);
    for(const auto& c:cells)if(!(c.x>=0 && c.y>=0 && c.w>0 && c.h>0 && c.x+c.w<=sheetW && c.y+c.h<=sheetH))throw std::runtime_error("Bad HUD atlas");
    for(int i=0;i<3*letters;i++)if(!(cells[size_t(i)].size>0))throw std::runtime_error("Bad HUD atlas");
    const auto* first=reinterpret_cast<const unsigned char*>(data.data())+data.size()-pixels;
    std::vector<unsigned char> sheet(first,first+pixels);
#ifdef __APPLE__
    ownLetters(sheet);
#endif
    size_t at=0;
    int w=int(head[1]),h=int(head[2]);
    for(int level=1;level<5;level++,w/=2,h/=2){
        const size_t to=sheet.size();
        sheet.resize(to+size_t(w/2)*(h/2));
        for(int y=0;y<h/2;y++)for(int x=0;x<w/2;x++){
            const auto* p=&sheet[at+size_t(y)*2*w+x*2];
            sheet[to+size_t(y)*(w/2)+x]=(unsigned char)((p[0]+p[1]+p[w]+p[w+1]+2)/4);
        }
        at=to;
    }
    sg_image_desc im{};im.width=int(head[1]);im.height=int(head[2]);im.num_mipmaps=5;im.pixel_format=SG_PIXELFORMAT_R8;
    im.data={sheet.data(),sheet.size()};
    atlas=sg_make_image(im);
    sg_view_desc v{};v.texture.image=atlas;view=sg_make_view(v);
    sg_sampler_desc sd{};sd.min_filter=sd.mag_filter=sd.mipmap_filter=SG_FILTER_LINEAR;
    sampler=sg_make_sampler(sd);
    sd.mipmap_filter=SG_FILTER_LINEAR;
    sd.wrap_u=sd.wrap_v=SG_WRAP_CLAMP_TO_EDGE;
    chartSampler=sg_make_sampler(sd);
    for(int i=0;i<2;i++){
        auto bytes=readAsset(i?"city_map_clean.tex":"city_map.tex");
        uint32_t header[3]{};
        if(bytes.size()<12)throw std::runtime_error("No city chart");
        std::memcpy(header,bytes.data(),12);
        const auto form=pixels::squeezed(header[2]);
        if(header[0]>4096 || header[1]>4096 || header[2]!=4)throw std::runtime_error("Bad city chart");
        im.width=header[0];im.height=header[1];im.num_mipmaps=4;
        im.pixel_format=pixels::format(form);
        im.data={bytes.data()+12,bytes.size()-12};
        maps[i]=sg_make_image(im);
        v.texture.image=maps[i];charts[i]=sg_make_view(v);
    }
    sg_buffer_desc b{};b.size=sizeof(Vertex)*vertexLimit;b.usage.write_transient=true;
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
void size(int w,int h,float dots,const Edges* safe){
    // A point is a point on a phone; a window is read from further away.
    const float k=!small?std::min(w,h)/700.f:dots>0?dots:std::min(w,h)/390.f;
    width=w/k;height=h/k;
    miniX=radius+22;miniY=radius+20;
    glassPoints={};
    if(!small)return;
    const Edges e=safe?*safe:likelyEdges(width,height);
    glassPoints={width,height,e};
    // CityHud.layoutSubviews
    const bool wide=width>height;
    miniX=radius+std::max(e.left,16.f)+(wide?2:0);
    miniY=radius+(wide?std::max(e.top,14.f):std::max(e.top+4,16.f));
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
static float offered=0,dimmed=0,said=1;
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
    case MarlowHorn:{
        // An old bugle on its side: mouthpiece, tube, flare and the valve under it.
        std::vector<P> tube;
        for(float side:{-1.f,1.f})for(int i=0;i<=10;i++){
            const float t=(side<0?i:10-i)/10.f;
            tube.push_back({x-1.4f+10.2f*t,y+side*(2.1f+5.6f*std::pow(t,1.8f))});
        }
        tube.insert(tube.begin(),{x-9.4f,y-2.1f});tube.push_back({x-9.4f,y+2.1f});
        path(tube,1.7f,color);
        path({{x+8.8f,y-7.7f},{x+9.8f,y-7.f},{x+9.8f,y+7.f},{x+8.8f,y+7.7f}},1.7f,color);
        path({{x-10,y-3.3f},{x-10,y+3.3f}},1.7f,color);
        path({{x-6.9f,y+2.6f},{x-7,y+4.6f},{x-5.7f,y+5.9f},{x+.5f,y+5.9f},{x+1.8f,y+4.6f},{x+1.7f,y+2.6f}},1.6f,color);
        break;
    }
    case MarlowHandbrake:
        arc(0,0,9,0,2*pi);arc(0,0,13,-.7f,.7f);arc(0,0,13,pi-.7f,pi+.7f);
        stroke(-2,5,-2,-5);stroke(-2,-5,1,-5);arc(1,-2,3,-pi/2,pi/2);stroke(1,1,-2,1);break;
    case MarlowCamera:
        stroke(-10,-6,3,-6);stroke(-10,6,3,6);stroke(-10,-6,-10,6);stroke(3,-6,3,6);
        stroke(4,-2,10,-6);stroke(4,2,10,6);stroke(10,-6,10,6);break;
    case MarlowRadio:
        disk(x,y,2.5f,color);
        for(float r:{6.f,10.f})for(float a:{0.f,pi})arc(0,0,r,a-.86f,a+.86f);
        break;
    case MarlowEnterExit:
        // Somebody walking off to the right.
        disk(x,y-8.6f,2,color);
        path({{x-1.2f,y-4.3f},{x-1.4f,y+.6f}},3.5f,color);
        path({{x-2,y-4.7f},{x-4.7f,y-2},{x-5,y+1}},1.6f,color);
        path({{x+.6f,y-3.7f},{x+2.3f,y-1.3f},{x+5.4f,y-1.3f}},1.6f,color);
        path({{x-1.6f,y+1},{x-2.4f,y+4.6f},{x-5.4f,y+8.6f}},1.7f,color);
        path({{x-1,y+.6f},{x+1.2f,y+3.8f},{x+3.4f,y+8.6f}},1.7f,color);break;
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
    if((state.indoors && !state.mapOpen) || state.modal)return;
    if(state.mapOpen)bigMap(d,roads,state);
    else {
        table.open=false;
        roundMap(d,roads);
        if(!state.nativeHUD){
            ease(said,state.hushed?0.f:1.f,9,3);
            const size_t start=mesh.size();
            besideMap(d,roads,state);
            fadeFrom(start,said);
        }
        if(!state.story)foundTitle(roads);
    }
    if(!state.mapOpen && !state.nativeHUD){
        // On a phone the button is down by the wheel; the words stand in the empty corner over it.
        radioWords(d,state,small?wordsEnd()+6:width-24,small?miniY-radius:24,false);
        if(time<until)hint(width/2,height*(small?.31f:.21f),message,small?12:14,amber);
        if(!small && !state.story){
            if((!d.driving && state.canEnter) || (d.driving && state.canLeave))
                hint(width/2,height-76,d.driving?"E    Get out":"E    Get in",14,amber);
            if(time<16 || state.canEnter || (d.driving && state.speedKmh<3))
                hint(width/2,height-34,d.driving?"W S   Pedals       A D   Steer       Space   Handbrake       V   Camera       Q   Radio":
                     "W A S D   Walk       Click to look       Shift   Run       M   Map",12);
        }else if(small && !nativeControls){
            const PadLayout p=padLayout();
            auto button=[&](float bx,float by,MarlowAction a){
                size_t start=mesh.size();
                const float shown=!d.driving?1:a==MarlowEnterExit?std::min(1.f,d.pad.opacity[2]*2):d.pad.opacity[a==MarlowHandbrake?1:2];
                if(shown<.02f)return;
                const bool on=fingers&1u<<a;
                disk(bx,by,p.round,on?faded(cream,.85f):ink(0,.38f));
                glyph(bx,by,a,on?night:faded(cream,.92f));
                fadeFrom(start,shown);
                controls.push_back({bx,by,p.round+2,0,a});
            };
            ease(offered,state.canEnter?1.f:0.f,14,14);
            if(float offer=offered;offer>0){
                // CityHud's "Get in", above where the right thumb already is.
                if(fingers&1u<<MarlowEnterExit)offer*=.75f;
                const float w=147,x=p.right-w/2,y=p.bottom-90+(1-offered)*8;
                capsule(x,y,w,26,ink(0,.55f*offer));
                draw(saloon,x-44,y-1,40,faded(cream,offer));
                words(x-12,y+6,"Get in",17,faded(cream,offer),strong);
                if(state.canEnter)controls.push_back({x,y,28,w/2-26,MarlowEnterExit});
            }
            if(!d.driving && (!state.story || prefs::on(PrefSprint)))button(p.right-25,p.bottom-25,MarlowRun);
            if(!d.driving && !state.story){
                button(p.right-91,p.bottom-25,MarlowCamera);
            }
            if(d.driving){          // the parked car as well: its engine is off, all else is there
                const auto& pad=d.pad;
                size_t start=mesh.size();
                pedal(p.stop,p.bottom,p.brakeWidth,p.brakeHeight,pad.brake,0xa04d5acc);
                pedal(p.gas,p.bottom,p.gasWidth,p.gasHeight,pad.gas,0xa057adfc);
                fadeFrom(start,pad.opacity[1]);start=mesh.size();
                float cx=pad.steering?pad.center:p.left+96,cy=pad.steering?pad.y:p.bottom-34;
                if(prefs::on(PrefSteering)){
                    for(float side:{-1.f,1.f}){
                        float x=p.buttonX(side),y=p.buttonY();
                        const bool on=pad.steering && side*pad.aim>0;
                        disk(x,y,33,on?faded(cream,.85f):ink(0,.38f));
                        for(float dy:{-9.f,9.f})line({x-side*4,y+dy},{x+side*5,y},2.4f,on?night:faded(cream,.92f));
                    }
                }else{
                capsule(cx,cy,192,22,ink(0,.30f));
                for(float side:{-1.f,1.f}){
                    const Color edge=faded(cream,.42f),mark=faded(cream,.55f);
                    line({cx-74,cy+side*22},{cx+74,cy+side*22},1,edge);
                    P last{cx+side*74,cy-22};
                    for(int i=1;i<=16;i++){
                        const float a=pi*i/16;
                        const P next{cx+side*(74+22*std::sin(a)),cy-22*std::cos(a)};
                        line(last,next,1,edge);last=next;
                    }
                    for(float dy:{-5.f,5.f})line({cx+side*(p.reach+1),cy+dy},{cx+side*(p.reach+6),cy},1.6f,mark);
                }
                line({cx,cy-8},{cx,cy+8},1.6f,faded(cream,.55f));
                disk(cx+(pad.steering?pad.aim:pad.steer)*p.reach,cy,17,faded(cream,.82f));
                }
                fadeFrom(start,pad.opacity[0]);
                button(p.left+27,p.hornY(),MarlowHorn);
                button(p.stop,p.handY,MarlowHandbrake);
                if(state.canLeave)button(p.doorX,p.doorY,MarlowEnterExit);
                button(p.gas,p.viewY,MarlowCamera);
                if(!state.story)button(p.left+92,p.hornY(),MarlowRadio);
            }
        }
    }
    if(dimmed>.004f)rect(0,0,width,height,ink(0,std::min(1.f,dimmed)));
    if(mesh.empty())return;
    // Rather a line too few than no picture at all.
    if(mesh.size()>vertexLimit)mesh.resize(vertexLimit);
    for(auto& v:mesh){v.x=v.x*2/width-1;v.y=1-v.y*2/height;}
    sg_range bytes{mesh.data(),mesh.size()*sizeof(Vertex)};
    sg_write_buffer_desc update{}; update.src.data=bytes;update.dst.buffer=buffer;
    sg_write_buffer_transient(update);
    sg_bindings b{};b.vertex_buffers[0]=buffer;b.views[VIEW_glyphs]=view;b.samplers[SMP_maskSampler]=sampler;
    b.views[VIEW_chart]=charts[0];b.views[VIEW_localPlan]=charts[1];b.samplers[SMP_sheetSampler]=chartSampler;
    sg_apply_pipeline(pipe);sg_apply_bindings(b);sg_draw(0,int(mesh.size()),1);
}
bool overMinimap(float nx,float ny){
    float x=nx*width,y=ny*height;
    return std::hypot(x-miniX,y-miniY)<radius+6;
}
static bool over(const Hit& h,float x,float y){return std::hypot(std::max(0.f,std::abs(h.x-x)-h.half),h.y-y)<h.r;}
bool overControl(float nx,float ny,MarlowAction action){
    for(auto& hit:controls)if(hit.action==action && over(hit,nx*width,ny*height))return true;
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
    for(auto& hit:controls)if(over(hit,x,y)){
        if(pressed)*pressed=hit.action;
        if(!pressed || heldAction(hit.action))MarlowInput(hit.action,1);
        return true;
    }
    return false;
}
void tick(float real,float black,bool still){
    settled=false;tickTime=std::clamp(real,0.f,.1f);dimmed=black;calm=still;
    table.move(tickTime);
}
void resetMap(){table.contacts.clear();}
void press(unsigned actions){fingers=actions;}
void scroll(float delta,float nx,float ny){table.wheel(delta,{nx*width,ny*height});}
void mapContact(uintptr_t id,int phase,float nx,float ny){table.contact(id,phase,{nx*width,ny*height});}
void release(){
    for(int i=0;i<2;i++){sg_destroy_view(charts[i]);sg_destroy_image(maps[i]);}
    sg_destroy_sampler(chartSampler);
    sg_destroy_pipeline(pipe);sg_destroy_shader(shader);sg_destroy_buffer(buffer);
    sg_destroy_view(view);sg_destroy_image(atlas);sg_destroy_sampler(sampler);
}
}
