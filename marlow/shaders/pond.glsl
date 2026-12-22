// Portable version of rainPond. Use two render targets so the simulation and
// the filtered water normal share all four neighbour reads, even on GLES 3.
@include pond_common.glsl
@vs pond_vs
void main(){
    gl_Position=vec4(gl_VertexIndex==1?3.0:-1.0,gl_VertexIndex==2?3.0:-1.0,0,1);
}
@end
@fs pond_fs
@include_block pond_common
layout(binding=0) uniform pond_frame {
    vec4 grid; // current window centre in cells, resolution, metres per cell
    vec4 last; // previous centre, time step (-1 on reset), random seed
    vec4 count; // number of swept wheel patches or shoe prints
    vec4 touchFrom[41]; // xy, radius, force
    vec4 touchTo[41]; // xy, froth, type (1 shoe, 2 tyre)
};
layout(binding=0) uniform texture2D pondHistory;
layout(binding=1) uniform texture2D pondTerrain;
layout(binding=2) uniform texture2D pondMaterials;
layout(binding=3) uniform texture2D pondWater;
layout(binding=0) uniform sampler pondNearest;
layout(binding=1) uniform sampler pondLinear;
layout(binding=2) uniform sampler pondRepeat;
layout(location=0) out vec4 nextState;
layout(location=1) out vec4 surfaceWave;

vec4 land(vec2 uv) {
    return textureLod(sampler2D(pondTerrain,pondLinear),uv,0.0);
}
// The stationary ground only needs sampling once as a cell enters the window.
float bedAt(vec2 p) {
    vec2 scale=1.0/vec2(704,520);
    vec2 uv=(p+vec2(352,80))*scale;
    float material=floor(255.0*textureLod(sampler2D(pondMaterials,pondNearest),uv,0.0).r+.5);
    if(material>=4.0)return 0.0;
    vec4 field=land(uv);
    if(field.z>0.0 && field.z<.36)return 0.0;
    vec2 x=vec2(.7*scale.x,0),y=vec2(0,.7*scale.y);
    vec2 grad=vec2(land(uv+x).w-land(uv-x).w,land(uv+y).w-land(uv-y).w)/1.4;
    Puddles lie=puddles(p);
    float low=mix(textureLod(sampler2D(pondWater,pondRepeat),lie.a,0.0).r,
                  textureLod(sampler2D(pondWater,pondRepeat),lie.b,0.0).r,lie.mix_);
    float level=poolLevel(low,.42,material==3.0,material==2.0,clamp(dot(grad,grad)*20.0,0.0,1.0));
    if(material<2.0)level+=gutterAt(field.z);
    level+=eavesAt(p)*2.2;
    return level>-.15 ? clamp(.003+level*.016,.002,.034) : 0.0;
}

vec4 readState(vec2 uv) {
    return textureLod(sampler2D(pondHistory,pondNearest),uv,0.0);
}
float heightAt(vec2 uv,float edge,float h) {
    // Reflect at a dry neighbour, and never read across the moving window's border.
    vec4 n=readState(uv);
    return n.w>0.0 && edge<grid.z*.5 ? n.x : h;
}
float impulse(vec2 cell) {
    // The smaller, faster rings are rendered separately. A few heavy drops set
    // the body of the puddle moving between footsteps and passing tyres.
    uvec2 i=uvec2(ivec2(cell));
    uint z=i.x*374761393u+i.y*668265263u+uint(last.w)*2654435761u;
    z=(z^(z>>13u))*1274126177u;
    return float(z^(z>>16u))*(1.0/4294967296.0);
}
void main(){
    // Texture addresses are fixed by world position modulo 24 m. Translating
    // the window reuses every overlapping cell without a copy or resampling.
    vec2 index=floor(gl_FragCoord.xy);
    float N=grid.z, dx=grid.w;
    vec2 low=grid.xy-N*.5;
    vec2 cell=low+mod(index-low,N);
    vec2 p=(cell+.5)*dx;
    vec2 offset=cell+.5-last.xy;
    if(last.z<0.0 || max(abs(offset.x),abs(offset.y))>=N*.5){
        nextState=vec4(0,0,0,bedAt(p));
        surfaceWave=vec4(0);
        return;
    }
    vec2 uv=(index+.5)/N;
    vec4 w=readState(uv);
    float h=w.x,v=w.y,froth=w.z,bed=w.w;
    if(bed<=0.0){
        nextState=vec4(0);
        surfaceWave=vec4(0);
        return;
    }
    vec2 x=vec2(1.0/N,0),y=x.yx;
    float l=heightAt(uv-x,1.0-offset.x,h),r=heightAt(uv+x,1.0+offset.x,h);
    float d=heightAt(uv-y,1.0-offset.y,h),u=heightAt(uv+y,1.0+offset.y,h);
    float dt=last.z;
    float waveSpeed2=9.81*(bed+.004);
    v+=dt*(waveSpeed2*(l+r+d+u-4.0*h)/(dx*dx)-1.1*v-.6*h);
    h+=dt*v;
    float roll=impulse(cell);
    if(roll<dt*.65){
        vec4 roof=land((p+vec2(352,80))/vec2(704,520));
        float lip=eavesAt(p);
        if(roof.y<roof.x+.4 || lip>.1)
            v+=(roll<dt*.325 ? -1.0:1.0)*(.0018+lip*.012)*min(1.0,bed*90.0);
    }
    for(int j=0;j<int(count.x);j++){
        vec4 a=touchFrom[j],b=touchTo[j];
        vec2 ab=b.xy-a.xy,ap=p-a.xy;
        vec2 to=ap-ab*clamp(dot(ap,ab)/max(dot(ab,ab),1e-8),0.0,1.0);
        float r2=dot(to,to)/(a.z*a.z);
        if(r2>9.0)continue;
        float amount=a.w*min(1.0,bed*90.0);
        if(b.w>1.5){
            // Displace a thin track and raise the water along both sides.
            float track=exp(-r2*r2*1.5);
            h=mix(h,-bed*.9,track*a.w);
            h+=amount*.006*exp(-(r2-2.2)*(r2-2.2));
            v*=1.0-.8*track;
        }else{
            h-=amount*.011*(1.0-r2)*exp(-r2);
        }
        froth=min(1.0,froth+b.z*exp(-r2*.7));
    }
    h=clamp(h,-bed,.05);
    froth*=exp(-dt*1.7);
    nextState=vec4(h,v,froth,bed);
    surfaceWave=vec4(vec2(r-l,u-d)*(.5/dx),h,froth);
}
@end
@program pond pond_vs pond_fs
