@block local_rays
// Local, world-space tracing beyond the planar mirror. The upper part of the
// map is distance to masonry, its vertical span, and ground height. The lower
// selects two baked city panoramas visible from the street, with a row of
// capture positions. No per-object probe switches as the camera moves. They are
// one map because a street already asks for sixteen, all that GLES3 has.
layout(binding=14) uniform texture2D localField;
layout(binding=16) uniform texture2DArray localPanoramas;
layout(binding=4) uniform sampler localSampler;

vec4 facadeField(vec2 p) {
    vec2 uv=(p+vec2(352,80))/vec2(704,520);
    return textureLod(sampler2D(localField,localSampler),clamp(uv,vec2(.0006),vec2(.9994))*vec2(1.0,1040.0/1301.0),0.0);
}
// The 704 wide table, two of its rows in each of the map's (src/rays.cpp).
vec4 pairAt(ivec2 at) {
    return texelFetch(sampler2D(localField,localSampler),ivec2(at.x+704*(at.y&1),1040+(at.y>>1)),0);
}
float wallDistance(vec4 f,float z) {
    return max(f.x,max(f.y-z,z-f.z));
}
// Allow a ray to get out of the half-metre cell containing its own surface.
// Cap jumps over low roofs and below canopies, where the next vertical span
// could be different from that of the closest wall.
float localHit(vec3 p,vec3 dir) {
    float t=.55;
    bool departed=false;
    for(int i=0;i<10;i++){
        vec3 q=p+t*dir;
        if(abs(q.x)>351.5 || abs(q.y-180.0)>259.5 || t>58.0)break;
        vec4 f=facadeField(q.xy);
        float gap=wallDistance(f,q.z);
        if(departed && gap<.09)return t;
        if(gap>.18)departed=true;
        if(q.z<f.w-.08 && dir.z<-.03)return max(.4,t-(f.w-q.z)/(-dir.z));
        float jump=max(.70,min(gap,f.x+1.45));
        if(dir.z<-.03)jump=min(jump,max(.7,(q.z-f.w+.08)/(-dir.z)));
        t+=jump;
    }
    return 0.0;
}

// Soft contact visibility for beams. A close obstacle casts a sharper edge.
float localShadow(vec3 p,vec3 source) {
    vec3 delta=source-p;
    float lengthRay=length(delta);
    if(lengthRay<1.2)return 1.0;
    vec3 dir=delta/lengthRay;
    float t=.52, visibility=1.0;
    bool departed=false;
    for(int i=0;i<6;i++){
        if(t>lengthRay-.32)break;
        vec3 q=p+t*dir;
        vec4 f=facadeField(q.xy);
        float gap=wallDistance(f,q.z);
        if(departed){
            float clearance=min(gap,6.0*(q.z-f.w+.15));
            visibility=min(visibility,smoothstep(-.05,.13+.045*t,clearance));
            if(visibility<.01)break;
        }
        if(gap>.18)departed=true;
        t+=max(.7,min(gap,f.x+1.45));
    }
    return visibility;
}

vec3 captureAt(float id) {
    return pairAt(ivec2(int(id+.5),520)).xyz;
}
vec3 localPanorama(float id,vec3 ray,float lod) {
    vec2 q=vec2(.5+atan(ray.x,ray.y+1e-7)/6.283185,.5-asin(clamp(ray.z,-1.0,1.0))/3.141593);
    vec3 pixel=textureLod(sampler2DArray(localPanoramas,localSampler),vec3(q,id),lod).rgb;
    return (exp2(16.0*pixel)-1.0)/256.0;
}

vec3 localReflection(vec3 p,vec3 dir,float rough,vec3 fallback) {
    float hit=localHit(p,dir);
    float correct=step(.1,hit)*(1.0-smoothstep(40.0,58.0,hit));
    // Look up the street between the reflecting surface and its target.
    // Project a hit from each capture's actual centre, not from the viewer.
    vec3 streetAt=p+dir*mix(1.3,min(hit*.42,10.0),correct);
    ivec2 slot=ivec2(clamp(streetAt.xy+vec2(352,80),vec2(0),vec2(703,519)));
    vec4 pair=pairAt(slot);
    vec3 a=captureAt(pair.x), b=captureAt(pair.y);
    vec2 error=vec2(distance(a,streetAt),distance(b,streetAt))+pair.zw;
    float blend=smoothstep(-9.0,9.0,error.x-error.y);
    float confidence=1.0-smoothstep(21.0,48.0,min(error.x,error.y));
    vec3 da=normalize(dir*max(.5,hit)+(p-a)*correct+vec3(1e-5));
    vec3 db=normalize(dir*max(.5,hit)+(p-b)*correct+vec3(1e-5));
    // Reject a capture beyond the wall. On a miss the uncorrected direction
    // remains useful for sky and distant lights, fading into the caller's sky.
    vec2 facing=smoothstep(vec2(-.12),vec2(.45),vec2(dot(dir,da),dot(dir,db)));
    float lod=clamp(sqrt(max(0.0,rough))*4.0,.22,4.0);
    vec3 ca=localPanorama(pair.x,da,lod);
    vec3 cb=localPanorama(pair.y,db,lod);
    vec2 weights=vec2(1.0-blend,blend)*facing;
    vec3 image=ca*weights.x+cb*weights.y;
    float total=weights.x+weights.y;
    return fallback+confidence*(.60+.40*correct)*(image-total*fallback);
}

// The capture that was taken for this very wall. The ray goes to the sides of
// its box, so the picture sits still as you walk. The blur is as wide as the
// lobe of that roughness, or bumpy stone sparkles.
vec3 boxReflection(vec3 p,vec3 d,float id,float rough) {
    int k=int(id+.5);
    vec3 lo=pairAt(ivec2(176+k,520)).xyz;
    vec3 hi=pairAt(ivec2(352+k,520)).xyz;
    vec3 way=d+mix(vec3(-1e-5),vec3(1e-5),step(vec3(0),d));
    vec3 far=max((hi+.05-p)/way,(lo-.05-p)/way);
    float t=max(.05,min(far.x,min(far.y,far.z)));
    return localPanorama(id,normalize(p+d*t-captureAt(id)),clamp(6.7+2.0*log2(max(rough,.05)),.22,4.0));
}

// The same captures without the walk along the ray, for rough surfaces and
// slower machines.
vec3 nearReflection(vec3 p,vec3 dir,float rough,vec3 fallback) {
    ivec2 slot=ivec2(clamp(p.xy+dir.xy*1.3+vec2(352,80),vec2(0),vec2(703,519)));
    vec4 pair=pairAt(slot);
    vec3 a=captureAt(pair.x);
    float confidence=1.0-smoothstep(21.0,48.0,distance(a,p)+pair.z);
    float lod=clamp(sqrt(max(0.0,rough))*4.0,.22,4.0);
    // How far to the next wall, from the wall's own distance a step ahead.
    vec4 f=facadeField(p.xy+dir.xy*1.4);
    float wall=wallDistance(f,p.z+dir.z*1.4);
    float t=wall<.1?.8:clamp(1.4+f.x*1.3,1.4,24.0);
    vec3 at=normalize(dir*t+(p-a)*(1.0-clamp(dir.z*1.6,0.0,1.0))+vec3(1e-5));
    return mix(fallback,localPanorama(pair.x,at,lod),confidence);
}
@end
