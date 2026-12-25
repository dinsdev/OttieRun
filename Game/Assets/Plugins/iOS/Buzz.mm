#import <AVFoundation/AVFoundation.h>
#import <CoreHaptics/CoreHaptics.h>
#import <UIKit/UIKit.h>

/// The vibrations of the game, and whether the player already listens to something. Buzz.cs calls this.
///
/// Every pattern is ready before the first run. The engine only plays vibration, so it never touches the
/// sound, the silent switch or the player's own music.
@interface OttieBuzzer : NSObject
@end

@implementation OttieBuzzer
{
    CHHapticEngine* _engine;
    NSArray<CHHapticPattern*>* _patterns;
    NSMutableArray<id<CHHapticPatternPlayer>>* _players;
    BOOL _running, _starting;
    int _waiting;
    NSTimeInterval _asked;
    BOOL _otherMusic;
    int _call;
}

+ (OttieBuzzer*)shared
{
    static OttieBuzzer* one;
    static dispatch_once_t once;
    dispatch_once(&once, ^{ one = [OttieBuzzer new]; });
    return one;
}

static CHHapticEvent* Knock(float strength, float edge, double at)
{
    return [[CHHapticEvent alloc] initWithEventType: CHHapticEventTypeHapticTransient parameters: @[
        [[CHHapticEventParameter alloc] initWithParameterID: CHHapticEventParameterIDHapticIntensity value: strength],
        [[CHHapticEventParameter alloc] initWithParameterID: CHHapticEventParameterIDHapticSharpness value: edge],
    ] relativeTime: at];
}

static CHHapticEvent* Hum(float strength, float edge, double at, double seconds)
{
    return [[CHHapticEvent alloc] initWithEventType: CHHapticEventTypeHapticContinuous parameters: @[
        [[CHHapticEventParameter alloc] initWithParameterID: CHHapticEventParameterIDHapticIntensity value: strength],
        [[CHHapticEventParameter alloc] initWithParameterID: CHHapticEventParameterIDHapticSharpness value: edge],
    ] relativeTime: at duration: seconds];
}

/// Points are pairs of seconds and strength.
static CHHapticPattern* Shape(NSArray<CHHapticEvent*>* events, NSArray<NSNumber*>* points)
{
    NSMutableArray* curve = [NSMutableArray new];
    for (NSUInteger i = 0; i + 1 < points.count; i += 2)
        [curve addObject: [[CHHapticParameterCurveControlPoint alloc] initWithRelativeTime: points[i].doubleValue value: points[i + 1].floatValue]];
    NSArray* curves = curve.count == 0 ? @[] : @[ [[CHHapticParameterCurve alloc]
        initWithParameterID: CHHapticDynamicParameterIDHapticIntensityControl controlPoints: curve relativeTime: 0] ];
    return [[CHHapticPattern alloc] initWithEvents: events parameterCurves: curves error: nil];
}

- (instancetype)init
{
    self = [super init];
    NSNotificationCenter* center = NSNotificationCenter.defaultCenter;
    [center addObserver: self selector: @selector(listen) name: AVAudioSessionSilenceSecondaryAudioHintNotification object: nil];
    [center addObserver: self selector: @selector(back) name: UIApplicationDidBecomeActiveNotification object: nil];
    // On the main thread, where the game asks for it.
    [center addObserverForName: AVAudioSessionInterruptionNotification object: nil queue: NSOperationQueue.mainQueue
        usingBlock: ^(NSNotification* note) { [[OttieBuzzer shared] call: note]; }];
    [self listen];
    if (!CHHapticEngine.capabilitiesForHardware.supportsHaptics)
        return self;

    // A soft purr is a low hum that beats about 25 times a second, like the cat's own.
    NSMutableArray* purr = [NSMutableArray new];
    [purr addObject: Hum(0.55, 0.05, 0, 1.5)];
    for (int i = 0; i < 36; i++)
        [purr addObject: Knock(0.35, 0.15, 0.04 * i)];
    // In the order of Shake in Noise.cs: Tap, Thud, Crash, Purr, Pats, Pass.
    _patterns = @[
        Shape(@[ Knock(0.55, 0.45, 0) ], @[]),
        Shape(@[ Knock(1, 0.35, 0), Hum(0.8, 0.15, 0.01, 0.14) ], @[ @0, @1, @0.04, @1, @0.15, @0 ]),
        Shape(@[ Knock(1, 0.2, 0), Hum(1, 0.05, 0.01, 0.38), Knock(0.7, 0.2, 0.14), Knock(0.45, 0.2, 0.27) ],
            @[ @0, @1, @0.1, @1, @0.39, @0 ]),
        Shape(purr, @[ @0, @0, @0.2, @1, @0.6, @0.8, @1.5, @0 ]),
        Shape(@[ Knock(0.5, 0.15, 0), Knock(0.38, 0.15, 0.17) ], @[]),
        Shape(@[ Hum(0.3, 0.05, 0, 0.7) ], @[ @0, @0, @0.35, @1, @0.7, @0 ]),
    ];
    [self build];
    return self;
}

