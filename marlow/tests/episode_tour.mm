// Run the same UI, story, movement, route, room and renderer code as the app.
// Including the controller here lets the test observe its view without a
// second script or a production shortcut for setting chapter or puzzle flags.
#define crash carbonCrash   // Script.h has one of its own
#import <Metal/Metal.h>
#import <AppKit/AppKit.h>
#undef crash
#define SOKOL_LOG_IMPL
#define SOKOL_GFX_IMPL
#include "sokol_log.h"
#include "sokol_gfx.h"
#undef SOKOL_GFX_IMPL
#include "episode.cpp"
#include "hud.hpp"
#include "sokol_audio.h"
#include <map>
#include <random>
#include <stdexcept>

namespace {
using storyui::Cmd;
using storyui::Input;
using story::Action;
using story::Beat;
using story::Screen;
using story::Sam;
using story::Statement;
using story::Exhibit;
using episode::script;
constexpr float dt = 1.f / 60, pi = 3.14159265f;
constexpr MapPoint hill{story::hillX, story::hillY};
constexpr int width = 1170, height = 540;
Drive game;
Roads roads;
int frames = 0;
bool early = false;
bool reload = false;

void check(bool ok, const char* label) {
    if (ok) return;
    const auto& p = game.camera;
    std::fprintf(stderr, "Failed %s, t=%.2f beat=%d screen=%d eye=(%.2f,%.2f,%.2f) "
                 "floor=%.2f offer=%s voice=%s hint=%s\n", label, script.now,
                 int(script.s.beat), int(script.screen), p.x, p.y, p.z, rooms::height(),
                 rooms::prompt(), script.voice.c_str(), script.hint.c_str());
    std::exit(1);
}

void run(Input input) { episode::perform(input, game, roads); }
void key(int code) { check(episode::key(code, game, roads), "key not consumed"); }
void tap(float x, float y) {
    check(storyui::hit(x,y), "missing hit target");
    check(episode::contact(1,0,x,y,game,roads), "touch down");
    check(episode::contact(1,2,x,y,game,roads), "touch up");
}

// MARLOW_TOUR_DRAWN=1: the controls as Android and the web have them, drawn in the picture.
// MARLOW_TOUR_HANDS=1: no further than the stair door, before any call, for the picture of the hand on it.
// MARLOW_TOUR_CRASHES=1: every twenty seconds somebody is in the way, whatever is being said or asked just then.
// Nothing of the scene may be lost by it. The same crashes as StoryTour.swift -crashes.
struct Wild {
    bool on=false;
    float next=6,since=0;
    int count=0,bent=0,stuck=0,remarks=0,asked=0,open=0;
} wild;
namespace talk {
using story::Recording;using story::Mark;
struct Word { double at,to; std::string text; };
struct Gap { std::string after; double seconds; };
struct Spoken { std::string who; double seconds,spoken; std::vector<Word> words; std::vector<float> mouth; std::vector<Gap> gaps; std::string where; };
#include "story_data.hpp"
}
const talk::Spoken* line(const std::string& id){auto l=talk::voices.find(id);return l==talk::voices.end()?nullptr:&l->second;}
saudio_desc speaker{};      // the output device is only an array

// Every line's beginning and end, as DriveTour.swift watches them. It fails on: two voices at once, a line broken
// off and not taken up again, something said by the way inside a talk, a line where it cannot be said, words or
// lips that are not those of the voice, answers that go or stay when they should not, a head without a body.
struct Watch {
    std::string open,piece,hint,mark;
    bool talking=false,had=false,chose=false;
    int began=0,cuts=0,dropped=0,taken=0,remarks=0,cries=0,wrongWords=0,twice=0,nobody=0,stray=0;
    double worst=0,quiet=0;
    std::map<std::string,int> ended;
    Companion::State state=Companion::State::away;
    std::vector<Companion::State> went;
    int bad=0;
    void fail(const std::string& what){
        ++bad;
        std::printf("%6.1f  FAIL %s (voice %s, talk %s)\n",frames*dt,what.c_str(),script.voice.c_str(),talking?"open":"closed");
    }
    static bool cabin(const std::string& id){
        const auto* l=line(id);
        return l && !l->where.compare(0,3,"car");
    }
    static bool here(){return game.seated() && game.samSits();}
    static float hillGap(){return std::hypot(game.car.x+86,game.car.y-371);}
    void hear(const story::Heard& h){
        using H=story::Heard;using story::Part;
        const float v=std::abs(game.car.speed);
        static constexpr const char* what[]={"began","ended","cut","dropped"};
        if(h.what<H::opened)std::printf("%6.1f  %s %s %.1f (%.0f m/s, %.0f m to go)%s\n",frames*dt,what[h.what],h.id.c_str(),h.at,v,hillGap(),
            h.part==Part::remark?" by the way":h.part==Part::cry?" cried":"");
        switch(h.what){
        case H::opened:talking=true;break;
        case H::closed:
            talking=false;
            if(!piece.empty()){fail(piece+" was broken off and never taken up again");piece.clear();}
            break;
        case H::began:
            ++began;
            if(!open.empty())fail(h.id+" over "+open);
            open=h.id;worst=std::max(worst,frames*double(dt)-quiet);
            remarks+=h.part==Part::remark;cries+=h.part==Part::cry;
            if(h.part==Part::remark && talking)fail(h.id+" by the way, inside a talk");
            if(h.part==Part::none && talking)fail(h.id+" inside a talk it has no part in");
            if(h.part==Part::talk){
                if(!piece.empty()){
                    if(piece!=h.id)fail(piece+" was broken off, and then came "+h.id);
                    else ++taken;
                    piece.clear();
                }else if(h.at>0)fail(h.id+" begins in its middle");
            }
            if(cabin(h.id) && h.id!="j.find7" && h.id!="j.three" && !here())fail(h.id+" with nobody to hear it in the car");
            if(h.id=="s.stop" && v>.6f)fail("s.stop while driving");
            if(h.id=="s.gentle" && v<2)fail("s.gentle while standing");
            if((h.id=="s.lookout" || h.id=="s.anyway") && hillGap()<90)fail(h.id+" at the lookout");
            if((h.id=="s.parked" || h.id=="s.walk" || h.id=="j.walk" || h.id=="s.walk2") && hillGap()>60)fail(h.id+" away from the hill");
            if((h.id=="j.early" || h.id=="s.early2") && hillGap()>60 && v>14)fail(h.id+" at speed");
            break;
        case H::ended:
            if(open!=h.id)fail(h.id+" ends, but "+open+" was speaking");
            open.clear();++ended[h.id];quiet=frames*dt;
            if(auto* l=line(h.id);l && h.at<l->spoken-.36)fail(h.id+" was called done early");
            break;
        case H::cut:open.clear();quiet=frames*dt;++cuts;if(h.part==Part::talk)piece=h.id;break;
        case H::dropped:open.clear();quiet=frames*dt;++dropped;if(h.part==Part::talk)fail(h.id+" was given up");break;
        }
    }
    void after(){
        if(hint!=script.hint){hint=script.hint;if(!hint.empty())std::printf("%6.1f    > %s\n",frames*dt,hint.c_str());}
        if(!episode::storyMode() || episode::paused())return;
        const auto now=game.sam().state();
        if(now!=state){state=now;went.push_back(now);std::printf("%6.1f    ~ Sam: %s\n",frames*dt,Companion::name(now));}
        const bool aboard=script.sam==Sam::passenger,walks=body::sam.there,sits=game.samSits();
        if(walks && sits && ++twice==2)fail("he is there twice");
        nobody=aboard && !walks && !sits?nobody+1:0;
        if(nobody==4)fail("he should be there and is not");
        if(aboard && cabin(script.voice) && talking && !here()){if(++stray==27)fail(script.voice+" goes on with nobody in the car");}
        else stray=0;
        if(script.choices && !game.driving)fail("answers with nobody at the wheel");
        if(had && !script.choices && !chose && here() && !script.showing)fail("the answers went away by themselves");
        had=script.choices;if(!script.choices)chose=false;
        if(!script.voice.empty() && !script.subtitle.text.empty() && script.voice!="vm"){
            bool right=false;
            if(auto* l=line(script.voice);l && script.subtitle.who==l->who)
                for(auto& w:l->words)right|=script.subtitle.text==w.text;
            wrongWords=right?0:wrongWords+1;
            if(wrongWords==3)fail("the words on the screen are not the voice's: "+script.subtitle.text);
        }
        if(aboard && script.voice.compare(0,2,"s.")==0 && (script.lips.id!=script.voice || script.lips.cut>=0))fail("his lips say "+script.lips.id);
    }
    void done(const char* where){
        std::printf("%s: %d lines, %d broken off, %d taken up again, %d dropped, %d by the way, %d cries, longest silence %.1f s\n",
                    where,began,cuts,taken,dropped,remarks,cries,worst);
        check(!bad,"the talk");
    }
} watch;
void listen(){script.heard=[](const story::Heard& h){watch.hear(h);};}

void tick(Controls controls = {}) {
    if (!episode::paused()) {
        ++frames;
        if (wild.on) {
            wild.since+=dt;
        }
        if(game.driving)game.pad.sample(dt,game.veil,false);     // as main.cpp has it, with no finger on it
        roads.update(game, dt, frames * dt);
        episode::tick(game, roads, dt, controls);
        roads.after(game);
        roads.dark=0;                                    // the app fades its picture back in from it
        vehicles::cockpit(controls.handbrake, 0);
        ambience::pedals(controls.throttle,controls.brake);
        ambience::doors(rooms::frontOpening());
        ambience::update(dt,game,false,&roads,-1,rooms::inside());
        watch.after();
    }
    float out[1600]{};
    speaker.stream_cb(out,800,2);
    check(!episode::ui.failed, "checkpoint write");
}

void wait(float seconds) {
    for (int i=0; i<int(std::round(seconds*60)); ++i) tick();
}

void settle(float seconds);
template<class F> void until(const char* condition, F ready, int seconds=75) {
    for (int i=0; i<seconds*60 && !ready(); ++i) tick();
    check(ready(), condition);
}

void overlay() {
    auto state = MarlowGetState();
    hud::draw(game, roads, state, frames*dt);
    // Each captured frame represents a settled UI, after the entrance tween.
    episode::draw(state, width, height, 1.5f);
}

void picture(const char* name);
// A picture as a player would see it: with the frames that led up to it.
void capture(const char* name) { if(!episode::paused() && !script.black)settle(.8f); picture(name); }
void picture(const char* name) {
    @autoreleasepool {
        sg_image_desc d{};
        d.width=width; d.height=height; d.usage.color_attachment=true; d.pixel_format=SG_PIXELFORMAT_RGBA8;
        auto image=sg_make_image(d);
        sg_view_desc view{};
        view.color_attachment.image=image;
        sg_pass pass{};
        pass.attachments.colors[0]=sg_make_view(view);
        hud::size(width,height,sapp_dpi_scale());
        street::draw(game,roads,width,height,frames*dt,pass,true,overlay,episode::paused());
        sg_commit();
        auto info=sg_mtl_query_image_info(image);
        id<MTLTexture> texture=(__bridge id<MTLTexture>)info.tex[info.active_slot];
        id<MTLCommandQueue> queue=(__bridge id<MTLCommandQueue>)sg_mtl_command_queue();
        auto cmd=[queue commandBuffer];
        constexpr int stride=(width*4+255)&~255;
        auto data=[queue.device newBufferWithLength:stride*height options:MTLResourceStorageModeShared];
        auto blit=[cmd blitCommandEncoder];
        [blit copyFromTexture:texture sourceSlice:0 sourceLevel:0 sourceOrigin:MTLOriginMake(0,0,0)
            sourceSize:MTLSizeMake(width,height,1) toBuffer:data destinationOffset:0
            destinationBytesPerRow:stride destinationBytesPerImage:stride*height];
        [blit endEncoding]; [cmd commit]; [cmd waitUntilCompleted];
        if (cmd.error) throw std::runtime_error(cmd.error.localizedDescription.UTF8String);
        auto pixels=static_cast<unsigned char*>(data.contents);
        int lo=255, hi=0;
        for (int y=0; y<height; ++y) for (int x=0; x<width; ++x) {
            int r = pixels[y*stride+4*x];
            lo=std::min(lo,r); hi=std::max(hi,r);
        }
        check(hi-lo>24,"blank capture");
        auto bitmap=[[NSBitmapImageRep alloc] initWithBitmapDataPlanes:&pixels pixelsWide:width pixelsHigh:height
            bitsPerSample:8 samplesPerPixel:4 hasAlpha:YES isPlanar:NO colorSpaceName:NSDeviceRGBColorSpace
            bytesPerRow:stride bitsPerPixel:32];
        auto png=[bitmap representationUsingType:NSBitmapImageFileTypePNG properties:@{}];
        check([png writeToFile:[NSString stringWithFormat:@"tour-story/%s.png",name] atomically:YES], "png");
        sg_destroy_view(pass.attachments.colors[0]); sg_destroy_image(image);
        std::printf("%6.1fs  %-20s  (%.2f, %.2f, %.2f) %s\n", frames*dt, name, game.camera.x,
                    game.camera.y, game.camera.z, script.subtitle.text.c_str());
    }
}

// Hands, phone and page only move when the picture is drawn. Draw some without keeping them.
void settle(float seconds) {
    static sg_image image{};
    static sg_view target{};
    if (!image.id) {
        sg_image_desc d{};
        d.width=width; d.height=height; d.usage.color_attachment=true; d.pixel_format=SG_PIXELFORMAT_RGBA8;
        image=sg_make_image(d);
        sg_view_desc view{};
        view.color_attachment.image=image;
        target=sg_make_view(view);
    }
    for (int i=0; i<int(std::round(seconds*20)); ++i) @autoreleasepool {
        for (int k=0;k<3;k++) tick();
        sg_pass pass{};
        pass.attachments.colors[0]=target;
        hud::size(width,height,sapp_dpi_scale());
        street::draw(game,roads,width,height,frames*dt,pass,true,[]{
            auto state=MarlowGetState();
            hud::draw(game,roads,state,frames*dt);
            episode::draw(state,width,height,.05f);
        },episode::paused());
        sg_commit();
    }
}
// A thumb on whatever does this, on the glass or beside it.
void press(Input in, const char* label) {
    settle(.2f);
    float at[2];
    if (!storyui::find(in,at)) capture("missing");
    check(storyui::find(in,at), label);
    tap(at[0],at[1]);
}

// The same for a thing on the glass, by its name there.
void press(const char* id) {
    settle(.2f);
    float at[2];
    if (!storyui::find(id,at)) capture("missing");
    check(storyui::find(id,at), id);
    tap(at[0],at[1]);
}

float gap(MapPoint a, MapPoint b) { return std::hypot(a.x-b.x,a.y-b.y); }

void look(float yaw, float pitch=0) {
    game.look(400*std::remainder(yaw-game.camera.yaw,2*pi),400*(game.camera.pitch-pitch));
    wait(.6f);
}

void walk(float x, float y) {
    check(!episode::modal() && !game.driving, "walk permitted");
    for (int i=0; i<25*60; ++i) {
        const auto& w = game.camera;
        const float distance=std::hypot(x-w.x,y-w.y);
        if (distance<(rooms::active()?.03f:.14f)) { wait(.6f); return; }
        float turn=std::remainder(std::atan2(x-w.x,y-w.y)-w.yaw,2*pi);
        game.look(400*std::clamp(turn,-.09f,.09f),0);
        Controls controls{};
        if (std::abs(turn)<.22f) controls.forward=std::min(1.f,3*distance);
        tick(controls);
    }
    std::fprintf(stderr,"Target (%.2f,%.2f)\n",x,y);
    check(false,"walk blocked");
}

void use(rooms::Event expected) {
    check(rooms::focus()==expected, "unexpected room focus");
    auto hud = episode::dialogue();
    check(hud.prompt && *hud.prompt,"missing native interaction");
    const bool door=expected==rooms::Event::doorStuck || expected==rooms::Event::frontLift || expected==rooms::Event::stairOpen || expected==rooms::Event::boothOpen;
    if(door)settle(1.f/20);          // whether the hand is free is found out while drawing
    const bool free=body::handFree;
    if (door) std::printf("%6.1f    asked at %.3f %.3f %.3f yaw %.3f pitch %.3f\n",frames*dt,game.camera.x,game.camera.y,rooms::height(),game.camera.yaw,game.camera.pitch);
    episode::choose(MarlowInteract,game,roads);
    // Jules's hand is on the door first, if it has nothing else to do.
    static std::set<int> seen;
    bool hand=false;
    for (int i=0;i<84;i++) {
        tick();
        const auto& d=body::door;
        if (d.clip==body::DoorWork::none) continue;
        const float held=d.clip==body::DoorWork::push?40:74;
        if (!hand && d.frame>=held && seen.insert(int(expected)).second) {
            settle(1.f/60);
            picture(("hand-"+std::to_string(int(expected))).c_str());
            std::printf("%6.1f    held from %.3f %.3f yaw %.3f pitch %.3f, line %d torch %d\n",frames*dt,game.camera.x,game.camera.y,game.camera.yaw,game.camera.pitch,int(script.line),script.torch);
        }
        hand|=d.frame>=held;
    }
    if (door) std::printf("%6.1f    door %d, %s\n",frames*dt,int(expected),hand?"by hand":free?"NO HAND":"the hands are full");
    check(!door || hand==free,"a hand on the door");
}

void continueFromDisk(Beat expected) {
    if (episode::modal()) key(SAPP_KEYCODE_ESCAPE);
    episode::choose(MarlowPause,game,roads);
    check(episode::paused(), "pause");
    if (expected==Beat::lookout) capture("20-pause");
    const auto saved=episode::read();
    check(saved==script.serialize(), "checkpoint bytes");
    run(Cmd::home);
    check(!episode::storyMode(), "returned to title");
    // Release and re-load the actual controller to force a filesystem read.
    episode::release();
    episode::load(SG_PIXELFORMAT_RGBA8,true,false);
    characters::setPortrait(storyui::portrait());
    check(episode::ui.saved, "Continue available after reload");
    run(Cmd::play);
    watch.open.clear();watch.piece.clear();watch.talking=watch.had=false;    // put away in the middle of it
    listen();
    check(script.s.beat==expected && episode::storyMode() && script.serialize()==saved, "Continue");
    std::printf("Resumed beat %d from disk.\n",int(expected));
    tick();
}

void opening() {
    // Let the title frame adapt to the drawable, as on a real rotation.
    episode::aspect=float(width)/height;tick();
    capture("00-home");
    if(reload){
        tap(.108f,.86f);
        check(episode::ui.settings,"open settings from the title");
        capture("00-settings");
        auto original=prefs::get(PrefInvert);
        tap(.46f,.50f);
        check(original!=prefs::get(PrefInvert),"toggle vertical look");
        tap(.46f,.50f);
        check(original==prefs::get(PrefInvert),"restore vertical look");
        auto prior=prefs::get(PrefLook);
        tap(.65f,.40f);
        check(prefs::get(PrefLook)>1.4f,"look slider");
        run(Cmd::back);
        check(!episode::ui.settings,"settings back");
        float changed=prefs::get(PrefLook);
        prefs::values[PrefLook]=prior;
        episode::settings::load();
        check(std::abs(prefs::get(PrefLook)-changed)<.001f,"persistent controls");
        episode::settings::set(PrefLook,prior);
        run(Cmd::settings);
        storyui::scroll(-90);capture("00-settings-end");
        tap(.47f,.26f);
        check(episode::ui.picker==PrefPicture,"picture picker");
        capture("00-picture");
        tap(.48f,.64f);
        check(episode::ui.picker<0 && prefs::get(PrefPicture)==3 && !street::isUltra(),"Coolest preset");
        episode::picture(0);
        capture("00-settings-restored");
        tap(.49f,.38f);
        check(prefs::on(PrefStats),"enable frame measurements");
        // Synthetic clock at the tour's fixed timestep exercises sampling
        // without depending on the speed of offline PNG readback.
        for(int i=0;i<32;i++)episode::frame(dt,width);
        check(episode::ui.metrics.find("60 fps")!=std::string::npos,"frame strip");
        capture("00-metrics");
        tap(.49f,.38f);
        check(!prefs::on(PrefStats),"disable frame measurements");
        run(Cmd::credits);capture("00-credits");
        run(Cmd::back);
        for(int i=0;i<32;i++)episode::frame(dt,width);
        run(Cmd::log);
        check(std::filesystem::file_size(episode::path().parent_path()/"Marlow-frames.csv")>65,"frame log");
        capture("00-back");
        storyui::scroll(90);
        capture("00-top");
        // Vertical travel beginning on a switch must scroll without toggling.
        auto drag=[](float from,float to){
            episode::contact(3,0,.5f,from,game,roads);
            episode::contact(3,1,.5f,to,game,roads);
            episode::contact(3,2,.5f,to,game,roads);
        };
        drag(.52f,.24f);
        check(original==prefs::get(PrefInvert) && episode::ui.settings,"swipe over a toggle");
        storyui::scroll(90);
        capture("00-return");
        drag(.12f,.55f);
        check(!episode::ui.settings && episode::ui.mode==storyui::Mode::title,"dismiss settings to title");
    }
    run(Cmd::restart);
    listen();
    check(episode::storyMode() && game.driving && game.cold, "car start");
    check(gap({game.car.x,game.car.y},{3,-6.25f})<.03f,"parking at Marlow");
    until("Jules phone", [] { return script.screen==Screen::jules && !script.hint.empty(); });
    capture("01-call");
    check(street::renderWidth()==int(width*.85f),"automatic startup scale");
    settle(2.5f);
    capture("01b-held");
    check(characters::held().up,"the phone came up");
    if(reload){
        float at[2];
        check(storyui::landing(60,200,at) && episode::contact(99,0,at[0],at[1],game,roads),"upright thumb");
        settle(.3f);capture("01-touch");
        check(storyui::landing(120,260,at),"glass");
        episode::contact(99,1,at[0],at[1],game,roads);
        settle(.3f);capture("01-drag");
        episode::contact(99,3,at[0],at[1],game,roads);
        settle(.6f);capture("01-release");
        settle(1.6f);
        check(storyui::idle(),"upright release");
        performance::governor.review(0,2,false);
        street::setUltra(false);
        capture("01-warm");
        check(street::renderWidth()==int(width*.64f),"thermal scale");
        performance::governor.review(1,0,false);
        performance::governor.review(0,0,false);
        street::setUltra(true);
    }
    press(Cmd::callMaya,"Call Maya on the glass");
    check(script.line==story::Line::calling,"calling");
    settle(1.f);
    capture("01c-calling");
    press("lower");
    settle(1.4f);
    capture("01c-dash");
    check(characters::held().parked && !episode::modal(),"set down on the dash, still calling");
    until("window", [] { return script.window; });
    settle(.3f);
    press(Cmd::wind,"Window");
    settle(2.2f);capture("01d-winder");
    settle(3.5f);
    check(script.wound && game.window>.9f, "lower window");
    capture("01e-window");
    until("declined", [] { return script.s.declined; });
    capture("02-declined");
    until("free to go", [] { return script.hint.compare(0,7,"Get out")==0 && script.voice.empty(); });
    check(episode::canLeave() && game.canLeave(), "get out enabled");
    run(Cmd::use);
    wait(1);
    check(!game.driving,"leave car");
    capture("03-marlow");
    walk(-.6f,-7.8f);
    if(std::getenv("MARLOW_THRESHOLD")){
        walk(0,-1.7f);look(0);
        capture("entry-pavement");
        Controls push{};push.forward=1;
        for(int n=0;n<100 && game.camera.y<-.98f;n++)tick(push);
        check(game.camera.y>=-.98f && !rooms::active(),"pavement approach");
        picture("entry-before"); // without standing still: they walk on
        for(int n=0;n<10 && game.camera.y<-.89f;n++){
            float y=game.camera.y;
            tick(push);
            check(game.camera.y-y>.02f && game.camera.y-y<.04f,"continuous walk into Marlow");
        }
        check(rooms::active() && !MarlowGetState().parkedIntro,"uninterrupted handoff");
        capture("entry-after");
    }
    walk(0,-.6f);
    look(0);
    check(rooms::active() && !rooms::inside(),"street to Marlow handoff");
    capture("04-doors");
}

void threshold() {
    MarlowDot dots[32]{};
    float aspect=float(width)/height;
    auto& w=game.camera;
    int n=rooms::dots(w,aspect,dots,32);
    check(n>0,"front door handle dot");
    float x=dots[0].x,y=dots[0].y;
    check(rooms::grab(w,aspect,x,y),"finger on handle");
    episode::pull(w,aspect,0,-.08f);
    rooms::letGo();
    check(rooms::focus()==rooms::Event::frontLift,"sticky first pull");
    wait(1);
    check(rooms::grab(w,aspect,x,y),"second grip");
    episode::pull(w,aspect,0,-.10f);            // it is free now, and goes as far as the finger takes it
    for(int i=0;i<200 && rooms::frontOpening()<.97f;i++){tick({});episode::pull(w,aspect,0,-.02f);}
    check(rooms::frontOpening()>.9f,"pushed open with a finger");
    rooms::letGo();
    wait(.8f);
    capture("entry-lift");
    walk(0,1.32f);
    look(1.04f,-.22f);capture("entry-angle1");
    look(1.06f,-.22f);capture("entry-angle2");
    walk(0,2.7f);look(pi,-.2f);capture("entry-looking-out");
    walk(0,.27f);look(pi,-.12f);capture("entry-out");
    walk(0,-1.25f);look(0);capture("entry-return");
    walk(0,1.55f);
    check(rooms::inside(),"reverse course without re-opening");
    walk(0,-1.16f);look(pi);
    Controls out{};out.forward=1;
    for(int i=0;i<26;i++){
        float y=game.camera.y;
        tick(out);
        if(i>8)check(y-game.camera.y>.016f && y-game.camera.y<.04f,"continuous walk out");
    }
    check(!rooms::active(),"back on the street");
    walk(0,-2.4f);look(0);capture("entry-street");
}
void climb(bool revisiting=false) {
    using R=rooms::Event;
    use(R::doorStuck);
    wait(1);
    use(R::frontLift);
    walk(0,1.5f);
    look(0);
    check(rooms::inside() && script.s.beat==(revisiting ? Beat::street : Beat::marlow),"entered lobby");
    if (revisiting) key(SAPP_KEYCODE_T);
    else {
        capture("05-lobby");
        until("crossed", [] { return script.s.crossed; });
        if(std::getenv("MARLOW_TOUR_HANDS")){       // only the hand on the stair door, with no phone in it
            walk(0,3.45f); walk(6.6f,3.45f); walk(6.6f,4.8f); look(0);
            use(R::stairOpen);
            walk(6.6f,4.8f); walk(4.2f,5.4f); walk(4.2f,6.5f); look(1.5708f,-.5f); wait(.5f); settle(.5f);
            std::printf("laptop at %d minutes from %.3f %.3f yaw %.3f pitch %.3f\n",storyui::minute(script,false),game.camera.x,game.camera.y,game.camera.yaw,game.camera.pitch);
            picture("laptop");
            std::_Exit(0);
        }
        key(SAPP_KEYCODE_C);
        wait(2);
        check(script.ripples>0 && script.line==story::Line::calling,"follow ring");
    }
    walk(0,3.45f); walk(6.6f,3.45f); walk(6.6f,4.8f);
    look(0);
    use(R::stairOpen);
    walk(6.6f,6.7f); walk(7.3f,6.7f);
    check(rooms::upstairs(),"stair door");
    look(0,.35f);
    if (!revisiting) capture("06-stairs");
    walk(7.3f,10.5f); walk(5.95f,10.5f);
    walk(5.95f,6.66f); walk(7.3f,6.66f);
    walk(7.3f,10.5f); walk(5.95f,10.5f); walk(5.95f,6.56f);
    check(std::abs(rooms::height()-7.6f)<.02f,"landing height");
    if (!revisiting) until("dead battery", [] { return script.s.dark && script.glow>.8f; });
    look(-1.57f,-.14f);
    if (!revisiting) capture("07-landing");
    walk(4.2f,6.56f); walk(3.1f,6.82f); look(-1.57f);
    use(R::boothOpen);
    walk(3.1f,6.77f); walk(1.15f,6.77f);
    look(-.82f,-.1f);
    if (!revisiting) capture("08-booth");
    walk(.7f,8.9f); walk(-6.87f,8.9f); look(-1.57f,-.25f);
    if (!revisiting) {
        use(R::jamb);
        until("marks", [] { return script.s.said.count("j.marks") && script.voice.empty(); });
    }
    walk(-6.87f,9.82f); look(-1.57f,-.58f);
    if (revisiting) {
        check(rooms::focus()!=R::phone && script.s.beat==Beat::street && script.s.unlocked,
              "phone stayed collected after returning");
        capture("14b-revisit");
        return;
    }
    capture("09-phone");
    MarlowDot dots[32]{};
    int n=rooms::dots(game.camera,float(width)/height,dots,32);
    bool picked=false;
    int labels=0;
    for(int i=0;i<n;i++){
        labels+=dots[i].nearby;
        if(std::string(dots[i].label)=="Phone")
            picked=episode::tap(game.camera,float(width)/height,dots[i].x,dots[i].y);
    }
    check(picked && labels<=1,"tap the phone on the desk");
    check(script.screen==Screen::maya && episode::modal(),"phone pickup");
}

void hear(const char* label, double start) {
    // The whole recording, on the glass of the phone: on its side in both hands, or
    // upright in the one hand that is free at the wheel.
    const bool side=!game.driving;
    settle(1.6f);
    check(characters::held().up && episode::ui.side==side,"the phone held the way it is read");
    float at[2];
    const auto& spots=storyui::shell(true).spots;
    auto whole=std::find_if(spots.begin(),spots.end(),[](auto& q){return q.id=="whole";});
    check(whole!=spots.end(),"the whole recording");
    const float along=float(start/story::recording().length);
    check(storyui::landing(whole->rect.x+whole->rect.w*(side?.5f:along),whole->rect.y+whole->rect.h*(side?along:.5f),at),"on the glass");
    tap(at[0],at[1]);
    if (std::abs(script.t-start)>=20) std::printf("Landed at %.1f for %.1f\n",script.t,start);
    check(std::abs(script.t-start)<20, "waveform seek");
    run(Input(Action::seek,start));run(Action::drop);
    check(std::abs(script.t-start)<.05, "waveform seek");
    if (!script.playing) {
        if (side) key(SAPP_KEYCODE_SPACE);
        else press("play");     // the space bar is the handbrake there
    }
    until(label,[&] { return script.s.heard.count(label); },30);
}

void phone() {
    settle(2.5f);
    capture("10-lock");
    // Swiped up, as a thumb does it.
    float from[2],to[2];
    for(int i=0;i<=8;i++){
        check(storyui::landing(86,340-i*30.f,i?to:from),"lock screen");
        episode::contact(5,i?1:0,i?to[0]:from[0],i?to[1]:from[1],game,roads);
        settle(.05f);
    }
    episode::contact(5,2,to[0],to[1],game,roads);
    settle(.6f);
    check(storyui::keypad(),"swipe to unlock");
    settle(.3f);capture("11-pad");
    for (int digit : {0,9,2,8}) press(Input(Action::digit,digit),"keypad");
    until("unlocked", [] { return script.s.unlocked && !script.hint.empty(); });
    settle(1.5f);
    capture("12-tape");
    if(reload){
        float at[2];
        check(storyui::landing(140,80,at) && episode::contact(99,0,at[0],at[1],game,roads),"left thumb");
        settle(.3f);capture("12-left");
        check(storyui::landing(140,290,at),"glass");
        episode::contact(99,1,at[0],at[1],game,roads);
        settle(.3f);capture("12-right");
        episode::contact(99,3,at[0],at[1],game,roads);
        settle(.5f);capture("12-release");
    }
    hear("fall",474);
    until("slip", [] { return script.s.said.count("j.slip") && script.voice.empty(); });
    if (reload) {
        continueFromDisk(Beat::booth);
        check(rooms::upstairs() && script.s.heard.count("fall") && script.screen==Screen::maya,
              "restored booth reel");
        settle(1.5f);
        capture("12b-reopen");
    }
    hear("back",540);
    hear("speakers",784);
    until("incoming", [] { return script.incoming; });
    settle(1.5f);
    capture("13-incoming");
    press(Action::answer,"Answer");
    until("head downstairs", [] { return script.s.beat==Beat::street && !script.hint.empty(); });
    check(!episode::modal() && script.sam==Sam::none,"answered Sam");
}

void descend(bool atDesk) {
    if (atDesk) { walk(-6.9f,8.95f); walk(.74f,8.95f); }
    walk(1.15f,6.78f);
    walk(3.1f,6.78f); walk(4.2f,6.56f); walk(5.95f,6.55f);
    walk(5.95f,10.5f); walk(7.3f,10.5f); walk(7.3f,6.66f);
    walk(5.95f,6.66f); walk(5.95f,10.5f); walk(7.3f,10.5f);
    walk(7.3f,6.7f); walk(6.6f,6.7f); walk(6.6f,3.45f);
    check(!rooms::upstairs(),"back in lobby");
    walk(0,3.45f); walk(0,-1.7f); walk(0,-3.6f);
    check(!rooms::active() && script.sam==Sam::waiting, "street handoff");
}

void meetSam() {
    if (!std::getenv("MARLOW_TOUR_AWAY")) {
        key(SAPP_KEYCODE_T);
        descend(!reload);
    }
    if (reload) {
        continueFromDisk(Beat::street);
        check(!rooms::active() && script.sam==Sam::waiting && !game.driving, "restored street");
        walk(0,-.6f);
        look(0);
        climb(true);
        descend(true);
    }
    look(std::atan2(story::samX,story::samY+3.6f));
    capture("14-across");
    walk(-9,-12);walk(story::samX+.2f,-22.6f);
    look(pi);
    check(!game.driving && script.sam==Sam::looking,"Sam on foot");
    capture("15-Sam");
    game.cycleFoot();wait(.25f);
    check(!game.orbit,"only ever through Jules's own eyes");
    until("side by side", [] { return script.sam==Sam::passenger; });
    check(!game.driving && !script.black && game.samAt(),"he comes along on foot");
    look(std::atan2(game.samAt()->x-game.camera.x,game.samAt()->y-game.camera.y));
    capture("15b-together");
    // Back to the car, with him beside. Round whatever stands in the way.
    auto door=[]{const auto p=game.frame();const auto q=p.at+p.x*1.5f+p.y*.1f;return MapPoint{q.x,q.y};};
    float apart=0;
    for(int i=0;i<40 && !(game.canEnter() && gap({game.camera.x,game.camera.y},door())<1.5f);i++){
        for(int f=0;f<60;f++){
            const auto q=door();const auto& w=game.camera;
            const float turn=std::remainder(std::atan2(q.x-w.x,q.y-w.y)-w.yaw,2*pi);
            game.look(400*std::clamp(turn,-.09f,.09f),0);
            Controls c{};if(std::abs(turn)<.5f)c.forward=.7f;
            tick(c);
            if(auto at=game.samAt();at && game.sam().state()==Companion::State::toCar && f==30)apart=std::max(apart,gap({at->x,at->y},{w.x,w.y}));
        }
        if(i==2)capture("15c-walking");
    }
    std::printf("Never more than %.1f m apart on the way back.\n",apart);
    check(game.canEnter(),"back at the car");
    until("he is at his door", [] { return game.sam().state()==Companion::State::atDoor; },40);
    capture("15d-door");
    run(Cmd::use);
    check(game.driving,"get in");
    wait(1.2f);capture("15e-getting-in");
    until("both in the car", [] { return script.s.beat==Beat::drive; },30);
    check(!script.black && game.seated() && game.samSits() && !game.cold,"drive unlocked");
    until("the way there", [] { return roads.navigating; },10);
    game.look(510,-18);
    until("Sam speaking", [] { return script.subtitle.who=="Sam"; },40);
    capture("16-passenger");
}

// Out of the booth without opening her phone, pulling the doors to on the way: Sam waits across the road all the same.
void away() {
    settle(1.5f);
    run(Cmd::lower);
    settle(1.5f);
    check(script.s.beat==Beat::booth && !episode::modal(),"put down again");
    descend(true);
    check(script.s.beat==Beat::street && script.s.down && !script.s.unlocked,"on to the street");
    check(rooms::frontOpening()>.99f,"the doors as they were left");
    until("where to go", [] { return script.hint.compare(0,8,"Somebody")==0; });
    look(0);capture("14c-doors-open");
    continueFromDisk(Beat::street);
    check(!rooms::active() && script.sam==Sam::waiting && !script.s.unlocked,"restored street, phone still locked");
    meetSam();
}

std::string lamps() {
    const auto* c=crash::scene.car(-1);
    char text[64];
    std::snprintf(text,sizeof text,"%.2f %.2f",c?c->harm.lamps[0]:1.f,c?c->harm.lamps[1]:1.f);
    return text;
}
void crash_() {
    static const char* kinds[]={"sedan","taxi","bus","police","estate"};
    static constexpr float turned[]={1.5f,.2f,3.f},fast[]={16,20,24};
    const int n=++wild.count;
    wild.next=wild.since+20;
    const std::string voice=script.voice;
    const bool asked=script.choices;
    const int was=game.damage();
    const auto& c=game.car;
    const float ahead=c.yaw;
    const MapPoint p{c.x,c.y},there{c.x+std::sin(ahead)*11,c.y+std::cos(ahead)*11};
    roads.clear(p,25);
    check(roads.put(kinds[n%5],there,ahead-turned[n%3])!=-1,"a car in the way");
    game.launch(c.x,c.y,ahead,fast[n%3]);
    // Eleven metres off, less two half cars: the slowest of them takes a little longer than half a second to be there.
    for (int i=0;i<60 && (i<30 || game.damage()==was);++i) tick();
    const bool bent=game.damage()!=was;
    wild.bent+=bent;wild.asked+=asked;
    std::printf("%6.1f   * crash %d, bent %s, said: %s, asked %s\n",wild.since,n,bent?"yes":"no",voice.empty()?"nothing":voice.c_str(),asked?"yes":"no");
    if (n<5) capture(("crash-"+std::to_string(n)).c_str());
    if (n%3==0) {                                       // and then straight on, whatever is in the way
        const float x=c.x,y=c.y;
        const int helped=roads.rescues;
        int f=0;
        Controls on;on.throttle=.7f;
        for (;f<24*60 && gap({x,y},{c.x,c.y})<14 && roads.rescues==helped;++f) tick(on);
        std::printf("%6.1f   * on again after %d s, helped %d\n",wild.since,f/60,roads.rescues-helped);
        if (f>=24*60) { ++wild.stuck; std::puts("  ! it cannot go on"); }
    }
}
// One of the answers, or one of the recordings to play him.
void answer(MarlowStoryAction w,Exhibit e=Exhibit::speakers){
    if(w!=MarlowPlayEvidence){watch.chose=true;episode::choose(w,game,roads);return;}
    episode::choose(w,game,roads);
    check(script.showing,"show evidence");
    wait(2);
    const auto all=script.exhibits();
    auto i=std::find(all.begin(),all.end(),e);
    if(i==all.end())i=all.begin();
    watch.chose=true;
    key(SAPP_KEYCODE_1+int(i-all.begin()));
    check(!script.showing,"played to him");
}
// The whole talk between the Marlow and the lookout with a crash every twenty seconds, then on to the top.
void driveWild() {
    static constexpr MarlowStoryAction plan[]={MarlowLetGo,MarlowLetGo,MarlowPlayEvidence,MarlowPress};
    int k=0, waited=-1;
    for (;script.s.beat==Beat::drive && wild.since<900;) {
        if (wild.since>wild.next && game.driving && !script.black && roads.dark<.05f) crash_();
        if (script.choices && !script.showing) {
            // Every other question is still open when the next one comes: it is asked for early.
            if (k%2 && waited!=k) { waited=k;wild.next=std::min(wild.next,wild.since+1.5f);wild.open=wild.count; }
            if (waited==k && wild.count==wild.open) { tick();continue; }
            const auto w=plan[k++%4];
            answer(w,script.s.caught?Exhibit::fall:Exhibit::speakers);
        }
        if ((script.s.done.size()>=3 || script.atHill()) && gap({game.car.x,game.car.y},hill)>45) {
            roads.travel(game,hill);wait(2);
        }
        if (script.page==story::Page::messages && script.screen==Screen::maya && !script.s.heard.count("seven")) {
            run(Action::playSeven);wait(14);
        }
        tick();
    }
    std::printf("crashes %d, bent %d, stuck %d, helped %d, remarks %d, lamps %s\n",wild.count,wild.bent,wild.stuck,roads.rescues,wild.remarks,lamps().c_str());
    check(script.s.beat==Beat::lookout && script.s.done.size()==4,"the whole drive, in spite of it");
    check(wild.count>5 && wild.bent>wild.count/2 && !wild.stuck,"crashes lose nothing");
    check(wild.asked>0,"a crash while a question is open");
    check(watch.ended.count("s.hit") || watch.cries,"he says something about it");
    check(watch.taken>0,"what a crash broke off was taken up again");
}

// The pause: nothing out there may go on, and afterwards everything goes on from where it was.
void halt(){
    const auto c=game.car;
    const auto line=script.voice;const double at=script.now;const auto foot=game.camera;
    const auto how=game.sam().state();
    episode::stepAside(game,roads);
    check(episode::paused(),"stepped aside");
    Controls gas;gas.throttle=gas.forward=1;
    for(int i=0;i<90;i++)tick(gas);
    check(script.voice==line && script.now==at,"the story waits behind the pause");
    check(gap({c.x,c.y},{game.car.x,game.car.y})<.01f && game.car.speed==c.speed,"the car waits behind the pause");
    check(game.camera.x==foot.x && game.camera.y==foot.y && game.sam().state()==how,"everybody waits behind the pause");
    run(Cmd::resume);tick();
    check(script.voice==line && std::abs(game.car.speed-c.speed)<1.5f,"everything goes on");
    std::printf("%6.1f    * pause at %.1f m/s, during %s\n",frames*dt,c.speed,line.empty()?"a silence":line.c_str());
}
struct Driver {
    float stalled=0,backing=0,wide=0,fast=12;
    int blocked=0;
    Controls steer(bool stop=false){
        const auto& c=game.car;
        const space::V2 p{c.x,c.y};
        float goal=fast,turn=0;
        if(!roads.navigating && watch.hillGap()>30)roads.destination({story::hillX,story::hillY},{c.x,c.y},{},c.yaw);
        roads.guide.update(p,c.yaw,frames*dt);
        const auto& q=roads.guide.route;
        const float left=roads.guide.left();
        if(!q.empty() && left>=0){
            auto at=[&](float s){
                size_t i=1;while(i+1<q.points.size() && q.along[i]<s)++i;
                const auto a=q.points[i-1],b=q.points[i];
                return a+(b-a)*std::clamp((s-q.along[i-1])/std::max(.01f,q.along[i]-q.along[i-1]),0.f,1.f);
            };
            const float ahead=roads.guide.done+7+std::abs(c.speed)*.55f;
            const auto a=at(ahead),b=at(ahead+3);
            const space::V2 way=space::gap(a,b)>.01f?space::unit(b-a):space::V2{std::sin(c.yaw),std::cos(c.yaw)};
            const auto to=a+space::V2{way.y,-way.x}*(wide>0?-1.f:2.3f)-p;
            turn=space::turnOf(std::atan2(to.x,to.y)-c.yaw);
            const auto far=at(ahead+22)-a;
            const float bend=space::turnOf(std::atan2(far.x,far.y)-std::atan2(way.x,way.y));
            goal=std::min({goal,7.5f+std::max(0.f,(.9f-std::abs(bend))*9),std::max(3.f,left*.5f)});
            if(std::abs(turn)>.7f)goal=std::min(goal,4.5f);
        }
        const float hill=watch.hillGap();
        if(stop || hill<22 || (hill<34 && goal<5) || script.hint=="Pull over.")goal=0;
        if(game.held){goal=0;stalled=0;}
        roads.clear({p.x+std::sin(c.yaw)*(10+c.speed),p.y+std::cos(c.yaw)*(10+c.speed)},11);
        // As anybody would: back off, then round it.
        stalled=goal>1 && std::abs(c.speed)<.5f?stalled+dt:0;
        if(stalled>2.5f){stalled=0;backing=2.2f;wide=9;check(++blocked<9,"the car cannot get away");}
        backing-=dt;wide-=dt;
        Controls out;
        if(backing>0){out.steer=-std::clamp(turn*1.5f,-1.f,1.f);out.brake=.7f;return out;}
        out.steer=std::clamp(turn*1.7f,-1.f,1.f);
        out.throttle=goal>c.speed?std::clamp((goal-c.speed)*.3f,.25f,.6f):0;
        out.brake=goal<.1f?(c.speed>.3f?.8f:0):c.speed>goal+2?.5f:0;
        return out;
    }
};
// Out of the car in the middle of a word, a few steps, and back again.
void stepOut(Driver& who){
    for(int f=0;f<30*60 && !episode::canLeave();f++)tick(who.steer(true));
    for(int f=0;f<30*60 && !game.canLeave();f++)tick(who.steer(true));
    const auto line=script.voice;
    run(Cmd::use);
    check(!game.driving,"out of the car on the way");
    std::printf("%6.1f    * out of the car, during %s\n",frames*dt,line.empty()?"a silence":line.c_str());
    wait(1.6f);capture("17c-out");
    Controls on;on.forward=.7f;
    for(int f=0;f<90;f++)tick(on);
    wait(3);
    check(!script.choices && script.voice.empty(),"nobody talks to an empty seat");
    const auto p=game.frame();const auto q=p.at-p.x*1.42f+p.y*.2f;
    game.stand(q.x,q.y,game.car.yaw);wait(.2f);
    check(game.canEnter(),"back at the door");
    run(Cmd::use);
    until("in again", [] { return game.seated(); },15);
    std::printf("%6.1f    * back in\n",frames*dt);
}
// Taken along locked: the phone still wants its four numbers, wherever it is looked at first.
void unlock() {
    float from[2],to[2];
    for(int i=0;i<=8;i++){
        check(storyui::landing(86,340-i*30.f,i?to:from),"lock screen");
        episode::contact(5,i?1:0,i?to[0]:from[0],i?to[1]:from[1],game,roads);
        settle(.05f);
    }
    episode::contact(5,2,to[0],to[1],game,roads);
    settle(.9f);
    for(int digit:{0,9,2,8})press(Input(Action::digit,digit),"keypad");
    until("unlocked at last",[]{return script.s.unlocked;});
    settle(1.5f);
}
// To the hill along the way the guide shows, answering him: the confrontation, or (early) letting him be.
void driveHill() {
    check(roads.navigating && !roads.route.empty() && gap(roads.route.back(),hill)<30, "hill route");
    if (std::getenv("MARLOW_TOUR_FERRY"))   // another way than the one he would like to go
        roads.destination({story::hillX,story::hillY},{game.car.x,game.car.y},{{-176,-14.2f},{-176,236}},game.car.yaw);
    Driver who;
    float length=0;
    bool waited=false,stepped=false,shown=false,left=false;
    int answers=0;float asked=0;
    MapPoint last{game.car.x,game.car.y};
    const int from=frames;
    while(script.s.beat==Beat::drive && frames-from<1200*60){
        tick(game.driving?who.steer():Controls{});
        length+=std::min(2.f,gap(last,{game.car.x,game.car.y}));last={game.car.x,game.car.y};
        if(!waited && game.car.speed>6 && !script.voice.empty()){waited=true;halt();}
        if(!stepped && waited && script.voice=="s.a.go1" && script.now-script.lips.zero>3){stepped=true;stepOut(who);}
        asked=script.choices && !script.showing?asked+dt:0;
        if(asked>1.5f){
            asked=0;++answers;
            const auto q=script.statement;
            if(!shown){shown=true;capture("17-choices");check(episode::dialogue().replies, "missing native replies");}
            if(q==Statement::message)answer(MarlowLetGo);
            else if(q==Statement::right)answer(MarlowPress);
            else if(q==Statement::desk)answer(early?MarlowLetGo:MarlowPress);
            else if(early)answer(script.s.said.count("s.c.press")?MarlowLetGo:MarlowPress);
            else{
                answer(MarlowPlayEvidence,Exhibit::speakers);
                until("caught", [] { return script.s.caught; });
                check(script.grief>.2f,"it stays with him");
                game.look(510,-18);
                until("confession", [] { return script.subtitle.who=="Sam"; });
                capture("19-confession");
            }
        }
        if(!left && script.s.gone){
            left=true;
            capture("19c-leaves");
            const bool open=game.farDoor>.5f;
            check(open==early || !early,"door left open");
        }
        if(script.page==story::Page::messages && script.screen==Screen::maya && !script.s.heard.count("seven")){
            settle(2.f);
            if(!script.s.unlocked)unlock();
            capture("18b-messages");
            float at[2];
            if(storyui::find("app recorder",at)){press("app recorder");settle(.8f);}
            if(storyui::find("back",at)){press("back");settle(.8f);}
            press("seven");
            wait(5);
            check(script.subtitle.text=="All right, Kit.", "take seven subtitle");
            capture("19b-take-seven");
            until("seven", [] { return script.s.heard.count("seven"); });
        }
    }
    std::printf("Drove %.1f m in %.0f s to (%.2f,%.2f), %d answers\n",length,(frames-from)*dt,game.car.x,game.car.y,answers);
    check(script.s.beat==Beat::lookout && waited && stepped && left && answers>=4,"the whole drive");
    check(watch.cuts>0 && watch.taken>0,"a line was taken up again");
}

void finish() {
    using S=Companion::State;
    check(std::count(watch.went.begin(),watch.went.end(),S::gettingOut)==1 &&
          std::count(watch.went.begin(),watch.went.end(),S::gettingIn)==1,"in once and out once, on his own feet");
    check(!std::getenv("MARLOW_TOUR_EARLY") || !script.s.caught,"never found out");
    until("lookout", [] { return script.s.beat==Beat::lookout && script.screen==Screen::maya &&
                                   script.page==story::Page::tape; });
    check(script.s.gone && script.s.done.size()==4, "passenger left");
    watch.done("On the way");
    continueFromDisk(Beat::lookout);
    until("lookout restored", [] { return script.screen==Screen::maya; });
    check(script.sam==Sam::none && !game.samAt(),"he is gone");
    settle(2.f);
    capture("20b-final-reel");
    if(!script.s.unlocked)unlock();
    hear("chair",5817);
    until("last ring", [] { return script.black; });
    until("title", [] { return script.title; });
    wait(2);
    capture("21-title");
    until("the last card", [] { return script.closing; });
    wait(1);settle(1.6f);picture("21b-closing");
    press(Action::goOn,"Drive around the city");
    until("free city", [] { return !script.black; });
    check(script.s.beat==Beat::after && episode::canLeave() && !script.title && !script.closing,"chapter complete");
    check(game.damage()==0 && game.farDoor<.01f && game.driving,"a whole car at the lookout");
    capture("22-open");
    story::Story finalState;
    check(finalState.restore(episode::read()) && finalState.s.beat==Beat::after,"persistent end");
    std::printf("Story completed in %.1f gameplay seconds.\n", frames*dt);
}
} // namespace

