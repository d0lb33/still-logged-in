// What is on the two phones, after Slice/HandsetPages.swift and what Handset.swift
// knows about the story. 172 points across: every size here is about what lands on
// the player's own screen. The system is nobody's. What moves is drawn from
// handset::Shell, one still picture after another; whatever can be pressed says so
// while it is drawn. Included by story_ui.cpp.
using handset::Shell;
using handset::App;
using handset::P2;

// What goes on in the phones themselves. It reads the story once a frame; what a
// finger asks of the story waits in `asked` until the host takes it.
struct Mind {
    Shell jules{false,App::phone},maya{true,App::recorder};
    std::deque<Input> asked;
    std::set<string> read;                  // threads and lists that have been opened
    bool begun=false,asking=false,seven=false,opened=false;
    bool hand=false,her=false,wheel=false,rolling=false,side=false; // as the host has the phone
    float clock=0,since=0,sevenFor=0,shivers=0,shiver=0;
    int beat=-1,paged=0,wrong=0,sour=0,latest[2]{};
    Shell& of(bool m){return m?maya:jules;}
};
Mind mind;
void ask(Input in){mind.asked.push_back(in);}
// No clock ever goes back, and none jumps while it is looked at.
int minutes(const Story& s,bool m){
    const auto beat=s.s.beat;
    const int on=int((mind.clock-mind.since)/60),h=11*60;
    int t;
    if(!m)t=beat==Beat::car?h+(s.s.declined?9:s.s.rang?8:7):h+12+min(on,7);
    else switch(beat){
        case Beat::car:case Beat::marlow:case Beat::booth:t=h+21+(beat==Beat::booth && s.incoming?3:0);break;
        case Beat::street:t=mind.wheel?h+39:h+34+min(on,4);break;
        case Beat::drive:t=h+39+min(on,12);break;
        default:t=h+52+min(on,7);
    }
    return mind.latest[m]=max(mind.latest[m],t);
}
string hour(const Story& s,bool m){
    char q[16];
    const int t=minutes(s,m);
    std::snprintf(q,sizeof q,"%d:%02d",t/60,t%60);
    return q;
}
int charge(const Story& s,bool m){
    if(!m)return s.s.battery;
    return s.s.beat<=Beat::booth?41:s.s.beat==Beat::street?38:s.s.beat==Beat::drive?34:30;
}
int missedCalls(const Story& s){return max(4,3+s.s.calls);}
int waiting(const Story& s,App a,bool m){
    return a==App::phone && !mind.read.count(m?"phone maya":"phone jules")?(m?missedCalls(s)+1:1):0;
}
void refuse(){ask(Action::refuse);}
// Back on the dash, or into the pocket.
void lower(const Story& s){if(!s.incoming)ask(Cmd::lower);}
void callMaya(const Story& s){if(s.canCall()){mind.jules.aside=false;ask(Cmd::callMaya);}}
// Take 7 is not for Sam's ears.
void playSeven(const Story& s){
    if(s.s.beat==Beat::drive && !s.s.gone)refuse();
    else if(!s.speaking){
        mind.seven=true;mind.sevenFor=0;
        if(s.playing)ask(Action::toggle);
        ask(Action::playSeven);
    }
}
// To the next thing that can be heard, or the one before, and it plays from there:
// every stop has a sound and its words.
void skip(const Story& s,int by){
    if(!s.tapeOpen()){ask(Action::toggle);return;}
    double to=-1;
    for(auto& q:recording().subtitles)if(q.at<s.reach()-1){
        if(by>0){if(q.at>s.t+.6){to=q.at;break;}}
        else if(q.at<s.t-(s.playing?2.5:1))to=q.at;
    }
    if(to<0){ask(Input(Cmd::click,2));return;} // there is no other
    ask(Input(Action::seek,max(0.,to-.4)));ask(Action::drop);
    if(!s.playing)ask(Action::toggle);
}
// Held up to Sam. The phone shows what is being talked about, and still does when
// it is picked up again.
void showPiece(Exhibit e){
    ask(Input(Action::show,int(e)));
    auto& m=mind.maya;
    if(e==Exhibit::messages){m.thread="sam";m.open(App::messages,true);}
    else if(e==Exhibit::voicemail){m.tab="voicemail";m.open(App::phone,false);}
    else m.open(App::recorder,true);
}
void beginMind(){
    if(mind.begun)return;
    mind.begun=true;
    for(bool m:{false,true}){
        auto& s=mind.of(m);
        s.click=[&s](bool key){ask(Input(Cmd::click,key && s.layer()!="pad"));};
        s.opened=[]{mind.asking=true;};
        s.shut=[]{ask(Action::cancel);};
        s.leave=[]{if(watched)lower(*watched);};
        s.refused=refuse;
    }
}
// The phones hear what the story has done.
void followStory(const Story& s,float dt){
    beginMind();
    auto &m=mind.maya,&j=mind.jules;
    const bool still=prefs::calm();
    mind.clock+=dt;m.still=j.still=still;
    if(mind.beat!=int(s.s.beat)){
        mind.beat=int(s.s.beat);mind.since=mind.clock;
        if(s.s.beat==Beat::lookout)m.open(App::recorder,true,true);
    }
    if(s.s.unlocked!=mind.opened){
        mind.opened=s.s.unlocked;m.lock.goal=mind.opened?0:1;
        if(mind.opened){mind.asking=false;m.open(App::recorder,true,true);if(!mind.hand)m.lock.set(0);}
    }
    if(!s.s.unlocked && (!s.digits.empty() || s.tries>0))mind.asking=true;
    if(mind.paged!=int(s.page)){mind.paged=int(s.page);if(s.page==Page::messages)m.home();else m.open(App::recorder,true);}
    auto aim=[&](handset::Glide& g,bool on,Shell& of){
        if(!of.finger && g.goal!=float(on)){g.goal=on;if(still)g.set(on);}
    };
    aim(m.pad,mind.asking && !s.s.unlocked,m);aim(m.sheet,s.showing,m);aim(m.call,s.incoming,m);
    if(s.line==Line::idle)j.aside=false;
    aim(j.call,s.line!=Line::idle && !j.aside,j);
    const float k=min(dt,.1f);
    m.step(k);j.step(k);
    if(mind.hand && mind.of(mind.her).layer()=="list phone")mind.read.insert(mind.her?"phone maya":"phone jules");
    if(mind.seven && (mind.sevenFor+=dt)>.3f && !s.speaking)mind.seven=false;
    if(s.tries>mind.wrong && !still)mind.shivers=.45f;
    mind.wrong=s.tries;
    mind.shivers=max(0.f,mind.shivers-dt);
    mind.shiver=std::sin(mind.shivers*42)*mind.shivers*18;
    m.wide=mind.side;
}

// MARK: drawing helpers

