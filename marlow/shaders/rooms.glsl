// The same world-space geometry participates in street depth testing. Doors
// rotate around their original hinges without sliding the baked UVs.
@block room_lens
layout(binding=0) uniform room_camera {
    vec4 roomEye;
    vec4 roomRight;
    vec4 roomForward;
    vec4 roomUp;
    vec4 hinge;
    vec4 lift;
    vec4 destination;
    vec4 rotation;
};
vec3 heldDirection(vec3 v){
    vec4 q=normalize(rotation);
    return v+2.*cross(q.xyz,cross(q.xyz,v)+q.w*v);
}
vec3 turned(vec3 p) {
    if(lift.w>0.)return mix(lift.xyz,destination.xyz,lift.w)+heldDirection(p-lift.xyz);
    mat2 rot=mat2(hinge.zw,vec2(-hinge.w,hinge.z));
    return vec3(hinge.xy+rot*(p.xy-hinge.xy),p.z);
}
vec4 projectRoom(vec3 p) {
    vec3 d=p-roomEye.xyz;
    float depth=dot(d,roomForward.xyz);
    return vec4(dot(d,roomRight.xyz)*roomRight.w,dot(d,roomUp.xyz)*roomForward.w,depth-.045,depth);
}
@end

// Pack linear metres for the comparison pass. A real depth attachment
// selects the nearest surface, including the two rotating front leaves.
@vs torch_vs
@include_block room_lens
layout(location=0) in vec3 position;
out float metres;
void main(){
    gl_Position=projectRoom(turned(position));
    metres=gl_Position.w;
}
@end
@fs torch_fs
in float metres;
out vec4 color;
void main(){
    float z=min(metres/24.0,1.0)*255.0;
    color=vec4(floor(z)/255.0,fract(z),0,1);
}
@end
@program torch_depth torch_vs torch_fs

@vs room_vs
@include_block room_lens
layout(location=0) in vec3 position;
layout(location=1) in vec4 normal;
layout(location=2) in vec2 uv;
layout(location=3) in vec2 lightUV;
out vec3 world;
out vec3 projected;
out vec3 home; // where the light sheet thinks this is
out vec3 n;
out vec2 st;
out vec2 lm;
flat out int volume;
flat out float lifted;
void main(){
    mat2 turn=mat2(hinge.zw,vec2(-hinge.w,hinge.z));
    world=turned(position);home=position;
    lifted=lift.w;
    n=lift.w>0.?heldDirection(normal.xyz):vec3(turn*normal.xy,normal.z);
    st=vec2(uv.x,1.0-uv.y);
    lm=vec2(lightUV.x,1.0-lightUV.y);
    volume=int(clamp(normal.w*127.0+.5,0.0,3.0));
    gl_Position=projectRoom(world);
    projected=gl_Position.xyw;
}
@end

@block room_fs_1
layout(binding=1) uniform room_light {
    vec4 viewer;
    vec4 torch;
    vec4 state;  // upstairs, phone glow, house lights, the projector
    vec4 encoding; // light as it is, not its logarithm, mirror mode, floor height, vertical UV sign
    vec4 handset;  // lamp origin, shadow enabled
    vec4 beamX;    // lamp right and up axes with projection scales
    vec4 beamY;
    vec4 origin[4];
    vec4 lower[4]; // .w: how many lights its picture holds apart
    vec4 upper[4];
    vec4 bounce;   // what the torch throws back, and how much
    // The street outside, shining in by the doors. The front stands across y.
    vec4 door;     // its y, what glass lets by, lamps, what the floor throws back
    vec4 roof,bulbs;  // the lit canopy: x from, x to, y from, y to; colour, height
    vec4 ground,wet;  // the pavement it lights, the same way
    vec4 from[3];  // x of the glass: six panes in the doors, three over them
    vec4 to[3];
    vec4 band,gap; // how high both stand; what is open between two leaves
    vec4 post[3];  // street lamps: place, strength
};
layout(binding=2) uniform room_material {
    vec4 tint;   // color, kind
    vec4 finish; // roughness range, metal, normal scale
    vec4 layers; // clearcoat, sheen, metal map, emission
    vec4 maps;
};
layout(binding=0) uniform texture2D roomNight;
layout(binding=1) uniform texture2D roomDirection;
layout(binding=2) uniform texture2D roomLamps;
layout(binding=3) uniform texture2D roomBooth;
layout(binding=4) uniform texture2D roomPan0;
layout(binding=5) uniform texture2D roomPan1;
layout(binding=6) uniform texture2D roomPan2;
layout(binding=7) uniform texture2D roomPan3;
layout(binding=8) uniform texture2D roomColor;
layout(binding=9) uniform texture2D roomShape;
layout(binding=10) uniform texture2D roomAge;
layout(binding=11) uniform texture2D roomOccluders;
layout(binding=12) uniform texture2D roomFloor;
layout(binding=0) uniform sampler linearClamp;
layout(binding=1) uniform sampler linearTile;
in vec3 world;
in vec3 projected;
in vec3 home;
in vec3 n;
in vec2 st;
in vec2 lm;
flat in int volume;
flat in float lifted;
out vec4 color;

