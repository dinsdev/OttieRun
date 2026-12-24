using System;
using System.Collections.Generic;
using UnityEngine;

namespace OttieRun
{
    /// <summary>
    /// Moves the grove's 16 m tiles toward the camera so Ottie stays near the origin, and reuses each
    /// one once it is behind. It also tells the shaders which light belongs where.
    /// </summary>
    public sealed class TrailView : MonoBehaviour
    {
        public const double Section = 16;
        // Enough to fill the look back at Luna before the start.
        const double Behind = 64;
        // Tiles come and go out of sight, because by then they look like the horizon behind them.
        public const float FadeAhead = 92, GoneAhead = 113, FadeBehind = 48, GoneBehind = 66;

        [Tooltip("One piece for each Scenery value, in the same order.")]
        [SerializeField] GrovePiece[] pieces;
        [SerializeField] GroveMap map;
        [SerializeField] Texture2D front, wide;
        [SerializeField] TrailSection section;

        static readonly int Slices = Shader.PropertyToID("_GroveSlices"), Start = Shader.PropertyToID("_GroveStart"),
            Edge = Shader.PropertyToID("_GroveEdge"), Leaves = Shader.PropertyToID("_GroveLeaves"),
            Light = Shader.PropertyToID("_GroveLight"), Front = Shader.PropertyToID("_GroveFront"),
            Wide = Shader.PropertyToID("_GroveWide");

        readonly Stack<TrailSection> spare = new Stack<TrailSection>();
        readonly Queue<(int index, TrailSection view)> active = new Queue<(int index, TrailSection view)>();
        readonly float[] slices = new float[16];
        SceneryPlan plan;
        int next;

        public IReadOnlyCollection<(int index, TrailSection view)> Active => active;
        public GroveMap Map => map;
        /// <summary>Share of the leaves to draw. 1 is the full forest. For checks on the phone.</summary>
        public float Density { get; set; } = 1;

        public void Begin(SceneryPlan plan)
        {
            if (this.plan == null)
                foreach (var placed in GetComponentsInChildren<TrailSection>(true)) Store(placed);
            this.plan = plan;
            while (active.Count > 0) Store(active.Dequeue().view);
            next = (int)Math.Floor(-Behind / Section);
            Shader.SetGlobalTexture(Light, map.light);
            Shader.SetGlobalTexture(Front, front);
            Shader.SetGlobalTexture(Wide, wide);
            Shader.SetGlobalVector(Edge, new Vector4(FadeAhead, GoneAhead, FadeBehind, GoneBehind));
        }

        /// <summary>Place the tiles for a distance run and a camera this far behind Ottie.</summary>
        public void Show(double distance, float cameraZ, bool lookBack)
        {
            while (active.Count > 0 && (active.Peek().index + 1) * Section < distance - Behind)
                Store(active.Dequeue().view);
            if (active.Count == 0) next = Math.Max(next, (int)Math.Floor((distance - Behind) / Section));
            for (; next * Section < distance + HazardField.Ahead; next++)
                active.Enqueue((next, Take(plan[next])));
            var slot = 0;
            foreach (var (index, view) in active)
            {
                var z = (float)(index * Section - distance);
                if (slot == 0) Shader.SetGlobalFloat(Start, z);
                slices[slot++] = (float)view.Kind;
                view.transform.localPosition = new Vector3(0, 0, z);
                view.Show(z - cameraZ, lookBack, Density);
            }
            while (slot < slices.Length) slices[slot] = slices[slot++ - 1];
            Shader.SetGlobalFloatArray(Slices, slices);
            Shader.SetGlobalFloat(Leaves, Density);
        }

        TrailSection Take(Scenery kind)
        {
            var view = spare.Count > 0 ? spare.Pop() : Instantiate(section, transform);
            view.Fill(kind, pieces[(int)kind]);
            view.gameObject.SetActive(true);
            return view;
        }

        void Store(TrailSection view)
        {
            view.gameObject.SetActive(false);
            spare.Push(view);
        }
    }
}
