#include "story_ui.hpp"
#include "handset.hpp"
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
#include <cmath>
#include <cstring>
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
    rule=0xffffff1a, plate=0x1b1a1fff, white=0xffffffff, ink=0x070609ff,
    alarm=0xff6b5cff, green=0x298a4aff, red=0xcc2b26ff;
enum Font { body,bold,serif,mono,medium,round };
constexpr int faces=6;
struct Vtx {float x,y,u,v,dx,dy,w,h,r,mode; Color c;};
struct Rect {
    float x,y,w,h;
    bool has(float a,float b)const{return a>=x && b>=y && a<=x+w && b<=y+h;}
    bool same(const Rect& b)const{return x==b.x && y==b.y && w==b.w && h==b.h;}
};
struct Target {Rect rect{}; Input input;};
constexpr int pageLevels=4;
struct {
    sg_image fonts{},photos{};
    sg_view fontView{},photoView{};
    sg_pipeline pipe{},pagePipe{};
    sg_buffer buffer{},pageBuffer{};
    sg_shader shader{};
    sg_sampler sampler{};
    sg_image glass{};
    sg_view glassView{},glassLevel[pageLevels]{};
    int glassW=0,glassH=0;
    float widths[faces*128]{},spread[faces][52]{};
    bool system=false; // the letters of the device itself
    std::vector<Vtx> mesh,page,drawn;
    std::vector<Target> hits,keys; // on the picture, and on the page of the phone
    std::vector<unsigned char> wave,small; // small: the photographs, 48 across
} art;
// What the story waits for on the glass, if it does.
enum class Face { none,dash,call,line,lock,pad,ring,tape,notes,pieces };
struct ScreenState {
    bool pad=false, confirm=false, held=false;
    uintptr_t finger=0,glassFinger=0;
    bool touching=false;       // a finger on the glass
    float touch[2]{},touched=-9,landed=-9;
    float press=0,quiet=0;
    bool tracking=false,onPage=false;
    Target target{};
    float start=0,previous=0,scroll=0,speed=0,limit=0,clock=0,fade=0,ripple=99,title=0,raised=0,choices=0;
    int tab=0,rings=0;
    double cursor=0,grab=0;
    Screen last=Screen::none;
    State now;                 // as it was drawn, for fingers
    float quad[4][2]{};
    bool quadSeen=false;
    // the plain letters for whom the glass does not answer
    bool helping=false,helped=false;
    unsigned proven=0;
    float idle=0,lost=0;
    string mark;
    Face before=Face::none;
    // the page as it was last painted
    float painted=-9;
    int paintedAs=-1;
    float mean[3]{.3f,.35f,.45f};
} ui;
const Story* watched=nullptr;
constexpr size_t capacity=60000;
float W=852,H=393,top,bottom,left,right,margin,mid,minHit;
bool wide=true;
float clipTop,clipBottom;
float faint=1;        // everything drawn now is this much there
bool onGlass=false,turned=false; // on the phone's page; and that lying on its side
float samples[72][3];
Color alpha(Color c,float f){return (c&0xffffff00u)|unsigned((c&255)*std::clamp(f,0.f,1.f));}
Color native(Color c){c=alpha(c,faint);return (c>>24)|((c>>8)&0xff00u)|((c<<8)&0xff0000u)|(c<<24);}
void place(Vtx& v,float x,float y){
    if(turned){v.x=1-2*y/H;v.y=1-2*x/W;} // its left end is the top of the phone
    else{v.x=2*x/W-1;v.y=1-2*y/H;}
}
// What the page looks like as a whole, at 6 by 12 places: the light it throws on a hand.
void taste(Rect b,Color c,float mode,Rect uv,Color end){
    for(int i=0;i<72;i++){
        float x=(i%6+.5f)/6,y=(i/6+.5f)/12;
        x*=turned?H:W;y*=turned?W:H;
        if(turned){float q=x;x=y;y=H-q;}
        if(!b.has(x,y) || y<clipTop || y>clipBottom)continue;
        float t=(y-b.y)/b.h,a=((c&255)*(1-t)+(end&255)*t)/255*faint*(mode==0?.3f:mode==4?0:1);
        for(int k=0;k<3;k++){
            int shift=24-8*k;
            float v=(((c>>shift)&255)*(1-t)+((end>>shift)&255)*t)/255;
            if(mode==2 && !art.small.empty()){
                int px=std::clamp(int((uv.x+uv.w*(x-b.x)/b.w)*48),0,47),py=std::clamp(int((uv.y+uv.h*t)*48),0,47);
                v*=art.small[(py*48+px)*4+k]/255.f;
            }
            samples[i][k]+=(v-samples[i][k])*a;
        }
    }
}
void quad(Rect b,Color c,float r=0,float mode=1,Rect uv={},Color end=0){
    if(b.w<=0 || b.h<=0 || b.y>=clipBottom || b.y+b.h<=clipTop)return;
    float t=max(0.f,(clipTop-b.y)/b.h),low=min(1.f,(clipBottom-b.y)/b.h);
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
void photo(Rect b,int id,float r){
    float w=id?512:1024,h=id?512:1536;
    float s=min(w/b.w,h/b.h);
    quad(b,white,r,2,{((id?1024:0)+(w-s*b.w)*.5f)/1536,((id==2?512:0)+(h-s*b.h)*.5f)/1536,s*b.w/1536,s*b.h/1536});
}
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
float width(const string& str,float size,int font=body,float track=0){
    float w=0;
    track+=spacing(font,size);
    for(size_t i=0;i<str.size();)w+=art.widths[font*128+glyph(str,i)]*size/52+track;
    return w;
}
// Vertical centre, horizontal anchor from zero (left) to one (right).
void text(float x,float y,const string& str,float size,Color c=cream,int f=body,float anchor=.5f,float track=0){
    x-=width(str,size,f,track)*anchor;
    track+=spacing(f,size);
    float k=size/52;
    for(size_t i=0;i<str.size();){
        int n=f*128+glyph(str,i);
        if(n%128)quad({x-5*k,y-36*k,64*k,80*k},c,0,0,{(n%32)*64.f/2048,(n/32)*80.f/2048,64.f/2048,80.f/2048});
        x+=art.widths[n]*k+track;
    }
}
// Never wider than w; it is written smaller instead.
void fitted(float x,float y,const string& str,float size,float w,Color c=cream,int f=body,float anchor=.5f){
    text(x,y,str,min(size,size*w/max(1.f,width(str,size,f))),c,f,anchor);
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
    if(onGlass){ // the page has its own places, in its own points
        b.y=max(b.y,clipTop);
        if(turned)b={H-b.y-b.h,b.x,b.h,b.w};
        art.keys.push_back({b,in});
        return;
    }
    float dx=max(0.f,minHit-b.w),dy=max(0.f,minHit-b.h);
    art.hits.push_back({{b.x-dx*.5f,b.y-dy*.5f,b.w+dx,b.h+dy},in});
}
// Portable icons are drawn in a 24-point box with round stroke ends. This
// keeps the same optical weight on high-DPI screens without a platform font.
enum class Icon { none,play,pause,next,previous,down,up,backspace,call,hang,handset,
                  wave,compass,home,torch,arrow,settings,chat,restart,check,back,forward,crank,battery,bird };
void symbol(Icon icon,float cx,float cy,float size,Color color){
    float k=size/24;
    auto line=[&](float x,float y,float a,float b,float weight=2.f){
        float dx=a-x,dy=b-y,len=std::hypot(dx,dy);
        if(len==0)return;
        auto origin=art.mesh.size();
        float ox=cx+((x+a)/2-12)*k,oy=cy+((y+b)/2-12)*k;
        quad({ox-(len+weight)*k/2,oy-weight*k/2,(len+weight)*k,weight*k},color,weight*k/2);
        for(size_t i=origin;i<art.mesh.size();i++){
            auto& v=art.mesh[i];
            place(v,ox+(v.dx*dx-v.dy*dy)/len,oy+(v.dx*dy+v.dy*dx)/len);
        }
    };
    auto disk=[&](float x,float y,float r,Color c){quad({cx+(x-12-r)*k,cy+(y-12-r)*k,2*r*k,2*r*k},c,r*k);};
    auto play=[&](float direction){
        auto point=[&](float x,float y){
            Vtx v{0,0,0,0,0,0,1,1,0,1,native(color)};
            place(v,cx+direction*x*k,cy+y*k);
            return v;
        };
        art.mesh.insert(art.mesh.end(),{point(-6,-8),point(8,0),point(-6,8)});
        line(6*direction+12,12,6.8f*direction+12,12,2.2f);
    };
    switch(icon){
    case Icon::play:play(1);break;
    case Icon::previous:case Icon::next:{
        bool next=icon==Icon::next;
        play(next?1:-1);float edge=next?21:3;line(edge,5,edge,19,2.3f);break;}
    case Icon::pause:line(8,5,8,19,4.3f);line(16,5,16,19,4.3f);break;
    case Icon::back:line(16,3,7,12,2.7f);line(7,12,16,21,2.7f);break;
    case Icon::forward:line(8,3,17,12,2.7f);line(17,12,8,21,2.7f);break;
    case Icon::arrow:line(4,12,20,12);line(14,6,20,12);line(14,18,20,12);break;
    case Icon::down:line(4,8,12,16,3.2f);line(12,16,20,8,3.2f);break;
    case Icon::up:line(5,15,12,8);line(12,8,19,15);break;
    case Icon::check:line(4,12,10,18);line(10,18,20,6);break;
    case Icon::handset:quad({cx-6.4f*k,cy-10*k,12.8f*k,20*k},color,3*k);quad({cx-4.6f*k,cy-7.6f*k,9.2f*k,15.2f*k},alpha(0x18191dff,.62f*(color&255)/255.f),1.2f*k);break;
    case Icon::wave:line(3,10,3,14);line(8,5,8,19);line(13,2,13,22);line(18,7,18,17);line(22,10,22,14);break;
    case Icon::torch:quad({cx-6*k,cy-10*k,12*k,3.4f*k},color,1.3f*k);
        for(int i=0;i<5;i++)quad({cx-(5.6f-.62f*i)*k,cy+(-5.4f+i)*k,2*(5.6f-.62f*i)*k,1.15f*k},color,.3f*k);
        quad({cx-3*k,cy-1*k,6*k,11.4f*k},color,1.3f*k);disk(12,14.4f,1.15f,alpha(0x18191dff,(color&255)/255.f));break;
    case Icon::call:line(5,5,6,9,5.5);line(5,8,8,13,3.6);line(8,13,12,17,3.6);line(12,17,17,19,3.6);line(16,18,20,19,5.5);break;
    case Icon::hang:line(3,14,5,12,5);line(19,12,21,14,5);line(4,12,9,10,3.6);line(9,10,15,10,3.6);line(15,10,20,12,3.6);break;
    case Icon::backspace:line(2,12,8,5);line(2,12,8,19);line(8,5,21,5);line(8,19,21,19);line(21,5,21,19);line(11,9,17,15);line(11,15,17,9);break;
    case Icon::home:line(2,11,12,3);line(12,3,22,11);line(5,9,5,20);line(19,9,19,20);line(5,20,19,20);break;
    case Icon::compass:line(3,10,21,3);line(21,3,14,21);line(14,21,11,13);line(11,13,3,10);break;
    case Icon::settings:
        for(int i=0;i<3;i++){float y=5+7*i,x=i==1?15:8;line(3,y,21,y,1.6f);disk(x,y,2.7f,color);}break;
    case Icon::restart:
        for(int i=0;i<16;i++){float a=3.72f+.327f*i;line(12+8*std::cos(a),12+8*std::sin(a),12+8*std::cos(a+.327f),12+8*std::sin(a+.327f));}
        line(4,3,4,9);line(4,9,10,9);break;
    case Icon::chat:quad({cx-10*k,cy-9*k,20*k,15*k},color,6*k);line(7,16,6,20,3);break;
    case Icon::crank:line(20,4,20,11);line(20,11,5,11);line(5,11,10,6);line(5,11,10,16);break; // down and round
    case Icon::battery:quad({cx-12*k,cy-6*k,21*k,12*k},color,3*k,4,{1.4f*k,0,0,0});line(22.5f,11,22.5f,13,1.6f);break;
    case Icon::bird:
        // A round pale head that looks to the left, as the telephones draw it.
        disk(4.6f,15.2f,1.7f,0xc9ced6ff);disk(6.2f,14.6f,2.1f,0xc9ced6ff);disk(13.6f,12.6f,8.4f,0x4fb4d2ff);disk(13.9f,11.6f,7.5f,0x9fdcecff);disk(14.4f,10.4f,5.4f,0xd6f2f8ff);
        disk(9.4f,11.8f,1.9f,0x15181dff);disk(9,11.2f,.6f,0xffffffff);break;
    default:break;
    }
}
// How a thing looks while a finger is on it.
float pressure(Rect box){return ui.held && !ui.onPage && ui.target.rect.has(box.x+box.w/2,box.y+box.h/2) &&
    std::abs(ui.target.rect.x+ui.target.rect.w*.5f-box.x-box.w*.5f)<1?ui.press:0;}
struct Pressed { // on the glass a key is six tenths there
    float old=faint;
    explicit Pressed(Rect b){
        if(turned)b={H-b.y-b.h,b.x,b.h,b.w};
        if(ui.held && ui.onPage && ui.tracking && ui.target.rect.same(b))faint*=.6f;
    }
    ~Pressed(){faint=old;}
};
#include "menu.inl"

// MARK: the pages of the two phones. 172 points across, as HandsetPages.swift has them.

void head(const string& time){text(15,19,time,12,letters,bold,0);}
void onLine(int picture,const string& name,const string& state,bool bad,bool far,float y){
    float r=far?46:42;
    photo({mid-r,y,2*r,2*r},picture,r);
    y+=2*r+(far?2:5);
    float a=far?40:28,b=far?20:15;
    text(mid,y+a*.6f,name,a,letters,bold);
    y+=a*1.2f+(far?2:5);
    text(mid,y+b*.6f,state,b,bad?alarm:dim,medium);
}
void capsule(Rect b,const string& label,Icon icon,Color bg,float size,Input in,bool on=true){
    Pressed p(b);
    if(!on)faint*=.5f;
    quad(b,bg,b.h/2);
    float w=width(label,size,bold),g=icon==Icon::none?0:size*1.15f,x=b.x+(b.w-w-g-(g?7:0))/2;
    if(g){symbol(icon,x+g/2,b.y+b.h/2,g,white);x+=g+7;}
    text(x,b.y+b.h/2,label,size,white,bold,0);
    if(on)target(b,in);
}
void wordKey(Rect b,const string& label,float size,Input in,Color c=amber){
    Pressed p(b);
    text(b.x+b.w/2,b.y+b.h/2,label,size,c,bold);
    target(b,in);
}
void iconKey(Rect b,Icon icon,float size,Color c,Input in){
    Pressed p(b);
    symbol(icon,b.x+b.w/2,b.y+b.h/2,size,c);
    target(b,in);
}
void julesPage(const Story& s,bool far){
    quad({0,0,W,H},0x1a2130ff,0,1,{},0x080a0fff);
    const string clock=s.s.declined?"11:09":s.s.rang?"11:08":"11:07";
    head(clock);
    symbol(Icon::battery,W-26,19.5f,21,alarm);
    text(W-41,19,to_string(s.s.battery)+"%",12,alarm,bold,1);
    if(s.line!=Line::idle){
        const bool declined=s.line==Line::declined;
        onLine(1,"Maya",declined?"Call declined":s.subtitle.who=="Maya"?"Voicemail":"calling…",declined,far,far?38:72);
        if(declined)return;
        float r=far?48:33,y=H-(far?40:34)-r;
        Rect b{mid-r,y-r,2*r,2*r};
        Pressed p(b);
        quad(b,red,r);symbol(Icon::hang,mid,y,far?46:30,white);
        target(b,Action::hangUp);
        return;
    }
    if(far){text(mid,38+(H-38)/3,clock,54,letters,body);return;}
    float y=38;
    auto item=[&](const char* who,const char* what,const char* when,bool bad=false){
        float w=width(when,11.5f);
        fitted(13,y+6+8.7f,who,14.5f,W-28-w,bad?alarm:letters,bold,0);
        text(W-13,y+6+9.4f,when,11.5f,dim,body,1);
        float at=y+6+17.3f+1+7.5f;
        for(auto& row:wrap(what,W-26,12.5f)){text(13,at,row,12.5f,soft,body,0);at+=15;}
        y=at-7.5f+6;
        quad({13,y-.7f,W-13,.7f},rule);
    };
    item("Maya",s.s.declined?"Call declined":"Outgoing",s.s.rang?"now":"11:05 PM");
    item("Maya","Outgoing","11:02 PM");
    item("Officer Pruitt","I’m so sorry for your loss. Call me on this number at any hour.","10:36 PM");
    item("Mom","Missed call","10:22 PM",true);
    float foot=s.s.rang?44:14;
    capsule({12,H-foot-48,W-24,48},"Call Maya",Icon::call,green,16,Cmd::callMaya,s.canCall());
    if(s.s.rang)wordKey({0,H-44,W,44},"Put it away",14,Action::phone);
}
void lockPage(const Story& s){
    photo({0,0,W,H},0,0);
    quad({0,0,W,H},ui.pad?0x000000a8:0x00000029);
    if(!ui.pad){
        text(mid,40+34,"11:21",56,letters,round);
        float y=H-40-2*(51+7);
        for(int n=0;n<2;n++){
            quad({9,y,W-18,51},0x382e33db,14);
            const char* who=n?"Missed call":"Jules";
            text(20,y+16.5f,who,13.5f,letters,bold,0);
            if(!n)symbol(Icon::bird,20+width(who,13.5f,bold)+12,y+16,15,0x5aaaf0ff);
            text(W-20,y+17,n?"11:00 PM":"now",11.5f,alpha(letters,.85f),body,1);
            text(20,y+34,n?"No name":to_string(max(4,3+s.s.calls))+" missed calls",13,letters,body,0);
            y+=58;
        }
        text(mid,H-20,"Tap to unlock",13,0xffffffe6,medium);
        target({0,0,W,H},Cmd::pad);
        return;
    }
    if(s.knowing)faint=.5f;
    text(mid,58+9.5f,s.knowing || !s.tries?"Enter passcode":"Wrong passcode",16,letters,medium);
    float y=58+19+9;
    for(int i=0;i<4;i++){
        float x=mid+(i-1.5f)*27;
        if(size_t(i)<s.digits.size())quad({x-6,y,12,12},white,6);
        ring(x,y+6,6.7f,1.4f,white);
    }
    y+=12+8+9-3;
    for(int n=0;n<12;n++){
        Rect b{mid-80+(n%3)*55.f,y+(n/3)*57.f,50,48};
        if(n==9)iconKey(b,Icon::down,17,letters,Action::phone);
        else if(n==11)iconKey(b,Icon::backspace,24,letters,Action::erase);
        else{
            Pressed p(b);
            quad(b,0xffffff33,24);
            text(b.x+25,b.y+24,to_string((n+1)%11),25,letters);
            if(!s.knowing)target(b,Input(Action::digit,(n+1)%11));
        }
    }
    y+=4*57-5;
    if(s.canGiveUp())wordKey({8,y,W-16,44},"Enter my birthday",14.5f,Action::birthday);
    faint=1;
}
void reel(const Story& s,Rect b){
    const float k=3.5f,cx=b.x+b.w/2;
    int first=int((s.t-b.w/2/7)*2),last=int((s.t+b.w/2/7)*2)+1;
    for(int i=max(0,first);i<=min(int(art.wave.size())-1,max(0,last));i++){
        float x=cx+float((i-s.t*2)*k),h=max(2.f,art.wave[i]/255.f*b.h*.95f);
        float a=max(x,b.x),e=min(x+k-1.2f,b.x+b.w);
        quad({a,b.y+(b.h-h)/2,e-a,h},x<cx?cream:alpha(dim,.6f),1);
    }
    quad({cx-1,b.y,2,b.h},amber);
    target(b,Cmd::fine);
}
void whole(const Story& s,Rect b){
    int n=int(b.w/2);
    double per=double(art.wave.size())/n,length=recording().length;
    for(int i=0;i<n;i++){
        int a=int(i*per),e=min(int(art.wave.size()),max(a+1,int((i+1)*per)));
        float v=*std::max_element(art.wave.begin()+a,art.wave.begin()+e)/255.f,h=max(1.5f,v*b.h);
        quad({b.x+i*2,b.y+(b.h-h)/2,1.3f,h},a/2.<s.t?cream:alpha(dim,.7f));
    }
    quad({b.x+float(s.t/length*b.w)-1,b.y,2,b.h},amber);
    if(s.reach()<length && s.tapeOpen()){
        float cut=b.w*float(1-s.reach()/length);
        quad({b.x+b.w-cut,b.y,cut,b.h},0x00000059);
    }
    target(b,Cmd::coarse);
}
void playKey(const Story& s,float x,float y,float r,float size){
    Rect b{x-r,y-r,2*r,2*r};
    Pressed p(b);
    quad(b,amber,r);symbol(s.playing?Icon::pause:Icon::play,x,y,size,0x000000ff);
    target(b,Action::toggle);
}
void tapePage(const Story& s){
    text(mid,36+9,"The last reel",15,letters,bold);
    text(mid,36+19+7,"1:58:11",11.5f,dim);
    text(mid,36+19+21,"Ended by incoming call",11.5f,dim);
    text(mid,36+47+5+15,recording().clock(s.t),25,letters,mono);
    reel(s,{0,36+47+40,W,78});
    float y=H-44-61;
    whole(s,{8,y-44,W-16,44});
    y+=5+28;
    iconKey({mid-80,y-24,48,48},Icon::previous,21,letters,Input(Action::jump,-1));
    playKey(s,mid,y,28,27);
    iconKey({mid+32,y-24,48,48},Icon::next,21,letters,Input(Action::jump,1));
    wordKey({0,H-44,W,44},"Messages",14,Action::messages);
}
// The same with the phone on its side in both hands. The thumbs lie over the
// ends, so everything is between them.
void wideTape(const Story& s){
    std::swap(W,H);mid=W/2;turned=true;clipBottom=H;
    constexpr float across=238;
    float y=(H-(32+58+4+34+38))/2;
    text(mid-131,y+9,"The last reel",11.5f,letters,bold,0);
    text(mid-131,y+21.5f,"1:58:11  •  Ended by incoming call",8.2f,dim,body,0);
    text(mid+131,y+16,recording().clock(s.t),17,letters,mono,1);
    y+=32;
    reel(s,{mid-across/2,y,across,58});
    y+=62;
    whole(s,{mid-across/2,y,across,34});
    y+=34+19;
    float x=mid-(46+38+37+38+52+24)/2.f;
    iconKey({x,y-19,46,38},Icon::down,11,cream,Action::phone);x+=52;
    iconKey({x,y-19,38,38},Icon::previous,14.5f,letters,Input(Action::jump,-1));x+=44;
    playKey(s,x+18.5f,y,18.5f,17);x+=43;
    iconKey({x,y-19,38,38},Icon::next,14.5f,letters,Input(Action::jump,1));x+=44;
    wordKey({x,y-19,52,38},"Messages",9.5f,Action::messages);
    turned=false;std::swap(W,H);mid=W/2;clipBottom=H;
}
constexpr float notesTop=78,notesHigh=200;
void notesPage(){
    auto& all=threads();
    float total=-9;
    auto wideOf=[&](int i){return max(30.f,width(all[i].title,12.5f,bold)+(i==1?15:0));};
    for(int i=0;i<int(all.size());i++)total+=wideOf(i)+9;
    float x=mid-total/2;
    for(int i=0;i<int(all.size());i++){
        Rect b{x,34,wideOf(i),44};
        Pressed p(b);
        bool on=ui.tab==i;
        float bird=i==1?15:0;
        text(x+(b.w-bird)/2,56,all[i].title,12.5f,on?amber:letters,bold);
        if(bird)symbol(Icon::bird,x+b.w-7,55.5f,14,0x5aaaf0ff);
        if(on)quad({x,69,b.w,2},amber);
        target(b,Input(Cmd::tab,i));
        x+=b.w+9;
    }
    clipTop=notesTop;clipBottom=notesTop+notesHigh;
    float y=notesTop-ui.scroll,from=y;
    bool begin=true;
    for(auto& b:all[std::clamp(ui.tab,0,int(all.size())-1)].bubbles){
        if(!b.time.empty()){
            if(!begin)y+=5;
            text(mid,y+3+6.5f,b.time,11,dim);y+=16.2f;begin=false;
        }
        if(!begin)y+=5;
        begin=false;
        auto rows=wrap(b.text,126,13.5f);
        float w=0;
        for(auto& r:rows)w=max(w,width(r,13.5f));
        w+=20;
        float h=rows.size()*16.2f+12,left=b.mine?W-7-w:7;
        quad({left,y,w,h},b.mine?0x4d3866ff:0x2b2930ff,13);
        float at=y+6+8.1f;
        for(auto& r:rows){text(left+10,at,r,13.5f,letters,body,0);at+=16.2f;}
        y+=h;
    }
    ui.limit=max(0.f,y+8-from-notesHigh);
    ui.scroll=std::clamp(ui.scroll,0.f,ui.limit);
    target({0,notesTop,W,notesHigh},Cmd::scroll);
    clipTop=0;clipBottom=H;
    y=notesTop+notesHigh;
    Rect b{6,y,W-12,46};
    {
        Pressed p(b);
        quad(b,plate,12);
        symbol(Icon::play,24,y+23,17,amber);
        text(41,y+15.5f,"Kitchen floor, take 7",12.5f,letters,bold,0);
        text(41,y+31,"Thu, 10:06 PM",11.5f,dim,body,0);
        target(b,Action::playSeven);
    }
    wordKey({0,y+46,W,44},"The last reel",14,Action::tape);
}
struct Piece { const char *when,*what; };
Piece piece(Exhibit e){
    static const Piece all[]={{"9:12 PM","The balcony"},{"9:13 PM","Someone comes back in"},{"9:17 PM","“All right, Kit.”"},
        {"Their messages","Tonight, before the show"},{"Her voicemail","“Shh.”"}};
    return all[int(e)];
}
void exhibitsPage(const Story& s){
    float y=37;
    for(auto e:s.exhibits()){
        Rect b{6,y,W-12,51};
        Pressed p(b);
        quad(b,plate,12);
        fitted(14,y+17,piece(e).when,14,W-50,letters,bold,0);
        fitted(14,y+35,piece(e).what,12,W-50,soft,body,0);
        symbol(e==Exhibit::messages?Icon::chat:Icon::play,W-21,y+25.5f,14,amber);
        target(b,Input(Action::show,int(e)));
        y+=56;
    }
    wordKey({6,H-44,W-12,44},"Not now",14,Action::cancel,cream);
}
void mayaPage(const Story& s,bool far,bool side){
    quad({0,0,W,H},0x130f16ff);
    if(far){
        photo({0,0,W,H},0,0);quad({0,0,W,H},0x00000059);
        text(mid,H/2,"11:21",54,letters,round);
        return;
    }
    if(s.showing)exhibitsPage(s);
    else if(s.incoming){
        quad({0,0,W,H},0x212b3dff,0,1,{},0x0d0d17ff);
        onLine(2,"Sam",s.picked?"connected":"is calling",false,false,72);
        if(!s.picked)capsule({14,H-92,W-28,58},"Answer",Icon::call,green,18,Action::answer);
        return;
    }
    else if(!s.s.unlocked)lockPage(s);
    else if(s.page==Page::tape){if(side){wideTape(s);return;}tapePage(s);}
    else notesPage();
    iconKey({W-15-44+10,-3,44,44},Icon::down,14,cream,s.showing?Input(Action::cancel):Input(Action::phone));
}
Face facing(const State& st,const Story& s){
    if(s.black)return Face::none;
    if(s.showing)return st.rolling?Face::none:Face::pieces; // on the move they are letters already
    if(s.incoming)return s.picked?Face::none:Face::ring;
    if(s.screen==Screen::maya)return !s.s.unlocked?(ui.pad?Face::pad:Face::lock):s.page==Page::tape?Face::tape:Face::notes;
    if(s.screen==Screen::jules)return s.line==Line::idle?Face::call:Face::line;
    if(s.line==Line::calling)return Face::line;
    return st.parked && s.canPhone() && !s.hint.empty() && !s.choices?Face::dash:Face::none;
}
// Nobody may be stuck because a touch did not land, or because a hand could not
// be read: then the same things stand beside it in plain letters.
void attend(const State& st,const Story& s,float dt){
    Face p=facing(st,s);
    string now=to_string(int(p))+"/"+to_string(int(s.line))+s.digits+(s.playing?"p":"")+to_string(ui.tab)+"/"+
        to_string(int(ui.scroll))+"/"+to_string(s.playing?0:int(s.t));
    if(now!=ui.mark){
        if(ui.clock-ui.touched<.7f && ui.before!=Face::none){
            ui.proven|=1u<<int(ui.before);
            if(p==ui.before)ui.helping=false;
        }
        ui.mark=now;ui.idle=0;
    }
    ui.idle=s.playing?0:ui.idle+dt;
    ui.lost=p!=Face::none && st.held && !st.up?ui.lost+dt:0;
    bool on=p!=Face::none && p==ui.before && ui.helping;
    if(p!=Face::none){
        if(ui.lost>3)on=true;
        else if(p!=Face::line && ((ui.helped && !ui.proven) || ui.idle>((ui.proven>>int(p)&1) || p==Face::notes?20:8))){
            on=true;
            if(p!=Face::dash && st.up)ui.helped=true; // who needed them once need not wait again
        }
    }
    ui.before=p;ui.helping=on;
}
float helpHigh(Face p,const Story& s){
    return p==Face::pad?112+(s.canGiveUp()?46:0):p==Face::tape || p==Face::notes?96:p==Face::pieces?142:50;
}

// MARK: over the picture

handset::Seat seatOf(const State& st){
    const float box[]={W,H},edge[]={top,right,bottom,left};
    return handset::seat(box,edge,false,st.side);
}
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
    for(auto& r:rows){lit(cx,y+10,r,16,alpha(cream,.92f),medium);y+=20;}
    return h;
}
float overheard(float cx,float y,const string& caption,float w,bool down){
    auto rows=wrap(caption,w-20,13);
    float widest=0;
    for(auto& r:rows)widest=max(widest,width(r,13));
    float h=rows.size()*16.f+8;
    if(!down)y-=h;
    quad({cx-widest/2-10,y,widest+20,h},0x00000080,min(12.f,h/2));
    float at=y+12;
    for(auto& r:rows){text(cx,at,r,13,alpha(cream,.85f));at+=16;}
    return h;
}
// The left side of the phone on the dash. What there is to answer ends before it.
float dash(){return max(0.f,W*.5f-H*.262f+8-right);}
// Beside the phone while one is up, never on it.
void words(const State& st,const Story& s,bool room){
    const auto seat=seatOf(st);
    const bool beside=st.held && wide && !st.side;
    Subtitle q=!s.subtitle.text.empty()?s.subtitle:s.choices?s.standing:Subtitle{};
    if(q.text.empty() && st.held && s.playing){
        q=recording().line(s.t);
        if(!q.text.empty())q.on="on the recording";
    }
    float x0=left,x1=W-right,limit=520,low;
    if(st.side){x0+=60;x1-=60;limit=560;}
    else if(beside){x0+=16;limit=min(330.f,seat.x-seat.longs*.25f-left-34);x1=x0+limit;}
    else if(s.choices && wide){x0+=74;x1-=dash();}
    else{float m=wide?W*.18f:28;x0+=m;x1-=m;}
    const float w=max(120.f,min(limit,x1-x0)),cx=(x0+x1)/2;
    if(st.side){ // over the phone on its side
        float y=top+14;
        if(!s.caption.empty())y+=overheard(cx,y,s.caption,w,true)+8;
        if(!q.text.empty())said(cx,y,w,q,true);
        else if(!s.hint.empty())advice(cx,y,w,s.hint,true);
        return;
    }
    float foot=ui.helping && st.held?helpHigh(ui.before,s)+10:0;
    if(s.choices && !st.held)low=wide?(s.showing?196:142):s.showing?398:294;
    else if(st.held)low=max(wide?96.f:max(14.f,(H-seat.y-seat.longs/2-64)/2-bottom),foot);
    else low=room?84:wide?26:168;
    float y=H-bottom-low;
    if(!q.text.empty())y-=said(cx,y,w,q,false)+8;
    else if(!s.hint.empty())y-=advice(cx,y,w,s.hint,false)+8;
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
    float push=pressure(box),k=1-.6f*std::clamp((ui.quiet-4)/.8f,0.f,1.f);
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
// Three answers to anything. They wait, in the same quiet letters as what he said.
Rect answering(float span){
    float x0=left+(wide?74:0),x1=W-right-(wide?dash():0),w=min(span,x1-x0);
    if(w<270)w=min(270.f,W-left-right);
    float x=std::clamp((x0+x1-w)/2,left,W-right-w);
    return {x,H-bottom-(wide?80.f:226.f),w,0};
}
void answers(){
    Rect b=answering(372);
    b.y-=56;b.h=56;
    dusk(b);
    word({b.x,b.y,b.w/3,56},"Let it go",17,Action::go);
    word({b.x+b.w/3,b.y,b.w/3,56},"Press",17,Action::press);
    word({b.x+b.w*2/3,b.y,b.w/3,56},"Play it to him",17,Action::play);
}
// On the move the phone stays on the dash, and what there is to play him stands
// where the answers were.
void pieces(const Story& s){
    auto list=s.exhibits();
    int cols=wide?3:2,rows=(int(list.size())+cols)/cols;
    Rect b=answering(wide?372:330);
    b.h=rows*54.f;b.y=H-bottom-(wide?78:226)-b.h;
    dusk(b);
    for(int i=0;i<=int(list.size());i++){
        Rect c{b.x+(i%cols)*b.w/cols,b.y+(i/cols)*54.f,b.w/cols,54};
        if(i==int(list.size())){word(c,"Not now",16,Action::cancel,cream);break;}
        float push=pressure(c);
        auto p=piece(list[i]);
        lit(mid=c.x+c.w/2,c.y+19,p.when,min(16.f,16*(c.w-6)/width(p.when,16,bold)),alpha(amber,1-.4f*push),bold);
        lit(mid,c.y+36,p.what,min(12.f,12*(c.w-6)/width(p.what,12,medium)),cream,medium);
        target(c,Input(Action::show,int(list[i])));
    }
    mid=W/2;
}
// The same buttons as on the glass, in plain letters beside it.
void plain(const State& st,const Story& s,Face p){
    std::vector<std::pair<string,Input>> all;
    auto add=[&](const string& name,Input in){all.push_back({name,in});};
    float least=130;
    switch(p){
    case Face::dash:add("Pick up the phone",Action::phone);break;
    case Face::call:if(s.canCall())add("Call Maya",Cmd::callMaya);if(s.s.rang)add("Put it away",Action::phone);break;
    case Face::line:add("Hang up",Action::hangUp);break;
    case Face::lock:add("Unlock",Cmd::pad);add("Put it away",Action::phone);break;
    case Face::ring:add("Answer",Action::answer);break;
    case Face::tape:least=96;
        add(s.playing?"Pause":"Play",Action::toggle);add("Sound before",Input(Action::jump,-1));add("Next sound",Input(Action::jump,1));
        add("Messages",Action::messages);add("Put it away",Action::phone);break;
    case Face::notes:least=96;
        for(int i=0;i<int(threads().size());i++)add(threads()[i].title,Input(Cmd::tab,i));
        add("Take 7",Action::playSeven);add("The last reel",Action::tape);add("Put it away",Action::phone);break;
    case Face::pieces:least=140;
        for(auto e:s.exhibits())add(piece(e).when,Input(Action::show,int(e)));
        add("Not now",Action::cancel);break;
    default:break;
    }
    const bool beside=st.held && wide && !st.side;
    const auto seat=seatOf(st);
    float w=min(460.f,min(W-left-right,beside?max(270.f,seat.x-seat.longs*.25f-left-20):460.f));
    float x=beside?left+6:left+(W-left-right-w)/2;
    float y=H-bottom-(p==Face::dash || (p==Face::line && !st.held)?(wide?84:226):6);
    if(p==Face::pad){
        float h=112+(s.canGiveUp()?46:0);
        y-=h;dusk({x,y,w,h},.5f);
        if(s.canGiveUp()){word({x,y,w,46},"Enter my birthday",16,Action::birthday);y+=46;}
        lit(x+w/2,y+10,to_string(s.digits.size())+" of 4 numbers",13,alpha(cream,.8f));
        y+=20;
        for(int i=0;i<12;i++){
            Rect b{x+8+(i%6)*(w-16)/6,y+(i/6)*46.f,(w-16)/6,46};
            if(i<10)word(b,to_string((i+1)%10),16,Input(Action::digit,(i+1)%10));
            else{
                symbol(i==10?Icon::backspace:Icon::down,b.x+b.w/2,b.y+23,20,amber);
                target(b,i==10?Action::erase:Action::phone);
            }
        }
        return;
    }
    int cols=max(1,min(int(all.size()),int((w-16+2)/(least+2)))),rows=(int(all.size())+cols-1)/cols;
    y-=rows*46;
    dusk({x,y,w,rows*46.f},.5f);
    for(int i=0;i<int(all.size());i++)
        word({x+8+(i%cols)*(w-16)/cols,y+(i/cols)*46.f,(w-16)/cols,46},all[i].first,16,all[i].second);
}
// Where a phone or the winder can be touched in the picture itself. A small
// thing far away needs a bigger place to touch than itself.
void things(const State& st,const Story& s){
    if(st.winder && s.window)target({st.winderAt[0]*W-37,st.winderAt[1]*H-37,74,74},Cmd::wind);
    if(!ui.quadSeen)return;
    float x0=1e9f,x1=-1e9f,y0=1e9f,y1=-1e9f;
    for(auto& q:ui.quad){x0=min(x0,q[0]*W);x1=max(x1,q[0]*W);y0=min(y0,q[1]*H);y1=max(y1,q[1]*H);}
    const float w=x1-x0,h=y1-y0,cx=(x0+x1)/2,cy=(y0+y1)/2;
    if(st.up && st.corner){
        float cut=y0+h*.40f;
        target({x0,y0,w,cut-y0},Action::phone);
        target({x0,cut,w,max(50.f,h*.34f)},Action::hangUp);
    }else if(st.parked){
        float b=max(60.f,w+14),half=max(50.f,h/2+6);
        if(s.line==Line::calling){
            target({cx-b/2,cy-half,b,half},Cmd::lift);
            target({cx-b/2,cy,b,half},Cmd::hangCradle);
        }else target({cx-b/2,cy-max(48.f,h/2+6),b,max(96.f,h+12)},Action::phone);
    }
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
void play(const State& st,const Story& s,const MarlowState& info){
    const bool active=st.mode==Mode::story,room=info.indoors;
    if(active && ui.fade>0)quad({0,0,W,H},alpha(0x000000ff,ui.fade));
    if(active)ripples(s);
    if(active && ui.title>0){
        float size=min(54.f,(W-60)*54/max(1.f,width("STILL LOGGED IN",54,serif,5)));
        text(mid+2.5f,H*.5f,"STILL LOGGED IN",size,alpha(cream,ui.title),serif,.5f,5*size/54);
    }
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
        if(s.choices && !st.held){
            if(s.showing)pieces(s);
            else if(!info.nativeHUD)answers();
        }
        if(ui.helping)plain(st,s,ui.before);
        const float y=H-bottom-60-(room || !st.touch?0:wide?150:214);
        // It is worth saying only while it helps to hear her.
        if(s.window && !s.wound && s.s.beat==Beat::car && !s.s.declined && !st.held){
            Rect b{left+18,y-(wide?6:66),118,56};
            float push=pressure(b);
            symbol(Icon::crank,b.x+17,b.y+29.5f,19,0x0000008c);
            symbol(Icon::crank,b.x+17,b.y+28,19,alpha(cream,1-.4f*push));
            lit(b.x+36,b.y+28,"Window",16,alpha(cream,1-.4f*push),bold,0);
            target(b,Cmd::wind);
        }
        if(mine && !st.held && !info.nativeHUD){
            if(st.touch && info.parkedIntro && info.canLeave)
                button({W-right-18-116,H-bottom-60,116,50},"Get out",Cmd::use,Icon::arrow);
            if(s.canPhone() && s.line!=Line::calling && !st.parkedSeen)smallKey(W-right-68,y,Action::phone,Icon::handset);
            if(s.hasTorch())smallKey(left+18,y,Action::torch,Icon::torch);
        }
    }
    if(info.nativeHUD)return;
    if(!st.touch && !room && !st.held && (info.canLeave || info.canEnter) && active)
        button({mid-80,H*.5f+36,160,48},info.driving?"E    Get out":"E    Get in",Cmd::use,Icon::arrow);
    if(!active){
        if(!st.caption.empty())overheard(mid,H-bottom-(room?84:wide?26:168),st.caption,min(520.f,W-56),false);
        if(room)smallKey(left+18,H-bottom-60,Action::torch,Icon::torch);
    }
    smallKey(W-right-68,top+10,Cmd::pause,Icon::pause);
}
// A place in the picture on the glass of the phone, 0...1 from its upper left.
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
    if(clip)return u>=0 && u<=1 && v>=0 && v<=1;
    u=std::clamp(u,-1.f,2.f);v=std::clamp(v,-1.f,2.f);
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
        {mono,.23f,20,CFSTR("NSCTFontUIFontDesignMonospaced")},{round,.3f,52,CFSTR("NSCTFontUIFontDesignRounded")}};
    CGColorSpaceRef gray=CGColorSpaceCreateDeviceGray();
    CGContextRef c=CGBitmapContextCreate(sheet.data(),2048,2048,8,2048,gray,kCGImageAlphaNone);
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
        for(int pt=6;good && pt<52;pt++){
            CTFontRef small=CTFontCreateWithFontDescriptor(to,pt,nullptr);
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
            CGRect cell=CGRectMake(idx%32*64,2048-(idx/32+1)*80,64,80);
            CGContextSaveGState(c);
            CGContextClipToRect(c,cell);
            CGContextSetGrayFillColor(c,0,1);CGContextFillRect(c,cell);
            CGContextSetGrayFillColor(c,1,1);
            CGPoint at=CGPointMake(cell.origin.x+5,cell.origin.y+25); // the line the letters stand on
            CTFontDrawGlyphs(font,&g,&at,1,c);
            CGContextRestoreGState(c);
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
int halved(std::vector<unsigned char>& px,int side,int n,int levels){
    size_t at=0;
    int made=1;
    for(;made<levels && side>1;made++,side/=2){
        size_t to=px.size();
        int half=side/2;
        px.resize(to+size_t(half)*half*n);
        for(int y=0;y<half;y++)for(int x=0;x<half;x++)for(int k=0;k<n;k++){
            auto c=[&](int i,int j){return int(px[at+(size_t(y*2+j)*side+x*2+i)*n+k]);};
            px[to+(size_t(y)*half+x)*n+k]=(unsigned char)((c(0,0)+c(1,0)+c(0,1)+c(1,1)+2)/4);
        }
        at=to;
    }
    return made;
}
void remakeGlass(int w,int h){
    if(art.glass.id){
        for(auto& v:art.glassLevel)sg_destroy_view(v);
        sg_destroy_view(art.glassView);sg_destroy_image(art.glass);
    }
    sg_image_desc d{};
    d.usage.color_attachment=true;d.width=art.glassW=w;d.height=art.glassH=h;
    d.num_mipmaps=pageLevels;d.sample_count=1;d.pixel_format=SG_PIXELFORMAT_RGBA8;d.label="phone page";
    art.glass=sg_make_image(d);
    sg_view_desc v{};v.texture.image=art.glass;art.glassView=sg_make_view(v);
    for(int i=0;i<pageLevels;i++){
        v={};v.color_attachment.image=art.glass;v.color_attachment.mip_level=i;
        art.glassLevel[i]=sg_make_view(v);
    }
    if(sg_query_view_state(art.glassLevel[0])!=SG_RESOURCESTATE_VALID)throw std::runtime_error("Phone page failed");
    art.drawn.clear();
}
} // namespace

