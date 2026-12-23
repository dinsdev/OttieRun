using UnityEngine;

namespace OttieRun
{
    /// <summary>
    /// A simple stand-in for Luna. The chase rules say whether she is close. This only draws
    /// her there, on the line Ottie has just run.
    /// </summary>
    public sealed class LunaView : MonoBehaviour
    {
        [SerializeField] Transform body, head, tail, front, back, paw;

        const float Waiting = -2.7f, Aside = -2.2f, WaitingTurn = 30;   // Off his shoulder before the start
        const float Far = -10, Close = -2.3f;           // Meters behind Ottie while running
        const float CatchUp = 0.45f, DropBack = 1.3f;   // Seconds to cover that
        const float TagTime = 0.35f;                    // From the second hit to the paw on his shoulder
        const float BoundRate = 2.3f;                   // Bounds a second
        // She stays low and a little inside his line, so his feet and the next row stay clear.
        const float Inside = 0.88f, LiftShare = 0.08f;

        float z = Far, aside;

        /// <summary>How far behind Ottie she is drawn, in meters.</summary>
        public float Behind => -transform.localPosition.z;
        public bool Shown => gameObject.activeSelf;

        /// <summary>Back to the start, out of sight or crouching for the opening.</summary>
        public void Begin(bool waiting)
        {
            z = waiting ? Waiting : Far;
            aside = waiting ? Aside : 0;
            Pose(0, 0);
            paw.localRotation = Quaternion.identity;
            gameObject.SetActive(waiting);
        }

        public void ShowReady(float time)
        {
            // Low at the front, hips up and wiggling.
            transform.localPosition = new Vector3(Aside, 0, Waiting);
            transform.localRotation = Quaternion.Euler(0, WaitingTurn, 0);
            Pose(9, 0);
            body.localRotation *= Quaternion.Euler(0, Mathf.Sin(time * 9) * 3 * Mathf.Clamp01(Mathf.Sin(time * 1.6f) * 3), 0);
            tail.localRotation = Quaternion.Euler(-35, Mathf.Sin(time * 2.4f) * 28, 0);
        }

        public void ShowRun(RunSession run, double ahead, float seconds)
        {
            var close = run.Chase != null && run.Chase.Close;
            z = Mathf.MoveTowards(z, close ? Close : Far, (Close - Far) / (close ? CatchUp : DropBack) * seconds);
            aside = Mathf.MoveTowards(aside, 0, seconds * 3);
            var shown = close || z > Far;
            if (gameObject.activeSelf != shown) gameObject.SetActive(shown);
            if (!shown) return;
            var (x, lift) = Past(run.Sim, ahead);
            var time = run.Sim.Tick / (float)RunSim.Rate + (float)ahead;
            var bound = Mathf.Sin(time * BoundRate * 2 * Mathf.PI);
            transform.localPosition = new Vector3(x + aside, lift + Mathf.Max(0, bound) * 0.03f, z);
            transform.localRotation = Quaternion.Euler(0, WaitingTurn * aside / Aside, 0);
            Pose(bound * 3, bound * 38);
            tail.localRotation = Quaternion.Euler(-20 + bound * 10, bound * 8, 0);
        }

        /// <summary>Where Ottie was when he passed the spot she is on now.</summary>
        (float x, float lift) Past(RunSim sim, double ahead)
        {
            var ticks = -z / 8f * RunSim.Rate - (float)ahead * RunSim.Rate;
            var whole = Mathf.Max(0, Mathf.FloorToInt(ticks));
            var (nearX, nearLift) = sim.Past(whole);
            var (farX, farLift) = sim.Past(whole + 1);
            var part = Mathf.Clamp01(ticks - whole);
            return (Mathf.Lerp((float)nearX, (float)farX, part) * Inside,
                Mathf.Lerp((float)nearLift, (float)farLift, part) * LiftShare);
        }

        /// <summary>One bound to his side, then a paw on the shoulder.</summary>
        public void ShowTag(RunSim sim, float time)
        {
            gameObject.SetActive(true);
            var ottie = (float)sim.X;
            var side = Side(ottie);
            var t = Mathf.SmoothStep(0, 1, time / TagTime);
            var (x, _) = Past(sim, 0);
            transform.localPosition = new Vector3(
                Mathf.Lerp(x, ottie + side * 0.62f, t), Mathf.Sin(t * Mathf.PI) * 0.18f, Mathf.Lerp(z, -0.62f, t));
            transform.localRotation = Quaternion.Euler(0, -side * 24 * t, 0);
            Pose(-14 * t, 0);
            // The tap itself, then she rests it there.
            var tap = Mathf.Clamp01((time - TagTime * 0.6f) / 0.16f);
            var press = Mathf.Exp(-Mathf.Max(0, time - TagTime) * 7) * 8;
            paw.localRotation = Quaternion.Euler(-108 * tap + press, -side * 26 * tap, 0);
            tail.localRotation = Quaternion.Euler(-30, Mathf.Sin(time * 3) * 24, 0);
            head.localRotation = Quaternion.Euler(-6 * t, -side * 16 * t, 0);
        }

        /// <summary>1 to his right or -1 to his left. Always the side with more trail.</summary>
        public static int Side(float ottieX) => ottieX > 0.5f ? -1 : 1;

        void Pose(float pitch, float stride)
        {
            body.localRotation = Quaternion.Euler(pitch, 0, 0);
            head.localRotation = Quaternion.Euler(-pitch, 0, 0);
            front.localRotation = Quaternion.Euler(-stride, 0, 0);
            back.localRotation = Quaternion.Euler(stride, 0, 0);
        }
    }
}
