// World axes and radiance match the original Marlow bake. All passes share a
// linear HDR working space until the last pass applies the camera response.
@block vertex_frame
layout(binding=0) uniform vertex_frame {
    vec4 eyeTime;
    vec4 camRight; // xyz basis, w horizontal focal length
    vec4 camFront; // xyz basis, w vertical focal length
    vec4 camUp;    // w = -1 for the reflected world
    vec4 extent;
};
vec4 project(vec3 position) {
    vec3 d = position * vec3(1,1,camUp.w) - eyeTime.xyz;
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
vec2 skyUV(vec3 ray) {
    return vec2(0.5+atan(ray.x,ray.y)/6.283185,0.5-asin(clamp(ray.z,-1.0,1.0))/3.141593);
}
vec3 skyTone(vec3 t) {
    vec3 c=radiance(t);
    return c/(1.0+7.0*dot(c,vec3(.3,.5,.2)));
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

@fs building_fs
@include_block sky_light
layout(binding=1) uniform material {
    vec4 observer;
    vec4 mode; // type, tube power, mirror sign
};
layout(binding=0) uniform texture2D sheet;
layout(binding=0) uniform sampler linearSampler;
in vec3 world;
in vec3 surface;
in vec2 coord;
out vec4 color;
void main(){
    if(mode.z<0.0 && world.z<0.01) discard;
    vec3 v=normalize(observer.xyz-world);
    vec3 n=normalize(surface+vec3(.00001));
    float facing=clamp(abs(dot(n,v)),0.0,1.0);
    vec3 c;
    if(mode.x<0.5){
        c=haze(radiance(texture(sampler2D(sheet,linearSampler),coord).rgb),world,observer.xyz);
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
        c=1.6*skyTone(textureLod(sampler2D(sheet,linearSampler),skyUV(ray),0.0).rgb)
          +(warm*1.4+red*1.2)*pow(signLight,60.0);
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
@program building mesh_vs building_fs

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
    vec4 skyEye;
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
    vec3 c=skyTone(textureLod(sampler2D(sheet,linearSampler),skyUV(normalize(ray)),0.0).rgb);
    vec2 d=(vec2(atan(ray.x,ray.y),ray.z)-vec2(atan(-skyEye.x,-3.0-skyEye.y),.33))*vec2(2.2,2.6);
    c+=(warm*.0035+red*.0045)*exp(-dot(d,d));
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

// Generate the ripple tile once per frame instead of synthesizing it at
// every visible point of the road. The result wraps in both axes.
@fs ripple_fs
@include_block randoms
layout(binding=1) uniform weather { vec4 clockRain; };
in vec2 screen;
out vec4 color;
void main(){
    vec2 g=vec2(0);
    for (int l=0; l<2; ++l) {
        float size=l==0 ? 10.0:16.0;
        vec2 q=(screen*.5+.5)*size;
        for (int y=-1;y<=1;++y) for(int x=-1;x<=1;++x){
            vec2 offset=vec2(x,y);
            vec2 cell=mod(floor(q)+offset,size)+float(l)*131.0;
            vec2 h=hash22(cell);
            float beat=clockRain.x*(1.1+h.y)+h.x;
            vec2 pos=hash22(cell+floor(beat)*17.0);
            vec2 d=fract(q)-offset-.2-.6*pos;
            float r=length(d)+.0001, R=fract(beat)*.62, b=r-R;
            float env=exp(-b*b*420.0)*(.62-R);
            g+=d/r*(62.0*cos(b*62.0)-840.0*b*sin(b*62.0))*env*(l==0 ? 3.0:3.6);
        }
    }
    color=vec4(g*.00038*clockRain.y,0,1);
}
@end
@program ripple fullscreen ripple_fs

@fs ground_fs
@include_block sky_light
layout(binding=1) uniform road_frame {
    vec4 roadEye;
    vec4 roadRight;
    vec4 roadAhead;
    vec4 viewport; // 1/w, 1/h, framebuffer y orientation, rain
    vec4 stepRing;
};
layout(binding=0) uniform texture2D sheet;
layout(binding=1) uniform texture2D water;
layout(binding=2) uniform texture2D tarColor;
layout(binding=3) uniform texture2D tarShape;
layout(binding=4) uniform texture2D slabColor;
layout(binding=5) uniform texture2D slabShape;
layout(binding=6) uniform texture2D waves;
layout(binding=7) uniform texture2D mirrored;
layout(binding=0) uniform sampler linearSampler;
layout(binding=1) uniform sampler repeatSampler;
in vec3 world;
in vec3 surface;
in vec2 coord;
out vec4 color;
void main(){
    vec2 p=world.xy;
    vec3 v=roadEye.xyz-world;
    float dist=length(v);
    v/=dist;
    if(world.z < -.5) {
        vec2 uv=gl_FragCoord.xy*viewport.xy;
        float shimmer=sin(p.x*1.8+p.y*2.5+roadEye.w)*sin(p.y*6.1-roadEye.w*.72);
        vec2 drift=(texture(sampler2D(water,repeatSampler),p*.05+roadEye.w*.006).xy-.5)*.04;
        vec3 sea=textureLod(sampler2D(mirrored,linearSampler),uv+drift+vec2(0,shimmer*.008),0.0).rgb;
        color=vec4(haze(vec3(.001,.004,.008)+sea*.36,world,roadEye.xyz),1.0);
        return;
    }
    vec3 w=texture(sampler2D(water,repeatSampler),coord).rgb;
    bool slab=world.z>.08;
    vec2 a=p/(slab ? 2.7:3.0);
    vec2 b=mat2(-.5885,.8085,-.8085,-.5885)*a*.91+vec2(.37,.61);
    float pick=smoothstep(.44,.56,w.g);
    a.y=-a.y; b.y=-b.y;
    vec3 col,shape;
    if (slab){
        col=texture(sampler2D(slabColor,repeatSampler),a).rgb;
        shape=texture(sampler2D(slabShape,repeatSampler),a).rgb;
    }else{
        col=mix(texture(sampler2D(tarColor,repeatSampler),a).rgb,texture(sampler2D(tarColor,repeatSampler),b).rgb,pick);
        shape=mix(texture(sampler2D(tarShape,repeatSampler),a).rgb,texture(sampler2D(tarShape,repeatSampler),b).rgb,pick);
    }
    vec2 stone=shape.rg*2.0-1.0;
    float depth=(slab ? 5.865:7.85)-(w.r*10.0+shape.b*(slab ? 1.6:4.2));
    float pool=smoothstep(-.1,.3,depth), damp=smoothstep(-2.4,.2,depth);
    vec3 dry=col*(slab ? vec3(.5,.48,.46):vec3(.12,.125,.135));
    vec3 c=mix(dry,dry*vec3(.22,.22,.25),mix(.45,.8,damp));
    if(!slab) c=mix(c,vec3(.004),w.b*.6);
    vec4 bake=texture(sampler2D(sheet,linearSampler),coord);
    vec3 glow=radiance(bake.rgb);
    c*=glow*max(.15,1.0+1.6*dot(stone,normalize(vec2(0,-2)-p+.001))*(1.0-pool));
    float graze=pow(1.0-clamp(v.z,0.0,1.0),3.0);
    c+=glow*(5.0*bake.a)*(slab ? .022:.10)*(.25+graze)*mix(.35,1.0,w.g)*(1.0-pool)*(.4+.6*damp)*(.55+.9*shape.b);

    float t=roadEye.w;
    vec2 slope=texture(sampler2D(waves,repeatSampler),p/2.0).rg+.6*texture(sampler2D(waves,repeatSampler),p/1.43+.37).rg;
    slope+=.0035*vec2(sin(p.x*5.1+t*1.3+2.0*sin(p.y*2.3+t*.7)),cos(p.y*4.3-t*1.1+2.0*sin(p.x*1.9-t*.5)));
    float age=t-stepRing.z;
    if (age<2.0 && age>=0.0) {
        vec2 d=p-stepRing.xy;
        float r=length(d)+.0001,front=r-age*.85;
        slope+=d/r*cos(front*38.0)*exp(-front*front*26.0-age*1.5)*.12;
    }
    slope*=smoothstep(.5,6.0,dist+1.5)/(1.0+dist*.05);
    vec2 skin=mix(stone*.30,slope,pool);
    float nv=clamp(dot(normalize(vec3(skin,1)),v),0.0,1.0);
    float fresnel=.02+.98*pow(1.0-mix(clamp(v.z,0.0,1.0),nv,.5),5.0);
    float film=mix(mix(.16,.55,w.g)*(.4+.6*damp),1.0,pool);
    vec2 push=.7*vec2(dot(skin,roadRight.xy)*roadRight.w,dot(skin,roadAhead.xy)*roadAhead.w);
    push.y=clamp(push.y,-.22,.22)*viewport.z;
    vec2 uv=gl_FragCoord.xy*viewport.xy;
    vec3 image;
    if(pool>.98){
        image=textureLod(sampler2D(mirrored,linearSampler),uv+push,0.0).rgb;
    }else{
        float jitter=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))));
        image=vec3(0);
        for(int i=0;i<6;++i){
            float k=(float(i)+jitter)/3.0-1.0;
            vec2 offset=push*vec2(.35,.55+.45*pool)+vec2(.001*sin(k*12.0),k*.11)*(1.0-pool);
            image+=textureLod(sampler2D(mirrored,linearSampler),uv+offset,0.0).rgb;
        }
        image/=6.0;
    }
    c=mix(c,image,fresnel*film);
    color=vec4(haze(c,world,roadEye.xyz),1);
}
@end
@program road mesh_vs ground_fs

