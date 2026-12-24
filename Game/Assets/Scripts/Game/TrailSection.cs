using UnityEngine;

namespace OttieRun
{
    /// <summary>
    /// One reusable 16 m piece of the grove. It can show any tile, and draws fewer leaves and simpler
    /// roots the further off it stands.
    /// </summary>
    public sealed class TrailSection : MonoBehaviour
    {
        [SerializeField] Transform box;     // Opens the packed points up to their real size
        [SerializeField] MeshFilter[] leaves, backLeaves;
        [SerializeField] MeshFilter solid, backSolid, bank, trail, beams;
        [Tooltip("Leaf, plain, bark, cap, bank and trail. The second set also fades into the horizon.")]
        [SerializeField] Material[] near, far;

        // How far the camera must be from a tile for its lighter shapes. see_grove_game.swift uses
        // the same distances to find what can be seen.
        const float Middle = 14, Far = 40;

        Renderer[] looks;
        GrovePiece piece;
        int level = -1;
        bool distant, back;

        public Scenery Kind { get; private set; }

        /// <summary>Share of the leaves to draw at a distance. GROVE_SHARE in Grove.hlsl holds the same line.</summary>
        public static float Share(float away, float leaves) => Mathf.Clamp(1 - (away - 14) / 40, 0.12f, 1) * leaves;

        // Where each part of the leaves starts, as pack_grove_game.py cut them.
        static readonly float[] Parts = { 0, 0.07f, 0.22f, 0.52f };

        public void Fill(Scenery kind, GrovePiece piece)
        {
            (Kind, this.piece) = (kind, piece);
            box.localPosition = piece.low;
            box.localScale = piece.size;
            for (var i = 0; i < leaves.Length; i++)
            {
                leaves[i].sharedMesh = piece.leaves[i];
                backLeaves[i].sharedMesh = piece.backLeaves[i];
            }
            backSolid.sharedMesh = piece.backSolid;
            trail.sharedMesh = piece.trail;
            beams.sharedMesh = piece.beams;
            level = -1;
            back = true;
            LookBack(false);
        }

        /// <summary>Choose what to draw for a camera this far from the near edge of the tile.</summary>
        public void Show(float away, bool lookBack, float share)
        {
            // Everything stays full while the opening view swings around.
            var wanted = lookBack || away < Middle ? 0 : away < Far ? 1 : 2;
            if (wanted != level)
            {
                level = wanted;
                solid.sharedMesh = piece.solids[level];
                bank.sharedMesh = piece.banks[level];
            }
            for (var i = 0; i < leaves.Length; i++)
            {
                if (leaves[i].sharedMesh == null) continue;
                // Leaves hang past the edges of their tile, and the shader starts them a little early.
                var box = leaves[i].sharedMesh.bounds;
                var front = away + piece.low.z + box.min.z * piece.size.z;
                var behind = -(away + piece.low.z + box.max.z * piece.size.z);
                On(leaves[i], Share(Mathf.Max(0, front, behind), share) * 1.06f > Parts[i]);
            }
            var fades = away + (float)TrailView.Section > TrailView.FadeAhead || away < -TrailView.FadeBehind;
            if (fades != distant || looks == null) Paint(fades);
            LookBack(lookBack);
        }

        void LookBack(bool on)
        {
            if (on == back) return;
            back = on;
            foreach (var part in backLeaves) On(part, on);
            On(backSolid, on);
        }

        static void On(MeshFilter part, bool on)
        {
            on &= part.sharedMesh != null;
            if (part.gameObject.activeSelf != on) part.gameObject.SetActive(on);
        }

        void Paint(bool fades)
        {
            distant = fades;
            looks ??= GetComponentsInChildren<Renderer>(true);
            var set = fades ? far : near;
            foreach (var part in leaves) part.GetComponent<Renderer>().sharedMaterial = set[0];
            foreach (var part in backLeaves) part.GetComponent<Renderer>().sharedMaterial = set[0];
            var three = new[] { set[1], set[2], set[3] };
            solid.GetComponent<Renderer>().sharedMaterials = three;
            backSolid.GetComponent<Renderer>().sharedMaterials = three;
            bank.GetComponent<Renderer>().sharedMaterial = set[4];
            trail.GetComponent<Renderer>().sharedMaterial = set[5];
        }
    }
}
