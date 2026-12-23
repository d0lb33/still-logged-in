// The whole app, played by a script: title, city, map, guide, save, travel,
// back again. Built on main.cpp itself; tools/city-evening.sh.
#include "sokol_app.h"
#define sokol_main app_main
#include "../../src/main.cpp"
#include "ours.hpp"
#include <cstdlib>
#undef sokol_main

static int step=0,bad=0;
static void need(bool ok,const char* what){std::printf("%s  %s\n",ok?"ok  ":"FAIL",what);bad+=!ok;}
static void press(int key){
    sapp_event e{};
    e.key_code=sapp_keycode(key);
    e.type=SAPP_EVENTTYPE_KEY_DOWN;event(&e);
    e.type=SAPP_EVENTTYPE_KEY_UP;event(&e);
}
static bool second=false;
static float wasX=0,wasY=0;
static int hit=0; // when the car met the lamp post; -1 once that is dealt with
static void played(){
    frame();
    if(!loaded)return;
    step++;
    const bool there=step>20;
    if(there && sapp_mouse_locked())sapp_lock_mouse(false);
    if(step==20){need(!exploring && episode::modal(),"starts on the title");press(SAPP_KEYCODE_X);}
    if(!second){
        if(step==22)need(exploring && !game.driving && std::hypot(game.camera.x+86,game.camera.y-362.5f)<3,"the first evening starts at the lookout");
        if(step==24){
            MarlowInput(MarlowMap,1);need(mapOpen,"map opens");
            MarlowDestination(roads.spots()[0].at.x,roads.spots()[0].at.y);
            need(!mapOpen && roads.navigating && roads.guide.goal.place==0,"a place chosen on the map is guided to");
            need(*MarlowGetState().hint || roads.metres>100,"the bridge knows the way");
            MarlowInput(MarlowMap,1);MarlowDestination(NAN,NAN);need(mapOpen && !roads.navigating,"stopping the guide leaves the map open");
            MarlowInput(MarlowMap,1);
            MarlowTravel(3);need(!game.driving,"nobody travels to a place not found yet");
            MarlowInput(MarlowReset,1);need(game.driving && game.ground.clearance(game.car.x,game.car.y)>1,"the car is put back on the road");
        }
        if(step==26){roads.travel(game,{roads.spots()[4].at.x,roads.spots()[4].at.y});}
        if(roads.places()>0 && !wasX){
            wasX=game.car.x;wasY=game.car.y;
            need(roads.found>=0,"a place is found and named");
        }
        // Into a lamp post, with the picture and the sound of it, and whole again from the pause page.
        if(wasX && !hit){hit=step;game.launch(-62,-4.35f,space::pi/2,14);}
        if(hit>0 && step==hit+240){
            need(game.damage()>0 && !crash::scene.cars.empty(),"a lamp post bends the car");
            need(!crash::scene.downs.empty() && !crash::scene.deadLamps.empty(),"and comes down, and its light with it");
            MarlowInput(MarlowReset,1);
            need(game.damage()==0 && dark>.9f,"put back on the road, it is whole again");
            hit=-1;
        }
        if(step>30 && hit<0 && step%60==0){
            keep();
            MarlowTravel(int(std::find(roads.visited.begin(),roads.visited.end(),true)-roads.visited.begin()));
            need(dark>.9f,"travel goes through the dark");
            std::printf("saved: %s\n",places::recall().c_str());
            sapp_request_quit();
        }
    }else if(step==22){
        need(exploring && roads.places()==1,"the places found are remembered");
        need(game.driving,"still at the wheel");
        std::printf("at %.1f %.1f\n",game.car.x,game.car.y);
        need(game.ground.clearance(game.car.x,game.car.y)>.8f,"where it was left");
        press(SAPP_KEYCODE_P);
        sapp_request_quit();
    }
    if(step>1500){need(false,"finished in time");sapp_request_quit();}
}
static void done(){cleanup();std::printf("%d wrong\n",bad);std::fflush(stdout);if(bad)std::_Exit(1);}
extern "C" sapp_desc sokol_main(int argc,char** argv){
    second=argc>1;
    auto d=app_main(1,argv);
    d.frame_cb=played;d.cleanup_cb=done;
    d.width=900;d.height=540;
    return d;
}
