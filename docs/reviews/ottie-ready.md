# Ottie | Idle and Ready

[Watch the eight-second preview](../../Art/Review/Ottie/Idle-Ready.mp4) or open [Ottie-Animation.blend](../../Art/Characters/Ottie-Animation.blend) and set the preview to 25 through 504. Jump to 25 and press Space. The first 4.4 seconds are Idle. Ready takes the next 3.6 seconds. The camera cuts closer when Ottie reaches for his glasses, follows him around the shoulder and ends behind him.

Use the [synchronized side and rear views](../../Art/Review/Ottie/Idle-Ready-views.mp4) to follow the movement without a camera cut. On the left, watch his chest rise under the chin as he breathes. On the right, the tail sweeps across the top of one heel during the turn. Both heels stay visible at the floor.

![Ottie breathing, pushing up the frames with both paws and winking over his shoulder](../../Art/Review/Ottie/Idle-Ready.png)

## Watch three details

1. **2.07 s | A small distraction.** At scene frame 149 his eyes have already moved. His ear flicks and his head follows. Watch the tail tip ease to a stop after the shoulders. The breaths differ slightly in height and length.
2. **5.18 s | Both paws on the glasses.** The left paw arrives three frames before the right. At 324 both mittens have reached the temples. Watch him dip, squeeze his eyes closed and lift the glasses 8.6 mm at 336. The left paw comes away first.
3. **6.98 s | A look back.** His ears prick up before the turn. Compare the grin at 427 with the wink at 444. His raised paw settles against his belly as he turns back toward the trail. Both feet stay where they started.

## Play and edit

Set **Start** and **End** in the Timeline, jump to the first frame of the range and press Space. Use 25 through 504 for the whole sequence. Use 506 through 625 for the [dodge loop](ottie-dodge.md) and 627 through 732 for [Jump and Landing](ottie-jump.md). Material Preview can drop frames to stay on time. F12 renders the full coat with the saved studio lighting.

| Clip | Scene frames | Local playback | Duration at 60 fps |
| --- | --- | --- | --- |
| [Run](ottie-run.md) | 1 to 24 | 1 to 24 | 0.4 s |
| Idle | 25 to 288 | 1 to 264 | 4.4 s |
| Ready | 289 to 504 | 1 to 216 | 3.6 s |

