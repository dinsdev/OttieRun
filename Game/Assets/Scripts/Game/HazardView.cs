using UnityEngine;

namespace OttieRun
{
    /// <summary>One stand-in hazard that can turn see-through.</summary>
    public sealed class HazardView : MonoBehaviour
    {
        [SerializeField] Renderer[] parts;
        [SerializeField] Material[] solid;
        [SerializeField] Material[] faded;

        static readonly int BaseColor = Shader.PropertyToID("_BaseColor");
        MaterialPropertyBlock block;

        public Hazard Kind { get; set; }
        public int Lane { get; set; }
        public float Alpha { get; private set; } = 1;

        public void Fade(float alpha)
        {
            if (Mathf.Approximately(alpha, Alpha)) return;
            Alpha = alpha;
            block ??= new MaterialPropertyBlock();
            for (var i = 0; i < parts.Length; i++)
            {
                var clear = alpha >= 1;
                parts[i].sharedMaterial = clear ? solid[i] : faded[i];
                if (clear)
                {
                    parts[i].SetPropertyBlock(null);
                    continue;
                }
                var color = faded[i].color;
                color.a = alpha;
                block.SetColor(BaseColor, color);
                parts[i].SetPropertyBlock(block);
            }
        }
    }
}
