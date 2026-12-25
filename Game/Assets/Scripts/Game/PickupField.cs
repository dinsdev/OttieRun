using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.Rendering;

namespace OttieRun
{
    /// <summary>
    /// Draws the strawberries, the powerups and what they bring: fireflies, the ball of yarn on his back and the water
    /// he slides on. All of it follows from the clock of the run and from what the basket says, so it stops with a
    /// pause and never feeds back.
    /// </summary>
    [DefaultExecutionOrder(100)]
    public sealed class PickupField : MonoBehaviour
    {
        [Tooltip("The berry near, further off and far away. The jar and the dewdrop near and further off. The yarn too, and then the ball alone.")]
        [SerializeField] Mesh[] berry, jar, yarn, dewdrop;
        [SerializeField] Mesh splash;
        [SerializeField] Material solid, glint, water;

        /// <summary>One more than there can ever be in view. GrovePickup.shader has the same number.</summary>
        public const int Most = 160;
        /// <summary>Meters ahead at which the first berries grow out of the haze.</summary>
        public const float Ahead = 72;
        const float Grows = 8, Shades = 40, ShadesEnd = 32;
        // Meters from the camera at which a simpler shape takes over.
        const float Middle = 11, Far = 26;
        const float Behind = 5.2f;
        const int Swarm = 10, Tail = 7;
        // Seconds a picked berry takes to vanish into him, the fireflies to come out of the jar and one of them to leave.
        const float Gets = 0.16f, Arrives = 0.6f, Leaves = 0.75f;
        /// <summary>The fireflies leave one by one over the last seconds, so he can see that it is about to end.</summary>
        public const float Warning = 3;
        const float Between = Warning / Swarm;
        // The ball alone is this big, and in the one with a loose end its middle sits this far up.
        const float BallRadius = 0.30f, BallOver = 0.059f;
        // The ball on his back against one on the trail, the seconds until it hangs there and the seconds from his back to Luna.
        const float Carried = 0.52f, Hangs = 0.3f, Rolls = 0.4f;
        // On his belly the ball would hide his head, so it floats along beside his hip. Meters from him and seconds to get there.
        const float Beside = 0.50f, Beyond = -0.12f, Floats = 0.2f;
        // When he ducks it slips to the same place, or his tail would come through it. The least seconds for all of the way.
        const float Slips = 0.1f;
        // How far around him it swings on its way to his back. Straight there it would go through his head.
        const float Around = 0.62f;
        static readonly Vector2[] InJar = { new Vector2(0, 0), new Vector2(-0.12f, -0.06f), new Vector2(0.12f, -0.07f), new Vector2(-0.12f, -0.18f), new Vector2(0.05f, -0.2f) };

        static readonly int At = Shader.PropertyToID("_At"), Turn = Shader.PropertyToID("_Turn");
        static readonly Color Amber = new Color(1, 0.62f, 0.10f), Gold = new Color(1, 0.80f, 0.26f), Lemon = new Color(1, 0.90f, 0.22f);
        static readonly Color Pink = new Color(0.93f, 0.22f, 0.52f), Blue = new Color(0.30f, 0.72f, 1);
        static readonly Color Wing = new Color(1, 0.96f, 0.74f), Dark = Color.black;

        /// <summary>Copies of one mesh in one draw.</summary>
        sealed class Copies
        {
            public readonly Vector4[] Place = new Vector4[Most], Turned = new Vector4[Most];
            public MaterialPropertyBlock Block;
            public Mesh Mesh;
            public int Count;
        }

        // Where the shapes of each kind begin.
        const int Jar = 3, Yarn = 5, Alone = 7, Drop = 8, Splash = 10;
        readonly Copies[] draws = new Copies[Splash + 1];
        readonly Vector3[] line = new Vector3[Tail + 1];
        Glints glints;
        RunSettings settings;
        Course course;
        Basket basket;
        Transform view;
        OttieView ottie;
        LunaView luna;
        Chase chase;
        SlideWater slide;
        int first, firstPowerup;
        // Seconds by RunSim.PlayTime, and meters.
        double playTime, distance;
        // His chest, and seconds since the tag or 0.
        Vector3 chest;
        float since;
        float hip;              // 0 with the ball on his back and 1 beside his hip
        double hipTime;

