// Included in episode.cpp to share the host's private save directory. Settings
// are deliberately independent of story checkpoints and Start over.
}
}
#if defined(__APPLE__) && TARGET_OS_IOS
extern "C" bool UIAccessibilityIsReduceMotionEnabled(void);
#endif
namespace prefs {
#ifdef __EMSCRIPTEN__
EM_JS(int, lessMotion,(),{return matchMedia('(prefers-reduced-motion: reduce)').matches?1:0;});
#endif
bool calm(){
#if defined(__APPLE__) && TARGET_OS_IOS
    return UIAccessibilityIsReduceMotionEnabled();
#elif defined(__EMSCRIPTEN__)
    return lessMotion()!=0;
#else
    return std::getenv("MARLOW_CALM")!=nullptr;
#endif
}
}
namespace episode {
namespace {
namespace settings {
std::string report;
bool dirty=false;
float debounce=0;
#if defined(__EMSCRIPTEN__)
EM_JS(void, loadOptions,(char* text),{
    try {stringToUTF8(localStorage.getItem('marlow.controls.1')||'',text,1024);}catch(e){}
});
EM_JS(void, storeOptions,(const char* text),{
    try {localStorage.setItem('marlow.controls.1',UTF8ToString(text));}catch(e){}
});
EM_JS(void, download,(const char* text),{
    const blob=new Blob([UTF8ToString(text)],{type:'text/csv'});
    const a=document.createElement('a');
    a.href=URL.createObjectURL(blob);a.download='Marlow-frames.csv';a.click();
    setTimeout(()=>URL.revokeObjectURL(a.href),1000);
});
#endif
#if defined(__EMSCRIPTEN__)
// How much detail the page was asked for: 2 everything, 1 as on an iPhone, 0 the least.
EM_JS(int, pageDetail,(),{return globalThis.MarlowDetail??2;});
// The iPhone's rules (governor.hpp) with what a page can know: how long pictures take, not what they cost.
void pace(float ms){
    auto& g=performance::governor;
    const int detail=pageDetail();
    int picture=int(prefs::get(PrefPicture));
    if(!detail && !picture)picture=2;
    const bool changed=picture!=g.mode;
    const float frame=1000.f/g.effort().fps;
    // Late pictures count as too dear, punctual ones as with a little to spare.
    g.review(picture,0,false,ms<=0?0:ms>frame*1.22f?frame:frame*.4f);
    if(changed && !picture && detail==2)g.tier=0;
    street::setUltra(g.tier<3);
}
#endif
void quality(){
#if defined(__APPLE__) && TARGET_OS_IOS
    MarlowReviewQuality();
#elif defined(__EMSCRIPTEN__)
    pace(0);
#else
    street::setUltra(prefs::get(PrefPicture)<2);
#endif
}
void load(){
#if defined(__APPLE__) && TARGET_OS_IOS
    prefs::tilt=MarlowTiltAvailable();
    prefs::hot=MarlowHot();
#else
#ifdef __EMSCRIPTEN__
    char data[1024]{};loadOptions(data);
    std::istringstream input(data);
#else
    std::ifstream input(path().parent_path()/"controls-1.txt");
#endif
#endif
    for(int i=0;i<PrefCount;i++){
        auto k=MarlowOption(i);
        float v=prefs::defaults[i];
#if defined(__APPLE__) && TARGET_OS_IOS
        v=MarlowReadOption(k,v);
#else
        if(!(input>>v))v=prefs::defaults[i];
#endif
        prefs::values[i]=prefs::normalized(k,v);
    }
    prefs::audible=prefs::on(PrefSound);
    quality();
}
void flush(){
    if(!dirty)return;
#if !(defined(__APPLE__) && TARGET_OS_IOS)
    std::ostringstream out;
    for(float v:prefs::values)out<<v<<' ';
#ifdef __EMSCRIPTEN__
    storeOptions(out.str().c_str());
#else
    std::error_code ec;
    auto root=path().parent_path();
    if(root.empty())return;
    fs::create_directories(root,ec);
    auto dest=root/"controls-1.txt",temp=root/"controls-1.tmp";
    std::ofstream f(temp);
    f<<out.str();f.close();
    if(!f)return;
    fs::rename(temp,dest,ec);
    if(ec)return;
#endif
#endif
    dirty=false;
}
void set(MarlowOption key,float value){
    value=prefs::normalized(key,value);
    if(value==prefs::get(key))return;
    prefs::values[key]=value;
    if(key==PrefSound)prefs::audible=value>.5f;
    if(key==PrefPicture)quality();
#if defined(__APPLE__) && TARGET_OS_IOS
    MarlowWriteOption(key,value);
#else
    dirty=true;debounce=.25f;
#endif
}
#if !(defined(__APPLE__) && TARGET_OS_IOS)
std::deque<std::string> samples;
#endif
void measure(float dt,int width){
    if(dirty && (debounce-=dt)<=0)flush();
    static float elapsed=0;
    static int count=0;
    static double total=0;
    if(dt<=0 || dt>2)return;
    elapsed+=dt;count++;total+=dt;
    if(elapsed<.5f)return;
#if defined(__APPLE__) && TARGET_OS_IOS
    if(auto text=MarlowFrameText())ui.metrics=text;
    prefs::hot=MarlowHot();
#else
    float hz=count/elapsed,ms=1000/hz;
    int scale=int(std::round(100.f*street::renderWidth()/std::max(1,width)));
    char text[160];
    std::snprintf(text,sizeof text,"%.0f fps    %.1f ms    %d%%    %s",hz,ms,scale,street::isUltra()?"Sharpest":"Balanced");
    ui.metrics=text;
    std::snprintf(text,sizeof text,"%.2f,%.1f,%.2f,%d,%s,%d\n",total,hz,ms,scale,street::isUltra()?"sharp":"balanced",int(ui.paused));
    samples.emplace_back(text);
    if(samples.size()>3600)samples.pop_front();
#endif
#if defined(__EMSCRIPTEN__)
    // Not while something loads or the page has just come back.
    static int settling=8;
    if(ms>400)settling=4;
    if(settling)settling--;
    else if(!ui.paused)pace(ms);
#endif
    elapsed=0;count=0;
}
void share(){
#if defined(__APPLE__) && TARGET_OS_IOS
    MarlowShareLog();
#else
    std::string log="seconds,fps,frame_ms,render_percent,picture,paused\n";
    for(auto& row:samples)log+=row;
#ifdef __EMSCRIPTEN__
    download(log.c_str());ui.notice="Downloaded Marlow-frames.csv";
#else
    auto root=path().parent_path();
#ifdef __ANDROID__
    auto a=static_cast<const ANativeActivity*>(sapp_android_get_native_activity());
    if(a && a->externalDataPath)root=a->externalDataPath;
#endif
    std::error_code ec;
    fs::create_directories(root,ec);
    auto file=root/"Marlow-frames.csv";
    std::ofstream out(file);out<<log;out.close();
    ui.notice=out?"Saved Marlow-frames.csv in the app’s data folder.":"Could not save the frame log.";
    if(out)std::printf("Saved frame log %s\n",file.string().c_str());
#endif
#endif
}
}
