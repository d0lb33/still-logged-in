@include pond_common.glsl
@include local_rays.glsl
@include headlamps.glsl
// World axes and radiance match the original Marlow bake. All passes share a
// linear HDR working space until the last pass applies the camera response.
@block vertex_frame
layout(binding=0) uniform vertex_frame {
    vec4 eyeTime;
    vec4 camRight; // xyz basis, w horizontal focal length
    vec4 camFront; // xyz basis, w vertical focal length
    vec4 camUp;    // w = -1 for the reflected world
    vec4 extent;
    vec4 motion; // ground height, velocity xy, driving view
};
vec4 project(vec3 position) {
    vec3 d = position * vec3(1,1,camUp.w) - eyeTime.xyz;
    d.z+=motion.x*(1.0-camUp.w);
    float depth = dot(d,camFront.xyz);
    return vec4(dot(d,camRight.xyz)*camRight.w, dot(d,camUp.xyz)*camFront.w, depth-0.045, depth);
}
@end

@block sky_light
const vec3 warm = vec3(1.0,0.402,0.105);
const vec3 red = vec3(1.0,0.012,0.006);
vec3 radiance(vec3 encoded) {
    return (exp2(16.0*encoded)-1.0)/256.0;
}
vec3 haze(vec3 c, vec3 p, vec3 eye) {
    float glow=exp(-length((p-vec3(0,-3,5))*vec3(0.10,0.10,0.16)));
    vec3 air=vec3(0.010,0.017,0.024)+glow*(warm*0.05+red*0.045);
    return mix(air,c,exp(-distance(p,eye)*0.0045));
}
// The rest of the city stands in plain wet air, without the front's glow.
vec3 distant(vec3 c,vec3 p,vec3 eye) {
    return mix(vec3(.0025,.00425,.006),c,exp(-distance(p,eye)*.0045));
}
vec2 skyUV(vec3 ray) {
    return vec2(0.5+atan(ray.x,ray.y)/6.283185,0.5-asin(clamp(ray.z,-1.0,1.0))/3.141593);
}
vec3 cityGlow(vec3 ray,vec3 eye){
    vec2 to=vec2(0.,90.)-eye.xy;
    float dist=length(to);
    float facing=dot(normalize(ray.xy+vec2(.0001)),to/max(dist,1.));
    float over=mix(.55+.45*facing,1.,clamp(1.-dist/260.,0.,1.));
    return (vec3(.030,.0165,.0085)*exp(-max(ray.z,0.)*4.2)+vec3(.0042,.0036,.0036))*over;
}
// Light as it is, or, squeezed for a chip that reads no light in blocks, its logarithm: src/renderer.cpp, Texture::coded.
vec3 lightOf(vec3 t,bool coded) {return coded?radiance(t):t;}
vec3 skyTone(vec3 c) {
    return c/(1.0+7.0*dot(c,vec3(.3,.5,.2)));
}
@end

@block headlights
@include_block local_rays
@include_block headlamps
layout(binding=2) uniform headlights {
    vec4 carPose;  // headlamp midpoint, intensity
    vec4 forwardCar;
    vec4 lampsCar;       // what is left of the left one and the right one
};
float beamPower(vec3 p){return beamThrough(p,carPose,forwardCar.xyz,lampsCar.xy);}
@end

// Street lamps that are out. Their light is baked into the blocks with everybody
// else's; here their share of it is taken away again, shadows and all. What each
// used to light is in a sheet: six looks round for every lamp, 256 wide.
@block dark_light
layout(binding=4) uniform dark_lamps {
    vec4 darkAt[6];      // w: how much of it is gone
    vec4 darkWay[6];     // where a tall one points, w: 1 = tall
    vec4 darkGrid;       // the light in the air: where it starts, 1 / its step, the ground
    vec4 darkSpan;       // texels in x and y
    vec4 burst[2];       // water out of the ground: x y, for how many seconds, how hard
    vec4 bare[4];        // eight places, x y x y, where something stood that kept the rain off
};
layout(binding=17) uniform texture2D airCells;
layout(binding=18) uniform texture2D unlit;
layout(binding=5) uniform samplerShadow unlitSampler;
float unshaded(int lamp,vec3 d,float z){
    vec3 a=abs(d);
    int face;vec2 at;
    if(a.x>=a.y && a.x>=a.z){face=d.x>0.0?0:1;at=d.yz/a.x;}
    else if(a.y>=a.z){face=d.y>0.0?2:3;at=d.zx/a.y;}
    else{face=d.z>0.0?4:5;at=d.xy/a.z;}
    vec2 tile=vec2(float((lamp&1)*3+face%3),float((lamp>>1)*2+face/3));
    vec2 uv=(tile+clamp(at*.5+.5,.5/256.0,1.0-.5/256.0))*256.0/vec2(textureSize(sampler2DShadow(unlit,unlitSampler),0));
    return textureLod(sampler2DShadow(unlit,unlitSampler),vec3(uv,z),0.0);
}
vec3 lost(vec3 p,vec3 n){
    vec3 sum=vec3(0);
    for(int i=0;i<6;i++){
        vec3 l=darkAt[i].xyz-p;
        float r2=dot(l,l);
        if(r2>900.0 || darkAt[i].w<=0.0)continue;
        float r=sqrt(r2),nl=dot(n,l)/r;
        if(nl<=-.05)continue;
        bool tall=darkWay[i].w>.5;
        float E=(clamp(nl,0.0,1.0)+.02)/(r2+.01);
        if(tall){float k=clamp((dot(-l/r,darkWay[i].xyz)-.2588)/(.7412*.8),0.0,1.0);E*=k*k*(3.0-2.0*k);}
        float big=max(max(abs(l.x),abs(l.y)),abs(l.z))-.05-.008*r,z=26.0*(big-.07)/(big*25.93);
        vec3 u=normalize(cross(l,abs(l.z)>.9*r?vec3(1,0,0):vec3(0,0,1))),v=cross(u,l/r);
        float w=.010*r,open=0.0;
        for(int k=0;k<4;k++)open+=.25*unshaded(i,-l+(u*((k&1)==1?1.0:-1.0)+v*((k&2)==2?1.0:-1.0))*w,z);
        // And a little of what its light threw back from the walls and the road.
        sum+=(tall?vec3(590,285,92):vec3(80,25.5,1.8))*(E*open+.035/(r2+9.0))*darkAt[i].w*(1.0-smoothstep(600.0,900.0,r2));
    }
    return sum;
}
// The coarse light of the air, which has forgotten the lamp already.
vec3 coarse(vec3 p,vec3 n){
    vec2 grid=darkSpan.xy,at=clamp((p.xy-darkGrid.xy)*darkGrid.z,vec2(0.0),grid-1.0)+1.5;
    float up=clamp((p.z-darkGrid.w-.7)/1.9,0.0,1.0);
    vec2 cell=grid+2.0,size=cell*vec2(6,2);
    vec3 k=n*n,a=vec3(1e-6);
    for(int i=0;i<3;++i){
        vec2 uv=at+vec2((float(i*2)+(n[i]>0.0?0.0:1.0))*cell.x,0);
        a+=k[i]*mix(textureLod(sampler2D(airCells,linearSampler),uv/size,0.0).rgb,
                    textureLod(sampler2D(airCells,linearSampler),(uv+vec2(0,cell.y))/size,0.0).rgb,up);
    }
    return a;
}
// What is left of the light e. Baked light is grainy, and a small rest of two
// large numbers is all grain: so it is brought down in proportion to what the
// street without that lamp would give here (the coarse light of the air, which
// has forgotten the lamp already), unless clearly more than that is left over.
vec3 without(vec3 e,vec3 p,vec3 n){
    vec3 l=lost(p,n);
    if(l.r<=0.0)return e;
    vec3 a=coarse(p,n);
    vec3 rest=max(e*a/(a+l),e-l*1.18),lum=vec3(.3,.5,.2);
    // Of two large numbers' small rest neither the colour nor the last bit of
    // brightness can be believed: both come from the street round about, as far
    // as the lamp was what lit this place.
    float share=dot(l,lum)/dot(a+l,lum),low=dot(a,lum),y=dot(rest,lum);
    y=max(y,min(low*.8,dot(e,lum))*share);
    return mix(rest,a*(y/max(low,1e-6)),share);
}
@end

@vs mesh_vs
@include_block vertex_frame
layout(location=0) in vec3 position;
layout(location=1) in vec3 normal;
layout(location=2) in vec2 uv;
out vec3 world;
out vec3 surface;
out vec2 coord;
void main(){
    world=position; surface=normal; coord=uv;
    gl_Position=project(position);
}
@end

@block building_fs_1
layout(binding=1) uniform material {
    vec4 observer;
    vec4 mode; // type (0 and 3: -1 and 4 where the picture is a logarithm), tube power, mirror sign
};
layout(binding=0) uniform texture2D sheet;
layout(binding=0) uniform sampler linearSampler;
in vec3 world;
in vec3 surface;
in vec2 coord;
out vec4 color;
@end
@block building_fs_2
void main(){
    if(mode.z<0.0 && world.z<mode.w+.01) discard;
    // The shell's old east storefront would poke through the ticket hall.
    if(world.x>4.40 && world.x<7.80 && world.y>.76 && world.y<6.0 && world.z<3.5)discard;
    vec3 v=normalize(observer.xyz-world);
    vec3 n=normalize(surface+vec3(.00001));
    float facing=clamp(abs(dot(n,v)),0.0,1.0);
    vec3 c;
    if(mode.x<0.5){
        c=lightOf(texture(sampler2D(sheet,linearSampler),coord).rgb,mode.x<-.5);
#ifdef DARK
        // The plate has light and stone in one: both go down in proportion.
        vec3 there=coarse(world,n);
        c*=there/(there+lost(world,n));
#endif
        c+=TORCH*beamPower(world)*clamp(dot(n,normalize(carPose.xyz-world)),0.0,1.0)*min(vec3(.45),c*4.0+.05);
        c=haze(c,world,observer.xyz);
    } else if(mode.x<1.5) {
        c=red*mode.y*mix(0.35,1.0,smoothstep(0.0,0.9,facing))
          +vec3(.05,.035,.035)*(.3+.7*pow(1.0-facing,3.0));
    } else if(mode.x<2.5) {
        float seed=fract(sin(floor(world.x*2.8)*55.0+floor(world.y*2.7))*4375.17);
        float flicker=seed<.055 ? .84+.16*sin(observer.w*(19.0+seed*120.0)) : 1.0;
        c=warm*(3.0+14.0*pow(facing,5.0))*coord.x*flicker*mix(.25,1.0,smoothstep(.15,.45,coord.y));
        c+=vec3(.05,.035,.02)*(1.0-facing)*1.4;
    } else {
        n=normalize(n+.012*sin(world.yzx*7.0));
        vec3 refl=reflect(-v,n);
        vec3 ray=normalize(vec3(refl.xy,abs(refl.z)+.05));
        float signLight=max(dot(refl,normalize(vec3(0,-3.6,5.2)-world)),0.0);
        c=1.6*skyTone(lightOf(textureLod(sampler2D(sheet,linearSampler),skyUV(ray),0.0).rgb,mode.x>3.5))
          +(warm*1.4+red*1.2)*pow(signLight,60.0);
        if(forwardCar.w>.5 && mode.z>0.0 && distance(world,observer.xyz)<34.0){
            vec3 street=localReflection(world,refl,.055,c);
            c=mix(c,min(street,vec3(6)),.64);
        }
        c*=.05+.95*pow(1.0-facing,5.0);
        if(coord.x>.5) {
            // Beads on the panes catch the amber light of the foyer.
            vec2 p=world.xz*vec2(62,43);
            float h=fract(sin(dot(floor(p),vec2(13.61,41.89)))*3212.317);
            float bead=length(fract(p)-.5-vec2(h-.5,0)*.3);
            c+=vec3(.012,.018,.023)+warm*.28*step(.86,h)*(1.0-smoothstep(.03,.19,bead));
        }
    }
    color=vec4(c,1);
}
@end
@fs building_fs
@include_block headlights
@include_block sky_light
@include_block building_fs_1
@include_block building_fs_2
@end
@program building mesh_vs building_fs

@fs building_dark_fs
#define DARK 1
@include_block headlights
@include_block sky_light
@include_block building_fs_1
@include_block dark_light
@include_block building_fs_2
@end
@program building_dark mesh_vs building_dark_fs

@vs fullscreen
out vec2 screen;
void main(){
    vec2 p=vec2(gl_VertexIndex==1 ? 3.0:-1.0,gl_VertexIndex==2 ? 3.0:-1.0);
    screen=p;
    gl_Position=vec4(p,1.0,1.0);
}
@end

@fs sky_fs
@include_block sky_light
layout(binding=1) uniform sky_camera {
    vec4 skyEye; // w: the picture is a logarithm
    vec4 skyRight;
    vec4 skyFront;
    vec4 skyUp;
};
layout(binding=0) uniform texture2D sheet;
layout(binding=0) uniform sampler linearSampler;
in vec2 screen;
out vec4 color;
void main(){
    vec3 ray=normalize(skyFront.xyz+skyRight.xyz*(screen.x/skyRight.w)+skyUp.xyz*(screen.y/skyFront.w));
    ray.z=max(ray.z*skyUp.w,.004);
    vec3 night=lightOf(textureLod(sampler2D(sheet,linearSampler),skyUV(normalize(ray)),0.).rgb,skyEye.w>.5);
    float cloud=dot(night,vec3(.3,.5,.2));
    vec3 c=night/(1.+7.*cloud)+cityGlow(ray,skyEye.xyz)*(.7+.6*smoothstep(.004,.05,cloud));
    color=vec4(c,1);
}
@end
@program sky fullscreen sky_fs

