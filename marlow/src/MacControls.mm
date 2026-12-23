#import <TargetConditionals.h>
#if TARGET_OS_OSX
#import <AppKit/AppKit.h>
#include "MarlowBridge.h"
#include <cmath>
#include <cstring>

namespace {
NSMenuItem* submenu(NSMenu* parent, NSString* title) {
    NSMenuItem* item=[parent addItemWithTitle:title action:nil keyEquivalent:@""];
    item.submenu=[[NSMenu alloc] initWithTitle:title];
    return item;
}

NSMenuItem* action(NSMenu* menu, id target, SEL selector, NSString* title, NSString* symbol) {
    // Sokol handles unmodified gameplay keys. Keeping equivalents empty here
    // also lets the user hold steering inputs instead of triggering menu items.
    NSMenuItem* row=[menu addItemWithTitle:title action:selector keyEquivalent:@""];
    row.target=target;
    if(symbol) row.image=[NSImage imageWithSystemSymbolName:symbol accessibilityDescription:nil];
    return row;
}

void section(NSMenu* menu,NSString* title) {
    if(menu.numberOfItems) [menu addItem:[NSMenuItem separatorItem]];
    [menu addItem:[NSMenuItem sectionHeaderWithTitle:title]];
}

void controls(NSMenu* menu) {
    menu.autoenablesItems=NO;
    auto row=^(NSString* title) {
        [menu addItemWithTitle:title action:nil keyEquivalent:@""].enabled=NO;
    };
    section(menu,@"Voicemail");
    row(@"E    Interact");
    row(@"P    Open or close phone");
    row(@"C    Call or hang up");
    row(@"T    Torch");
    row(@"1 / 2 / 3    Choose a reply");
    row(@"Space / arrows    Play or skip to a sound");
    row(@"Esc    Close phone or pause");
    section(menu,@"On Foot");
    row(@"W A S D    Walk");
    row(@"Shift    Hold to run");
    row(@"E    Get in beside the car");
    section(menu,@"At the Wheel");
    row(@"W    Accelerate");
    row(@"A / D    Steer");
    row(@"S    Brake, then hold to reverse");
    row(@"Space    Handbrake");
    row(@"E    Get out when stopped");
    row(@"V    Change camera");
    row(@"Q    Change radio station or switch off");
    row(@"H    Hold the horn");
    section(menu,@"Explore");
    row(@"Click    Capture the mouse to look around");
    row(@"Esc    Release the mouse");
    row(@"M    Toggle map");
    row(@"F    Toggle full screen");
    row(@"R    Put the car back on the road");
}
} // namespace

@interface MRDriveMenus : NSObject<NSMenuDelegate>
- (void)install;
- (void)remove;
- (void)refresh:(MarlowState)value;
@end

@implementation MRDriveMenus {
    NSMenuItem *_application, *_drive, *_navigate;
    NSMenuItem *_status, *_enter, *_camera, *_radio, *_ultra, *_map, *_car, *_cancel, *_reset;
    MarlowState _state;
}

- (void)install {
    NSMenu* bar=NSApp.mainMenu;
    if(!bar) bar=[[NSMenu alloc] initWithTitle:@"Main Menu"];
    // Sokol may supply a bare NSApplication. Leave any existing app menu intact.
    if(!bar.numberOfItems) {
        _application=submenu(bar,@"Marlow");
        NSMenu* app=_application.submenu;
        [app addItemWithTitle:@"Hide Marlow" action:@selector(hide:) keyEquivalent:@"h"];
        [app addItemWithTitle:@"Hide Others" action:@selector(hideOtherApplications:) keyEquivalent:@"h"]
            .keyEquivalentModifierMask=NSEventModifierFlagCommand|NSEventModifierFlagOption;
        [app addItemWithTitle:@"Show All" action:@selector(unhideAllApplications:) keyEquivalent:@""];
        [app addItem:[NSMenuItem separatorItem]];
        [app addItemWithTitle:@"Quit Marlow" action:@selector(terminate:) keyEquivalent:@"q"];
    }
    _drive=submenu(bar,@"Drive");
    NSMenu* menu=_drive.submenu;
    menu.autoenablesItems=NO;
    menu.delegate=self;
    _status=[NSMenuItem sectionHeaderWithTitle:@"Marlow"];
    [menu addItem:_status];
    auto button=^(NSString* title, NSString* symbol, MarlowAction input) {
        NSMenuItem* item=action(menu,self,@selector(performAction:),title,symbol);
        item.tag=input;
        return item;
    };
    _enter=button(@"Get In",@"car.side",MarlowEnterExit);
    _camera=button(@"Change Camera",@"camera",MarlowCamera);
    _radio=button(@"Change Radio Station",@"radio",MarlowRadio);
    [menu addItem:[NSMenuItem separatorItem]];
    _map=button(@"Show Map",@"map",MarlowMap);
    _ultra=action(menu,self,@selector(quality:),@"Ultra Graphics",@"sparkles");
    controls(submenu(menu,@"Controls").submenu);
    [menu addItem:[NSMenuItem separatorItem]];
    _reset=button(@"Put the Car Back on the Road",@"arrow.counterclockwise",MarlowReset);

    _navigate=submenu(bar,@"Navigate");
    NSMenu* routes=_navigate.submenu;
    routes.autoenablesItems=NO;
    routes.delegate=self;
    _car=action(routes,self,@selector(findCar:),@"Parked Halden",@"car");
    _cancel=action(routes,self,@selector(cancelRoute:),@"Clear Route",@"xmark.circle");
    auto place=^(NSString* title,NSString* symbol,float x,float y) {
        NSMenuItem* item=action(routes,self,@selector(route:),title,symbol);
        item.representedObject=[NSValue valueWithPoint:NSMakePoint(x,y)];
    };
    // The same city coordinates as CityPlace in the native game. Navigation
    // handles finding the nearest road and the last walk to each landmark.
    section(routes,@"Harbour Street");
    place(@"The Marlow",@"theatermasks",0,-2.4);
    place(@"Maya’s Door by the Bakery",@"house",-8.6,-25.6);
    place(@"The Quay",@"water.waves",-2,-25.6);
    place(@"Ferry Pier",@"ferry",-140,-25.6);
    place(@"Fish Quay",@"fish",110,-25.6);
    place(@"The Lighthouse",@"light.beacon.max",249,20.8);
    section(routes,@"In Town");
    place(@"Bell Street Market",@"basket",54.6,26);
    place(@"The Flatiron",@"clock",26,69.1);
    place(@"Lantern Arcade",@"storefront",94,69.1);
    place(@"Harbor TV",@"antenna.radiowaves.left.and.right",13.4,103.8);
    place(@"Bus Station",@"bus",-69,69.1);
    place(@"The Old Cannery",@"building.2",-282.9,70);
    place(@"Coast Row",@"sun.horizon",215.2,20.5);
    section(routes,@"Uphill");
    place(@"St Brannoc’s Hospital",@"cross.case",-143,158.3);
    place(@"The Gardens",@"leaf",-8,158.3);
    place(@"The Meridian Hotel",@"bed.double",107.7,182.3);
    place(@"The Reservoir",@"drop",-8,243.1);
    place(@"Signal Hill Lookout",@"mountain.2",-95.9,389.3);
    if(!NSApp.mainMenu) NSApp.mainMenu=bar;
    [self refresh:MarlowGetState()];
    [self menuNeedsUpdate:menu];
}

