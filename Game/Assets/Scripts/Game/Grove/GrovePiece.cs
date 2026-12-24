using UnityEngine;

namespace OttieRun
{
    /// <summary>
    /// The meshes of one 16 m tile or one obstacle, already lit in Blender. A boulder turns, so it
    /// keeps its colors and its shader lights it. GroveImporter makes a piece from a .grove file. Tile points are packed into a unit box that Low and Size open up again.
    /// </summary>
    public sealed class GrovePiece : ScriptableObject
    {
        public Vector3 low, size;
        [Tooltip("Loose leaves in four parts. Distant tiles draw only the first ones.")]
        public Mesh[] leaves;
        [Tooltip("Leaves that only the look back before the first run can see.")]
        public Mesh[] backLeaves;
        [Tooltip("Roots, trunks, caps and stems, for tiles near, further off and far away.")]
        public Mesh[] solids;
        public Mesh backSolid;
        public Mesh[] banks;
        public Mesh trail, beams;
        [Tooltip("An obstacle near, further off and far away.")]
        public Mesh[] levels;
        [Tooltip("The sky an obstacle keeps off the ground around it, and the width of that picture in meters.")]
        public Texture2D under;
        public float underSize;
    }
}
