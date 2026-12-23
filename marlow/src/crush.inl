// Included by crash.cpp. In the order of city/Crush.swift.
namespace crash {
namespace {
int first(const Shape& s) {return s.roof.begin()->first;}
int last(const Shape& s) {return s.roof.rbegin()->first;}
}

Bones assemble(const Shape& s,float rate) {
    Bones o;
    o.shape=s;o.columns=s.columns;o.length=std::max(std::abs(s.rows.front()),std::abs(s.rows.back()));
    const int nx=s.columns,ny=int(s.rows.size());
    auto& at=o.at;
    std::map<int,int> roofAt;
    auto u=[&](int i) {return float(i)/float(nx-1)*2-1;};
    for(int j=0;j<ny;j++)for(int k=0;k<3;k++)for(int i=0;i<nx;i++) {
        float y=s.rows[j];
        // The nose and tail are rounded in plan.
        if(j==0)y+=.05f*u(i)*u(i);else if(j==ny-1)y-=.05f*u(i)*u(i);
        at.push_back({u(i)*s.half[j]*(k==0?.95f:1),y,k==0?s.low[j]:k==1?s.mid[j]:s.top[j]});
    }
    for(auto& [j,r]:s.roof) {
        roofAt[j]=int(at.size());
        for(int i=0;i<nx;i++)at.push_back({u(i)*r.z,r.x,r.y});
    }
    const int n=int(at.size());
    auto J=[&](int i,int j,int k) {
        if(k<3)return (j*3+k)*nx+i;
        const auto r=roofAt.find(j);
        return r!=roofAt.end()?r->second+i:(j*3+2)*nx+i;
    };
    const bool roofed=!s.roof.empty();
    const int ra=roofed?first(s):0,rb=roofed?last(s):0;
    auto held=[&](int j) {return j>=s.cell[0] && j<=s.cell[1];};

    for(int j=0;j<ny-1;j++)for(int k=0;k<3;k++) {
        if(k==2 && !(roofed && j>=ra-1 && j<=rb))continue;
        for(int i=0;i<nx-1;i++) {
            std::array<uint16_t,8> c;
            for(int q=0;q<8;q++)c[q]=uint16_t(J(i+(q&1),j+(q>>1&1),k+(q>>2&1)));
            o.cells.push_back(c);
        }
    }

    // Weight: the engine in the nose, people and seats in the middle, wheels at
    // their corners, the rest spread, then leaned until it balances where the car balances.
    auto& mass=o.mass;
    mass.assign(n,0);
    constexpr float people=170;
    float all=0;
    for(auto& p:at)all+=p.z>1.1f?.45f:1;
    for(int q=0;q<n;q++)mass[q]=(s.mass-s.engineMass-4*s.hubMass-people)*(at[q].z>1.1f?.45f:1)/all;
    auto load=[&](const int* rows,float kg) {
        std::vector<int> q;
        for(int j=rows[0];j<=rows[1];j++)for(int k=0;k<2;k++)for(int i=1;i<nx-1;i++)q.push_back(J(i,j,k));
        for(int i:q)mass[i]+=kg/float(q.size());
    };
    load(s.engine,s.engineMass);load(s.cell,people);
    std::vector<int> order(ny*3*nx);
    for(auto& h:s.hubs) {
        for(int q=0;q<int(order.size());q++)order[q]=q;
        std::stable_sort(order.begin(),order.end(),[&](int a,int b){return len2(at[a]-h)<len2(at[b]-h);});
        for(int q=0;q<4;q++)mass[order[q]]+=s.hubMass/4;
    }
    auto sum=[&] {float m=0;for(float q:mass)m+=q;return m;};
    for(int r=0;r<12;r++) {
        const float m=sum();
        V3 c;
        for(int q=0;q<n;q++)c+=at[q]*mass[q];
        c=c/m;
        float iy=0,iz=0;
        for(int q=0;q<n;q++){iy+=mass[q]*(at[q].y-c.y)*(at[q].y-c.y);iz+=mass[q]*(at[q].z-c.z)*(at[q].z-c.z);}
        const float ly=(s.middle.y-c.y)*m/iy,lz=(s.middle.z-c.z)*m/iz;
        for(int q=0;q<n;q++)mass[q]=std::max(1.6f,mass[q]*(1+clamp(ly*(at[q].y-c.y),-.5f,.5f))*(1+clamp(lz*(at[q].z-c.z),-.5f,.5f)));
        const float k=s.mass/sum();
        for(float& q:mass)q*=k;
    }
    o.total=sum();

    // Bars. Each gap between two rows has a strength end on; it is shared out
    // over the rails, the sills, the wings and the bonnet.
    auto& beams=o.beams;
    std::set<std::pair<int,int>> seen;
    auto bar=[&](int a,int b,float press,float pull,float give,float tear) {
        if(a==b || !seen.insert({std::min(a,b),std::max(a,b)}).second)return;
        const float l=gap(at[a],at[b]);
        if(!(l>.02f))return;
        beams.push_back({a,b,press/give,0,press,pull,l,tear}); // stiff enough to yield after `give` metres
    };
    const float sideways=26000*s.across;
    // Doors have no beam in them: an old saloon. The pillar between them holds, the sill holds more.
    const int pillar=(s.cell[0]+s.cell[1])/2;
    constexpr float soft=.35f;
    auto leaf=[&](int i,int j) {return (i==0 || i==nx-1) && j>s.cell[0] && j<s.cell[1] && j!=pillar;};
    for(int j=0;j<ny;j++) {
        const bool in=held(j);
        const float hard=in?2.6f:j<s.cell[0]?.55f+.35f*float(j)/float(std::max(1,s.cell[0])):.6f;
        // Across and up, in this row: doors and wings give first, the floor and
        // the tunnel hold; the beams behind the bumpers do not let themselves be pulled apart.
        const float beam=j==1 || j==ny-2?3:1,lump=j>=s.engine[0] && j<=s.engine[1]?4:1;
        for(int k=0;k<3;k++)for(int i=0;i<nx-1;i++) {
            const float level=k==0?1.1f:k==1?.8f:.5f;
            const float p=sideways*hard*level*(i>0 && i<nx-2?lump:in?(k>0 && leaf(i==0?0:nx-1,j)?.03f*soft:.05f):.28f);
            bar(J(i,j,k),J(i+1,j,k),p,std::max(p*1.5f,30000.f)*(k<2?beam:1),.010f,.6f);
        }
        for(int k=0;k<2;k++)for(int i=0;i<nx;i++) {
            const float q=leaf(i,j)?.25f*soft:1;
            bar(J(i,j,k),J(i,j,k+1),14000*hard*q,20000*hard*q,.008f,.8f);
            if(i+1<nx) {
                const float p=in && (i==0 || i==nx-2)?3000*s.across*(leaf(i==0?0:nx-1,j)?soft:1):7000*hard;
                bar(J(i,j,k),J(i+1,j,k+1),p,9000*hard,.010f,.9f);
                bar(J(i+1,j,k),J(i,j,k+1),p,9000*hard,.010f,.9f);
            }
        }
        if(j+1>=ny)continue;
        // End on.
        const float f=s.crush[j];
        const bool whole=in && held(j+1);
        std::vector<float> w(3*nx);
        float all=0;
        for(int q=0;q<3*nx;q++) {
            const int k=q/nx;
            const float e=std::abs(u(q%nx));
            const bool rail=std::abs(e-.5f)<.1f || (nx<5 && e<.1f),edge=e>.9f;
            w[q]=k==0?(rail?2.4f:edge?1.6f:.9f):k==1?(rail?3.f:edge?1.8f:1.5f):(edge?1.3f:.5f);
            all+=w[q];
        }
        for(int k=0;k<3;k++)for(int i=0;i<nx;i++) {
            const float p=f*.72f*w[k*nx+i]/all;
            const bool door=whole && k>0 && (i==0 || i==nx-1); // a door is hung in its frame, not welded to it
            bar(J(i,j,k),J(i,j+1,k),p,door?22000*s.across*soft:p*1.25f,whole?.008f:.012f,.55f);
        }
        // Leaning ones, in the flats: they keep it square, and carry what is left.
        const float d=f*.28f/float(8*nx-4)*2.2f;
        for(int k=0;k<3;k++)for(int i=0;i<nx-1;i++) {
            const float level=k==0?4000.f:k==1?2200.f:1500.f;
            const float p=whole && (i==0 || i==nx-2)?std::min(d,level*s.across):d; // but a door is not a brace
            bar(J(i,j,k),J(i+1,j+1,k),p,p*1.3f,.012f,.7f);
            bar(J(i+1,j,k),J(i,j+1,k),p,p*1.3f,.012f,.7f);
        }
        for(int k=0;k<2;k++)for(int i=0;i<nx;i++) {
            const float p=whole && (i==0 || i==nx-1)?std::min(d,9000*s.across*soft):d;
            bar(J(i,j,k),J(i,j+1,k+1),p,p*1.3f,.012f,.7f);
            bar(J(i,j+1,k),J(i,j,k+1),p,p*1.3f,.012f,.7f);
        }
    }
    // The roof on its pillars.
    if(roofed) {
        for(auto& [j,r]:s.roof) {
            for(int i=0;i<nx;i++)bar(J(i,j,2),J(i,j,3),i==0 || i==nx-1?34000:7000,36000,.010f,.9f);
            for(int i=0;i<nx-1;i++) {
                bar(J(i,j,3),J(i+1,j,3),16000,22000,.010f,.8f);
                bar(J(i,j,2),J(i+1,j,3),14000,16000,.010f,.9f);
                bar(J(i+1,j,2),J(i,j,3),14000,16000,.010f,.9f);
            }
        }
        for(int j=ra-1;j<=rb;j++)for(int i=0;i<nx;i++) {
            const bool edge=i==0 || i==nx-1;
            bar(J(i,j,3),J(i,j+1,3),edge?46000:15000,edge?46000:18000,.010f,.9f);
            bar(J(i,j,2),J(i,j+1,3),15000,18000,.010f,.9f);
            bar(J(i,j+1,2),J(i,j,3),15000,18000,.010f,.9f);
            if(i+1<nx) {
                bar(J(i,j,3),J(i+1,j+1,3),9000,12000,.010f,.9f);
                bar(J(i+1,j,3),J(i,j+1,3),9000,12000,.010f,.9f);
            }
        }
    }
    // Never stiffer than a step of time can follow, all the bars at one joint taken
    // together: otherwise the crash would make energy out of nothing.
    std::vector<float> stiff(n),most(n),slow(n);
    for(auto& q:beams){stiff[q.a]+=q.k;stiff[q.b]+=q.k;}
    for(int q=0;q<n;q++)most[q]=std::min(1.f,.7f*mass[q]*rate*rate/stiff[q]);
    for(auto& q:beams) {
        q.k*=std::min(most[q.a],most[q.b]);
        q.c=.24f*std::sqrt(q.k*std::min(mass[q.a],mass[q.b])/2);
        slow[q.a]+=q.c;slow[q.b]+=q.c;
    }
    for(auto& q:beams)q.c*=std::min(1.f,std::min(.45f*mass[q.a]*rate/slow[q.a],.45f*mass[q.b]*rate/slow[q.b]));

    // Outlines: along the nose from the right to the left, down the left side, along the tail, up the right side.
    for(int k=0;k<3;k++) {
        std::vector<int32_t> r;
        for(int i=0;i<nx;i++)r.push_back(J(i,0,k));
        for(int j=1;j<ny;j++)r.push_back(J(nx-1,j,k));
        for(int i=nx-2;i>=0;i--)r.push_back(J(i,ny-1,k));
        for(int j=ny-2;j>0;j--)r.push_back(J(0,j,k));
        o.rings.push_back(r);
    }
    for(int k=0;k<2;k++) {
        for(int j=1;j<=s.cell[0];j++){std::vector<int32_t> r;for(int i=0;i<nx;i++)r.push_back(J(i,j,k));o.inner.push_back(r);}
        for(int j=s.cell[1];j<ny-1;j++){std::vector<int32_t> r;for(int i=nx-1;i>=0;i--)r.push_back(J(i,j,k));o.inner.push_back(r);}
        if(nx<4)continue;
        std::vector<int32_t> a,b;
        for(int j=s.cell[0];j<=s.cell[1];j++)a.push_back(J(nx-2,j,k));
        for(int j=s.cell[1];j>=s.cell[0];j--)b.push_back(J(1,j,k));
        o.inner.push_back(a);o.inner.push_back(b);
    }
    std::set<int32_t> skin;
    for(auto& r:o.rings)skin.insert(r.begin(),r.end());
    for(auto& [j,r]:s.roof)for(int i=0;i<nx;i++)skin.insert(J(i,j,3));
    o.skin.assign(skin.begin(),skin.end());
    for(int j=s.cell[0];j<=s.cell[1];j++)for(int k=0;k<2;k++)for(int i=0;i<nx;i++)o.core.push_back(J(i,j,k));
    o.reach.resize(n);
    for(int i=0;i<n;i++)o.reach[i]=at[i].z>1.1f?.55f:1.7f;
    float m=0;
    for(int i:o.core){o.reach[i]=s.cabin;o.coreMiddle+=at[i]*mass[i];m+=mass[i];}
    o.coreMiddle=o.coreMiddle/m;
    return o;
}

const Bones& halden() {
    static const Bones bones=[] {
        Shape s;
        s.rows={-2.385f,-2.17f,-1.86f,-1.52f,-1.14f,-.74f,-.24f,.26f,.74f,1.18f,1.56f,1.88f,2.18f,2.385f};
        s.half={.80f,.86f,.865f,.865f,.865f,.865f,.865f,.865f,.865f,.865f,.865f,.86f,.85f,.80f};
        s.low={.36f,.24f,.20f,.19f,.18f,.18f,.18f,.18f,.18f,.18f,.20f,.22f,.26f,.36f};
        s.mid={.48f,.52f,.53f,.54f,.54f,.54f,.54f,.54f,.54f,.54f,.54f,.54f,.53f,.48f};
        s.top={.60f,.80f,.86f,.89f,.91f,.93f,.93f,.93f,.93f,.93f,.93f,.92f,.90f,.60f};
        s.roof={{6,{-.12f,1.36f,.62f}},{7,{.30f,1.42f,.63f}},{8,{.76f,1.42f,.62f}},{9,{1.10f,1.37f,.61f}}};
        s.crush={90000,190000,300000,440000,650000,2000000,2200000,2200000,1900000,700000,400000,240000,90000};
        s.cell[0]=5;s.cell[1]=9;
        s.mass=1340;s.middle={0,-.13f,.53f};
        s.engine[0]=2;s.engine[1]=4;s.engineMass=190;
        s.hubs[0]={.71f,-1.43f,.31f};s.hubs[1]={-.71f,-1.43f,.31f};s.hubs[2]={.71f,1.22f,.31f};s.hubs[3]={-.71f,1.22f,.31f};
        return assemble(s,rate);
    }();
    return bones;
}

// Three joints across, and somebody sits in them, so that less of the cabin gives.
std::map<std::string,Shape> traffic(const std::vector<unsigned char>& data) {
    std::map<std::string,Shape> out;
    std::istringstream in(std::string(data.begin(),data.end()));
    in.imbue(std::locale::classic());
    std::string word;
    int many=0;
    if(!(in>>word>>many) || word!="frames" || many<0 || many>100)return out;
    for(int f=0;f<many;f++) {
        Shape s;
        int n=0,roofs=0;
        if(!(in>>word>>n>>s.mass>>s.cell[0]>>s.cell[1]>>roofs) || n<4 || n>64 || roofs<0 || roofs>n)return out;
        for(auto* list:{&s.rows,&s.half,&s.low,&s.mid,&s.top}){list->resize(n);for(float& x:*list)in>>x;}
        for(int r=0;r<roofs;r++){int j=0;V3 q;in>>j>>q.x>>q.y>>q.z;s.roof[j]=q;}
        for(auto& h:s.hubs)in>>h.x>>h.y>>h.z;
        if(!in)return out;
        const float k=s.mass/1340;
        const int a=s.cell[0],b=s.cell[1];
        if(!(n<=16 && a>=3 && b<n-1))continue;
        constexpr float nose[]={90000,210000,370000,600000},tail[]={90000,240000,400000,600000};
        for(int j=0;j<n-1;j++)s.crush.push_back((j<a?nose[std::max(0,std::min(3,3-(a-1-j)))]:j<b?2000000.f:tail[std::min(3,n-2-j)])*k);
        const float y=(s.hubs[0].y+s.hubs[2].y)/2;
        s.across=std::max(1.f,std::sqrt(k));
        s.middle={0,y-.05f,s.mid[a]+.02f};
        s.engine[0]=1;s.engine[1]=std::min(3,a-1);s.engineMass=s.mass*.14f;
        s.columns=3;s.hubMass=std::min(300.f,s.mass*.026f);s.cabin=.18f;
        out[word]=s;
    }
    return out;
}

// The value `f` gives each joint, between the eight round p.
template<class F> static V4 between(const Bones& bones,V3 p,F&& f) {
    const Shape& s=bones.shape;
    const int nx=bones.columns,ny=int(s.rows.size());
    const bool roofed=!s.roof.empty();
    const int from=roofed?first(s):0,to=roofed?last(s):0;
    int j=0;
    while(j<ny-2 && p.y>s.rows[j+1])j++;
    const float y=clamp((p.y-s.rows[j])/(s.rows[j+1]-s.rows[j]),0,1);
    auto over=[&](int q)->const V3* {const auto r=s.roof.find(q);return r==s.roof.end()?nullptr:&r->second;};
    float zs[4],ws[4];
    const V3 *a=over(j),*b=over(j+1);
    const float za[4]={s.low[j],s.mid[j],s.top[j],a?a->y:s.top[j]+.001f},zb[4]={s.low[j+1],s.mid[j+1],s.top[j+1],b?b->y:s.top[j+1]+.001f};
    const float wa[4]={s.half[j]*.95f,s.half[j],s.half[j],a?a->z:s.half[j]},wb[4]={s.half[j+1]*.95f,s.half[j+1],s.half[j+1],b?b->z:s.half[j+1]};
    for(int i=0;i<4;i++){zs[i]=za[i]*(1-y)+zb[i]*y;ws[i]=wa[i]*(1-y)+wb[i]*y;}
    const bool roof=roofed && j>=from-1 && j<=to;
    const int k=p.z<zs[1]?0:p.z<zs[2] || !roof?1:2;
    const float h=clamp((p.z-zs[k])/std::max(zs[k+1]-zs[k],1e-3f),0,1);
    const float u=(clamp(p.x/std::max(ws[k]*(1-h)+ws[k+1]*h,.05f),-1,1)*.5f+.5f)*float(nx-1);
    const int i=std::min(int(u),nx-2);
    const float x=u-float(i);
    V4 o;
    for(int c=0;c<8;c++) {
        const int e=c&1,r=c>>1&1,d=c>>2,J=j+r,K=k+d;
        const int n=K<3?(J*3+K)*nx+i+e:!s.roof.count(J)?(J*3+2)*nx+i+e:ny*3*nx+(J-from)*nx+i+e;
        o+=f(n)*((e==1?x:1-x)*(r==1?y:1-y)*(d==1?h:1-h));
    }
    return o;
}

Crush::Crush(const Bones& b):bones(b),n(int(b.at.size())),count(int(b.beams.size())) {
    rest.reserve(n);
    for(auto& p:b.at)rest.push_back({p,0});
    rub.assign(n,0);
    x.resize(n);v.resize(n);f.resize(n);
    lay();
}
void Crush::lay() {
    bars.clear();bars.reserve(count);
    for(auto& q:bones.beams)bars.push_back({q.a,q.b,q.k,q.c,q.press,q.pull,q.length,q.tear,q.length,false});
}
void Crush::mend() {
    awake=false;version=0;torn=0;folded=struck=peak=scraped=0;
    for(int i=0;i<n;i++){rest[i]={bones.at[i],0};rub[i]=0;}
    lay();
}

// MARK: from a stiff car to a soft one, and back

void Crush::wake(V3 p,Quat q,V3 u,V3 w,float hard) {
    tough=toughness(hard);awake=true;calm=age=up=peak=struck=0;struckAt={};
    home={std::round(p.x),std::round(p.y),std::round(p.z)};
    const V3 c=p-home,m=bones.shape.middle;
    for(int i=0;i<n;i++) {
        const V3 r=q.act(rest[i].xyz()-m);
        x[i]={c+r,rest[i].w};
        v[i]={u+cross(w,r),1/bones.mass[i]};
    }
    pose=q;place=p;velocity=u;turning=w;
}
void Crush::push(V3 du,V3 dw) {
    if(!(len2(du)+len2(dw)>1e-14f))return;
    V3 c;
    for(int i=0;i<n;i++)c+=spot(i)*bones.mass[i];
    c=c/bones.total;
    for(int i=0;i<n;i++)v[i]+=V4(du+cross(dw,spot(i)-c),0);
}
// The stiff part's own place, way and speed.
void Crush::read(float dt) {
    V3 c,u;
    float m=0;
    for(int i:bones.core){const float k=bones.mass[i];c+=spot(i)*k;u+=speed(i)*k;m+=k;}
    c=c/m;u=u/m;
    // Turn the last answer until it fits (Mueller and others, 2016).
    V3 A[3],L,I[3];
    for(int i:bones.core) {
        const float k=bones.mass[i];
        const V3 r=spot(i)-c,s=bones.at[i]-bones.coreMiddle;
        const float d=dot(r,r);
        A[0]+=r*(k*s.x);A[1]+=r*(k*s.y);A[2]+=r*(k*s.z);
        L+=cross(r,speed(i)-u)*k;
        I[0]+=(V3(d,0,0)-r*r.x)*k;I[1]+=(V3(0,d,0)-r*r.y)*k;I[2]+=(V3(0,0,d)-r*r.z)*k;
    }
    for(int k=0;k<4;k++) {
        const V3 X=pose.act({1,0,0}),Y=pose.act({0,1,0}),Z=pose.act({0,0,1});
        const V3 top=cross(X,A[0])+cross(Y,A[1])+cross(Z,A[2]);
        const V3 w=top/(std::abs(dot(X,A[0])+dot(Y,A[1])+dot(Z,A[2]))+1e-9f);
        const float l=len(w);
        if(l<1e-6f)break;
        pose=(Quat::about(l,w/l)*pose).unit();
    }
    const V3 was=velocity,arm=pose.act(bones.shape.middle-bones.coreMiddle);
    const V3 p=cross(I[1],I[2]),q=cross(I[2],I[0]),r=cross(I[0],I[1]); // rows of the inverse, but for the determinant
    turning=V3(dot(p,L),dot(q,L),dot(r,L))/dot(I[0],p);
    place=home+c+arm;
    velocity=u+cross(turning,arm);
    peak=std::max(peak,len(velocity-was)/std::max(dt,1e-5f));
}
// The present shape in the car's own space, for the picture and for later.
void Crush::note() {
    const Quat back=pose.back();
    const V3 at=place-home,m=bones.shape.middle;
    V3 lost;
    bool caught=false;
    for(int i=0;i<n;i++) {
        V3 l=back.act(spot(i)-at)+m;
        // However bad it was: nothing leaves the car, and the part that holds, holds.
        const V3 from=bones.at[i],far=l-from;
        const float d=len(far),most=bones.reach[i];
        if(d>most) {
            l=from+far*(most/d);
            const V3 r=pose.act(l-m),own=velocity+cross(turning,r);
            lost+=(speed(i)-own)*bones.mass[i];caught=true;
            x[i]={at+r,x[i].w};v[i]={own,v[i].w};
        }
        rest[i]={l,std::min(x[i].w,1.5f)};
    }
    if(caught) {
        // What it was still carrying goes into the whole car, and the bars there forget the stretch: nothing comes from nothing.
        const V4 all(lost/bones.total,0);
        for(int i=0;i<n;i++)v[i]+=all;
        for(auto& q:bars)
            if(gap(rest[q.a].xyz(),bones.at[q.a])>bones.reach[q.a]*.999f || gap(rest[q.b].xyz(),bones.at[q.b])>bones.reach[q.b]*.999f)
                q.now=std::max(gap(spot(q.a),spot(q.b)),.01f);
    }
    version++;
}
// After a tick. Once nothing moves inside any more it keeps its shape and goes to
// sleep: from there on it is a stiff car again, with another outline.
void Crush::ease(float dt) {
    age+=dt;up+=dt;
    float loud=0;
    const V3 at=place-home;
    for(int i=0;i<n;i++)loud=std::max(loud,len2(speed(i)-velocity-cross(turning,spot(i)-at)));
    calm=up>5 || loud<(up>3?4:age>.8f?.6f:.09f)?calm+dt:0;
    if(age>.8f)for(int i=0;i<n;i++) // it has had its time: what still trembles is stilled
        v[i]+=V4(velocity+cross(turning,spot(i)-at)-speed(i),0)*.04f;
    note();
    if(!(calm>.12f))return;
    V3 u;
    for(int i=0;i<n;i++)u+=speed(i)*bones.mass[i];
    velocity=u/bones.total;
    awake=false;
}
// Something outside pushed joint i with j N s, while it slid past at l m/s.
void Crush::felt(int i,float j,float l) {
    struckAt=(struckAt*struck+point(i)*j)/std::max(struck+j,1e-6f);
    struck+=j;scraped=std::max(scraped,l);
    rub[i]=std::min(1.5f,rub[i]+j/220*(.25f+std::min(l,8.f)*.14f));
}
V4 Crush::moved(V3 p) const {return between(bones,p,[&](int i){return rest[i]-V4(bones.at[i],0);});}
float Crush::rubbed(V3 p) const {return between(bones,p,[&](int i){return V4(rub[i],0,0,0);}).x;}
// How far the outline has been pushed at half height, at a place on it in the car's
// own space. For the stiff car, which has to fit where the bent one stood.
V2 Crush::pushed(V2 p) const {
    const auto& r=bones.rings[1];
    float best=1e30f;
    V2 out;
    int a=r.back();
    for(int b:r) {
        const V3 A=bones.at[a],B=bones.at[b];
        const V2 e=(B-A).plan(),d=p-A.plan();
        const float t=clamp(dot(d,e)/len2(e),0,1),q=len2(d-e*t);
        if(q<best){best=q;out=((rest[a].xyz()-A)*(1-t)+(rest[b].xyz()-B)*t).plan();}
        a=b;
    }
    return out;
}
// How much shorter it has become, in front and behind, where it still reaches furthest.
V2 Crush::shorter() const {
    if(!version)return {};
    const int nx=bones.columns,ny=int(bones.shape.rows.size())-1;
    auto least=[&](int j,float s) {
        float m=1e30f;
        for(int k=0;k<2;k++)for(int i=0;i<nx;i++){const int q=(j*3+k)*nx+i;m=std::min(m,s*(rest[q].y-bones.at[q].y));}
        return m;
    };
    return {std::max(0.f,least(0,1)),std::max(0.f,least(ny,-1))};
}
bool Crush::fine() const {
    for(int i=0;i<n;i++)if(!(len2(spot(i))<4e4f && len2(speed(i))<2.5e4f))return false;
    return true;
}

// MARK: metal

// One small step of the bars: what they push and pull, and what gives.
void Crush::strain(float h) {
    V4 *X=x.data(),*V=v.data(),*F=f.data();
    std::fill(f.begin(),f.end(),V4());
    float work=0;
    for(auto& bar:bars) {
        const int a=bar.a,b=bar.b;
        const float k=bar.k;
        V3 d(X[b].x-X[a].x,X[b].y-X[a].y,X[b].z-X[a].z);
        const float l=std::max(len(d),1e-4f);
        d=d/l;
        const V3 u(V[b].x-V[a].x,V[b].y-V[a].y,V[b].z-V[a].z);
        float now=bar.now,e=k*(l-now);
        const float length=bar.length,press=bar.press*tough,pull=bar.pull*tough;
        if(e<-press) {
            // Folded short. It gives most at first, and gets hard when there is little left to fold.
            const float s=std::max(0.f,1-now/length),firm=press*(s<.5f?1+.35f*s:1.175f+16*(s-.5f)*(s-.5f)/std::max(.06f,1-s));
            if(e<-firm) {
                const float to=std::max(l+firm/k,length*.12f),worked=std::max(0.f,now-to);
                work+=firm*worked;
                X[a].w+=worked/length*.22f;X[b].w+=worked/length*.22f;
                now=std::min(now,to);bar.now=now;
                e=std::max(k*(l-now),-firm*3);
            }
        } else if(e>pull) {
            const float s=std::max(0.f,now/length-1),firm=pull*(1+.8f*std::min(s,.6f));
            if(e>firm) {
                const float to=std::min(l-firm/k,length*2.1f); // torn metal hangs on by its skin: nothing ever gets further than this from its neighbours
                work+=firm*std::max(0.f,to-now);
                const float worked=std::max(0.f,to-now)/length*.22f;
                X[a].w+=worked;X[b].w+=worked;
                now=to;bar.now=now;e=std::min(k*(l-now),firm*4);
                if(now>length*(1+bar.tear) && !bar.split){bar.split=true;torn++;bar.pull*=.3f;}
            }
        }
        const V3 g=d*(e+clamp(bar.c*dot(u,d),-press*.35f,press*.35f));
        F[a].x+=g.x;F[a].y+=g.y;F[a].z+=g.z;
        F[b].x-=g.x;F[b].y-=g.y;F[b].z-=g.z;
    }
    folded+=work;
    for(int i=0;i<n;i++){const float m=V[i].w*h;V[i].x+=F[i].x*m;V[i].y+=F[i].y*m;V[i].z+=F[i].z*m;}
}
float Crush::stored() const {
    float e=0;
    for(auto& q:bars) {
        const float l=gap(spot(q.a),spot(q.b))-q.now,m=4.2f*(l>0?q.pull:q.press),s=std::min(std::abs(l),m/q.k);
        e+=.5f*q.k*s*s+m*(std::abs(l)-s);
    }
    return e;
}
float Crush::energy() const {
    float e=0;
    for(int i=0;i<n;i++)e+=.5f*bones.mass[i]*len2(speed(i));
    return e;
}
}