constexpr float PW=handset::pageW,PH=handset::pageH;
constexpr Color alarmed=0xff6b5cff,greenKey=0x299452ff,redKey=0xd62e29ff,tapeDark=0x0b090dff,pageDark=0x0c0d11ff;
struct Folded { // a part of the page moved and made smaller
    Fold old=fold;
    Folded(float x,float y,float k=1){fold={old.k*k,old.x+x*old.k,old.y+y*old.k};}
    ~Folded(){fold=old;}
};
struct Faint { float old=faint; explicit Faint(float k){faint*=k;} ~Faint(){faint=old;} };
Rect onPage(Rect b){return {fold.x+b.x*fold.k,fold.y+b.y*fold.k,b.w*fold.k,b.h*fold.k};}
struct Within { // only here; r: with rounded corners
    Cut old=cut;
    explicit Within(Rect b,float r=-1){
        b=onPage(b);
        if(r>=0){cut.card=b;cut.r=r;}
        else{
            const float x0=max(b.x,cut.inner.x),y0=max(b.y,cut.inner.y);
            cut.inner={x0,y0,max(0.f,min(b.x+b.w,old.inner.x+old.inner.w)-x0),max(0.f,min(b.y+b.h,old.inner.y+old.inner.h)-y0)};
        }
        cutHere();
    }
    ~Within(){cut=old;cutHere();}
};
string layerNow="bar",areaNow;
struct Layer { string old=layerNow; explicit Layer(string s){layerNow=std::move(s);} ~Layer(){layerNow=old;} };
float over(float size){return size*1.1934f;} // a line of letters
// One line, no longer than w: the end of it is left out.
string cropped(const string& s,float w,float size,int f){
    if(width(s,size,f)<=w)return s;
    size_t n=s.size();
    while(n){
        do n--;while(n && (s[n]&0xc0)==0x80);
        while(n && s[n-1]==' ')n--;
        if(width(s.substr(0,n)+"…",size,f)<=w)break;
    }
    return s.substr(0,n)+"…";
}
Lines wrapped(const string& s,float w,float size,int f,int most){
    auto all=wrap(s,w,size,f);
    if(int(all.size())<=most)return all;
    string rest;
    for(size_t i=most-1;i<all.size();i++)rest+=(rest.empty()?"":" ")+all[i];
    all.resize(most);
    all.back()=cropped(rest,w,size,f);
    return all;
}
float paragraph(float x,float y,const Lines& rows,float size,Color c,int f=body,float anchor=0,float more=0){
    for(auto& r:rows){text(x,y+over(size)/2,r,size,c,f,anchor);y+=over(size)+more;}
    return rows.size()*(over(size)+more)-more;
}
// A name, and the little bird after it if it has one.
void named(float x,float y,const string& who,float size,Color c,int f=bold,float w=999){
    const size_t at=who.find(" 🐦");
    const string q=who.substr(0,at);
    text(x,y,cropped(q,w,size,f),size,c,f,0);
    if(at!=string::npos)symbol(Icon::bird,x+width(q+" ",size,f)+size*.62f,y,size*1.28f,white);
}
// The dark that letters on a picture carry with them.
void shade(float x,float y,const string& s,float size,float a,float radius,int f,float anchor=.5f){
    glyphBlur=max(.01f,std::log2(max(1.f,radius*1.6f*(f==round && size>40?210:52)/size)));
    for(float d:{.0f,.5f})text(x,y+d,s,size,alpha(0x000000ff,a),f,anchor);
    glyphBlur=0;
}
void note(const string& id,const string& name,Rect b,bool on,handset::Act act){
    if(!noting)return;
    b=onPage(b);
    if(turned)b={H-b.y-b.h,b.x,b.h,b.w};
    noting->push_back({id,name,layerNow,areaNow,on,{b.x,b.y,b.w,b.h},std::move(act)});
}
// Something on the glass that can be pressed. It answers the finger at once.
template<class F> void press(Shell& s,const string& id,const string& name,Rect b,bool on,std::function<void()> go,F look){
    handset::Act act;act.go=std::move(go);
    note(id,name,b,on,std::move(act));
    {Faint f(on?1:.45f);look();}
    if(s.pressed==id)quad(b,0xffffff29);
}
template<class F> void press(Shell& s,const string& id,const string& name,Rect b,std::function<void()> go,F look){press(s,id,name,b,true,std::move(go),look);}
// A list that a finger pulls and lets run. look draws from the top of the list and
// says how high all of it is.
template<class F> void scroller(Shell& s,const string& id,Rect b,F look){
    {
        Within in(b);
        const string old=areaNow;
        areaNow=id;
        float most;
        {Folded f(b.x,b.y-s.y(id));most=look();}
        areaNow=old;
        s.measured(id,most,b.h);
        float at,part;
        if(s.share(id,at,part))quad({b.x+b.w-3.5f,b.y+b.h*(1-part)*at,2,b.h*part},0xffffff47,1);
    }
    handset::Act act;act.kind=handset::Act::area;
    note(id,"",b,true,std::move(act));
}
void line(float y,float x=13){quad({x,y-.7f,PW-x,.7f},rule);}
struct Place {float x,y,w,h;};
void picture(Rect b,Place p,float r=0){ // a place in the album of phone.art
    quad(b,white,r,2,{p.x/2048,p.y/1536,p.w/2048,p.h/1536});
}
constexpr Place walls[]={{716,4,704,1528},{4,4,704,1528}},dreams[]={{1596,1000,160,347},{1428,1000,160,347}},
    faceMaya{1428,4,488,488},faceSam{1428,500,488,488};
Place inner(Place p,float aspect,float zoom){ // a square picture filling something narrower, and nearer
    const float h=p.h/zoom,w=h*aspect;
    return {p.x+(p.w-w)/2,p.y+(p.h-h)/2,w,h};
}
void fade(Rect b,Color a,Color c){quad(b,a,0,1,{},c?c:1);}
void wall(bool m,float dark){
    picture({0,0,PW,PH},walls[m]);
    fade({0,0,PW,PH*.3f},0x00000080,0x00000000);
    quad({0,0,PW,PH},alpha(0x000000ff,dark));
}

// MARK: the system

