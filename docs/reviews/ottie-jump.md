# Ottie | Jump and landing

[Watch the jump and landing](../../Art/Review/Ottie/Jump.mp4). First Ottie clears the practice bar at full speed. The half-speed front view starts at 1.77 seconds. Watch his eyes drop to the landing spot and his left heel touch down at 4.30 seconds. The three-quarter view returns at 5.30 seconds for the final half-speed pass.

[Compare the side and rear views](../../Art/Review/Ottie/Jump-contacts.mp4). The cameras stay with Ottie. The orange marks on the left move with the ground. After one pass at full speed, the replay slows to quarter speed. Watch the right toes lift at 3.97 seconds, both heels clear the tail at 5.40 and the left heel land at 6.83.

[Watch the short loop](../../Art/Review/Ottie/Jump-loop.webp) or open [Ottie-Animation.blend](../../Art/Characters/Ottie-Animation.blend) and set the Timeline preview to **627 through 732**. Jump to 627 and press Space for the loop at 60 fps. The file opens on the [slide](ottie-slide.md).

![Ottie tucks both feet above the green practice bar at frame 681.5](../../Art/Review/Ottie/Jump.png)

## Watch the jump

1. **Push.** Scrub from 657 to 660. The right paw rolls from heel to toes. The left knee comes up first and the right arm swings forward.
2. **Tuck.** Pause at 681 or 682. Ottie brings both knees up, draws his paws in and looks down through the frames. The tail lifts to show both feet from behind. The top of the arc lies halfway between the two frames.
3. **Landing.** Step from 703 to 705. The heel touches first. The hips drop about 7 cm as the ears tip and the eyes narrow. Follow the tip of the tail through the rebound and the next right step at 715.

![Eight views from the side above the same eight views from behind](../../Art/Review/Ottie/Jump-poses.png)

Read each row from left to right at frames 657, 660, 669, 681.5, 695, 703, 705 and 710. Each view is 192 pixels square. The last three columns show how the heel catch turns into a running step.

## Play and edit

Use the Timeline preview range to replay a section. In the **Animation** workspace, select **Jump** or **Landing** on the **Jump + Landing** track. With the pointer over the strip, press Tab to edit its keys. Press Tab again to leave strip editing. Save hand edits in a working copy.

| Scene frames | Action | Local playback | Time at 60 fps |
| --- | --- | --- | --- |
| 627 to 644 | Run | 7 to 24 | 0.30 s |
| 645 to 702 | Jump | 1 to 58 | 0.967 s |
| 703 to 726 | Landing | 1 to 24 | 0.40 s |
| 727 to 732 | Run | 1 to 6 | 0.10 s |

Jump starts on the preceding left step at Run 1. Jump 59 and Landing 1 share the heel strike. Landing 25 rejoins Run 1. Keep the closing keys for their tangents and exclude them from playback. Scene frame 733 repeats the opening pose.

Earlier previews remain [Run](ottie-run.md) at 1 through 24, [Idle and Ready](ottie-ready.md) at 25 through 504 and [both dodges](ottie-dodge.md) at 506 through 625. Frames 505 and 626 hold the earlier closing poses.

### Timing for integration

