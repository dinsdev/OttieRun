using UnityEngine;

namespace OttieRun
{
    /// <summary>
    /// Draws Luna. The chase rules say whether she is close. This only shows her there, on the
    /// line Ottie has just run.
    /// </summary>
    public sealed class LunaView : MonoBehaviour
    {
        [SerializeField] ActorBody body;

        const float Waiting = -2.7f, Aside = -2.2f, WaitingTurn = 30;   // Off his shoulder before the start
        const float Far = -10, Close = -2.38f;          // Meters behind Ottie while running
        const float CatchUp = 0.45f, DropBack = 1.3f;   // Seconds to cover that
        const float Leaving = 1.25f;                    // From the tap until she is out of sight
        const float Speed = 8, Fps = 60;
        // She stays low and a little inside his line, so his feet and the next row stay clear.
        const float Inside = 0.88f, LiftShare = 0.08f;

        Clip idle, run, crouch, bound, tag;
        ActorPose pose, from;
        float z = Far, step, waited, left = -1;
        float x, yaw;       // As last drawn
        bool tagging;
        Vector3 start;

        /// <summary>How far behind Ottie she is drawn, in meters.</summary>
        public float Behind => -z;
        public bool Shown => gameObject.activeSelf;
        public ActorBody Body => body;

        /// <summary>Back to the start, out of sight or crouching for the opening.</summary>
        public void Begin(bool waiting)
        {
            body.Load();
            if (pose == null)
            {
                pose = new ActorPose(body.Info);
                from = new ActorPose(body.Info);
                (idle, run) = (body.Info.Clip("Idle"), body.Info.Clip("Run"));
                (crouch, bound, tag) = (body.Info.Clip("Crouch"), body.Info.Clip("Bound"), body.Info.Clip("Tag"));
            }
            z = waiting ? Waiting : Far;
            left = waiting ? 0 : -1;
            (step, waited, tagging) = (0, 0, false);
            body.Cut();
            gameObject.SetActive(waiting);
        }

        /// <summary>Low at the front, hips up and wiggling.</summary>
        public void ShowReady(float time, float seconds)
        {
            waited = time;
            body.Motion.Sample(crouch, time * Fps, false, pose);
            Place(Aside, 0, Waiting, WaitingTurn, 0, seconds, 0);
        }

        public void ShowRun(RunSession game, double ahead, float seconds)
        {
            if (left >= 0)
            {
                Spring(seconds);
                return;
            }
            var close = game.Chase != null && game.Chase.Close;
            var before = z;
            z = Mathf.MoveTowards(z, close ? Close : Far, (Close - Far) / (close ? CatchUp : DropBack) * seconds);
            var shown = close || z > Far;
            if (gameObject.activeSelf != shown)
            {
                gameObject.SetActive(shown);
                body.Cut();
            }
            if (!shown) return;
            // Her paws turn over as fast as she covers the ground.
            var speed = seconds > 0 ? Speed + (z - before) / seconds : Speed;
            step += Mathf.Clamp(speed / Speed, 0.4f, 1.8f) * seconds * Fps;
            body.Motion.Sample(run, step, false, pose);
            var (at, lift) = Past(game.Sim, ahead, 0);
            // She turns into a lane change over a tenth of a second instead of snapping.
            var side = (Past(game.Sim, ahead, -6).x - Past(game.Sim, ahead, 6).x) / 0.1f;
            Place(at, lift, z, Mathf.Clamp(side * 2.2f, -22, 22), -side * 0.7f, seconds, Speed);
        }

        /// <summary>
        /// The tap. She springs after him from the crouch, but he is away first and the view
        /// leaves her behind.
        /// </summary>
        void Spring(float seconds)
        {
            left += seconds;
            if (left >= Leaving)
            {
                (left, z) = (-1, Far);
                gameObject.SetActive(false);
                return;
            }
            var frame = left * Fps;
            var over = frame - bound.frames;
            if (over < 0) body.Motion.Sample(bound, frame, false, pose);
            else body.Motion.Sample(run, over, false, pose);
            pose.Root = Vector3.zero;
            // The bound starts from the first frame of the wiggle, so a tap in the middle of one is mixed in.
            body.Motion.Sample(crouch, (waited + left) * Fps, false, from);
            pose.Mix(from, 1 - Mathf.SmoothStep(0, 1, left / 0.15f));
            var way = body.Motion.Travel(bound, frame) + Mathf.Max(0, over) / Fps * Speed;
            var straight = Mathf.SmoothStep(0, 1, way / 3);
            z = Waiting + way - Speed * left;
            Place(Mathf.Lerp(Aside, -1.7f, straight), 0, z, WaitingTurn * (1 - straight), 0, seconds, Speed);
        }

        /// <summary>Where Ottie was when he passed the spot she is on now, give or take some steps.</summary>
        (float x, float lift) Past(RunSim sim, double ahead, float more)
        {
            var ticks = Mathf.Max(0, -z / Speed * RunSim.Rate - (float)ahead * RunSim.Rate + more);
            var whole = Mathf.FloorToInt(ticks);
            var (nearX, nearLift) = sim.Past(whole);
            var (farX, farLift) = sim.Past(whole + 1);
            var part = ticks - whole;
            return (Mathf.Lerp((float)nearX, (float)farX, part) * Inside,
                Mathf.Lerp((float)nearLift, (float)farLift, part) * LiftShare);
        }

        /// <summary>
        /// Her last bounds, the pat on his shoulder and all innocence afterwards. The clip says
        /// where she is beside him, so the paw lands where it did in Blender.
        /// </summary>
        public void ShowTag(RunSim sim, float sinceHit, float seconds)
        {
            var ottie = (float)sim.X;
            var mirror = Side(ottie) < 0;
            var frame = sinceHit * Fps;
            if (!tagging)
            {
                tagging = true;
                left = -1;
                gameObject.SetActive(true);
                body.Motion.Sample(tag, 0, mirror, pose);
                // In Unity her place beside him is the clip's root with both signs turned.
                start = new Vector3(x - ottie + pose.Root.x, yaw, z + pose.Root.y);
            }
            body.Motion.Sample(tag, frame, mirror, pose);
            var (root, turn) = (pose.Root, pose.Yaw);
            if (frame > tag.frames)
            {
                body.Motion.Sample(idle, frame - tag.frames, mirror, pose);
                (pose.Root, pose.Yaw) = (root, turn);
            }
            if (sinceHit < 0.1f)
            {
                body.Motion.Sample(run, step + frame, false, from);
                (from.Root, from.Yaw) = (root, turn);
                pose.Mix(from, 1 - Mathf.SmoothStep(0, 1, sinceHit / 0.1f));
            }
            // The clip starts straight behind him. She may be a little to one side or still catching up.
            var rest = 1 - Mathf.SmoothStep(0, 1, sinceHit / 0.3f);
            body.Draw(pose, new Vector3(ottie + start.x * rest, 0, start.z * rest), start.y * rest, 0, seconds, 0);
            transform.localPosition = Vector3.zero;
            z = body.Place.GetColumn(3).z;
        }

        /// <summary>1 to his right or -1 to his left. Always the side with more trail.</summary>
        public static int Side(float ottieX) => ottieX > 0.5f ? -1 : 1;

        void Place(float x, float lift, float z, float turn, float roll, float seconds, float speed)
        {
            (this.x, yaw) = (x, turn);
            pose.Root = Vector3.zero;
            pose.Yaw = 0;
            body.Draw(pose, new Vector3(x, lift, z), turn, roll, seconds, speed);
        }
    }
}
