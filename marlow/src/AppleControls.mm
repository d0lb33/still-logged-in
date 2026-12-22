#import <TargetConditionals.h>
#if TARGET_OS_IOS
#import <UIKit/UIKit.h>
#import <QuartzCore/QuartzCore.h>
#include "sokol_app.h"
#include "MarlowBridge.h"

namespace {
UIColor* amber() { return [UIColor colorWithRed:1 green:.79 blue:.49 alpha:1]; }
UIColor* coral() { return [UIColor colorWithRed:1 green:.56 blue:.45 alpha:1]; }
void feedback(UIImpactFeedbackStyle style) {
    UIImpactFeedbackGenerator* generator=[[UIImpactFeedbackGenerator alloc] initWithStyle:style];
    [generator impactOccurred];
}
UIImage* symbol(NSString* name,CGFloat size) {
    UIImageSymbolConfiguration* config=[UIImageSymbolConfiguration configurationWithPointSize:size
                                                                                     weight:UIImageSymbolWeightSemibold];
    return [UIImage systemImageNamed:name withConfiguration:config];
}
}

// Keep the touch target stationary while the face springs under the finger. Each
// control tracks a single touch independently, leaving the other hand free to steer.
@interface MRPad : UIControl
@property(nonatomic,readonly) MarlowAction action;
@property(nonatomic,readonly) BOOL held;
@property(nonatomic,readonly) BOOL continuous;
- (instancetype)initWithAction:(MarlowAction)action icon:(NSString*)icon
                        title:(NSString*)title accessibility:(NSString*)description;
- (void)releaseInput;
- (void)setSymbol:(NSString*)symbol;
- (void)setTitle:(NSString*)title;
@end

