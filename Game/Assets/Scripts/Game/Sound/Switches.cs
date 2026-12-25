using System;
using UnityEngine;

namespace OttieRun
{
    public enum Switch { Music, Sounds, Vibration }

    /// <summary>The three switches on the settings sign. All start on, and the phone remembers them.</summary>
    public static class Switches
    {
        /// <summary>Tests use their own names so they never touch the player's choices.</summary>
        public static string Key { get => key; set => (key, known) = (value, null); }

        static string key = "";
        // They are asked for many times a frame, and the phone's own list is slow to read.
        static bool[] known;

        public static bool On(Switch which) => (known ??= Array.ConvertAll(All, each => PlayerPrefs.GetInt(Name(each), 1) != 0))[(int)which];

        static readonly Switch[] All = (Switch[])Enum.GetValues(typeof(Switch));

        public static void Set(Switch which, bool on)
        {
            known = null;
            PlayerPrefs.SetInt(Name(which), on ? 1 : 0);
            // Written at once, because iOS can end a suspended app without telling it.
            PlayerPrefs.Save();
        }

        public static void Forget()
        {
            known = null;
            foreach (var which in All) PlayerPrefs.DeleteKey(Name(which));
        }

        static string Name(Switch which) => key + which.ToString().ToLowerInvariant();
    }
}