void load(sg_pixel_format format){
    auto data=readAsset("episode.ui");
    constexpr size_t cooked=512,fonts=2048*2048, photos=1536*1536*4;
    if(data.size()!=cooked*4+fonts+photos+14182)throw std::runtime_error("Invalid handset art");
    std::memcpy(art.widths,data.data(),cooked*4);
    auto p=reinterpret_cast<const unsigned char*>(data.data())+cooked*4;
    std::vector<unsigned char> sheet(p,p+fonts);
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
    auto image=[](std::vector<unsigned char>& px,int side,int n,int levels,sg_pixel_format f){
        sg_image_desc im{};im.width=im.height=side;im.pixel_format=f;
        im.num_mipmaps=halved(px,side,n,levels);im.data={px.data(),px.size()};
        return sg_make_image(im);
    };
    art.fonts=image(sheet,2048,1,4,SG_PIXELFORMAT_R8);
    std::vector<unsigned char> pictures(p+fonts,p+fonts+photos);
    art.photos=image(pictures,1536,4,6,SG_PIXELFORMAT_RGBA8);
    art.small.assign(pictures.end()-48*48*4,pictures.end());
    art.wave.assign(p+fonts+photos,p+fonts+photos+14182);
    sg_view_desc v{};v.texture.image=art.fonts;art.fontView=sg_make_view(v);
    v.texture.image=art.photos;art.photoView=sg_make_view(v);
    sg_sampler_desc sd{};sd.min_filter=sd.mag_filter=sd.mipmap_filter=SG_FILTER_LINEAR;
    sd.wrap_u=sd.wrap_v=SG_WRAP_CLAMP_TO_EDGE;
    art.sampler=sg_make_sampler(sd);
    art.mesh.reserve(capacity);
    sg_buffer_desc b{};b.size=sizeof(Vtx)*capacity;b.usage.write_transient=true;
    art.buffer=sg_make_buffer(b);art.pageBuffer=sg_make_buffer(b);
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
    if(art.glass.id){
        for(auto& v:art.glassLevel)sg_destroy_view(v);
        sg_destroy_view(art.glassView);sg_destroy_image(art.glass);
    }
    sg_destroy_pipeline(art.pipe);sg_destroy_pipeline(art.pagePipe);sg_destroy_shader(art.shader);
    sg_destroy_buffer(art.buffer);sg_destroy_buffer(art.pageBuffer);
    sg_destroy_view(art.fontView);sg_destroy_view(art.photoView);sg_destroy_image(art.fonts);sg_destroy_image(art.photos);
    sg_destroy_sampler(art.sampler);art={};
}
void reset(){ui={};menu={};art.hits.clear();art.keys.clear();}
bool keypad(){return ui.pad;}
bool idle(){return !ui.held && !ui.touching && ui.quiet>1.5f && std::abs(ui.speed)<1;}
void watch(const Story* story){watched=story;}
void measure(float* box,float* edge){
    box[0]=W;box[1]=H;
    edge[0]=top;edge[1]=right;edge[2]=bottom;edge[3]=left;
}
bool finger(float* at){
    at[0]=ui.touch[0];at[1]=ui.touch[1];
    return ui.touching;
}
// The page of one phone, drawn when it has changed: far ones five times a
// second, one before the eyes thirty, or fifteen while the recording runs.
sg_view page(bool maya,bool far,float scale,float* mean){
    if(!watched || !art.pagePipe.id)return {};
    const Story& s=*watched;
    const int as=maya*2+far;
    const bool side=ui.now.side && maya && !far;
    int w=int(handset::pageW*scale),h=int(handset::pageH*scale);
    if(w!=art.glassW || h!=art.glassH)remakeGlass(w,h);
    const float often=far?5:ui.touching || ui.clock-ui.touched<1.5f || !s.playing?31:15;
    if(as!=ui.paintedAs || art.drawn.empty() || ui.clock-ui.painted>1/often || ui.clock<ui.painted){
        ui.painted=ui.clock;ui.paintedAs=as;
        const float hold[]={W,H,mid,clipTop,clipBottom};
        art.mesh.swap(art.page);art.mesh.clear();art.keys.clear();
        for(auto& q:samples)q[0]=q[1]=q[2]=0;
        W=handset::pageW;H=handset::pageH;mid=W/2;clipTop=0;clipBottom=H;onGlass=true;faint=1;
        if(maya)mayaPage(s,far,side);else julesPage(s,far);
        onGlass=turned=false;faint=1;
        W=hold[0];H=hold[1];mid=hold[2];clipTop=hold[3];clipBottom=hold[4];
        art.mesh.swap(art.page);
        for(int k=0;k<3;k++){
            float sum=0;
            for(auto& q:samples)sum+=q[k]*q[k];
            ui.mean[k]=sum/72+.02f;
        }
        const auto& now=art.page;
        if(!now.empty() && now.size()<=capacity &&
           (now.size()!=art.drawn.size() || std::memcmp(now.data(),art.drawn.data(),now.size()*sizeof(Vtx)))){
            art.drawn=now;
            sg_write_buffer_desc write{};write.src.data={now.data(),now.size()*sizeof(Vtx)};write.dst.buffer=art.pageBuffer;
            sg_write_buffer_transient(write);
            sg_bindings b{};b.vertex_buffers[0]=art.pageBuffer;b.views[VIEW_letters]=art.fontView;b.views[VIEW_album]=art.photoView;
            b.samplers[SMP_smoothInk]=art.sampler;
            for(int i=0;i<pageLevels;i++){
                sg_pass pass{};
                pass.attachments.colors[0]=art.glassLevel[i];
                pass.action.colors[0].load_action=SG_LOADACTION_CLEAR;
                pass.action.colors[0].clear_value={0,0,0,1};
                pass.label="phone page";
                sg_begin_pass(pass);
                sg_apply_pipeline(art.pagePipe);sg_apply_bindings(b);sg_draw(0,int(now.size()),1);
                sg_end_pass();
            }
        }
    }
    if(mean)std::copy_n(ui.mean,3,mean);
    return art.glassView;
}
void cancelTouch(){ui.touching=false;ui.held=false;ui.speed=0;menu.velocity=0;menu.drag=0;}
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
    const bool open=W/H>.8f && W/H<1.6f; // a phone that folds, open: its corners keep less
    top=st.touch?(open?24:wide?0:59):6;bottom=st.touch?(wide?21:34):8;
    left=right=st.touch?(open || !wide?0:59):0;
    margin=left+18;
    art.mesh.clear();art.hits.clear();
    ui.clock+=dt;ui.quiet+=dt;
    watched=&s;
    if(!(ui.touching && ui.clock-ui.landed<.7f && ui.quadSeen && st.seen)){
        // The hand sways and rises, a thumb does not: a button stays where the
        // thumb came down on it, for as long as a press takes.
        ui.quadSeen=st.seen;
        std::copy_n(&st.quad[0][0],8,&ui.quad[0][0]);
    }
    if(!st.up)ui.touching=false;
    ui.now=st;
    if(!st.paused){
        ui.fade=std::clamp(ui.fade+dt*(s.black?4.f:-.9f),0.f,1.f);
        ui.title=std::clamp(ui.title+dt*(s.title?.625f:-.625f),0.f,1.f);
        if(ui.rings!=s.ripples){ui.rings=s.ripples;ui.ripple=0;}else ui.ripple+=dt;
        if(ui.last!=s.screen){ui.quiet=0;ui.last=s.screen;}
        if(!s.digits.empty() || s.tries>0)ui.pad=true;
        if(!ui.held){ui.scroll=std::clamp(ui.scroll+ui.speed*dt,0.f,max(0.f,ui.limit));ui.speed*=std::exp(-dt*7);}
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
    ui.cursor=s.t;
    if(art.mesh.empty() || art.mesh.size()>capacity)return;
    sg_write_buffer_desc write{};write.src.data={art.mesh.data(),art.mesh.size()*sizeof(Vtx)};write.dst.buffer=art.buffer;
    sg_write_buffer_transient(write);
    sg_bindings b{};b.vertex_buffers[0]=art.buffer;b.views[VIEW_letters]=art.fontView;b.views[VIEW_album]=art.photoView;
    b.samplers[SMP_smoothInk]=art.sampler;
    sg_apply_pipeline(art.pipe);sg_apply_bindings(b);sg_draw(0,int(art.mesh.size()),1);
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
bool find(Input in,float* out){
    for(bool page:{true,false})for(auto& t:page?art.keys:art.hits)
        if(t.input.cmd==in.cmd && (in.cmd!=Cmd::action || (t.input.action==in.action && t.input.value==in.value)) &&
           (in.cmd!=Cmd::tab || t.input.value==in.value)){
            float x=t.rect.x+t.rect.w/2,y=t.rect.y+t.rect.h/2;
            if(!page){out[0]=x/W;out[1]=y/H;return true;}
            if(ui.now.up && !ui.now.corner && landing(x,y,out))return true;
        }
    return false;
}
void scroll(float amount){
    if(menu.page){menu.offset=std::clamp(menu.offset-amount*28,0.f,menu.limit);menu.velocity=0;return;}
    ui.scroll=std::clamp(ui.scroll-amount*21.f,0.f,ui.limit);ui.speed=0;}
bool contact(uintptr_t id,int phase,float nx,float ny,Input& result){
    float x=nx*W,y=ny*H,u=0,v=0;
    // Blank glass is just as touchable as the buttons: the thumb goes there.
    const bool glass=!phase?glassAt(nx,ny,u,v):onto(nx,ny,u,v,false);
    const bool resting=ui.touching && id==ui.glassFinger;
    if(!phase && glass && !ui.touching){
        ui.touching=true;ui.glassFinger=id;ui.landed=ui.touched=ui.clock;ui.quiet=0;
        ui.touch[0]=u;ui.touch[1]=v;
    }else if(phase && ui.touching && id==ui.glassFinger){
        ui.touched=ui.clock;ui.quiet=0;
        if(glass){ui.touch[0]=std::clamp(u,0.f,1.f);ui.touch[1]=std::clamp(v,0.f,1.f);}
        if(phase>=2)ui.touching=false;
    }
    if(!phase){
        if(ui.held)return hit(nx,ny);
        ui.press=0;ui.quiet=0;
        if(menu.page){
            menu.down=y;menu.velocity=0;menu.scrolling=false;menu.sliding=false;
        }
        auto take=[&](const std::vector<Target>& all,float a,float b,bool page){
            for(auto it=all.rbegin();it!=all.rend();++it)if(it->rect.has(a,b)){
                ui.finger=id;ui.target=*it;ui.held=true;ui.onPage=page;ui.start=page && ui.now.side?b:a;
                ui.previous=b;ui.grab=ui.cursor;ui.speed=0;
                return true;
            }
            return false;
        };
        if(!take(art.hits,x,y,false) && glass)take(art.keys,u*handset::pageW,v*handset::pageH,true);
        if(!ui.held && glass)return true; // nothing there, but nobody looks round with it
    }
    if(!ui.held || id!=ui.finger)return resting;
    auto b=ui.target.rect;auto in=ui.target.input;
    const bool page=ui.onPage;
    if(page){
        if(!glass && phase<2)return true;
        x=u*handset::pageW;y=v*handset::pageH;
    }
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
    if(in.cmd==Cmd::scroll){
        if(phase==1){
            ui.scroll=std::clamp(ui.scroll-(y-ui.previous),0.f,ui.limit);
            ui.speed=std::clamp(-(y-ui.previous)*42,-1500.f,1500.f);ui.previous=y;
        }
    }else if(in.cmd==Cmd::coarse || in.cmd==Cmd::fine){
        // On its side the recording runs down the page.
        const bool side=page && ui.now.side;
        const float along=side?y:x,from=side?b.y:b.x,span=side?b.h:b.w;
        if(phase==3 || phase==2)result=Input(Action::drop);
        else if(in.cmd==Cmd::coarse)result=Input(Action::seek,(along-from)/span*recording().length);
        else if(std::abs(along-ui.start)>2)result=Input(Action::seek,ui.grab+(ui.start-along)/7.);
    }else if(phase==2 && b.has(x,y)){
        switch(in.cmd){
            case Cmd::pad:ui.pad=true;break;
            case Cmd::tab:ui.tab=int(in.value);ui.scroll=ui.speed=0;break;
            case Cmd::confirm:ui.confirm=true;break;
            case Cmd::cancel:ui.confirm=false;break;
            default:result=in;break;
        }
    }
    return true;
}
}