void icon(App app,float x,float y,float size){
    static const Color paint[][2]={{0xf2b35aff,0xc8742bff},{0x55b978ff,0x237a52ff},{0x35303bff,0x18151cff},{0x6ea8e8ff,0x2c5faeff},
        {0x3a3440ff,0x1b181fff},{0xf6efe2ff,0xdcd0bcff},{0x7e9cc4ff,0x3e5682ff},{0xf3ecdfff,0xd9cdb9ff},{0x8d8792ff,0x4e4954ff},
        {0xbfd3a8ff,0x7e9c73ff},{0xd86a7cff,0x8e3152ff},{0xf5dc93ff,0xdfae4bff},{0x55505cff,0x2a2630ff},{0x59b5b8ff,0x23697aff},{0x9a8f86ff,0x5c534dff}};
    Folded f(x,y,size/44);
    const float r=44*.27f;
    quad({0,0,44,44},paint[int(app)][0],r,1,{},paint[int(app)][1]);
    constexpr Color dark=0x221e26ff;
    auto disk=[](float x,float y,float r,Color c){quad({x-r,y-r,2*r,2*r},c,r);};
    auto box=[](float cx,float cy,float w,float h,float r,Color c){quad({cx-w/2,cy-h/2,w,h},c,r);};
    auto path=[](std::initializer_list<P2> p,float w,Color c){for(auto i=p.begin();i+1!=p.end();++i)stroke(i->x,i->y,i[1].x,i[1].y,w,c);};
    switch(app){
    case App::phone:symbol(Icon::receiver,22,22,44,white);break;
    case App::messages:
        box(27,28,21,14,7,0xffffff8c);box(18,18,23,15,7,white);
        for(int i=-1;i<2;i++)disk(18+i*5.4f,18,1.4f,0x237a52ff);
        break;
    case App::recorder:{
        static const float high[]={6,12,21,9,16,28,17,10,6};
        for(int i=0;i<9;i++)box(22+(i-4)*4.f,22,2,high[i],1,i>2 && i<7?0xf0605cff:0xffffffe0);
        break;}
    case App::mail:box(22,22,27,19,3.4f,white);path({{10,15},{22,24},{34,15}},1.8f,0x2c5faeff);break;
    case App::clock:disk(22,22,15.5f,0xf1e8d6ff);path({{22,22},{17,14.5f}},2.4f,dark);path({{22,22},{32,17.6f}},1.8f,dark);disk(22,22,1.8f,0xd9643aff);break;
    case App::calendar:
        quad({0,0,44,22},0xc9503eff,r);quad({0,11,44,13},0xefe7d8ff,0,1,{},0xe8decdff);
        text(22,27.5f,"2",24,dark,round);break;
    case App::weather:
        disk(29,13,7,0xf6e3a6ff);box(22,23,28,11,5.5f,white);disk(19,18,7.5f,white);
        for(int i=0;i<3;i++)stroke(14.6f+8*i,33.1f,13.4f+8*i,36.9f,1.9f,0xffffffe6);
        break;
    case App::photos:
        box(22,22,29,23,3,0x7fa9c9ff);disk(29,17,3.25f,0xf5ce6cff);
        three({7.6f,33.4f},{17,20},{28.7f,33.4f},0x3e6a58ff);three({17.2f,33.4f},{28,24},{36.4f,33.4f},0x3e6a58ff);break;
    case App::camera:
        box(22,24,30,21,4.6f,dark);box(22,12,11,5,1.6f,dark);ring(22,24,7.25f,2,0xe9e2d8ff);disk(22,24,2.8f,0x6f8fb8ff);break;
    case App::maps:
        path({{2.6f,31.4f},{16,25},{24,32},{41.4f,20.9f}},5,white);path({{13.4f,2},{17,25},{11.2f,42}},3.6f,0xf3d27aff);
        disk(29,14,6,0xc9503eff);disk(29,14,2.2f,white);break;
    case App::music:disk(22,22,15,dark);ring(22,22,11.4f,.8f,0xffffff40);disk(22,22,5.5f,0xf3e6d2ff);disk(22,22,1.3f,dark);break;
    case App::notes:
        for(int i=0;i<3;i++)quad({10,14+6.8f*i,i==2?14.f:24.f,2.4f},0x6e4e17ff,1.2f);
        break;
    case App::sums:
        for(int i=0;i<9;i++)box(22+(i%3-1)*10.8f,22+(i/3-1)*10.8f,6.8f,6.8f,1.8f,i%3==2?0xe9a24aff:0xffffffd9);
        break;
    case App::web:ring(22,22,14.45f,1.9f,white);oval(22,22,6,13.5f,1.7f,white);quad({8.5f,21.15f,27,1.7f},white);break;
    case App::settings:{
        static const float knob[]={6,-5,3};
        for(int i=0;i<3;i++){const float y=14.4f+7.6f*i;box(22,y,26,2.2f,1.1f,0xffffffe6);disk(22+knob[i],y,3.5f,white);}
        break;}
    default:break;
    }
    quad({0,0,44,44},0xffffff6b,r,4,{.7f*44/size,0,0,0},0xffffff0d);
}
// Where an icon lies, for the way out of it and back.
constexpr float iconSide=36;
std::vector<App> homeApps(bool m){
    std::vector<App> a=m?std::vector<App>{App::mail,App::calendar,App::clock}:std::vector<App>{App::calendar,App::clock,App::mail};
    a.insert(a.end(),{App::photos,App::camera,App::weather,App::maps,App::music,App::notes,App::sums,App::settings});
    return a;
}
App docked(bool m,int i){return i==0?App::phone:i==1?App::messages:m?App::recorder:App::web;}
Rect iconAt(App a,bool m){
    for(int i=0;i<3;i++)if(docked(m,i)==a)return {68+(i-1)*50.f,312,iconSide,iconSide};
    const auto all=homeApps(m);
    int i=int(std::find(all.begin(),all.end(),a)-all.begin());
    if(i==int(all.size()))i=0;
    return {68+(i%3-1)*52.f,82+(i/3)*55.f,iconSide,iconSide};
}
// The missed call and its hour stand in one row and never shrink: they make the
// locked page a little wider than the glass, and all that lies on it with it.
float lockWidth(bool m){
    return m?max(PW,67+2+width("Missed call",13,bold)+width("11:00 PM",11)):PW;
}
void statusBar(const Story& s,Shell& sh,bool m){
    const int full=charge(s,m);
    const bool low=full<=10,talking=s.line!=Line::idle && !m && sh.aside,playing=m && s.playing && sh.layer()!="deep recorder" && !s.incoming;
    const string t=hour(s,m);
    // On the locked page it stands as far out as that page is wide.
    const float out=sh.lock.at>.004f && sh.pad.at<.98f?(lockWidth(m)-PW)/2:0;
    std::optional<Folded> aside;
    if(out>0)aside.emplace(-out,0);
    if(talking || playing){
        const float w=width(t,12,bold)+29;
        press(sh,"pill",talking?"Back to the call":"Back to the recording",{11,9.5f,w,19},[talking]{
            if(talking)mind.jules.aside=false;else mind.maya.open(App::recorder,true);
        },[&]{
            quad({11,9.5f,w,19},talking?greenKey:0xb9473fff,9.5f);
            symbol(talking?Icon::call:Icon::wave,22.5f,19,talking?10:11,white);
            text(30,19,t,12,white,bold,0);
        });
    }else text(16,19,t,12.5f,letters,bold,0);
    if(out>0){aside.reset();aside.emplace(out,0);}
    const Color c=low?alarmed:letters;
    quad({141.5f,14,18,10},low?alarmed:0xffffffbf,2.9f,4,{1,0,0,0});
    quad({143.5f,16,max(1.4f,14*full/100.f),6},low?alarmed:white,min(1.3f,max(1.4f,14*full/100.f)/2));
    const string part=to_string(full)+"%";
    text(138,19,part,11.5f,c,bold,1);
    const float x=138-width(part,11.5f,bold)-4-13.5f;
    for(int i=0;i<4;i++){const float h=3.2f+i*1.9f;quad({x+i*3.7f,23.45f-h,2.4f,h},i<3?white:0xffffff59,.8f);}
}
void banner(Shell& sh){
    auto& b=*sh.banner;
    Folded f(0,-80*(1-sh.drop.at));
    const Rect box{6,33,160,62};
    auto go=b.go;
    press(sh,"banner",b.title+", "+b.text,box,[go,&sh]{sh.unnotify();if(go)go();},[&]{
        quad(box,0x2a2730ff,16);quad(box,0xffffff1f,16,4,{.7f,0,0,0});
        icon(b.app,15,51.5f,25);
        text(47,49.4f,b.title,13,letters,bold,0);
        paragraph(47,57.2f,wrapped(b.text,110,12,body,2),12,soft);
    });
}
void homeScreen(const Story& s,Shell& sh,bool m){
    picture({0,0,PW,PH},dreams[m]);
    fade({0,0,PW,PH/2},0x0000006b,0x0000001a);fade({0,PH/2,PW,PH/2},0x0000001a,0x00000029);
    const float a=width("Friday",17,round),w=a+5+width("October 2",17,round),x=(PW-w)/2;
    shade(x,60,"Friday",17,.5f,2,round,0);shade(x+a+5,60,"October 2",17,.5f,2,round,0);
    text(x,60,"Friday",17,0xffd08aff,round,0);text(x+a+5,60,"October 2",17,letters,round,0);
    quad({7,304,158,52},0xffffff38,22);
    auto one=[&](App app,bool dock){
        const Rect r=iconAt(app,m),b{r.x-8,dock?r.y-6:r.y,52,dock?48.f:53.f};
        const int n=waiting(s,app,m);
        const string name=handset::name(app);
        press(sh,string("app ")+handset::key(app),name+(n?", "+to_string(n):""),b,[&sh,app]{sh.open(app);},[&]{
            icon(app,r.x,r.y,iconSide);
            if(n){
                const string q=to_string(n);
                const float w=max(16.5f,width(q,11,heavy)+9);
                quad({r.x+42-w,r.y-5,w,16.5f},redKey,8.25f);text(r.x+42-w/2,r.y+3.25f,q,11,letters,heavy);
            }
            if(!dock){
                const float size=max(8.f,min(10.f,10*52/width(name,10,bold)));
                shade(r.x+18,r.y+44,name,size,.75f,1.6f,bold);text(r.x+18,r.y+44,name,size,letters,bold);
            }
        });
    };
    for(auto a:homeApps(m))one(a,false);
    for(int i=0;i<3;i++)one(docked(m,i),true);
}

