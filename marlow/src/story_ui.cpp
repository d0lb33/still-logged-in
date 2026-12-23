#include "story_ui.hpp"
#include "drive_pad.hpp"
#include "characters.hpp"
#include "settings.hpp"
#ifdef __APPLE__
#include <TargetConditionals.h>
#include <CoreText/CoreText.h>
// Nobody has to name these for the linker.
__asm__(".linker_option \"-framework\", \"CoreText\"");
__asm__(".linker_option \"-framework\", \"CoreGraphics\"");
__asm__(".linker_option \"-framework\", \"CoreFoundation\"");
#endif
#include "story_ui.glsl.h"
#include "assets.hpp"
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstring>
#include <deque>
#include <functional>
#include <map>
#include <optional>
#include <set>
#include <stdexcept>
#include <vector>

namespace storyui {
namespace {
using namespace story;
using std::string;
using std::max;
using std::min;
using std::to_string;
using Color=uint32_t; // RRGGBBAA
// The inks of the Swift phone (PhoneStyle.swift).
constexpr Color cream=0xefe1c6ff, amber=0xe3a857ff, soft=0xb9aba6ff, letters=0xeceaefff, dim=0x9c99a5ff,
    rule=0xffffff1a, white=0xffffffff, ink=0x070609ff;
enum Font { body,bold,serif,mono,medium,round,heavy };
constexpr int faces=7;
// The sheet of letters: seven faces of 128 places each, and under them the figures
// of a large clock.
constexpr float sheetWide=2048,sheetHigh=2560,bigSize=210,bigTop=2240;
struct Vtx {float x,y,u,v,dx,dy,w,h,r,mode; Color c;};
struct Rect {
    float x,y,w,h;
    bool has(float a,float b)const{return a>=x && b>=y && a<=x+w && b<=y+h;}
    bool same(const Rect& b)const{return x==b.x && y==b.y && w==b.w && h==b.h;}
};
struct Target {Rect rect{}; Input input;};
constexpr int pageLevels=4;
// What is seen of the page, from which corner on.
struct Cut {
    Rect inner{0,0,handset::pageW,handset::pageH},card=inner;
    float r=0;
    size_t from=0;
    bool same(const Cut& c)const{return inner.same(c.inner) && card.same(c.card) && r==c.r && from==c.from;}
};
// The picture on one of the two phones.
struct Glass {
    sg_image image{};
    sg_view view{},level[pageLevels]{};
    sg_buffer buffer{};
    int w=0,h=0,as=-1;
    float painted=-9,mean[3]{.3f,.35f,.45f};
    std::vector<Vtx> drawn;
    std::vector<Cut> cuts;
};
struct {
    sg_image fonts{},photos{};
    sg_view fontView{},photoView{};
    sg_pipeline pipe{},pagePipe{};
    sg_buffer buffer{};
    sg_shader shader{};
    sg_sampler sampler{};
    Glass glass[2]; // Jules's, Maya's
    float widths[faces*128]{},spread[faces][52]{},big[11]{};
    bool system=false; // the letters of the device itself
    std::vector<Vtx> mesh,page;
    std::vector<Cut> cuts;
    std::vector<Target> hits;      // on the picture
    std::vector<unsigned char> wave,small; // small: the photographs, 64 across
    size_t painted=0,sent=0;       // how often a page was laid out, and how often it was drawn
} art;
// What the story waits for on the glass, if it does.
enum class Face { none,dash,call,line,lock,pad,ring,tape,notes,pieces };
struct ScreenState {
    bool confirm=false, held=false;
    uintptr_t finger=0,glassFinger=0;
    bool touching=false;       // a finger on the glass
    float touch[2]{},touched=-9,landed=-9;
    float press=0,quiet=0;
    bool tracking=false;
    Target target{};
    float start=0,previous=0,clock=0,step=0,fade=0,ripple=99,title=0,raised=0,choices=0;
    int rings=0;
    double cursor=0,grab=0;
    Screen last=Screen::none;
    State now;                 // as it was drawn, for fingers
    float quad[4][2]{};
    bool quadSeen=false;
    // the plain letters for whom the glass does not answer
    bool helping=false;
    int reading=0; // the line of the page VoiceOver is at
    float idle=0,lost=0,helpHigh=0;
    string mark,read;
    Face before=Face::none;
} ui;
constexpr size_t capacity=60000,pageCapacity=30000;
float W=852,H=393,top,bottom,left,right,margin,mid,minHit;
bool wide=true;
float clipTop,clipBottom;
float faint=1;        // everything drawn now is this much there
bool onGlass=false,turned=false; // on the phone's page; and that lying on its side
struct Fold { float k=1,x=0,y=0; } fold; // a part of the page that slides or shrinks
Cut cut;
void cutHere(){
    cut.from=art.mesh.size();
    if(!art.cuts.empty() && art.cuts.back().from==cut.from)art.cuts.back()=cut;
    else art.cuts.push_back(cut);
}
float glyphBlur=0,grey=0;       // letters out of focus, for their shadows; how little colour there is
std::vector<handset::Spot>* noting=nullptr;
float samples[72][3];
Color alpha(Color c,float f){return (c&0xffffff00u)|unsigned((c&255)*std::clamp(f,0.f,1.f));}
Color native(Color c){
    if(grey>0){
        const float g=.2126f*(c>>24)+.7152f*((c>>16)&255)+.0722f*((c>>8)&255);
        Color q=c&255;
        for(int k=8;k<32;k+=8)q|=Color(((c>>k)&255)*(1-grey)+g*grey)<<k;
        c=q;
    }
    c=alpha(c,faint);return (c>>24)|((c>>8)&0xff00u)|((c<<8)&0xff0000u)|(c<<24);}
void place(Vtx& v,float x,float y){
    x=fold.x+x*fold.k;y=fold.y+y*fold.k;
    if(turned){v.x=1-2*y/H;v.y=1-2*x/W;} // its left end is the top of the phone
    else{v.x=2*x/W-1;v.y=1-2*y/H;}
}
// What the page looks like as a whole, at 6 by 12 places: the light it throws on a hand.
void taste(Rect b,Color c,float mode,Rect uv,Color end){
    b={fold.x+b.x*fold.k,fold.y+b.y*fold.k,b.w*fold.k,b.h*fold.k};
    for(int i=0;i<72;i++){
        float x=(i%6+.5f)/6,y=(i/6+.5f)/12;
        x*=turned?H:W;y*=turned?W:H;
        if(turned){float q=x;x=y;y=H-q;}
        if(!b.has(x,y) || (!turned && !(cut.inner.has(x,y) && cut.card.has(x,y))))continue;
        float t=(y-b.y)/b.h,a=((c&255)*(1-t)+(end&255)*t)/255*faint*(mode==0?(glyphBlur>0?0:.3f):mode==4?0:1);
        for(int k=0;k<3;k++){
            int shift=24-8*k;
            float v=(((c>>shift)&255)*(1-t)+((end>>shift)&255)*t)/255;
            if(mode==2 && !art.small.empty()){
                int px=std::clamp(int((uv.x+uv.w*(x-b.x)/b.w)*64),0,63),py=std::clamp(int((uv.y+uv.h*t)*48),0,47);
                v*=art.small[(py*64+px)*4+k]/255.f;
            }
            samples[i][k]+=(v-samples[i][k])*a;
        }
    }
}
void quad(Rect b,Color c,float r=0,float mode=1,Rect uv={},Color end=0){
    if(b.w<=0 || b.h<=0)return;
    float t=0,low=1;
    if(!onGlass){
        if(b.y>=clipBottom || b.y+b.h<=clipTop)return;
        t=max(0.f,(clipTop-b.y)/b.h);low=min(1.f,(clipBottom-b.y)/b.h);
    }else if(faint<=.002f)return;
    else if(!turned){ // the shader cuts it at the very edge; here only what is not seen at all
        const float x=fold.x+b.x*fold.k,y=fold.y+b.y*fold.k,w=b.w*fold.k,h=b.h*fold.k;
        if(x>=cut.inner.x+cut.inner.w || y>=cut.inner.y+cut.inner.h || x+w<=cut.inner.x || y+h<=cut.inner.y)return;
    }
    if(!end)end=c;
    if(onGlass)taste(b,c,mode,uv,end);
    auto v=[&](float a,float d,Color color){
        Vtx q{0,0,uv.x+a*uv.w,uv.y+d*uv.h,(a-.5f)*b.w,(d-.5f)*b.h,b.w*.5f,b.h*.5f,r,mode,native(color)};
        place(q,b.x+b.w*a,b.y+b.h*d);
        return q;
    };
    auto a=v(0,t,c),b1=v(1,t,c),c1=v(1,low,end),d=v(0,low,end);
    art.mesh.insert(art.mesh.end(),{a,b1,c1,a,c1,d});
}
void ring(float x,float y,float r,float w,Color c){quad({x-r,y-r,2*r,2*r},c,r,4,{w,0,0,0});}
int glyph(const string& s,size_t& i){
    unsigned char c=s[i++];
    if(c>=32 && c<=126)return c-32;
    size_t a=i-1;
    while(i<s.size() && (s[i]&0xc0)==0x80)++i;
    static const char* special[]={"’","‘","“","”","–","—","…","·","•","é","É","à","ñ"};
    for(int j=0;j<13;++j)if(s.compare(a,i-a,special[j])==0)return 95+j;
    return 0;
}
// Small letters stand further apart than their large drawings do.
float spacing(int font,float size){
    float x=std::clamp(size,0.f,51.f);
    int i=int(x);
    return art.spread[font][i]+(art.spread[font][i+1]-art.spread[font][i])*(x-i);
}
// The hour, written large, has figures of its own.
bool large(const string& s,float size,int f){
    return f==round && size>32 && s.find_first_not_of("0123456789:")==string::npos;
}
float width(const string& str,float size,int font=body,float track=0){
    float w=0;
    if(large(str,size,font)){
        for(char c:str)w+=art.big[c==':'?10:c-'0']*size/bigSize;
        return w;
    }
    track+=spacing(font,size);
    for(size_t i=0;i<str.size();)w+=art.widths[font*128+glyph(str,i)]*size/52+track;
    return w;
}
// Vertical centre, horizontal anchor from zero (left) to one (right).
void text(float x,float y,const string& str,float size,Color c=cream,int f=body,float anchor=.5f,float track=0){
    x-=width(str,size,f,track)*anchor;
    if(large(str,size,f)){
        const float k=size/bigSize;
        for(char ch:str){
            const int n=ch==':'?10:ch-'0';
            quad({x-8*k,y+19*size/52-170*k,180*k,192*k},c,glyphBlur,0,{n*180/sheetWide,bigTop/sheetHigh,180/sheetWide,192/sheetHigh});
            x+=art.big[n]*k;
        }
        return;
    }
    track+=spacing(f,size);
    float k=size/52;
    for(size_t i=0;i<str.size();){
        int n=f*128+glyph(str,i);
        if(n%128)quad({x-5*k,y-36*k,64*k,80*k},c,glyphBlur,0,{(n%32)*64/sheetWide,(n/32)*80/sheetHigh,64/sheetWide,80/sheetHigh});
        x+=art.widths[n]*k+track;
    }
}
// Letters that lie straight on the picture carry a little night with them.
void lit(float x,float y,const string& str,float size,Color c,int f=body,float anchor=.5f,float track=0){
    for(auto o:{std::pair<float,float>{0,1.2f},{1.2f,0},{-1.2f,0},{0,-.8f},{0,2.6f}})
        text(x+o.first,y+o.second,str,size,alpha(0x0000008c,(c&255)/255.f),f,anchor,track);
    text(x,y,str,size,c,f,anchor,track);
}
using Lines=std::vector<string>;
Lines wrap(const string& str,float w,float size,int f=body,float first=0){
    Lines out;
    string line;
    auto room=[&]{return out.empty()?w-first:w;};
    for(size_t i=0;i<str.size();){
        size_t j=str.find_first_of(" \n",i);
        string word=str.substr(i,j-i);
        if(!line.empty() && width(line+" "+word,size,f)>room()){out.push_back(line);line.clear();}
        if(!line.empty())line+=" ";
        line+=word;
        if(j==string::npos)break;
        if(str[j]=='\n'){out.push_back(line);line.clear();}
        i=j+1;
    }
    if(!line.empty())out.push_back(line);
    return out;
}
void lines(float x,float y,const Lines& rows,float size,Color c=cream,float anchor=.5f){
    y-=float(int(rows.size())-1)*size*.66f;
    for(auto& row:rows){text(x,y,row,size,c,body,anchor);y+=size*1.32f;}
}
void target(Rect b,Input in){
    float dx=max(0.f,minHit-b.w),dy=max(0.f,minHit-b.h);
    art.hits.push_back({{b.x-dx*.5f,b.y-dy*.5f,b.w+dx,b.h+dy},in});
}
// Portable icons are drawn in a 24-point box with round stroke ends. This
// keeps the same optical weight on high-DPI screens without a platform font.
enum class Icon { none,play,pause,next,previous,down,up,backspace,call,hang,handset,
                  wave,compass,home,torch,arrow,settings,chat,restart,check,back,forward,crank,battery,bird,
                  receiver,dial,person,reels,speaker,wheel,downward };
void stroke(float x,float y,float a,float b,float weight,Color color){
    const float dx=a-x,dy=b-y,len=std::hypot(dx,dy);
    if(len==0)return;
    const auto origin=art.mesh.size();
    const float ox=(x+a)/2,oy=(y+b)/2;
    quad({ox-(len+weight)/2,oy-weight/2,len+weight,weight},color,weight/2);
    for(size_t i=origin;i<art.mesh.size();i++){
        auto& v=art.mesh[i];
        place(v,ox+(v.dx*dx-v.dy*dy)/len,oy+(v.dx*dy+v.dy*dx)/len);
    }
}
void three(handset::P2 a,handset::P2 b,handset::P2 c,Color color){
    for(auto p:{a,b,c}){
        Vtx v{0,0,0,0,0,0,1,1,0,1,native(color)};
        place(v,p.x,p.y);
        art.mesh.push_back(v);
    }
}
// A ring that is higher than it is wide, w thick all round.
void oval(float x,float y,float rx,float ry,float w,Color c){
    for(int i=0;i<36;i++){
        const float a=i*.1745329f,b=a+.1745329f;
        stroke(x+rx*std::cos(a),y+ry*std::sin(a),x+rx*std::cos(b),y+ry*std::sin(b),w,c);
    }
}
void symbol(Icon icon,float cx,float cy,float size,Color color){
    // The finer ones are drawn on the sheet of letters: tools/cook_phone.py.
    static const Icon signs[]={Icon::call,Icon::hang,Icon::receiver,Icon::dial,Icon::person,Icon::reels,Icon::speaker,Icon::wheel,
                               Icon::chat,Icon::backspace,Icon::play,Icon::next,Icon::previous};
    for(int i=0;i<int(std::size(signs));i++)if(signs[i]==icon){
        const int n=heavy*128+108+i;
        const float w=size*64/52,h=size*80/52;
        quad({cx-w/2,cy-h/2,w,h},color,0,0,{(n%32)*64/sheetWide,(n/32)*80/sheetHigh,64/sheetWide,80/sheetHigh});
        return;
    }
    float k=size/24;
    auto line=[&](float x,float y,float a,float b,float weight=2.f){
        stroke(cx+(x-12)*k,cy+(y-12)*k,cx+(a-12)*k,cy+(b-12)*k,weight*k,color);
    };
    auto disk=[&](float x,float y,float r,Color c){quad({cx+(x-12-r)*k,cy+(y-12-r)*k,2*r*k,2*r*k},c,r*k);};
    switch(icon){
    case Icon::pause:line(8,5,8,19,4.3f);line(16,5,16,19,4.3f);break;
    case Icon::back:line(16,3,7,12,2.7f);line(7,12,16,21,2.7f);break;
    case Icon::forward:line(8,3,17,12,2.7f);line(17,12,8,21,2.7f);break;
    case Icon::arrow:line(4,12,20,12);line(14,6,20,12);line(14,18,20,12);break;
    case Icon::down:line(4,8,12,16,3.2f);line(12,16,20,8,3.2f);break;
    case Icon::up:line(5,15,12,8);line(12,8,19,15);break;
    case Icon::check:line(4,12,10,18);line(10,18,20,6);break;
    case Icon::handset:{
        // The first of its kind: a long glass, a slot over it and a round button under it.
        const Color glass=alpha(0x18191dff,.7f*(color&255)/255.f);
        quad({cx-6.75f*k,cy-10.9f*k,13.5f*k,21.8f*k},color,2.4f*k);
        quad({cx-5*k,cy-7.3f*k,10*k,14.6f*k},glass,.3f*k);
        quad({cx-2.05f*k,cy-9.55f*k,4.1f*k,.95f*k},glass,.47f*k);
        quad({cx-.95f*k,cy+7.95f*k,1.9f*k,1.9f*k},glass,.95f*k);break;}
    case Icon::wave:line(3,10,3,14);line(8,5,8,19);line(13,2,13,22);line(18,7,18,17);line(22,10,22,14);break;
    case Icon::torch:quad({cx-6*k,cy-10*k,12*k,3.4f*k},color,1.3f*k);
        for(int i=0;i<5;i++)quad({cx-(5.6f-.62f*i)*k,cy+(-5.4f+i)*k,2*(5.6f-.62f*i)*k,1.15f*k},color,.3f*k);
        quad({cx-3*k,cy-1*k,6*k,11.4f*k},color,1.3f*k);disk(12,14.4f,1.15f,alpha(0x18191dff,(color&255)/255.f));break;
    case Icon::downward:line(12,3.4f,12,20.6f,2.2f);line(5,13.6f,12,20.6f,2.2f);line(19,13.6f,12,20.6f,2.2f);break;
    case Icon::home:line(2,11,12,3);line(12,3,22,11);line(5,9,5,20);line(19,9,19,20);line(5,20,19,20);break;
    case Icon::compass:line(3,10,21,3);line(21,3,14,21);line(14,21,11,13);line(11,13,3,10);break;
    case Icon::settings:
        for(int i=0;i<3;i++){float y=5+7*i,x=i==1?15:8;line(3,y,21,y,1.6f);disk(x,y,2.7f,color);}break;
    case Icon::restart:
        for(int i=0;i<16;i++){float a=3.72f+.327f*i;line(12+8*std::cos(a),12+8*std::sin(a),12+8*std::cos(a+.327f),12+8*std::sin(a+.327f));}
        line(4,3,4,9);line(4,9,10,9);break;
    case Icon::crank:line(20,4,20,11);line(20,11,5,11);line(5,11,10,6);line(5,11,10,16);break; // down and round
    case Icon::battery:quad({cx-12*k,cy-6*k,21*k,12*k},color,3*k,4,{1.4f*k,0,0,0});line(22.5f,11,22.5f,13,1.6f);break;
    case Icon::bird:
        // A round pale head that looks to the left, as the telephones draw it.
        disk(4.6f,15.2f,1.7f,0xc9ced6ff);disk(6.2f,14.6f,2.1f,0xc9ced6ff);disk(13.6f,12.6f,8.4f,0x6f9fb0ff);disk(13.9f,11.6f,7.5f,0xa9ccd6ff);disk(14.4f,10.4f,5.4f,0xdceaeeff);
        disk(9.4f,11.8f,1.9f,0x15181dff);disk(9,11.2f,.6f,0xffffffff);break;
    default:break;
    }
}
// How a thing looks while a finger is on it.
float pressure(Rect box){return ui.held && ui.target.rect.has(box.x+box.w/2,box.y+box.h/2) &&
    std::abs(ui.target.rect.x+ui.target.rect.w*.5f-box.x-box.w*.5f)<1?ui.press:0;}
#include "menu.inl"

const Story* watched=nullptr;
#include "phone_pages.inl"
// For a reader of the screen: every word and button drawn over the picture this
// frame, by the names the native game gives them.
struct Aloud {string name;Rect box;Input go;bool button=false,on=true;int line=-1;};
std::vector<Aloud> aloud;
void says(const string& name,Rect box){if(ui.now.spoken && !name.empty())aloud.push_back({name,box});}
void offers(const string& name,Rect box,Input go,bool on=true){if(ui.now.spoken)aloud.push_back({name,box,go,true,on});}
// What can be pressed on the glass now, for the plain letters.
std::vector<const handset::Spot*> offered(){
    std::vector<const handset::Spot*> all;
    auto& sh=mind.of(mind.her);
    const string l=sh.layer();
    for(auto& q:sh.spots)if(q.act.kind==handset::Act::tap && (q.layer==l || q.layer=="bar"))all.push_back(&q);
    return all;
}
Face facing(const State& st,const Story& s){
    if(s.black)return Face::none;
    if(s.showing)return Face::pieces;
    if(s.incoming)return s.picked?Face::none:Face::ring;
    if(s.screen==Screen::maya)return !s.s.unlocked?(mind.asking?Face::pad:Face::lock):s.page==Page::tape?Face::tape:Face::notes;
    if(s.screen==Screen::jules)return s.line==Line::idle?Face::call:Face::line;
    if(s.line==Line::calling)return Face::line;
    return st.parked && s.canPhone() && !s.hint.empty() && !s.choices?Face::dash:Face::none;
}
// Nobody may be stuck because a touch did not land, or because a hand could not be
// read: then the same things stand beside it in plain letters. They come when the
// glass cannot work, after many touches that met nothing, and after a long minute
// in which nothing happened at all.
void attend(const State& st,const Story& s,float dt){
    const Face p=facing(st,s);
    auto& sh=mind.of(mind.her);
    const string now=to_string(int(p))+"/"+to_string(int(s.line))+s.digits+(s.playing?"p":"")+sh.layer()+sh.tab+"/"+to_string(s.playing?0:int(s.t));
    if(now!=ui.mark || sh.finger){
        if(now!=ui.mark && ui.helping)sh.forget();
        if(sh.layer()+sh.thread!=ui.read){ui.read=sh.layer()+sh.thread;ui.reading=0;}
        ui.mark=now;ui.idle=0;
    }
    ui.idle=s.playing || s.speaking || st.rolling?0:ui.idle+dt;
    ui.lost=p!=Face::none && st.held && !st.up?ui.lost+dt:0;
    bool on=p!=Face::none && p==ui.before && ui.helping;
    if(p!=Face::none){
        // For VoiceOver they are always there: the glass cannot be felt.
        if(st.spoken && ui.lost<=3)on=p!=Face::dash && (p!=Face::line || st.held);
        else if(ui.lost>3)on=true;
        // the phone has its own button on the dash, and its own buttons on the glass
        else if(p!=Face::line && p!=Face::dash && (sh.missed>=6 || (ui.idle>60 && !sh.worked)))on=true;
    }
    ui.before=p;ui.helping=on;
}

// MARK: over the picture

// What lies over the picture at the wheel: the pedals and buttons, the pause
// button, the phone's own button, and the map.
constexpr float mapKey=50;
Rect wheelKey(const State& st){
    if(!st.touch)return {W-right-68,H-bottom-60,mapKey,mapKey};
    const PadLayout pad{W,H,{top,right,bottom,left}};
    return {pad.right-mapKey,pad.viewY-87,mapKey,mapKey}; // over the button for the view
}
void keep(const State& st,std::vector<handset::Kept>& all){
    if(st.touch){
        for(auto& q:PadLayout{W,H,{top,right,bottom,left}}.taken())all.push_back({q.x0,q.y0,q.x1,q.y1});
        all.push_back({0,0,max(left,16.f)+120,top+134}); // the map
        if(!wide && st.rolling)all.push_back({0,0,W,top+128});
        const Rect k=wheelKey(st);
        all.push_back({k.x,k.y,k.x+k.w,k.y+k.h});
    }
    all.push_back({W-right-68,top+10,W-right-18,top+60});
}

handset::Seat seatOf(const State& st){
    const float box[]={W,H},edge[]={top,right,bottom,left};
    static std::vector<handset::Kept> kept;
    kept.clear();
    if(st.wheel)keep(st,kept);
    return handset::seat(box,edge,st.corner,st.side,st.wheel,st.rolling,kept);
}
// The left edge of the phone in the hand.
float beside(const State& st){const auto q=seatOf(st);return q.x-q.longs*.25f;}
// What is said. The name and the words are one sentence, set in the middle.
float said(float cx,float y,float w,const Subtitle& q,bool down){
    constexpr float size=20,small=13,high=24.5f;
    const string who=q.name();
    float name=who.empty()?0:width(who+"   ",small,bold);
    auto rows=wrap(q.text,w-24,size,medium,name);
    if(rows.empty())return 0;
    float widest=0;
    for(size_t i=0;i<rows.size();i++)widest=max(widest,width(rows[i],size,medium)+(i?0:name));
    float h=rows.size()*high+12;
    if(!down)y-=h;
    says(who.empty()?q.text:who+"   "+q.text,{cx-widest/2-12,y,widest+24,h});
    quad({cx-widest/2-12,y,widest+24,h},0x00000080,8);
    float at=y+6+high/2;
    for(size_t i=0;i<rows.size();i++){
        float x=cx-(width(rows[i],size,medium)+(i?0:name))/2;
        if(!i && name>0){lit(x,at+1.5f,who,small,amber,bold,0);x+=name;}
        lit(x,at,rows[i],size,cream,medium,0);
        at+=high;
    }
    return h;
}
float advice(float cx,float y,float w,const string& hint,bool down){
    auto rows=wrap(hint,w,16,medium);
    float h=rows.size()*20.f;
    if(!down)y-=h;
    says(hint,{cx-w/2,y,w,h});
    for(auto& r:rows){lit(cx,y+10,r,16,alpha(cream,.92f),medium);y+=20;}
    return h;
}
float overheard(float cx,float y,const string& caption,float w,bool down){
    auto rows=wrap(caption,w-20,13);
    float widest=0;
    for(auto& r:rows)widest=max(widest,width(r,13));
    float h=rows.size()*16.f+8;
    if(!down)y-=h;
    says(caption,{cx-widest/2-10,y,widest+20,h});
    quad({cx-widest/2-10,y,widest+20,h},0x00000080,min(12.f,h/2));
    float at=y+12;
    for(auto& r:rows){text(cx,at,r,13,alpha(cream,.85f));at+=16;}
    return h;
}
// The left side of the phone on the dash. What there is to answer ends before it.
float dash(){return max(0.f,W*.5f-H*.262f+8-right);}
// The driving buttons stand at least 14 points from the edge of the glass. On a
// phone without a lower inset the answers go up by as much, clear of the door's.
float raised(const State& st){return st.wheel && !st.held && st.touch && !wide?max(0.f,14-bottom):0;}
// Beside the phone while one is up, never on it.
void words(const State& st,const Story& s,bool room){
    const auto seat=seatOf(st);
    const bool by=st.held && (wide || st.wheel) && !st.side,asked=s.choices && !s.showing;
    // At the wheel advice stands at the top: below it are the dials, the buttons and what is said.
    const bool high=st.wheel && !st.held;
    Subtitle q=!s.subtitle.text.empty()?s.subtitle:s.choices?s.standing:Subtitle{},heard;
    if(st.held && s.playing){
        heard=recording().line(s.t);
        if(!heard.text.empty())heard.on="on the recording";
    }
    const bool tip=heard.text.empty() && s.subtitle.text.empty() && !s.choices && !s.tip.empty();
    if(high && tip)advice(W/2,top+(wide?16:70),wide?330:240,s.tip,true);
    float x0=left,x1=W-right,limit=520,low;
    if(st.side){x0+=60;x1-=60;limit=560;}
    else if(by){x0+=wide?16:14;limit=min(330.f,beside(st)-left-34);x1=x0+limit;}
    else if(s.choices && wide){x0+=74;x1-=dash();}
    else{float m=wide?W*.18f:28;x0+=m;x1-=m;}
    const float w=max(120.f,min(limit,x1-x0)),cx=(x0+x1)/2;
    if(st.side){ // over the phone on its side
        float y=top+14;
        if(!s.caption.empty())y+=overheard(cx,y,s.caption,w,true)+8;
        if(!q.text.empty())y+=said(cx,y,w,q,true)+8;
        if(!heard.text.empty())said(cx,y,w,heard,true);
        else if(tip)advice(cx,y,w,s.tip,true);
        return;
    }
    const float foot=ui.helping && st.held?ui.helpHigh:0;
    if(asked)low=(wide?142:294)+raised(st)+(st.held && beside(st)-left-(wide?74:14)<290?76:0);
    else if(st.held && st.wheel)low=max(wide?96.f:226.f,foot+10);
    else if(st.held)low=max(wide?96.f:max(14.f,(H-seat.y-seat.longs/2-64)/2-bottom),foot>0?foot+10:0);
    else low=room?84:wide?26:168;
    float y=H-bottom-low;
    if(!heard.text.empty())y-=said(cx,y,w,heard,false)+8;
    else if(tip && !high)y-=advice(cx,y,w,s.tip,false)+8;
    if(!q.text.empty())y-=said(cx,y,w,q,false)+8;
    if(!s.caption.empty())overheard(cx,y,s.caption,w,false);
}
void button(Rect hit,const string& label,Input action,Icon icon=Icon::none){
    float push=pressure(hit);
    quad(hit,alpha(0x00000070,1+push),min(hit.h/2,25.f));
    float g=icon==Icon::none?0:18,w=width(label,15,bold),x=hit.x+(hit.w-w-g-(g?7:0))/2;
    if(g){symbol(icon,x+g/2,hit.y+hit.h/2,g,cream);x+=g+7;}
    text(x,hit.y+hit.h/2,label,15,alpha(cream,1-.4f*push),bold,0);
    target(hit,action);
}
// One small kind of button for all that has no place in the world. They step
// back when they are left alone.
void smallKey(float x,float y,Input in,Icon icon){
    Rect box{x,y,50,50};
    float push=pressure(box),k=1-.38f*std::clamp((ui.quiet-4)/.8f,0.f,1.f);
    quad(box,alpha(0x00000052,k),25);
    symbol(icon,x+25,y+26.5f,20,alpha(0x000000ff,k*.4f));
    symbol(icon,x+25,y+25,20,alpha(cream,k*(1-.4f*push)));
    target(box,in);
}
void dusk(Rect b,float a=.42f){quad({b.x-14,b.y-14,b.w+28,b.h+28},alpha(0x000000ff,a),22,5);}
void word(Rect b,const string& label,float size,Input in,Color c=amber){
    float push=pressure(b);
    float fit=min(size,size*(b.w-8)/max(1.f,width(label,size,bold)));
    lit(b.x+b.w/2,b.y+b.h/2,label,max(size*.75f,fit),alpha(c,1-.4f*push),bold);
    target(b,in);
}
// Three answers to anything. They wait, in the same quiet letters as what he said:
// clear of the wheel, of the pedals and of the phone in the hand.
void answers(const State& st){
    const float in=st.held?(wide?74:14):0; // clear of the horn
    const float space=st.held?beside(st)-left-in:372;
    const bool narrow=space<290;
    float x0=left+(st.held && wide?in:wide?74:st.held?10:0),x1=W-right-(wide && !st.held?dash():0),w=min({372.f,space,x1-x0});
    w=max(w,min(st.held?116.f:150.f,W-left-right));
    if(st.held && x0+w>beside(st))x0=max(left+10,beside(st)-w);
    float x=st.held?x0:std::clamp((x0+x1-w)/2,left,W-right-w);
    const float low=H-bottom-(wide?80:226)-raised(st);
    // At the wheel of an upright phone the phone's own button stands at the same
    // height. The answers end before it, or the last one would lie under it.
    if(st.wheel && !st.held && st.touch){
        const Rect k=wheelKey(st);
        if(low>k.y && low-56<k.y+k.h && x+w>k.x-6){w=min(w,k.x-6-left);x=k.x-6-w;}
    }
    const std::pair<const char*,Action> all[]={{"Let it go",Action::go},{"Press",Action::press},{"Play it to him",Action::play}};
    dusk({x,low-(narrow?132:56),w,narrow?132.f:56.f});
    for(int i=0;i<3;i++){
        const Rect b=narrow?Rect{x,low-132+44*i,w,44}:Rect{x+w*i/3,low-56,w/3,56};
        word(b,all[i].first,17,all[i].second);
        offers(all[i].first,b,all[i].second);
    }
}
// The same buttons as on the glass, in plain letters beside it, or at the foot of
// the picture when there is no room there.
std::vector<string> plainKeys;
void plain(const State& st,const Story& s,Face p){
    struct One {string name;Input go;bool on=true;string full="";};
    std::vector<One> all;
    plainKeys.clear();
    if(p==Face::dash)all.push_back({"Pick up the phone",Action::phone});
    else{
        for(auto* q:offered()){
            all.push_back({q->name.substr(0,q->name.find(", ")),Input(Cmd::offer,int(plainKeys.size())),q->on,q->name});
            plainKeys.push_back(q->id);
        }
        const string l=mind.of(mind.her).layer();
        if(l.rfind("list",0)==0 || l.rfind("deep",0)==0)all.push_back({"Home",Input(Cmd::offer,-1)});
        if(!s.incoming)all.push_back({"Put it away",Cmd::lower});
    }
    const bool by=st.held && wide && !st.side,pad=p==Face::pad;
    const float w=min(460.f,min(W-left-right,by?max(270.f,beside(st)-left-20):460.f)),x=by?left+6:left+(W-left-right-w)/2;
    const int cols=pad?6:max(1,min(int(all.size()),int((w-16+2)/112))),rows=(int(all.size())+cols-1)/cols;
    // For VoiceOver the words on the page as well, as far as there is room: they
    // move along with the line that is read.
    struct Row {string text;int line;};
    std::vector<Row> lines;
    std::vector<std::pair<int,int>> parts; // of each line: its first row, how many
    if(st.spoken)for(auto& t:reading(s,mind.of(mind.her),mind.her)){
        const auto cut=wrap(t,w-16,16);
        parts.push_back({int(lines.size()),int(cut.size())});
        for(auto& r:cut)lines.push_back({r,int(parts.size())-1});
    }
    const int seen=min(6,int(lines.size()));
    const float page=seen*21.f;
    ui.helpHigh=rows*46.f+(pad?20:0)+page;
    float y=H-bottom-(p==Face::dash || (p==Face::line && !st.held)?(wide?84:226):6)-ui.helpHigh;
    dusk({x,y,w,ui.helpHigh},.5f);
    if(pad){lit(x+w/2,y+10,to_string(s.digits.size())+" of 4 numbers",13,alpha(cream,.8f));
        says(to_string(s.digits.size())+" of 4 numbers",{x,y,w,20});y+=20;}
    if(seen){
        const int from=ui.reading<int(parts.size())?min(parts[size_t(ui.reading)].first,int(lines.size())-seen):0;
        for(int i=0;i<seen;i++)lit(x+8,y+10.5f+i*21,lines[size_t(from+i)].text,16,cream,body,0);
        const auto all=reading(s,mind.of(mind.her),mind.her);
        for(size_t i=0;i<parts.size();i++){
            const int a=std::clamp(parts[i].first-from,0,seen-1),b=std::clamp(parts[i].first+parts[i].second-from,a+1,seen);
            says(all[i],{x+8,y+a*21,w-16,(b-a)*21.f});aloud.back().line=int(i);
        }
        y+=page;
    }
    for(int i=0;i<int(all.size());i++){
        const Rect b{x+8+(i%cols)*(w-16)/cols,y+(i/cols)*46.f,(w-16)/cols,46};
        const auto& q=all[i];
        offers(q.full.empty()?q.name:q.full,b,q.go,q.on);
        if(pad && (q.name=="Delete" || q.name=="Put it away")){
            symbol(q.name=="Delete"?Icon::backspace:Icon::down,b.x+b.w/2,b.y+23,20,amber);target(b,q.go);
        }else if(q.on)word(b,q.name,16,q.go);
        else lit(b.x+b.w/2,b.y+23,q.name,min(16.f,16*(b.w-8)/max(1.f,width(q.name,16,bold))),alpha(amber,.45f),bold);
    }
}
// The plain letters do what the glass does.
void offer(double n){
    auto& sh=mind.of(mind.her);
    if(n<0)sh.home();
    else if(n<plainKeys.size())for(auto& q:sh.spots)if(q.id==plainKeys[size_t(n)] && q.on && q.act.go){
        auto go=q.act.go;
        go();
        break;
    }
}
// Where a phone or the winder can be touched in the picture itself. A small
// thing far away needs a bigger place to touch than itself.
void things(const State& st,const Story& s){
    if(st.winder && s.window)target({st.winderAt[0]*W-37,st.winderAt[1]*H-37,74,74},Cmd::wind);
    if(!ui.quadSeen)return;
    float x0=1e9f,x1=-1e9f,y0=1e9f,y1=-1e9f;
    for(auto& q:ui.quad){x0=min(x0,q[0]*W);x1=max(x1,q[0]*W);y0=min(y0,q[1]*H);y1=max(y1,q[1]*H);}
    if(!(st.parked || (st.up && st.corner)))return;
    const float w=x1-x0,h=y1-y0,gx=max(7.f,(60-w)/2),gy=max(6.f,(96-h)/2);
    const Rect b{x0-gx,y0-gy,w+2*gx,h+2*gy};
    if(s.line!=Line::calling){target(b,Action::phone);return;}
    const float at=y0+h*(st.parked?.5f:.4f);
    target({b.x,b.y,b.w,at-b.y},Action::phone);
    target({b.x,at,b.w,b.y+b.h-at},st.parked?Input(Cmd::hangCradle):Input(Action::hangUp));
}
void markers(const State& st){
    for(int i=0;i<st.dotCount;i++){
        auto& dot=st.dots[i];
        float x=dot.x*W,y=dot.y*H,r=dot.nearby?4.5f:2.5f;
        quad({x-r-2,y-r-2,r*2+4,r*2+4},0x00000044,r+2);
        quad({x-r,y-r,r*2,r*2},alpha(cream,dot.nearby?.95f:.5f),r);
        if(!dot.nearby)continue;
        ring(x,y,12,1.4f,alpha(cream,.45f));
        lit(x,y+26,dot.label,13,cream);
    }
}
// Rings where a sound comes from, for whoever does not hear it.
void ripples(const Story& s){
    float u=ui.ripple/2.2f;
    if(u<0 || u>=1)return;
    float x=s.side==Side::ahead?W/2:s.side==Side::left?0:W,y=s.side==Side::ahead?0:H*.36f;
    const bool still=prefs::calm();
    for(int k=0;k<(still?1:3);k++){
        float v=still?.35f:u-k*.16f;
        if(v<=0)continue;
        float r=20+v*230,w=still?14:2.5f;
        ring(x,y,r+w/2,w,alpha(amber,(1-(still?u:v))*.6f));
    }
}
#include "closing.inl"
void play(const State& st,const Story& s,const MarlowState& info){
    const bool active=st.mode==Mode::story,room=info.indoors;
    if(active && ui.fade>0)quad({0,0,W,H},alpha(0x000000ff,ui.fade));
    if(active)ripples(s);
    if(active && ui.title>0){
        float size=min(54.f,(W-60)*54/max(1.f,width("STILL LOGGED IN",54,serif,5)));
        text(mid+2.5f,H*.5f,"STILL LOGGED IN",size,alpha(cream,ui.title),serif,.5f,5*size/54);
    }
    if(active)closing(s,ui.step);
    if(active && s.black){
        if(!s.subtitle.text.empty())words(st,s,room);
        return;
    }
    if(active)things(st,s);
    // On the phone the city and the rooms have native letters over them. A phone
    // before the eyes, and what is offered on the move, are drawn here.
    const bool mine=!info.nativeHUD || st.held || (active && s.showing);
    if(!st.held && !info.nativeHUD && room)markers(st);
    if(active){
        if(mine)words(st,s,room);
        if(s.choices && !s.showing && (!info.nativeHUD || st.held))answers(st);
        if(ui.helping)plain(st,s,ui.before);
        const float y=H-bottom-60-(room || !st.touch?0:wide?150:214);
        // It is worth saying only while it helps to hear her.
        if(s.window && !s.wound && s.s.beat==Beat::car && !s.s.declined){
            Rect b{left+18,y-(wide?14:74),118,56};
            float push=pressure(b);
            symbol(Icon::crank,b.x+17,b.y+29.5f,19,0x0000008c);
            symbol(Icon::crank,b.x+17,b.y+28,19,alpha(cream,1-.4f*push));
            lit(b.x+36,b.y+28,"Window",16,alpha(cream,1-.4f*push),bold,0);
            target(b,Cmd::wind);
        }
        // It brings the phone up and sends it back, at the wheel in every view of the car.
        const Input flip=st.held?Input(Cmd::lower):Input(Action::phone);
        if(st.wheel){
            if(s.canPhone() && !s.incoming && !s.closing)smallKey(wheelKey(st).x,wheelKey(st).y,flip,Icon::handset);
        }else if(st.held && s.canPhone() && !s.incoming)smallKey(W-right-68,y,flip,Icon::down);
        if(mine && !st.held && !info.nativeHUD){
            if(s.canPhone() && !st.wheel && !s.incoming && !s.watching && s.line!=Line::calling)smallKey(W-right-68,y,Action::phone,Icon::handset);
            if(s.hasTorch())smallKey(left+18,y,Action::torch,Icon::torch);
        }
    }
    if(info.nativeHUD)return;
    offers("Pause",{W-right-68,top+10,50,50},Cmd::pause);
    if(!st.touch && !room && !st.held && (info.canLeave || info.canEnter) && active)
        button({mid-80,H*.5f+36,160,48},info.driving?"E    Get out":"E    Get in",Cmd::use,Icon::arrow);
    if(!active){
        if(!st.caption.empty())overheard(mid,H-bottom-(room?84:wide?26:168),st.caption,min(520.f,W-56),false);
        if(room)smallKey(left+18,H-bottom-60,Action::torch,Icon::torch);
    }
    smallKey(W-right-68,top+10,Cmd::pause,Icon::pause);
}
// A place in the picture on the glass of the phone, 0...1 from its upper left.
// How far beyond its edges still counts, for a thumb that comes in from there.
bool onto(float nx,float ny,float& u,float& v,bool clip=true){
    if(!ui.quadSeen)return false;
    const auto& q=ui.quad;
    // the flat picture that lands on these four corners, and its inverse
    float dx1=q[1][0]-q[2][0],dx2=q[3][0]-q[2][0],dx3=q[0][0]-q[1][0]+q[2][0]-q[3][0];
    float dy1=q[1][1]-q[2][1],dy2=q[3][1]-q[2][1],dy3=q[0][1]-q[1][1]+q[2][1]-q[3][1];
    float k=dx1*dy2-dx2*dy1;
    if(std::abs(k)<1e-7f)return false;
    float g=(dx3*dy2-dx2*dy3)/k,h=(dx1*dy3-dx3*dy1)/k;
    float a=q[1][0]-q[0][0]+g*q[1][0],b=q[3][0]-q[0][0]+h*q[3][0],c=q[0][0];
    float d=q[1][1]-q[0][1]+g*q[1][1],e=q[3][1]-q[0][1]+h*q[3][1],f=q[0][1];
    float U=(e-f*h)*nx+(c*h-b)*ny+(b*f-c*e),V=(f*g-d)*nx+(a-c*g)*ny+(c*d-a*f),Z=(d*h-e*g)*nx+(b*g-a*h)*ny+(a*e-b*d);
    if(std::abs(Z)<1e-9f)return false;
    u=U/Z;v=V/Z;
    if(!clip)return true;
    const float x=u*handset::pageW,y=v*handset::pageH;
    if(x>=0 && x<=handset::pageW && y>=0 && y<=handset::pageH)return true;
    if(x<=-9 || x>=handset::pageW+9 || y<=-8 || y>=handset::pageH+16)return false;
    if(!ui.now.wheel)return true;
    // never what belongs to a button
    std::vector<handset::Kept> kept;
    keep(ui.now,kept);
    for(auto& q:kept)if(nx*W>=q.x0 && nx*W<=q.x1 && ny*H>=q.y0 && ny*H<=q.y1)return false;
    return true;
}

// MARK: letters

#ifdef __APPLE__
// The device's own letters, as the Swift phone has them, set into the same
// places of the same sheet. Others keep the ones that travel with the game.
void ownLetters(std::vector<unsigned char>& sheet){
    static const char* extra[]={"’","‘","“","”","–","—","…","·","•","é","É","à","ñ"};
    const struct { int face; float weight,optical; CFStringRef design; } want[]={
        {body,0,16,nullptr},{bold,.3f,16,nullptr},{medium,.23f,18,nullptr},
        {mono,.23f,20,CFSTR("NSCTFontUIFontDesignMonospaced")},{round,.3f,52,CFSTR("NSCTFontUIFontDesignRounded")},{heavy,.4f,20,nullptr}};
    CGColorSpaceRef gray=CGColorSpaceCreateDeviceGray();
    CGContextRef c=CGBitmapContextCreate(sheet.data(),2048,size_t(sheetHigh),8,2048,gray,kCGImageAlphaNone);
    CGColorSpaceRelease(gray);
    if(!c)return;
    CTFontRef plain=CTFontCreateUIFontForLanguage(kCTFontUIFontSystem,52,nullptr);
    bool good=plain!=nullptr;
    for(auto& w:want){
        if(!good)break;
        CFMutableDictionaryRef traits=CFDictionaryCreateMutable(nullptr,0,&kCFTypeDictionaryKeyCallBacks,&kCFTypeDictionaryValueCallBacks);
        CFNumberRef weight=CFNumberCreate(nullptr,kCFNumberFloatType,&w.weight),optical=CFNumberCreate(nullptr,kCFNumberFloatType,&w.optical);
        CFDictionarySetValue(traits,kCTFontWeightTrait,weight);
        if(w.design)CFDictionarySetValue(traits,CFSTR("NSCTFontUIFontDesignTrait"),w.design);
        const void *keys[]={kCTFontTraitsAttribute,kCTFontOpticalSizeAttribute},*values[]={traits,optical};
        CFDictionaryRef wish=CFDictionaryCreate(nullptr,keys,values,2,&kCFTypeDictionaryKeyCallBacks,&kCFTypeDictionaryValueCallBacks);
        CTFontDescriptorRef from=CTFontCopyFontDescriptor(plain),to=CTFontDescriptorCreateCopyWithAttributes(from,wish);
        CTFontRef font=CTFontCreateWithFontDescriptor(to,52,nullptr);
        good=font!=nullptr;
        // As far apart as the system sets them at that size, whatever drawing it takes.
        CFDictionaryRef looks=CFDictionaryCreate(nullptr,keys,values,1,&kCFTypeDictionaryKeyCallBacks,&kCFTypeDictionaryValueCallBacks);
        CTFontDescriptorRef own=CTFontDescriptorCreateCopyWithAttributes(from,looks);
        for(int pt=6;good && pt<52;pt++){
            CTFontRef small=CTFontCreateWithFontDescriptor(own,pt,nullptr);
            if(!small)break;
            UniChar n='n';
            CGGlyph g=0;
            CGSize near{},far{};
            if(CTFontGetGlyphsForCharacters(small,&n,&g,1)){
                CTFontGetAdvancesForGlyphs(small,kCTFontOrientationHorizontal,&g,&near,1);
                CTFontGetAdvancesForGlyphs(font,kCTFontOrientationHorizontal,&g,&far,1);
                art.spread[w.face][pt]=float(near.width-far.width*pt/52);
            }
            CFRelease(small);
        }
        CFRelease(looks);CFRelease(own);
        for(int n=0;good && n<108;n++){
            string one=n<95?string(1,char(32+n)):extra[n-95];
            CFStringRef str=CFStringCreateWithCString(nullptr,one.c_str(),kCFStringEncodingUTF8);
            UniChar ch=CFStringGetCharacterAtIndex(str,0);
            CFRelease(str);
            CGGlyph g=0;
            if(!CTFontGetGlyphsForCharacters(font,&ch,&g,1))continue;
            CGSize step;
            CTFontGetAdvancesForGlyphs(font,kCTFontOrientationHorizontal,&g,&step,1);
            int idx=w.face*128+n;
            art.widths[idx]=float(step.width);
            CGRect cell=CGRectMake(idx%32*64,sheetHigh-(idx/32+1)*80,64,80);
            CGContextSaveGState(c);
            CGContextClipToRect(c,cell);
            CGContextSetGrayFillColor(c,0,1);CGContextFillRect(c,cell);
            CGContextSetGrayFillColor(c,1,1);
            CGPoint at=CGPointMake(cell.origin.x+5,cell.origin.y+25); // the line the letters stand on
            CTFontDrawGlyphs(font,&g,&at,1,c);
            CGContextRestoreGState(c);
        }
        if(good && w.face==round){ // the hour, written large
            CTFontRef huge=CTFontCreateWithFontDescriptor(to,bigSize,nullptr);
            for(int n=0;huge && n<11;n++){
                UniChar ch=UniChar(n<10?'0'+n:':');
                CGGlyph g=0;
                CGSize step;
                CTFontGetGlyphsForCharacters(huge,&ch,&g,1);
                CTFontGetAdvancesForGlyphs(huge,kCTFontOrientationHorizontal,&g,&step,1);
                art.big[n]=float(step.width);
                CGRect cell=CGRectMake(n*180,sheetHigh-bigTop-192,180,192);
                CGContextSaveGState(c);
                CGContextClipToRect(c,cell);
                CGContextSetGrayFillColor(c,0,1);CGContextFillRect(c,cell);
                CGContextSetGrayFillColor(c,1,1);
                CGPoint at=CGPointMake(cell.origin.x+8,cell.origin.y+22);
                CTFontDrawGlyphs(huge,&g,&at,1,c);
                CGContextRestoreGState(c);
            }
            if(huge)CFRelease(huge);
        }
        if(font)CFRelease(font);
        CFRelease(to);CFRelease(from);CFRelease(wish);CFRelease(traits);CFRelease(weight);CFRelease(optical);
    }
    if(plain)CFRelease(plain);
    CGContextRelease(c);
    art.system=good;
}
#endif
// A picture and its smaller sizes, one after another.
int halved(std::vector<unsigned char>& px,int w,int h,int n,int levels){
    size_t at=0;
    int made=1;
    for(;made<levels && w>1 && h>1;made++,w/=2,h/=2){
        size_t to=px.size();
        const int x2=w/2,y2=h/2;
        px.resize(to+size_t(x2)*y2*n);
        for(int y=0;y<y2;y++)for(int x=0;x<x2;x++)for(int k=0;k<n;k++){
            auto c=[&](int i,int j){return int(px[at+(size_t(y*2+j)*w+x*2+i)*n+k]);};
            px[to+(size_t(y)*x2+x)*n+k]=(unsigned char)((c(0,0)+c(1,0)+c(0,1)+c(1,1)+2)/4);
        }
        at=to;
    }
    return made;
}
void drop(Glass& g){
    if(g.image.id){
        for(auto& v:g.level)sg_destroy_view(v);
        sg_destroy_view(g.view);sg_destroy_image(g.image);
    }
    g.image={};g.view={};g.w=g.h=0;g.drawn.clear();
}
void remake(Glass& g,int w,int h){
    drop(g);
    sg_image_desc d{};
    d.usage.color_attachment=true;d.width=g.w=w;d.height=g.h=h;
    d.num_mipmaps=pageLevels;d.sample_count=1;d.pixel_format=SG_PIXELFORMAT_RGBA8;d.label="phone page";
    g.image=sg_make_image(d);
    sg_view_desc v{};v.texture.image=g.image;g.view=sg_make_view(v);
    for(int i=0;i<pageLevels;i++){
        v={};v.color_attachment.image=g.image;v.color_attachment.mip_level=i;
        g.level[i]=sg_make_view(v);
    }
    if(sg_query_view_state(g.level[0])!=SG_RESOURCESTATE_VALID)throw std::runtime_error("Phone page failed");
    if(!g.buffer.id){
        sg_buffer_desc b{};b.size=sizeof(Vtx)*pageCapacity;b.usage.write_transient=true;b.label="phone page";
        g.buffer=sg_make_buffer(b);
    }
}
} // namespace

void load(sg_pixel_format format){
    auto data=readAsset("episode.ui");
    constexpr size_t cooked=512,fonts=2048*2048,photos=1536*1536*4;
    if(data.size()!=cooked*4+fonts+photos+14182)throw std::runtime_error("Invalid handset art");
    std::memcpy(art.widths,data.data(),cooked*4);
    auto p=reinterpret_cast<const unsigned char*>(data.data())+cooked*4;
    std::vector<unsigned char> sheet(p,p+fonts);
    sheet.resize(size_t(sheetWide*sheetHigh));
    // The bold face, the large figures and the pictures of the phones: cook_phone.py.
    auto more=readAsset("phone.art");
    constexpr size_t numbers=128+11,strip=2048*512,album=2048*1536*4;
    if(more.size()!=numbers*4+strip+album)throw std::runtime_error("Invalid phone art");
    std::memcpy(art.widths+heavy*128,more.data(),128*4);std::memcpy(art.big,more.data()+128*4,11*4);
    auto m=reinterpret_cast<const unsigned char*>(more.data())+numbers*4;
    std::memcpy(&sheet[size_t(heavy*4*80)*2048],m,2048*320);std::memcpy(&sheet[size_t(bigTop)*2048],m+2048*320,2048*192);
    // Two more cuts where the device has them: until then the nearest there is.
    for(int f:{int(medium),int(round)}){
        const int like=f==medium?body:bold;
        for(int n=0;n<128;n++){
            int a=like*128+n,b=f*128+n;
            art.widths[b]=art.widths[a];
            for(int y=0;y<80;y++)std::memcpy(&sheet[(size_t(b/32)*80+y)*2048+b%32*64],&sheet[(size_t(a/32)*80+y)*2048+a%32*64],64);
        }
    }
#ifdef __APPLE__
    ownLetters(sheet);
#endif
    auto image=[](std::vector<unsigned char>& px,int w,int h,int n,int levels,sg_pixel_format f){
        sg_image_desc im{};im.width=w;im.height=h;im.pixel_format=f;
        im.num_mipmaps=halved(px,w,h,n,levels);im.data={px.data(),px.size()};
        return sg_make_image(im);
    };
    art.fonts=image(sheet,int(sheetWide),int(sheetHigh),1,4,SG_PIXELFORMAT_R8);
    std::vector<unsigned char> pictures(m+strip,m+strip+album);
    art.photos=image(pictures,2048,1536,4,6,SG_PIXELFORMAT_RGBA8);
    art.small.assign(pictures.end()-64*48*4,pictures.end());
    art.wave.assign(p+fonts+photos,p+fonts+photos+14182);
    sg_view_desc v{};v.texture.image=art.fonts;art.fontView=sg_make_view(v);
    v.texture.image=art.photos;art.photoView=sg_make_view(v);
    sg_sampler_desc sd{};sd.min_filter=sd.mag_filter=sd.mipmap_filter=SG_FILTER_LINEAR;
    sd.wrap_u=sd.wrap_v=SG_WRAP_CLAMP_TO_EDGE;
    art.sampler=sg_make_sampler(sd);
    art.mesh.reserve(capacity);
    sg_buffer_desc b{};b.size=sizeof(Vtx)*capacity;b.usage.write_transient=true;
    art.buffer=sg_make_buffer(b);
    sg_pipeline_desc d{};
    d.shader=art.shader=sg_make_shader(story_ui_shader_desc(sg_query_backend()));
    d.colors[0].pixel_format=format;
    d.depth.pixel_format=SG_PIXELFORMAT_NONE;
    auto& blend=d.colors[0].blend;blend.enabled=true;
    blend.src_factor_rgb=SG_BLENDFACTOR_SRC_ALPHA;blend.dst_factor_rgb=SG_BLENDFACTOR_ONE_MINUS_SRC_ALPHA;
    blend.src_factor_alpha=SG_BLENDFACTOR_ONE;blend.dst_factor_alpha=SG_BLENDFACTOR_ONE_MINUS_SRC_ALPHA;
    auto a=d.layout.attrs;
    a[0].format=a[1].format=a[3].format=SG_VERTEXFORMAT_FLOAT2;
    a[2].format=SG_VERTEXFORMAT_FLOAT4;a[4].format=SG_VERTEXFORMAT_UBYTE4N;
    art.pipe=sg_make_pipeline(d);
    d.colors[0].pixel_format=SG_PIXELFORMAT_RGBA8;d.sample_count=1;
    art.pagePipe=sg_make_pipeline(d);
    for(auto q:{art.pipe,art.pagePipe})
        if(sg_query_pipeline_state(q)!=SG_RESOURCESTATE_VALID)throw std::runtime_error("Story UI pipeline failed");
}
sg_view portrait(){return art.photoView;}
void release(){
    for(auto& g:art.glass){drop(g);if(g.buffer.id)sg_destroy_buffer(g.buffer);}
    sg_destroy_pipeline(art.pipe);sg_destroy_pipeline(art.pagePipe);sg_destroy_shader(art.shader);
    sg_destroy_buffer(art.buffer);
    sg_destroy_view(art.fontView);sg_destroy_view(art.photoView);sg_destroy_image(art.fonts);sg_destroy_image(art.photos);
    sg_destroy_sampler(art.sampler);art={};
}
void reset(){ui={};menu={};mind={};art.hits.clear();for(auto& g:art.glass)g.as=-1;}
bool keypad(){return mind.maya.layer()=="pad";}
bool idle(){return !ui.held && !ui.touching && ui.quiet>1.5f && mind.jules.rests() && mind.maya.rests() && mind.shivers<=0;}
handset::Shell& shell(bool m){return mind.of(m);}
void repaint(){for(auto& g:art.glass)g.as=-1;}
int minute(const Story& s,bool maya){return minutes(s,maya);}
Cost cost(){return {unsigned(art.painted),unsigned(art.sent)};}
bool wideTape(){auto& m=mind.maya;return m.app==App::recorder && m.front.goal>.5f && m.depth(App::recorder).goal>.5f;}
void follow(const Story* story,const State& st,float dt){
    watched=story;
    mind.wheel=st.wheel;mind.rolling=st.rolling;mind.side=st.side;
    if(st.held && !mind.hand && story)mind.sour=story->tries; // picked up afresh, it has forgotten the last wrong number
    mind.hand=st.held;mind.her=st.her;
    if(story)followStory(*story,dt);
}
handset::Seat seat(const State& st){return seatOf(st);}
bool hushes(){return ui.now.wheel && ui.now.held && !ui.now.rolling && beside(ui.now)<W*.54f;}
void measure(float* box,float* edge){
    box[0]=W;box[1]=H;
    edge[0]=top;edge[1]=right;edge[2]=bottom;edge[3]=left;
}
bool finger(float* at){
    at[0]=ui.touch[0];at[1]=ui.touch[1];
    return ui.touching;
}
// Which part of a page is seen, for the shader: from its middle, y up. Where it is
// the edge of the glass itself nothing is cut.
static void between(float* q,Rect b){
    float x0=b.x,y0=b.y,x1=b.x+b.w,y1=b.y+b.h;
    if(x0<=0)x0=-99;
    if(y0<=0)y0=-99;
    if(x1>=handset::pageW)x1=handset::pageW+99;
    if(y1>=handset::pageH)y1=handset::pageH+99;
    q[0]=(x0+x1-handset::pageW)/2;q[1]=(handset::pageH-y0-y1)/2;q[2]=(x1-x0)/2;q[3]=(y1-y0)/2;
}
// The page of one phone, laid out as often as it can be seen to change and drawn
// only when it did: far ones five times a second, one before the eyes thirty, or
// fifteen while the car rolls, and the one that lies on a desk twice.
sg_view page(bool maya,int how,float scale,float* mean){
    if(!watched || !art.pagePipe.id)return {};
    const Story& s=*watched;
    auto& g=art.glass[maya];
    auto& sh=mind.of(maya);
    const bool far=how==characters::farPage,desk=how==characters::deskPage;
    const int as=how*2+(sh.wide && !far);
    const int w=int(handset::pageW*scale),h=int(handset::pageH*scale);
    if(w!=g.w || h!=g.h)remake(g,w,h);
    const bool free=!far && !desk && (sh.finger || ui.clock-ui.touched<1.5f || (!sh.rests() && !mind.rolling));
    const float often=far?5:desk?2:free?31:mind.rolling?15:31;
    if(as!=g.as || g.drawn.empty() || ui.clock-g.painted>.92f/often || ui.clock<g.painted){
        g.painted=ui.clock;g.as=as;art.painted++;
        const float hold[]={W,H,mid,clipTop,clipBottom};
        art.mesh.swap(art.page);art.mesh.clear();art.cuts.clear();
        for(auto& q:samples)q[0]=q[1]=q[2]=0;
        W=handset::pageW;H=handset::pageH;mid=W/2;clipTop=0;clipBottom=H;onGlass=true;faint=1;fold={};cut={};
        cutHere();
        std::vector<handset::Spot> spots;
        noting=far || desk?nullptr:&spots;
        phoneFace(s,maya,far);
        if(noting)sh.spots=std::move(spots);
        noting=nullptr;onGlass=turned=false;faint=1;fold={};
        W=hold[0];H=hold[1];mid=hold[2];clipTop=hold[3];clipBottom=hold[4];
        art.mesh.swap(art.page);
        for(int k=0;k<3;k++){
            float sum=0;
            for(auto& q:samples)sum+=q[k]*q[k];
            g.mean[k]=sum/72+.02f;
        }
        const auto& now=art.page;
        const bool same=now.size()==g.drawn.size() && !std::memcmp(now.data(),g.drawn.data(),now.size()*sizeof(Vtx)) &&
            art.cuts.size()==g.cuts.size() && std::equal(art.cuts.begin(),art.cuts.end(),g.cuts.begin(),[](auto& a,auto& b){return a.same(b);});
        if(!now.empty() && now.size()<=pageCapacity && !same){
            g.drawn=now;g.cuts=art.cuts;art.sent++;
            sg_write_buffer_desc write{};write.src.data={now.data(),now.size()*sizeof(Vtx)};write.dst.buffer=g.buffer;
            sg_write_buffer_transient(write);
            sg_bindings b{};b.vertex_buffers[0]=g.buffer;b.views[VIEW_letters]=art.fontView;b.views[VIEW_album]=art.photoView;
            b.samplers[SMP_smoothInk]=art.sampler;
            for(int i=0;i<pageLevels;i++){
                sg_pass pass{};
                pass.attachments.colors[0]=g.level[i];
                pass.action.colors[0].load_action=SG_LOADACTION_CLEAR;
                pass.action.colors[0].clear_value={0,0,0,1};
                pass.label="phone page";
                sg_begin_pass(pass);
                sg_apply_pipeline(art.pagePipe);sg_apply_bindings(b);
                for(size_t k=0;k<g.cuts.size();k++){
                    const auto& c=g.cuts[k];
                    const size_t end=k+1<g.cuts.size()?g.cuts[k+1].from:now.size();
                    if(end<=c.from)continue;
                    page_cut_t u{};
                    between(u.between,c.inner);between(u.card,c.card);
                    if(c.r>0){const Rect q=c.card;u.card[0]=q.x+q.w/2-handset::pageW/2;u.card[1]=handset::pageH/2-q.y-q.h/2;u.card[2]=q.w/2;u.card[3]=q.h/2;}
                    u.cutHow[0]=handset::pageW/2;u.cutHow[1]=handset::pageH/2;u.cutHow[2]=c.r;u.cutHow[3]=1;
                    sg_apply_uniforms(UB_page_cut,sg_range{&u,sizeof u});
                    sg_draw(int(c.from),int(end-c.from),1);
                }
                sg_end_pass();
            }
        }
    }
    if(mean)std::copy_n(g.mean,3,mean);
    return g.view;
}
void cancelTouch(){
    auto& sh=mind.of(mind.her);
    if(sh.finger)sh.up(sh.upright(*sh.finger),0,false);
    ui.touching=false;ui.held=false;menu.velocity=0;menu.drag=0;}
bool opaque(const Story& s){
    return s.black && ui.fade>=1.f;
}
void draw(const State& st,const Story& s,const MarlowState& info,int w,int h,float dt){
    // A point is a point on a phone; a window is read from further away.
    float k=st.touch && st.scale>0?st.scale:min(w/(st.touch?390.f:480.f),h/(st.touch?393.f:560.f));
    minHit=st.touch?44.f:0.f;
    ui.press+=((ui.held && ui.tracking?1.f:0.f)-ui.press)*(1.f-std::exp(-dt*(ui.held?39.f:4.f/MARLOW_RELEASE_SECONDS)));
    W=w/k;H=h/k;mid=W/2;wide=W>H;
    clipTop=0;clipBottom=H;faint=1;
    const Edges e=!st.touch?Edges{6,0,8,0}:st.safe?*st.safe:likelyEdges(W,H);
    top=e.top;right=e.right;bottom=e.bottom;left=e.left;
    margin=max(left,right)+18;
    art.mesh.clear();art.hits.clear();aloud.clear();
    ui.clock+=dt;ui.quiet+=dt;ui.step=dt;
    watched=&s;
    if(!(ui.touching && ui.quadSeen)){
        // The hand sways, a thumb does not: a touch keeps the glass as it was when it came down.
        ui.quadSeen=st.seen;
        std::copy_n(&st.quad[0][0],8,&ui.quad[0][0]);
    }
    if(!st.up && ui.touching)cancelTouch();
    ui.now=st;
    if(!st.paused){
        ui.fade=std::clamp(ui.fade+dt*(s.black?4.f:-.9f),0.f,1.f);
        ui.title=std::clamp(ui.title+dt*(s.title?.625f:-.625f),0.f,1.f);
        if(ui.rings!=s.ripples){ui.rings=s.ripples;ui.ripple=0;}else ui.ripple+=dt;
        if(ui.last!=s.screen){ui.quiet=0;ui.last=s.screen;}
        if(st.mode==Mode::story)attend(st,s,dt);
    }
    if(st.mode==Mode::title && !st.settings)home(st);
    if(st.paused || st.settings){
        art.hits.clear();
        sheet(st,s,info,dt);
    }else{
        menu.page=0;
        if(st.mode!=Mode::title)play(st,s,info);
    }
    if(prefs::on(PrefStats) && !st.metrics.empty()){
        float x=wide?margin:16;
        float size=min(11.f,(W-2*x-12)*11/max(1.f,width(st.metrics,11,body)));
        float y=st.touch && !wide?top:10;
        text(x+1,y+1,st.metrics,size,0x000000cd,body,0);
        text(x,y,st.metrics,size,0xffffffb2,body,0);
    }
    if(art.mesh.empty() || art.mesh.size()>capacity)return;
    sg_write_buffer_desc write{};write.src.data={art.mesh.data(),art.mesh.size()*sizeof(Vtx)};write.dst.buffer=art.buffer;
    sg_write_buffer_transient(write);
    sg_bindings b{};b.vertex_buffers[0]=art.buffer;b.views[VIEW_letters]=art.fontView;b.views[VIEW_album]=art.photoView;
    b.samplers[SMP_smoothInk]=art.sampler;
    sg_apply_pipeline(art.pipe);sg_apply_bindings(b);
    page_cut_t whole{};
    whole.cutHow[0]=whole.cutHow[1]=1;
    sg_apply_uniforms(UB_page_cut,sg_range{&whole,sizeof whole});
    sg_draw(0,int(art.mesh.size()),1);
}
// Whether the glass before the eyes is under this place.
static bool glassAt(float nx,float ny,float& u,float& v){
    return ui.now.up && !ui.now.corner && !ui.now.paused && !ui.now.settings && onto(nx,ny,u,v);
}
bool hit(float nx,float ny){
    float u,v;
    if(glassAt(nx,ny,u,v))return true;
    for(auto& t:art.hits)if(t.rect.has(nx*W,ny*H))return true;
    return false;
}
bool landing(float px,float py,float* out){
    if(!ui.quadSeen)return false;
    const auto& q=ui.quad;
    float dx1=q[1][0]-q[2][0],dx2=q[3][0]-q[2][0],dx3=q[0][0]-q[1][0]+q[2][0]-q[3][0];
    float dy1=q[1][1]-q[2][1],dy2=q[3][1]-q[2][1],dy3=q[0][1]-q[1][1]+q[2][1]-q[3][1];
    float k=dx1*dy2-dx2*dy1;
    if(std::abs(k)<1e-7f)return false;
    float g=(dx3*dy2-dx2*dy3)/k,h=(dx1*dy3-dx3*dy1)/k,u=px/handset::pageW,v=py/handset::pageH,z=g*u+h*v+1;
    out[0]=((q[1][0]-q[0][0]+g*q[1][0])*u+(q[3][0]-q[0][0]+h*q[3][0])*v+q[0][0])/z;
    out[1]=((q[1][1]-q[0][1]+g*q[1][1])*u+(q[3][1]-q[0][1]+h*q[3][1])*v+q[0][1])/z;
    return true;
}
int spoken(MarlowSpoken* out,int capacity){
    int n=0;
    for(auto& q:aloud){
        if(n>=capacity)break;
        out[n]={q.box.x/W,q.box.y/H,q.box.w/W,q.box.h/H,n,q.button,q.on,q.name.c_str()};
        n++;
    }
    return n;
}
void listen(int key){if(key>=0 && key<int(aloud.size()) && aloud[size_t(key)].line>=0)ui.reading=aloud[size_t(key)].line;}
bool speak(int key,const char* name,Input& result){
    if(key<0 || key>=int(aloud.size()) || aloud[size_t(key)].name!=name || !aloud[size_t(key)].button || !aloud[size_t(key)].on)return false;
    result=aloud[size_t(key)].go;
    if(result.cmd==Cmd::offer){offer(result.value);result=Cmd::none;}
    return true;
}
bool find(const char* id,float* out){
    if(!ui.now.up || ui.now.corner)return false;
    auto& sh=mind.of(mind.her);
    const string l=sh.layer();
    for(auto& q:sh.spots)if(q.id==id && (q.layer==l || q.layer=="bar"))return landing(q.rect.x+q.rect.w/2,q.rect.y+q.rect.h/2,out);
    return false;
}
std::vector<handset::Kept> kept(){std::vector<handset::Kept> all;if(ui.now.wheel)keep(ui.now,all);return all;}
bool find(Input in,float* out,handset::Kept* box){
    for(auto& t:art.hits)
        if(t.input.cmd==in.cmd && (in.cmd!=Cmd::action || (t.input.action==in.action && t.input.value==in.value))){
            out[0]=(t.rect.x+t.rect.w/2)/W;out[1]=(t.rect.y+t.rect.h/2)/H;
            if(box)*box={t.rect.x,t.rect.y,t.rect.x+t.rect.w,t.rect.y+t.rect.h};
            return true;
        }
    string id;
    if(in.cmd==Cmd::callMaya)id="call";
    else if(in.cmd==Cmd::action)switch(in.action){
        case Action::digit:id="key "+to_string(int(in.value));break;
        case Action::erase:id="key ⌫";break;
        case Action::birthday:id="birthday";break;
        case Action::toggle:id="play";break;
        case Action::jump:id=in.value>0?"next":"before";break;
        case Action::hangUp:id="hang";break;
        case Action::answer:id="answer";break;
        case Action::playSeven:id="seven";break;
        case Action::greeting:id="greeting";break;
        case Action::cancel:id="not now";break;
        case Action::show:id=string("piece ")+piece(Exhibit(int(in.value))).id;break;
        default:break;
    }
    return !id.empty() && find(id.c_str(),out);
}
void scroll(float amount){
    if(menu.page){menu.offset=std::clamp(menu.offset-amount*28,0.f,menu.limit);menu.velocity=0;return;}
    auto& sh=mind.of(mind.her);
    const string l=sh.layer();
    for(auto& q:sh.spots)if(q.layer==l && q.act.kind==handset::Act::area){sh.scroll(q.id,sh.y(q.id)-amount*21);ui.quiet=0;break;}
}
bool next(Input& out){
    if(mind.asked.empty())return false;
    out=mind.asked.front();mind.asked.pop_front();
    return true;
}
static double seconds(){return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count();}
bool contact(uintptr_t id,int phase,float nx,float ny,Input& result){
    float x=nx*W,y=ny*H,u=0,v=0;
    auto& sh=mind.of(mind.her);
    if(phase && ui.touching && id==ui.glassFinger){
        ui.touched=ui.clock;ui.quiet=0;
        if(onto(nx,ny,u,v,false)){ui.touch[0]=u;ui.touch[1]=v;}
        const P2 at{ui.touch[0]*handset::pageW,ui.touch[1]*handset::pageH};
        if(phase==1)sh.move(at,seconds());
        else{ui.touching=false;sh.up(at,seconds(),phase==2 && ui.now.held);}
        next(result);
        return true;
    }
    if(!phase){
        if(ui.held)return hit(nx,ny);
        ui.press=0;ui.quiet=0;
        if(menu.page){menu.down=y;menu.velocity=0;menu.scrolling=false;menu.sliding=false;}
        for(auto it=art.hits.rbegin();it!=art.hits.rend();++it)if(it->rect.has(x,y)){
            ui.finger=id;ui.target=*it;ui.held=true;ui.start=x;ui.previous=y;
            break;
        }
        // Blank glass is just as touchable as the buttons: the thumb goes there.
        if(!ui.held && glassAt(nx,ny,u,v)){
            if(!ui.touching){
                ui.touching=true;ui.glassFinger=id;ui.landed=ui.touched=ui.clock;ui.touch[0]=u;ui.touch[1]=v;
                sh.down({u*handset::pageW,v*handset::pageH},seconds());
                next(result);
            }
            return true;
        }
    }
    if(!ui.held || id!=ui.finger)return false;
    auto b=ui.target.rect;auto in=ui.target.input;
    ui.tracking=b.has(x,y);
    if(phase>=2)ui.held=false;
    if(menu.page){
        bool slider=in.cmd==Cmd::option && prefs::slider(MarlowOption(int(in.value)));
        float dy=y-ui.previous;
        if(phase==1){
            if(!menu.sliding && !menu.scrolling){
                if(slider && std::abs(x-ui.start)>4 && std::abs(x-ui.start)>std::abs(y-menu.down))menu.sliding=true;
                else if(std::abs(y-menu.down)>7)menu.scrolling=true;
            }
            if(menu.scrolling){
                ui.tracking=false;
                if(menu.drag>0 || (menu.offset<=0 && dy>0))menu.drag=max(0.f,menu.drag+dy);
                else{
                    menu.offset=std::clamp(menu.offset-dy,0.f,menu.limit);
                    menu.velocity=std::clamp(-dy*45,-2400.f,2400.f);
                }
            }
            ui.previous=y;
        }
        if(phase==3){menu.drag=menu.velocity=0;return true;}
        if(menu.scrolling){
            if(phase==2 && menu.drag>80)result=Cmd::dismiss;
            return true;
        }
        if(slider && (menu.sliding || (phase==2 && ui.tracking))){
            result=in;result.position=std::clamp((x-b.x-24)/(b.w-48),0.f,1.f);
        }else if(phase==2 && ui.tracking && in.cmd!=Cmd::menuScroll)result=in;
        return true;
    }
    if(phase==2 && ui.tracking)switch(in.cmd){
        case Cmd::confirm:ui.confirm=true;break;
        case Cmd::cancel:ui.confirm=false;break;
        case Cmd::offer:offer(in.value);next(result);break;
        default:result=in;break;
    }
    return true;
}
}