@block randoms
vec2 hash22(vec2 p) {
    vec3 q=fract(p.xyx*vec3(.1031,.1030,.0973));
    q+=dot(q,q.yzx+33.33);
    return fract((q.xx+q.yz)*q.zy);
}
float noise1(uint n) {
    n=(n<<13u)^n;
    n=n*(n*n*15731u+789221u)+1376312589u;
    return float(n&2147483647u)/2147483647.0;
}
vec3 noise3(uint n) { return vec3(noise1(n),noise1(n+57131u),noise1(n+91711u)); }
@end

// Every drop that lands near you is followed by src/atmosphere.cpp from its fall
// to its last ring, as Rain.metal does on the chip. What there is to draw of
// it comes as xy, seconds since it landed, and a number: below 0 where water
// stands, seed, size and what of it this is.
@block struck
layout(location=0) in vec4 hit;
struct Struck { vec2 at; float age; float big; bool wet; int shape; uint seed; };
Struck struck(){
    uint n=uint(abs(hit.w))-1u; // whole numbers below 2^24, so exact
    return Struck(hit.xy,hit.z,.5+float((n>>4)&255u)*(1.5/255.0),hit.w<0.0,int(n&15u),n>>12);
}
@end

@vs ring_vs
@include_block vertex_frame
@include_block struck
out vec2 dropDelta;
out vec2 dropAge;
void main(){
    Struck d=struck();
    vec2 origin=floor((eyeTime.xy+vec2(-camRight.y,camRight.x)*3.5)*8.0)/8.0-vec2(6.0);
    float age=max(d.age,.004);
    vec2 corner=vec2((gl_VertexIndex&1)==1?1.0:-1.0,(gl_VertexIndex&2)==2?1.0:-1.0);
    dropDelta=corner*(.022+.40*age*(.8+.2*d.big));
    dropAge=vec2(age,d.big);
    vec2 uv=(d.at-origin+dropDelta)/12.0;
    gl_Position=vec4((uv*2.0-1.0)*vec2(1,-motion.w),0,1);
}
@end
@fs ring_fs
in vec2 dropDelta;
in vec2 dropAge;
out vec4 color;
void main(){
    float age=dropAge.x,r=length(dropDelta)+.00001,c=r/age;
    float train=smoothstep(.13,.20,c)*exp(-pow(max(c-.22,0.0),2.0)*160.0);
    float wave=1560.0*c*c;
    float s=cos(520.0*c*c*r)*exp(-wave*wave*age*.00004)*train*.30/(1.0+r*11.0);
    s*=exp(-age*2.4)*smoothstep(0.0,.05,age);
    float dent=r/.012;
    s+=.9*dent*exp(-dent*dent*.7-age*26.0);
    s*=.30*pow(dropAge.y,4.0)*(1.0-smoothstep(.665,.95,age));
    color=vec4(dropDelta/r*s,0,0);
}
@end
@program rings ring_vs ring_fs


// A passing car lights the same streaks, splashes, mist and wet pavement.
// Use the model's lamp midpoint and half-spacing to resolve the two beams.
@block passing_lights
vec3 passingBeam(vec3 point,vec4 lamp,vec4 axis){
    vec3 d=point-lamp.xyz;
    float along=dot(d.xy,axis.xy);
    if(along<=0.0 || along>21.0)return vec3(0);
    float y=abs(dot(d.xy,vec2(axis.y,-axis.x)));
    float z=d.z-axis.z*along;
    float spread=.28+.31*along;
    float side=abs(y-axis.w)/spread;
    float spot=(1.0-smoothstep(.24,1.26,side))*(1.0-smoothstep(.2,.6+.089*along,z));
    spot*=smoothstep(.0,.7,along)*(1.0-smoothstep(11.0,21.0,along));
    return vec3(1,.80,.58)*spot*lamp.w/(1.0+.032*along*along);
}
@end

@block road_uniforms
layout(binding=1) uniform road_frame {
    vec4 roadEye;
    vec4 roadRight;
    vec4 roadAhead;
    vec4 viewport; // reciprocal dimensions, Y orientation, 1 = no live mirror (rear camera, up on the hill)
    vec4 calm;     // x: 1 = rear camera, y: the block's first capture, z: the sky is a logarithm
    vec4 roadWind;
    vec4 pavement; // material, mirror height, quality, active passing cars
    vec4 roadLamps[2];
    vec4 roadAxes[2];
};
@end

// The mirror again at a third and a ninth of its size, side by side in one
// sheet. They stand in for its mip levels 1.6 and 3.2.
@block soft_mirror
layout(binding=7) uniform texture2D mirrored;
layout(binding=13) uniform texture2D broadLights;
layout(binding=0) uniform sampler linearSampler;
vec3 mirrorAt(vec2 uv,float lod){
    uv=clamp(uv,vec2(0.0),vec2(1.0));
    vec2 size=vec2(textureSize(sampler2D(broadLights,linearSampler),0));
    vec2 wideAt=vec2(.75,0.0)+clamp(uv*vec2(.25,.333333),.6/size,vec2(.25,.333333)-.6/size);
    if(lod>=3.17)return textureLod(sampler2D(broadLights,linearSampler),wideAt,0.0).rgb;
    vec2 softAt=clamp(uv*vec2(.75,1.0),.6/size,vec2(.75,1.0)-.6/size);
    vec3 soft=textureLod(sampler2D(broadLights,linearSampler),softAt,0.0).rgb;
    if(lod>=1.585)return mix(soft,textureLod(sampler2D(broadLights,linearSampler),wideAt,0.0).rgb,(lod-1.585)/1.585);
    return mix(textureLod(sampler2D(mirrored,linearSampler),uv,0.0).rgb,soft,max(lod,0.0)/1.585);
}
@end

// The sea stands level under the whole town: six crossing waves, the night
// sky in them, and near by the live mirror.
@fs sea_fs
@include_block sky_light
@include_block road_uniforms
@include_block soft_mirror
layout(binding=4) uniform texture2D horizon;
layout(binding=12) uniform texture2D windField;
layout(binding=1) uniform sampler repeatSampler;
in vec3 world;
in vec3 surface;
in vec2 coord;
out vec4 color;
void main(){
    vec2 p=world.xy;
    vec3 v=roadEye.xyz-world;
    float dist=length(v),t=roadEye.w;
    v/=dist;
    vec2 g=vec2(0),q=p;
    float amp=.055,k=.9;
    for(int i=0;i<6;++i){
        float a=1.3+float(i)*1.9;
        vec2 d=vec2(cos(a),sin(a));
        g+=d*cos(dot(q,d)*k+t*sqrt(9.8*k)*.55+sin(dot(q,d.yx)*k*.6))*amp;
        amp*=.86;k*=1.72;q+=g*.3;
    }
    g/=1.0+dist*.012;
    // Rain roughens it close by.
    if(dist<40.0){
        vec2 a=textureLod(sampler2D(windField,repeatSampler),p*.5+vec2(.31,.17)*t,0.0).xy-.5;
        vec2 b=textureLod(sampler2D(windField,repeatSampler),p*.83-vec2(.23,.29)*t,0.0).yx-.5;
        g+=(a+b)*.16*(1.0-dist/40.0);
    }
    vec3 n=normalize(vec3(g,1));
    float fresnel=.02+.98*pow(1.0-clamp(dot(n,v),0.0,1.0),5.0);
    vec3 d=reflect(-v,n);
    vec3 up=normalize(vec3(d.xy,max(d.z,.01)));
    vec3 image=skyTone(lightOf(textureLod(sampler2D(horizon,linearSampler),skyUV(up),2.0).rgb,calm.z>.5))*.9
              +cityGlow(normalize(vec3(d.xy,abs(d.z))),roadEye.xyz)*.8;
    if(viewport.w<1.0){
        vec2 push=vec2(dot(n.xy,roadRight.xy)*roadRight.w,dot(n.xy,roadAhead.xy)*roadAhead.w)*.55;
        vec2 uv=gl_FragCoord.xy*viewport.xy+push*vec2(1,viewport.z);
        float edge=smoothstep(0.0,.05,uv.x)*(1.0-smoothstep(.95,1.0,uv.x))*(1.0-viewport.w);
        image=mix(image,mirrorAt(uv,1.5),edge);
    }
    color=vec4(distant(vec3(.0012,.0024,.0030)+image*fresnel,world,roadEye.xyz),1);
}
@end
@program sea mesh_vs sea_fs

@vs road_vs
@include_block vertex_frame
layout(location=0) in vec3 position;
layout(location=1) in vec4 normal;
layout(location=2) in vec2 uv;
out vec3 world;
out vec3 surface;
out vec2 coord;
flat out float taken; // which of the block's captures shows this place
void main(){
    world=position; surface=normal.xyz; coord=uv;
    gl_Position=project(position);
    taken=max(0.0,normal.w*127.0);
}
@end

@block ground_fs_1
layout(binding=0) uniform texture2D sheet;
layout(binding=1) uniform texture2D water;
layout(binding=2) uniform texture2D tarColor;
layout(binding=3) uniform texture2D tarShape;
layout(binding=4) uniform texture2D horizon;
layout(binding=6) uniform texture2D waves;
layout(binding=8) uniform texture2D way;
layout(binding=9) uniform texture2D terrain;
layout(binding=11) uniform texture2D pond;
layout(binding=12) uniform texture2D windField;
layout(binding=1) uniform sampler repeatSampler;
@end
@block ground_fs_2
in vec3 world;
in vec3 surface;
in vec2 coord;
flat in float taken;
out vec4 color;