// MARK: locked

void lockFace(const Story& s,Shell& sh,bool m){
    const float p=sh.pad.at;
    wall(m,.14f+.54f*p);
    if(p<.98f){
        Faint f(1-p);Folded up(0,-26*p);
        auto say=[](float x,float y,const string& t,float size,Color c,int f){shade(x,y,t,size,.35f,2,f);text(x,y,t,size,c,f);};
        say(86,55.8f,"Friday, October 2",13,letters,medium);
        say(86,96.3f,hour(s,m),55,letters,round);
        if(m)for(int n=0;n<2;n++){
            const float y=n?288.6f:238.2f,x=86-lockWidth(true)/2+8,end=86+lockWidth(true)/2-8;
            quad({x,y,end-x,44.4f},0x382e33e0,15);
            icon(App::phone,x+9,y+10.2f,24);
            named(x+40,y+15,n?"Missed call":"Jules 🐦",13,letters);
            text(end-9,y+15.8f,n?"11:00 PM":"now",11,alpha(letters,.85f),body,1);
            text(x+40,y+30,n?"No name":to_string(missedCalls(s))+" missed calls",12.5f,letters,body,0);
        }
        say(86,352.5f,"Swipe up to unlock",12.5f,0xffffffeb,medium);
        quad({58,365,56,3.4f},0xffffffcc,1.7f);
    }
    {
        Layer l("lock"); // a tap anywhere does it too
        const float wide=p<.98f?lockWidth(m):PW;
        press(sh,"unlock","Unlock",{86-wide/2,0,wide,PH},[]{mind.asking=true;},[]{});
    }
    if(p<=.02f)return;
    Layer l("pad");Faint f(p);Folded down(0,30*(1-p));
    text(86,61.3f,s.knowing || s.tries<=mind.sour?"Enter passcode":"Wrong passcode",15.5f,letters,medium);
    for(int i=0;i<4;i++){
        const float x=86+(i-1.5f)*26+mind.shiver;
        if(size_t(i)<s.digits.size())quad({x-5.5f,78.5f,11,11},white,5.5f);
        ring(x,84,6.2f,1.4f,white);
    }
    for(int n=0;n<12;n++){
        if(n==9)continue;
        const string d=n==11?"⌫":to_string((n+1)%11);
        const Rect b{6+(n%3)*55.f,102+(n/3)*53.f,50,48};
        press(sh,"key "+d,n==11?"Delete":d,b,!s.knowing,[n]{ask(n==11?Input(Action::erase):Input(Action::digit,(n+1)%11));},[&]{
            if(n==11)symbol(Icon::backspace,b.x+25,b.y+24,25,letters);
            else{quad({b.x+1,b.y,48,48},0xffffff33,24);text(b.x+25,b.y+24,d,25,letters);}
        });
    }
    if(s.canGiveUp())press(sh,"birthday","Enter my birthday",{8,313,156,40},[]{ask(Action::birthday);},[&]{text(86,333,"Enter my birthday",14,amber,bold);});
}
string calling(const Story& s){return "calling"+string(1+int(s.now*2.2)%3,'.');}
void lineState(const Story& s,float y,float size,Color quiet){
    const bool bad=s.line==Line::declined;
    text(86,y,bad?"Call declined":s.subtitle.on=="voicemail"?"Voicemail":calling(s),size,bad?alarmed:quiet,medium);
}
// What can be read from the dash, or from a hand that hangs low.
void glance(const Story& s,bool m){
    wall(m,s.line==Line::idle?.35f:.8f);
    if(s.line!=Line::idle && !m){
        picture({40,40,92,92},faceMaya,46);
        text(86,157.9f,"Maya",40,letters,bold);
        lineState(s,195.6f,20,letters);
        if(s.line!=Line::declined){quad({38,237.4f,96,96},redKey,48);symbol(Icon::hang,86,285.4f,43,white);}
        return;
    }
    shade(86,97.8f,hour(s,m),60,.5f,3,round);text(86,97.8f,hour(s,m),60,letters,round);
    const int n=waiting(s,App::phone,m)+waiting(s,App::messages,m);
    if(!n)return;
    const float w=88+width(to_string(n),34,heavy),x=(PW-w)/2;
    quad({x,265.4f,w,64},0x00000073,32);
    icon(App::phone,x+16,274.4f,46);text(x+72,297.4f,to_string(n),34,letters,heavy,0);
}

// MARK: a call

void callFace(const Story& s,Shell& sh,bool m){
    const Place& who=m?faceSam:faceMaya;
    picture({0,0,PW,PH},inner(who,PW/PH,1.25f));
    quad({0,0,PW,PH},m?0x141a25e6:0x10151fe6);
    if(!(m?s.picked:s.line==Line::declined) && !prefs::calm()){
        const float beat=float(std::fmod(s.now,1.6)/1.6);
        for(int i=0;i<2;i++){const float u=std::fmod(beat+i*.5f,1.f);ring(86,98,42.8f+22*u,1.6f,alpha(white,.3f*(1-u)));}
    }
    picture({44,56,84,84},who,42);
    text(86,166.2f,m?"Sam":"Maya",27,letters,bold);
    if(m)text(86,195.5f,s.picked?"connected":"is calling",15,soft,medium);
    else lineState(s,195.5f,15,soft);
    if(m){
        const Rect b{14,281,144,58};
        if(!s.picked)press(sh,"answer","Answer",b,[]{ask(Action::answer);},[&]{
            quad(b,greenKey,29);
            const float w=width("Answer",18,bold)+27;
            symbol(Icon::call,86-w/2+9.5f,310,21,white);text(86-w/2+27,310,"Answer",18,white,bold,0);
        });
        return;
    }
    const bool on=s.line!=Line::declined;
    Faint f(on?1:0);
    auto disk=[&](const char* id,const char* name,float x,Icon i,Color c,float size,std::function<void()> go){
        press(sh,id,name,{x-31,262,62,77},on,std::move(go),[&]{
            quad({x-29,262,58,58},c,29);symbol(i,x,291,size,white);text(x,331.9f,name,11.5f,letters,medium);
        });
    };
    disk("lower",mind.wheel?"To the dash":"Lower it",46,mind.wheel?Icon::wheel:Icon::downward,0xffffff2e,23,[]{if(watched)lower(*watched);});
    disk("hang","Hang up",126,Icon::hang,redKey,25,[]{ask(Action::hangUp);});
}

