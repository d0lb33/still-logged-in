// Metal that has been in a crash: game3d/Engine/Bent.h and Bent.metal. The
// native game writes the folded mesh with a compute kernel. Here two small
// passes do it, because not every backend has one: `bend_points` draws the
// car's own points, each into the texel that holds how far it has gone, and
// `bend_skin` writes the skin laid flat in six sheets. They run only when
// the metal moves; bent_skin.glsl looks both up. Part of vehicles.glsl.
@block bend_sums
layout(binding=BEND_SLOT) uniform BEND_FRAME {
    vec4 row[16];        // of each row: y, and half the width low, middle and top
    vec4 tall[16];       // height low, middle, top, roof
    vec4 wide[16];       // x: half the width of the roof there
    vec4 info;           // rows, columns, first and last row with a roof
    vec4 lock[2];        // the bonnet: how far its lock went in the middle, and how much more for each metre to the left
    vec4 hinge[2];       // and its hinges. lock[0].w: seed, lock[1].w and hinge[0].w: whether it moved
    vec4 box;            // the skin laid flat: how long, how wide, where its sides begin, how high they are
    vec4 look;           // how high front and back are; 1: the player's own car; from which y on something faces front or back; where up begins
    vec4 arch;           // the front axle: y, z; half the width of the body
    vec4 pane;           // glass: lowest, the windscreen's last y, half its width
    vec4 to;             // the car's line among the joints; which sheet; the target's upside, 1/size of the target
    vec4 size;
};
layout(binding=BEND_SLOT) uniform texture2D BEND_JOINTS; // two for each joint: where it went, how much it was worked; shorter along, across, rubbed, moved
layout(binding=BEND_SLOT) uniform sampler BEND_EXACT;

