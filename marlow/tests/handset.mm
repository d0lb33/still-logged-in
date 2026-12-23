// Presses the phones the way a finger does, in every place they can be in, and
// watches what must hold all the while, after Slice/PhoneTest.swift. It runs the
// game's own controller, city and renderer; only the clock is the test's.
//   handset OUT scene WxH [dots per point] [-quick] [-edges top,right,bottom,left]     scenes: car booth ring drive seven lookout heard cost
// MARLOW_SAVE_DIR must name a folder of the test's own.
#define crash carbonCrash
#import <Metal/Metal.h>
#import <AppKit/AppKit.h>
#undef crash
#define SOKOL_LOG_IMPL
#define SOKOL_GFX_IMPL
#include "sokol_log.h"
#include "sokol_gfx.h"
#undef SOKOL_GFX_IMPL
#include "episode.cpp"
#include "hud.hpp"
#include "vehicles.hpp"
#include "sokol_audio.h"
#include <chrono>
#include <set>
#include <vector>

namespace {
using storyui::Cmd;using storyui::Input;
using story::Action;using story::Beat;using story::Exhibit;
using episode::script;
constexpr float dt=1.f/60;
Drive game;Roads roads;
saudio_desc speaker{};
int W=844,H=390,frames=0,good=0,bad=0;
float dots=2;
Edges safe{};bool told=false; // -edges top,right,bottom,left: what this phone keeps for itself
std::string out,scene,shape;
bool quick=false,watching=false;
std::set<std::string> faults;
Controls feet{};
double drawn=0;int pictures=0;

handset::Shell& sh(){return storyui::shell(episode::ui.her);}
const characters::Held& held(){return characters::held();}
bool hand(){return episode::ui.held;}
bool up(){return hand() && held().up;}
void check(const std::string& what,bool ok){
    ok?++good:++bad;
    if(!ok || !quick)std::printf("  %s %s%s\n",ok?"right":"WRONG",what.c_str(),ok?"":("   page "+sh().layer()+", met "+sh().met+", hint "+script.hint+", voice "+script.voice).c_str());
}
void fault(const std::string& t){if(faults.insert(t).second)std::printf("  FAULT %s, at %.1f s\n",t.c_str(),frames*dt);}

// ---- what must hold all the while
float allowed=0,calm=0;
bool wasHand=false;
std::string layer;
void did(float seconds=1.6f){allowed=std::max(allowed,frames*dt+seconds);}
void watch(){
    const float now=frames*dt;
    if(!watching || episode::paused()){wasHand=hand();layer=sh().layer();calm=now;return;}
    const auto& ui=episode::ui;
    if(ui.wheel){
        auto k=storyui::kept();
        if(W<H && ui.rolling)k.erase(std::remove_if(k.begin(),k.end(),[](auto& q){return q.x1-q.x0>=W;}),k.end()); // the strip for the words along the top lies over the map on purpose
        for(size_t i=0;i<k.size();i++)for(size_t j=i+1;j<k.size();j++){
            const float x=std::min(k[i].x1,k[j].x1)-std::max(k[i].x0,k[j].x0),y=std::min(k[i].y1,k[j].y1)-std::max(k[i].y0,k[j].y0);
            if(x>3 && y>3){char t[120];std::snprintf(t,sizeof t,"two buttons over each other at %.0f, %.0f and %.0f, %.0f",k[i].x0,k[i].y0,k[j].x0,k[j].y0);fault(t);}
        }
    }
    if(now>allowed){
        if(hand()!=wasHand)fault(std::string("the phone went ")+(hand()?"up":"down")+" by itself");
        if(sh().layer()!=layer)fault("the page went from "+layer+" to "+sh().layer()+" by itself");
    }
    if(now>allowed && ui.wheel && up() && held().seen){
        if(now-calm>2.5f){
            const float slack=W<H || !ui.touch?std::max(12.f,W*.03f):4; // tall and at the edge it leans with the car, in Swift as well
            float x0=1e9f,x1=-1e9f,y0=1e9f,y1=-1e9f;
            for(auto& q:held().quad){x0=std::min(x0,q[0]*W);x1=std::max(x1,q[0]*W);y0=std::min(y0,q[1]*H);y1=std::max(y1,q[1]*H);}
            for(auto& k:storyui::kept())if(std::min(x1,k.x1)-std::max(x0,k.x0)>5+slack && std::min(y1,k.y1)-std::max(y0,k.y0)>5+slack){
                char t[200];std::snprintf(t,sizeof t,"the glass (%.0f %.0f to %.0f %.0f) lies over a control (%.0f %.0f to %.0f %.0f), %s",x0,y0,x1,y1,k.x0,k.y0,k.x1,k.y1,ui.rolling?"moving":"standing");fault(t);
            }
            if(x0<-slack || y0<-slack || x1>W+slack || y1>H+4){
                char t[160];std::snprintf(t,sizeof t,"the glass (%.0f %.0f to %.0f %.0f) hangs out of the picture",x0,y0,x1,y1);fault(t);
            }
        }
    }else calm=now;
    wasHand=hand();layer=sh().layer();
}

// ---- time and pictures
void overlay(){
    auto state=MarlowGetState();
    hud::draw(game,roads,state,frames*dt);
    episode::draw(state,int(W*dots),int(H*dots),2*dt);
}
double chip=0; // seconds waited for the graphics chip, in the scene that counts them
sg_image target{};sg_view into{};
void draw(){
    const int w=int(W*dots),h=int(H*dots);
    if(!target.id){
        sg_image_desc d{};d.width=w;d.height=h;d.usage.color_attachment=true;d.pixel_format=SG_PIXELFORMAT_RGBA8;
        target=sg_make_image(d);
        sg_view_desc v{};v.color_attachment.image=target;into=sg_make_view(v);
    }
    const auto from=std::chrono::steady_clock::now();
    @autoreleasepool{
        sg_pass pass{};pass.attachments.colors[0]=into;
        hud::size(w,h,dots,told?&safe:nullptr);
        street::draw(game,roads,w,h,frames*dt,pass,true,overlay,episode::paused());
        sg_commit();
    }
    drawn+=std::chrono::duration<double>(std::chrono::steady_clock::now()-from).count();pictures++;
    if(scene!="cost")return;
    // Until the picture is really done: nearly all of that is the graphics chip.
    const auto sent=std::chrono::steady_clock::now();
    @autoreleasepool{auto cmd=[(__bridge id<MTLCommandQueue>)sg_mtl_command_queue() commandBuffer];[cmd commit];[cmd waitUntilCompleted];}
    chip+=std::chrono::duration<double>(std::chrono::steady_clock::now()-sent).count();
}
void tick(){
    ++frames;
    if(!episode::paused()){
        roads.update(game,dt,frames*dt);
        episode::tick(game,roads,dt,feet);
        roads.after(game);roads.dark=0;
        vehicles::cockpit(feet.handbrake,0);
        ambience::pedals(feet.throttle,feet.brake);ambience::doors(rooms::frontOpening());
        ambience::update(dt,game,false,&roads,-1,rooms::inside());
    }
    float noise[1600]{};
    speaker.stream_cb(noise,800,2);
}
void nap(float seconds){for(int i=0;i<std::max(1,int(std::round(seconds*30)));i++){tick();tick();draw();watch();}}
void quickly(float seconds){for(int i=0;i<int(seconds*60);i++)tick();} // nothing of it is drawn
void picture(const std::string& name){
    draw();
    if(told){ // where the phone is held, to lay beside the Swift game's
        const auto q=storyui::seat(episode::ui);
        std::printf("  seat %s | %.1f %.1f %.1f\n",name.c_str(),q.x,q.y,q.longs);
    }
    @autoreleasepool{
        const int w=int(W*dots),h=int(H*dots),stride=(w*4+255)&~255;
        auto info=sg_mtl_query_image_info(target);
        id<MTLTexture> texture=(__bridge id<MTLTexture>)info.tex[info.active_slot];
        id<MTLCommandQueue> queue=(__bridge id<MTLCommandQueue>)sg_mtl_command_queue();
        auto cmd=[queue commandBuffer];
        auto data=[queue.device newBufferWithLength:stride*h options:MTLResourceStorageModeShared];
        auto blit=[cmd blitCommandEncoder];
        [blit copyFromTexture:texture sourceSlice:0 sourceLevel:0 sourceOrigin:MTLOriginMake(0,0,0) sourceSize:MTLSizeMake(w,h,1)
            toBuffer:data destinationOffset:0 destinationBytesPerRow:stride destinationBytesPerImage:stride*h];
        [blit endEncoding];[cmd commit];[cmd waitUntilCompleted];
        auto px=static_cast<unsigned char*>(data.contents);
        auto map=[[NSBitmapImageRep alloc] initWithBitmapDataPlanes:&px pixelsWide:w pixelsHigh:h bitsPerSample:8 samplesPerPixel:4
            hasAlpha:YES isPlanar:NO colorSpaceName:NSDeviceRGBColorSpace bytesPerRow:stride bitsPerPixel:32];
        for(int i=3;i<stride*h;i+=4)px[i]=255;
        auto png=[map representationUsingType:NSBitmapImageFileTypePNG properties:@{}];
        [png writeToFile:[NSString stringWithFormat:@"%s/%s-%s.png",out.c_str(),shape.c_str(),name.c_str()] atomically:YES];
    }
}

// ---- what a test is made of
template<class F> bool wait(const std::string& what,F ready,float most=6,bool see=true){
    const float end=frames*dt+most;
    while(!ready() && frames*dt<end)see?nap(1.f/30):quickly(.1f);
    const bool ok=ready();
    check(what,ok);
    return ok;
}
template<class F> bool tap(const std::string& what,const float* p,F then){
    did();
    episode::contact(1,0,p[0],p[1],game,roads);nap(.07f);episode::contact(1,2,p[0],p[1],game,roads);
    const float end=frames*dt+1.8f;
    while(!then() && frames*dt<end)nap(1.f/30);
    const bool ok=then();
    char at[64];std::snprintf(at,sizeof at," at %.0f, %.0f",p[0]*W,p[1]*H);
    check(what+at,ok);
    nap(.35f);
    return ok;
}
// Presses the middle of what the page calls by that name, once it lies still there.
template<class F> bool press(const std::string& id,F then){
    const float end=frames*dt+5;
    float p[2]{},last[2]{-9,-9};
    while(frames*dt<end){
        if(up() && storyui::find(id.c_str(),p)){
            const bool same=std::hypot((p[0]-last[0])*W,(p[1]-last[1])*H)<1.5f;
            std::copy_n(p,2,last);
            if(same && p[0]>0 && p[0]<1 && p[1]>0 && p[1]<1)return tap(id,p,then);
        }
        nap(.06f);
    }
    std::string all;
    for(auto& s:sh().spots)if(s.layer==sh().layer() || s.layer=="bar")all+=s.id+", ";
    check(id+": not there, only "+all,false);
    return false;
}
// x, y as the reader has the page before them.
bool on(float x,float y,float* p){return episode::ui.side?storyui::landing(172-y,x,p):storyui::landing(x,y,p);}
template<class F> bool pull(const std::string& what,float ax,float ay,float bx,float by,F then,float time=.2f){
    float p[2]{},q[2]{},last[2]{};
    for(int i=0,rest=0;i<50 && rest<2;i++){on(ax,ay,p);rest=std::hypot((p[0]-last[0])*W,(p[1]-last[1])*H)<1?rest+1:0;std::copy_n(p,2,last);nap(.06f);}
    if(!on(ax,ay,p) || !on(bx,by,q)){check(what+": not in the picture",false);return false;}
    did(2.2f);
    episode::contact(1,0,p[0],p[1],game,roads);
    for(int k=1;k<=12;k++){nap(time/12);const float f=k/12.f;episode::contact(1,1,p[0]+(q[0]-p[0])*f,p[1]+(q[1]-p[1])*f,game,roads);}
    episode::contact(1,2,q[0],q[1],game,roads);
    const float end=frames*dt+1.6f;
    while(!then() && frames*dt<end)nap(1.f/30);
    const bool ok=then();
    check(what,ok);nap(.4f);
    return ok;
}
bool is(const char* l){return sh().layer()==l;}
void home(){
    if(is("home"))return;
    const bool w=episode::ui.side;
    pull("up from the edge: home",w?186:86,w?165:368,w?186:86,w?70:230,[]{return is("home");});
}
void back(){pull("in from the side: back",4,180,120,184,[]{return sh().layerIs("list");});}
// The phone's own button: with the others at the wheel, a small one on foot.
void key(){
    const bool was=hand();
    float p[2];
    const auto keys=storyui::kept(); // the pause button is the last of them and this the one before
    if(keys.size()>1){const auto& q=keys[keys.size()-2];p[0]=(q.x0+q.x1)/2/W;p[1]=(q.y0+q.y1)/2/H;}
    else if(!storyui::find(was?Input(Cmd::lower):Input(Action::phone),p)){
        did();episode::key(SAPP_KEYCODE_P,game,roads);
        wait("put away or brought, on foot",[&]{return hand()!=was;});
        return;
    }
    tap(was?"the phone's button puts it away":"the phone's button brings it",p,[&]{return hand()!=was;});
}
template<class F> void cradle(float y,const std::string& what,F then){
    float p[2];
    if(!storyui::landing(86,y,p)){check(what+": not in the picture",false);return;}
    tap(what,p,then);
}
// Every page of the phone that is up, there and back.
void tour(bool maya,const std::string& n,bool first){
    home();nap(.5f);picture(n+" home");
    if(quick)return;
    if(first)for(std::string a:{"calendar","weather","photos","camera","maps","music","notes","sums","settings"}){
        press("app "+a,[&]{return sh().layer()=="list "+a;});
        if(a=="sums"){for(auto k:{"7","×","8","="})press(std::string("sum ")+k,[]{return true;});check("7 × 8",sh().sum.shown=="56");}
        if(a=="calendar" || a=="photos" || a=="sums"){nap(.4f);picture(n+" "+a);}
        home();
    }
    press("app phone",[]{return is("list phone");});nap(.4f);
    if(first)picture(n+" phone");
    for(std::string t:{"people","voicemail","recents"})press("tab "+t,[&]{return sh().tab==t;});
    home();press("app messages",[]{return is("list messages");});
    if(first)picture(n+" messages");
    const std::string c=maya?"sam":"maya";
    press("chat "+c,[&]{return is("deep messages") && sh().thread==c;});nap(.4f);
    pull("the thread runs",86,290,86,150,[&]{float a,b;return sh().y("chat "+c)>60 || !sh().share("chat "+c,a,b);});
    if(first)picture(n+" thread");
    back();home();press("app clock",[]{return is("list clock");});home();
    if(!maya)return;
    press("app mail",[]{return is("list mail");});press("letter",[]{return is("deep mail");});nap(.3f);
    if(first)picture(n+" mail");
    press("back",[]{return is("list mail");});home();
    press("app recorder",[]{return is("list recorder") || is("deep recorder") || is("wide");});
}
void go(float v,float seconds){feet.throttle=v;feet.brake=0;nap(seconds);}
void stop(){feet.throttle=0;feet.brake=1;const float end=frames*dt+8;while(std::abs(game.car.speed)>.4f && frames*dt<end)nap(.05f);feet.brake=0;}
void view(int v){did(2);game.ownEyes(false);game.view=v;nap(1.6f);}
// Nobody really calls at the wheel: the test takes the call back when the key was met.
void answer(){press("answer",[]{return sh().met=="answer";});script.incoming=false;}
// The answers and the glass must not lie over each other, however the car has moved.
void apart(const std::string& what){
    if(!up() || !script.choices){check("answers and glass apart, "+what+": no glass or no answers to compare",false);return;}
    float x0=1e9f,x1=-1e9f,y0=1e9f,y1=-1e9f,p[2];
    for(auto& q:held().quad){x0=std::min(x0,q[0]*W);x1=std::max(x1,q[0]*W);y0=std::min(y0,q[1]*H);y1=std::max(y1,q[1]*H);}
    std::string over;
    const std::pair<const char*,Action> all[]={{"Let it go",Action::go},{"Press",Action::press},{"Play it to him",Action::play}};
    for(auto& [name,act]:all){
        handset::Kept b;
        if(!storyui::find(act,p,&b))over+=std::string(name)+" missing ";
        else if(std::min(x1,b.x1)-std::max(x0,b.x0)>3 && std::min(y1,b.y1)-std::max(y0,b.y0)>3)over+=std::string(name)+" ";
    }
    check("answers and glass apart, "+what+" "+over,over.empty());
}
void run(Input in){episode::perform(in,game,roads);}
void begin(){
    using S=story::Saved;
    S s;s.rang=s.declined=s.crossed=s.dark=true;s.battery=0;
    if(scene=="car"){run(Cmd::restart);return;}
    s.beat=scene=="booth" || scene=="heard" || scene=="ring"?Beat::booth:scene=="lookout"?Beat::lookout:Beat::drive;
    s.unlocked=scene!="booth" && scene!="heard";s.down=scene!="booth" && scene!="heard" && scene!="ring";
    if(s.beat!=Beat::booth || scene=="ring")s.heard={"fall","back"};
    if(s.beat!=Beat::booth)s.heard.insert("speakers");
    if(scene=="ring")s.said={"j.slip"};
    if(s.beat==Beat::lookout)s.gone=true;
    if(s.beat==Beat::drive)s.said={"s.lookout","s.anyway","s.quiet"};
    if(scene=="seven"){s.gone=true;for(int i=0;i<4;i++)s.done.insert(story::Statement(i));}
    script.s=s;script.s.t=script.t=s.heard.empty()?0:scene=="ring"?700:990;
    const auto text=script.serialize();
    check("the save can be read",script.restore(text));script.takeEvents();
    episode::checkpoint=text;episode::ui.saved=true;
    run(Cmd::play);
}

void theCar(){
    if(!wait("the phone in the hand",[]{return up() && is("list phone") && script.canCall();},90))return;
    nap(1.5f);did();watching=true;picture("1 hand");
    tour(false,"jules 1",true);
    if(hand())key();
    wait("on the dash",[]{return held().parked;});nap(.4f);picture("2 dash");
    cradle(180,"a touch on the dash brings it",[]{return hand();});
    wait("up",[]{return up();});home();press("app phone",[]{return is("list phone");});
    press("call",[]{return script.line==story::Line::calling;});nap(1);picture("3 call");
    check("it stays in the hand while it rings",hand());
    press("lower",[]{return !hand();});
    wait("on the dash, ringing",[]{return held().parked;});nap(.3f);picture("4 dash call");
    cradle(90,"back in the hand",[]{return hand();});wait("up",[]{return up();});
    press("hang",[]{return script.line==story::Line::idle;});nap(.8f);
    check("the phone stays after hanging up",up());
    view(0);picture("6 outside");
    press("tab people",[]{return sh().tab=="people";});press("tab recents",[]{return sh().tab=="recents";});
    key();nap(.8f);key();wait("up outside",[]{return up();});view(1);
    did();run(Cmd::pause);for(int i=0;i<60;i++){tick();draw();}run(Cmd::resume);nap(1);
    check("up after the pause",up());
    did(60);press("call",[]{return script.line==story::Line::calling;});
    wait("the call ends by itself",[]{return script.line==story::Line::idle;},40);
}
void theBooth(){
    if(!wait("her phone",[]{return script.s.beat==Beat::booth && rooms::upstairs() && !script.black;},90))return;
    nap(1.5f);
    if(!hand())run(Action::pickup);
    if(!wait("locked, in the hand",[]{return up() && is("lock");},8))return;
    nap(2.5f);
    bool all=true;for(auto& q:held().quad)all&=q[1]>-.005f && q[1]<1.005f && q[0]<1.005f;
    check("all of the lock screen is in the picture",all);
    did();watching=true;picture("1 lock");
    pull("up: the numbers",86,300,86,150,[]{return is("pad");});nap(.4f);picture("2 pad");
    for(std::string d:{"1","2","3"}){const size_t n=script.digits.size();press("key "+d,[&]{return script.digits.size()==n+1;});}
    press("key ⌫",[]{return script.digits=="12";});press("key 9",[]{return script.digits=="129";});
    press("key 0",[]{return script.digits.empty() && script.tries==1;});
    wait("they have spoken",[]{return script.voice.empty() && !script.speaking;},12);
    did(8);key();nap(1.6f);
    // it lies where it was found
    float at[3];
    check("she lies on the desk, and is not in the hand",!hand() && !held().hers && rooms::phoneAt(at));
    auto& w=game.camera;
    for(int i=0;i<400 && std::hypot(at[0]-w.x,at[1]-w.y)>.75f;i++){
        const float turn=std::remainder(std::atan2(at[0]-w.x,at[1]-w.y)-w.yaw,6.2831853f);
        game.look(400*std::clamp(turn,-.09f,.09f),0);
        feet.forward=std::abs(turn)<.3f?.6f:0;tick();
    }
    feet.forward=0;
    game.look(400*std::remainder(std::atan2(at[0]-w.x,at[1]-w.y)-w.yaw,6.2831853f),400*(w.pitch-std::atan2(at[2]-w.z,std::hypot(at[0]-w.x,at[1]-w.y))));
    nap(1);picture("2 desk");
    did(8);run(Action::pickup);wait("in the hand again",[]{return up();});nap(.8f);
    check("and not on the desk any more",!rooms::phoneAt(at));picture("2 pad again");
    if(is("lock"))pull("up: the numbers, again",86,300,86,150,[]{return is("pad");});
    did(60);
    for(std::string d:{"0","9","2"})press("key "+d,[&]{return !script.digits.empty() && script.digits.back()==d[0];});
    press("key 8",[]{return script.s.unlocked;});
    if(!wait("the recording, on its side or not",[]{return is("wide") || is("deep recorder");},8))return;
    wait("up",[]{return up();});nap(4);picture("3 tape");did();
    press("play",[]{return script.playing;});nap(.6f);press("play",[]{return !script.playing;});
    const double t0=script.t;
    press("next",[&]{return script.t>t0+1;});
    if(script.playing)press("play",[]{return !script.playing;});
    auto middle=[](const char* id){
        handset::Box k{};
        for(auto& s:sh().spots)if(s.id==id)k=s.rect;
        return episode::ui.side?handset::Box{k.y,172-k.x-k.w,k.h,k.w}:k;
    };
    run(Input(Action::seek,500));run(Action::drop);nap(.2f);
    const auto c=middle("close");const double t1=script.t;
    pull("the close view pulled back",c.x+c.w/2-30,c.y+c.h/2,c.x+c.w/2+40,c.y+c.h/2,[&]{return script.t<t1-4;},.5f);
    const auto a=middle("whole");
    pull("all of it, by the finger",a.x+10,a.y+a.h/2,a.x+a.w*.05f,a.y+a.h/2,[]{return std::abs(script.t-.05*story::recording().length)<160;},.3f);
    if(episode::ui.side){press("wide back",[]{return is("list recorder");});nap(1);picture("4 list");home();}
    else{back();picture("4 list");}
    tour(true,"maya 1",true);
}
void theRing(){
    if(!wait("the recording",[]{return up() && (is("wide") || is("deep recorder"));},90))return;
    did();watching=true;
    if(episode::ui.side)press("wide home",[]{return is("home");});else home();
    press("app mail",[]{return is("list mail");}); // something else is open when it rings
    did(200);
    for(int i=0;i<1200 && !script.incoming;i++){
        if(!script.playing && !is("call")){run(Input(Action::seek,778));run(Action::drop);if(!script.playing)run(Action::toggle);}
        quickly(.1f);
    }
    check("Sam rings",script.incoming);
    if(!wait("the call takes the glass",[]{return is("call") && up();},5))return;
    nap(1);picture("1 ring");press("answer",[]{return script.picked;});
}
void theDrive(){
    if(!wait("he sits there",[]{return script.s.beat==Beat::drive && game.samSits() && game.seated() && !script.black;},90))return;
    nap(2.5f);did();watching=true;view(1);
    if(!quick){
        const float turns[]={.25f,.55f,1,-.25f,-.55f,-1};
        for(int i=0;i<6;i++){feet.steer=turns[i];feet.brake=.02f;nap(1.6f);char t[40];std::snprintf(t,sizeof t,"0 wheel %d %.2f",i,turns[i]);picture(t);}
        feet.steer=feet.brake=0;nap(1);
    }
    did(4);key();wait("her phone",[]{return up() && episode::ui.her;});nap(1);picture("1 hand");
    tour(true,"maya 2",false);did();if(hand())key();
    if(!wait("he asks",[]{return script.choices;},60))return;
    nap(.5f);picture("2 answers");
    std::string under;
    for(auto a:{Action::go,Action::press,Action::play}){
        float p[2];handset::Kept b;
        if(!storyui::find(a,p,&b))under+=" one is missing";
        else for(auto& k:storyui::kept())if(std::min(b.x1,k.x1)-std::max(b.x0,k.x0)>1 && std::min(b.y1,k.y1)-std::max(b.y0,k.y0)>1){
            char t[90];std::snprintf(t,sizeof t," %.0f %.0f to %.0f %.0f",b.x0,b.y0,b.x1,b.y1);under+=t;
        }
    }
    check("the answers are clear of the buttons"+under,under.empty());
    auto play=[&](const std::string& what){float p[2];if(!storyui::find(Action::play,p)){check("Play it to him: not there, "+what,false);return;}tap("Play it to him, "+what,p,[]{return script.showing;});};
    for(int v:{1,0}){
        const std::string n=v?"inside":"outside";
        view(v);
        for(bool moving:{false,true}){
            const std::string m=n+(moving?" moving":" standing");
            if(moving)go(.45f,3);else{stop();did(4);nap(3);}
            did(3);play(m);wait("the pieces, "+m,[]{return up() && is("sheet");});did(3);nap(2.2f);picture("3 pieces "+m);
            press("not now",[]{return !script.showing;});wait("the phone goes back",[]{return !hand();});nap(.5f);
            did(3);key();wait("up, "+m,[]{return up();});nap(1);float p[2];
            check("answers stay with the phone up",storyui::find(Action::go,p));picture("4 phone and answers "+m);key();
        }
    }
    for(int v:{1,0}){ // the phone stays up while the car starts and stops
        const std::string n=v?"inside":"outside";
        view(v);stop();did(4);nap(3);did(3);key();wait("up, before it starts",[]{return up();});nap(1);apart("standing, "+n);
        did(6);go(.4f,2.5f);nap(1);
        if(std::abs(game.car.speed)<1){did(9);stop();roads.right(game);nap(2.5f);if(!hand()){key();wait("up again",[]{return up();});}go(.4f,2.5f);nap(1);}
        check("it is rolling",episode::ui.rolling);apart("after starting, "+n);
        did(8);stop();nap(3.5f);check("it stands",!episode::ui.rolling);apart("after stopping, "+n);picture("6 stopped with it up "+n);did(3);key();
    }
    for(auto [v,moving]:{std::pair{1,false},{1,true},{0,true}}){ // it rings while something else is open on it
        const std::string n=std::string(v?"inside ":"outside ")+(moving?"moving":"standing");
        view(v);if(moving)go(.4f,2.5f);else stop();
        did(3);key();wait("up before it rings",[]{return up();});home();press("app sums",[]{return is("list sums");});
        did(3);script.picked=false;script.incoming=true;wait("the call takes the glass, "+n,[]{return up() && is("call");});nap(1);picture("5 ringing "+n);apart("ringing, "+n);
        answer();wait("back to what was open",[]{return is("list sums");});key();stop();
        did(3);script.picked=false;script.incoming=true;script.screen=story::Screen::maya;wait("it comes up from the dash, ringing",[]{return up() && is("call");});answer();script.screen=story::Screen::none;wait("and goes back",[]{return !hand();});
    }
    stop();did(3);nap(3);view(1);play("a piece");wait("the pieces",[]{return up();});
    press("piece messages",[]{return !script.showing && !script.choices;});did(3);nap(1);
    check("it goes back when a piece is played",!hand());did(4);key();wait("up, after a piece",[]{return up();});nap(.5f);
    check("their messages show their messages",is("deep messages"));picture("7 their messages");
    home();press("app phone",[]{return is("list phone");});press("tab voicemail",[]{return sh().tab=="voicemail";});
    wait("nobody speaks",[]{return script.voice.empty() && !script.speaking;},40);
    did(30);press("greeting",[]{return script.voice=="vm";});press("greeting",[]{return sh().no>0;});picture("8 voicemail");
}
void theSeven(){
    if(!wait("her phone comes up",[]{return up() && episode::ui.her;},90))return;
    nap(1);did();watching=true;picture("1 home");
    if(!is("home"))home();
    press("app recorder",[]{return is("list recorder") || is("deep recorder") || is("wide");});
    if(is("deep recorder"))press("back",[]{return is("list recorder");});
    nap(.5f);picture("2 list");did(30);
    press("seven",[]{return sh().worked>0;});
    wait("take 7 heard",[]{return script.s.heard.count("seven")>0;},20);
}
void theLookout(){
    if(!wait("the recording",[]{return up() && (is("wide") || sh().layer().find("recorder")!=std::string::npos);},90))return;
    nap(1);did();watching=true;picture("1 tape");
    press("play",[]{return script.playing;});press("play",[]{return !script.playing;});
    press(episode::ui.side?"wide back":"back",[]{return is("list recorder");});press("reel",[]{return is("deep recorder") || is("wide");});
    nap(1);run(Input(Action::seek,480));run(Action::drop);did(60);
    for(int i=1;i<10;i++){
        const double t=script.t;
        press("next",[&]{return script.t>t+.5 && script.playing;});
        wait("stop "+std::to_string(i)+" has words",[]{return !story::recording().line(script.t).text.empty();},1.2f);
        if(i==3 || i==6)picture("2 stop "+std::to_string(i));
    }
    const double b=script.t;press("before",[&]{return script.t<b && script.playing;});press("play",[]{return !script.playing;});
    home();key();nap(1);key();wait("up",[]{return up();});
}
// What the phone costs while driving: on the dash and in the hand.
// Nobody sees it: every word and every button beside the phone, by its name (VoiceOver).
std::vector<std::string> names(int button){
    MarlowSpoken all[64];std::vector<std::string> out;
    nap(.1f);
    for(int i=0,n=episode::spokenList(all,64);i<n;i++)if(all[i].button==button){
        out.push_back(all[i].label);
        if(all[i].width<=0 || all[i].height<=0 || all[i].x<-.001f || all[i].y<-.001f || all[i].x+all[i].width>1.001f || all[i].y+all[i].height>1.001f)fault("\""+out.back()+"\" lies outside the picture");
    }
    return out;
}
bool has(int button,const std::string& name){for(auto& n:names(button))if(n==name)return true;return false;}
void say(const std::string& name){
    did(3);
    MarlowSpoken all[64];nap(.1f);
    for(int i=0,n=episode::spokenList(all,64);i<n;i++)if(all[i].button && name==all[i].label){episode::pressSpoken(i,all[i].label,game,roads);nap(.6f);return;}
    std::string there;for(auto& n:names(1))there+=" ["+n+"]";
    check("a button \""+name+"\", among"+there,false);
}
void theHeard(){
    episode::voiceOver(true);
    if(!wait("her phone",[]{return script.s.beat==Beat::booth && rooms::upstairs() && !script.black;},90))return;
    nap(1.5f);
    if(!hand())run(Action::pickup);
    if(!wait("locked, in the hand",[]{return up() && is("lock");},8))return;
    nap(1.5f);
    check("the locked phone is read",has(0,"Jules, "+std::to_string(4)+" missed calls, now") && has(0,"Friday, October 2") && has(0,"Missed call, no name, 11:00 PM"));
    check("it can be opened or put away",names(1)==std::vector<std::string>{"Unlock","Put it away"} || has(1,"Unlock"));
    picture("1 locked");
    say("Unlock");wait("the numbers come",[]{return is("pad");});
    check("how many numbers",has(0,"0 of 4 numbers"));
    picture("2 numbers");
    for(const char* n:{"0","9"})say(n);
    check("two numbers",has(0,"2 of 4 numbers"));
    say("Delete");check("one again",has(0,"1 of 4 numbers"));say("9");say("2");say("8");
    wait("it opens",[]{return script.s.unlocked;});nap(1.5f);
    say("Home");wait("home",[]{return is("home");});
    say("Messages");wait("messages",[]{return is("list messages");});nap(.5f);
    for(auto& n:names(1))if(n.rfind("Sam",0)==0){say(n);break;}
    wait("the talk with Sam",[]{return is("deep messages");});nap(.5f);
    const auto lines=names(0);
    check("every line of it is read, "+std::to_string(lines.size()),std::count(lines.begin(),lines.end(),"Sam: Want me to check your balcony door? It still sticks.") && has(0,"Sam: That photo of us kissing is still on the lobby wall. We split up in June. Can I take it down?"));
    storyui::listen(int(lines.size())-1);nap(.2f);picture("3 the talk");
    say("Put it away");wait("it is away",[]{return !hand();});
    episode::voiceOver(false);nap(.2f);
    check("nothing is left when nobody listens",names(0).empty() && names(1).empty());
}
void theCost(){
    if(!wait("he sits there",[]{return script.s.beat==Beat::drive && game.samSits() && game.seated() && !script.black;},90))return;
    nap(2.5f);view(1);
    for(int k=0;k<3;k++){
        if(k==1){key();wait("up",[]{return up();});nap(1);}
        if(k==2){home();press("app recorder",[]{return !is("home");});}
        go(.35f,2);
        const auto a=storyui::cost();const double c=drawn,g=chip;const int n=pictures;
        nap(6);
        const auto b=storyui::cost();
        std::printf("  %s: %d pictures, page laid out %u times and drawn %u times in 6 s, %.2f ms of the processor and %.2f of the graphics chip each picture\n",
            k==0?"on the dash":k==1?"in the hand, at rest":"in the hand, her recording",pictures-n,b.painted-a.painted,b.sent-a.sent,1000*(drawn-c)/(pictures-n),1000*(chip-g)/(pictures-n));
        stop();nap(1);
    }
}
} // namespace

