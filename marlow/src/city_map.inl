// The round map, the words beside it, the big map with its places: ports of
// MiniMap, CityMap and the words of CityHud. Included by hud.cpp.

// The signs lie on the sheet in the order of CityPlace.Kind.
int signOf(const Plan::Place& p){return std::clamp(p.kind,0,16);}
struct Standing {P at;float yaw;};
Standing standing(const Drive& d){
    return d.driving?Standing{{d.car.x,d.car.y},d.car.yaw}:Standing{{d.camera.x,d.camera.y},d.camera.yaw};
}
// Our own arrow, pin and bead: the dark edge, then the light body.
void arrow(P a,float turn,float side){
    draw(arrowEdge,a.x,a.y,side,night,turn);
    draw(arrowBody,a.x,a.y,side,white,turn);
}
void pin(P a,float high){                // its point is on a
    const float y=a.y-high*.46f;
    draw(pinBody,a.x,y,high,amber);
    draw(pinEdge,a.x,y,high,night);
}

// MARK: the round map

float span=90;
void roundMap(const Drive& d,const Roads& roads){
    const auto me=standing(d);
    const float speed=d.driving?std::abs(d.car.speed):0,R=radius;
    // Further ahead the faster you go. A standing car sees 90 metres, a fast one 190.
    ease(span,90+100*smoothstep(3,20,speed),1.4f,1.4f);
    const bool fixed=prefs::on(PrefNorth);
    const float k=2*R/span,turn=fixed?0:-me.yaw,s=std::sin(turn),c=std::cos(turn);
    // Turning with you, you stand below the middle: what matters is in front.
    const P mid{miniX,miniY+(fixed?0:R*(.16f+.2f*smoothstep(3,18,speed)))};
    auto place=[&](P a){
        const float x=(a.x-me.at.x)*k,y=(me.at.y-a.y)*k;
        return P{mid.x+x*c-y*s,mid.y+x*s+y*c};
    };
    auto reach=[&](P a){return std::hypot(a.x-miniX,a.y-miniY);};

    draw(glow,miniX,miniY+2,2*R*1.62f,ink(0,.8f));
    disk(miniX,miniY,R,sea);
    withinCircle(miniX,miniY,R-.5f);
    auto chart=[&](float dx,float dy){
        const float x=(miniX+dx-mid.x)/k,y=(miniY+dy-mid.y)/k;
        const float east=me.at.x+x*c+y*s,north=me.at.y+x*s-y*c;
        return Vertex{miniX+dx,miniY+dy,4+(east+352)/704,(440-north)/520,0xffffffff};
    };
    quad(chart(-R,-R),chart(R,-R),chart(R,R),chart(-R,R));

    // The way, from where you are on it.
    const auto& way=roads.guide.route;
    if(roads.navigating){
        std::vector<P> line;
        for(size_t i=0;i<way.points.size();i++){
            if(way.along[i]<roads.guide.done)continue;
            if(line.empty() && i){
                const float l=way.along[i]-way.along[i-1],t=l>0?(roads.guide.done-way.along[i-1])/l:1;
                const auto a=way.points[i-1],b=way.points[i];
                line.push_back(place({a.x+(b.x-a.x)*t,a.y+(b.y-a.y)*t}));
            }
            line.push_back(place({way.points[i].x,way.points[i].y}));
        }
        path(line,7,faded(sea,.9f));
        path(line,4,amber);
    }

    const auto& goal=roads.guide.goal;
    P far{-999,-999},car{-999,-999},point{};
    bool out=false;
    float bearing=0;
    if(roads.navigating){
        point=place({goal.at.x,goal.at.y});
        const float l=reach(point);
        out=l>R-9;
        if(out){
            // At the rim, on the line from you to it.
            far={miniX+(point.x-miniX)/l*(R-1),miniY+(point.y-miniY)/l*(R-1)};
            bearing=std::atan2(point.y-miniY,point.x-miniX)+pi/2;
        }
    }
    float carShows=0;
    if(!d.driving){
        // At the rim when it is farther off than the map shows, so there is always a way back to it.
        const P a=place({d.car.x,d.car.y});
        const float l=reach(a);
        car=l>R-4?P{miniX+(a.x-miniX)/l*(R-4),miniY+(a.y-miniY)/l*(R-4)}:a;
        carShows=std::clamp((std::hypot(a.x-mid.x,a.y-mid.y)-7)/6,0.f,1.f);
    }
    auto close=[](P a,P b){return std::hypot(a.x-b.x,a.y-b.y)<17;};
    const auto& spots=roads.spots();
    for(size_t i=0;i<spots.size();i++)if(spots[i].landmark && !(roads.navigating && goal.place==int(i))){
        const P a=place({spots[i].at.x,spots[i].at.y});
        if(reach(a)>R+9 || close(a,far) || (!d.driving && close(a,car)))continue;
        const float alpha=std::clamp((std::hypot(a.x-mid.x,a.y-mid.y)-13)/8,0.f,1.f);
        if(alpha<=0)continue;
        disk(a.x,a.y,8.5f,faded(cream,.55f*alpha));
        disk(a.x,a.y,7.8f,faded(dark,alpha));
        draw(signOf(spots[i]),a.x,a.y,17*.62f,faded(cream,alpha));
    }
    arrow(mid,fixed?me.yaw:0,20);
    edges.clear();
    ring(miniX,miniY,R-.5f,1,faded(cream,.42f));
    const P north{miniX+s*(R-1),miniY-c*(R-1)};
    if(!(out && close(far,north)) && !(!d.driving && close(car,north))){
        disk(north.x,north.y,7.5f,faded(dark,.95f));
        words(north.x-measure("N",9.5f)/2,north.y+3.4f,"N",9.5f,cream,strong);
    }
    if(carShows>0){
        disk(car.x,car.y,10,faded(night,carShows));
        disk(car.x,car.y,8.5f,faded(cream,carShows));
        draw(carDark,car.x,car.y-.4f,14,faded(night,carShows));
    }
    if(roads.navigating){
        if(out){draw(pipBody,far.x,far.y,24,amber,bearing);draw(pipEdge,far.x,far.y,24,night,bearing);}
        else pin(point,23);
    }
}

