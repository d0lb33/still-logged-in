// The people of the street and in the cars: a port of Jules.swift and its
// drawing. Shares the actor asset reader, camera basis and HDR/depth targets.
//
// All ten are kept light: what is seen of them from some metres away. Whoever
// comes close is read whole before it shows, in the original pictures where
// the device can read them, and let go again when they have gone. Jules and Sam
// are always whole, and the only ones who do anything but walk and stand.
struct Crowd {
    static sg_buffer buffer(const void* src,size_t bytes,bool index=false){
        sg_buffer_desc d{};d.data={src,bytes};d.usage.index_buffer=index;
        auto b=sg_make_buffer(d);
        check(sg_query_buffer_state(b)==SG_RESOURCESTATE_VALID,"Crowd allocation failed");
        return b;
    }
    struct Group {U32 cloth=0,head=0,counts[4]{};};
    struct Part {
        sg_buffer look{},frames{},indices{};
        int stride=0;
        std::vector<Group> groups;
        int sets=1;     // pictures kept: a hand hanging and closed
        // mine: the cloth of Jules and Sam stays with the processor.
        void load(Reader& file,int poses,size_t materials,Garment* mine=nullptr){
            const U32 n=file.get<U32>(),many=file.get<U32>();
            check(n>0 && n<500000 && many>0 && many<24);
            file.read(groups,many);sets=poses;
            size_t total=0;
            for(auto& g:groups){
                check(g.cloth<materials);
                for(U32 c:g.counts){check(c<2000000 && c%3==0);total+=c;}
            }
            if(mine){mine->load(file,poses);check(mine->points==int(n));}
            look=buffer(file.take(size_t(n)*64),size_t(n)*64);
            stride=int(n)*12;
            if(mine)mine->unpack(file);
            else{const size_t bytes=size_t(stride)*poses;frames=buffer(file.take(bytes),bytes);}
            const auto* ids=file.take(total*4);
            for(size_t i=0;i<total;i++){U32 id;std::memcpy(&id,ids+i*4,4);check(id<n);}
            indices=buffer(ids,total*4,true);
        }
        void clear(){for(auto b:{look,frames,indices})if(b.id)sg_destroy_buffer(b);}
    };
    struct Seat {float crown=0;Vec pivot[3];float bone[3][12]{};Part body;};
    // Hairs lie one after the other, those that show most first.
    struct Locks {U32 kind=0,points=0,strands=0,all=0;float r[2]{},colour[3]{},grey=0,even=0;sg_buffer hairs{};};
    struct Track {float q[4],p[4];};
    struct Cloth {std::string names[2];sg_image images[2]{};sg_view views[2]{};bool there=false;};
    struct More {int first=0,count=0;float seconds=1,loop=1;};
    struct Model {
        int walk=0,idle=0,drips=0;
        bool friendly=false;    // Jules or Sam
        bool own=false;         // whole: they lean into a bend and look about them
        float pace=1.3f;
        More run,pocket;        // what else they can do
        Garment garment;
        float length=0,seconds=0,size=1;
        Vec skull,eyes,rest[9],coats[4];
        float floor[9]{};
        std::vector<Track> track;
        std::vector<Cloth> cloths;
        Part cloth,stiff;
        Seat seats[2];
        std::vector<Locks> locks;
        std::vector<std::array<std::int16_t,3>> hem;
        double seen=0;
        void load(std::vector<unsigned char> bytes){
            Reader file{std::move(bytes)};
            check(!std::memcmp(file.take(4),"PPL4",4),"Invalid person: run tools/cook_crowd.py");
            walk=file.get<int>();idle=file.get<int>();
            length=file.get<float>();seconds=file.get<float>();size=file.get<float>();
            check(walk>3 && walk<=120 && idle>3 && idle<=120 && length>0 && seconds>0);
            friendly=file.get<U32>()!=0;pace=file.get<float>();
            for(auto* m:{&run,&pocket}){
                *m=file.get<More>();
                check(m->first>=0 && m->count>=0 && m->count<=120 && m->seconds>0 && (!m->count || friendly));
            }
            skull=file.get<Vec>();eyes=file.get<Vec>();
            std::memcpy(floor,file.take(sizeof floor),sizeof floor);
            for(auto& p:rest)p=file.get<Vec>();
            for(auto& c:coats)c=file.get<Vec>();
            const int poses=walk+idle+run.count+pocket.count;
            for(auto& m:{run,pocket})check(m.first+m.count<=poses);
            file.read(track,size_t(poses)*9);
            const U32 stuffs=file.get<U32>();
            check(stuffs>0 && stuffs<24);
            cloths.resize(stuffs);
            for(auto& c:cloths)for(auto& name:c.names){
                const char* s=reinterpret_cast<const char*>(file.take(32));
                check(!s[31]);name=s;
            }
            cloth.load(file,poses,stuffs,friendly?&garment:nullptr);stiff.load(file,friendly?2:1,stuffs);
            for(auto& seat:seats){
                seat.crown=file.get<float>();
                for(auto& p:seat.pivot)p=file.get<Vec>();
                std::memcpy(seat.bone,file.take(sizeof seat.bone),sizeof seat.bone);
                seat.body.load(file,1,stuffs);
            }
            const U32 n=file.get<U32>();
            check(n<16);
            for(U32 i=0;i<n;i++){
                Locks l;
                l.kind=file.get<U32>();l.points=file.get<U32>();l.strands=file.get<U32>();l.all=file.get<U32>();
                std::memcpy(l.r,file.take(28),28);
                check(l.kind<6 && l.points>1 && l.points<=32 && l.strands>0 && l.strands<=20000 && l.all>0);
                const size_t bytes=size_t(l.strands)*l.points*2*28;
                l.hairs=buffer(file.take(bytes),bytes);
                locks.push_back(l);
            }
            if(friendly)drips=int(garment.hem.size());
            else{drips=file.get<int>();check(drips>=0 && drips<200);file.read(hem,size_t(drips)*poses);}
            file.end();
        }
        void clear(){
            cloth.clear();stiff.clear();
            for(auto& s:seats)s.body.clear();
            for(auto& l:locks)if(l.hairs.id)sg_destroy_buffer(l.hairs);
            *this={};
        }
    } models[10],whole[10],friends[2]; // Jules, Sam
    enum {jules,sam};
    // Their cloth as it is in this picture.
    struct Worn {sg_buffer buffer{};std::vector<std::int16_t> now;} worn[2];