vec3 flowNoise(vec2 uv){
    vec3 n=textureLod(sampler2D(windField,repeatSampler),uv,0.0).rgb;
    return vec3(n.xy*2.0-1.0,n.z);
}
// Cross-fade two advected sheets so downhill water never snaps back in place.
vec3 running(vec2 p,vec2 drift,float time,float span){
    vec2 k=fract(time*.9+vec2(0,.5));
    return mix(flowNoise((p-drift*((k.x-.5)/.9))/span),
               flowNoise((p-drift*((k.y-.5)/.9))/span+.37),abs(1.0-2.0*k.x));
}
#ifdef DARK
// Strong water glitters far off unless it is read as coarsely as it is seen.
vec3 pouring(vec2 p,vec2 drift,float time,float span,float lod){
    vec2 k=fract(time*.9+vec2(0,.5));
    lod=max(0.0,lod-log2(span));
    vec3 n=mix(textureLod(sampler2D(windField,repeatSampler),(p-drift*((k.x-.5)/.9))/span,lod).rgb,
               textureLod(sampler2D(windField,repeatSampler),(p-drift*((k.y-.5)/.9))/span+.37,lod).rgb,abs(1.0-2.0*k.x));
    return vec3(n.xy*2.0-1.0,n.z);
}
#endif
float bank(vec2 uv){
    return textureLod(sampler2D(terrain,linearSampler),uv,0.0).z;
}
void main(){
    vec2 p=world.xy;
    // The city pavement runs beneath the Marlow. The terrazzo owns this
    // patch of the shared kerb plane, including on the reflected view.
#ifdef CUT
    if(p.x> -4.4 && p.x<7.8 && p.y>.70 && p.y<6.0 && abs(world.z-.16)<.04)discard;
#endif
    vec3 v=roadEye.xyz-world;
    float dist=max(.01,length(v));
    v/=dist;
    float t=roadEye.w;
    vec2 uv=gl_FragCoord.xy*viewport.xy;
    Puddles lie=puddles(p);
    vec3 w=texture(sampler2D(water,repeatSampler),lie.a).rgb;
    w.r=mix(w.r,texture(sampler2D(water,repeatSampler),lie.b).r,lie.mix_);
    int style=int(pavement.x+.5);
    bool slab=style==4, setts=style==3, paint=style==1 || style==2;
    vec2 mapUV=(p+vec2(352,80))/vec2(704,520);
    vec4 field=textureLod(sampler2D(terrain,linearSampler),mapUV,0.0);
    float openAir=1.0-smoothstep(.35,1.3,field.y-world.z);
    if(abs(p.x)<9.5 && p.y<-.8 && p.y> -5.0){
        float edge=length(max(vec2(abs(p.x)-3.8,-2.51-p.y),vec2(0.0)));
        openAir=smoothstep(1.19,1.27,edge);
    }
#ifdef DARK
    for(int j=0;j<4;j++){
        vec2 a=abs(p-bare[j].xy),b=abs(p-bare[j].zw);
        if(min(max(a.x,a.y),max(b.x,b.y))<.8)openAir=1.0;
    }
#endif
    vec2 a=p/(slab ? 2.7:setts?5.0:3.0);
    vec2 b=mat2(-.5885,.8085,-.8085,-.5885)*a*.91+vec2(.37,.61);
    float pick=smoothstep(.44,.56,w.g);
    a.y=-a.y; b.y=-b.y;
    vec3 col,shape;
    // The caller binds the stone that belongs to this pavement.
    col=texture(sampler2D(tarColor,repeatSampler),a).rgb;
    shape=texture(sampler2D(tarShape,repeatSampler),a).rgb;
    if(setts)shape.b=clamp(dot(col,vec3(1.6)),0.0,1.0);
    else if(!slab){
        col=mix(col,texture(sampler2D(tarColor,repeatSampler),b).rgb,pick);
        shape=mix(shape,texture(sampler2D(tarShape,repeatSampler),b).rgb,pick);
    }
    vec2 stone=shape.rg*2.0-1.0;
    vec3 ng=normalize(surface);
    vec2 offset=abs(p-roadEye.xy);
    float weight=1.0-smoothstep(.44,.50,max(offset.x,offset.y)/24.0);
    vec4 live=textureLod(sampler2D(pond,repeatSampler),p/24.0,0.0)*weight;
    float stir=length(live.xy);
    vec2 center=floor((roadEye.xy+vec2(-roadRight.y,roadRight.x)*3.5)*8.0)/8.0;
    vec2 q=(p-center)/12.0+.5;
    float nearRing=1.0-smoothstep(.42,.50,max(abs(q.x-.5),abs(q.y-.5)));
    vec2 slope=textureLod(sampler2D(waves,repeatSampler),q,0.0).rg*mix(.24,1.0,nearRing);
    // A soft wind on otherwise still water. Foot and tyre impulses are
    // persistent, pinned to world metres and damped at the water's edge.
    slope=(slope+flowNoise(p/3.1-roadWind.xy*.05).xy*.010)*openAir+live.xy*3.4;
    float steep=length(ng.xy);
    float lift=live.z,froth=live.w;
    if(steep>.02 && dist<48.0 && calm.x<.5){
        vec2 down=ng.xy/steep;
        vec3 n=running(p,down*(.5+4.0*steep),t,.62);
        vec3 m=running(p,down*(.8+6.0*steep),t*1.13+.3,2.3);
        float k=smoothstep(.02,.07,steep);
        slope+=k*(n.xy*.16+m.xy*.10-down*smoothstep(.50,.62,m.z)*.05);
        lift+=k*(.010*(m.z-.45)+.006*(n.z-.45));
    }
    float gutter=slab?0.0:gutterAt(field.z);
#ifdef DARK
    float coarse_=log2(256.0*sqrt(length(dFdx(p))*length(dFdy(p)))+1e-6);
#endif
    if(gutter>.01 && dist<45.0 && calm.x<.5){
        vec2 e=.3/vec2(704,520);
        vec2 dx=vec2(bank(mapUV+vec2(e.x,0))-bank(mapUV-vec2(e.x,0)),bank(mapUV+vec2(0,e.y))-bank(mapUV-vec2(0,e.y)));
        vec2 along=normalize(vec2(dx.y,-dx.x)+1e-5);
        float way=clamp(dot(along,ng.xy)*60.0+.9,-1.6,1.6),river=0.0;
#ifdef DARK
        // It runs off along the kerb, and its front is seen going.
        vec2 from=vec2(0);
        for(int j=0;j<2;j++)if(burst[j].w>0.0){
            float r=distance(p,burst[j].xy);
            if(r<26.0){river=max(river,burst[j].w*(1.0-smoothstep(0.0,1.0,(r-min(burst[j].z*1.6,17.0))/3.0+.5)));from=burst[j].xy;}
        }
        if(river>0.0){river*=smoothstep(-2.6,-1.0,dot(along,p-from)*sign(way));way*=1.0+2.2*river;}
#endif
        vec3 n=running(p,along*way*.42,t,.42);
        vec3 m=running(p,along*way*.55,t*1.21,1.2);
#ifdef DARK
        if(river>0.0){n=pouring(p,along*way*.42,t,.42,coarse_);m=pouring(p,along*way*.55,t*1.21,1.2,coarse_);}
#endif
        slope+=min(gutter,1.0)*(n.xy*.15+m.xy*.09)*(1.0+1.3*river);
        lift+=min(gutter,1.0)*(.010*(m.z-.5)+.016*river);
        froth+=min(gutter,1.0)*river*.7*smoothstep(.52,.72,m.z);
    }
#ifdef DARK
    for(int j=0;j<2;j++)if(burst[j].w>0.0 && dist<45.0){      // round the hole it stands and boils, and spreads
        vec2 d=p-burst[j].xy;
        float r=length(d),wide=min(1.0+burst[j].z*.5,3.4);
        if(r>wide+1.2)continue;
        vec3 n=pouring(p,d/max(r,.05)*.9,t*1.3,.55,coarse_);
        float k=burst[j].w*(1.0-smoothstep(-.6,1.2,r-wide+(n.z-.5)*1.4));
        slope+=k*n.xy*.45*exp(-r*.35);
        lift+=k*(.030+.012*(n.z-.5));
        froth+=k*.8*exp(-r*1.1)*smoothstep(.35,.7,n.z);
    }
#endif
    float depth=poolLevel(w.r,shape.b,slab,setts,clamp((1.0-ng.z)*40.0,0.0,1.0))
                 +gutter+lift*55.0+eavesAt(p)*2.2; // under the canopy too: feet and wind carry it in
    float pool=max(smoothstep(-.7,.5,depth),min(stir*14.0,1.0)*smoothstep(-2.6,-.6,depth));
    float damp=smoothstep(-2.6,-.2,depth);
    vec3 dry=col*(slab ? vec3(.5,.48,.46):setts?vec3(.42,.41,.41):vec3(.12,.125,.135));
    if(paint)dry=mix(style==1?vec3(.42,.41,.38):vec3(.46,.24,.025),dry,smoothstep(.30,.62,shape.b+.70*(w.g-.5))*.75);
    vec3 c=mix(dry,dry*vec3(.22,.22,.25),mix(.45,.93,damp)*(paint?.5:1.0));
    if(!slab&&!setts&&!paint)c=mix(c,vec3(.004),w.b*.6);
    vec3 glow=texture(sampler2D(sheet,linearSampler),coord).rgb;
#ifdef DARK
    glow=without(glow,world,ng);
#endif
    vec3 lean=texture(sampler2D(way,linearSampler),coord).rgb*2.0-1.0;
    c*=glow*max(.15,1.0+1.6*dot(stone,lean.xy)*(1.0-pool));
    float flatN=clamp(dot(v,ng),0.0,1.0);
    float graze=pow(1.0-flatN,3.0);
    c+=glow*(slab?.022:.075)*(.25+graze)*mix(.35,1.0,w.g)*(1.0-pool)*mix(1.0,.45,damp)*(.55+.9*shape.b);

    vec2 wave=slope*max(smoothstep(-.8,.5,depth),pool)/(1.0+dist*.03);
    vec2 skin=mix(stone*.30,wave,pool);
    vec3 normalWet=normalize(ng+vec3(skin,0));
    float nv=clamp(dot(normalWet,v),0.0,1.0);
    float fresnel=.02+.98*pow(1.0-mix(flatN,nv,.5),5.0);
    float film=mix(mix(.16,.55,w.g)*(.4+.6*damp),1.0,pool);
    vec2 push=.7*vec2(dot(skin,roadRight.xy)*roadRight.w,dot(skin,roadAhead.xy)*roadAhead.w);
    push.y=clamp(push.y,-.22,.22)*viewport.z;
    float level=clamp(1.5-abs(world.z-pavement.y)*5.0,0.0,1.0)*(1.0-viewport.w);
    float beaten=clamp(dist*.045-.12,0.0,1.0)*.030;
    vec3 image=vec3(0);
    if(level<1.0){
        // Away from the mirror's plane: the street as the nearest captures saw it.
        vec3 ray=normalize(reflect(-v,normalWet)+vec3(0,0,.02));
        float rough=mix(.35,.05,pool);
        image=boxReflection(world,ray,calm.y+taken,rough);
    }
    if(level>0.0){
        // Small waves crowd many lamps into one pixel. Take their mean, or it crawls.
        vec2 many=vec2(textureSize(sampler2D(mirrored,linearSampler),0)),bx=dFdx(uv+push)*many,by=dFdy(uv+push)*many;
        float soft=clamp(.5*log2(max(max(dot(bx,bx),dot(by,by)),1.0))+min(length(wave)*14.0,1.6),0.0,5.0);
        vec3 live;
        if(pool>.98 && beaten<.002)live=mirrorAt(uv+push,soft);
        else{
            // Each look is as wide as the gap to the next, or it shows as dots.
            float jitter=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))));
            float smear=mix(.11,beaten,pool);
            float lod=max(mix(2.6,soft,pool),log2(max(1.0,smear*.25*float(textureSize(sampler2D(mirrored,linearSampler),0).y)))-.7);
            int samples=pavement.z>.5 ? 8:5;
            live=vec3(0);
            for(int i=0;i<samples;++i){
                float k=(float(i)+jitter)*2.0/float(samples)-1.0;
                live+=mirrorAt(uv+push*vec2(.35,.55+.45*pool)+vec2(0,k*smear),lod);
            }
            live/=float(samples);
        }
        image=mix(image,live,level);
    }
    c=mix(c,image,fresnel*film);
    c+=(glow+image)*.10*froth*smoothstep(.35,.75,w.g*.4+shape.b*.8)*(.3+.7*pool);
    vec3 halfDir=normalize(v+normalize(carPose.xyz-world));
    float torch=beamPower(world);
    if(torch>0.0)c+=TORCH*torch*(dry*(paint?2.6:1.5)+pow(max(0.0,dot(normalWet,halfDir)),mix(24.0,400.0,pool))*mix(.10,.9,pool));
    if(dist<42.0){
        for(int i=0;i<int(pavement.w);++i){
            vec3 poolLight=passingBeam(world,roadLamps[i],roadAxes[i]);
            if(poolLight.r>.001){
                vec3 h=normalize(v+normalize(roadLamps[i].xyz-world));
                float spec=pow(max(0.0,dot(normalWet,h)),mix(18.0,220.0,pool));
                poolLight*=mix(.08,1.0,localShadow(world,roadLamps[i].xyz));
                c+=poolLight*(dry*(paint?2.1:1.3)+spec*mix(.22,.86,pool))*(1.0-smoothstep(28.0,42.0,dist));
            }
        }
    }
    color=vec4(distant(c,world,roadEye.xyz),1);
}
@end
@fs ground_fs
@include_block passing_lights
@include_block headlights
@include_block sky_light
@include_block pond_common
@include_block road_uniforms
@include_block ground_fs_1
@include_block soft_mirror
@include_block ground_fs_2
@end
// A shader that may discard cannot be sorted behind what hides it, so only what
// has holes is drawn with this one.
@fs ground_cut_fs
#define CUT 1
@include_block passing_lights
@include_block headlights
@include_block sky_light
@include_block pond_common
@include_block road_uniforms
@include_block ground_fs_1
@include_block soft_mirror
@include_block ground_fs_2
@end
// Only where a street lamp is out or water comes out of the ground.
@fs ground_dark_fs
#define CUT 1
#define DARK 1
@include_block passing_lights
@include_block headlights
@include_block sky_light
@include_block pond_common
@include_block road_uniforms
@include_block ground_fs_1
@include_block soft_mirror
@include_block dark_light
@include_block ground_fs_2
@end
@program road road_vs ground_fs
@program road_cut road_vs ground_cut_fs
@program road_dark road_vs ground_dark_fs