        /// <summary>What is drawn right now, for the checks.</summary>
        public int Berries => draws[0].Count + draws[1].Count + draws[2].Count;
        public int Jars => draws[3].Count + draws[4].Count;
        /// <summary>Balls of yarn, with the one he carries or has thrown.</summary>
        public int Yarns => draws[Yarn].Count + draws[Yarn + 1].Count + draws[Alone].Count;
        public int Dewdrops => draws[Drop].Count + draws[Drop + 1].Count;
        /// <summary>Stretches of water under and behind him, and drops in the air.</summary>
        public int Water => slide.Stretches;
        public int Drops => slide.Drops;
        public Mesh WaterMesh => slide.Mesh;
        /// <summary>The drop, and each one in the air: its place with its size in w, and how it is turned.</summary>
        public (Mesh mesh, IEnumerable<(Vector4 place, Vector4 turn)> all) DropPlaces =>
            (splash, Enumerable.Range(0, draws[Splash].Count).Select(i => (draws[Splash].Place[i], draws[Splash].Turned[i])));
        /// <summary>Where his own ball is, on his back or with Luna, with its size in w. No size when he has none.</summary>
        public Vector4 Ball { get; private set; }
        public int Flies { get; private set; }
        /// <summary>Berries that just went into him, and the light of a jar he just took.</summary>
        public int Sparks { get; private set; }
        public Glints Glints => glints;
        /// <summary>The place of each jar in view, with its size in w.</summary>
        public IEnumerable<Vector4> JarPlaces
        {
            get
            {
                for (var k = 3; k < 5; k++)
                    for (var i = 0; i < draws[k].Count; i++) yield return draws[k].Place[i];
            }
        }
        /// <summary>The place of each berry in view, with its size in w.</summary>
        public IEnumerable<Vector4> Places
        {
            get
            {
                for (var k = 0; k < 3; k++)
                    for (var i = 0; i < draws[k].Count; i++) yield return draws[k].Place[i];
            }
        }

        public void Begin(RunSettings settings, RunSession session, Transform view, OttieView ottie, LunaView luna)
        {
            glints ??= new Glints(512);
            slide ??= new SlideWater((at, size, turn, tail) => Put(draws[Splash], at, size, new Quaternion(turn.x * tail, turn.y * tail, turn.z * tail, turn.w * tail)));
            var shapes = new[] { berry, jar, yarn, dewdrop, new[] { splash } }.SelectMany(levels => levels).ToArray();
            for (var i = 0; i < draws.Length; i++) draws[i] ??= new Copies { Mesh = shapes[i], Block = new MaterialPropertyBlock() };
            (this.settings, this.view, course, basket) = (settings, view, session.Sim.Course, session.Basket);
            (this.ottie, this.luna, chase) = (ottie, luna, session.Chase);
            (first, firstPowerup, hip, hipTime) = (0, 0, 0, 0);
            Clear();
        }

        void OnDestroy()
        {
            glints?.Dispose();
            slide?.Dispose();
        }

        void Clear()
        {
            foreach (var each in draws) each.Count = 0;
            Flies = Sparks = 0;
            Ball = Vector4.zero;
            glints.Begin(view);
            slide.Clear();
        }

        /// <summary>
        /// One of each, too small to see, while the loading picture covers the grove. So everything is compiled
        /// before the first berry comes into view.
        /// </summary>
        public void Warm()
        {
            Clear();
            var at = view.position + view.forward * 3;
            foreach (var each in draws) Put(each, at, 0.001f, Quaternion.identity);
            slide.Warm(at);
            glints.Dot(at, 0.001f, Amber, 0.01f, 0, 1);
            Send();
        }

