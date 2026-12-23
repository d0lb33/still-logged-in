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
bool muted = false;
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

// MARLOW_TOUR_CRASHES=1: every twenty seconds somebody is in the way, whatever is being said or asked just then.
// Nothing of the scene may be lost by it. The same crashes as StoryTour.swift -crashes.
struct Wild {
    bool on=false;
    float next=6,since=0;
    int count=0,bent=0,cut=0,stuck=0,remarks=0,asked=0,open=0;
} wild;

void tick(Controls controls = {}) {
    if (!episode::paused()) {
        ++frames;
        if (wild.on) {
            static bool was=false;
            wild.since+=dt;
            const bool is=script.voice=="s.hit";
            wild.remarks+=is && !was;was=is;
        }
        roads.update(game, dt, frames * dt);
        episode::tick(game, roads, dt, controls);
        roads.after(game);
        roads.dark=0;                                    // the app fades its picture back in from it
        vehicles::cockpit(controls.handbrake, 0);
    }
    if (!muted) {
        float out[1600]{};
        narration::mix(out, 800, 48000);
    }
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
        hud::size(width,height);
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
        hud::size(width,height);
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
    episode::choose(MarlowInteract,game,roads);
}

void continueFromDisk(Beat expected) {
    if (episode::modal()) key(SAPP_KEYCODE_ESCAPE);
    episode::choose(MarlowPause,game,roads);
    check(episode::paused() && muted, "pause and silence");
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
    settle(1.2f);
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
    until("free to go", [] { return episode::canLeave() && script.screen==Screen::none && script.voice.empty(); });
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
        capture("entry-before");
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
    episode::pull(w,aspect,0,-.10f);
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
    // The whole recording, on the glass of the phone on its side in both hands.
    settle(1.6f);
    check(characters::held().up && episode::ui.side,"phone on its side");
    float at[2];
    check(storyui::landing(86-58/2.f+13,186.7f+238*float(start/story::recording().length-.5),at),"on the glass");
    tap(at[0],at[1]);
    if (std::abs(script.t-start)>=20) std::printf("Landed at %.1f for %.1f\n",script.t,start);
    check(std::abs(script.t-start)<20, "waveform seek");
    run(Input(Action::seek,start));run(Action::drop);
    check(std::abs(script.t-start)<.05, "waveform seek");
    if (!script.playing) key(SAPP_KEYCODE_SPACE);
    until(label,[&] { return script.s.heard.count(label); },30);
}

