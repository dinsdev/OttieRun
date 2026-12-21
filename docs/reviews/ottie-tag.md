# Ottie | Tag

[Watch the tag](../../Art/Review/Ottie/Tag.mp4) at running speed. At 3 seconds the close-ups replay the action at half speed. Watch the blink at 3.73 seconds, the cut over his shoulder at 4.67 and the glasses lift at 7.27. The full-body replay starts at 9 seconds.

[Compare the side and rear views](../../Art/Review/Ottie/Tag-contacts.mp4). At 3 seconds the replay switches to quarter speed. Follow the orange marks on the left. The right heel brakes at 4.87 seconds, the left foot lands at 5.60 and the ground stops at 5.87. The right foot steps out at 6.27. Both feet should stay put while he turns. From behind, watch the tail bounce between the raised paws.

[Watch the three-second preview](../../Art/Review/Ottie/Tag-loop.webp) or open [Ottie-Animation.blend](../../Art/Characters/Ottie-Animation.blend) and press Space. Blender plays frames **928 through 1107** at 60 fps. The tap ends the chase. Ottie holds the grin until the preview cuts back to the approach.

## What to watch

1. **The tap.** Follow the right shoulder from 946 to 949. It drops as the left foot takes his weight. The eyes squeeze shut, then both paws spring up. The tail bounces behind him.
2. **The look back.** Watch his eyes move first at 970. His right foot steps out to finish the turn at 977. He looks over that shoulder, glances down, then starts to grin.
3. **The nudge.** His right mitten finds the temple at 1047. The glasses reach their high point at 1056. He [opens his eyes](../../Art/Review/Ottie/Tag.png), lets go at 1066 and tips his head toward Luna at 1092. Compare his [two-paw adjustment in Ready](ottie-ready.md).

![Eight moments from the shoulder tap to the final grin, in profile above and from behind below](../../Art/Review/Ottie/Tag-poses.png)

From left to right, the columns show the tap at 946, blink at 950, raised paws at 960, last step at 977, look back at 992, grin at 1020, glasses lift at 1056 and head tilt at 1092.

## Play and edit

| Scene frames | Action | Local playback | Time |
| --- | --- | --- | --- |
| 928 to 945 | Run | 7 to 24 | 0.30 s |
| 946 to 1107 | Tag | 1 to 162 | 2.70 s |

In **Animation**, select **Tag** on the **Tag** track in the Nonlinear Animation editor. Press Tab over the strip to edit the keys. Press Tab again to leave strip editing. Save hand edits in a working copy.