        /// <summary>Draw them for a moment of the run. After the tag the trail slides on for a while under him.</summary>
        public void Show(RunSession session, double ahead, double distance, Vector3 ottie, float sinceTag = 0)
        {
            Clear();
            if (basket != null)
            {
                var sim = session.Sim;
                (playTime, this.distance, since) = (sim.PlayTime(ahead), distance, sinceTag);
                chest = ottie + Vector3.up * Mathf.Lerp(0.72f, 0.4f, (float)sim.Low()) + Vector3.forward * 0.2f;
                basket.Pickups.Reveal(distance + Ahead);
                basket.Pickups.Prepare();
                // What lies on the ground comes first.
                slide.Show(sim, settings.Move, ahead + since, this.ottie.Held);
                ShowPowerups();
                ShowBerries(ottie);
                ShowPicked(ottie);
                ShowBall(sim, ottie);
            }
            Send();
        }

        void Send() => glints.End();

        // After the game has moved everything, and also while something else has stopped the game.
        void Update()
        {
            if (glints == null) return;
            foreach (var each in draws)
            {
                if (each.Count == 0) continue;
                each.Block.SetVectorArray(At, each.Place);
                each.Block.SetVectorArray(Turn, each.Turned);
                Graphics.RenderMeshPrimitives(Look(solid, each.Block), each.Mesh, 0, each.Count);
            }
            if (slide.Stretches > 0) Graphics.RenderMesh(Look(water, null), slide.Mesh, 0, Matrix4x4.identity);
            if (glints.Count > 0) Graphics.RenderMesh(Look(glint, null), glints.Mesh, 0, Matrix4x4.identity);
        }

        static RenderParams Look(Material material, MaterialPropertyBlock block) => new RenderParams(material)
        {
            matProps = block, shadowCastingMode = ShadowCastingMode.Off, receiveShadows = false,
            worldBounds = new Bounds(new Vector3(0, 0, 40), Vector3.one * 200),
        };

        /// <summary>First around itself, then to the side.</summary>
        static Quaternion Turned(float turn, float lean) => Quaternion.AngleAxis(lean * Mathf.Rad2Deg, Vector3.forward) * Quaternion.AngleAxis(turn * Mathf.Rad2Deg, Vector3.up);

        static void Put(Copies into, Vector3 at, float size, Quaternion turn)
        {
            if (into.Count == Most) return;
            into.Place[into.Count] = new Vector4(at.x, at.y, at.z, size);
            into.Turned[into.Count++] = new Vector4(turn.x, turn.y, turn.z, turn.w);
        }

        void PutBerry(Vector3 at, float size, float turn, float lean)
        {
            var away = at.z - view.position.z;
            Put(draws[away < Middle ? 0 : away < Far ? 1 : 2], at, size, Turned(turn, lean));
        }

        float Lane(int lane) => (float)(lane * settings.Move.LaneWidth);
        // The clock goes on for hours and a float does not.
        float Wave(double speed, double from) => (float)Math.Sin((playTime * speed + from) % (2 * Math.PI));
        float Angle(double speed, double from) => (float)((playTime * speed + from) % (2 * Math.PI));

        /// <summary>The dark patch under something that floats, fainter the higher it is.</summary>
        void Shade(int lane, double place, float height, float size, float strength)
        {
            var z = (float)(place - distance);
            if (z > Shades) return;
            var near = Mathf.Clamp01((Shades - z) / (Shades - ShadesEnd));
            var ground = (float)course.LaneGround(settings.Move, lane, place);
            var rise = ground > 0 ? (float)course.Slope(settings.Move, Lane(lane), place, 0.3) * size : 0;
            var up = Mathf.Max(0, height - ground);
            glints.Patch(new Vector3(Lane(lane), ground + 0.01f, z), size * (0.85f + 0.2f * up), rise, Dark, strength * near / (0.75f + 0.4f * up), 1, 1.1f);
        }

        void ShowBerries(Vector3 ottie)
        {
            var berries = basket.Pickups.Berries;
            for (; first < berries.Count && berries[first].Distance < distance - Behind; first++) { }
            for (var i = first; i < berries.Count && berries[i].Distance < distance + Ahead; i++)
            {
                if (basket.Taken(i)) continue;
                var (lane, z, height) = (berries[i].Lane, (float)(berries[i].Distance - distance), (float)berries[i].Height);
                var size = Mathf.SmoothStep(0, 1, (Ahead - z) / Grows);
                // The trail slides on under him after the tag, and nothing may go through him.
                if (since > 0 && Mathf.Abs(Lane(lane) - ottie.x) < 1) size *= Mathf.Clamp01((z - 0.4f) / 0.6f);
                if (size <= 0) continue;
                Shade(lane, berries[i].Distance, height, 0.24f * size, 0.5f);
                PutBerry(new Vector3(Lane(lane), height + 0.03f * Wave(3, -berries[i].Distance * 0.8), z), size,
                    0.55f * Wave(1.7, -berries[i].Distance * 0.5), 0.10f * Wave(1.3, berries[i].Distance));
            }
        }