MarlowState MarlowGetState() {
    MarlowState s{};
    s.driving=game.driving;s.canEnter=game.canEnter() && episode::canEnter();s.canLeave=game.canLeave() && episode::canLeave();
    s.ultra=street::isUltra();s.view=game.view;
    s.speedKmh=std::abs(game.car.speed)*3.6f;s.rpm=game.car.rpm;s.gear=game.car.gear;
    s.carX=game.car.x;s.carY=game.car.y;
    s.x=s.driving?s.carX:game.camera.x;s.y=s.driving?s.carY:game.camera.y;s.yaw=s.driving?game.car.yaw:game.camera.yaw;
    s.waypointMetres=roads.metres;
    std::snprintf(s.street,sizeof s.street,"%s",roads.street.c_str());
    s.veil=game.veil;s.hushed=game.hushed;
    episode::state(s);
    return s;
}
bool sapp_mouse_locked(){return false;}
float sapp_dpi_scale(){return dots;}
void saudio_setup(const saudio_desc* d){speaker=*d;}
bool saudio_isvalid(){return speaker.stream_cb!=nullptr;}
int saudio_sample_rate(){return 48000;}
void saudio_shutdown(){speaker={};}
void MarlowClearInput(){game.clearInput();}
void MarlowDestination(float x,float y){roads.destination({x,y},{game.car.x,game.car.y});}
void MarlowTravel(int){}
void MarlowInput(MarlowAction,float){}