// Only window state, the native audio pause and the host input boundary are
// stand-ins. Movement and room/vehicle interactions use the production paths.
bool sapp_mouse_locked() { return false; }
float sapp_dpi_scale() { return height/393.f; }
void saudio_setup(const saudio_desc* d) { speaker=*d; }
bool saudio_isvalid() { return speaker.stream_cb!=nullptr; }
int saudio_sample_rate() { return 48000; }
void saudio_shutdown() { speaker={}; }
void MarlowClearInput() { game.clearInput(); }
void MarlowDestination(float x, float y) { roads.destination({x,y},{game.car.x,game.car.y}); }
void MarlowTravel(int) {}
void MarlowInput(MarlowAction action,float value) {
    if (episode::modal() || action!=MarlowEnterExit || value<=0 || episode::use(game.camera)) return;
    if (game.driving?!episode::canLeave():!episode::canEnter()) return;
    game.toggleCar();
}

MarlowState MarlowGetState() {
    MarlowState s{};
    s.driving=game.driving;
    s.canEnter=!game.driving && game.canEnter();
    s.canLeave=game.driving && game.canLeave();
    s.ultra=street::isUltra();
    s.view=game.view;
    s.speedKmh=std::abs(game.car.speed)*3.6f;
    s.rpm=game.car.rpm; s.gear=game.car.gear;
    s.carX=game.car.x; s.carY=game.car.y;
    s.x=s.driving?s.carX:game.camera.x;
    s.y=s.driving?s.carY:game.camera.y;
    s.yaw=s.driving?game.car.yaw:game.camera.yaw;
    s.waypointMetres=roads.metres;
    std::snprintf(s.street,sizeof s.street,"%s",roads.street.c_str());
    s.veil=game.veil;s.hushed=game.hushed;
    episode::state(s);
    return s;
}