    // An original ASTC picture of the pack, shared by all who wear it.
    struct Wear {sg_image image{};sg_view view{};int worn=0;};
    std::map<std::string,Wear> wardrobe;
    using Pages=std::map<std::string,std::vector<unsigned char>>;
    static sg_pixel_format format(U32 kind){
        return kind==0x93b0?SG_PIXELFORMAT_ASTC_4x4_RGBA:kind==0x93d0?SG_PIXELFORMAT_ASTC_4x4_SRGBA:
            kind==0x93b4?SG_PIXELFORMAT_ASTC_6x6_RGBA:kind==0x93d4?SG_PIXELFORMAT_ASTC_6x6_SRGBA:SG_PIXELFORMAT_NONE;
    }
    // smaller: a phone without much memory leaves the largest size out.
    // most: the largest side worth having.
    static bool hang(Wear& w,const std::vector<unsigned char>& data,U32 most){
        if(data.size()<16)return false;
        U32 h[4];
        std::memcpy(h,data.data(),sizeof h);
        const auto kind=format(h[3]);
        if(kind==SG_PIXELFORMAT_NONE || !sg_query_pixelformat(kind).sample)return false;
        check(h[0]==h[1] && h[0]>=64 && h[0]<=4096 && !(h[0]&(h[0]-1)) && h[2]>0 && h[2]<=13 && (h[0]>>(h[2]-1))>0,"Damaged clothes");
        const U32 side=h[3]==0x93b4 || h[3]==0x93d4?6:4,skip=h[0]>most?h[0]>most*2?2:1:0;
        size_t before=16,bytes=16;
        for(U32 i=0;i<h[2];i++){
            const size_t n=((h[0]>>i)+side-1)/side;
            if(i==skip)before=bytes;
            bytes+=16*n*n;
        }
        check(bytes==data.size() && skip<h[2],"Damaged clothes");
        sg_image_desc d{};
        d.width=d.height=int(h[0]>>skip);d.num_mipmaps=int(h[2]-skip);d.pixel_format=kind;
        d.data={data.data()+before,bytes-before};d.label="clothes";
        w.image=sg_make_image(d);
        sg_view_desc v{};v.texture.image=w.image;
        w.view=sg_make_view(v);
        check(sg_query_view_state(w.view)==SG_RESOURCESTATE_VALID,"Clothes");
        return true;
    }
    // For devices without ASTC: every size of it, four bytes a dot.
    static bool plain(Wear& w,const std::vector<unsigned char>& data){
        if(data.size()<16)return false;
        Reader file{data};
        const U32 width=file.get<U32>(),height=file.get<U32>(),mips=file.get<U32>(),levels=mips&0x7fffffffu;
        check(width==height && width>0 && width<=4096 && levels>0 && levels<=13 && width==1u<<(levels-1),"Damaged clothes");
        size_t bytes=0;
        for(U32 i=0;i<levels;i++)bytes+=size_t(4)*(width>>i)*(width>>i);
        sg_image_desc d{};
        d.width=d.height=int(width);d.num_mipmaps=int(levels);
        d.pixel_format=mips&0x80000000u?SG_PIXELFORMAT_SRGB8A8:SG_PIXELFORMAT_RGBA8;
        d.data={file.take(bytes),bytes};d.label="clothes";file.end();
        w.image=sg_make_image(d);
        sg_view_desc v{};v.texture.image=w.image;
        w.view=sg_make_view(v);
        check(sg_query_view_state(w.view)==SG_RESOURCESTATE_VALID,"Clothes");
        return true;
    }
    static bool blocks(){return sg_query_pixelformat(SG_PIXELFORMAT_ASTC_4x4_RGBA).sample && sg_query_pixelformat(SG_PIXELFORMAT_ASTC_6x6_RGBA).sample;}
    void dress(Model& m,const Pages& pages){
        for(auto& c:m.cloths){
            if(c.names[0].empty())continue;
            c.there=true;
            for(int i=0;i<2;i++){
                if(c.names[i].empty())continue;
                auto& w=wardrobe[c.names[i]];
                if(!w.view.id){
                    auto page=pages.find(c.names[i]);
                    const U32 most=!mobile || ultra?4096:m.friendly?2048:1024;
                    if(page==pages.end() || !(m.friendly && !blocks()?plain(w,page->second):hang(w,page->second,most))){wardrobe.erase(c.names[i]);c.there=false;break;}
                }
                w.worn++;c.views[i]=w.view;
            }
            check(c.there || !m.friendly,"Clothes of Jules and Sam: run tools/cook_crowd.py");
        }
    }
    void undress(Model& m){
        for(auto& c:m.cloths)for(int i=0;i<2;i++)if(c.views[i].id){
            auto w=wardrobe.find(c.names[i]);
            if(w!=wardrobe.end() && --w->second.worn<=0){
                sg_destroy_view(w->second.view);sg_destroy_image(w->second.image);wardrobe.erase(w);
            }
        }
        m.clear();
    }
    // Somebody whole is 30 MB: read beside the game, one at a time.
    struct Read {int who=-1;std::vector<unsigned char> body;Pages pages;};
    std::future<Read> reading;
    Read next;
    int awaited=-1;
    double arrived=0;
    static Read fetch(int who,std::vector<std::string> names,bool astc){
        Read r;r.who=who;
        char name[]="actor_p00_near.bin";
        name[7]+=char((who+1)/10);name[8]+=char((who+1)%10);
        r.body=readAsset(who==10+jules?"actor_jules_body.bin":who==10+sam?"actor_sam_body.bin":name);
        for(auto& n:names)r.pages[n]=readAsset((astc?"actor_wear_"+n+".astc":"actor_worn_"+n+".bin").c_str());
        return r;
    }
    std::vector<std::string> needs(int friendOf) const {
        std::vector<std::string> names;
        for(const char* n:friendOf==jules?std::initializer_list<const char*>{"parka-c","parka-s","jeans-c","jeans-s","hand_jules-c","hand_jules-s","jules_skin-c","jules_skin-s","jules_neck-c","jules_neck-s","eye_hazel-c"}:
                std::initializer_list<const char*>{"overshirt-c","overshirt-s","chinos-c","chinos-s","hand_sam-c","hand_sam-s","sam_skin-c","sam_skin-s","sam_neck-c","sam_neck-s","eye_dark-c"})
            if(!wardrobe.count(n))names.push_back(n);
        return names;
    }
    void join(Read r,double now){
        const bool known=r.who>=10;
        auto& m=known?friends[r.who-10]:whole[r.who];
        m.load(std::move(r.body));
        m.own=true;m.seen=now;
        dress(m,r.pages);
        if(!known)return;
        for(auto& l:m.locks)for(bool coarse:{false,true})strip(int(l.points),coarse,int(l.strands));
        auto& w=worn[r.who-10];
        w.now.resize(size_t(m.garment.points)*6);
        sg_buffer_desc b{};
        b.size=w.now.size()*2;b.usage.write_transient=true;b.label="cloth";
        w.buffer=sg_make_buffer(b);
        check(sg_query_buffer_state(w.buffer)==SG_RESOURCESTATE_VALID,"Cloth allocation failed");
    }
    // Jules or Sam will be wanted. at once: the picture waits for them.
    void call(int who,bool atOnce,double now){
        if(friends[who].walk)return;
#if defined(__EMSCRIPTEN__)
        if(!prepareBlock(who==jules?"jules_body":"sam_body"))return;
        atOnce=true;
#endif
        if(awaited==10+who){if(atOnce){reading.wait();arrive(now);}return;}
        if(atOnce)join(fetch(10+who,needs(who),blocks()),now);
        else if(awaited<0){awaited=10+who;reading=std::async(std::launch::async,fetch,10+who,needs(who),blocks());}
    }
    // Whoever this is as their file has them, if they are near and it has been read. Asks for it if not.
    const Model& closer(int who,float far,bool seated,double now){
        const float reach=seated?6:12;
        auto& near=whole[who];
        if(near.walk){
            if(far<reach*1.3f)near.seen=now;
            return near;
        }
#if !defined(__EMSCRIPTEN__)
        const int most=!mobile?10:ultra?5:3;
        int count=0;
        for(auto& m:whole)count+=m.walk>0;
        if(far<reach && awaited<0 && count<most){
            std::vector<std::string> names;
            for(auto& c:models[who].cloths)for(auto& n:c.names)
                if(!n.empty() && blocks() && !wardrobe.count(n))names.push_back(n);
            awaited=who;
            reading=std::async(std::launch::async,fetch,who,std::move(names),true);
        }
#else
        // The browser fetches them and what they wear, somebody at a time, and says when all of it is here.
        const int most=!mobile?10:ultra?5:3;
        int count=0;
        for(auto& m:whole)count+=m.walk>0;
        if(far<reach && count<most && now>=arrived){
            char key[]="p_00";
            key[2]+=char((who+1)/10);key[3]+=char((who+1)%10);
            bool here=prepareBlock(key);
            std::vector<std::string> names;
            for(auto& c:models[who].cloths)for(auto& n:c.names)
                if(!n.empty() && blocks() && !wardrobe.count(n)){names.push_back(n);here=prepareBlock(("wear_"+n).c_str()) && here;}
            if(here){
                Read r=fetch(who,std::move(names),true);
                if(!r.body.empty())join(std::move(r),now);
                arrived=now+.25;
                if(near.walk)return near;
            }
        }
#endif
        return models[who];
    }
    void arrive(double now){
        if(awaited>=0 && reading.valid() && reading.wait_for(std::chrono::seconds(0))==std::future_status::ready){
            Read r=reading.get();
            awaited=-1;
            if(!r.body.empty())join(std::move(r),now);
        }
        for(auto& m:whole)if(m.walk && (now-m.seen>3 || now<m.seen))undress(m);
    }

