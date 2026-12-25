using System.Collections.Generic;
using UnityEngine;

namespace OttieRun
{
    /// <summary>Places the hazards near Ottie, reuses them, and clears his view of anything he passed.</summary>
    public sealed class HazardField : MonoBehaviour
    {
        [SerializeField] HazardView trunk, log, branch, boulder;
        [SerializeField] BigLogView bigLog;

        public const float Ahead = (float)Course.SeenAhead;     // Past the haze
        public const float Behind = (float)Course.SeenBehind;   // Past the camera
        const float HalfOttie = 0.46f;      // Half his width with fur and tail
        const float RollOut = 1.2f;         // Seconds a boulder takes to come to rest after the tag
        // On his belly he knocks away what his paws are this close to. The rules do it once his body gets there, and by
        // then the picture would have his head inside a trunk.
        const float Paws = 0.8f;
        // Seconds that something knocked away is still to be seen, and the last part of it in which it fades.
        public const float Flight = 0.7f;
        const float Fades = 0.25f;

        static readonly Hazard[] Kinds = { Hazard.Trunk, Hazard.Log, Hazard.Branch, Hazard.Boulder };

        readonly Dictionary<Hazard, Stack<HazardView>> spare = new Dictionary<Hazard, Stack<HazardView>>();
        readonly List<(int row, float z, HazardView view)> active = new List<(int row, float z, HazardView view)>();
        RunSettings settings;
        Course course;
        int nextRow, nextLog, read;
        readonly Stack<BigLogView> spareLogs = new Stack<BigLogView>();
        readonly List<BigLogView> logs = new List<BigLogView>();

        public IReadOnlyList<(int row, float z, HazardView view)> Active => active;

        /// <summary>The big logs in view. He can stand on them, so they are never see-through.</summary>
        public IReadOnlyList<BigLogView> Logs => logs;

        /// <summary>The same for big logs.</summary>
        public const int EnoughLogs = 7;

        /// <summary>One more than 12,000 trails ever showed of a kind at once, so a run does not have to make any.</summary>
        public static int Enough(Hazard kind) => kind switch
        {
            Hazard.Log => 21, Hazard.Branch => 16, Hazard.Boulder => 7, _ => 15,
        };

        public void Begin(RunSettings settings, Course course)
        {
            if (spare.Count == 0)
            {
                foreach (var kind in Kinds)
                    for (var i = 0; i < Enough(kind); i++) Store(Make(kind));
                for (var i = 0; i < EnoughLogs; i++) Store(Instantiate(bigLog, transform));
            }
            this.settings = settings;
            this.course = course;
            (nextRow, nextLog, read) = (0, 0, 0);
            foreach (var view in logs) Store(view);
            logs.Clear();
            foreach (var (_, _, view) in active) Store(view);
            active.Clear();
        }

        /// <summary>
        /// Draw them for a moment of the run. The clock and the distance both come from RunSim. With the run itself,
        /// what he meets on his belly flies away.
        /// </summary>
        public void Show(double clock, double distance, float ottieX, float targetX, float cameraX, float seconds, RunSim sim = null, double playTime = 0)
        {
            while (course[nextRow].Distance < distance + Ahead)
            {
                for (var lane = -1; lane <= 1; lane++)
                    if (settings.Move.Size(course[nextRow][lane]) != null)
                        active.Add((nextRow, 0, Take(course[nextRow][lane], lane)));
                nextRow++;
            }
            ShowLogs(distance);
            if (sim != null) Knock(sim, clock, distance, ottieX, playTime);
            for (var i = active.Count - 1; i >= 0; i--)
            {
                var (row, _, view) = active[i];
                if (view.Knocked >= 0)
                {
                    if (Fly(i, playTime)) continue;
                    Store(view);
                    active.RemoveAt(i);
                    continue;
                }
                var z = Place(row, view, clock, distance);
                if (z < -Behind)
                {
                    Store(view);
                    active.RemoveAt(i);
                    continue;
                }
                active[i] = (row, z, view);
                view.Show(z + settings.CameraBack);
                // Start early when Ottie is about to step behind something.
                var hides = Hides(view, z, ottieX, cameraX)
                    || Hides(view, z, targetX, targetX * settings.SideFollow);
                // Wholly behind him it can no longer stop him, and even faint leaves would lie over his coat.
                // A log only hides him for a moment, so it stays faint.
                var size = settings.Move.Size(view.Kind);
                var past = view.Kind != Hazard.Log
                    && z + (float)(size.Depth + settings.Move.BodyDepth) / 2 < 0;
                // A boulder that rolled into him stays gone when he steps aside, or it would come back in Luna's way.
                hides |= view.Kind == Hazard.Boulder && past && view.Alpha <= 0;
                view.Fade(Mathf.MoveTowards(view.Alpha, !hides ? 1 : past ? 0 : settings.FadedAlpha,
                    seconds / settings.FadeTime));
                if (view.Kind == Hazard.Boulder) view.Dust(course.Roll * clock, 1, z + settings.CameraBack);
            }
        }