// MARK: the words beside it

struct Beside {
    std::string road,hint;
    int side=0;
    bool about=false;
    float sinceRoad=9,roadShows=0,hintShows=0;
} beside;
void besideMap(const Drive& d,const Roads& roads,const MarlowState& state){
    const bool wide=width>height;
    const float x=miniX+radius+14,y=miniY-radius;
    draw(glow,miniX,miniY,900,ink(0,.30f));
    if(roads.street!=beside.road){beside.road=roads.street;if(!beside.road.empty())beside.sinceRoad=0;}
    beside.sinceRoad+=tickTime;
    ease(beside.roadShows,(beside.sinceRoad<3.6f || settled) && !beside.road.empty()?1.f:0.f,9,3);
    if(beside.roadShows>0)words(x,y+(wide?2:6)+25,beside.road,25,faded(cream,beside.roadShows),serif,.95f);
    // The old words fade with the ones they were; new ones replace them at once.
    const auto& g=roads.guide;
    if(!g.hint.empty()){beside.hint=g.hint;beside.side=g.side;beside.about=g.about;}
    ease(beside.hintShows,g.hint.empty() || !roads.navigating?0.f:1.f,9,3);
    if(beside.hintShows>0){
        const float cy=y+(wide?48:52),room=wordsEnd()-x;
        const float size=std::min(15.f,15*(room-23)/std::max(1.f,measure(beside.hint,15,strong)));
        const int n=beside.side<0?turnLeft:beside.side==1?turnRight:beside.about?turnRound:beside.side==2?ahead:there;
        draw(glow,x+8,cy,30,ink(0,.7f*beside.hintShows));
        draw(n,x+8,cy,17,faded(amber,beside.hintShows));
        words(x+23,cy+5.3f,beside.hint,size,faded(cream,beside.hintShows),strong,.95f);
    }
    if(d.driving){
        const bool miles=prefs::on(PrefMiles);
        const std::string n=std::to_string(int(std::round(state.speedKmh*(miles?.621371f:1.f)))),unit=miles?"mph":"km/h";
        const float digit=measure("0",24,strong),w=digit*n.size(),u=measure(unit,12,strong),bottom=y+2*radius-(wide?0:2);
        round(x-8,bottom-31,w+4+u+16,33,10,ink(0,.38f));
        words(x,bottom-6.5f,n,24,cream,strong,.9f,true);
        words(x+w+4,bottom-6.5f,unit,12,faded(cream,.8f),strong,.9f);
    }
}

