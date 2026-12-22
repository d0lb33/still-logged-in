// Rigid parts share a palette. A complete car, cockpit included, costs two
// draws regardless of the number of moving parts and paint materials.
@vs car_body_vs
layout(binding=0) uniform car_transform {
    vec4 eyeTime;
    vec4 camRight;
    vec4 camFront;
    vec4 camUp;
    vec4 plane;
    vec4 joints[42];
};
layout(location=0) in vec3 position;
layout(location=1) in vec4 axisJoint;
layout(location=2) in vec2 texcoord;
layout(location=3) in vec4 tint;
layout(location=4) in vec4 finish;
layout(location=5) in vec4 tags;
out vec4 projected;
out vec3 world;
out vec3 home;
out vec3 normal;
out vec2 uv;
out vec4 paint;
out vec4 surface;
flat out vec4 material;
void main() {
    int i = int(127.0*axisJoint.w+0.5)*3;
    vec4 a=joints[i], b=joints[i+1], c=joints[i+2];
    vec4 p=vec4(position,1);
    world=vec3(dot(p,a),dot(p,b),dot(p,c));
    home=position;
    normal=vec3(dot(axisJoint.xyz,a.xyz),dot(axisJoint.xyz,b.xyz),dot(axisJoint.xyz,c.xyz));
    uv=texcoord;
    paint=tint;
    surface=finish;
    material=round(tags*255.0);
    vec3 rel=world-eyeTime.xyz;
    rel.z=(world.z-plane.x)*camUp.w+plane.x-eyeTime.z;
    float z=dot(rel,camFront.xyz);
    gl_Position=vec4(dot(rel,camRight.xyz)*camRight.w,dot(rel,camUp.xyz)*camFront.w,z-0.045,z);
    projected=gl_Position;
}
@end

@block car_light
layout(binding=1) uniform car_light {
    vec4 viewTime;
    vec4 colorBrake;
    vec4 lamp;           // running lights, turn signal, view, speed
    vec4 weather;        // stroke phase, player car, mirror sign, mirror height
    vec4 probes;         // closest two reflection maps and weight of the second
    vec4 bulbs[4];       // local streetlights + lamp type
};
layout(binding=0) uniform texture2DArray panoramas;
layout(binding=0) uniform sampler wrapped;

vec3 scene(vec3 ray, float lod) {
    vec2 q=vec2(.5+atan(ray.x,ray.y)/6.283185,.5-asin(clamp(ray.z,-1.,1.))/3.141593);
    vec3 a=textureLod(sampler2DArray(panoramas,wrapped),vec3(q,probes.x),lod).rgb;
    vec3 b=textureLod(sampler2DArray(panoramas,wrapped),vec3(q,probes.y),lod).rgb;
    return (exp2(mix(a,b,probes.z)*16.0)-1.0)/256.0;
}
vec3 lampColor(float kind) {
    return mix(vec3(1,.32,.03)*40.,vec3(1,.5,.17)*95.,kind);
}
float sat(float a) {return clamp(a,0.,1.);}
vec3 hash3(vec2 p){
    vec3 q=fract(p.xyx*vec3(.1031,.1030,.0973));
    q+=dot(q,q.yxz+33.33);
    return fract((q.xxy+q.yxx)*q.zyx);
}
// A water lens in each irregularly spaced cell. Opacity falls off with
// pixel footprint so the tiny droplets don't turn into noise at a distance.
vec3 drops(vec2 p,float size,float age,float flow,float px) {
    vec2 grid=p*size;
    vec3 rnd=hash3(floor(grid));
    float t=fract(viewTime.w*.315+rnd.z*13.);
    vec2 q=(fract(grid)-.5)+(rnd.xy-.5)*.48;
    q.x+=q.y*(rnd.y-.5)*.54;
    q.y*=.86+.28*rnd.x;
    q.y+=flow*(t*t-.34)*.45;
    float rad=(.047+.19*rnd.z*rnd.z)*smoothstep(.0,.18,t)*(1.-smoothstep(.86,1.,t));
    float r2=dot(q,q);
    float aa=clamp(px*size*.4,.012,.2);
    float cover=(1.-smoothstep(max(0.,rad-aa),rad+aa,sqrt(r2)))*sat(rad/aa);
    cover*=smoothstep(.0,.18,age-rnd.x*1.5)*(1.-smoothstep(.36,1.0,px*size));
    return vec3(q/max(.001,rad),1.)*cover;
}
@end

