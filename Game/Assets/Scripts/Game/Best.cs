using UnityEngine;

namespace OttieRun
{
    /// <summary>The longest run on this device, in whole meters, and the most strawberries in one run. Kept in local storage only.</summary>
    public static class Best
    {
        /// <summary>Tests use their own key so they never touch a real best.</summary>
        public static string Key = "best-meters";
        /// <summary>The berries stand beside it. Nothing about the distance changes with them.</summary>
        static string BerryKey => Key == "best-meters" ? "best-berries" : Key + "-berries";

        public static int Meters => PlayerPrefs.GetInt(Key, 0);

        public static void Offer(int meters)
        {
            if (meters <= Meters) return;
            PlayerPrefs.SetInt(Key, meters);
            // Written at once, because iOS can end a suspended app without telling it.
            PlayerPrefs.Save();
        }

        public static int Berries => PlayerPrefs.GetInt(BerryKey, 0);

        public static void OfferBerries(int berries)
        {
            if (berries <= Berries) return;
            PlayerPrefs.SetInt(BerryKey, berries);
            PlayerPrefs.Save();
        }

        /// <summary>For tests and films, which have a key of their own.</summary>
        public static void Forget()
        {
            PlayerPrefs.DeleteKey(Key);
            PlayerPrefs.DeleteKey(BerryKey);
        }
    }
}