vec3 hdr(vec3 q) { return (exp2(q*16.0)-1.0)/256.0; }
vec3 irradiance(vec3 q) { return encoding.x>.5?q:hdr(q); }
float unit(float x) { return clamp(x,0.0,1.0); }

// Project the ray onto the walls of the local probe box. This keeps the
// reflected doors anchored to the terrazzo as the player walks past them.
vec3 panorama(vec2 uv,float lod){
    if(volume==0)return textureLod(sampler2D(roomPan0,linearTile),uv,lod).rgb;
    if(volume==1)return textureLod(sampler2D(roomPan1,linearTile),uv,lod).rgb;
    if(volume==2)return textureLod(sampler2D(roomPan2,linearTile),uv,lod).rgb;
    return textureLod(sampler2D(roomPan3,linearTile),uv,lod).rgb;
}
vec3 reflection(vec3 ray, float rough){
    vec3 lo=lower[volume].xyz-.05,hi=upper[volume].xyz+.05;
    vec3 point=clamp(world,lo+.005,hi-.005);
    vec3 side=mix(lo,hi,step(vec3(0),ray));
    vec3 span=abs(side-point)/max(abs(ray),vec3(.0001));
    vec3 at=point+ray*min(span.x,min(span.y,span.z));
    vec3 r=normalize(at-origin[volume].xyz+vec3(.00001));
    vec2 uv=vec2(.5+atan(r.x,r.y)/6.283185,.5-asin(clamp(r.z,-1.0,1.0))/3.141593);
    float lod=log2(1.0+300.0*rough*rough); // as wide as the shine of that roughness
    // What always shines is the top band of the picture, the house lights the next, the projector the last where it is seen: none may bleed into another.
    float edge=exp2(ceil(lod))/1024.0,band=1.0/lower[volume].w;
    uv.y=clamp(uv.y,edge,1.0-edge)*band;
    vec3 c=hdr(panorama(uv,lod));
    if(state.z>.001)c+=state.z*hdr(panorama(uv+vec2(0,band),lod));
    if(state.w>.001 && band<.4)c+=state.w*hdr(panorama(uv+vec2(0,2.0*band),lod));
    return c;
}

// Tangents follow each mesh's texture coordinates, including mirrored labels.
// Green in the pictures points up, the coordinates run down.
// The backends disagree which way a picture's rows run: take that out again.
vec3 perturb(vec3 normal, vec2 bump) {
    vec3 px=dFdx(world),u=cross(dFdy(world),normal),v=cross(normal,px);
    vec2 a=dFdx(st),b=dFdy(st);
    vec3 x=u*a.x+v*b.x,y=u*a.y+v*b.y;
    float scale=inversesqrt(max(1e-18,max(dot(x,x),dot(y,y))))*(dot(px,u)>0.0?-1.0:1.0);
    return normalize(normal*sqrt(max(.05,1.0-dot(bump,bump)))+scale*(x*bump.x-y*bump.y));
}