@fs car_paint_fs
@include_block car_light
layout(binding=1) uniform texture2D coach;
layout(binding=2) uniform texture2D cockpit;
layout(binding=3) uniform texture2D traffic;
layout(binding=4) uniform texture2DArray upholstery;
in vec4 projected;
in vec3 world;
in vec3 home;
in vec3 normal;
in vec2 uv;
in vec4 paint;
in vec4 surface;
flat in vec4 material;
out vec4 frag;
void main() {
    if(weather.z<0.0 && world.z<weather.w+.004) discard;
    vec4 map=vec4(1);
    if(material.z==1.) map=texture(sampler2D(coach,wrapped),uv);
    if(material.z==2.) map=texture(sampler2D(cockpit,wrapped),uv);
    if(material.z==3.) map=texture(sampler2D(traffic,wrapped),uv);
    if(material.z>3.) map=texture(sampler2DArray(upholstery,wrapped),vec3(uv,material.z-4.));
    if(map.a<.45) discard;
    vec3 v=viewTime.xyz-world;
    float dist=length(v);
    v/=max(.001,dist);
    vec3 n=normalize(normal+vec3(.00001));
    if(dot(n,v)<0.0) n=-n;
    vec3 base=(material.x==1. && colorBrake.r>=0.) ? colorBrake.rgb : paint.rgb*map.rgb;
    float rough=surface.x, metal=surface.y, coat=surface.z, ao=surface.w;
    float interior=material.w;
    float openLight=clamp(ao*1.45+.05,0.,1.);
    vec3 ambient=mix(vec3(.022,.034,.053), vec3(.080,.116,.185),n.z*.5+.5);
    vec3 color=base*ambient*openLight;
    if(interior>.5) color+=base*vec3(.155,.091,.039)*(.33+lamp.x*.67);
    if(material.x==4.) {
        frag=vec4(scene(reflect(-v,n),.5)*.83,1.);
        return;
    }

    float wet=0.;
    if(coat>.01 && dist<9.0 && weather.y>.5 && interior<.5 && weather.z>0.) {
        vec3 face=abs(normalize(cross(dFdx(home),dFdy(home))));
        bool top=face.z>.6;
        vec2 q=top?home.xy:(face.x>face.y?home.yz:home.xz);
        float px=length(fwidth(home))*.5;
        float flow=top?smoothstep(8.,20.,abs(lamp.w)):1.;
        if(top) q.y=-q.y;
        vec3 d=drops(q,108.,2.,flow,px)+drops(q.yx,223.,2.,0.,px)*.75;
        wet=min(1.,d.z)*(1.-smoothstep(5.,9.,dist));
        vec3 slope=top?vec3(d.x,-d.y,0.):(face.x>face.y?vec3(0.,d):vec3(d.x,0.,d.y));
        n=normalize(n+slope*.63*wet);
    }
    float nv=sat(abs(dot(n,v)));
    vec3 f0=mix(vec3(.04),base,metal);
    float fr=pow(1.-nv,5.);
    vec3 ray=reflect(-v,n);
    float blur=rough*(1.-.85*coat);
    vec3 env=scene(ray,min(4.,blur*6.+.015*dist));
    vec3 fresnel=mix(f0,vec3(1),fr);
    color+=env*fresnel*openLight*(1.-blur*.77)*mix(1.,.17,interior)*(1.+coat*.6+wet*1.5);
    for(int i=0;i<4;i++) {
        vec3 l=bulbs[i].xyz-world;
        float r2=max(.01,dot(l,l));
        if(r2>900.) continue;
        l*=inversesqrt(r2);
        vec3 h=normalize(l+v);
        float nl=sat(dot(n,l)), nh=sat(dot(n,h));
        vec3 e=lampColor(bulbs[i].w)*(1.-smoothstep(500.,900.,r2))/(1.+r2);
        float power=mix(8.,335.,pow(1.-blur,4.));
        vec3 spec=fresnel*pow(nh,power)*(power*.12+1.);
        color+=e*openLight*nl*(base*(1.-.8*metal)*.42+spec)*(1.-.66*interior);
    }
    if(paint.w>0.) {
        float intensity=lamp.x;
        if(material.y==2.) intensity=colorBrake.a;
        if(material.y==3.) intensity=(lamp.y*home.x<0.?1.:0.)*step(.5,fract(viewTime.w*1.6));
        color+=base*paint.w*(.002+intensity);
    }
    frag=vec4(mix(vec3(.010,.017,.024),color,exp(-dist*.0045)),1.);
}
@end