// MARK: the apps

// The head of a page: its name, or a way back.
void heading(Shell& sh,const string& name,bool back=false){
    if(back)press(sh,"back","Back",{0,33,34,40},[&sh]{sh.go(false);},[&]{symbol(Icon::back,17,53,17,amber);});
    named(back?34:13,53,name,back?15:20,letters,back?bold:heavy,back?100:150);
}
void portraitOf(const string& name,float x,float y,float size){
    if(name=="Maya" || name.rfind("Sam",0)==0){picture({x,y,size,size},name=="Maya"?faceMaya:faceSam,size/2);return;}
    quad({x,y,size,size},name.rfind("Jules",0)==0?0x3f5560ff:name=="Mom"?0x6a5747ff:0x4a4a5cff,size/2);
    text(x+size/2,y+size/2,name.substr(0,1),size*.44f,letters,round);
}
void ringUp(const Story& s,bool m,const string& who){if(!m && who=="Maya")callMaya(s);else refuse();}
void phoneApp(const Story& s,Shell& sh,bool m){
    heading(sh,sh.tab=="recents"?"Recents":sh.tab=="people"?"Contacts":"Voicemail");
    const bool call=!m && sh.tab!="voicemail";
    scroller(sh,"phone "+sh.tab,{0,72,PW,call?192.f:246.f},[&]{
        float y=0;
        auto row=[&](const char* id,const string& who,const string& what,const string& when,bool bad,Icon mark,std::function<void()> go){
            const float left=mark==Icon::none?13.f:29.6f;
            const auto rows=wrap(what,PW-13-left,12.5f);
            const float h=rows.size()>1?72:44;
            press(sh,string("row ")+id,who+", "+what+", "+when,{0,y,PW,h},std::move(go),[&]{
                const float w=PW-26-5-width(when,11.5f),size=max(14.5f*.85f,min(14.5f,14.5f*w/max(1.f,width(who,14.5f,bold))));
                named(13,y+13.9f,who,size,bad?alarmed:letters);
                text(PW-13,y+14.9f,when,11.5f,dim,body,1);
                if(mark!=Icon::none)symbol(mark,18.8f,y+31.6f,11.5f,dim);
                paragraph(left,y+24,rows,12.5f,soft);
                line(y+h);
            });
            y+=h;
        };
        if(sh.tab=="recents" && !m){
            row("maya now","Maya",s.s.declined?"Call declined":"Outgoing",s.s.rang?(s.s.beat==Beat::car?"now":"11:09 PM"):"11:05 PM",false,Icon::none,[&s]{ringUp(s,false,"Maya");});
            row("maya","Maya","Outgoing","11:02 PM",false,Icon::none,[&s]{ringUp(s,false,"Maya");});
            // Calls and messages stand in one list, the last first.
            row("pruitt","Officer Pruitt","I’m so sorry for your loss. Call me on this number at any hour.","10:36 PM",false,Icon::chat,[&sh]{sh.thread="pruitt";sh.open(App::messages,true);});
            row("mom","Mom","Missed call","10:22 PM",true,Icon::none,refuse);
        }else if(sh.tab=="recents"){
            if(s.s.beat!=Beat::booth || s.incoming)row("sam","Sam","Incoming","11:24 PM",false,Icon::none,refuse);
            row("jules","Jules 🐦",to_string(missedCalls(s))+" missed calls","11:09 PM",true,Icon::none,refuse);
            row("nobody","No name","Missed call","11:00 PM",true,Icon::none,refuse);
        }else if(sh.tab=="people"){
            const std::vector<string> all=m?std::vector<string>{"Jules 🐦","Sam"}:std::vector<string>{"Maya","Mom","Officer Pruitt"};
            for(auto& n:all){
                press(sh,"person "+n,n,{0,y,PW,48},[&s,m,n]{ringUp(s,m,n);},[&]{
                    portraitOf(n,12,y+8,32);named(53,y+24,n,14.5f,letters,bold,76);
                    symbol(Icon::call,152.5f,y+24,15,amber);line(y+48);
                });
                y+=48;
            }
        }else{
            if(m){
                press(sh,"greeting","Her greeting",{0,y,PW,52},!s.speaking,[]{ask(Action::greeting);},[&]{
                    symbol(s.speaking?Icon::speaker:Icon::play,26,y+26,s.speaking?18:15,amber);
                    text(50,y+17.8f,"Greeting",14.5f,letters,bold,0);text(50,y+34.8f,"“Shh.”",12.5f,soft,body,0);line(y+52);
                });
                y+=52;
            }
            text(86,y+33.8f,"No messages",13,dim);y+=42;
        }
        return y;
    });
    if(call){
        const Rect b{11,269,150,44};
        press(sh,"call","Call Maya",b,s.canCall(),[&s]{callMaya(s);},[&]{
            quad(b,greenKey,22);
            const float w=width("Call Maya",15.5f,bold)+27;
            symbol(Icon::call,86-w/2+8.5f,291,18,white);text(86-w/2+27,291,"Call Maya",15.5f,white,bold,0);
        });
    }
    const struct {const char *id,*name;Icon i;float size;} tabs[]={{"recents","Recents",Icon::dial,16},{"people","Contacts",Icon::person,16},{"voicemail","Voicemail",Icon::reels,19}};
    for(int i=0;i<3;i++){
        auto& t=tabs[i];
        const float x=i*57.33f;
        press(sh,string("tab ")+t.id,t.name,{x,318,57.33f,42},[&sh,id=string(t.id)]{sh.tab=id;},[&]{
            const Color c=sh.tab==t.id?amber:dim;
            symbol(t.i,x+28.7f,331.7f,t.size,c);text(x+28.7f,348.2f,t.name,10.5f,c,medium);
        });
    }
    quad({0,318,PW,.7f},rule);
}
struct Chat { string id,name; std::vector<Bubble> lines; };
// Word for word what the story has. On Jules's phone the talk with Maya is the same
// one, seen from the other side.
const std::vector<Chat>& chats(bool m){
    static const auto all=[]{
        const std::vector<Bubble> sisters{{false,"i’m sorry i can’t go in that building. i tried. got to the glass and saw the pictures from the fire","5:28 PM"},
            {true,"i saw you. go put the soup on. i’ll come home to you",""},
            {false,"i watched the end. did the whole town just hear your stupid little snort","9:19 PM"},{false,"maya?","9:20 PM"}};
        auto other=sisters;
        for(auto& b:other)b.mine=!b.mine;
        const std::vector<Bubble> sam{{false,"Want me to check your balcony door? It still sticks.","5:41 PM"},
            {true,"it’s fine. i’ve developed one hell of a left shoulder",""},{true,"harbor sent me the release. you sold them the memorial audio?",""},
            {false,"I mixed it. Half that money was coming to you.",""},{true,"you signed my name. you even put the little star on the y",""},
            {false,"Six weeks behind on rent, May. I’ll send it back.",""},{true,"i’m still telling them who signed. i’m not losing the new job over this","8:33 PM"},
            {false,"That photo of us kissing is still on the lobby wall. We split up in June. Can I take it down?","8:47 PM"}};
        const std::vector<Bubble> pruitt{{false,"I’m so sorry for your loss. Call me on this number at any hour.","10:36 PM"}};
        std::vector<std::vector<Chat>> both(2);
        both[0]={{"pruitt","Officer Pruitt",pruitt},{"maya","Maya",other}};
        both[1]={{"jules","Jules 🐦",sisters},{"sam","Sam",sam}};
        return both;
    }();
    return all[m];
}
void chatList(Shell& sh,bool m){
    heading(sh,"Messages");
    scroller(sh,"chats",{0,72,PW,287},[&]{
        float y=0;
        for(auto& c:chats(m)){
            const auto& last=c.lines.back();
            const auto rows=wrapped(last.text,112,12.5f,body,2);
            const float h=rows.size()>1?62:50;
            press(sh,"chat "+c.id,c.name+", "+last.text,{0,y,PW,h},[&sh,id=c.id]{sh.thread=id;sh.scroll("chat "+id,0);mind.read.insert(id);sh.go(true);},[&]{
                portraitOf(c.name,9,y+8,34);
                const string when=last.time.substr(0,last.time.find(" PM"));
                named(51,y+16,c.name,13.5f*max(.8f,min(1.f,(109-width(when,11))/width(c.name.substr(0,c.name.find(" 🐦")),13.5f,bold))),letters);
                text(PW-9,y+17,when,11,dim,body,1);
                paragraph(51,y+25,rows,12.5f,soft);
                line(y+h);
            });
            y+=h;
        }
        return y;
    });
}
void chatPage(const Story& s,Shell& sh,bool m){
    const Chat* c=&chats(m)[0];
    for(auto& q:chats(m))if(q.id==sh.thread)c=&q;
    heading(sh,c->name,true);
    if(!m && c->id=="maya")press(sh,"chat call","Call Maya",{132,33,40,40},s.canCall(),[&s]{callMaya(s);},[&]{symbol(Icon::call,152,53,16,amber);});
    else portraitOf(c->name,PW-35,41,24);
    quad({0,71.3f,PW,.7f},rule);
    scroller(sh,"chat "+c->id,{0,72,PW,287},[&]{
        float y=3;
        for(auto& b:c->lines){
            if(!b.time.empty()){y+=4;text(86,y+6.6f,b.time,11,dim);y+=13.1f+4;}
            const auto rows=wrap(b.text,122,13.5f);
            float w=0;
            for(auto& r:rows)w=max(w,width(r,13.5f));
            w+=20;
            const float h=rows.size()*over(13.5f)+12,x=b.mine?PW-8-w:8;
            quad({x,y,w,h},b.mine?0x4d3a68ff:0x2a2930ff,14);
            paragraph(x+10,y+6,rows,13.5f,letters);
            y+=h+4;
        }
        return y+6;
    });
}
constexpr const char *orderTitle="Run of show",*orderFrom="Sam Bell",*orderWhen="Fri, 4:22 PM",*orderText[]={
    "9:17  White leader. Ruth takes the stage. Maya calls lights from upstairs. Kit brings them up.",
    "Black for the upstairs mic. Red for Maya’s backup if the line dies. Same two buttons on Kit’s light board, at my sound desk and under Ruth’s lectern. First press locks the other two out."};
