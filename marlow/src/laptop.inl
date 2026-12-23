// The laptop on the sound desk in the lobby. It is locked, and its clock is the
// story's: the one on the phones. The hour is laid over the rest of its screen here
// whenever it moves on. After Slice/Laptop.swift; the parts are cooked by
// tools/cook_laptop.swift. Included in rooms.cpp.
struct Laptop {
    Map map;
    Bytes data,base,shown;
    size_t hours=0;                 // where the sixty minutes begin
    U material=0,w=0,h=0,x=0,y=0,tw=0,th=0;
    int minute=-1;
    bool tried=false;

    // The ground and everything on it but the hour.
    bool open(){
        tried=true;
        data=readAsset("laptop.dat");
        Reader r{std::move(data)};
        char magic[4];U size;
        if(!r.read(magic) || std::memcmp(magic,"MLP1",4) || !r.read(material) || !r.read(w) || !r.read(h) ||
           !w || !h || w>2048 || h>2048 || !r.read(size))return false;
        const auto* p=r.take(size);
        if(!p || !r.read(x) || !r.read(y) || !r.read(tw) || !r.read(th) || x+tw>w || y+th>h)return false;
        base.resize(size_t(w)*h*4);
        size_t n=0;
        for(U i=0;i+6<=size;i+=6)for(U k=p[i]+256u*p[i+1];k-- && n<size_t(w)*h;n++){
            const float px=float(n%w)+.5f,py=float(n/w)+.5f;
            float c[3]={.050f,.078f,.145f};
            for(auto& g:{std::array<float,3>{240,330,720},std::array<float,3>{1450,620,700}}){
                const float a=std::max(0.f,1-std::hypot(px-g[0],py-g[1])/g[2]);
                constexpr float lit[3]={.13f,.23f,.40f};
                for(int j=0;j<3;j++)c[j]+=(lit[j]-c[j])*a;
            }
            const float under=1-p[i+5]/255.f;
            for(int j=0;j<3;j++)base[n*4+j]=(unsigned char)std::min(255.f,c[j]*255*under+p[i+2+j]+.5f);
            base[n*4+3]=255;
        }
        hours=r.pos;data=std::move(r.data);
        return n==size_t(w)*h;
    }
    void close(){
        if(map.view.id)sg_destroy_view(map.view);
        if(map.image.id)sg_destroy_image(map.image);
        *this={};
    }
    void shows(int now){
        now=((now%60)+60)%60;
        if(now==minute || (tried && base.empty()))return;
        if(!tried && !open()){data={};base={};return;}
        Reader r{std::move(data)};
        r.pos=hours;
        const unsigned char* p=nullptr;
        U size=0;
        for(int i=0;i<=now;i++)if(!r.read(size) || !(p=r.take(size))){base={};return;}
        shown.resize(size_t(w)*h*4*4/3+64);
        std::copy(base.begin(),base.end(),shown.begin());
        size_t n=0;
        for(U i=0;i+3<=size;i+=3)for(U k=p[i]+256u*p[i+1];k-- && n<size_t(tw)*th;n++)if(p[i+2]){
            auto* q=&shown[((y+n/tw)*w+x+n%tw)*4];
            constexpr float ink[3]={.91f*255,.95f*255,255};
            for(int j=0;j<3;j++)q[j]=(unsigned char)(q[j]+(ink[j]-q[j])*p[i+2]/255.f+.5f);
        }
        data=std::move(r.data);
        // Every next picture from the one before, in light rather than in numbers.
        size_t from=0,to=size_t(w)*h*4;
        int levels=1;
        for(U a=w,b=h;a>1 || b>1;levels++){
            const U c=std::max(1u,a/2),d=std::max(1u,b/2);
            if(shown.size()<to+size_t(c)*d*4)shown.resize(to+size_t(c)*d*4);
            for(U v=0;v<d;v++)for(U u=0;u<c;u++){
                const size_t i=from+(size_t(v*2)*a+u*2)*4,right=a>1?4:0,down=b>1?size_t(a)*4:0;
                for(int j=0;j<4;j++){
                    const float s[4]={float(shown[i+j]),float(shown[i+right+j]),float(shown[i+down+j]),float(shown[i+down+right+j])};
                    shown[to+(size_t(v)*c+u)*4+j]=(unsigned char)(std::sqrt((s[0]*s[0]+s[1]*s[1]+s[2]*s[2]+s[3]*s[3])/4)+.5f);
                }
            }
            from=to;to+=size_t(c)*d*4;a=c;b=d;
        }
        if(map.view.id)sg_destroy_view(map.view);
        if(map.image.id)sg_destroy_image(map.image);
        sg_image_desc d{};
        d.width=int(w);d.height=int(h);d.num_mipmaps=levels;d.pixel_format=SG_PIXELFORMAT_SRGB8A8;
        d.data={shown.data(),to};
        map.image=sg_make_image(d);
        sg_view_desc view{};view.texture.image=map.image;
        map.view=sg_make_view(view);
        minute=now;shown={};
    }
} laptop_;