@block air
@include_block passing_lights
@include_block vertex_frame
@include_block randoms
out vec2 across;
out vec3 lighting;
layout(binding=3) uniform storm {
    vec4 lamps[16];
    vec4 car;
    vec4 axle;
    vec4 gust; // world displacement, wind velocity
    vec4 impacts; // 1: nothing that jumps, active passing cars, ground under the lens, lamps
    vec4 airGrid; // where it starts, 1 / its step
    vec4 passing[2];
    vec4 axes[2];
    vec4 airSpan; // texels in x and y
    vec4 lid;     // the picture of the streets from straight above: its corner, 1 / its width, its top
    vec4 lidDeep; // how deep it goes, how much of the live mirror there is
};
layout(binding=10) uniform texture2D rainMap;
// What hangs in the air every 6 m, six ways and at two heights: twelve small
// pictures in one sheet, each with a texel of margin.
layout(binding=17) uniform texture2D airSheet;
layout(binding=2) uniform sampler rainSample;
vec4 field(vec2 xy){
    vec2 uv=(xy+vec2(352,80))/vec2(704,520);
    vec4 f=textureLod(sampler2D(rainMap,rainSample),uv,0.0);
    f.y=texelFetch(sampler2D(rainMap,rainSample),clamp(ivec2(uv*vec2(1408,1040)),ivec2(0),ivec2(1407,1039)),0).y;
    if(abs(xy.x)<9.5 && xy.y> -5.0 && xy.y<-.8){
        float lip=length(max(vec2(abs(xy.x)-3.8,-2.51-xy.y),vec2(0.0)));
        f.y=lip<1.25 ? 5.7:f.x;
    }
    return f;
}
vec3 airGlow(vec3 p,vec3 n){
    vec2 grid=airSpan.xy;
    vec2 at=clamp((p.xy-airGrid.xy)*airGrid.z,vec2(0.0),grid-1.0)+1.5;
    float up=clamp((p.z-impacts.z-.7)/1.9,0.0,1.0);
    vec2 cell=grid+2.0,size=cell*vec2(6,2);
    vec3 k=n*n,c=vec3(0);
    for(int i=0;i<3;++i){
        float side=float(i*2)+(n[i]>0.0?0.0:1.0);
        vec2 uv=at+vec2(side*cell.x,0);
        c+=k[i]*mix(textureLod(sampler2D(airSheet,rainSample),uv/size,0.0).rgb,
                    textureLod(sampler2D(airSheet,rainSample),(uv+vec2(0,cell.y))/size,0.0).rgb,up);
    }
    return c;
}
// A drop is a small lens. It shows what is behind it, so lamps beyond it make
// it burn and lamps behind you hardly do.
vec3 airLight(vec3 p) {
    vec3 v=normalize(p-eyeTime.xyz);
    vec3 c=vec3(.004,.007,.011)+.10*airGlow(p,v)+.015*airGlow(p,vec3(0,0,1));
    if(dot(p.xy,p.xy)<2500.0){
        vec2 d=max(abs(p.xy-vec2(0,-1.9))-vec2(4.6,1.8),vec2(0));
        vec3 s=max(abs(p-vec3(0,-3.5,6))-vec3(4.4,.1,1.2),vec3(0));
        float bright=.35+1.6*pow(max(0.0,dot(v,normalize(vec3(clamp(p.x,-4.0,4.0),-2,4.6)-p))),3.0);
        c+=bright*(vec3(1,.402,.105)*.85*(p.z<3.7 ? 1.0:.12)/(1.0+.8*dot(d,d))
                   +vec3(1,.03,.018)*.60/(1.0+.9*dot(s,s)));
    }
    for(int i=0;i<int(impacts.w);++i){
        vec3 q=lamps[i].xyz-p;
        float r=dot(q,q);
        if(r<600.0){
            vec3 dir=q*inversesqrt(.001+r);
            float ahead=max(0.0,dot(v,dir)),gain=.45+3.2*ahead*ahead*ahead*ahead*ahead;
            c+=gain*(lamps[i].w>.5?vec3(1,.5,.17)*2.1*smoothstep(.05,.55,dir.z):vec3(1,.32,.03))/(.4+r);
        }
    }
    for(int i=0;i<int(impacts.y);++i){
        vec3 l=passingBeam(p,passing[i],axes[i]);
        float back=max(0.0,-dot(v.xy,axes[i].xy));
        c+=l*(.16+.61*back*back);
    }
    if(axle.w>.01){                          // the headlamps' own weather
        vec3 e=p-(car.xyz+vec3(axle.xy*2.2,.68));
        float r=length(e);
        c+=vec3(1.02,.92,.74)*(18.6*axle.w)*smoothstep(.80,.99,dot(e.xy,axle.xy)/max(r,.01))/(r*r+6.0);
    }
    return c;
}
// The highest thing over a place, which is what the rain meets first: walls,
// steps, cars and shoulders from the picture, roofs further off from the map.
@image_sample_type lidStill unfilterable_float
layout(binding=18) uniform texture2D lidStill;
@image_sample_type lidMoving unfilterable_float
layout(binding=19) uniform texture2D lidMoving;
@sampler_type lidExact nonfiltering
layout(binding=6) uniform sampler lidExact;
bool canopy(vec2 p){
    if(abs(p.x)>5.05 || p.y< -3.76 || p.y>.8)return false;
    return length(max(vec2(abs(p.x)-3.8,-2.51-p.y),vec2(0.0)))<1.25;
}
float roofAt(vec2 p){
    ivec2 at=ivec2((p+vec2(352,80))*2.0);
    return texelFetch(sampler2D(rainMap,rainSample),clamp(at,ivec2(0),ivec2(1407,1039)),0).y;
}
float lidAt(vec2 p){
    vec2 uv=(p-lid.xy)*lid.z;
    if(min(uv.x,uv.y)<.002 || max(uv.x,uv.y)>.998)return roofAt(p);
    uv.y=1.0-uv.y;
    float d=min(texelFetch(sampler2D(lidStill,lidExact),ivec2(uv*vec2(textureSize(sampler2D(lidStill,lidExact),0))),0).r,
                texelFetch(sampler2D(lidMoving,lidExact),ivec2(uv*vec2(textureSize(sampler2D(lidMoving,lidExact),0))),0).r);
    float z=d<1.0?lid.w-d*lidDeep.x:-100.0;
    // The Marlow's own front is not part of any block.
    if(abs(p.x)<9.5 && p.y> -4.0 && p.y<45.0)z=max(z,canopy(p)?5.7:p.y> -.8?roofAt(p):-100.0);
    return z;
}
vec2 quadCorner() {
    return vec2((gl_VertexIndex&1)==1 ? 1.0:-1.0,(gl_VertexIndex&2)==2 ? 1.0:-1.0);
}
// A drop as one exposure sees it: a short stroke along the way it moves.
void stroke(vec3 p,vec3 velocity,float width,float exposure,vec3 light){
    vec3 endPoint=p-(velocity-vec3(motion.yz,0))*exposure;
    vec4 a=project(p), b=project(endPoint);
    if(min(a.w,b.w)<.22)return;
    vec2 sa=a.xy/a.w*extent.xy*.5,sb=b.xy/b.w*extent.xy*.5,d=sb-sa;
    float len=length(d),radius=width*camRight.w/a.w*extent.x*.5,drawn=max(radius,.62);
    vec2 dir=len>.01?d/len:vec2(0,1),side=vec2(-dir.y,dir.x);
    vec4 c=across.y>0.0 ? b:a;
    vec2 at=(across.y>0.0?sb+dir*drawn:sa-dir*drawn)+side*across.x*drawn;
    gl_Position=vec4(at*extent.zw*2.0*c.w,c.zw);
    lighting=light*min(1.0,radius/drawn)*mix(1.0,2.0*drawn/(len+2.0*drawn),.72);
}
@end
@vs rain_vs
@include_block air
layout(binding=11) uniform texture2D sheets;
layout(binding=3) uniform sampler airRepeat;
out vec2 fogUV;
out vec2 curtain;
void main(){
    int k=gl_InstanceIndex;
    vec2 corner=quadCorner();
    fogUV=vec2(0);
    curtain=vec2(0);
    across=corner;
    gl_Position=vec4(2,2,2,1);
    lighting=vec3(0);
    vec3 h=noise3(uint(k)*3u+11u), h2=noise3(uint(k)*3u+5003u);
    vec2 ahead=vec2(-camRight.y,camRight.x);
    if(k<225){
        // Where it comes down hardest the ground smokes. The cells stay put as the lens turns.
        vec2 cell=floor((eyeTime.xy+ahead*9.0)/3.1)+vec2(k%15,k/15)-7.0;
        uint cx=uint(int(cell.x)),cy=uint(int(cell.y));
        vec2 seed=vec2(noise1(cx*7349u+cy*9151u),noise1(cx*919u+cy*3571u));
        vec2 xy=(cell+seed)*3.1,d=xy-eyeTime.xy;
        float dist=length(d);
        if(dist>24.0 || dist<1.6 || dot(d,ahead)<-1.0)return;
        vec4 f=field(xy);
        if(f.y>f.x+.45)return;
        vec3 p=vec3(xy,f.x+.10);
        if(motion.w==1.0 && dist<3.5 && p.z<lidAt(xy)-.1)return;
        float size=.52+.2*seed.y,rise=corner.y*size;
        vec3 q=vec3(xy+camRight.xy*corner.x*3.2*size,p.z+rise);
        gl_Position=project(q);
        if(gl_Position.w<.2){gl_Position=vec4(2,2,2,1);return;}
        float surge=.5+.5*sin(eyeTime.w*.55+xy.x*.21+xy.y*.13+2.0*seed.x);
        lighting=(airLight(p)+.35*airGlow(p,vec3(0,0,1))+.12*airGlow(p,normalize(eyeTime.xyz-p)))
                *.10*(.35+.65*surge)*(1.0-smoothstep(15.0,24.0,dist))*smoothstep(.35,2.2,dist)*exp(-dist*.018);
        fogUV=vec2(1.0+fract((seed.x*5.0+seed.y)/6.0)*.999,eyeTime.w);
        curtain=vec2(rise+.10,0);        // height over the ground
        return;
    }
    // One close by, nine in the street, six down the road, each of those many
    // drops at once. It comes in sheets that the wind drags along.
    uint layer=uint(k)%16u;
    bool nearDrop=layer==0u,farDrop=layer>=10u;
    float span=nearDrop?5.0:farDrop?70.0:22.0,tall=nearDrop?5.0:farDrop?24.0:14.0;
    float speed=7.4+2.4*h2.x;
    vec2 home=eyeTime.xy+ahead*span*.43;
    vec2 xy=home+(fract(h.xy+(gust.xy-home)/span)-.5)*span;
    float mid=eyeTime.z+tall*.10;
    float z=mid+(fract(h.z-(eyeTime.w*speed+mid)/tall)-.5)*tall;
    vec3 p=vec3(xy,z);
    float n=textureLod(sampler2D(sheets,airRepeat),(xy-gust.xy*1.7)*.019,0.0).b;
    if(h2.y>.30+.70*mix(smoothstep(.30,.66,n+.10*(h2.z-.5)),.6,impacts.x*.7))return;
    float dist=length(p-eyeTime.xyz);
    bool riding=motion.w==1.0;
    if(dist<(riding?1.0:.45))return;
    vec4 clip=project(p);
    if(clip.w<.22 || abs(clip.x)>clip.w+.65 || abs(clip.y)>clip.w+.72)return;
    if(abs(xy.x)<8.4 && xy.y>.65 && xy.y<13.0 && z<11.5)return;
    if(z<lidAt(xy))return;
    vec3 go=vec3(gust.zw*(.8+.4*h2.x),-speed);
    if(riding && dist<4.0){ // none of its stroke may cross into the car you sit in
        vec3 way=(go-vec3(motion.yz,0))/42.0;
        for(int i=1;i<4;++i){vec3 a=p-way*(float(i)/3.0);if(a.z<lidAt(a.xy)+.04)return;}
        for(int i=0;i<4;++i)if(z<lidAt(xy+vec2((i&1)==1?.16:-.16,(i&2)==2?.16:-.16))-.02)return;
    }
    float fade=(nearDrop?smoothstep(.45,1.6,dist):farDrop?smoothstep(7.0,16.0,dist):smoothstep(1.2,4.0,dist))*exp(-dist*.022);
    stroke(p,go,(.0006+.0006*h2.x*h2.x)*(farDrop?1.9:1.0),nearDrop?1.0/70.0:1.0/42.0,
           airLight(p)*((nearDrop?.55:farDrop?2.6:1.0)*4.4*fade*mix(1.0,.6,impacts.x)));
}
@end

// One that lands near you: its last metre, then what it throws up from
// whatever it met. Rain.metal, sparkVertex.
@vs splash_vs
@include_block air
@include_block struck
layout(binding=12) uniform texture2D reflectedLight;
out vec2 fogUV;
out vec2 curtain;
// Low over the road a drop shows about what the water under it shows.
vec3 lowMirror(vec3 p){
    vec4 c=project(p);
    float k=clamp(1.4-abs(p.z-motion.x)*3.0,0.0,1.0)*lidDeep.y;
    if(k<=0.0 || c.w<.2)return vec3(0);
    vec2 uv=clamp(c.xy/c.w*vec2(.5,-.5*axle.z)+.5,vec2(.02),vec2(.98));
    return k*min(textureLod(sampler2D(reflectedLight,rainSample),vec2(.75,0)+uv*vec2(.25,.333333),0.0).rgb,vec3(3));
}
void main(){
    vec2 corner=quadCorner();
    across=corner;
    fogUV=vec2(0);
    curtain=vec2(0);
    lighting=vec3(0);
    gl_Position=vec4(2,2,2,1);
    Struck d=struck();
    float age=d.age,big=d.big,seed=noise1(d.seed);
    vec4 f=field(d.at);
    float g=f.w+(f.z>.01?.16:0.0),z=lidAt(d.at);
    if(z<-50.0)z=g;
    if(z>eyeTime.z+.3)return;               // over your head
    int kind=2;                             // 0 damp stone, 1 standing water, 2 a thing, 3 the sea
    vec2 lean=vec2(0);
    if(z<-1.0 && g<.5){kind=3;z=-1.7;}
    else if(abs(z-g)<.07)kind=d.wet?1:0;
    vec3 at=vec3(d.at,z);
    float dist=length(eyeTime.xyz-at),fade=exp(-dist*.03);
    if(age<0.0){                            // still falling
        vec3 go=vec3(gust.zw,-8.6);
        stroke(at+go*age,go,.0008*big,1.0/55.0,airLight(at)*4.0*fade);
        return;
    }
    if(kind==2){
        const float c=.056;
        lean=clamp(vec2(lidAt(d.at-vec2(c,0))-lidAt(d.at+vec2(c,0)),lidAt(d.at-vec2(0,c))-lidAt(d.at+vec2(0,c)))/(2.0*c),vec2(-1.6),vec2(1.6));
    }
    bool pool=kind==1 || kind==3;
    vec3 v=(eyeTime.xyz-at)/dist,n=normalize(vec3(lean,1));
    if(d.shape>=3){
        // A big drop throws a few beads you can follow.
        if(age>(kind==1?.34:.22))return;
        uint key=d.seed*16u+uint(d.shape);
        vec3 h=noise3(key),h2=noise3(key+40009u);
        float angle=6.283185*((float(d.shape-3)+.8*h.x)/5.0+seed);
        float up=pool?.75+1.15*h.y:kind==2?.45+1.25*h.y*h.y:.30+.95*h.y*h.y,wide=pool?.18+.55*h.z:.35+1.15*h.z;
        vec3 x=normalize(cross(n,vec3(.3,1,.1))),y=cross(n,x);
        vec3 go=(n*up+(x*cos(angle)+y*sin(angle))*wide)*sqrt(big);
        float t=age-(kind==1?.012:0.0);
        vec3 travel=go*t-vec3(0,0,4.905*t*t);
        if(t<0.0 || dot(travel,n)<-.002)return;
        go.z-=9.81*t;
        stroke(at+travel,go,.0007+.0011*h2.x*h2.x*big,1.0/240.0,vec3(1));
        float seen=lighting.r*(1.0-smoothstep(.16,.24,age));
        // About the mean of the street behind it, so it is dark before a bright reflection and bright before a dark one.
        lighting=(1.5*airLight(at+travel)+.30*lowMirror(at+travel))*(.5+1.6*h2.y)*seen*fade;
        fogUV=vec2(-1.0,seen);
        return;
    }
    float px=camRight.w*extent.x*.5;
    vec3 side=normalize(cross(n,v));
    if(d.shape==1 && !pool){
        // On stone there is no wall of water. It bursts flat, a ragged star gone in a blink.
        float t=age/.06;
        if(t>=1.0 || big<.85)return;
        float wide=(.004+.016*sqrt(t))*min(big,1.25);
        vec4 c=project(at+(side*corner.x+normalize(cross(n,side))*corner.y)*wide+n*.004);
        if(c.w<.22)return;
        gl_Position=c;
        fogUV=vec2(-4.0-.9*t,float(d.seed&255u));
        lighting=(airLight(at+n*.02)+.2*lowMirror(at))*2.0
                *(.3+.9*noise1(d.seed+9u))*(1.0-t)*fade*smoothstep(.8,2.5,wide*px/c.w);
        return;
    }
    // The crown and the jet stand on the water and face the eye.
    bool jet=d.shape==2;
    if(jet && !pool)return;
    float t=jet?(age-.045)/.195:age/.10;
    if(t<0.0 || t>=1.0)return;
    float wide=jet?.0022*big:kind==1?(.005+.011*sqrt(t))*min(big*big,1.9):(.005+.013*sqrt(t))*min(big*big,1.1);
    float tall=(jet?.026*(.35+.85*noise1(d.seed+5u))*sin(3.14159*t):(kind==1?.014:.004)*sin(3.14159*min(1.0,.18+.82*t)))*big;
    float high=clamp(v.z,0.0,1.0),rise=tall*sqrt(max(0.0,1.0-high*high)); // how much from above it is seen: the lip opens into an oval
    vec3 p=at+n*.002;
    if(jet)p+=n*((.5+.5*corner.y)*tall);
    else p+=normalize(cross(v,side))*(corner.y>0.0?rise+wide*high:-wide*high)+v*wide;
    float w=project(p).w;
    if(w<.22)return;
    float thin=wide*px/w;
    gl_Position=project(p+side*(corner.x*wide*max(1.0,.7/thin)));
    fogUV=vec2(jet?-3.0:-2.0-.9*clamp(wide*high/max(rise+2.0*wide*high,1e-5),.04,.5),float(d.seed&255u));
    lighting=(airLight(at+n*.02)+.35*lowMirror(at))
            *(jet?1.3:(kind==1?3.0:1.0)*(.3+1.5*noise1(d.seed+9u)*noise1(d.seed+11u))*(1.0-t)*(1.0-t))*fade*min(1.0,thin/.7);
}
@end