        /// <summary>
        /// Start whatever he knocks away. The picture starts it a moment before the rules do, and what the rules have
        /// knocked away goes in any case.
        /// </summary>
        void Knock(RunSim sim, double clock, double distance, float ottieX, double playTime)
        {
            var last = read;
            read = sim.Events.Count;
            if (last == read && !sim.OnBelly) return;
            for (var i = 0; i < active.Count; i++)
            {
                var (row, _, view) = active[i];
                if (view.Knocked >= 0) continue;
                var size = settings.Move.Size(view.Kind);
                var z = (float)(course.Place(course[row], view.Lane, clock) - distance);
                var beside = Mathf.Abs(ottieX - view.Lane * (float)settings.Move.LaneWidth) >= (size.SolidWidth + settings.Move.BodyWidth) / 2;
                var hit = sim.OnBelly && !beside && z > 0 && z - (float)size.Depth / 2 < Paws;
                for (var k = last; k < read && !hit; k++)
                    hit = sim.Events[k].Kind == EventKind.Knock && sim.Events[k].Row == row && sim.Events[k].Lane == view.Lane;
                // Off the trail on its own side. From the middle it goes away from him, or to either side in turn.
                if (hit) view.Knock(playTime, z, view.Lane != 0 ? view.Lane : ottieX > 0.2f ? -1 : ottieX < -0.2f ? 1 : row % 2 * 2 - 1);
            }
        }

        /// <summary>
        /// One that he knocked away, a moment later. It goes up, aside and ahead of him, tumbles and fades. Says
        /// whether any of it is left.
        /// </summary>
        bool Fly(int i, double playTime)
        {
            var (row, _, view) = active[i];
            var t = (float)(playTime - view.Knocked);
            if (t >= Flight) return false;
            var (lane, way) = (view.Lane * (float)settings.Move.LaneWidth, view.Way);
            var z = view.KnockedAt + 4.5f * t;
            var at = new Vector3(lane + way * 5 * t, 5.5f * t - 6 * t * t, z);
            // A trunk is tall, so it must not turn as fast as a log.
            var fast = 300 / Mathf.Max(1, (float)settings.Move.Size(view.Kind).Height);
            view.Fly(at, Quaternion.Euler(fast * 0.6f * t, way * fast * 0.5f * t, -way * fast * t), (float)settings.Move.Size(view.Kind).Height / 2, Mathf.Clamp01((Flight - t) / Fades));
            view.Show(z + settings.CameraBack);
            active[i] = (row, z, view);
            return true;
        }

        void ShowLogs(double distance)
        {
            for (; nextLog < course.LogCount && course.Log(nextLog).Start < distance + Ahead; nextLog++)
            {
                var view = spareLogs.Count > 0 ? spareLogs.Pop() : Instantiate(bigLog, transform);
                view.Begin(course.Log(nextLog), settings.Move);
                logs.Add(view);
            }
            for (var i = logs.Count - 1; i >= 0; i--)
            {
                logs[i].Show(distance, settings.CameraBack);
                // The whole of it has to be behind the camera, not just the near end.
                if (logs[i].Log.End > distance - Behind) continue;
                Store(logs[i]);
                logs.RemoveAt(i);
            }
        }

