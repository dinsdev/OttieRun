using UnityEngine;

namespace OttieRun
{
    /// <summary>
    /// The water he slides on, with its splashes. Every bit of it is worked out from where he was and when, so it stops
    /// with a pause and looks the same at any frame rate. It lies where he slid, also through a lane change and up a
    /// ramp. Toward the end of the slide it runs thin, which says that his feet are about to count again.
    ///
    /// The last of it is out of view or has fallen half a second after the slide. The first row that can hurt him comes
    /// later than that, so none of it can be left over at a tag.
    /// </summary>
    public static class SlideWater
    {
        /// <summary>Seconds before the end from which the water runs thin, and what is left of it then.</summary>
        public const float Thins = 1.2f, Thin = 0.3f;
        /// <summary>Seconds a drop is in the air at most.</summary>
        public const float Falls = 0.45f;
        const float Half = 0.62f, Front = 0.8f, Behind = -2.8f;
        const float High = 0.013f;
        const int Step = 4, Born = 4, Many = 14;        // Ticks along the trail, ticks from drop to drop, drops in a burst
        // Drops go along with him for most of the way, or they would be behind the camera at once.
        const float Along = 0.6f;

        static readonly Color Deep = new Color(0.10f, 0.50f, 0.95f), Light = new Color(0.62f, 0.90f, 1), Foam = new Color(0.92f, 0.98f, 1);

        /// <summary>Drops in the picture right now, and stretches of water, for the checks.</summary>
        public static int Drops { get; private set; }
        public static int Stretches { get; private set; }

        public static void Show(Glints glints, RunSim sim, MoveSettings set, double ahead)
        {
            Drops = Stretches = 0;
            if (sim.Belly == null) return;
            var begun = sim.Tick - sim.BellySince + ahead * RunSim.Rate;
            if (begun < 0 || begun > sim.Belly.Ticks + Falls * RunSim.Rate) return;
            var now = new Moment(sim, set, ahead, begun);
            Flow(glints, now);
            Splash(glints, now);
        }

        /// <summary>One moment of a slide, and where things were some ticks before it.</summary>
        readonly struct Moment
        {
            public readonly RunSim Sim;
            public readonly MoveSettings Set;
            public readonly double Ahead, Begun, Distance;

            public Moment(RunSim sim, MoveSettings set, double ahead, double begun) =>
                (Sim, Set, Ahead, Begun, Distance) = (sim, set, ahead, begun, sim.Distance(ahead));

            /// <summary>Meters he has covered in the last so many ticks.</summary>
            public float Covered(double ticks)
            {
                var belly = Sim.Belly;
                var then = Sim.TrailClock(Ahead) - (ticks + belly.Gained(Begun) - belly.Gained(Begun - ticks)) / RunSim.Rate;
                return (float)(Distance - Sim.Course.Pace.Meters(then));
            }

            /// <summary>The ground under him then, seen from where he is now, and whether he was down on it.</summary>
            public (Vector3 at, bool wet) Place(double ticks)
            {
                var back = Mathf.Max(0, (float)(ticks - Ahead * RunSim.Rate));
                var whole = (int)back;
                var (near, far, part) = (Sim.Past(whole), Sim.Past(whole + 1), back - whole);
                var (x, lift) = (Mathf.Lerp((float)near.x, (float)far.x, part), Mathf.Lerp((float)near.lift, (float)far.lift, part));
                if (ticks <= Ahead * RunSim.Rate) (x, lift) = ((float)Sim.DrawnX(Ahead), (float)Sim.Lift(Ahead));
                var covered = Covered(ticks);
                var ground = (float)Sim.Course.Ground(Set, x, Distance - covered);
                return (new Vector3(x, ground, -covered), lift < ground + 0.12f);
            }

            /// <summary>How much water there was then, from 0 to 1.</summary>
            public float Water(double ticks)
            {
                var (since, left) = (Begun - ticks, Sim.Belly.Ticks - Begun + ticks);
                if (since < 0 || left <= 0) return 0;
                return Mathf.Clamp01((float)since / 10) * Mathf.Lerp(Thin, 1, (float)(left / RunSim.Rate) / Thins);
            }
        }

