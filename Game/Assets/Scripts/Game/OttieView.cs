using UnityEngine;

namespace OttieRun
{
    /// <summary>A simple stand-in for Ottie. It follows the simulation and never feeds back.</summary>
    public sealed class OttieView : MonoBehaviour
    {
        [SerializeField] Transform body;
        [SerializeField] Transform head;
        [SerializeField] Transform tail;
        [SerializeField] Renderer[] coat;

        const float StepRate = 5;       // Steps per second. The approved run has 24 frames a stride.
        const float Bob = 0.05f;
        const float SlideLean = -62;
        const float FlashTime = 0.45f;
        const float SettleTime = 0.22f; // From any pose to standing after the tag
        static readonly int BaseColor = Shader.PropertyToID("_BaseColor");
        static readonly Color Flash = new Color(1, 0.86f, 0.42f);
        MaterialPropertyBlock block;

        /// <summary>Waiting on the trail, with a look over the shoulder at Luna.</summary>
        public void ShowReady(float time)
        {
            transform.localPosition = Vector3.zero;
            body.localRotation = Quaternion.Euler(0, 0, Mathf.Sin(time * 1.8f) * 1.5f);
            // Three seconds of grin, then one of checking on Luna.
            var beat = Mathf.Repeat(time, 4.2f);
            var look = Mathf.SmoothStep(0, 1, (beat - 2) / 0.35f) * Mathf.SmoothStep(1, 0, (beat - 3.5f) / 0.35f);
            head.localRotation = Quaternion.Euler(0, Mathf.Lerp(22, -78, look), 0);
            tail.localRotation = Quaternion.Euler(0, Mathf.Sin(time * 2.2f) * 14, 0);
            Tint(0);
        }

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
            head.localRotation = Quaternion.identity;
            tail.localRotation = Quaternion.Euler(0, step * 16, 0);
            Tint(hurt);
        }

        /// <summary>Stopped where the second hit landed. He straightens up and turns to Luna.</summary>
        public void ShowTag(RunSim sim, float time)
        {
            var left = 1 - Mathf.SmoothStep(0, 1, time / SettleTime);
            transform.localPosition = new Vector3((float)sim.X, (float)sim.Lift() * left, 0);
            var dip = Mathf.Exp(-Mathf.Max(0, time - 0.35f) * 5) * Mathf.Clamp01((time - 0.3f) / 0.05f);
            var side = LunaView.Side((float)sim.X);
            body.localRotation = Quaternion.Euler(
                (float)sim.Low() * SlideLean * left + 14 * left, 0, -side * 9 * dip);
            var turn = Mathf.SmoothStep(0, 1, (time - 0.45f) / 0.3f);
            head.localRotation = Quaternion.Euler(0, side * 72 * turn, 0);
            tail.localRotation = Quaternion.Euler(0, Mathf.Sin(time * 14) * 20 * dip, 0);
            Tint(Mathf.Clamp01(1 - time / FlashTime));
        }

        void Tint(float flash)
        {
            block ??= new MaterialPropertyBlock();
            foreach (var part in coat)
            {
                if (flash <= 0)
                {
                    part.SetPropertyBlock(null);
                    continue;
                }
                block.SetColor(BaseColor, Color.Lerp(part.sharedMaterial.color, Flash, flash));
                part.SetPropertyBlock(block);
            }
        }
    }
}
