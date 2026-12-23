// The cooker evaluates the authored corrective shapes, finger joints, wrist
// and sleeve at each point of the two reach tables. Interpolate in stationary
// glass coordinates, leaving the actual phone vertices untouched.
struct Grip {
    struct Delta { int16_t x,y,z,nx,ny,nz; };
    std::vector<Delta> field;
    std::vector<Vertex> rest,posed;
    // Retain the settled pose on the GPU while reading. A transient stream
    // must otherwise be skinned and rewritten every display tick.
    sg_buffer idle{},dynamic{};
    U32 count=0,left=0;
    float x0=0,x1=0,y0=0,y1=0;
    void load(Reader& f,bool wide){
        count=f.get<U32>(); left=f.get<U32>();
        x0=f.get<float>();x1=f.get<float>();y0=f.get<float>();y1=f.get<float>();
        check(count && count<rest.size() && x1>x0 && y1>y0 &&
              (wide ? left>=count && size_t(left)+count==rest.size() : !left));
        f.read(field,60*count);
        posed=rest;
    }
    void reach(const handset::Thumb& t,bool mirror){
        size_t first=mirror?left:0;
        if(!t.weight){
            std::copy_n(rest.data()+first,count,posed.data()+first);
            return;
        }
        float x=std::clamp(((t.x-.5f)*64.3f-x0)*4/(x1-x0),0.f,3.999f);
        float y=std::clamp(((t.y-.5f)*139.6f-y0)*5/(y1-y0),0.f,4.999f);
        int cell=int(y)*5+int(x);
        x-=int(x);y-=int(y);
        const Delta* corner[8];
        float weight[8];
        for(int i=0;i<8;i++){
            corner[i]=field.data()+(cell+(i&1)+(i&2?5:0)+(i&4?30:0))*count;
            weight[i]=t.weight*(i&1?x:1-x)*(i&2?y:1-y)*(i&4?t.press:1-t.press);
        }
        for(U32 j=0;j<count;j++){
            Vec p{},n{};
            for(int i=0;i<8;i++){
                auto d=corner[i][j];float w=weight[i];
                p=p+Vec{w*d.x,w*d.y,w*d.z};
                n=n+Vec{w*d.nx,w*d.ny,w*d.nz};
            }
            if(mirror){p.x=-p.x;n.x=-n.x;}
            auto& r=rest[first+j];
            auto& v=posed[first+j];
            v.p=r.p+p*.00001f;
            v.n=(r.n+n*(1.f/15000)).unit();
        }
    }
    void stream(Mesh& mesh,const handset::Motion& m){
        bool still=left?(!m.thumb[0].weight && !m.thumb[1].weight):
            (m.thumb[0].weight>.9999f && m.thumb[0].x>.9999f &&
             std::abs(m.thumb[0].y-.74f)<.0001f && m.thumb[0].press<.0001f);
        if(!dynamic.id)dynamic=mesh.vertices;
        if(still && idle.id){mesh.vertices=idle;return;}
        mesh.vertices=dynamic;
        reach(m.thumb[0],false);
        if(left)reach(m.thumb[1],true);
        if(still){
            sg_buffer_desc desc{};
            desc.size=posed.size()*sizeof(Vertex);
            desc.data={posed.data(),desc.size};
            idle=sg_make_buffer(desc);
            check(sg_query_buffer_state(idle)==SG_RESOURCESTATE_VALID);
            mesh.vertices=idle;
        }else mesh.stream(posed);
    }
    void release(Mesh& mesh){
        if(dynamic.id)mesh.vertices=dynamic;
        if(idle.id)sg_destroy_buffer(idle);
    }
};
