// The phones of the story as things in the world, after Swift's HeldScreen and
// Handset: glass and metal in somebody's hand or in the clamp on the dash, with a
// live page on it. tools/cook_phone.py packs them as phones/make.py modelled them.
// Axes: x right, y up the phone, z out of the glass. Metres.
// How Jules's glass broke: one blow near the upper right corner. Red: the
// cracks. Green, blue: which way each splinter leans.
std::vector<std::uint8_t> splinters(int& w,int& h,int& levels){
    w=640;h=1390;
    struct P { float x,y; };
    std::vector<float> red(size_t(w)*h);
    std::vector<std::uint8_t> px(size_t(w)*h*4);
    for(size_t i=0;i<red.size();i++){px[i*4+1]=px[i*4+2]=128;px[i*4+3]=255;}
    std::uint64_t seed=91;
    auto rnd=[&]{seed=seed*6364136223846793005ull+1442695040888963407ull;return float(double(seed>>40)/double(1<<24));};
    const P hit{548,1236}; // from the lower left
    constexpr int n=13;
    std::vector<std::vector<P>> rays;
    for(int k=0;k<n;k++){
        float a=float(k)/n*2*pi+(rnd()-.5f)*.3f,gone=0;
        P p=hit;
        std::vector<P> line{hit};
        float longs=k%3==1?1250.f:170+330*rnd();
        while(gone<longs){
            float s=24+30*rnd();
            a+=(rnd()-.5f)*.26f;p.x+=std::cos(a)*s;p.y+=std::sin(a)*s;gone+=s;line.push_back(p);
        }
        rays.push_back(line);
    }
    // splinters between two rays catch the light differently
    for(int k=0;k<n;k++){
        const auto& a=rays[k];const auto& b=rays[(k+1)%n];
        size_t m=std::min<size_t>(6,std::min(a.size(),b.size()));
        for(size_t j=0;j+1<m;j++){
            auto lean=[&]{return std::uint8_t(255*sat(.5f+(rnd()-.5f)*.7f));};
            std::uint8_t g=lean(),u=lean();
            const P q[]={a[j],a[j+1],b[j+1],b[j]};
            float x0=1e9f,x1=-1e9f,y0=1e9f,y1=-1e9f;
            for(auto& e:q){x0=std::min(x0,e.x);x1=std::max(x1,e.x);y0=std::min(y0,e.y);y1=std::max(y1,e.y);}
            for(int y=std::max(0,int(y0));y<=std::min(h-1,int(y1));y++)for(int x=std::max(0,int(x0));x<=std::min(w-1,int(x1));x++){
                bool in=false;
                for(int i=0,o=3;i<4;o=i++)
                    if((q[i].y>y+.5f)!=(q[o].y>y+.5f) && x+.5f<(q[o].x-q[i].x)*(y+.5f-q[i].y)/(q[o].y-q[i].y)+q[i].x)in=!in;
                if(in){auto* c=&px[(size_t(h-1-y)*w+x)*4];c[1]=g;c[2]=u;}
            }
        }
    }
    auto draw=[&](const std::vector<P>& l,float w0,float v){
        for(size_t j=1;j<l.size();j++){
            float f=1-float(j)/l.size(),r=(.8f+w0*f)*.5f,ink=v*(.45f+.55f*f);
            P a=l[j-1],b=l[j];
            float dx=b.x-a.x,dy=b.y-a.y,len=std::max(1e-4f,dx*dx+dy*dy);
            for(int y=std::max(0,int(std::min(a.y,b.y)-r-1));y<=std::min(h-1,int(std::max(a.y,b.y)+r+1));y++)
                for(int x=std::max(0,int(std::min(a.x,b.x)-r-1));x<=std::min(w-1,int(std::max(a.x,b.x)+r+1));x++){
                    float t=sat(((x+.5f-a.x)*dx+(y+.5f-a.y)*dy)/len);
                    float d=std::hypot(x+.5f-a.x-dx*t,y+.5f-a.y-dy*t);
                    red[size_t(h-1-y)*w+x]+=ink*sat(r+.5f-d);
                }
        }
    };
    for(const auto& r:rays){
        draw(r,2,.9f);
        if(rnd()>.45f && r.size()>5){
            std::vector<P> b{r[4]};
            float a=std::atan2(r[5].y-r[4].y,r[5].x-r[4].x);
            a+=rnd()>.5f?.6f:-.6f;
            for(int i=0;i<7;i++){a+=(rnd()-.5f)*.3f;b.push_back({b.back().x+std::cos(a)*30,b.back().y+std::sin(a)*30});}
            draw(b,.8f,.6f);
        }
    }
    for(size_t j:{1,2,4})for(int k=0;k<n;k++)if(rnd()>.22f){
        const auto& a=rays[k];const auto& b=rays[(k+1)%n];
        if(a.size()>j && b.size()>j)draw({a[j],b[j]},.9f,.7f);
    }
    for(int i=0;i<46;i++){
        float a=rnd()*2*pi,r=26*rnd();r*=rnd();
        P c{hit.x+std::cos(a)*r,hit.y+std::sin(a)*r};
        float s=1.5f+3*rnd();rnd();
        draw({c,{c.x+.1f,c.y}},s-.8f,.9f);
    }
    for(size_t i=0;i<red.size();i++)px[i*4]=std::uint8_t(255*sat(red[i]));
    levels=1;
    size_t at=0;
    for(int x=w,y=h;x>1 || y>1;levels++){
        int nx=std::max(1,x/2),ny=std::max(1,y/2);
        size_t to=px.size();
        px.resize(to+size_t(nx)*ny*4);
        for(int j=0;j<ny;j++)for(int i=0;i<nx;i++)for(int k=0;k<4;k++){
            int i2=std::min(x-1,i*2+1),j2=std::min(y-1,j*2+1);
            auto c=[&](int a,int b){return int(px[at+(size_t(b)*x+a)*4+k]);};
            px[to+(size_t(j)*nx+i)*4+k]=std::uint8_t((c(i*2,j*2)+c(i2,j*2)+c(i*2,j2)+c(i2,j2))/4);
        }
        at=to;x=nx;y=ny;
    }
    return px;
}

