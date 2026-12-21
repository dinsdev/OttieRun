# Ottie | Left and right dodges

[Watch both lane changes](../../Art/Review/Ottie/Dodge.mp4). The first two seconds show the full-speed run from behind. From 2 to 6 seconds, watch his eyes lead the turn from the front. Ottie's left appears on your right in this shot. From 6 to 10 seconds, follow the tail from behind. Both replays use half-speed motion with an extra pose rendered between each pair of frames.

Open [Ottie-Animation.blend](../../Art/Characters/Ottie-Animation.blend) and set the preview to **506 through 625**. Jump to 506 and press Space. Ottie starts on the right of the rear view, pushes off his right foot, lands on his left, then cuts back. The loop takes two seconds at 60 fps. In the rear view, Ottie's left is screen left.

[Watch the side and rear views together](../../Art/Review/Ottie/Dodge-contacts.mp4). Both cameras stay with Ottie so you can follow his feet. The orange marks on the left move with the ground. The first two seconds play at full speed. The next eight replay the same poses at quarter speed. Look for the heel catches at 4.4 and 8.4 seconds.

![Left dodge above right dodge, six rear views per direction](../../Art/Review/Ottie/Dodge-chase.png)

Each view is 192 pixels square. Read left to right for the outside heel, toe push, flight, inside heel, weight transfer and tail swing. The top row shows frames 530, 533, 536, 542, 544 and 548. The bottom row shows the same moments 60 frames later.

## Three details to watch

1. **Look and push.** Stop at 530 or 590. His eyes have already moved toward the gap. The outside heel touches down and the shoulders tip into the turn. Follow the same foot to 533 or 593 as he rolls onto the toes.
2. **Cross and catch.** Scrub from 536 to 542 or from 596 to 602. The leading paw reaches out. The opposite arm opens for balance. The inside heel lands first and the knees take the weight two frames later.
3. **Tail.** At the catch the tail still points back toward the old lane. By 548 or 608 it has swung past the hips. Play through 560 or 620 and watch for a hitch as the running stride takes over.

## Play and edit