@vs spray_vs
@include_block air
@include_block pond_common
layout(location=0) in vec4 originKind;
layout(location=1) in vec4 attributes;
layout(location=2) in vec4 goFloor;
layout(binding=13) uniform texture2D puddleMap;
layout(binding=3) uniform sampler airRepeat;
out vec2 fogUV;
out vec2 curtain;
void main(){
    across=quadCorner();
    fogUV=vec2(0);
    curtain=vec2(0);
    lighting=vec3(0);
    gl_Position=vec4(2,2,2,1);
    vec3 p=originKind.xyz;
    float kind=originKind.w,seed=attributes.w;
    float t=eyeTime.w;
    float dist=length(p-eyeTime.xyz);
    if(dist<.2)return;
    if(kind<1.5){
        float size=attributes.z,opacity=attributes.y,k=attributes.x;
        if(kind<.5){
            float age=t-k;
            k=age/1.25;
            if(k>=1.0 || k<0.0)return;
            p+=goFloor.xyz*(1.0-exp(-2.2*age))/2.2+vec3(gust.zw*.5*age,-.35*age*age);
            size=.09+1.10*sqrt(k);
        }
        if(motion.w==1.0 && dist<3.5 && p.z<lidAt(p.xy)-.1)return;
        vec4 c=project(p);
        if(c.w<.45)return;
        float angle=seed*6.28+k*.8;
        vec2 r=mat2(cos(angle),sin(angle),-sin(angle),cos(angle))*across;
        c.xy+=r*size*vec2(camRight.w,camFront.w);
        gl_Position=c;
        fogUV=vec2(2.0+seed,t);
        // Its height over the ground: it thins out there, or the road would cut it off in a line.
        curtain=vec2(p.z+(camUp.z*r.y+camRight.z*r.x)*size-goFloor.w,0);
        lighting=(airLight(p)+.35*airGlow(p,vec3(0,0,1))+(kind<.5?.25:.12)*airGlow(p,normalize(eyeTime.xyz-p)))
                *opacity*pow(1.0-k,1.5)*smoothstep(0.0,.09,k)*smoothstep(.35,kind>1.2?.7:2.2,dist)*exp(-dist*.018); // 1.25: breath, seen close by too
        return;
    }
    if(kind<2.5){
        float age=attributes.x;
        if(age<0.0){
            float rope=attributes.y>5.0?.012*attributes.y*(1.0+.3*sin(t*31.0+seed*60.0)):.006+.012*attributes.z*attributes.z;
            stroke(p-vec3(0,0,rope),vec3(motion.yz,-rope*60.0),attributes.y>5.0?.0016:.0014+.0008*attributes.z,1.0/60.0,airLight(p)*5.0*exp(-dist*.03));
        }else{
            vec2 drift=vec2(seed-.5,.3*seed-.15)+gust.zw*.11;
            p+=vec3(drift*age,-4.905*age*age);
            stroke(p,vec3(drift,-9.81*age),.0016+.0010*seed,1.0/60.0,airLight(p)*9.0*exp(-dist*.03));
        }
        return;
    }
    float age=t-attributes.x;
    float speed=min(22.0,attributes.y);
    bool foot=kind>3.5;
    vec3 h=noise3(uint(1048576.0*seed));
    vec4 land=field(p.xy);
    Puddles poolUV=puddles(p.xy);
    float low=mix(textureLod(sampler2D(puddleMap,airRepeat),poolUV.a,0.0).r,
                  textureLod(sampler2D(puddleMap,airRepeat),poolUV.b,0.0).r,poolUV.mix_);
    float pool=smoothstep(-.65,.6,poolLevel(low,.42,land.z>.35,false,0.0)+gutterAt(land.z));
    if(seed>.18+.82*pool)return;
    vec2 dir=normalize(goFloor.xy+.0001),side=vec2(dir.y,-dir.x);
    vec3 go;
    if(foot){
        vec2 outDir=vec2(cos(6.28*h.x),sin(6.28*h.x));
        go=vec3(outDir*(.35+.9*h.y)+dir*.35,(.45+1.15*h.z*h.z)*(.6+.7*pool));
        p+=vec3(outDir*.06,.004);
    }else if(pool>.5 && h.x<.72){
        vec2 outDir=side*(seed<.5?-1.0:1.0);
        go=vec3(outDir*speed*(.16+.34*h.y)+dir*speed*(.1+.25*h.z),speed*(.07+.17*h.y*(.4+.6*h.z))+.3);
        p+=vec3(outDir*.10,.02);
    }else{
        float a=.25+h.y;
        go=vec3(dir*speed*.45*(1.0-cos(a))-dir*.4+side*(h.x-.5)*(.8+.05*speed),speed*.33*sin(a));
        p+=vec3(-dir*.31*sin(a),.31*(1.0-cos(a))+.01);
    }
    float drag=exp(-1.4*age);
    p+=go*(1.0-drag)/1.4-vec3(0,0,4.905*age*age*(1.0-.3*age));
    if(p.z<goFloor.w-.02)return;
    if(motion.w==1.0 && dist<3.5 && p.z<lidAt(p.xy)-.1)return; // not through the floor of the car you sit in
    go=go*drag-vec3(0,0,9.81*age);
    float big=foot?.9+1.3*h.z*h.z:pool>.5&&h.x<.72?1.0+1.5*h.z*h.z:.6+.6*h.z;
    float wide=(.0007+.0011*h.y)*big;
    vec3 light=airLight(p)*exp(-dist*.03)*(1.0-smoothstep(.7,1.3,age));
    if(!foot && speed>3.0){stroke(p,go,wide,1.0/110.0,light*1.4*(3.0+6.0*h.x));return;}
    // Off a shoe it comes slowly enough to see the beads.
    stroke(p,go,wide*1.3,1.0/160.0,vec3(1));
    float seen=lighting.r;
    lighting=light*(1.5+2.5*h.x)*seen;
    fogUV=vec2(-1.0,seen*exp(-dist*.03));
}
@end
@fs rain_fs
in vec2 across;
in vec3 lighting;
in vec2 fogUV;
in vec2 curtain;
layout(binding=9) uniform texture2D steamNoise;
layout(binding=1) uniform sampler cloudRepeat;
out vec4 color;
void main(){
    if(fogUV.x<0.0){
        float x=across.x,y=across.y*.5+.5,k,cover=0.0;
        if(fogUV.x> -1.5){
            // A round bead hides what is behind it, and the lamp above makes one point on it.
            float r2=dot(across,across),body=1.0-smoothstep(.55,1.0,r2);
            vec2 g=across-vec2(.25,.35);
            k=body*(.7+.6*r2)+2.6*exp(-dot(g,g)*9.0)*body;
            cover=.72*body*fogUV.y;
        }else if(fogUV.x> -2.95){
            // A thin wall of water round a hole. Its lip is a bright, broken oval, its sides hardly there.
            float oval=max((-fogUV.x-2.0)/.9,.04);
            vec2 lip=vec2(x,(y-(1.0-oval))/oval);
            float a=atan(lip.y,x+.00001),torn=.55+.45*sin(a*3.0+fogUV.y)*sin(a*5.0+fogUV.y*1.9);
            float r=length(lip),line=(r-.86)/max(.10,fwidth(r));
            float lit=.5+.5*cos(a-1.2-.02*fogUV.y);
            k=exp(-line*line)*(.10+1.6*torn*torn*torn*(.25+lit*lit*lit));
            float side=1.0-abs(x)/(.62+.3*y),foot=oval*(1.0-sqrt(max(0.0,1.0-x*x)));
            if(side>0.0 && y<1.0-oval)k+=(.10+.22*exp(-side*side*90.0))*smoothstep(foot,foot+.2,y);
        }else if(fogUV.x> -3.5){
            // The jet necks before it breaks, and a bead leaves its tip.
            float w=mix(1.0,.30,smoothstep(0.0,.7,y))+.12*sin(y*14.0+fogUV.y),e=x/w;
            vec2 b=vec2(x*1.5,(y-.93)*18.0);
            k=max(clamp(1.0-e*e,0.0,1.0)*(1.0-smoothstep(.5,.95,y))*.5,.8*clamp(1.1-dot(b,b),0.0,1.0));
        }else{
            float t=(-fogUV.x-4.0)/.9,r=length(across),a=atan(across.y,x+.00001),q=fogUV.y;
            float spoke=.5+.5*sin(a*7.0+q+1.3*sin(a*2.0+q*1.7)),reach=.45+.5*(.5+.5*sin(a*3.0+q*2.3));
            k=spoke*spoke*spoke*(1.0-smoothstep(reach*.6,reach,r))*smoothstep(.75*t-.15,.75*t+.1,r)*.9;
        }
        color=vec4(lighting*max(k,0.0),cover);
    }else if(fogUV.x>0.0){
        float body=max(0.0,1.0-dot(across,across));
        bool low=fogUV.x<2.0;
        vec2 uv=across*(low?vec2(.42,.13):vec2(.17))+(low?(fogUV.x-1.0)*6.0:fogUV.x)*vec2(7.3,3.9);
        float n=textureLod(sampler2D(steamNoise,cloudRepeat),uv+vec2(.02,low?-.05:-.08)*fogUV.y,0.0).b;
        float m=textureLod(sampler2D(steamNoise,cloudRepeat),uv*2.3+vec2(-.03,-.07)*fogUV.y+n*.12,0.0).b;
        float k=body*body*smoothstep(.30,.74,n*.62+m*.38+.22*body);
        // It fades out before it meets the ground, or it ends in a line.
        k*=smoothstep(0.0,low?.34:.22,curtain.x);
        if(low)k*=1.6*exp(-curtain.x*3.5);
        color=vec4(lighting*k,0);
    }else color=vec4(lighting*max(0.0,1.0-across.x*across.x)*(1.0-smoothstep(.55,1.0,abs(across.y))),0); // at an edge the middle of the pixel lies outside the stroke: never less than no light
}
@end
@program rain rain_vs rain_fs
@program splash splash_vs rain_fs
@program spray spray_vs rain_fs