// The car radio: what it is on for a moment, then what is being said.
int tuned=0;
float sinceTuned=9;
void radioWords(const Drive& d,const MarlowState& state,float right,float y,bool up){
    if(!d.driving || state.story){sinceTuned=9;tuned=state.station;return;}
    if(state.station!=tuned){tuned=state.station;sinceTuned=0;}
    sinceTuned+=tickTime;
    auto say=[&](const std::string& t,float size,Font font,float at){words(right-measure(t,size,font),at,t,size,cream,font,.9f);};
    const std::string record=state.record?state.record:"",line=state.radioWords?state.radioWords:"";
    if(sinceTuned<4){
        if(up && state.station && !record.empty())y-=18;
        say(state.station==1?"Slack Water":state.station==2?"After Hours":"Radio off",16,strong,y+14);
        if(state.station && !record.empty())say(record,13,plain,y+32);
    }else if(state.station && !line.empty()){
        const auto lines=wrap(line,250,13,plain);
        if(up)y-=16*(lines.size()-1);
        for(size_t i=0;i<lines.size();i++)say(lines[i],13,plain,y+13+16*i);
    }
}

// The name of a place that was just reached for the first time.
float titleShows=0;
int titled=-1;
void foundTitle(const Roads& roads){
    if(roads.found>=0)titled=roads.found;
    ease(titleShows,roads.found>=0?1.f:0.f,6,6);
    if(titleShows<=0 || titled<0 || titled>=int(roads.spots().size()))return;
    const auto& p=roads.spots()[size_t(titled)];
    const bool wide=width>std::min(800.f,height*1.7f);
    float y=miniY-radius+(wide?18:small?105:130);
    const float middle=width/2,room=std::min(420.f,width-48);
    // Not across the line about the next corner.
    const float half=std::max(measure(p.name,38,serif),std::min(room,measure(p.line,16,plain)))/2;
    if(wide && beside.hintShows>0 && miniX+radius+47+measure(beside.hint,15,strong)>middle-half)y=miniY+radius+8;
    for(auto& l:wrap(p.name,room,38,serif)){
        words(middle-measure(l,38,serif)/2,y+36,l,38,faded(cream,titleShows),serif,1);
        y+=44;
    }
    y+=8;
    for(auto& l:wrap(p.line,room,16,plain)){
        words(middle-measure(l,16,plain)/2,y+15,l,16,faded(cream,.85f*titleShows),plain,1);
        y+=21;
    }
}

// MARK: the big map