        void ShowPowerups()
        {
            var jars = basket.Pickups.Powerups;
            for (; firstPowerup < jars.Count && jars[firstPowerup].Distance < distance - Behind; firstPowerup++) { }
            for (var i = firstPowerup; i < jars.Count && jars[i].Distance < distance + Ahead; i++)
            {
                if (basket.Used(i)) continue;
                var (lane, z) = (jars[i].Lane, (float)(jars[i].Distance - distance));
                var size = Mathf.SmoothStep(0, 1, (Ahead - z) / Grows);
                if (since > 0 && Mathf.Abs(Lane(lane) - chest.x) < 1) size *= Mathf.Clamp01((z - 0.5f) / 0.6f);
                if (size <= 0) continue;
                var at = new Vector3(Lane(lane), (float)jars[i].Height + 0.05f * Wave(2.4, 0), z);
                var kind = jars[i].Kind;
                // A second ball stays where it is, so it does not call him.
                var calls = kind == Power.Yarn && basket.Yarn ? 0 : kind == Power.Fireflies ? 1 : 0.6f;
                glints.Patch(new Vector3(at.x, 0.012f, z), 1.15f * size, 0, Glow(kind), 0.55f * calls, 0, 1.6f);
                Shade(lane, jars[i].Distance, at.y, 0.42f * size, 0.45f);
                // Behind it, so its outline stays dark against the glow.
                glints.Dot(at + Vector3.forward * 0.4f, 0.85f * size, Glow(kind), (0.5f + 0.08f * Wave(4, 1)) * calls, 0, 2.2f);
                // The curl of the yarn and the point of the drop say what they are, so neither turns away for long.
                var turn = (kind == Power.Yarn ? 0.8f : 0.35f) * Wave(1.1, 0);
                var into = (kind == Power.Yarn ? Yarn : kind == Power.Dewdrop ? Drop : Jar) + (z - view.position.z < Middle ? 0 : 1);
                Put(draws[into], at, size, Turned(turn, 0.07f * Wave(1.6, 1)));
                if (kind == Power.Fireflies && z < 30) ShowInside(at, size);
            }
        }

        static Color Glow(Power kind) => kind switch { Power.Yarn => Pink, Power.Dewdrop => Blue, _ => Amber };

        /// <summary>The loose end of the yarn, from the ball to this far away. It waves a little.</summary>
        void ShowStrand(Vector3 from, Vector3 reach, float size)
        {
            const int Parts = 5;
            var before = from;
            for (var k = 1; k <= Parts; k++)
            {
                var part = k / (float)Parts;
                var at = from + reach * part + view.right * (0.09f * size * part * Wave(5, -3.5 * part));
                glints.Streak(before, at, 0.022f * size, 0.022f * size, Pink, 1, 1, 1);
                before = at;
            }
        }

