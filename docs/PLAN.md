# Ottie Run | Implementation plan

The [product brief](PRD.md) records Din's choices. The numbers below are starting values for testing. They are independent of the reference game's internals.

## Order of work

1. [Finish Ottie in Blender](PHASES.md#phase-1). Review the neutral model from every side, then rig, skin and animate him. Check the movement from the side and at gameplay size from behind.
2. [Build the forest](PHASES.md#phase-2) in six Blender milestones, one chat each. Start with [2A](PHASES.md#phase-2a) for scale and camera framing. Review the connected trail in [2F](PHASES.md#phase-2f) before starting gameplay.
3. [Prototype movement](PHASES.md#phase-3) in Unity, then [build the endless loop](PHASES.md#phase-4). Use the prototype to test reaction times and clearances. Keep the art modular so individual hazards can be resized without rebuilding the grove.
4. [Finish Luna and integrate both characters in Unity](PHASES.md#phase-5), then [integrate the forest and verify on iPhone](PHASES.md#phase-6).
5. [Build the approved design](PHASES.md#phase-7): the screens, launch and app icon.
6. [Review the whole game](PHASES.md#phase-8) with Din and rank the improvements.
7. Make the run harder with a [rising pace](PHASES.md#phase-9), then [boulders](PHASES.md#phase-10), then [big logs to run on](PHASES.md#phase-11).
8. Add [strawberries and fireflies](PHASES.md#phase-12), then the [yarn ball and belly slide](PHASES.md#phase-13).

## Opening sequence

Open on Ottie steadying the big glasses with both paws. Luna crouches for a friendly pounce. On tap Ottie pivots into a short sprint and the view settles behind the swinging tail. Settle the camera and make the first tree readable by 1.5 seconds. Skip the close-up on retry.

| Time of contact in seconds | What the player sees | What to learn |
| --- | --- | --- |
| 0 (clear start) | Three honey-colored strips between mossy banks | Where each swipe will land |
| 3 | A thick tree in the middle, clear ground on both sides | Either side works |
| 5 | A fallen log stretching across the path, pale cut end and clear sky above | Jump |
| 7 | A low bough with hanging leaves, a bright opening at ground level | Slide |
| 9 | Two trunks leave a clear middle opening | Return to center |
| Following sections | Fresh combinations of the same silhouettes at the same speed and decision rate | Read the next opening and beat the last distance |

The last line describes the first build. Runs now [get faster](PHASES.md#phase-9) and [boulders](PHASES.md#phase-10) join in.

Use this short sequence as a reproducible test. Vary the order during normal runs after a safe start. A first collision at 3 seconds brings Luna close. Another at 5 seconds earns the tag. With six clean seconds she drops back at 9. A mistake exactly at expiry starts a new chase. Use game time, so pause cannot clear a chase.

## Controls before animation

Use a small C# simulation driven by elapsed game time. Resolve one dominant direction per finger stroke when it crosses a screen-relative threshold. Ignore taps during play except on the pause control. Arrow keys in the Editor feed the same actions. Clear stale touches on pause, resume and retry.

- Start at 8 meters per second with 2 meters between lane centers. Cross one lane in about 0.20 seconds. A second valid swipe may queue one more step or reverse a move. Clamp targets to three lanes. Check the actual swept path through the middle lane.
- Start with a jump lasting 0.72 seconds and a slide lasting 0.72 seconds. Din [lengthened the slide](reviews/phase-3.md#slide-length) from 0.62 on 22 December 2026. Allow sideways steering through both. Only start a vertical action on the ground. Keep required actions far enough apart to avoid needing a jump cancel, double jump or slide chain.
- Give each hazard a simple, slightly forgiving solid shape. Use one body volume with a shorter sliding height. Ignore paws, tail and frames for collision. Size the log below the jump apex. Keep the bottom of the branch between sliding and standing height and its canopy above the jump apex. Trunks and boulders block every height. Sweep the actual shapes against a range of early, correct and late swipes to measure each safe window.
- On the first collision, mark the entire row spent until recycled. Two trunks touched on consecutive frames still count as one mistake. Show a glancing stumble toward the nearest gap for a trunk or a boulder, a trip over a log or a startled duck under a branch. Keep input live. Keep the camera and simulation at normal speed. On the next distinct hit within six seconds, freeze score and trigger one tag.
- Represent Luna with far, close and tagging poses driven by the chase state. Let the panther follow the trail of Ottie's recent positions, low in frame. No pathfinding or separate damage system. The cue that danger has passed is Luna visibly falling back.

## Fair, endless ground

Keep Ottie near the origin and move reusable trail sections toward the camera. Store distance separately. Pick from a small library of authored patterns using a recorded seed. Track each pattern's identity and section offset to reproduce bad joins. Reset consumed hazards on reuse. Choose scenery independently of obstacles so the same glade can carry more than one pattern. Din wants the order, lanes and combinations of obstacles to keep changing so runs never feel repetitive.

These rules describe the first build. [Phase 9](PHASES.md#phase-9) replaces the steady speed and gaps. Din approved the [measured pace](reviews/phase-9.md#how-it-climbs), and the [harder runs](reviews/harder-runs.md) carry it on to 5,000 m. [Phase 10](PHASES.md#phase-10) adds boulders, the first hazard that moves. Their [clear lane](reviews/phase-10.md#a-clear-lane) is worked out from the speed.

Aim for a decision every two seconds. Use the same mix of 14, 16 and 18 meter gaps throughout the run to vary the rhythm without increasing difficulty. Leave at least 16 meters after a center trunk, because a shorter gap [hides the next center hazard](reviews/phase-2.md#measurements-for-unity). Give clear sight of each hazard at least 1.5 seconds before reaching it. At 8 meters per second that requires 12 unobstructed meters. Tune speed and sight time together from recordings.

For each entry lane, evaluate each row with the actual movement durations, remaining recovery time and at least 0.5 seconds reserved for human reaction after the hazard becomes readable. Carry reachable lanes and action states forward. Reject a join that forces a collision from any legal entry lane. Check every permitted join and run seeded longer sequences. A clear path in a data file still needs a camera check on the phone.

## Art direction for Blender

### Ottie

Explore simplified looks from the [supplied portrait](RESEARCH.md#source-portrait) with Din. Use the selected character sheet to build a complete, unrigged model in `Art/Characters/Ottie.blend`. Keep a relaxed upright pose with space between the paws and the belly. Review the finished materials and textures in matching front, side, back and three-quarter stills.

Preserve the circular black frames, cream muzzle, two teeth, little rounded ears, warm coat and dark paws. Keep the cheek and crown tufts. Check the fine Blender groom and the lighter textured mesh separately in motion. Let the glasses arms peek beyond the cheek outline. Keep the heavy tapered tail clear of the feet. Record the model's dimensions in meters. Treat the back as a design choice to review with Din.

Preserve the neutral model as the scale reference. In a separate working copy, [rig and animate Ottie](PHASES.md#ottie-in-motion). Test an in-place stride over moving ground in Blender using the [proposed timings](#controls-before-animation). Record stride length and clip durations so we can retime them after playtesting.

### Grove

Use the [five approved images](reviews/phase-2.md#approved-blender-references) as five positions on one trail in `Art/World/Grove.blend`. Link the [neutral Ottie collection](reviews/phase-1.md#measurements-for-the-grove) for scale. His height including fur is about 1.195 m. Keep the model at its original scale with the soles at Z = 0, forward along −Y and +Z up.

Start [2A](PHASES.md#phase-2a) with a 6 m wide trail, 2 m between lane centers and 12 m of clear sight. Try 64 m of travel, eight seconds at 8 m/s, with enough scenery beyond the last view to hide the end. In the 9:16 frame, aim for Ottie to occupy about a fifth of the height with his feet about 86% down. Test a gentle sideways camera follow if the outside lanes crop him. These are starting values. Record the settings that keep the route clear.

In [2B](PHASES.md#phase-2b), give the ground sections matching edges and measured join points. In [2C](PHASES.md#phase-2c), keep editable sources and instance the scenery. Oversized red caps set the scale. Thick roots overhead frame a bright opening. Place the blue bells and curled fern so they pass the camera as the last red cap slips out of view.

In [2D](PHASES.md#phase-2d), finish one patch of Strawberry Glade, then the Root Cathedral and their transitions. Paint moss in cool masses against warm ground. Put grass and the strongest bark detail at the margins. Use painted gradients, simple lighting and a small grounded shadow. Omit particle systems and animated light effects.

In [2E](PHASES.md#phase-2e), reserve hanging leaf fringes for low branches. Keep obstacles separate from the ground and test identical placements in sun and shade. In [2F](PHASES.md#phase-2f), check all joins and sightlines in the complete grove. Hand off the saved camera, measurements and review renders to the Unity prototype. Timed collision tests belong to Phase 3.

### Luna and motion

In Phase 5, model Luna in `Art/Characters/Luna.blend` and rig her. Use Ottie's Phase 1 rig and actions. Contrast Ottie's upright bounce with a long, low feline bound. Use blue-black planes, a lighter ear edge and a curved tail to separate the panther from shaded ground. A paw to the shoulder ends the chase. Keep the pose playful. When close, show just enough head and shoulders to signal risk without covering Ottie's feet.

Use Ottie's grin in the opening and a surprised blink at the tag. Check one in-place stride per character in Unity before integrating the other clips. Match foot travel to speed. Lean into a lane change, delay the tail, tuck the paws over a log and flatten into a feet-first slide. Add landing compression without scaling the glasses. Blend the stumble over locomotion. Keep the camera steady during impacts and clear of the next decision. Use only short local sound cues for steps, contact and Luna approaching if available. Gameplay must be readable on mute.

## Toolchain and verification

- Use the installed [Unity 6.7 LTS](https://unity.com/blog/unity-6.7-lts-is-now-available), [6000.7.1f1](https://unity.com/releases/editor/whats-new/6000.7.1f1), with iOS support, Universal 3D and C#. Keep the Editor version and package lock under version control. Use the Input System and Unity Test Framework. Start with a small follow camera and local storage for the best distance. No service dependencies.
- Start with installed [Blender 5.2.2 LTS](https://www.blender.org/releases/5-2/) to keep the first export reproducible. It is an earlier patch in the supported series. Keep editable scenes outside Unity. During integration, export [FBX](https://docs.unity.com/en-us/engine/6000.7/manual/assets-and-media/asset-types/assets-supported-types) with baked clips, one explicit root per actor and external textures. Use [Generic rigs](https://docs.unity.com/en-us/engine/6000.7/manual/assets-and-media/asset-types/models/importing/fbximporter-rig) for the custom tails and silhouettes. Check scale, orientation, looping and materials after import. Phase 5 [used its own files instead of FBX and Generic rigs](reviews/phase-5.md#decision-for-din), which Din accepted on 23 December 2026.
- Generate a [local Xcode project](https://docs.unity.com/en-us/engine/6000.7/manual/platform-specific/iphone/ios-building-and-delivering/build-process). Xcode 27.0 is installed. Verify signing and access to a physical iPhone during the build. Record the device and iOS version. Simulation can catch framing problems. Touch latency, sustained frame timing and heat require hardware.
- [Profile URP on device](https://docs.unity.com/en-us/engine/6000.7/manual/analysis/graphics-performance-profiling/in-urp/understand-performance/understand-performance). Target 60 fps, about 16.7 ms per frame. Log median and 95th percentile frame intervals after warm-up and compare minutes two and ten. Check pool sizes, memory, late frames at section joins, crashes and console errors. Reduce distant foliage and overdraw first if needed. Phase 6 [ran ten minutes on an iPhone 17 Pro](reviews/phase-6.md#on-the-iphone) with one late frame.

Follow the [phase checks](PHASES.md) to separate control testing, art review and device evidence. Test offline. Distribution stays out of this plan.