// The whole sheet on its table: two points a metre at zoom 1. Drag it, pinch
// it, tap a place. Beside or under it the list of places, or one of them.
struct Table {
    static constexpr float W=1520,H=1224;
    struct Contact {uintptr_t id;P p,start;bool panel;};
    std::vector<Contact> contacts;
    struct Button {float x,y,w,h;int what,place;};
    enum {row,back,guide,stop,go,shut,spot};
    std::vector<Button> buttons;
    bool open=false,dragged=false;
    int shown=-1,looked=-1;
    places::Way way;
    P me{};
    float yaw=0,zoom=1;
    P at{};                               // the point of the sheet in the middle of the window
    struct Glide {P at;float zoom=1,left=0;} from,to;
    float scroll=0,limit=0,speed=0,cardShows=1,sinceTap=9;
    P moved{},pan{};                      // how far the finger went since the last frame, and how fast the sheet goes on without it
    float grown=1;                        // how much of a new way is drawn
    int downWhat=-1,downPlace=0;          // what is under the finger, and how far it is down
    float down=0;
    float listed=0;                       // how far down the list was
    P lastTap{};
    float mw=0,mh=0,px=0,py=0,pw=0,ph=0;  // the window for the map, and the panel
    const std::vector<Plan::Place>* spots=nullptr;