In **Animation**, the left view follows the camera. The right view has the rig handles. Select a strip in the Nonlinear Animation editor below and press Tab over the strip to edit the action. Press Tab again to leave it. Use the [posing guide](ottie-rig.md#find-a-control) to find the face, paw and tail controls. Save edits in a separate working copy.

Run and Idle repeat. Their final keys at local frames 25 and 265 match the first keys in value and slope. Exclude those endpoints from playback. Ready plays once. Its key at 217 matches the opening pose and velocity of Idle. On the combined timeline Idle takes priority over the last key of Run at frame 25. The running stride is a separate study.

The camera move belongs to **Studio**. The player tap, transition into the sprint, Luna and final chase camera still need gameplay tests.

## Verification

Use Blender 5.2.2 LTS at the repository root. Both commands read the saved file. Test edits stay in memory.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
A=Art/Characters/Ottie-Animation.blend
"$B" --factory-startup --disable-autoexec -b "$A" --python-exit-code 1 -P Art/Tools/check_ottie_run.py
"$B" --factory-startup --disable-autoexec -b "$A" --python-exit-code 1 -P Art/Tools/check_ottie_ready.py
```

The [action checker](../../Art/Tools/check_ottie_ready.py) compares the strips to their individual actions after applying Reach, Slide and Wink. It samples all 480 new frames, plus quarter frames through the reach and release. The [run checker](../../Art/Tools/check_ottie_run.py) isolates the original stride and tests the contacts against moving ground.

| Check | Observed result |
| --- | --- |
| Saved actions | The controls and deform matrices matched at all 504 scene frames. The end of Ready matched Idle. All 23 packed maps and 11 shelf poses reopened. |
| Feet and body | Preserve Volume and linear skinning each passed 660 samples. The largest measured displacement of a planted sole vertex was below 0.001 mm. The continuous body passed the self-intersection checks. |
| Paws and frames | At 101 instants during the shared grip, the nearest sampled temple points stayed within 0.65 mm of the mittens. The rims cleared the eyes and lids. |
| Coat and framing | All 405,399 strands were present on every new frame. The largest measured anchor error was below 0.001 mm. The moving shot kept at least 6% mesh clearance on the sides and top. The lower edge intentionally crops the opening close-up. |
| Original motion | All 197 curves and 1,311 Run keys, including their handles, matched the previous animation file. Rebuilding from the separate rig reproduced the three character actions and both camera actions. |
| Motion preview | All 480 decoded frames matched the expected render order. Each timestamp advanced by 1/60 s. There were no duplicate frames. The cut into the close-up lands at 4.4 s. |
| Fixed views | Each half matched all 480 source frames in order. The sampled lower edges of the feet stayed within one pixel of their original height in the renders and the movie. Both rear foot silhouettes remained distinct at the floor. |

## Rebuild a draft

The [builder](../../Art/Tools/build_ottie_ready.py) starts from the Run-only draft. Rebuilding replaces the two ignored drafts below and omits any later hand edits. The saved animation, [posing rig](../../Art/Characters/Ottie-Rig.blend) and [neutral model](../../Art/Characters/Ottie.blend) stay separate.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
"$B" --factory-startup --disable-autoexec -b Art/Characters/Ottie-Rig.blend --python-exit-code 1 -P Art/Tools/build_ottie_run.py
"$B" --factory-startup --disable-autoexec -b .work/run/animation.blend --python-exit-code 1 -P Art/Tools/build_ottie_ready.py
"$B" --factory-startup --disable-autoexec -b .work/ready/animation.blend --python-exit-code 1 -P Art/Tools/check_ottie_ready.py
```

## Reproduce the stills

The [review renderer](../../Art/Tools/render_ottie_ready.py) warms the studio lights for the portrait and the moving camera. It leaves the saved scene unchanged. These three frames use 36 Cycles samples each.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
A=Art/Characters/Ottie-Animation.blend
W=.work/ready
for frame in 25 346 444
do
  "$B" --factory-startup --disable-autoexec -b "$A" --python-exit-code 1 -P Art/Tools/render_ottie_ready.py -- story "$frame" "$frame" || break
done
ffmpeg -v error -y -i "$W/story/0025.png" -i "$W/story/0346.png" -i "$W/story/0444.png" -filter_complex "[0:v][1:v][2:v]hstack=inputs=3,scale=2304:768:flags=lanczos" -frames:v 1 -compression_level 9 -pred mixed "Art/Review/Ottie/Idle-Ready.png"
```

## Reproduce the motion preview

Run from the repository root. The same renderer writes one full cycle of Idle and one pass of Ready. To resume partway through, add the first and last scene frames after the shot name. For example, `-- story 289 504` renders just Ready.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
A=Art/Characters/Ottie-Animation.blend
"$B" --factory-startup --disable-autoexec -b "$A" --python-exit-code 1 -P Art/Tools/render_ottie_ready.py -- story
```

Encode with FFmpeg. Keep the sRGB transfer curve of the rendered PNGs. Check for 480 frames at 60 fps, 1200 by 1200 pixels and a duration of eight seconds.

```sh
W=.work/ready
V=Art/Review/Ottie
ffmpeg -v error -nostdin -y -framerate 60 -start_number 25 -i "$W/story/%04d.png" -frames:v 480 -vf "scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=iec61966-2-1:colorspace=bt709" -c:v libx264 -threads 3 -preset slow -crf 15 -color_primaries bt709 -colorspace bt709 -color_trc iec61966-2-1 -movflags +faststart -an "$V/Idle-Ready.mp4"
ffprobe -v error -count_frames -show_entries stream=width,height,r_frame_rate,nb_read_frames,duration,color_transfer "$V/Idle-Ready.mp4"
```

## Reproduce the fixed views

Render one angle at a time. The two fixed cameras use the same framing as the run comparison. Both use the neutral studio lights and 16 Cycles samples per frame. The side view goes on the left, the chase view on the right. Check for 480 frames at 60 fps, 1152 by 576 pixels and a duration of eight seconds.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
A=Art/Characters/Ottie-Animation.blend
W=.work/ready
V=Art/Review/Ottie
for shot in profile chase
do
  "$B" --factory-startup --disable-autoexec -b "$A" --python-exit-code 1 -P Art/Tools/render_ottie_ready.py -- "$shot" || break
done
ffmpeg -v error -nostdin -y -framerate 60 -start_number 25 -i "$W/profile/%04d.png" -framerate 60 -start_number 25 -i "$W/chase/%04d.png" -filter_complex "[0:v][1:v]hstack=inputs=2,scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=iec61966-2-1:colorspace=bt709" -frames:v 480 -c:v libx264 -threads 3 -preset slow -crf 15 -color_primaries bt709 -colorspace bt709 -color_trc iec61966-2-1 -movflags +faststart -an "$V/Idle-Ready-views.mp4"
ffprobe -v error -count_frames -show_entries stream=width,height,r_frame_rate,nb_read_frames,duration,color_transfer "$V/Idle-Ready-views.mp4"
```
