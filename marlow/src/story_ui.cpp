#include "story_ui.hpp"
#include "handset.hpp"
#include "settings.hpp"
#ifdef __APPLE__
#include <TargetConditionals.h>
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
constexpr Color cream=MARLOW_TYPE, gold=MARLOW_ACCENT, white=0xffffffff, dim=0xc4c5caff, green=MARLOW_POSITIVE,
    red=MARLOW_NEGATIVE, ink=0x110f11ff, panel=0x222630ef, dark=0x0c0c11ff, glass=MARLOW_SURFACE;
enum Font { body,bold,serif,mono };
struct Vtx {float x,y,u,v,dx,dy,w,h,r,mode; Color c;};
struct Rect {
    float x,y,w,h;
    bool has(float a,float b)const{return a>=x && b>=y && a<=x+w && b<=y+h;}
};
struct Target {Rect rect{}; Input input;};
struct {
    sg_image fonts{},photos{};
    sg_view fontView{},photoView{};
    sg_pipeline pipe{};
    sg_buffer buffer{};
    sg_shader shader{};
    sg_sampler sampler{};
    float widths[512]{};
    std::vector<Vtx> mesh;
    std::vector<Target> hits;
    std::vector<unsigned char> wave;
} art;
struct ScreenState {
    handset::Motion motion;
    uintptr_t glassPointer=0;
    bool glassVisible=false;
    bool pad=false, confirm=false, held=false;
    uintptr_t finger=0;
    float press=0,quiet=0;
    bool tracking=false;
    Target target{};
    float start=0,previous=0,scroll=0,speed=0,limit=0,clock=0,fade=0,lift=0,ripple=0,title=0;
    int tab=0,rings=0;
    double cursor=0,grab=0;
    Screen last=Screen::none;
} ui;
constexpr size_t capacity=60000;
float W,H,top,bottom,margin,mid,minHit;
bool wide;
float clipTop,clipBottom;
Rect display;
float glassScale=1;
bool onGlass=false;
Rect projected(Rect b){
    if(!onGlass)return b;
    return {display.x+b.x*glassScale,display.y+b.y*glassScale,b.w*glassScale,b.h*glassScale};
}
Color alpha(Color c,float f){return (c&0xffffff00u)|unsigned((c&255)*std::clamp(f,0.f,1.f));}
Color native(Color c){return (c>>24)|((c>>8)&0xff00u)|((c<<8)&0xff0000u)|(c<<24);}
void quad(Rect b,Color c,float r=0,float mode=1,Rect uv={},Color end=0){
    if(b.w<=0 || b.h<=0 || b.y>=clipBottom || b.y+b.h<=clipTop)return;
    float t=max(0.f,(clipTop-b.y)/b.h),low=min(1.f,(clipBottom-b.y)/b.h);
    auto v=[&](float a,float d,Color color){
        return Vtx{2*(b.x+b.w*a)/W-1,1-2*(b.y+b.h*d)/H,uv.x+a*uv.w,uv.y+d*uv.h,
            (a-.5f)*b.w,(d-.5f)*b.h,b.w*.5f,b.h*.5f,r,mode,native(color)};
    };
    if(!end)end=c;
    auto a=v(0,t,c),b1=v(1,t,c),c1=v(1,low,end),d=v(0,low,end);
    art.mesh.insert(art.mesh.end(),{a,b1,c1,a,c1,d});
}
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
float width(const string& str,float size,int font=body,float track=0){
    float w=0;
    for(size_t i=0;i<str.size();)w+=art.widths[font*128+glyph(str,i)]*size/52+track;
    return w;
}
// Vertical centre, horizontal anchor from zero (left) to one (right).
void text(float x,float y,const string& str,float size,Color c=cream,int f=body,float anchor=.5f,float track=0){
    x-=width(str,size,f,track)*anchor;
    float k=size/52;
    for(size_t i=0;i<str.size();){
        int n=f*128+glyph(str,i);
        if(n%128)quad({x-5*k,y-36*k,64*k,80*k},c,0,0,{(n%32)*64.f/2048,(n/32)*80.f/2048,64.f/2048,80.f/2048});
        x+=art.widths[n]*k+track;
    }
}
using Lines=std::vector<string>;
Lines wrap(const string& str,float w,float size,int f=body){
    Lines out;
    string line;
    for(size_t i=0;i<str.size();){
        size_t j=str.find_first_of(" \n",i);
        string word=str.substr(i,j-i);
        if(!line.empty() && width(line+" "+word,size,f)>w){out.push_back(line);line.clear();}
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
    b=projected(b);
    float dx=max(0.f,minHit-b.w),dy=max(0.f,minHit-b.h);
    art.hits.push_back({{b.x-dx*.5f,b.y-dy*.5f,b.w+dx,b.h+dy},in});
}
// Portable icons are drawn in a 24-point box with round stroke ends. This
// keeps the same optical weight on high-DPI screens without a platform font.
enum class Icon { none,play,pause,next,previous,down,up,backspace,call,hang,handset,
                  wave,compass,home,torch,arrow,settings,chat,restart,check,back,forward };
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
            v.x=(ox+(v.dx*dx-v.dy*dy)/len)*2/W-1;
            v.y=1-(oy+(v.dx*dy+v.dy*dx)/len)*2/H;
        }
    };
    auto disk=[&](float x,float y,float r){quad({cx+(x-12-r)*k,cy+(y-12-r)*k,2*r*k,2*r*k},color,r*k);};
    auto play=[&](float direction){
        auto point=[&](float x,float y){
            return Vtx{2*(cx+direction*x*k)/W-1,1-2*(cy+y*k)/H,0,0,0,0,1,1,0,1,native(color)};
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
    case Icon::down:line(5,9,12,16,2.5f);line(12,16,19,9,2.5f);break;
    case Icon::up:line(5,15,12,8);line(12,8,19,15);break;
    case Icon::check:line(4,12,10,18);line(10,18,20,6);break;
    case Icon::handset:line(6,4,6,20);line(18,4,18,20);line(7,3,17,3);line(7,21,17,21);line(10,18,14,18,1.4f);break;
    case Icon::wave:line(3,10,3,14);line(8,5,8,19);line(13,2,13,22);line(18,7,18,17);line(22,10,22,14);break;
    case Icon::torch:line(6,3,18,3);line(7,7,10,11);line(17,7,14,11);line(7,7,17,7);line(10,11,10,21);line(14,11,14,21);line(10,21,14,21);break;
    case Icon::call:line(5,5,6,9,5.5);line(5,8,8,13,3.6);line(8,13,12,17,3.6);line(12,17,17,19,3.6);line(16,18,20,19,5.5);break;
    case Icon::hang:line(3,14,5,12,5);line(19,12,21,14,5);line(4,12,9,10,3.6);line(9,10,15,10,3.6);line(15,10,20,12,3.6);break;
    case Icon::backspace:line(2,12,8,5);line(2,12,8,19);line(8,5,21,5);line(8,19,21,19);line(21,5,21,19);line(11,9,17,15);line(11,15,17,9);break;
    case Icon::home:line(2,11,12,3);line(12,3,22,11);line(5,9,5,20);line(19,9,19,20);line(5,20,19,20);break;
    case Icon::compass:line(3,10,21,3);line(21,3,14,21);line(14,21,11,13);line(11,13,3,10);break;
    case Icon::settings:
        for(int i=0;i<3;i++){float y=5+7*i,x=i==1?15:8;line(3,y,21,y,1.6f);disk(x,y,2.7f);}break;
    case Icon::restart:
        for(int i=0;i<16;i++){float a=3.72f+.327f*i;line(12+8*std::cos(a),12+8*std::sin(a),12+8*std::cos(a+.327f),12+8*std::sin(a+.327f));}
        line(4,3,4,9);line(4,9,10,9);break;
    case Icon::chat:line(4,5,20,5);line(3,6,3,16);line(21,6,21,16);line(4,17,7,17);line(7,17,7,21);line(7,21,12,17);line(12,17,20,17);break;
    default:break;
    }
}
void surface(Rect b,Color bg,float radius,float pressure=0){
    radius=min(radius,b.h*.5f);
    if((bg&255)>1){
        bool neutral=bg==panel || bg==glass;
        quad({b.x,b.y+2,b.w,b.h},0x0000002b,radius);
        quad(b,neutral?MARLOW_SURFACE_TOP:bg,radius,3,{},bg);
    }
    if(pressure>.01f)quad(b,alpha(white,.16f*pressure),radius);
}
float pressure(Rect box){
    box=projected(box);
    const auto& b=ui.target.rect;
    return std::abs(b.x+b.w*.5f-box.x-box.w*.5f)<1 && std::abs(b.y+b.h*.5f-box.y-box.h*.5f)<1 ? ui.press:0;
}
void button(Rect hit,const string& label,Input action,Color bg=glass,Color col=cream,float size=14,float r=26,Icon icon=Icon::none){
    float push=pressure(hit),scale=1-(1-MARLOW_PRESS)*push;
    float cx=hit.x+hit.w/2,cy=hit.y+hit.h/2;
    Rect b{cx-hit.w*scale/2,cy-hit.h*scale/2,hit.w*scale,hit.h*scale};
    surface(b,bg,r,push);
    float glyphSize=icon==Icon::none?0:label.empty()?min(31.f,b.h*.49f):size*1.25f;
    float lead=glyphSize+(glyphSize && !label.empty()?8:0);
    if(!label.empty()){
        size=min(size*scale,size*(b.w-lead-12)/max(1.f,width(label,size,bold)));
        text(cx+lead*.5f,cy,label,size,col,bold);
    }
    if(glyphSize)symbol(icon,cx-(width(label,size,bold)+lead-glyphSize)*.5f,cy,glyphSize,col);
    target(hit,action);
}
#include "menu.inl"
void speech(float x,float end,float w,const Subtitle& sub,const string& hint,float fs=16){
    string words=sub.text.empty()?hint:sub.text;
    if(words.empty())return;
    bool name=!sub.text.empty() && !sub.who.empty() && sub.who!="Jules";
    float who=name?width(sub.who,12,bold)+9:0;
    float phrase=width(words,fs);
    if(name && who+phrase<=w-26){
        float rw=who+phrase+26,h=fs*1.32f+14;
        quad({x-rw/2,end-h,rw,h},0x06070a99,11);
        text(x-rw/2+13,end-h/2+1,sub.who,12,gold,bold,0);
        text(x-rw/2+13+who,end-h/2,words,fs,white,body,0);
        return;
    }
    auto rows=wrap(words,w-26,fs);
    float h=rows.size()*fs*1.32f+(name?34:16);
    float rw=0;for(auto& row:rows)rw=max(rw,width(row,fs));
    rw=max(rw+26,name?width(sub.who,12,bold)+26:0.f);
    quad({x-rw/2,end-h,rw,h},0x050509ce,12);
    if(name)text(x,end-h+16,sub.who,12,gold,bold);
    lines(x,end-h/2+(name?9:0),rows,fs,sub.text.empty()?cream:white);
}
void recents(const Story& s){
    float w=W;
    if(W<260){
        quad({0,0,W,H},0x26212aff,17,1,{},0x090b13ff);
        text(17,19,"11:08",11,white,bold,0);
        text(W-16,19,to_string(s.s.battery)+"%",11,0xff766dff,bold,1);
        bool away=s.s.rang;
        float y=H-(away?85:34);
        if(s.line==Line::idle){
            text(14,53,"Recents",21,white,bold,0);
            const char* names[]={"Maya","Maya","Officer Pruitt","Mom"};
            for(int i=0;i<4;i++){
                float cy=92+i*46;
                if(!i)photo({12,cy-15,30,30},1,15);
                else{quad({12,cy-15,30,30},0x464653ff,15);text(27,cy,i==2?"OP":"M",11,white,bold);}
                text(50,cy-7,names[i],14,i==3?0xff766dff:white,bold,0);
                text(50,cy+9,!i&&s.s.declined?"Call declined":i==2?"Message":i==3?"Missed":"Outgoing",12,dim,body,0);
                quad({50,cy+22,W-60,.8f},0xffffff29);
            }
            if(s.canCall())button({10,y-24,W-20,48},"Call Maya",Action::call,green,white,15,24,Icon::call);
        }else{
            photo({mid-41,51,82,82},1,41);
            text(mid,163,"Maya",23,white,bold);
            text(mid,190,s.line==Line::declined?"Call declined":"Calling…",15,dim);
            if(s.window)button({8,y-78,W-16,48},s.wound?"Raise window":"Lower window",Action::wind,panel,white,13,24);
            if(s.line==Line::calling)button({10,y-24,W-20,48},"Hang up",Action::hangUp,red,white,15,24,Icon::hang);
        }
        if(away)button({10,H-55,W-20,48},"Put it away",Action::phone,0x00000001,dim,13,22,Icon::down);
        return;
    }
    float h=H;
    float x=0,y=0;
    float cx=x+w/2;
    quad({x-1.5f,y-1.5f,w+3,h+3},0x94939aff,30);
    quad({x,y,w,h},0x1c1c26ff,29,1,{},0x07070aff);
    text(x+24,y+21,"11:08",12,white,bold,0);
    text(x+w-42,y+21,to_string(s.s.battery)+"%",12,0xff766dff,bold,1);
    quad({x+w-36,y+16,17,10},0xff766dff,2);quad({x+w-34,y+18,13,6},dark,1);
    bool away=s.s.rang;
    if(s.line==Line::idle){
        float space=(h-(away?142:99))/5;
        float cy=y+34;
        auto row=[&](string a,string b,string t,int id,float n=1){
            float m=cy+space*n*.5f,px=x+60;
            if(!id)photo({x+15,m-17,34,34},1,17);
            else{quad({x+15,m-17,34,34},0x444454ff,17);text(x+32,m,id==1?"OP":"M",12,white,bold);}
            text(px,m-(n==2?14:8),a,14,id==2?0xff766dff:white,bold,0);
            text(x+w-17,m-(n==2?14:8),t,11,dim,body,1);
            lines(px,m+9,wrap(b,w-74,11.5f),11.5f,dim,0);
            cy+=space*n;
            quad({px,cy,w-76,.7f},0xffffff33);
        };
        row("Maya",s.s.declined?"Call declined":"Outgoing",away?"now":"11:05 PM",0);
        row("Maya","Outgoing","11:02 PM",0);
        row("Officer Pruitt","I’m so sorry for your loss. Call me on this number at any hour.","10:36 PM",1,2);
        row("Mom","Missed call","10:22 PM",2);
        if(s.canCall())button({x+19,y+h-(away?101:59),w-38,48},"Call Maya",Action::call,green,white,16,24,Icon::call);
    }else{
        float cy=y+h*.255f;
        photo({cx-48,cy-48,96,96},1,48);
        text(cx,cy+68,"Maya",25,white,bold);
        text(cx,cy+96,s.line==Line::declined?"Call declined":"Calling…",15,dim);
        if(s.window)button({x+18,y+h-154,w-36,47},s.wound?"Raise window":"Lower window",Action::wind,panel,cream,14,24,s.wound?Icon::up:Icon::down);
        if(s.line==Line::calling)button({x+18,y+h-103,w-36,47},"Hang up",Action::hangUp,red,white,15,24,Icon::hang);
    }
    if(away)button({x+20,y+h-51,w-40,46},"Put it away",Action::phone,0x00000001,dim,13,22,Icon::down);

}
void lock(const Story& s){
    float w=min(W,H*.79f),x=mid-w/2;
    quad({0,0,W,H},dark,17);
    photo({x,0,w,H},0,17);
    quad({x,0,w,H},ui.pad?0x030309bf:0x05060c46,17,1,{},ui.pad?0x05060cea:0x05060c99);
    if(!ui.pad){
        text(mid,top+65,"11:21",min(69.f,w/5),white,bold);
        float bw=min(w-28,372.f);
        for(int n=0;n<2;n++){
            float y=H-bottom-176+n*65;
            quad({mid-bw/2,y,bw,59},0x222128cf,17);
            text(mid-bw/2+15,y+19,n?"Missed call":"Jules",14,white,bold,0);
            text(mid-bw/2+15,y+40,n?"No name":to_string(max(4,3+s.s.calls))+" missed calls",13,white,body,0);
            if(!n || W>230)text(mid+bw/2-15,y+18,n?"11:00 PM":"now",11,dim,body,1);
        }
        text(mid,H-bottom-22,"Tap to unlock",14,white,bold);
        target({0,0,W,H},Cmd::pad);
        return;
    }
    if(W<260){
        text(mid,67,s.tries && !s.knowing?"Wrong passcode":"Enter passcode",15,white,bold);
        for(int i=0;i<4;i++)quad({mid-37+i*22.f,87,8,8},size_t(i)<s.digits.size()?white:0xffffff55,4);
        float step=54,first=H-202;
        for(int i=0;i<12;i++){
            float x=mid+(i%3-1)*step-24,y=first+i/3*step-24;
            if(i==9){
                if(s.tries>=4 && !s.knowing)button({x,y,48,48},"Help",Action::birthday,panel,white,13,24);
            }else if(i==11)button({x,y,48,48},"",Action::erase,0x00000001,white,13,22,Icon::backspace);
            else button({x,y,48,48},to_string((i+1)%11),Input(Action::digit,(i+1)%11),0xffffff37,white,22,24);
        }
        return;
    }
    float step=min(86.f,(H-top-bottom-115)/4),key=step-9,y=(H+top-bottom)/2+54;
    text(mid,y-step*2-97,s.tries && !s.knowing?"Wrong passcode":"Enter passcode",18,white);
    for(int n=0;n<4;n++){
        float a=mid+(n-1.5f)*27;
        quad({a-6,y-2*step-73,12,12},white,6);
        if(size_t(n)>=s.digits.size())quad({a-4.5f,y-2*step-71.5f,9,9},dark,4.5f);
    }
    speech(mid,y-step*2-2,min(320.f,W-30),s.subtitle,s.hint,13);
    if(s.tries>=4 && !s.knowing)
        button({mid-step*1.62f,y+step*1.5f-key/2,step*.99f,key},"Ask Jules",Action::birthday,panel,cream,13,18);
    for(int n=0;n<12;n++)if(n!=9){
        float cx=mid+(n%3-1)*step*1.12f,cy=y+(n/3-1.5f)*step;
        if(n==11)button({cx-key/2,cy-key/2,key,key},"",Action::erase,0x00000001,white,13,22,Icon::backspace);
        else button({cx-key/2,cy-key/2,key,key},to_string((n+1)%11),Input(Action::digit,(n+1)%11),0xffffff37,white,24,40);
    }
}
void messages(const Story& s){
    float w=min(526.f,W-2*margin),x=mid-w/2;
    float y=top+8;
    auto& all=threads();
    for(int n=0;n<int(all.size());n++){
        float tw=(w-52)/3;
        button({x+tw*n,y,tw-4,41},all[n].title,Input(Cmd::tab,n),ui.tab==n?gold:panel,ui.tab==n?ink:white,12,21);
    }
    float edge=H-bottom-112;
    Rect recordingRow{x,edge,w,54};
    surface(recordingRow,panel,19,pressure(recordingRow));
    quad({x+11,edge+10,34,34},gold,17);
    symbol(Icon::play,x+29,edge+27,19,ink);
    text(x+57,edge+18,"Kitchen floor, take 7",14,cream,bold,0);
    text(x+57,edge+37,"Thu, 10:06 PM",12,dim,body,0);
    symbol(Icon::wave,x+w-26,edge+27,23,gold);
    target(recordingRow,Action::playSeven);
    button({x,edge+58,w,46},"The last reel",Action::tape,0x00000001,gold,14,22,Icon::wave);
    if(!s.subtitle.text.empty()){speech(mid,edge-4,w,s.subtitle,"",14);edge-=76;}
    else if(!s.hint.empty()){speech(mid,edge-4,w,{},s.hint,13);edge-=52;}
    clipTop=y+50;clipBottom=max(clipTop,edge-6);
    target({x,clipTop,w,clipBottom-clipTop},Cmd::scroll);
    float pen=clipBottom+ui.scroll;
    auto& bubbles=all[ui.tab].bubbles;
    for(auto it=bubbles.rbegin();it!=bubbles.rend();++it){
        auto& b=*it;
        auto rows=wrap(b.text,w*.84f-28,15);
        float bw=0;
        for(auto& str:rows)bw=max(bw,width(str,15));
        bw+=28;
        float h=rows.size()*15*1.32f+18,bx=b.mine?x+w-bw:x;
        quad({bx,pen-h,bw,h},b.mine?0x493765ff:panel,16);
        // Start at the latest message without cutting a line in two.
        float lineY=pen-h+9+15*.66f;
        for(auto& line:rows){
            if(lineY-8>clipTop && lineY+9<clipBottom)text(bx+14,lineY,line,15,white,body,0);
            lineY+=15*1.32f;
        }
        pen-=h+7;
        if(!b.time.empty()){if(pen>clipTop+19 && pen-5<clipBottom)text(mid,pen-12,b.time,11,dim);pen-=28;}
    }
    ui.limit=max(0.f,clipTop-pen+ui.scroll);
    ui.scroll=std::clamp(ui.scroll,0.f,ui.limit);
    if(ui.limit>0){
        float span=clipBottom-clipTop;
        float height=span*span/(span+ui.limit);
        quad({x+w+6,clipTop+(span-height)*(1-ui.scroll/ui.limit),2,height},0xffffff68,1);
    }
    clipTop=0;clipBottom=H;
}
void tape(const Story& s){
    auto& rec=recording();
    float w=min(600.f,W-2*margin),x=mid-w/2;
    float y=top+12,available=H-bottom-y;
    bool compact=available<492 && w>464;
    float play=H-bottom-(compact?37:98),small=play-(compact?65:73),clock=y+min(105.f,available*.19f);
    text(compact?x:mid,y+15,"The last reel",17,white,bold,compact?0:.5f);
    text(compact?x:mid,y+37,"1:58:11  •  Ended by incoming call",12,dim,body,compact?0:.5f);
    if(compact)clock=y+18;
    text(mid,clock,rec.clock(s.t),26,white,mono);
    float tall=min(158.f,max(46.f,small-clock-128)),cy=(clock+small-65)/2;
    const double pixels=7;
    for(int j=-int(w/pixels)-1;j<=int(w/pixels)+1;j++){
        int i=int(s.t*2)+j;
        float a=mid+float((i*.5-s.t)*pixels);
        if(i<0 || i>=int(art.wave.size()) || a<x || a>x+w)continue;
        float h=2+(tall-2)*std::sqrt(art.wave[i]/255.f);
        quad({a-1.1f,cy-h/2,2.2f,h},a<mid?gold:0x9a98a7ff,1);
    }
    quad({mid-1,cy-tall/2-3,2,tall+6},0xff6452ff,1);
    target({x,cy-tall/2-6,w,tall+12},Cmd::fine);
    Subtitle words=s.subtitle;
    if(words.text.empty() && s.playing)words=rec.line(s.t);
    speech(mid,small-28,w,words,s.hint.empty()?"Drag the waveform or jump between sounds.":s.hint,compact?13:15);
    int bars=int(w/2.5f);
    for(int i=0;i<bars;i++){
        int start=int(i*art.wave.size()/bars),end=int((i+1)*art.wave.size()/bars);
        int peak=*std::max_element(art.wave.begin()+start,art.wave.begin()+end);
        float h=3+38*peak/255.f;
        double at=i*rec.length/bars;
        quad({x+w*i/bars,small-h/2,1.68f,h},at>s.reach()?0x413f49ff:at<s.t?gold:dim,.7f);
    }
    quad({x+float(w*s.t/rec.length)-1,small-24,2,48},0xff6553ff,1);
    target({x,small-27,w,54},Cmd::coarse);
    button({mid-123,play-25,50,50},"",Input(Action::jump,-1),glass,white,13,25,Icon::previous);
    button({mid-32,play-32,64,64},"",Action::toggle,gold,ink,14,32,s.playing?Icon::pause:Icon::play);
    button({mid+73,play-25,50,50},"",Input(Action::jump,1),glass,white,13,25,Icon::next);
    button({compact?x+w-110:mid-77,compact?play-22:play+39,compact?110.f:154.f,44},"Messages",Action::messages,0x00000001,gold,13,22,Icon::chat);
}
void maya(const Story& s){
    quad({0,0,W,H},0x1c1921ff,17,1,{},0x07080cff);
    if(s.incoming){
        photo({mid-62,top+22,124,124},2,62);
        text(mid,top+178,"Sam",30,white,bold);
        text(mid,top+205,s.picked?"Connected":"Incoming call",14,dim);
        if(!s.picked)button({margin,H-bottom-86,W-2*margin,56},"Answer",Action::answer,green,white,17,28,Icon::call);
        speech(mid,H-bottom-30,min(500.f,W-40),s.subtitle,"");
        return;
    }
    if(!s.s.unlocked)lock(s);
    else if(s.page==Page::messages)messages(s);else tape(s);
    float right=mid+min(W*.5f-margin,300.f);
    button({right-44,top+6,44,44},"",Action::phone,glass,white,21,22,Icon::down);
}
void exhibits(const Story& s){
    quad({0,0,W,H},0x050408ff,17);
    float w=min(372.f,W-48);
    auto items=s.exhibits();
    float y=(H-58*items.size()-50)*.5f;
    const char* a[]={"9:12 PM","9:13 PM","9:17 PM","Their messages","Her voicemail"};
    const char* b[]={"The balcony","Someone comes back in","“All right, Kit.”","Tonight, before the show","“Shh.”"};
    int index=0;
    for(auto e:items){
        Rect box=wide?Rect{mid-284+288.f*(index%2),48.f+72*(index/2),280,61}:Rect{mid-w/2,y,w,52};
        ++index;
        surface(box,panel,18,pressure(box));
        text(box.x+16,box.y+16,a[int(e)],14,white,bold,0);
        text(box.x+16,box.y+36,b[int(e)],12,dim,body,0);
        symbol(e==Exhibit::messages?Icon::chat:Icon::play,box.x+box.w-26,box.y+26,19,gold);
        target(box,Input(Action::show,int(e)));
        y+=58;
    }
    if(wide){text(mid,25,"Play it to him",16,cream,bold);y=H-58;}
    button({mid-90,y,180,48},"Not now",Action::cancel,glass);
}
// Project the interactive page after film grading at the display's native
// resolution. The touch regions follow the same placement during the lift.
void heldPage(const State& st,const Story& s){
    bool jules=!s.showing && s.screen==Screen::jules;
    float lift=st.raised*st.raised*(3-2*st.raised);
    auto g=handset::place(W/H,s.showing || (!jules && s.s.unlocked && !s.incoming),jules,lift);
    display={(g.x-g.w*.5f)*W,(g.y-g.h*.5f)*H,g.w*W,g.h*H};
    float savedW=W,savedH=H,savedTop=top,savedBottom=bottom,savedMargin=margin;
    bool compact=!g.wide && display.w<258 && !s.showing;
    onGlass=true;
    ui.glassVisible=true;
    W=g.wide?676.f:compact?174.f:320.f;
    glassScale=display.w/W;
    H=display.h/glassScale;
    mid=W/2;top=compact?2:9;bottom=compact?2:12;wide=g.wide;
    margin=wide?22:compact?7:14;
    clipBottom=H;
    size_t first=art.mesh.size();
    if(s.showing)exhibits(s);
    else if(jules)recents(s);
    else maya(s);
    // The metal rim is a mesh. The reflection tapers off across the glass.
    quad({0,0,W,H},0xbde5ff0c,17,1,{},0xbde5ff01);
    for(size_t i=first;i<art.mesh.size();i++){
        auto& v=art.mesh[i];
        if(st.mask.id)v.mode+=10;
        v.x=2*g.x-1+v.x*g.w;
        v.y=1-2*g.y+v.y*g.h;
    }
    onGlass=false;
    W=savedW;H=savedH;top=savedTop;bottom=savedBottom;margin=savedMargin;
    mid=W/2;wide=W>H;clipBottom=H;
    if(jules || (compact && ui.pad && !s.s.unlocked)){
        if(wide){
            float space=display.x-24;
            speech(space*.5f,H-bottom-35,min(360.f,space-10),s.subtitle,s.hint,15);
        }else speech(mid,display.y-6,W-30,s.subtitle,s.hint,14);
    }
}
void smallKey(float x,float y,Input in,Icon icon,bool lit=false){
    Rect box{x,y,50,50};
    float push=pressure(box);
    float k=1-.6f*std::clamp((ui.quiet-4)/.8f,0.f,1.f);
    float r=25-1.5f*push;
    quad({x+25-r,y+25-r,r*2,r*2},alpha(lit?cream:0x00000052,k),r);
    symbol(icon,x+25,y+26,21,alpha(ink,k*.55f));
    symbol(icon,x+25,y+25,21,alpha(lit?ink:cream,k));
    target(box,in);
}
void markers(const State& st){
    for(int i=0;i<st.dotCount;i++){
        auto& dot=st.dots[i];
        float x=dot.x*W,y=dot.y*H,r=dot.nearby?4.5f:2.5f;
        quad({x-r-2,y-r-2,r*2+4,r*2+4},0x00000044,r+2);
        quad({x-r,y-r,r*2,r*2},alpha(cream,dot.nearby?.95f:.5f),r);
        if(!dot.nearby)continue;
        quad({x-12,y-12,24,24},alpha(cream,.45f),12,4);
        text(x,y+27,dot.label,13,ink,bold);
        text(x,y+26,dot.label,13,cream);
    }
}
void play(const State& st,const Story& s,const MarlowState& info){
    bool active=st.mode==Mode::story;
    bool room=info.indoors;
    float head=top+5;
    if(active && ui.fade>0)quad({0,0,W,H},alpha(0x010104ff,ui.fade));
    if(active && s.black){
        if(s.title || ui.title>0)text(mid,H*.5f,"STILL LOGGED IN",min(72.f,W/7.8f),alpha(cream,ui.title),serif,.5f,2);
        else if(s.s.beat==Beat::car && s.subtitle.text.empty()){
            text(mid,H*.5f-14,"Maya",33,cream,serif);
            text(mid,H*.5f+25,"Calling…",14,alpha(dim,.68f+.25f*std::sin(ui.clock*3)));
        }
        speech(mid,H-bottom-39,min(470.f,W-36),s.subtitle,s.caption);
        return;
    }
    if(active && (s.screen!=Screen::none || s.showing)){
        heldPage(st,s);
        if(s.screen!=Screen::jules || s.showing)return;
    }
    else if(!info.nativeHUD){
        bool answering=active && s.choices;
        if(room)markers(st);
        float base=H-bottom-(room?(st.touch?84:28):info.parkedIntro && st.touch && wide?92:st.touch?(wide?32:164):36);
        if(answering){
            const char* labels[]={"Let it go","Press","Play it to him"};
            Action ways[]={Action::go,Action::press,Action::play};
            float w=min(372.f,W-24);
            float x=mid-w/2;
            base=H-bottom-(wide?134:280);
            quad({x,base,w,54},0x00000070,22);
            for(int i=0;i<3;i++)button({x+i*w/3,base,w/3,54},labels[i],ways[i],0x00000001,gold,14);
            base-=16;
        }
        if(active){
            float wrapWidth=wide?min(508.f,W-(st.touch?282:90)):W-80;
            if(room && !wide && !st.touch)base-=63;
            auto sub=s.subtitle.text.empty() && answering?s.standing:s.subtitle;
            speech(mid,base,wrapWidth,sub,s.hint,st.touch?17:16);
            if(prefs::on(PrefCaptions) && !s.caption.empty())speech(mid,base-96,wrapWidth,{},s.caption,13);
            float y=H-bottom-60-(room?0:st.touch?(wide?150:214):0);
            if(st.touch && info.parkedIntro && info.canLeave)
                button({W-margin-110,H-bottom-60,110,50},"Get out",Cmd::use,glass,cream,15,25,Icon::arrow);
            if(s.canPhone() && !answering && s.line!=Line::calling)smallKey(W-margin-50,y,Action::phone,Icon::handset);
            if(s.hasTorch())smallKey(margin,y,Action::torch,Icon::torch,s.torch);
            if(s.line==Line::calling)
                smallKey(W-margin-50,y,Action::hangUp,Icon::hang);
        }
        if(!st.touch && !room && active && (info.canLeave || info.canEnter))
            button({mid-80,H*.5f+36,160,48},info.driving?"E    Get out":"E    Get in",Cmd::use,glass,cream,14,24,Icon::arrow);
    }
    if(active && ui.ripple>0 && s.screen==Screen::none){
        float cx=mid+int(s.side)*(wide?W*.25f:W*.31f);
        float cy=H*.35f;
        for(int i=0;i<5;i++){
            float a=(.5f+.5f*std::sin(ui.clock*11+i*1.4f))*(ui.ripple*.55f);
            float h=6+21*a;
            quad({cx-16+7.f*i,cy-h*.5f,4,h},alpha(gold,min(1.f,ui.ripple)),2);
        }
    }
    if(info.nativeHUD)return;
    float x=(active && s.screen==Screen::jules && wide)?margin:W-margin-50;
    smallKey(x,head,Cmd::pause,Icon::pause);
}
} // namespace