    struct Cabin {const char* model;Vec seat;float wheelY,wheelZ,roof;bool beside;};
    struct Boot {bool held=true;Vec at,off,from;float yaw=0,twist=0,bent=0,t=1,takes=.3f,high=0;};
    struct Flat {float x=0,y=0;};
    // How somebody goes, from one picture to the next. The walk was recorded
    // going straight on for ever; this is what lets them set off, turn and stop
    // with their boots on the ground, run, lean, look about them, and put their
    // hands in their pockets when they have stood a while.
    struct Gait {
        Vec at,speed,before;
        float time=0,phase=0,fast=0,still=1,run=0,pocket=0,stood=0,sink=0;
        Flat lean,tip,look,turning;
        bool going=false,fresh=true;
        Boot boots[2];
        double seen=0;
    };
    // Somebody on foot as they are now. yaw as body::Folk's.
    struct Going {int key=0,who=0;Vec at;float yaw=0,walked=0,still=1,time=0;const body::Pose* act=nullptr;};
    std::map<int,Gait> gaits;
    struct Visible {
        Roads::Person p;
        const Model* model=nullptr;
        int guest=-1;               // jules, sam: their cloth lies in worn
        bool bare=false;            // the finished head is drawn on them: not this one, but in mirrors
        bool headless=false;        // the eye is inside it
        float dist=0;
        Lamp lamps[4];
        int seat=-1;
        const Cabin* cabin=nullptr;
        float dye[3]{},pitch=0,roll=0,lean=0,sway=0,look[2]{},speed[2]{},peers=0,lit=0; // lit: by the light inside
        Vec at;                     // where the drawing has them: the hips come down to the lower boot
        int frames[4]{};
        float share[4]{},rest=1;
        Mix mix;
        Shape shape;
        float joints[27][4]{};
        Frame stand,chest,skull;    // the world; and what carries a head with its eyes at nought
        std::array<Vec,6> air[2];
    };
    std::vector<Visible> visible;
    static float chance(U32 seed){
        U32 x=seed*747796405u+2891336453u;
        x=((x>>((x>>28)+4))^x)*277803737u;
        return float((x>>22)^x)/4294967296.f;
    }
    static float bend(float a){return a-2*pi*std::round(a/(2*pi));}
    static void joint(Visible& v,int i,const Frame& f){
        put(v.joints[i*3],{f.x.x,f.y.x,f.z.x},f.p.x);
        put(v.joints[i*3+1],{f.x.y,f.y.y,f.z.y},f.p.y);
        put(v.joints[i*3+2],{f.x.z,f.y.z,f.z.z},f.p.z);
    }
    // How far the seat has to go down for them to fit under the roof.
    static float down(const Cabin& c,const Model& m,int seat){
        return std::min(seat?0.f:c.wheelZ-.375f,c.roof-.015f-m.seats[seat].crown);
    }
    static void seated(Visible& v,float time){
        const auto& c=*v.cabin;
        const Seat& s=v.model->seats[v.seat];
        Vec seat=c.seat;
        if(v.seat)seat.x*=-1;else seat.y+=c.wheelY+.61f;
        seat.z+=down(c,*v.model,v.seat);
        Frame base=rx(-v.pitch)*ry(-v.roll);
        base.p=base.apply(seat);
        auto about=[](Vec pivot,Frame turn){turn.p=pivot-turn.apply(pivot);return turn;};
        const float breath=.004f*std::sin(time*1.5f+float(v.p.id/2)),yaw=v.look[0],low=v.look[1];
        Frame chest=base*about(s.pivot[2],rx(v.lean+breath+v.peers)*ry(v.sway));
        Frame neck=chest*about(s.pivot[1],rz(yaw*.35f)*rx(low*.4f-v.lean*.3f)*ry(-.3f*v.sway));
        Frame head=neck*about(s.pivot[0],rz(yaw*.65f)*rx(low*.6f-v.lean*.3f)*ry(-.3f*v.sway));
        Frame body[]={head,neck,chest,base};
        for(int i=0;i<4;i++)joint(v,i+4,body[i]);
        joint(v,8,base);
        v.at={v.p.x,v.p.y,v.p.z};
        for(int i=0;i<3;i++){
            auto a=s.bone[i];
            Frame bind{{a[0],a[4],a[8]},{a[1],a[5],a[9]},{a[2],a[6],a[10]},{a[3],a[7],a[11]}};
            joint(v,i,body[i]*bind);
        }
    }
    static void cubic(float t,float* w){
        const float a=t*t,b=a*t;
        w[0]=a-.5f*(b+t);w[1]=1-2.5f*a+1.5f*b;w[2]=.5f*t+2*a-1.5f*b;w[3]=.5f*(b-a);
    }
    static void toward(float& x,float want,float most){x+=std::min(most,std::max(-most,want-x));}
    // From how fast somebody goes over the ground: whether they stand, walk or
    // run, how long their steps are, how they lean, where they look.
    static void move(Gait& g,const Model& m,const Going& w,float pace,float far,float dt){
        const bool own=m.own;
        g.fast+=(pace-g.fast)*std::min(1.f,dt*10);
        const float want=w.act && w.act->rooted?1:own?1-between(.12f,.75f,g.fast):w.still;
        if(own)toward(g.still,want,4.5f*dt);else g.still=want;
        toward(g.run,m.run.count && g.pocket<=0?between(2.1f,2.9f,g.fast):0,3.2f*dt);
        // Slower goes with shorter steps and faster with longer ones, as well as with fewer and more of them.
        auto round=[&](float loop,float v){return own?loop*std::min(1.10f,std::max(.70f,std::sqrt(g.fast/v))):loop;};
        const float a=round(m.length,m.pace),b=m.run.count?round(m.run.loop,m.run.loop/m.run.seconds):a;
        g.phase+=far/(a+(b-a)*g.run);g.phase-=std::floor(g.phase);
        g.stood=pace<.1f && !w.act?g.stood+dt:0;
        toward(g.pocket,g.stood>5?1:0,(g.stood>0?.9f:3)*dt);
        // They lean into what is about to change: setting off, stopping, a bend.
        const float c=std::cos(w.yaw),s=std::sin(w.yaw),h=std::min(dt,.1f)/4;
        const Vec push=(g.speed-g.before)*(1/std::max(dt,.001f));
        g.before=g.speed;
        Flat aim;
        if(own)aim={(c*push.x+s*push.y)*.020f,(c*push.y-s*push.x)*.020f-.010f*g.fast*g.run};
        const float most=std::hypot(aim.x,aim.y);
        if(most>.10f)aim={aim.x*.10f/most,aim.y*.10f/most};
        auto spring=[&](Flat& x,Flat& v,Flat to,float k,float d){
            for(int i=0;i<4;i++){
                v.x+=((to.x-x.x)*k-v.x*d)*h;v.y+=((to.y-x.y)*k-v.y*d)*h;
                x.x+=v.x*h;x.y+=v.y*h;
            }
        };
        spring(g.lean,g.tip,aim,90,17);
        // And look about: at rest farther and longer than on the move; in the rain with the head a little down.
        Flat eyes;
        if(w.act && w.act->look)eyes={w.act->look->x,w.act->look->y};
        else if(own){
            const bool rests=g.still>.5f;
            const float every=rests?3.4f:4.7f,x=w.time/every;
            const int n=int(x);
            const float t=(x-float(n))*every,p=chance(U32(n*131+w.who)),q=chance(U32(n*17+5));
            eyes=p<.45f || t>(rests?2.6f:1.3f)?Flat{0,.03f}:Flat{(q*2-1)*(rests?.75f:.38f),.10f*p-.03f};
        }
        spring(g.look,g.turning,eyes,36,12);
    }
    // A boot on the ground stays there while the body goes over it. It is lifted
    // when the picture lifts it, or when it has been left too far behind or too
    // far turned; one at a time. The hips come down as far as the lower boot
    // needs, and no faster than a body does.
    static void plant(Visible& v,Gait& g,const Going& w,Frame* bones,float still,float dt,const CityGround& ground){
        const Model& m=*v.model;
        const Vec here=w.at;
        const Frame body=rz(w.yaw);
        const bool stands=still>.6f;
        const float low_=std::min({0.f,g.boots[0].at.z-here.z,g.boots[1].at.z-here.z});
        if(g.fresh)g.sink=0;else g.sink+=(std::max(-.22f,low_)-g.sink)*std::min(1.f,dt*9);
        const float sink=g.sink;
        v.at.z+=sink;
        for(int i=0;i<2;i++){
            Boot& f=g.boots[i];
            const int b=5+i;
            const Vec heel=m.rest[b],ball=m.rest[b+2];
            // The ball of the foot is what stays put: the ankle goes on forward as the heel comes up.
            const Vec ankle=bones[b].point({ball.x,ball.y,0}),a=here+body.apply(ankle);
            const float low=std::min(bones[b].point({heel.x,heel.y+.03f,0}).z,bones[b+2].point({ball.x*1.06f,ball.y-.07f,0}).z)-m.floor[b];
            const float high=ground.height(a.x,a.y)-here.z,hard=std::abs(high)<.32f?high:0; // a wall or a drop is not a step
            if(g.fresh){f={};f.at={a.x,a.y,here.z+hard};f.yaw=w.yaw;}
            if(f.held){
                f.off={f.at.x-a.x,f.at.y-a.y,std::abs(f.at.z-here.z)<.34f?f.at.z-here.z-sink:0};f.twist=bend(f.yaw-w.yaw);
                const float gone=std::hypot(f.off.x,f.off.y);
                const bool lift=!stands && low>.012f,left=gone>(stands?.045f:.34f) || std::abs(f.twist)>(stands?.20f:.75f);
                // At rest the other one waits its turn; on the move nobody waits.
                if(lift || (left && (!stands || g.boots[1-i].held))){
                    f.held=false;f.t=0;f.from=f.off;f.bent=f.twist;
                    f.takes=lift?.24f:stands?.30f:.20f;
                    f.high=lift?0:std::min(.055f,.02f+gone*.12f+std::abs(f.twist)*.04f);
                }
            }else{
                f.t=std::min(1.f,f.t+dt/f.takes);
                const float k=smooth(f.t);
                f.off=f.from*(1-k);
                f.off.z=(f.from.z+sink)*(1-k)+hard*k-sink+std::max(f.high,std::abs(hard-f.from.z-sink)*.45f)*std::max(0.f,std::sin(pi*f.t));
                f.twist=f.bent*(1-k);
                if(f.t>=1 && (stands || low<.008f)){f.held=true;f.at={a.x,a.y,here.z+hard};f.yaw=w.yaw;}
            }
            const Vec o=rz(-w.yaw).apply(f.off);
            if(f.off.squared()>1e-8f || std::abs(f.twist)>1e-4f){
                const Frame turn=rz(f.twist);
                for(int x:{b,b+2}){
                    const Vec to=turn.apply(bones[x].p-ankle)+ankle+o;
                    bones[x]=turn*bones[x];bones[x].p=to;
                }
            }
            put(v.shape.legs[i*2],o,f.twist);
            put(v.shape.legs[i*2+1],{ankle.x,ankle.y,std::sqrt(.38f*std::max(0.f,f.off.z))},0);
        }
    }
    static Vec of(space::V3 p){return {p.x,p.y,p.z};}
    // Everything that is not in the pictures: the upper body bent, the head
    // turned, a hand on something, a boot put somewhere. After the boots have
    // found their places.
    static void reach(Visible& v,const Gait& g,const Going& w,Frame* bones){
        const Model& m=*v.model;
        const Garment& cloth=m.garment;
        const Frame out=rz(w.yaw),back=rz(-w.yaw);
        auto turn=[&](int b,Spin q,Vec o){
            const Vec t=turned(q,bones[b].p-o)+o;
            bones[b]={turned(q,bones[b].x),turned(q,bones[b].y),turned(q,bones[b].z),t};
        };
        auto spin=[](float a,float b,float c){return Spin::about(a,{0,0,1})*Spin::about(b,{1,0,0})*Spin::about(c,{0,1,0});};
        if(w.act && !cloth.limbs.empty()){
            const auto& act=*w.act;
            Shape& s=v.shape;
            Vec j[12];
            for(int n=0;n<v.mix.n;n++)for(int i=0;i<12;i++)j[i]=j[i]+cloth.limbs[size_t(v.mix.at[n])*12+i]*v.mix.w[n];
            const Vec pivot=(j[3]+j[9])*.5f+Vec{0,0,.10f};
            if(of(act.bend).squared()>1e-7f){
                const Spin q=spin(act.bend.z,act.bend.x,act.bend.y);
                s.bent=true;s.spine=q;s.pivot=pivot;
                for(int b=0;b<5;b++)turn(b,q,pivot);
                for(int i:{0,1,2,6,7,8})j[i]=pivot+turned(q,j[i]-pivot);
            }
            if(act.eyes)v.at=v.at+(of(act.eyes->at)-out.apply(bones[0].point(m.eyes))-v.at)*act.eyes->w;
            for(int i=0;i<2;i++){
                const auto& h=act.hands[i];
                if(!h || h->w<=.001f)continue;
                const int b=3+i;
                const Vec wrist=bones[b].point(m.rest[b]);
                auto hand=[](Vec f,Vec b){const Vec t=f.unit(),n=(b-t*b.dot(t)).unit();return Frame{n.cross(t),n,t};};
                const float* p=cloth.palms[i];
                const Frame rest=hand(vec(p),vec(p+3)),want=hand(back.apply(of(h->fingers)),back.apply(of(h->back)));
                const Frame flipped{{rest.x.x,rest.y.x,rest.z.x},{rest.x.y,rest.y.y,rest.z.y},{rest.x.z,rest.y.z,rest.z.z}};
                const Spin goal=quatOf(want*flipped),was=quatOf(bones[b]),now=swung(was,goal,h->w);
                const Vec to=wrist+(back.apply(of(h->at)-v.at)-turned(goal,vec(p+6)*m.size)-wrist)*h->w;
                const Vec *l=j+i*6;
                s.limbs[i]=Limb::reach(l[0],l[1],l[2],to,h->elbow?back.apply(of(*h->elbow)):Vec{i?-.40f:.40f,.45f,-1},.07f);
                turn(b,now*was.back(),wrist);
                bones[b].p=bones[b].p+s.limbs[i].end(l[2])-wrist;
                s.shut[i]=h->shut*h->w;
            }
            for(int i=0;i<2;i++){
                const auto& f=act.steps[i];
                if(!f || f->w<=.001f)continue;
                const int b=5+i;
                const Vec *l=j+i*6+3,was=bones[b].point(m.rest[b]),to=was+(back.apply(of(f->ankle)-v.at)-was)*f->w;
                s.limbs[2+i]=Limb::reach(l[0],l[1],l[2],to,act.knees?back.apply(of(*act.knees)):Vec{i?-.12f:.12f,-1,.15f},.02f);
                std::fill_n(s.legs[i*2],8,0.f);
                const Spin q=Spin::about(bend(f->yaw-w.yaw)*f->w,{0,0,1})*Spin::about(f->tilt*f->w,{1,0,0});
                const Vec end=s.limbs[2+i].end(l[2]);
                for(int x:{b,b+2}){turn(x,q,was);bones[x].p=bones[x].p+end-was;}
            }
            if(act.steps[0] && !act.steps[1])s.limbs[3]=Limb::still(j[9],j[10]);
            if(act.steps[1] && !act.steps[0])s.limbs[2]=Limb::still(j[3],j[4]);
        }
        if(g.look.x*g.look.x+g.look.y*g.look.y>1e-7f){
            auto q=[&](float k){return spin(g.look.x*k,g.look.y*k,0);};
            const Vec o=bones[1].point(m.rest[1]);
            turn(1,q(.35f),o);turn(0,q(.35f),o);turn(0,q(.65f),bones[0].point(m.rest[0]));
        }
        v.shape.lean[0]=g.lean.x;v.shape.lean[1]=g.lean.y;
        for(int b=0;b<9;b++)for(Vec* c:{&bones[b].x,&bones[b].y,&bones[b].z,&bones[b].p}){c->x+=c->z*g.lean.x;c->y+=c->z*g.lean.y;}
    }
    void walking(Visible& v,const Going& w,const CityGround& ground,double now){
        const Model& m=*v.model;
        v.p.x=w.at.x;v.p.y=w.at.y;v.p.z=w.at.z;v.p.yaw=pi-w.yaw;v.at=w.at;
        Gait& g=gaits[w.key];
        if(!g.seen || std::sqrt((g.at-w.at).squared())>=1 || std::abs(w.time-g.time)>=.5f){g={};g.at=w.at;g.time=w.time;if(!m.own)g.still=w.still;}
        const float dt=std::max(0.f,w.time-g.time);
        const Vec step{w.at.x-g.at.x,w.at.y-g.at.y,0};
        const float far=std::sqrt(step.squared()),pace=dt>0?far/dt:0;
        if(dt>0){
            if(pace>.25f && !g.going){ // off they go: the boot farther behind is lifted first
                const Vec d=step*(1/far);
                g.phase=g.fresh?w.walked/m.length:g.boots[0].at.dot(d)<g.boots[1].at.dot(d)-.04f?.70f:.20f;
            }
            g.going=pace>.25f;
            g.speed=g.speed+(step*(1/dt)-g.speed)*std::min(1.f,dt*12);
            move(g,m,w,pace,far,dt);
        }
        const float still=smooth(g.still),runs=m.run.count?g.run*(1-still):0,rests=!m.pocket.count || g.run>0?0:g.pocket*still;
        int index[12];
        float weight[12];
        auto four=[&](float x,int first,int n,int slot,float share){
            const float y=(x-std::floor(x))*n;
            const int i=std::min(int(y),n-1);
            cubic(y-i,weight+slot);
            for(int k=0;k<4;k++){index[slot+k]=first+(i+k-1+n)%n;weight[slot+k]*=share;}
        };
        four(g.phase,0,m.walk,0,1-still-runs);
        four(w.time/m.seconds,m.walk,m.idle,4,still-rests);
        std::fill_n(index+8,4,0);std::fill_n(weight+8,4,0.f);
        if(runs>0)four(g.phase,m.run.first,m.run.count,8,runs);
        else if(rests>0)four(w.time/m.pocket.seconds,m.pocket.first,m.pocket.count,8,rests);
        for(int k=0;k<12;k++)if(weight[k]!=0){v.mix.at[v.mix.n]=index[k];v.mix.w[v.mix.n++]=weight[k];}
        // Four pictures of a stranger reach the card. While one way of being there
        // turns into the other they are the two middle ones of each.
        if(still<=0 || still>=1)for(int k=0;k<4;k++){v.frames[k]=index[still>0?4+k:k];v.share[k]=weight[still>0?4+k:k];}
        else for(int k=0;k<4;k++){
            const int from=k<2?1+k:3+k,base=k<2?0:4;
            const float all=weight[base+1]+weight[base+2];
            v.frames[k]=index[from];v.share[k]=(k<2?1-still:still)*weight[from]/std::max(1e-6f,all);
        }
        Frame bones[9];
        for(int b=0;b<9;b++){
            float q[4]{},hold[4]{};
            Vec t;
            for(int i=0;i<v.mix.n;i++){
                const auto& x=m.track[size_t(v.mix.at[i])*9+b];
                const float w=v.mix.w[i];
                float same=0;
                for(int k=0;k<4;k++){if(!i)hold[k]=x.q[k];same+=x.q[k]*hold[k];}
                for(int k=0;k<4;k++)q[k]+=x.q[k]*(same<0?-w:w);
                t=t+vec(x.p)*w;
            }
            const float k=1/std::sqrt(std::max(1e-12f,q[0]*q[0]+q[1]*q[1]+q[2]*q[2]+q[3]*q[3]));
            const float x=q[0]*k,y=q[1]*k,z=q[2]*k,r=q[3]*k;
            Frame f{{1-2*(y*y+z*z),2*(x*y+r*z),2*(x*z-r*y)},{2*(x*y-r*z),1-2*(x*x+z*z),2*(y*z+r*x)},{2*(x*z+r*y),2*(y*z-r*x),1-2*(x*x+y*y)}};
            f.p=t-f.apply(m.rest[b]);
            bones[b]=f;
        }
        plant(v,g,w,bones,still,dt,ground);
        reach(v,g,w,bones);
        for(int b=0;b<9;b++)joint(v,b,bones[b]);
        Frame eyes;eyes.p=m.eyes;
        v.stand=rz(w.yaw);v.stand.p=v.at;
        v.chest=v.stand*bones[2]*eyes;v.skull=v.stand*bones[0]*eyes;
        v.rest=still;v.speed[0]=g.speed.x;v.speed[1]=g.speed.y;
        g.at=w.at;g.time=w.time;g.fresh=false;g.seen=now+1;
    }
    // The cloth of Jules or Sam as it is now, for every picture of them.
    void clothe(const Visible& v){
        auto& w=worn[v.guest];
        const int n=int(v.model->garment.seen[v.dist<7?0:1]);
        // In four parts at once: together the two of them have some two hundred thousand points.
#if defined(__EMSCRIPTEN__)
        v.model->garment.wear(v.mix,v.shape,0,n,w.now.data());
#else
        std::future<void> parts[3];
        const int step=(n+3)/4;
        for(int i=0;i<3;i++)parts[i]=std::async(std::launch::async,[&,i]{v.model->garment.wear(v.mix,v.shape,(i+1)*step,std::min(n,(i+2)*step),w.now.data());});
        v.model->garment.wear(v.mix,v.shape,0,std::min(n,step),w.now.data());
        for(auto& part:parts)part.get();
#endif
        sg_write_buffer_desc d{};
        d.src.data={w.now.data(),size_t(n)*12};d.dst.buffer=w.buffer;
        sg_write_buffer_transient(d);
    }

