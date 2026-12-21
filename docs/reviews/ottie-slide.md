# Ottie | Feet-first slide

[Watch the slide](../../Art/Review/Ottie/Slide.mp4) at full speed. The half-speed front view starts at 1.60 seconds. With the bar hidden, watch Ottie's expression change as his feet come forward. His right heel takes the first step at 4.20. The three-quarter view returns at 4.80 for the last half-speed pass. Pause at 6.87 to see the gap above the glasses.

[Compare the side and rear views](../../Art/Review/Ottie/Slide-contacts.mp4). The quarter-speed replay starts at 1.60 seconds. On the left, the orange marks travel with the ground at each running step. Watch the left heel start sliding at 4.33 and the right join at 4.67. At 6.80 the right heel catches the next orange mark. On the right, follow the swing of the tail through that step.

[Watch the short loop](../../Art/Review/Ottie/Slide-loop.webp) or open [Ottie-Animation.blend](../../Art/Characters/Ottie-Animation.blend) and set the Timeline preview to **734 through 829**. Jump to 734 and press Space to loop at 60 fps. Ottie pushes off his right toes, leads with his left heel and leans back under the green bar. His right foot takes the first running step out.

![Ottie grins under the bar with both heels on the ground at frame 796](../../Art/Review/Ottie/Slide.png)

## What to watch

1. **Drop.** Step from 767 to 775. The right toes leave the ground and the left heel reaches forward. The right leg swings under the belly and joins the glide at 780.
2. **Clearance.** Pause at 796. The chin tucks, both toes point up and the paws spread to balance the lean. From behind, look for the glasses above the ears and the sweep of the tail. The reclining body hides the soles from this angle.
3. **Return to Run.** The right heel lifts after 806 and catches the ground at 812 as the left heel finishes sliding. Watch the right sole flatten, then roll onto the toes at 815. The left foot lands at 824.