void load(sg_pixel_format format){
    auto data=readAsset("episode.ui");
    constexpr size_t fonts=2048*2048, photos=1536*1536*4;
    if(data.size()!=sizeof art.widths+fonts+photos+14182)throw std::runtime_error("Invalid handset art");
    std::memcpy(art.widths,data.data(),sizeof art.widths);
    auto p=data.data()+sizeof art.widths;
    sg_image_desc im{};im.width=im.height=2048;im.pixel_format=SG_PIXELFORMAT_R8;im.data={p,fonts};
    art.fonts=sg_make_image(im);
    im.width=im.height=1536;im.pixel_format=SG_PIXELFORMAT_RGBA8;im.data={p+fonts,photos};
    art.photos=sg_make_image(im);
    art.wave.assign(p+fonts+photos,p+fonts+photos+14182);
    sg_view_desc v{};v.texture.image=art.fonts;art.fontView=sg_make_view(v);
    v.texture.image=art.photos;art.photoView=sg_make_view(v);
    sg_sampler_desc sd{};sd.min_filter=sd.mag_filter=SG_FILTER_LINEAR;
    sd.wrap_u=sd.wrap_v=SG_WRAP_CLAMP_TO_EDGE;
    art.sampler=sg_make_sampler(sd);
    art.mesh.reserve(capacity);
    sg_buffer_desc b{};b.size=sizeof(Vtx)*capacity;b.usage.write_transient=true;art.buffer=sg_make_buffer(b);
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
    if(sg_query_pipeline_state(art.pipe)!=SG_RESOURCESTATE_VALID)throw std::runtime_error("Story UI pipeline failed");
}
sg_view portrait(){return art.photoView;}
void release(){
    sg_destroy_pipeline(art.pipe);sg_destroy_shader(art.shader);sg_destroy_buffer(art.buffer);
    sg_destroy_view(art.fontView);sg_destroy_view(art.photoView);sg_destroy_image(art.fonts);sg_destroy_image(art.photos);
    sg_destroy_sampler(art.sampler);art={};
}
void reset(){ui={};menu={};art.hits.clear();}
bool keypad(){return ui.pad;}
bool idle(){return !ui.held && !ui.motion.down && ui.quiet>1.5f && std::abs(ui.speed)<1;}
handset::Motion advanceHands(float dt,bool reading,bool wide){
    if(!reading){ui.motion={};ui.glassVisible=false;}
    else ui.motion.advance(dt,wide);
    return ui.motion;
}
void cancelTouch(){ui.motion={};ui.held=false;ui.speed=0;menu.velocity=0;menu.drag=0;}
bool opaque(const Story& s){
    return s.black && ui.fade>=1.f;
}
void draw(const State& st,const Story& s,const MarlowState& info,int w,int h,float dt){
    float k=min(w/(st.touch?390.f:480.f),h/(st.touch?412.f:650.f));
    minHit=st.touch?float(MARLOW_HIT):0.f;
    ui.press+=((ui.held && ui.tracking?1.f:0.f)-ui.press)*(1.f-std::exp(-dt*(ui.held?39.f:4.f/MARLOW_RELEASE_SECONDS)));
    W=w/k;H=h/k;mid=W/2;wide=W>H;
    clipTop=0;clipBottom=H;
    top=st.touch?(wide?10:57):16;bottom=st.touch?(wide?20:34):14; margin=st.touch&&wide?56:18;
    ui.glassVisible=false;
    art.mesh.clear();art.hits.clear();
    ui.clock+=dt;ui.quiet+=dt;
    if(!st.paused){
        ui.fade=std::clamp(ui.fade+dt*(s.black?5.f:-1.25f),0.f,1.f);
        ui.title=std::clamp(ui.title+dt*(s.title?.8f:-.8f),0.f,1.f);
        if(ui.rings!=s.ripples){ui.rings=s.ripples;ui.ripple=1.85f;}else ui.ripple-=dt;
        if(ui.last!=s.screen){ui.quiet=0;ui.last=s.screen;ui.lift=0;if(!s.s.unlocked)ui.pad=false;}
        ui.lift+=(1-ui.lift)*min(1.f,dt*14);
        if(!ui.held){ui.scroll+=ui.speed*dt;ui.speed*=std::exp(-dt*10);}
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
        text(x,y,st.metrics,size,0xffffffc4,body,0);
    }
    if(art.mesh.empty() || art.mesh.size()>capacity)return;
    sg_write_buffer_desc write{};write.src.data={art.mesh.data(),art.mesh.size()*sizeof(Vtx)};write.dst.buffer=art.buffer;
    sg_write_buffer_transient(write);
    sg_bindings b{};b.vertex_buffers[0]=art.buffer;b.views[VIEW_letters]=art.fontView;b.views[VIEW_album]=art.photoView;
    b.views[VIEW_fingerMask]=st.mask.id?st.mask:art.fontView;
    b.samplers[SMP_smoothInk]=art.sampler;
    sg_apply_pipeline(art.pipe);sg_apply_bindings(b);sg_draw(0,int(art.mesh.size()),1);
    ui.cursor=s.t;
}
bool hit(float nx,float ny){
    for(auto& t:art.hits)if(t.rect.has(nx*W,ny*H))return true;
    return false;
}
void scroll(float amount){
    if(menu.page){menu.offset=std::clamp(menu.offset-amount*28,0.f,menu.limit);menu.velocity=0;return;}
    ui.scroll=std::clamp(ui.scroll+amount*21.f,0.f,ui.limit);ui.speed=0;}