void inbox(Shell& sh){
    heading(sh,"Inbox");
    press(sh,"letter","Run of show, from Sam Bell",{0,72,PW,79},[&sh]{sh.go(true);},[&]{
        text(13,87.4f,orderFrom,14,letters,bold,0);text(PW-13,87.4f,"4:22 PM",11,dim,body,1);
        text(13,104.5f,orderTitle,13,letters,body,0);
        paragraph(13,113.3f,wrapped(orderText[0],146,12.5f,body,2),12.5f,soft);line(151);
    });
}
void letterPage(Shell& sh){
    heading(sh,"Inbox",true);
    scroller(sh,"letter",{0,72,PW,287},[&]{
        text(13,10.8f,orderTitle,18,letters,heavy,0);
        portraitOf("Sam",13,29.5f,26);
        text(46,35.5f,orderFrom,12.5f,letters,bold,0);text(46,49.7f,orderWhen,11,dim,body,0);
        float y=66;
        for(auto t:orderText)y+=paragraph(13,y,wrap(t,146,13.5f),13.5f,letters,body,0,2)+8;
        return y+6;
    });
}
// What stands on the glass to be read, for VoiceOver (Handset.reading).
std::vector<string> reading(const Story& s,Shell& sh,bool m){
    const string l=sh.layer();
    std::vector<string> all;
    if(l=="deep messages"){
        for(auto& c:chats(m))if(c.id==sh.thread){
            all.push_back(c.name);
            for(auto& q:c.lines)all.push_back((q.mine?m?"Maya: ":"Jules: ":c.name+": ")+q.text);
        }
    }else if(l=="deep mail"){
        all={orderTitle,string(orderFrom)+", "+orderWhen};
        for(auto t:orderText)all.push_back(t);
    }else if(l=="lock" || l=="home" || l=="list clock"){
        all={"Friday, October 2",hour(s,m)};
        if(l=="lock" && m){all.push_back("Jules, "+to_string(missedCalls(s))+" missed calls, now");all.push_back("Missed call, no name, 11:00 PM");}
    }
    return all;
}
void clockPage(const Story& s,bool m){
    const int t=minutes(s,m);
    constexpr float x=86,y=157;
    quad({x-69,y-69,138,138},0x17151bff,69);ring(x,y,69.5f,1,0xffffff29);
    auto hand=[&](float turn,float from,float to,float w,Color c){
        const float a=turn*6.2831853f,u=std::sin(a),v=-std::cos(a);
        stroke(x+u*(from+w/2),y+v*(from+w/2),x+u*(to-w/2),y+v*(to-w/2),w,c);
    };
    for(int i=0;i<12;i++)hand(i/12.f,i%3?55:53,i%3?61:63,i%3?1.6f:2.6f,i%3?0xffffff66:0xffffffe6);
    hand((t%720)/720.f,-2,34,5,cream);hand((t%60)/60.f,-2,52,3.4f,cream);
    quad({x-4.5f,y-4.5f,9,9},amber,4.5f);
    text(x,260.5f,hour(s,m),34,letters,round);text(x,289.5f,"Friday, October 2",13,soft);
}
// The apps this night does not need. They open, and say honestly how things are.
void plainApp(const Story& s,Shell& sh,bool m){
    const App a=sh.app;
    if(a!=App::camera)heading(sh,a==App::calendar?"October":handset::name(a));
    switch(a){
    case App::calendar:
        for(int d=0;d<7;d++)text(7.25f+22.5f*(d+.5f),86.6f,string(1,"SMTWTFS"[d]),11,dim,bold);
        for(int i=0;i<35;i++){
            const int n=i-3;
            if(n<1 || n>31)continue;
            const float x=7.25f+22.5f*(i%7+.5f),y=112.3f+32*(i/7);
            if(n==2)quad({x-11,y-11,22,22},amber,11);
            text(x,y,to_string(n),12.5f,n==2?0x000000ff:letters,n==2?heavy:medium);
        }
        break;
    case App::sums:{
        const float size=max(18.f,min(36.f,36*144/max(1.f,width(sh.sum.shown,36,round))));
        text(PW-14,112,sh.sum.shown,size,letters,round,1);
        static const char* keys[]={"7","8","9","÷","4","5","6","×","1","2","3","−","C","0","=","+"};
        for(int i=0;i<16;i++){
            const Rect b{7+(i%4)*41.f,144+(i/4)*50.f,36,44};
            const string k=keys[i];
            const bool sign=i%4==3 || i==14;
            press(sh,"sum "+k,k,b,[&sh,k]{sh.sum.press(k);},[&]{
                quad(b,sign?0xb5752cff:0xffffff29,11);
                const float x=b.x+18,y=b.y+22;
                if(!sign){text(x,y,k,19,letters,medium);return;}
                auto bar=[&](float a,float b,float c,float d){stroke(x+a,y+b,x+c,y+d,2.2f,letters);};
                if(k=="×"){bar(-3.3f,-3.3f,3.3f,3.3f);bar(-3.3f,3.3f,3.3f,-3.3f);}
                else if(k=="="){bar(-4,-2.4f,4,-2.4f);bar(-4,2.4f,4,2.4f);}
                else{
                    bar(-4.2f,0,4.2f,0);
                    if(k=="+")bar(0,-4.2f,0,4.2f);
                    if(k=="÷")for(float d:{-5.f,5.f})quad({x-1.4f,y+d-1.4f,2.8f,2.8f},letters,1.4f);
                }
            });
        }
        break;}
    case App::settings:{
        const std::pair<const char*,string> all[]={{"Network","Calls only"},{"Sound","On"},{"Vibration","On"},{"Battery",to_string(charge(s,m))+"%"},{"Clock",hour(s,m)}};
        float y=72;
        for(auto& r:all){text(13,y+21,r.first,14.5f,letters,medium,0);text(PW-13,y+21,r.second,13.5f,soft,body,1);y+=42;line(y);}
        break;}
    case App::weather:icon(App::weather,49,152,74);text(86,255.4f,"Rain",30,letters,round);text(86,284.6f,"All night",14,soft);break;
    case App::camera:
        quad({0,0,PW,PH},0x000000ff);text(86,142.6f,"Too dark for a picture",13.5f,soft);
        quad({63,289.4f,46,46},0xffffff80,23);ring(86,312.4f,28,2,0xffffff80);break;
    default:{
        const auto rows=wrap(a==App::photos || a==App::notes || a==App::mail?"These are kept online. Calls still work.":"Calls still work.",140,12.5f);
        const float top=207.7f-(80+rows.size()*over(12.5f))/2;
        {Faint f(.7f);grey=.7f;icon(a,62,top,48);grey=0;}
        text(86,top+64,"No data connection",15,letters,bold);
        paragraph(86,top+80,rows,12.5f,soft,body,.5f);}
    }
}

