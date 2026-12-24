#if UNITY_IOS && !UNITY_EDITOR
using System.Runtime.InteropServices;
#endif

namespace OttieRun
{
    /// <summary>
    /// The player's Reduce Motion setting. When Motion is true, keep tap lines solid and swap signs
    /// without movement. The honey still fills, since it shows progress.
    /// </summary>
    public static class Calm
    {
        /// <summary>Set by tests to try either way. Set it back to null to follow the iPhone.</summary>
        public static bool? Pretend;

        /// <summary>Asked fresh each time, since the player can change it while the game is open.</summary>
        public static bool Motion => Pretend ?? Asked;

#if UNITY_IOS && !UNITY_EDITOR
        static bool Asked => OttieReduceMotion();

        [DllImport("__Internal")]
        [return: MarshalAs(UnmanagedType.I1)]
        static extern bool OttieReduceMotion();
#else
        static bool Asked => false;
#endif
    }
}
