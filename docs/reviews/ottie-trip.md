# Ottie | Trip and recovery

[Watch Ottie trip and recover](../../Art/Review/Ottie/Trip.mp4). The first 1.60 seconds play at running speed. The front view follows at half speed. At 4.80 seconds the three-quarter view returns at half speed.

[Compare the side and rear views](../../Art/Review/Ottie/Trip-contacts.mp4). At 1.60 seconds the replay switches to quarter speed. Watch the left toes at 3.87 seconds, the right heel at 4.53 and the left heel at 5.00. From behind, follow the tail as it swings against the lean. The orange marks in the side view move with the ground.

[Watch the short loop](../../Art/Review/Ottie/Trip-loop.webp) or open [Ottie-Animation.blend](../../Art/Characters/Ottie-Animation.blend) and press Space. The preview loops **831 through 926** at 60 fps. Watch for two right footfalls in a row. The left toes catch the green bar between them.

## What to watch

1. **The missed step.** Starting at 861, follow the right foot from heel to toe. At 865 the left foot clips the bar. It swings back instead of reaching the ground.
2. **The catch.** The [right heel reaches forward](../../Art/Review/Ottie/Trip.png) at 873 and lands again at 875. Ottie pitches forward, throws his paws out and squeezes his eyes shut. Follow the tail as his knees bend.
3. **The scramble.** At 882 the left heel finally lands. Watch the spacing of the next four steps widen as the head comes back up and the grin returns.

![Eight side and rear views from the last regular right step through the scramble](../../Art/Review/Ottie/Trip-poses.png)

From left to right, the columns show frames 861, 865, 871, 875, 877, 882, 890 and 905. The side view keeps the bar visible. The front and rear views omit it so the paws and soles stay in view.

## Play and edit

In Blender's **Animation** workspace, select **Trip** or **Recovery** on the **Trip + Recovery** track in the Nonlinear Animation editor. With the pointer over the strip, press Tab to edit the keys. Press Tab again to leave strip editing. Save hand edits in a working copy.

| Scene frames | Action | Local playback | Duration at 60 fps |
| --- | --- | --- | --- |
| 831 to 848 | Run | 7 to 24 | 0.30 s |
| 849 to 874 | Trip | 1 to 26 | 0.433 s |
| 875 to 920 | Recovery | 1 to 46 | 0.767 s |
| 921 to 926 | Run | 1 to 6 | 0.10 s |

Trip 1 matches Run 1. Trip 27 and Recovery 1 share the right heel catch. Recovery 47 rejoins Run 1. Keep each final key for the curve tangent and exclude it from playback. Frame 927 repeats the opening pose of the 1.60 s preview.

