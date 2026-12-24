using UnityEngine;

namespace OttieRun
{
    /// <summary>
    /// The light on the trail in every tile, one layer each. Color is the sky's share and alpha is
    /// how much of the sun arrives. Obstacles and characters read it too.
    /// </summary>
    public sealed class GroveMap : ScriptableObject
    {
        public Texture2DArray light;
        [Tooltip("Tile names in layer order. They match the Scenery values.")]
        public string[] tiles;
        [Tooltip("The pairs that were lit side by side, as first>second.")]
        public string[] joins;
    }
}