![Eight side views of Ottie's slide above the matching rear views](../../Art/Review/Ottie/Slide-poses.png)

Read across at frames 767, 775, 780, 796, 806, 812, 815 and 820. Each view is 192 pixels square. Compare the height of the glasses in the fourth column with the first running step in the sixth.

## Play and edit

In Blender's **Animation** workspace, select **Slide** on the **Slide** track in the Nonlinear Animation editor. With the pointer over the strip, press Tab to edit the keys. Press Tab again to leave strip editing. Keep hand edits in a working copy.

| Scene frames | Action | Local playback | Duration |
| --- | --- | --- | --- |
| 734 to 751 | Run | 7 to 24 | 0.30 s |
| 752 to 823 | Slide | 1 to 72 | 1.20 s |
| 824 to 829 | Run | 1 to 6 | 0.10 s |

Slide starts and ends on the left step. Its keys at 1 and 73 match Run 1 in position and slope. Keep the last key for its tangent. Exclude it when playing Slide. Frame 830 repeats the opening pose of the complete 1.60 s preview.

**Root** stays at the origin. **Body** lowers the hips. The two **Foot IK** controls raise the toes while keeping the rounded heels down. Use **Heel** and **Roll** for the running steps. The [posing guide](ottie-rig.md#find-a-control) covers the tail, expression and other controls. The single shelf pose **08 Slide** is a separate rig test.

For earlier clips, set the Timeline preview range, jump to its start and press Space. Use 1 through 24 for [Run](ottie-run.md), 25 through 504 for [Idle and Ready](ottie-ready.md), 506 through 625 for [both dodges](ottie-dodge.md) or 627 through 732 for [Jump and Landing](ottie-jump.md). The closing poses at 505, 626 and 733 remain intact.

### Timing for integration

The [proposed 0.62 s](../PLAN.md#controls-before-animation) is the left heel's glide, from 775 to 812. Those 37 intervals take 0.617 s. At 8 m/s the ground moves 4.93 m. The heel slides 4.85 m relative to the ground as Ottie draws it 8 cm back toward him. Both heels glide together for 26 intervals, from 780 to 806.

**Slide | Clearance** in **Studio** is a practice bar. Its underside is 98 cm above the ground. The [still](../../Art/Review/Ottie/Slide.png) shows the bar over the crown. Leave Studio out of character exports. The bar height and the approach and recovery steps are choices for this Blender study.

Including the hair, Ottie stays below 98 cm from frame 778 through 804, about 0.43 s. He is taller on entry and recovery. Measure the safe swipe window against the actual branch and moving body volume in Unity. Retest entry from either foot and sideways steering while low. Keep the controller responsive through the return to Run.

## Verification

Run these checks from the repository root in Blender 5.2.2 LTS. Each command opens the saved animation in a fresh process. Strip edits and changes to the preview range stay in memory.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
A=Art/Characters/Ottie-Animation.blend
for clip in run ready dodge jump slide
do
  "$B" --factory-startup --disable-autoexec -b "$A" --python-exit-code 1 -P "Art/Tools/check_ottie_$clip.py" || break
done
```

The [slide checker](../../Art/Tools/check_ottie_slide.py) measures sliding heels against the moving ground and checks loaded running steps separately. It tests both [skinning modes](ottie-rig.md#skin-and-fur), the control curves, isolated action, combined timeline, camera framing and visible groom.

| Check | Observation |
| --- | --- |
| Playback | The 96 frames and closing pose matched the isolated actions after switching shelf poses. Both cuts matched in value and tangent. Entering and leaving strip editing preserved the sampled poses. |
| Running | Five stances at 25 samples each. Maximum height error stayed below 0.138 mm. Cumulative slip stayed below 0.203 mm per stance. |
| Gliding | 297 left heel samples and 209 right heel samples. The largest floor error stayed below 0.001 mm. The toes stayed raised. |
| Deformation | Preserve Volume and linear skinning each passed 384 quarter-frame samples. Both ankles met their targets within 0.001 mm. The body cleared its self-intersection and floor checks. |
| Clearance | Across 44 quarter-frame samples where the character mesh overlapped the bar along the path, the top of the mesh stayed at least 9.1 cm below its underside. |
| Coat | The conservative hair envelope cleared the bar by at least 6.37 cm across 45 overlapping samples. All 405,399 strands followed the character on each playback frame. The largest anchor error was below 0.001 mm. |
| Glasses | The rims stayed attached to the bridge and temples and cleared both eyes and lids. The jump bar stayed hidden throughout the slide. |
| Appearance | The smallest mesh margin across the four cameras was 6.85%. At 14 degrees above horizontal, at least 45.8% of the sightlines to each loaded running heel reached the heel region before hair. |
| Earlier animation | All 21 prior actions matched their source keys and handles. Controls, deform matrices and camera assignments matched across frames 1 through 733. A fresh build from the separate rig reproduced all 22 actions and the full timeline through 830. |
| Short loop | All 48 poses in the 480 by 480 WebP matched their three-quarter renders and timestamps. The loop lasts 1,600 ms at 30 fps. |
| Slide movie | All 480 poses and timestamps matched at 60 fps. The 1280 by 1280 movie has 96 frames at full speed followed by 192 frames per half-speed view. |
| Side and rear | Both halves of the 1792 by 896 replay matched at all 480 timestamps. The first 96 frames play at full speed and the next 384 at quarter speed. All 16 images on the pose sheet matched the intended poses. |
| Moving ground | In the 896 pixel side renders, the orange marks stayed within 0.048 pixel of their expected centers at 8 m/s, with 13 samples per running step. |
| Small view | At 192 pixels square, five to six rows of background separated Ottie from the bar in the side replay at all 29 quarter-frame samples from 791 through 798. |

## Rebuild a draft

Start with the [posing rig](../../Art/Characters/Ottie-Rig.blend). The following commands recreate the previous clips and apply the [slide builder](../../Art/Tools/build_ottie_slide.py). They replace the corresponding ignored drafts under `.work/` and omit subsequent hand edits. The saved character files stay intact.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
source_file=Art/Characters/Ottie-Rig.blend
for clip in run ready dodge jump slide
do
  "$B" --factory-startup --disable-autoexec -b "$source_file" --python-exit-code 1 -P "Art/Tools/build_ottie_$clip.py" || break
  source_file=".work/$clip/animation.blend"
done
"$B" --factory-startup --disable-autoexec -b .work/slide/animation.blend --python-exit-code 1 -P Art/Tools/check_ottie_slide.py
```

## Render the views

The [renderer](../../Art/Tools/render_ottie_slide.py) samples the animation at half-frame intervals for the three-quarter and front views, with 192 images at 36 Cycles samples per view. The side and rear views use quarter-frame intervals, with 384 images at 24 samples per view. Run one angle at a time.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
A=Art/Characters/Ottie-Animation.blend
for shot in slide front profile chase
do
  "$B" --factory-startup --disable-autoexec -b "$A" --python-exit-code 1 -P Art/Tools/render_ottie_slide.py -- "$shot" || break
done
```

Append the first and last output indices to resume part of a shot. For the [still](../../Art/Review/Ottie/Slide.png), use `-- slide 125 125` and copy `.work/slide/slide/0125.png` to `Art/Review/Ottie/Slide.png`.

### Make and check the replays

Use Blender's Python for NumPy. The [slide script](../../Art/Tools/review_ottie_slide.py) uses `ffmpeg` and `ffprobe` on the shell path. The loop also needs `img2webp`. The tested versions are FFmpeg 9.0.2 and libwebp 1.6.0.

| Command argument | Render folders under `.work/slide/` | Output under `.work/slide/review/` |
| --- | --- | --- |
| `loop` | `slide` | `Slide-loop.webp` |
| `slide` | `slide`, `front` | `Slide.mp4` |
| `contacts` | `profile`, `chase` | `Slide-contacts.mp4`, `Slide-poses.png` |

```sh
P=/Applications/Blender.app/Contents/Resources/5.2/python/bin/python3.13
"$P" Art/Tools/review_ottie_slide.py loop
"$P" Art/Tools/review_ottie_slide.py slide
"$P" Art/Tools/review_ottie_slide.py contacts
```

The [replay checks](../../Art/Tools/review_ottie_motion.py) verify the timestamps and compare each decoded frame to the source renders at 192 pixels per view. Each frame must match its intended pose more closely than either neighbor. The side and rear views are checked separately. Inspect the results before copying them to `Art/Review/Ottie/`.