- (void)build
{
    _engine = [[CHHapticEngine alloc] initAndReturnError: nil];
    _engine.playsHapticsOnly = YES;
    // It would take a moment to wake up again in the middle of a run.
    _engine.autoShutdownEnabled = NO;
    __weak OttieBuzzer* weak = self;
    _engine.stoppedHandler = ^(CHHapticEngineStoppedReason) {
        dispatch_async(dispatch_get_main_queue(), ^{ [weak stopped]; });
    };
    _engine.resetHandler = ^{
        dispatch_async(dispatch_get_main_queue(), ^{ [weak stopped]; [weak start: -1]; });
    };
}

- (void)stopped
{
    _running = NO;
    _players = nil;
}

/// Start without holding up a frame. Whatever was asked for meanwhile plays if it is still fresh.
- (void)start:(int)next
{
    if (_engine == nil)
        return;
    if (next >= 0)
        _asked = NSProcessInfo.processInfo.systemUptime;
    _waiting = next;
    if (_starting)
        return;
    _starting = YES;
    __weak OttieBuzzer* weak = self;
    [_engine startWithCompletionHandler: ^(NSError* error) {
        dispatch_async(dispatch_get_main_queue(), ^{ [weak started: error == nil]; });
    }];
}

- (void)started:(BOOL)worked
{
    _starting = NO;
    _running = worked;
    if (!worked)
        return;
    _players = [NSMutableArray new];
    for (CHHapticPattern* pattern in _patterns)
    {
        id<CHHapticPatternPlayer> player = [_engine createPlayerWithPattern: pattern error: nil];
        if (player == nil)
        {
            [self stopped];
            return;
        }
        [_players addObject: player];
    }
    if (_waiting >= 0 && NSProcessInfo.processInfo.systemUptime - _asked < 0.2)
        [self play: _waiting];
    _waiting = -1;
}

- (void)play:(int)which
{
    if (which < 0 || which >= (int)_patterns.count)
        return;
    if (!_running)
        [self start: which];
    else if (![_players[which] startAtTime: CHHapticTimeImmediate error: nil])
    {
        [self stopped];
        [self start: which];
    }
}

- (void)silence
{
    _waiting = -1;
    for (id<CHHapticPatternPlayer> player in _players)
        [player cancelAndReturnError: nil];
}

/// iOS stops the engine while the app is away.
- (void)back
{
    [self listen];
    if (!_running)
        [self start: -1];
}

/// A call takes the sound, even when it is only a banner over the running game.
- (void)call:(NSNotification*)note
{
    if ([note.userInfo[AVAudioSessionInterruptionTypeKey] unsignedIntegerValue] == AVAudioSessionInterruptionTypeBegan)
    {
        _call |= 1;
        return;
    }
    _call |= 2;
    [self back];
}

/// 1 when a call came since the last look, 2 when it ended, 3 for both.
- (int)news
{
    int news = _call;
    _call = 0;
    return news;
}

- (void)listen
{
    _otherMusic = AVAudioSession.sharedInstance.secondaryAudioShouldBeSilencedHint;
}

- (BOOL)otherMusic
{
    return _otherMusic;
}

@end

extern "C"
{
    void OttieBuzzPrepare(void) { [[OttieBuzzer shared] start: -1]; }
    void OttieBuzz(int which) { [[OttieBuzzer shared] play: which]; }
    void OttieBuzzStop(void) { [[OttieBuzzer shared] silence]; }
    int OttieCall(void) { return [[OttieBuzzer shared] news]; }
    bool OttieOtherMusic(void) { return [[OttieBuzzer shared] otherMusic]; }
}