int main(int n,char** a){
    @autoreleasepool{
        setvbuf(stdout,nullptr,_IONBF,0);
        if(n<4 || !std::getenv("MARLOW_SAVE_DIR") || std::sscanf(a[3],"%dx%d",&W,&H)!=2){std::puts("handset OUT scene WxH [dots] [-quick]");return 2;}
        out=a[1];scene=a[2];shape=scene+"-"+a[3];
        for(int i=4;i<n;i++)if(!std::strcmp(a[i],"-quick"))quick=true;else if(!std::strcmp(a[i],"-edges") && i+1<n)told=std::sscanf(a[++i],"%f,%f,%f,%f",&safe.top,&safe.right,&safe.bottom,&safe.left)==4;
            else dots=std::strtof(a[i],nullptr);
        std::filesystem::create_directories(out);
        auto device=MTLCreateSystemDefaultDevice();
        const bool window=W>=1200; // on a desk: a mouse, and letters for somebody further away
        if(window){const float k=std::min(W/480.f,H/560.f);W=int(std::round(W/k));H=int(std::round(H/k));dots*=k;}
        sg_desc d{};
        d.environment.metal.device=(__bridge const void*)device;
        d.environment.defaults={SG_PIXELFORMAT_RGBA8,SG_PIXELFORMAT_NONE,1};
        d.logger.func=slog_func;
        street::configure(d);sg_setup(d);
        if(!game.load())return 2;
        game.setAspect(float(W)/H);
        roads.load();roads.update(game,0,0);
        performance::governor.review(0,0,false);
        street::load(SG_PIXELFORMAT_RGBA8,!window);
        hud::load(SG_PIXELFORMAT_RGBA8,!window,false);
        episode::load(SG_PIXELFORMAT_RGBA8,!window,false);
        characters::setPortrait(storyui::portrait());
        ambience::start();
        episode::aspect=float(W)/H;
        episode::ui.touch=!window;
        nap(.1f);
        begin();
        const std::pair<const char*,void(*)()> all[]={{"car",theCar},{"booth",theBooth},{"ring",theRing},{"drive",theDrive},
            {"seven",theSeven},{"lookout",theLookout},{"heard",theHeard},{"cost",theCost}};
        bool known=false;
        for(auto& [name,go]:all)if(scene==name){known=true;go();}
        const auto c=storyui::cost();
        std::printf("done %s: %d right, %d wrong, %d faults; pages laid out %u times, drawn %u times; %.1f ms of the processor each picture\n",
                    shape.c_str(),good,bad,int(faults.size()),c.painted,c.sent,1000*drawn/std::max(1,pictures));
        ambience::stop();episode::release();hud::release();street::release();sg_shutdown();
        return known && !bad && faults.empty()?0:1;
    }
}
