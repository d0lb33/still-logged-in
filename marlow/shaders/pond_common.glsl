@block pond_common
// Rain.metal's authored theatre ruts, folded across the city without a seam.
struct Puddles { vec2 a; vec2 b; float mix_; };
Puddles puddles(vec2 p) {
    vec2 region=(p+vec2(20,24))*vec2(1,-1)/44.0;
    vec2 off=max(abs(p-vec2(2,-8))-vec2(16,12),vec2(0));
    float away=smoothstep(0.0,22.0,off.x+off.y);
    region.y+=away*(.055*sin(p.x*.093+.8)+.040*sin(p.x*.231+p.y*.05)+.022*sin(p.x*.61+2.0));
    region.x+=away*.045*sin(p.y*.17+1.3);
    vec2 fold=abs(fract(region*.5)*2.0-1.0);
    Puddles o;
    o.a=vec2(1.0-fold.x,fold.y);
    o.b=1.0-abs(fract((region.yx*.37+.31)*.5)*2.0-1.0);
    o.mix_=mix(.45,.62,away);
    return o;
}
float poolLevel(float low,float grain,bool slab,bool setts,float slope) {
    return (slab?5.865:setts?6.6:7.55)-low*10.0-grain*(slab?1.6:setts?2.6:4.2)-slope*3.0;
}
float gutterAt(float e) {
    float g=smoothstep(-.52,-.06,e)*step(e,.03);
    return g*g*2.3;
}
float eavesAt(vec2 p) {
    if(abs(p.x)>=6.0 || p.y>=0.0 || p.y<=-5.0)return 0.0;
    vec2 c=max(vec2(abs(p.x)-3.80,-2.51-p.y),vec2(0));
    float off=length(c)-1.33+.05*sin(p.x*3.1)+.03*sin(p.x*7.7+1.0);
    return exp(-off*off*55.0);
}
@end
