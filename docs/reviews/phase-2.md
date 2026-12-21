# Phase 2 | From glade to tunnel and back

## Phase 2A | Blockout and camera

**Din approved the camera and layout on 21 December 2026.** This 3D prototype establishes the framing, lane spacing and route through the grove. The [five approved illustrations](#approved-blender-references) remain the visual target. The flat ground, simple scenery and broad lighting are temporary.

![Ottie on the same trail at the glade, approach, first arch, cathedral and exit](../../Art/Review/Grove/2A/Trail.png)

[Watch the eight-second camera pass](../../Art/Review/Grove/2A/Travel.mp4) or open [Grove.blend](../../Art/World/Grove.blend) and press Space. One chase camera and the [neutral Ottie collection](phase-1.md#measurements-for-the-grove) travel 64 m along −Y at 8 m/s. The saved viewport uses solid colors for scrubbing. Press F12 for the Cycles light and shade.

[Compare the five approved views above their Blender counterparts](../../Art/Review/Grove/2A/Comparison.png). Ottie holds his standing pose for scale while the references show a running stride. In the blockout, the wider opening through the roots reveals the next clearing earlier. Look for the red cap beyond the last arch while the bells still frame the trail.

For [Phase 2B](../PHASES.md#phase-2b), keep the approved camera and layout as you shape the banks and replace the lane guides with worn seams. Compare the entrance from 2 to 3.5 seconds, the tunnel at 5 seconds and [all three lanes at the exit](#camera-and-sightlines) against this pass.

### Five stops

The Timeline markers give Ottie's distance from the start. If the labels are hidden, drag the Timeline's top edge upward or switch to the Animation workspace. Enter a frame number to jump to a view. The camera stays 5.30 m behind his origin, starting at Y = +5.30 m.

| Center portrait | Lane comparison | Distance | Time | Frame | Camera Y | What to look for |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| [Strawberry Glade](../../Art/Review/Grove/2A/Glade.png) | [Glade lanes](../../Art/Review/Grove/2A/Glade-lanes.png) | 0 m | 0 s | 1 | +5.30 m | The large cap on the left sets the scale. |
| [Approach](../../Art/Review/Grove/2A/Approach.png) | [Approach lanes](../../Art/Review/Grove/2A/Approach-lanes.png) | 16 m | 2 s | 121 | −10.70 m | The first blue bells and fern appear on the left, opposite the last red pair. |
| [First arch](../../Art/Review/Grove/2A/First-arch.png) | [Arch lanes](../../Art/Review/Grove/2A/First-arch-lanes.png) | 28 m | 3.5 s | 211 | −22.70 m | The same curl and caps reach opposite edges as the roof crosses overhead. |
| [Root Cathedral](../../Art/Review/Grove/2A/Cathedral.png) | [Cathedral lanes](../../Art/Review/Grove/2A/Cathedral-lanes.png) | 40 m | 5 s | 301 | −34.70 m | Overlapping roots frame a patch of daylight beyond the shade. |
| [Daylight](../../Art/Review/Grove/2A/Daylight.png) | [Exit lanes](../../Art/Review/Grove/2A/Daylight-lanes.png) | 58 m | 7.25 s | 436 | −52.70 m | Blue bells remain on the right as the next red cap and open sky appear. |

The last six meters carry the view out of the tunnel. At 60 fps, frames 1 through 480 fill eight seconds. Frame 480 starts at 63.867 m. The end key at 481 reaches exactly 64 m. Trees and banks continue past the last marker, and the trail extends to 185 m.

### Camera and sightlines

The approved camera uses **62.5% lateral follow**. A fixed camera at X = 0 crops most of Ottie when he moves two meters to either side. Moving the camera 1.25 m keeps his tail in the frame and leaves the vanishing point steady. There is no yaw or change of lens.

![The three saved lane positions at the exit sit between the two fixed-camera comparisons](../../Art/Review/Grove/2A/Daylight-lanes.png)

Read the middle three views from left to right to see the saved camera in each lane. The two outer views hold the camera at X = 0 for comparison. Count the three striped posts against the bright trail. At 8 m/s, it takes 1.5 seconds to cover the 12 m to their current positions.

| Setting | Saved value |
| --- | --- |
| Camera | Perspective, 30 mm lens, 36 mm vertical sensor, 5.5° down, 2.89 m above the path |
| Portrait | 1080 × 1920 (9:16), square pixels, vertical field of view 61.93° |
| Trail | 6 m wide at Z = 0. Screen left is X = +2 m, center 0 and right −2 m. |
| Scale | One Blender unit per meter. Neutral Ottie stands 1.195 m tall including the coat. |
| Framing | Silhouette 20.29% of picture height. The rearmost sole reaches 86.23% down. |
| Markers | 0.40 m across and 0.90 m tall. Their centers stay 12 m ahead of Ottie, one per lane. |

To try the comparison, enable the eye and camera beside `12 m | Sight markers` in the Outliner. Expand `01 | Chase` and `Travel | 8 m per second`. Select `Ottie | Lane` and set Location X to 2 or −2 m. Set the influence of the `Side follow` constraint on `Chase` to zero to see the fixed view. Reopen without saving to return to center with the markers hidden.

### Verification for 2A

The [scene check](../../Art/Tools/check_grove.py) reopened the file with only `//../Characters/Ottie.blend` linked. All 23 packed maps resolved. The 74 meshes and 36 hair objects belong to the static collection. Studio and the rig are excluded. Both soles touch Z = 0.

- The checker projected 1,792,804 mesh vertices and hair control points. Using a larger box that also covers strand thickness and interpolation, the smallest frame margin was 7.92% on the left. The smallest vertical gap from that box to the markers was 10.57% of picture height.
- The camera, Ottie and markers held their relative transforms at all 481 frame positions in each lane. No scenery triangle entered the 6 m wide, 3 m high space from the starting camera through the far edges of the final markers. The lowest overhead triangle bound there was 3.435 m.
- Six bell groups, six curled ferns and seven red caps clear all six root vaults and one another.
- From every lane, nine rays per marker hit the intended post first at each of the 481 frame positions. All 38,961 passed, including the 81 at the Daylight stop. These checks use temporary posts. Identifying a log, trunk or low branch belongs to [2E](../PHASES.md#phase-2e).
- The [media check](../../Art/Tools/review_grove.py) sampled the dark base and bright stripe on each of the 75 visible posts across 25 views reduced to 324 × 576. The smallest difference between the two patches was 143.60 on a 0 to 255 luma scale. I also checked the exit in grayscale. The lane seams fade into the distance, but all three posts remain distinct.
- The 720 × 1280 H.264 pass has 480 distinct frames at 60 fps. Every timestamp matched and every decoded frame was closer to its own render than to either adjacent render. At 108 × 192, the largest root mean square luma difference was 0.8008 out of 255. The five matching movie frames differed from the higher-resolution portraits by at most 1.3834 on the same scale.

**Limits.** The two narrow bands at X = ±1 m are temporary lane guides on one flat strip. The banks, crowns, mushrooms and interlocking roots are simple volumes. The lighting includes two soft fills on Ottie. Ground joins, worn seams, prop detail and final lighting remain open. The static tail overlaps part of one heel. The movie stays in the center lane. The outside views test lateral position only. Dodge timing, jumps and camera damping still need a gameplay test.

### Reopen and reproduce 2A

Run the [grove checks](../PHASES.md#grove-checks) first, including the [neutral source check](phase-1.md#verification). The two commands below verify the saved scene and review media without rerendering. Run from the project root with Blender 5.2.2 LTS, `ffmpeg` and `ffprobe` available. The media check uses Blender's bundled Python modules.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
G=Art/World/Grove.blend
"$B" --factory-startup -b "$G" --python-exit-code 1 -P Art/Tools/check_grove.py
"$B" --factory-startup -b --python-exit-code 1 -P Art/Tools/review_grove.py -- check
```

For an optional clean rebuild, the [builder](../../Art/Tools/build_grove.py) writes only `.work/grove-2a/Grove.blend`. The saved scene also has a taller Timeline. To match it on a rebuild, drag the Timeline's top edge up by about its original height. Continue future work from `Art/World/Grove.blend` to retain edits.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
"$B" --factory-startup -b --python-exit-code 1 -P Art/Tools/build_grove.py
"$B" --factory-startup -b .work/grove-2a/Grove.blend --python-exit-code 1 -P Art/Tools/check_grove.py
```

To regenerate the media, open the saved scene for each [render pass](../../Art/Tools/render_grove.py). The five clean portraits use 1080 × 1920 at 48 samples. The 25 marked views use 540 × 960 at 24 samples. The center-lane pass uses 720 × 1280 at 24 samples with one render per frame. The [review script](../../Art/Tools/review_grove.py) writes to `.work/grove-2a/review/`, leaving the [saved review](../../Art/Review/Grove/2A/) alone.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
G=Art/World/Grove.blend
"$B" --factory-startup -b "$G" --python-exit-code 1 -P Art/Tools/render_grove.py -- portraits
"$B" --factory-startup -b "$G" --python-exit-code 1 -P Art/Tools/render_grove.py -- lanes
"$B" --factory-startup -b --python-exit-code 1 -P Art/Tools/review_grove.py -- stills
"$B" --factory-startup -b "$G" --python-exit-code 1 -P Art/Tools/render_grove.py -- travel
"$B" --factory-startup -b --python-exit-code 1 -P Art/Tools/review_grove.py -- travel
```

Append `--frames 211 480` to the travel **render** command to resume at frame 211, replacing 211 with the first missing frame. The travel **review** command needs all 480 renders and the five clean portraits. It compares the decoded movie with those inputs.

## Approved Blender references

Din approved these five images on 21 December 2026. Follow them in trail order when building the grove. Keep the honey trail continuous as the canopy closes overhead and opens again.

| Trail section | Approved reference |
| --- | --- |
| Open glade | [01 Strawberry Glade](../../Art/Concept/Grove/01-strawberry-glade.png) |
| Tunnel entrance | [04 The approach](../../Art/Concept/Grove/04-approach.png) |
| First steps into shade | [05 Under the first arch](../../Art/Concept/Grove/05-first-arch.png) |
| Tunnel interior | [02 The Root Cathedral](../../Art/Concept/Grove/02-root-cathedral.png) |
| Return to the glade | [06 Back into daylight](../../Art/Concept/Grove/06-daylight.png) |

Cloudtop Crossing remains an unused concept. The six [Blender milestones](../PHASES.md#phase-2) start with [2A, blockout and camera](../PHASES.md#phase-2a). Track Din's approval of each milestone [separately from the reference images](../TASKS.md).

## Trail transitions

| [The approach](../../Art/Concept/Grove/04-approach.png) | [Under the first arch](../../Art/Concept/Grove/05-first-arch.png) | [Back into daylight](../../Art/Concept/Grove/06-daylight.png) |
| --- | --- | --- |
| ![Blue bells on the left and red caps on the right frame the entrance](../../Art/Concept/Grove/04-approach.png) | ![The same bells and last red cap pass the camera beneath the roots](../../Art/Concept/Grove/05-first-arch.png) | ![The last root frames red mushrooms and open sky beyond the shade](../../Art/Concept/Grove/06-daylight.png) |
| Blue bells and a curled fern appear in the shade while Ottie is still in sunlight. | The fern moves to the left edge. A sliver of red cap remains on the right. Light ahead shows where the tunnel leads. | The next clearing comes into view before Ottie leaves the shade. Blue bells still line the right bank. |

At phone width, follow the two lane seams through the patches of sunlight. Both remain visible near Ottie. They fade in the brightest part of the exit. Check that stretch from all three lanes with temporary markers in [2A](../PHASES.md#phase-2a), then with the actual obstacles in [2E](../PHASES.md#phase-2e) and the assembled scene in [2F](../PHASES.md#phase-2f).

These [transition studies](../../Art/Concept/Grove/prompts.md#transition-prompts) use the previous view as a reference. The camera and Ottie's size vary a little. Use [his measured size](phase-1.md#measurements-for-the-grove) for layout.

## Original directions

The [initial concepts](../../Art/Concept/Grove/prompts.md) use [Ottie's running pose](../../Art/Review/Ottie/Run-chase.png) for comparison.

| [1. Strawberry Glade](../../Art/Concept/Grove/01-strawberry-glade.png) | [2. The Root Cathedral](../../Art/Concept/Grove/02-root-cathedral.png) | [3. Cloudtop Crossing](../../Art/Concept/Grove/03-cloudtop-crossing.png) |
| --- | --- | --- |
| ![Ottie passes giant red mushrooms on a sunny trail](../../Art/Concept/Grove/01-strawberry-glade.png) | ![Mossy roots arch over the path to a bright clearing](../../Art/Concept/Grove/02-root-cathedral.png) | ![Ottie runs along a high root above the treetops](../../Art/Concept/Grove/03-cloudtop-crossing.png) |
| The pale ground gives Ottie's tail and raised heel the clearest outline. Spotted caps make the grove feel enormous. | Each arch frames the next. The cool shade sets off the trail. The blue caps look more like flowers than mushrooms. | A single tree fills the skyline. The high trail takes the biggest step away from the [forest brief](../PLAN.md#grove). Its orange soil is close to Ottie's coat color. |
