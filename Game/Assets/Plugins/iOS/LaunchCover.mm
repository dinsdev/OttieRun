#import "UnityAppController.h"
#import "UnityAppController+Rendering.h"
#import "UI/UnityView.h"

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
    [_cover removeFromSuperview];
    _cover = nil;
}

@end

IMPL_APP_CONTROLLER_SUBCLASS(OttieAppController)