Set the Timeline preview to **506 through 625** for the whole loop. The two actions play once each. Run fills the gaps. In **Animation**, select the desired strip on **Dodges**. With the pointer over the strip, press Tab to edit and Tab to leave it. Save edits in a working copy. See the [rig guide](ottie-rig.md#find-a-control) for individual controls.

| Scene frames | Action | Action playback | Run phase at entry and exit |
| --- | --- | --- | --- |
| 506 to 523 | Run | 13 to 24, then 1 to 6 | 13 to 7 |
| 524 to 559 | Dodge Left | 1 to 36 | 7 to 19 |
| 560 to 583 | Run | 19 to 24, then 1 to 18 | 19 to 19 |
| 584 to 619 | Dodge Right | 1 to 36 | 19 to 7 |
| 620 to 625 | Run | 7 to 12 | 7 to 13 |

Local frame 37 matches the next Run pose and velocity. The preview excludes the repeated endpoint at scene frame 626. Keep the extra leg extension and jaw keys outside the action range. They preserve the shape of the original curves at the cuts. Earlier ranges remain [Run](ottie-run.md) at 1 to 24, [Idle](ottie-ready.md) at 25 to 288 and Ready at 289 to 504. Frame 505 holds Ready's closing key. Use 627 through 732 for [Jump and Landing](ottie-jump.md).

### Timing for integration

Each **0.60 s action** includes the glance, push, landing and follow-through. The [proposed two-meter crossing](../PLAN.md#controls-before-animation) takes **0.20 s** inside that action. These are separate timings. The lead-in is for the Blender study. Keep steering responsive in Unity, including during recovery. Test entry from either foot, a second swipe, reversals and midair steering in the movement and integration phases.

| Event | Local frame | Left | Right |
| --- | --- | --- | --- |
| Outside foot lands | 7 | 530 | 590 |
| Lane motion starts | 8.5 | 531.5 | 591.5 |
| Outside toes push off | 10 | 533 | 593 |
| Halfway across | 14.5 | 537.5 | 597.5 |
| Inside heel touches down | 19 | 542 | 602 |
| Lane motion ends | 20.5 | 543.5 | 603.5 |
| Weight settles | 21 | 544 | 604 |

**Root** stays at the origin. The rig leans, reaches and compensates for travel while the feet carry weight. On **Dodge | Ground** in **Studio**, a driver on **Delta Location Y** moves the ground backward at 8 m/s. The **Studio | Lane travel** action keys **Location X** to move the marks sideways against Ottie's step. Keeping those properties separate prevents the guide and camera from holding the previous position during a lane change.

The lateral speed rises for three frames, stays constant for six and falls for three. Adjust the foot targets with that curve if the lane width or timing changes. Leave the ruler and review camera out of the gameplay export.

## Verification

Run from the repository root with Blender 5.2.2 LTS. These checks keep test poses and changes to the preview in memory.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
A=Art/Characters/Ottie-Animation.blend
for clip in run ready dodge
do
  "$B" --factory-startup --disable-autoexec -b "$A" --python-exit-code 1 -P "Art/Tools/check_ottie_$clip.py" || break
done
```

The [dodge checker](../../Art/Tools/check_ottie_dodge.py) compares the timeline with the individual actions after applying different shelf poses. It checks the ground and camera against the lane curve every quarter frame during each dodge. It measures the loaded sole against both axes of the moving ground, following the same vertex over each eighth-frame interval as contact rolls from heel to toe.

| Check | Observed result |
| --- | --- |
| Actions | The 120 playback frames and closing pose matched the intended actions. The largest control or matrix difference was below 0.000001. Switching into and out of strip editing preserved the sampled poses. |
| Contacts | Ten stances, 25 samples each. Peak sole height error was 0.138 mm. Accumulated slip was at most 0.204 mm per stance. |
| Deformation | Preserve Volume and linear skinning each passed 480 quarter-frame samples. Peak ankle target error was below 0.001 mm. The continuous body cleared its self-intersection tests. |
| Coat and glasses | All 405,399 strands followed the body on each playback frame. Measured anchor error stayed below 0.001 mm. Both rims stayed attached and clear of the eyes and lids. |
| Rear view | At 14 degrees above horizontal, 47.6% to 100% of sampled sightlines reached the loaded heel on the mesh before hair. Both catches cleared the 40% threshold used for Run. |
| Framing | The saved square view cleared the mesh by at least 5.9% of the frame. The wide rear and front shots cleared it by at least 7.7% and 9.0% respectively at half-frame intervals. |

Both movies decoded to 600 frames with the expected presentation times at 60 fps. Each decoded frame matched its intended pose more closely than either neighboring source pose.

- In the [lane changes](../../Art/Review/Ottie/Dodge.mp4), the largest root mean square error at 352 by 176 pixels was below 0.84 grayscale levels out of 255. At 192 pixels high, Ottie's silhouette crossed the center once per dodge in all three shots.
- In the [contact movie](../../Art/Review/Ottie/Dodge-contacts.mp4), each half matched the source sequence, including the four-frame holds. The largest root mean square error at 176 pixels square was below 0.88 grayscale levels out of 255.

## Rebuild a draft

The [builder](../../Art/Tools/build_ottie_dodge.py) needs Run, Idle and Ready without the dodges. These commands recreate that input from [Ottie-Rig.blend](../../Art/Characters/Ottie-Rig.blend), then write both new actions to `.work/dodge/animation.blend`. They replace the ignored drafts and omit subsequent hand edits. They leave the saved character files alone.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
"$B" --factory-startup --disable-autoexec -b Art/Characters/Ottie-Rig.blend --python-exit-code 1 -P Art/Tools/build_ottie_run.py
"$B" --factory-startup --disable-autoexec -b .work/run/animation.blend --python-exit-code 1 -P Art/Tools/build_ottie_ready.py
"$B" --factory-startup --disable-autoexec -b .work/ready/animation.blend --python-exit-code 1 -P Art/Tools/build_ottie_dodge.py
"$B" --factory-startup --disable-autoexec -b .work/dodge/animation.blend --python-exit-code 1 -P Art/Tools/check_ottie_dodge.py
```

## Render the views

The [review renderer](../../Art/Tools/render_ottie_dodge.py) uses 24 Cycles samples per square view and 32 per wide view. Run one view at a time. The fixed side and rear cameras each produce 120 frames. The two wide angles each produce 240 images, including the halfway pose between each pair of timeline frames. For a partial render, append the first and last output indices after the view name. For example, `-- lanes 61 80` renders indices 61 through 80 of the wide rear shot.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
A=Art/Characters/Ottie-Animation.blend
for shot in chase profile lanes front
do
  "$B" --factory-startup --disable-autoexec -b "$A" --python-exit-code 1 -P Art/Tools/render_ottie_dodge.py -- "$shot" || break
done
```

Make the rear comparison from the chase renders.

```sh
W=.work/dodge
V=Art/Review/Ottie
ffmpeg -v error -nostdin -y -framerate 60 -start_number 1 -i "$W/chase/%04d.png" \
  -vf "select='eq(mod(n,60),24)+eq(mod(n,60),27)+eq(mod(n,60),30)+eq(mod(n,60),36)+eq(mod(n,60),38)+eq(mod(n,60),42)',scale=192:192:flags=lanczos,tile=6x2" \
  -frames:v 1 -compression_level 9 -pred mixed "$V/Dodge-chase.png"
```

## Encode the contact review

Use FFmpeg to play the poses once at full speed and hold each source frame for four frames on the replay. Preserve the sRGB transfer curve of the PNGs. Check for ten seconds at 60 fps, 1600 by 800 pixels.

```sh
W=.work/dodge
V=Art/Review/Ottie
ffmpeg -nostdin -v error -y -framerate 60 -start_number 1 -i "$W/profile/%04d.png" -framerate 60 -start_number 1 -i "$W/chase/%04d.png" \
  -filter_complex "[0:v][1:v]hstack,scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p,loop=loop=1:size=120:start=0,settb=expr=1/60,setpts='if(lt(N,120),N,120+4*(N-120))',tpad=stop_mode=clone:stop=4,fps=60,trim=end_frame=600,setparams=range=limited:color_primaries=bt709:color_trc=iec61966-2-1:colorspace=bt709" \
  -c:v libx264 -threads 3 -preset slow -crf 15 -color_primaries bt709 -colorspace bt709 -color_trc iec61966-2-1 -movflags +faststart -an "$V/Dodge-contacts.mp4"
ffprobe -v error -count_frames -show_entries stream=width,height,nb_read_frames,avg_frame_rate,duration,color_transfer "$V/Dodge-contacts.mp4"
```

## Encode the lane changes

The rear camera holds both lanes in view. Use alternate rear images for the two seconds at full speed. Then use every image from the front and rear for four seconds each at half speed. Check for ten seconds at 60 fps, 1920 by 960 pixels.

```sh
W=.work/dodge
V=Art/Review/Ottie
ffmpeg -nostdin -v error -y -framerate 60 -start_number 1 -i "$W/lanes/%04d.png" -framerate 60 -start_number 1 -i "$W/front/%04d.png" \
  -filter_complex "[0:v]split[real][slow];[real]select='not(mod(n,2))',setpts=N/(60*TB)[live];[live][1:v][slow]concat=n=3:v=1:a=0,fps=60,scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=iec61966-2-1:colorspace=bt709" \
  -c:v libx264 -threads 3 -preset slow -crf 15 -color_primaries bt709 -colorspace bt709 -color_trc iec61966-2-1 -movflags +faststart -an "$V/Dodge.mp4"
ffprobe -v error -count_frames -show_entries stream=width,height,nb_read_frames,avg_frame_rate,duration,color_transfer "$V/Dodge.mp4"
```
