// After the title: the end of the part, said quietly, and what one may do now.
// Included in story_ui.cpp (Slice/Closing.swift).
void closing(const Story& s,float dt){
    static float shown=0;
    shown=std::clamp(shown+dt*(s.closing?.83f:-.83f),0.f,1.f);
    if(shown<=0)return;
    const float k=shown*shown*(3-2*shown);
    const float w=min(520.f,W-left-right-60),from=left+(W-left-right-w)/2,y=H-bottom-24-52,each=(w-14)/2;
    text((left+W-right)/2,(top+24+y)/2,"End of part one",34,alpha(cream,k),serif);
    auto key=[&](Rect b,const char* label,Input in,bool full){
        const float push=pressure(b),size=min(17.f,(b.w-16)*17/max(1.f,width(label,17,full?bold:medium)));
        if(full)quad(b,alpha(cream,k*(1-.3f*push)),14);
        else{quad(b,alpha(cream,k*.35f),14);quad({b.x+1,b.y+1,b.w-2,b.h-2},0x000000ff,13);}
        text(b.x+b.w/2,b.y+b.h/2,label,size,full?alpha(0x070609ff,k):alpha(cream,k*(1-.4f*push)),full?bold:medium);
        if(s.closing && shown>.4f)target(b,in);
    };
    key({from,y,each,52},"Drive around the city",Action::goOn,true);
    key({from+each+14,y,each,52},"Back to the title",Cmd::home,false);
}
