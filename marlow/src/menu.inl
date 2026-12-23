// The title, pause sheet and settings use the same font atlas and hit space
// as the phone. The menu has its own scroll offset, independent of evidence.
struct Menu {
    int page=0;
    float previousOffset=0;
    float top=0,bottom=0,offset=0,limit=0,velocity=0,drag=0,down=0,open=0,transition=0;
    float switches[PrefCount]{};
    bool scrolling=false,sliding=false;
    string credits;
} menu;
constexpr Color paper=cream, muted=0xc7c3c0ff;
void home(const State& st){
    auto choice=[&](Rect b,const char* label,Cmd cmd,Color c){
        quad(b,0x303034ff,14);
        text(b.x+b.w/2,b.y+b.h/2,label,17,alpha(c,1-.4f*pressure(b)),bold);
        target(b,cmd);
    };
    float x=wide?max(margin,28.f):28.f,w=min(460.f,W-2*x);
    float y=H-bottom-14;
    quad({0,H*.5f,W,H*.5f},0x00000001,0,1,{},0x000000c7);
    if(ui.confirm){
        quad({0,0,W,H},0x050508ba);
        w=min(w,356.f);x=mid-w/2;
        quad({x-12,H/2-121,w+24,242},0x1c1c20ff,24);
        text(mid,H/2-76,"Start over?",20,paper,bold);
        lines(mid,H/2-38,wrap("Everything found so far will be lost.",w-14,15),15,muted);
        choice({x,H/2,w,50},"Start over",Cmd::restart,0xff6b5cff);
        choice({x,H/2+58,w,50},"Cancel",Cmd::cancel,paper);
        return;
    }
    auto link=[&](float left,float anchor,const string& label,Cmd cmd){
        Rect b{left-100*anchor,y-48,100,48};
        text(left,y-24,label,16,alpha(paper,.94f-pressure(b)*.45f),body,anchor);
        target(b,cmd);
    };
    link(x,0,"Settings",Cmd::settings);
    if(st.saved)link(x+w,1,"Start over",Cmd::confirm);
    y-=58;
    auto titleButton=[&](const char* label,Cmd cmd,float h,bool primary){
        Rect box{x,y-h,w,h};
        float press=pressure(box),dx=press*w*.013f;
        Rect b{x+dx,box.y+press,w-2*dx,h-2*press};
        quad(b,primary?paper:0x00000062,14);
        if(!primary)quad(b,alpha(paper,.45f),14,4,{1,0,0,0});
        if(press>0)quad(b,alpha(ink,.16f*press),14);
        text(x+w/2,y-h/2,label,primary?19:18,primary?ink:paper,primary?bold:body);
        target(box,cmd);y-=h+10;
    };
    titleButton("Explore the city",Cmd::explore,52,false);
    titleButton(st.saved?"Continue":"Begin",Cmd::play,56,true);
    float fs=wide && H<460?16:17;
    auto teaser=wrap("Your sister died on closing night. Somebody just declined your call.",w,fs);
    y-=16+teaser.size()*fs*1.32f;
    float cy=y+teaser.size()*fs*.66f;
    lines(x+1,cy+1,teaser,fs,0x000000ed,0);
    lines(x,cy,teaser,fs,alpha(paper,.85f),0);
    float size=min(60.f,w*60/width("The Last Showing",60,serif));
    y-=size*.67f+6;
    text(x+1,y+2,"The Last Showing",size,0x000000cc,serif,0);
    text(x,y,"The Last Showing",size,paper,serif,0);
}
void sheet(const State& st,const Story& s,const MarlowState& info,float dt){
    static const char* steering[]={"Slide your thumb","Two buttons","Tilt the phone"};
    static const char* modes[]={"Automatic","Sharpest","Balanced","Coolest"};
    static const char* units[]={"Kilometres","Miles"};
    int page=st.settings && st.picker>=0?4:st.credits?3:st.settings?2:1;
    if(menu.page!=page){
        if(!menu.page)menu.open=0;
        menu.transition=menu.page?(page>menu.page?1:-1):0;
        if(menu.page==2 && page>=3)menu.previousOffset=menu.offset;
        bool returning=menu.page>=3 && page==2;
        menu.offset=returning?menu.previousOffset:0;
        if(returning)menu.limit=menu.previousOffset;
        menu.velocity=menu.drag=0;
        menu.scrolling=menu.sliding=false;
        menu.page=page;
        ui.held=false;
        for(int i=0;i<PrefCount;i++)menu.switches[i]=prefs::values[i];
    }
    menu.open+=(1-menu.open)*(1-std::exp(-dt*18));
    menu.transition*=std::exp(-dt*19);
    if(!ui.held){
        menu.offset+=menu.velocity*dt;
        menu.velocity*=std::exp(-dt*8);
        menu.drag*=std::exp(-dt*22);
    }
    menu.offset=std::clamp(menu.offset,0.f,menu.limit);
    bool compact=H<510;
    float widthLimit=st.touch && !wide?W:W-2*margin;
    float w=min(560.f,widthLimit);
    bool docked=st.touch && (!wide || compact);
    float h=page==1?min(H-top-4,max(360.f,H*.47f)):min(804.f,H-top-4);
    if(compact)h=H-top-4;
    float ox=mid-w/2,oy=(docked?H-h:(H-h)*.5f)+menu.drag+(.32f*h)*(1-menu.open);
    float safe=docked?bottom:10;
    quad({0,0,W,H},alpha(0x04040893,menu.open));
    quad({ox,oy,w,h+(docked?30:0)},0x1c1c1efb,26);
    quad({mid-18,oy+9,36,4},0x69696dff,2);
    string title=page==3?"Credits":page==2?"Settings":"Paused";
    if(page==4)title=st.picker==PrefSteering?"Steering":st.picker==PrefMiles?"Distances":"Picture";
    if(page==1 && st.mode==Mode::explore && *info.street && width(info.street,16,bold)<w-180)title=info.street;
    text(mid,oy+39,title,17,paper,bold);
    if(st.settings){
        Rect back{ox+9,oy+15,79,49};
        symbol(Icon::back,back.x+14,oy+39,17,amber);
        text(back.x+26,oy+39,"Back",16,amber,body,0);
        target(back,Cmd::back);
    }
    Rect done{ox+w-81,oy+15,72,49};
    quad({done.x+1,oy+20,70,38},pressure(done)>.5f?0x606062ff:0x4a4a4cff,19);
    text(done.x+36,oy+39,"Done",16,paper,bold);
    target(done,st.settings?Cmd::dismiss:Cmd::resume);
    target({ox+92,oy,w-184,62},Cmd::menuScroll);
    menu.top=clipTop=oy+64;
    menu.bottom=clipBottom=oy+h-safe;
    float x=ox+18+menu.transition*32,rw=w-36;
    float y=clipTop+9-menu.offset;
    target({ox,clipTop,w,clipBottom-clipTop},Cmd::menuScroll);
    auto hit=[&](Rect b,Input in){
        float end=min(b.y+b.h,clipBottom);
        b.y=max(b.y,clipTop);b.h=end-b.y;
        if(b.h>0)art.hits.push_back({b,in});
    };
    auto header=[&](const string& label){
        text(x+14,y+10,label,13,muted,body,0);y+=28;
    };
    auto note=[&](const string& label){
        auto words=wrap(label,rw-28,13);
        float h=words.size()*17.16f;
        lines(x+14,y+7+h/2,words,13,muted,0);y+=h+13;
    };
    auto row=[&](const string& label,Input in,bool first,bool last,const string& value="",bool arrow=false){
        Rect box{x,y,rw,52};
        float press=pressure(box);
        Color bg=press>.2f?0x3d3d42ff:0x2a2a2eff;
        quad(box,bg,14);
        if(!first)quad({x,y,rw,14},bg);
        if(!last)quad({x,y+38,rw,14},bg);
        if(!first)quad({x+15,y,rw-15,.65f},0xffffff30);
        float right=x+rw-15;
        if(arrow){symbol(Icon::forward,right-8,y+26,16,muted);right-=26;}
        if(!value.empty()){text(right,y+26,value,14,muted,body,1);right-=width(value,14)+10;}
        bool toggle=page!=4 && in.cmd==Cmd::option && !prefs::slider(MarlowOption(int(in.value))) && value.empty();
        if(toggle){
            int index=int(in.value);
            auto& q=menu.switches[index];
            q+=(prefs::values[index]-q)*(1-std::exp(-dt*22));
            quad({right-49,y+11,49,30},0x55555aff,15);
            quad({right-49,y+11,49,30},alpha(0x42bd70ff,q),15);
            quad({right-46+q*19,y+14,24,24},white,12);
            right-=59;
        }
        float fs=min(16.f,(right-x-15)*16/max(1.f,width(label,16)));
        text(x+15,y+26,label,fs,in.cmd==Cmd::option || in.cmd==Cmd::picker?paper:amber,body,0);
        hit(box,in);y+=52;
    };
    auto slider=[&](const char* label,MarlowOption key){
        float value=prefs::get(key),f=(value-prefs::low(key))/(prefs::high(key)-prefs::low(key));
        Input in(Cmd::option,key);
        quad({x,y,rw,80},0x2a2a2eff,14);
        text(x+15,y+22,label,16,paper,body,0);
        text(x+rw-16,y+22,to_string(int(std::round(value*100)))+"%",14,muted,body,1);
        float a=x+24,length=rw-48;
        quad({a,y+53,length,5},0x57575cff,2.5f);
        quad({a,y+53,length*f,5},amber,2.5f);
        quad({a+length*f-13,y+42,26,26},white,13);
        hit({x,y+30,rw,50},in);y+=88;
    };
    if(page==4){
        auto key=MarlowOption(st.picker);
        int last=int(prefs::high(key));
        auto names=key==PrefPicture?modes:key==PrefSteering?steering:units;
        for(int i=0;i<=last;i++){
            Input select(Cmd::option,key);
            select.position=float(i)/last;
            row(names[i],select,i==0,i==last);
            if(i==int(prefs::get(key)))symbol(Icon::check,x+rw-27,y-26,20,amber);
        }
        if(key==PrefPicture)note("Automatic lowers the picture a little when the phone warms up. Coolest runs at 30 frames a second.");
        if(key==PrefSteering && prefs::tilt)note("Hold the phone the way you like as you get in. That is straight ahead.");
    }else if(st.credits){
        if(menu.credits.empty()){
            auto data=readAsset("Voicemail-Credits.txt");
            menu.credits.assign(data.begin(),data.end());
        }
        auto words=wrap(menu.credits,rw-30,15);
        for(auto& word:words){text(x+14,y+11,word,min(15.f,(rw-30)*15/max(1.f,width(word,15))),paper,body,0);y+=21;}
    }else if(st.settings){
        header("Looking and walking");
        slider("Look speed",PrefLook);
        row("Turn up and down the other way",{Cmd::option,PrefInvert},true,false);
        row("Steady camera",{Cmd::option,PrefSteady},false,false);
        row("Open doors with a tap only",{Cmd::option,PrefTapDoors},false,false);
        row("Sprint button in stories",{Cmd::option,PrefSprint},false,true);
        y+=22;header("Driving");
        row("Steering",{Cmd::picker,PrefSteering},true,true,steering[int(prefs::get(PrefSteering))],true);
        y+=8;slider("Steering speed",PrefFeel);
        if(prefs::get(PrefSteering)==2)note("Hold the phone the way you like as you get in. That is straight ahead.");
        y+=14;header("Map");
        row("Keep north at the top",{Cmd::option,PrefNorth},true,false);
        row("Distances",{Cmd::picker,PrefMiles},false,true,prefs::on(PrefMiles)?"Miles":"Kilometres",true);
        y+=22;header("Sound and touch");
        row("Sound",{Cmd::option,PrefSound},true,false);
#if defined(__APPLE__) && TARGET_OS_IOS
        row("Captions for sounds",{Cmd::option,PrefCaptions},false,false);
        row("Vibration",{Cmd::option,PrefHaptics},false,true);
#else
        row("Captions for sounds",{Cmd::option,PrefCaptions},false,true);
#endif
        y+=22;header("Picture");
        slider("Brightness",PrefBrightness);
        row("Picture",{Cmd::picker,PrefPicture},true,false,modes[int(prefs::get(PrefPicture))],true);
        row("Show measurements",{Cmd::option,PrefStats},false,false);
#if defined(__APPLE__) && TARGET_OS_IOS
        row("Share Metal log",Cmd::log,false,true);
        note(prefs::hot?"Cooling down. Picture quality is temporarily reduced.":"Automatic lowers the picture a little when the phone warms up. Coolest runs at 30 frames a second.");
#else
        row("Save frame log",Cmd::log,false,true);
        note("Coolest runs at 30 frames a second. The log keeps up to 30 minutes of measurements.");
#endif
        if(!st.notice.empty())note(st.notice);
        y+=10;row("Credits",Cmd::credits,true,true,"",true);
        note("Built with Fish Audio");
        if(st.mode==Mode::story){
            y+=10;row("Reload checkpoint",Cmd::reset,true,true);
        }
    }else{
        if(st.mode==Mode::story){
            header("Now");
            auto words=wrap(s.what(),rw-30,16);
            float size=max(58.f,words.size()*21.12f+26);
            quad({x,y,rw,size},0x2a2a2eff,14);
            lines(x+15,y+size/2,words,16,paper,0);
            y+=size;
        }else if(!info.indoors){
            row("Map",Cmd::map,true,!info.driving,"",true);
            if(info.driving)row("Put the car back on the road",Cmd::reset,false,true);
            note(to_string(info.found)+" of "+to_string(info.places)+" places found. You can go straight back to any of them from the map.");
        }
        y+=20;
        row("Settings",Cmd::settings,true,false,"",true);
        row("Back to the title",Cmd::home,false,true);
        if(st.mode==Mode::story)note(st.failed?"Couldn’t save progress.":"Your place is saved as you go.");
        else note("Your place in the city is saved as you go.");
    }
    float viewport=clipBottom-clipTop;
    menu.limit=max(0.f,y+menu.offset+12-clipBottom);
    if(menu.limit>0){
        float size=max(30.f,viewport*viewport/(viewport+menu.limit));
        quad({ox+w-7,clipTop+(viewport-size)*menu.offset/menu.limit,3,size},0xffffff46,1.5f);
    }
    clipTop=0;clipBottom=H;
}