Tag 1 matches Run 1 on the left heel. Play Tag once. The last key at 163 has zero velocity. To stay on the grin, pause at scene frame 1108 or hold the final pose in the player. The Blender strip has no extrapolation beyond 1108. [Trip and Recovery](ottie-trip.md) still plays at 831 through 926 with its closing key at 927. See the [Phase 1 review](phase-1.md#motion-previews) for the other ranges.

- **Body** turns above the planted feet. **Root** stays at the origin. Use **Foot IK**, **Heel** and **Roll** to edit the last steps.
- **Face** controls gaze, blink, smile and jaw opening. The rig object's **Gasp** property rounds the open mouth. Its four shape keys belong to this animation copy. They leave the earlier poses unchanged.
- **Shoulder.R** carries the right mitten upward by the same distance as **Glasses** during the push. Keep **Neck** and **Head** still relative to the chest through contact. See the [posing guide](ottie-rig.md#find-a-control) for the individual handles.

### Timing for integration

The [second hit](../PLAN.md#controls-before-animation) cues the tag at 946. Freeze the score on that hit. The 18 frames of Run are for the Blender approach. The preview floor moves at 8 m/s through 949, slows to a stop at 971 and travels 1.867 m from the cue. The last right foot lands six frames after the stop. Omit Studio from exports.

Use the **Tag R** marker to line up Luna's paw in [Phase 5](../PHASES.md#phase-5). At 946 the right shoulder joint sits at (−0.127, −0.079, 0.538) m. A ray from behind along −Y toward that joint reaches the skin near (−0.127, −0.004, 0.538) m before fur. Luna stays offscreen in this study. Confirm the actual contact, entry from either foot and the transition to retry in Unity.

Use [Ottie-Animation.blend](../../Art/Characters/Ottie-Animation.blend) as the source for the clips. The unkeyed rig predates the four Gasp shapes. Bake their driven values with the action for export and check the round mouth at frame 960, local Tag 15.

## Verification

The [Tag checker](../../Art/Tools/check_ottie_tag.py) tests the right shoulder, blink, paw spread, tail tip, gaze, mouth and glasses against the poses above. It compares every preview frame with its action and measures the moving soles against the same floor marks used in the side view.

| Check | Blender result |
| --- | --- |
| Playback | The 180 frames and the hold key matched the isolated actions. Values and slopes matched at the Run to Tag cut. Entering and leaving strip editing preserved the sampled poses. |
| Reaction | By 949 the right shoulder had dropped 13.5 cm relative to the left. At 960 the paws were 82 cm apart and the mouth had narrowed from 149 to 70 mm. The tail tip bounced from 52 to 73 to 42 cm above the floor. |
| Braking | Five footfalls. At eighth-frame intervals the worst height error was 0.139 mm and the largest accumulated slip was 0.203 mm. Both soles drifted less than 0.001 mm after settling. |
| Deformation | 720 samples with each of two skinning methods, preserve volume and linear. The largest ankle error was below 0.001 mm. |
| Glasses | 77 quarter-frame samples per skinning method from 1047 through 1066. The right mitten stayed within 0.65 mm of the temple without crossing it. Both rose 8.4 mm. |
| Coat | All 405,399 strands followed the skin through the 180 frames. The largest anchor error was below 0.001 mm. |
| Framing | The tightest full-body mesh margin was 6.67%. Features above 65 cm had at least 5.38% clearance in the close-ups. At least 49.9% of the rays to each loaded heel reached it before adding the fur. |
| Tag movie | 1280 by 1280. All 900 poses and timestamps matched at 60 fps, with 180 frames at running speed and 360 for each half-speed pass. |
| Side and rear | 1792 by 896. Both views matched all 900 frames at 60 fps. The first 180 play at running speed and the next 720 at quarter speed. All 16 images on the pose sheet matched their source renders. |
| Short preview | 480 by 480. All 90 poses and timestamps matched over 3,000 ms. The preview repeats with a cut. |

Run the seven checks from the repository root with Blender 5.2.2 LTS. Each one opens the saved animation in a fresh background session. Test edits stay in memory.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
A=Art/Characters/Ottie-Animation.blend
(
set -e
for clip in run ready dodge jump slide trip tag
do
  "$B" --factory-startup --disable-autoexec -b "$A" --python-exit-code 1 -P "Art/Tools/check_ottie_$clip.py"
done
)
```

## Rebuild a draft

Start with [Ottie-Rig.blend](../../Art/Characters/Ottie-Rig.blend). The [Tag builder](../../Art/Tools/build_ottie_tag.py) takes the Trip and Recovery preview as its input. This sequence replaces ignored drafts under `.work/`. It leaves the three saved Blender files alone and omits later hand edits.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
source_file=Art/Characters/Ottie-Rig.blend
(
set -e
for clip in run ready dodge jump slide trip tag
do
  "$B" --factory-startup --disable-autoexec -b "$source_file" --python-exit-code 1 -P "Art/Tools/build_ottie_$clip.py"
  source_file=".work/$clip/animation.blend"
done
"$B" --factory-startup --disable-autoexec -b "$source_file" --python-exit-code 1 -P Art/Tools/check_ottie_tag.py
)
```

## Render the views

The [renderer](../../Art/Tools/render_ottie_tag.py) uses the saved orbit for `tag` and two close-ups for `front`. Each sequence has 360 images at 1280 pixels square with 36 Cycles samples, including the half frames. The profile and chase cameras stay fixed. Each renders 720 images at 896 pixels square with 24 samples, including quarter frames.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
A=Art/Characters/Ottie-Animation.blend
(
set -e
for shot in tag front profile chase
do
  "$B" --factory-startup --disable-autoexec -b "$A" --python-exit-code 1 -P Art/Tools/render_ottie_tag.py -- "$shot"
done
)
```

Append first and last output numbers to restrict a render. For example, `-- front 275 275` renders the [still](../../Art/Review/Ottie/Tag.png) at scene frame 1065 to `.work/tag/front/0275.png`. Use `-- tag 65 65` for the raised paws at frame 960.

### Make and check the replays

Use Blender's Python for NumPy. The [review script](../../Art/Tools/review_ottie_tag.py) calls ffmpeg, ffprobe and img2webp on the shell path. The [replay checks](../../Art/Tools/review_ottie_motion.py) test decoded frames and timestamps against the source images. Find the results under `.work/tag/review/`.

```sh
P=/Applications/Blender.app/Contents/Resources/5.2/python/bin/python3.13
(
set -e
"$P" Art/Tools/review_ottie_tag.py loop
"$P" Art/Tools/review_ottie_tag.py tag
"$P" Art/Tools/review_ottie_tag.py contacts
)
```

For a faster timing check, append `--quick` to both the render and review commands. All four cameras render 180 whole frames. The orbit and close-ups use 768 pixels square and 16 samples. The side and rear views use 512 pixels square and 12 samples. Slow replays repeat each source frame two or four times. These drafts go to `.work/tag/quick/review/`.
