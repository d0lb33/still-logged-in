// What he hears on the recording goes through him, and stays a while. Very little
// of it shows: the brow, the lips held shut, the eyes down and wet, and at the end
// of it a look at Jules. After Slice.touchedBy. Included in characters.cpp; w is
// the face as the line and the listening have made it.
inline void grieve(Sample& w,const Pose& p){
    const float g=p.grief;
    if(!(g>.01f))return;
    const bool look=!p.hears && p.since>.8f && p.since<5;
    const float down=p.hears?.42f:look?0:.18f;
    const float blink=std::max(0.f,1-std::abs(std::remainder(p.clock,5.3f)-.35f)/.35f);
    auto more=[&](int i,float v){w[i]=std::min(1.f,w[i]+v*g);};
    auto toward=[&](int i,float v,float k){w[i]+=(v-w[i])*k*g;};
    for(int i=0;i<2;i++){
        more(4+i,.42f);                     // browInnerUp
        more(2+i,.16f);                     // browDown
        more(41+i,p.saying?.08f:.34f);      // mouthPress
        more(35+i,.16f);                    // mouthFrown
        toward(49+i,0,.9f);                 // mouthSmile
        more(24+i,.14f);                    // eyeSquint
        more(16+i,down);                    // eyeLookDown
        toward(22+i,0,.8f);                 // eyeLookUp
        more(14+i,.10f+(p.hears?.8f*blink:0)); // eyeBlink
    }
    toward(63,look?1:0,p.hears || look?.9f:0);  // meet
    more(59,blink*.5f);                     // swallow
}