        /// <summary>Put one where it is at this moment. Gives the meters from Ottie to its middle.</summary>
        float Place(int row, HazardView view, double clock, double distance)
        {
            var at = course.Place(course[row], view.Lane, clock);
            var z = (float)(at - distance);
            view.transform.localPosition = new Vector3(view.Lane * (float)settings.Move.LaneWidth, 0, z);
            if (view.Kind != Hazard.Boulder) return z;
            // Its row is still a long way off when it comes into view, or the other way around.
            view.gameObject.SetActive(z <= Ahead);
            view.Roll(course[row].Distance - at, (float)settings.Move.Boulder.Height / 2, (row * 137 + view.Lane * 97) % 360);
            return z;
        }

        /// <summary>
        /// After the second hit. Whatever he runs into or past while braking clears away, so
        /// nothing stands in front of the tag. The rows ahead stay solid. The clock has stopped, so boulders
        /// roll out from where they were.
        /// </summary>
        public void ShowTag(double clock, double distance, float sinceHit, float seconds, double playTime = 0)
        {
            var slowing = Mathf.Min(sinceHit, RollOut);
            clock += slowing - slowing * slowing / (2 * RollOut);
            foreach (var log in logs) log.Show(distance, settings.CameraBack);
            for (var i = 0; i < active.Count; i++)
            {
                var (row, _, view) = active[i];
                if (view.Knocked >= 0)
                {
                    if (!Fly(i, playTime + sinceHit)) view.Fade(0);
                    continue;
                }
                var z = Place(row, view, clock, distance);
                active[i] = (row, z, view);
                var reached = z - (float)settings.Move.Size(view.Kind).Depth / 2 < 0.4f;
                view.Fade(Mathf.MoveTowards(view.Alpha, reached ? 0 : 1, seconds / settings.FadeTime));
                if (view.Kind == Hazard.Boulder) view.Dust(course.Roll * clock, 1 - slowing / RollOut, z + settings.CameraBack);
            }
        }

        /// <summary>Whether a hazard stands on the line from the camera to any part of Ottie.</summary>
        public bool Hides(HazardView view, float z, float ottieX, float cameraX)
        {
            var size = settings.Move.Size(view.Kind);
            var near = z - (float)size.Depth / 2;
            if (near >= 0 || z + size.Depth / 2 < -settings.CameraBack) return false;
            // 0 at Ottie and 1 at the camera, at the hazard's far and near faces.
            var from = Mathf.Clamp01(-(z + (float)size.Depth / 2) / settings.CameraBack);
            var to = Mathf.Clamp01(-near / settings.CameraBack);
            if (settings.CameraHeight * from > size.Height) return false;
            var x = view.Lane * (float)settings.Move.LaneWidth;
            var half = (float)size.Width / 2 + HalfOttie * (1 - from);
            float a = Mathf.Lerp(ottieX, cameraX, from) - x, b = Mathf.Lerp(ottieX, cameraX, to) - x;
            return Mathf.Min(a, b) < half && Mathf.Max(a, b) > -half;
        }

        HazardView Take(Hazard kind, int lane)
        {
            var view = spare[kind].Count > 0 ? spare[kind].Pop() : Make(kind);
            view.Lane = lane;
            view.Stand();
            view.gameObject.SetActive(true);
            return view;
        }

        HazardView Make(Hazard kind)
        {
            var view = Instantiate(kind switch
            {
                Hazard.Trunk => trunk, Hazard.Log => log, Hazard.Branch => branch, _ => boulder,
            }, transform);
            view.Kind = kind;
            return view;
        }

        void Store(BigLogView view)
        {
            view.gameObject.SetActive(false);
            spareLogs.Push(view);
        }

        void Store(HazardView view)
        {
            view.gameObject.SetActive(false);
            if (!spare.TryGetValue(view.Kind, out var stack)) spare[view.Kind] = stack = new Stack<HazardView>();
            stack.Push(view);
        }
    }
}