        /// <summary>
        /// The ball he carries hangs small on his back, so one look says whether he has one. The hit that it takes for
        /// him sends it to Luna. She bats it along beside him for a moment, and then it stays behind.
        /// </summary>
        void ShowBall(RunSim sim, Vector3 his)
        {
            var back = ottie.Back;
            // A dewdrop can end a duck from one moment to the next, so it takes its time.
            var aside = Mathf.Max(sim.OnBelly ? 0 : Mathf.SmoothStep(0, 1, (float)sim.Low()), Afloat(sim, his.y));
            hip = Mathf.MoveTowards(hip, aside, Mathf.Max(0, (float)(playTime - hipTime)) / Slips);
            hipTime = playTime;
            if (basket.Yarn)
            {
                var hung = 1f;
                var swing = 1;
                var from = back;
                for (var i = basket.Events.Count - 1; i >= 0; i--)
                {
                    if (basket.Events[i].Kind != PickKind.Powerup) continue;
                    var was = basket.Pickups.Powerups[basket.Events[i].Index];
                    if (was.Kind != Power.Yarn) continue;
                    hung = Mathf.SmoothStep(0, 1, (float)(playTime - basket.Events[i].Tick / (double)RunSim.Rate) / Hangs);
                    from = new Vector3(Lane(was.Lane), (float)was.Height + BallOver, back.z + 0.4f);
                    // Around the side that the camera sees.
                    if (was.Lane > 0) swing = -1;
                    break;
                }
                var size = Mathf.Lerp(1, Carried, hung);
                // His hip is on that side already, so the way there is shorter.
                var bow = new Vector3(Mathf.Lerp(swing * Around, 0.6f * Beside, hip), 0.1f * (1 - hip), 0);
                var at = Vector3.Lerp(from, Carries(his, size), hung) + bow * Mathf.Sin(Mathf.PI * hung);
                Ball = new Vector4(at.x, at.y, at.z, size);
                var swings = Turned(0.4f * Wave(2.2, 0), 0.25f * Wave(9, 0));
                Put(draws[Yarn], at - swings * Vector3.up * (BallOver * size), size, swings);
                return;
            }
            if (chase == null || chase.Fooled < 0) return;
            var ago = (float)(playTime - chase.Fooled / (double)RunSim.Rate) + since;
            if (ago >= LunaView.Plays + 1) return;
            // Her clip says where her paw meets it. When she has had enough it drops, and the trail takes it away.
            var (paws, side, over) = (luna.Ball, luna.Side, Mathf.Max(0, ago - LunaView.Plays));
            paws.y = Mathf.Lerp(paws.y, luna.At.y + LunaView.BallSize, over / 0.15f);
            paws.z -= over * (float)sim.Speed();
            // At first it is still on its way to her, and she can come from far behind.
            if (over > 0 && paws.z < -Behind) return;
            var rolled = Mathf.Clamp01(ago / Rolls);
            var place = Vector3.Lerp(Carries(his, Carried), paws, Mathf.SmoothStep(0, 1, rolled)) + Vector3.up * (0.45f * Mathf.Sin(Mathf.PI * rolled));
            var large = Mathf.Lerp(Carried, LunaView.BallSize / BallRadius, rolled) * Mathf.Clamp01(1 - since / 0.4f);
            if (large <= 0) return;
            Ball = new Vector4(place.x, place.y, place.z, large);
            // It rolls forward, slower than the trail goes by, or its strands would only flicker.
            Put(draws[Alone], place, large, Quaternion.Euler(0, 0, side * 14) * Quaternion.Euler(Angle(11, 0) * Mathf.Rad2Deg, 0, 0));
            var low = place + Vector3.down * (0.9f * BallRadius * large);
            ShowStrand(low, new Vector3(-side * 0.25f, luna.At.y + 0.03f - low.y, -0.75f), 1);
        }

        /// <summary>Where a ball of this size is while he has it: on his back, beside his hip or on its way between them.</summary>
        Vector3 Carries(Vector3 his, float size)
        {
            var (at, drawn) = (ottie.Back, ottie.transform.localPosition);
            // He leans back as he ducks, and the ball must not go into the ground.
            at.y = Mathf.Max(at.y, (float)course.Ground(settings.Move, at.x, distance + at.z) + BallRadius * size);
            // Beside his hip it keeps to his height, also beside a big log and in front of a blunt end.
            return Vector3.Lerp(at, new Vector3(drawn.x + Beside, his.y + BallRadius * size + 0.03f * Wave(1.3, 0), drawn.z + Beyond), hip);
        }

        /// <summary>From 0 to 1, how far the ball has come from his back to the water beside him. Only once he is down.</summary>
        float Afloat(RunSim sim, float lift)
        {
            if (sim.Belly == null) return 0;
            var (going, left) = ((float)playTime - sim.BellySince / (float)RunSim.Rate, (float)sim.Belly.Ticks / RunSim.Rate);
            var part = Mathf.Min(going, left + 0.2f - going) / Floats;
            return Mathf.SmoothStep(0, 1, part) * Mathf.Clamp01(1 - 2 * (lift - ottie.Floor));
        }