// Lamps: a hot middle and a halo in wet air. The lighthouse is drawn here too,
// as a flat beam that always turns its broad side to the lens.
@vs flare_vs
@include_block vertex_frame
layout(location=0) in vec4 flareAt;     // w = size of the hot spot
layout(location=1) in vec4 flareColor;  // w = size of the halo
layout(location=2) in vec4 flareWay;    // for a beam: its direction and length
out vec2 st;
flat out vec3 burn;
flat out vec2 shape;
void main(){
    st=vec2((gl_VertexIndex&1)==1?1.0:-1.0,(gl_VertexIndex&2)==2?1.0:-1.0);
    burn=flareColor.rgb;
    shape=vec2(-1);
    if(flareWay.w>0.0){
        vec3 side=normalize(cross(flareWay.xyz,eyeTime.xyz-flareAt.xyz));
        vec3 p=flareAt.xyz+side*(st.x*flareColor.w)+flareWay.xyz*((st.y*.5+.5)*flareWay.w);
        gl_Position=camUp.w<0.0?vec4(2,2,2,1):project(p);
        return;
    }
    vec3 to=eyeTime.xyz-flareAt.xyz;
    float d=length(to);
    // In front of its own glass, but not of a bonnet between.
    vec4 c=project(flareAt.xyz+to/max(d,.01)*clamp(d*.03,.05,.25));
    float size=max(flareColor.w,c.w*2.4/(camFront.w*extent.y));
    c.xy+=st*size*vec2(camRight.w,camFront.w);
    gl_Position=c;
    burn*=exp(-d*.0045);
    float k=flareColor.w/size;
    burn*=k*k;
    shape=vec2(max(flareAt.w/size,.02),0);
}
@end
@fs flare_fs
in vec2 st;
flat in vec3 burn;
flat in vec2 shape;
out vec4 color;
void main(){
    float k;
    if(shape.x<0.0){
        float u=st.y*.5+.5,x=st.x/(.05+.95*u);
        k=exp(-x*x*3.5)*(1.0-smoothstep(.75,1.0,abs(x)))*pow(1.0-u,1.4)*smoothstep(0.0,.01,u)/(.12+u);
    }else{
        float r=length(st),edge=clamp(1.0-r,0.0,1.0);
        k=(.05*exp(-r*4.2)+14.0*exp(-r*r/(shape.x*shape.x)))*edge;
    }
    color=vec4(burn*k,0);
}
@end
@program flare flare_vs flare_fs

// Match the native film path. Cap hot samples only on the first reduction,
// then reconstruct the six weighted levels from coarse to fine.
@fs down_fs
layout(binding=0) uniform texture2D sheet;
layout(binding=0) uniform sampler linearSampler;
layout(binding=1) uniform blur_frame { vec4 scale; };
in vec2 screen;
out vec4 color;
vec3 sourceAt(vec2 p){
    vec3 v=texture(sampler2D(sheet,linearSampler),p).rgb;
    return scale.w>.5?min(v,vec3(40.)):v;
}
void main(){
    vec2 uv=vec2(screen.x,screen.y*scale.z)*.5+.5;
    vec2 d=scale.xy, other=vec2(d.x,-d.y);
    vec3 corners=sourceAt(uv-d)+sourceAt(uv+d)+sourceAt(uv-other)+sourceAt(uv+other);
    color=vec4(.25*sourceAt(uv)+.1875*corners,1);
}
@end
@program down fullscreen down_fs

// A mirror of the car, and beside it the same smaller and smaller: every texel
// the mean of all it covers. There is nothing here that makes mipmaps.
@fs mirror_copy_fs
layout(binding=0) uniform texture2D sheet;
layout(binding=0) uniform sampler linearSampler;
layout(binding=1) uniform mirror_step { vec4 how; }; // a texel of the source, its orientation, how many pairs of them each way
in vec2 screen;
out vec4 color;
void main(){
    vec2 uv=vec2(screen.x,screen.y*how.z)*.5+.5;
    int n=int(how.w+.5);
    if(n==0){color=vec4(textureLod(sampler2D(sheet,linearSampler),uv,0.).rgb,1);return;}
    vec3 sum=vec3(0);
    for(int y=0;y<n;y++)for(int x=0;x<n;x++)
        sum+=textureLod(sampler2D(sheet,linearSampler),uv+(vec2(float(x),float(y))*2.+1.-float(n))*how.xy,0.).rgb;
    color=vec4(sum/float(n*n),1);
}
@end
@program mirror_copy fullscreen mirror_copy_fs

@fs restore_fs
layout(binding=0) uniform texture2D sheet;
layout(binding=0) uniform sampler linearSampler;
layout(binding=1) uniform reconstruct_frame { vec4 stepUV; vec4 weights; };
in vec2 screen;
out vec4 color;
vec3 bloomSample(vec2 p){
    return texture(sampler2D(sheet,linearSampler),p).rgb;
}
void main(){
    vec2 uv=vec2(screen.x,screen.y*stepUV.z)*.5+.5;
    vec2 a=vec2(stepUV.x,0.), b=vec2(0.,stepUV.y);
    vec3 nearAxis=bloomSample(uv-a)+bloomSample(uv+a)+bloomSample(uv-b)+bloomSample(uv+b);
    vec3 corners=bloomSample(uv-a-b)+bloomSample(uv+a+b)+bloomSample(uv-a+b)+bloomSample(uv+a-b);
    color=vec4((4.*bloomSample(uv)+2.*nearAxis+corners)*(weights.x/16.),weights.y);
}
@end
@program restore_bloom fullscreen restore_fs

// The ring under the thumb and the dot it moves.
@block thumb
vec3 thumb(vec3 below,vec2 screen,vec4 pad,vec2 size){
    if(pad.x<0.0)return below;
    vec2 measure=size/min(size.x,size.y);
    vec2 top=vec2(screen.x,-screen.y)*.5+.5;
    float r=length((top-pad.xy)*measure);
    float k=length((top-pad.zw)*measure);
    float edge=1.0-smoothstep(.0006,.0026,abs(r-.14));
    below*=1.0-.2*(1.0-smoothstep(.135,.14,r));
    return mix(below,vec3(.98,.92,.83),.36*edge+.48*(1.0-smoothstep(.041,.044,k)));
}
@end
// The finished picture, already as large as the screen.
@fs enlarged_fs
@include_block thumb
layout(binding=0) uniform texture2D sheet;
layout(binding=0) uniform sampler linearSampler;
layout(binding=1) uniform enlarged_frame { vec4 large; vec4 stick; }; // its orientation, width, height; as pad below
in vec2 screen;
out vec4 color;
void main(){
    vec3 c=textureLod(sampler2D(sheet,linearSampler),vec2(screen.x,screen.y*large.x)*.5+.5,0.).rgb;
    color=vec4(thumb(c,screen,stick,large.yz),1);
}
@end
@program enlarged fullscreen enlarged_fs

@fs film_fs
@include_block randoms
@include_block thumb
layout(binding=0) uniform texture2D sheet;
layout(binding=1) uniform texture2D glow1;
layout(binding=2) uniform texture3D response;
layout(binding=0) uniform sampler linearSampler;
layout(binding=1) uniform lens_frame {
    vec4 lens; // time, origin, width, height
    vec4 pad;  // normalized thumbstick origin + current position
    vec4 held;
    vec4 picture;
    vec4 stock[3]; // the film of the room we are in, as the city's film sees it
};
in vec2 screen;
out vec4 color;
void main(){
    vec2 uv=vec2(screen.x,screen.y*lens.y)*.5+.5;
    vec3 c=texture(sampler2D(sheet,linearSampler),uv).rgb;
    if(held.z>0.){
        vec2 delta=abs(vec2(screen.x,-screen.y)*.5+.5-held.xy)-held.zw*.5;
        float radius=smoothstep(.08,.42,length(max(delta,vec2(0.))*vec2(lens.z/lens.w,1.)));
        if(picture.z>.5){
            // The existing full-color bloom pyramid gives a soft defocus
            // without twelve more scene samples per mobile background pixel.
            vec3 soft=textureLod(sampler2D(glow1,linearSampler),uv,0.).rgb;
            c=mix(c,soft,radius*.85);
        }else if(radius>.01){
            float a=noise1(uint(gl_FragCoord.x)+uint(gl_FragCoord.y)*4099u)*6.283;
            for(int i=0;i<12;i++){
                a+=2.39996;
                vec2 d=.0105*radius*sqrt((float(i)+.5)/12.)*vec2(cos(a)*lens.w/lens.z,sin(a));
                c+=min(textureLod(sampler2D(sheet,linearSampler),uv+d,0.).rgb,vec3(6.));
            }
            c/=13.;
        }
    }
    vec3 glow=texture(sampler2D(glow1,linearSampler),uv).rgb;
    if(picture.y>.5){
        // A stable frosted backdrop from the retained HDR frame.
        vec2 d=vec2(5.)/lens.zw;
        c=(texture(sampler2D(glow1,linearSampler),uv-d).rgb+
           texture(sampler2D(glow1,linearSampler),uv+d).rgb+
           texture(sampler2D(glow1,linearSampler),uv+d*vec2(1,-1)).rgb+
           texture(sampler2D(glow1,linearSampler),uv+d*vec2(-1,1)).rgb)*.25;
    }
    c=mix(c,glow,.085)*(1.0-.125*dot(screen,screen));
    uvec2 px=uvec2(gl_FragCoord.xy);
    float g=noise1(px.x+px.y*4099u+uint(lens.x*24.0)*7919u)
           +noise1(px.x*3u+px.y*8191u+uint(lens.x*24.0)*104729u)-1.0;
    c=c*picture.x*(1.0+g*.022)+g*.0006;
    // The whole picture is on that film, the street through the doors as well.
    c=vec3(dot(stock[0].xyz,c),dot(stock[1].xyz,c),dot(stock[2].xyz,c));
    vec3 e=(log2(max(c,vec3(1e-6)))+11.0)/17.0;
    e=clamp(e,0.0,1.0)*(47.0/48.0)+.5/48.0;
    vec3 result=texture(sampler3D(response,linearSampler),e).rgb;
    result+=(noise1(px.x*7u+px.y*5003u)-.5)/255.0;
    color=vec4(thumb(result,screen,pad,lens.zw),1);
}
@end
@program film fullscreen film_fs

@vs city_vs
@include_block vertex_frame
layout(location=0) in vec3 position;
layout(location=1) in vec4 normal;
layout(location=2) in vec2 uv;
layout(location=3) in vec2 lightUV;
out vec3 world;
out vec3 surface;
out vec2 coord;
out vec2 lightCoord;
flat out float taken;
void main(){
    world=position; surface=normal.xyz; coord=uv;
    lightCoord=lightUV;
    taken=max(0.0,normal.w*127.0);     // which of the block's captures shows this place
    gl_Position=project(world);
    // Roofs and awnings are two faces in one plane. The one turned to the lens wins.
    if(dot(surface,eyeTime.xyz-world)<0.0)gl_Position.z+=.0007/max(gl_Position.w,.05);
}
@end
@block shine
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
// A normal map without stored tangents. The handedness of the picture's own
// derivatives differs between the backends, so take it out again.
vec3 bend(vec3 n,vec2 xy,vec3 p,vec2 uv){
    vec3 px=dFdx(p),py=dFdy(p);
    vec2 ux=dFdx(uv),uy=dFdy(uv);
    vec3 a=cross(py,n),b=cross(n,px);
    vec3 t=a*ux.x+b*uy.x,s=a*ux.y+b*uy.y;
    float k=inversesqrt(max(max(dot(t,t),dot(s,s)),1e-20))*(dot(px,a)<0.0?1.0:-1.0);
    return normalize(t*k*xy.x-s*k*xy.y+n*sqrt(max(.05,1.0-dot(xy,xy))));
}
@end

@block block_fs_1
layout(binding=1) uniform block_material {
    vec4 blockEye;
    vec4 tint;
    vec4 roughness;
    vec4 info;
    vec4 flags;
    vec4 capture; // x: the block's first, y: the sky is a logarithm
};
layout(binding=0) uniform texture2D sheet;
layout(binding=1) uniform texture2D albedo;
layout(binding=2) uniform texture2D normals;
layout(binding=4) uniform texture2D horizon;
layout(binding=8) uniform texture2D way;
layout(binding=10) uniform texture2D age;
layout(binding=0) uniform sampler linearSampler;
layout(binding=1) uniform sampler repeatSampler;
@end
@block block_fs_2
in vec3 world;
in vec3 surface;
in vec2 coord;
in vec2 lightCoord;
flat in float taken;
out vec4 color;