float sat(float a){return clamp(a,0.,1.);}
vec4 jointAt(int k,int part){return texelFetch(sampler2D(BEND_JOINTS,BEND_EXACT),ivec2(k*2+part,int(to.x)),0);}
struct Spot {int j,k,i;vec3 f;};
Spot spotOf(vec3 p){
    Spot s;
    int rows=int(info.x),nx=int(info.y);
    s.j=0;
    for(int n=0;n<16 && s.j<rows-2 && p.y>row[s.j+1].x;n++)s.j++;
    s.f.y=sat((p.y-row[s.j].x)/max(row[s.j+1].x-row[s.j].x,1e-4));
    vec4 z=mix(tall[s.j],tall[s.j+1],s.f.y),w=vec4(mix(row[s.j].yzw,row[s.j+1].yzw,s.f.y),mix(wide[s.j].x,wide[s.j+1].x,s.f.y));
    bool roof=float(s.j)>=info.z-1. && float(s.j)<=info.w;
    s.k=p.z<z.y?0:p.z<z.z || !roof?1:2;
    s.f.z=sat((p.z-z[s.k])/max(z[s.k+1]-z[s.k],1e-3));
    float half_=mix(w[s.k],w[s.k+1],s.f.z),u=clamp(p.x/max(half_,.05),-1.,1.)*.5+.5;
    float x=u*float(nx-1);
    s.i=min(int(x),nx-2);
    s.f.x=x-float(s.i);
    s.f=mix(s.f,s.f*s.f*(3.-2.*s.f),.85); // sheet metal does not kink where the frame has its joints: the creases are foldAt's
    return s;
}
int jointOf(int i,int j,int k){
    int nx=int(info.y);
    if(k<3)return (j*3+k)*nx+i;
    if(float(j)<info.z || float(j)>info.w)return (j*3+2)*nx+i;
    return int(info.x)*3*nx+(j-int(info.z))*nx+i;
}
void bentAt(vec3 p,out vec4 off,out vec4 worn){
    Spot s=spotOf(p);
    off=vec4(0.);worn=vec4(0.);
    for(int c=0;c<8;c++){
        int a=c&1,b=(c>>1)&1,d=c>>2;
        float w=(a==1?s.f.x:1.-s.f.x)*(b==1?s.f.y:1.-s.f.y)*(d==1?s.f.z:1.-s.f.z);
        int n=jointOf(s.i+a,s.j+b,s.k+d);
        off+=jointAt(n,0)*w;worn+=jointAt(n,1)*w;
    }
}
vec3 goneAt(vec3 p){vec4 off,worn;bentAt(p,off,worn);return off.xyz;}
// Has one of the joints round this place moved since it was last written? 1: the points, 2: the sheets.
bool stirred(vec3 p,int bit){
    Spot s=spotOf(p);
    int all=0;
    for(int c=0;c<8;c++)all|=int(jointAt(jointOf(s.i+(c&1),s.j+((c>>1)&1),s.k+(c>>2)),1).w+.5);
    return (all&bit)!=0;
}
@include_block bent_noise
// A sheet that gets shorter has to go somewhere: it stands up in folds, steep
// and nearly straight between crests that are bent, not broken.
float pleat(float x){return asin(.975*sin(x*6.28318531))/1.3467;}
float over(float x,float s){return .5*(x+sqrt(x*x+s*s))-.5*s*exp(-x*x/(s*s));}
// Which way the skin can give at a place: up on top, sideways on the flanks.
// Depends on nothing but the place, so that two panels that meet stay together.
vec3 outward(vec3 p){
    float x=p.x/arch.z,z=max((p.z-.50)/(look.w-.50),0.);
    return normalize(vec3(x*(.15+abs(x*x*x)),0.,.12+z*z));
}
float topAt(float y){return .848+.086*(y+2.);}
// How high the folds stand here. One or two large ones that run askew and die
// away, small creases only where it was pressed hardest. edge: how near a crest is.
float foldAt(vec3 p,vec4 worn,out float edge){
    float c=sat(worn.x),d=sat(worn.y),along=p.y,across=abs(p.x)+(p.z-.5)*.8;
    float bend=bentNoise(vec2(p.x*1.9+7.,p.z*2.7+along*1.3))-.5,h=0.;
    edge=0.;
    if(c>.004){
        float s=1.-c,deep=sqrt(max(0.,1.-s*s)); // the height that keeps its length
        float there=smoothstep(.22,.62,bentNoise(vec2(along*2.4+9.,across*2.1+p.x*1.7))),big=pleat(along/.41+across*.62+bend*1.3);
        h+=big*.41*.25*deep*.58*(.22+.78*there);
        float hard=smoothstep(.20,.50,c)*smoothstep(.45,.72,bentNoise(vec2(along*4.1+3.,across*3.3+p.x))),fine=pleat(along/.145-across*1.9+bend*2.6);
        h+=fine*.145*.25*deep*.36*hard;
        edge=max(smoothstep(.80,1.,abs(big))*there,smoothstep(.82,1.,abs(fine))*hard*.7);
    }
    if(d>.004){float s=1.-d,w=across/.31+along*.8+bend;h+=sin(w*6.28318531)*.024*sqrt(max(0.,1.-s*s));}
    h*=1.-.75*(1.-smoothstep(.36,.50,length(vec2(p.y-arch.x,p.z-arch.y))))*step(arch.z*.52,abs(p.x)); // a wheel arch is a stiff edge, turned in twice
    if(look.y<.5)h*=1.-.8*smoothstep(pane.x,pane.x+.12,p.z)*step(arch.w,p.y); // pillars and window frames are box sections: they lean, they do not pleat
    h+=(bentNoise(vec2(along,across)*7.)-.5)*.016*sat(sat(worn.w)*1.6); // dents of no particular kind
    return h;
}