    // Everything flat: the dark under each boot, the shadow the nearest lamps
    // throw along the wet ground, and the water that leaves the hem.
    struct Corner {float p[3],st[4],glow[3];};
    std::vector<Corner> corners;
    sg_buffer flat{};
    void quad(Vec at,Vec x,Vec y,float dark,bool drop,Vec glow={}){
        static constexpr float s[6][2]={{-1,-1},{1,-1},{-1,1},{-1,1},{1,-1},{1,1}};
        for(auto& c:s){
            const Vec p=at+x*c[0]+y*c[1];
            corners.push_back({{p.x,p.y,p.z},{c[0],c[1],dark,float(drop)},{glow.x,glow.y,glow.z}});
        }
    }
    void shadows(const Visible& v){
        const Model& m=*v.model;
        const Vec here{v.p.x,v.p.y,v.p.z};
        const Frame body=rz(pi-v.p.yaw);
        auto over=[&](int b,Vec p){
            Vec q;
            for(int i=0;i<3;i++)(&q.x)[i]=vec(v.joints[b*3+i]).dot(p)+v.joints[b*3+i][3];
            return v.at+body.apply(q);
        };
        auto mark=[&](Vec at,Vec along,float wide,float length,float dark){
            along.z=0;
            const Vec d=along.unit(),s{-d.y,d.x,0};
            quad({at.x,at.y,here.z+.010f},s*wide,d*length,dark,false);
        };
        for(int b:{5,6}){
            const Vec p=over(b,{m.rest[b].x,m.rest[b].y+.03f,0}),q=over(b+2,{m.rest[b+2].x*1.06f,m.rest[b+2].y-.07f,0});
            const float high=std::max(0.f,std::min(p.z,q.z)-here.z);
            mark((p+q)*.5f,q-p,.085f+high*.3f,std::sqrt((p-q).squared())*.5f+.05f,.85f/(1+high*22));
        }
        mark(here,body.apply({0,-1,0}),.42f,.42f,.40f);
        for(int i=0;i<2;i++){
            const Vec to{here.x-v.lamps[i].x,here.y-v.lamps[i].y,0};
            const float d=std::sqrt(to.squared()),h=std::max(1.9f,v.lamps[i].z-here.z);
            if(d<=.6f || d>=15)continue;
            const float length=std::min(3.2f,1.6f*d/(h-1.6f)),k=(i?.32f:.50f)*std::min(1.f,9/(d+2));
            mark(here+to*(length*.5f/d),to,.26f+.06f*length,length*.62f,k);
        }
    }
    void water(const Visible& v,Vec eye,float time,float rain,float pixel){
        const Model& m=*v.model;
        const Frame body=rz(pi-v.p.yaw);
        const Vec here{v.p.x,v.p.y,v.p.z};
        for(int i=0;i<m.drips*3;i++){
            const U32 s=U32(i);
            const float every=.9f+2.5f*chance(s*31+5),t=time/every+chance(s*17+3),k=(t-std::floor(t))*every;
            if(chance(U32(int(t))*57+s)>=.75f*rain)continue;
            Vec p;
            if(v.guest>=0){
                const auto* q=worn[v.guest].now.data()+size_t(m.garment.hem[size_t(i/3)])*6;
                p=Vec{float(q[0]),float(q[1]),float(q[2])}*(1/16000.f);
            }else for(int j=0;j<4;j++){
                const auto& q=m.hem[size_t(v.frames[j])*m.drips+i/3];
                p=p+Vec{float(q[0]),float(q[1]),float(q[2])}*(v.share[j]/16000.f);
            }
            p=v.at+body.apply(p);
            // It gathers, hangs, and goes.
            const float hang=.45f,fall=k-hang,g=fall<0?smooth(k/hang):1;
            p.z-=.004f*g+(fall>0?4.9f*fall*fall:0);
            if(fall>0){p.x-=v.speed[0]*fall*.7f;p.y-=v.speed[1]*fall*.7f;}
            p.x+=(chance(s*7+1)-.5f)*.02f;p.y+=(chance(s*7+2)-.5f)*.02f;
            if(p.z<=here.z+.004f)continue;
            const Vec to=eye-p;
            const float far=std::sqrt(to.squared()),wide=std::max(.0016f*g,.6f*pixel*far),tall=std::max(.0022f*g+(fall>0?9.8f*fall*.006f:0),wide);
            Vec glow=(v.air[0][4]+v.air[0][0]+v.air[0][2])*.22f;
            for(auto& l:v.lamps){
                const float r2=(Vec{l.x,l.y,l.z}-p).squared();
                if(r2<900)glow=glow+(l.tall>.5f?Vec{95,47.5f,16.15f}:Vec{40,12.8f,1.2f})*(.012f/(r2+1));
            }
            quad(p,Vec{0,0,1}.cross(to).unit()*wide,{0,0,tall},std::min(1.f,.0016f*g/wide+.25f),true,glow);
        }
    }