    void layout(){
        const float w=mw,h=mh;
        if(width>height){pw=std::min(std::max(300.f,width*.38f),380.f);ph=height;px=width-pw;py=0;mw=px;mh=height;}
        else {pw=width;ph=height*(shown<0?.46f:.36f);px=0;py=height-ph;mw=width;mh=py;}
        if(open && (w!=mw || h!=mh) && shown>=0)frame(false);
        hold();
    }
    float least() const {return std::min(mw/W,mh/H);}
    void hold(){
        zoom=std::clamp(zoom,least(),2.f);
        const float x=mw/2/zoom,y=mh/2/zoom;
        at.x=x*2>=W?W/2:std::clamp(at.x,x,W-x);
        at.y=y*2>=H?H/2:std::clamp(at.y,y,H-y);
    }
    static P paper(P p){return {(p.x+380)*2,(462-p.y)*2};}
    P screen(P p) const {p=paper(p);return {mw/2+(p.x-at.x)*zoom,mh/2+(p.y-at.y)*zoom};}
    void glide(P p,float z,bool slow){
        to.at=p;to.zoom=z;to.left=0;
        if(slow && !settled && !calm){from.at=at;from.zoom=zoom;to.left=.45f;}
        else {at=p;zoom=z;hold();}
    }
    // You, the place and the whole way between, with some air.
    void frame(bool slow){
        if(shown<0 || !spots)return;
        P lo=paper(me),hi=lo;
        auto add=[&](P p){p=paper(p);lo={std::min(lo.x,p.x),std::min(lo.y,p.y)};hi={std::max(hi.x,p.x),std::max(hi.y,p.y)};};
        add({(*spots)[size_t(shown)].at.x,(*spots)[size_t(shown)].at.y});
        for(auto q:way.points)add({q.x,q.y});
        const float z=std::min(1.15f,std::max(least(),std::min((mw-110)/std::max(1.f,hi.x-lo.x),(mh-150)/std::max(1.f,hi.y-lo.y))));
        glide({(lo.x+hi.x)/2,(lo.y+hi.y)/2-14/z},z,slow);
    }
    void begin(const Roads& roads){
        spots=&roads.spots();
        open=true;scroll=speed=listed=down=0;moved=pan={};to.left=0;sinceTap=9;cardShows=1;
        shown=roads.navigating?roads.guide.goal.place:-1;
        find(roads);
        layout();
        zoom=std::max(least(),.82f);at=paper(me);hold();
        frame(false);
        grown=1;
    }
    void find(const Roads& roads){
        const int n=shown>=0?shown:roads.navigating?roads.guide.goal.place:-1;
        const auto old=std::move(way.points);
        way=n>=0?roads.wayTo(n,me,yaw):roads.navigating?roads.guide.route:places::Way{};
        looked=shown;
        // A new way is drawn from where you are to where it ends.
        const bool same=old.size()==way.points.size() && std::equal(old.begin(),old.end(),way.points.begin(),[](auto a,auto b){return a.x==b.x && a.y==b.y;});
        if(!same)grown=settled || calm?1:0;
    }
    void show(int n){
        if(n>=0 && shown<0)listed=scroll;
        shown=n;scroll=n<0?listed:0;speed=0;
        cardShows=settled || calm?1:0;
    }
    void move(float dt){
        if(!open)return;
        sinceTap+=dt;
        cardShows=std::min(1.f,cardShows+dt/.28f);
        if(to.left>0){
            to.left=std::max(0.f,to.left-dt);
            const float t=1-to.left/.45f,k=t*t*(3-2*t);
            zoom=from.zoom+(to.zoom-from.zoom)*k;
            at={from.at.x+(to.at.x-from.at.x)*k,from.at.y+(to.at.y-from.at.y)*k};
            hold();
        }
        grown=std::min(1.f,grown+dt/.55f);
        down+=((contacts.size()==1 && !dragged && downWhat>=0?1.f:0.f)-down)*(1-std::exp(-dt*25));
        if(!contacts.empty()){
            // How fast it goes when it is let go of. A finger that rests leaves it lying.
            const float k=dt>0?1-std::exp(-dt*25):0,f=dt>0?1/dt:0;
            pan.x+=(moved.x*f-pan.x)*k;pan.y+=(moved.y*f-pan.y)*k;
            speed=std::clamp(contacts[0].panel?-pan.y:0.f,-2500.f,2500.f);
            moved={};
        }else{
            // The list slows down like any list, the sheet a good deal sooner: .998 and .994 of it are left after each millisecond.
            if(speed!=0){
                scroll+=speed*dt;speed*=std::exp(-dt*2.002f);
                if(std::abs(speed)<4)speed=0;
            }else if(pan.x!=0 || pan.y!=0){
                at.x-=pan.x*dt/zoom;at.y-=pan.y*dt/zoom;hold();
                const float k=std::exp(-dt*6.018f);
                pan={pan.x*k,pan.y*k};
                if(std::hypot(pan.x,pan.y)<4)pan={};
            }
        }
        scroll=std::clamp(scroll,0.f,limit);
    }
    // What a finger lies on is fainter.
    float under(int what,int place) const {return what==downWhat && place==downPlace?1-.4f*down:1;}
    bool onPanel(P p) const {return p.x>=px && p.y>=py;}
    void nearer(float by,P p){            // the point under p stays under it
        to.left=0;
        const float z=std::clamp(zoom*by,least(),2.f);
        at.x+=(p.x-mw/2)*(1/zoom-1/z);at.y+=(p.y-mh/2)*(1/zoom-1/z);
        zoom=z;hold();
    }
    void wheel(float delta,P p){
        if(onPanel(p)){speed=0;scroll=std::clamp(scroll-delta*14,0.f,limit);}
        else nearer(std::exp(delta*.11f),p);
    }
    void contact(uintptr_t id,int phase,P p){
        if(!phase){
            dragged=!contacts.empty();speed=0;to.left=0;moved=pan={};
            contacts.push_back({id,p,p,onPanel(p)});
            downWhat=-1;
            if(const int b=buttonAt(p,onPanel(p));b>=0){downWhat=buttons[size_t(b)].what;downPlace=buttons[size_t(b)].place;}
            else if(!onPanel(p))if(const int n=spotAt(p);n>=0){downWhat=spot;downPlace=n;}
            return;
        }
        auto it=std::find_if(contacts.begin(),contacts.end(),[id](auto& c){return c.id==id;});
        if(it==contacts.end())return;
        if(std::hypot(p.x-it->start.x,p.y-it->start.y)>6)dragged=true;
        if(phase==1){
            const float dx=p.x-it->p.x,dy=p.y-it->p.y;
            if(it->panel){
                if(dragged){scroll=std::clamp(scroll-dy,0.f,limit);moved.y+=dy;}
            }else if(contacts.size()==2 && !contacts[it==contacts.begin()?1:0].panel){
                const P q=contacts[it==contacts.begin()?1:0].p;
                const float old=std::max(4.f,std::hypot(it->p.x-q.x,it->p.y-q.y)),now=std::max(4.f,std::hypot(p.x-q.x,p.y-q.y));
                nearer(now/old,q);
                moved=pan={};
            }else if(dragged){at.x-=dx/zoom;at.y-=dy/zoom;moved.x+=dx;moved.y+=dy;hold();}
            it->p=p;
            return;
        }
        const bool panel=it->panel;
        contacts.erase(it);
        if(phase!=2 || dragged || !contacts.empty()){
            if(phase!=2 || !contacts.empty()){speed=0;pan={};}
            else if(!panel)speed=0;
            else pan={};
            return;
        }
        speed=0;pan={};
        press(p,panel);
    }
    int buttonAt(P p,bool panel) const {
        for(size_t i=0;i<buttons.size();i++){
            const Button& b=buttons[i];
            if((b.what==shut || panel) && p.x>=b.x && p.x<b.x+b.w && p.y>=b.y && p.y<b.y+b.h)return int(i);
        }
        return -1;
    }
    int spotAt(P p) const {
        int best=-1;
        float close=26;
        if(spots)for(size_t i=0;i<spots->size();i++)if(int(i)!=shown){
            const P q=screen({(*spots)[i].at.x,(*spots)[i].at.y});
            const float l=std::hypot(q.x-p.x,q.y-p.y);
            if(l<close){close=l;best=int(i);}
        }
        return best;
    }
    void press(P p,bool panel){
        if(const int i=buttonAt(p,panel);i>=0){
            const Button b=buttons[size_t(i)];
            switch(b.what){
                case row:show(b.place);break;
                case back:show(-1);break;
                case guide:MarlowDestination((*spots)[size_t(b.place)].at.x,(*spots)[size_t(b.place)].at.y);break;
                case stop:MarlowDestination(NAN,NAN);show(-1);break;
                case go:MarlowTravel(b.place);break;
                default:MarlowInput(MarlowMap,1);
            }
            return;
        }
        if(panel || !spots)return;
        if(const int best=spotAt(p);best>=0){show(best);sinceTap=9;return;}
        if(sinceTap<.35f && std::hypot(p.x-lastTap.x,p.y-lastTap.y)<30){
            const float z=zoom>1.1f?.6f:1.4f;
            glide({at.x+(p.x-mw/2)/zoom,at.y+(p.y-mh/2)/zoom},z,true);
            sinceTap=9;
        }else {sinceTap=0;lastTap=p;}
    }
} table;

