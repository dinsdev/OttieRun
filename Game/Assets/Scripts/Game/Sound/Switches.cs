using System;
using UnityEngine;

namespace OttieRun
{
    public enum Switch { Music, Sounds, Vibration }

    /// <summary>The three switches on the settings sign. All start on, and the phone remembers them.</summary>
    public static class Switches
    {
        /// <summary>Tests use their own names so they never touch the player's choices.</summary>
        public static string Key = "";

        public static bool On(Switch which) => PlayerPrefs.GetInt(Name(which), 1) != 0;

        public static void Set(Switch which, bool on)
        {
            PlayerPrefs.SetInt(Name(which), on ? 1 : 0);
            // Written at once, because iOS can end a suspended app without telling it.
            PlayerPrefs.Save();
        }

        public static void Forget()
        {
            foreach (Switch which in Enum.GetValues(typeof(Switch))) PlayerPrefs.DeleteKey(Name(which));
        }

        static string Name(Switch which) => Key + which.ToString().ToLowerInvariant();
    }
}