@fs car_windows_fs
@include_block car_light
layout(binding=5) uniform texture2D lastScene;
in vec4 projected;
in vec3 world;
in vec3 home;
in vec3 normal;
in vec2 uv;
in vec4 paint;
in vec4 surface;
flat in vec4 material;
out vec4 frag;

// Time since the blade passed this point on the raked windscreen. The
// two physically animated wipers share the same sinusoidal motion.
float swept(vec2 q) {
    float a=(atan(q.y,q.x)-.1)/1.5708;
    float r=length(q);
    if(a<0. || a>1. || r<.064 || r>.489) return 4.;
    float t=acos(1.-2.*a)/3.141593;
    float phase=weather.x;
    float hit=phase>2.-t ? 2.-t : phase>t ? t : -t-.18;
    return max(0.,phase-hit)*.61;
}
void main(){
    if(weather.z<0.0 && world.z<weather.w+.004) discard;
    vec3 n=normalize(normal+vec3(.00001));
    vec3 v=viewTime.xyz-world;
    float dist=length(v);
    v/=max(.001,dist);
    if(dot(n,v)<0.) n=-n;
    float inside=lamp.z==1.?1.:0.;
    bool lightCover=material.x==3.;
    float px=length(fwidth(home))*.55;
    float age=3.;
    float bead=0.;
    vec2 tilt=vec2(0.);
    if(!lightCover && weather.y>.5 && weather.z>0. && dist<9.) {
        bool side=abs(home.x)>.62 && abs(home.y)<1.3;
        vec2 q=side?home.yz:vec2(home.x,home.z*1.4);
        if(home.y<-.23 && !side && weather.x>=0.) {
            float distanceUp=dot(home.yz-vec2(-.704,.932),vec2(.695,.719));
            age=min(swept(vec2(.52-home.x,distanceUp)),swept(vec2(-.06-home.x,distanceUp-.016)));
        }
        vec2 p=q+vec2(.0008*sin(q.y*195.+q.x*80.),.001*cos(q.x*92.));
        vec3 d=drops(p,68.,age,1.,px)+drops(p+vec2(.37,.21),155.,age,.55,px)*.88;
        vec2 streakPos=q*vec2(1.,.34);
        streakPos.y+=viewTime.w*.041;
        streakPos.x+=.004*sin(44.*q.y+sin(q.x*57.)*21.+viewTime.w);
        d+=drops(streakPos,35.,age,.4,px)*.48;
        bead=min(1.,d.z)*(1.-smoothstep(5.,9.,dist));
        tilt=d.xy;
        n=normalize(n+(side?vec3(0.,tilt):vec3(tilt.x,0.,tilt.y))*.92);
    }
    float nv=sat(abs(dot(n,v)));
    float fr=.056+.92*pow(1.-nv,4.);
    vec3 reflected=scene(reflect(-v,n),.45+dist*.045);
    vec3 color=reflected*fr*mix(1.,.08,inside);
    float alpha=lightCover?.043:mix(.21+fr*.61,.02,inside);
    if(bead>.001) {
        // Water lenses refract the road lights behind the pane. The fallback
        // on a camera cut (and on an exterior shot) is the local reflection.
        vec3 through;
        if(probes.w!=0. && inside>.5){
            vec2 screen=projected.xy/projected.w*.5+.5;
            screen+=tilt*vec2(.021,.038);
            if(probes.w<0.)screen.y=1.-screen.y;
            through=textureLod(sampler2D(lastScene,wrapped),clamp(screen,.002,.998),0.).rgb;
            through=through/(1.+.17*through);
        } else {
            through=scene(normalize(-v+vec3(tilt.x,tilt.y*.38,tilt.y)*.56),1.2);
        }
        float lens=mix(.3,.77,inside)*bead;
        color+=through*lens;
        color+=vec3(.064,.082,.106)*bead*(.18+1.55*smoothstep(.34,.86,-tilt.y));
        alpha+=lens;
    }
    for(int i=0;i<4;i++){
        vec3 l=bulbs[i].xyz-world;
        float r2=max(.01,dot(l,l));
        vec3 e=lampColor(bulbs[i].w)/(r2+1.);
        l*=inversesqrt(r2);
        float glint=sat(dot(normalize(l+v),n));
        color+=e*pow(glint,240.)*(1.2+bead)*(1.-inside);
        if(bead>.001) color+=e*pow(sat(dot(normalize(-v+vec3(tilt.x,0.,tilt.y)),l)),33.)*bead*3.;
    }
    frag=vec4(color,sat(alpha));
}
@end