    Maps maps;
    std::vector<sg_shader> shaders;
    sg_pipeline body{},hair{},bodyShade{},hairShade{},bodyBeam{},hairBeam{},patches{};
    sg_sampler linear{},nearest{};
    // The strongest lamp's view of whoever is nearest.
    static constexpr int darkSize=1024;
    sg_image darkColor{},darkDepth{};
    sg_view darkTarget{},darkZ{},dark{};
    int shaded=-1;
    float lampRows[4][4]{};
    std::map<int,std::pair<sg_buffer,int>> strips; // for so many points on a hair, in the order of the hairs; below 0: every second point
    bool mobile=false,ultra=true;
    float rain=1,flip=1,beam[4]{},beamWay[4]{},beamLeft[4]{};

    const std::pair<sg_buffer,int>& strip(int points,bool coarse,int least=0){
        coarse=coarse && points%2==1;
        auto& s=strips[coarse?-points:points];
        const int most=std::max(least,points>=12?9008:points>=8?6016:2000);
        if(!s.first.id || s.second<least){
            if(s.first.id)sg_destroy_buffer(s.first);
            const int step=coarse?2:1;
            std::vector<U32> ids;
            for(int h=0;h<most;h++)for(int k=0;k+step<points;k+=step){
                const U32 a=U32((h*points+k)*2),b=a+U32(step)*2;
                ids.insert(ids.end(),{a,a+1,b,b,a+1,b+1});
            }
            s={buffer(ids.data(),ids.size()*4,true),most};
        }
        return s;
    }
    // A hair picks its own samples; in GL its opacity picks them (hair_samples in characters.glsl).
    static bool masks(){const auto b=sg_query_backend();return b!=SG_BACKEND_GLCORE && b!=SG_BACKEND_GLES3;}
    int dots=1;
    void setup(sg_pixel_format hdr,int samples){
        dots=samples;
        sg_sampler_desc sd{};
        sd.min_filter=sd.mag_filter=sd.mipmap_filter=SG_FILTER_LINEAR;
        sd.wrap_u=sd.wrap_v=SG_WRAP_CLAMP_TO_EDGE;sd.max_anisotropy=6;
        linear=sg_make_sampler(sd);
        sd={};sd.wrap_u=sd.wrap_v=SG_WRAP_CLAMP_TO_EDGE;
        nearest=sg_make_sampler(sd);
        flip=sg_query_features().origin_top_left?-1.f:1.f;
        sg_image_desc d{};
        d.width=d.height=darkSize;d.usage.color_attachment=true;d.pixel_format=SG_PIXELFORMAT_RGBA8;d.sample_count=1;
        darkColor=sg_make_image(d);
        d.usage.color_attachment=false;d.usage.depth_stencil_attachment=true;d.pixel_format=SG_PIXELFORMAT_DEPTH;
        darkDepth=sg_make_image(d);
        sg_view_desc v{};
        v.color_attachment.image=darkColor;darkTarget=sg_make_view(v);
        v={};v.depth_stencil_attachment.image=darkDepth;darkZ=sg_make_view(v);
        v={};v.texture.image=darkColor;dark=sg_make_view(v);
        enum Kind {cloth,fibre,plate};
        auto make=[&](const sg_shader_desc* desc,Kind kind,bool shade,bool blend,bool beam=false){
            sg_pipeline_desc p{};
            p.shader=sg_make_shader(desc);
            shaders.push_back(p.shader);
            p.colors[0].pixel_format=shade?SG_PIXELFORMAT_RGBA8:hdr;p.sample_count=shade?1:samples;
            p.depth.pixel_format=SG_PIXELFORMAT_DEPTH;p.depth.compare=SG_COMPAREFUNC_LESS_EQUAL;p.depth.write_enabled=!blend;
            auto a=p.layout.attrs;
            if(kind==cloth){
                for(int i=0;i<4;i++)a[i].format=SG_VERTEXFORMAT_FLOAT4;
                for(int i=0;i<4;i++){
                    a[4+i*2].buffer_index=a[5+i*2].buffer_index=i+1;
                    a[4+i*2].format=SG_VERTEXFORMAT_SHORT4N;
                    a[5+i*2].format=SG_VERTEXFORMAT_SHORT2N;
                }
            }else if(kind==fibre){
                a[0].format=a[1].format=SG_VERTEXFORMAT_SHORT4N;
                a[2].format=a[3].format=a[4].format=SG_VERTEXFORMAT_BYTE4N;
                p.layout.buffers[0].stride=28;
                p.alpha_to_coverage_enabled=!shade && samples>1 && !masks();
            }else{
                a[0].format=a[2].format=SG_VERTEXFORMAT_FLOAT3;a[1].format=SG_VERTEXFORMAT_FLOAT4;
            }
            if(kind!=plate)p.index_type=SG_INDEXTYPE_UINT32;
            if(blend){
                auto& b=p.colors[0].blend;
                b.enabled=true;
                b.src_factor_rgb=b.src_factor_alpha=SG_BLENDFACTOR_ONE;
                b.dst_factor_rgb=b.dst_factor_alpha=SG_BLENDFACTOR_ONE_MINUS_SRC_ALPHA;
            }
            if(beam)rays::caster(p);
            auto made=sg_make_pipeline(p);
            check(sg_query_pipeline_state(made)==SG_RESOURCESTATE_VALID,"Street people pipeline failed");
            return made;
        };
        const auto backend=sg_query_backend();
        body=make(pedestrians_shader_desc(backend),cloth,false,false);
        hair=make(pedestrian_hair_shader_desc(backend),fibre,false,false);
        bodyShade=make(pedestrian_shade_shader_desc(backend),cloth,true,false);
        hairShade=make(pedestrian_hair_shade_shader_desc(backend),fibre,true,false);
        bodyBeam=make(people_beam_shader_desc(backend),cloth,true,false,true);
        hairBeam=make(people_hair_beam_shader_desc(backend),fibre,true,false,true);
        patches=make(crowd_patch_shader_desc(backend),plate,false,true);
        sg_buffer_desc b{};
        b.size=most*sizeof(Corner);b.usage.write_transient=true;
        flat=sg_make_buffer(b);
    }
    static constexpr size_t most=16384;

