@vs story_vertex
layout(location=0) in vec2 pos;
layout(location=1) in vec2 uv;
layout(location=2) in vec4 bounds;
layout(location=3) in vec2 shape;
layout(location=4) in vec4 tint;
out vec2 coord;
out vec4 box;
out vec2 style;
out vec4 ink;
out vec2 spot;
void main() {
    gl_Position=vec4(pos,0,1);
    spot=pos;
    coord=uv; box=bounds; style=shape; ink=tint;
}
@end
@fs story_fragment
layout(binding=0) uniform texture2D letters;
layout(binding=1) uniform texture2D album;
layout(binding=0) uniform sampler smoothInk;
// Only what lies in here is seen: a list between its edges, an app in its card.
// Middle and half size, from the middle of the page, y up.
layout(binding=0) uniform page_cut {
    vec4 between;
    vec4 card;
    vec4 cutHow; // half the page, how round the card is, whether there is any of this
};
in vec2 coord;
in vec4 box;
in vec2 style;
in vec4 ink;
in vec2 spot;
out vec4 color;
float edge(vec2 p,vec4 b,float r) {
    vec2 q=abs(p-b.xy)-b.zw+r;
    return length(max(q,0.))+min(max(q.x,q.y),0.)-r;
}
void main() {
    color=ink;
    float dots=max(length(dFdx(coord)),length(dFdy(coord)))*2048.;
    if(style.y<.5) {
        if(style.x>0.)color.a*=texture(sampler2D(letters,smoothInk),coord,style.x).r; // the dark round it
        else{
            // Drawn larger than it is kept, a letter keeps its sharp edge.
            float a=texture(sampler2D(letters,smoothInk),coord).r;
            color.a*=clamp((a-.5)*clamp(.8/max(dots,.01),1.,4.)+.5,0.,1.);
        }
    } else if(style.y>4.5) {
        // A little dusk behind letters: a box without an edge.
        vec2 q=abs(box.xy)-(box.zw-14.)+style.x;
        float d=length(max(q,0.))+min(max(q.x,q.y),0.)-style.x;
        color.a*=1.-smoothstep(-14.,14.,d);
    } else {
        if(style.y>1.5 && style.y<2.5) color*=texture(sampler2D(album,smoothInk),coord);
        vec2 q=abs(box.xy)-box.zw+style.x;
        float d=length(max(q,0.))+min(max(q.x,q.y),0.)-style.x;
        float px=max(fwidth(d),.001);
        if(style.y>3.5){ // a ring, as wide as it says
            float w=coord.x>0.?coord.x:1.4;
            color.a*=smoothstep(-w-px*.5,-w+px*.5,d);
        }
        else if(style.y>2.5){
            // One physical pixel of edge light, strongest on the upper rim.
            float top=clamp(.5-.5*box.y/box.w,0.,1.);
            float rim=smoothstep(-max(1.2*px,1.),-.16*px,d);
            color.rgb=mix(color.rgb,vec3(1.),rim*(.09+.25*top));
            color.a+=rim*.1*(1.-color.a);
        }
        color.a*=clamp(.5-d/px,0.,1.);
    }
    vec2 p=spot*cutHow.xy;
    float inside=max(edge(p,between,0.),edge(p,card,cutHow.z)),one=max(length(vec2(dFdx(p.x),dFdy(p.x))),.001);
    color.a*=mix(1.,clamp(.5-inside/one,0.,1.),cutHow.w);
}
@end
@program story_ui story_vertex story_fragment