struct Phones {
    static constexpr float halfX=.03215f,halfY=.0698f,deep=.00415f;
    static Frame dash(){Frame m=rz(pi+.36f)*rx(pi/2-.26f);m.p={.150f,-.420f,1.060f};return m;}
    struct Mesh { sg_buffer v{},i{}; int n=0; } mesh[3]; // Jules's, Maya's, the clamp
    sg_shader shader{};
    sg_pipeline pipe{};
    sg_sampler sampler{};
    sg_image crack{};
    sg_view cracks{};

    Phone place=Phone::away;
    bool maya=false,room=false,wide=false,parked=false,up=false,shown=false,close=false,clamp=false,aimed=false,correcting=false;
    bool wheel=false,rolling=false;
    float at[4]{},carry=0,wet=0,shake=0,clock=0,focus=0,bright=0,mean[3]{.3f,.35f,.45f},spare[3]{};
    int rings=0;
    Vec trims[16];
    Frame item,rest,eye; // in the world
    float across=1,upward=1;
    bool cabin=false;
    sg_view page{},deskPage{};
    Frame desk;
    bool lies=false;                    // her phone, where she left it
    struct Fine { int post; float shape,step; };
    std::vector<Fine> fine;             // how fine the page was found to be needed, place by place
    int spot=-1;
    float spotShape=0,plenty=0;
    Held out;