// The bonnet is one stiff sheet, held in front by its lock and at the back by
// its hinges. Pushed together it keeps its length: it breaks along a ridge into
// flat pieces, and what is too long for that crumples behind the lock.
const float LOCK=-2.10,HINGE=-.70;
struct Fold {vec2 a,top,b;float less_,spare,zone,ridge,l1,full;}; // at one place across, from the side: lock, ridge, hinges
Fold foldOf(float side){
    Fold o;
    float x=side*.75,hit=lock[1].y>0.?1.:-1.;
    vec2 a0=vec2(LOCK,topAt(LOCK)),b0=vec2(HINGE,topAt(HINGE));
    o.a=a0+(lock[0].xyz+lock[1].xyz*x).yz;o.b=b0+(hinge[0].xyz+hinge[1].xyz*x).yz;
    o.full=length(b0-a0);
    float now=min(distance(o.a,o.b),o.full),cap=.23+.04*side*hit;
    o.less_=o.full-now;
    float q=min(1.,sqrt(now*now+4.*cap*cap)/o.full);
    o.spare=(1.-q)*o.full;o.zone=max(.66,o.spare*1.9);
    o.ridge=(.57+(bentHash(vec2(side*3.7+1.,lock[0].w*17.))-.5)*.13)*o.full;
    o.l1=max(o.ridge-o.spare,.08);
    float l2=o.full-o.ridge,d=max(now,abs(o.l1-l2)+.01),c=clamp((o.l1*o.l1+d*d-l2*l2)/(2.*o.l1*d),-1.,1.),s=sqrt(max(0.,1.-c*c))*smoothstep(0.,.05,o.less_);
    vec2 e=(o.b-o.a)/max(length(o.b-o.a),1e-3);
    o.top=o.a+(e*c+vec2(-e.y,e.x)*s)*o.l1;
    return o;
}
vec3 plateAt(vec3 p,out float crease){
    // Worked out at a few places across; between them the sheet turns gently from one to the next.
    float x=p.x,side=clamp(x/.75,-1.07,1.07),seed=lock[0].w,t=(p.y-LOCK)/(HINGE-LOCK);
    vec2 at_=side<-.44?vec2(-1.08,-.44):side<.10?vec2(-.44,.10):side<.52?vec2(.10,.52):vec2(.52,1.08);
    float m=(side-at_.x)/(at_.y-at_.x);
    m=mix(m,m*m*(3.-2.*m),.75);
    Fold u=foldOf(at_.x),v=foldOf(at_.y);
    float full=u.full,w=t*full,less_=mix(u.less_,v.less_,m),spare=mix(u.spare,v.spare,m),zone=mix(u.zone,v.zone,m),l1=mix(u.l1,v.l1,m),ridge=mix(u.ridge,v.ridge,m);
    vec2 a=mix(u.a,v.a,m),top=mix(u.top,v.top,m),b=mix(u.b,v.b,m);
    float up0=p.z-mix(topAt(LOCK),topAt(HINGE),t),k=smoothstep(.012,.05,less_);
    float hurt=sat(abs(lock[1].y)*3.),hit=lock[1].y>0.?1.:-1.;
    float wide_=w-spare*clamp(w/zone,0.,1.);
    // The ridge is a bend with a radius, not an edge: a short arc from one flat to the other.
    const float R=.028;
    vec2 da=(top-a)/l1,db=(b-top)/max(full-ridge,1e-3),dir=da,at=a+da*wide_;
    float past=wide_-l1;
    if(past>R){dir=db;at=top+db*past;}
    else if(past>-R){float q=(past+R)/(2.*R);at=mix(mix(top-da*R,top,q),mix(top,top+db*R,q),q);dir=mix(da,db,q);}
    crease=k*(1.-smoothstep(0.,.022,abs(past)))*.8;
    float lift=0.,f=past/full;
    for(int j=0;j<2;j++){ // two shallow dents on the ridge, where it could not make up its mind
        float n=float(j),r=bentHash(vec2(n*7.1+2.,seed*13.)),c=-.40+n*.80+(r-.5)*.30,g=sat(1.-length(vec2((f-.03)/(.09+.05*r),(side-c)/(.24+.16*r))));
        lift-=g*g*(3.-2.*g)*(.020+.020*r);
    }
    float slant=hit*side-.10-(w/ridge-.30)*.9; // the corner that was struck is folded down along a slant
    lift-=over(slant,.10)*.075*hurt*(1.-smoothstep(ridge*.7,ridge,w));
    float press=abs(x)-(.325+(p.y+2.2)*.085); // the stamped line is the weakest: outside it the sheet hangs a little
    lift-=over(press,.03)*.11*sat(1.-abs(f)*1.6);
    lift+=over(t-.84,.03)*full*.30*(1.-min(abs(side),1.))*sat(less_*5.); // the back edge bows up between its hinges
    if(spare>.004){
        // What is too long stands up in two buckles: the first at the corner that was struck,
        // the second further back and mostly on the other side. They run askew and die away.
        float s=side*hit,wave=bentNoise(vec2(side*1.6+5.,w*2.+seed*9.))-.5,ends=smoothstep(0.,.10,w);
        vec2 c=vec2(.20+.10*s+wave*.12,.50-.15*s-wave*.16),r=vec2(.17+.03*s,.19),part=vec2(.42+.58*smoothstep(-.9,.5,s),1.-.85*smoothstep(-.5,.8,s));
        for(int j=0;j<2;j++){
            float e=spare*(j==1?.30:.50)*part[j]*.5,high=sqrt((r[j]+e)*(r[j]+e)-r[j]*r[j]),g=(w-c[j])/r[j];
            high=.115*(1.-exp(-high/.115));
            g=sat(1.-(sqrt(g*g+.012)-.11)/.93);
            lift+=mix(g,g*g*(3.-2.*g),.5)*high*ends;
            crease=max(crease,smoothstep(.86,1.,g)*sat(high*14.)*ends*(j==1?.6:1.));
        }
        vec2 q=vec2((side-.72*hit)*.75,w-.10); // and small creases only where it was struck
        float near=exp(-dot(q,q)/.075)*hurt,z=w/.12-side*hit*1.7+wave*2.2,g=pleat(z);
        lift+=g*.0085*near*ends;crease=max(crease,smoothstep(.80,1.,abs(g))*near*.8);
    }
    lift+=(bentNoise(p.xy*5.+seed)-.5)*.005*k; // no sheet stays quite flat
    lift=lift*k+up0;
    if(less_<.004)dir=b-a;
    dir/=max(length(dir),1e-4);
    vec2 z=at+vec2(-dir.y,dir.x)*lift;
    return vec3(x+mix((lock[0].xyz+lock[1].xyz*x).x,(hinge[0].xyz+hinge[1].xyz*x).x,t),z);
}
vec3 bentTo(vec3 p,int soft){
    vec4 off,worn;
    float no;
    if(soft==5){ // a bumper goes where the wall behind it goes, and stays in front of it
        vec3 c=vec3(clamp(p.x,-.812,.812),clamp(p.y,-2.208,2.208),p.z),d=p-c,s;
        const float e=.05;
        float end=c.y<0.?-1.:1.;
        bentAt(c,off,worn);
        d.xy*=mix(1.,.45,smoothstep(.05,.45,max(worn.x,worn.y))); // pressed flat against it
        vec3 to_=c+off.xyz+outward(c)*foldAt(c,vec4(worn.xyz,off.w),no);
        if(abs(d.y)>.001 || abs(d.x)<.001){
            s=vec3(2.*e,0.,0.)+goneAt(c+vec3(e,0.,0.))-goneAt(c-vec3(e,0.,0.));
            s=normalize(vec3(max(s.x,.01),s.y,0.));
            to_+=s*d.x+vec3(-s.y,s.x,0.)*(d.y+end*.012);
        }else{
            s=vec3(0.,2.*e,0.)+goneAt(c+vec3(0.,e,0.))-goneAt(c-vec3(0.,e,0.));
            s=normalize(vec3(s.x,max(s.y,.01),0.));
            to_+=vec3(s.y,-s.x,0.)*(d.x+sign(p.x)*.012);
        }
        return to_+vec3(0.,0.,d.z);
    }
    if(soft==2)return plateAt(p,no);
    bentAt(p,off,worn);
    worn.w=off.w;
    float high=foldAt(p,worn,no);
    if(soft==4){ // what stood behind the skin stays behind it, however flat the corner was pressed
        float c=sat(max(worn.x,worn.y));
        return p+off.xyz+outward(p)*high*.4+normalize(vec3(-p.x,p.y<0.?.55:-.55,0.))*smoothstep(.02,.5,c)*.15;
    }
    return p+off.xyz+outward(p)*high;
}
@end

