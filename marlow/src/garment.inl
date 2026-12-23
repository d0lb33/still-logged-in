// The clothes of Jules and Sam, moved by the processor: every point is stored for
// every picture of what they can do, and up to twelve pictures are mixed. Then
// what is not in the pictures: a boot that keeps its place, the upper body bent,
// an arm or a leg that goes somewhere else. As julesClothAt in the native game.
using Spin=space::Quat;
Vec turned(Spin q,Vec v){const auto p=q.act({v.x,v.y,v.z});return {p.x,p.y,p.z};}
Spin mixed(Spin a,Spin b,float t){return Spin{a.x+(b.x-a.x)*t,a.y+(b.y-a.y)*t,a.z+(b.z-a.z)*t,a.w+(b.w-a.w)*t}.unit();}
// So much of a turn.
Spin some(Spin q,float w){return mixed({},q.w<0?Spin{-q.x,-q.y,-q.z,-q.w}:q,w);}
// The shortest turn from one way to another.
Spin arc(Vec a,Vec b){
    const Vec x=a.unit(),y=b.unit();
    const float d=x.dot(y);
    if(d<-.9999f){const Vec n=x.cross(std::abs(x.z)<.9f?Vec{0,0,1}:Vec{1,0,0}).unit();return {n.x,n.y,n.z,0};}
    const Vec n=x.cross(y);
    return Spin{n.x,n.y,n.z,1+d}.unit();
}
Spin quatOf(const Frame& f){
    auto v=[](Vec q){return space::V3{q.x,q.y,q.z};};
    return space::Frame{v(f.x),v(f.y),v(f.z),{}}.turn().unit();
}
Spin swung(Spin a,Spin b,float t){
    float d=a.x*b.x+a.y*b.y+a.z*b.z+a.w*b.w;
    if(d<0){b={-b.x,-b.y,-b.z,-b.w};d=-d;}
    if(d>.9995f)return mixed(a,b,t);
    const float o=std::acos(d),s=std::sin(o),p=std::sin((1-t)*o)/s,q=std::sin(t*o)/s;
    return Spin{a.x*p+b.x*q,a.y*p+b.y*q,a.z*p+b.z*q,a.w*p+b.w*q}.unit();
}
float between(float a,float b,float x){return smooth((x-a)/(b-a));}