// A small tent of depth comparisons softens moving edges without filtering
// unrelated near/far depths together. Increase receiver bias at grazing angles.
float unblocked(vec3 p,float facing) {
    vec3 d=p-handset.xyz;
    float z=dot(d,torch.xyz);
    if(handset.w<.5 || z<.06 || z>23.9)return 1.0;
    vec2 uv=vec2(dot(d,beamX.xyz)*beamX.w,dot(d,beamY.xyz)*beamY.w*encoding.w)*(.5/z)+.5;
    ivec2 size=textureSize(sampler2D(roomOccluders,linearClamp),0);
    vec2 pixel=uv*vec2(size);
    ivec2 center=ivec2(floor(pixel));
    if(any(lessThan(center,ivec2(1))) || any(greaterThanEqual(center,size-1)))return 1.0;
    float slope=sqrt(max(0.0,1.0-facing*facing))/max(facing,.24);
    float bias=.0025+(1.25+1.85*slope)*2.0*z/(beamX.w*float(size.x));
    float sum=0.0, total=0.0;
    for(int y=-1;y<=1;++y)for(int x=-1;x<=1;++x){
        ivec2 cell=center+ivec2(x,y);
        vec2 weights=max(vec2(0),vec2(1.5)-abs(vec2(cell)+.5-pixel));
        float w=weights.x*weights.y;
        vec2 depth=texelFetch(sampler2D(roomOccluders,linearClamp),cell,0).rg;
        float metres=24.0*(depth.x+depth.y/255.0);
        sum+=w*smoothstep(z-bias-.002,z-bias+.002,metres);
        total+=w;
    }
    return sum/total;
}

