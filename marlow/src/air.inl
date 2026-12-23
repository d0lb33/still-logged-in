// The street's own light, for people: what comes from six sides at two
// heights, on a grid of six metres over the whole city (air.bin of the pack).
struct Air {
    int nx=0,ny=0,ix=0,iy=0;
    std::vector<Vec> field;
    void load(){
        Reader f{readAsset("v-air.bin")};
        nx=f.get<int>();ny=f.get<int>();ix=f.get<int>();iy=f.get<int>();
        check(nx>=2 && ny>=2 && nx<=512 && ny<=512,"Invalid light field");
        const auto* b=f.take(size_t(nx)*ny*12*6);
        f.end();
        field.resize(size_t(nx)*ny*12);
        float* to=&field[0].x;
        for(size_t i=0;i<field.size()*3;i++){
            unsigned bits=b[i*2]+(b[i*2+1]<<8),e=bits>>10&31;
            to[i]=e==31 || bits>>15?0:std::ldexp(float((bits&1023)+(e?1024:0)),std::max(int(e),1)-25);
        }
    }
    // From the right, left, front, back, above and below, as the map has them.
    std::array<Vec,6> sample(Vec p,float ground){
        if(field.empty())load();
        float x=std::clamp(p.x/6-ix,0.f,float(nx-1)),y=std::clamp(p.y/6-iy,0.f,float(ny-1)),up=sat((p.z-ground-.7f)/1.9f);
        int a=std::min(int(x),nx-2),b=std::min(int(y),ny-2);
        x-=a;y-=b;
        std::array<Vec,6> out;
        const Vec* now=dark::air()?reinterpret_cast<const Vec*>(dark::air()):field.data(); // without the lamps that are out
        for(int k=0;k<6;k++){
            auto at=[&](int dx,int dy){
                const Vec* q=&now[size_t((b+dy)*nx+a+dx)*12+k];
                return q[0]*(1-up)+q[6]*up;
            };
            out[k]=(at(0,0)*(1-x)+at(1,0)*x)*(1-y)+(at(0,1)*(1-x)+at(1,1)*x)*y;
        }
        return out;
    }
} air;
