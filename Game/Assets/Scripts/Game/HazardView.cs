using UnityEngine;

namespace OttieRun
{
    /// <summary>
    /// One obstacle from the Blender grove. It can turn see-through, and gets simpler with distance. A
    /// boulder also turns as it rolls and leaves a little dust.
    /// </summary>
    public sealed class HazardView : MonoBehaviour
    {
        [SerializeField] MeshFilter shape;
        [SerializeField] Renderer look, under;
        [SerializeField] Material solid, faded;
        [SerializeField] Mesh[] levels;
        [Tooltip("Only a boulder has it.")]
        [SerializeField] Renderer dust;

        const float Middle = 32, Far = 70;
        // Beyond this the dust is too small to see. It repeats after a long way, so a long run stays exact.
        const float DustFrom = 45, DustRepeats = 240;

        static readonly int Clear = Shader.PropertyToID("_Alpha"), Rolled = Shader.PropertyToID("_Rolled");
        MaterialPropertyBlock block;

        public Hazard Kind { get; set; }
        public int Lane { get; set; }
        public float Alpha { get; private set; } = 1;
        /// <summary>When it was knocked away by RunSim.PlayTime, or below zero. Then how far ahead of him it was, and which way it goes.</summary>
        public double Knocked { get; private set; } = -1;
        public float KnockedAt { get; private set; }
        public int Way { get; private set; }

        /// <summary>Pick the shape for a camera this many meters back.</summary>
        public void Show(float away)
        {
            var level = levels[away < Middle ? 0 : away < Far ? 1 : 2];
            if (shape.sharedMesh != level) shape.sharedMesh = level;
        }

        /// <summary>
        /// Turn it by the distance it has rolled, which is below zero before it meets Ottie, so the ground
        /// under it never slides. The other turn is where its markings start, so that no two look the same.
        /// </summary>
        public void Roll(double rolled, float radius, float start)
        {
            var angle = (float)(rolled / radius % (2 * System.Math.PI)) * Mathf.Rad2Deg;
            var turn = Quaternion.Euler(-angle, 0, 0) * Quaternion.Euler(0, start, 0);
            // The mesh stands on the ground and turns about its middle.
            var middle = Vector3.up * radius;
            shape.transform.SetLocalPositionAndRotation(middle - turn * middle, turn);
        }

        /// <summary>Dust for this many meters rolled since the start of the run. Strength is 1 while it rolls and 0 once it lies still.</summary>
        public void Dust(double rolled, float strength, float away)
        {
            dust.enabled = strength * Alpha > 0 && away < DustFrom;
            if (!dust.enabled) return;
            block ??= new MaterialPropertyBlock();
            block.SetFloat(Clear, strength * Alpha * Mathf.Clamp01((DustFrom - away) / 10));
            block.SetFloat(Rolled, (float)(rolled % DustRepeats));
            dust.SetPropertyBlock(block);
        }

        /// <summary>It is an obstacle again, with its feet on the ground.</summary>
        public void Stand()
        {
            Knocked = -1;
            transform.localRotation = Quaternion.identity;
            Fade(1);
            under.enabled = true;
        }

        public void Knock(double time, float ahead, int way) => (Knocked, KnockedAt, Way) = (time, ahead, way);

        /// <summary>In the air. It turns about its middle, which is this high when it stands. The patch under it stays behind.</summary>
        public void Fly(Vector3 at, Quaternion turn, float high, float alpha)
        {
            var middle = Vector3.up * high;
            transform.SetLocalPositionAndRotation(at + middle - turn * middle, turn);
            Fade(alpha);
            under.enabled = false;
            if (dust != null) dust.enabled = false;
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