void phone() {
    settle(2.5f);
    capture("10-lock");
    press(Cmd::pad,"tap to unlock");
    check(storyui::keypad(),"tap to unlock");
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
    key(SAPP_KEYCODE_T);
    descend(!reload);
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
    walk(story::samX,-22);
    look(pi);
    check(!game.driving && script.sam==Sam::looking,"Sam on foot");
    capture("15-Sam");
    game.cycleFoot();wait(.25f);
    check(!game.orbit,"only ever through Jules's own eyes");
    until("passenger", [] { return script.sam==Sam::passenger && !script.black; });
    check(game.driving && !game.cold && roads.navigating,"drive unlocked");
    game.look(510,-18);
    until("Sam speaking", [] { return script.subtitle.who=="Sam"; },20);
    capture("16-passenger");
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
    const std::string said=script.subtitle.text,voice=script.voice;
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
    if (asked && !script.choices && script.subtitle.text.empty()) { ++wild.cut; std::puts("  ! the answers were gone"); }
    if (!voice.empty() && script.broken==voice) { ++wild.cut; std::printf("  ! %s was broken off\n",voice.c_str()); }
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
// The whole talk between the Marlow and the lookout with a crash every twenty seconds, then on to the top.
void driveWild() {
    static constexpr MarlowStoryAction plan[]={MarlowLetGo,MarlowLetGo,MarlowPlayEvidence,MarlowPress};
    int k=0, waited=-1;
    for (;script.s.beat==Beat::drive && wild.since<700;) {
        if (wild.since>wild.next && game.driving && !script.black && roads.dark<.05f) crash_();
        if (script.choices && !script.showing) {
            // Every other question is still open when the next one comes: it is asked for early.
            if (k%2 && waited!=k) { waited=k;wild.next=std::min(wild.next,wild.since+1.5f);wild.open=wild.count; }
            if (waited==k && wild.count==wild.open) { tick();continue; }
            const auto w=plan[k++%4];
            if (w==MarlowPlayEvidence) {
                episode::choose(w,game,roads);
                check(script.showing,"show evidence");
                wait(2);
                key(script.s.caught?SAPP_KEYCODE_1:SAPP_KEYCODE_3);
            } else episode::choose(w,game,roads);
        }
        if ((script.s.done.size()>=3 || script.atHill()) && gap({game.car.x,game.car.y},hill)>45) {
            roads.travel(game,hill);wait(2);
        }
        if (script.page==story::Page::messages && script.screen==Screen::maya && !script.s.heard.count("seven")) {
            run(Action::playSeven);wait(14);
        }
        tick();
    }
    std::printf("crashes %d, bent %d, answers lost %d, stuck %d, helped %d, remarks %d, lamps %s\n",wild.count,wild.bent,wild.cut,wild.stuck,roads.rescues,wild.remarks,lamps().c_str());
    check(script.s.beat==Beat::lookout && script.s.done.size()==4,"the whole drive, in spite of it");
    check(wild.count>5 && wild.bent>wild.count/2 && !wild.cut && !wild.stuck,"crashes lose nothing");
    check(wild.asked>0,"a crash while a question is open");
    check(wild.remarks,"he says something about it");
}

// The shortest route heads west. Turn on Harbour, then follow the production
// navigation polyline. Inputs drive the vehicle, never move it by coordinates.
void driveHill() {
    const auto& c=game.car;
    check(roads.route.size()>1 && gap(roads.route.back(),hill)<9, "hill route");
    std::vector<MapPoint> path{{-1,-21},{2,-17},{1,-12},{-4,-11}};
    if (std::getenv("MARLOW_TOUR_FERRY")) {
        // Drive an alternate road without overriding Sam's destination.
        Roads planner = roads;
        MapPoint from{c.x,c.y};
        for (MapPoint stop : {MapPoint{-176,-14.2f}, MapPoint{-176,236}, hill}) {
            planner.destination(stop,from);
            check(planner.navigating && !planner.route.empty(),"Ferry route");
            path.insert(path.end(),planner.route.begin(),planner.route.end());
            from=stop;
        }
    } else path.insert(path.end(),roads.route.begin(),roads.route.end());
    // Road nodes mark the centre line. Keep right in the two-way city
    // streets, before the narrower switchbacks on Signal Hill.
    auto center = path;
    for (size_t n=5; n+1<path.size(); ++n) {
        if (center[n].y>238) continue;
        auto a=center[n-1], b=center[n+1];
        float offset=1.5f/std::max(.1f,gap(a,b));
        path[n].x+=(b.y-a.y)*offset;
        path[n].y-=(b.x-a.x)*offset;
    }
    size_t i=0;
    float length=0;
    bool captured=false;
    float blocked=0;
    for (int f=0;f<180*60;++f) {
        MapPoint at{c.x,c.y};
        while (i+1<path.size() && gap(at,path[i])<5.5f) ++i;
        auto q=path[i];
        float turn=std::remainder(std::atan2(q.x-c.x,q.y-c.y)-c.yaw,2*pi);
        float speed=std::min(6.f,.65f*gap(at,path.back()));
        if (i<5 || std::abs(turn)>.4f) speed=std::min(speed,4.f);
        Controls input;
        input.steer=std::clamp(2*turn-.18f*c.yawRate,-1.f,1.f);
        input.throttle=std::clamp((speed-c.speed)*.6f,0.f,1.f);
        input.brake=std::clamp((c.speed-speed)*.4f,0.f,1.f);
        tick(input);
        length+=gap(at,{c.x,c.y});
        blocked=std::abs(c.speed)<.2f && speed>2.f ? blocked+dt : 0;
        if (blocked>15.f) {
            std::printf("Stuck (%.2f,%.2f) aiming (%.2f,%.2f), impact %.2f, scrape %.2f\n",c.x,c.y,q.x,q.y,c.impact,c.scrape);
            for (const auto& vehicle: roads.visible)
                if (gap(at,{vehicle.x,vehicle.y})<10)
                    std::printf("Traffic at (%.2f,%.2f) %.2f m/s\n",vehicle.x,vehicle.y,vehicle.speed);
            blocked=-16;
        }
        if (!captured && script.choices) {
            captured=true;
            capture("17-choices");
            check(episode::dialogue().replies, "missing native replies");
            episode::choose(MarlowLetGo,game,roads);
        }
        if (i+1==path.size() && gap({c.x,c.y},path.back())<2 && std::abs(c.speed)<.4f) break;
    }
    Controls stop;
    stop.handbrake=1;
    for(int f=0; f<60; ++f) tick(stop);
    std::printf("Drove %.1f m to (%.2f,%.2f), %.2f m/s\n",length,c.x,c.y,c.speed);
    check(captured && i+1==path.size() && script.atHill(),"hill navigation");
}

void finish() {
    until("right", [] { return script.choices && script.statement==Statement::right; });
    episode::choose(MarlowPress,game,roads);
    until("happy", [] { return script.choices && script.statement==Statement::happy; });
    if (early) {
        key(SAPP_KEYCODE_2);
        until("press again", [] { return script.choices && script.statement==Statement::happy; });
        key(SAPP_KEYCODE_1);
    } else {
        episode::choose(MarlowPlayEvidence,game,roads);
        check(script.showing,"show evidence");
        settle(2.f);
        capture("18-exhibits");
        key(SAPP_KEYCODE_3);
        until("caught", [] { return script.s.caught; });
        game.look(510,-18);
        until("confession", [] { return script.subtitle.who=="Sam"; });
        capture("19-confession");
    }
    until("desk", [] { return script.choices && script.statement==Statement::desk; },120);
    key(SAPP_KEYCODE_2);
    if (early) {
        until("Thursday messages", [] {
            return script.screen==Screen::maya && script.page==story::Page::messages;
        });
        check(script.s.gone && !script.s.caught && game.window>.6f, "door left open");
        settle(2.f);
        capture("18b-messages");
        press(Action::playSeven,"take seven");
        wait(5);
        check(script.subtitle.text=="All right, Kit.", "take seven subtitle");
        capture("19b-take-seven");
        until("seven", [] { return script.s.heard.count("seven"); });
    }
    until("lookout", [] { return script.s.beat==Beat::lookout && script.screen==Screen::maya &&
                                   script.page==story::Page::tape; });
    check(script.s.gone && script.sam==Sam::none && script.s.done.size()==4, "passenger left");
    continueFromDisk(Beat::lookout);
    until("lookout restored", [] { return script.screen==Screen::maya; });
    settle(2.f);
    capture("20b-final-reel");
    hear("chair",5817);
    until("last ring", [] { return script.black; });
    until("title", [] { return script.title; });
    wait(2);
    capture("21-title");
    until("free city", [] { return !script.black; });
    check(script.s.beat==Beat::after && episode::canLeave() && !script.title,"chapter complete");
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
namespace ambience {
void suspend(bool value) { muted=value; }
void hold(bool value) { muted=value; }
std::string takeCaption() { return {}; }
}
void MarlowClearInput() { game.clearInput(); }
void MarlowDestination(float x, float y) { roads.destination({x,y},{game.car.x,game.car.y}); }
void MarlowTravel(int) {}
void MarlowInput(MarlowAction action,float value) {
    if (episode::modal() || action!=MarlowEnterExit || value<=0 || episode::use()) return;
    if (game.driving?!episode::canLeave():!episode::canEnter()) return;
    if (game.toggleCar() && episode::storyMode() && !game.driving) {
        game.camera.yaw=std::atan2(-game.camera.x,-game.camera.y);
        game.camera.pitch=.14f;
    }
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
        hud::load(SG_PIXELFORMAT_RGBA8,true,true);
        episode::load(SG_PIXELFORMAT_RGBA8,true,false);
        characters::setPortrait(storyui::portrait());
        tick();
        opening();
        if(std::getenv("MARLOW_THRESHOLD"))threshold();
        else {
            climb();
            phone();
            meetSam();
            if (crashes) { wild.on=true;driveWild(); }
            else {
                driveHill();
                finish();
            }
        }
        episode::release();
        hud::release();
        street::release();
        sg_shutdown();
    }
}