@program auto_paint car_body_vs car_paint_fs
@program auto_glass car_body_vs car_windows_fs

// Soft contact patch, the two tail lamps on the wet road and a spill of
// low-beam light. These sit just above the road, so walls occlude them.
@vs car_mark_vs
layout(binding=2) uniform car_marks {
    vec4 markEye;
    vec4 markRight;
    vec4 markFront;
    vec4 markUp;
    vec4 origin;
    vec4 side;
    vec4 ahead;
    vec4 energy;
};
out vec2 coord;
flat out vec4 level;
void main(){
    coord=vec2(float(gl_VertexIndex&1),float(gl_VertexIndex>>1))*2.-1.;
    int which=gl_InstanceIndex;
    level=vec4(energy.xyz,float(which));
    vec2 scale=vec2(side.w*1.48,ahead.w*1.32);
    float offset=0.;
    if(which==1){ scale=vec2(1.55,1.98); offset=-ahead.w-1.05; }
    if(which==2){ scale=vec2(4.6,8.8); offset=ahead.w+7.8; }
    vec3 p=origin.xyz+coord.x*scale.x*side.xyz+(offset+coord.y*scale.y)*ahead.xyz;
    vec3 rel=p-markEye.xyz;
    float z=dot(rel,markFront.xyz);
    gl_Position=vec4(dot(rel,markRight.xyz)*markRight.w,dot(rel,markUp.xyz)*markFront.w,z-.045,z);
}
@end

@fs car_mark_fs
in vec2 coord;
flat in vec4 level;
out vec4 frag;
void main() {
    float r=length(coord);
    if(level.w==0.) {
        float shadow=1.-smoothstep(.52,1.,length(max(abs(coord)-.17,vec2(0.)))*1.24);
        frag=vec4(0.,0.,0.,shadow*.88);
    } else if(level.w==1.) {
        float pool=1.-smoothstep(.03,.62,length(vec2(abs(coord.x)-.41,coord.y*.66)));
        frag=vec4(vec3(1.,.025,.007)*pool*(level.x*.033+level.y*.19),0.);
    } else {
        float cone=1.-smoothstep(.09,.42+(coord.y+1.)*.3,abs(abs(coord.x)-.22));
        float glow=cone*smoothstep(-1.,-.64,coord.y)*(1.-smoothstep(-.58,1.,coord.y));
        frag=vec4(vec3(1.,.69,.36)*glow*level.x*.12,0.);
    }
}
@end
@program auto_mark car_mark_vs car_mark_fs