vec3 windowLight(vec3 n,vec3 view){
    vec2 grid=vec2(coord.x,1.0-coord.y);
    vec2 slot=floor(grid);
    vec3 dir=vec3(dot(view,normalize(cross(vec3(0,0,1),n))),view.z,max(.001,-dot(view,n)));
    vec3 origin=vec3(fract(grid)*vec2(1,.75),0);
    vec3 edge=step(vec3(0),dir)*vec3(1,.75,1);
    vec3 t=(edge-origin)/(dir+mix(vec3(-.0001),vec3(.0001),step(vec3(0),dir)));
    vec3 hit=origin+dir*min(min(t.x,t.y),t.z);
    vec2 uv=clamp((hit.xy*vec2(1,1.333333)-.5)/(1.0+hit.z)+.5,.007,.993);
    vec2 tex=(vec2(mod(slot.x,8.0),floor(slot.x*.125))+vec2(uv.x,1.0-uv.y))*.125;
    // The picture shrinks with distance. Blur it by hand, for its cells must not run into each other.
    vec3 c;
    float blur=min(length(fwidth(coord)),.3);
    if(blur*512.0<1.5)c=textureLod(sampler2D(albedo,linearSampler),tex,0.0).rgb;
    else{
        vec2 lo=(vec2(mod(slot.x,8.0),floor(slot.x*.125))+.007)*.125,hi=lo+.986*.125;
        c=vec3(0);
        for(int i=0;i<4;++i)
            c+=.25*textureLod(sampler2D(albedo,linearSampler),clamp(tex+(vec2(float(i&1),float(i>>1))-.5)*blur*.125,lo,hi),0.0).rgb;
    }
    return (c*c+c*.35)*(slot.y*.30+(slot.y<.5?.012:0.0));
}
void main(){
#ifdef CUT
    if(flags.z<0.0 && world.z<flags.w+.005)discard;
    if(world.x> -4.4 && world.x<7.8 && world.y>.70 && world.y<6.0 && abs(world.z-.16)<.04)discard;
#endif
    vec3 lit=texture(sampler2D(sheet,linearSampler),lightCoord).rgb;
    float veil=1.0;
    int kind=int(tint.w+.5);
    vec3 n=normalize(surface+vec3(.00001));
    vec3 v=normalize(blockEye.xyz-world);
    // The far blocks have no material, but every branch must see the same derivatives.
    vec4 tex=texture(sampler2D(albedo,repeatSampler),coord);
    vec4 shape=texture(sampler2D(normals,repeatSampler),coord);
    if(flags.x<.5)tex=vec4(1);
    if(flags.y<.5)shape=vec4(.5,.5,.52,1);
    float nv=clamp(abs(dot(v,n)),0.0,1.0);
    vec3 c;
    if(kind==6)c=radiance(lit);      // theirs alone is a small picture of the logarithm
    else if(kind==4)c=windowLight(n,-v);
    else if(kind==3)c=(flags.x>.5 && info.x>0.0)?tex.rgb*info.x:tint.rgb*(.55+.45*sqrt(nv));
    else if(kind==5){
        if(dot(n,v)<0.0)n=-n;
        // Rain on the outer side: two sizes of standing drops and a few that run.
        vec2 q=abs(n.x)>abs(n.y)?world.yz:abs(n.z)>.7?world.xy:world.xz;
        float dist=distance(blockEye.xyz,world);
        vec2 tilt=vec2(0);
        float wet=0.0,near=1.0-smoothstep(26.0,48.0,dist);
        if(near>0.0){
            for(int l=0;l<2;++l){
                float size=l==0?26.0:64.0;
                vec2 g=q*vec2(size,size*.7),cell=floor(g),h=hash22(cell+float(l)*91.0);
                if(h.x>(l==0?.28:.5))continue;
                vec2 d=(g-cell-.5-.3*(hash22(cell+7.0)-.5))/(.2+.22*h.y);
                float r2=dot(d,d);
                if(r2<1.0){tilt=d*.6;wet=1.0-r2*.4;}
            }
            float col=floor(q.x*11.0);
            float hh=noise1(uint(int(col)+5000));
            if(hh>.45){
                float run=fract(q.y*.35+blockEye.w*(.05+.09*hh)+hh*7.0);
                float x=(fract(q.x*11.0)-.5-.22*sin(q.y*9.0+hh*20.0))*9.0;
                float k=exp(-x*x)*smoothstep(0.0,.05,run)*(1.0-smoothstep(.05,.5,run));
                tilt.x+=x*.5*k;
                wet=max(wet,k*.8);
            }
            wet*=near;tilt*=near;
        }
        float grime=info.z*(.35+.65*smoothstep(.35,.8,hash22(floor(q*260.0)).x*.25+.5
                    +.35*sin(q.x*5.1+2.0*sin(q.y*3.3))*sin(q.y*4.7+sin(q.x*2.1))));
        float fr=.04+.96*pow(1.0-clamp(dot(n,v),0.0,1.0),5.0);
        vec3 r=normalize(reflect(-v,n)+n.yzx*tilt.x*.3+vec3(0,0,tilt.y*.3));
        vec3 sky=skyTone(lightOf(textureLod(sampler2D(horizon,linearSampler),skyUV(r),1.0).rgb,capture.y>.5))*.9;
        if(flags.z>0.0){
            c=boxReflection(world,r,capture.x+taken,.03);
        }else c=sky;
        c*=fr*1.6;
        if(wet>0.0)c+=boxReflection(world,normalize(-v+n.yzx*tilt.x+vec3(0,0,-tilt.y)),capture.x+taken,.2)*wet*.10;
        float smear=grime*.22;
        c+=lit*.3*smear;
        float torch=beamPower(world);
        if(torch>0.0)c+=TORCH*torch*(smear*.35+.02*wet+2.4*pow(max(0.0,dot(n,normalize(normalize(carPose.xyz-world)+v))),900.0));
        veil=clamp(smear+fr*.5+(1.0-tint.g)*.8,0.0,1.0);
    } else {
#ifdef CUT
        if(kind==1 && tex.a<.5)discard;
#endif
        vec3 ng=dot(n,v)<-.02?-n:n;
        vec2 years=texture(sampler2D(age,linearSampler),lightCoord).rg;
        vec3 base=tex.rgb*tint.rgb*years.r*2.0;
        float metal=roughness.z*(flags.y<.5?1.0:shape.a);
        float rough=clamp(mix(roughness.x,roughness.y,shape.b)+years.g-.5,.03,1.0);
        vec2 bump=(shape.rg*2.0-1.0)*roughness.w;
        n=flags.y<.5?ng:bend(ng,bump,world,coord);
        // Bumps too small to see blur the shine instead of sparkling.
        vec3 dn=fwidth(n);
        rough=sqrt(min(1.0,rough*rough+min(.18,.4*dot(dn,dn))));
        nv=clamp(abs(dot(n,v)),0.0,1.0)+.0001;
        vec3 lean=texture(sampler2D(way,linearSampler),lightCoord).rgb*2.0-1.0;
        vec3 e=lit*max(0.0,1.0+dot(n-ng,lean));
#ifdef DARK
        e=without(e,world,n);
#endif
        vec3 f0=mix(vec3(.04),base,metal);
        c=base*(1.0-metal)*e+base*info.x;
        vec3 ray=reflect(-v,n);
        vec3 env=envelope(f0,rough,nv);
        vec3 mean=boxReflection(world,ng,capture.x+taken,1.0);
        // A corner that gets little light must not reflect a bright room.
        float seen=clamp(dot(e,vec3(.3,.59,.11))/max(dot(mean,vec3(.3,.59,.11)),1e-4)*1.25,0.0,1.0);
        seen=mix(1.0,seen,.35+.65*rough);
        vec3 image=boxReflection(world,ray,capture.x+taken,rough),whole=image; // whole: before a dark corner takes its share, for the varnish
        image*=seen;
        float shown=mix(seen,1.0,.3);
        c+=image*env;
        // The strongest direction of the baked light still catches on bumps and edges.
        float much=length(lean);
        if(much>.05){
            vec3 l=lean/much,h=normalize(l+v);
            float nl=clamp(dot(n,l),0.0,1.0);
            c+=e*much*ggx(clamp(dot(n,h),0.0,1.0),nv,nl+.001,clamp(rough+.25*(1.0-much),.12,1.0))*nl*f0*(metal>.5?1.4:2.4);
        }
        if(info.z>0.0){     // varnish
            float cv=clamp(abs(dot(ng,v)),0.0,1.0)+.0001;
            float fr=(.04+.96*pow(1.0-cv,5.0))*info.z;
            c=c*(1.0-fr)+(rough<.2?whole:boxReflection(world,reflect(-v,normalize(mix(ng,n,.3))),capture.x+taken,.09))*fr*shown;
        }
        float torch=beamPower(world);
        if(torch>0.0){
            vec3 l=normalize(carPose.xyz-world),h=normalize(l+v);
            float nl=clamp(dot(n,l),0.0,1.0);
            float fr=pow(1.0-clamp(dot(h,v),0.0,1.0),5.0);
            vec3 spec=(f0+(1.0-f0)*fr)*ggx(clamp(dot(n,h),0.0,1.0),nv,nl+.001,max(rough,.08))*3.14159265;
            if(info.z>0.0)spec+=info.z*.05*ggx(clamp(dot(ng,h),0.0,1.0),nv,nl+.001,.14)*3.14159265;
            c+=TORCH*torch*nl*(base*(1.0-metal)+spec);
        }
    }
    color=vec4(kind==5 ? c:distant(c,world,blockEye.xyz),veil);
}
@end
@fs block_fs
@include_block sky_light
@include_block headlights
@include_block block_fs_1
@include_block randoms
@include_block shine
@include_block block_fs_2
@end
// A shader that may discard cannot be sorted behind what hides it, so only what
// has holes is drawn with this one.
@fs block_cut_fs
#define CUT 1
@include_block sky_light
@include_block headlights
@include_block block_fs_1
@include_block randoms
@include_block shine
@include_block block_fs_2
@end
@fs block_dark_fs
#define CUT 1
#define DARK 1
@include_block sky_light
@include_block headlights
@include_block block_fs_1
@include_block dark_light
@include_block randoms
@include_block shine
@include_block block_fs_2
@end
@program city city_vs block_fs
@program city_cut city_vs block_cut_fs
@program city_dark city_vs block_dark_fs

// What a lamp sees that has just gone out.
@vs look_vs
layout(binding=0) uniform look_frame {
    vec4 lookAt;       // the lamp, w: nothing over this height
    vec4 lookFace;     // which way: axis 0 to 2, 1 or -1. z: turns the picture over, w: depth runs from -1
};
layout(location=0) in vec3 position;
out float over;
void main(){
    vec3 d=position-lookAt.xyz;
    over=lookAt.w-position.z;
    int a=int(lookFace.x+.5);
    float ahead=d[a]*lookFace.y;
    // The same three axes as in unshaded().
    gl_Position=vec4(d[(a+1)%3],d[(a+2)%3]*lookFace.z,(26.0*ahead-26.0*.07)/25.93,ahead);
    if(lookFace.w>.5)gl_Position.z=gl_Position.z*2.0-gl_Position.w;
}
@end
@fs look_fs
in float over;
void main(){
    if(over<0.0)discard;
}
@end
@program look look_vs look_fs
@vs look_clear_vs
void main(){
    gl_Position=vec4(gl_VertexIndex==1 ? 3.0:-1.0,gl_VertexIndex==2 ? 3.0:-1.0,1.0,1.0);
}
@end
@fs look_clear_fs
void main(){}
@end
@program look_clear look_clear_vs look_clear_fs

// What stands in the way of the headlamps: headlamps.glsl.
@vs beam_vs
@include_block headlamp_caster
layout(location=0) in vec3 position;
void main(){gl_Position=beamClip(position);}
@end
@program beam beam_vs headlamp_fs
@vs beam_thing_vs
@include_block headlamp_caster
layout(binding=3) uniform thing_pose {
    vec4 rowX;
    vec4 rowY;
    vec4 rowZ;
};
layout(location=0) in vec3 position;
void main(){
    vec4 p=vec4(position,1);
    gl_Position=beamClip(vec3(dot(rowX,p),dot(rowY,p),dot(rowZ,p)));
}
@end
@program beam_thing beam_thing_vs headlamp_fs

