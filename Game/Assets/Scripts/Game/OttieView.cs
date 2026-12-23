using UnityEngine;

namespace OttieRun
{
    /// <summary>A simple stand-in for Ottie. It follows the simulation and never feeds back.</summary>
    public sealed class OttieView : MonoBehaviour
    {
        [SerializeField] Transform body;
        [SerializeField] Transform tail;
        [SerializeField] Renderer[] coat;

        const float StepRate = 5;       // Steps per second. The approved run has 24 frames a stride.
        const float Bob = 0.05f;
        const float SlideLean = -62;
        const float FlashTime = 0.45f;
        static readonly int BaseColor = Shader.PropertyToID("_BaseColor");
        static readonly Color Flash = new Color(1, 0.86f, 0.42f);
        MaterialPropertyBlock block;

        public void Show(RunSim sim, double ahead)
        {
            var time = sim.Tick / (float)RunSim.Rate + (float)ahead;
            var low = (float)sim.Low(ahead);
            var step = Mathf.Sin(time * StepRate * Mathf.PI);
            var bob = sim.Pose == Pose.Run ? Mathf.Abs(step) * Bob : 0;
            transform.localPosition = new Vector3(
                (float)sim.DrawnX(ahead), (float)sim.Lift(ahead) + bob, 0);

            // A hit wobbles and flashes. Steering and speed carry on underneath.
            var since = sim.LastHitTick < 0 ? FlashTime
                : time - sim.LastHitTick / (float)RunSim.Rate;
            var hurt = Mathf.Clamp01(1 - since / FlashTime);
            var lean = -(float)sim.SideSpeed * 1.4f + Mathf.Sin(since * 30) * 16 * hurt;
            body.localRotation = Quaternion.Euler(low * SlideLean + hurt * 14, 0, lean);
            tail.localRotation = Quaternion.Euler(0, step * 16, 0);

            block ??= new MaterialPropertyBlock();
            foreach (var part in coat)
            {
                if (hurt <= 0)
                {
                    part.SetPropertyBlock(null);
                    continue;
                }
                block.SetColor(BaseColor, Color.Lerp(part.sharedMaterial.color, Flash, hurt));
                part.SetPropertyBlock(block);
            }
        }
    }
}
