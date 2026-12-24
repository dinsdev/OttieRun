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
        static readonly string[] Turning = { "DEF-Spine", "DEF-Chest", "DEF-Neck", "DEF-Head" };

        OttieMoves moves;
        ActorPose pose, ready, other;
        float readyAt, roll;
        bool waiting;

        public ActorBody Body => body;
        public OttieMoves Moves => moves;

        public void Begin(MoveSettings settings, Pace pace)
        {
            body.Load();
            moves = new OttieMoves(body.Motion, settings, pace);
            pose ??= new ActorPose(body.Info);
            ready ??= new ActorPose(body.Info);
            other ??= new ActorPose(body.Info);
            waiting = false;
            roll = 0;
            body.Cut();
        }

        /// <summary>Waiting on the trail, with a look over the shoulder at Luna.</summary>
        public void ShowReady(float time, float seconds)
        {
            (waiting, readyAt) = (true, time);
            Ready(time, pose);
            transform.localPosition = Vector3.zero;
            body.Flash = 0;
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
            var time = (double)sim.Tick / RunSim.Rate + ahead;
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
            Place((float)sim.DrawnX(ahead), roll, seconds, (float)sim.Speed(ahead));
        }

        /// <summary>The second hit has landed. He runs on until the pat, brakes and turns to Luna.</summary>
        public void ShowTag(RunSim sim, float sinceHit, float seconds)
        {
            var time = (double)sim.Tick / RunSim.Rate + sinceHit;
            var before = moves.Braking(Mathf.Max(0, sinceHit - seconds));
            moves.Follow(sim, time);
            moves.Pose(time, pose);
            body.Flash = Mathf.Clamp01(1 - sinceHit / FlashTime);
            var speed = seconds > 0 ? (moves.Braking(sinceHit) - before) / seconds : 0;
            roll *= Mathf.Exp(-seconds / LeanTime);
            Place((float)sim.X, roll, seconds, speed);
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

        void Place(float x, float roll, float seconds, float speed)
        {
            Comb(pose);
            transform.localPosition = new Vector3(x, pose.Root.z, 0);
            body.Draw(pose, new Vector3(x, 0, 0), 0, roll, seconds, speed);
        }
    }
}
