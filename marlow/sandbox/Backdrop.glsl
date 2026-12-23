// A defocused town behind the seat. The studio modes use a neutral wall.
@vs backdrop_vs
out vec2 screen;
void main(){
    vec2 p=vec2(float((gl_VertexIndex<<1)&2),float(gl_VertexIndex&2))*2.0-1.0;
    screen=p;
    gl_Position=vec4(p,0.0,1.0);
}
@end
@fs backdrop_fs
layout(binding=0) uniform texture2DArray backgroundSky;
layout(binding=0) uniform sampler backgroundSampler;
layout(binding=0) uniform studio_back {
    vec4 right;
    vec4 front;
    vec4 up;
    vec4 low;
    vec4 high;
};
in vec2 screen;
out vec4 color;
float roll(float n){return fract(sin(n*91.345)*47453.5453);}
void main(){
    vec3 d=normalize(front.xyz+right.xyz*screen.x/right.w+up.xyz*screen.y/front.w);
    vec3 c=mix(low.rgb,high.rgb,smoothstep(-.5,.6,d.z));
    if(low.w>1.5){
        vec2 q=vec2(.5+atan(d.x,d.y)/6.283185,.5-asin(clamp(d.z,-1.,1.))/3.141593);
        // Defocus the world behind Sam in linear light, retaining the
        // bright shape of the marquee bulbs instead of averaging log RGB.
        c=vec3(0.);
        for(int i=0;i<24;++i){
            float a=float(i)*2.399963;
            vec2 disc=vec2(cos(a),sin(a))*sqrt((float(i)+.5)/24.);
            vec2 uv=q+disc*vec2(.0028,.0056);
            vec3 logRGB=textureLod(sampler2DArray(backgroundSky,backgroundSampler),vec3(fract(uv.x),uv.y,0.),0.).rgb;
            c+=exp2(logRGB*16.)-1.;
        }
        c*=high.w/(256.*24.);
    }else if(low.w>.5 && d.z>-.16 && d.z<.24){
        float az=atan(d.x,d.y);
        for(int i=1;i<=150;++i){
            float n=float(i),a=(roll(n)*2.0-1.0)*3.141593;
            float z=-.13+.34*pow(roll(n+60.0),2.2),r=.006+.017*roll(n+120.0);
            float t=az-a;
            t-=6.283185*round(t/6.283185);
            float q=length(vec2(t,d.z-z));
            float e=(1.0-smoothstep(r*.90,r,q))*(.75+.35*smoothstep(r*.55,r,q));
            float k=roll(n+200.0);
            vec3 lamp=k<.52?vec3(1,.50,.17):k<.70?vec3(.25,.62,1):k<.82?vec3(1,.10,.07):k<.92?vec3(1,.86,.66):vec3(.15,.9,.55);
            c+=lamp*e*(.10+.55*roll(n+300.0))*(.9+.1*sin(high.w*(.6+k)+n));
        }
    }
    color=vec4(c,1);
}
@end
@program backdrop backdrop_vs backdrop_fs

// Reproduce the original portrait film response at display resolution. All
// six bloom levels are filtered on the way down and again on reconstruction.
@vs post_vs
out vec2 uv;
void main() {
    vec2 p=vec2(float((gl_VertexIndex<<1)&2),float(gl_VertexIndex&2));
    uv=vec2(p.x,1.0-p.y);
    gl_Position=vec4(p*2.0-1.0,0.0,1.0);
}
@end

@fs down_fs
layout(binding=0) uniform texture2D source;
layout(binding=0) uniform sampler linearSampler;
layout(binding=0) uniform pass_size { vec4 stepSize; };
in vec2 uv;
out vec4 color;
vec3 readScene(vec2 offset){
    vec3 c=texture(sampler2D(source,linearSampler),uv+stepSize.xy*offset).rgb;
    return stepSize.z>.5 ? min(c,vec3(40)) : c;
}
void main(){
    vec3 corners=readScene(vec2(-1,-1))+readScene(vec2(1,-1))
                +readScene(vec2(-1,1))+readScene(vec2(1,1));
    color=vec4(corners*.1875+readScene(vec2(0))*.25,1);
}
@end
@program down post_vs down_fs

@fs up_fs
layout(binding=0) uniform texture2D source;
layout(binding=0) uniform sampler linearSampler;
layout(binding=0) uniform pass_size { vec4 stepSize; };
in vec2 uv;
out vec4 color;
vec3 tap(vec2 offset){
    return texture(sampler2D(source,linearSampler),uv+stepSize.xy*offset).rgb;
}
void main(){
    vec3 c=4.0*tap(vec2(0));
    c+=2.0*(tap(vec2(-1,0))+tap(vec2(1,0))+tap(vec2(0,-1))+tap(vec2(0,1)));
    c+=tap(vec2(-1,-1))+tap(vec2(1,-1))+tap(vec2(-1,1))+tap(vec2(1,1));
    color=vec4(c*(stepSize.w/16.0),1);
}
@end
@program up post_vs up_fs

@fs portrait_fs
layout(binding=0) uniform texture2D source;
layout(binding=1) uniform texture2D bloom;
layout(binding=2) uniform texture3D response;
layout(binding=0) uniform sampler linearSampler;
in vec2 uv;
out vec4 color;
float grain(uint n) {
    n=(n<<13u)^n;
    n=n*(n*n*15731u+789221u)+1376312589u;
    return float(n&2147483647u)/2147483647.0;
}
void main(){
    vec2 q=uv-.5;
    vec3 c=texture(sampler2D(source,linearSampler),uv).rgb;
    c=mix(c,texture(sampler2D(bloom,linearSampler),uv).rgb,.03);
    c*=1.0-.5*dot(q,q);
    // The studio keeps its noise pattern fixed, even while a line plays.
    uvec2 p=uvec2(gl_FragCoord.xy);
    float k=grain(p.x+p.y*4099u+24u*7919u)+grain(p.x*3u+p.y*8191u+24u*104729u)-1.0;
    c=c*(1.0+k*.012)+k*.0006;
    vec3 e=(log2(max(c,vec3(1e-6)))+11.0)/17.0;
    e=clamp(e,0.0,1.0)*(47.0/48.0)+.5/48.0;
    vec3 result=texture(sampler3D(response,linearSampler),e).rgb;
    result+=(grain(p.x*7u+p.y*5003u)-.5)/255.0;
    color=vec4(result,1);
}
@end
@program portrait post_vs portrait_fs
