# Luna's idle and run

**Approved by Din on 23 December 2026.** This covers her look, rig, coat, idle and run. The rest of Phase 5 is still open.

[Watch the film](../../Art/Review/Luna/Luna.mp4). It shows the [idle](../../Art/Review/Luna/Idle.mp4) once at full length and once close on her face, then the [run](../../Art/Review/Luna/Run.mp4) from the front, the side, in slow motion and from the chase camera. Her look follows the [approved sheet](../../Art/Concept/Luna/05-velvet-v2-turnaround.png).

This is the first part of [Phase 5](../PHASES.md#phase-5). Her [crouch, bound and tag](luna-moves.md) have their own review. The Unity export and the swap with the stand-ins come later. Nothing here has been tested in the game.

## What to look for

1. **Attitude.** In the idle she notices something to her left, lifts a brow and smirks on one side. She taps her toes twice, checks the other way and closes her eyes slowly on the way back.
2. **Weight.** Her hips lead when she shifts from one side to the other. Shoulders, ears and tail arrive later. All four paws stay planted, apart from the toe taps.
3. **Gallop.** Look for two moments in the air. She stretches long after the hind paws push off, then gathers tight after the front paws leave.
4. **From behind.** The game shows this view most. Her tail swings to one side so that her paws and the trail ahead stay visible.

![Ten moments of one gallop stride from the side](../../Art/Review/Luna/Run-strip.png)

## Timing

| Action | Frames at 60 fps | Notes |
| --- | --- | --- |
| Idle | 1 to 360, six seconds | Frame 361 repeats frame 1. Leave it out when looping. |
| Run | 1 to 30, half a second | Frame 31 repeats frame 1. One stride covers 4 m at 8 m/s, in place. |

Ottie's stride takes 24 frames and covers 3.2 m. The two line up again every two seconds.

| Paw | Lands on frame | Leaves on frame |
| --- | --- | --- |
| Right hind | 1 | 5 |
| Left hind | 3 | 7 |
| Left front | 15 | 19 |
| Right front | 18 | 22 |

## Checks

Blender 5.2.2 ran these on the committed sculpt and rig, before the coat was added. The coat has its own check.

| Check | Result |
| --- | --- |
| Loops | Both actions repeat with no measurable jump in the skin, and their speed matches across the join. |
| Run contacts | A planted paw slips at most 0.91 mm and stays within 0.14 mm of the ground. |
| Run clearance | No paw crosses another paw, the belly or the tail at 60 points in the stride. |
| Idle contacts | Planted pads slip less than 0.01 mm. A tapping toe sinks at most 0.44 mm into the ground. |
| Coat | No hair crosses her eyes, nose, mouth or pads in the neutral pose. |

The checks do not test her tail or cheeks against her body in the idle, or her chin against her chest in the run.

## Known flaws

Nobody has watched the motion live yet. It was judged from still frames, frame-to-frame measurements and two rounds of review.

- **Unity.** Nothing is in the game. The eye, lid, elbow, knee and heel shapes must be baked for the export, and each skin point uses up to eight joints. The hair needs a game version of its own.
- **Blend.** There is no transition between the idle and the run.
- **Light.** Two studio lights beside the chase camera are dimmed to 65% in that shot because they turned her back pale. Check her again in the game's light.
- **Push-off.** At full stretch her haunch stays round and the lower leg comes out from under it, without a clear line through the knee.
- **Landing.** The front paws gain speed abruptly as they touch down. It shows only in slow motion.
- **Gather.** Her wide paws bunch close together in the air, so single legs are hard to tell apart for about five frames.
- **Coat.** Hairs at the tip of the tail spread a little from behind. The tuft on top of her head ends in a blunt step.
- **Eyes.** In a few half closed frames a thin amber line shows under the lid. In the long look her far lash and brow stand slightly past the outline of her face.
- **Gaze.** From the front, her irises sit toward her nose with white on the outer sides, as on the approved sheet. If that reads as cross-eyed in motion, they can be parted further.
- **Front paw from behind.** Part of a front paw shows beside her left hip in about a third of the stride.
- **Quiet start.** The first 80 frames of the idle move the least.

## Reproduce

Run from the project root. Every step before the film takes a few minutes in total. The film has 845 pictures and took about an hour on this Mac. It picks up where it stopped if interrupted.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
"$B" --factory-startup -b --python-exit-code 1 -P Art/Tools/build_luna.py -- build
"$B" --factory-startup -b --python-exit-code 1 -P Art/Tools/build_luna_rig.py
"$B" --factory-startup -b --python-exit-code 1 -P Art/Tools/luna_idle.py -- .work/luna/rig/Luna-Rig.blend .work/luna/motion/Idle.blend
"$B" --factory-startup -b --python-exit-code 1 -P Art/Tools/luna_run.py -- .work/luna/rig/Luna-Rig.blend .work/luna/motion/Run.blend
"$B" --factory-startup -b --python-exit-code 1 -P Art/Tools/check_luna_run.py -- .work/luna/motion/Run.blend
"$B" --factory-startup -b --python-exit-code 1 -P Art/Tools/build_luna_animation.py
"$B" --factory-startup -b .work/luna/film/Luna-Animation.blend --python-exit-code 1 -P Art/Tools/render_luna_film.py
python3 Art/Tools/review_luna_film.py
```