void sheetOf(const Roads& roads){
    auto& t=table;
    rect(0,0,width,height,sea);
    within(0,0,t.mw,t.mh);
    auto edge=[&](P p,float u,float v){const P q=t.screen(p);return Vertex{q.x,q.y,2+u,v,0xffffffff};};
    quad(edge({-380,462},0,0),edge({380,462},1,0),edge({380,-150},1,1),edge({-380,-150},0,1));
    std::vector<P> line;
    float left=t.way.empty()?0:t.way.length()*(1-(1-t.grown)*(1-t.grown));
    for(auto q:t.way.points){
        const P next{q.x,q.y};
        if(line.empty()){line.push_back(next);continue;}
        const P last=line.back();
        const float l=std::hypot(next.x-last.x,next.y-last.y);
        if(t.grown<1 && l>=left){line.push_back({last.x+(next.x-last.x)*left/std::max(l,.001f),last.y+(next.y-last.y)*left/std::max(l,.001f)});break;}
        left-=l;line.push_back(next);
    }
    for(auto& q:line)q=t.screen(q);
    path(line,8,faded(night,.85f));
    path(line,4.5f,amber);
    if(t.shown>=0 && !t.way.empty()){
        const auto& goal=(*t.spots)[size_t(t.shown)].at;
        const auto a=t.way.points.front(),b=t.way.points.back();
        const P ends[][2]={{t.me,{a.x,a.y}},{{b.x,b.y},{goal.x,goal.y}}};
        for(auto& e:ends)if(std::hypot(e[0].x-e[1].x,e[0].y-e[1].y)>5){
            const P p=t.screen(e[0]),q=t.screen(e[1]);
            const float l=std::hypot(p.x-q.x,p.y-q.y);
            for(float s=0;s<=l;s+=6.5f)disk(p.x+(q.x-p.x)*s/l,p.y+(q.y-p.y)*s/l,1.7f,amber);
        }
    }
    const float scale=std::min(1.f,std::max(.62f,.45f+.7f*t.zoom));
    for(size_t i=0;i<t.spots->size();i++)if(int(i)!=t.shown){
        const P q=t.screen({(*t.spots)[i].at.x,(*t.spots)[i].at.y});
        const bool been=roads.visited[i];
        const float a=1-(1-t.under(Table::spot,int(i)))*1.25f;
        draw(glow,q.x,q.y,26*scale,ink(0,.8f*a));
        disk(q.x,q.y,7.7f*scale,faded(been?night:cream,a));
        disk(q.x,q.y,5.3f*scale,faded(been?cream:night,a));
    }
    const P me=t.screen(t.me);
    disk(me.x,me.y,23,faded(cream,.16f));
    arrow(me,t.yaw,30);
    if(t.shown>=0){const auto& g=(*t.spots)[size_t(t.shown)].at;pin(t.screen({g.x,g.y}),38);}
    edges.clear();
}
void listOf(const Roads& roads,float top,float edge,bool miles){
    auto& t=table;
    const float x=t.px+20,right=t.px+t.pw-edge;
    float y=top+6-t.scroll;
    const int goal=roads.navigating?roads.guide.goal.place:-1;
    for(size_t i=0;i<t.spots->size();i++){
        const auto& p=(*t.spots)[i];
        const bool to=goal==int(i);
        const float far=std::hypot(p.at.x-t.me.x,p.at.y-t.me.y);
        const std::string off=far<22?"here":places::distance(far,miles);
        const float ow=measure(off,13,plain),room=right-ow-14-(x+48);
        const auto lines=wrap(p.line,room,13,plain);
        const float tall=29+lines.size()*15.6f,h=std::max(58.f,18+tall);
        if(y+h>t.py && y<t.py+t.ph){
            const float mid=y+h/2,shows=t.cardShows*t.under(Table::row,int(i));
            draw(signOf(p),x+17,mid,24,faded(to?amber:cream,(roads.visited[i] || to?1:.62f)*shows));
            float ty=mid-tall/2;
            words(x+48,ty+21.5f,p.name,22,faded(to?amber:cream,shows),serif);
            ty+=29;
            for(auto& l:lines){words(x+48,ty+12.3f,l,13,faded(soft,shows));ty+=15.6f;}
            words(right-ow,mid+4.6f,off,13,faded(soft,shows));
            t.buttons.push_back({t.px,y,t.pw,h,Table::row,int(i)});
            if(i+1<t.spots->size())rect(t.px+68,y+h,t.pw-68,1,faded(rule,.7f*t.cardShows));
        }
        y+=h+1;
    }
    t.limit=std::max(0.f,y+t.scroll+6-t.py-t.ph+(width>height?0:20));
}
void cardOf(const Roads& roads,float top,float edge,bool miles,bool canGo){
    auto& t=table;
    const auto& p=(*t.spots)[size_t(t.shown)];
    const float x=t.px+20,w=std::min(560.f,t.pw)-20-edge,a=t.cardShows;
    float y=top+2-t.scroll;
    const float home=a*t.under(Table::back,0);
    draw(back,x+4.5f,y+22,15,faded(amber,home));
    words(x+17,y+28,"Places",17,faded(amber,home));
    t.buttons.push_back({x-10,y,110,44,Table::back,0});
    y+=44;
    const auto name=wrap(p.name,w-40,33,serif);
    for(size_t i=0;i<name.size();i++){
        words(x,y+32,name[i],33,faded(cream,a),serif);
        if(!i)draw(signOf(p),x+w-14,y+21,28,faded(cream,.85f*a));
        y+=i+1<name.size()?38:43;
    }
    y+=2;
    for(auto& l:wrap(p.line,w,17,plain)){words(x,y+16.5f,l,17,faded(cream,.85f*a));y+=22;}
    y+=8;
    const bool here=std::hypot(p.at.x-t.me.x,p.at.y-t.me.y)<22;
    const std::string far=here?"You are here.":t.way.empty()?"No road goes there.":
        places::distance(t.way.length(),miles)+", "+places::byCar(t.way.seconds);
    for(auto& l:wrap(far,w,15,plain)){words(x,y+14.5f,l,15,faded(soft,a));y+=18;}
    if(!here){
        y+=16;
        const bool to=roads.navigating && roads.guide.goal.place==t.shown,been=canGo && roads.visited[size_t(t.shown)];
        struct Big {const char* words;bool bright;int what;};
        std::vector<Big> all{to?Big{"Stop guiding me",false,Table::stop}:Big{"Show me the way",true,Table::guide}};
        if(been)all.push_back({"Go there now",false,Table::go});
        // Side by side where both fit on one line, one under the other where they don't.
        const float each=(w-10*(all.size()-1))/all.size();
        bool fits=true;
        for(auto& b:all)fits&=measure(b.words,17,strong)+20<=each;
        float bx=x;
        for(auto& b:all){
            const float bw=fits?each:w,shows=a*t.under(b.what,t.shown);
            round(bx,y,bw,52,14,faded(b.bright?cream:raised,shows));
            words(bx+bw/2-measure(b.words,17,strong)/2,y+32,b.words,17,faded(b.bright?night:cream,shows),strong);
            t.buttons.push_back({bx,y,bw,52,b.what,t.shown});
            if(fits)bx+=bw+10;else y+=62;
        }
        if(fits)y+=62;
    }
    t.limit=std::max(0.f,y+t.scroll+4-t.py-t.ph);
}
void bigMap(const Drive& d,const Roads& roads,const MarlowState& state){
    auto& t=table;
    const auto me=standing(d);
    t.me=me.at;t.yaw=me.yaw;
    if(!t.open)t.begin(roads);
    if(t.looked!=t.shown){t.find(roads);t.layout();t.frame(true);}
    t.layout();
    t.buttons.clear();
    sheetOf(roads);
    const bool wide=width>height;
    const float edge=20+(small && wide?28:0),top=t.py+(wide?(small?16:14):0);
    rect(t.px,t.py,t.pw,t.ph,night);
    if(wide)rect(t.px,0,1,height,rule);else rect(0,t.py,width,1,rule);
    within(t.px,t.py+(wide?0:1),t.pw,t.ph);
    if(t.shown<0)listOf(roads,top,edge,prefs::on(PrefMiles));
    else cardOf(roads,top,edge,prefs::on(PrefMiles),!state.story);
    edges.clear();
    // Fold the map away.
    const float x=wide?(small?miniX-radius+25:43):width-43,y=wide?41:miniY-radius+30;
    const float shows=t.under(Table::shut,0);
    disk(x,y,25,ink(0,.5f*shows));
    draw(close,x,y,17,faded(cream,.92f*shows));
    t.buttons.push_back({x-28,y-28,56,56,Table::shut,0});
}

void hint(float x,float y,const std::string& label,float size,Color color=cream){
    const float w=measure(label,size)+36,r=small?21.f:size+7;
    capsule(x,y,w+2,r+1,rgba(MARLOW_EDGE));
    capsule(x,y,w,r,rgba(MARLOW_SURFACE));
    text(x,y,label,size,color,true);
}
