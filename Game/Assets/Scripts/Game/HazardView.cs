using UnityEngine;

namespace OttieRun
{
    /// <summary>One obstacle from the Blender grove. It can turn see-through, and gets simpler with distance.</summary>
    public sealed class HazardView : MonoBehaviour
    {
        [SerializeField] MeshFilter shape;
        [SerializeField] Renderer look, under;
        [SerializeField] Material solid, faded;
        [SerializeField] Mesh[] levels;

        const float Middle = 32, Far = 70;

        static readonly int Clear = Shader.PropertyToID("_Alpha");
        MaterialPropertyBlock block;

        public Hazard Kind { get; set; }
        public int Lane { get; set; }
        public float Alpha { get; private set; } = 1;

        /// <summary>Pick the shape for a camera this many meters back.</summary>
        public void Show(float away)
        {
            var level = levels[away < Middle ? 0 : away < Far ? 1 : 2];
            if (shape.sharedMesh != level) shape.sharedMesh = level;
        }

        public void Fade(float alpha)
        {
            if (Mathf.Approximately(alpha, Alpha)) return;
            Alpha = alpha;
            look.enabled = under.enabled = alpha > 0;
            look.sharedMaterial = alpha >= 1 ? solid : faded;
            if (alpha >= 1)
            {
                look.SetPropertyBlock(null);
                under.SetPropertyBlock(null);
                return;
            }
            block ??= new MaterialPropertyBlock();
            block.SetFloat(Clear, alpha);
            look.SetPropertyBlock(block);
            under.SetPropertyBlock(block);
        }
    }
}
