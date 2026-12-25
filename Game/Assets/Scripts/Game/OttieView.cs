using UnityEngine;

namespace OttieRun
{
    /// <summary>Draws Ottie where the simulation says he is. It never feeds back.</summary>
    public sealed class OttieView : MonoBehaviour
    {
        [SerializeField] ActorBody body;

        const float FlashTime = 0.3f;
        const float FromReady = 0.16f;      // Seconds to drop into the run
        const float Lean = 0.8f;            // Degrees for each meter a second sideways, without the dodge clip
        const float LeanTime = 0.07f;
        const float CrestFree = 3, CrestGive = 3;   // Degrees it swings freely, and the most beyond that
        // He idles for two seconds, then pushes up his glasses and looks back at Luna.
        const float ReadyFrom = 132, Shift = 30, Fps = 60;

        const float TurnLess = 0.85f;
        // In Blender's space, a little behind his shoulders.
        static readonly Vector3 BackAt = new Vector3(0, 0.27f, 0.53f);
        static readonly string[] Turning = { "DEF-Spine", "DEF-Chest", "DEF-Neck", "DEF-Head" };

        OttieMoves moves;
        ActorPose pose, ready, other;
        MoveSettings set;
        float readyAt, roll;
        float held, heldAt, letGo;      // Meters he is behind his place while he scrambles, and since when he catches up
        bool waiting;
        int back;

        public ActorBody Body => body;
        public OttieMoves Moves => moves;
        /// <summary>Where a small ball hangs on his back, as last drawn.</summary>
        public Vector3 Back => body.Place.MultiplyPoint3x4(body.Carry(back, BackAt));
        /// <summary>Meters he is drawn behind his place, because a blunt end holds him up.</summary>
        public float Held => held;
        /// <summary>Height of the ground under him, as last drawn.</summary>
        public float Floor { get; private set; }

        public void Begin(MoveSettings settings)
        {
            body.Load();
            moves = new OttieMoves(body.Motion, settings);
            back = body.Info.Bone("DEF-Chest");
            pose ??= new ActorPose(body.Info);
            ready ??= new ActorPose(body.Info);
            other ??= new ActorPose(body.Info);
            waiting = false;
            roll = 0;
            (set, held, heldAt, letGo) = (settings, 0, 0, Mathf.Infinity);
            body.Cut();
        }

        /// <summary>Waiting on the trail, with a look over the shoulder at Luna.</summary>
        public void ShowReady(float time, float seconds)
        {
            (waiting, readyAt) = (true, time);
            Ready(time, pose);
            transform.localPosition = Vector3.zero;
            (body.Flash, body.Slope) = (0, 0);
            Comb(pose);
            body.Draw(pose, Vector3.zero, 0, 0, seconds, 0);
        }

        /// <summary>Idle and Ready take turns.</summary>
        void Ready(float time, ActorPose into)
        {
            Clip idle = body.Info.Clip("Idle"), look = body.Info.Clip("Ready");
            var frame = Mathf.Repeat(ReadyFrom + time * Fps, idle.frames + look.frames);
            var since = frame - idle.frames;
            if (since < 0) body.Motion.Sample(idle, frame, false, into);
            else
            {
                // The clip looks back over his right shoulder. Luna waits behind his left, so it is
                // mirrored, and he shifts his weight across at each end.
                body.Motion.Sample(look, since, true, into);
                // The clip turns so far that the camera would see only the back of his head. This
                // much less of a turn keeps his grin and the wink in view while his eyes find her.
                foreach (var name in Turning)
                {
                    var bone = body.Info.Bone(name);
                    var q = into.Turn[bone];
                    var twist = Mathf.DeltaAngle(0, 2 * Mathf.Atan2(q.z, q.w) * Mathf.Rad2Deg);
                    into.Bend(bone, 0, 0, -twist * TurnLess);
                }
                // Mirrored, he would wink with the eye behind the far lens.
                for (int i = 0, half = body.Info.blink.Length / 2; i < half; i++)
                {
                    int one = body.Info.blink[i], two = body.Info.blink[i + half];
                    (into.Shapes[one], into.Shapes[two]) = (into.Shapes[two], into.Shapes[one]);
                }
                var over = Mathf.Min(since, look.frames - since) / Shift;
                if (over < 1)
                {
                    body.Motion.Sample(idle, since < Shift ? since : idle.frames - (look.frames - since), false, other);
                    into.Mix(other, 1 - Mathf.SmoothStep(0, 1, over));
                }
            }
            into.Root = Vector3.zero;
        }

        public void Show(RunSim sim, double ahead, float seconds)
        {
            var time = sim.PlayTime(ahead);
            moves.Follow(sim, time);
            moves.Pose(time, pose);
            if (waiting && time < FromReady)
            {
                // He leaves from whatever he was doing when the tap came.
                Ready(readyAt + (float)time, ready);
                pose.Mix(ready, 1 - Mathf.SmoothStep(0, 1, (float)time / FromReady));
            }
            else waiting = false;
            // A hit flashes. Steering and speed carry on underneath.
            var since = sim.LastHitTick < 0 ? FlashTime : (float)(time - (double)sim.LastHitTick / RunSim.Rate);
            body.Flash = Mathf.Clamp01(1 - since / FlashTime);
            var lean = moves.Free ? -(float)sim.SideSpeed * Lean : 0;
            roll = Mathf.Lerp(lean, roll, Mathf.Exp(-seconds / LeanTime));
            var (x, floor, distance) = (sim.DrawnX(ahead), sim.Floor(ahead), sim.Distance(ahead));
            Hold(sim, distance, sim.Lift(ahead), (float)time);
            // His feet take the slope of a ramp while they are on it.
            var slope = sim.Course.LogCount == 0 ? 0 : (float)(sim.Course.Slope(set, x, distance, 0.3) * Mathf.Clamp01((float)(1 - (sim.Lift(ahead) - sim.Course.Ground(set, x, distance)) / 0.3)));
            if (sim.Course.LogCount > 0) x = Bark.Clear(sim.Course, set, x, sim.Lift(ahead), distance, Berth);
            Place((float)x, (float)floor, slope, roll, seconds, (float)sim.Speed(ahead));
        }

