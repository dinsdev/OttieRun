# Ottie's in-place run

[Watch the run](../../Art/Review/Ottie/Run.mp4) for ten strides or open [Ottie-Animation.blend](../../Art/Characters/Ottie-Animation.blend). Set the Timeline's preview **Start** to 1 and **End** to 24. Jump to frame 1 and press Space. Use 25 through 504 for [Idle and Ready](ottie-ready.md) or set 506 through 625 for the [dodge loop](ottie-dodge.md). Use 627 through 732 for [Jump and Landing](ottie-jump.md). The neutral [model](phase-1.md) and [posing rig](ottie-rig.md) stay separate.

## What to look for

1. **Rhythm.** Watch the glasses and crown as Ottie dips into each step. His shoulders swing against his hips. The ears and tail follow a beat later. The turn from frame 24 to 1 should feel like any other landing.
2. **Feet.** Open the [synchronized side and rear views](../../Art/Review/Ottie/Run-contacts.mp4). They run at full speed for two seconds, then quarter speed. Follow one orange mark on the left. The heel lands, the paw flattens and the toes push off as the mark moves back.
3. **Tail.** On the right, watch each heel appear below the tail as Ottie lands. The forward foot briefly disappears behind the body in flight. The chase camera sits 14 degrees above horizontal, two degrees lower than the [neutral study](../../Art/Review/Ottie/Chase.png).

![Six 192-pixel views of Ottie from behind at left contact, push-off, flight, right contact, push-off and flight](../../Art/Review/Ottie/Run-chase.png)

The strip shows frames 1, 4, 9, 13, 16 and 21. Use the video to judge timing. Blender's Material Preview can skip frames to stay on time. The final game camera and phone performance still need testing.

## Timing and editing

The [proposed speed](../PLAN.md#controls-before-animation) is 8 m/s. A 0.4-second stride covers 3.2 m between successive left contacts, or 1.6 m per step. Each foot travels 0.4 m with the ground during its 50 ms stance. The 60 fps timeline shows the heel, sole and toe positions within that short interval.

| Left foot | Right foot | Event |
| --- | --- | --- |
| 1 | 13 | Heel contact |
| 2 | 14 | Weight settles on the sole |
| 3 | 15 | Heel rises |
| 4 | 16 | Last toe contact |
| 5 to 12 | 17 to 24 | Both feet airborne after push-off |

- Play **1 through 24**. In the Run action, the key at **25** matches 1 in value and slope. Exclude it when repeating. On the combined timeline, Idle takes over at scene frame 25. The three-quarter video starts on frame 9. The comparison starts on frame 1.
- Press `Shift Option Z` for handles. Use **Body** to change the 8.3 cm bounce, **Foot IK** for the paw paths, and the **Foot roll** collection for heel and ball pivots. **Tail** controls sweep. Six individual joints shape the follow-through. Keep **Root** fixed. See the [posing guide](ottie-rig.md#find-a-control).
- In **Studio**, enable the eye and render visibility for **Run | Ground marks** to inspect the moving ruler. The marks travel along +Y. Keep them out of character exports. Timeline markers control the shot when scrubbing. The [renderer](#reproduce-the-review) clears those bindings in memory to use **Run | Profile** and **Run | Chase**.
- If the trial speed changes, multiply playback rate by the new speed divided by 8 to keep the same stride length. Retest against the new ground speed. Keep the scene at 60 fps when adding actions.

## Verification

Blender 5.2.2 LTS reopened the file with automatic scripts disabled. The [checker](../../Art/Tools/check_ottie_run.py) measured the animated mesh and skeleton. The 23 packed maps and the original rig's eleven shelf poses remain available.

| Check | Result |
| --- | --- |
| Loop | The evaluated body matched at frames 1 and 25. The joints matched again at 9 and 33. Run restored the same pose after Slide, Reach and Blink. |
| Ground | Over 25 samples per stance, maximum sole height error was 0.138 mm. Horizontal slip accumulated to 0.202 mm on each side. The test followed the lowest sole vertex over each eighth-frame interval relative to the ruler, allowing the point of support to change. |
| Deformation | Both Preserve Volume and linear skinning passed 96 samples each. Root stayed fixed, the ankles met their targets and the body cleared its self-intersection checks. |
| Coat and glasses | On all 24 frames the checker followed 405,399 strands, checked the rims against the eyes and lids and checked the connections to the temples and bridge. Largest measured hair anchor error was below 0.001 mm. |
| Rear view | On the eight stance frames, between 49.9% and 99.9% of sightlines to heel samples first hit the heel region on the mesh. This measures occlusion before adding the hair. |

## Reproduce the review

Run from the project root. The [builder](../../Art/Tools/build_ottie_run.py) writes a Run-only draft to `.work/run/animation.blend` from the posing rig. It excludes later edits. To check and render the draft, substitute that path for `A`. The checker and [renderer](../../Art/Tools/render_ottie_run.py) can also isolate Run from the combined file without saving changes. The renderer uses 28 Cycles samples per frame and writes 24 PNGs per angle.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
A=Art/Characters/Ottie-Animation.blend
"$B" --factory-startup --disable-autoexec -b Art/Characters/Ottie-Rig.blend --python-exit-code 1 -P Art/Tools/build_ottie_run.py
"$B" --factory-startup --disable-autoexec -b "$A" --python-exit-code 1 -P Art/Tools/check_ottie_run.py
"$B" --factory-startup --disable-autoexec -b "$A" --python-exit-code 1 -P Art/Tools/render_ottie_run.py
```

These FFmpeg commands reproduce the previews. The slow section holds each source frame for four output frames.

```sh
ffmpeg -v error -y -framerate 60 -start_number 1 -i .work/run/run/%02d.png -vf "scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p,loop=loop=10:size=24,trim=start_frame=8:end_frame=248,setpts=PTS-STARTPTS" -c:v libx264 -threads 3 -preset fast -crf 15 -color_primaries bt709 -colorspace bt709 -color_trc bt709 -movflags +faststart -an Art/Review/Ottie/Run.mp4
ffmpeg -v error -y -framerate 60 -start_number 1 -i .work/run/profile/%02d.png -framerate 60 -start_number 1 -i .work/run/chase/%02d.png -filter_complex "[0:v][1:v]hstack,scale=1920:960:flags=lanczos:in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p,loop=loop=8:size=24,settb=expr=1/60,setpts='if(lt(N,120),N,120+(N-120)*4)',fps=60,trim=end_frame=408" -c:v libx264 -threads 3 -preset fast -crf 15 -color_primaries bt709 -colorspace bt709 -color_trc bt709 -movflags +faststart -an Art/Review/Ottie/Run-contacts.mp4
ffmpeg -v error -y -start_number 1 -i .work/run/chase/%02d.png -vf "select='eq(n,0)+eq(n,3)+eq(n,8)+eq(n,12)+eq(n,15)+eq(n,20)',scale=192:192:flags=lanczos,tile=6x1" -frames:v 1 Art/Review/Ottie/Run-chase.png
for movie in Art/Review/Ottie/Run*.mp4
do
  ffprobe -v error -count_frames -show_entries stream=width,height,r_frame_rate,nb_read_frames,duration "$movie"
done
```