int main() {
    @autoreleasepool {
        setvbuf(stdout,nullptr,_IONBF,0);
        check(std::getenv("MARLOW_SAVE_DIR") && episode::path().parent_path()==
              std::filesystem::current_path()/"tour-story"/"saves","isolated tour save folder");
        early=std::getenv("MARLOW_TOUR_EARLY")!=nullptr;
        reload=std::getenv("MARLOW_TOUR_RELOAD")!=nullptr;
        const bool crashes=std::getenv("MARLOW_TOUR_CRASHES")!=nullptr;
        std::printf("Live traffic, %s route, %s.\n", early?"early exit":"confrontation", reload?"three checkpoints":"one checkpoint");
        auto device=MTLCreateSystemDefaultDevice();
        check(device!=nil, "Metal device");
        sg_desc d{};
        d.environment.metal.device=(__bridge const void*)device;
        d.environment.defaults={SG_PIXELFORMAT_RGBA8,SG_PIXELFORMAT_NONE,1};
        d.logger.func=slog_func;
        street::configure(d);
        sg_setup(d);
        check(game.load(),"load ground");
        game.setAspect(float(width)/height);
        roads.load();
        roads.update(game,0,0);
        performance::governor.review(0,0,false);
        street::load(SG_PIXELFORMAT_RGBA8,true);
        hud::load(SG_PIXELFORMAT_RGBA8,true,!std::getenv("MARLOW_TOUR_DRAWN"));
        episode::load(SG_PIXELFORMAT_RGBA8,true,false);
        characters::setPortrait(storyui::portrait());
        ambience::start();
        check(speaker.stream_cb,"sound");
        tick();
        opening();
        if(std::getenv("MARLOW_THRESHOLD"))threshold();
        else {
            climb();
            if (std::getenv("MARLOW_TOUR_AWAY")) away();
            else { phone(); meetSam(); }
            if (crashes) { wild.on=true;driveWild(); }
            else driveHill();
            finish();
        }
        ambience::stop();
        episode::release();
        hud::release();
        street::release();
        sg_shutdown();
    }
}