@implementation MRPad {
    UIView* _face;
    UIImageView* _icon;
    UILabel* _label;
    CGFloat _size;
    BOOL _pedal;
    CAShapeLayer* _ring;
    NSTimer* _holdTimer;
}
- (instancetype)initWithAction:(MarlowAction)action icon:(NSString*)icon
                        title:(NSString*)title accessibility:(NSString*)description {
    self=[super initWithFrame:CGRectZero];
    if (!self) return nil;
    _action=action;
    _pedal=action==MarlowThrottle || action==MarlowBrake;
    _continuous=_pedal || action==MarlowHorn || action==MarlowHandbrake || action==MarlowRun;
    _size=_pedal ? 23 : action==MarlowReset ? 15 : 19;
    self.isAccessibilityElement=YES;
    self.accessibilityLabel=description;
    self.accessibilityTraits=UIAccessibilityTraitButton;
    self.exclusiveTouch=NO;
    self.layer.shadowColor=UIColor.blackColor.CGColor;
    self.layer.shadowOpacity=.24;
    self.layer.shadowRadius=5;
    self.layer.shadowOffset=CGSizeMake(0,2);
    _face=[[UIView alloc] init];
    _face.userInteractionEnabled=NO;
    _face.clipsToBounds=YES;
    _face.layer.borderWidth=1;
    _face.layer.cornerCurve=kCACornerCurveContinuous;
    [self addSubview:_face];

    UIVisualEffectView* blur=[[UIVisualEffectView alloc] initWithEffect:
        [UIBlurEffect effectWithStyle:UIBlurEffectStyleSystemUltraThinMaterialDark]];
    blur.frame=_face.bounds;
    blur.autoresizingMask=UIViewAutoresizingFlexibleWidth|UIViewAutoresizingFlexibleHeight;
    [_face addSubview:blur];

    _icon=[[UIImageView alloc] init];
    _icon.contentMode=UIViewContentModeCenter;
    [_face addSubview:_icon];
    [self setSymbol:icon];
    _label=[[UILabel alloc] init];
    _label.font=[UIFont systemFontOfSize:_pedal?10:14 weight:UIFontWeightSemibold];
    _label.textAlignment=NSTextAlignmentCenter;
    _label.adjustsFontSizeToFitWidth=YES;
    _label.minimumScaleFactor=.83;
    [_face addSubview:_label];
    [self setTitle:title];
    if (action==MarlowReset) {
        self.accessibilityHint=@"Hold to return to the Marlow";
        _ring=[CAShapeLayer layer];
        _ring.lineWidth=2.25;
        _ring.lineCap=kCALineCapRound;
        _ring.fillColor=UIColor.clearColor.CGColor;
        _ring.strokeColor=amber().CGColor;
        _ring.strokeEnd=0;
        [_face.layer addSublayer:_ring];
    }
    if (action==MarlowBrake) self.accessibilityHint=@"Hold at a stop to reverse";
    [self updateStyle];
    return self;
}
- (void)setSymbol:(NSString*)name {
    _icon.image=symbol(name,_size);
}
- (void)setTitle:(NSString*)title {
    if (_label.text==title || [_label.text isEqualToString:title]) return;
    _label.text=title;
    [self setNeedsLayout];
}
- (void)layoutSubviews {
    [super layoutSubviews];
    const CGFloat w=self.bounds.size.width, h=self.bounds.size.height;
    _face.bounds=self.bounds; _face.center=CGPointMake(w/2,h/2);
    _face.layer.cornerRadius=_pedal ? 21 : MIN(w,h)/2;
    self.layer.shadowPath=[UIBezierPath bezierPathWithRoundedRect:self.bounds
                                                    cornerRadius:_face.layer.cornerRadius].CGPath;
    if (_pedal) {
        _icon.frame=CGRectMake(0,h/2-24,w,29);
        _label.frame=CGRectMake(3,h/2+8,w-6,14);
    } else if (_label.text.length) {
        _icon.frame=CGRectMake(10,0,29,h);
        _label.frame=CGRectMake(42,0,w-54,h);
    } else _icon.frame=self.bounds;
    if (_ring) {
        _ring.frame=self.bounds;
        _ring.path=[UIBezierPath bezierPathWithArcCenter:CGPointMake(w/2,h/2) radius:w/2-3
            startAngle:-M_PI_2 endAngle:3*M_PI_2 clockwise:YES].CGPath;
    }
}
- (void)updateStyle {
    BOOL pressed=self.highlighted;
    BOOL action=_action==MarlowEnterExit || self.selected;
    UIColor* accent=(_action==MarlowBrake || _action==MarlowHandbrake) ? coral() : amber();
    UIColor* ink=(action || _pedal || pressed) ? accent : [UIColor colorWithWhite:1 alpha:.94];
    _icon.tintColor=_label.textColor=ink;
    _face.layer.borderColor=[ink colorWithAlphaComponent:pressed?.85:action?.56:_pedal?.34:.23].CGColor;
    _face.backgroundColor=pressed ? [accent colorWithAlphaComponent:.43] :
                          action ? [accent colorWithAlphaComponent:.21] : [UIColor colorWithWhite:.04 alpha:.46];
}
- (void)setSelected:(BOOL)value {
    if (self.selected==value) return;
    [super setSelected:value];
    [self updateStyle];
}
- (void)setHighlighted:(BOOL)value {
    if (self.highlighted==value) return;
    [super setHighlighted:value];
    [self updateStyle];
    [UIView animateWithDuration:UIAccessibilityIsReduceMotionEnabled()?0:value?.08:.21 delay:0
        usingSpringWithDamping:.76 initialSpringVelocity:0
        options:UIViewAnimationOptionAllowUserInteraction|UIViewAnimationOptionBeginFromCurrentState
        animations:^{ self->_face.transform=value ? CGAffineTransformMakeScale(.91,.91) : CGAffineTransformIdentity; }
        completion:nil];
}
- (void)setPressed:(BOOL)pressed {
    self.highlighted=pressed;
    if (!_continuous || _held==pressed) return;
    _held=pressed;
    MarlowInput(_action,pressed?1.f:0.f);
}
- (void)releaseInput {
    [self setPressed:NO];
    [_holdTimer invalidate]; _holdTimer=nil;
    [_ring removeAllAnimations];
}
- (void)setHidden:(BOOL)hidden {
    if (hidden && !self.hidden) [self releaseInput];
    [super setHidden:hidden];
}
- (BOOL)beginTracking:(UITouch*)touch withEvent:(UIEvent*)event {
    [self setPressed:YES];
    feedback(_pedal?UIImpactFeedbackStyleSoft:UIImpactFeedbackStyleLight);
    if (_action==MarlowReset) {
        // A stray thumb in the corner must never throw away the current drive.
        constexpr double hold=.85;
        CABasicAnimation* countdown=[CABasicAnimation animationWithKeyPath:@"strokeEnd"];
        countdown.fromValue=@0;
        countdown.toValue=@1;
        countdown.duration=hold;
        [_ring addAnimation:countdown forKey:@"reset"];
        __weak MRPad* weakSelf=self;
        _holdTimer=[NSTimer timerWithTimeInterval:hold repeats:NO block:^(NSTimer*) {
            MRPad* control=weakSelf;
            if (!control.highlighted || control.hidden) return;
            [control releaseInput];
            feedback(UIImpactFeedbackStyleRigid);
            MarlowInput(MarlowReset,1);
        }];
        [NSRunLoop.mainRunLoop addTimer:_holdTimer forMode:NSRunLoopCommonModes];
    }
    return YES;
}
- (BOOL)continueTracking:(UITouch*)touch withEvent:(UIEvent*)event {
    // Keep the pedal down through small thumb movements, but release when sliding away.
    CGFloat margin=_pedal ? 16:8;
    BOOL inside=CGRectContainsPoint(CGRectInset(self.bounds,-margin,-margin),[touch locationInView:self]);
    if (_action==MarlowReset && !inside) {
        [self releaseInput];
        return NO;
    }
    [self setPressed:inside && !self.hidden && !self.superview.hidden];
    return YES;
}
- (void)endTracking:(UITouch*)touch withEvent:(UIEvent*)event {
    BOOL activate=!_continuous && self.highlighted && _action!=MarlowReset && !self.hidden && !self.superview.hidden;
    [self releaseInput];
    if (activate) MarlowInput(_action,1);
}
- (void)cancelTrackingWithEvent:(UIEvent*)event {
    [self releaseInput];
}
- (BOOL)accessibilityActivate {
    if (_continuous) {
        [self setPressed:!_held];
        self.accessibilityValue=_held?@"Held":nil;
    } else MarlowInput(_action,1);
    return YES;
}
@end

