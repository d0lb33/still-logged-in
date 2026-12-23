// Shares the actor asset reader, camera basis, and HDR/depth targets.
// One draw for cloth, one for weighted parts, and one for strand ribbons.
struct Crowd {
    struct Part {
        sg_buffer look{},frames{},indices{};
        int stride=0,counts[4]{};
        void load(Reader& file,int mode,int poses){
            int n=file.get<int>(),total=0;
            check(n>0 && n<500000);
            for(int& count:counts){
                count=file.get<int>();check(count>=0 && count<2000000 && count%3==0);total+=count;
            }
            auto buffer=[](const void* src,size_t bytes,bool index=false){
                sg_buffer_desc d{};d.data={src,bytes};d.usage.index_buffer=index;
                auto b=sg_make_buffer(d);check(sg_query_buffer_state(b)==SG_RESOURCESTATE_VALID,"Crowd allocation failed");
                return b;
            };
            if(mode==2){
                check(n%2==0);
                std::vector<std::array<float,12>> expanded(n);
                for(int i=0;i<n;i+=2){
                    expanded[i]=file.get<std::array<float,12>>();
                    expanded[i+1]=expanded[i];expanded[i+1][10]*=-1;
                }
                look=buffer(expanded.data(),n*48);
            }else{
                look=buffer(file.take(n*64),n*64);
                stride=n*12;
                size_t bytes=size_t(stride)*(mode==0?poses:1);
                frames=buffer(file.take(bytes),bytes);
            }
            indices=buffer(file.take(total*4),total*4,true);
        }
        void clear(){for(auto b:{look,frames,indices})if(b.id)sg_destroy_buffer(b);}
    };
    struct Seat { float crown; Vec pivot[3]; float bone[3][12]; };
    static_assert(sizeof(Seat)==46*sizeof(float));
    struct Model {
        int walk=0,idle=0;
        float length=0,seconds=0;
        Vec coats[4]{};
        std::vector<std::array<float,108>> bones;
        Part parts[5];
        Seat seats[2];
        void load(int model){
            char name[]="actor_p00.bin";
            name[7]+=char((model+1)/10);name[8]+=char((model+1)%10);
            Reader file{readAsset(name)};
            check(!std::memcmp(file.take(4),"PPL2",4),name);
            walk=file.get<int>();idle=file.get<int>();
            length=file.get<float>();seconds=file.get<float>();
            check(walk>0 && walk<=120 && idle>0 && idle<=120 && length>0 && seconds>0);
            file.read(bones,walk+idle);
            for(auto& dye:coats)dye=file.get<Vec>();
            for(int i=0;i<3;i++)parts[i].load(file,i,walk+idle);
            for(int i=0;i<2;i++){
                seats[i]=file.get<Seat>();
                parts[3+i].load(file,1,1);
            }
            file.end();
        }
    } models[10];
    struct Cabin {const char* model; Vec seat; float wheelY,wheelZ,roof; bool beside;};
    struct Visible {
        Roads::Person p;
        float dist;
        Lamp lamps[4];
        int seat=-1;
        const Cabin* cabin=nullptr;
        float pitch=0,roll=0,lean=0,sway=0,glance=0;
    };
    static float chance(U32 seed){
        U32 x=seed*747796405u+2891336453u;
        x=((x>>((x>>28)+4))^x)*277803737u;
        return float((x>>22)^x)/4294967296.f;
    }
    static void seated(walking_t& u,const Visible& v,const Seat& s,float time){
        const auto& c=*v.cabin;
        Vec seat=c.seat;
        if(v.seat)seat.x*=-1;else seat.y+=c.wheelY+.61f;
        seat.z+=std::min(v.seat?0.f:c.wheelZ-.375f,c.roof-.015f-s.crown);
        Frame base=rx(-v.pitch)*ry(-v.roll);
        base.p=base.apply(seat);
        auto about=[](Vec pivot,Frame rotation){
            rotation.p=pivot-rotation.apply(pivot);
            return rotation;
        };
        float phase=time*1.5f+v.p.id;
        float look=v.glance+(v.seat?.25f:.07f)*std::sin(phase*.45f);
        Frame chest=base*about(s.pivot[2],rx(v.lean+.004f*std::sin(phase))*ry(v.sway));
        Frame neck=chest*about(s.pivot[1],rz(look*.35f)*rx(-.3f*v.lean)*ry(-.3f*v.sway));
        Frame head=neck*about(s.pivot[0],rz(look*.65f)*rx(-.3f*v.lean)*ry(-.3f*v.sway));
        auto joint=[&](int i,Frame f){
            put(u.joints[i*3],{f.x.x,f.y.x,f.z.x},f.p.x);
            put(u.joints[i*3+1],{f.x.y,f.y.y,f.z.y},f.p.y);
            put(u.joints[i*3+2],{f.x.z,f.y.z,f.z.z},f.p.z);
        };
        Frame body[]={head,neck,chest,base};
        for(int i=0;i<4;i++)joint(i+4,body[i]);
        for(int i=0;i<3;i++){
            auto a=s.bone[i];
            Frame bind{{a[0],a[4],a[8]},{a[1],a[5],a[9]},{a[2],a[6],a[10]},{a[3],a[7],a[11]}};
            joint(i,body[i]*bind);
        }
    }
    std::vector<Visible> visible;
    Maps maps;
    sg_shader shaders[2]{};
    sg_pipeline pipes[2]{};
    sg_sampler linear{};
    void setup(sg_pixel_format hdr,int samples){
        sg_sampler_desc sd{};
        sd.min_filter=sd.mag_filter=sd.mipmap_filter=SG_FILTER_LINEAR;
        sd.wrap_u=sd.wrap_v=SG_WRAP_CLAMP_TO_EDGE;
        linear=sg_make_sampler(sd);
        for(int k=0;k<2;k++){
            sg_pipeline_desc p{};
            p.shader=shaders[k]=sg_make_shader(k?pedestrian_hair_shader_desc(sg_query_backend()):pedestrians_shader_desc(sg_query_backend()));
            p.colors[0].pixel_format=hdr;p.sample_count=samples;
            p.depth.pixel_format=SG_PIXELFORMAT_DEPTH;p.depth.compare=SG_COMPAREFUNC_LESS_EQUAL;p.depth.write_enabled=true;
            p.index_type=SG_INDEXTYPE_UINT32;
            auto a=p.layout.attrs;
            for(int i=0;i<4;i++)a[i].format=k?SG_VERTEXFORMAT_FLOAT3:SG_VERTEXFORMAT_FLOAT4;
            if(!k)for(int i=0;i<4;i++){
                a[4+i*2].buffer_index=a[5+i*2].buffer_index=i+1;
                a[4+i*2].format=SG_VERTEXFORMAT_SHORT4N;
                a[5+i*2].format=SG_VERTEXFORMAT_SHORT2N;
            }
            pipes[k]=sg_make_pipeline(p);
            check(sg_query_pipeline_state(pipes[k])==SG_RESOURCESTATE_VALID,"Street people pipeline failed");
        }
    }
    void prepare(const Roads& roads,Vec eye,const SceneView& view){
        visible.clear();
        if(!view.front || !view.right || (view.indoors && (eye.z>=4 || eye.y>13)))return;
        auto add=[&](const Roads::Person& person,const vehicles::Car* car=nullptr,const Cabin* cabin=nullptr,int seat=-1){
            Vec at{person.x,person.y,person.z+1};
            Vec delta=at-eye;
            float distance=std::sqrt(delta.squared());
            if(distance>(car?38:65) || std::abs(delta.dot(vec(view.right)))*view.right[3]>delta.dot(vec(view.front))+ (car?5.f:2.5f))return;
            Visible one{person,distance,{}};
            if(car){
                one.seat=seat;one.cabin=cabin;one.pitch=car->pitch;one.roll=car->roll;
                one.lean=car->lean;one.sway=car->sway;one.glance=car->glance;
            }
            float near[4]={1e8,1e8,1e8,1e8};
            for(auto& q:one.lamps)q.z=10000;
            for(auto& l:roads.lamps){
                float d=(Vec{l.x,l.y,l.z}-at).squared();
                if(d>=near[3])continue;
                int i=3;
                while(i && d<near[i-1]){one.lamps[i]=one.lamps[i-1];near[i]=near[i-1];i--;}
                one.lamps[i]=l;near[i]=d;
            }
            visible.push_back(one);
        };
        for(auto& person:roads.people)add(person);
        // Cabin measurements match the authored steering wheels and roof lines.
        static constexpr Cabin cabins[]={
            {"sedan",{.36,.28,.50},-.61,.37,.81,true},{"police",{.36,.28,.50},-.61,.37,.82,true},
            {"hatch",{.33,.30,.49},-.59,.365,.83,true},{"estate",{.36,.24,.50},-.61,.38,.86,true},
            {"taxi",{.39,.20,.53},-.63,.385,.875,false},{"coupe",{.34,.60,.40},-.61,.425,.795,true},
            {"pickup",{.38,.16,.63},-.49,.34,.89,true},{"van",{.44,-.36,.73},-.69,.33,1.20,true},
            {"lorry",{.48,-2.14,1.07},-.55,.19,1.10,true},{"bus",{.62,-4.08,1.20},-.58,.17,1.54,false}
        };
        for(auto& car:roads.visible)if(car.driverId){
            for(auto& cabin:cabins)if(car.model==cabin.model){
                int id=car.driverId;
                int count=cabin.beside && chance(id*7+3)<.38f?2:1;
                for(int side=0;side<count;side++){
                    int model=(int(chance(id*13+1)*10)+3*side)%10;
                    add({id*2+side,model,car.x,car.y,car.z,car.yaw},&car,&cabin,side);
                }
                break;
            }
        }
        if(visible.empty())return;
        if(!maps.view.id)maps.load("actor_crowd_maps.bin",roads.crowdLayers,512);
        for(auto& v:visible){
            auto& m=models[v.p.model];
            if(!m.walk)m.load(v.p.model);
        }
    }
    void draw(const float* eye,const float* right,const float* front,const float* up,float floor,bool ultra,float height){
        bool mirror=up[3]<0;
        for(const auto& v:visible){
            const auto& w=v.p;
            const auto& model=models[w.model];
            float far=v.dist*(mirror?2.f:1.f)*(ultra?1.f:1.4f);
            bool riding=v.seat>=0;
            if(mirror && (far>64 || riding))continue;
            int lod=far<4?0:far<11?1:far<25?2:3;
            walking_t u{};
            std::copy_n(eye,4,u.pEye);std::copy_n(right,4,u.pRight);
            std::copy_n(front,4,u.pFront);std::copy_n(up,4,u.pUp);
            put(u.pOrigin,{w.x,w.y,w.z},pi-w.yaw);
            float a=std::fmod(w.walked/model.length,1.f)*model.walk;
            float b=std::fmod((eye[3]+w.id*1.7f)/model.seconds,1.f)*model.idle;
            int idx[]={int(a),(int(a)+1)%model.walk,model.walk+int(b),model.walk+(int(b)+1)%model.idle};
            a-=int(a);b-=int(b);
            float rest=smooth(w.rest);
            put(u.pDye,model.coats[w.id/10%4],b);
            put(u.pMix,{a,0,floor},rest);
            if(riding)seated(u,v,model.seats[v.seat],eye[3]);
            else for(int i=0;i<108;i++){
                auto sample=[&](int frame){return model.bones[idx[frame]][i];};
                u.joints[i/4][i%4]=(1-rest)*((1-a)*sample(0)+a*sample(1))+rest*((1-b)*sample(2)+b*sample(3));
            }
            pedestrian_light_t lights{};
            put(lights.observer,vec(eye),mirror?floor:-1000.f);
            for(int j=0;j<4;j++){
                auto l=v.lamps[j];put(lights.posts[j],{l.x,l.y,l.z},l.tall);
            }
            for(int k=riding?1:0;k<3;k++){
                const auto& part=model.parts[riding && k==1?3+v.seat:k];
                sg_bindings bind{};
                bind.vertex_buffers[0]=part.look;bind.index_buffer=part.indices;
                if(k<2){
                    u.pMix[1]=float(k);
                    for(int j=0;j<4;j++){
                        bind.vertex_buffers[1+j]=part.frames;
                        bind.vertex_buffer_offsets[1+j]=k?0:idx[j]*part.stride;
                    }
                }else{
                    u.pMix[0]=2.f/(height*front[3]);
                    u.pMix[1]=float(1<<lod);
                }
                bind.views[VIEW_fabric]=maps.view;bind.samplers[SMP_weave]=linear;
                sg_apply_pipeline(pipes[k==2]);sg_apply_bindings(bind);
                sg_apply_uniforms(UB_walking,sg_range{&u,sizeof u});
                sg_apply_uniforms(UB_pedestrian_light,sg_range{&lights,sizeof lights});
                int first=0;
                for(int i=0;i<lod;i++)first+=part.counts[i];
                sg_draw(first,part.counts[lod],1);
            }
        }
    }
    void clear(){
        for(auto& model:models)for(auto& part:model.parts)part.clear();
        maps.clear();
        for(auto p:pipes)if(p.id)sg_destroy_pipeline(p);
        for(auto sh:shaders)if(sh.id)sg_destroy_shader(sh);
        if(linear.id)sg_destroy_sampler(linear);
    }
};