        static void Flow(Glints glints, Moment now)
        {
            // From his paws back to where the camera sees no more of it.
            var (at, wet) = now.Place(0);
            var full = wet ? now.Water(0) : 0;
            for (var k = 0; k < 2 && full > 0; k++)
            {
                Vector3 On(float z) => new Vector3(at.x, (float)now.Sim.Course.Ground(now.Set, at.x, now.Distance + z), z);
                Stretch(glints, now, On(Front * (2 - k) / 2), On(Front * (1 - k) / 2), k == 0 ? 0 : full, full);
            }
            for (var ticks = 0; at.z > Behind; ticks += Step)
            {
                var (next, down) = now.Place(ticks + Step);
                var less = down ? now.Water(ticks + Step) : 0;
                if (now.Begun - ticks < 0) return;
                // Not down the face of a blunt end.
                if ((full > 0 || less > 0) && Mathf.Abs(next.y - at.y) < 0.4f) Stretch(glints, now, at, next, full, less);
                (at, full) = (next, less);
            }
        }

        static void Stretch(Glints glints, Moment now, Vector3 from, Vector3 to, float full, float less)
        {
            Stretches++;
            (from.y, to.y) = (from.y + High, to.y + High);
            glints.Flow(from, to, Half * (0.6f + 0.4f * full), Half * (0.6f + 0.4f * less), Deep, 0.80f * full, 0.80f * less, 0.95f, 0.5f);
            glints.Flow(from, to, 0.34f, 0.34f, Light, 0.45f * full, 0.45f * less, 0.6f, 1);
            for (var side = -1; side <= 1; side += 2)
                glints.Flow(from + Vector3.right * Edge(side, from.z, full), to + Vector3.right * Edge(side, to.z, less), 0.07f, 0.07f, Foam, 0.8f * full, 0.8f * less, 0.9f, 0.6f);

            // The foam belongs to the ground and not to him, so it slides past with the trail.
            float Edge(int side, float z, float strong) =>
                side * Half * (0.6f + 0.4f * strong) * (0.86f + 0.08f * Mathf.Sin((float)((now.Distance + z) * 5 % (2 * Mathf.PI)) + side));
        }

        static void Splash(Glints glints, Moment now)
        {
            var lasts = Falls * RunSim.Rate;
            var first = (int)System.Math.Max(0, System.Math.Ceiling((now.Begun - lasts) / Born));
            for (var k = first; k * Born <= now.Begun && k * Born < now.Sim.Belly.Ticks; k++)
            {
                var ticks = now.Begun - k * Born;
                var (at, wet) = now.Place(ticks);
                if (!wet) continue;
                var strong = now.Water(ticks);
                for (var side = -1; side <= 1; side += 2)
                    Drop(glints, at + new Vector3(side * 0.40f, 0, 0.3f), at.y, ticks, 7 * k + side, side, strong);
            }
            Burst(glints, now, now.Begun, now.Sim.BellySince, Many);
            // What he knocks away sends up some more.
            for (var i = now.Sim.Events.Count - 1; i >= 0; i--)
            {
                var ago = now.Begun - (now.Sim.Events[i].Tick - now.Sim.BellySince);
                if (ago > lasts || ago > now.Begun) break;
                if (now.Sim.Events[i].Kind == EventKind.Knock) Burst(glints, now, ago, now.Sim.Events[i].Tick, Many / 2);
            }
        }

        static void Burst(Glints glints, Moment now, double ticks, int number, int many)
        {
            if (ticks < 0 || ticks > Falls * RunSim.Rate) return;
            var (at, _) = now.Place(ticks);
            for (var k = 0; k < many; k++)
            {
                var way = k % 2 * 2 - 1;
                Drop(glints, at + new Vector3(way * 0.35f, 0, 0.5f), at.y, ticks, number + 13 * k, way, 1.25f);
            }
        }

        /// <summary>One drop, so many ticks after it left the ground. The number decides how big it is and how it flies.</summary>
        static void Drop(Glints glints, Vector3 from, float ground, double ticks, int number, int side, float strong)
        {
            var t = (float)(ticks / RunSim.Rate);
            from.z *= 1 - Along;
            var at = new Vector3(from.x + side * (0.5f + 1.7f * Chance(number)) * t, ground + 0.05f + (2.1f + 1.5f * Chance(number + 101)) * strong * t - 6 * t * t,
                from.z);
            if (t >= Falls || at.y < ground) return;
            Drops++;
            var size = (0.05f + 0.06f * Chance(number + 211)) * Mathf.Min(1, strong) * (1 - 0.5f * t / Falls);
            glints.Dot(at, size, Deep, 0.95f, 0.95f, 0.35f);
            glints.Dot(at + new Vector3(-0.25f, 0.3f, -0.3f) * size, 0.45f * size, Foam, 0.9f, 0.9f, 0.7f);
        }

        /// <summary>Always the same number from 0 to 1 for the same drop.</summary>
        static float Chance(int number) => Mathf.Repeat(Mathf.Sin(number % 1000 * 12.9898f) * 437.585f, 1);
    }
}
