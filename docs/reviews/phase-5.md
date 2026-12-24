# Phase 5 | Ottie and Luna in the game

**Approved by Din on 23 December 2026.** The finished Ottie and Luna have replaced the stand-ins. The forest is still made of simple shapes until [Phase 6](../PHASES.md#phase-6).

[**Watch the 30-second chase**](../../Art/Review/Characters/Game.mp4). It is the same run as the [Phase 4 film](../../Art/Review/Run/Chase.mp4), with the same moves, hits and distance.

![The wink, Luna's leap, the run, the slide, Luna close behind and the tag](../../Art/Review/Characters/Game.png)

Luna's own films are approved: her [idle and run](#lunas-idle-and-run) below, and her [crouch, bound and tag](luna-moves.md).

## Try it

The final build is on the iPhone 17 Pro. In Unity, open `Assets/Scenes/Run.unity` and press Play. Use the arrow keys to move, Space for the big button and Escape to pause.

| Do this | Expect | Why it matters |
| --- | --- | --- |
| Wait five seconds on the opening screen | Ottie looks back at Luna and winks with the eye you can see | This is the closest view of both coats |
| Tap | Luna leaps after him as the view swings behind | The approved bound has to stay in view |
| Slide, jump and dodge quickly | No snapping. Glasses and tail stay on | Fast changes are the hardest test of the clips |
| Hit one obstacle | He flashes and trips. Luna closes in low behind him | You must still see the next row |
| Hit another while she is close, once from a jump | He lands, she pats his shoulder and he turns with a sheepish grin | The tag can start from any move, in any lane |

![Five moments photographed on the iPhone 17 Pro](../../Art/Review/Characters/Phone.png)

## Finish checks

| Check | Result |
| --- | --- |
| Clean reimport | Passed. A fresh clone with no Unity cache kept both rigs, their size and their materials. Ottie has 39 joints and 10 clips and stands 1.165 m tall. Luna has 59 joints and 5 clips and stands 1.048 m. All 12 character tests and 8 replays passed there. |
| Foot drift | Passed. At running speed a planted foot slips 0.0 mm a frame for Ottie and at most 0.2 mm for Luna. |
| Snapping in the loops | Passed. No loop moves further at its seam than it does elsewhere. |
| Snapping between moves | Passed. The sharpest change is 173 mm in one frame, entering a slide. The limit is 200 mm. |
| Slide | Passed. The glasses drift 0.000 mm from his head and the tail joints open 0.000 mm. He stays under the branch, 0.952 m at his highest. |
| Same replay | Passed. Eight runs saved with the stand-ins give the same contacts and score with the finished characters. |
| Next hazard visible | Passed. Over 3,960 frames Luna reaches at most 12.8% up the screen and stays below his feet. The next row is always above her. |
| Tag | Passed in all three lanes, from a run, jump or slide. Her paw presses 27 to 36 mm into his fur. In the approved film it is 30 mm. |
| Match with Blender | Passed. The worst joint is 0.001 mm away over all 15 clips. |

All 70 rule tests and 39 scene tests pass. Five more only save review pictures or replays and are skipped unless asked for.

## On the iPhone

The app played itself for 60 seconds on an iPhone 17 Pro with iOS 27.2.1, at the full 1206 x 2622. It took three hits, so Luna was on screen for more than a third of the frames.

| Measure | Opening close-up | Run |
| --- | --- | --- |
| Median frame | 16.64 ms | 16.65 ms |
| 95th percentile | 17.25 ms | 17.12 ms |
| Longest frame | 18.92 ms | 18.71 ms |
| Graphics chip, average | 8.91 ms | 9.99 ms |
| Graphics chip, longest | 9.37 ms | 22.40 ms |

A frame at 60 fps lasts 16.7 ms. The app used 140 MB of memory.

**One long frame is unexplained.** An earlier build had a single 182 ms frame in a 60-second run. It did not come back in the next three timed runs, two of them the full 60 seconds. Taking pictures on the phone also costs a frame of about 49 ms, so timed runs take none. The app now reports which frame was longest, so Phase 6 can catch it if it returns.

## Decision for Din

**The characters do not use FBX or Unity's Generic rigs.** The [plan](../PLAN.md#toolchain-and-verification) asked for both. FBX cannot carry the way Ottie's skin bends, Luna's eight joints per point, the combed hair roots or the facial shapes. Using it would have changed the characters you approved.

Instead, Blender writes its own compact files and a small renderer in the game draws them. The cost is that Unity's animation window cannot preview or retime these clips. Changes go through Blender and the export below. Din accepted this change with Phase 5 on 23 December 2026.

## How it works

- **Two models each.** A detailed one for the opening close-up and a lighter one for the chase. The detailed one is released once the view has swung behind.
- **Coat.** Four thin shells of fur plus 12,000 loose hairs. Each character has a soft shadow of its own.
- **Clips.** [Ottie's moves](../../Game/Assets/Scripts/Game/Actors/OttieMoves.cs) are timed to the tested jump, slide and dodge. The rules still decide every hit. Animation never does.
- **Left and right.** Both characters can be mirrored, so Luna tags whichever side is open.

## Fixed along the way

A fresh review of the first version found no blockers but a list of real flaws. These are fixed:

- The hit flash washed out his color.
- A tag in the middle of a jump or slide left her paw short or his feet off the ground.
- Luna popped in and out, jumped sideways into the tag and leapt off screen in the opening.
- Entering a slide lifted his whole body by 5 cm. He now folds his knees. Two test limits were loosened for a while to pass this. Both are back at 200 mm and 20 mm.
- In the look-back he turned too far, so his face was hidden. He also winked with the eye behind the far lens.

## Limits

- **Hidden behind leaves.** A branch he has just passed turns see-through and tints his coat green for a moment. That is the approved Phase 3 fade. Real leaves in Phase 6 need another look.
- **Coat from behind.** The chase coat has far fewer hairs than the film, so it looks smoother.
- **Dodges.** Luna still leaves the screen briefly when Ottie dodges, as in Phase 4. In the fastest lane changes the tip of his tail comes within 0.6% of the screen edge.
- **Luna's details.** The tips of her hairs drift a little at sharp bends.
- **Room for the forest.** The graphics chip already takes 10 ms of the 16.7 ms on average, before the finished grove arrives. This is the main risk in Phase 6. The detailed models also keep about 39 MB in memory after the opening, which can be reclaimed.
- **Not yet tested.** No ten-minute run on the phone, so heat is unknown. Every timed run was automatic. No full run was played by hand.
- **Old stand-ins.** Their two prefabs are still in the project. The game no longer uses them.

## Rebuild it

Run the [Unity checks](../PHASES.md#unity-checks) first. Then, from the repository root:

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
editor="/Applications/Unity/Hub/Editor/6000.7.1f1/Unity.app/Contents/MacOS/Unity"
# Characters, from the approved Blender files
"$B" --factory-startup -b Art/Characters/Ottie-Film-Animation.blend --python-exit-code 1 -P Art/Tools/export_ottie_phone.py
"$B" --factory-startup -b Art/Characters/Ottie-Film-Animation.blend --python-exit-code 1 -P Art/Tools/export_ottie_game.py
"$B" --factory-startup -b Art/Characters/Luna.blend --python-exit-code 1 -P Art/Tools/export_luna_game.py
"$B" --factory-startup -b Art/Characters/Luna.blend --python-exit-code 1 -P Art/Tools/check_luna_game.py
# Materials, settings and the scene
"$editor" -batchmode -quit -projectPath "$PWD/Game" -executeMethod OttieRun.IosBuild.Configure -logFile .work/configure.log
# The film
mkdir -p .work/characters
OTTIE_STEP=1 OTTIE_OUT="$PWD/.work/characters" "$editor" -batchmode -projectPath "$PWD/Game" -runTests -testPlatform PlayMode -testFilter OttieRun.Tests.Recording.Save_the_chase -logFile .work/characters.log
ffmpeg -framerate 60 -i .work/characters/%04d.jpg -c:v libx264 -crf 20 -preset slow -pix_fmt yuv420p -movflags +faststart Art/Review/Characters/Game.mp4
```

Build and install for the iPhone with the [Phase 3 commands](phase-3.md#reproduce). With the phone unlocked, this waits ten seconds on the opening, plays for a minute, takes three hits and saves `frames.txt`:

```sh
xcrun devicectl device process launch --console --terminate-existing --environment-variables '{"OTTIE_PILOT":"60","OTTIE_SEED":"1","OTTIE_WAIT":"10","OTTIE_TRIPS":"2 14 24"}' --device "$PHONE" com.dind.ottierun
xcrun devicectl device copy from --device "$PHONE" --domain-type appDataContainer --domain-identifier com.dind.ottierun --source Documents --destination .work/phone-run
```

## Luna's idle and run

**Approved by Din on 23 December 2026.** This covers her look, rig, coat, idle and run. The notes below are from that review.

[Watch the film](../../Art/Review/Luna/Luna.mp4). It shows the [idle](../../Art/Review/Luna/Idle.mp4) once at full length and once close on her face, then the [run](../../Art/Review/Luna/Run.mp4) from the front, the side, in slow motion and from the chase camera. Her look follows the [approved sheet](../../Art/Concept/Luna/05-velvet-v2-turnaround.png).

This is the first part of [Phase 5](../PHASES.md#phase-5). Her [crouch, bound and tag](luna-moves.md) have their own review. She has since been brought into the game, as described above.

### What to look for

1. **Attitude.** In the idle she notices something to her left, lifts a brow and smirks on one side. She taps her toes twice, checks the other way and closes her eyes slowly on the way back.
2. **Weight.** Her hips lead when she shifts from one side to the other. Shoulders, ears and tail arrive later. All four paws stay planted, apart from the toe taps.
3. **Gallop.** Look for two moments in the air. She stretches long after the hind paws push off, then gathers tight after the front paws leave.
4. **From behind.** The game shows this view most. Her tail swings to one side so that her paws and the trail ahead stay visible.

![Ten moments of one gallop stride from the side](../../Art/Review/Luna/Run-strip.png)

### Timing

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

### Checks

Blender 5.2.2 ran these on the committed sculpt and rig, before the coat was added. The coat has its own check.

| Check | Result |
| --- | --- |
| Loops | Both actions repeat with no measurable jump in the skin, and their speed matches across the join. |
| Run contacts | A planted paw slips at most 0.91 mm and stays within 0.14 mm of the ground. |
| Run clearance | No paw crosses another paw, the belly or the tail at 60 points in the stride. |
| Idle contacts | Planted pads slip less than 0.01 mm. A tapping toe sinks at most 0.44 mm into the ground. |
| Coat | No hair crosses her eyes, nose, mouth or pads in the neutral pose. |

The checks do not test her tail or cheeks against her body in the idle, or her chin against her chest in the run.

### Known flaws

Nobody has watched the motion live yet. It was judged from still frames, frame-to-frame measurements and two rounds of review.

- **Blend.** The Blender file has no transition between the idle and the run. The game blends them.
- **Light.** Two studio lights beside the chase camera are dimmed to 65% in that shot because they turned her back pale. Check her again in the game's light.
- **Push-off.** At full stretch her haunch stays round and the lower leg comes out from under it, without a clear line through the knee.
- **Landing.** The front paws gain speed abruptly as they touch down. It shows only in slow motion.
- **Gather.** Her wide paws bunch close together in the air, so single legs are hard to tell apart for about five frames.
- **Coat.** Hairs at the tip of the tail spread a little from behind. The tuft on top of her head ends in a blunt step.
- **Eyes.** In a few half closed frames a thin amber line shows under the lid. In the long look her far lash and brow stand slightly past the outline of her face.
- **Gaze.** From the front, her irises sit toward her nose with white on the outer sides, as on the approved sheet. If that reads as cross-eyed in motion, they can be parted further.
- **Front paw from behind.** Part of a front paw shows beside her left hip in about a third of the stride.
- **Quiet start.** The first 80 frames of the idle move the least.

### Reproduce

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