    void prepare(const Drive& d,const Roads& roads,Vec eye,const SceneView& view,float time){
        visible.clear();corners.clear();shaded=-1;
        const double now=time;
        arrive(now);
#if !defined(__EMSCRIPTEN__)
        call(jules,false,now); // over the shoulder or at a door of the car, any moment
#else
        call(jules,true,now);call(sam,true,now); // while the title still covers the reading of them
#endif
        if(body::callSam)call(sam,false,now);
        const bool street=view.front && view.right && !(view.indoors && (eye.z>=4 || eye.y>13));
        // A little beside and behind too: their shadows and what the puddles show of them.
        auto unseen=[&](Vec at,float room){
            if(!view.front || !view.right)return false;
            auto out=[&](Vec from,const float* right,const float* front){
                const Vec delta=at-from,f=vec(front);
                return std::abs(delta.dot(vec(right)))*right[3]>delta.dot(f)+room*std::sqrt(f.squared());
            };
            if(!out(eye,view.right,view.front))return false;
            for(int i=0;i<view.glasses;i++){
                auto& glass=view.mirrors[i];
                if(!out(vec(glass.at),glass.right,glass.front))return false;
            }
            return true;
        };
        auto lamps=[&](Visible& one,Vec at){
            float near[4]={1e8,1e8,1e8,1e8};
            for(auto& q:one.lamps)q.z=-10000;
            for(auto& l:lampsFor(roads)){
                float far=(Vec{l.x,l.y,l.z}-at).squared();
                if(far>=near[3] || dark::off(l.x,l.y,l.z))continue;
                int i=3;
                while(i && far<near[i-1]){one.lamps[i]=one.lamps[i-1];near[i]=near[i-1];i--;}
                one.lamps[i]=l;near[i]=far;
            }
        };
        auto light=[&](Visible& one){
            // Low and high, which is all the picture of the air has.
            const Vec at{one.p.x,one.p.y,0};
            one.air[0]=air.sample({at.x,at.y,.7f},0);one.air[1]=air.sample({at.x,at.y,2.6f},0);
        };
        auto loaded=[&](int who)->Model&{
            auto& m=models[who];
            if(!m.walk){
                char name[]="actor_p00_far.bin";
                name[7]+=char((who+1)/10);name[8]+=char((who+1)%10);
                m.load(readAsset(name));
            }
            return m;
        };
        // Jules and Sam: where they are and what they do is said in body.hpp.
        for(int who:{jules,sam}){
            const auto& b=who==jules?body::jules:body::sam;
            if(!b.there)continue;
            call(who,who==jules,now);
            if(!friends[who].walk)continue;
            Visible one;
            one.model=&friends[who];one.guest=who;one.headless=b.headless;
            const Vec at=of(b.folk.at);
            one.p.id=-1-who;
            one.dist=std::max(.4f,std::sqrt((at+Vec{0,0,1.3f}-eye).squared()));
            walking(one,{-1-who,who==jules?0:-1,at,b.folk.yaw,b.folk.walked,b.folk.still,b.folk.time,b.posed?&b.pose:nullptr},d.ground,now);
            if(who==sam && unseen(at+Vec{0,0,1},4))continue;
            dyed(one,friends[who].coats[0]);
            clothe(one);lamps(one,at);light(one);
            visible.push_back(one);
        }
        // On foot. All of them walk, seen or not, so that nobody starts when they come into the picture.
        std::vector<Roads::Person> folk;
        if(street)folk=roads.people;
        auto away=[&](const Roads::Person& p){return (Vec{p.x,p.y,p.z+1.3f}-eye).squared();};
        std::sort(folk.begin(),folk.end(),[&](auto& a,auto& b){return away(a)<away(b);});
        int count=0;
        for(auto& p:folk){
            const float far=std::max(.4f,std::sqrt(away(p)));
            if(far>125 || count++>=40)break;
            loaded(p.model);
            Visible one;
            one.p=p;one.dist=far;one.model=&closer(p.model,far,false,now);
            walking(one,{p.id,1+p.model,{p.x,p.y,p.z},pi-p.yaw,p.walked,p.rest,time+float(p.id%97)*1.7f,nullptr},d.ground,now);
            if(unseen({p.x,p.y,p.z+1},4))continue;
            const Vec dye=one.model->coats[p.id/10%4];
            dyed(one,dye);
            lamps(one,{p.x,p.y,p.z});light(one);
            visible.push_back(one);
        }
        std::stable_sort(visible.begin(),visible.end(),[](auto& a,auto& b){return (a.guest==jules)!=(b.guest==jules)?a.guest==jules:a.dist<b.dist;});
        if(gaits.size()>200)for(auto it=gaits.begin();it!=gaits.end();)it=now+1-it->second.seen>5 || now+1<it->second.seen?gaits.erase(it):std::next(it);
        // In the cars: no more than twenty, and none beyond 38 m.
        static constexpr Cabin cabins[]={
            {"sedan",{.36f,.28f,.50f},-.61f,.37f,.81f,true},{"police",{.36f,.28f,.50f},-.61f,.37f,.82f,true},
            {"hatch",{.33f,.30f,.49f},-.59f,.365f,.83f,true},{"estate",{.36f,.24f,.50f},-.61f,.38f,.86f,true},
            {"taxi",{.39f,.20f,.53f},-.63f,.385f,.875f,false},{"coupe",{.34f,.60f,.40f},-.61f,.425f,.795f,true},
            {"pickup",{.38f,.16f,.63f},-.49f,.34f,.89f,true},{"van",{.44f,-.36f,.73f},-.69f,.33f,1.20f,true},
            {"lorry",{.48f,-2.14f,1.07f},-.55f,.19f,1.10f,true},{"bus",{.62f,-4.08f,1.20f},-.58f,.17f,1.54f,false}
        };
        std::vector<std::pair<float,const vehicles::Car*>> cars;
        if(street)for(auto& car:roads.visible)if(car.driverId){
            const float far=(Vec{car.x,car.y,car.z+1.1f}-eye).squared();
            if(far<40*40)cars.push_back({far,&car});
        }
        std::sort(cars.begin(),cars.end(),[](auto& a,auto& b){return a.first<b.first;});
        int riding=0;
        for(auto& entry:cars){
            const auto& car=*entry.second;
            const Cabin* cabin=nullptr;
            for(auto& c:cabins)if(car.model==c.model)cabin=&c;
            if(!cabin)continue;
            const Frame stand=rz(pi-car.yaw);
            const Vec at=Vec{car.x,car.y,car.z}+stand.apply(cabin->seat+Vec{0,0,.6f});
            const float far=std::max(.4f,std::sqrt((at-eye).squared()));
            if(far>38 || unseen(at,5))continue;
            const U32 id=U32(car.driverId);
            const int sides=cabin->beside && chance(id*7+3)<.38f?2:1,first=int(chance(id*13+1)*10);
            for(int side=0;side<sides && riding<20;side++,riding++){
                // Whoever fits under the roof.
                int who=(first+side*3)%10;
                for(int i=0;i<10 && down(*cabin,loaded(who),side)<-.125f && cabin->roof<1;i++)who=(who+1)%10;
                loaded(who);
                Visible one;
                one.p={int(id)*2+side,who,car.x,car.y,car.z,car.yaw};
                one.dist=far;one.seat=side;one.cabin=cabin;one.model=&closer(who,far,true,now);
                one.pitch=car.pitch;one.roll=car.roll;one.lean=car.lean;one.sway=car.sway;
                one.look[0]=car.look[side][0];one.look[1]=car.look[side][1];
                one.lit=car.model=="bus"?.11f:0;
                const Vec dye=one.model->coats[int(chance(id*5+side)*4)%4];
                dyed(one,dye);
                seated(one,time);
                lamps(one,at);light(one);
                visible.push_back(one);
            }
        }
#if defined(PEOPLE_TEST)
        for(auto& v:visible)if(v.guest>=0 || v.seat<0)peopleSeen(v.guest,&v.joints[0][0],&v.at.x,v.p.yaw,&v.shape.limbs[0].a.x,int(sizeof(Limb)/4),v.shape.lean,v.shape.shut,
            v.guest<0?nullptr:worn[v.guest].now.data(),v.guest<0?0:int(v.model->garment.seen[v.dist<7?0:1]));
#endif
        // Jules at the wheel, for whoever looks from outside.
        if(d.atWheel())atWheel(d,eye,time,lamps,light);
        if(visible.empty())return;
        if(!maps.view.id)maps.load("actor_crowd_maps.bin",roads.crowdLayers,512);
        cast();
        for(auto& v:visible)if(v.seat<0 && v.dist<60 && (v.dist>.4f || v.guest>=0))shadows(v);
        for(auto& v:visible)if(v.seat<0 && v.dist<9 && rain>0)water(v,eye,time,rain,pixel);
        if(corners.size()>most)corners.resize(most);
        if(!corners.empty()){
            sg_write_buffer_desc w{};
            w.src.data={corners.data(),corners.size()*sizeof(Corner)};w.dst.buffer=flat;
            sg_write_buffer_transient(w);
        }
    }
    float pixel=.001f,glow=0; // glow: how bright it is inside the player's own car
    static void dyed(Visible& v,Vec c){v.dye[0]=c.x;v.dye[1]=c.y;v.dye[2]=c.z;}
    // How Jules sits: pushed about by the car, and looking into the bend.
    struct Sitting {bool on=false;float time=0,yaw=0,bend=0;Vec at,speed;Flat lean,going,look,turning;} own;
    template<class L,class A> void atWheel(const Drive& d,Vec eye,float time,L&& lamps,A&& light){
        static constexpr Cabin halden{"halden",{.36f,.348f,.50f},-.61f,.378f,.86f,false};
        const auto& c=d.car;
        Frame car=rz(pi-c.yaw)*rx(-c.pitch)*ry(-c.roll);car.p={c.x,c.y,c.z};
        const float dt=time-own.time,yaw=pi-c.yaw;
        if(!own.on || dt>.5f || dt<0 || std::sqrt((car.p-own.at).squared())>5){own={};own.on=true;own.yaw=yaw;}
        else if(dt>0){
            const Vec was=own.speed;
            own.speed=own.speed+((car.p-own.at)*(1/dt)-was)*(1-std::exp(-dt/.09f));
            const Vec push=(own.speed-was)*(1/dt);
            const Flat want{std::clamp(.014f*push.dot(car.y),-.015f,.12f),std::clamp(-.012f*push.dot(car.x),-.09f,.09f)};
            own.bend+=(bend(yaw-own.yaw)/dt-own.bend)*(1-std::exp(-dt/.25f));own.yaw=yaw;
            const Flat eyes{std::clamp(own.bend*.85f,-.5f,.5f),.02f};
            const float h=std::min(dt,.1f)/4;
            auto spring=[&](float& x,float& v,float to,float k,float q){v+=((to-x)*k-v*q)*h;x+=v*h;};
            for(int i=0;i<4;i++){
                spring(own.lean.x,own.going.x,want.x,70,11);spring(own.lean.y,own.going.y,want.y,70,11);
                spring(own.look.x,own.turning.x,eyes.x,36,12);spring(own.look.y,own.turning.y,eyes.y,36,12);
            }
        }
        own.time=time;own.at=car.p;
        if(std::sqrt((car.point({.36f,.14f,1.2f})-eye).squared())<=.55f)return;
        call(jules,true,time);
        Visible one;
        one.p={-2,0,c.x,c.y,c.z,c.yaw};
        one.model=&friends[jules];one.guest=jules;one.seat=0;one.cabin=&halden;
        one.dist=std::max(.4f,std::sqrt((car.p-eye).squared()));
        one.pitch=c.pitch;one.roll=c.roll;one.lean=own.lean.x;one.sway=own.lean.y;one.peers=.11f;
        one.look[0]=own.look.x;one.look[1]=own.look.y;one.lit=glow;
        dyed(one,friends[jules].coats[0]);
        seated(one,time);
        lamps(one,car.p);light(one);
        visible.push_back(one);
    }