    void load(sg_pixel_format hdr,int samples){
        if(pipe.id)return;
        Reader f{readAsset("phone.bin")};
        check(!std::memcmp(f.take(4),"JPH1",4),"Run tools/cook_phone.py");
        for(auto& m:mesh){
            const U32 n=f.get<U32>(),count=f.get<U32>();
            check(n && n<200000 && count && count<1000000 && count%3==0);
            struct Vert { Vec p,n; float u,v,kind,sky; }; // u, v: the page, or how worn and how gripped
            static_assert(sizeof(Vert)==40);
            std::vector<Vert> v;f.read(v,n);
            std::vector<U32> ids;f.read(ids,count);
            for(auto i:ids)check(i<n);
            sg_buffer_desc b{};b.data={v.data(),v.size()*sizeof(Vert)};m.v=sg_make_buffer(b);
            b={};b.usage.index_buffer=true;b.data={ids.data(),ids.size()*4};m.i=sg_make_buffer(b);
            m.n=int(count);
            check(sg_query_buffer_state(m.v)==SG_RESOURCESTATE_VALID && sg_query_buffer_state(m.i)==SG_RESOURCESTATE_VALID,"Phone allocation failed");
        }
        f.end();
        sg_image_desc d{};
        auto px=splinters(d.width,d.height,d.num_mipmaps);
        d.pixel_format=SG_PIXELFORMAT_RGBA8;d.data={px.data(),px.size()};d.label="cracked glass";
        crack=sg_make_image(d);
        sg_view_desc v{};v.texture.image=crack;cracks=sg_make_view(v);
        check(sg_query_view_state(cracks)==SG_RESOURCESTATE_VALID,"Cracked glass");
        sg_sampler_desc q{};
        q.min_filter=q.mag_filter=q.mipmap_filter=SG_FILTER_LINEAR;q.max_anisotropy=4;
        q.wrap_u=q.wrap_v=SG_WRAP_CLAMP_TO_EDGE;
        sampler=sg_make_sampler(q);
        sg_pipeline_desc p{};
        p.shader=shader=sg_make_shader(phone_thing_shader_desc(sg_query_backend()));
        p.colors[0].pixel_format=hdr;p.sample_count=samples;
        p.depth.pixel_format=SG_PIXELFORMAT_DEPTH;p.depth.compare=SG_COMPAREFUNC_LESS_EQUAL;p.depth.write_enabled=true;
        p.index_type=SG_INDEXTYPE_UINT32;
        p.layout.attrs[0].format=SG_VERTEXFORMAT_FLOAT3;p.layout.attrs[1].format=SG_VERTEXFORMAT_FLOAT3;
        p.layout.attrs[2].format=SG_VERTEXFORMAT_FLOAT4;
        pipe=sg_make_pipeline(p);
        check(sg_query_pipeline_state(pipe)==SG_RESOURCESTATE_VALID,"Phone pipeline failed");
    }
    void release(){
        if(!pipe.id)return;
        for(auto& m:mesh){sg_destroy_buffer(m.v);sg_destroy_buffer(m.i);}
        sg_destroy_pipeline(pipe);sg_destroy_shader(shader);sg_destroy_sampler(sampler);
        sg_destroy_view(cracks);sg_destroy_image(crack);
    }
    handset::Seat seat(const Pose& p) const {
        if(p.seat.longs>0)return p.seat;
        return handset::seat(p.box,p.edge,place==Phone::corner,wide,wheel,rolling);
    }
    int post() const {return (place==Phone::corner?4:0)+(wide?2:0)+(wheel?1:0)+(wheel && rolling?8:0);}
    // How fine the page has to be: a little finer than the dots of the picture it
    // covers. Found once the phone is at rest, and kept for that place.
    float dots(const Pose& p,bool far,bool rests,float dt){
        const bool tall=p.box[0]<p.box[1];
        const float most=tall?4.4f:wide?4.6f:3.8f,shape=p.box[0]/p.box[1];
        const int now=(far?16:0)+post();
        if(now!=spot || shape!=spotShape){spot=now;spotShape=shape;plenty=0;}
        Fine* known=nullptr;
        for(auto& f:fine)if(f.post==now && std::abs(f.shape-shape)<.01f)known=&f;
        if(!rests || !out.seen){plenty=0;return std::min(most,known?known->step:far?1.9f:most);}
        float longs=0;
        for(int i=0;i<4;i++){
            const float *a=out.quad[i],*b=out.quad[(i+1)%4];
            longs=std::max(longs,std::hypot((a[0]-b[0])*p.box[0],(a[1]-b[1])*p.box[1])*p.dots);
        }
        const float need=longs/handset::pageH*1.12f;
        float step=most;
        for(float q:{1.f,1.4f,1.9f,2.5f,3.1f})if(q>=need){step=q;break;}
        const float have=std::min(most,known?known->step:most);
        if(step==have)plenty=0;
        else if((plenty+=dt)>.4f){
            plenty=0;
            if(known)known->step=step;
            else{if(fine.size()>40)fine.clear();fine.push_back({now,shape,step});}
            return std::min(most,step);
        }
        return have;
    }
    // How the hand has to be shown for that: turned to the right, turned up,
    // nearer (0...1 of the reading place), and nearer still by going to it (metres).
    void aim(const Pose& p,float across,float upward,float* g) const {
        auto s=seat(p);
        Vec more=trims[post()];
        const float zoom=1+more.z;
        float x=(s.x/p.box[0]-.5f)*2*across,y=(.5f-s.y/p.box[1])*2*upward;
        auto nearer=[](float size,float whole,float away){return away*(whole/size-1);}; // how far to go for that size
        if(wide){
            g[0]=std::atan(x)+more.x;g[1]=y+more.y;g[2]=1;g[3]=nearer(2*across*s.longs/p.box[0]*zoom,1.66f,.30f);
            return;
        }
        float size=2*upward*s.longs/p.box[1]*zoom,c=sat((size-.33f)/.723f);
        g[0]=std::atan(x)+more.x;g[1]=y+.237f*(1-c)+.042f*c+more.y;g[2]=c;g[3]=size>1.053f?nearer(size,1.053f,.27f):0;
    }
    static bool project(Vec p,const Frame& eye,float across,float upward,float* q){
        Vec d=eye.local(p);
        if(d.y<=.01f)return false;
        q[0]=.5f+.5f*d.x/(d.y*across);q[1]=.5f-.5f*d.z/(d.y*upward);
        return true;
    }
    // The hand lies quiet: is the glass where it belongs? Small breaths are left alone.
    void learn(const Pose& p,float across,float upward,float dt){
        auto s=seat(p);
        const float w=p.box[0],h=p.box[1];
        auto* q=out.quad;
        float mx=0,my=0;
        for(int i=0;i<4;i++){mx+=q[i][0]/4;my+=q[i][1]/4;}
        float longs=(std::hypot((q[3][0]-q[0][0])*w,(q[3][1]-q[0][1])*h)+std::hypot((q[2][0]-q[1][0])*w,(q[2][1]-q[1][1])*h))/2/.955f;
        Vec off{(s.x/w-mx)*2*across,(my-s.y/h)*2*upward,s.longs/std::max(1.f,longs)-1};
        float much=std::max({std::abs(off.x),std::abs(off.y),std::abs(off.z)*.5f});
        if(much>.022f)correcting=true;else if(much<.005f)correcting=false;
        if(!correcting)return;
        auto& m=trims[post()];
        float k=1-std::exp(-dt*7);
        m.x=std::clamp(m.x+off.x*k,-.4f,.4f);m.y=std::clamp(m.y+off.y*k,-.4f,.4f);
        m.z=std::clamp((1+m.z)*(1+off.z*k),.7f,1.4f)-1;
    }
    // Once a frame, before it is drawn. eye: x right, y ahead, z up.
    void tick(Arms& arms,const Pose& p,const Frame& eye_,const Frame& car,float across_,float upward_,float radians,bool rain,float dt){
        clock+=dt;eye=eye_;across=across_;upward=upward_;cabin=p.cabin;wheel=p.wheel;rolling=p.rolling;
        const bool holds=p.phone==Phone::hand || p.phone==Phone::corner;
        const bool side=p.phone==Phone::hand && p.wide;
        using A=Arms;
        if(p.phone==Phone::hand && place==Phone::hand && p.maya==maya && side!=wide)
            arms.play(p.still?(side?A::wideHold:A::phoneHold):side?A::phoneTurn:A::phoneUnturn,side?A::wideHold:A::phoneHold,1,p.still?.001f:.18f);
        if(p.phone!=place || p.maya!=maya){
            bool held=place==Phone::hand || place==Phone::corner;
            if(holds && (!held || p.maya!=maya)){
                arms.play(p.still?(side?A::wideHold:A::phoneHold):side?A::wideUp:A::phoneUp,side?A::wideHold:A::phoneHold,1,p.still?.001f:.18f);
                carry=place==Phone::cradle && !p.still?0.f:1.f;
                if(!held)aimed=false;
            }else if(held && !holds)arms.play(wide?A::wideDown:A::phoneDown,-1,p.still?6:1);
            place=p.phone;maya=p.maya;
        }
        wide=side;
        // Hands that were read late, or were taken away for something else, take hold of it again.
        if(holds && arms.ready() && (arms.playing<0 || arms.atWheel))arms.play(side?A::wideHold:A::phoneHold,-1,1,.001f);
        float goal[4];
        aim(p,across,upward,goal);
        // At the wheel it stays where it is under a finger.
        if(!aimed || p.still)std::copy_n(goal,4,at);
        else if(!p.touching || !wheel)for(int i=0;i<4;i++)at[i]+=(goal[i]-at[i])*(1-std::exp(-dt*(wheel?5:7)));
        aimed=true;
        if(p.ringing && p.rings!=rings){rings=p.rings;shake=1.6f;}
        shake=std::max(0.f,shake-dt);
        float yaw=at[0],pitch=at[1];
        if(shake>0 && !p.still){
            float k=.0045f*std::min(1.f,shake*3);
            yaw+=std::sin(clock*151)*k;pitch+=std::cos(clock*173)*k;
        }
        Frame turned=eye;turned.p={};
        Frame near=rz(-yaw)*turned*rx(pitch);
        near.p=eye.p+near.y*at[3];
        arms.closer=holds?at[2]:0;
        // Upright and idle, the thumb keeps out of the words' way.
        arms.touching=holds && (p.touching || !wide);
        arms.fore=holds && p.cabin;
        arms.touchAt=p.touching?Vec{p.touch[0],1-p.touch[1],1}:Vec{1.12f,.62f,0};
        if(arms.ready()){
            const auto& door=body::door;
            const bool mine=!holds && !p.cabin && door.clip!=body::DoorWork::none && (!arms.busy() || arms.atDoor());
            if(mine){
                arms.door={vec(&door.at.x.x),vec(&door.at.y.x),vec(&door.at.z.x),vec(&door.at.at.x)};
                arms.scrub(door.clip==body::DoorWork::push?A::doorPush:A::handlePull,door.frame);
            }
            if(p.cabin && (!arms.busy() || arms.atDoor()))arms.drive(car,radians,dt);
            else if(arms.atWheel || !arms.busy() || (arms.atDoor() && !mine))arms.stop();
            else arms.show(near,p.cabin?&car:nullptr,radians,dt);
        }
        const bool going=arms.playing==A::phoneDown || arms.playing==A::wideDown;
        bool any=false;
        Frame m;
        if((holds || going) && arms.holding && !arms.atWheel){
            // What the closer look does to all that is held, about the same eye.
            float k=arms.out[0].lens;
            Frame h=arms.held;
            auto scaled=[&](Vec v){return Vec{v.x*k,v.y,v.z*k};};
            h={scaled(h.x),scaled(h.y),scaled(h.z),scaled(h.p)};
            m=arms.space*h;any=true;
        }
        if(holds && !any){ // without hands it hangs there by itself
            m=near*Frame{{1,0,0},{0,0,1},{0,-1,0},{0,std::max(halfY/.94f/upward,halfX/.66f/across),0}};any=true;
        }
        rest=car*dash();
        const bool dashed=p.cabin;
        if(holds){
            carry=std::min(1.f,carry+dt/.42f);
            if(carry<1 && dashed)m=between(rest,m,smooth(carry));
        }else if(place==Phone::cradle && !p.still){
            carry=std::max(0.f,carry-dt/.42f);
            if(carry>0 && dashed && any)m=between(rest,m,smooth(carry));else any=false;
        }else if(place==Phone::cradle)any=false;
        parked=place==Phone::cradle && !any && dashed;
        if(parked){m=rest;any=true;}
        wet+=((rain && any?.5f:0)-wet)*(1-std::exp(-dt*(rain?.25f:1)));
        clamp=dashed && p.clamp;
        shown=any;close=holds || !parked;item=m;
        const bool before=out.seen;
        out.seen=out.up=out.parked=out.hers=false;
        out.hers=any && maya && !parked;
        // Her phone where she left it: the same thing that is held later, with its own
        // screen, a millimetre and a half over the plain one of the room.
        float where[3];
        lies=p.desk && p.page && !out.hers && rooms::phoneAt(where);
        if(lies){
            desk=rz(pi/2-.22f);desk.p={where[0],where[1],where[2]-.0026f};
            deskPage=p.page(true,characters::deskPage,2.5f,spare);
        }else deskPage={};
        if(!any){focus*=std::exp(-dt*6);out.focus=focus;page={};return;}
        bright=place==Phone::cradle && !p.calling?.16f:maya?.72f:.68f;
        float off=0;
        for(int i=0;i<4;i++)off+=(goal[i]-at[i])*(goal[i]-at[i]);
        if(p.page){
            const bool low=parked || place==Phone::corner;
            out.seen=before;
            const float k=dots(p,low,parked || (place==Phone::corner && carry>=1) || (holds && carry>=1 && off<.0004f),dt);
            page=p.page(maya,low?characters::farPage:characters::nearPage,k,mean);
        }
        bool inside=true;
        const float corner[4][2]={{-1,1},{1,1},{1,-1},{-1,-1}};
        for(int i=0;i<4;i++)inside&=project(m.point({corner[i][0]*halfX,corner[i][1]*halfY,deep}),eye,across,upward,out.quad[i]);
        if(holds && carry>=1 && shake==0 && off<.0004f && inside && (arms.playing==A::phoneHold || arms.playing==A::wideHold))
            learn(p,across,upward,dt);
        focus+=((place==Phone::hand && !wheel && inside?carry:0)-focus)*(1-std::exp(-dt*6));
        out.focus=focus;out.seen=inside;out.up=holds && carry>=1 && inside;out.parked=parked;
    }
    void draw(const actor_light_t& light,const float* eyeTime,const float* right,const float* front,const float* up_){
        if(!shown && !clamp && !lies)return;
        sg_apply_pipeline(pipe);
        phone_look_t look{};
        for(int i=0;i<9;i++)look.heldFilm[i/3][i%3]=rooms::film()[i];
        std::copy_n(eyeTime,4,look.eyeAt);
        rooms::torch(&eye.p.x,look.torchAt,look.torchWay,nullptr);
        // The light from all round, and which side of us it comes from: glass shows the
        // colour of the windows behind the reader.
        // In a dark room that is a few bright windows, far more than these soft
        // lobes hold: as much is added as makes the pages of the native game.
        put(look.even[0],vec(light.environment[0])*(.55f*.282095f),room?14.f:8.f);
        constexpr float lobe=.85f*.488603f;
        put(look.even[1],vec(light.environment[3])*lobe,0);put(look.even[2],vec(light.environment[1])*lobe,0);put(look.even[3],vec(light.environment[2])*lobe,0);
        for(int i=0;i<4 && !room && i<int(light.rig[0]);i++){ // a room lights it from all round, with no lamp of its own
            std::copy_n(light.emitter[i],4,look.lampAt[i]);
            std::copy_n(light.powerRGB[i],3,look.lampIs[i]);
        }
        auto one=[&](int k,const Frame& m,bool near,sg_view page,float bright,float wet){
            phone_pose_t pose{};
            put(pose.phoneX,m.x,0);put(pose.phoneY,m.y,0);put(pose.phoneZ,m.z,0);put(pose.phoneAt,m.p,1);
            put(pose.phoneEye,vec(eyeTime),near);
            std::copy_n(right,4,pose.phoneRight);std::copy_n(front,4,pose.phoneFront);std::copy_n(up_,4,pose.phoneUp);
            put(look.axisX,m.x,0);put(look.axisY,m.y,0);
            const bool lit=k<2 && page.id;
            look.screenIs[0]=float(k);look.screenIs[1]=lit?bright:0;look.screenIs[2]=k<2?wet:0;
            look.screenIs[3]=sg_query_features().origin_top_left?0.f:1.f;
            sg_bindings b{};
            b.vertex_buffers[0]=mesh[k].v;b.index_buffer=mesh[k].i;
            b.views[VIEW_page]=lit?page:cracks;b.views[VIEW_crack]=cracks;b.samplers[SMP_pageSampler]=sampler;
            sg_apply_bindings(b);
            sg_apply_uniforms(UB_phone_pose,sg_range{&pose,sizeof pose});
            sg_apply_uniforms(UB_phone_look,sg_range{&look,sizeof look});
            sg_draw(0,mesh[k].n,1);
        };
        if(clamp)one(2,rest,false,{},0,0);
        if(lies)one(1,desk,false,deskPage,.72f,0);
        if(shown)one(maya?1:0,item,close,page,bright,wet);
    }
};