@interface MRControls : UIView
- (void)refresh:(MarlowState)state;
- (void)releaseInputs;
@end

@implementation MRControls {
    MRPad *_reset, *_camera, *_radio, *_horn, *_enter, *_park, *_gas, *_brake, *_run;
    int _driving, _view, _station, _reverse;
}
- (instancetype)initWithFrame:(CGRect)frame {
    self=[super initWithFrame:frame];
    if (!self) return nil;
    self.autoresizingMask=UIViewAutoresizingFlexibleWidth|UIViewAutoresizingFlexibleHeight;
    _driving=_view=_station=_reverse=-1;
    _reset=[[MRPad alloc] initWithAction:MarlowReset icon:@"arrow.counterclockwise" title:nil accessibility:@"Reset"];
    _camera=[[MRPad alloc] initWithAction:MarlowCamera icon:@"camera.rotate.fill" title:nil accessibility:@"Change camera"];
    _radio=[[MRPad alloc] initWithAction:MarlowRadio icon:@"radio.fill" title:nil accessibility:@"Change station"];
    _horn=[[MRPad alloc] initWithAction:MarlowHorn icon:@"megaphone.fill" title:nil accessibility:@"Horn"];
    _enter=[[MRPad alloc] initWithAction:MarlowEnterExit icon:@"car.fill" title:@"Get in" accessibility:@"Get in"];
    _park=[[MRPad alloc] initWithAction:MarlowHandbrake icon:@"parkingsign.circle.fill" title:nil accessibility:@"Handbrake"];
    _gas=[[MRPad alloc] initWithAction:MarlowThrottle icon:@"chevron.up.2" title:@"GAS" accessibility:@"Accelerate"];
    _brake=[[MRPad alloc] initWithAction:MarlowBrake icon:@"chevron.down.2" title:@"BRAKE" accessibility:@"Brake and reverse"];
    _run=[[MRPad alloc] initWithAction:MarlowRun icon:@"figure.run" title:nil accessibility:@"Run"];
    for (MRPad* pad in @[_reset,_camera,_radio,_horn,_enter,_park,_gas,_brake,_run]) [self addSubview:pad];
    [NSNotificationCenter.defaultCenter addObserver:self selector:@selector(resigning:)
        name:UIApplicationWillResignActiveNotification object:nil];
    return self;
}
- (UIView*)hitTest:(CGPoint)point withEvent:(UIEvent*)event {
    UIView* view=[super hitTest:point withEvent:event];
    // The uncovered Metal view still gets stick, look and map touches.
    return view==self ? nil:view;
}
- (void)resigning:(NSNotification*)note { [self releaseInputs]; }
- (void)releaseInputs {
    for (MRPad* control in self.subviews) [control releaseInput];
}
- (void)safeAreaInsetsDidChange {
    [super safeAreaInsetsDidChange];
    [self setNeedsLayout];
}
- (void)layoutSubviews {
    [super layoutSubviews];
    CGRect safe=UIEdgeInsetsInsetRect(self.bounds,self.safeAreaInsets);
    const CGFloat top=CGRectGetMinY(safe)+10, right=CGRectGetMaxX(safe)-14;
    const CGFloat bottom=CGRectGetMaxY(safe)-16;
    const BOOL portrait=safe.size.height>safe.size.width;
    const BOOL compact=safe.size.height<335;
    const CGFloat button=44, pitch=button+8;
    // On a narrow display the four tools form a square clear of the map.
    _reset.frame=CGRectMake(right-button,top,button,button);
    _camera.frame=CGRectMake(right-pitch-button,top,button,button);
    _radio.frame=CGRectMake(right-button-(portrait?0:pitch*2),top+(portrait?pitch:0),button,button);
    _horn.frame=CGRectMake(right-button-(portrait?pitch:pitch*3),top+(portrait?pitch:0),button,button);
    const CGFloat pedalWidth=compact?57:64, gasHeight=compact?83:102;
    const CGFloat brakeWidth=compact?65:73, brakeHeight=compact?61:72;
    _gas.frame=CGRectMake(right-pedalWidth,bottom-gasHeight,pedalWidth,gasHeight);
    const CGFloat left=right-pedalWidth-12-brakeWidth;
    _brake.frame=CGRectMake(left,bottom-brakeHeight,brakeWidth,brakeHeight);
    _park.frame=CGRectMake(left+(brakeWidth-48)/2,bottom-brakeHeight-60,48,48);
    _run.frame=CGRectMake(right-56,bottom-56,56,56);
    if (_driving) {
        _enter.frame=portrait ? CGRectMake(right-104,bottom-brakeHeight-125,104,46)
                              : CGRectMake(left-120,bottom-46,104,46);
    } else _enter.frame=CGRectMake(right-116,bottom-121,116,50);
}
- (void)refresh:(MarlowState)state {
    if (state.mapOpen) {
        if (!self.hidden) { [self releaseInputs]; self.hidden=YES; }
        return;
    }
    self.hidden=NO;
    if (state.driving!=_driving) {
        [self releaseInputs];
        _driving=state.driving;
        _camera.hidden=_radio.hidden=_horn.hidden=_park.hidden=_gas.hidden=_brake.hidden=!_driving;
        _run.hidden=_driving;
        [_enter setTitle:_driving?@"Exit":@"Get in"];
        [_enter setSymbol:_driving?@"figure.walk":@"car.fill"];
        _enter.accessibilityLabel=_driving?@"Exit car":@"Get in";
        [self setNeedsLayout];
    }
    const BOOL hidden=_driving?!state.canLeave:!state.canEnter;
    if (_enter.hidden!=hidden) {
        _enter.hidden=hidden;
        if (!hidden && !UIAccessibilityIsReduceMotionEnabled()) {
            _enter.alpha=0;
            [UIView animateWithDuration:.18 delay:0 options:UIViewAnimationOptionAllowUserInteraction
                animations:^{ self->_enter.alpha=1; } completion:nil];
        }
    }
    if (_view!=state.view) {
        _view=state.view;
        _camera.accessibilityValue=_view==1?@"Cabin":_view==2?@"Hood":@"Chase";
    }
    if (_station!=state.station) {
        _station=state.station;
        _radio.selected=_station>0;
        _radio.accessibilityValue=_station==1?@"Slack Water":_station==2?@"After Hours":@"Off";
    }
    if (_reverse!=(state.gear<0)) {
        _reverse=state.gear<0;
        [_brake setTitle:_reverse?@"REV":@"BRAKE"];
        [_gas setTitle:_reverse?@"BRAKE":@"GAS"];
    }
}
@end

static MRControls* overlay;
void MarlowInstallControls(void) {
    UIWindow* window=(__bridge UIWindow*)sapp_ios_get_window();
    UIView* root=window.rootViewController.view;
    if (!root || overlay) return;
    overlay=[[MRControls alloc] initWithFrame:root.bounds];
    [root addSubview:overlay];
    [overlay refresh:MarlowGetState()];
}
void MarlowRefreshControls(MarlowState state) {
    if (!overlay) MarlowInstallControls();
    [overlay refresh:state];
}
void MarlowRemoveControls(void) {
    [overlay releaseInputs];
    [overlay removeFromSuperview];
    overlay=nil;
}
#endif