// Where each point has gone, one texel for each. What hangs on nothing that has
// moved is left as it was.
@vs bend_points_vs
#define BEND_FRAME bend_points_frame
#define BEND_SLOT 0
#define BEND_JOINTS pointsJoints
#define BEND_EXACT pointsExact
@image_sample_type pointsJoints unfilterable_float
@sampler_type pointsExact nonfiltering
@include_block bend_sums
layout(location=0) in vec3 position;
layout(location=1) in vec4 grain;
flat out vec3 gone;
void main(){
    int soft=int(grain.w*255.+.5);
    gone=vec3(0.);
    gl_PointSize=1.;
    gl_Position=vec4(2.,2.,2.,1.);
    if(soft==0 || soft>5)return;
    if(soft==2?lock[1].w<.5:!stirred(position,1))return;
    gone=bentTo(position,soft)-position;
    int w=int(size.x);
    vec2 at=(vec2(float(gl_VertexIndex%w),float(gl_VertexIndex/w))+.5)/size.xy*2.-1.;
    gl_Position=vec4(at.x,at.y*to.z,.5,1.);
}
@end
@fs bend_points_fs
flat in vec3 gone;
out vec4 frag;
void main(){frag=vec4(gone,1.);}
@end
@program bend_points bend_points_vs bend_points_fs