        /// <summary>Five fireflies behind the glass. They are drawn just in front of it, on the side the camera sees.</summary>
        void ShowInside(Vector3 at, float size)
        {
            var toward = (view.position - at).normalized;
            var up = Vector3.Cross(toward, view.right).normalized;
            if (up.y < 0) up = -up;
            for (var k = 0; k < 5; k++)
            {
                // Each one keeps to its own part of the jar, as in the picture.
                var inside = view.right * (InJar[k].x + 0.03f * Wave(1.1 + 0.17 * k, k * 1.257)) + up * (InJar[k].y + 0.03f * Wave(1.3 + 0.2 * k, k * 2.1));
                ShowFly(at + (inside + toward * 0.31f) * size, 0.58f * size, k, 0.85f);
            }
        }

        void ShowFly(Vector3 at, float size, int number, float bright)
        {
            glints.Dot(at, 0.17f * size, Amber, 0.6f * bright, 0, 2);
            var flap = 0.75f + 0.25f * Wave(38, number * 1.7);
            for (var side = -1; side <= 1; side += 2)
                glints.Petal(at + (view.right * (side * 0.052f * flap) + view.up * 0.056f) * size, 0.026f * size, 0.042f * size, side * 0.95f * flap, Wing, 0.6f * bright, 0.6f, 0.5f);
            glints.Dot(at, 0.044f * size, Lemon, bright, 1, 0.3f);
            Flies++;
        }

        void ShowTrail(int points, float wide, float bright)
        {
            for (var k = 0; k < points; k++)
            {
                float near = 1 - k / (float)points, far = 1 - (k + 1) / (float)points;
                glints.Streak(line[k], line[k + 1], wide * near, wide * far, Gold, bright * near * near, bright * far * far, 0.25f);
            }
        }

        /// <summary>Berries on their way to him, and the swarm.</summary>
        void ShowPicked(Vector3 ottie)
        {
            var ticks = settings.Move.Pickup.Flight * RunSim.Rate;
            var berries = basket.Pickups.Berries;
            // After the tag none of them gets there any more, so they go out where they are.
            var stays = 1 - Mathf.Clamp01(since / 0.3f);
            for (var i = 0; i < basket.Flying.Count && stays > 0; i++)
            {
                var (index, tick) = basket.Flying[i];
                var part = (float)(1 - (tick - playTime * RunSim.Rate) / ticks);
                var from = new Vector3(Lane(berries[index].Lane), (float)berries[index].Height, (float)(berries[index].Distance - distance));
                for (var k = 0; k <= Tail; k++) line[k] = Flight(from, part - k * 0.035f);
                ShowTrail(Tail, 0.035f, 0.9f * stays);
                PutBerry(line[0], (1 - 0.45f * Mathf.Clamp01(part * part * part)) * stays, Angle(5, index), 0.25f);
                ShowFly(line[0] + Vector3.up * 0.24f, 0.9f, index, stays);
            }
            var called = -1.0;
            for (var i = basket.Events.Count - 1; i >= 0; i--)
            {
                var pick = basket.Events[i];
                var ago = playTime - pick.Tick / (double)RunSim.Rate;
                // The clock stands still after the tag, but what he just got still finds its way into him.
                var passed = (float)(ago + since);
                if (pick.Kind == PickKind.Powerup)
                {
                    var kind = basket.Pickups.Powerups[pick.Index].Kind;
                    if (kind == Power.Fireflies) called = ago;
                    // The dewdrop splashes. A light on his chest would only hide his head as he dives through it.
                    if (passed >= 0.4f || kind == Power.Dewdrop) break;
                    Sparks++;
                    // Small and faint, because the next small log can be right behind it.
                    glints.Dot(chest + Vector3.up * 0.1f, 0.4f + 0.4f * passed, Glow(kind), 0.4f * (1 - passed / 0.4f), 0, 2);
                    break;
                }
                if (passed < 0.3f && pick.Kind is (PickKind.Berry or PickKind.Fetched)) ShowGot(pick, berries[pick.Index], passed);
            }
            if (called >= 0) ShowSwarm(ottie, (float)called, (float)(((Trail)course).Challenge.SwarmTime - called));
        }

