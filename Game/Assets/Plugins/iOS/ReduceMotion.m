#import <UIKit/UIKit.h>

/// Whether the player turned on Reduce Motion in the iPhone's settings. Calm.cs reads it.
bool OttieReduceMotion(void)
{
    return UIAccessibilityIsReduceMotionEnabled();
}
