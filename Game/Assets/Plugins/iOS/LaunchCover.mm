#import "UnityAppController.h"
#import "UnityAppController+Rendering.h"
#import "UI/UnityView.h"
#import <sys/sysctl.h>

/// Seconds since iOS started the app. OTTIE_LAUNCH prints it, to time a cold launch.
static double SinceStart()
{
    struct kinfo_proc app;
    size_t size = sizeof(app);
    int which[] = { CTL_KERN, KERN_PROC, KERN_PROC_PID, getpid() };
    if (sysctl(which, 4, &app, &size, NULL, 0) != 0)
        return -1;
    struct timeval start = app.kp_proc.p_starttime;
    return NSDate.date.timeIntervalSince1970 - start.tv_sec - start.tv_usec / 1e6;
}

/// Keeps the splash up until Unity has really drawn. iOS drops its own copy as soon as the app has a
/// window, which is before Unity's first picture reaches the screen, and that gap would be black.
@interface OttieAppController : UnityAppController
@end

@implementation OttieAppController
{
    UIView* _cover;
    int _drawn;
}

- (void)preStartUnity
{
    [super preStartUnity];
    // The same storyboard that iOS just showed, so nothing can move.
    _cover = [[UIStoryboard storyboardWithName: @"LaunchScreen-iPhone" bundle: nil] instantiateInitialViewController].view;
    _cover.frame = self.unityView.bounds;
    [self.unityView addSubview: _cover];
}

- (void)repaint
{
    [super repaint];
    if (_cover == nil || self.engineLoadState < kUnityEngineLoadStateAppReady)
        return;
    // Unity takes turns with three pictures. To draw a fourth, it has to have shown one.
    if (++_drawn < 4)
        return;
    if (getenv("OTTIE_LAUNCH"))
        printf("LAUNCH loading screen after %.2f s\n", SinceStart());
    [_cover removeFromSuperview];
    _cover = nil;
}

@end

IMPL_APP_CONTROLLER_SUBCLASS(OttieAppController)