vec3 envelope(vec3 f0,float rough,float nv){
    vec4 r=rough*vec4(-1.0,-.0275,-.572,.022)+vec4(1.0,.0425,1.04,-.04);
    float a=min(r.x*r.x,exp2(-9.28*nv))*r.x+r.y;
    vec2 ab=vec2(-1.04,1.04)*a+r.zw;
    return f0*ab.x+ab.y;
}
float ggx(float nh,float nv,float nl,float rough){
    float a=max(rough*rough,.004),a2=a*a,d=nh*nh*(a2-1.0)+1.0,k=a*.5;
    return a2/(3.14159265*d*d)*.25/((nv*(1.0-k)+k)*(nl*(1.0-k)+k));
}
float sum3(vec3 v){return v.x+v.y+v.z;}
// How much of a bright level sheet shows through the doors, from p. Its rows
// are summed; along a row the answer is exact, so the frames throw soft shadows.
float sheetLight(vec3 p,vec3 n,vec4 s,float h,int rows,inout vec3 way){
    float d=p.y-door.x,dy=(s.w-s.z)/float(rows),rise=h-p.z,e=0.0;
    for(int k=0;k<4;k++){
        if(k>=rows)break;
        float y=s.z+(float(k)+.5)*dy,near=d/(p.y-y-.5*dy),far=d/(p.y-y+.5*dy),t=d/(p.y-y);
        float z=p.z+t*rise,wide=abs((near-far)*rise)*.5+.006;
        vec3 up=clamp((min(vec3(band.yw,gap.w),vec3(z+wide))-max(vec3(band.xz,gap.z),vec3(z-wide)))/(2.0*wide),0.0,1.0)*vec3(door.yy,1);
        if(sum3(up)<=0.0)continue;
        float a=mix(p.x,s.x,t),b=mix(p.x,s.y,t);
        vec3 l0=max(vec3(a),from[0].xyz),h0=min(vec3(b),to[0].xyz),o0=max(vec3(0),h0-l0)*up.x;
        vec3 l1=max(vec3(a),from[1].xyz),h1=min(vec3(b),to[1].xyz),o1=max(vec3(0),h1-l1)*up.x;
        vec3 l2=max(vec3(a),from[2].xyz),h2=min(vec3(b),to[2].xyz),o2=max(vec3(0),h2-l2)*up.y;
        float l3=max(a,gap.x),h3=min(b,gap.y),o3=max(0.0,h3-l3)*up.z;
        float all=sum3(o0+o1+o2)+o3;
        if(all<=0.0)continue;
        float mid=.5*(dot(o0,l0+h0)+dot(o1,l1+h1)+dot(o2,l2+h2)+o3*(l3+h3))/all;
        vec3 q=vec3((mid-p.x)/t,y-p.y,rise);
        float q2=dot(q,q),inv=inversesqrt(q2);
        float g=all/t*dy*abs(rise)*inv*unit(dot(n,q)*inv)/q2;
        e+=g;way+=q*inv*g;
    }
    return e;
}
vec3 streetLight(vec3 p,vec3 n,inout vec3 way){
    float d=p.y-door.x;
    // The outer side of a door stands right under the bulbs, and leaves them bit by bit as it swings in.
    float outer=d<.03?1.0:n.y>-.2?0.0:1.0-smoothstep(.03,.75,d);
    vec3 e=vec3(0),under=vec3(0);
    if(outer>0.0){
        if(n.y>-.2)return e;
        vec3 o=vec3(0);
        for(int k=0;k<9;k++){
            vec2 s=vec2(float(k%3)+.5,float(k/3)+.5)/3.0;
            vec3 q=vec3(mix(roof.x,roof.y,s.x),mix(roof.z,roof.w,s.y),bulbs.w)-p;
            vec3 g=vec3(mix(ground.x,ground.y,s.x),mix(ground.z,ground.w,s.y),wet.w)-p;
            float q2=dot(q,q)+.3,g2=dot(g,g)+.3;
            float a=unit(dot(n,q))*abs(q.z)/(q2*q2),b=unit(dot(n,g))*abs(g.z)/(g2*g2);
            e+=bulbs.rgb*a*(roof.y-roof.x)*(roof.w-roof.z)/9.0+wet.rgb*b*(ground.y-ground.x)*(ground.w-ground.z)/9.0;
            o+=normalize(q)*a*bulbs.g*3.0;
        }
        way+=o*outer;under=e*outer;
        if(outer>=1.0)return e;
    }
    vec3 w=vec3(0);
    e=bulbs.rgb*sheetLight(p,n,roof,bulbs.w,encoding.y<-.5?2:4,w);
    way+=w*bulbs.g*(1.0-outer);w=vec3(0);
    e+=wet.rgb*sheetLight(p,n,ground,wet.w,1,w);
    way+=w*wet.g*(1.0-outer);
    if(encoding.y<-.5)return under+e*(1.0-outer); // only for a reflection
    for(int k=0;k<int(door.z);k++){
        vec3 q=post[k].xyz-p;
        float t=d/-q.y,x=p.x+t*q.x,z=p.z+t*q.z,sharp=1.0/(.004+.11*t);
        vec3 up=clamp((z-vec3(band.xz,gap.z))*sharp+.5,0.0,1.0)*clamp((vec3(band.yw,gap.w)-z)*sharp+.5,0.0,1.0)*vec3(door.yy,1);
        if(sum3(up)<=0.0)continue;
        vec3 a=clamp((x-from[0].xyz)*sharp+.5,0.0,1.0)*clamp((to[0].xyz-x)*sharp+.5,0.0,1.0)
              +clamp((x-from[1].xyz)*sharp+.5,0.0,1.0)*clamp((to[1].xyz-x)*sharp+.5,0.0,1.0);
        vec3 b=clamp((x-from[2].xyz)*sharp+.5,0.0,1.0)*clamp((to[2].xyz-x)*sharp+.5,0.0,1.0);
        float by=sum3(a)*up.x+sum3(b)*up.y+unit((x-gap.x)*sharp+.5)*unit((gap.y-x)*sharp+.5)*up.z;
        float q2=dot(q,q),inv=inversesqrt(q2),g=min(by,1.0)*post[k].w*unit(dot(n,q)*inv)/q2;
        e+=vec3(1.0,.62,.30)*g;way+=q*inv*g*.62*(1.0-outer);
    }
    return under+e*(1.0-outer);
}
// The phone's lamp, or the light of a phone that lies there. l points at it.
float torchLight(vec3 p,float facing,out vec3 l){
    vec3 d=handset.xyz-p;
    float r2=max(dot(d,d),1e-6);
    l=d*inversesqrt(r2);
    if(torch.w<=0.0)return 0.0;
    float a=-dot(l,torch.xyz);
    float cone=smoothstep(.83867,.91127,a);
    cone=cone*.26+.74*smoothstep(.915,.992,a)*cone;
    if(cone<=0.0)return 0.0;
    // Close to a wall or a sheet of paper it eases off, as an eye would, so that white things keep their drawing.
    float t=torch.w*cone*unblocked(p,facing)/(r2+1.6);
    return t/(1.0+1.3*t);
}
// The floor and its virtual image coincide at the mirror plane.
vec3 polished(vec3 bump,float rough) {
    vec2 uv=.5+.5*projected.xy/projected.z*vec2(1,encoding.w);
    uv+=.018*vec2(dot(bump,beamX.xyz),dot(bump,beamY.xyz)*encoding.w);
    vec2 blur=vec2(.014,.026)*rough;
    vec3 live=textureLod(sampler2D(roomFloor,linearClamp),uv,0.0).rgb*4.0;
    live+=textureLod(sampler2D(roomFloor,linearClamp),uv+blur,0.0).rgb;
    live+=textureLod(sampler2D(roomFloor,linearClamp),uv-blur,0.0).rgb;
    live+=textureLod(sampler2D(roomFloor,linearClamp),uv+vec2(blur.x,-blur.y),0.0).rgb;
    live+=textureLod(sampler2D(roomFloor,linearClamp),uv+vec2(-blur.x,blur.y),0.0).rgb;
    return live*.125;
}
vec2 hash2(vec2 p){
    vec3 q=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));
    q+=dot(q,q.yzx+33.33);
    return fract((q.xx+q.yz)*q.zy);
}
void develop(vec3 c,float alpha){color=vec4(max(vec3(0),c),alpha);} // the lens puts the whole picture on the room's film
const vec3 warm=vec3(1.02,.92,.74);

