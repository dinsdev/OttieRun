# Ottie | Trip and recovery

[Watch the short loop](../../Art/Review/Ottie/Trip-loop.webp) or open [Ottie-Animation.blend](../../Art/Characters/Ottie-Animation.blend) and press Space. The preview loops **831 through 926** at 60 fps. Watch the right foot twice. The left toes catch the green bar between those two steps.

## What to watch

1. **The missed step.** Starting at 861, follow the right foot from heel to toe. At 865 the left foot clips the bar. It swings back instead of reaching the ground.
2. **The catch.** The [right heel reaches forward](../../Art/Review/Ottie/Trip.png) at 873 and lands again at 875. Ottie pitches forward, throws his paws out and squeezes his eyes shut. Follow the tail as his knees bend.
3. **The scramble.** At 882 the left heel finally lands. Watch the spacing of the next four steps widen as the head comes back up and the grin returns.

## Play and edit

In Blender's **Animation** workspace, select **Trip** or **Recovery** on the **Trip + Recovery** track. With the pointer over the strip, press Tab to edit the keys. Press Tab again to leave strip editing. Save hand edits in a working copy.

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
| Transitions and closing pose | All 96 frames and the closing key matched the source actions. |
| Floor contact at 8 m/s | Nine running steps. Worst height error 0.138 mm and slip 0.203 mm. |
| Left toes at the bar | 177 samples from 863 to 874. The closest sampled toe vertex came within 0.364 mm of the ideal cylinder. No surface crossings detected. |
| Catch at 875, compression at 877 | The head dropped 25.9 cm from the snag. The paws spread 76.7 cm apart. |
| Deformation | 384 samples each with preserve volume and linear skinning. Maximum ankle error below 0.001 mm. |
| Framing | Minimum mesh margin 6.13% across all four cameras. |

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
for clip in run ready dodge jump slide trip
do
  "$B" --factory-startup --disable-autoexec -b "$source_file" --python-exit-code 1 -P "Art/Tools/build_ottie_$clip.py" || break
  source_file=".work/$clip/animation.blend"
done
"$B" --factory-startup --disable-autoexec -b .work/trip/animation.blend --python-exit-code 1 -P Art/Tools/check_ottie_trip.py
```

## Render the views

The [renderer](../../Art/Tools/render_ottie_trip.py) samples the three-quarter and front views twice per frame. Each view uses 192 images at 36 Cycles samples each. Profile and chase each use 384 images at 24 samples. Append the first and last output indices after the shot name to render a shorter range.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
A=Art/Characters/Ottie-Animation.blend
for shot in trip front profile chase
do
  "$B" --factory-startup --disable-autoexec -b "$A" --python-exit-code 1 -P Art/Tools/render_ottie_trip.py -- "$shot" || break
done
```

### Make and check the replays

Use Blender's Python for NumPy. The [review script](../../Art/Tools/review_ottie_trip.py) uses ffmpeg and ffprobe on the shell path. The loop also needs img2webp. The [replay checks](../../Art/Tools/review_ottie_motion.py) compare the decoded poses and timestamps with the original renders.

```sh
P=/Applications/Blender.app/Contents/Resources/5.2/python/bin/python3.13
"$P" Art/Tools/review_ottie_trip.py loop
"$P" Art/Tools/review_ottie_trip.py trip
"$P" Art/Tools/review_ottie_trip.py contacts
```