// How the arms are drawn: the posed skin, the coat, and one picture from the
// strongest lamp for the shadows of the fingers on the palm and the sleeve.
struct ArmPaint {
    sg_shader shader[4]{};
    sg_pipeline skin{},coat{},skinShade{},coatShade{};
    Shadow shadow;
    void load(sg_pixel_format hdr,int samples,bool mobile){
        if(skin.id)return;
        sg_pipeline_desc p{};
        auto flesh=[](sg_pipeline_desc& p){
            p.layout.buffers[0].stride=sizeof(Arms::Skin);
            p.layout.attrs[0].format=SG_VERTEXFORMAT_FLOAT3;
        };
        p.shader=shader[0]=sg_make_shader(hand_shader_desc(sg_query_backend()));
        p.colors[0].pixel_format=hdr;p.sample_count=samples;p.index_type=SG_INDEXTYPE_UINT32;
        p.depth.pixel_format=SG_PIXELFORMAT_DEPTH;p.depth.compare=SG_COMPAREFUNC_LESS_EQUAL;p.depth.write_enabled=true;
        flesh(p);
        p.layout.attrs[1]={0,12,SG_VERTEXFORMAT_SHORT4N};p.layout.attrs[2]={0,20,SG_VERTEXFORMAT_BYTE4N};
        p.layout.attrs[3]={0,24,SG_VERTEXFORMAT_BYTE4N};p.layout.attrs[4]={0,28,SG_VERTEXFORMAT_USHORT2N};
        p.layout.attrs[5]={0,32,SG_VERTEXFORMAT_UBYTE4N};
        skin=sg_make_pipeline(p);
        p.shader=shader[1]=sg_make_shader(coat_shader_desc(sg_query_backend()));
        p.layout={};
        p.layout.buffers[0].stride=sizeof(Arms::Coat);
        p.layout.attrs[0].format=SG_VERTEXFORMAT_FLOAT3;p.layout.attrs[1]={0,12,SG_VERTEXFORMAT_BYTE4N};
        p.layout.attrs[2]={0,16,SG_VERTEXFORMAT_FLOAT2};p.layout.attrs[3]={0,24,SG_VERTEXFORMAT_UBYTE4N};
        coat=sg_make_pipeline(p);
        p.colors[0].pixel_format=SG_PIXELFORMAT_RGBA8;p.sample_count=1;
        p.shader=shader[2]=sg_make_shader(coat_shade_shader_desc(sg_query_backend()));
        p.layout={};
        p.layout.buffers[0].stride=sizeof(Arms::Coat);
        p.layout.attrs[0].format=SG_VERTEXFORMAT_FLOAT3;p.layout.attrs[1]={0,24,SG_VERTEXFORMAT_UBYTE4N};
        coatShade=sg_make_pipeline(p);
        p.shader=shader[3]=sg_make_shader(hand_shade_shader_desc(sg_query_backend()));
        p.layout={};flesh(p);
        skinShade=sg_make_pipeline(p);
        for(auto q:{skin,coat,skinShade,coatShade})check(sg_query_pipeline_state(q)==SG_RESOURCESTATE_VALID,"Arm pipeline failed");
        shadow.init(mobile);
    }
    void release(){
        if(!skin.id)return;
        for(auto q:{skin,coat,skinShade,coatShade})sg_destroy_pipeline(q);
        for(auto q:shader)sg_destroy_shader(q);
        shadow.clear();
    }
    static void place(arm_pose_t& u,const Arms& a,int i,bool top){
        const auto& o=a.out[i];
        a.space.copy(u.spaceX,u.spaceY,u.spaceZ);
        u.armLens[0]=o.lens;u.armLens[1]=o.close || (a.fore && !i);
        auto rows=[](float (*q)[4],const Frame& m){
            const Vec r[]={{m.x.x,m.y.x,m.z.x},{m.x.y,m.y.y,m.z.y},{m.x.z,m.y.z,m.z.z}};
            const float t[]={m.p.x,m.p.y,m.p.z};
            for(int k=0;k<3;k++)put(q[k],r[k],t[k]);
        };
        rows(u.fore,top?o.top:o.fore);rows(u.middle,top?o.top:o.mid);rows(u.upper,top?o.top:o.upper);
    }
    static void cloth(const Arms& a,sg_bindings b,int i,const arm_pose_t& base){
        b.vertex_buffers[0]=a.coat;b.index_buffer=a.coatFaces;
        for(int part=0;part<2;part++){
            auto u=base;place(u,a,i,part==1);
            sg_apply_bindings(b);
            sg_apply_uniforms(UB_arm_pose,sg_range{&u,sizeof u});
            sg_draw(part?a.sleeveCount:0,part?a.shoulderCount:a.sleeveCount,1);
        }
    }
    static sg_buffer skinOf(const Arms& a,int i){return a.out[i].still.id?a.out[i].still:a.out[i].skin;}
    // light: the lamp, in the axes of the arms' space
    void cast(const Arms& a,Vec light,actor_light_t& out){
        Vec mid=a.middle(),f=mid-light;
        float far=std::sqrt(f.squared()),radius=a.count>1?.42f:.24f;
        f=f*(1/std::max(.01f,far));
        Vec x=f.cross(std::abs(f.z)>.95f?Vec{0,1,0}:Vec{0,0,1}).unit(),y=x.cross(f);
        auto& r=shadow.rows;
        r={};
        put(r.shadowRight,x*(1/radius),-x.dot(mid)/radius);
        put(r.shadowUp,y*(1/radius),-y.dot(mid)/radius);
        put(r.shadowDepth,f,-f.dot(mid));
        r.flags[2]=std::max(.5f,far);r.flags[3]=1+.30f/r.flags[2];
        sg_pass pass{};
        pass.attachments.colors[0]=shadow.target;pass.attachments.depth_stencil=shadow.z;
        pass.action.colors[0].load_action=SG_LOADACTION_CLEAR;pass.action.colors[0].clear_value={1,1,1,1};
        pass.label="arms' shadow";
        sg_begin_pass(pass);
        sg_apply_pipeline(skinShade);
        for(int i=0;i<a.count;i++){
            sg_bindings b{};b.vertex_buffers[0]=skinOf(a,i);b.index_buffer=a.faces;
            sg_apply_bindings(b);
            sg_apply_uniforms(UB_cast_rows,sg_range{&r,sizeof r});
            sg_draw(0,a.skinCount,1);
        }
        sg_apply_pipeline(coatShade);
        for(int i=0;i<a.count;i++){
            sg_bindings b{};b.vertex_buffers[0]=a.coat;b.index_buffer=a.coatFaces;
            arm_pose_t u{};place(u,a,i,false);
            sg_apply_bindings(b);
            sg_apply_uniforms(UB_cast_rows,sg_range{&r,sizeof r});
            sg_apply_uniforms(UB_arm_pose,sg_range{&u,sizeof u});
            sg_draw(0,a.sleeveCount,1);
        }
        sg_end_pass();
        std::copy_n(r.shadowRight,4,out.shadeX[0]);std::copy_n(r.shadowUp,4,out.shadeY[0]);std::copy_n(r.shadowDepth,4,out.shadeZ[0]);
        out.shadeMeta[0][0]=r.flags[2];out.shadeMeta[0][1]=1.f/shadow.size;
        put(out.shadowInfo,{1,sg_query_features().origin_top_left?-1.f:1.f,0},0);
    }
    void draw(const Arms& a,actor_light_t light,const Maps* maps,sg_view blank,sg_sampler sampler,const Phones& phones,
              float wet,const float* eyeTime,const float* right,const float* front,const float* up){
        if(!a.count || !skin.id)return;
        std::copy_n(eyeTime,4,light.viewer);
        arm_look_t look{};
        for(int i=0;i<9;i++)look.armFilm[i/3][i%3]=rooms::film()[i];
        if(phones.shown && phones.page.id){
            const Frame& h=phones.item;
            Vec out=h.z.unit();
            put(look.glowAt,h.p+out*.00403f,.0698f);put(look.glowUp,h.y.unit(),.03215f);put(look.glowOut,out,0);
            const float k=(phones.wheel?1.f:2.f)*phones.bright*.7f;
            put(look.glowColor,Vec{phones.mean[0],phones.mean[1],phones.mean[2]}*k,0);
        }
        look.damp[0]=look.damp[1]=wet;
        rooms::torch(&phones.eye.p.x,look.torchAt,look.torchWay,look.torchBack);
        sg_bindings b{};
        b.views[VIEW_faceShade]=shadow.enabled?shadow.view:blank;b.views[VIEW_otherShade]=blank;
        b.samplers[SMP_actorLinear]=sampler;
        for(int i=0;i<a.count;i++){
            arm_pose_t u{};
            place(u,a,i,false);
            look.damp[2]=u.armLens[1];look.damp[3]=rooms::inside();
            std::copy_n(eyeTime,4,u.armEye);std::copy_n(right,4,u.armRight);std::copy_n(front,4,u.armFront);std::copy_n(up,4,u.armUp);
            sg_apply_pipeline(skin);
            auto q=b;
            q.vertex_buffers[0]=skinOf(a,i);q.index_buffer=a.faces;
            q.views[VIEW_fleshColor]=maps[0].view;q.views[VIEW_fleshShape]=maps[1].view;q.views[VIEW_fleshMore]=maps[2].view;
            sg_apply_bindings(q);
            sg_apply_uniforms(UB_arm_pose,sg_range{&u,sizeof u});
            sg_apply_uniforms(UB_actor_light,sg_range{&light,sizeof light});
            sg_apply_uniforms(UB_arm_look,sg_range{&look,sizeof look});
            sg_draw(0,a.skinCount,1);
            sg_apply_pipeline(coat);
            sg_apply_uniforms(UB_actor_light,sg_range{&light,sizeof light});
            sg_apply_uniforms(UB_arm_look,sg_range{&look,sizeof look});
            cloth(a,b,i,u);
        }
    }
};