**Root** stays at the origin. Use **Body** for the weight shift, **Foot IK.L** for the recoil, **Heel** and **Roll** for the running steps. The [posing guide](ottie-rig.md#find-a-control) covers the arm, face and tail controls. Set the Timeline preview range and jump to its first frame to play [Run](ottie-run.md) at 1 through 24, [Idle and Ready](ottie-ready.md) at 25 through 504, [both dodges](ottie-dodge.md) at 506 through 625, [Jump and Landing](ottie-jump.md) at 627 through 732 or [Slide](ottie-slide.md) at 734 through 829.

### Timing for integration

The [first collision](../PLAN.md#controls-before-animation) is the cue at 865, local Trip 17. Use the preceding running steps for this Blender preview. In Unity, start the response on contact, blend over locomotion and keep steering available. The right heel catches him ten frames after the snag. The following steps come 7, 8, 9, 10 and 12 frames apart. The next normal left step is at 921, 0.933 seconds after the snag.

**Trip | Toe bar** in **Studio** is a 9 cm practice bar moving at 8 m/s. Omit Studio from exports. The actual fallen log, entry on either foot, collision timing and steering need tests in Unity. The proposed six-second chase window runs independently of this motion.

## Verification

The [trip checker](../../Art/Tools/check_ottie_trip.py) tests the strips against the isolated actions, the snag against the moving bar and each footfall against its own mark. It also checks the expression, tail lift, paw clearance, glasses, coat and cameras.

| Check | Saved preview |
| --- | --- |
| Transitions and closing pose | All 96 frames and the closing key matched the source actions. Values and tangents matched at all three cuts. Entering and leaving strip editing preserved the sampled poses. |
| Floor contact at 8 m/s | Nine running steps. Worst height error 0.138 mm and slip 0.203 mm. |
| Left toes at the bar | 177 samples from 863 to 874. The closest sampled toe vertex came within 0.364 mm of the ideal cylinder. No surface crossings detected. |
| Fur at the bar | The curved strands and their thickness cleared the cylinder by at least 5.69 mm at those 177 samples. The closest sample was at 866.875. |
| Coat attachment | All 405,399 strands followed the skin through 96 frames. The largest anchor error was below 0.001 mm. |
| Catch at 875, compression at 877 | The head dropped 25.9 cm from the snag. The paws spread 76.7 cm apart. |
| Deformation | 384 samples each with preserve volume and linear skinning. Maximum ankle error below 0.001 mm. |
| Framing | Minimum mesh margin 6.13% across all four cameras. In the rear view, at least 43% of the rays to each loaded heel reached it before adding fur. |
| Loop | 48 frames at 480 by 480. All poses and timestamps matched over 1,600 ms. |
| Trip movie | 768 by 768. All 480 poses and timestamps matched at 60 fps, including both view changes. |
| Side and rear | 1024 by 512. Both views matched all 480 timestamps, as did the 16 tiles on the pose sheet. |

From the repository root, use Blender 5.2.2 LTS. Each command opens the file in a fresh background session. Test edits stay in memory.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
A=Art/Characters/Ottie-Animation.blend
for clip in run ready dodge jump slide trip
do
  "$B" --factory-startup --disable-autoexec -b "$A" --python-exit-code 1 -P "Art/Tools/check_ottie_$clip.py" || break
done
```

## Rebuild a draft

Start with [Ottie-Rig.blend](../../Art/Characters/Ottie-Rig.blend). The [builder](../../Art/Tools/build_ottie_trip.py) adds Trip and Recovery to the slide preview. These commands replace ignored drafts under `.work/` and omit subsequent hand edits. They preserve all saved character files.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
source_file=Art/Characters/Ottie-Rig.blend
(
set -e
for clip in run ready dodge jump slide trip
do
  "$B" --factory-startup --disable-autoexec -b "$source_file" --python-exit-code 1 -P "Art/Tools/build_ottie_$clip.py"
  source_file=".work/$clip/animation.blend"
done
"$B" --factory-startup --disable-autoexec -b "$source_file" --python-exit-code 1 -P Art/Tools/check_ottie_trip.py
)
```

## Render the views

The [renderer](../../Art/Tools/render_ottie_trip.py) uses the saved framing and 8 m/s ground speed. For the current movies use `--quick`. The loop and still use the larger three-quarter renders. That renders each of the 96 whole frames in each view. The three-quarter and front views use 768 pixels at 16 Cycles samples. Profile and chase use 512 pixels at 12 samples. To render a subset, put the first and last output numbers between the shot name and `--quick`.

For a larger replay with new poses between whole frames, omit `--quick` from both the render and review commands. That renders 192 images per three-quarter and front view at 1280 pixels and 36 samples. Profile and chase use 384 images each at 896 pixels and 24 samples. The two sets use separate folders.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
A=Art/Characters/Ottie-Animation.blend
for shot in trip front profile chase
do
  "$B" --factory-startup --disable-autoexec -b "$A" --python-exit-code 1 -P Art/Tools/render_ottie_trip.py -- "$shot" --quick || break
done
```

The [still](../../Art/Review/Ottie/Trip.png) is output 85 from the full three-quarter render, scene frame 873. Render the whole shot for the [loop](../../Art/Review/Ottie/Trip-loop.webp) or append `85 85` for the still alone. The image goes to `.work/trip/trip/0085.png`.

```sh
"$B" --factory-startup --disable-autoexec -b "$A" --python-exit-code 1 -P Art/Tools/render_ottie_trip.py -- trip
```

### Make and check the replays

Use Blender's Python for NumPy. The [review script](../../Art/Tools/review_ottie_trip.py) uses ffmpeg and ffprobe on the shell path. The loop also needs img2webp. The [replay checks](../../Art/Tools/review_ottie_motion.py) compare the decoded poses and timestamps with the original renders. At half speed the quick review holds each pose for two frames. At quarter speed it holds for four. The output folder is `.work/trip/quick/review/` or `.work/trip/review/` for the larger replays.

```sh
P=/Applications/Blender.app/Contents/Resources/5.2/python/bin/python3.13
"$P" Art/Tools/review_ottie_trip.py loop
"$P" Art/Tools/review_ottie_trip.py trip --quick
"$P" Art/Tools/review_ottie_trip.py contacts --quick
```