@vs rain_vs
@include_block vertex_frame
@include_block randoms
out vec2 across;
out vec3 lighting;
const vec3 lamps[6]=vec3[6](vec3(6.1,-4.45,3.61),vec3(14.7,7.6,3.61),vec3(14.7,20,3.61),
                         vec3(8.8,14.5,3.61),vec3(-10.6,-4.45,3.61),vec3(17.6,-4.45,3.61));
vec3 airLight(vec3 p) {
    vec3 c=vec3(.03,.055,.085);
    vec2 d=max(abs(p.xy-vec2(0,-1.9))-vec2(4.6,1.8),vec2(0));
    c+=vec3(1,.402,.105)*.85*(p.z<3.7 ? 1.0:.12)/(1.0+1.1*dot(d,d)+.12*(p.z-3.7)*(p.z-3.7));
    vec3 s=max(abs(p-vec3(0,-3.5,6))-vec3(4.4,.1,1.2),vec3(0));
    c+=vec3(1,.012,.006)*.75/(1.0+1.6*dot(s,s));
    for(int i=0;i<6;++i){
        vec3 q=p-lamps[i];
        c+=vec3(1,.36,.085)*.55/(.12+dot(q,q));
    }
    return c;
}
void main(){
    int k=gl_InstanceIndex;
    vec2 corner=vec2((gl_VertexIndex&1)==1 ? 1.0:-1.0,(gl_VertexIndex&2)==2 ? 1.0:-1.0);
    across=corner;
    gl_Position=vec4(2,2,2,1);
    lighting=vec3(0);
    if(k<6){
        vec4 c=project(lamps[k]);
        if(c.w<.1)return;
        c.xy+=corner*1.15*vec2(camRight.w,camFront.w);
        gl_Position=c;
        lighting=-vec3(1.0,.38,.09);
        return;
    }
    vec3 h=noise3(uint(k)*3u+11u), h2=noise3(uint(k)*3u+5003u);
    vec2 ahead=vec2(-camRight.y,camRight.x);
    if(k<1250){
        float beat=eyeTime.w*(3.6+2.0*h.x)+h.y;
        float u=fract(beat);
        vec3 g=noise3(uint(k)*5u+uint(floor(beat))*7919u+3u);
        float reach=1.2+13.0*g.y*g.y;
        vec2 xy=eyeTime.xy+ahead*reach+camRight.xy*(g.x-.5)*reach*1.7;
        if((xy.y>-3.85 && abs(xy.x)<5.15)|| xy.y>-.6) return;
        float base=xy.y>-4.9 && (xy.x<9.3||xy.x>14.0) ? .16:0.0;
        vec3 p=vec3(xy+vec2(cos(6.283*g.z),sin(6.283*g.z))*.045*u,base+.004+.055*sin(u*3.14159)*(.4+g.x));
        vec4 c=project(p);
        if(c.w<.05) return;
        float radius=(.0026+.0022*g.z)*camRight.w/c.w*extent.x*.5;
        float cover=min(1.0,radius/.6);
        c.xy+=corner*max(.6,radius)*extent.zw*2.0*c.w;
        gl_Position=c;
        lighting=airLight(p)*cover*cover*1.4;
        return;
    }
    vec2 home=eyeTime.xy+ahead*10.5;
    vec2 xy=home+(fract(h.xy-home/24.0)-.5)*24.0;
    float z=fract(h.z-eyeTime.w*(8.0+1.5*h2.x)/15.0)*15.0;
    vec3 lean=vec3(.09,.02,1.0);
    vec3 p=vec3(xy,0)+lean*z;
    if((p.y>-3.85 && abs(p.x)<5.15 && z<5.7)||(p.y>-.9 && abs(p.x)<8.2))return;
    vec4 a=project(p), b=project(p+lean*(.17+.17*h2.y));
    if(min(a.w,b.w)<.7)return;
    vec2 dir=normalize((b.xy/b.w-a.xy/a.w)*extent.xy+.00001);
    float radius=(.0007+.0006*h2.z)*camRight.w/a.w*extent.x;
    float drawn=max(radius,.7);
    vec4 c=corner.y>0.0 ? b:a;
    c.xy+=vec2(-dir.y,dir.x)*drawn*extent.zw*2.0*corner.x*c.w;
    gl_Position=c;
    lighting=airLight(p)*min(1.0,radius/drawn)*smoothstep(1.5,5.0,a.w)*exp(-a.w*.03)*1.6;
}
@end
@fs rain_fs
in vec2 across;
in vec3 lighting;
out vec4 color;
void main(){
    float falloff=(1.0-across.x*across.x)*(1.0-across.y*across.y);
    if(lighting.r<0.0) color=vec4(-lighting*.022*exp(-dot(across,across)*6.0),1);
    else color=vec4(lighting*falloff,1);
}
@end
@program rain rain_vs rain_fs