void main() {
    vec4 tex=texture(sampler2D(roomColor,linearTile),st);
    vec4 shape=texture(sampler2D(roomShape,linearTile),st);
    vec4 light=texture(sampler2D(roomNight,linearClamp),lm);
    vec3 lean=texture(sampler2D(roomDirection,linearClamp),lm).rgb*2.0-1.0;
    vec2 age=texture(sampler2D(roomAge,linearClamp),lm).rg;
    vec3 lamps=irradiance(texture(sampler2D(roomLamps,linearClamp),lm).rgb);
    bool lobby=state.x<.5;
    // A still picture of the street is in the lobby's sheet; most of it gives way to the live one.
    vec3 night=irradiance(light.rgb)*(lobby?.4:1.0);
    vec3 other=lamps*state.z;
    float fourth=lobby?1.0:state.w; // the photo booth downstairs, the projector up here
    if(fourth>.001)other+=fourth*irradiance(texture(sampler2D(roomBooth,linearClamp),lm).rgb);
    vec3 toEye=viewer.xyz-world;
    float dist=max(.001,length(toEye));
    vec3 v=toEye/dist,ng=normalize(n),grey=vec3(.3,.59,.11),l;
    float mist=1.0-exp(-dist*(lobby?.004:.012));
    vec3 air=(lobby?vec3(.012,.009,.007):vec3(.010,.012,.015))*((lobby?.40:.25)+state.z+.3*state.w);
    int kind=int(tint.w+.5);

    if(kind==2){
        if(dot(ng,v)<0.0)ng=-ng;
        vec2 q=abs(ng.x)>abs(ng.y)?home.yz:abs(ng.z)>.7?home.xy:home.xz,tilt=vec2(0);
        float drop=0.0;
        if(layers.y>0.0){ // rain on the far side of the pane
            for(int k=0;k<2;k++){
                vec2 g=q*(k==0?vec2(26.0,18.2):vec2(64.0,44.8)),cell=floor(g),h=hash2(cell+float(k)*91.0);
                if(h.x>(k==0?.28:.5))continue;
                vec2 d=(g-cell-.5-.3*(hash2(cell+7.0)-.5))/(.2+.22*h.y);
                float r2=dot(d,d);
                if(r2<1.0){tilt=d*.6;drop=1.0-r2*.4;}
            }
            float col=floor(q.x*11.0),hh=hash2(vec2(col,5.0)).x;
            float run=fract(q.y*.35+viewer.w*(.05+.09*hh)+hh*7.0);
            float x=(fract(q.x*11.0)-.5-.22*sin(q.y*9.0+hh*20.0))*9.0;
            if(hh>.45){
                float k=exp(-x*x)*smoothstep(0.0,.05,run)*(1.0-smoothstep(.05,.5,run));
                tilt.x+=x*.5*k;drop=max(drop,k*.8);
            }
        }
        float grime=layers.x*(.35+.65*smoothstep(.35,.8,hash2(floor(q*260.0)).x*.25+.5+
            .35*sin(q.x*5.1+2.0*sin(q.y*3.3))*sin(q.y*4.7+sin(q.x*2.1))));
        float nv=unit(dot(ng,v)),fr=.04+.96*pow(1.0-nv,5.0);
        vec3 bent=normalize(reflect(-v,ng)+ng.yzx*tilt.x*.3+vec3(0,0,tilt.y*.3));
        // A leaf that has swung away from where the pictures were taken would drag them out into streaks.
        float swung=door.w>0.0?smoothstep(.02,.3,distance(world,home)):0.0;
        vec3 c=reflection(bent,mix(finish.x,.5,swung))*fr*mix(1.6,.7,swung);
        if(door.w>0.0 && ng.y<-.5 && world.y-door.x>-.1 && world.y-door.x<.6){ // from the street it is the street that shows in it
            vec3 inner=c;
            c=vec3(.004,.007,.012);
            if(bent.z>.02){
                vec3 p=world+bent*(bulbs.w-world.z)/bent.z;
                vec2 edge=smoothstep(vec2(0),vec2(.1),p.xy-roof.xz)*smoothstep(vec2(0),vec2(.1),roof.yw-p.xy);
                vec2 row=fract(vec2((p.x-roof.x)/.36,(p.y-roof.z)/.26))-.5;
                c+=bulbs.rgb*edge.x*edge.y*(.35+6.0*exp(-dot(row,row)*60.0));
            }else{
                vec2 p=world.xy+bent.xy*(wet.w-world.z)/min(bent.z,-.01);
                vec2 edge=smoothstep(vec2(0),vec2(1.2),p-ground.xz)*smoothstep(vec2(0),vec2(1.2),ground.yw-p);
                c+=wet.rgb*edge.x*edge.y;
            }
            c=mix(c*fr,inner,smoothstep(.08,.6,world.y-door.x));
        }
        if(drop>0.0)c+=reflection(normalize(-v+ng.yzx*tilt.x+vec3(0,0,-tilt.y)),.2)*drop*.10;
        float smear=grime*.22;
        c+=(night+other)*.3*smear;
        float t=torchLight(world,abs(dot(ng,normalize(handset.xyz-world))),l);
        c+=warm*t*(smear*.35+.02*drop+2.4*pow(unit(dot(ng,normalize(l+v))),900.0));
        develop(c,unit(smear+fr*.5+(1.0-tint.g)*.8));
        return;
    }
    if(dot(ng,v)<-.02)ng=-ng;
    vec3 base=tint.rgb*(age.r*2.0)*mix(vec3(1),tex.rgb,maps.x);
#ifdef CUT
    if(kind==1 && tex.a<.50)discard;
#endif
    float shine=layers.w<0.0?-layers.w*state.z:layers.w;
    if(kind==3){
        if(layers.z>.5)shine*=state.w; // it burns with the projector
        vec3 c=tint.rgb*shine*mix(.55,1.0,sqrt(unit(abs(dot(v,ng)))));
        c+=tint.rgb/max(max(tint.r,max(tint.g,tint.b)),.01)*.012; // unlit glass still shows
        develop(mix(c,air,mist),1.0);
        return;
    }
    if(kind==4){develop(mix(vec3(.27,.62,1.0)*(.03+state.y*1.5),air,mist),1.0);return;}

    vec3 normal=perturb(ng,(shape.rg*2.0-1.0)*finish.w*maps.y);
    // Bumps too small to see blur the shine instead of sparkling.
    vec3 dn=fwidth(normal);
    float rough=clamp(mix(finish.x,finish.y,shape.b)+age.g-.5,.03,1.0);
    rough=sqrt(min(1.0,rough*rough+min(.18,.4*dot(dn,dn))));
    float nv=unit(abs(dot(normal,v)))+1e-4,metal=finish.z*mix(1.0,shape.a,layers.z);
    bool held=lifted>.5;
    vec3 lit,way;
    if(held){ // in the hand: soft light from the room all round it
        lit=reflection(normal,1.0)*1.3+.02;way=vec3(0);
    }else{
        float a=dot(night,grey),b=dot(other,grey);
        lit=night*max(0.0,1.0+dot(normal-ng,lean))+other;
        way=lean*a;
        if(door.w>0.0){
            vec3 q=vec3(0),e=streetLight(world,normal,q);
            way+=q;b+=dot(e,grey);
            // What has bounced about in here falls where the room's own lamps would have put it, less and less towards the back.
            lit+=e+bulbs.rgb*door.w*dot(lamps,grey)*exp(-.26*max(0.0,world.y-door.x));
        }
        way/=max(a+b,1e-5);
    }
    vec3 f0=mix(vec3(.04),base,metal),c=base*((1.0-metal)*lit+shine);
    float e=dot(lit,grey);
    // A corner that gets little light must not reflect a bright room.
    float seen=held?1.0:unit(e/max(dot(reflection(ng,1.0),grey),1e-4)*1.25);
    seen=mix(1.0,seen,.35+.65*rough);
    vec3 image=reflection(reflect(-v,normal),rough);
    bool floorIs=encoding.y>.5 && lobby && abs(world.z-encoding.z)<.006 && ng.z>.97 && layers.x>.25 && finish.y<.25;
    if(floorIs){image=polished(normal-ng,rough);seen=1.0;}
    c+=image*envelope(f0,rough,nv)*seen;
    // The strongest direction of the baked light still catches on bumps and edges.
    float strong=length(way);
    if(!held && strong>.05){
        vec3 q=way/strong,h=normalize(q+v);
        float nl=unit(dot(normal,q));
        c+=lit*strong*ggx(unit(dot(normal,h)),nv,nl+1e-3,clamp(rough+.25*(1.0-strong),.12,1.0))*nl*f0*(metal>.5?1.4:2.4);
    }
    if(layers.x>0.0){ // varnish
        float fr=(.04+.96*pow(1.0-min(1.0,unit(abs(dot(ng,v)))+1e-4),5.0))*layers.x;
        vec3 top=floorIs?image:reflection(reflect(-v,normalize(mix(ng,normal,.3))),.09);
        c=c*(1.0-fr)+top*fr*mix(seen,1.0,.3);
    }
    c+=(base*.5+.02)*pow(1.0-min(1.0,nv),3.0)*layers.y*lit;
    vec3 aim=handset.xyz-world;
    float t=torchLight(world+ng*.01,abs(dot(ng,normalize(aim))),l);
    if(t>0.0){
        float nl=unit(dot(normal,l));
        vec3 h=normalize(l+v);
        vec3 spec=(f0+(1.0-f0)*pow(1.0-unit(dot(h,v)),5.0))*ggx(unit(dot(normal,h)),nv,nl+1e-3,max(rough,.08))*3.14159;
        float coat=layers.x*.05*ggx(unit(dot(ng,h)),nv,nl+1e-3,.14)*3.14159;
        c+=warm*t*nl*(base*(1.0-metal)+spec+coat);
    }
    if(bounce.w>0.0){
        vec3 b=bounce.xyz-world;
        float b2=dot(b,b);
        c+=(base*(1.0-metal)+f0*.3)*warm*bounce.w*unit(dot(normal,b*inversesqrt(b2+1e-4))*.6+.4)/(b2+.8);
    }
    develop(mix(c,air,mist),1.0);
}
@end
@fs room_fs
@include_block room_fs_1
@end
// A shader that may discard cannot be sorted behind what hides it, so only what
// has holes is drawn with this one.
@fs room_cut_fs
#define CUT 1
@include_block room_fs_1
@end
@program interior room_vs room_fs
@program interior_cut room_vs room_cut_fs