// How an arm or a leg goes somewhere else than in the picture: its shoulder and
// elbow there, where those go, and how the upper and the lower half turn.
struct Limb {
    bool on=false;
    Vec a,b,to,mid;
    Spin up,down;
    static Limb still(Vec a,Vec b){return {true,a,b,a,b,{},{}};}
    // a, b, e: shoulder, elbow, wrist in the picture. give: how far the shoulder may come along.
    static Limb reach(Vec a,Vec b,Vec e,Vec goal,Vec pole,float give){
        const float l1=std::sqrt((a-b).squared()),l2=std::sqrt((b-e).squared());
        Vec from=a,way=goal-a;
        float d=std::sqrt(way.squared());
        way=way*(1/std::max(d,1e-4f));
        const float gone=std::min(give,std::max(0.f,d-(l1+l2)*.985f));
        from=from+way*gone;
        d=std::min((l1+l2)*.997f,std::max(std::abs(l1-l2)+.03f,d-gone));
        const float x=(l1*l1-l2*l2+d*d)/(2*d),high=std::sqrt(std::max(0.f,l1*l1-x*x));
        Vec side=pole-way*pole.dot(way);
        side=side.squared()>1e-6f?side.unit():Vec{0,1,0};
        Limb l{true,a,b,from,from+way*x+side*high,{},{}};
        l.up=arc(b-a,l.mid-from);
        l.down=arc(turned(l.up,e-b),from+way*d-l.mid)*l.up;
        return l;
    }
    Vec end(Vec e) const {return mid+turned(down,e-b);}
    // The cloth bends round the joint, so it stays as thick as it was.
    void move(Vec& p,Vec& n,float upper,float lower) const {
        Spin q;
        if(lower<=0){q=some(up,upper);p=a+(to-a)*upper+turned(q,p-a);}
        else{
            const float same=up.x*down.x+up.y*down.y+up.z*down.z+up.w*down.w;
            q=mixed(up,same<0?Spin{-down.x,-down.y,-down.z,-down.w}:down,lower);
            p=mid+turned(q,p-b);
        }
        n=turned(q,n);
    }
};
// All that is not in the pictures.
struct Shape {
    float legs[4][4]{};     // left, right: how far that boot is from where the picture has it, and its turn; where it turns about, the knee
    bool bent=false;
    Spin spine;Vec pivot;
    Limb limbs[4];          // left arm, right arm, left leg, right leg
    float lean[2]{},shut[2]{};
};
struct Mix {int n=0,at[12]{};float w[12]{};};
struct Garment {
    int points=0,poses=0;
    U32 seen[4]{};                              // so many of the points does each version use
    std::vector<std::int16_t> frames;           // channel, picture, point
    std::vector<std::array<unsigned char,3>> on; // how much of the left leg, of the right, and which part of which arm
    std::vector<U32> hem;
    std::vector<Vec> limbs;                     // twelve joints for every picture
    float palms[2][9]{};                        // in a hand at rest: along the fingers, out of its back, its middle
    void load(Reader& file,int pictures){
        poses=pictures;
        std::memcpy(seen,file.take(sizeof seen),sizeof seen);
        file.read(limbs,size_t(poses)*12);
        std::memcpy(palms,file.take(sizeof palms),sizeof palms);
        points=int(seen[0]);
        check(points>0 && points<200000 && seen[1]<=seen[0] && seen[2]<=seen[1] && seen[3]<=seen[2]);
        file.read(on,points);
        file.read(hem,file.get<U32>());
        for(U32 i:hem)check(i<seen[3]);
    }
    // Low bytes and high bytes apart, each picture as the difference from the one before.
    void unpack(Reader& file){
        const size_t all=size_t(5)*poses*points;
        const auto* low=file.take(all);
        const auto* high=file.take(all);
        frames.resize(all);
        for(int c=0;c<5;c++)for(int k=0;k<poses;k++){
            const size_t from=(size_t(c)*poses+k)*points;
            auto* q=frames.data()+from;
            const auto* l=low+from;const auto* h=high+from;
            if(k){const auto* was=q-points;for(int i=0;i<points;i++)q[i]=std::int16_t(U32(was[i])+(U32(l[i])|U32(h[i])<<8));}
            else{U32 sum=0;for(int i=0;i<points;i++){sum+=U32(l[i])|U32(h[i])<<8;q[i]=std::int16_t(sum);}}
        }
    }
    // The first n points as they are now, in their own frame: 1/16000 m and an unfolded normal.
    void wear(const Mix& mix,const Shape& s,int begin,int n,std::int16_t* out) const {
        constexpr int most=256;
        const auto leg=[](const float* o){return o[0]*o[0]+o[1]*o[1]+o[2]*o[2]+o[3]*o[3]>1e-14f;};
        const bool legs=leg(s.legs[0]) || leg(s.legs[2]);
        const bool body=s.bent || s.limbs[0].on || s.limbs[1].on || s.limbs[2].on;
        float px[most],py[most],pz[most],nx[most],ny[most],nz[most];
        for(int from=begin;from<n;from+=most){
            const int m=std::min(most,n-from);
            for(auto* q:{px,py,pz,nx,ny,nz})std::fill_n(q,m,0.f);
            for(int k=0;k<mix.n;k++){
                if(std::abs(mix.w[k])<.0005f)continue;
                const auto* f=frames.data()+size_t(mix.at[k])*points+from;
                const size_t next=size_t(poses)*points;
                const float w=mix.w[k],a=w/16000;
                const std::int16_t *x=f,*y=f+next,*z=f+2*next,*u=f+3*next,*v=f+4*next;
                for(int i=0;i<m;i++){px[i]+=a*x[i];py[i]+=a*y[i];pz[i]+=a*z[i];}
                for(int i=0;i<m;i++){
                    const float e=u[i]*(1/32767.f),g=v[i]*(1/32767.f),h=1-std::abs(e)-std::abs(g),t=std::max(-h,0.f);
                    nx[i]+=w*(e+(e>=0?-t:t));ny[i]+=w*(g+(g>=0?-t:t));nz[i]+=w*h;
                }
            }
            if(legs || body)for(int i=0;i<m;i++){
                const auto& g=on[size_t(from+i)];
                const bool any=g[0] || g[1];
                if(!any && !body)continue;
                Vec p{px[i],py[i],pz[i]},q{nx[i],ny[i],nz[i]};
                if(legs && any)for(int k=0;k<2;k++)if(g[k]){
                    const float *o=s.legs[k*2],*a=s.legs[k*2+1];
                    const float w=g[k]/255.f,t=o[3]*w*w,c=std::cos(t),r=std::sin(t),knee=a[2]*4*w*(1-w),x=p.x-a[0],y=p.y-a[1];
                    p=p+Vec{c*x-r*y-x+std::sin(o[3]*.5f)*knee+o[0]*w,r*x+c*y-y-std::cos(o[3]*.5f)*knee+o[1]*w,o[2]*w};
                    q={c*q.x-r*q.y,r*q.x+c*q.y,q.z};
                }
                if(body)posed(p,q,g,s);
                px[i]=p.x;py[i]=p.y;pz[i]=p.z;nx[i]=q.x;ny[i]=q.y;nz[i]=q.z;
            }
            for(int i=0;i<m;i++){
                px[i]+=s.lean[0]*pz[i];py[i]+=s.lean[1]*pz[i];
                const float k=1/std::max(1e-9f,std::abs(nx[i])+std::abs(ny[i])+std::abs(nz[i]));
                const float e=nx[i]*k,g=ny[i]*k;
                const bool under=nz[i]<0;
                nx[i]=under?(1-std::abs(g))*(e>=0?1.f:-1.f):e;ny[i]=under?(1-std::abs(e))*(g>=0?1.f:-1.f):g;
            }
            const auto whole=[](float x){return std::int16_t(std::min(32767.f,std::max(-32767.f,x+(x>=0?.5f:-.5f))));};
            auto* o=out+size_t(from)*6;
            for(int i=0;i<m;i++,o+=6){
                o[0]=whole(px[i]*16000);o[1]=whole(py[i]*16000);o[2]=whole(pz[i]*16000);
                o[3]=whole(nx[i]*32767);o[4]=whole(ny[i]*32767);o[5]=0;
            }
        }
    }
    static void posed(Vec& p,Vec& n,const std::array<unsigned char,3>& g,const Shape& s){
        const bool right=g[2]>127;
        const float arm=g[2]?(right?g[2]-129:g[2]-1)/63.f:0;
        if(s.bent){
            const float w=std::max(between(-.10f,.24f,p.z-s.pivot.z),between(0,.3f,arm));
            const Spin t=some(s.spine,w);
            p=s.pivot+turned(t,p-s.pivot);n=turned(t,n);
        }
        if(arm>0 && s.limbs[right].on)s.limbs[right].move(p,n,between(.02f,.42f,arm),between(.84f,1.16f,arm));
        const float low=(g[0]+g[1])/255.f;
        if(low>0 && s.limbs[2].on){
            const float up=between(0,.26f,low),down=between(.36f,.54f,low),k=g[0]/255.f/low;
            Vec a=p,b=p,m=n,q=n;
            s.limbs[2].move(a,m,up,down);s.limbs[3].move(b,q,up,down);
            p=b+(a-b)*k;n=q+(m-q)*k;
        }
    }
};