    void figure(walking_t& u,const Visible& v) const {
        put(u.pOrigin,v.at,pi-v.p.yaw);
        u.pMix[1]=v.rest;u.pMix[3]=float(v.seat>=0);
        std::copy_n(v.dye,3,u.pDye);u.pDye[3]=flip;
        // What the processor has not seen to: the leg to a boot that keeps its place, and the lean.
        if(v.guest<0){std::copy_n(&v.shape.legs[0][0],16,&u.pLeg[0][0]);u.pLeg[1][3]=v.shape.lean[0];u.pLeg[3][3]=v.shape.lean[1];}
        std::copy_n(&v.joints[0][0],108,&u.joints[0][0]);
    }
    // Every group of one part; bare: head and hat only.
    void pieces(walking_t& u,const Visible& v,const Part& part,bool joints,int level,int only,pedestrian_light_t* light) const {
        sg_bindings bind{};
        bind.vertex_buffers[0]=part.look;bind.index_buffer=part.indices;
        for(int j=0;j<4;j++){
            const bool own=v.guest>=0 && !joints;
            bind.vertex_buffers[1+j]=own?worn[v.guest].buffer:part.frames;
            bind.vertex_buffer_offsets[1+j]=own?0:joints?(j==1 && part.sets>1?part.stride:0):v.frames[j]*part.stride;
            // Joints: how far the left and the right hand are closed.
            u.pShare[j]=joints?(j<2?v.shape.shut[j]:0):v.guest>=0?float(j==0):v.share[j];
        }
        u.pMix[0]=float(joints);
        size_t first=0;
        for(int l=0;l<level;l++)for(auto& g:part.groups)first+=g.counts[l];
        auto show=[&](size_t from,size_t count,const Cloth* own){
            if(!count)return;
            if(light){
                bind.views[VIEW_fabric]=maps.view;bind.views[VIEW_ownShade]=dark;
                bind.views[VIEW_ownColor]=own && own->views[0].id?own->views[0]:blank;
                bind.views[VIEW_ownShape]=own && own->views[1].id?own->views[1]:blank;
                bind.samplers[SMP_weave]=linear;bind.samplers[SMP_nearest]=nearest;
                if(reflections)reflections(bind);
                else{
                    bind.views[VIEW_localField]=blank;
                    bind.views[VIEW_localPanoramas]=maps.view;bind.samplers[SMP_localSampler]=linear;
                }
                light->weather[2]=float(own!=nullptr);
            }
            sg_apply_bindings(bind);
            sg_apply_uniforms(UB_walking,sg_range{&u,sizeof u});
            if(light)sg_apply_uniforms(UB_pedestrian_light,sg_range{light,sizeof *light});
            sg_draw(int(from),int(count),1);
        };
        size_t run=0,start=first;
        for(auto& g:part.groups){
            const size_t n=g.counts[level];
            const bool wanted=only<0 || int(g.head)==only;
            const Cloth* own=light && v.model->cloths[g.cloth].there?&v.model->cloths[g.cloth]:nullptr;
            if(!wanted || own){
                show(start,run,nullptr);
                if(wanted)show(first,n,own);
                run=0;start=first+n;
            }else run+=n;
            first+=n;
        }
        show(start,run,nullptr);
    }
    // share: how many of all their hairs are worth drawing from here; the others are made up for by wider ones.
    void locks(walking_t& u,const Visible& v,float share,bool shade,pedestrian_light_t* light) const {
        const bool riding=v.seat>=0;
        u.pMix[0]=1;
        bool covered=false;
        if(riding)for(auto& l:v.model->locks)covered|=int(l.kind)==4+v.seat;
        for(auto& l:v.model->locks){
            if(l.kind>3 && (!riding || int(l.kind)!=4+v.seat))continue;
            if(l.kind==0 && covered)continue;
            const bool head=l.kind==0 || l.kind>3;
            if(!head && (shade || v.dist>=(riding?5:l.kind==1?14:5)))continue;
            // Brows, lashes and beard thin out later than the hair, so each stands in for fewer.
            const float fine=std::min(1.f,share*4);
            const int n=std::max(1,std::min(int(l.strands),int(float(l.all)*(head?share:fine)))/16)*16;
            const float thin=head?1:std::sqrt(share/fine)*(l.kind==3?.8f:1);
            lock_of_hair_t h{};
            put(h.hSkull,v.model->skull,1/std::sqrt(std::max(.001f,share)));
            h.hLook[0]=l.r[0]*thin;h.hLook[1]=l.r[1]*thin;h.hLook[2]=l.grey;h.hLook[3]=l.even;
            std::copy_n(l.colour,3,h.hDye);h.hDye[3]=float(head);
            h.hPixel[0]=pixel;h.hPixel[1]=float(dots);
            for(int j=0;j<4;j++)put(h.hPosts[j],{v.lamps[j].x,v.lamps[j].y,v.lamps[j].z},v.lamps[j].tall);
            const bool coarse=shade || v.dist>1.6f;
            auto found=strips.find(coarse && l.points%2==1?-int(l.points):int(l.points));
            if(found==strips.end())continue;
            sg_bindings bind{};
            bind.vertex_buffers[0]=l.hairs;bind.index_buffer=found->second.first;
            if(light){
                bind.views[VIEW_hairShade]=dark;bind.samplers[SMP_hairNearest]=nearest;
                if(reflections)reflections(bind);
            }
            sg_apply_bindings(bind);
            sg_apply_uniforms(UB_walking,sg_range{&u,sizeof u});
            sg_apply_uniforms(UB_lock_of_hair,sg_range{&h,sizeof h});
            if(light)sg_apply_uniforms(UB_pedestrian_light,sg_range{light,sizeof *light});
            const int step=coarse && l.points%2==1?2:1;
            sg_draw(0,std::min(n,found->second.second)*((int(l.points)-1)/step)*6,1);
        }
    }
    float hairs(const Visible& v) const {
        const bool light=mobile && !ultra && v.guest<0;
        return v.seat>=0?std::min(.35f,std::max(.018f,(light?.12f:.24f)/v.dist)):std::min(1.f,std::max(.06f,(light?.25f:.5f)/v.dist));
    }
    // The nearest lamp's own view of whoever is nearest on foot.
    void cast(){
        for(auto& v:visible)for(auto& l:v.model->locks)for(bool coarse:{false,true})strip(int(l.points),coarse,int(v.guest>=0?l.strands:0));
        for(auto& row:lampRows)std::fill_n(row,4,0.f);
        for(size_t i=0;i<visible.size() && shaded<0;i++)if(visible[i].seat<0)shaded=int(i);
        if(shaded<0)return;
        const auto& v=visible[size_t(shaded)];
        const Vec lamp{v.lamps[0].x,v.lamps[0].y,v.lamps[0].z},feet=v.at,p=feet+Vec{0,0,.86f};
        if((lamp-feet).squared()>=26*26){shaded=-1;return;}
        const Vec f=(p-lamp).unit(),r=f.cross(std::abs(f.z)>.95f?Vec{0,1,0}:Vec{0,0,1}).unit(),up=r.cross(f);
        const float far=std::sqrt((p-lamp).squared()),near=std::max(.2f,far-1.1f),g=std::max(.5f,far)/1.06f;
        put(lampRows[0],r*g,-g*r.dot(lamp));put(lampRows[1],up*g,-g*up.dot(lamp));put(lampRows[2],f,-f.dot(lamp));
        lampRows[3][0]=1;lampRows[3][1]=1.f/darkSize;lampRows[3][2]=near;lampRows[3][3]=far+1.1f-near;
        sg_pass pass{};
        pass.attachments.colors[0]=darkTarget;pass.attachments.depth_stencil=darkZ;
        pass.action.colors[0].load_action=SG_LOADACTION_CLEAR;pass.action.colors[0].clear_value={1,1,1,1};
        pass.label="person's shade";
        sg_begin_pass(pass);
        walking_t u{};
        figure(u,v);
        std::copy_n(&lampRows[0][0],16,&u.pDark[0][0]);
        sg_apply_pipeline(bodyShade);
        const int level=v.guest>=0?(v.dist<7?0:1):mobile && !ultra?1:0;
        pieces(u,v,v.model->cloth,false,level,-1,nullptr);
        pieces(u,v,v.model->stiff,true,level,-1,nullptr);
        sg_apply_pipeline(hairShade);
        locks(u,v,.12f,true,nullptr);
        sg_end_pass();
    }
    // Everybody the headlamps fall on, into their picture. Hair as in the lamp's.
    void block(const vehicles::Lamplight& light){
        headlamp_view_t view{};
        std::copy_n(light.at,4,view.lampAt);std::copy_n(light.way,4,view.lampWay);
        const auto wear=[&](sg_pipeline next){
            sg_apply_pipeline(next);
            sg_apply_uniforms(UB_headlamp_view,sg_range{&view,sizeof view});
        };
        for(const auto& v:visible){
            if(v.dist>=25 || !vehicles::inLamplight(light,v.p.x,v.p.y,v.p.z+1,1.1f,45))continue;
            walking_t u{};
            figure(u,v);
            wear(bodyBeam);
            if(v.seat>=0)pieces(u,v,v.model->seats[v.seat].body,true,1,-1,nullptr);
            else pieces(u,v,v.model->cloth,false,1,-1,nullptr);
            pieces(u,v,v.model->stiff,true,1,v.seat>=0?1:-1,nullptr);
            wear(hairBeam);
            locks(u,v,.12f,true,nullptr);
        }
    }
    ReflectionBinder reflections=nullptr;
    sg_view blank{};