// Something that lies in the street: a post out of its block, its broken end,
// bits of cars. Its light is the coarse one of the air, two of the captures and
// the four nearest lamps. City.metal, thingFragment.
@vs thing_vs
@include_block vertex_frame
layout(binding=3) uniform thing_pose {
    vec4 rowX;
    vec4 rowY;
    vec4 rowZ;
};
layout(location=0) in vec3 position;
layout(location=1) in vec4 normal;
layout(location=2) in vec2 uv;
layout(location=3) in vec2 lookUV;     // how open it lies, how it aged
out vec3 world;
out vec3 surface;
out vec2 coord;
out vec3 worn;
void main(){
    vec4 p=vec4(position,1);
    world=vec3(dot(rowX,p),dot(rowY,p),dot(rowZ,p));
    surface=vec3(dot(rowX.xyz,normal.xyz),dot(rowY.xyz,normal.xyz),dot(rowZ.xyz,normal.xyz));
    coord=uv;
    worn=vec3(lookUV,normal.w);
    gl_Position=project(world);
}
@end
@block thing_light
layout(binding=1) uniform thing_material {
    vec4 thingEye;
    vec4 tint;         // w: the kind, as in the blocks
    vec4 roughness;    // two ends, metal, relief
    vec4 more;         // glow, metal is in the picture, coat
    vec4 flags;        // has a colour, a relief, 1 or -1 in the mirror, the mirror's height
    vec4 around2;      // two captures, how much of the second, what its lamp still gives
    vec4 thingGrid;    // the light in the air: where it starts, 1 / its step, the ground
    vec4 thingSpan;
    vec4 bulbs[4];
};
layout(binding=1) uniform texture2D albedo;
layout(binding=2) uniform texture2D normals;
layout(binding=17) uniform texture2D airCells;
layout(binding=0) uniform sampler linearSampler;
layout(binding=1) uniform sampler repeatSampler;
in vec3 world;
in vec3 surface;
in vec2 coord;
in vec3 worn;
out vec4 color;
vec3 airAt(vec3 p,vec3 n){
    vec2 grid=thingSpan.xy,at=clamp((p.xy-thingGrid.xy)*thingGrid.z,vec2(0.0),grid-1.0)+1.5;
    float up=clamp((p.z-thingGrid.w-.7)/1.9,0.0,1.0);
    vec2 cell=grid+2.0,size=cell*vec2(6,2);
    vec3 k=n*n,a=vec3(0);
    for(int i=0;i<3;++i){
        vec2 uv=at+vec2((float(i*2)+(n[i]>0.0?0.0:1.0))*cell.x,0);
        a+=k[i]*mix(textureLod(sampler2D(airCells,linearSampler),uv/size,0.0).rgb,
                    textureLod(sampler2D(airCells,linearSampler),(uv+vec2(0,cell.y))/size,0.0).rgb,up);
    }
    return a;
}
vec3 around(vec3 p,vec3 d,float rough){
    vec3 c=boxReflection(p,d,around2.x,rough);
    if(around2.z>.01)c=mix(c,boxReflection(p,d,around2.y,rough),around2.z);
    return c;
}
@end
@fs thing_fs
@include_block sky_light
@include_block headlights
@include_block shine
@include_block thing_light
void main(){
    vec4 tex=texture(sampler2D(albedo,repeatSampler),coord),shape=texture(sampler2D(normals,repeatSampler),coord);
    if(flags.x<.5)tex=vec4(1);
    if(flags.y<.5)shape=vec4(.5,.5,.5,1);
    if(tex.a<.5 || (flags.z<0.0 && world.z<flags.w+.004))discard;
    vec3 v=normalize(thingEye.xyz-world),ng=normalize(surface);
    vec3 c;
    if(tint.w>2.5){              // it glows, as long as its lamp does
        c=tint.rgb*around2.w*mix(.55,1.0,sqrt(clamp(abs(dot(ng,v)),0.0,1.0)))+tint.rgb/max(max(tint.r,max(tint.g,tint.b)),.01)*.014;
        color=vec4(distant(c,world,thingEye.xyz),1);
        return;
    }
    vec3 base=tex.rgb*tint.rgb*worn.y*2.0;
    float metal=roughness.z*(more.y>.5?shape.a:1.0);
    float rough=clamp(mix(roughness.x,roughness.y,shape.b)+worn.z-.5,.04,1.0);
    if(dot(ng,v)<-.02)ng=-ng;
    vec3 n=flags.y<.5?ng:bend(ng,(shape.rg*2.0-1.0)*roughness.w,world,coord);
    vec3 dn=fwidth(n);
    rough=sqrt(min(1.0,rough*rough+min(.18,.4*dot(dn,dn))));
    float nv=clamp(abs(dot(n,v)),0.0,1.0)+.0001,open=clamp(worn.x,0.0,1.0);
    vec3 e=airAt(world,n)*open,f0=mix(vec3(.04),base,metal);
    c=base*(1.0-metal)*e+base*more.x*around2.w;
    float shut=clamp(open*1.6,0.0,1.0);         // deep places reflect nothing
    c+=around(world,reflect(-v,n),rough)*envelope(f0,rough,nv)*shut;
    float coat=more.z;
    if(coat>0.0){
        float cv=clamp(abs(dot(ng,v)),0.0,1.0)+.0001,fr=(.045+.955*pow(1.0-cv,5.0))*coat;
        c=c*(1.0-fr)+around(world,reflect(-v,ng),.03)*fr*shut;
    }
    for(int i=0;i<4;i++){                       // each street lamp, as a light of its own
        vec3 l=bulbs[i].xyz-world;
        float r2=dot(l,l);
        if(r2>900.0)continue;
        l/=sqrt(r2);
        vec3 h=normalize(l+v),E=(bulbs[i].w>.5?vec3(95,47.5,16.15):vec3(40,12.8,1.2))*(1.0-smoothstep(500.0,900.0,r2))/(r2+1.0)*shut;
        float nl=clamp(dot(n,l),0.0,1.0),cl=clamp(dot(ng,l),0.0,1.0),fr=pow(1.0-clamp(dot(h,v),0.0,1.0),5.0);
        c+=E*nl*(f0+(1.0-f0)*fr)*ggx(clamp(dot(n,h),0.0,1.0),nv,nl+.001,max(rough,.12))*1.5707963;
        if(coat>0.0)c+=E*cl*coat*(.04+.96*fr)*min(ggx(clamp(dot(ng,h),0.0,1.0),nv,cl+.001,.09),60.0)*1.5707963;
    }
    float torch=beamPower(world+ng*.02);
    if(torch>0.0){
        vec3 l=normalize(carPose.xyz-world),h=normalize(l+v);
        float nl=clamp(dot(n,l),0.0,1.0);
        c+=TORCH*torch*nl*(base*(1.0-metal)+(f0+coat*.05)*ggx(clamp(dot(n,h),0.0,1.0),nv,nl+.001,max(rough,.1))*3.14159265);
    }
    color=vec4(distant(c,world,thingEye.xyz),1);
}
@end
@program thing thing_vs thing_fs
@fs shard_fs
@include_block sky_light
@include_block local_rays
@include_block thing_light
void main(){
    vec3 v=normalize(thingEye.xyz-world),n=normalize(surface);
    if(dot(n,v)<0.0)n=-n;
    float fr=.04+.96*pow(1.0-clamp(dot(n,v),0.0,1.0),5.0);
    vec3 c=around(world,reflect(-v,n),.03)*fr*clamp(worn.x*1.8,0.0,1.0)*1.4;
    float veil=fr*.6+(1.0-tint.g)*.9;
    c+=airAt(world,-v)*.004;
    color=vec4(distant(c,world,thingEye.xyz),clamp(veil,0.0,1.0));
}
@end
@program shard thing_vs shard_fs

// What a crash leaves on the road: crumbs of glass, coolant, and the hole a
// post stood in. City.metal, spillFragment.
@vs spill_vs
@include_block vertex_frame
layout(location=0) in vec4 spillAt;     // w: 10 crumbs, 11 coolant, 12 torn paving
layout(location=1) in vec4 spillX;      // w: how much
layout(location=2) in vec4 spillY;      // w: a number of its own
out vec3 world;
out vec2 st;
flat out vec2 sort;
void main(){
    st=vec2((gl_VertexIndex&1)==1?1.0:-1.0,(gl_VertexIndex&2)==2?1.0:-1.0);
    world=spillAt.xyz+spillX.xyz*st.x+spillY.xyz*st.y;
    sort=vec2(spillAt.w,spillX.w);
    gl_Position=project(world);
    gl_Position.z-=.00006;
}
@end
@fs spill_fs
@include_block sky_light
@include_block headlights
layout(binding=1) uniform spill_light {
    vec4 spillEye;
    vec4 spillGrid;
    vec4 spillSpan;
};
layout(binding=1) uniform texture2DArray pictures;
layout(binding=17) uniform texture2D airCells;
layout(binding=0) uniform sampler linearSampler;
layout(binding=1) uniform sampler repeatSampler;
in vec3 world;
in vec2 st;
flat in vec2 sort;
out vec4 color;
void main(){
    float edge=length(st);
    vec3 v=normalize(spillEye.xyz-world);
    // Straight up, on the ground: the low half of the sheet's fifth picture.
    vec2 cell=spillSpan.xy+2.0,at=clamp((world.xy-spillGrid.xy)*spillGrid.z,vec2(0.0),spillSpan.xy-1.0)+1.5;
    vec3 lit=textureLod(sampler2D(airCells,linearSampler),(at+vec2(4.0*cell.x,0))/(cell*vec2(6,2)),0.0).rgb;
    float torch=beamPower(world+vec3(0,0,.02));
    if(torch>0.0)lit+=TORCH*torch*(.15+.5*clamp(normalize(carPose.xyz-world).z,0.0,1.0));
    // All three are read here, where every branch sees the same derivatives.
    float layer=sort.x-10.0;
    vec2 q=st*.5;
    vec4 k=texture(sampler2DArray(pictures,repeatSampler),vec3(q+.5,layer));
    vec4 more=texture(sampler2DArray(pictures,repeatSampler),vec3(vec2(-q.y,q.x)*1.35+.5,layer));
    if(sort.x<10.5){
        if(more.r>k.r)k=more;                       // the same heap once more, turned and smaller
        float a=k.r*(1.0-smoothstep(.9,1.0,edge))*step(k.b,sort.y);     // fewer of them, not fainter ones
        if(a<.02)discard;
        // Every crumb is a small mirror that lies its own way: a few of them answer from where you stand.
        vec2 turn=v.xy*9.0+v.z*5.0;
        float hit=pow(clamp(cos((k.b*40.0+turn.x)*1.7)*cos(k.b*91.0+turn.y*1.3),0.0,1.0),60.0);
        vec3 c=lit*(.07+.25*k.g)+lit*hit*5.0*k.g+vec3(.0010,.0016,.0020)*k.g;
        color=vec4(c*a,a*(.25+.5*k.g));
    }else if(sort.x>11.5){                          // the slab broke where a post stood: cracks, earth, and no edge of its own
        float round=1.0-smoothstep(.86,1.0,edge),a=max(k.r*.85,k.g*.92)*round,lean=(k.b-.5)*.5;
        vec3 earth=vec3(.055,.042,.030)*lit*k.g*(1.0-k.r)*.5;
        float shade=max(-lean,0.0)*(1.0-a)*round;
        color=vec4(earth*a+lit*.05*max(lean,0.0)*(1.0-a),a+shade);
    }else{
        float a=clamp(k.r*sort.y*(1.0-smoothstep(.8,1.0,edge)),0.0,1.0);
        if(a<.01)discard;
        float shine=.02+.98*pow(1.0-clamp(v.z,0.0,1.0),5.0);
        vec3 green=vec3(.10,.42,.16)*lit*.20*k.g+lit*k.b*.05;
        color=vec4((green+vec3(.004,.007,.012)*shine*2.0)*a,a*.42);
    }
}
@end
@program spill spill_vs spill_fs

// Steam from under a bonnet, a broken hydrant's water and what it beats out of
// the road. Rain.metal, cloudVertex and cloudFragment.
@vs cloud_vs
@include_block air
layout(location=0) in vec4 cloudAt;     // w: how old, 0 to 1
layout(location=1) in vec4 cloudGo;     // how it flies; w: how thick
layout(location=2) in vec4 cloudHow;    // size, height of the ground, a number of its own; w: 0 mist, 1 steam, 4 thrown water
out vec3 cloudWorld;
flat out vec4 cloudMore;
void main(){
    across=quadCorner();
    lighting=vec3(0);
    cloudWorld=vec3(0);
    cloudMore=vec4(cloudHow.z,cloudAt.w,cloudHow.y,cloudHow.w);
    gl_Position=vec4(2,2,2,1);
    vec3 p=cloudAt.xyz,v=eyeTime.xyz-p;
    float dist=length(v);
    v/=dist;
    float near=smoothstep(.35,2.2,dist);
    if(near<=0.0)return;
    float a=cloudHow.z*6.28+cloudAt.w*.8;
    vec2 r=vec2(across.x*cos(a)-across.y*sin(a),across.x*sin(a)+across.y*cos(a));
    vec3 w=p+(camRight.xyz*r.x+camUp.xyz*r.y)*cloudHow.x;
    if(cloudHow.w>3.5){                 // drawn out along the way it flies
        float fast=length(cloudGo.xyz);
        vec3 along=cloudGo.xyz/max(fast,.01),side=normalize(cross(along,v)+1e-4);
        w=p+side*across.x*cloudHow.x+along*across.y*cloudHow.x*(1.0+fast*.42);
    }
    vec4 c=project(w);
    if(c.w<.2)return;
    gl_Position=c;
    cloudWorld=w;
    lighting=(airLight(p)+.35*airGlow(p,vec3(0,0,1))+(cloudHow.w<.5?.25:.12)*airGlow(p,v))*cloudGo.w*near*exp(-dist*.018);
}
@end
@fs cloud_fs
in vec2 across;
in vec3 lighting;
in vec3 cloudWorld;
flat in vec4 cloudMore;
layout(binding=4) uniform cloud_clock { vec4 cloudTime; };
layout(binding=9) uniform texture2D steamNoise;
layout(binding=1) uniform sampler cloudRepeat;
out vec4 color;
float noiseAt(vec2 uv){return texture(sampler2D(steamNoise,cloudRepeat),uv).b;}
void main(){
    float r2=dot(across,across),t=cloudTime.x,high=cloudWorld.z-cloudMore.z;
    // Both kinds read the same picture three times, outside of any branch.
    bool rope=cloudMore.w>3.5;
    vec2 uv=across*(cloudMore.w<.5?vec2(.27,.34):vec2(.17))+cloudMore.x*vec2(7.3,3.9);
    vec2 q=across*vec2(.21,.055)+cloudMore.x*vec2(5.1,8.7);
    float a=noiseAt(rope?q:uv+vec2(.02,-.08)*t);
    float b=noiseAt(rope?q*vec2(3.7,3.1)+.3:uv*2.3+vec2(-.03,-.07)*t+a*.12);
    float d=noiseAt(q*vec2(9.0,7.0)+.7);
    if(r2>1.0)discard;
    float k;
    if(rope){                           // ropes and drops, sharp where a cloud is soft
        float edge=1.0-abs(across.x),rag=cloudMore.y;       // the older, the more torn
        float sheet=smoothstep(.42+.20*rag,.62+.20*rag,a*.45+b*.35+d*.20+.16*edge);
        float drops=smoothstep(.62,.74,d*.7+b*.3)*rag;
        k=(sheet*(1.0-.6*rag)+drops*1.3)*smoothstep(0.0,.45,edge)*(1.0-smoothstep(.45,1.0,abs(across.y)))*smoothstep(0.0,.10,high);
    }else{
        float body=(1.0-r2)*(1.0-r2);
        k=body*smoothstep(.30,.74,a*.62+b*.38+.22*body)*smoothstep(0.0,.22,high);
    }
    color=vec4(lighting*k,0);
}
@end
@program cloud cloud_vs cloud_fs
