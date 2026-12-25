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
        const float CatchUp = 0.6f, DropBack = 1.3f;    // Seconds to cover that
        const float BoundFrom = 14;                     // She is already coiled, so the leap starts close to the push
        // Seconds from the hit that a ball of yarn takes for him until she has had enough of the ball. She is there for
        // most of it, also when she was far behind.
        public const float Plays = 1.5f;
        // While she plays she comes forward and beside him, or the picture would only show her ears. She also turns toward
        // the ball, or it and her paw would be hidden behind her head. Meters, degrees and the seconds to get there. She
        // still has room behind him when he crosses to her side, and beside the next lane.
        const float Forward = 1.0f, Off = 0.7f, Facing = 28, Joins = 0.4f;
        // How far to her side the ball gets, and how far it stays from the middle of a trunk.
        const float Reaches = 0.65f, Trunk = 0.95f;
        // No further out than this from the middle of the trail, or the ball would be out of the picture.
        const float Edge = 0.35f;
        const float Leaving = 1.25f;                    // From the tap until she is out of sight
        const float Fps = 60;
        const float Stride = 8;                         // Meters a second that her run was made for
        // She stays low and a little inside his line, so his feet and the next row stay clear.
        const float Inside = 0.88f, LiftShare = 0.08f;
        // Seconds before a boulder is level with her that she starts to step out of its lane, and after it that she
        // comes back. Then how far she keeps from the middle of that lane, and how quickly she gets there.
        const float StepAside = 0.4f, StepBack = 0.17f, Berth = 1.25f, Quick = 0.08f;

        Clip idle, run, crouch, bound, tag, yarn;
        ActorPose pose, from;
        float z = Far, step, waited, left = -1;
        float x, yaw, roll, lift;   // As last drawn
        float aside, sideways;      // Meters she has stepped out of a boulder's way, and how fast
        float near;                 // 0 far behind and 1 on his heels
        float plays;                // 0 behind him and 1 beside him with the yarn
        float wide, widens;         // 1 beside him and 0 in his track, where there is a big log
        bool second;                // Her clip with the ball takes two strides, and this is the other one
        double covers;              // Meters a second over the ground
        System.Func<double, double> ground;
        // The ground under her, and how fast she drops when there is none.
        float floor, dropping;
        bool tagging;
        Vector3 start;
        float startYaw;
        float level;                // The ground under her during the tag

        /// <summary>The side she plays on. Toward the middle of the trail, where the camera sees her.</summary>
        public int Side { get; private set; } = -1;
        /// <summary>Where she stands on the ground, as last drawn. Ottie is at 0.</summary>
        public Vector3 At => new Vector3(x, floor, z);
        /// <summary>How far behind Ottie she is drawn, in meters.</summary>
        public float Behind => -z;
        /// <summary>The middle of the ball she bats, as last drawn, and its radius in meters.</summary>
        public Vector3 Ball { get; private set; }
        public const float BallSize = 0.27f;
        public bool Shown => gameObject.activeSelf;
        public ActorBody Body => body;
        public MoveSettings Settings { get; set; }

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
                yarn = body.Info.Clip("Yarn");
            }
            z = waiting ? Waiting : Far;
            left = waiting ? 0 : -1;
            (step, waited, tagging, near) = (0, 0, false, 0);
            (aside, sideways, plays, wide, widens) = (0, 0, 0, 1, 0);
            second = false;
            (floor, dropping) = (0, 0);
            body.Coat = ActorBody.Coats;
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
                Spring((float)game.Sim.Distance(ahead), seconds);
                return;
            }
            // A ball of yarn brings her close for a moment too, but it means no harm. The rules know nothing of it.
            var fooled = game.Chase is { Close: false, Fooled: >= 0 } && game.Sim.PlayTime(ahead) - game.Chase.Fooled / (double)RunSim.Rate < Plays;
            var close = fooled || game.Chase is { Close: true };
            if (fooled && plays == 0) (Side, wide, widens) = (game.Sim.X < -0.5 ? 1 : -1, 1, 0);
            plays = Mathf.MoveTowards(plays, fooled ? 1 : 0, seconds / Joins);
            var beside = Mathf.SmoothStep(0, 1, plays);
            var before = z;
            // She rushes up out of sight, then takes the last meter slowly. She loses ground the same way.
            near = Mathf.MoveTowards(near, close ? 1 : 0, seconds / (close ? CatchUp : DropBack));
            z = Mathf.Lerp(Far, Close, 1 - (1 - near) * (1 - near) * (1 - near)) + Forward * beside;
            var shown = close || near > 0;
            var appears = gameObject.activeSelf != shown;
            if (appears)
            {
                gameObject.SetActive(shown);
                body.Cut();
            }
            if (!shown) return;
            // Her head comes into view about halfway. The coat fills in while she is still rushing.
            body.Coat = near < 0.45f ? 1 : near < 0.65f ? 2 : near < 0.85f ? 3 : ActorBody.Coats;
            // Her paws hold the ground at whatever speed she covers it.
            var his = (float)game.Sim.Speed(ahead);
            var speed = seconds > 0 ? his + (z - before) / seconds : his;
            covers = Mathf.Clamp(speed, 0.4f * his, 1.8f * his);
            var was = step;
            step = (float)body.Motion.Run(run, step, 0, seconds, ground ??= _ => covers);
            if (step < was) second = !second;
            body.Motion.Sample(run, step, false, pose);
            var bats = step + (second ? run.frames : 0);
            if (beside > 0)
            {
                // The clip has the ball on her left, where she is on his left. Mirrored it is on the outside again.
                body.Motion.Sample(yarn, bats, Side > 0, from);
                pose.Mix(from, beside);
            }
            var (at, lift) = Past(game.Sim, ahead, 0);
            var next = Side * Mathf.Min(Side * at + Off, Edge);
            if (beside > 0) wide = Mathf.SmoothDamp(wide, Room(game.Sim, ahead, at, next) ? 1 : 0, ref widens, Quick, Mathf.Infinity, seconds);
            at = Mathf.Lerp(at, next, beside * wide);
            // She turns into a lane change over a tenth of a second instead of snapping.
            var side = (Past(game.Sim, ahead, -6).x - Past(game.Sim, ahead, 6).x) / 0.1f;
            if (seconds > 0) aside = Mathf.SmoothDamp(aside, Clear(game.Sim, ahead, at) - at, ref sideways, Quick, Mathf.Infinity, seconds);
            (at, side) = (at + aside, side + sideways);
            if (game.Sim.Course.LogCount > 0)
            {
                Tread(game.Sim, ahead, at, appears ? 0 : seconds);
                at = Bark.Clear(game.Sim.Course, Settings, at, floor, game.Sim.Distance(ahead) + z, Berth);
            }
            Place(at, floor + lift, z, Mathf.Clamp(side * 2.2f, -22, 22) + Side * Facing * beside * Mathf.Lerp(0.5f, 1, wide), -side * 0.7f, seconds, his);
            var ball = Batted(bats);
            Ball = body.Place.MultiplyPoint3x4(new Vector3(-Side * ball.x, ball.y, ball.z));
        }

        /// <summary>
        /// Whether she can be beside his track. Around a big log she runs where he did, up onto it or past it, because
        /// a step to the side would take her off the top or into the bark.
        /// </summary>
        bool Room(RunSim sim, double ahead, float at, float next)
        {
            var (course, distance, soon) = (sim.Course, sim.Distance(ahead) + z, (float)sim.Speed(ahead) * 0.35f);
            for (var i = course.LogNear(distance - 1); i < course.LogCount && course.Log(i).Start < distance + soon; i++)
            {
                if (course.Log(i).End < distance - 1) continue;
                var middle = course.Log(i).Lane * (float)sim.LaneWidth;
                if (middle > Mathf.Min(at, next) - Berth && middle < Mathf.Max(at, next) + Berth) return false;
            }
            // And no trunk where she would bat the ball.
            var ball = next + Side * Reaches;
            for (var row = Mathf.Max(0, sim.NextRow - 3); course[row].Distance < distance + 1.5 + soon; row++)
            {
                if (course[row].Distance < distance - 0.8) continue;
                for (var lane = -1; lane <= 1; lane++)
                    if (course[row][lane] == Hazard.Trunk && Mathf.Abs(ball - lane * (float)sim.LaneWidth) < Trunk) return false;
            }
            return true;
        }

        /// <summary>
        /// Where the ball is on a frame of her clip, in Blender's space with her at 0. `ball` in luna_yarn.py has the
        /// same numbers. She made that clip around them, so her paw meets it.
        /// </summary>
        static Vector3 Batted(float frame)
        {
            const float pat = 10, stride = 30;
            var u = Mathf.Repeat(frame - pat, stride) / stride;
            var far = Mathf.Sin(Mathf.PI * Mathf.Pow(u, 0.75f));
            var hop = Mathf.Abs(Mathf.Sin(2 * Mathf.PI * Mathf.Pow(u, 0.8f))) * (1 - 0.6f * u);
            return new Vector3(0.300f + 0.052f * far, -0.830f - 0.260f * far, BallSize + 0.124f * hop);
        }

        /// <summary>
        /// The tap. She springs after him from the crouch, but he is away first and the view
        /// leaves her behind.
        /// </summary>
        void Spring(float covered, float seconds)
        {
            left += seconds;
            if (left >= Leaving)
            {
                (left, z, near) = (-1, Far, 0);
                gameObject.SetActive(false);
                return;
            }
            var frame = BoundFrom + left * Fps;
            var over = frame - bound.frames;
            if (over < 0) body.Motion.Sample(bound, frame, false, pose);
            else body.Motion.Sample(run, over, false, pose);
            pose.Root = Vector3.zero;
            // The bound starts from the first frame of the wiggle, so a tap in the middle of one is mixed in.
            body.Motion.Sample(crouch, (waited + left) * Fps, false, from);
            pose.Mix(from, 1 - Mathf.SmoothStep(0, 1, left / 0.15f));
            var way = body.Motion.Travel(bound, frame) - body.Motion.Travel(bound, BoundFrom) + Mathf.Max(0, over) / Fps * Stride;
            var straight = Mathf.SmoothStep(0, 1, way / 3);
            z = Waiting + way - covered;
            Place(Mathf.Lerp(Aside, -1.7f, straight), 0, z, WaitingTurn * (1 - straight), 0, seconds, Stride);
        }

        // Meters from her middle to her nose, the seconds she takes up one meter, and how far from the middle of
        // a log she can come down.
        const float Nose = 0.8f, StepUp = 0.13f, Beside = 1.0f;

        /// <summary>
        /// The ground she runs on. She springs up a step so that she is on it when her nose gets there, and
        /// falls as fast as he does.
        /// </summary>
        void Tread(RunSim sim, double ahead, float at, float seconds)
        {
            var (course, distance) = (sim.Course, sim.Distance(ahead) + z);
            var ground = 0f;
            // Her nose, and what she covers while she goes up.
            var far = Nose + (float)sim.Speed(ahead) * StepUp;
            for (var reach = 0f; reach <= far; reach += 0.2f) ground = Mathf.Max(ground, (float)course.Ground(Settings, at, distance + reach));
            var middle = (float)course.Ground(Settings, at, distance);
            // On a ramp she is where her middle is, and her paws follow the slope.
            body.Slope = (float)course.Slope(Settings, at, distance, 0.45);
            if (body.Slope > 0) ground = middle;
            if (seconds <= 0) (floor, dropping) = (ground, 0);
            else if (ground >= floor) (floor, dropping) = (Mathf.Min(ground, floor + seconds / StepUp), 0);
            else
            {
                dropping += (float)(8 * Settings.JumpHeight / (Settings.JumpTime * Settings.JumpTime)) * seconds;
                floor = Mathf.Max(ground, floor - dropping * seconds);
            }
        }

        /// <summary>Where Ottie was when he passed the spot she is on now, give or take some steps.</summary>
        (float x, float lift) Past(RunSim sim, double ahead, float more)
        {
            var there = sim.Course.Pace.Seconds(sim.Distance(ahead) + z);
            var ticks = Mathf.Max(0, (float)(sim.Tick - sim.PlayTimeAt(there) * RunSim.Rate) + more);
            var whole = Mathf.FloorToInt(ticks);
            var (nearX, nearLift, nearFloor) = sim.Past(whole);
            var (farX, farLift, farFloor) = sim.Past(whole + 1);
            var part = ticks - whole;
            return (Mathf.Lerp((float)nearX, (float)farX, part) * Inside,
                Mathf.Lerp((float)(nearLift - nearFloor), (float)(farLift - farFloor), part) * LiftShare);
        }

        /// <summary>
        /// Where she runs so that no boulder rolls through her. Ottie may leave its lane at the last moment,
        /// and a moment later the boulder is where she is. She goes to his side of it. Only her picture
        /// moves. The chase does not know.
        /// </summary>
        float Clear(RunSim sim, double ahead, float at)
        {
            var (course, clock, distance) = (sim.Course, sim.TrailClock(ahead), sim.Distance(ahead));
            // The first row that may still have a boulder in front of her. One that has passed him is close by.
            var row = sim.NextRow;
            while (row > 0 && course[row - 1].Distance > distance - 8) row--;
            for (; course[row].Distance < distance + 8; row++)
                for (var lane = -1; lane <= 1; lane++)
                {
                    if (course[row][lane] != Hazard.Boulder) continue;
                    var away = (float)(course.Place(course[row], lane, clock) - distance) - z;
                    var until = away / (float)(sim.Speed(ahead) + course.Roll);
                    if (until is > StepAside or < -StepBack) continue;
                    var middle = lane * (float)sim.LaneWidth;
                    if (Mathf.Abs(at - middle) >= Berth) continue;
                    // Before they meet his next lane says which side. After that it is where he was when they did.
                    var since = sim.PlayTime(ahead) - sim.PlayTimeAt(course.Pace.Seconds(course[row].Distance));
                    if (since < 0 && sim.TargetLane == lane) continue;
                    var his = since < 0 ? (float)sim.TargetX : (float)sim.Past((int)(since * RunSim.Rate)).x;
                    // One that rolled right into him has faded away, and there may be a trunk beside it.
                    if (since >= 0 && Mathf.Abs(his - middle) < 0.05f) continue;
                    var side = Mathf.Abs(his - middle) > 0.05f ? Mathf.Sign(his - middle) : TagSpot.Roomy(middle);
                    return middle + side * Berth;
                }
            return at;
        }

        /// <summary>
        /// Her last bounds, the pat on his shoulder and all innocence afterwards. The clip says
        /// where she is beside him, so the paw lands where it did in Blender.
        /// </summary>
        public void ShowTag(RunSim sim, TagSpot spot, double distance, float sinceHit, float seconds)
        {
            var ottie = spot.X;
            var mirror = spot.Side < 0;
            var frame = sinceHit * Fps;
            if (!tagging)
            {
                tagging = true;
                body.Coat = ActorBody.Coats;
                left = -1;
                gameObject.SetActive(true);
                body.Motion.Sample(tag, 0, mirror, pose);
                // In Unity her place beside him is the clip's root with both signs turned.
                start = new Vector3(x - ottie + pose.Root.x, lift - floor, z + pose.Root.y);
                startYaw = yaw;
                level = floor;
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
            // She is drawn from where she stands. Turning about Ottie would swing her sideways.
            // She is up on a log before her nose gets to its blunt end, and on the trail by the pat.
            var at = new Vector3(ottie - pose.Root.x, 0, -pose.Root.y) + start * rest;
            if (spot.Floor >= floor) level = Mathf.SmoothStep(floor, spot.Floor, (sinceHit - 0.02f) / 0.16f);
            else
            {
                // She stays up on a log until she is past its side or its end, and then hops down.
                var under = OverLog(sim.Course, at.x, distance + at.z);
                level = under > 0 ? Mathf.Max(under, level) : Mathf.Max(spot.Floor, level - seconds / StepUp);
            }
            at.y += level;
            body.Slope *= Mathf.Exp(-seconds / 0.08f);
            pose.Root = Vector3.zero;
            body.Draw(pose, at, startYaw * rest, roll * rest, seconds, 0);
            transform.localPosition = Vector3.zero;
            z = body.Place.GetColumn(3).z;
        }

        /// <summary>The top of a big log that some of her is still over, or 0.</summary>
        float OverLog(Course course, float at, double distance)
        {
            var top = 0f;
            for (var i = course.LogNear(distance); i < course.LogCount && course.Log(i).Start < distance; i++)
            {
                var log = course.Log(i);
                if (Mathf.Abs(at - log.Lane * (float)Settings.LaneWidth) < Beside) top = Mathf.Max(top, (float)log.Top(Settings.BigLog, distance));
            }
            return top;
        }

        void Place(float x, float lift, float z, float turn, float roll, float seconds, float speed)
        {
            (this.x, yaw, this.roll, this.lift) = (x, turn, roll, lift);
            pose.Root = Vector3.zero;
            pose.Yaw = 0;
            body.Draw(pose, new Vector3(x, lift, z), turn, roll, seconds, speed);
        }
    }
}