        Vector3 Flight(Vector3 from, float part)
        {
            part = Mathf.Clamp01(part);
            var eased = part * part * (3 - 2 * part);
            return Vector3.Lerp(from, chest, eased) + Vector3.up * (0.55f * Mathf.Sin(Mathf.PI * eased));
        }

        /// <summary>It goes into him with a few sparks. One that a firefly brought is there already.</summary>
        void ShowGot(PickEvent pick, Berry was, float ago)
        {
            Sparks++;
            if (pick.Kind == PickKind.Berry && ago < Gets)
            {
                var part = ago / Gets;
                // It keeps up with him from where he met it.
                var met = new Vector3(Lane(was.Lane), (float)was.Height, chest.z);
                PutBerry(Vector3.Lerp(met, chest, part), Mathf.Lerp(1.1f, 0.2f, part * part), 6 * part, 0);
            }
            var spread = ago / 0.3f;
            for (var k = 0; k < 5; k++)
            {
                var turn = k * 1.257f + pick.Index;
                var way = view.right * Mathf.Sin(turn) + view.up * Mathf.Cos(turn);
                glints.Dot(chest + way * (0.25f + 0.45f * Mathf.Sqrt(spread)) - Vector3.forward * 0.3f, 0.05f * (1 - spread), k % 2 == 0 ? Gold : Lemon, 1 - spread, 0.3f, 0.8f);
            }
        }

        void ShowSwarm(Vector3 ottie, float ago, float left)
        {
            if (left < -Leaves) return;
            // How much of the light is still there.
            var bright = Mathf.Clamp01(ago / 0.3f) * Mathf.Clamp01((left + 0.3f) / Warning + 0.12f) * Mathf.Clamp01(1 - since / 0.8f);
            glints.Patch(new Vector3(ottie.x, ottie.y > 0.05f ? (float)course.Ground(settings.Move, ottie.x, distance) + 0.012f : 0.012f, 0), 1.5f, 0, Amber, 0.42f * bright, 0, 1.6f);
            glints.Dot(chest + Vector3.forward * 0.5f, 0.7f, Amber, 0.14f * bright, 0, 1.8f);
            for (var k = 0; k < Swarm; k++)
            {
                // The first one goes three seconds before the end and the last one just before it.
                var gone = (Warning - k * Between - left) / Leaves;
                if (since > 0) gone = Mathf.Max(gone, (since - 0.03f * k) / Leaves);
                if (gone >= 1) continue;
                for (var j = 0; j <= Tail; j++) line[j] = Round(k, ago, gone, j * 0.05f);
                var fades = 1 - Mathf.Clamp01(gone);
                ShowTrail(Tail, 0.028f, 0.8f * fades * Mathf.Clamp01(ago / 0.3f));
                ShowFly(line[0], 1, k, Mathf.Sqrt(fades));
            }
        }

        /// <summary>Where one of them is on its way around him, or was a moment earlier.</summary>
        Vector3 Round(int number, float ago, float gone, float earlier)
        {
            var speed = (number % 2 == 0 ? 1 : -1) * (2.1 + 0.17 * number);
            var turn = (float)(((playTime - earlier) * speed + number * 0.628 * 3) % (2 * Math.PI));
            var bob = (float)Math.Sin(((playTime - earlier) * (1.6 + 0.21 * number) + number * 1.3) % (2 * Math.PI));
            var open = Mathf.SmoothStep(0, 1, (ago - earlier) / Arrives);
            var wide = (0.72f + 0.05f * (number % 4)) * open;
            var high = (number % 5 - 2) * 0.27f * open;
            var at = chest + new Vector3(Mathf.Cos(turn) * wide, high + 0.09f * bob, Mathf.Sin(turn) * wide * 0.75f - 0.1f);
            var away = Mathf.Max(0, gone - earlier / Leaves);
            return at + new Vector3(Mathf.Cos(turn) * 1.3f, 2.4f * away, 0.6f) * (away * 1.1f);
        }
    }
}