bool contact(uintptr_t id,int phase,float nx,float ny,Input& result){
    float x=nx*W,y=ny*H;
    // Blank glass is just as touchable as the buttons. Track it independently
    // of the page's gesture recognizer, including drags beyond the bezel.
    if(ui.glassVisible && !phase && !ui.motion.down && display.has(x,y)){
        ui.glassPointer=id;ui.quiet=0;
        ui.motion.touch(0,(x-display.x)/display.w,(y-display.y)/display.h);
    }else if(phase && ui.motion.down && id==ui.glassPointer){
        ui.quiet=0;
        ui.motion.touch(phase,(x-display.x)/display.w,(y-display.y)/display.h);
    }
    if(!phase){
        if(ui.held)return hit(nx,ny);
        ui.press=0;ui.quiet=0;
        if(menu.page){
            menu.down=y;menu.velocity=0;menu.scrolling=false;menu.sliding=false;
        }
        for(auto it=art.hits.rbegin();it!=art.hits.rend();++it)if(it->rect.has(x,y)){
            ui.finger=id;ui.target=*it;ui.held=true;ui.start=x;ui.previous=y;ui.grab=ui.cursor;ui.speed=0;
            break;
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
    if(in.cmd==Cmd::scroll){
        if(phase==1){
            ui.scroll=std::clamp(ui.scroll+(y-ui.previous)/glassScale,0.f,ui.limit);
            ui.speed=std::clamp((y-ui.previous)*42/glassScale,-1500.f,1500.f);ui.previous=y;
        }
    }else if(in.cmd==Cmd::coarse || in.cmd==Cmd::fine){
        result=phase>=2?Input(Action::drop):Input(Action::seek,in.cmd==Cmd::coarse?(x-b.x)/b.w*recording().length:ui.grab+(ui.start-x)/(7.*glassScale));
    }else if(phase==2 && b.has(x,y)){
        switch(in.cmd){
            case Cmd::pad:ui.pad=true;break;
            case Cmd::tab:ui.tab=int(in.value);ui.scroll=0;break;
            case Cmd::confirm:ui.confirm=true;break;
            case Cmd::cancel:ui.confirm=false;break;
            default:result=in;break;
        }
    }
    return true;
}
}
