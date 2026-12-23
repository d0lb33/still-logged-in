@block cabin_windows
// Intersect the ray with the raked windshield, side or rear window.
// Return the crossing position and its transmission. The pillars,
// quarter lights, window sills and rounded corners all break up light.
// doors: how far the driver's and the passenger's stand open.
vec4 throughPane(vec3 p,vec3 dir,float blur,vec2 doors){
    float side=dir.x<0.?-1.:1.;
    vec3 a=vec3(p.x*side,p.yz),b=vec3(abs(dir.x),dir.yz);
    vec3 nf=vec3(0.,-.6972,.7169),ns=vec3(.936,0.,.352),nb=vec3(0.,.7695,.6386);
    float tf=dot(b,nf)>.001?dot(vec3(0.,-.475,1.1431)-a,nf)/dot(b,nf):1000.;
    float ts=dot(b,ns)>.001?dot(vec3(.72,.2,1.123)-a,ns)/dot(b,ns):1000.;
    float tb=dot(b,nb)>.001?dot(vec3(0.,1.3647,1.1502)-a,nb)/dot(b,nb):1000.;
    float t=min(tf,min(ts,tb));
    if(t>50.)return vec4(p,0.);
    vec3 h=a+b*max(0.,t);
    float edge;
    if(t==ts || t<0.){ // what lies outside a pane, the foot of the windscreen, looks out of none: Cabin.h
        float y=h.y,z=h.z;
        float nearEdge=min(min(y-mix(-.475,-.165,sat((z-.945)/.36)),.228-y),min(z-.942,1.306-z));
        float farEdge=min(min(y-.315,mix(1.015,.86,sat((z-.95)/.36))-y),min(z-.95,1.306-z));
        if((side>0.?doors.x:doors.y)>.25)nearEdge=max(nearEdge,min(min(y+.55,.26-y),min(z-.34,1.33-z)));
        edge=max(nearEdge,min(farEdge,abs(y-.8)-.012));
    }else{
        bool front=tf<tb;
        float foot=front?.944:.968;
        float hw=mix(front?.715:.690,front?.590:.600,sat((h.z-foot)/(1.336-foot)));
        vec2 q=vec2(h.x-hw,abs(h.z-(1.336+foot)*.5)-(1.336-foot)*.5)+.05;
        edge=.05-length(max(q,vec2(0.)))-min(0.,max(q.x,q.y));
    }
    return vec4(h.x*side,h.yz,smoothstep(-blur,blur,edge));
}
vec4 throughPane(vec3 p,vec3 dir,float blur,float door){return throughPane(p,dir,blur,vec2(door,0.));}
@end