// ---- dust in a beam: the projector's, and the torch's. After Room.metal.
@block room_haze_1
layout(binding=3) uniform room_haze {
    vec4 lens;      // where the projector's beam leaves it
    vec4 corner[4]; // and the four corners it comes to
    vec4 glow;      // its colour; nothing at all is no beam
    vec4 middle;    // of the dust about the eye, and how many pixels the picture is high
    vec4 still;     // what the air itself catches, and how many times wider than high the picture is
    vec4 from;      // the torch: where, whether it has shadows
    vec4 way;       // which way it looks, how strong
    vec4 across;    // as beamX and beamY of the rooms
    vec4 upward;
    vec4 rows;      // the vertical UV sign
};
@end

@vs beam_vs
@include_block room_lens
@include_block room_haze_1
out vec3 there;
out vec2 st;
flat out float thick;
void main(){
    // Slices through the cone, closer together near the lens, where it is narrow and passes right overhead.
    float u=(float(gl_InstanceIndex)+.5)/40.0,t=mix(lens.w,1.0,pow(u,1.8));
    there=mix(lens.xyz,corner[gl_VertexIndex&3].xyz,t);
    st=vec2(float(gl_VertexIndex&1),float((gl_VertexIndex>>1)&1))*2.0-1.0;
    thick=1.8*pow(u,.8);
    gl_Position=projectRoom(there);
}
@end
@fs beam_fs
layout(binding=2) uniform beam_light {
    vec4 eyeTime;
    vec4 source;
    vec4 bright;
};
in vec3 there;
in vec2 st;
flat in float thick;
out vec4 color;
void main(){
    vec3 p=there;
    float d=distance(p,source.xyz),t=eyeTime.w;
    float smoke=.62+.24*sin(p.x*2.1+t*.21+1.7*sin(p.y*.9-t*.13))+.18*sin(p.z*4.3-t*.17+2.0*sin(p.x*1.3+t*.1));
    vec2 rim=1.0-smoothstep(vec2(.45),vec2(1),abs(st));
    vec3 v=normalize(p-eyeTime.xyz),l=normalize(p-source.xyz);
    float a=dot(v,l),toward=.35+1.6*pow(max(0.0,-a),6.0)+.5*pow(max(0.0,a),4.0);
    float near=smoothstep(.3,4.5,distance(p,eyeTime.xyz))*thick;
    color=vec4(bright.rgb*smoke*rim.x*rim.y*1.35*toward*near/(1.0+d*.35)/40.0,1);
}
@end
@program beam beam_vs beam_fs