- (void)refresh:(MarlowState)value {
    // Avoid generating strings and relaying out menu rows every frame.
    _state=value;
}

- (void)menuNeedsUpdate:(NSMenu*)menu {
    const MarlowState& s=_state;
    NSString* street=[[NSString alloc] initWithBytes:s.street length:strnlen(s.street,sizeof s.street)
                                            encoding:NSUTF8StringEncoding];
    if(street.length==0) street=@"Marlow";
    _status.title=s.driving ? [NSString stringWithFormat:@"%@  ·  %.0f km/h",street,std::abs(s.speedKmh)] : street;
    _enter.title=s.driving ? @"Get Out":@"Get In";
    _enter.enabled=!s.mapOpen && (s.driving ? s.canLeave:s.canEnter);
    _enter.toolTip=s.driving ? @"Stop before getting out.":@"Walk up to the Halden.";
    _camera.enabled=_radio.enabled=s.driving && !s.mapOpen && !s.modal;
    _map.enabled=!s.modal && !s.indoors;
    _reset.enabled=!s.modal;
    _reset.title=s.story ? @"Reload Checkpoint":@"Put the Car Back on the Road";
    _camera.title=s.view==0 ? @"Switch to Cabin":s.view==1 ? @"Switch to Bonnet":@"Switch to Chase Camera";
    _radio.title=s.station==0 ? @"Tune to Slack Water  ·  91.4 FM":
                 s.station==1 ? @"Tune to After Hours  ·  103.9 FM":@"Turn Off Radio";
    _map.title=s.mapOpen ? @"Hide Map":@"Show Map";
    _ultra.state=s.ultra ? NSControlStateValueOn:NSControlStateValueOff;
    _car.enabled=!s.driving;
    _cancel.enabled=s.waypointMetres>0;
}

- (void)menuWillOpen:(NSMenu*)menu {
    // AppKit tracks menus in a nested run loop and can consume key-up events.
    MarlowClearInput();
}

- (void)quality:(NSMenuItem*)sender { MarlowInput(MarlowQuality,_state.ultra ? 0:1); }
- (void)performAction:(NSMenuItem*)sender { MarlowInput((MarlowAction)sender.tag,1); }
- (void)findCar:(NSMenuItem*)sender { MarlowDestination(_state.carX,_state.carY); }
- (void)route:(NSMenuItem*)sender {
    NSPoint p=[(NSValue*)sender.representedObject pointValue];
    MarlowDestination((float)p.x,(float)p.y);
}
- (void)cancelRoute:(NSMenuItem*)sender { MarlowDestination(NAN,NAN); }

- (void)remove {
    _drive.submenu.delegate=nil;
    _navigate.submenu.delegate=nil;
    [_drive.menu removeItem:_drive];
    [_navigate.menu removeItem:_navigate];
    if(_application) [_application.menu removeItem:_application];
}
@end

// Menu-item targets and delegates are weak. Retain the controller for exactly
// the lifetime of the installed menus on the application thread.
static MRDriveMenus* nativeMenus;
void MarlowInstallControls() {
    if(nativeMenus) return;
    nativeMenus=[[MRDriveMenus alloc] init];
    [nativeMenus install];
}
void MarlowRefreshControls(MarlowState state) { [nativeMenus refresh:state]; }
void MarlowRemoveControls() {
    [nativeMenus remove];
    nativeMenus=nil;
}
#endif
