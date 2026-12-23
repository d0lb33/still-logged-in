// The phones of the story as things in the world, after Swift's HeldScreen and
// Handset: glass and metal in somebody's hand or in the clamp on the dash, with a
// live page on it. Axes: x right, y up the phone, z out of the glass. Metres.
struct Slab {
    struct Vert { Vec p,n; float u,v,kind,sky; };
    static_assert(sizeof(Vert)==40);
    struct Pair { float x,y; };
    std::vector<Vert> v;
    std::vector<U32> i;
    // A rounded plate's edge carried along a profile (how far in, how high).
    // Corners sharper than 35 degrees stay sharp.
    void loft(float hx,float hy,float R,const std::vector<Pair>& profile,float kind,Vec at={},bool cap=false,
              float capKind=-1,bool picture=false,const std::vector<float>& sky={},const Frame& turn={}){
        constexpr int n=9,m=4*n;
        Pair middle[m],out[m];
        for(int q=0;q<4;q++)for(int k=0;k<n;k++){
            float a=q*pi/2+float(k)/(n-1)*pi/2;
            middle[q*n+k]={q==0 || q==3?1.f:-1.f,q<2?1.f:-1.f};
            out[q*n+k]={std::cos(a),std::sin(a)};
        }
        auto ring=[&](Pair p,int j){
            float r=std::max(.0002f,R-p.x*.75f);
            return Vec{middle[j].x*(hx-p.x-r)+out[j].x*r,middle[j].y*(hy-p.x-r)+out[j].y*r,p.y};
        };
        std::vector<Pair> way;
        auto unit=[](Pair p){float k=1/std::max(1e-12f,std::hypot(p.x,p.y));return Pair{p.x*k,p.y*k};};
        for(size_t k=1;k<profile.size();k++)
            way.push_back(unit({profile[k].y-profile[k-1].y+1e-9f,profile[k].x-profile[k-1].x}));
        auto join=[&](Pair a,Pair b){return a.x*b.x+a.y*b.y>.82f?unit({a.x+b.x,a.y+b.y}):a;};
        auto dim=[&](size_t k){return k<sky.size()?sky[k]:1.f;};
        for(size_t k=1;k<profile.size();k++){
            Pair a=way[k-1],b=k>1?join(a,way[k-2]):a,e=k<way.size()?join(a,way[k]):a;
            U32 base=U32(v.size());
            for(int end=0;end<2;end++)for(int j=0;j<m;j++){
                Vec p=ring(profile[k-1+end],j);
                Pair w=end?e:b;
                v.push_back({turn.apply(p)+at,turn.apply({out[j].x*w.x,out[j].y*w.x,w.y}),p.x*1000,p.y*1000,kind,dim(k-1+end)});
            }
            for(U32 j=0;j<U32(m);j++){
                U32 q=(j+1)%m;
                for(U32 t:{j,q,m+q,j,m+q,m+j})i.push_back(base+t);
            }
        }
        if(!cap)return;
        if(capKind<0)capKind=kind;
        U32 base=U32(v.size());
        Vec up=turn.apply({0,0,1});
        for(int j=0;j<=m;j++){
            Vec p=j<m?ring(profile.back(),j):Vec{0,0,profile.back().y};
            v.push_back({turn.apply(p)+at,up,picture?p.x/(2*hx)+.5f:p.x*1000,picture?.5f-p.y/(2*hy):p.y*1000,capKind,1});
        }
        for(U32 j=0;j<U32(m);j++)for(U32 t:{j,(j+1)%m,U32(m)})i.push_back(base+t);
    }
    // A box with its edges broken.
    void block(Vec h,Vec c,float kind,float round=.0012f,const Frame& turn={},float sky=1){
        float b=std::min(.0006f,h.z*.5f);
        loft(h.x,h.y,round,{{h.x*.6f,-h.z},{b,-h.z},{0,-h.z+b},{0,h.z-b},{b,h.z}},kind,c,true,-1,false,std::vector<float>(6,sky),turn);
    }
    // A round bar from a to b with rounded ends.
    void bar(Vec a,Vec b,float r,float kind,float sky=1){
        Vec z=(b-a).unit(),x=(std::abs(z.z)>.9f?Vec{1,0,0}:Vec{0,0,1}).cross(z).unit();
        float l=std::sqrt((b-a).squared());
        std::vector<Pair> pr;
        for(int k=0;k<=5;k++){float t=k/5.f*pi/2;pr.push_back({r*(1-std::sin(t)),-r*std::cos(t)*.5f});}
        for(int k=0;k<=5;k++){float t=k/5.f*pi/2;pr.push_back({r*(1-std::cos(t)),l+r*std::sin(t)*.5f});}
        loft(r,r,r,pr,kind,a,false,-1,false,std::vector<float>(pr.size(),sky),{x,z.cross(x),z});
    }
    // kinds: 0 metal frame, 1 black glass, 2 the picture, 3 soft case, 4 hard plastic, 5 rubber, 6 a small lens, 7 steel
    void phone(bool cased){
        constexpr float hx=.03575f,hy=.0734f,hz=.00395f,R=.0098f;
        const Frame flank{{0,0,-1},{0,1,0},{1,0,0}};
        std::vector<Pair> side{{.03f,-hz}};
        for(int k=0;k<=6;k++){float t=k/6.f*pi/2;side.push_back({.0023f*(1-std::sin(t)),-hz+.0023f*(1-std::cos(t))});}
        for(int k=0;k<=6;k++){float t=k/6.f*pi/2;side.push_back({.0023f*(1-std::cos(t)),hz-.0023f+.0023f*std::sin(t)});}
        loft(hx,hy,R,side,cased?3:0);
        // the glass stands a hair proud, with a seam round it
        loft(hx,hy,R,{{.0023f,hz},{.00236f,hz-.00016f},{.00252f,hz-.00016f},{.00256f,hz+.00002f},{.0030f,hz+.00012f},{.0036f,hz+.00016f}},
             1,{},false,-1,false,{.8f,.2f,.2f,1,1,1});
        loft(hx-.0036f,hy-.0036f,.0066f,{{0,hz+.00016f},{.0000001f,hz+.000161f}},1,{},true,2,true);
        loft(.0016f,.0016f,.0016f,{{0,hz+.00018f},{.00001f,hz+.0002f}},6,{0,.0625f,0},true);
        const float buttons[3][3]={{hx,.018f,.0095f},{-hx,.030f,.0052f},{-hx,.016f,.0052f}};
        for(auto& b:buttons)block({.0013f,b[2],.0005f},{b[0]*1.004f,b[1],0},cased?3:0,.0013f,flank);
        if(!cased)return;
        // a soft case, thumbed for a couple of years: a lip that stands over the glass
        std::vector<Pair> c{{.03f,-hz-.0016f}};
        for(int k=0;k<=6;k++){float t=k/6.f*pi/2;c.push_back({.0030f*(1-std::sin(t)),-hz-.0016f+.0030f*(1-std::cos(t))});}
        for(int k=0;k<=5;k++){float t=k/5.f*pi/2;c.push_back({.0011f*(1-std::cos(t)),hz+.0001f+.0011f*std::sin(t)});}
        c.push_back({.0021f,hz+.0012f});c.push_back({.0027f,hz+.0009f});c.push_back({.0030f,hz+.0001f});
        std::vector<float> sky(c.size(),1);sky.back()=.45f;
        loft(hx+.0017f,hy+.0017f,R+.0016f,c,3,{},false,-1,false,sky);
        const float pads[3][3]={{hx+.0017f,.018f,.0098f},{-hx-.0017f,.030f,.0056f},{-hx-.0017f,.016f,.0056f}};
        for(auto& b:pads)block({.0017f,b[2],.0006f},{b[0],b[1],0},3,.0017f,flank);
    }
    // A cheap clamp somebody bought at a petrol station: a sticky foot on the
    // dash, a ball joint, a back and two sprung jaws.
    void holder(){
        const Frame flank{{0,0,-1},{0,1,0},{1,0,0}};
        loft(.026f,.040f,.007f,{{.02f,-.0150f},{.0012f,-.0150f},{0,-.0138f},{0,-.0092f},{.0012f,-.0080f}},4,{},true,-1,false,{.5f,.5f,.6f,.7f,.3f});
        loft(.020f,.033f,.004f,{{0,-.0080f},{0,-.0066f},{.0006f,-.0061f}},5,{},true,-1,false,{.3f,.3f,.3f});
        for(float s:{1.f,-1.f}){ // the jaws, and the rubber in them
            block({.0060f,.0150f,.0016f},{s*.0330f,.004f,-.0125f},4,.0012f,{},.6f);
            block({.0086f,.0150f,.0016f},{s*.0400f,.004f,-.0032f},4,.003f,flank);
            block({.0066f,.0136f,.0007f},{s*.0380f,.004f,-.0024f},5,.002f,flank,.5f);
            block({.0021f,.0146f,.0010f},{s*.0384f,.004f,.0062f},4,.001f);
            block({.0050f,.0012f,.0080f},{s*.014f,-.0762f,-.0050f},4);
            block({.0050f,.0036f,.0010f},{s*.014f,-.0738f,.0056f},4);
            block({.0046f,.0165f,.0011f},{s*.014f,-.0560f,-.0126f},4,.0012f,{},.5f);
        }
        bar({0,-.012f,-.0170f},{0,-.012f,-.0230f},.0105f,7,.6f); // the ring of the ball joint
        bar({0,-.012f,-.0230f},{0,-.058f,-.0420f},.0050f,4,.6f);
        bar({0,-.058f,-.0420f},{0,-.082f,-.0440f},.0072f,4,.6f);
        loft(.024f,.024f,.024f,{{0,0},{0,.003f},{.002f,.005f},{.012f,.0085f}},4,{0,-.092f,-.045f},true,-1,false,{.3f,.5f,.7f,.8f},
             {{1,0,0},{0,.26f,-.966f},{0,.966f,.26f}});
    }
};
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
    bool maya=false,wide=false,parked=false,up=false,shown=false,close=false,clamp=false,aimed=false,correcting=false;
    float at[4]{},carry=0,wet=0,shake=0,clock=0,focus=0,bright=0,mean[3]{.3f,.35f,.45f};
    int rings=0;
    Vec trims[8];
    Frame item,rest,eye; // in the world
    float across=1,upward=1;
    bool cabin=false;
    sg_view page{};
    Held out;

    void load(sg_pixel_format hdr,int samples){
        if(pipe.id)return;
        for(int k=0;k<3;k++){
            Slab m;
            if(k==2)m.holder();else m.phone(k==1);
            sg_buffer_desc b{};b.data={m.v.data(),m.v.size()*sizeof(Slab::Vert)};mesh[k].v=sg_make_buffer(b);
            b={};b.usage.index_buffer=true;b.data={m.i.data(),m.i.size()*4};mesh[k].i=sg_make_buffer(b);
            mesh[k].n=int(m.i.size());
        }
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
    handset::Seat seat(const Pose& p) const {return handset::seat(p.box,p.edge,place==Phone::corner,wide);}
    int post(const Pose& p) const {return (place==Phone::corner?4:0)+(wide?2:0)+(p.cabin?1:0);}
    // How the hand has to be shown for that: turned to the right, turned up,
    // nearer (0...1 of the reading place), and nearer still by going to it (metres).
    void aim(const Pose& p,float across,float upward,float* g) const {
        auto s=seat(p);
        Vec more=trims[post(p)];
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
        auto& m=trims[post(p)];
        float k=1-std::exp(-dt*4);
        m.x=std::clamp(m.x+off.x*k,-.4f,.4f);m.y=std::clamp(m.y+off.y*k,-.4f,.4f);
        m.z=std::clamp((1+m.z)*(1+off.z*k),.7f,1.4f)-1;
    }
    // Once a frame, before it is drawn. eye: x right, y ahead, z up.
    void tick(Arms& arms,const Pose& p,const Frame& eye_,const Frame& car,float across_,float upward_,float radians,bool rain,float dt){
        clock+=dt;eye=eye_;across=across_;upward=upward_;cabin=p.cabin;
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
        float goal[4];
        aim(p,across,upward,goal);
        for(int i=0;i<4;i++)at[i]=!aimed || p.still?goal[i]:at[i]+(goal[i]-at[i])*(1-std::exp(-dt*7));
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
        arms.touchAt=p.touching?Vec{p.touch[0],1-p.touch[1],1}:Vec{1,.74f,0};
        if(arms.ready()){
            if(p.cabin && !arms.busy())arms.drive(car,radians,dt);
            else if(arms.atWheel || !arms.busy())arms.stop();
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
        out.seen=false;out.up=false;out.parked=false;
        if(!any){focus*=std::exp(-dt*6);out.focus=focus;page={};return;}
        bright=place==Phone::cradle && !p.calling?.16f:maya?.5f:.46f;
        if(p.page){
            float k=upward>across?5.2f:wide?4.6f:3.4f;
            page=p.page(maya,parked || place==Phone::corner,k,mean);
        }
        bool inside=true;
        const float corner[4][2]={{-1,1},{1,1},{1,-1},{-1,-1}};
        for(int i=0;i<4;i++)inside&=project(m.point({corner[i][0]*halfX,corner[i][1]*halfY,deep}),eye,across,upward,out.quad[i]);
        float off=0;
        for(int i=0;i<4;i++)off+=(goal[i]-at[i])*(goal[i]-at[i]);
        if(holds && carry>=1 && shake==0 && off<.0004f && inside && (arms.playing==A::phoneHold || arms.playing==A::wideHold))
            learn(p,across,upward,dt);
        focus+=((place==Phone::hand && inside?carry:0)-focus)*(1-std::exp(-dt*6));
        out.focus=focus;out.seen=inside;out.up=holds && carry>=1 && inside;out.parked=parked;
    }
    void draw(const actor_light_t& light,const float* eyeTime,const float* right,const float* front,const float* up_){
        if(!shown && !clamp)return;
        sg_apply_pipeline(pipe);
        phone_look_t look{};
        for(int i=0;i<9;i++)look.heldFilm[i/3][i%3]=rooms::film()[i];
        std::copy_n(eyeTime,4,look.eyeAt);
        // One lobe of the light from all round, and how much of it comes from above.
        const Vec e=vec(light.environment[0])*.282095f,top=vec(light.environment[2])*(.85f*.488603f);
        put(look.even,e,std::clamp(top.y/std::max(1e-5f,e.y),-.5f,.9f));
        for(int i=0;i<4 && i<int(light.rig[0]);i++){
            std::copy_n(light.emitter[i],4,look.lampAt[i]);
            std::copy_n(light.powerRGB[i],3,look.lampIs[i]);
        }
        auto one=[&](int k,const Frame& m,bool near){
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
        if(clamp)one(2,rest,false);
        if(shown)one(maya?1:0,item,close);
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
        u.armLens[0]=o.lens;u.armLens[1]=o.close;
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
            float k=(phones.out.up && !phones.rest.p.squared()?3.4f:1.f)*phones.bright;
            put(look.glowColor,Vec{phones.mean[0],phones.mean[1],phones.mean[2]}*k,0);
        }
        look.damp[0]=look.damp[1]=wet;
        sg_bindings b{};
        b.views[VIEW_faceShade]=shadow.enabled?shadow.view:blank;b.views[VIEW_otherShade]=blank;
        b.samplers[SMP_actorLinear]=sampler;
        for(int i=0;i<a.count;i++){
            arm_pose_t u{};
            place(u,a,i,false);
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