    // The coat between a lamp and the finished face, into the picture that lamp has
    // of it. face: where that head is; rows: Shadow::cast's.
    void over(const Visible& v,const Frame& face,const float* right,const float* up,const float* way,float far,float deep) const {
        walking_t u{};
        figure(u,v);
        auto row=[&](float* to,const float* q,float k,float more){
            const Vec w=face.apply(vec(q))*k;
            put(to,w,q[3]*k+more-w.dot(face.p));
        };
        row(u.pDark[0],right,1,0);row(u.pDark[1],up,1,0);row(u.pDark[2],way,1/far,1);
        u.pDark[3][0]=deep;u.pDark[3][2]=1-.3f/far;u.pDark[3][3]=.6f/far;
        sg_apply_pipeline(bodyShade);
        pieces(u,v,v.model->cloth,false,1,-1,nullptr);
        pieces(u,v,v.model->stiff,true,1,0,nullptr);
    }
    // behind: a mirror of the car, which shows somebody whole whose eyes these are.
    void draw(const float* eye,const float* right,const float* front,const float* up,float floor,bool behind=false){
        const bool mirror=up[3]<0;
        for(size_t i=0;i<visible.size();i++){
            const auto& v=visible[i];
            const bool riding=v.seat>=0,light=mobile && !ultra && v.guest<0;
            const bool head=mirror || (!v.bare && (!v.headless || behind));
            if(mirror && (v.dist>=40 || riding))continue;
            const float far=v.dist;
            walking_t u{};
            std::copy_n(eye,4,u.pEye);std::copy_n(right,4,u.pRight);
            std::copy_n(front,4,u.pFront);std::copy_n(up,4,u.pUp);
            figure(u,v);
            u.pMix[2]=floor;
            pedestrian_light_t l{};
            put(l.observer,vec(eye),mirror?floor:-1000.f);
            for(int j=0;j<4;j++)put(l.posts[j],{v.lamps[j].x,v.lamps[j].y,v.lamps[j].z},v.lamps[j].tall);
            for(int j=0;j<12;j++)put(l.around[j],v.air[j/6][j%6],0);
            l.weather[0]=eye[3];l.weather[1]=riding?-.538f:rain;l.weather[3]=float(mirror);
            l.seat[0]=float(riding);l.seat[1]=v.seat==0?1.f:.4f;l.seat[2]=v.lit;l.seat[3]=v.p.z;
            put(l.place,{v.p.x,v.p.y,v.p.z+1},0);put(l.heading,rz(pi-v.p.yaw).apply({0,-1,0}),flip);
            if(int(i)==shaded){
                std::copy_n(&lampRows[0][0],16,&u.pDark[0][0]);
                std::copy_n(lampRows[0],4,l.lampX);std::copy_n(lampRows[1],4,l.lampY);
                std::copy_n(lampRows[2],4,l.lampZ);std::copy_n(lampRows[3],4,l.lampMeta);
            }
            std::copy_n(beam,4,l.beam);std::copy_n(beamWay,4,l.beamWay);std::copy_n(beamLeft,4,l.beamLeft);
            sg_apply_pipeline(body);
            if(riding){
                pieces(u,v,v.model->seats[v.seat].body,true,far<2.6f && !light?0:far<11?1:2,-1,&l);
                pieces(u,v,v.model->stiff,true,far<3.4f && !light?0:far<11?1:3,1,&l);
            }else{
                const int level=far>38?3:mirror || light?(far<12?1:2):far<7?0:far<18?1:2;
                pieces(u,v,v.model->cloth,false,level,-1,&l);
                pieces(u,v,v.model->stiff,true,level,head?-1:0,&l);
            }
            if(!head || (mirror && far>=12))continue;
            sg_apply_pipeline(hair);
            locks(u,v,hairs(v)*(mirror?.35f:1),false,&l);
        }
        if(mirror || corners.empty())return;
        patch_view_t u{};
        std::copy_n(eye,4,u.vEye);std::copy_n(right,4,u.vRight);std::copy_n(front,4,u.vFront);std::copy_n(up,4,u.vUp);
        sg_apply_pipeline(patches);
        sg_bindings bind{};
        bind.vertex_buffers[0]=flat;
        sg_apply_bindings(bind);
        sg_apply_uniforms(UB_patch_view,sg_range{&u,sizeof u});
        sg_draw(0,int(corners.size()),1);
    }
    void clear(){
        if(reading.valid())reading.wait();
        reading={};awaited=-1;
        for(auto& m:whole)undress(m);
        for(auto& m:friends)undress(m);
        for(auto& w:worn){if(w.buffer.id)sg_destroy_buffer(w.buffer);w={};}
        own={};
        for(auto& m:models)m.clear();
        maps.clear();maps={};
        for(auto& s:strips)sg_destroy_buffer(s.second.first);
        strips.clear();gaits.clear();visible.clear();corners.clear();
        if(!body.id)return;
        sg_destroy_view(dark);sg_destroy_view(darkTarget);sg_destroy_view(darkZ);
        sg_destroy_image(darkColor);sg_destroy_image(darkDepth);sg_destroy_buffer(flat);
        for(auto p:{body,hair,bodyShade,hairShade,bodyBeam,hairBeam,patches})sg_destroy_pipeline(p);
        for(auto sh:shaders)sg_destroy_shader(sh);
        shaders.clear();body={};
        sg_destroy_sampler(linear);sg_destroy_sampler(nearest);
    }
};