// MARK: the recorder

void recordings(const Story& s,Shell& sh){
    heading(sh,"Recordings");
    auto row=[&](float y,float h,const char* a,const char* b,const char* c,Icon i,float size){
        text(13,y+17.4f,a,min(14.f,14*122/width(a,14,bold)),letters,bold,0);
        text(13,y+35,b,12,soft,body,0);
        if(c)paragraph(13,y+44.2f,wrap(c,122,12),12,dim);
        symbol(i,152,y+h/2,size,amber);line(y+h);
    };
    press(sh,"reel","The last reel",{0,72,PW,84},[&sh]{sh.go(true);},[&]{row(72,84,"The last reel","9:04 PM  •  1:58:11","Ended by incoming call",s.playing?Icon::wave:Icon::forward,s.playing?16:15);});
    press(sh,"seven","Kitchen floor, take 7",{0,156,PW,49},!s.speaking || mind.seven,[&s]{if(!mind.seven)playSeven(s);},[&]{row(156,49,"Kitchen floor, take 7","Thu, 10:06 PM",nullptr,mind.seven?Icon::wave:Icon::play,mind.seven?16:14);});
}
// Both views of the recording can be pulled along: all of it for the long way, the
// close one for the fine way.
void reelClose(const Story& s,Rect b){
    constexpr float span=7;     // ReelWave.scale, points a second
    handset::Act act;act.kind=handset::Act::drag;
    act.begin=[&s](P2 p){ui.grab=s.t;ui.start=p.x;};
    act.pull=[&s](P2 p){if(s.tapeOpen() && (std::abs(p.x-ui.start)>1.5f || !s.playing))ask(Input(Action::seek,ui.grab-(p.x-ui.start)/span));};
    act.end=[&s]{ask(s.tapeOpen()?Action::drop:Action::toggle);};
    note("close","The recording, close",b,true,std::move(act));
    const float k=span/2,mid=b.x+b.w/2;
    const int first=max(0,int((s.t-b.w/2/span)*2)),last=min(int(art.wave.size())-1,max(0,int((s.t+b.w/2/span)*2)+1));
    for(int i=first;i<=last;i++){
        const float x=mid+float((i-s.t*2)*k),h=max(2.f,art.wave[i]/255.f*b.h*.95f),from=max(x,b.x),to=min(x+k-1.2f,b.x+b.w);
        if(to>from)quad({from,b.y+(b.h-h)/2,to-from,h},x<mid?cream:0xa8a3ad99,min(1.f,(to-from)/2));
    }
    quad({mid-1,b.y,2,b.h},amber);
}
void reelWhole(const Story& s,Rect b){
    handset::Act act;act.kind=handset::Act::drag;
    act.begin=act.pull=[&s,w=b.w](P2 p){if(s.tapeOpen())ask(Input(Action::seek,p.x/w*recording().length));};
    act.end=[&s]{ask(s.tapeOpen()?Action::drop:Action::toggle);};
    note("whole","The whole recording",b,true,std::move(act));
    const int n=max(1,int(b.w/2));
    const double per=double(art.wave.size())/n,length=recording().length;
    static std::map<int,std::vector<unsigned char>> found; // the loudest moment in each hair's breadth of all two hours
    auto& bars=found[n];
    if(bars.empty())for(int i=0;i<n;i++){
        const int a=int(i*per),e=min(int(art.wave.size()),max(a+1,int((i+1)*per)));
        bars.push_back(*std::max_element(art.wave.begin()+a,art.wave.begin()+e));
    }
    for(int i=0;i<n;i++){
        const float h=max(1.5f,bars[i]/255.f*b.h);
        quad({b.x+i*2,b.y+(b.h-h)/2,1.3f,h},int(i*per)/2.<s.t?cream:0xa8a3adb2);
    }
    quad({b.x+float(s.t/length*b.w)-1,b.y,2,b.h},amber);
    if(s.tapeOpen() && s.reach()<length){const float x=b.w*float(s.reach()/length);quad({b.x+x,b.y,b.w-x,b.h},0x00000059);}
}
void playKeys(const Story& s,Shell& sh,float y,float x0,float x1,float x2,float w,float h,float r,float small,float large){
    press(sh,"before","Sound before",{x0,y-h/2,w,h},[&s]{skip(s,-1);},[&]{symbol(Icon::previous,x0+w/2,y,small,letters);});
    press(sh,"play",s.playing?"Pause":"Play",{x1,y-r,2*r,2*r},[]{ask(Action::toggle);},[&]{
        quad({x1,y-r,2*r,2*r},amber,r);symbol(s.playing?Icon::pause:Icon::play,x1+r,y,large,0x000000ff);
    });
    press(sh,"next","Next sound",{x2,y-h/2,w,h},[&s]{skip(s,1);},[&]{symbol(Icon::next,x2+w/2,y,small,letters);});
}
void tapeOf(const Story& s,Shell& sh){
    heading(sh,"The last reel",true);
    text(86,78.9f,"1:58:11",11.5f,dim);text(86,92.6f,"Ended by incoming call",11.5f,dim);
    text(86,121.4f,recording().clock(s.t),25,letters,mono);
    reelClose(s,{0,143,PW,84});
    reelWhole(s,{8,237,156,46});
    playKeys(s,sh,319,6,58,118,48,48,28,19,24);
}
// The same with the phone on its side in both hands. The thumbs lie over the ends,
// so everything is between them.
void wideTape(const Story& s,Shell& sh){
    quad({0,0,PW,PH},tapeDark);
    std::swap(W,H);turned=true;
    {
        Layer l("wide");
        constexpr float x=PH/2-119;
        text(PH/2-131,13.9f,"The last reel",11.5f,letters,bold,0);
        text(PH/2-131,25.8f,"1:58:11  •  Ended by incoming call",8.6f,dim,body,0);
        text(PH/2+131,19.2f,recording().clock(s.t),17,letters,mono,1);
        reelClose(s,{x,35,238,56});
        reelWhole(s,{x,94,238,33});
        press(sh,"wide back","Recordings",{73,127,46,37},[&sh]{sh.go(false);},[&]{symbol(Icon::back,96,145.5f,13,amber);});
        playKeys(s,sh,145.5f,125,169,211,38,37,18,13,16);
        press(sh,"wide home","Home",{255,127,46,37},[&sh]{sh.home();},[&]{
            for(int i=0;i<4;i++)quad({272.6f+(i%2)*6.2f,140.1f+(i/2)*6.2f,4.8f,4.8f},amber,2.4f);
        });
        quad({PH/2-43,166,86,2.6f},0xffffff9e,1.3f);
    }
    turned=false;std::swap(W,H);
}
struct Piece { const char *id,*when,*what; };
const Piece& piece(Exhibit e){
    static const Piece all[]={{"fall","9:12 PM","The balcony"},{"back","9:13 PM","Someone comes back in"},{"speakers","9:17 PM","“All right, Kit.”"},
        {"messages","Their messages","Tonight, before the show"},{"voicemail","Her voicemail","“Shh.”"}};
    return all[int(e)];
}
// What there is to play him. It comes up over whatever was open.
void exhibitSheet(const Story& s,Shell& sh){
    Layer l("sheet");
    quad({0,0,PW,PH},alpha(0x000000ff,.55f*sh.sheet.at));
    Folded f(0,340*(1-sh.sheet.at));
    const auto list=s.exhibits();
    const float first=326-54.f*list.size();
    quad({0,first-40,PW,PH-first+90},0x19171eff,22);
    quad({69,first-33,34,3.6f},0xffffff59,1.8f);
    text(86,first-14.8f,"Play to Sam",14.5f,letters,heavy);
    float y=first;
    for(auto e:list){
        auto& p=piece(e);
        const Rect b{6,y,160,50};
        press(sh,string("piece ")+p.id,string(p.when)+", "+p.what,b,[e]{showPiece(e);},[&]{
            quad(b,0x2b2932ff,13);
            icon(e==Exhibit::messages?App::messages:e==Exhibit::voicemail?App::phone:App::recorder,13,y+10,30);
            const auto rows=wrapped(p.what,108,12,body,2);
            const float high=16.7f+rows.size()*over(12),top=y+25-high/2;
            text(51,top+8.4f,p.when,min(14.f,14*98/width(p.when,14,bold)),letters,bold,0);
            paragraph(51,top+16.7f,rows,12,soft);
        });
        y+=54;
    }
    press(sh,"not now","Not now",{6,326,160,38},[]{ask(Action::cancel);},[&]{text(86,345,"Not now",14,cream,bold);});
}