// Each reduction acts as a low-pass filter. Sampling a few scales in the
// final pass yields both the hard neon core and soft halation in wet air.
@fs down_fs
layout(binding=0) uniform texture2D sheet;
layout(binding=0) uniform sampler linearSampler;
layout(binding=1) uniform blur_frame { vec4 scale; };
in vec2 screen;
out vec4 color;
void main(){
    vec2 uv=vec2(screen.x,screen.y*scale.z)*.5+.5;
    vec2 d=scale.xy;
    vec3 s=texture(sampler2D(sheet,linearSampler),uv).rgb*.25;
    s+=.1875*texture(sampler2D(sheet,linearSampler),uv+d).rgb;
    s+=.1875*texture(sampler2D(sheet,linearSampler),uv-d).rgb;
    s+=.1875*texture(sampler2D(sheet,linearSampler),uv+vec2(d.x,-d.y)).rgb;
    s+=.1875*texture(sampler2D(sheet,linearSampler),uv+vec2(-d.x,d.y)).rgb;
    color=vec4(s,1);
}
@end
@program down fullscreen down_fs

@fs film_fs
@include_block randoms
layout(binding=0) uniform texture2D sheet;
layout(binding=1) uniform texture2D glow1;
layout(binding=2) uniform texture2D glow2;
layout(binding=3) uniform texture2D glow3;
layout(binding=4) uniform texture2D glow4;
layout(binding=5) uniform texture2D glow5;
layout(binding=6) uniform texture2D glow6;
layout(binding=7) uniform texture3D response;
layout(binding=0) uniform sampler linearSampler;
layout(binding=1) uniform lens_frame {
    vec4 lens; // time, origin, width, height
    vec4 pad;  // normalized thumbstick origin + current position
};
in vec2 screen;
out vec4 color;
void main(){
    vec2 uv=vec2(screen.x,screen.y*lens.y)*.5+.5;
    vec3 c=texture(sampler2D(sheet,linearSampler),uv).rgb;
    vec3 glow=.36*texture(sampler2D(glow1,linearSampler),uv).rgb;
    glow+=.14*texture(sampler2D(glow2,linearSampler),uv).rgb;
    glow+=.18*texture(sampler2D(glow3,linearSampler),uv).rgb;
    glow+=.10*texture(sampler2D(glow4,linearSampler),uv).rgb;
    glow+=.12*texture(sampler2D(glow5,linearSampler),uv).rgb;
    glow+=.10*texture(sampler2D(glow6,linearSampler),uv).rgb;
    c=mix(c,glow,.085)*(1.0-.125*dot(screen,screen));
    uvec2 px=uvec2(gl_FragCoord.xy);
    float g=noise1(px.x+px.y*4099u+uint(lens.x*24.0)*7919u)
           +noise1(px.x*3u+px.y*8191u+uint(lens.x*24.0)*104729u)-1.0;
    c*=1.0+g*.022;
    vec3 e=(log2(max(c,vec3(1e-6)))+11.0)/17.0;
    e=clamp(e,0.0,1.0)*(47.0/48.0)+.5/48.0;
    vec3 result=texture(sampler3D(response,linearSampler),e).rgb;
    result+=(noise1(px.x*7u+px.y*5003u)-.5)/255.0;
    if(pad.x>=0.0){
        vec2 measure=lens.zw/min(lens.z,lens.w);
        vec2 top=vec2(screen.x,-screen.y)*.5+.5;
        float r=length((top-pad.xy)*measure);
        float k=length((top-pad.zw)*measure);
        float edge=1.0-smoothstep(.0006,.0026,abs(r-.14));
        result*=1.0-.2*(1.0-smoothstep(.135,.14,r));
        result=mix(result,vec3(.98,.92,.83),.36*edge+.48*(1.0-smoothstep(.041,.044,k)));
    }
    color=vec4(result,1);
}
@end
@program film fullscreen film_fs

// Full harbour geometry lives across the street. The second vertex field
// carries the surface tint or atlas coordinates in these three batches.
@fs dock_fs
@include_block sky_light
layout(binding=1) uniform dock_material {
    vec4 dockEye;
    vec4 category;
};
layout(binding=0) uniform texture2D sheet;
layout(binding=1) uniform texture2D signs;
layout(binding=0) uniform sampler linearSampler;
in vec3 world;
in vec3 surface;
in vec2 coord;
out vec4 color;
void main(){
    if(category.y<0.0 && world.z<.01) discard;
    vec3 irradiance=radiance(texture(sampler2D(sheet,linearSampler),coord).rgb);
    vec3 c=surface*(irradiance+vec3(.003,.006,.012));
    if(category.x>1.5){
        vec4 decal=texture(sampler2D(signs,linearSampler),surface.xy);
        if(surface.z>.5 && decal.a<.5) discard;
        c=radiance(decal.rgb)*(irradiance+.014);
    }else if(category.x>.5) c=surface;
    color=vec4(haze(c,world,dockEye.xyz),1);
}
@end
@program harbour mesh_vs dock_fs