The [proposed 0.72 s jump](../PLAN.md#controls-before-animation) is the **airborne interval** in this study. It runs from the last toe contact at 660 to the heel strike at 703, a span of 43 intervals or 0.717 s. At 8 m/s Ottie covers 5.73 m in the air. The step into the jump and the landing recovery belong to the Blender performance. Keep the swipe response and steering independent of those lead-in and recovery frames.

**Root** stays at the origin. **Body**, both **Foot IK** controls and both knee poles carry the rise and fall. The hips follow a parabola that rises 0.630 m above the takeoff pose. The legs fold under the belly and the arms open for the descent. Use the [posing guide](ottie-rig.md#find-a-control) to edit the six tail joints or change the expression.

**Jump | Clearance** is a 42 cm high practice bar in **Studio**. It moves past the rig at 8 m/s and only appears during this preview. Keep Studio out of exports. The bar gives a visual reference while the [grove](../PHASES.md#phase-2) is still to come.

In Unity, apply vertical travel once. If the controller supplies the arc, subtract that lift from the baked pose before applying controller motion. Retest the log dimensions, early and late swipes, takeoff from either foot and steering during flight with the actual controller.

## Verification

Run from the repository root with Blender 5.2.2 LTS. Each checker opens the saved character in a fresh process. Preview changes stay in memory.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
A=Art/Characters/Ottie-Animation.blend
for clip in run ready dodge jump
do
  "$B" --factory-startup --disable-autoexec -b "$A" --python-exit-code 1 -P "Art/Tools/check_ottie_$clip.py" || break
done
```

The [jump checker](../../Art/Tools/check_ottie_jump.py) compares both new actions with the combined timeline, checks the cuts against Run and samples the loaded foot as support rolls from heel to toe. It uses the [same contact and deformation checks as the dodges](../../Art/Tools/check_ottie_dodge.py).

| Check | Observed result |
| --- | --- |
| Playback | All 106 frames and the closing key matched the isolated actions after applying different library poses. Position and slope matched at all three cuts. Switching into and out of strip editing preserved the sampled poses. |
| Motion | Preserve Volume and linear skinning each passed 424 quarter-frame samples. Both ankles met their targets within 0.001 mm. Root stayed fixed and the body cleared its self-intersection checks. |
| Contact | Six stances at 25 samples each. The largest floor error was 0.138 mm. Cumulative slip stayed below 0.203 mm per stance against the moving marks. |
| Clearance | For the 49 quarter-frame samples where the character and bar overlapped along the trail, the lowest point of the character mesh stayed at least 19.4 cm above the top of the bar. This is a studio measurement before hair. |
| Silhouette | At 14 degrees above horizontal, 83.9% of rays to the left heel and 99.7% to the right reached the heel region at the apex before hair. The lowest result on a loaded heel was 47.8%. The smallest mesh margin across the four cameras was 6.68%. |
| Coat and glasses | All 405,399 strands followed the moving surfaces on every playback frame. The largest measured hair anchor error stayed below 0.001 mm. Both rims stayed attached and clear of the eyes and lids. |
| Earlier work | All 19 earlier actions matched the input, including key coordinates and handles. Controls, deform matrices and camera assignments matched across frames 1 through 626. Rebuilding from the separate rig reproduced all 21 actions. |
| Short loop | The 480 by 480 WebP plays 53 poses at 30 fps in 1,767 ms. Each pose matched the intended three-quarter render. |
| Jump movie | All 530 timestamps at 60 fps and both cuts matched. The 1280 by 1280 movie uses 106 frames at full speed, then 212 per half-speed view. |
| Side and rear | Both halves of the 1792 by 896 replay matched at all 530 timestamps. The first 106 frames play at full speed and the next 424 at quarter speed. All 16 images on the pose sheet matched the intended views and moments. |

## Rebuild a draft

The [builder](../../Art/Tools/build_ottie_jump.py) starts from the completed dodge study. These commands recreate that input from the separate [posing rig](../../Art/Characters/Ottie-Rig.blend) and write a draft to `.work/jump/animation.blend`. They replace the corresponding ignored drafts and omit subsequent hand edits. They leave the saved character files alone.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
source_file=Art/Characters/Ottie-Rig.blend
for clip in run ready dodge jump
do
  "$B" --factory-startup --disable-autoexec -b "$source_file" --python-exit-code 1 -P "Art/Tools/build_ottie_$clip.py" || break
  source_file=".work/$clip/animation.blend"
done
"$B" --factory-startup --disable-autoexec -b .work/jump/animation.blend --python-exit-code 1 -P Art/Tools/check_ottie_jump.py
```

## Render the views

The [review renderer](../../Art/Tools/render_ottie_jump.py) makes 212 images each for the three-quarter and front views at 36 Cycles samples per image. The side and chase views each use 424 images at 24 samples. Run one view at a time. To resume part of a shot, append the first and last **output indices**. For example, `-- leap 109 110` renders scene frames 681 and 681.5.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
A=Art/Characters/Ottie-Animation.blend
for shot in leap front profile chase
do
  "$B" --factory-startup --disable-autoexec -b "$A" --python-exit-code 1 -P Art/Tools/render_ottie_jump.py -- "$shot" || break
done
```

The [apex still](../../Art/Review/Ottie/Jump.png) is the three-quarter render at 681.5. Copy `.work/jump/leap/0110.png` to `Art/Review/Ottie/Jump.png`.

### Make and check the replays

Run the [replay script](../../Art/Tools/review_ottie_jump.py) with Blender's bundled Python for NumPy. It uses `ffmpeg` and `ffprobe` on the shell path, tested with FFmpeg 9.0.2. The WebP loop also uses `img2webp` 1.6.0. The loop needs `leap` alone. The jump movie needs `leap` and `front`. The contact study needs `profile` and `chase`.

```sh
P=/Applications/Blender.app/Contents/Resources/5.2/python/bin/python3.13
"$P" Art/Tools/review_ottie_jump.py loop
"$P" Art/Tools/review_ottie_jump.py jump
"$P" Art/Tools/review_ottie_jump.py contacts
```

Both movies start with 106 frames at full speed. The replays use all the rendered subframes. Each movie must contain 530 frames at 60 fps with the original sRGB transfer curve. At 192 pixels per view, the script checks that each decoded frame matches its intended render more closely than either neighbor. It compares the side and rear views separately.

After the checks pass, review `Jump-loop.webp`, `Jump.mp4`, `Jump-contacts.mp4` and `Jump-poses.png` in `.work/jump/review/` before copying them to `Art/Review/Ottie/`.