@vs mote_vs
@include_block room_lens
@include_block room_haze_1
layout(binding=13) uniform texture2D dustOccluders;
layout(binding=2) uniform sampler dustClamp;
out vec3 lit;
out vec2 st;
float hash1(uint n){
    n=(n<<13u)^n;
    n=n*(n*n*15731u+789221u)+1376312589u;
    return float(n&0x7fffffffu)/2147483647.0;
}
vec3 hash3(uint n){return vec3(hash1(n),hash1(n+57131u),hash1(n+91711u));}
float torchLight(vec3 p){
    if(way.w<=0.0)return 0.0;
    vec3 d=p-from.xyz;
    float r2=max(dot(d,d),1e-6),z=dot(d,way.xyz),a=z*inversesqrt(r2);
    float cone=smoothstep(.83867,.91127,a);
    cone=cone*.26+.74*smoothstep(.915,.992,a)*cone;
    if(cone<=0.0)return 0.0;
    if(from.w>.5 && z>.06 && z<23.9){
        vec2 uv=vec2(dot(d,across.xyz)*across.w,dot(d,upward.xyz)*upward.w*rows.x)*(.5/z)+.5;
        ivec2 size=textureSize(sampler2D(dustOccluders,dustClamp),0);
        vec2 depth=texelFetch(sampler2D(dustOccluders,dustClamp),clamp(ivec2(uv*vec2(size)),ivec2(0),size-1),0).rg;
        if(24.0*(depth.x+depth.y/255.0)<z-.004)return 0.0;
    }
    float t=way.w*cone/(r2+1.6);
    return t/(1.0+1.3*t);
}
void main(){
    uint k=uint(gl_InstanceIndex);
    vec3 h=hash3(k*7u+3u),g=hash3(k*7u+9001u),span=vec3(7,7,3.4),t=roomEye.w*(.02+.03*g),home=middle.xyz;
    vec3 p=home+(fract((h*span+vec3(t.x,sin(t.y*9.0+h.x*20.0)*.3,t.z*-.6)-home)/span)-.5)*span;
    vec3 c=vec3(1.02,.92,.74)*torchLight(p)*.9;
    if(glow.g>0.0){ // inside the projector's pyramid?
        vec3 q=p-lens.xyz,m=(corner[0].xyz+corner[1].xyz+corner[2].xyz+corner[3].xyz)*.25-lens.xyz;
        float s=dot(q,m)/dot(m,m);
        vec3 off=q-m*s,x=(corner[1].xyz-corner[0].xyz)*.5*s,z=(corner[2].xyz-corner[0].xyz)*.5*s;
        if(s>.02 && s<1.0 && abs(dot(off,x))<dot(x,x) && abs(dot(off,z))<dot(z,z))c+=glow.rgb*2.2;
    }
    c+=still.rgb;
    st=vec2((gl_VertexIndex&1)!=0?1.0:-1.0,(gl_VertexIndex&2)!=0?1.0:-1.0);
    vec4 at=projectRoom(p);
    lit=vec3(0);
    if(at.w<.25 || c.r+c.g+c.b<.002){gl_Position=vec4(2,2,2,1);return;}
    float px=(.0009+.0012*g.x)*roomForward.w/at.w*middle.w*.5,drawn=max(px,.9);
    at.xy+=st*drawn*2.0*at.w/(middle.w*vec2(still.w,1));
    gl_Position=at;
    lit=max(vec3(0),c*min(1.0,px*px/(drawn*drawn))*.55*(.4+.6*sin(roomEye.w*(.7+g.y)+h.z*30.0))*smoothstep(.25,.8,at.w));
}
@end
@fs mote_fs
in vec3 lit;
in vec2 st;
out vec4 color;
void main(){color=vec4(lit*max(0.0,1.0-dot(st,st)),1);}
@end
@program mote mote_vs mote_fs