// MARK: all of it

void appPage(const Story& s,Shell& sh,bool m){
    const float d=sh.depth(sh.app).at;
    const Color paper=sh.app==App::recorder?tapeDark:pageDark;
    const string id=handset::key(sh.app);
    quad({0,0,PW,PH},paper);
    if(d<.996f){
        Layer l("list "+id);Folded f(-PW*.3f*d,0);
        switch(sh.app){
        case App::phone:phoneApp(s,sh,m);break;
        case App::messages:chatList(sh,m);break;
        case App::recorder:recordings(s,sh);break;
        case App::clock:clockPage(s,m);break;
        case App::mail:if(m){inbox(sh);break;}[[fallthrough]];
        default:plainApp(s,sh,m);
        }
        quad({0,0,PW,PH},alpha(0x000000ff,.35f*d));
    }
    if(d>.004f){
        Layer l("deep "+id);Folded f(PW*(1-d),0);
        quad({0,0,PW,PH},paper);
        if(sh.app==App::messages)chatPage(s,sh,m);
        else if(sh.app==App::recorder)tapeOf(s,sh);
        else if(sh.app==App::mail)letterPage(sh);
    }
}
// The app as a card: it grows out of its icon, and hangs on the finger that sends
// it back there.
void card(const Story& s,Shell& sh,bool m){
    const float z=sh.front.at;
    const Rect ic=iconAt(sh.app,m);
    const float w=ic.w+(PW-ic.w)*z,h=ic.h+(PH-ic.h)*z;
    const float x=ic.x+18+(PW/2-ic.x-18)*z+sh.driftX.at,y=ic.y+18+(PH/2-ic.y-18)*z+sh.driftY.at;
    const Rect b{x-w/2,y-h/2,w,h};
    std::optional<Within> in;
    if(z<=.995f || sh.driftX.at!=0 || sh.driftY.at!=0)in.emplace(b,z>.995f?0:10+12*z);
    {Folded f(b.x,b.y,w/PW);appPage(s,sh,m);}
    if(z<.4f){Faint f(1-z/.4f);icon(sh.app,x-w/2,y-w/2,w);}
}
void phoneFace(const Story& s,bool m,bool far){
    auto& sh=mind.of(m);
    if(far){glance(s,m);return;}
    if(m && sh.wide){wideTape(s,sh);return;}
    Folded shake(std::sin(sh.no*19)*5*sh.no,0);
    quad({0,0,PW,PH},0x000000ff);
    if(sh.lock.at<.98f){
        const float z=sh.front.at;
        if(z<.995f){
            Layer l("home");
            const float k=.94f+.06f*(1-z);
            Folded f(PW/2*(1-k),PH/2*(1-k),k);
            homeScreen(s,sh,m);quad({0,0,PW,PH},alpha(0x000000ff,.35f*z));
        }
        if(z>.005f)card(s,sh,m);
    }
    if(sh.lock.at>.004f){Folded f(0,-PH*(1-sh.lock.at));lockFace(s,sh,m);}
    if(sh.sheet.at>.004f)exhibitSheet(s,sh);
    if(sh.call.at>.004f){Layer l("call");Folded f(0,PH*(1-sh.call.at)*(s.incoming?-1:1));callFace(s,sh,m);}
    statusBar(s,sh,m);
    if(sh.drop.at>.004f && sh.banner)banner(sh);
    const string l=sh.layer();
    if(l!="lock" && l!="pad" && !(l=="call" && s.incoming))quad({58,PH-8.2f,56,3.4f},0xffffff9e,1.7f);
}
