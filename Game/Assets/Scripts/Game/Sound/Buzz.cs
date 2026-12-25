using System;
#if UNITY_IOS && !UNITY_EDITOR
using System.Runtime.InteropServices;
#endif

namespace OttieRun
{
    /// <summary>What the iPhone's sound and vibration need from iOS. Buzz.mm has the other half.</summary>
    public static class Buzz
    {
        /// <summary>Raised for each vibration, for the checks.</summary>
        public static event Action<Shake> Felt;
        /// <summary>Set by tests to pretend the player listens to music of their own.</summary>
        public static bool? Pretend;

        /// <summary>Whether another app plays music. Ours leaves the room to it.</summary>
        public static bool OtherMusic => Pretend ?? Asked;

        public static void Play(Shake shake)
        {
            if (!Switches.On(Switch.Vibration)) return;
            Felt?.Invoke(shake);
#if UNITY_IOS && !UNITY_EDITOR
            OttieBuzz((int)shake);
#endif
        }

        /// <summary>Start the vibration motor behind the loading screen, so the first one is not late.</summary>
        public static void Prepare()
        {
#if UNITY_IOS && !UNITY_EDITOR
            OttieBuzzPrepare();
#endif
        }

        /// <summary>End whatever still vibrates.</summary>
        public static void Stop()
        {
#if UNITY_IOS && !UNITY_EDITOR
            OttieBuzzStop();
#endif
        }

#if UNITY_IOS && !UNITY_EDITOR
        static bool Asked => OttieOtherMusic();

        [DllImport("__Internal")] static extern void OttieBuzzPrepare();
        [DllImport("__Internal")] static extern void OttieBuzz(int shake);
        [DllImport("__Internal")] static extern void OttieBuzzStop();
        [DllImport("__Internal")]
        [return: MarshalAs(UnmanagedType.I1)]
        static extern bool OttieOtherMusic();
#else
        static bool Asked => false;
#endif
    }
}