// One sheet of the skin's map: which way it faces, and what a pixel needs to
// know of its hurt: crease, worked, rubbed, how deep in a fold.
@vs bend_skin_vs
void main(){
    vec2 p=vec2(float((gl_VertexIndex<<1)&2),float(gl_VertexIndex&2));
    gl_Position=vec4(p*2.-1.,.5,1.);
}
@end
@fs bend_skin_fs
#define BEND_FRAME bend_skin_frame
#define BEND_SLOT 1
#define BEND_JOINTS skinJoints
#define BEND_EXACT skinExact
@image_sample_type skinJoints unfilterable_float
@sampler_type skinExact nonfiltering
@include_block bend_sums
layout(location=0) out vec4 way;
layout(location=1) out vec4 hurt;
vec2 packWay(vec3 n){
    n/=abs(n.x)+abs(n.y)+abs(n.z);
    return n.z>=0.?n.xy:(1.-abs(n.yx))*vec2(n.x>=0.?1.:-1.,n.y>=0.?1.:-1.);
}
vec3 leafPoint(int leaf,vec2 u){
    if(look.y<.5){ // any other car: its frame says where its skin is
        vec3 p=vec3((u.y-.5)*box.y,(u.x-.5)*box.x,box.z+u.y*box.w);
        if(leaf>3)return vec3((u.x-.5)*box.y,(leaf==4?-.5:.5)*box.x+(leaf==4?.05:-.05),box.z+u.y*look.x);
        int j=0;
        for(int n=0;n<16 && float(j)<info.x-2. && p.y>row[j+1].x;n++)j++;
        float t=sat((p.y-row[j].x)/max(row[j+1].x-row[j].x,1e-4)),half_=mix(row[j].w,row[j+1].w,t),over_=mix(wide[j].x,wide[j+1].x,t),top=mix(tall[j].z,tall[j+1].z,t),roof=mix(tall[j].w,tall[j+1].w,t);
        if(leaf<2)return vec3(p.x,p.y,mix(top,roof,sat((half_-abs(p.x))/max(half_-over_,.03))));
        return vec3((leaf==2?1.:-1.)*mix(half_,over_,sat((p.z-top)/max(roof-top,.05))),p.y,p.z);
    }
    if(leaf==0){float x=(u.y-.5)*1.76,y=(u.x-.5)*4.84;return vec3(x,y,y<-.62?topAt(y):y>1.5?.93:mix(.93,1.40,1.-smoothstep(.60,.80,abs(x))));}
    if(leaf==1){float y=u.x*1.60-2.20;return vec3((u.y-.5)*1.60,y,topAt(y));}
    if(leaf<4){float z=.15+u.y*1.30;return vec3((leaf==2?1.:-1.)*(z<.92?.85:mix(.80,.62,sat((z-.92)/.45))),(u.x-.5)*4.84,z);}
    return vec3((u.x-.5)*1.76,leaf==4?-2.26:2.26,.15+u.y*.90);
}
void main(){
    int leaf=int(to.y);
    vec3 p=leafPoint(leaf,gl_FragCoord.xy/size.xy);
    if(leaf==1?hinge[0].w<.5:!stirred(p,2))discard;
    vec3 c=leaf<2?vec3(0.,0.,1.):leaf==2?vec3(1.,0.,0.):leaf==3?vec3(-1.,0.,0.):vec3(0.,leaf==4?-1.:1.,0.);
    vec3 a=leaf<4?vec3(0.,1.,0.):vec3(1.,0.,0.),b=cross(c,a),turned;
    float e=leaf==1?.0022:.0035,edge,no;
    vec4 off,worn;
    bentAt(p,off,worn);
    worn.w=off.w;
    if(leaf==1){
        plateAt(p,edge);
        turned=cross(plateAt(p+a*e,no)-plateAt(p-a*e,no),plateAt(p+b*e,no)-plateAt(p-b*e,no));
        hurt=vec4(edge,sat(edge*.8),worn.z,0.);
    }else{
        // The frame's own bend, taken a little wider than the folds, which are sharp.
        vec3 side=outward(p),u=goneAt(p+a*.02)-goneAt(p-a*.02),v=goneAt(p+b*.02)-goneAt(p-b*.02);
        float ha=foldAt(p+a*e,worn,no)-foldAt(p-a*e,worn,no),hb=foldAt(p+b*e,worn,no)-foldAt(p-b*e,worn,no);
        turned=cross(a+u/.04+side*ha/(2.*e),b+v/.04+side*hb/(2.*e));
        float high=foldAt(p,worn,edge);
        hurt=vec4(edge*sat(worn.x*1.9-.25),sat(worn.x),worn.z,(1.-smoothstep(-.03,.004,high))*sat(worn.x*2.5));
    }
    float l=length(turned);
    turned=l>1e-12?turned/l:c;
    if(dot(turned,c)<-.9)turned=c;
    way=vec4(packWay(turned),0.,1.);
    hurt=clamp(hurt,0.,1.);
}
@end
@program bend_skin bend_skin_vs bend_skin_fs