        // How far the middle of his body stays from the middle of a log he bumps into, and his toes from his middle. On
        // his belly his paws are in front.
        const float Berth = 1.25f, Toes = 0.30f, Paws = 0.75f;
        const float Catch = 0.4f;           // Seconds until he is back in his place after a scramble

        /// <summary>
        /// The run does not slow down for a blunt end. In the picture it stops him for a moment, or he would
        /// go up through the wood. Then he catches up.
        /// </summary>
        void Hold(RunSim sim, double distance, double lift, float time)
        {
            if (sim.Scrambles is double face)
            {
                if (lift < 0.9 * set.BigLog.Height)
                {
                    held = heldAt = Mathf.Max(0, (float)(distance - face) + (moves.Lies ? Paws : Toes));
                    letGo = time;
                    return;
                }
            }
            held = heldAt * (1 - Mathf.SmoothStep(0, 1, (time - letGo) / Catch));
        }

        /// <summary>The second hit has landed. He runs on until the pat, brakes and turns to Luna.</summary>
        public void ShowTag(RunSim sim, float sinceHit, float seconds)
        {
            var time = sim.PlayTime(sinceHit);
            var before = moves.Braking(Mathf.Max(0, sinceHit - seconds));
            moves.Follow(sim, time);
            moves.Pose(time, pose);
            body.Flash = Mathf.Clamp01(1 - sinceHit / FlashTime);
            var speed = seconds > 0 ? (moves.Braking(sinceHit) - before) / seconds : 0;
            roll *= Mathf.Exp(-seconds / LeanTime);
            var (spot, course) = (moves.Spot, sim.Course);
            var distance = sim.Distance() + moves.Braking(sinceHit);
            var aside = Mathf.SmoothStep((float)sim.X, spot.X, Mathf.Clamp01(sinceHit / (float)OttieMoves.TagDelay));
            float floor, slope = 0;
            if (spot.Climbs)
            {
                // The run stopped at the first touch. The scramble goes on to the top.
                floor = Mathf.SmoothStep((float)sim.Lift(), spot.Floor, sinceHit / (float)set.BigLog.ClimbTime);
                if (floor < 0.9f * spot.Floor)
                {
                    held = heldAt = Mathf.Max(0, (float)(distance - (sim.Scrambles ?? distance)) + Toes);
                    letGo = sinceHit;
                }
                else held = heldAt * (1 - Mathf.SmoothStep(0, 1, (sinceHit - letGo) / Mathf.Max(0.05f, (float)OttieMoves.TagDelay - letGo)));
            }
            else
            {
                held *= Mathf.Exp(-seconds / 0.1f);
                floor = TagFloor(sim, spot, distance, sinceHit);
                if (spot.Floor > 0) slope = (float)course.Slope(set, spot.X, distance, 0.3);
            }
            Place(aside, floor, slope, roll, seconds, speed);
        }

        /// <summary>The ground while he brakes. He keeps to the log he stops on, and otherwise drops to the trail.</summary>
        float TagFloor(RunSim sim, TagSpot spot, double distance, float sinceHit)
        {
            var from = (float)sim.Floor();
            if (spot.Floor > 0)
            {
                var ground = (float)sim.Course.Ground(set, spot.X, distance);
                return Mathf.Lerp(from, ground, Mathf.Clamp01(sinceHit / 0.1f + (from >= ground - 0.06f ? 1 : 0)));
            }
            var part = Mathf.Clamp01(sinceHit / (float)OttieMoves.TagDelay);
            return from * (1 - part * part);
        }

        /// <summary>His crest may not swing so far that its lower tufts sink into his head.</summary>
        void Comb(ActorPose pose)
        {
            var crest = body.Info.Bone("DEF-Crest");
            var q = pose.Turn[crest];
            var pitch = Mathf.DeltaAngle(0, 2 * Mathf.Atan2(q.x, q.w) * Mathf.Rad2Deg);
            var over = Mathf.Abs(pitch) - CrestFree;
            if (over <= 0) return;
            var kept = CrestFree + CrestGive * (1 - Mathf.Exp(-over / CrestGive));
            pose.Bend(crest, Mathf.Sign(pitch) * kept - pitch, 0, 0);
        }

        void Place(float x, float floor, float slope, float roll, float seconds, float speed)
        {
            Comb(pose);
            Floor = floor;
            transform.localPosition = new Vector3(x, floor + pose.Root.z, -held);
            body.Slope = slope;
            body.Draw(pose, new Vector3(x, floor, -held), 0, roll, seconds, speed);
        }
    }
}
